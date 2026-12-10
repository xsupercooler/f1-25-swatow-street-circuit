"""Check exact materials/textures of native EA gantries & fences, Boai Footbridge underside Y,
and S03 Podium geometry + render quick diagnostic orthographic projections to inspect them visually!
"""
from __future__ import annotations
import re
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\scratch\rc06_r02_inspect")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def dump_mb_and_tex(ar, kw: str, label: str):
    mbs = [r for r in ar.resources if r.resource_type == "GfxMatBindRes" and kw in r.identifier.lower()]
    print(f"\n[{label}] ({len(mbs)} matbinds):")
    for mb_r in mbs[:3]:
        uris = re.findall(rb"eaid://[^\x00]+\.material", mb_r.data())
        print(f"  MB: {mb_r.identifier.split('/')[-1]}")
        for u in uris[:10]:
            us = u.decode("ascii", "ignore")
            mr = ar.find(us)
            texs = []
            if mr:
                t_uris = re.findall(rb"eaid://[^\x00]+\.tif", mr.data())
                texs = [t.decode("ascii", "ignore").split("/")[-1] for t in t_uris[:5]]
            print(f"    mat: {us.split('/')[-1]:45s} -> {texs}")

def render_ortho_views(ar, model_id: str, out_png: Path):
    """Render clean front (XY) + side (ZY) + top (XZ) wireframe/point projections of LOD0 mesh."""
    try:
        gm = gfx.GeladenesModell.laden(ar, model_id)
    except Exception:
        # Try alternate method
        gm = None
        for mname in ("aus_erp", "lade", "load", "from_erp"):
            fn = getattr(gfx.GeladenesModell, mname, None)
            if fn:
                gm = fn(ar, model_id)
                break
        if gm is None:
            print(f"  GeladenesModell methods: {[a for a in dir(gfx.GeladenesModell) if not a.startswith('_')]}")
            return None
    return gm

with erp.open_erp(str(SHANTOU_ERP)) as sar:
    for kw in ["por_dressing_gantry_a", "por_dressing_gantry_b", "por_dressing_gantry_c", "core_lights_start", "core_barr_fence_standard_b", "por_barr_fence_a_short", "usr_rc03_s03_chaoshan_podium", "usr_swatow_boai_haibin_footbridge_r27"]:
        dump_mb_and_tex(sar, kw, f"shantou/{kw}")
    # Inspect GeladenesModell API + Boai/Podium exact mesh vertices!
    print("\nGeladenesModell attrs:", [a for a in dir(gfx.GeladenesModell) if not a.startswith("_")])
    print("GfxMesh attrs:", [a for a in dir(gfx.GfxMesh) if not a.startswith("_")])

    # Decode vertices of Boai Footbridge & S03 Podium directly via gfx.Netz / gfx.GfxMesh
    for label, mid in [
        ("boai", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model"),
        ("s03_podium", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?model"),
        ("gantry_a", "eaid://environment_package/tracks/shantou_n_dev/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?model"),
        ("gantry_c", "eaid://environment_package/tracks/shantou_n_dev/stage7/64337c752cbafd2fb308ca0968dc9f0a/por_dressing_gantry_c.idf?model"),
        ("fence_b", "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?model"),
    ]:
        gm = gfx.GeladenesModell.aus_archiv(sar, mid) if hasattr(gfx.GeladenesModell, "aus_archiv") else None
        if gm is None:
            break
        all_p = []
        for netz in gm.netze:
            if hasattr(netz, "positionen") and netz.positionen is not None and len(netz.positionen):
                all_p.append(np.asarray(netz.positionen, dtype=float))
        if all_p:
            P = np.vstack(all_p)
            print(f"  VERTS [{label}]: N={len(P)}, X=[{P[:,0].min():.2f},{P[:,0].max():.2f}], Y=[{P[:,1].min():.2f},{P[:,1].max():.2f}], Z=[{P[:,2].min():.2f},{P[:,2].max():.2f}]")
            if label == "boai":
                # Filter vertices directly over the road span (middle 16m of span)
                mid_x = 0.5 * (P[:, 0].min() + P[:, 0].max())
                over = P[(np.abs(P[:, 0] - mid_x) < 8.0) & (P[:, 1] > 2.5)]
                if len(over):
                    print(f"    Boai OVER-ROAD (|x-mid|<8m, y>2.5m): minY={over[:,1].min():.3f}m, p5={np.percentile(over[:,1],5):.3f}m, p25={np.percentile(over[:,1],25):.3f}m, maxY={over[:,1].max():.3f}m, Z=[{over[:,2].min():.2f},{over[:,2].max():.2f}]")
            if label in ("gantry_a", "gantry_c"):
                mid_x = 0.5 * (P[:, 0].min() + P[:, 0].max())
                over = P[(np.abs(P[:, 0] - mid_x) < 6.0) & (P[:, 1] > 2.0)]
                if len(over):
                    print(f"    {label} OVER-ROAD clearance: minY={over[:,1].min():.3f}m, maxY={over[:,1].max():.3f}m")

print("\n=== OFFICIAL F1 25 GANTRY TEXTURES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname, kw in [
    ("las_vegas", "core_sponsor_startgantry_a"),
    ("jeddah", "jed_dressing_start_gantry_a"),
    ("baku", "bak_gantry_a"),
    ("miami", "mia_dressing_gantry_a"),
    ("singapore", "sin_gantry_sponsor_i"),
    ("singapore", "sin_building_gantry"),
]:
    erp_p = env_root / tname / "wep" / f"{tname}_common.erp"
    with erp.open_erp(str(erp_p)) as tar:
        dump_mb_and_tex(tar, kw, f"{tname}/{kw}")
