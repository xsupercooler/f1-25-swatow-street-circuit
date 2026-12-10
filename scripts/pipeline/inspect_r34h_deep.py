import sys
from pathlib import Path
from collections import deque
import numpy as np
from PIL import Image

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gtex

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

# 1) Inspect pavilion 04 texture & UV buffers
for name in ("usr_smallpark_pavilion_02_d.tif", "usr_smallpark_pavilion_04_d.tif"):
    r = next(res for res in ar.resources if res.resource_type == "GfxSurfaceRes" and name in res.identifier)
    tx = gfx.Textur.aus_ressource(r)
    print(f"TEX {r.identifier}: {tx.breite}x{tx.hoehe} mips={tx.mips} fmt={tx.format_info} extern={tx.extern_pfad} ext_mips={tx.extern_mips}")
    try:
        mip0 = gtex.textur_entpacken(tx, mip=0)
        arr = np.asarray(mip0, dtype=np.float32)
        print(f"  RGB mean={arr[:,:,:3].mean((0,1)).round(1).tolist()} p50={np.median(arr[:,:,:3].reshape(-1,3),0).round(1).tolist()}")
    except Exception as e:
        print(f"  (streamed/unpack note: {e})")

pav_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
mod = gfx.GfxModell.aus_bytes(by_id[pav_base + "?model"].data())
m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
ii = ib.indizes()
pos = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)
uv0 = np.frombuffer(vbs[2].daten, "<f4").reshape(vbs[2].anzahl, 2)
uv1 = np.frombuffer(vbs[3].daten, "<f4").reshape(vbs[3].anzahl, 2)
print("\nPavilion slot 02 vs slot 04 detailed geometry + UV0/UV1:")
for di in (6, 8, 9):
    z = m.zeichnungen[di]
    tn = m.teilnetze[z.teilnetz]
    mat_n = m.materialnamen[tn.material]
    ids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    p = pos[ids]
    u0 = uv0[ids]
    u1 = uv1[ids]
    v0, v1, v2 = p[:, 0], p[:, 1], p[:, 2]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    fn = cross / np.maximum(np.linalg.norm(cross, axis=1, keepdims=True), 1e-8)
    yc = p[:, :, 1].mean(axis=1)
    rc = np.hypot(p[:, :, 0].mean(axis=1), p[:, :, 2].mean(axis=1))
    # Break down by tier Y bands: Tier 1 [5.0..7.5], Tier 2 [7.5..9.8], Tier 3 [9.8..12.5]
    print(f"  draw {di} (mat={mat_n}): tris={len(ids)}, area={areas.sum():.2f}, UV0=[u:{u0[:,:,0].min():.2f}..{u0[:,:,0].max():.2f}, v:{u0[:,:,1].min():.2f}..{u0[:,:,1].max():.2f}], UV1=[u1:{u1[:,:,0].min():.3f}..{u1[:,:,0].max():.3f}, v1:{u1[:,:,1].min():.3f}..{u1[:,:,1].max():.3f}]")
    for tname, ylo, yhi in [("Tier1_low", 4.5, 7.35), ("Tier2_mid", 7.35, 9.65), ("Tier3_top", 9.65, 13.0)]:
        sel = (yc >= ylo) & (yc < yhi)
        if sel.any():
            up = sel & (fn[:, 1] > 0.15)
            side = sel & (np.abs(fn[:, 1]) <= 0.15)
            down = sel & (fn[:, 1] < -0.15)
            print(f"    {tname}: tris={sel.sum():5d} area={areas[sel].sum():6.2f} | up={up.sum()}({areas[up].sum():.1f}m2) side={side.sum()}({areas[side].sum():.1f}m2) down={down.sum()}({areas[down].sum():.1f}m2) | R=[{rc[sel].min():.2f},{rc[sel].max():.2f}]")

# 2) Decompose usr_hb_landmass_east_city_west_r02.idf into connected building footprints in world XZ!
lm_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_hb_landmass_east_city_west_r02.idf"
WX, WY, WZ = 925.4110107421875, 0.0, 590.4630126953125
mod2 = gfx.GfxModell.aus_bytes(by_id[lm_base + "?model"].data())
m2 = gfx.GfxMesh.aus_bytes(by_id[mod2.mesh_kennungen[0]].data())
vbs2 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m2.vb_kennungen]
ib2 = gfx.GfxPuffer.aus_ressource(by_id[m2.ib_kennungen[0]])
ii2 = ib2.indizes()
pos2 = np.frombuffer(vbs2[0].daten, "<f4").reshape(vbs2[0].anzahl, 3)

print("\nLandmass usr_hb_landmass_east_city_west_r02 lod=0 slot 01 connected components (in world coords):")
z0 = m2.zeichnungen[0]
tn0 = m2.teilnetze[z0.teilnetz]
ids0 = (ii2[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex).reshape(-1, 3)
p0 = pos2[ids0]
# Quantize XZ at 0.25m to group triangles by footprint
T = len(ids0)
qv = np.round(p0[:, :, [0, 2]] * 4.0).astype(np.int64)
v2t = {}
for ti in range(T):
    for c in range(3):
        k = (int(qv[ti, c, 0]), int(qv[ti, c, 1]))
        v2t.setdefault(k, []).append(ti)
vis = [False] * T
comps = []
for i in range(T):
    if vis[i]:
        continue
    q = deque([i])
    vis[i] = True
    grp = []
    while q:
        u = q.popleft()
        grp.append(u)
        for c in range(3):
            k = (int(qv[u, c, 0]), int(qv[u, c, 1]))
            for nb in v2t[k]:
                if not vis[nb]:
                    vis[nb] = True
                    q.append(nb)
    pts = p0[grp].reshape(-1, 3)
    comps.append({
        "tris": len(grp),
        "wx": [round(float(pts[:, 0].min() + WX), 1), round(float(pts[:, 0].max() + WX), 1)],
        "y": [round(float(pts[:, 1].min()), 3), round(float(pts[:, 1].max()), 3)],
        "wz": [round(float(pts[:, 2].min() + WZ), 1), round(float(pts[:, 2].max() + WZ), 1)],
        "lx": [round(float(pts[:, 0].min()), 1), round(float(pts[:, 0].max()), 1)],
        "lz": [round(float(pts[:, 2].min()), 1), round(float(pts[:, 2].max()), 1)],
    })
for idx, c in enumerate(sorted(comps, key=lambda d: -d["y"][1])):
    print(f"  comp {idx:2d}: tris={c['tris']:4d} Y={c['y']} worldX={c['wx']} worldZ={c['wz']} localX={c['lx']} localZ={c['lz']}")
