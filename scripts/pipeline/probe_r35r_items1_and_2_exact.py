import sys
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

tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()

bar_pts, trk_pts, road_pts = [], [], []
for mi_i, mu in enumerate(tr.materialien):
    nm = mu.rsplit("/", 1)[-1]
    vb0 = tr.material_puffer[mi_i][0]
    puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
    pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
    if nm.startswith("usr_rc05_ea_barrier_"):
        for z in tr.zeichnungen:
            if z.material == mi_i:
                idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                bar_pts.append(pv[np.unique(idx)])
    elif nm in ("por_track_a.material", "por_line_a.material"):
        for z in tr.zeichnungen:
            if z.material == mi_i:
                idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                tris = pv[idx].reshape(-1, 3, 3)
                c = tris.mean(axis=1)
                if nm == "por_track_a.material":
                    trk_pts.append(c)
                road_pts.append(c)
                road_pts.append(0.5 * (tris[:, 0] + tris[:, 1]))
                road_pts.append(0.5 * (tris[:, 1] + tris[:, 2]))
                road_pts.append(0.5 * (tris[:, 2] + tris[:, 0]))

bar_xyz = np.vstack(bar_pts)
bar_xz = bar_xyz[:, [0, 2]]
trk_xz = np.vstack(trk_pts)[:, [0, 2]]
road_xz = np.vstack(road_pts)[:, [0, 2]]
keys = np.round(road_xz * 2.0).astype(np.int32)
_, uidx = np.unique(keys[:, 0] * 100000 + keys[:, 1], return_index=True)
road_grid = road_xz[uidx]

print(f"Loaded terrain: bar_xyz={len(bar_xyz)} (Y=[{bar_xyz[:,1].min():.2f}..{bar_xyz[:,1].max():.2f}]), trk_xz={len(trk_xz)}, road_grid={len(road_grid)}")

print("\n=== 1. ITEM #1: SE CORNER CROSS-SECTION (Building A & B vs Road & Barrier) ===")
# Check barrier & road around X=[380..470], Z=[195..255]
m_b = (bar_xz[:,0] > 380) & (bar_xz[:,0] < 470) & (bar_xz[:,1] > 195) & (bar_xz[:,1] < 255)
m_r = (road_grid[:,0] > 380) & (road_grid[:,0] < 470) & (road_grid[:,1] > 195) & (road_grid[:,1] < 255)
se_b = bar_xz[m_b]
se_r = road_grid[m_r]

infill_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p2_infill_misc.idf"
infill_pts = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(infill_base + "?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)

# Split SE vertices into Building A (X>=420) and Building B (385<=X<420)
m_A = (infill_pts[:,0] >= 420.0) & (infill_pts[:,0] <= 460.0) & (infill_pts[:,2] >= 215.0) & (infill_pts[:,2] <= 255.0)
m_B = (infill_pts[:,0] >= 385.0) & (infill_pts[:,0] < 420.0) & (infill_pts[:,2] >= 195.0) & (infill_pts[:,2] <= 240.0)
print(f"  Building A verts={m_A.sum()} X=[{infill_pts[m_A,0].min():.2f}..{infill_pts[m_A,0].max():.2f}] Z=[{infill_pts[m_A,2].min():.2f}..{infill_pts[m_A,2].max():.2f}]")
print(f"  Building B verts={m_B.sum()} X=[{infill_pts[m_B,0].min():.2f}..{infill_pts[m_B,0].max():.2f}] Z=[{infill_pts[m_B,2].min():.2f}..{infill_pts[m_B,2].max():.2f}]")

# Check road & barrier Z by X bin from 388 to 456!
print("  Cross-section (note: track runs SE->NW or SW->NE? Let's check road Z vs building Z):")
for x0 in range(388, 456, 6):
    mr = (se_r[:,0] >= x0) & (se_r[:,0] < x0+6)
    mb = (se_b[:,0] >= x0) & (se_b[:,0] < x0+6)
    ma = m_A & (infill_pts[:,0] >= x0) & (infill_pts[:,0] < x0+6)
    mbb = m_B & (infill_pts[:,0] >= x0) & (infill_pts[:,0] < x0+6)
    rz = f"[{se_r[mr,1].min():.1f}..{se_r[mr,1].max():.1f}]" if mr.any() else "-"
    bz = f"[{se_b[mb,1].min():.1f}..{se_b[mb,1].max():.1f}]" if mb.any() else "-"
    az = f"[{infill_pts[ma,2].min():.1f}..{infill_pts[ma,2].max():.1f}]" if ma.any() else "-"
    bbz = f"[{infill_pts[mbb,2].min():.1f}..{infill_pts[mbb,2].max():.1f}]" if mbb.any() else "-"
    print(f"    X=[{x0}..{x0+6}]: roadZ={rz:15s} barZ={bz:15s} BldgA_Z={az:15s} BldgB_Z={bbz}")

# Also check if there is ANOTHER building behind Building A (at larger Z or larger X) so we don't collide when pushing back!
r_dress = ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer")
pk_d = pkg.lesen(r_dress.data())
print("\n  Check ALL other buildings near [420..460, 215..265]:")
for inst in pk_d.instanzen():
    if not inst.modell or "usr_rc15_p2_infill_misc" in inst.modell: continue
    base = inst.modell.split("?")[0]
    rv = ar.find(base + "?lod=all&vb=0")
    if rv is None or not inst.matrix: continue
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    vp = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3)
    w = vp @ M[:3, :3] + M[3, :3]
    hit = (w[:,0] > 415) & (w[:,0] < 465) & (w[:,2] > 215) & (w[:,2] < 270)
    if hit.any():
        hw = w[hit]
        print(f"    {inst.name:42s} X=[{hw[:,0].min():.1f}..{hw[:,0].max():.1f}] Y=[{hw[:,1].min():.1f}..{hw[:,1].max():.1f}] Z=[{hw[:,2].min():.1f}..{hw[:,2].max():.1f}]")

print("\n=== 2. ITEM #2: BRAKING MARKER BOARD LOCAL GEOMETRY & ALL 41 INSTANCES ===")
brake_insts = [inst for inst in pk_d.instanzen() if "brake_marker" in (inst.modell or "").lower()]
bm_base = brake_insts[0].modell.split("?")[0]
bm_v = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(bm_base + "?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
print(f"  por_dressing_brake_marker_a.idf verts={len(bm_v)}")
print(f"    Local X=[{bm_v[:,0].min():.3f}..{bm_v[:,0].max():.3f}]  Y=[{bm_v[:,1].min():.3f}..{bm_v[:,1].max():.3f}]  Z=[{bm_v[:,2].min():.3f}..{bm_v[:,2].max():.3f}]")
# Check where pole vs sign panel are in Y
low_v = bm_v[bm_v[:,1] < 1.3]
high_v = bm_v[bm_v[:,1] >= 1.3]
print(f"    Pole (Y<1.3): X=[{low_v[:,0].min():.3f}..{low_v[:,0].max():.3f}] Z=[{low_v[:,2].min():.3f}..{low_v[:,2].max():.3f}]")
print(f"    Sign (Y>=1.3): X=[{high_v[:,0].min():.3f}..{high_v[:,0].max():.3f}] Y=[{high_v[:,1].min():.3f}..{high_v[:,1].max():.3f}] Z=[{high_v[:,2].min():.3f}..{high_v[:,2].max():.3f}]")

# Measure EVERY SINGLE ONE of the 41 braking boards vs nearest barrier & local road!
bar_grid_k = np.round(bar_xz * 4.0).astype(np.int32)
_, buidx = np.unique(bar_grid_k[:,0]*100000 + bar_grid_k[:,1], return_index=True)
bar_g = bar_xz[buidx]

print(f"\n  Auditing all {len(brake_insts)} braking boards (outward vector = road_center -> nearest_barrier):")
stats = []
for i, inst in enumerate(brake_insts):
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    p = M[3, :3]
    p2 = np.array([p[0], p[2]])
    # Nearest barrier vertex to board
    db = np.linalg.norm(bar_g - p2, axis=1)
    ib = int(np.argmin(db))
    bp = bar_g[ib]
    # Road points within 18m of bp
    dr = np.linalg.norm(trk_xz - bp, axis=1)
    near_t = trk_xz[dr < 18.0]
    if len(near_t) == 0:
        near_t = trk_xz[np.argsort(dr)[:5]]
    tc = near_t.mean(axis=0)
    # Better outward normal: tangent of barrier around bp!
    b_near = bar_g[np.linalg.norm(bar_g - bp, axis=1) < 4.0]
    if len(b_near) >= 3:
        # PCA principal direction = barrier tangent
        centered = b_near - b_near.mean(axis=0)
        cov = centered.T @ centered
        eigvals, eigvecs = np.linalg.eigh(cov)
        tang = eigvecs[:, 1]  # largest eigenvalue = tangent along barrier
        norm = np.array([-tang[1], tang[0]])
        # Orient norm AWAY from track centerline tc
        if np.dot(norm, bp - tc) < 0:
            norm = -norm
    else:
        v = bp - tc
        norm = v / max(np.linalg.norm(v), 1e-6)
    signed = float(np.dot(p2 - bp, norm))  # >0 = behind barrier, <0 = track side of barrier
    # Also check barrier height at bp
    b_close3 = bar_xyz[np.linalg.norm(bar_xz - bp, axis=1) < 1.5]
    by_max = float(b_close3[:,1].max()) if len(b_close3) > 0 else 1.2
    # Also check which local axis of M aligns with norm!
    lx = np.array([M[0,0], M[0,2]])
    lz = np.array([M[2,0], M[2,2]])
    stats.append((i, inst.name, p, bp, norm, signed, by_max, float(np.dot(lz, norm))))
    print(f"    [{i:2d}] {inst.name:28s} p=({p[0]:7.2f},{p[1]:5.2f},{p[2]:7.2f}) signed={signed:+5.2f}m bar_topY={by_max:4.2f} norm=({norm[0]:+.2f},{norm[1]:+.2f}) dot(Z,norm)={np.dot(lz,norm):+.2f}")

# Check ALL OTHER non-building, non-gantry dressing instances near road!
print("\n=== 3. CHECK ANY OTHER POLE/POST/SIGN/OBJECT ON TRACK ASPHALT (INSIDE BARRIERS) ===")
hits_other = []
for inst in pk_d.instanzen():
    mod = (inst.modell or "").lower()
    if not mod or not inst.matrix or "brake_marker" in mod: continue
    if any(k in mod for k in ("gantry", "bridge", "footbridge", "start", "grid", "kerb", "curb", "track", "line", "asphalt", "pit_entry", "pit_complex", "podium", "fence", "catchfence", "barrier", "infill", "bldg", "building", "smallpark", "sky", "mtn", "water", "grass", "tree", "palm", "shrub", "bush")):
        continue
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    p = M[3, :3]
    if abs(p[0]) < 1e-3 and abs(p[2]) < 1e-3: continue
    d_r = float(np.linalg.norm(road_grid - np.array([p[0], p[2]]), axis=1).min())
    if d_r < 1.2:
        hits_other.append((d_r, inst.name, mod.split("/")[-1], p))
print(f"  Other props within 1.2m of road: {len(hits_other)}")
for dr, nm, md, p in sorted(hits_other)[:20]:
    print(f"    d_road={dr:.2f}m  {nm:35s}  {md:35s}  ({p[0]:.1f},{p[1]:.1f},{p[2]:.1f})")

ar.close()
