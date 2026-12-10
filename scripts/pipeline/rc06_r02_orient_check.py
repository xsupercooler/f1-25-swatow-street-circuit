"""2-second orientation verification:
1. core_lights_start_a_left_01 front-facing local axis (from miami_f1.erp vs miami GridSlot1->StartLine!).
2. core_barr_fence_standard_b top-overhang bend direction (+Z or -Z) & exact vertex layout.
3. Verify exact dimensions of usr_rc05_ea_barrier_*_d.tif textures in Shantou.
"""
from __future__ import annotations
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

from ego import erp, grafik as gfx, pkg, streckenlogik as SL

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

def read_vb0_pos(ar, vb_id: str) -> np.ndarray:
    r = ar.find(vb_id)
    pb = gfx.GfxPuffer.aus_ressource(r)
    stride = len(pb.daten) // pb.anzahl
    arr = np.frombuffer(pb.daten, dtype=np.uint8).reshape(pb.anzahl, stride)
    if stride in (6, 8):
        return arr[:, :6].copy().view(np.float16).reshape(pb.anzahl, 3).astype(np.float32)
    return arr[:, :12].copy().view(np.float32).reshape(pb.anzahl, 3)

# 1. Check miami GridSlot1 -> GridSlot2 direction vs core_lights_start_a_left_01 transform!
with erp.open_erp(str(DISK_F1 / "2025_asset_groups/environment_package/tracks/miami/wep/miami_common.erp")) as mc:
    st = SL.lade(mc, "miami")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    fwd = pts[1] - pts[0]
    fwd[1] = 0
    fwd /= np.linalg.norm(fwd)
    print(f"Miami maintrack start pt={np.round(pts[0],2).tolist()}, fwd={np.round(fwd,3).tolist()}")
with erp.open_erp(str(DISK_F1 / "2025_asset_groups/environment_package/tracks/miami/wep/miami_f1.erp")) as mf:
    lr = mf.find("eaid://environment_package/tracks/miami/wep/miami-objects_sponsors.layer")
    lp = pkg.lesen(lr.data())
    for ins in lp.instanzen():
        ex = ins.export()
        if "core_lights_start" in str(ex).lower():
            M = np.array(ex["matrix"]).reshape(4, 4)
            # Row 0 = local X, Row 1 = local Y, Row 2 = local Z
            lx, ly, lz = M[0, :3], M[1, :3], M[2, :3]
            print(f"Miami core_lights_start pos={np.round(ex['position'],2).tolist()}")
            print(f"  localX={np.round(lx,3).tolist()}, localZ={np.round(lz,3).tolist()}")
            print(f"  dot(localX, fwd)={np.dot(lx, fwd):+.3f}, dot(localZ, fwd)={np.dot(lz, fwd):+.3f}")

# 2. Check core_barr_fence_standard_b overhang direction & exact vertex/UV streams in Shantou
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    p = read_vb0_pos(sar, "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?lod=all&vb=0")
    low = p[p[:, 1] < 0.5]
    high = p[p[:, 1] > 2.2]
    print(f"\ncore_barr_fence_standard_b: N={len(p)}")
    print(f"  low (Y<0.5):  Z=[{low[:,2].min():.3f}, {low[:,2].max():.3f}], meanZ={low[:,2].mean():.3f}")
    print(f"  high (Y>2.2): Z=[{high[:,2].min():.3f}, {high[:,2].max():.3f}], meanZ={high[:,2].mean():.3f}")
    # Also inspect por_barr_fence_a_short_main!
    p2 = read_vb0_pos(sar, "eaid://environment_package/tracks/shantou_n_dev/stage8/cde397d396ac6529cdaffebc65a7ce82/por_barr_fence_a_short_main.idf?lod=all&vb=0")
    low2 = p2[p2[:, 1] < 1.0]
    high2 = p2[p2[:, 1] > 3.2]
    print(f"por_barr_fence_a_short_main: N={len(p2)}, X=[{p2[:,0].min():.2f},{p2[:,0].max():.2f}], Y=[{p2[:,1].min():.2f},{p2[:,1].max():.2f}]")
    print(f"  low (Y<1.0):  Z=[{low2[:,2].min():.3f}, {low2[:,2].max():.3f}], meanZ={low2[:,2].mean():.3f}")
    print(f"  high (Y>3.2): Z=[{high2[:,2].min():.3f}, {high2[:,2].max():.3f}], meanZ={high2[:,2].mean():.3f}")

    # Check Shantou barrier sponsor textures dims
    print("\nShantou EA sponsor textures:")
    for name in ["aramco", "dhl", "f1", "msc", "pirelli", "qatar"]:
        sr = sar.find(f"eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_rc05_ea_barrier_{name}_l_d.tif.image")
        if sr:
            tx = gfx.Textur.aus_ressource(sr)
            print(f"  {name:8s}: {tx.breite}x{tx.hoehe} fmt={tx.format} mips={tx.mips}")
