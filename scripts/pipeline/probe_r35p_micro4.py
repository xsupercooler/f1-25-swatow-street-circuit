"""Micro-probe 4:
1) Find the EXACT mesh + material producing the pale-green flat rectangles on the asphalt (check pit entry red/white blocks vicinity + road_markings_01_d + ALL pale-green materials/textures + usr_rc23_sin_rig / usr_rc19_fl_sg_a!).
2) Complete LML check (find real LML suffix!), building SRF stats, Shantou lights.layer, and Official Singapore cutscene SpotLights!
"""
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p_audit")
PREV.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"

ar = erp.ErpFile.open(ST)

print("=== 1) HUNT FOR PALE-GREEN FLAT SQUARES ON ROAD ===")
# A) Check ALL materials with green-ish or light-green diffuse OR glow OR strange shader
green_mats = []
for r in ar.resources:
    if r.resource_type == "GfxMaterial" and "shantou_n_dev" in r.identifier:
        gm = gfx.Material.aus_bytes(r.data())
        texs = gm.texturen()
        dm = texs.get("me_diffuseMap") or texs.get("me_albedoMap") or ""
        if dm and ar.find(dm + ".image"):
            t = gfx.Textur.aus_ressource(ar.find(dm + ".image"))
            if t.breite <= 1024:
                arr = np.array(gt.textur_bild(t), dtype=np.float32)
                a = arr[..., 3] if arr.shape[2] == 4 else np.full(arr.shape[:2], 255.0)
                m = a > 100
                if m.any():
                    rgb = arr[..., :3][m].mean(axis=0)
                    # Pale green or bright mint: G > 170 and G > R+10 and G > B+10
                    if rgb[1] > 165 and rgb[1] > rgb[0] + 10 and rgb[1] > rgb[2] + 10:
                        green_mats.append((r.identifier.rsplit("/",1)[-1], dm.rsplit("/",1)[-1], rgb.round(0).tolist()))
print(f"  Pale-green materials ({len(green_mats)}):")
for gm_info in green_mats[:20]:
    print(f"    {gm_info}")

# B) Check ALL meshes placed near the pit entry divider (remember pit entry is around X=[-400..-240], Z=[520..580] OR near where the pit_entry gantry sits!)
print("\n  --- Locate PIT ENTRY gantry & red/white pit entry wall ---")
for r in ar.resources:
    if "pit_entry" in r.identifier.lower() or "pitentry" in r.identifier.lower() or "divider" in r.identifier.lower():
        print(f"    RES [{r.resource_type}] {r.identifier}")

# Check ALL meshes in dressing.layer whose position is near pit_entry or has 'light' / 'rig' / 'lamp' / 'drain' / 'box' / 'marker'
r_dr = next(x for x in ar.resources if x.identifier.endswith("shantou_n_dev-dressing.layer"))
p_dr = pkg.lesen(r_dr.data())
ins_dr = p_dr.feld(p_dr.wurzel.ziel, "instances").wert.ziel.werte
by_idf = {}
for ref in ins_dr:
    b = ref.ziel; nm = p_dr.wert(p_dr.feld(b,"name").wert)
    ov = p_dr.feld(b, "overrides").wert.ziel
    idf = None; pos = None
    for f in ov.felder:
        k = p_dr.wert(f.name)
        if k == "WorldObject" and f.wert.typ == 0x80:
            tf = p_dr.feld(f.wert.ziel, "transform")
            if tf: m = p_dr.wert(tf.wert); pos = (float(m[12]), float(m[13]), float(m[14]))
        elif k == "RenderModel" and f.wert.typ == 0x80:
            for ff in f.wert.ziel.felder:
                v = p_dr.wert(ff.wert)
                if isinstance(v, str) and ".idf" in v: idf = v.rsplit("/",1)[-1]
    if idf:
        by_idf.setdefault(idf, []).append((nm, pos))

print("  Repeated dressing IDFs (count >= 15):")
for idf, lst in sorted(by_idf.items(), key=lambda x: -len(x[1])):
    if len(lst) >= 15:
        print(f"    {idf:48s} count={len(lst):4d} sample_pos={[round(v,1) for v in lst[0][1]] if lst[0][1] else None}")

# C) Check usr_rc03_s06_road_markings actual diffuse map + vertices near X=[-330..-240], Z=[520..580] AND X=[340..400], Z=[630..670]
rm_mat = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_s06_road_markings_01.material").data())
print("\n  usr_rc03_s06_road_markings_01.material:")
print("    tex:", rm_mat.texturen())
dm_rm = rm_mat.texturen().get("me_diffuseMap", "")
if dm_rm and ar.find(dm_rm + ".image"):
    im = gt.textur_bild(gfx.Textur.aus_ressource(ar.find(dm_rm + ".image")))
    im.save(PREV / "road_markings_01_d.png")
    print(f"    Saved road_markings_01_d.png ({im.size})")

# D) Check ALL TerrainRes materials & check por_line_a.material!
pl_r = next((x for x in ar.resources if x.identifier.endswith("por_line_a.material")), None)
if pl_r:
    pm = gfx.Material.aus_bytes(pl_r.data())
    print("\n  por_line_a.material:", pm.texturen(), pm.konstanten())

# E) Check what's inside shantou_n_dev-scene.layer or ANY OTHER layer with >= 20 instances!
print("\n  --- ALL layers with >= 10 instances ---")
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        if ins and len(ins.wert.ziel.werte) >= 10:
            tps = {}
            for ref in ins.wert.ziel.werte:
                tp = p.wert(p.feld(ref.ziel, "template").wert)
                tps[tp] = tps.get(tp, 0) + 1
            print(f"    {r.identifier.rsplit('/',1)[-1]:44s} n={len(ins.wert.ziel.werte):5d} tps={tps}")

print("\n=== 2) CHECK LML RESOURCE TYPE / SUFFIX ===")
lml_all = [r for r in ar.resources if r.resource_type == "LightMapLayout" or "lml" in r.identifier.lower() or "lightmap" in r.identifier.lower()]
print(f"  LightMap-related resources ({len(lml_all)}):")
for r in lml_all[:15]:
    print(f"    [{r.resource_type}] {r.identifier}")
# Inspect LML entries for footbridge, chaoshan_podium, and Layer 3!
r_lml_res = next((r for r in ar.resources if r.resource_type == "LightMapLayout"), None)
if r_lml_res:
    lml_doc = licht.Lml.aus_bytes(r_lml_res.data())
    print(f"  LML doc type={type(lml_doc)} dir={[a for a in dir(lml_doc) if not a.startswith('_')]}")
    if hasattr(lml_doc, "eintraege"):
        print(f"  LML entries={len(lml_doc.eintraege)}")
        for k, v in lml_doc.eintraege.items() if isinstance(lml_doc.eintraege, dict) else enumerate(lml_doc.eintraege):
            s = str(k) + " " + str(v)
            if any(w in s.lower() for w in ["footbridge", "chaoshan_podium", "boai"]):
                print(f"    TARGET: {k} -> {v}")
        # Layer 3 entries
        l3 = []
        items = lml_doc.eintraege.items() if isinstance(lml_doc.eintraege, dict) else [(getattr(e,"name",str(i)), e) for i,e in enumerate(lml_doc.eintraege)]
        for k, v in items:
            if getattr(v, "schicht", -1) == 3:
                l3.append((k, v))
        print(f"  Layer 3 entries ({len(l3)}):")
        for k, v in l3[:30]:
            print(f"    {k} -> {v}")

print("\n=== 3) BUILDING SRF TEXTURES & BARRIER SRF ===")
for suf in ["usr_rc04_ea_srf_tile.tif.image", "usr_rc04_ea_srf_metal.tif.image", "usr_rc04_ea_srf_glass.tif.image", "panel_sponsor_a_s.tif.image"]:
    r = next((x for x in ar.resources if x.identifier.endswith(suf)), None)
    if r:
        t = gfx.Textur.aus_ressource(r)
        arr = np.array(gt.textur_bild(t), dtype=np.float32)
        print(f"  {suf:34s} {t.breite}x{t.hoehe} fmt={t.format} mips={t.mip_stufen if hasattr(t,'mip_stufen') else '?'} attrs={[a for a in dir(t) if not a.startswith('_')]} mean={arr.mean(axis=(0,1)).round(1).tolist()} max={arr.max(axis=(0,1)).round(0).tolist()}")

print("\n=== 4) SHANTOU LIGHTS LAYER (non-R35N) ===")
r_lt = next(x for x in ar.resources if x.identifier.endswith("shantou_n_dev-lights.layer"))
p_lt = pkg.lesen(r_lt.data())
ins_lt = p_lt.feld(p_lt.wurzel.ziel, "instances").wert.ziel.werte
print(f"  Total instances: {len(ins_lt)}")
for ref in ins_lt:
    b = ref.ziel; nm = p_lt.wert(p_lt.feld(b,"name").wert); tp = p_lt.wert(p_lt.feld(b,"template").wert)
    if not nm.startswith("Lights$R35N_"):
        ov = p_lt.feld(b, "overrides").wert.ziel
        pos = None; info = {}
        for f in ov.felder:
            k = p_lt.wert(f.name)
            if k == "WorldObject" and f.wert.typ == 0x80:
                m = p_lt.wert(p_lt.feld(f.wert.ziel, "transform").wert)
                pos = [round(float(m[12]),1), round(float(m[13]),1), round(float(m[14]),1)]
            elif k in ("SpotLight", "WorldLightMap", "Skylight", "Fog") and f.wert.typ == 0x80:
                info[k] = {p_lt.wert(ff.name): p_lt.wert(ff.wert) for ff in f.wert.ziel.felder}
        print(f"  [{tp:14s}] {nm:36s} pos={pos} {info}")

ar.close()

print("\n=== 5) OFFICIAL SINGAPORE CUTSCENE SPOTLIGHTS ===")
for path in [SG, SG_F1]:
    sga = erp.ErpFile.open(path)
    print(f"  --- {Path(path).name} ---")
    for r in sga.resources:
        if r.identifier.endswith(".layer") and any(k in r.identifier.lower() for k in ["light", "podium", "anim", "garage", "pit"]):
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances")
            if ins is None: continue
            spots = []
            for ref in ins.wert.ziel.werte:
                b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
                if tp == "SpotLight":
                    on = nm.lower()
                    if any(k in on for k in ["podium", "garage", "pit", "key", "fill", "rim", "rtt", "tunnel", "parfer", "anim", "grid", "celebrat", "trophy"]):
                        ov = p.feld(b, "overrides").wert.ziel
                        pos = None; sl = {}
                        for f in ov.felder:
                            k = p.wert(f.name)
                            if k == "WorldObject" and f.wert.typ == 0x80:
                                m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                                pos = [round(float(m[12]),1), round(float(m[13]),1), round(float(m[14]),1)]
                            elif k == "SpotLight" and f.wert.typ == 0x80:
                                sl = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
                        spots.append((nm, pos, sl.get("intensity"), sl.get("cutoff"), sl.get("falloff_angle"), sl.get("cutoff_angle"), sl.get("colour"), sl.get("enable_diffuse_dynamic"), sl.get("enable_diffuse_static")))
            if spots:
                print(f"    LAYER {r.identifier.rsplit('/',1)[-1]} ({len(spots)} spots):")
                for sp in spots[:20]:
                    print(f"      {sp}")
    sga.close()
