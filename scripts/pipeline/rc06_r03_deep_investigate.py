"""Deep investigation for RC06-r03:
1. Shantou vs Baku DDGIRes, TimeOfDay, sky.layer, postprocess.layer, and material/normal/LOD comparison
   between bright buildings (Photo 2, Photo 4 right) and pitch-black buildings (Photo 1 S04, Photo 4 left)!
2. Exact building IDs on RIGHT & LEFT of Photo 2 (s=2800..2940m) — find the big grid-window building!
3. Exact building ID of Photo 3 upper-right crude featureless grey tower behind Xiaogongyuan Pavilion + rounded hotel!
4. Check why por_dressing_gantry_a looked invisible behind the yellow PIRELLI board in Photo 2!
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

from ego import erp, grafik as gfx, pkg, streckenlogik as SL

ERP_PATH = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
BAKU_COMMON = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_common.erp"

with erp.open_erp(str(ERP_PATH)) as sar:
    print("=== 1. FULL SHANTOU DDGI & BAKED LIGHTING & SKY ===")
    ddgi_s = sar.find("eaid://ego_package/ddgi_resource")
    if ddgi_s:
        print("SHANTOU DDGI:\n", ddgi_s.data().decode("utf-8", "ignore"))
    sky_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-sky.layer")
    if sky_r:
        lp = pkg.lesen(sky_r.data())
        for i in lp.instanzen():
            print("SHANTOU SKY:", i.name, i.export().get("daten", {}).get("overrides", {}))
    tod_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-timeofday.layer")
    if tod_r:
        lp = pkg.lesen(tod_r.data())
        for i in lp.instanzen()[:5]:
            print("SHANTOU TOD:", i.name, i.export().get("daten", {}).get("overrides", {}))

    # Load all placed non-tree buildings with world AABB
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
                "layer": lname, "name": ex.get("name", ""), "mod": mid.split("/")[-1].replace("?model", ""),
                "mid": mid, "emb": ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", ""),
                "wmin": wmin, "wmax": wmax, "center": 0.5 * (wmin + wmax), "size": wmax - wmin,
                "lods": m.lod_anzahl, "lod_d": list(m.lod_abstaende),
                "render_ov": ex.get("daten", {}).get("overrides", {}).get("Render", {}),
            })

    # 2. PHOTO 2 BUILDINGS (non-tree!) around s=2820..2980m!
    st = SL.lade(sar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    seg = np.diff(pts, axis=0)
    s_cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(seg[:, [0, 2]], axis=1))])
    idx2 = int(np.searchsorted(s_cum, 2860.0))
    p2 = pts[idx2]
    fwd2 = np.array([seg[idx2, 0], seg[idx2, 2]]); fwd2 /= np.linalg.norm(fwd2)
    right2 = np.array([-fwd2[1], fwd2[0]])
    print(f"\n=== 2. PHOTO 2 NON-TREE BUILDINGS (s=2860m, looking along {np.round(fwd2,2).tolist()}) ===")
    rows = []
    for b in placed:
        if b["size"][1] < 5.0 or b["size"][0] > 160:
            continue
        rel = b["center"][[0, 2]] - p2[[0, 2]]
        along = float(np.dot(rel, fwd2))
        lat = float(np.dot(rel, right2))
        if -40 <= along <= 260 and abs(lat) < 85:
            rows.append((along, lat, b))
    for along, lat, b in sorted(rows, key=lambda x: x[0]):
        side = "RIGHT" if lat > 0 else "LEFT"
        print(f"  {side:5s} along={along:+6.1f}m lat={lat:+5.1f}m | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | lods={b['lods']} {b['lod_d'][:3]} | {b['mod']}")

    # 3. PHOTO 3 UPPER-RIGHT CRUDE GREY TOWER (ray from car in Xiaogongyuan looking past Zhongshan Pavilion & rounded hotel!)
    print("\n=== 3. PHOTO 3 XIAOGONGYUAN EXACT RAYCAST ===")
    # Rounded hotel in center of Photo 3: let's find it near Zhongshan Pavilion [-464.5, -145.0]
    pav = next(b for b in placed if "usr_smallpark_pavilion" in b["mod"])
    pc = pav["center"]
    # Car in Photo 3 is south/west or east/north? Pavilion is left of center, rounded hotel is center!
    # Check nearest buildings within 60m of pavilion to locate the rounded hotel!
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - pc[[0,2]])):
        d = np.linalg.norm(b["center"][[0,2]] - pc[[0,2]])
        if d < 70 and b["size"][1] > 6:
            print(f"  Near Pavilion d={d:4.1f}m (dx={b['center'][0]-pc[0]:+5.1f}, dz={b['center'][2]-pc[2]:+5.1f}) H={b['wmax'][1]:4.1f}m | {b['mod']}")
    # Check ALL tall buildings (H > 25m) within 500m of pavilion and print their LOD distances + vertex counts!
    print("\n  Tall buildings (H > 25m) within 450m of Xiaogongyuan Pavilion (checking LOD1 macro-box!):")
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - pc[[0,2]])):
        d = np.linalg.norm(b["center"][[0,2]] - pc[[0,2]])
        if 30 <= d <= 450 and b["wmax"][1] >= 25.0 and b["size"][0] < 140:
            m = gfx.GfxModell.aus_bytes(sar.find(b["mid"]).data())
            t_counts = []
            for mk in m.mesh_kennungen:
                gm = gfx.GfxMesh.aus_bytes(sar.find(mk).data())
                t_counts.append(sum(t.index_anzahl // 3 for t in gm.teilnetze))
            print(f"    d={d:5.1f}m (dx={b['center'][0]-pc[0]:+6.1f}, dz={b['center'][2]-pc[2]:+6.1f}) | H={b['wmax'][1]:5.1f}m | lods={b['lods']} dists={[round(x,1) for x in b['lod_d'][:3]]} tris={t_counts} | {b['mod']}")

    # 4. CHECK PHOTO 4 LEFT vs RIGHT BUILDINGS (Render overrides + Vertex Normals + Lightprobes!)
    print("\n=== 4. PHOTO 4 LEFT (DARK) vs RIGHT (BRIGHT) BUILDINGS COMPARISON ===")
    # Photo 4 minimap arrow is heading south/southwest on west straight near s=4800..5200m
    idx4 = int(np.searchsorted(s_cum, 5050.0))
    p4 = pts[idx4]
    fwd4 = np.array([seg[idx4, 0], seg[idx4, 2]]); fwd4 /= np.linalg.norm(fwd4)
    right4 = np.array([-fwd4[1], fwd4[0]])
    for b in placed:
        if b["size"][1] < 8.0 or b["size"][0] > 140:
            continue
        rel = b["center"][[0, 2]] - p4[[0, 2]]
        along = float(np.dot(rel, fwd4))
        lat = float(np.dot(rel, right4))
        if -20 <= along <= 180 and abs(lat) < 75:
            side = "RIGHT" if lat > 0 else "LEFT"
            print(f"  {side:5s} along={along:+6.1f}m lat={lat:+5.1f}m | H={b['wmax'][1]:5.1f}m | lods={b['lods']} | render_ov={b['render_ov']} | {b['mod']}")

    # 5. Check why por_dressing_gantry_a looked missing in Photo 2!
    print("\n=== 5. POR_DRESSING_GANTRY_A RENDER CHECK ===")
    pg_m = gfx.GfxModell.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?model").data())
    print("  por_dressing_gantry_a lod_abstaende:", pg_m.lod_abstaende, "lods:", pg_m.lod_anzahl)
    for g in placed:
        if "gantry" in g["name"].lower():
            print(" ", g["name"], "mod=", g["mod"], "pos=", np.round(g["center"],1).tolist(), "sz=", np.round(g["size"],1).tolist(), "render_ov=", g["render_ov"])

with erp.open_erp(str(BAKU_COMMON)) as bar:
    ddgi_b = bar.find("eaid://ego_package/ddgi_resource")
    if ddgi_b:
        print("\n=== 6. BAKU DDGI ===")
        print(ddgi_b.data().decode("utf-8", "ignore"))
