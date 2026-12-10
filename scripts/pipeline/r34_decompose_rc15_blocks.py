"""Decompose `usr_rc15_p1_zhongshan_bend.idf` (#200) and `usr_rc15_p0_zhaoshang_east.idf` (#116)
into exact spatial building blocks (XZ connected clusters) and check overlap with neighbors!
"""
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

R33B_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33b-pavilion-art-20261209/shantou_n_dev.erp"
ar = erp.open_erp(str(R33B_ERP))
ix = {r.identifier: r for r in ar.resources}


def inspect_idf(name: str, focus_xz: tuple[float, float]):
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{name}"
    mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
    m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
    vb0 = g.GfxPuffer.aus_ressource(ix[m0.vb_kennungen[0]])
    ib = g.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, vb0.stride // 4)[:, :3]
    print(f"\n================ {name} (lods={len(mod.mesh_kennungen)}, draws={len(m0.zeichnungen)}, verts={len(pos)}) ================")

    # Gather all triangles across all draws and cluster by 2D XZ proximity (grid 1.5m)
    all_tris = []
    for zi, z in enumerate(m0.zeichnungen):
        tn = m0.teilnetze[z.teilnetz]
        ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        tris = ids.reshape(-1, 3)
        pts = pos[tris]
        print(f"  draw {zi}: tris={len(tris):5d} min={pts.min((0,1)).round(2).tolist()} max={pts.max((0,1)).round(2).tolist()}")
        for t_i, p in enumerate(pts):
            all_tris.append((zi, t_i, p))

    # Quantize triangle centroids onto 1.0m XZ grid and BFS connected components
    cells = {}
    for idx, (zi, t_i, p) in enumerate(all_tris):
        c = p.mean(0)
        gx, gz = int(np.floor(c[0] / 1.5)), int(np.floor(c[2] / 1.5))
        cells.setdefault((gx, gz), []).append(idx)

    visited = set()
    comps = []
    for cell in list(cells.keys()):
        if cell in visited:
            continue
        q = [cell]
        visited.add(cell)
        idxs = []
        while q:
            cx, cz = q.pop()
            idxs.extend(cells[(cx, cz)])
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nb = (cx + dx, cz + dz)
                    if nb in cells and nb not in visited:
                        visited.add(nb)
                        q.append(nb)
        pts_c = np.concatenate([all_tris[i][2] for i in idxs], axis=0)
        by_d = {}
        for i in idxs:
            by_d[all_tris[i][0]] = by_d.get(all_tris[i][0], 0) + 1
        d_focus = float(np.hypot(pts_c[:, 0].mean() - focus_xz[0], pts_c[:, 2].mean() - focus_xz[1]))
        comps.append((d_focus, len(idxs), by_d, pts_c.min(0), pts_c.max(0)))

    comps.sort()
    print(f"  Connected XZ building blocks: {len(comps)}")
    for ci, (df, ntri, by_d, mn, mx) in enumerate(comps):
        print(f"    comp {ci:2d}: dist_to_focus={df:6.1f}m | tris={ntri:5d} {by_d} | X=[{mn[0]:7.2f},{mx[0]:7.2f}] Y=[{mn[1]:5.2f},{mx[1]:5.2f}] Z=[{mn[2]:7.2f},{mx[2]:7.2f}]")


inspect_idf("usr_rc15_p1_zhongshan_bend.idf", (199.37, -265.29))
inspect_idf("usr_rc15_p0_zhaoshang_east.idf", (-386.11, 367.34))
