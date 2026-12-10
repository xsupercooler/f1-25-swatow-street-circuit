"""Master Builder for `rc06-r35w-tunnel-and-highmast-on-r35v-20261209`
Built cleanly from frozen `r35v` (`f16523d66fa6...`), leaving `r35v` 100% immutable & untouched!
Zero extra `.mipmaps` (all 3,741 external `.mipmaps` bit-identical to `r35v`!).
Driver portrait stack (`fog.layer`, `Spot_R35P_RTT_*`, `lightprobes.layer`, zero `Spot_AtmBeam_*`) 100% untouched!

Resolves the final 2 user playtest items:
  1. Podium Walk-Out Tunnel (`tunnel_placement`, Fig 1) Over-Exposure Fix:
     - Calibrates ONLY the 3 close-range `Spot_R35P_Tunnel_{Key,Fill,Rim}` SpotLights at `Y=-43m` (`r=2.4..3.2m` from
       driver): `14k/10k/7k -> 3.6k/2.0k/2.4k lm` (`31k -> 8k lm`, -74%) so driver face/hands, Ferrari red suit, and
       dark tunnel walls have crisp cinematic F1 broadcast exposure. `Spot_R35P_RTT_*` (`Y=-63m`) untouched!
  2. Jinfengtan Center High-Mast Top Lamps (`usr_jf61_jinfeng_centre_highmast_r01`) Lit Like Track Floodlights:
     - Adds dedicated `usr_r35w_jinfeng_highmast_lamps` (`bulb_area.nefx2`, cloned from `sin_street_lamp_a_02.material`,
       `me_outputLevel = 26,000.0`, `me_colour = (1.0, 0.94, 0.84)`, `me_useTexture = 0` — matching track floodlight
       `sin_light_rig_frame_a_03.material` `26,000` brightness, strictly Night-ON / Day-OFF!) mounted precisely on all
       6 physical top luminaire pods (`Y = 23.63..24.45m`, `R = 1.0..1.42m`) of `usr_jf61_jinfeng_centre_highmast_r01`
       at `(-106.1, 0.0, -357.95)`.
     - Boosts `Lights$Spot_Jinfengtan_Crown` at the high-mast top (`(-106.1, 24.0, -357.95)`) from `14k -> 48,000 lm`
       (`ang=(42°, 72°), cut=46m`, crisp stadium warm-white `[255, 248, 232]`, matching `Spot_Circuit_*` track lighting)
       so the center high-mast casts a bright, realistic stadium light pool across Jinfengtan & its 4 metallic gold spheres!
"""
from __future__ import annotations
import dataclasses, gc, hashlib, importlib.util, json, math, struct, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_DIR = CAND / "rc06-r35v-jinfengtan-pit-podium-on-r35u-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r35v-jinfengtan-pit-podium-on-r35u-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35w-tunnel-and-highmast-on-r35v-20261209"
OUT_DIR = CAND / "rc06-r35w-tunnel-and-highmast-on-r35v-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35w-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, modell_import as models, pkg
from r35n_modules.mod_singapore_beams import _ensure_vbi_table, _set_or_add_field
from r35p_modules.mod_garage_wall_and_cutscene_lights import _spot_aim_matrix
import rc06_r35r_3fixes_on_r35q as R
import rc06_r35t_beamlayer_towers_beacons as Tt
add_dressing_instances_batch = Tt.add_dressing_instances_batch
patch_material_bytes = Tt.patch_material_bytes

OBJECTS = "eaid://environment_package/tracks/shantou_n_dev/objects"
LAMP_MODEL = "usr_r35w_jinfeng_highmast_lamps"
JINFENG_CENTER = np.array([-106.1, 0.0, -357.95], dtype=np.float64)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def _load_mesh_builder():
    spec = importlib.util.spec_from_file_location("r19_mb_w", MAINT / "rc06_r19_step17_ui_night_race_floodlights_and_city_glow.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.MeshBuilder()


def _add_oriented_box(mb, cx, cy, cz, u_axis, v_axis, w_axis, hu, hv, hw):
    """Append an oriented rectangular lamp luminaire block (6 faces, outward normals) into MeshBuilder."""
    c = np.array([cx, cy, cz], dtype=np.float64)
    u = np.asarray(u_axis, dtype=np.float64); u /= np.linalg.norm(u)
    v = np.asarray(v_axis, dtype=np.float64); v /= np.linalg.norm(v)
    w = np.asarray(w_axis, dtype=np.float64); w /= np.linalg.norm(w)
    # Ensure right-handed basis
    if np.dot(np.cross(u, v), w) < 0:
        w = -w
    # 6 faces: (+w, -w, +u, -u, +v, -v)
    faces = [
        (w, u, v, hw, hu, hv),
        (-w, -u, v, hw, hu, hv),
        (u, -w, v, hu, hw, hv),
        (-u, w, v, hu, hw, hv),
        (v, u, -w, hv, hu, hw),
        (-v, u, w, hv, hu, hw),
    ]
    for n, a, b, hn, ha, hb in faces:
        base = len(mb.v)
        p0 = c + n * hn - a * ha - b * hb
        p1 = c + n * hn + a * ha - b * hb
        p2 = c + n * hn + a * ha + b * hb
        p3 = c + n * hn - a * ha + b * hb
        for pt, uv in ((p0, (0.0, 0.0)), (p1, (1.0, 0.0)), (p2, (1.0, 1.0)), (p3, (0.0, 1.0))):
            mb.v.append([float(pt[0]), float(pt[1]), float(pt[2])])
            mb.n.append([float(n[0]), float(n[1]), float(n[2])])
            mb.uv.append(list(uv))
        mb.f.append([base, base + 1, base + 2])
        mb.f.append([base, base + 2, base + 3])


def add_jinfeng_highmast_top_lamps(ar) -> dict:
    """Measure exact 6 top luminaire pod centers on `usr_jf61_jinfeng_centre_highmast_r01` and mount bright
    `bulb_area.nefx2` (`me_outputLevel = 26,000.0`, crisp stadium warm-white) floodlight lamp heads on all 6 pods!"""
    base = f"{OBJECTS}/idf/usr_jf61_jinfeng_centre_highmast_r01"
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0")).indizes()
    m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
    z0 = m0.zeichnungen[0]
    tris = ib[z0.start_index : z0.start_index + z0.index_anzahl].reshape(-1, 3)
    verts = pos[np.unique(tris)]
    r = np.hypot(verts[:, 0], verts[:, 2])
    pv = verts[(verts[:, 1] >= 23.6) & (r >= 0.85)]
    ang = np.degrees(np.arctan2(pv[:, 2], pv[:, 0])) % 360.0

    mb = _load_mesh_builder()
    pods = []
    for k in range(6):
        c0 = k * 60.0
        da = ((ang - c0 + 180.0) % 360.0) - 180.0
        sub = pv[np.abs(da) < 30.0]
        assert len(sub) > 20, f"Pod {k} missing!"
        rad_dir = np.array([float(sub[:, 0].mean()), 0.0, float(sub[:, 2].mean())], dtype=np.float64)
        rad_dir /= np.linalg.norm(rad_dir)
        tan_dir = np.array([-rad_dir[2], 0.0, rad_dir[0]], dtype=np.float64)
        up_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)

        # Mount glowing stadium LED lens block cleanly on the outer-bottom face of each physical luminaire pod
        # (tilted ~35 deg outward/downward so it blazes brightly both from track level below AND side approaches!)
        tilt_out = 0.65 * rad_dir - 0.76 * up_dir
        tilt_out /= np.linalg.norm(tilt_out)
        tilt_up = np.cross(tan_dir, tilt_out)
        tilt_up /= np.linalg.norm(tilt_up)

        # World position = Jinfengtan center + pod center pushed slightly outward/downward onto lens face
        w_cx = JINFENG_CENTER[0] + float(sub[:, 0].mean()) + 0.14 * rad_dir[0]
        w_cy = float(sub[:, 1].min()) + 0.16  # ~23.79m (cleanly wraps lower/outer glowing lamp face!)
        w_cz = JINFENG_CENTER[2] + float(sub[:, 2].mean()) + 0.14 * rad_dir[2]
        # Generous stadium floodlight head lens (0.62m wide x 0.34m tall x 0.24m deep) — unmistakably bright at distance!
        _add_oriented_box(mb, w_cx, w_cy, w_cz, tan_dir, tilt_up, tilt_out, 0.31, 0.17, 0.12)
        pods.append([round(w_cx, 2), round(w_cy, 2), round(w_cz, 2)])

    # Clone official EA `bulb_area.nefx2` material (`sin_street_lamp_a_02.material`, `useTex=0`) and boost to `26,000.0`
    # (exact same `me_outputLevel` as our bright track floodlight rigs `sin_light_rig_frame_a_03.material`!)
    src_bulb = ar.find("eaid://environment_package/tracks/singapore/objects/materials/sin_street_lamp_a_02.material")
    assert src_bulb is not None, "Missing sin_street_lamp_a_02.material!"
    mat_new = patch_material_bytes(
        bytes(src_bulb.data()),
        {
            "me_colour": (1.0, 0.94, 0.84),
            "me_outputLevel": (26000.0,),
            "me_useTexture": (0,),
        },
    )

    teil = models.Teil(
        name="highmast_lamps",
        material="mat_highmast_lamp",
        positionen=np.asarray(mb.v, np.float32),
        normalen=np.asarray(mb.n, np.float32),
        uv0=np.asarray(mb.uv, np.float32),
        dreiecke=np.asarray(mb.f, np.uint32),
    )
    solid = np.full((16, 16, 4), 255, dtype=np.uint8)
    mats = {
        "mat_highmast_lamp": models.QuellMaterial(
            name="mat_highmast_lamp",
            basisfarbe=(1.0, 0.95, 0.85, 1.0),
            bild_basisfarbe=solid,
            rauheit=0.3,
            metall=0.0,
            doppelseitig=False,
        )
    }
    tmpl_opaque = next(
        r.data() for r in ar.resources
        if r.resource_type == "GfxMaterialRes" and r.identifier.endswith("sin_street_lamp_d_01.material")
    )
    conv = models.modell_umsetzen(
        models.Szene(teile=[teil], materialien=mats),
        LAMP_MODEL,
        OBJECTS,
        tmpl_opaque,
        sichtweite_m=2500.0,
        streng=True,
    )
    san = []
    nmat = 0
    for nr in conv.ressourcen:
        if nr.fragmente and nr.typ == "GfxMaterialRes":
            nr = dataclasses.replace(
                nr,
                fragmente=[((b"temp" if nm == b"data" else nm), mat_new, fl, cp) for nm, d, fl, cp in nr.fragmente],
            )
            nmat += 1
        elif nr.fragmente:
            nr = dataclasses.replace(
                nr,
                fragmente=[((b"temp" if nm == b"data" else nm), d, fl, cp) for nm, d, fl, cp in nr.fragmente],
            )
        san.append(nr)
    assert nmat == 1
    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)

    inst_name = f"dressing$umg_{LAMP_MODEL}"
    add_dressing_instances_batch(
        ar,
        [(inst_name, f"{OBJECTS}/idf/{LAMP_MODEL}.idf?context=render", f"{OBJECTS}/idf/{LAMP_MODEL}.emb?context=default", np.eye(4, dtype=np.float32))],
    )
    return {"model": LAMP_MODEL, "pods": len(pods), "tris": len(mb.f), "output_level": 26000.0, "pod_centers": pods}


def update_tunnel_and_highmast_lights(ar) -> dict:
    """1) Calm Podium Walk-Out Tunnel (`Spot_R35P_Tunnel_{Key,Fill,Rim}` at `Y=-43m`): `14k/10k/7k -> 3.6k/2.0k/2.4k lm`.
       2) Crank Jinfengtan Center High-Mast Crown floodlight (`Spot_Jinfengtan_Crown` at `Y=24.0m`): `14k -> 48,000 lm`,
          wider stadium cone `(42°, 72°), cut=46m` matching `Spot_Circuit_*` track lighting!
       Leaves `Spot_R35P_RTT_*` (`Y=-63m`) and every other light 100% untouched!"""
    r_lgt = ar.find(Tt.LGT_URI)
    p = pkg.lesen(r_lgt.data())
    for t, n in ((b"bool", 1), (b"fp32", 4), (b"rgba", 4), (b"mat4", 64)):
        _ensure_vbi_table(p, t, n)

    tun_cfg = {
        "Lights$Spot_R35P_Tunnel_Key":  (3600.0, 14.0),
        "Lights$Spot_R35P_Tunnel_Fill": (2000.0, 14.0),
        "Lights$Spot_R35P_Tunnel_Rim":  (2400.0, 12.0),
    }

    changes = {}
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = str(p.wert(p.feld(b, "name").wert))
        ov = p.feld(b, "overrides").wert.ziel
        slf = next((f for f in ov.felder if p.wert(f.name) == "SpotLight"), None)
        if slf is None:
            continue
        sl = slf.wert.ziel
        old_i = float(p.wert(p.feld(sl, "intensity").wert))

        if nm in tun_cfg:
            ni, nc = tun_cfg[nm]
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", ni), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", nc), b"fp32")
            changes[nm] = [old_i, ni]
        elif nm == "Lights$Spot_Jinfengtan_Crown":
            wo = p.feld(ov, "WorldObject").wert.ziel
            M44 = _spot_aim_matrix(np.array([-106.1, 24.0, -357.95]), np.array([-106.1, 0.0, -357.95]))
            tf = p.feld(wo, "transform")
            tf.wert = p.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in M44.ravel()]))
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 48000.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 46.0), b"fp32")
            _set_or_add_field(p, sl, "falloff_angle", struct.pack("<f", 42.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff_angle", struct.pack("<f", 72.0), b"fp32")
            _set_or_add_field(p, sl, "colour", struct.pack("<4B", 255, 248, 232, 255), b"rgba")
            changes[nm] = [old_i, 48000.0]

    assert len(changes) == 4, changes
    out_bytes = pkg.schreiben(p)
    pkg.lesen(out_bytes).pruefen()
    r_lgt.set_fragment_data(0, out_bytes)
    r_lgt.update_hash()
    return changes


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for f in (OUT_ERP, OUT_ZIP):
        if f.exists():
            f.unlink()

    src_sha0 = sha256_file(SRC_ERP)
    ar = erp.ErpFile.open(SRC_ERP)
    try:
        lamp_rep = add_jinfeng_highmast_top_lamps(ar)
        lgt_rep = update_tunnel_and_highmast_lights(ar)
        ar.write(OUT_ERP)
    finally:
        ar.close()
    gc.collect()
    assert sha256_file(SRC_ERP) == src_sha0, "Frozen r35v ERP mutated!"

    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                o = json.loads(zin.read(info.filename).decode("utf-8"))
                o["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(o, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    # Full isolated subprocess dual-cold-verify
    pr = subprocess.run(
        [sys.executable, "-c", R.COLD_VERIFY_R35R, str(SRC_ERP), str(SRC_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True,
    )
    print(pr.stdout[-2500:])
    if pr.returncode != 0:
        print(pr.stderr[-3000:])
        raise SystemExit(1)

    # Extra r35w assertions
    a_src = erp.ErpFile.open(SRC_ERP)
    a_out = erp.ErpFile.open(OUT_ERP)
    try:
        assert a_out.find(Tt.OBJL_URI) is None
        assert a_out.find(Tt.FOG_URI).data() == a_src.find(Tt.FOG_URI).data()
        p_lgt = pkg.lesen(a_out.find(Tt.LGT_URI).data())
        p_lgt.pruefen()
        lmap = {}
        for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            nm = str(p_lgt.wert(p_lgt.feld(b, "name").wert))
            assert "AtmBeam" not in nm
            ov = p_lgt.feld(b, "overrides").wert.ziel
            slf = next((f for f in ov.felder if p.wert(f.name) == "SpotLight") if False else (f for f in ov.felder if p_lgt.wert(f.name) == "SpotLight"), None)
            if slf:
                lmap[nm] = float(p_lgt.wert(p_lgt.feld(slf.wert.ziel, "intensity").wert))
        assert lmap["Lights$Spot_R35P_RTT_Key"] == 28000.0
        assert lmap["Lights$Spot_R35P_Tunnel_Key"] == 3600.0
        assert lmap["Lights$Spot_R35P_Tunnel_Fill"] == 2000.0
        assert lmap["Lights$Spot_R35P_Tunnel_Rim"] == 2400.0
        assert lmap["Lights$Spot_Jinfengtan_Crown"] == 48000.0
        assert a_out.find(f"{OBJECTS}/idf/{LAMP_MODEL}.idf?lod=0&mesh") is not None
    finally:
        a_src.close()
        a_out.close()

    j = json.loads(COLD_JSON.read_text(encoding="utf-8"))
    j["r35w"] = {"highmast_lamps": lamp_rep, "lights": lgt_rep}
    COLD_JSON.write_text(json.dumps(j, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[r35w] PASS in {time.time() - t0:.1f}s | ERP SHA-256 = {j['erp_sha256']}")
    print("Lights:", lgt_rep)
    print("Highmast lamps:", lamp_rep["pods"], "pods,", lamp_rep["tris"], "tris, output_level=", lamp_rep["output_level"])


if __name__ == "__main__":
    main()
