"""Compute exact nearest real building/eave/wall/lamp-post anchor for ALL 71 outdoor street lanterns
in usr_rc23_landmark_fixtures.idf (using full static scene AABB + LOD0 vertices on frozen r30c ERP).
Also lists neighboring real buildings around #200 (usr_rc15_p1_zhongshan_bend) and #116 (usr_rc15_p0_zhaoshang_east).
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
]

from ego import erp, grafik as gfx, pkg

R30C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30c-20261209/shantou_n_dev.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r31c_inspect")


def xform(pts: np.ndarray, mat: np.ndarray) -> np.ndarray:
    if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
        return pts @ mat[:3, :3] + mat[3, :3]
    return pts @ mat[:3, :3].T + mat[:3, 3]


def main():
    ar = erp.open_erp(str(R30C_ERP))
    idx = gfx.RessourcenIndex([str(R30C_ERP)])
    inspect_data = json.loads((OUT_DIR / "rc15_and_lanterns_inspect.json").read_text(encoding="utf-8"))
    street_lanterns = [c for c in inspect_data["outside_pavilion_fixtures"] if c["y_max"] < 6.0]

    # Collect ALL static instances from buildings.layer & dressing.layer
    skip_kw = [
        "landmark_fixtures", "night_lights", "usr_smallpark_pavilion", "crowd", "st_", "tree",
        "catchfence", "barrier", "curb", "kerb", "road_mark", "skid", "tyre", "track_surface",
        "flag_", "gantry", "podium", "garage", "marshal", "pit_", "sponsor", "sign_pole",
    ]
    host_clouds = []  # (stem, is_lamp, pts_band)
    loaded_models = {}
    for lname in ["shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"]:
        r = next((x for x in ar.resources if x.identifier.endswith(lname)), None)
        if r is None:
            continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if not ins.modell:
                continue
            mid = ins.modell.split("?")[0]
            stem = mid.rsplit("/", 1)[-1]
            sl = stem.lower()
            if any(k in sl for k in skip_kw):
                continue
            if mid not in loaded_models:
                try:
                    loaded_models[mid] = gfx.modell_laden(idx, mid, lod=0, welt=True, nur_positionen=True)
                except Exception:
                    loaded_models[mid] = None
            gm = loaded_models[mid]
            if gm is None or not gm.netze:
                continue
            mat = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
            # Quick AABB test using gm.modell.aabb_min / aabb_max corners
            a0 = np.asarray(gm.modell.aabb_min, dtype=np.float64)
            a1 = np.asarray(gm.modell.aabb_max, dtype=np.float64)
            corners = np.array([
                [a0[0], a0[1], a0[2]], [a1[0], a0[1], a0[2]], [a0[0], a1[1], a0[2]], [a1[0], a1[1], a0[2]],
                [a0[0], a0[1], a1[2]], [a1[0], a0[1], a1[2]], [a0[0], a1[1], a1[2]], [a1[0], a1[1], a1[2]],
            ])
            cw = xform(corners, mat)
            mn, mx = cw.min(0), cw.max(0)
            if mx[0] < -660 or mn[0] > -420 or mx[2] < -360 or mn[2] > 100:
                continue
            all_p = np.concatenate([np.asarray(n.positionen, dtype=np.float64) for n in gm.netze if len(n.positionen)], axis=0)
            pw = xform(all_p, mat)
            band = pw[(pw[:, 1] >= 3.0) & (pw[:, 1] <= 8.5)]
            if len(band) > 0:
                is_lamp = ("lamp" in sl or "light" in sl)
                host_clouds.append((stem, is_lamp, band))

    print(f"Loaded {len(host_clouds)} overlapping Xiaogongyuan building/lamp host point clouds!")
    bldg_only = [h for h in host_clouds if not h[1]]
    lamp_only = [h for h in host_clouds if h[1]]
    print(f"  buildings/facades={len(bldg_only)}, street_lamps={len(lamp_only)}")

    results = []
    bins = {"bldg_<=1.5m": 0, "bldg_1.5..4m": 0, "bldg_4..8m": 0, "bldg_>8m": 0}
    for ci, cl in enumerate(street_lanterns):
        tip = np.array([cl["x"], cl["y_max"], cl["z"]], dtype=np.float64)
        best_b = (999.0, None, None)
        best_l = (999.0, None, None)
        for stem, is_lamp, pts in host_clouds:
            # Prefer horizontal proximity near y=4.85m
            d2 = np.sum((pts - tip[None, :]) ** 2, axis=1)
            j = int(np.argmin(d2))
            d = math.sqrt(float(d2[j]))
            if is_lamp:
                if d < best_l[0]:
                    best_l = (d, stem, pts[j].round(3).tolist())
            else:
                if d < best_b[0]:
                    best_b = (d, stem, pts[j].round(3).tolist())
        db = best_b[0]
        if db <= 1.5:
            bins["bldg_<=1.5m"] += 1
        elif db <= 4.0:
            bins["bldg_1.5..4m"] += 1
        elif db <= 8.0:
            bins["bldg_4..8m"] += 1
        else:
            bins["bldg_>8m"] += 1
        results.append({
            "idx": ci,
            "r_pav": cl["r_pav"],
            "tip": [cl["x"], cl["y_max"], cl["z"]],
            "nearest_bldg_m": round(db, 3),
            "nearest_bldg": best_b[1],
            "nearest_bldg_pt": best_b[2],
            "nearest_lamp_m": round(best_l[0], 3),
            "nearest_lamp": best_l[1],
            "nearest_lamp_pt": best_l[2],
        })

    print("Distance to nearest building/facade:", bins)
    print("\nClosest 25 street lanterns to Pavilion:")
    for r in results[:25]:
        print(f"  [{r['idx']:02d}] r={r['r_pav']:5.1f}m tip={r['tip']} | bldg={r['nearest_bldg_m']:5.2f}m ({r['nearest_bldg']}) pt={r['nearest_bldg_pt']} | lamp={r['nearest_lamp_m']:5.2f}m ({r['nearest_lamp']})")

    OUT_DIR.joinpath("r31c_exact_71_lantern_anchors.json").write_text(json.dumps({"bins": bins, "lanterns": results}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
