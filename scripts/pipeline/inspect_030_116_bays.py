import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, streckenlogik as SL

R34J_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34j-reachable-tex-stream-on-r34i-20261209\shantou_n_dev.erp")
ar = erp.open_erp(R34J_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1) Check #030-08 exact quads (draw 7) & #030 emb
b030 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf"
m030 = gfx.GfxMesh.aus_bytes(by_id[b030 + "?lod=0&mesh"].data())
vbs030 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m030.vb_kennungen]
ib030 = gfx.GfxPuffer.aus_ressource(by_id[m030.ib_kennungen[0]]).indizes()
pos030 = np.frombuffer(vbs030[0].daten, "<f4").reshape(-1, 3)
uv030 = np.frombuffer(vbs030[3].daten, "<f2").reshape(-1, 4).astype(np.float32)
z7 = m030.zeichnungen[7]
tn7 = m030.teilnetze[z7.teilnetz]
ids7 = (ib030[z7.start_index : z7.start_index + z7.index_anzahl].astype(np.int64) + tn7.basis_vertex).reshape(-1, 3)
print("#030 draw 7 (mat=08) triangles:")
for ti, tri in enumerate(ids7):
    p = pos030[tri]
    u = uv030[tri]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    nl = max(np.linalg.norm(n), 1e-8)
    n /= nl
    print(f"  tri {ti:2d}: n=({n[0]:5.2f},{n[1]:5.2f},{n[2]:5.2f}) X=[{p[:,0].min():6.2f},{p[:,0].max():6.2f}] Y=[{p[:,1].min():4.2f},{p[:,1].max():4.2f}] Z=[{p[:,2].min():6.2f},{p[:,2].max():6.2f}] uv0=[{u[:,0].min():.2f}..{u[:,0].max():.2f}, {u[:,1].min():.2f}..{u[:,1].max():.2f}] uv1=[{u[:,2].mean():.2f},{u[:,3].mean():.2f}]")

# Check #030-08 .emb resource
for r in ar.resources:
    if "yuemei575546344" in r.identifier and "emb" in r.identifier:
        print("  #030 EMB:", r.identifier, r.resource_type)

# 2) Check #116 1F bays relative to maintrack stations 5359m & 5387m!
st = SL.lade(ar, "shantou_n_dev")
pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32)
cum_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
for ts in (5359.65, 5387.47):
    i = int(np.argmin(np.abs(cum_s - ts)))
    i2 = min(len(pts) - 1, i + 2)
    fwd = pts[i2] - pts[i]
    fwd /= max(np.linalg.norm(fwd), 1e-6)
    print(f"\nStation {ts:.2f}m: pos=({pts[i,0]:.1f},{pts[i,2]:.1f}), fwd=({fwd[0]:.2f},{fwd[2]:.2f})")

b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
m116 = gfx.GfxMesh.aus_bytes(by_id[b116 + "?lod=0&mesh"].data())
vbs116 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m116.vb_kennungen]
ib116 = gfx.GfxPuffer.aus_ressource(by_id[m116.ib_kennungen[0]]).indizes()
pos116 = np.frombuffer(vbs116[0].daten, "<f4").reshape(-1, 3)
z1 = m116.zeichnungen[1]
tn1 = m116.teilnetze[z1.teilnetz]
ids1 = (ib116[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
p1 = pos116[ids1]
ym = p1[:, :, 1].mean(axis=1)
# Extract 1F rectangles (Y < 4.5) grouped by centroid XZ rounded to 0.5m
p1f = p1[ym < 4.5]
# Pair triangles into quads by centroid
bays = {}
for tri in p1f:
    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    nl = max(np.linalg.norm(n), 1e-8)
    n /= nl
    cx, cz = float(tri[:, 0].mean()), float(tri[:, 2].mean())
    key = (round(cx, 0), round(cz, 0))
    bays.setdefault(key, []).append((tri, n))

print(f"\n#116 1F bays ({len(bays)}):")
# Sort by Z then X, print those facing track (d < 45m to track near 5300..5450m)
t_sel = pts[(cum_s >= 5280) & (cum_s <= 5470)]
bay_list = []
for key, items in bays.items():
    pts_b = np.concatenate([it[0] for it in items], axis=0)
    n_b = np.mean([it[1] for it in items], axis=0)
    n_b /= max(np.linalg.norm(n_b), 1e-6)
    cx, cz = float(pts_b[:, 0].mean()), float(pts_b[:, 2].mean())
    d_trk = float(np.min(np.hypot(t_sel[:, 0] - cx, t_sel[:, 2] - cz)))
    if d_trk < 40.0:
        w = float(np.hypot(pts_b[:, 0].max() - pts_b[:, 0].min(), pts_b[:, 2].max() - pts_b[:, 2].min()))
        bay_list.append((cz, cx, w, round(d_trk, 1), round(float(n_b[0]), 2), round(float(n_b[2]), 2), round(float(pts_b[:, 1].max()), 2)))
bay_list.sort()
print(f"Track-facing 1F bays (d<40m): {len(bay_list)}")
for b in bay_list[:35]:
    print(f"  Z={b[0]:6.1f} X={b[1]:6.1f} w={b[2]:4.2f}m d_trk={b[3]:4.1f}m n=({b[4]:5.2f},{b[5]:5.2f}) y_top={b[6]:.2f}")

# Check #116 EMB resource
for r in ar.resources:
    if "zhaoshang_east" in r.identifier and "emb" in r.identifier:
        print("  #116 EMB:", r.identifier, r.resource_type, len(r.data()))
