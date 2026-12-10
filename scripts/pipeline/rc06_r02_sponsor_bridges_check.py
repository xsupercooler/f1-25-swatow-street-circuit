"""Check ALL overhead (Y > 3.5m) sponsor bridge/gantry instances in baku_f1, las_vegas_f1, jeddah_f1, miami_f1, singapore_f1,
AND inspect existing sponsor textures inside shantou_n_dev.erp + exact Boai Footbridge lower deck Y over road!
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

from ego import erp, grafik as gfx, pkg

env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"

print("=== 1. OVERHEAD SPONSOR INSTANCES IN OFFICIAL F1 25 *_f1.erp ===")
for tname in ["baku", "las_vegas", "jeddah", "miami", "singapore"]:
    f1_erp = env_root / tname / "wep" / f"{tname}_f1.erp"
    if not f1_erp.exists():
        continue
    with erp.open_erp(str(f1_erp)) as far:
        # List ALL GfxModelRes in *_f1.erp!
        mods = [r for r in far.resources if r.resource_type == "GfxModelRes"]
        print(f"\n--- {tname}_f1.erp: {len(mods)} GfxModelRes ---")
        for r in sorted(mods, key=lambda x: x.identifier):
            nl = r.identifier.lower()
            if any(k in nl for k in ("bridge", "gantry", "arch", "overhead", "start", "banner", "board", "sign", "over")):
                if "brake" not in nl and "chunk" not in nl and "drs" not in nl:
                    m = gfx.GfxModell.aus_bytes(r.data())
                    sz = np.round(np.array(m.aabb_max) - np.array(m.aabb_min), 2).tolist()
                    if max(sz) > 6.0:
                        print(f"  {r.identifier.split('/')[-1]:45s} | sz={sz} | min={np.round(m.aabb_min,2).tolist()} max={np.round(m.aabb_max,2).tolist()}")

print("\n=== 2. SHANTOU EXISTING SPONSOR TEXTURES & STAGE6/7/8 OVERHEAD ASSETS ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    sp_tex = sorted([r.identifier for r in sar.resources if r.resource_type == "GfxSRVResource" and any(k in r.identifier.lower() for k in ("sp_", "sponsor", "pirelli", "aramco", "qatar", "dhl", "msc", "f1_", "board", "gantry", "bridge", "start_light"))])
    print(f"Shantou sponsor/gantry SRVs ({len(sp_tex)}):")
    for t in sp_tex[:50]:
        print(" ", t.split("/")[-1], "<-", "/".join(t.split("/")[-3:-1]))

    # Exact Boai Footbridge vertex Y over road using ego.grafik vertex decoding!
    boai_mid = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model"
    bm = gfx.GfxModell.aus_bytes(sar.find(boai_mid).data())
    mesh_r = sar.find(bm.mesh_kennungen[0])
    gm = gfx.GfxMesh.aus_bytes(mesh_r.data())
    # Decode positions from VB0
    vb0_id = gm.layout.puffer[0] if hasattr(gm, "layout") and hasattr(gm.layout, "puffer") else None
    print("\nBoai mesh layout:", gm.layout if hasattr(gm, "layout") else dir(gm))
    # Also check how modell_import or grafik decodes positions
    boai_vb0 = sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?lod=all&vb=0")
    if boai_vb0:
        pb = gfx.GfxPuffer.aus_bytes(boai_vb0.data())
        print("Boai VB0:", pb.anzahl, pb.schrittweite, pb.typ)
        raw = pb.daten
        stride = pb.schrittweite
        n = pb.anzahl
        pos = np.frombuffer(raw, dtype=np.uint8).reshape(n, stride)[:, :12].copy().view(np.float32).reshape(n, 3)
        print(f"Boai ALL verts: X=[{pos[:,0].min():.2f},{pos[:,0].max():.2f}], Y=[{pos[:,1].min():.2f},{pos[:,1].max():.2f}], Z=[{pos[:,2].min():.2f},{pos[:,2].max():.2f}]")
        # Filter middle span over road (|X| < 8m and Y > 3.0m)
        mid = pos[(np.abs(pos[:, 0]) < 8.0) & (pos[:, 1] > 3.0)]
        if len(mid):
            # Histogram Y bands
            print(f"Boai OVER-ROAD (|X|<8m, Y>3m): minY={mid[:,1].min():.3f}m, p5={np.percentile(mid[:,1],5):.3f}m, p10={np.percentile(mid[:,1],10):.3f}m, maxY={mid[:,1].max():.3f}m")
            low_deck = mid[mid[:, 1] < mid[:, 1].min() + 1.5]
            print(f"  Lower deck girder (Y < {mid[:,1].min()+1.5:.2f}m): Z=[{low_deck[:,2].min():.2f}, {low_deck[:,2].max():.2f}], X=[{low_deck[:,0].min():.2f}, {low_deck[:,0].max():.2f}]")

    # Also decode S03 Chaoshan Podium vertices!
    s03_vb0 = sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?lod=all&vb=0")
    if s03_vb0:
        pb = gfx.GfxPuffer.aus_bytes(s03_vb0.data())
        pos = np.frombuffer(pb.daten, dtype=np.uint8).reshape(pb.anzahl, pb.schrittweite)[:, :12].copy().view(np.float32).reshape(pb.anzahl, 3)
        print(f"\nS03 Podium ALL verts: N={len(pos)}, X=[{pos[:,0].min():.2f},{pos[:,0].max():.2f}], Y=[{pos[:,1].min():.2f},{pos[:,1].max():.2f}], Z=[{pos[:,2].min():.2f},{pos[:,2].max():.2f}]")
        below = pos[pos[:, 1] < -0.1]
        above = pos[pos[:, 1] >= -0.1]
        print(f"  Below deck (Y<-0.1, world Y<4.46): N={len(below)}, X=[{below[:,0].min():.2f},{below[:,0].max():.2f}], Y=[{below[:,1].min():.2f},{below[:,1].max():.2f}], Z=[{below[:,2].min():.2f},{below[:,2].max():.2f}]")
        print(f"  Above deck (Y>=-0.1, world Y>=4.46): N={len(above)}, X=[{above[:,0].min():.2f},{above[:,0].max():.2f}], Y=[{above[:,1].min():.2f},{above[:,1].max():.2f}], Z=[{above[:,2].min():.2f},{above[:,2].max():.2f}]")
