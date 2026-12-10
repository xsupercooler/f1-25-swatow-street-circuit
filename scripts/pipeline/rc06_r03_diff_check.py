"""3-second precision check:
1. Full diff of EVERY material parameter & surface map between:
   - BLACK shadow models: usr_rc03_s04_haibin_gs, usr_rc03_b238_572687653, usr_rc03_b230_572687654
   - BRIGHT models: usr_smallpark_pavilion, usr_rc03_b210_582929201, usr_rc03_leg_h08_usr_r84_zhongshan_front_det, usr_fuping_1069451090
   - BAKU bright building: bak_building_dist_01_a_01
2. Check Shantou key*_2019.diffuse.dds.image & diffuse_sh actual values vs Baku!
3. Find the EXACT L-shaped cream + big-square-window building directly behind Jinfengtan (NO size<200 filter!).
4. Inspect usr_rc03_b235_572687672 north-facing (-Z) material slot so we can upgrade its blank grey back wall!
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

with erp.open_erp(str(ERP_PATH)) as sar:
    print("=== 1. FULL MATERIAL PARAMETER DIFF (BLACK vs BRIGHT) ===")
    def dump_all_params(label, mat_sub):
        mr = next((r for r in sar.resources if r.resource_type == "GfxMaterialRes" and mat_sub in r.identifier.lower()), None)
        if not mr:
            print(f"  [MISS] {label}")
            return
        m = gfx.Material.aus_bytes(mr.data())
        pd = {p.name: p.wert for p in m.parameter if not isinstance(p.wert, str) and p.wert is not None}
        print(f"  [{label:14s}] {mr.identifier.split('/')[-1]} | shader={m.shader.split('/')[-1]}")
        print("   ", {k: pd[k] for k in sorted(pd) if not k.endswith("HeapIndex")})

    dump_all_params("BLACK_S04", "usr_rc03_s04_haibin_gs_01")
    dump_all_params("BLACK_b238", "usr_rc03_b238_572687653_01")
    dump_all_params("BLACK_b230", "usr_rc03_b230_572687654_01")
    dump_all_params("BRIGHT_pav", "usr_smallpark_pavilion_01")
    dump_all_params("BRIGHT_b210", "usr_rc03_b210_582929201_01")
    dump_all_params("BRIGHT_h08", "usr_rc03_leg_h08")
    dump_all_params("BRIGHT_1090", "usr_fuping_1069451090_01")

    # Check Shantou key10_2019.diffuse.dds.image (midday!) & diffuse_sh!
    print("\n=== 2. SHANTOU KEY_2019 DIFFUSE CUBEMAP CHECK ===")
    for r in sar.resources:
        if "diffuse_sh" in r.identifier.lower() or "key10_2019.diffuse.dds" in r.identifier.lower() or "key12_2019.diffuse.dds" in r.identifier.lower():
            print(f"  [{r.resource_type}] {r.identifier} ({len(r.data())}B)")
            if r.resource_type == "GfxSurfaceRes":
                tx = gfx.Textur.aus_ressource(r)
                print(f"    dims={tx.breite}x{tx.hoehe} fmt={tx.format} mips={tx.mips} arr={tx.feldgroesse}")

    # Check ALL buildings (including huge merged meshes!) whose AABB overlaps Jinfengtan box [-260..+80, -490..-230]!
    print("\n=== 3. ALL BUILDINGS OVERLAPPING JINFENGTAN ZONE (NO SIZE CAP!) ===")
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or "st_" in mod.lower() or "catchfence" in mod.lower() or "street_lamp" in mod.lower() or "landmass" in mod.lower() or "road" in mod.lower() or "asphalt" in mod.lower():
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
            # Check overlap with Jinfengtan plaza [-220..+30] x [-460..-260]
            if wmax[1] > 8.0 and wmax[0] > -220 and wmin[0] < 30 and wmax[2] > -460 and wmin[2] < -260:
                print(f"  {mid.split('/')[-1].replace('?model',''):50s} | X=[{wmin[0]:6.1f},{wmax[0]:6.1f}] Y=[{wmin[1]:4.1f},{wmax[1]:5.1f}] Z=[{wmin[2]:6.1f},{wmax[2]:6.1f}]")

    # Inspect usr_rc03_b235_572687672 materials & textures (find its blank grey back wall!)
    print("\n=== 4. USR_RC03_B235_572687672 (NAN YUE TOWER) MATERIALS ===")
    er = sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b235_572687672.emb?context=default")
    if er:
        em = gfx.MaterialBindung.aus_bytes(er.data())
        for sl, idx in zip(em.slots, em.zuordnung):
            mu = em.materialien[idx]
            mr = sar.find(mu)
            texs = [u.decode("ascii","ignore").split("/")[-1] for u in re.findall(rb"eaid://[^\x00]+\.tif", mr.data())] if mr else []
            print(f"  slot={sl:6s} -> {mu.split('/')[-1]:42s} | tex={list(dict.fromkeys(texs))[:3]}")

    # Inspect usr_rc03_leg_h08 & h09 materials & textures (Photo 2 right-side grid-window building!)
    print("\n=== 5. PHOTO 2 RIGHT-SIDE BUILDING (usr_rc03_leg_h08 & h09) MATERIALS ===")
    for mname in ["usr_rc03_leg_h08_usr_r84_zhongshan_front_det", "usr_rc03_leg_h09_usr_r84_zhongshan_front_det", "usr_rc03_leg_g26_usr_r84_zhongshan_front_det"]:
        er = sar.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{mname}.emb?context=default")
        if er:
            em = gfx.MaterialBindung.aus_bytes(er.data())
            print(f"  {mname}:")
            for sl, idx in zip(em.slots[:6], em.zuordnung[:6]):
                mu = em.materialien[idx]
                mr = sar.find(mu)
                texs = [u.decode("ascii","ignore").split("/")[-1] for u in re.findall(rb"eaid://[^\x00]+\.tif", mr.data())] if mr else []
                print(f"    slot={sl:6s} -> {mu.split('/')[-1]:48s} | tex={list(dict.fromkeys(texs))[:3]}")

with erp.open_erp(str(BAKU_COMMON)) as bar:
    mr = next(r for r in bar.resources if r.resource_type == "GfxMaterialRes" and "bak_building_dist_01_a_01" in r.identifier.lower())
    m = gfx.Material.aus_bytes(mr.data())
    pd = {p.name: p.wert for p in m.parameter if not isinstance(p.wert, str) and p.wert is not None}
    print(f"\n=== 6. BAKU BUILDING FULL PARAMS ===\n  { {k: pd[k] for k in sorted(pd) if not k.endswith('HeapIndex')} }")
