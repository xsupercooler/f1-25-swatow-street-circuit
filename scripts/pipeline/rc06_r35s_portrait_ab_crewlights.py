"""r35s builder: `rc06-r35s-portrait-ab-crewlights-on-r35r-20261209` (built from frozen r35r, r35r untouched).

1. Item #1 (black driver portraits, appeared today): bisect r27(00:36 today) -> r35n3 shows the ONLY lighting changes made
   today are (a) +648 `Lights$Spot_AtmBeam_*` atmospheric beam SpotLights added into `shantou_n_dev-lights.layer` (r35n)
   and (b) `shantou_n_dev-fog.layer` volumetric spotlight params (r35n/n3). Podium/RTT/probes/TOD were unchanged all day.
   -> Remove all 648 AtmBeam spots and restore fog.layer bytes to r35m (last pre-beam build) so lighting returns to the
      exact pre-today state for the in-world RTT portrait render.
2. Item #2 (pit crew / technician cutscene too dark at night): add 24 garage-apron crew lights (2 per garage,
   4.5 m & 7.5 m outside each door, Y=5.0 m), 12 pit-wall crew lights over the 24 `CutsceneByWallPlacement`
   spots, and 3 lights over RaceSuccess / RaceFail / TerminalDamage placements.
"""
from __future__ import annotations
import copy, gc, hashlib, json, struct, subprocess, sys, time, uuid, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, pkg
from r35n_modules.mod_singapore_beams import _ensure_vbi_table, _set_or_add_field
from r35p_modules.mod_garage_wall_and_cutscene_lights import _deep_clone_blk, _spot_aim_matrix
import rc06_r35r_3fixes_on_r35q as R

SRC_DIR = CAND / "rc06-r35r-3fixes-on-r35q-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r35r-3fixes-on-r35q-20261209.zip"
M_ERP = CAND / "rc06-r35m-final7-closeout-on-r35k2-20261209" / "shantou_n_dev.erp"
OUT_VERSION = "0.6.0-rc06-r35s-portrait-ab-crewlights-on-r35r-20261209"
OUT_DIR = CAND / "rc06-r35s-portrait-ab-crewlights-on-r35r-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35s-full-cold-verify.json"

W = "eaid://environment_package/tracks/shantou_n_dev/wep/"
LGT_URI = W + "shantou_n_dev-lights.layer"
FOG_URI = W + "shantou_n_dev-fog.layer"
CUT_URI = W + "shantou_n_dev-cutsceneplacement.layer"
VEH_URIS = [W + "shantou_n_dev-vehicles.layer", W + "shantou_n_dev-vehicles_myteam.layer", W + "shantou_n_dev-vehicles_current_myteam.layer"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 22), b""):
            h.update(ch)
    return h.hexdigest()


def crew_light_specs(ar):
    garages = []
    for vu in VEH_URIS:
        rv = ar.find(vu)
        if rv is None: continue
        for inst in pkg.lesen(rv.data()).instanzen():
            if "f1garage" in inst.name.lower():
                garages.append(np.array(inst.matrix, dtype=np.float64).reshape(4, 4)[3, :3])
    garages.sort(key=lambda p: p[0])
    assert len(garages) == 12, len(garages)
    inward = np.array([-0.140, 0.0, 0.990]); outward = -inward
    specs = []
    for gi, g in enumerate(garages, 1):
        for k, d in (("A", 4.5), ("B", 7.5)):
            src = g + d * outward + np.array([0, 5.0, 0])
            tgt = g + d * outward + np.array([0, 0.6, 0]) + 0.6 * inward
            specs.append((f"Lights$Spot_R35S_Crew{gi:02d}{k}", _spot_aim_matrix(src, tgt), 34000.0, 16.0, 70.0, 116.0, (255, 250, 242, 255)))
    pk = pkg.lesen(ar.find(CUT_URI).data())
    wall, other = [], []
    for inst in pk.instanzen():
        p = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
        if "CutsceneByWallPlacement" in inst.name: wall.append(p)
        elif any(t in inst.name for t in ("RaceSuccess", "RaceFail", "TerminalDamage")): other.append((inst.name.split("$")[-1], p))
    wall.sort(key=lambda p: (round(p[2] / 10), p[0]))
    assert len(wall) == 24, len(wall)
    for i in range(0, 24, 2):
        c = 0.5 * (wall[i] + wall[i + 1]) if np.linalg.norm(wall[i] - wall[i + 1]) < 9 else wall[i]
        specs.append((f"Lights$Spot_R35S_PitWall{i // 2 + 1:02d}", _spot_aim_matrix(c + np.array([0, 5.0, 0]), c + np.array([0, 0.6, 0])), 30000.0, 15.0, 70.0, 116.0, (255, 250, 242, 255)))
    for nm, p in other:
        specs.append((f"Lights$Spot_R35S_{nm}", _spot_aim_matrix(p + np.array([0, 5.0, 0]), p + np.array([0, 0.6, 0])), 30000.0, 15.0, 70.0, 116.0, (255, 250, 242, 255)))
    return specs


def apply(ar):
    rep = {}
    r_lgt = ar.find(LGT_URI)
    p = pkg.lesen(r_lgt.data())
    for t, n in ((b"bool", 1), (b"fp32", 4), (b"rgba", 4), (b"mat4", 64)):
        _ensure_vbi_table(p, t, n)
    lst = p.feld(p.wurzel.ziel, "instances").wert.ziel
    before = len(lst.werte)
    lst.werte = [r for r in lst.werte if "Spot_AtmBeam_" not in str(p.wert(p.feld(r.ziel, "name").wert))]
    removed = before - len(lst.werte)
    assert removed == 648, removed
    tpl = next(r.ziel for r in lst.werte if str(p.wert(p.feld(r.ziel, "name").wert)) == "Lights$Spot_Circuit_001")
    sl_tpl = p.feld(p.feld(tpl, "overrides").wert.ziel, "SpotLight").wert.ziel
    wo_tpl = p.feld(p.feld(tpl, "overrides").wert.ziel, "WorldObject").wert.ziel
    nm_tpl, uid_tpl, mat_tpl = p.feld(tpl, "name"), p.feld(tpl, "uniqueid"), p.feld(wo_tpl, "transform")
    ns = uuid.UUID("5b0d6a9e-2f41-4c7d-8e3a-91c2d4f6a8b0")
    specs = crew_light_specs(ar)
    new_blocks = []
    for nm_str, M44, inten, cut, fa, ca, rgba in specs:
        enc = nm_str.encode()
        sl_n = _deep_clone_blk(sl_tpl, new_blocks)
        for k, v in (("enable_diffuse_atmospherics", 0), ("enable_diffuse_dynamic", 1), ("enable_specular_dynamic", 1), ("enable_diffuse_static", 1), ("enable_specular_static", 1)):
            _set_or_add_field(p, sl_n, k, struct.pack("<B", v), b"bool")
        for k, v in (("intensity", inten), ("cutoff", cut), ("falloff_angle", fa), ("cutoff_angle", ca)):
            _set_or_add_field(p, sl_n, k, struct.pack("<f", float(v)), b"fp32")
        _set_or_add_field(p, sl_n, "colour", struct.pack("<4B", *rgba), b"rgba")
        wo_n = _deep_clone_blk(wo_tpl, new_blocks)
        p.feld(wo_n, "transform").wert = p.neuer_wert(mat_tpl.wert, struct.pack("<16f", *[float(v) for v in M44.ravel()]))
        ov_o = p.feld(tpl, "overrides").wert.ziel
        ov_n = copy.copy(ov_o); ov_n.offset, ov_n.davor = 0, b""; ov_n.felder = []
        for f in ov_o.felder:
            fn = p.wert(f.name)
            tgt = pkg.Verweis(0x80, 0, sl_n) if fn == "SpotLight" else pkg.Verweis(0x80, 0, wo_n) if fn == "WorldObject" else pkg.Verweis(f.wert.typ, f.wert.index)
            ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), tgt, f.hash))
        new_blocks.append(ov_n)
        in_n = copy.copy(tpl); in_n.offset, in_n.davor = 0, b""; in_n.felder = []
        for f in tpl.felder:
            fn = p.wert(f.name)
            if fn == "name": v = p.neuer_wert(nm_tpl.wert, bytes([len(enc)]) + enc + b"\0")
            elif fn == "uniqueid": v = p.neuer_wert(uid_tpl.wert, uuid.uuid5(ns, nm_str).bytes)
            elif fn == "overrides": v = pkg.Verweis(0x80, 0, ov_n)
            else: v = pkg.Verweis(f.wert.typ, f.wert.index)
            in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), v, f.hash))
        new_blocks.append(in_n)
        lst.werte.append(pkg.Verweis(0x80, 0, in_n))
    p.bloecke.extend(new_blocks)
    b = pkg.schreiben(p); pkg.lesen(b).pruefen()
    r_lgt.set_fragment_data(0, b); r_lgt.update_hash()
    rep["atm_beams_removed"] = removed
    rep["crew_lights_added"] = len(specs)
    rep["lights_layer_instances"] = len(lst.werte)

    am = erp.ErpFile.open(M_ERP)
    try:
        src = am.find(FOG_URI)
        dst = ar.find(FOG_URI)
        for i in range(len(src.fragments)):
            dst.set_fragment_data(i, bytes(src.fragments[i].read()))
        dst.update_hash()
        rep["fog_restored_from_r35m"] = pkg.lesen(dst.data()).inhalt()["instances"][0]["overrides"]["Fog"]
    finally:
        am.close()
    return rep


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_ERP.exists(): OUT_ERP.unlink()
    if OUT_ZIP.exists(): OUT_ZIP.unlink()
    s0 = sha(SRC_ERP)
    ar = erp.ErpFile.open(SRC_ERP)
    try:
        rep = apply(ar)
        print(json.dumps(rep, ensure_ascii=False))
        ar.write(OUT_ERP)
    finally:
        ar.close()
    gc.collect()
    assert sha(SRC_ERP) == s0
    with zipfile.ZipFile(SRC_ZIP) as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                o = json.loads(zin.read(info.filename).decode("utf-8")); o["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(o, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))
    proc = subprocess.run([sys.executable, "-c", R.COLD_VERIFY_R35R, str(SRC_ERP), str(SRC_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)], capture_output=True, text=True)
    print(proc.stdout[-3000:])
    if proc.returncode != 0:
        print(proc.stderr); raise SystemExit(1)
    # extra r35s checks
    ar = erp.ErpFile.open(OUT_ERP)
    try:
        names = [i.name for i in pkg.lesen(ar.find(LGT_URI).data()).instanzen()]
        assert not any("AtmBeam" in n for n in names) and sum("R35S_" in n for n in names) == rep["crew_lights_added"]
        assert ar.find(FOG_URI).data() == erp.ErpFile.open(M_ERP).find(FOG_URI).data()
    finally:
        ar.close()
    j = json.loads(COLD_JSON.read_text(encoding="utf-8")); j["r35s"] = rep
    COLD_JSON.write_text(json.dumps(j, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[r35s] DONE {time.time()-t0:.0f}s sha={j['erp_sha256']}")


if __name__ == "__main__":
    main()
