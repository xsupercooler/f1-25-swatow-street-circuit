"""Exact per-lantern audit of ALL 71 outdoor street lanterns in usr_rc23_landmark_fixtures.idf on frozen r30d.
Fixes the r30e `<0.05m` flush-wall bug by using the nearest real building triangle's outward face normal
when a lantern sits flush/embedded against a facade (e.g. #280 at 7mm!), and classifies EVERY lantern
with exact host building, triangle distance, horizontal distance, wall normal, eave/bracket feasibility,
and whether any open-plaza lantern truly has no building within reach.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, pkg
from rc06_r30e_visualpolish_rc15_and_lanterns import read_model_slots, closest_point_on_triangles

SRC_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30d-cubemapfix-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
CX_P, CZ_P = -464.49164, -144.99457


def main():
    ar = erp.open_erp(str(SRC_ERP))
    idx = gfx.RessourcenIndex([str(SRC_ERP)])
    fix_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
    _, slots = read_model_slots(ar, fix_base)

    # Load ALL real building triangles in Xiaogongyuan (y in [2.5, 7.8])
    skip_kw = [
        "landmark_fixtures", "night_lights", "usr_smallpark_pavilion", "crowd", "st_", "tree",
        "catchfence", "barrier", "curb", "kerb", "road_mark", "skid", "tyre", "track_surface",
        "flag_", "gantry", "podium", "garage", "marshal", "pit_", "sponsor", "sign_pole", "lamp", "light",
    ]
    bldg_v0, bldg_v1, bldg_v2, bldg_names = [], [], [], []
    loaded = {}

    def xform(pts, mat):
        if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
            return pts @ mat[:3, :3] + mat[3, :3]
        return pts @ mat[:3, :3].T + mat[:3, 3]

    for lname in ["shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"]:
        lr = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if lr is None:
            continue
        for ins in pkg.lesen(lr.data()).instanzen():
            if not ins.modell:
                continue
            mid = ins.modell.split("?")[0]
            st = mid.rsplit("/", 1)[-1]
            if any(k in st.lower() for k in skip_kw):
                continue
            if mid not in loaded:
                try:
                    loaded[mid] = gfx.modell_laden(idx, mid, lod=0, welt=True)
                except Exception:
                    loaded[mid] = None
            mg = loaded[mid]
            if mg is None or not mg.netze:
                continue
            mat = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
            a0 = np.asarray(mg.modell.aabb_min, dtype=np.float64)
            a1 = np.asarray(mg.modell.aabb_max, dtype=np.float64)
            cs = np.array([[a0[0],a0[1],a0[2]],[a1[0],a0[1],a0[2]],[a0[0],a1[1],a0[2]],[a1[0],a1[1],a0[2]],
                           [a0[0],a0[1],a1[2]],[a1[0],a0[1],a1[2]],[a0[0],a1[1],a1[2]],[a1[0],a1[1],a1[2]]])
            cw = xform(cs, mat)
            if cw[:, 0].max() < -660 or cw[:, 0].min() > -420 or cw[:, 2].max() < -360 or cw[:, 2].min() > 100:
                continue
            for n in mg.netze:
                if len(n.positionen) == 0 or len(n.dreiecke) == 0:
                    continue
                pw = xform(np.asarray(n.positionen, dtype=np.float64), mat)
                tr = np.asarray(n.dreiecke, dtype=np.int32)
                t0, t1, t2 = pw[tr[:, 0]], pw[tr[:, 1]], pw[tr[:, 2]]
                ymax = np.maximum(np.maximum(t0[:, 1], t1[:, 1]), t2[:, 1])
                ymin = np.minimum(np.minimum(t0[:, 1], t1[:, 1]), t2[:, 1])
                keep = (ymax >= 2.5) & (ymin <= 7.8)
                if np.any(keep):
                    bldg_v0.append(t0[keep]); bldg_v1.append(t1[keep]); bldg_v2.append(t2[keep])
                    bldg_names.extend([st] * int(keep.sum()))

    V0 = np.concatenate(bldg_v0, axis=0)
    V1 = np.concatenate(bldg_v1, axis=0)
    V2 = np.concatenate(bldg_v2, axis=0)
    TC = (V0 + V1 + V2) / 3.0
    FN = np.cross(V1 - V0, V2 - V0)
    FN = FN / np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-8)

    # Extract all 71 outdoor street lantern shells from slot 01
    s0 = slots[0]
    pts = s0["pos"].astype(np.float64)
    tris = s0["tris"]
    qpts = np.round(pts * 1000).astype(np.int64)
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
    comp_tris = {}
    for ti, t in enumerate(tris):
        comp_tris.setdefault(find(int(inv[t[0]])), []).append(ti)

    shells = []
    for tidxs in comp_tris.values():
        vp = pts[np.unique(tris[tidxs].ravel())]
        mn, mx = vp.min(0), vp.max(0)
        ctr = 0.5 * (mn + mx)
        r_pav = math.hypot(ctr[0] - CX_P, ctr[2] - CZ_P)
        if r_pav >= 6.0 and mx[1] < 6.0:
            shells.append({"ctr": ctr, "mn": mn, "mx": mx, "r_pav": r_pav})
    shells.sort(key=lambda s: s["r_pav"])
    assert len(shells) == 71

    catalog = []
    counts = {"flush_under_5cm_fixed_bug": 0, "near_facade_0.05_to_3.5m": 0, "mid_3.5_to_6.5m": 0, "open_plaza_over_6.5m": 0}
    for i, sh in enumerate(shells):
        cx, cy, cz = sh["ctr"]
        tip = np.array([cx, 4.85, cz], dtype=np.float64)
        near = (np.abs(TC[:, 0] - cx) < 12.0) & (np.abs(TC[:, 2] - cz) < 12.0)
        if np.any(near):
            n_idx = np.where(near)[0]
            d3d, p_host, loc_j = closest_point_on_triangles(tip, V0[n_idx], V1[n_idx], V2[n_idx])
            g_j = int(n_idx[loc_j])
            host = bldg_names[g_j]
            f_nrm = FN[g_j]
            dh = math.hypot(cx - p_host[0], cz - p_host[2])
        else:
            d3d, p_host, host, f_nrm, dh = 999.0, None, None, None, 999.0

        if dh < 0.05:
            cat = "flush_under_5cm_fixed_bug"
            action = "anchor_using_wall_face_normal_offset_0.58m"
        elif dh <= 3.5:
            cat = "near_facade_0.05_to_3.5m"
            action = "anchor_to_qilou_facade_with_L_bracket"
        elif dh <= 6.5:
            cat = "mid_3.5_to_6.5m"
            action = "review_move_to_qilou_or_remove"
        else:
            cat = "open_plaza_over_6.5m"
            action = "remove_floating_open_plaza"
        counts[cat] += 1
        catalog.append({
            "idx": i,
            "r_pav_m": round(sh["r_pav"], 2),
            "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
            "orig_rod_tip": [round(cx, 3), 4.85, round(cz, 3)],
            "nearest_bldg": host,
            "dist_3d_m": round(d3d, 4),
            "dist_horiz_m": round(dh, 4),
            "nearest_pt": [round(float(x), 3) for x in p_host] if p_host is not None else None,
            "nearest_face_normal": [round(float(x), 3) for x in f_nrm] if f_nrm is not None else None,
            "category": cat,
            "proposed_action": action,
        })

    print("Exact 71 outdoor lantern classification:", counts)
    print("\nFlush (<5cm) lanterns that r30e mistakenly removed:")
    for c in catalog:
        if c["category"] == "flush_under_5cm_fixed_bug":
            print(f"  [{c['idx']:02d}] r={c['r_pav_m']:5.1f}m tip={c['orig_rod_tip']} dh={c['dist_horiz_m']:.4f}m d3d={c['dist_3d_m']:.4f}m host={c['nearest_bldg']} nrm={c['nearest_face_normal']}")
    print("\nMid (3.5..6.5m) & Open plaza (>6.5m) lanterns:")
    for c in catalog:
        if c["category"] in ("mid_3.5_to_6.5m", "open_plaza_over_6.5m"):
            print(f"  [{c['idx']:02d}] r={c['r_pav_m']:5.1f}m tip={c['orig_rod_tip']} dh={c['dist_horiz_m']:6.2f}m host={c['nearest_bldg']} ({c['category']})")

    out = EVIDENCE / "agy-r32-71-lantern-exact-reclassification.json"
    out.write_text(json.dumps({"counts": counts, "catalog": catalog}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved full 71-lantern reclassification -> {out}")


if __name__ == "__main__":
    main()
