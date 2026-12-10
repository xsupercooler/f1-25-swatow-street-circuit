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

bar_xz = np.vstack(bar_pts)[:, [0, 2]]
trk_xz = np.vstack(trk_pts)[:, [0, 2]]
road_xz = np.vstack(road_pts)[:, [0, 2]]
keys = np.round(road_xz * 2.0).astype(np.int32)
_, uidx = np.unique(keys[:, 0] * 100000 + keys[:, 1], return_index=True)
road_grid = road_xz[uidx]

bar_k = np.round(bar_xz * 4.0).astype(np.int32)
_, buidx = np.unique(bar_k[:,0]*100000 + bar_k[:,1], return_index=True)
bar_g = bar_xz[buidx]

print("=== 1. CHECK ALL BUILDINGS IN usr_rc15_p2_infill_misc ACROSS ENTIRE CIRCUIT ===")
infill_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p2_infill_misc.idf"
pts = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(infill_base + "?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)

def nn_dist(pts_a, pts_b):
    out_d = np.empty(len(pts_a), dtype=np.float64)
    out_i = np.empty(len(pts_a), dtype=np.int64)
    for s in range(0, len(pts_a), 256):
        chunk = pts_a[s:s+256]
        d2 = np.sum((chunk[:, None, :] - pts_b[None, :, :])**2, axis=2)
        idx = np.argmin(d2, axis=1)
        out_i[s:s+256] = idx
        out_d[s:s+256] = np.sqrt(d2[np.arange(len(chunk)), idx])
    return out_d, out_i

# Subsample road_grid to 1.0m for fast numpy NN
rk1 = np.round(road_grid).astype(np.int32)
_, r1i = np.unique(rk1[:,0]*100000 + rk1[:,1], return_index=True)
road_1m = road_grid[r1i]
d_all, _ = nn_dist(pts[:, [0, 2]], road_1m)
close_mask = d_all < 2.5
print(f"Infill vertices within 2.5m of road asphalt: {close_mask.sum()} / {len(pts)}")
if close_mask.any():
    cp = pts[close_mask]
    # Group by 30m grid cells
    cells = {}
    for v, d in zip(cp, d_all[close_mask]):
        key = (int(v[0]//30)*30, int(v[2]//30)*30)
        cells.setdefault(key, []).append((d, v[0], v[2]))
    for k, arr in sorted(cells.items()):
        ds = [x[0] for x in arr]
        xs = [x[1] for x in arr]
        zs = [x[2] for x in arr]
        print(f"  Cluster cell {k}: n_verts={len(arr):4d} min_d_road={min(ds):.2f}m  X=[{min(xs):.1f}..{max(xs):.1f}] Z=[{min(zs):.1f}..{max(zs):.1f}]")

print("\n=== 2. CHECK ALL OTHER BUILDING MODELS NEAR SE CORNER [375..465, 195..270] ===")
r_dress = ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer")
pk_d = pkg.lesen(r_dress.data())
for inst in pk_d.instanzen():
    if not inst.modell or not inst.matrix: continue
    if any(k in inst.modell.lower() for k in ("lamp", "light", "fence", "catchfence", "road_markings", "paving", "rig_", "mast_", "infill_misc")):
        continue
    base = inst.modell.split("?")[0]
    rv = ar.find(base + "?lod=all&vb=0")
    if rv is None: continue
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    vp = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3)
    w = vp @ M[:3, :3] + M[3, :3]
    hit = (w[:,0] > 375) & (w[:,0] < 465) & (w[:,2] > 195) & (w[:,2] < 270)
    if hit.any():
        hw = w[hit]
        print(f"  {inst.name:48s} X=[{hw[:,0].min():.1f}..{hw[:,0].max():.1f}] Y=[{hw[:,1].min():.1f}..{hw[:,1].max():.1f}] Z=[{hw[:,2].min():.1f}..{hw[:,2].max():.1f}]")

print("\n=== 3. CHECK BARRIER THICKNESS & OUTWARD CLEARANCE FOR ALL 41 BRAKING BOARDS ===")
# Gather low building vertices for collision check
bldg_pts = []
for inst in pk_d.instanzen():
    mod = (inst.modell or "").lower()
    if not mod or not inst.matrix: continue
    if any(k in mod for k in ("bldg", "building", "infill", "smallpark", "fac_", "store", "shop", "tower", "podium", "grandstand")):
        base = inst.modell.split("?")[0]
        rv = ar.find(base + "?lod=all&vb=0")
        if rv is None: continue
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        vp = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3)
        w = vp @ M[:3, :3] + M[3, :3]
        m = (w[:,1] >= 0.5) & (w[:,1] <= 3.5)
        if m.any():
            bldg_pts.append(w[m][:, [0, 2]])
bldg_xz = np.vstack(bldg_pts) if bldg_pts else np.zeros((1, 2))

brake_insts = [inst for inst in pk_d.instanzen() if "brake_marker" in (inst.modell or "").lower()]
print(f"Checking {len(brake_insts)} brake markers for barrier width & building clearance:")
tight = 0
for i, inst in enumerate(brake_insts):
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    p = M[3, :3]
    p2 = np.array([p[0], p[2]])
    ib = int(np.argmin(np.sum((bar_g - p2)**2, axis=1)))
    bp = bar_g[ib]
    # Barrier tangent & outward normal
    near_b = bar_g[np.linalg.norm(bar_g - bp, axis=1) < 4.0]
    centered = near_b - near_b.mean(axis=0)
    _, eigvecs = np.linalg.eigh(centered.T @ centered)
    tang = eigvecs[:, 1]
    norm = np.array([-tang[1], tang[0]])
    near_t = trk_xz[np.linalg.norm(trk_xz - bp, axis=1) < 18.0]
    tc = near_t.mean(axis=0) if len(near_t) else trk_xz[int(np.argmin(np.sum((trk_xz - bp)**2, axis=1)))]
    if np.dot(norm, bp - tc) < 0:
        norm = -norm
    # Measure barrier outer face along norm from bp (all barrier pts within 1.5m along tangent)
    rel = near_b - bp
    along_t = np.abs(rel @ tang)
    slab = rel[along_t < 1.5] @ norm
    bar_inner = float(slab.min())
    bar_outer = float(slab.max())
    lz = np.array([M[2,0], M[2,2]])
    dot_z = float(np.dot(lz, norm))
    new_off = (bar_outer + 0.35) if dot_z < 0 else (bar_outer + 0.95)
    new_p2 = bp + new_off * norm
    d_bldg = float(np.sqrt(np.min(np.sum((bldg_xz - new_p2)**2, axis=1))))
    d_road_new = float(np.sqrt(np.min(np.sum((road_1m - new_p2)**2, axis=1))))
    if d_bldg < 0.8 or i < 8:
        if d_bldg < 0.8: tight += 1
        print(f"  [{i:2d}] {inst.name:28s} bar=[{bar_inner:+.2f}..{bar_outer:+.2f}] dotZ={dot_z:+.1f} off={new_off:.2f}m -> d_road={d_road_new:.2f}m d_bldg={d_bldg:.2f}m")
print(f"Total boards with d_bldg < 0.8m at proposed pos: {tight}")

ar.close()
