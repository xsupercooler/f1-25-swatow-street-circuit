"""Inspect:
1. Native EA F1 2025 overhead sponsor bridges & start gantries in baku_f1, las_vegas_f1, jeddah_f1, miami_f1, singapore_f1.
2. Shantou's own stage6/7/8 core_lights_start_a_left_01, por_dressing_gantry_a/b/c, core_barr_fence_standard_b resources.
3. Exact Shantou road clear widths (SCON left-to-right), Start/Finish geometry, Boai Footbridge lower eave Y,
   and S03 Podium footprint & clearance to maintrack/pit_complex.
"""
from __future__ import annotations
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"

print("=== 1. F1 25 OFFICIAL OVERHEAD SPONSOR BRIDGES / GANTRIES IN *_f1.erp ===")
for tname in ["baku", "las_vegas", "jeddah", "miami", "singapore"]:
    f1_erp = env_root / tname / "wep" / f"{tname}_f1.erp"
    if not f1_erp.exists():
        cand = list((env_root / tname).rglob(f"{tname}_f1.erp"))
        f1_erp = cand[0] if cand else None
    if not f1_erp:
        continue
    print(f"\n--- {tname.upper()} ({f1_erp.name}, {f1_erp.stat().st_size/1048576:.1f} MiB) ---")
    with erp.open_erp(str(f1_erp)) as far:
        # Check GfxModelRes for gantry / bridge / overhead / sponsor
        for r in sorted(far.resources, key=lambda x: x.identifier):
            if r.resource_type == "GfxModelRes":
                nl = r.identifier.lower()
                if any(k in nl for k in ("gantry", "bridge", "start", "arch", "overhead", "podium", "sign_over")):
                    if "brake" not in nl and "chunk" not in nl:
                        m = gfx.GfxModell.aus_bytes(r.data())
                        sz = np.round(np.array(m.aabb_max) - np.array(m.aabb_min), 2).tolist()
                        print(f"  MODEL: {r.identifier.split('/')[-1]:45s} | sz={sz} | min={np.round(m.aabb_min,2).tolist()} max={np.round(m.aabb_max,2).tolist()}")
        # Check objects_sponsors.layer for unique models placed high (Y > 3.0) or gantry/bridge/start
        for r in far.resources:
            if r.identifier.endswith("objects_sponsors.layer"):
                lp = pkg.lesen(r.data())
                seen = set()
                for ins in lp.instanzen():
                    ex = ins.export()
                    mod = str(ex.get("modell") or "")
                    pos = ex.get("position")
                    ml = mod.lower()
                    if any(k in ml for k in ("gantry", "bridge", "start", "arch", "overhead", "sign_")):
                        key = mod.split("/")[-1]
                        if key not in seen:
                            seen.add(key)
                            mb = ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", "")
                            print(f"  SPONSOR_INST: {key:42s} | tpl={ex.get('template')} | y={round(pos[1],2) if pos else None} | mb={str(mb).split('/')[-1]}")

print("\n=== 2. SHANTOU ROAD WIDTHS, START/FINISH, BOAI UNDERSIDE & SCON ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    # Check all resources in shantou matching core_lights_start_a_left_01
    print("Shantou core_lights_start resources:")
    for r in sorted(sar.resources, key=lambda x: x.identifier):
        if "lights_start" in r.identifier.lower():
            print(f"  [{r.resource_type}] {r.identifier}")

    # Check TRN~ SCON walls
    trn_r = next(r for r in sar.resources if r.resource_type == "TRN~")
    td = TRN.open_trn(trn_r.data())
    res_trn = TRN.mesh_mit_attributen(td)
    print(f"TRN~ mesh_mit_attributen len={len(res_trn)}, types={[type(x).__name__ for x in res_trn]}")
    v, f, mats_arr = res_trn[0], res_trn[1], res_trn[2]
    uniq, cnts = np.unique(mats_arr, return_counts=True)
    for u, c in sorted(zip(uniq, cnts), key=lambda x: -x[1])[:12]:
        print(f"  TRN mat {u}: {c} tris")
    scon_mask = np.array(["SCON" in str(x).upper() for x in mats_arr])
    scon_f = f[scon_mask]
    scon_v_idx = np.unique(scon_f.ravel())
    scon_v = v[scon_v_idx]
    print(f"  SCON: {len(scon_f)} tris, {len(scon_v)} verts, Y=[{scon_v[:,1].min():.2f}, {scon_v[:,1].max():.2f}], p50={np.median(scon_v[:,1]):.2f}, p95={np.percentile(scon_v[:,1],95):.2f}")

    # Measure road clear width at Start/Finish + key straightaways
    st = SL.lade(sar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    seg = np.diff(pts, axis=0)
    ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    print("\nRoad clear width (SCON left / right) at Start/Finish & straightaways:")
    for target_s in [0, 40, 100, 180, 500, 620, 1200, 1500, 2250, 2900, 3600, 3900, 5100, 5280, 5700, 5850, 6000, 6150]:
        idx = min(len(seg) - 1, int(np.searchsorted(s_cum, target_s)))
        p0 = pts[idx]
        fwd = np.array([seg[idx, 0], 0.0, seg[idx, 2]])
        fwd /= (np.linalg.norm(fwd) + 1e-9)
        right = np.array([-fwd[2], 0.0, fwd[0]])
        rel = scon_v - p0
        along = rel[:, 0] * fwd[0] + rel[:, 2] * fwd[2]
        lat = rel[:, 0] * right[0] + rel[:, 2] * right[2]
        near_lat = lat[np.abs(along) < 8.0]
        pos_l = near_lat[near_lat > 2.5]
        neg_l = near_lat[near_lat < -2.5]
        r_d = float(pos_l.min()) if len(pos_l) else -1
        l_d = float((-neg_l).min()) if len(neg_l) else -1
        # Also get road surface Y near p0
        road_mask = np.array(["TRMC" in str(x).upper() or "ROAD" in str(x).upper() or "ASPH" in str(x).upper() for x in mats_arr])
        print(f"  s={target_s:4d}m | pt={np.round(p0,1).tolist()} | dir={np.round(fwd[[0,2]],3).tolist()} | L={l_d:5.1f}m R={r_d:5.1f}m span={l_d+r_d:5.1f}m")

    # Inspect exact grid positions (plaetze) from TrackSpace!
    print("\nGrid / StartLine plaetze (first 6):")
    for k, pl in list(st.plaetze.items())[:10] if isinstance(st.plaetze, dict) else enumerate(st.plaetze[:10]):
        print(" ", k, pl)
