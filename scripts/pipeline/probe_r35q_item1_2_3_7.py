"""Targeted forensic probe for Items #1 (RTT black driver silhouettes), #2 (Haibin/Map Grass vs Monza),
#3 (Pit Wall Consoles + PitWallCharacter layer wiring), #7 (Pit Entry Guiding Line), and #8 (XGY Signboards textures)."""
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
ar_zv = erp.ErpFile.open(ZV)
ar_mz = erp.ErpFile.open(MZ)

print("=== 1) ITEM #1: WHY ARE DRIVERS PITCH-BLACK SILHOUETTES? (SG vs ZV vs ST) ===")
# Check ALL non-mesh/non-tex resources in SG vs ST (especially .ibl, .xml, .bxml, .lighting, .tod, .scenario, .layer!)
for tag, ax in [("ST", ar_st), ("SG", ar_sg), ("ZV", ar_zv)]:
    rtypes = {}
    for r in ax.resources:
        rtypes[r.resource_type] = rtypes.get(r.resource_type, 0) + 1
    print(f"  [{tag}] non-gfx types:", {k:v for k,v in sorted(rtypes.items()) if not k.startswith("Gfx") and k != "ModelProxyRes"})
    # Check ALL resources with rtt, tunnel, driver, portrait, ibl, tod, lighting, env, reflection, sky, probe in identifier!
    hits = [f"[{r.resource_type}] {r.identifier.rsplit('/',1)[-1]}" for r in ax.resources
            if any(w in r.identifier.lower() for w in ["rtt", "ibl", "lighting", "tod", "sky", "envmap", "cubemap", "probe", "podium.layer", "animations.layer"])
            and not r.identifier.endswith((".idf?lod=all&vb=0",".idf?lod=all&vb=1",".idf?lod=all&vb=2",".idf?lod=all&vb=3",".idf?lod=all&ib=0",".idf?lod=0&mesh",".idf?model",".idf?render"))]
    print(f"  [{tag}] lighting/ibl/rtt/sky ({len(hits)}): {hits[:25]}")

# ALSO check config_diffuse_2019.ibl & config_specular_2019.ibl byte sizes & contents in ST vs SG vs ZV!
for fn in ["config_diffuse_2019.ibl", "config_specular_2019.ibl"]:
    for tag, ax in [("ST", ar_st), ("SG", ar_sg), ("ZV", ar_zv)]:
        r = next((x for x in ax.resources if x.identifier.endswith(fn)), None)
        if r:
            d = r.data()
            print(f"  [{tag}] {fn}: len={len(d)} head={d[:32].hex()}")
        else:
            print(f"  [{tag}] {fn}: MISSING!")

# ALSO check shantou_n_dev-podium.layer vs singapore-podium.layer FULL transform of rtt_placement & tunnel_rtt_Driver_Default_Head!
print("\n  --- Compare SG vs ST rtt_placement & tunnel_rtt_Driver_Default_Head relative offset & rotation ---")
for tag, ax, suf in [("ST", ar_st, "shantou_n_dev-podium.layer"), ("SG", ar_sg, "singapore-podium.layer"), ("ZV", ar_zv, "zandvoort-podium.layer")]:
    p = pkg.lesen(next(r for r in ax.resources if r.identifier.endswith(suf)).data())
    mats = {}
    for inst in p.instanzen():
        sn = inst.name.split("$")[-1]
        if sn in ("podium_placement", "tunnel_placement", "rtt_placement", "tunnel_rtt_Driver_Default_Head"):
            mats[sn] = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    print(f"  [{tag}] podium={mats['podium_placement'][3,:3].round(2).tolist()} rtt={mats['rtt_placement'][3,:3].round(2).tolist()} cam={mats['tunnel_rtt_Driver_Default_Head'][3,:3].round(2).tolist()}")
    print(f"       rtt-podium={(mats['rtt_placement'][3,:3]-mats['podium_placement'][3,:3]).round(2).tolist()} cam-rtt={(mats['tunnel_rtt_Driver_Default_Head'][3,:3]-mats['rtt_placement'][3,:3]).round(2).tolist()}")

# ALSO check SG_F1 & ZV_F1 for ANY lights at rtt_placement or podium!
for tag, f1p in [("SG_F1", SG_F1), ("ZV_F1", ZV.replace("_common.erp","_f1.erp"))]:
    if not Path(f1p).exists(): continue
    af = erp.ErpFile.open(f1p)
    l_hits = [r.identifier.rsplit("/",1)[-1] for r in af.resources if r.identifier.endswith(".layer")]
    print(f"  [{tag}] ALL layers ({len(l_hits)}): {l_hits}")
    af.close()

# ALSO check if there is a `global_light` / `tod` / `scenario` or `env_package` file in F1 25 install dir for shantou vs singapore!
tr_dir = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
print("\n  --- Files in tracks/singapore vs tracks/shantou_n_dev ---")
print("  SG files:", [str(p.relative_to(tr_dir / "singapore")) for p in sorted((tr_dir / "singapore").rglob("*")) if p.is_file()][:25])
print("  ST files:", [str(p.relative_to(tr_dir / "shantou_n_dev")) for p in sorted((tr_dir / "shantou_n_dev").rglob("*")) if p.is_file()][:25])

print("\n=== 2) ITEM #2: ALL SHANTOU GRASS / LAWN MATERIALS & MONZA GRASS TEXTURES ===")
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes":
        rn = r.identifier.rsplit("/",1)[-1]
        gm = gfx.Material.aus_bytes(r.data())
        dm = gm.texturen().get("me_diffuseMap") or gm.texturen().get("me_layer1_albedoMap") or ""
        if dm and ar_st.find(dm + ".image"):
            t = gfx.Textur.aus_ressource(ar_st.find(dm + ".image"))
            arr = np.array(gt.textur_bild(t), dtype=np.float32)
            if arr.ndim == 3 and arr.shape[2] >= 3:
                rgb = arr[..., :3].mean(axis=(0, 1))
                if (rgb[1] > rgb[0] + 10 and rgb[1] > rgb[2] + 10) or "grass" in rn.lower() or "lawn" in rn.lower():
                    if not any(sk in rn.lower() for sk in ["barrier", "tree", "bush", "sign", "banner", "gantry", "foliage", "leaf", "palm", "hedge"]):
                        print(f"  ST {rn:46s} dm={dm.rsplit('/',1)[-1]:38s} {t.breite}x{t.hoehe} rgb={rgb.round(0).tolist()}")

# Check what meshes use usr_rc03_s02_renmin_tidal_03/05/06/07/08/10/13 or usr_r35j_005_park_lawn or por_grass_infield_a_01!
print("\n  --- Monza grass textures ---")
for fn in ["core_grass_a_02_dh.tif", "core_grass_a_02_n.tif", "core_grass_a_02_s.tif",
           "core_grass_a_03_dh.tif", "core_grass_a_04_dh.tif", "core_dirt_a_01_dh.tif",
           "mza_grs_wsm_a_d.tif", "mza_grs_wsm_b_d.tif"]:
    rm = next((r for r in ar_mz.resources if r.identifier.endswith(fn + ".image")), None)
    rs = next((r for r in ar_st.resources if r.identifier.endswith(fn + ".image")), None)
    if rm:
        tm = gfx.Textur.aus_ressource(rm)
        print(f"  MZ {fn:24s} {tm.breite}x{tm.hoehe} fmt={tm.format} ext={tm.extern_pfad} in_st={rs is not None}")

print("\n=== 3) ITEM #3: FIND SHANTOU PIT WALL CONSOLES (`pit_perch`) & SCENE LAYERS ===")
# Find which IDFs reference pit_perch_a_01_s.tif or pit_perch!
perch_mats = set()
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes" and ("pit_perch" in r.identifier.lower() or b"pit_perch" in r.data()):
        perch_mats.add(r.identifier.rsplit("/",1)[-1])
print(f"  Shantou pit_perch materials ({len(perch_mats)}): {sorted(perch_mats)[:10]}")
for r in ar_st.resources:
    if r.resource_type == "GfxMatBindRes" and b"pit_perch" in r.data():
        print(f"  EMB referencing pit_perch: {r.identifier}")
# Check ALL instances in dressing.layer whose model contains pit_perch or perch or gantry!
p_dr = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
for inst in p_dr.instanzen():
    mn = (inst.modell or "").lower()
    if any(k in mn for k in ["perch", "pitwall", "pit_stand", "pit_gantry", "pit_desk"]):
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        print(f"  DRESS {inst.name:44s} mod={mn.rsplit('/',1)[-1]:34s} pos={M[3,:3].round(2).tolist()} X={M[0,:3].round(3).tolist()} Z={M[2,:3].round(3).tolist()}")

# Check scene.layer to see how sub-layers are wired in Shantou vs Singapore!
r_scn = next((r for r in ar_st.resources if r.identifier.endswith("shantou_n_dev-scene.layer") or r.identifier.endswith(".scene")), None)
print(f"  Shantou scene resource: {r_scn.identifier if r_scn else None}")
all_st_layers = [r.identifier.rsplit("/",1)[-1] for r in ar_st.resources if r.identifier.endswith(".layer")]
print(f"  Shantou ALL .layer ({len(all_st_layers)}): {sorted(all_st_layers)}")

print("\n=== 4) ITEM #7: PIT ENTRY GUIDING LINE GEOMETRY ===")
for nm in ["usr_rc05_pit_entry_kit", "usr_rc22_pit_entry_wall", "usr_rc03_s01_pit_markings"]:
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
    m = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base}.idf?lod=0&mesh").data())
    p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib = gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base}.idf?lod=all&ib=0")).indizes()
    print(f"  MESH {nm}:")
    for z in m.zeichnungen:
        tn = m.teilnetze[z.teilnetz]
        pts = p0[np.unique(ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)]
        print(f"    slot={m.materialnamen[tn.material]} tris={z.index_anzahl//3:4d} X=[{pts[:,0].min():.1f},{pts[:,0].max():.1f}] Y=[{pts[:,1].min():.3f},{pts[:,1].max():.3f}] Z=[{pts[:,2].min():.1f},{pts[:,2].max():.1f}]")

print("\n=== 5) ITEM #8: SAVE XGY SIGNBOARDS TEXTURE PREVIEWS ===")
for fn in ["usr_rc23_xgy_signboards_d.tif.image", "usr_rc23_xgy_signboards_lm.tif.image", "usr_rc23_xgy_signboards_s.tif.image"]:
    ri = ar_st.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{fn}")
    if ri:
        t = gfx.Textur.aus_ressource(ri)
        im = gt.textur_bild(t)
        im.save(PREV / fn.replace(".tif.image", ".png"))
        arr = np.array(im, dtype=np.float32)
        print(f"  Saved {fn} ({t.breite}x{t.hoehe} ext={t.extern_pfad is not None} meanRGB={arr[...,:3].mean(axis=(0,1)).round(1).tolist()})")

ar_st.close(); ar_sg.close(); ar_zv.close(); ar_mz.close()
