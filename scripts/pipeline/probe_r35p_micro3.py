"""Micro-probe 3:
1) Find the EXACT culprit of the pale-green/white rectangular flat squares along road edges (check road_markings quads + ALL layers near Haibin & Pit Entry + decals + TerrainRes por_line_a!).
2) Check exact LMLs for Diamond Bridge & Podium + Layer 3 BL occupancy.
3) Check building SRF textures & panel_sponsor_a_s.
4) Check F1Garage1..10 full 4x4 transforms & Official Singapore cutscene SpotLights & IBLs!
"""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image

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

print("=== 1) ROAD-EDGE SQUARES: INSPECT road_markings & ALL LAYER INSTANCES NEAR HAIBIN + PIT ENTRY ===")
# Save road_markings texture
r_rmt = ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_s06_road_markings_01_d.tif.image")
if r_rmt:
    im = gt.textur_bild(gfx.Textur.aus_ressource(r_rmt))
    im.save(PREV / "road_markings_01_d.png")
    print(f"  Saved road_markings_01_d.png ({im.size})")

# Check ALL meshes (including core/shared/pit/trackmarkup!) placed via RenderModel in ANY layer near X=[320..420],Z=[630..670] OR pit entry X=[-330..-240],Z=[520..580]
for r in ar.resources:
    if not r.identifier.endswith(".layer"):
        continue
    p = pkg.lesen(r.data())
    ins = p.feld(p.wurzel.ziel, "instances")
    if ins is None:
        continue
    hits_h = []
    hits_p = []
    for ref in ins.wert.ziel.werte:
        b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
        ov = p.feld(b, "overrides").wert.ziel
        pos = None; idf = None
        for f in ov.felder:
            k = p.wert(f.name)
            if k == "WorldObject" and f.wert.typ == 0x80:
                tf = p.feld(f.wert.ziel, "transform")
                if tf is not None:
                    m = p.wert(tf.wert)
                    pos = (float(m[12]), float(m[13]), float(m[14]))
            elif k == "RenderModel" and f.wert.typ == 0x80:
                for ff in f.wert.ziel.felder:
                    if p.wert(ff.name) in ("idf", "model", "mesh", "resource"):
                        idf = p.wert(ff.wert)
        if pos:
            x, y, z = pos
            if 320 <= x <= 420 and 630 <= z <= 670 and -1 <= y <= 1.5:
                hits_h.append((nm, tp, round(x,1), round(y,2), round(z,1)))
            if -330 <= x <= -240 and 525 <= z <= 580 and -1 <= y <= 1.5:
                hits_p.append((nm, tp, round(x,1), round(y,2), round(z,1)))
    if hits_h or hits_p:
        print(f"  LAYER {r.identifier.rsplit('/',1)[-1]:38s} haibin={len(hits_h):3d} pitent={len(hits_p):3d}")
        if hits_p:
            print(f"    pitent sample: {hits_p[:8]}")
        if hits_h and "crowd" not in r.identifier and "tree" not in r.identifier:
            print(f"    haibin sample: {hits_h[:8]}")

# Check road_markings quads in X=[320..420], Z=[630..670]: look for ~0.5-1.5m wide rectangular quads!
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s06_road_markings"
m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
# Check vertex buffers of road_markings for UV
for bi in range(4):
    rvb = ar.find(f"{base}.idf?lod=all&vb={bi}")
    if rvb:
        pf = gfx.GfxPuffer.aus_ressource(rvb)
        print(f"  road_markings vb={bi}: stride={pf.stride} count={len(pf.daten)//pf.stride}")

# Also check if there is ANY other mesh with "green" or "drain" or "square" or "pad" or "base" or "box" or "grid" or "pit" in IDF name
# Check ALL IDFs referenced in shantou_n_dev-track.layer / dressing.layer / trackmarkup.layer / core
print("\n=== 2) CHECK ALL UNIQUE TEMPLATES/MESHES IN trackmarkup & track & pitlane LAYERS ===")
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        ln = r.identifier.rsplit("/",1)[-1]
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        if ins is None: continue
        # Check for F1Garage or anything with green/marker/light/pad
        gar = []
        tps = {}
        for ref in ins.wert.ziel.werte:
            b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
            tps[tp] = tps.get(tp, 0) + 1
            if "f1garage" in nm.lower():
                ov = p.feld(b, "overrides").wert.ziel
                for f in ov.felder:
                    if p.wert(f.name) == "WorldObject" and f.wert.typ == 0x80:
                        m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                        gar.append((nm, [round(float(v),2) for v in m[12:15]], [round(float(v),3) for v in m[0:3]], [round(float(v),3) for v in m[8:11]]))
        if gar:
            print(f"  GARAGES in {ln} ({len(gar)}):")
            for g in gar:
                print(f"    {g}")
        if any(k in ln for k in ["trackmarkup", "pit", "spline", "mark", "decal", "anim", "garage", "grid"]):
            print(f"  LAYER {ln}: templates={tps}")

print("\n=== 3) CHECK ALL LMLs (Diamond Bridge, Chaoshan Podium, & Layer 3) ===")
# Check how LML resources are named in ERP
lml_res = [r for r in ar.resources if ".lml" in r.identifier]
print(f"  Total .lml resources: {len(lml_res)}, sample={lml_res[0].identifier if lml_res else None}")
for r in lml_res:
    if any(k in r.identifier.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
        lml = licht.Lml.aus_bytes(r.data())
        print(f"  TARGET LML {r.identifier.rsplit('/',1)[-1]}: schicht={lml.schicht} u={lml.u_versatz:.4f} v={lml.v_versatz:.4f} su={lml.u_skala:.4f} sv={lml.v_skala:.4f}")
l3 = []
for r in lml_res:
    lml = licht.Lml.aus_bytes(r.data())
    if lml.schicht == 3:
        l3.append((r.identifier.rsplit("/",1)[-1], lml.u_versatz, lml.v_versatz, lml.u_skala, lml.v_skala))
print(f"  Layer 3 LMLs ({len(l3)}):")
for nm, u, v, su, sv in sorted(l3, key=lambda x: (round(x[2],2), round(x[1],2))):
    print(f"    {nm:54s} u=[{u:.3f},{u+su:.3f}] v=[{v:.3f},{v+sv:.3f}]")

print("\n=== 4) BUILDING SRF TEXTURES & BARRIER SRF ===")
for suf in ["usr_rc04_ea_srf_tile.tif.image", "usr_rc04_ea_srf_metal.tif.image", "usr_rc04_ea_srf_glass.tif.image", "panel_sponsor_a_s.tif.image"]:
    r = next((x for x in ar.resources if x.identifier.endswith(suf)), None)
    if r:
        t = gfx.Textur.aus_ressource(r)
        arr = np.array(gt.textur_bild(t), dtype=np.float32)
        print(f"  {suf:34s} {t.breite}x{t.hoehe} fmt={t.format} mip_pfad={t.mip_pfad!r} mean={arr.mean(axis=(0,1)).round(1).tolist()} max={arr.max(axis=(0,1)).round(0).tolist()}")

# Check how many LightLayers/SpotLights exist in shantou_n_dev-lights.layer
r_lt = next(x for x in ar.resources if x.identifier.endswith("shantou_n_dev-lights.layer"))
p_lt = pkg.lesen(r_lt.data())
ins_lt = p_lt.feld(p_lt.wurzel.ziel, "instances").wert.ziel.werte
print(f"\n=== 5) SHANTOU LIGHTS LAYER ({len(ins_lt)} instances) ===")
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
            elif k in ("SpotLight", "WorldLightMap", "Skylight") and f.wert.typ == 0x80:
                info[k] = {p_lt.wert(ff.name): p_lt.wert(ff.wert) for ff in f.wert.ziel.felder}
        print(f"  [{tp:14s}] {nm:38s} pos={pos} {info}")

ar.close()

print("\n=== 6) OFFICIAL SINGAPORE CUTSCENE SPOTLIGHTS ===")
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
