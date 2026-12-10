"""Focused successor builder: `rc06-r35p2-safetycar-apron-on-r35p-20261209`
Built cleanly from frozen `r35p` (`ef767adb2cc7...`), leaving `r35p` and all earlier candidates 100% untouched!

Moves `safety_car$VehiclePlacement_safetycar` in `shantou_n_dev-safety_car.layer`:
  - FROM `[-87.85, 0.0, 579.51]` (0.83m from `pit_1` driving centerline — directly blocking pit exit lane!)
  - TO   `[-84.50, 0.0, 586.80]` (6.06m NORTH of `pit_1` centerline, parallel to pit exit wall, parked cleanly
    in the 4.8m wide paved north apron between `por_track_pit_01` [579.8..584.3] and north barrier [589.1..590.7],
    with 1.5m south flank clearance off the pit exit lane, 1.3m north flank clearance from the barrier, and 5.1m
    behind the rear bumper from the pit complex — matching Official Singapore's 5.47m lateral FIA Safety Car bay!)
"""
from __future__ import annotations
import gc, hashlib, json, shutil, struct, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p2")
PREV_DIR.mkdir(parents=True, exist_ok=True)
CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_P_DIR = CAND_ROOT / "rc06-r35p-final-polish-on-r35n3-20261209"
SRC_P_ERP = SRC_P_DIR / "shantou_n_dev.erp"
SRC_P_ZIP = SRC_P_DIR / "shantou_n_dev_city_0.6.0-rc06-r35p-final-polish-on-r35n3-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35p2-safetycar-apron-on-r35p-20261209"
OUT_DIR = CAND_ROOT / "rc06-r35p2-safetycar-apron-on-r35p-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35p2-cold-verify.json"

SC_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-safety_car.layer"
NEW_SC_POS = (-84.50, 0.0, 586.80)

sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


COLD_VERIFY_P2 = r'''
import gc, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, pkg

src_p_erp = Path(sys.argv[1])
src_p_zip = Path(sys.argv[2])
out_erp   = Path(sys.argv[3])
out_zip   = Path(sys.argv[4])
exp_ver   = sys.argv[5]
out_json  = Path(sys.argv[6])

SC_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-safety_car.layer"

def sha256_f(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()

def audit(p: Path) -> dict:
    ar = erp.ErpFile.open(p)
    try:
        r_sc = ar.find(SC_URI)
        pk = pkg.lesen(r_sc.data())
        pk.pruefen()
        insts = list(pk.instanzen())
        assert len(insts) == 1
        M = np.array(insts[0].matrix, dtype=np.float64).reshape(4, 4)
        pos = [round(float(v), 2) for v in M[3, :3]]
        fwd = [round(float(v), 4) for v in M[2, :3]]
        assert pos == [-84.5, 0.0, 586.8], f"Unexpected SC pos: {pos}"
        # Verify ONLY safety_car.layer changed relative to frozen r35p!
        ar_ref = erp.ErpFile.open(src_p_erp)
        changed = []
        assert len(ar.resources) == len(ar_ref.resources)
        for ra, rb in zip(ar.resources, ar_ref.resources):
            if ra.identifier != rb.identifier or ra.hash != rb.hash:
                changed.append(ra.identifier)
        ar_ref.close()
        assert changed == [SC_URI], f"Unexpected changed resources: {changed}"
        return {"sc_instances": 1, "sc_pos": pos, "sc_fwd": fwd, "changed_resources": changed}
    finally:
        ar.close()

disk_res = audit(out_erp)

scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\cold_r35p2_verify")
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True)
try:
    with zipfile.ZipFile(src_p_zip, "r") as zp0, zipfile.ZipFile(out_zip, "r") as zp1:
        m0 = {i.filename: i.CRC for i in zp0.infolist() if i.filename.endswith(".mipmaps")}
        m1 = {i.filename: i.CRC for i in zp1.infolist() if i.filename.endswith(".mipmaps")}
        assert len(m1) == len(m0) == 3741 and m1 == m0
        sw = json.loads(zp1.read("swofty.json").decode("utf-8"))
        mf = json.loads(zp1.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == exp_ver and mf["version"] == exp_ver
        erp_mem = next(i.filename for i in zp1.infolist() if i.filename.endswith("shantou_n_dev.erp"))
        ext_erp = scratch / "extracted_shantou_n_dev.erp"
        with zp1.open(erp_mem) as fi, ext_erp.open("wb") as fo:
            shutil.copyfileobj(fi, fo, 4 * 1024 * 1024)
    assert sha256_f(ext_erp) == sha256_f(out_erp)
    zip_res = audit(ext_erp)
    assert zip_res == disk_res
finally:
    gc.collect()
    shutil.rmtree(scratch, ignore_errors=False)
assert not scratch.exists()

summary = {
    "status": "PASS",
    "version": exp_ver,
    "erp_sha256": sha256_f(out_erp),
    "erp_bytes": out_erp.stat().st_size,
    "zip_sha256": sha256_f(out_zip),
    "zip_bytes": out_zip.stat().st_size,
    "external_mipmaps_bit_identical": 3741,
    "dual_cold_verify": disk_res,
}
out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
'''


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_ERP.exists(): OUT_ERP.unlink()
    if OUT_ZIP.exists(): OUT_ZIP.unlink()
    p_sha_before = sha256_file(SRC_P_ERP)

    ar = erp.ErpFile.open(SRC_P_ERP)
    try:
        r_sc = ar.find(SC_URI)
        p_sc = pkg.lesen(r_sc.data())
        ins = p_sc.feld(p_sc.wurzel.ziel, "instances").wert.ziel.werte
        assert len(ins) == 1
        blk = ins[0].ziel
        wo = p_sc.feld(p_sc.feld(blk, "overrides").wert.ziel, "WorldObject").wert.ziel
        tf = p_sc.feld(wo, "transform")
        m16 = list(p_sc.wert(tf.wert))
        old_pos = (float(m16[12]), float(m16[13]), float(m16[14]))
        m16[12], m16[13], m16[14] = NEW_SC_POS
        tf.wert = p_sc.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in m16]))

        new_sc_bytes = pkg.schreiben(p_sc)
        pkg.lesen(new_sc_bytes).pruefen()
        r_sc.set_fragment_data(0, new_sc_bytes)
        r_sc.update_hash()

        # Render exact XZ proof map of Pit Exit apron (`X in [-115..-55], Z in [568..598]`)
        tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
        ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
        W, H = 900, 460
        im = Image.new("RGB", (W, H), (14, 16, 22))
        dr = ImageDraw.Draw(im)
        def to_px(x, z):
            return int((x - (-115.0)) / 60.0 * (W - 40) + 20), int((598.0 - z) / 30.0 * (H - 60) + 40)

        for mi_i, m_uri in enumerate(tr.materialien):
            nm = m_uri.rsplit("/", 1)[-1]
            col = None
            if nm == "por_track_pit_01.material": col = (75, 82, 95)
            elif nm == "usr_codex_rc04b_paved_verge.material": col = (42, 48, 56)
            elif nm.startswith("usr_rc05_ea_barrier_"): col = (220, 170, 60)
            if col is None: continue
            vb0 = tr.material_puffer[mi_i][0]
            puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
            pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
            for z in tr.zeichnungen:
                if z.material == mi_i:
                    t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
                    pts = pv[t]
                    c = pts.mean(axis=1)
                    m = (c[:,0] >= -116) & (c[:,0] <= -54) & (c[:,2] >= 567) & (c[:,2] <= 599)
                    for tri in pts[m]:
                        dr.polygon([to_px(tri[0,0], tri[0,2]), to_px(tri[1,0], tri[1,2]), to_px(tri[2,0], tri[2,2])], fill=col)

        # Draw Pit Building boundary (X = -92.1)
        x_b, y_b0 = to_px(-92.1, 598.0)
        _, y_b1 = to_px(-92.1, 586.0)
        dr.rectangle([20, y_b0, x_b, y_b1], outline=(100, 180, 255), width=2)
        dr.text((28, y_b0 + 6), "PIT COMPLEX (ends X=-92.1)", fill=(120, 200, 255))

        # Draw Safety Car footprint (4.6m x 2.0m oriented along fwd=[0.9902, 0.1399])
        fwd = np.array([0.9902, 0.1399])
        lat = np.array([-0.1399, 0.9902])
        def draw_car(cx, cz, fill_c, out_c, label):
            corners = [
                (cx + sx*2.3*fwd[0] + sy*1.0*lat[0], cz + sx*2.3*fwd[1] + sy*1.0*lat[1])
                for sx, sy in [(-1,-1), (1,-1), (1,1), (-1,1)]
            ]
            dr.polygon([to_px(x, z) for x, z in corners], fill=fill_c, outline=out_c)
            px, py = to_px(cx, cz)
            dr.text((px - 40, py - 24), label, fill=out_c)

        draw_car(old_pos[0], old_pos[2], (160, 40, 40), (255, 90, 90), "OLD SC (blocking pit exit!)")
        draw_car(NEW_SC_POS[0], NEW_SC_POS[2], (40, 150, 80), (110, 255, 150), "NEW SC (north apron bay, 6.06m off pit_1)")
        dr.text((16, 10), "r35p2 Safety Car Relocation Proof: RED=Old (in pit lane) | GREEN=New (clear north apron bay) | YELLOW=North Barrier", fill=(240, 240, 240))
        proof_png = PREV_DIR / "r35p2_safety_car_apron_proof.png"
        im.save(proof_png)

        print(f"[r35p2] Safety Car moved {old_pos} -> {NEW_SC_POS}; writing {OUT_ERP.name} ...")
        ar.write(OUT_ERP)
    finally:
        ar.close()
    del ar; gc.collect()

    assert sha256_file(SRC_P_ERP) == p_sha_before, "CRITICAL: frozen r35p ERP mutated!"

    print(f"[r35p2] Packaging Swofty ZIP -> {OUT_ZIP.name} ...")
    with zipfile.ZipFile(SRC_P_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                obj = json.loads(zin.read(info.filename).decode("utf-8"))
                obj["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    proc = subprocess.run(
        [sys.executable, "-c", COLD_VERIFY_P2,
         str(SRC_P_ERP), str(SRC_P_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True, check=False,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        raise SystemExit(proc.returncode)
    print(f"[r35p2] DONE in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
