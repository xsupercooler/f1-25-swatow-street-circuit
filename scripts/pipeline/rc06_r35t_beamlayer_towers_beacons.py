"""r35t builder (from frozen r35s; r35s untouched).

1. Atmospheric beams back, Singapore-style: 648 `Spot_AtmBeam_*` moved into a NEW dedicated layer
   `shantou_n_dev-objects_lights.layer` (registered in `shantou_n_dev_common.wep`, exactly like
   `singapore-objects_lights.layer`), with Singapore's exact atmospheric-only params
   (cutoff 15, cutoff_angle 90, falloff 45, intensity 50000, lighting/diffuse/specular off, atmospherics on).
   `shantou_n_dev-lights.layer` keeps ONLY real lighting spots (no beams), as in Singapore.
   Variant `-nb` = identical but without the beam layer (fallback if portraits go black).
2. Podium / parc-ferme climb-out / podium tunnel over-exposure: fog.layer restored to the r35n3..r35r values
   (volumetric_spotlight_intensity 0.42, max_range 22, far_z 150) that the user had confirmed for these scenes.
3. High-rise "self-glow": tall building components (>=24 m) outside the Xiaogongyuan qilou / pavilion zone get
   their baked night-radiance UV1 pointed at a dark texel of their radiance layer (no wall-wash), and the two
   building uplight washes (Spot_Jingang4 x2, Spot_Tuodao x2) are removed. Xiaogongyuan + pavilion untouched.
4. Aviation obstruction lights: red flashing beacons (official F1 25 `lights_animated` shader, as used by
   Las Vegas `lights_flashing_b_01`) on roof corners of all towers >= 40 m (2 s cycle, short flash).
"""
from __future__ import annotations
import copy, gc, hashlib, importlib.util, json, re, struct, subprocess, sys, time, uuid, zipfile
from dataclasses import replace as _rep
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx, grafik_textur_schreiben as gts, licht, modell_import as models, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip
import rc06_r35r_3fixes_on_r35q as R

_spec = importlib.util.spec_from_file_location("r18h", MAINT / "rc06_r18_step16_hq_jingang_baku_trees_and_flags.py")
_r18 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_r18)
patch_material_bytes = _r18.patch_material_bytes
add_dressing_instances_batch = _r18.add_dressing_instances_batch

LV_ERP = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\las_vegas\wep\las_vegas_common.erp")
SRC_DIR = CAND / "rc06-r35s-portrait-ab-crewlights-on-r35r-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r35s-portrait-ab-crewlights-on-r35r-20261209.zip"
R_ERP = CAND / "rc06-r35r-3fixes-on-r35q-20261209" / "shantou_n_dev.erp"   # has 648 beams + n3 fog

T = "eaid://environment_package/tracks/shantou_n_dev"
W = T + "/wep/"
OBJECTS = T + "/objects"
LGT_URI = W + "shantou_n_dev-lights.layer"
OBJL_URI = W + "shantou_n_dev-objects_lights.layer"
FOG_URI = W + "shantou_n_dev-fog.layer"
WEP_URI = W + "shantou_n_dev_common.wep"
LAYERS = [W + "shantou_n_dev-dressing.layer", W + "shantou_n_dev-buildings.layer"]
FLASH_MAT = "eaid://environment_package/core_assets/shared_materials/effects/lights_flashing_b_01.material"
FLASH_TEX = "eaid://environment_package/core_assets/shared_textures/effects/lights_flashing_01_d.tif"
BEACON = "usr_r35t_aviation_beacons"

SG_BEAM = {"cutoff": 15.0, "cutoff_angle": 90.0, "falloff_angle": 45.0, "intensity": 50000.0, "diffuse_scale": 0.0}
SG_BEAM_B = {"enable_diffuse_atmospherics": 1, "enable_diffuse_dynamic": 0, "enable_diffuse_static": 0, "enable_lighting": 0,
             "enable_moving": 0, "enable_specular_dynamic": 0, "enable_specular_static": 0, "lightmap_indirect": 0}
XGY_BOX = (-565.0, -390.0, -240.0, -30.0)   # x0,x1,z0,z1
EXCL = ("smallpark", "anping", "xgy", "qilou", "nansheng", "pavilion", "landmark_fixtures", "night_lights", "signboard",
        "lantern", "beacon", "lamp", "tree", "palm", "crowd", "barrier", "fence", "flag", "gantry", "bridge", "boai")
BACKDROP = ("queshi_mtn", "southshore_sky", "_sky", "_mtn", "water", "sea", "terrain")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 22), b""):
            h.update(ch)
    return h.hexdigest()


def _str_val(p, tpl_ref, s):
    b = s.encode("utf-8")
    return p.neuer_wert(tpl_ref, bytes([len(b)]) + b + b"\0")


# ---------------------------------------------------------------- 1) beams layer
def add_beam_layer(ar):
    rr = erp.ErpFile.open(R_ERP)
    try:
        src = rr.find(LGT_URI)
        frs = [(f.name, bytes(f.read())) for f in src.fragments]
        unk = src.unknown
        flg = src.fragments[0].flags
    finally:
        rr.close()
    p = pkg.lesen(frs[0][1])
    lst = p.feld(p.wurzel.ziel, "instances").wert.ziel
    lst.werte = [r for r in lst.werte if "Spot_AtmBeam_" in str(p.wert(p.feld(r.ziel, "name").wert))]
    assert len(lst.werte) == 648
    fp_tpl = bool_tpl = None
    for ref in lst.werte:
        sl = p.feld(p.feld(ref.ziel, "overrides").wert.ziel, "SpotLight").wert.ziel
        for f in sl.felder:
            k = str(p.wert(f.name))
            if k in SG_BEAM:
                f.wert = p.neuer_wert(f.wert, struct.pack("<f", SG_BEAM[k]))
            elif k in SG_BEAM_B:
                f.wert = p.neuer_wert(f.wert, struct.pack("<B", SG_BEAM_B[k]))
    b = pkg.schreiben(p); pkg.lesen(b).pruefen()
    frs[0] = (frs[0][0], b)
    res = ar.add_resource(OBJL_URI, "WOInstances", frs, unknown=unk, flags=flg)
    # register in common.wep after lights.layer
    rw = ar.find(WEP_URI)
    pw = pkg.lesen(rw.data())
    lay = pw.feld(pw.wurzel.ziel, "layers").wert.ziel
    names = [str(pw.wert(v)) for v in lay.werte]
    assert OBJL_URI not in names
    i = names.index(LGT_URI)
    lay.werte.insert(i + 1, _str_val(pw, lay.werte[i], OBJL_URI))
    bw = pkg.schreiben(pw); pkg.lesen(bw).pruefen()
    rw.set_fragment_data(0, bw); rw.update_hash()
    return {"beam_layer": OBJL_URI, "beams": 648, "params": SG_BEAM, "wep_layers": len(lay.werte)}


# ---------------------------------------------------------------- 2) fog + remove uplights
def fog_and_uplights(ar):
    rr = erp.ErpFile.open(R_ERP)
    try:
        src = rr.find(FOG_URI); dst = ar.find(FOG_URI)
        for i in range(len(src.fragments)):
            dst.set_fragment_data(i, bytes(src.fragments[i].read()))
        dst.update_hash()
    finally:
        rr.close()
    r = ar.find(LGT_URI)
    p = pkg.lesen(r.data())
    lst = p.feld(p.wurzel.ziel, "instances").wert.ziel
    n0 = len(lst.werte)
    drop = ("Lights$Spot_Jingang4", "Lights$Spot_Tuodao")
    lst.werte = [x for x in lst.werte if not str(p.wert(p.feld(x.ziel, "name").wert)).startswith(drop)]
    removed = n0 - len(lst.werte)
    assert removed == 4, removed
    b = pkg.schreiben(p); pkg.lesen(b).pruefen()
    r.set_fragment_data(0, b); r.update_hash()
    return {"fog": pkg.lesen(dst.data()).inhalt()["instances"][0]["overrides"]["Fog"], "uplights_removed": removed}


# ---------------------------------------------------------------- helpers: components
def components(pos, tris):
    q = np.round(pos * 20.0).astype(np.int64)
    _, node = np.unique(q, axis=0, return_inverse=True)
    node = node.reshape(-1)
    lab = np.arange(node.max() + 1)
    t = node[tris]
    for _ in range(200):
        m = lab[t].min(axis=1)
        new = lab.copy()
        np.minimum.at(new, t[:, 0], m); np.minimum.at(new, t[:, 1], m); np.minimum.at(new, t[:, 2], m)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    return lab[node]


def model_geom(ar, base):
    md = gfx.GfxModell.aus_bytes(ar.find(base + "?model").data())
    m0 = gfx.GfxMesh.aus_bytes(ar.find(md.mesh_kennungen[0]).data())
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(m0.vb_kennungen[0])).daten, "<f4").reshape(-1, 3)
    ib = np.asarray(gfx.GfxPuffer.aus_ressource(ar.find(m0.ib_kennungen[0])).indizes(), dtype=np.int64)
    tris = []
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        tris.append(ib[z.start_index:z.start_index + z.index_anzahl].reshape(-1, 3) + tn.basis_vertex)
    vb_all = set()
    for mk in md.mesh_kennungen:
        vb_all.update(gfx.GfxMesh.aus_bytes(ar.find(mk).data()).vb_kennungen)
    return m0, pos, (np.vstack(tris) if tris else np.zeros((0, 3), np.int64)), vb_all


# ---------------------------------------------------------------- 3) dark radiance for towers + beacon sites
def towers_dark_and_sites(ar):
    f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    lk = licht.Lichtkarte.aus_bytes(ar.find(licht.LML_RADIANCE_KENNUNG).data())
    ent = {e.uid.hex().lower(): e for e in lk.eintraege}
    layer_cache = {}

    def dark_point(schicht, e):
        key = (schicht, round(e.u, 3), round(e.v, 3), round(e.groesse, 3))
        if key in layer_cache: return layer_cache[key]
        if schicht not in layer_cache:
            layer_cache[schicht] = decode_layer_mip(f1[schicht * LAYER_BYTES:(schicht + 1) * LAYER_BYTES], mip_level=2).mean(axis=2)
        L = layer_cache[schicht]
        x0, y0 = int((e.u + 0.02 * e.groesse) * 1024), int((e.v + 0.02 * e.groesse) * 1024)
        x1, y1 = int((e.u + 0.98 * e.groesse) * 1024), int((e.v + 0.98 * e.groesse) * 1024)
        sub = L[y0:y1, x0:x1].astype(np.float64)
        k = 16
        c = np.pad(sub, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
        c2 = np.pad(sub ** 2, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        s2 = c2[k:, k:] - c2[:-k, k:] - c2[k:, :-k] + c2[:-k, :-k]
        mean = s / (k * k); var = s2 / (k * k) - mean ** 2
        score = mean + 4 * np.sqrt(np.maximum(var, 0))
        iy, ix = np.unravel_index(np.argmin(score), score.shape)
        gx, gy = (x0 + ix + k / 2) / 1024.0, (y0 + iy + k / 2) / 1024.0
        val = float(mean[iy, ix])
        res = ((gx - e.u) / e.groesse, (gy - e.v) / e.groesse, val)
        layer_cache[key] = res
        return res

    darkened, comps_dark, sites, dark_vals, skipped_bright = [], 0, [], [], []
    seen_models = set()
    for lu in LAYERS:
        r = ar.find(lu)
        if r is None: continue
        for inst in pkg.lesen(r.data()).instanzen():
            if not inst.modell or inst.matrix is None: continue
            nm = (inst.name + " " + inst.modell).lower()
            if any(k in nm for k in EXCL): continue
            base = inst.modell.split("?")[0]
            if base in seen_models or ar.find(base + "?model") is None: continue
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            try:
                m0, pos, tris, vb_all = model_geom(ar, base)
            except Exception:
                continue
            if len(tris) == 0: continue
            w = pos @ M[:3, :3] + M[3, :3]
            if w[:, 1].max() < 24.0: continue
            seen_models.add(base)
            lab = components(pos, tris)
            backdrop = any(k in nm for k in BACKDROP)
            uid = str(inst.uniqueid).lower().replace("-", "")
            e = ent.get(uid)
            tall_mask = np.zeros(len(pos), bool)
            for l in np.unique(lab):
                vm = lab == l
                wy = w[vm, 1]
                if wy.max() < 24.0 or vm.sum() < 8: continue
                cx, cz = w[vm, 0].mean(), w[vm, 2].mean()
                if XGY_BOX[0] <= cx <= XGY_BOX[1] and XGY_BOX[2] <= cz <= XGY_BOX[3]: continue
                tall_mask |= vm
                comps_dark += 1
                if not backdrop and wy.max() >= 40.0:
                    sites.append(w[vm][wy >= 38.0])
            if tall_mask.any() and e is not None:
                du, dv, val = dark_point(e.schicht, e)
                if val > 8.0:
                    skipped_bright.append((inst.name, round(val, 1)))
                    continue
                vb3 = [k for k in vb_all if k.endswith("vb=3")]
                for k3 in vb3:
                    r3 = ar.find(k3)
                    p3 = gfx.GfxPuffer.aus_ressource(r3)
                    if p3.stride != 8 or p3.anzahl != len(pos): continue
                    uv = np.frombuffer(p3.daten, "<f2").reshape(-1, 4).copy()
                    uv[tall_mask, 2] = np.float16(du); uv[tall_mask, 3] = np.float16(dv)
                    gfx._puffer_setzen(r3, gfx.GfxPuffer(p3.art, p3.stride, p3.anzahl, p3.code, uv.tobytes()))
                    r3.update_hash()
                darkened.append((inst.name, int(tall_mask.sum()), round(float(w[tall_mask, 1].max()), 1), round(val, 2)))
                dark_vals.append(val)
    # ---- cluster tall tops into individual towers (XZ grid 14 m, union of touching cells), 4 roof corners each
    P = np.vstack(sites) if sites else np.zeros((0, 3))
    beacon_sites = []
    if len(P):
        cell = np.floor(P[:, [0, 2]] / 14.0).astype(np.int64)
        keys, inv = np.unique(cell, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        kid = {tuple(k): i for i, k in enumerate(keys)}
        par = list(range(len(keys)))
        def fnd(a):
            while par[a] != a:
                par[a] = par[par[a]]; a = par[a]
            return a
        for i, k in enumerate(keys):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    j = kid.get((k[0] + dx, k[1] + dz))
                    if j is not None:
                        a, b = fnd(i), fnd(j)
                        if a != b: par[a] = b
        root = np.array([fnd(inv[i]) for i in range(len(P))])
        for rt in np.unique(root):
            C = P[root == rt]
            ymax = C[:, 1].max()
            top = C[C[:, 1] >= ymax - 1.0]
            ext = np.ptp(top[:, 0]) + np.ptp(top[:, 2])
            if ext < 4.0 or ymax < 40.0: continue
            ctr = top.mean(axis=0)
            picks = []
            for d in (top[:, 0] + top[:, 2], top[:, 0] - top[:, 2], -top[:, 0] + top[:, 2], -top[:, 0] - top[:, 2]):
                pnt = top[int(np.argmax(d))]
                if all(np.linalg.norm(pnt[[0, 2]] - q[[0, 2]]) > 6.0 for q in picks):
                    picks.append(pnt)
            for pnt in picks:
                v = ctr[[0, 2]] - pnt[[0, 2]]; v = v / max(np.linalg.norm(v), 1e-6)
                beacon_sites.append((float(pnt[0] + 0.35 * v[0]), float(pnt[1] + 0.45), float(pnt[2] + 0.35 * v[1])))
    return {"objects_darkened": len(darkened), "components_darkened": comps_dark,
            "dark_texel_nits_max": round(max(dark_vals), 2) if dark_vals else None,
            "skipped_no_dark_texel": skipped_bright,
            "sample": darkened[:12]}, beacon_sites


# ---------------------------------------------------------------- 4) beacons
def add_beacons(ar, sites):
    lv = erp.ErpFile.open(LV_ERP)
    try:
        mat_raw = bytes(lv.find(FLASH_MAT).data())
        for u in (FLASH_TEX, FLASH_TEX + ".image"):
            s = lv.find(u)
            if ar.find(u) is None:
                nr = ar.add_resource(u, s.resource_type, [(f.name, bytes(f.read())) for f in s.fragments], unknown=s.unknown, flags=s.fragments[0].flags)
                for fi, f in enumerate(s.fragments):
                    nr.fragments[fi].flags = f.flags
                nr.update_hash()
    finally:
        lv.close()
    # aviation pattern: 32 frames x 64 px, 8 fps -> 4 s loop: flash frames 0-3 and 16-19 (0.5 s every 2 s)
    img = np.zeros((64, 2048, 4), np.uint8)
    img[..., :3] = (38, 2, 2); img[..., 3] = 255
    for fr in (0, 1, 2, 3, 16, 17, 18, 19):
        img[:, fr * 64:(fr + 1) * 64, :3] = (255, 26, 14)
    tex_rep = gts.textur_ersetzen(ar, FLASH_TEX + ".image", img)
    mat_new = patch_material_bytes(mat_raw, {"me_selfIlluminationLevel": (30000.0,), "me_playbackSpeed": (8.0,), "me_alphaThreshold": (0.0,)})

    mb = _r19_mb()
    for (x, y, z) in sites:
        mb.add_box(x, y, z, 0.45, 0.45, 0.45)
    uv = np.asarray(mb.uv, np.float32); uv[:, 0] = 0.5 / 32.0; uv[:, 1] = 0.5
    teil = models.Teil(name="beacons", material="mat_beacon", positionen=np.asarray(mb.v, np.float32),
                       normalen=np.asarray(mb.n, np.float32), uv0=uv, dreiecke=np.asarray(mb.f, np.uint32))
    solid = np.zeros((32, 32, 4), np.uint8); solid[..., 0] = 255; solid[..., 3] = 255
    mats = {"mat_beacon": models.QuellMaterial(name="mat_beacon", basisfarbe=(1.0, 0.1, 0.05, 1.0), bild_basisfarbe=solid,
                                                rauheit=0.4, metall=0.0, doppelseitig=False)}
    tmpl_opaque = next(r.data() for r in ar.resources if r.resource_type == "GfxMaterialRes" and r.identifier.endswith("sin_street_lamp_d_01.material"))
    conv = models.modell_umsetzen(models.Szene(teile=[teil], materialien=mats), BEACON, OBJECTS, tmpl_opaque, sichtweite_m=3000.0, streng=True)
    san = []
    nmat = 0
    for nr in conv.ressourcen:
        if nr.fragmente and nr.typ == "GfxMaterialRes":
            nr = _rep(nr, fragmente=[((b"temp" if nm == b"data" else nm), mat_new, fl, cp) for nm, d, fl, cp in nr.fragmente]); nmat += 1
        elif nr.fragmente:
            nr = _rep(nr, fragmente=[((b"temp" if nm == b"data" else nm), d, fl, cp) for nm, d, fl, cp in nr.fragmente])
        san.append(nr)
    assert nmat == 1
    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)
    name = f"dressing$umg_{BEACON}"
    add_dressing_instances_batch(ar, [(name, f"{OBJECTS}/idf/{BEACON}.idf?context=render", f"{OBJECTS}/idf/{BEACON}.emb?context=default", np.eye(4, dtype=np.float32))])
    return {"beacons": len(sites), "tris": len(mb.f), "texture": tex_rep["kennung"], "shader": "lights_animated (LV lights_flashing_b_01)"}


def _r19_mb():
    spec = importlib.util.spec_from_file_location("r19h", MAINT / "rc06_r19_step17_ui_night_race_floodlights_and_city_glow.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.MeshBuilder()


def build(variant_beams: bool):
    tag = "r35t" if variant_beams else "r35t-nb"
    ver = f"0.6.0-rc06-{tag}-beamlayer-towers-beacons-on-r35s-20261209"
    out_dir = CAND / f"rc06-{tag}-beamlayer-towers-beacons-on-r35s-20261209"
    out_erp = out_dir / "shantou_n_dev.erp"; out_zip = out_dir / f"shantou_n_dev_city_{ver}.zip"; cold = out_dir / f"{tag}-full-cold-verify.json"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in (out_erp, out_zip):
        if f.exists(): f.unlink()
    s0 = sha(SRC_ERP)
    ar = erp.ErpFile.open(SRC_ERP)
    rep = {}
    try:
        if variant_beams:
            rep["beams"] = add_beam_layer(ar)
        rep["fog_uplights"] = fog_and_uplights(ar)
        rep["towers"], sites = towers_dark_and_sites(ar)
        rep["beacons"] = add_beacons(ar, sites)
        print(tag, json.dumps(rep, ensure_ascii=False, default=str)[:3000])
        ar.write(out_erp)
    finally:
        ar.close()
    gc.collect()
    assert sha(SRC_ERP) == s0
    with zipfile.ZipFile(SRC_ZIP) as zin, zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(out_erp, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                o = json.loads(zin.read(info.filename).decode("utf-8")); o["version"] = ver
                zout.writestr(info.filename, json.dumps(o, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))
    proc = subprocess.run([sys.executable, "-c", R.COLD_VERIFY_R35R, str(SRC_ERP), str(SRC_ZIP), str(out_erp), str(out_zip), ver, str(cold)], capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-2000:]); print(proc.stderr[-4000:]); raise SystemExit(1)
    ar = erp.ErpFile.open(out_erp)
    try:
        lg = [i.name for i in pkg.lesen(ar.find(LGT_URI).data()).instanzen()]
        assert not any("AtmBeam" in n or "Jingang4" in n or "Tuodao" in n for n in lg)
        wl = pkg.lesen(ar.find(WEP_URI).data()).inhalt()["layers"]
        if variant_beams:
            ob = pkg.lesen(ar.find(OBJL_URI).data()).inhalt()["instances"]
            assert len(ob) == 648 and OBJL_URI in wl
            assert all(i["overrides"]["SpotLight"]["intensity"] == 50000.0 and i["overrides"]["SpotLight"]["enable_lighting"] == 0 for i in ob)
        else:
            assert ar.find(OBJL_URI) is None and OBJL_URI not in wl
        fog = pkg.lesen(ar.find(FOG_URI).data()).inhalt()["instances"][0]["overrides"]["Fog"]
        assert abs(fog["volumetric_spotlight_intensity"] - 0.42) < 1e-3
        assert ar.find(f"{OBJECTS}/idf/{BEACON}.idf?model") is not None
    finally:
        ar.close()
    j = json.loads(cold.read_text(encoding="utf-8")); j[tag] = rep
    cold.write_text(json.dumps(j, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"[{tag}] PASS sha={j['erp_sha256']} zip={out_zip}")
    return out_zip, out_erp, j["erp_sha256"]


if __name__ == "__main__":
    t0 = time.time()
    build(True)
    build(False)
    print(f"done {time.time()-t0:.0f}s")
