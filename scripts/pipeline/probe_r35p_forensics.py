"""Comprehensive forensic audit for r35p comparing Shantou r35n3 vs Official F1 25 Singapore."""
import sys, json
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
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"

ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)
ar_f1 = erp.ErpFile.open(SG_F1)

print("=== 1) ASPHALT TEXTURES DIAGNOSTIC & PREVIEW ===")
asph_uris = [
    ("st_asphalt_d", "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_rc04_ea_asphalt_d.tif.image"),
    ("st_asphalt_s", "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_rc04_ea_asphalt_s.tif.image"),
    ("st_macro_m",   "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/por_terrain_a_01_m.tif.image"),
    ("st_trackinfo", "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/por_trackinfo_a_01_inf.tif.image"),
]
for tag, uri in asph_uris:
    r = ar_st.find(uri)
    if r:
        t = gfx.Textur.aus_ressource(r)
        img = gt.textur_bild(t)
        arr = np.array(img, dtype=np.float32)
        print(f"  {tag:14s}: {t.breite}x{t.hoehe} fmt={t.format} ext={len(t.extern_mips)} mean={arr.mean(axis=(0,1)).round(1).tolist()} std={arr.std(axis=(0,1)).round(1).tolist()}")
        img.resize((512, 512)).save(PREV / f"{tag}.png")

# Also check SG sin_macro_a_01_m.tif.image and sin_trackinfo_a_01_inf.tif.image!
for tag, uri in [
    ("sg_macro_m",   "eaid://environment_package/tracks/singapore/terrain/textures/sin_macro_a_01_m.tif.image"),
    ("sg_trackinfo", "eaid://environment_package/tracks/singapore/terrain/textures/sin_trackinfo_a_01_inf.tif.image"),
]:
    r = ar_sg.find(uri)
    if r:
        t = gfx.Textur.aus_ressource(r)
        img = gt.textur_bild(t)
        arr = np.array(img, dtype=np.float32)
        print(f"  {tag:14s}: {t.breite}x{t.hoehe} fmt={t.format} ext={len(t.extern_mips)} mean={arr.mean(axis=(0,1)).round(1).tolist()} std={arr.std(axis=(0,1)).round(1).tolist()}")
        img.resize((512, 512)).save(PREV / f"{tag}.png")

print("\n=== 2) BUILDING SURFACE MAPS (WHY SHINY/SPECULAR?) ===")
surf_stats = {}
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes" and "/objects/materials/usr_" in r.identifier.lower():
        m = gfx.Material.aus_bytes(r.data())
        sm = m.texturen().get("me_surfaceMap", "")
        if sm:
            surf_stats[sm] = surf_stats.get(sm, 0) + 1
print("  Top 15 surface maps used by usr_* objects:")
for sm, cnt in sorted(surf_stats.items(), key=lambda x: -x[1])[:15]:
    r_im = ar_st.find(sm + ".image")
    if r_im:
        t = gfx.Textur.aus_ressource(r_im)
        arr = np.array(gt.textur_bild(t), dtype=np.float32)[:, :, :3]
        print(f"    {cnt:4d}x  {sm.rsplit('/',1)[-1]:38s} meanRGB={arr.mean(axis=(0,1)).round(1).tolist()} maxG={arr[:,:,1].max():.0f}")
    else:
        print(f"    {cnt:4d}x  {sm.rsplit('/',1)[-1]:38s} (external/shared)")

print("\n=== 3) BRIGHT GREEN/WHITE ROAD-EDGE SQUARES (START STRAIGHT & SECTOR 2) ===")
# Check ALL dressing instances & TerrainRes materials near Start straight [200..450, Z~600..700]
p_d = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
near_start_models = {}
for inst in p_d.instanzen():
    x, y, z = inst.matrix[12], inst.matrix[13], inst.matrix[14]
    if 150 <= x <= 550 and 580 <= z <= 730:
        mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
        near_start_models.setdefault(mn, []).append((round(x,1), round(y,2), round(z,1)))
for mn, pts in sorted(near_start_models.items()):
    if len(pts) >= 2 or any(k in mn.lower() for k in ("grid","light","lamp","pit","garage","podium","marker","box","decal","msc","wall","barrier","line","curb","kerb","panel","sign")):
        print(f"  START_AREA {len(pts):3d}x {mn:48s} sample={pts[:3]}")

# Check TerrainRes material names!
tr = gfx.Terrain.aus_bytes(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
print("  TerrainRes materials containing line/grid/paint/decal/mark/curb/kerb/pit:")
for i, mn in enumerate(tr.materialien):
    if any(k in mn.lower() for k in ("line","grid","paint","decal","mark","curb","kerb","pit","light","white","yellow","green","box")):
        print(f"    [{i:2d}] {mn.rsplit('/',1)[-1]}")

print("\n=== 4) GARAGE / PODIUM / PIT BUILDING & INTRUDING MSC WALL ===")
for inst in p_d.instanzen():
    mn = (inst.modell or "").lower()
    if any(k in mn for k in ("garage","pit_build","pitbuild","paddock","podium","msc","pit_wall","pitwall","scrut","race_day")):
        print(f"  PIT/POD: {inst.modell.rsplit('/',1)[-1]:52s} pos={[round(inst.matrix[12],1), round(inst.matrix[13],1), round(inst.matrix[14],1)]}")

print("\n=== 5) ALL WOInstances LAYERS IN SHANTOU vs OFFICIAL SINGAPORE (LIGHTS, PROBES, CUTSCENES, PORTRAITS!) ===")
for ar_x, tag in [(ar_st, "SHANTOU"), (ar_sg, "SG_COMMON"), (ar_f1, "SG_F1")]:
    print(f"  --- {tag} ---")
    for r in ar_x.resources:
        if r.resource_type == "WOInstances":
            p = pkg.lesen(r.data())
            insts = p.feld(p.wurzel.ziel, "instances").wert.ziel.werte
            tpls = {}
            for ref in insts:
                tp = p.wert(p.feld(ref.ziel, "template").wert)
                tpls[tp] = tpls.get(tp, 0) + 1
            if any(k in str(tpls).lower() for k in ("light","probe","fog","sky","cam","podium","garage","char","driver")) or "light" in r.identifier.lower() or "podium" in r.identifier.lower() or "garage" in r.identifier.lower():
                print(f"    {r.identifier.rsplit('/',1)[-1]:40s} total={len(insts):4d} tpls={tpls}")

ar_st.close(); ar_sg.close(); ar_f1.close()
