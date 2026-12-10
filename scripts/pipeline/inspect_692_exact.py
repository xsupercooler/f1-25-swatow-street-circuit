import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

lm_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_hb_landmass_east_city_west_r02.idf"
WX, WY, WZ = 925.4110107421875, 0.0, 590.4630126953125
mod2 = gfx.GfxModell.aus_bytes(by_id[lm_base + "?model"].data())

for lod_i, mk in enumerate(mod2.mesh_kennungen):
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    pos = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)
    print(f"\n=== LOD {lod_i} ({mk}) ===")
    tot = 0
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos[ids]
        c = p.mean(axis=1)
        # Check box around comp 1: localX [-146, -68], localZ [130, 175]
        in_box = (c[:, 0] >= -146.0) & (c[:, 0] <= -68.0) & (c[:, 2] >= 130.0) & (c[:, 2] <= 175.0)
        if in_box.any():
            pb = p[in_box]
            tot += int(in_box.sum())
            print(f"  draw {di} (mat={m.materialnamen[tn.material]}): in_box={in_box.sum():4d}/{len(ids):4d} Y=[{pb[:,:,1].min():.3f},{pb[:,:,1].max():.3f}] lX=[{pb[:,:,0].min():.2f},{pb[:,:,0].max():.2f}] lZ=[{pb[:,:,2].min():.2f},{pb[:,:,2].max():.2f}]")
        # Check if any other triangles are within 15m of this box!
        near_box = (c[:, 0] >= -161.0) & (c[:, 0] <= -53.0) & (c[:, 2] >= 115.0) & (c[:, 2] <= 190.0) & (~in_box)
        if near_box.any():
            pn = p[near_box]
            print(f"    (neighbor within 15m in draw {di}: {near_box.sum()} tris, lX=[{pn[:,:,0].min():.1f},{pn[:,:,0].max():.1f}], lZ=[{pn[:,:,2].min():.1f},{pn[:,:,2].max():.1f}], Y=[{pn[:,:,1].min():.1f},{pn[:,:,1].max():.1f}])")
    print(f"  TOTAL in_box tris (LOD {lod_i}): {tot}")

    # Extract ordered boundary polygon of draw 0 in_box (the 527264692 footprint!)
    if lod_i == 0:
        z0 = m.zeichnungen[0]
        tn0 = m.teilnetze[z0.teilnetz]
        ids0 = (ii[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex).reshape(-1, 3)
        p0 = pos[ids0]
        c0 = p0.mean(axis=1)
        in0 = (c0[:, 0] >= -146.0) & (c0[:, 0] <= -68.0) & (c0[:, 2] >= 130.0) & (c0[:, 2] <= 175.0)
        p_wall = p0[in0]
        # Unique XZ points at base Y < 1.0
        base_pts = p_wall.reshape(-1, 3)
        base_pts = base_pts[base_pts[:, 1] < 1.0]
        uniq = np.unique(np.round(base_pts[:, [0, 2]], 3), axis=0)
        print(f"\n  Unique base XZ vertices of 527264692 ({len(uniq)}):")
        # Extract directed horizontal bottom edges from wall triangles to reconstruct exact ordered polygon loop!
        adj = {}
        for tri in p_wall:
            low = [tuple(np.round(v[[0, 2]], 3).tolist()) for v in tri if v[1] < 1.0]
            if len(low) == 2 and low[0] != low[1]:
                adj.setdefault(low[0], set()).add(low[1])
                adj.setdefault(low[1], set()).add(low[0])
        # Walk loop
        start = sorted(adj.keys())[0]
        loop = [start]
        prev = None
        cur = start
        for _ in range(len(adj) + 2):
            nbs = [n for n in adj[cur] if n != prev]
            if not nbs:
                break
            nxt = nbs[0]
            if nxt == start:
                break
            loop.append(nxt)
            prev, cur = cur, nxt
        print(f"  Reconstructed footprint loop ({len(loop)} pts):")
        for k, (lx, lz) in enumerate(loop):
            print(f"    [{k:2d}] local=({lx:7.2f}, {lz:7.2f})  world=({lx+WX:7.2f}, {lz+WZ:7.2f})")

# Also check what materials usr_hb_landmass_east_city_west_r02 uses!
print("\nLandmass materials:")
for r in ar.resources:
    if "usr_hb_landmass_east_city_west_r02" in r.identifier and r.identifier.endswith(".material"):
        mat = gfx.Material.aus_bytes(r.data())
        print(" ", Path(r.identifier).name, mat.shader, dict(mat.texturen()))
