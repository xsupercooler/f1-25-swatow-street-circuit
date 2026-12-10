"""Analyze top far-LOD offenders in `codex-r33a-far-only-row-budget.json` and inspect
the exact triangle area / submesh / material anatomy of `lod=1` on the biggest offenders in frozen r34c!
"""
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as g

EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
R34C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34c-smallpark-night-art-20261209/shantou_n_dev.erp"

b = json.loads((EVIDENCE / "codex-r33a-far-only-row-budget.json").read_text(encoding="utf-8"))
rows = b["rows"]
tot_far_tris = sum(v["triangles"][-1] for v in rows.values())
print(f"Total multi-LOD models: {len(rows)} | total far_exclusive = {b['total_far_only_bytes']/1048576:.2f} MiB | total far_tris = {tot_far_tris:,}")

top_b = sorted(rows.items(), key=lambda kv: -kv[1]["far_exclusive_raw_bytes"])
print(f"\nTop 35 by far_exclusive_raw_bytes (sum = {sum(v['far_exclusive_raw_bytes'] for _, v in top_b[:35])/1048576:.2f} MiB, far_tris = {sum(v['triangles'][-1] for _, v in top_b[:35]):,}):")
for k, v in top_b[:35]:
    nm = k.rsplit("/", 1)[-1]
    t0, t1 = v["triangles"][0], v["triangles"][-1]
    print(f"  {nm:48s} d={v['lod_distances'][0]:5.0f}m  tris {t0:7d}->{t1:7d} ({100*t1/max(t0,1):4.0f}%)  far_excl={v['far_exclusive_raw_bytes']/1048576:5.2f} MiB")

# Now inspect actual triangle-area & thin-bar / micro-detail anatomy of LOD1 on top 8 models in r34c!
ar = erp.open_erp(str(R34C_ERP))
ix = {r.identifier: r for r in ar.resources}
print("\n=== Triangle area anatomy of LOD1 on Top 8 far-exclusive models ===")
for k, v in top_b[:8]:
    nm = k.rsplit("/", 1)[-1]
    mod = g.GfxModell.aus_bytes(ix[k + "?model"].data())
    m1 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[-1]].data())
    vb0 = g.GfxPuffer.aus_ressource(ix[m1.vb_kennungen[0]])
    ib = g.GfxPuffer.aus_ressource(ix[m1.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
    areas = []
    edges = []
    # Also check how many tris in LOD1 are exact subsets of LOD0 vs newly decimated verts!
    m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
    v0_used = set()
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        v0_used.update((ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).tolist())
    v1_used = set()
    for z in m1.zeichnungen:
        tn = m1.teilnetze[z.teilnetz]
        ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        v1_used.update(ids.tolist())
        pts = pos[ids.reshape(-1, 3)]
        e0 = np.linalg.norm(pts[:, 1] - pts[:, 0], axis=1)
        e1 = np.linalg.norm(pts[:, 2] - pts[:, 1], axis=1)
        e2 = np.linalg.norm(pts[:, 0] - pts[:, 2], axis=1)
        a = 0.5 * np.linalg.norm(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]), axis=1)
        areas.append(a)
        edges.append(np.minimum(np.minimum(e0, e1), e2))
    a_all = np.concatenate(areas)
    e_all = np.concatenate(edges)
    shared_v = len(v0_used & v1_used)
    print(
        f"  {nm:40s} LOD1 tris={len(a_all):7d} | v1={len(v1_used):6d} (shared_w_LOD0={shared_v:6d}, excl={len(v1_used)-shared_v:6d}) | "
        f"area<0.02m2={100*(a_all<0.02).mean():4.1f}% <0.05={100*(a_all<0.05).mean():4.1f}% <0.15={100*(a_all<0.15).mean():4.1f}% <0.40={100*(a_all<0.40).mean():4.1f}% | "
        f"minEdge<0.08m={100*(e_all<0.08).mean():4.1f}%"
    )
