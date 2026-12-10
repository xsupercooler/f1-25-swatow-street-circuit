"""Finish 3 targeted checks:
1. Find the EXACT L-shaped big-square-window building behind Jinfengtan & inspect Photo 2 h08/h09 textures.
2. Inspect usr_rc03_b235_572687672 (Nan Yue Tower) blank north/west material slots.
3. Inspect barrier UV world length per repeat (for unstretching barrier sponsor ads!).
4. Inspect Shantou vs Baku diffuse IBL / lightmap_locations / baked_light_list / SSRT shadows / DDGI
   to understand 100% why S04 grandstand & Photo 4 shadow sides were pitch black!
"""
from __future__ import annotations
from pathlib import Path
import re
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, pkg

ERP_PATH = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
BAKU_COMMON = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_common.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")

with erp.open_erp(str(ERP_PATH)) as sar:
    # 1. ALL buildings overlapping Jinfengtan [-220..+30, -460..-260]
    print("=== 1. ALL BUILDINGS OVERLAPPING JINFENGTAN PLAZA (NO SIZE CAP!) ===")
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or any(k in mod.lower() for k in ("st_", "catchfence", "street_lamp", "landmass", "road", "asphalt", "sign", "signal")):
                continue
            mid = mod.split("?")[0] + "?model"
            mr = sar.find(mid)
            if not mr:
                continue
            m = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(m.aabb_min), np.array(m.aabb_max)
            M = np.array(ex["matrix"], dtype=float).reshape(4, 4)
            wc = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])]) @ M
            wmin, wmax = wc[:, :3].min(axis=0), wc[:, :3].max(axis=0)
            if wmax[1] > 8.0 and wmax[0] > -220 and wmin[0] < 30 and wmax[2] > -460 and wmin[2] < -260:
                print(f"  [{lname.split('-')[-1]:14s}] {mid.split('/')[-1].replace('?model',''):50s} | X=[{wmin[0]:6.1f},{wmax[0]:6.1f}] H={wmax[1]:5.1f} Z=[{wmin[2]:6.1f},{wmax[2]:6.1f}]")

    # 2. Check Photo 2 right-side grid-window textures (leg_h08, leg_h09, leg_g26, fuping_1069451090)
    print("\n=== 2. PHOTO 2 RIGHT-SIDE BUILDING MATERIALS & TEXTURES ===")
    for mname in ["usr_rc03_leg_h08_usr_r84_zhongshan_front_det", "usr_rc03_leg_h09_usr_r84_zhongshan_front_det", "usr_rc03_leg_g26_usr_r84_zhongshan_front_det", "usr_fuping_1069451090"]:
        er = sar.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{mname}.emb?context=default")
        if er:
            em = gfx.MaterialBindung.aus_bytes(er.data())
            print(f"  {mname} ({len(em.materialien)} mats):")
            for mi, mu in enumerate(em.materialien[:6]):
                mr = sar.find(mu)
                ts = [u.decode("ascii","ignore").split("/")[-1] for u in re.findall(rb"eaid://[^\x00]+_d\.tif", mr.data())] if mr else []
                print(f"    [{mi}] {mu.split('/')[-1]:50s} -> {list(dict.fromkeys(ts))[:2]}")

    # 3. Inspect usr_rc03_b235_572687672 (Nan Yue Tower) materials & which material covers its north (-Z) blank wall!
    print("\n=== 3. USR_RC03_B235_572687672 (NAN YUE TOWER) NORTH-FACING WALL ANALYSIS ===")
    b235_m = gfx.GfxModell.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b235_572687672.idf?model").data())
    b235_emb = gfx.MaterialBindung.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b235_572687672.emb?context=default").data())
    gm = gfx.GfxMesh.aus_bytes(sar.find(b235_m.mesh_kennungen[0]).data())
    pb0 = gfx.GfxPuffer.aus_ressource(sar.find(gm.vb_kennungen[0]))
    pb1 = gfx.GfxPuffer.aus_ressource(sar.find(gm.vb_kennungen[1]))
    ib = gfx.GfxPuffer.aus_ressource(sar.find(gm.ib_kennungen[0]))
    P = np.frombuffer(pb0.daten, dtype=np.float32).reshape(-1, 3)
    N = np.frombuffer(pb1.daten, dtype=np.float16).reshape(-1, 4)[:, :3].astype(np.float32)
    idx_dtype = np.uint16 if gm.teilnetze[0].indexgroesse == 2 else np.uint32
    I = np.frombuffer(ib.daten, dtype=idx_dtype)
    for ti, tn in enumerate(gm.teilnetze):
        mu = b235_emb.material_fuer(gm.materialnamen[tn.material])
        mr = sar.find(mu)
        ts = [u.decode("ascii","ignore").split("/")[-1] for u in re.findall(rb"eaid://[^\x00]+_d\.tif", mr.data())] if mr else []
        sl_i = I[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
        pts_t = P[sl_i]
        nrm_t = N[sl_i]
        # Count vertices with height > 18m and normal pointing north (-Z < -0.3) or west (-X < -0.3)
        north_hi = np.sum((pts_t[:, 1] > 18.0) & (nrm_t[:, 2] < -0.25))
        if pts_t[:, 1].max() > 18.0:
            print(f"  part[{ti:2d}] mat={mu.split('/')[-1]:36s} | Y=[{pts_t[:,1].min():5.1f},{pts_t[:,1].max():5.1f}] | north_hi_verts={north_hi:5d} | tex={list(dict.fromkeys(ts))[:2]}")

    # 4. Measure barrier UV world stretch on SCON barriers (terrain render mesh!)
    print("\n=== 4. BARRIER SPONSOR UV STRETCH CHECK ===")
    for r in sar.resources:
        if r.resource_type == "GfxMaterialRes" and "usr_rc05_ea_barrier" in r.identifier.lower():
            print("  barrier mat:", r.identifier)
    # Check terrain mesh materials referencing usr_rc05_ea_barrier_*
    t_emb_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.emb?context=default")
    if t_emb_r:
        tem = gfx.MaterialBindung.aus_bytes(t_emb_r.data())
        b_slots = [(sl, tem.material_fuer(sl).split("/")[-1]) for sl in tem.slots if "barrier" in tem.material_fuer(sl).lower() or "scon" in sl.lower() or "wall" in sl.lower()]
        print(f"  Terrain barrier slots ({len(b_slots)}):", b_slots[:10])

    # 5. Deep check of WHY shadow faces were still black: inspect keys_2019.diffuse_sh.sh vs Baku!
    print("\n=== 5. DIFFUSE_SH & KEY_2019 BRIGHTNESS + BAKED LIGHT LIST ===")
    sh_s = sar.find("eaid://environment_package/tracks/shantou_n_dev/probes/keys_2019.diffuse_sh.sh").data()
    with erp.open_erp(str(DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/probes/key_2019.erp")) as bk:
        sh_b = next(r for r in bk.resources if "diffuse_sh" in r.identifier.lower()).data()
    print(f"  diffuse_sh identical to Baku? {sh_s == sh_b} (len S={len(sh_s)}, B={len(sh_b)})")
    # Inspect floats inside diffuse_sh (skip header)
    vals = np.frombuffer(sh_s[16:16+400], dtype=np.float32)
    print(f"  diffuse_sh sample floats: min={vals.min():.4f}, max={vals.max():.4f}, abs_mean={np.abs(vals).mean():.4f}")
    # Inspect Shantou BakedLightList & LightMapLocRes vs Baku!
    with erp.open_erp(str(BAKU_COMMON)) as bar:
        for rid in ["eaid://ego_package/lightmap_locations", "eaid://ego_package/baked_light_list"]:
            sr = sar.find(rid)
            br = bar.find(rid)
            print(f"  {rid.split('/')[-1]:22s}: SHANTOU={len(sr.data()) if sr else 0}B | BAKU={len(br.data()) if br else 0}B")
        # Check Baku's TimeOfDay vs Shantou's TimeOfDay!
        for tid in ["sequence_data.timeofday.tod", "sequence_data.weather.tod", "sequence_data.grading.tod"]:
            sr = next((r for r in sar.resources if r.identifier.endswith(tid)), None)
            br = next((r for r in bar.resources if r.identifier.endswith(tid)), None)
            print(f"  {tid:28s}: SHANTOU={len(sr.data()) if sr else 0}B | BAKU={len(br.data()) if br else 0}B | equal={sr.data()==br.data() if (sr and br) else False}")
        # Check Baku's sky.layer & postprocess.layer!
        for lname in ["sky.layer", "postprocess.layer", "timeofday.layer"]:
            sr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
            br = next((r for r in bar.resources if r.identifier.endswith(lname)), None)
            if sr and br:
                slp, blp = pkg.lesen(sr.data()), pkg.lesen(br.data())
                print(f"  {lname:18s}: S_insts={len(slp.instanzen())} | B_insts={len(blp.instanzen())}")
                if lname == "postprocess.layer":
                    print("    S post:", [i.export().get("daten",{}).get("overrides",{}) for i in slp.instanzen()[:2]])
                    print("    B post:", [i.export().get("daten",{}).get("overrides",{}) for i in blp.instanzen()[:2]])
