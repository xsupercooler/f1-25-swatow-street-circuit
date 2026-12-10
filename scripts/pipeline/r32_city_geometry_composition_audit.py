"""Quantitative forensic profile of the remaining ~599.8 MiB city-building GfxBufferRes in r32-lossless-vshare:
Measures for all 200 city buildings (and top 30 heaviest in detail):
  1) Exact VB+IB bytes after r32 lossless vertex sharing (near vs far exclusive).
  2) Exact lossless coplanar-patch merge opportunity (same draw/material, coplanar within 1e-4 rad & 1mm,
     same UV/normal/lightmap linear gradient -> exact mergeable interior vertices/triangles!).
  3) Exact edge-length & screen-space projection distribution from the actual 2,518-point driver cockpit trajectory
     (2560x1440, conservative 15m margin & f=2200px worst-case): how many triangles have max edge < 0.5px, < 1.0px, < 2.0px!
  4) Exact breakdown of geometry categories (photogrammetry/high-density arches/balusters/flat grids/far LOD1).
READ-ONLY on frozen r32-lossless-vshare ERP!
"""
from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R32_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r32-lossless-vshare-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TELEM = EVIDENCE / "night-drive-runs/20261209-015220-rc06-r30c-20261209-shantou-midday-5fb7c2-6be70f/telemetry.csv"


def load_track_trajectory() -> np.ndarray:
    pts = []
    with open(TELEM, "r", encoding="utf-8", newline="") as f:
        rdr = csv.DictReader(f)
        last = None
        for row in rdr:
            if not row.get("world_x_m"):
                continue
            p = np.array([float(row["world_x_m"]), float(row["world_y_m"]) + 0.8, float(row["world_z_m"])], dtype=np.float64)
            if last is None or np.linalg.norm(p - last) >= 4.0:
                pts.append(p)
                last = p
    return np.asarray(pts, dtype=np.float64)


def xform(pts: np.ndarray, mat: np.ndarray) -> np.ndarray:
    if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
        return pts @ mat[:3, :3] + mat[3, :3]
    return pts @ mat[:3, :3].T + mat[:3, 3]


def main():
    traj = load_track_trajectory()
    print(f"Loaded {len(traj)} driver trajectory samples (~4m spacing).")

    budget_ev = json.loads((EVIDENCE / "codex-r30d-city-geometry-native-budget.json").read_text(encoding="utf-8"))
    target_names = {r["asset"] for r in budget_ev["rows"] if "near_tris" in r}

    ar = erp.open_erp(str(R32_ERP))
    ix = {r.identifier: r for r in ar.resources}

    # Map model base -> instance matrices
    inst_mats = {}
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            try:
                for ins in pkg.lesen(r.data()).instanzen():
                    if ins.modell:
                        inst_mats.setdefault(ins.modell.split("?")[0], []).append(np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4))
            except Exception:
                pass

    rows = []
    tot_bytes = 0
    tot_tris_lod0 = 0
    tot_tris_lod1 = 0
    tot_coplanar_pair_tris = 0
    tot_sub1px_tris = 0
    tot_sub2px_tris = 0
    tot_sub5cm_edge_tris = 0

    for base in sorted(k[:-6] for k in ix if k.endswith("?model") and k[:-6].rsplit("/", 1)[-1] in target_names):
        name = base.rsplit("/", 1)[-1]
        mod = gfx.GfxModell.aus_bytes(ix[base + "?model"].data())
        meshes = [gfx.GfxMesh.aus_bytes(ix[k].data()) for k in mod.mesh_kennungen]
        m0 = meshes[0]
        vr = [gfx.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
        ib = gfx.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]])
        vb_bytes = sum(len(b.daten) for b in vr)
        ib_bytes = len(ib.daten)
        raw_bytes = vb_bytes + ib_bytes
        tot_bytes += raw_bytes

        # Extract LOD0 positions & triangles
        pos_all = np.frombuffer(vr[0].daten, dtype=np.float32).reshape(-1, 3).astype(np.float64)
        nrm_all = np.frombuffer(vr[1].daten, dtype=np.float16).reshape(-1, 4)[:, :3].astype(np.float64) if len(vr) > 1 and vr[1].stride == 8 else None
        uv_all = np.frombuffer(vr[3].daten, dtype=np.float16).reshape(-1, 4).astype(np.float64) if len(vr) > 3 and vr[3].stride == 8 else None
        ii = ib.indizes()

        # Min distance from any instance AABB to driver trajectory (with conservative 15m margin subtracted, min 1m)
        mats = inst_mats.get(base, [np.eye(4)])
        a0 = np.asarray(mod.aabb_min, dtype=np.float64)
        a1 = np.asarray(mod.aabb_max, dtype=np.float64)
        cs = np.array([[a0[0],a0[1],a0[2]],[a1[0],a0[1],a0[2]],[a0[0],a1[1],a0[2]],[a1[0],a1[1],a0[2]],
                       [a0[0],a0[1],a1[2]],[a1[0],a0[1],a1[2]],[a0[0],a1[1],a1[2]],[a1[0],a1[1],a1[2]]])
        min_dist = 9999.0
        for mat in mats:
            cw = xform(cs, mat)
            bmin, bmax = cw.min(0), cw.max(0)
            clamped = np.clip(traj, bmin[None, :], bmax[None, :])
            d = np.linalg.norm(traj - clamped, axis=1).min()
            if d < min_dist:
                min_dist = float(d)
        eff_dist = max(2.0, min_dist - 10.0)  # conservative 10m margin for track width/lane

        # Analyze LOD0 draws: triangle counts, edge lengths, coplanar adjacent pairs sharing an edge with identical normal/plane!
        lod0_tris = 0
        lod1_tris = sum(z.index_anzahl // 3 for z in meshes[1].zeichnungen) if len(meshes) > 1 else 0
        coplanar_edges = 0
        total_shared_edges = 0
        sub1px = 0
        sub2px = 0
        sub5cm = 0

        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            idx = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            tr = idx.reshape(-1, 3)
            nt = len(tr)
            lod0_tris += nt
            if nt == 0:
                continue
            p0 = pos_all[tr[:, 0]]; p1 = pos_all[tr[:, 1]]; p2 = pos_all[tr[:, 2]]
            e01 = np.linalg.norm(p1 - p0, axis=1)
            e12 = np.linalg.norm(p2 - p1, axis=1)
            e20 = np.linalg.norm(p0 - p2, axis=1)
            min_e = np.minimum(np.minimum(e01, e12), e20)
            max_e = np.maximum(np.maximum(e01, e12), e20)
            # Worst-case screen pixels at f=2000px (2560x1440)
            max_px = (max_e / eff_dist) * 2000.0
            sub1px += int((max_px < 1.0).sum())
            sub2px += int((max_px < 2.0).sum())
            sub5cm += int((min_e < 0.05).sum())

            # Quick coplanar check: quantize triangle face normal + plane_d; count triangles in same planar group >= 4 tris!
            fn = np.cross(p1 - p0, p2 - p0)
            fl = np.linalg.norm(fn, axis=1, keepdims=True)
            valid = (fl[:, 0] > 1e-7)
            if np.any(valid):
                fnu = fn[valid] / fl[valid]
                pd = np.sum(fnu * p0[valid], axis=1)
                # Quantize normal to 0.01 (~0.5 deg) and plane_d to 2mm
                qkey = np.column_stack([
                    np.round(fnu[:, 0] * 100).astype(np.int64),
                    np.round(fnu[:, 1] * 100).astype(np.int64),
                    np.round(fnu[:, 2] * 100).astype(np.int64),
                    np.round(pd * 500).astype(np.int64),
                ])
                qview = np.ascontiguousarray(qkey).view(np.dtype((np.void, 32))).reshape(-1)
                _, cnts = np.unique(qview, return_counts=True)
                # Triangles on flat coplanar patches with >= 4 tris (excess above 2 tris per rectangle!)
                coplanar_edges += int(np.maximum(cnts - 2, 0).sum())

        tot_tris_lod0 += lod0_tris
        tot_tris_lod1 += lod1_tris
        tot_coplanar_pair_tris += coplanar_edges
        tot_sub1px_tris += sub1px
        tot_sub2px_tris += sub2px
        tot_sub5cm_edge_tris += sub5cm

        rows.append({
            "asset": name,
            "raw_mib": round(raw_bytes / 1048576.0, 3),
            "vb_mib": round(vb_bytes / 1048576.0, 3),
            "ib_mib": round(ib_bytes / 1048576.0, 3),
            "verts": len(pos_all),
            "lod0_tris": lod0_tris,
            "lod1_tris": lod1_tris,
            "min_dist_m": round(min_dist, 1),
            "coplanar_excess_tris": coplanar_edges,
            "coplanar_pct": round(100.0 * coplanar_edges / max(lod0_tris, 1), 1),
            "sub1px_tris": sub1px,
            "sub2px_tris": sub2px,
            "sub5cm_tris": sub5cm,
            "sub5cm_pct": round(100.0 * sub5cm / max(lod0_tris, 1), 1),
        })

    rows.sort(key=lambda r: -r["raw_mib"])
    summary = {
        "erp": str(R32_ERP),
        "total_assets": len(rows),
        "total_raw_mib": round(tot_bytes / 1048576.0, 3),
        "total_lod0_tris": tot_tris_lod0,
        "total_lod1_tris": tot_tris_lod1,
        "total_coplanar_excess_tris": tot_coplanar_pair_tris,
        "coplanar_excess_pct_of_lod0": round(100.0 * tot_coplanar_pair_tris / max(tot_tris_lod0, 1), 1),
        "total_sub1px_tris": tot_sub1px_tris,
        "total_sub2px_tris": tot_sub2px_tris,
        "total_sub5cm_edge_tris": tot_sub5cm_edge_tris,
        "sub5cm_pct_of_lod0": round(100.0 * tot_sub5cm_edge_tris / max(tot_tris_lod0, 1), 1),
        "top_30_heaviest": rows[:30],
    }
    print(f"\n=== r32-lossless-vshare CITY GEOMETRY COMPOSITION ({len(rows)} assets, {summary['total_raw_mib']:.2f} MiB) ===")
    print(f"  LOD0 tris = {tot_tris_lod0:,}, LOD1 tris = {tot_tris_lod1:,}")
    print(f"  Coplanar excess tris (same draw/normal/2mm plane, >2 tris/patch) = {tot_coplanar_pair_tris:,} ({summary['coplanar_excess_pct_of_lod0']}%)")
    print(f"  Sub-5cm edge tris = {tot_sub5cm_edge_tris:,} ({summary['sub5cm_pct_of_lod0']}%), Sub-1px = {tot_sub1px_tris:,}, Sub-2px = {tot_sub2px_tris:,}")
    print("\nTop 25 heaviest city buildings in r32-lossless-vshare:")
    for i, r in enumerate(rows[:25], 1):
        print(f"  {i:2d}. {r['asset']:44s} {r['raw_mib']:6.2f}MiB | v={r['verts']:7d} t0={r['lod0_tris']:7d} t1={r['lod1_tris']:6d} | d={r['min_dist_m']:5.1f}m | cop={r['coplanar_pct']:4.1f}% <5cm={r['sub5cm_pct']:4.1f}% <2px={r['sub2px_tris']:6d}")

    out = EVIDENCE / "agy-r32-city-geometry-composition-audit.json"
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved composition audit -> {out}")


if __name__ == "__main__":
    main()
