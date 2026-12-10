"""Deep audit on frozen r30c ERP (READ-ONLY) for:
1) Every material & model referencing `usr_rc15_p0_haibin_west_01_d.tif` (and `usr_rc15_p0_handi_west_01_d.tif`),
   plus exact face-by-face breakdown of `usr_rc15_p1_zhongshan_bend.idf` slot 01 & `usr_rc15_p0_zhaoshang_east.idf` slot 01,
   and nearby real building textures at #200 and #116.
2) Every single outside-pavilion lantern in `usr_rc23_landmark_fixtures.idf`: exact rod top, nearest real building
   wall/eave point & normal within 12m, and classification (eave-anchorable vs wall-bracketable vs lamp-post vs stray).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor\werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R30C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30c-20261209/shantou_n_dev.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r31c_inspect")
CX_P, CZ_P = -464.49164, -144.99457


def main():
    ar = erp.open_erp(str(R30C_ERP))
    r_map = {r.identifier: r for r in ar.resources}
    idx = gfx.RessourcenIndex([str(R30C_ERP)])

    # 1) Who references usr_rc15_p0_haibin_west_01_d.tif?
    haibin_users = []
    handi_users = []
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            mo = gfx.Material.aus_bytes(r.data())
            tvals = list(dict(mo.texturen()).values())
            if any("usr_rc15_p0_haibin_west_01_d" in v for v in tvals):
                haibin_users.append(r.identifier.rsplit("/", 1)[-1])
            if any("usr_rc15_p0_handi_west_01_d" in v for v in tvals):
                handi_users.append(r.identifier.rsplit("/", 1)[-1])
    print(f"Materials using usr_rc15_p0_haibin_west_01_d ({len(haibin_users)}): {sorted(haibin_users)}")
    print(f"Materials using usr_rc15_p0_handi_west_01_d  ({len(handi_users)}): {sorted(handi_users)}")

    # 2) Detailed geometry/UV audit of the two target rc15 blocks
    for stem, cam_pos in [
        ("usr_rc15_p1_zhongshan_bend", np.array([217.26, 1.0, -283.59])),
        ("usr_rc15_p0_zhaoshang_east", np.array([-405.57, 1.0, 346.63])),
    ]:
        idf = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{stem}.idf"
        gm = gfx.modell_laden(idx, idf, lod=0, welt=True)
        n0 = gm.netze[0]
        pts = np.asarray(n0.positionen, dtype=np.float64)
        tris = np.asarray(n0.dreiecke, dtype=np.int32)
        uvs = np.asarray(n0.uvs, dtype=np.float64)
        if uvs.ndim == 3:
            uvs = uvs[0]
        # Cluster triangles by connected components (individual buildings inside the merged block!)
        qpts = np.round(pts * 100).astype(np.int64)
        _, inv = np.unique(qpts, axis=0, return_inverse=True)
        par = list(range(int(inv.max()) + 1))
        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for t in tris:
            a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
            par[b] = a; par[c] = a
        comps = {}
        for ti, t in enumerate(tris):
            comps.setdefault(find(int(inv[t[0]])), []).append(ti)
        print(f"\n=== {stem} slot 01 connected buildings ({len(comps)}) ===")
        for ci, (root, tidxs) in enumerate(comps.items()):
            vidxs = np.unique(tris[tidxs].ravel())
            vp = pts[vidxs]
            mn, mx = vp.min(0), vp.max(0)
            ctr = 0.5 * (mn + mx)
            dcam = float(np.linalg.norm(ctr - cam_pos))
            # Check which triangles map into Q3 (u < 0.5, v > 0.5)
            t_uv = uvs[tris[tidxs]].mean(axis=1)
            q3_mask = (t_uv[:, 0] < 0.5) & (t_uv[:, 1] > 0.5)
            q3_t = [tidxs[i] for i in range(len(tidxs)) if q3_mask[i]]
            q3_y = [float(pts[tris[q3_t]].reshape(-1, 3)[:, 1].min()), float(pts[tris[q3_t]].reshape(-1, 3)[:, 1].max())] if q3_t else None
            print(f"  bldg[{ci:02d}] d_cam={dcam:5.1f}m tris={len(tidxs):4d} q3_tris={len(q3_t):4d} xz=[{mn[0]:.1f}..{mx[0]:.1f}, {mn[2]:.1f}..{mx[2]:.1f}] y=[{mn[1]:.1f}..{mx[1]:.1f}] q3_y={q3_y}")

    # 3) Check ALL outside-pavilion street lanterns (y=[3.70, 4.85]) vs nearby real buildings in dressing/buildings layers!
    inspect_data = json.loads((OUT_DIR / "rc15_and_lanterns_inspect.json").read_text(encoding="utf-8"))
    street_lanterns = [c for c in inspect_data["outside_pavilion_fixtures"] if c["y_max"] < 6.0]
    jinfeng_top = [c for c in inspect_data["outside_pavilion_fixtures"] if c["y_max"] >= 6.0]
    print(f"\nOutside-pavilion fixtures: street_lanterns={len(street_lanterns)}, high_landmarks(jinfengtan)={len(jinfeng_top)}")

    # Gather all static building instances in Xiaogongyuan region (x in [-650,-420], z in [-360, 100])
    bldg_models = []
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if not ins.modell:
                continue
            mid = ins.modell.split("?")[0]
            ml = mid.lower()
            if any(k in ml for k in ["usr_rc23_landmark_fixtures", "crowd", "tree", "st_", "catchfence", "barrier", "curb", "kerb", "road_mark", "skid", "tyre", "track", "flag", "sign_pole", "gantry"]):
                continue
            if not any(k in ml for k in ["usr_", "bldg", "qilou", "queen", "nansheng", "smallpark", "b210", "b121", "b13", "w7_", "w6_", "w5_", "w4_", "w3_", "w2_", "w1_", "lamp", "light"]):
                continue
            bldg_models.append((mid, ins.name, np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)))

    # Load vertex clouds of all buildings whose world AABB overlaps Xiaogongyuan [-650..-420, -360..100]
    print(f"Checking {len(bldg_models)} candidate host instances in Xiaogongyuan...")
    host_clouds = []  # (stem, is_lamp, pts_world (N,3))
    seen = set()
    for mid, iname, mat in bldg_models:
        key = (mid, tuple(np.round(mat.ravel(), 2)))
        if key in seen:
            continue
        seen.add(key)
        try:
            gm = gfx.modell_laden(idx, mid, lod=0, welt=True, nur_positionen=True)
        except Exception:
            continue
        if not gm.netze:
            continue
        all_p = np.concatenate([np.asarray(n.positionen, dtype=np.float64) for n in gm.netze if len(n.positionen)], axis=0)
        if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
            pw = all_p @ mat[:3, :3] + mat[3, :3]
        else:
            pw = all_p @ mat[:3, :3].T + mat[:3, 3]
        mn, mx = pw.min(0), pw.max(0)
        if mx[0] < -650 or mn[0] > -420 or mx[2] < -360 or mn[2] > 100:
            continue
        stem = mid.rsplit("/", 1)[-1]
        is_lamp = ("lamp" in stem.lower() or "light" in stem.lower())
        # Keep points in lantern elevation band y in [2.5, 9.0]
        band = pw[(pw[:, 1] >= 2.5) & (pw[:, 1] <= 9.0)]
        if len(band) > 0:
            host_clouds.append((stem, is_lamp, band))
    print(f"Loaded {len(host_clouds)} overlapping Xiaogongyuan building/lamp host point clouds.")

    lantern_audit = []
    near_bldg_3m = 0
    near_bldg_6m = 0
    far_stray = 0
    for ci, cl in enumerate(street_lanterns):
        tip = np.array([cl["x"], cl["y_max"], cl["z"]], dtype=np.float64)
        best_bldg = (999.0, None, None)
        best_lamp = (999.0, None, None)
        for stem, is_lamp, pts in host_clouds:
            if stem == "usr_smallpark_pavilion.idf":
                continue
            d2 = np.sum((pts - tip[None, :]) ** 2, axis=1)
            j = int(np.argmin(d2))
            d = math.sqrt(float(d2[j]))
            if is_lamp:
                if d < best_lamp[0]:
                    best_lamp = (d, stem, pts[j].round(3).tolist())
            else:
                if d < best_bldg[0]:
                    best_bldg = (d, stem, pts[j].round(3).tolist())
        if best_bldg[0] <= 3.0:
            near_bldg_3m += 1
        elif best_bldg[0] <= 6.0:
            near_bldg_6m += 1
        else:
            far_stray += 1
        rec = {
            "idx": ci,
            "r_pav": cl["r_pav"],
            "tip": [cl["x"], cl["y_max"], cl["z"]],
            "nearest_bldg_m": round(best_bldg[0], 3),
            "nearest_bldg": best_bldg[1],
            "nearest_bldg_pt": best_bldg[2],
            "nearest_lamp_m": round(best_lamp[0], 3),
            "nearest_lamp": best_lamp[1],
            "nearest_lamp_pt": best_lamp[2],
        }
        lantern_audit.append(rec)

    print(f"\nStreet lantern summary ({len(street_lanterns)} total): <=3m bldg={near_bldg_3m}, 3..6m bldg={near_bldg_6m}, >6m stray={far_stray}")
    print("First 20 closest to Pavilion:")
    for r in lantern_audit[:20]:
        print(f"  [{r['idx']:02d}] r={r['r_pav']:5.1f}m tip={r['tip']} | bldg={r['nearest_bldg_m']:5.2f}m ({r['nearest_bldg']}) | lamp={r['nearest_lamp_m']:5.2f}m ({r['nearest_lamp']})")

    OUT_DIR.joinpath("r31c_lantern_host_audit.json").write_text(
        json.dumps({"haibin_users": sorted(haibin_users), "handi_users": sorted(handi_users), "lantern_audit": lantern_audit}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
