"""Deep forensic probe 2 for r35q:
1) Item #1: Compare SG + ZV + ST animations.layer, podium.layer, lights.layer, lightprobes.layer, Skylight, and ALL RTT/tunnel references!
2) Item #2: Find all Haibin promenade / park grass meshes & materials + check Monza grass textures!
3) Item #3: Inspect SG_F1 animatedcharacters.layer PitWallCharacter + find Shantou pit_perch console positions!
4) Item #4: Inspect Shantou pit_complex garage interior ceiling Y + LML + SG garage lights!
5) Item #5: Check SG real building materials (stucco/concrete vs glass) to 100% prove G=Roughness vs Smoothness + check me_useCubemaps in ST!
6) Item #7: Inspect Pit Entry road guiding line geometry vs maintrack & pit_1!
7) Item #8: Inspect usr_rc23_xgy_signboards_{d,lm,s}.tif and save preview PNGs!
"""
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35q_audit")
PREV.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p2-safetycar-apron-on-r35p-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"
ZV = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\zandvoort\wep\zandvoort_common.erp"
MZ = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\monza\wep\monza_common.erp"

ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)
ar_sgf1 = erp.ErpFile.open(SG_F1)
ar_zv = erp.ErpFile.open(ZV)
ar_mz = erp.ErpFile.open(MZ)

print("=== 1) ITEM #1: RTT DRIVER PORTRAIT MECHANISM (SG vs ZV vs ST) ===")
for tag, ax in [("ST", ar_st), ("SG", ar_sg), ("ZV", ar_zv)]:
    anim_layers = [r for r in ax.resources if r.identifier.endswith(".layer") and ("anim" in r.identifier.lower() or "podium" in r.identifier.lower() or "rtt" in r.identifier.lower())]
    print(f"\n  [{tag}] anim/podium layers: {[r.identifier.rsplit('/',1)[-1] for r in anim_layers]}")
    for r in anim_layers:
        if "anim" in r.identifier.lower() and "char" not in r.identifier.lower():
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances")
            if ins is None: continue
            print(f"    LAYER {r.identifier.rsplit('/',1)[-1]} ({len(ins.wert.ziel.werte)}):")
            for ref in ins.wert.ziel.werte:
                b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
                ov = p.feld(b, "overrides").wert.ziel
                ex = {}
                for f in ov.felder:
                    k = p.wert(f.name)
                    if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                        if k == "WorldObject":
                            m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                            ex["pos"] = [round(float(m[12]),2), round(float(m[13]),2), round(float(m[14]),2)]
                        else:
                            ex[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
                print(f"      [{tp:20s}] {nm:42s} {ex}")

    # Check Skylight & LightProbes & IBL resources!
    r_lgt = next((r for r in ax.resources if r.identifier.endswith("-lights.layer")), None)
    if r_lgt:
        pl = pkg.lesen(r_lgt.data())
        for ref in pl.feld(pl.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel; tp = pl.wert(pl.feld(b,"template").wert)
            if tp in ("Skylight", "WorldLightMap"):
                ov = pl.feld(b, "overrides").wert.ziel
                ex = {pl.wert(f.name): {pl.wert(ff.name): pl.wert(ff.wert) for ff in f.wert.ziel.felder} for f in ov.felder if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi"}
                print(f"    [{tag} lights] {tp}: {ex}")
    r_pr = next((r for r in ax.resources if r.identifier.endswith("-lightprobes.layer")), None)
    if r_pr:
        pp = pkg.lesen(r_pr.data())
        ins_p = pp.feld(pp.wurzel.ziel, "instances").wert.ziel.werte
        env_maps = set()
        for ref in ins_p:
            ov = pp.feld(ref.ziel, "overrides").wert.ziel
            for f in ov.felder:
                if pp.wert(f.name) == "ImageBasedLight" and f.wert.typ == 0x80:
                    em = pp.feld(f.wert.ziel, "environment_map")
                    if em: env_maps.add(str(pp.wert(em.wert)))
        print(f"    [{tag} lightprobes] count={len(ins_p)} env_maps={list(env_maps)[:5]}")
    # Check if there are any cubemap / ibl / radiance / reflection textures or rtt resources!
    ibl_res = [r.identifier.rsplit("/",1)[-1] for r in ax.resources if any(k in r.identifier.lower() for k in ["ibl", "rtt", "tunnel", "sh_probe", "cubemap", "baked_maps"])]
    print(f"    [{tag} ibl/rtt/baked res]: {ibl_res[:15]}")

print("\n=== 2) ITEM #3: SG_F1 PitWallCharacter + SHANTOU PIT PERCH CONSOLES ===")
r_ac = ar_sgf1.find("eaid://environment_package/tracks/singapore/wep/singapore-animatedcharacters.layer")
if r_ac:
    pac = pkg.lesen(r_ac.data())
    ins = pac.feld(pac.wurzel.ziel, "instances").wert.ziel.werte
    print(f"  SG_F1 animatedcharacters.layer ({len(ins)}):")
    for ref in ins[:4]:
        b = ref.ziel; nm = pac.wert(pac.feld(b,"name").wert); tp = pac.wert(pac.feld(b,"template").wert)
        ov = pac.feld(b, "overrides").wert.ziel
        ex = {}
        for f in ov.felder:
            k = pac.wert(f.name)
            if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                if k == "WorldObject":
                    m = pac.wert(pac.feld(f.wert.ziel, "transform").wert)
                    ex["pos"] = [round(float(m[12]),2), round(float(m[13]),2), round(float(m[14]),2)]
                    ex["X"] = [round(float(v),3) for v in m[0:3]]
                    ex["Z"] = [round(float(v),3) for v in m[8:11]]
                else:
                    ex[k] = {pac.wert(ff.name): pac.wert(ff.wert) for ff in f.wert.ziel.felder}
        print(f"    [{tp}] {nm}: {ex}")

# Find Shantou pit_perch instances in dressing.layer!
p_dr = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
perches = []
for inst in p_dr.instanzen():
    mn = (inst.modell or "").lower()
    if any(k in mn or k in inst.name.lower() for k in ["perch", "pitwall", "pit_wall", "console", "gantry_pit"]):
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        perches.append((inst.name, mn.rsplit("/",1)[-1], M[3,:3].round(2).tolist(), M[2,:3].round(3).tolist()))
print(f"  Shantou pit_perch instances ({len(perches)}):")
for pr in perches[:15]:
    print("   ", pr)
# Check if shantou_n_dev has an animatedcharacters.layer!
st_ac = [r.identifier for r in ar_st.resources if "animatedchar" in r.identifier.lower()]
print(f"  Shantou animatedchar layers: {st_ac}")

print("\n=== 3) ITEM #4: SHANTOU PIT GARAGE INTERIOR CEILING HEIGHT & LIGHTS ===")
base_pit = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
m_pit = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base_pit}.idf?lod=0&mesh").data())
p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
# Check Y distribution right at F1Garage1 (-252.98, 568.91) and F1Garage5 (-200.71, 576.29) for Z in [Z_gar-4 .. Z_gar+12]!
for gname, gx, gz in [("F1Garage1", -252.98, 568.91), ("F1Garage5", -200.71, 576.29)]:
    sub = p_pit[(p_pit[:,0] >= gx - 4) & (p_pit[:,0] <= gx + 4) & (p_pit[:,2] >= gz - 2) & (p_pit[:,2] <= gz + 12)]
    # Bucket Y by 0.5m
    hist = {}
    for yv in sub[:, 1]:
        b = round(float(yv) * 2) / 2.0
        hist[b] = hist.get(b, 0) + 1
    print(f"  {gname} ({gx},{gz}) pit_complex verts={len(sub)} Y_hist={sorted(hist.items())[:18]}")
# Also check F1Garage1..12 local axes (`X` and `Z`) vs where our `Spot_R35P_Garage01..12_Ceiling` were placed!
p_v = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles.layer").data())
for inst in p_v.instanzen():
    if inst.name in ("VehiclePlacement$F1Garage1", "VehiclePlacement$F1Garage2", "VehiclePlacement$PitGarage1", "VehiclePlacement$PitBox1"):
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        print(f"  {inst.name:34s} pos={M[3,:3].round(2).tolist()} X={M[0,:3].round(3).tolist()} Z={M[2,:3].round(3).tolist()}")

print("\n=== 4) ITEM #5: PROVE G = ROUGHNESS vs SMOOTHNESS ON SG BUILDINGS & CHECK me_useCubemaps IN ST ===")
sg_bldgs = []
for r in ar_sg.resources:
    if r.resource_type == "GfxMaterialRes":
        rn = r.identifier.rsplit("/",1)[-1].lower()
        if any(k in rn for k in ["concrete", "stucco", "plaster", "brick", "wall", "glass", "window", "tower", "skyscraper", "mbs", "flyer", "esplanade"]):
            gm = gfx.Material.aus_bytes(r.data())
            sm = gm.texturen().get("me_surfaceMap", "")
            if sm and ar_sg.find(sm + ".image"):
                arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar_sg.find(sm + ".image"))), dtype=np.float32)
                k = gm.konstanten()
                sg_bldgs.append((rn, gm.shader.rsplit("/",1)[-1], arr[...,:3].mean(axis=(0,1)).round(1).tolist(), k.get("me_useCubemaps")))
                if len(sg_bldgs) >= 20: break
print("  Official Singapore concrete/wall vs glass/window surfaceMap meanRGB (R, G, B) & me_useCubemaps:")
for item in sg_bldgs:
    print("   ", item)

# Count me_useCubemaps=1 across Shantou object materials!
cube_on = 0; cube_off = 0
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes" and "/objects/materials/" in r.identifier:
        k = gfx.Material.aus_bytes(r.data()).konstanten()
        uc = k.get("me_useCubemaps")
        if uc and uc[0] != 0: cube_on += 1
        elif uc is not None: cube_off += 1
print(f"  Shantou object materials me_useCubemaps: ON={cube_on}, OFF={cube_off}")

print("\n=== 5) ITEM #2: ALL HAIBIN PROMENADE & MAP GRASS MATERIALS + MONZA CORE GRASS ===")
# Find all materials with green diffuse (G > R+12 and G > B+12) in Shantou objects/materials!
st_green = []
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes" and ("/objects/materials/" in r.identifier or "/terrain/materials/" in r.identifier):
        gm = gfx.Material.aus_bytes(r.data())
        dm = gm.texturen().get("me_diffuseMap") or gm.texturen().get("me_layer1_albedoMap") or ""
        if dm and ar_st.find(dm + ".image"):
            t = gfx.Textur.aus_ressource(ar_st.find(dm + ".image"))
            arr = np.array(gt.textur_bild(t), dtype=np.float32)
            rgb = arr[..., :3].mean(axis=(0, 1))
            if rgb[1] > rgb[0] + 10 and rgb[1] > rgb[2] + 10 and "barrier" not in r.identifier and "tree" not in r.identifier and "bush" not in r.identifier and "sign" not in r.identifier and "banner" not in r.identifier and "gantry" not in r.identifier:
                st_green.append((r.identifier.rsplit("/",1)[-1], dm.rsplit("/",1)[-1], f"{t.breite}x{t.hoehe}", rgb.round(0).tolist()))
print(f"  Shantou green ground/grass materials ({len(st_green)}):")
for g in st_green[:25]:
    print("   ", g)

# Check Monza core_grass textures availability & size!
for fn in ["core_grass_a_02_dh.tif", "core_grass_a_03_dh.tif", "core_grass_a_04_dh.tif", "core_dirt_a_01_dh.tif", "mza_grs_wsm_a_d.tif", "mza_grs_wsm_b_d.tif"]:
    rm = next((r for r in ar_mz.resources if r.identifier.endswith(fn + ".image")), None)
    rs = next((r for r in ar_st.resources if r.identifier.endswith(fn + ".image")), None)
    if rm:
        tm = gfx.Textur.aus_ressource(rm)
        print(f"  Monza {fn:26s} {tm.breite}x{tm.hoehe} fmt={tm.format} ext={tm.extern_pfad is not None} in_shantou={rs is not None}")

print("\n=== 6) ITEM #7: PIT ENTRY GUIDING LINE GEOMETRY ===")
for nm in ["usr_rc05_pit_entry_kit", "usr_rc22_pit_entry_wall", "usr_rc03_s01_pit_markings"]:
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
    m = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base}.idf?lod=0&mesh").data())
    p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib = gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base}.idf?lod=all&ib=0")).indizes()
    print(f"  MESH {nm}: slots={m.materialnamen}")
    for z in m.zeichnungen:
        tn = m.teilnetze[z.teilnetz]
        pts = p0[np.unique(ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)]
        print(f"    slot={m.materialnamen[tn.material]} tris={z.index_anzahl//3} X=[{pts[:,0].min():.1f},{pts[:,0].max():.1f}] Y=[{pts[:,1].min():.3f},{pts[:,1].max():.3f}] Z=[{pts[:,2].min():.1f},{pts[:,2].max():.1f}]")

print("\n=== 7) ITEM #8: SAVE XGY SIGNBOARDS TEXTURE PREVIEWS ===")
for fn in ["usr_rc23_xgy_signboards_d.tif.image", "usr_rc23_xgy_signboards_lm.tif.image", "usr_rc23_xgy_signboards_s.tif.image"]:
    ri = ar_st.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{fn}")
    if ri:
        t = gfx.Textur.aus_ressource(ri)
        im = gt.textur_bild(t)
        im.save(PREV / fn.replace(".tif.image", ".png"))
        arr = np.array(im, dtype=np.float32)
        print(f"  Saved {fn} ({t.breite}x{t.hoehe} ext={t.extern_pfad is not None} meanRGB={arr[...,:3].mean(axis=(0,1)).round(1).tolist()})")

ar_st.close(); ar_sg.close(); ar_sgf1.close(); ar_zv.close(); ar_mz.close()
