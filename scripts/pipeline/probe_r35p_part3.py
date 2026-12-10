"""Forensic Probe Part 3 for r35p:
1) Compare `world_space_light_map_d.dds` (Shantou vs Official Singapore) & sample at Podium, Garages, RTT Portrait!
2) Find the EXACT object/mesh/light causing the bright pale-green/white rectangles on the road edge (Figs 2/3/4)!
3) Inspect `usr_rc03_s03_chaoshan_podium` & `usr_swatow_boai_haibin_footbridge_r27` materials + LML + `race_day_podium_a`!
4) Inspect exact 3D XZ layout of `usr_rc03_s01_pit_complex` + `F1Garage1..10` vs the intruding `602` `msc` barrier tris!
"""
import sys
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
ar_st = erp.ErpFile.open(ST); ar_sg = erp.ErpFile.open(SG)

print("=== 1) WORLD_SPACE_LIGHT_MAP_D.DDS (SHANTOU vs SINGAPORE) ===")
for tag, ar, uri, bounds in [
    ("ST_WSLM", ar_st, "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds.image", (-800.0, 900.0, -850.0, 850.0)),
    ("SG_WSLM", ar_sg, "eaid://environment_package/tracks/singapore/terrain/textures/world_space_light_map_d.dds.image", (-860.9, 792.2, -583.3, 511.7)),
]:
    r = ar.find(uri)
    t = gfx.Textur.aus_ressource(r)
    img = gt.textur_bild(t)
    arr = np.array(img, dtype=np.float32)
    print(f"  {tag}: {t.breite}x{t.hoehe} fmt={t.format} ext={len(t.extern_mips)} mean={arr.mean(axis=(0,1)).round(1).tolist()} max={arr.max(axis=(0,1)).round(0).tolist()}")
    img.resize((512, 512)).save(PREV / f"{tag}.png")
    if tag == "ST_WSLM":
        x0, x1, z0, z1 = bounds
        for nm, wx, wz in [("Start_300_645", 300, 645), ("Podium_306_668", 306, 668), ("ParcFerme_307_661", 307, 661), ("Garage1_-253_569", -253, 569), ("Garage5_-200_576", -200, 576), ("RTT_old_-33_130", -33, 130)]:
            u = (wx - x0) / (x1 - x0); v = (wz - z0) / (z1 - z0)
            ix = min(t.breite-1, max(0, int(u * t.breite)))
            iy1 = min(t.hoehe-1, max(0, int(v * t.hoehe)))
            iy2 = min(t.hoehe-1, max(0, int((1.0 - v) * t.hoehe)))
            print(f"    {nm:18s}: v_top={arr[iy1, ix, :3].round(0).tolist()}  v_flip={arr[iy2, ix, :3].round(0).tolist()}")

print("\n=== 2) FIND BRIGHT GREEN/WHITE RECTANGLES ALONG ROAD EDGE (FIGS 2/3/4) ===")
# Check EVERY world-baked dressing object (`pos=[0,0,0]`) AND check `Spot_Circuit_001` params AND check `por_line_a` / `usr_*` meshes with vertices near Start [300..420, Y in [-0.2..0.4], Z in [620..680]]!
p_d = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
for inst in p_d.instanzen():
    mn = (inst.modell or "")
    if not mn: continue
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    # Check world-origin meshes OR meshes near Start [300..420, 620..680]
    tx, ty, tz = M[3, 0], M[3, 1], M[3, 2]
    if not ((abs(tx) < 1.0 and abs(tz) < 1.0) or (260 <= tx <= 460 and 600 <= tz <= 700)):
        continue
    if any(k in mn.lower() for k in ("tree","oak","palm","plane","bush","crowd","stand","building","facade","b2","oldtown","haibin","southshore","skyline","jinfeng","smallpark","minzu","handi","fuping","yuemei")):
        continue
    base = mn.split("?")[0].replace(".idf", "")
    r_vb0 = ar_st.find(f"{base}.idf?lod=all&vb=0")
    if not r_vb0: continue
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, "<f4").reshape(-1, 3)
    wp = pos.astype(np.float64) @ M[:3, :3] + M[3, :3]
    in_road = (wp[:, 0] >= 280) & (wp[:, 0] <= 420) & (wp[:, 2] >= 625) & (wp[:, 2] <= 670) & (wp[:, 1] >= -0.2) & (wp[:, 1] <= 0.35)
    if np.any(in_road):
        pts = wp[in_road]
        print(f"  ROAD-LEVEL MESH: {mn.rsplit('/',1)[-1]:52s} verts={int(np.sum(in_road)):5d} Y=[{pts[:,1].min():.3f}..{pts[:,1].max():.3f}] X=[{pts[:,0].min():.1f}..{pts[:,0].max():.1f}] Z=[{pts[:,2].min():.1f}..{pts[:,2].max():.1f}]")

# Also dump `Lights$Spot_Circuit_001`!
p_l = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer").data())
for ref in p_l.feld(p_l.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel; nm = p_l.wert(p_l.feld(b, "name").wert)
    if nm == "Lights$Spot_Circuit_001":
        ov = p_l.feld(b, "overrides").wert.ziel
        sl = p_l.feld(ov, "SpotLight").wert.ziel
        print("  Spot_Circuit_001:", {p_l.wert(f.name): p_l.wert(f.wert) for f in sl.felder})

print("\n=== 3) PODIUM (`usr_rc03_s03_chaoshan_podium` & `race_day_podium_a`) & DIAMOND BRIDGE MATERIALS ===")
for base_nm in ["usr_rc03_s03_chaoshan_podium", "usr_swatow_boai_haibin_footbridge_r27", "usr_rc03_s01_pit_complex"]:
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{base_nm}"
    r_emb = ar_st.find(f"{base}.emb?context=default")
    r_m0 = ar_st.find(f"{base}.idf?lod=0&mesh")
    if r_m0:
        m = gfx.GfxMesh.aus_bytes(r_m0.data())
        print(f"  {base_nm}: slots={m.materialnamen}")
        import re
        if r_emb:
            mats = [s.decode("ascii") for s in re.findall(rb"eaid://[a-zA-Z0-9_/:.?-]+?\.material", r_emb.data())]
            for sm in mats[:25]:
                rm = ar_st.find(sm)
                if rm:
                    gm = gfx.Material.aus_bytes(rm.data())
                    k = gm.konstanten()
                    print(f"    {sm.rsplit('/',1)[-1]:44s} sh={gm.shader.rsplit('/',1)[-1]:28s} tint={k.get('me_diffuseTint')} si={k.get('me_selfIlluminationLevel')} glow={k.get('me_glowLevel')} surf={gm.texturen().get('me_surfaceMap','').rsplit('/',1)[-1]}")

print("\n=== 4) EXACT PIT COMPLEX & GARAGE 1..10 vs INTRUDING MSC BARRIER Z-PROFILE ===")
# Check `usr_rc03_s01_pit_complex` bbox and `F1Garage` axes!
r_v = ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles.layer")
pv = pkg.lesen(r_v.data())
for ref in pv.feld(pv.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel
    if pv.wert(pv.feld(b, "template").wert) == "F1Garage":
        nm = pv.wert(pv.feld(b, "name").wert)
        wo = pv.feld(pv.feld(b, "overrides").wert.ziel, "WorldObject").wert.ziel
        mat = np.array(pv.wert(pv.feld(wo, "transform").wert), dtype=np.float64).reshape(4, 4)
        if nm.endswith("1") or nm.endswith("2") or nm.endswith("10"):
            print(f"  {nm:28s} pos={mat[3,:3].round(2).tolist()} fwd_Z={mat[2,:3].round(3).tolist()} right_X={mat[0,:3].round(3).tolist()}")

# Check pit complex mesh bbox
p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
print(f"  usr_rc03_s01_pit_complex bbox: min={p_pit.min(0).round(2).tolist()} max={p_pit.max(0).round(2).tolist()}")
ar_st.close(); ar_sg.close()
