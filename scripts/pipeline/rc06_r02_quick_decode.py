"""Quick check:
1. All wide (>10m) models in baku_f1.erp, miami_f1.erp, singapore_f1.erp (find official EA F1 25 overhead sponsor boards!).
2. Exact Boai Footbridge lower girder Y over road & S03 Podium vertices.
3. Exact sponsor board textures already in shantou_n_dev.erp (f1_25, pirelli, aramco, qatar, dhl, msc, etc.).
"""
from __future__ import annotations
import re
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

from ego import erp, grafik as gfx

env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"

print("=== 1. ALL WIDE (>12m) MODELS IN BAKU_F1 & SINGAPORE_F1 & MIAMI_F1 ===")
for tname in ["baku", "singapore", "miami"]:
    f1_erp = env_root / tname / "wep" / f"{tname}_f1.erp"
    with erp.open_erp(str(f1_erp)) as far:
        hits = []
        for r in far.resources:
            if r.resource_type == "GfxModelRes":
                m = gfx.GfxModell.aus_bytes(r.data())
                sz = np.array(m.aabb_max) - np.array(m.aabb_min)
                # Overhead bridge/gantry/arch banners have max(X,Z) >= 12m and height Y <= 15m
                if max(sz[0], sz[2]) >= 12.0 and sz[1] >= 1.0 and sz[1] <= 18.0:
                    hits.append((r.identifier.split("/")[-1], np.round(sz, 2).tolist(), np.round(m.aabb_min, 2).tolist(), np.round(m.aabb_max, 2).tolist()))
        print(f"\n--- {tname}_f1.erp wide models ({len(hits)}) ---")
        for h in sorted(hits)[:35]:
            print(f"  {h[0]:45s} | sz={h[1]} | min={h[2]} max={h[3]}")

print("\n=== 2. SHANTOU BOAI FOOTBRIDGE LOWER EAVE Y & S03 PODIUM VERTS ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    def read_pos(vb_id: str) -> np.ndarray:
        r = sar.find(vb_id)
        pb = gfx.GfxPuffer.aus_bytes(r.fragments[0].data, r.fragments[1].data)
        return np.frombuffer(pb.daten, dtype=np.uint8).reshape(pb.anzahl, pb.schrittweite)[:, :12].copy().view(np.float32).reshape(pb.anzahl, 3)

    pos = read_pos("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?lod=all&vb=0")
    print(f"Boai ALL verts: N={len(pos)}, X=[{pos[:,0].min():.2f},{pos[:,0].max():.2f}], Y=[{pos[:,1].min():.2f},{pos[:,1].max():.2f}], Z=[{pos[:,2].min():.2f},{pos[:,2].max():.2f}]")
    mid = pos[(np.abs(pos[:, 0]) < 8.0) & (pos[:, 1] > 3.0)]
    print(f"Boai OVER-ROAD (|X|<8m, Y>3m): minY={mid[:,1].min():.3f}m, p5={np.percentile(mid[:,1],5):.3f}m, maxY={mid[:,1].max():.3f}m")
    # Inspect Z extents of the lower deck beam (Y between minY and minY+1.5m)
    beam = mid[mid[:, 1] < mid[:, 1].min() + 1.5]
    print(f"  Boai lower beam (Y in [{mid[:,1].min():.2f}, {mid[:,1].min()+1.5:.2f}]): X=[{beam[:,0].min():.2f},{beam[:,0].max():.2f}], Z=[{beam[:,2].min():.2f},{beam[:,2].max():.2f}]")

    pos_p = read_pos("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?lod=all&vb=0")
    print(f"\nS03 Podium ALL verts: N={len(pos_p)}, X=[{pos_p[:,0].min():.2f},{pos_p[:,0].max():.2f}], Y=[{pos_p[:,1].min():.2f},{pos_p[:,1].max():.2f}], Z=[{pos_p[:,2].min():.2f},{pos_p[:,2].max():.2f}]")

    # Check actual sponsor textures in Shantou (from stage6/7/8 or objects/textures)
    print("\nShantou stage6/7/8 sponsor/board textures:")
    for r in sorted(sar.resources, key=lambda x: x.identifier):
        if r.resource_type == "GfxSRVResource" and any(k in r.identifier.lower() for k in ("sp_", "sponsor", "f1_25", "pirelli", "aramco", "qatar", "dhl", "msc", "rolex", "gantry", "start_light", "barr_fence")):
            if r.identifier.lower().endswith("_d.tif") or r.identifier.lower().endswith("_da.tif"):
                print(" ", r.identifier.split("/")[-1], "|", r.identifier)
