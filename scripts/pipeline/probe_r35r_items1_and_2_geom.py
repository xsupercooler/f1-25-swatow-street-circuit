import sys, math
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")
ar = erp.ErpFile.open(ST)

def get_world_verts(idf_base, mat16=None):
    rv = ar.find(idf_base + "?lod=all&vb=0")
    if rv is None:
        return None
    pts = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3).copy()
    if mat16 is not None and len(mat16) == 16:
        M = np.array(mat16, dtype=np.float64).reshape(4, 4)
        h = np.hstack([pts, np.ones((len(pts), 1), dtype=np.float64)])
        pts = (h @ M)[:, :3].astype(np.float32)
    return pts

def get_mesh_draws(idf_base):
    rm = ar.find(idf_base + "?lod=0&mesh")
    ri = ar.find(idf_base + "?lod=all&ib=0")
    if rm is None or ri is None:
        return None, None
    mesh = gfx.GfxMesh.aus_bytes(rm.data())
    ib_buf = gfx.GfxPuffer.aus_ressource(ri)
    idx_u16 = np.asarray(ib_buf.indizes(), dtype=np.int64)
    return mesh, idx_u16

# 1. Inspect usr_rc15_p2_infill_misc & all instances near [440, 226]
print("=== 1. ITEM #1: PROTRUDING BUILDING usr_rc15_p2_infill_misc AROUND [440.9, 226.5] ===")
infill_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p2_infill_misc.idf"
r_dress = ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer")
pk_d = pkg.lesen(r_dress.data())
infill_inst = None
brake_insts = []
other_sign_insts = []
for inst in pk_d.instanzen():
    nm = inst.name
    mdl = inst.modell or ""
    if "usr_rc15_p2_infill_misc" in mdl or "usr_rc15_p2_infill_misc" in nm:
        infill_inst = inst
        print(f"  Instance: {nm}, model={mdl}, mat_pos={inst.matrix[12:15] if inst.matrix else None}")
    if "brake_marker" in mdl.lower() or "bremsmarker" in nm.lower():
        brake_insts.append(inst)
    elif any(k in (nm + " " + mdl).lower() for k in ["sign", "board", "marker", "post", "pole", "gantry", "flag"]):
        other_sign_insts.append(inst)

# Check connected components of usr_rc15_p2_infill_misc!
pts = get_world_verts(infill_base, infill_inst.matrix if infill_inst else None)
mesh, ib = get_mesh_draws(infill_base)
print(f"  verts={len(pts)}, teilnetze={len(mesh.teilnetze)}")
for di, dr in enumerate(mesh.teilnetze):
    print(f"    teilnetz[{di}]: mat={dr.material} start={dr.start_index} cnt={dr.index_anzahl} base_v={dr.basis_vertex}")

# Build adjacency via quantized positions (5cm grid) to separate physical buildings!
from collections import defaultdict, deque
q = np.round(pts * 20.0).astype(np.int64)
pos_to_verts = defaultdict(list)
for vi in range(len(pts)):
    pos_to_verts[tuple(q[vi])].append(vi)

adj = defaultdict(set)
all_tris = []
for di, dr in enumerate(mesh.teilnetze):
    tris = ib[dr.start_index:dr.start_index + dr.index_anzahl].reshape(-1, 3) + dr.basis_vertex
    for a, b, c in tris:
        a, b, c = int(a), int(b), int(c)
        all_tris.append((di, a, b, c))
        adj[a].add(b); adj[a].add(c)
        adj[b].add(a); adj[b].add(c)
        adj[c].add(a); adj[c].add(b)
for vs in pos_to_verts.values():
    if len(vs) > 1:
        v0 = vs[0]
        for v1 in vs[1:]:
            adj[v0].add(v1); adj[v1].add(v0)

visited = np.zeros(len(pts), dtype=bool)
comps = []
for v in range(len(pts)):
    if not visited[v]:
        comp = []
        dq = deque([v])
        visited[v] = True
        while dq:
            u = dq.popleft()
            comp.append(u)
            for nb in adj[u]:
                if not visited[nb]:
                    visited[nb] = True
                    dq.append(nb)
        comp = np.array(comp, dtype=np.int32)
        cpts = pts[comp]
        comps.append((comp, cpts.min(0), cpts.max(0)))

print(f"  Connected physical building components in usr_rc15_p2_infill_misc: {len(comps)}")
for ci, (comp, mn, mx) in enumerate(comps):
    near = (mx[0] > 400 and mn[0] < 480 and mx[2] > 180 and mn[2] < 260)
    if near or len(comps) <= 25:
        mark = " <--- SE CORNER TARGET!!" if near else ""
        print(f"    comp[{ci:2d}]: verts={len(comp):4d}  X=[{mn[0]:7.2f}..{mx[0]:7.2f}]  Y=[{mn[1]:5.2f}..{mx[1]:5.2f}]  Z=[{mn[2]:7.2f}..{mx[2]:7.2f}]{mark}")

# Also inspect road & barrier near [440, 226]!
road_pts = []
bar_pts = []
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        pk = pkg.lesen(r.data())
        for inst in pk.instanzen():
            if not inst.modell: continue
            base = inst.modell.split("?")[0]
            if "por_track_a" in base or "por_line_a" in base:
                vp = get_world_verts(base, inst.matrix)
                if vp is not None: road_pts.append(vp)
            if "ea_barrier" in base or "catchfence" in base:
                vp = get_world_verts(base, inst.matrix)
                if vp is not None:
                    # keep low barrier pts (Y < 2.5)
                    m_low = (vp[:, 1] > -0.5) & (vp[:, 1] < 2.5)
                    if m_low.any(): bar_pts.append(vp[m_low])

road_all = np.vstack(road_pts)
bar_all = np.vstack(bar_pts)
m_se_r = (road_all[:,0] > 410) & (road_all[:,0] < 470) & (road_all[:,2] > 205) & (road_all[:,2] < 255)
m_se_b = (bar_all[:,0] > 410) & (bar_all[:,0] < 470) & (bar_all[:,2] > 205) & (bar_all[:,2] < 255)
print(f"\n  SE corner road verts: {m_se_r.sum()}  X=[{road_all[m_se_r,0].min():.2f}..{road_all[m_se_r,0].max():.2f}] Z=[{road_all[m_se_r,2].min():.2f}..{road_all[m_se_r,2].max():.2f}]")
print(f"  SE corner barrier verts: {m_se_b.sum()}  X=[{bar_all[m_se_b,0].min():.2f}..{bar_all[m_se_b,0].max():.2f}] Z=[{bar_all[m_se_b,2].min():.2f}..{bar_all[m_se_b,2].max():.2f}]")

# Check exact Z of barrier & road along X in [424..456] at 4m bins
print("  SE corner cross-section by X:")
for x0 in range(424, 456, 4):
    mr = m_se_r & (road_all[:,0] >= x0) & (road_all[:,0] < x0+4)
    mb = m_se_b & (bar_all[:,0] >= x0) & (bar_all[:,0] < x0+4)
    rz = f"[{road_all[mr,2].min():.2f}..{road_all[mr,2].max():.2f}]" if mr.any() else "none"
    bz = f"[{bar_all[mb,2].min():.2f}..{bar_all[mb,2].max():.2f}]" if mb.any() else "none"
    print(f"    X=[{x0}..{x0+4}]: road_Z={rz:18s}  barrier_Z={bz}")

# 2. Inspect Item #2: por_dressing_brake_marker_a.idf local geometry & ALL 41 instances
print(f"\n=== 2. ITEM #2: ALL {len(brake_insts)} BRAKING MARKER BOARDS ===")
bm_base = brake_insts[0].modell.split("?")[0]
bm_local = get_world_verts(bm_base, None)
print(f"  Model: {bm_base}")
print(f"  Local bbox: X=[{bm_local[:,0].min():.3f}..{bm_local[:,0].max():.3f}]  Y=[{bm_local[:,1].min():.3f}..{bm_local[:,1].max():.3f}]  Z=[{bm_local[:,2].min():.3f}..{bm_local[:,2].max():.3f}]")

# Also check braking_boards.layer if it exists!
r_bb = ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-braking_boards.layer")
if r_bb:
    pk_bb = pkg.lesen(r_bb.data())
    print(f"  shantou_n_dev-braking_boards.layer instances: {len(pk_bb.instanzen())}")

# Check ALL 41 braking boards against track centerline/road & barriers
# Build 2D KDTree-like check using road_all (subsampled to 0.5m grid) and bar_all (subsampled)
r_grid = np.unique(np.round(road_all[:, [0, 2]] * 2.0) / 2.0, axis=0)
b_grid = np.unique(np.round(bar_all[:, [0, 2]] * 4.0) / 4.0, axis=0)

print(f"  Road 2D grid pts={len(r_grid)}, Barrier 2D grid pts={len(b_grid)}")
inside_cnt = 0
for bi, inst in enumerate(brake_insts):
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    p = M[3, :3]
    p2 = np.array([p[0], p[2]])
    # nearest barrier pt
    db2 = np.sum((b_grid - p2)**2, axis=1)
    ib_min = int(np.argmin(db2))
    bp = b_grid[ib_min]
    d_bar = float(np.sqrt(db2[ib_min]))
    # nearest road pt to bp (to define outward normal: road -> barrier)
    dr2_b = np.sum((r_grid - bp)**2, axis=1)
    rp_for_b = r_grid[int(np.argmin(dr2_b))]
    # Also nearest road pt to board itself
    dr2_p = np.sum((r_grid - p2)**2, axis=1)
    d_road = float(np.sqrt(dr2_p.min()))
    # Compute signed distance along outward normal (from road toward barrier):
    # Wait: use local road centroid within 12m of bp so outward vector points strictly away from track center!
    near_r = r_grid[dr2_b < 144.0]
    rc = near_r.mean(axis=0) if len(near_r) > 0 else rp_for_b
    out_v = bp - rc
    nrm = np.linalg.norm(out_v)
    out_u = out_v / nrm if nrm > 1e-6 else np.array([1.0, 0.0])
    signed_behind_bar = float(np.dot(p2 - bp, out_u))  # >0 = behind barrier (safe), <0 = track-side of barrier (BAD!)
    if signed_behind_bar < 0.20:
        inside_cnt += 1
    if bi < 15 or signed_behind_bar >= 0.20:
        print(f"    [{bi:2d}] {inst.name:30s} pos=({p[0]:7.2f},{p[1]:5.2f},{p[2]:7.2f}) d_road={d_road:4.2f}m d_bar={d_bar:4.2f}m behind_bar={signed_behind_bar:+5.2f}m out=({out_u[0]:+.2f},{out_u[1]:+.2f})")
print(f"  Summary: {inside_cnt}/{len(brake_insts)} braking boards have signed_behind_bar < +0.20m!")

print(f"\n=== 3. CHECK OTHER SIGN/POST/POLE INSTANCES IN dressing.layer ({len(other_sign_insts)}) FOR TRACK INTRUSION ===")
other_bad = []
for inst in other_sign_insts:
    if not inst.matrix or len(inst.matrix) != 16: continue
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    p = M[3, :3]
    p2 = np.array([p[0], p[2]])
    dr2 = np.sum((r_grid - p2)**2, axis=1)
    d_road = float(np.sqrt(dr2.min()))
    if d_road < 1.5 and "gantry" not in inst.name.lower() and "overhead" not in (inst.modell or "").lower():
        other_bad.append((d_road, inst.name, (inst.modell or "").split("/")[-1], p))
print(f"  Other non-gantry signs/posts within 1.5m of road: {len(other_bad)}")
for d_r, nm, md, p in sorted(other_bad)[:25]:
    print(f"    d_road={d_r:.2f}m  {nm:35s}  {md:35s}  ({p[0]:.1f},{p[1]:.1f},{p[2]:.1f})")

ar.close()
