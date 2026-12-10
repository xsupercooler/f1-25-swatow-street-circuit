"""Pinpoint:
1. Exact cause of dark shadow faces (Photo 1 S04 + Photo 4 west buildings):
   - Compare Shantou vs Baku: key_2019.diffuse.dds brightness, TimeOfDay TOD XML/values, BakedLightList,
     me_receiveSSRTShadows, and vertex normal/color streams of S04 & b238 & b230 & b213!
2. Exact model ID of:
   - Earlier Photo 5 (L-shaped cream + big square-window building directly behind Jinfengtan)
   - Photo 2 right-side big square-window building (usr_rc03_leg_h08/h09)
   - Photo 3 upper-right crude grey featureless tower behind Xiaogongyuan Pavilion & rounded hotel b210!
"""
from __future__ import annotations
import math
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
    # 1. Check ALL materials in Shantou that have me_receiveSSRTShadows=1 vs 0, and inspect S04 / b238 / b230 VB1..3!
    print("=== 1. BLACK-SHADOW DIAGNOSTIC: SHANTOU MATERIALS, NORMALS, VERTEX COLORS & IBL ===")
    ssrt_on, ssrt_off = 0, 0
    cube_on, cube_off = 0, 0
    for r in sar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        m = gfx.Material.aus_bytes(r.data())
        if "object_opaque" not in m.shader.lower():
            continue
        pd = {p.name: p.wert for p in m.parameter}
        if pd.get("me_receiveSSRTShadows") == (1,): ssrt_on += 1
        else: ssrt_off += 1
        if pd.get("me_useCubemaps") == (1,): cube_on += 1
        else: cube_off += 1
    print(f"  Shantou object_opaque mats: receiveSSRTShadows ON={ssrt_on} OFF={ssrt_off} | useCubemaps ON={cube_on} OFF={cube_off}")

    # Check S04, b238, b230, b213, leg_h08 vertex normals & vertex colors!
    for mid_sub in ["usr_rc03_s04_haibin_gs", "usr_rc03_b238_572687653", "usr_rc03_b230_572687654", "usr_rc03_b213_532956281", "usr_rc03_leg_h08_usr_r84_zhongshan_front_det"]:
        mr = next((r for r in sar.resources if r.resource_type == "GfxModelRes" and mid_sub in r.identifier.lower()), None)
        if not mr:
            continue
        m = gfx.GfxModell.aus_bytes(mr.data())
        gm = gfx.GfxMesh.aus_bytes(sar.find(m.mesh_kennungen[0]).data())
        # Decode VB1 (normal), VB2 (tangent), VB3 (uv/color?)
        info = []
        for e in gm.elemente:
            info.append(f"slot{e.slot}:use={e.verwendung},fmt={e.format}")
        # Inspect VB1 first 5 decoded normals (fmt=35 is usually SNORM16x4 or FLOAT16x4!)
        vb1_r = sar.find(gm.vb_kennungen[1])
        pb1 = gfx.GfxPuffer.aus_ressource(vb1_r)
        raw1 = np.frombuffer(pb1.daten, dtype=np.float16).reshape(-1, 4)
        n_lens = np.linalg.norm(raw1[:, :3].astype(float), axis=1)
        print(f"  {mid_sub:46s} | elems={info} | VB1_f16_normlen med={np.median(n_lens):.3f} min={n_lens.min():.3f} max={n_lens.max():.3f}")

    # Check Shantou key_2019.diffuse.dds.image AND Baku's TimeOfDay vs Shantou's TimeOfDay!
    print("\n  Checking Shantou vs Baku TimeOfDay & Probes:")
    for rid in ["eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod",
                "eaid://environment_package/core_assets/sequence_data/sequence_data.weather.tod",
                "eaid://environment_package/core_assets/sequence_data/sequence_data.grading.tod"]:
        sr = sar.find(rid)
        if sr:
            d = sr.data()
            print(f"    SHANTOU {rid.split('/')[-1]}: {len(d)}B, head={d[:120]}")
    # Check Shantou probes/key* diffuse cubemap byte sizes & whether key0..19 are actually referenced by config_diffuse_2019.ibl!
    kd_list = [r for r in sar.resources if "probes/key" in r.identifier.lower() and "diffuse.dds.image" in r.identifier.lower()]
    print(f"    Shantou key*_2019.diffuse.dds.image count: {len(kd_list)}")
    # Check if there is any shantou_n_dev-lights.layer Sun / Ambient / Hemisphere light!
    lr = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer")
    if lr:
        lp = pkg.lesen(lr.data())
        print(f"    Shantou lights.layer ({len(lp.instanzen())} insts):")
        for i in lp.instanzen()[:10]:
            print(f"      {i.name}: {i.export().get('daten',{}).get('overrides',{})}")

    # 2. Check ALL buildings within 220m of Jinfengtan [-106.1, -357.9] (including buildings in buildings.layer AND dressing.layer!)
    print("\n=== 2. ALL BUILDINGS WITHIN 220m OF JINFENGTAN (FINDING THE BIG SQUARE-WINDOW L-BUILDING!) ===")
    placed = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lres = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if not lres:
            continue
        lp = pkg.lesen(lres.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or "st_" in mod.lower() or "catchfence" in mod.lower() or "street_lamp" in mod.lower() or "sign" in mod.lower():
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
            placed.append({
                "mod": mid.split("/")[-1].replace("?model", ""), "mid": mid,
                "emb": ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", ""),
                "wmin": wmin, "wmax": wmax, "center": 0.5 * (wmin + wmax), "size": wmax - wmin,
            })

    jc = np.array([-106.1, 0.0, -357.9])
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - jc[[0,2]])):
        d = np.linalg.norm(b["center"][[0,2]] - jc[[0,2]])
        if d < 220 and b["wmax"][1] > 8 and b["size"][0] < 200:
            # Check what textures it uses!
            texs = []
            if b["emb"] and sar.find(b["emb"]):
                em = gfx.MaterialBindung.aus_bytes(sar.find(b["emb"]).data())
                for mu in em.materialien[:3]:
                    mr = sar.find(mu)
                    if mr:
                        ts = [u.decode("ascii","ignore").split("/")[-1] for u in re.findall(rb"eaid://[^\x00]+_d\.tif", mr.data())]
                        texs.extend(ts[:1])
            dx, dz = b["center"][0] - jc[0], b["center"][2] - jc[2]
            print(f"  d={d:5.1f}m (dx={dx:+6.1f}, dz={dz:+6.1f}) | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | {b['mod']:46s} | tex={texs[:3]}")

    # 3. PHOTO 3 RAYCAST: car is at Xiaogongyuan (~[-515, 1.5, -145] or north/south of Pavilion!)
    # Wait: Look at Photo 3: Zhongshan Pavilion is LEFT, rounded white hotel b210 ([-463.6, -106.2]) is CENTER,
    # and the tall featureless grey box is RIGHT of b210!
    # Check vector Pavilion [-464.5, -145.0] -> b210 [-463.6, -106.2]: that's PURE +Z (south)!
    # For Pavilion to be LEFT of b210, car MUST be on the WEST side (-X, e.g. X=-505, Z=-125) looking EAST (+X)!
    # Wait: if car is at X=-505, Z=-125 looking EAST (+X):
    #   Pavilion [-464.5, -145.0] is at (+40.5, -20.0) -> LEFT!
    #   b210 [-463.6, -106.2] is at (+41.4, +18.8) -> RIGHT/CENTER!
    #   Then what is FURTHER RIGHT (+Z) & BEHIND (+X) b210?! Let's project ALL buildings from [-505, 1.5, -125] looking along (+0.92, +0.39)!!
    print("\n=== 3. PHOTO 3 EXACT PERSPECTIVE PROJECTION (CAR AT WEST XIAOGONGYUAN LOOKING EAST-SOUTHEAST) ===")
    cam = np.array([-505.0, 1.8, -125.0])
    # Wait: also check if car is on NORTH side looking SOUTH, or EAST looking WEST — verify b210 is the rounded white hotel!
    for b in placed:
        if "582929201" in b["mod"] or "department_store" in b["mod"] or "queen_201" in b["mod"]:
            print(f"  Landmark: {b['mod']:45s} | c={np.round(b['center'],1).tolist()} | H={b['wmax'][1]:.1f}m")
    # Check ALL buildings in +X direction (dx > 30m, -200 < dz < +350 from cam) with H > 20m!
    print("  Tall buildings (H > 20m) in EAST/SE cone from Xiaogongyuan cam [-505, -125]:")
    fwd_c = np.array([0.88, 0.47])  # pointing through b210 & slightly right!
    right_c = np.array([-fwd_c[1], fwd_c[0]])  # = (-0.47, +0.88) -> +Z is RIGHT!
    for b in placed:
        if b["wmax"][1] < 20.0 or b["size"][0] > 160:
            continue
        rel = b["center"][[0, 2]] - cam[[0, 2]]
        along = float(np.dot(rel, fwd_c))
        lat = float(np.dot(rel, right_c))
        if 40 <= along <= 900 and abs(lat) / max(1.0, along) < 0.75:
            # angular height H/along
            ang_h = math.degrees(math.atan2(b["wmax"][1], along))
            horiz_ang = math.degrees(math.atan2(lat, along))
            if ang_h > 4.0:
                print(f"    horiz={horiz_ang:+5.1f}deg (pos=RIGHT) | elev={ang_h:4.1f}deg | dist={along:5.1f}m | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | {b['mod']}")

    # ALSO check looking SOUTH (+Z) from NORTH of Pavilion (car at [-465, -180] looking +Z)!
    print("  Tall buildings (H > 20m) in SOUTH (+Z) cone from [-465, -180]:")
    cam2 = np.array([-465.0, 1.8, -180.0])
    fwd2 = np.array([0.0, 1.0])
    right2 = np.array([-1.0, 0.0])  # looking +Z (south), RIGHT is -X (west)!
    for b in placed:
        if b["wmax"][1] < 20.0 or b["size"][0] > 160:
            continue
        rel = b["center"][[0, 2]] - cam2[[0, 2]]
        along = float(np.dot(rel, fwd2))
        lat = float(np.dot(rel, right2))
        if 40 <= along <= 900 and abs(lat) / max(1.0, along) < 0.75:
            ang_h = math.degrees(math.atan2(b["wmax"][1], along))
            horiz_ang = math.degrees(math.atan2(lat, along))
            if ang_h > 4.0:
                print(f"    horiz={horiz_ang:+5.1f}deg (pos=RIGHT) | elev={ang_h:4.1f}deg | dist={along:5.1f}m | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | {b['mod']}")

with erp.open_erp(str(BAKU_COMMON)) as bar:
    bl = next((r for r in bar.resources if r.identifier.endswith("baku-lights.layer")), None)
    if bl:
        lp = pkg.lesen(bl.data())
        print(f"\n=== 4. BAKU LIGHTS.LAYER ({len(lp.instanzen())} insts) ===")
        for i in lp.instanzen()[:8]:
            print(f"  {i.name}: {i.export().get('daten',{}).get('overrides',{})}")
    b_tod = next((r for r in bar.resources if "timeofday.tod" in r.identifier.lower()), None)
    if b_tod:
        print(f"  BAKU timeofday.tod: {len(b_tod.data())}B")
