"""Pinpoint ALL 3 targets + black-shadow root cause in one pass:
1. EXACT model behind Jinfengtan (big L-shaped cream/green-window building in earlier Photo 5 + Photo 2 right side).
2. EXACT crude featureless grey tower in Photo 3 upper-right (east-southeast of Xiaogongyuan Pavilion + b210_582929201).
3. EXACT root cause of pitch-black shadow faces on Photo 1 (S04 grandstand) & Photo 4 (west/final sector left buildings):
   - Check Shantou vs Baku: where does diffuse IBL live (key_2019 inside ERP vs separate file)?
   - Check Shantou's lightprobes.layer transform/radius/colour/intensity vs Baku's lightprobes.layer!
   - Check vertex normal / tangent / UV / material params of S04 & b230 & b238 vs Baku buildings!
   - Check Shantou vs Baku TimeOfDay ambient/sky irradiance!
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

from ego import erp, grafik as gfx, pkg

ERP_PATH = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
BAKU_COMMON = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_common.erp"

with erp.open_erp(str(ERP_PATH)) as sar:
    placed = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or "st_" in mod.lower() or "catchfence" in mod.lower():
                continue
            mid = mod.split("?")[0] + "?model"
            mr = sar.find(mid)
            if not mr:
                continue
            m = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(m.aabb_min), np.array(m.aabb_max)
            M = np.array(ex["matrix"], dtype=float).reshape(4, 4)
            corners = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])])
            wc = corners @ M
            wmin, wmax = wc[:, :3].min(axis=0), wc[:, :3].max(axis=0)
            placed.append({
                "name": ex.get("name", ""), "mod": mid.split("/")[-1].replace("?model", ""),
                "mid": mid, "emb": ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", ""),
                "wmin": wmin, "wmax": wmax, "center": 0.5 * (wmin + wmax), "size": wmax - wmin,
                "lods": m.lod_anzahl, "lod_d": list(m.lod_abstaende),
            })

    # === TARGET 1: EXACT BUILDING BEHIND JINFENGTAN (square-grid windows!) ===
    print("=== 1. ALL BUILDINGS WITHIN 140m OF JINFENGTAN SCULPTURE ===")
    jft = next(b for b in placed if "jinfeng" in b["mod"].lower() and "148" not in b["mod"].lower())
    jc = jft["center"]
    print(f"  Jinfengtan anchor: {jft['mod']} center={np.round(jc,1).tolist()}")
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - jc[[0,2]])):
        d = np.linalg.norm(b["center"][[0,2]] - jc[[0,2]])
        if d < 140 and b["size"][1] > 6 and b["size"][0] < 160:
            dx, dz = b["center"][0] - jc[0], b["center"][2] - jc[2]
            print(f"  d={d:5.1f}m (dx={dx:+6.1f}, dz={dz:+6.1f}) | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | {b['mod']}")

    # === TARGET 2: PHOTO 3 UPPER-RIGHT CRUDE GREY FEATURELESS TOWER ===
    # Car in Photo 3 is approaching Zhongshan Pavilion from WEST/NORTHWEST (X < -465, looking toward +X/+Z or +Z/+X!)
    # Let's check exact azimuth from car at Xiaogongyuan (-485, -145) looking through Pavilion (-464.5, -145) & rounded hotel b210 (-463.6, -106.2)!
    # Wait: if car is at [-495, -165] looking toward [-464, -125] (direction = [+0.6, +0.8] = EAST-SOUTH!):
    # Then Pavilion (-464.5, -145) is LEFT, b210 (-463.6, -106.2) is CENTER, and UPPER-RIGHT is slightly MORE SOUTH (+Z) & EAST (+X)!
    print("\n=== 2. PHOTO 3 UPPER-RIGHT RAYCAST (FROM XIAOGONGYUAN LOOKING +X/+Z OR +Z/-X) ===")
    pav = next(b for b in placed if "usr_smallpark_pavilion" in b["mod"])
    pc = pav["center"]  # [-464.5, 6.3, -145.0]
    # Check ALL buildings > 24m tall within 100..900m in the +X/+Z or +Z quadrant from Pavilion!
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - pc[[0,2]])):
        dx, dz = b["center"][0] - pc[0], b["center"][2] - pc[2]
        d = math.hypot(dx, dz)
        if 80 <= d <= 900 and b["wmax"][1] >= 28.0 and b["size"][0] < 160:
            # Check angle in degrees (0=+X east, 90=+Z south, 180=-X west, -90=-Z north)
            ang = math.degrees(math.atan2(dz, dx))
            # Check how many textures/materials + tri count of LOD0/LOD1
            m = gfx.GfxModell.aus_bytes(sar.find(b["mid"]).data())
            t_cnts = [sum(t.index_anzahl // 3 for t in gfx.GfxMesh.aus_bytes(sar.find(mk).data()).teilnetze) for mk in m.mesh_kennungen]
            print(f"  ang={ang:+6.1f}deg d={d:5.1f}m (dx={dx:+6.1f}, dz={dz:+6.1f}) | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | lods={b['lods']} d0={b['lod_d'][0]:.0f} tris={t_cnts} | {b['mod']}")

    # === TARGET 3: BLACK SHADOW FACES ROOT CAUSE (SHANTOU vs BAKU!) ===
    print("\n=== 3. BLACK SHADOW ROOT CAUSE: IBL / PROBES / MATERIAL / SKY AUDIT ===")
    # Check ALL probe / ibl / key resources inside shantou_n_dev.erp!
    probe_res = [r for r in sar.resources if "probe" in r.identifier.lower() or "ibl" in r.identifier.lower() or "key_" in r.identifier.lower()]
    print(f"  Shantou probe/ibl resources ({len(probe_res)}):")
    for r in probe_res[:25]:
        print(f"    [{r.resource_type:15s}] {r.identifier} ({len(r.data())}B)")
    # Inspect lightprobes.layer overrides of Shantou_IBL_00 & Shantou_IBL_67!
    lp = pkg.lesen(sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer").data())
    for i in lp.instanzen():
        if i.name.endswith(("00", "67", "82")):
            print(f"  SHANTOU PROBE {i.name}:", i.export().get("daten", {}).get("overrides", {}))

    # Check if there is a separate probes/key_2019.erp in Shantou ZIP/addon!
    addon_dir = ROOT / ".sp/joint-fixtag-20261206/addons/track.shantou_n_dev"
    print("  Files in installed Shantou addon:", [str(p.relative_to(addon_dir)) for p in addon_dir.rglob("*") if p.is_file()])

    # Check ALL shader parameters of Baku's real architectural buildings vs Shantou's!
    print("\n=== 4. BAKU LIGHTPROBES & BUILDING MATERIALS COMPARISON ===")
    with erp.open_erp(str(BAKU_COMMON)) as bar:
        blp_r = next((r for r in bar.resources if "lightprobes.layer" in r.identifier.lower()), None)
        if blp_r:
            blp = pkg.lesen(blp_r.data())
            print(f"  Baku lightprobes count={len(blp.instanzen())}")
            for i in blp.instanzen()[:3]:
                print(f"  BAKU PROBE {i.name}:", i.export().get("daten", {}).get("overrides", {}))
        # Check Baku probe/ibl resources
        b_pr = [r for r in bar.resources if "probe" in r.identifier.lower() or "ibl" in r.identifier.lower() or "key_" in r.identifier.lower()]
        print(f"  Baku common probe/ibl resources ({len(b_pr)}):")
        for r in b_pr[:15]:
            print(f"    [{r.resource_type:15s}] {r.identifier} ({len(r.data())}B)")
        # Compare Baku's actual building materials (object_opaque.nefx2)
        b_mats = [r for r in bar.resources if r.resource_type == "GfxMaterialRes" and ("bak_building" in r.identifier.lower() or "bak_bldg" in r.identifier.lower() or "grandstand" in r.identifier.lower())]
        print(f"  Baku building/grandstand mats ({len(b_mats)}):")
        for mr in b_mats[:5]:
            m = gfx.Material.aus_bytes(mr.data())
            p_all = {p.name: p.wert for p in m.parameter if not isinstance(p.wert, str) and p.wert is not None}
            print(f"    {mr.identifier.split('/')[-1]} ({m.shader.split('/')[-1]}): { {k: p_all[k] for k in sorted(p_all) if any(w in k.lower() for w in ('cube','light','ambient','tint','glow','ao','ssao','ssrt','rough','metal'))} }")
