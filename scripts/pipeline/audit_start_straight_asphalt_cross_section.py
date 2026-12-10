"""Measure EXACT Start Straight [0..460m] drivable asphalt left/right edges relative to maintrack spline."""
from __future__ import annotations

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

from ego import erp, grafik as gfx, streckenlogik as SL

R34P_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209/shantou_n_dev.erp"
ar = erp.open_erp(R34P_ERP)
by = {r.identifier: r for r in ar.resources}

st = SL.lade(ar, "shantou_n_dev")
t_pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
cum_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(t_pts, axis=0), axis=1))])
sel_pts = t_pts[cum_s <= 470.0]
x0, x1 = sel_pts[:, 0].min() - 40, sel_pts[:, 0].max() + 40
z0, z1 = sel_pts[:, 2].min() - 40, sel_pts[:, 2].max() + 40

r_t = next(r for r in ar.resources if r.resource_type == "TerrainRes" and "outer" not in r.identifier)
t = gfx.Terrain.aus_bytes(r_t.data())
ib = gfx.GfxPuffer.aus_ressource(by[t.ib_kennung]).indizes()
pos_all = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[t.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)

# Collect drivable track asphalt (`por_track_a`, `por_track_pit_01`) AND barriers (`sock_conc`, `sock_metal`, `sock_tyre`)
road_pts = []
pit_pts = []
for z in t.zeichnungen:
    mn = t.materialien[z.material]
    ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
    if ids.max() >= len(pos_all):
        continue
    p = pos_all[ids]
    tc = p.mean(axis=1)
    h = (tc[:, 0] >= x0) & (tc[:, 0] <= x1) & (tc[:, 2] >= z0) & (tc[:, 2] <= z1) & (tc[:, 1] >= -1.5) & (tc[:, 1] <= 3.0)
    if not h.any():
        continue
    if "por_track_a" in mn:
        road_pts.append(p[h].reshape(-1, 3))
    elif "por_track_pit" in mn:
        pit_pts.append(p[h].reshape(-1, 3))

road_pts = np.concatenate(road_pts, axis=0) if road_pts else np.zeros((0, 3))
pit_pts = np.concatenate(pit_pts, axis=0) if pit_pts else np.zeros((0, 3))
print(f"Start Straight por_track_a verts={len(road_pts)}, por_track_pit verts={len(pit_pts)}")

print("\n=== START STRAIGHT [0..460m] ACTUAL DRIVABLE ASPHALT (`por_track_a`) LATERAL PROFILE vs MAINTRACK ===")
print("  s(m) |   maintrack XZ    |  track_a [left..right] (w)  |  center_off  |  pit [left..right]")
for s_q in [0, 20, 40, 80, 120, 160, 179, 207, 217, 260, 300, 341, 380, 420, 460]:
    i0 = min(max(int(np.searchsorted(cum_s, s_q)), 1), len(t_pts) - 2)
    p0 = t_pts[i0]
    T = t_pts[i0 + 1] - t_pts[i0 - 1]; T[1] = 0.0; T /= max(float(np.linalg.norm(T)), 1e-8)
    # Right vector when facing +T in right-handed (+X, +Y, +Z): cross(T, +Y) = (-Tz, 0, Tx)
    # Wait: let's check both signs! At s=180m, start straight runs roughly West->East or East->West?
    R = np.array([-T[2], 0.0, T[0]], dtype=np.float64)
    d = road_pts - p0
    along = d[:, 0] * T[0] + d[:, 2] * T[2]
    lat = d[:, 0] * R[0] + d[:, 2] * R[2]
    sl = (np.abs(along) <= 8.0) & (np.abs(lat) <= 35.0)
    if sl.any():
        l0, l1 = float(np.percentile(lat[sl], 0.5)), float(np.percentile(lat[sl], 99.5))
        r_str = f"[{l0:+6.2f}..{l1:+6.2f}] ({l1-l0:5.2f}m) | {(l0+l1)/2:+6.2f}m"
    else:
        r_str = "NONE"
    p_str = "-"
    if len(pit_pts):
        dp = pit_pts - p0
        ap = dp[:, 0] * T[0] + dp[:, 2] * T[2]
        lp_ = dp[:, 0] * R[0] + dp[:, 2] * R[2]
        sp = (np.abs(ap) <= 8.0) & (np.abs(lp_) <= 45.0)
        if sp.any():
            p_str = f"[{float(np.percentile(lp_[sp],1)):+6.2f}..{float(np.percentile(lp_[sp],99)):+6.2f}]"
    print(f"  {s_q:4d} | ({p0[0]:7.1f},{p0[2]:7.1f}) T=({T[0]:+.2f},{T[2]:+.2f}) | {r_str:32s} | {p_str}")
