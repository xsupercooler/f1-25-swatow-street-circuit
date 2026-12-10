"""Inspect:
1. Baku/Jeddah/Las Vegas/Singapore native Start Lights, Start/Finish Gantries, Overhead Sponsor Bridges, Podiums (exact layer template + AABB + textures).
2. Shantou's existing por_dressing_gantry placements, Boai Footbridge matrix & underside Y, S03 podium sub-parts, and TRN~ SCON wall geometry.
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

from ego import erp, grafik as gfx, pkg, trn as TRN

def dump_model_info(ar, mid: str):
    r = ar.find(mid)
    if r is None:
        return
    m = gfx.GfxModell.aus_bytes(r.data())
    bmin = np.array(m.aabb_min, dtype=float)
    bmax = np.array(m.aabb_max, dtype=float)
    sz = bmax - bmin
    # Check textures referenced by its materials via matbind
    base = mid.split("?")[0]
    mats = []
    for cand in (mid.replace("?model", "?matbind"), base + "?matbind"):
        mbr = ar.find(cand)
        if mbr:
            # Scan material URI strings inside matbind raw bytes
            raw = mbr.data()
            import re
            found = re.findall(rb"eaid://[^\x00]+\.material", raw)
            mats = [f.decode("ascii", "ignore").split("/")[-1] for f in found][:6]
            break
    print(f"  {mid.split('/')[-1]:45s} | sz={np.round(sz,2).tolist()} | min={np.round(bmin,2).tolist()} max={np.round(bmax,2).tolist()} | lods={m.lod_anzahl} | mats={mats}")

print("=== 1. BAKU / JEDDAH / LAS VEGAS / SINGAPORE OFFICIAL GANTRIES, START LIGHTS & BRIDGES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname in ["baku", "jeddah", "las_vegas", "singapore", "miami"]:
    erps = sorted((env_root / tname).rglob(f"{tname}_common.erp"), key=lambda x: -x.stat().st_size)
    if not erps:
        continue
    big = erps[0]
    print(f"\n--- {tname.upper()} ({big.relative_to(env_root)}, {big.stat().st_size/1048576:.1f} MiB) ---")
    with erp.open_erp(str(big)) as bar:
        for r in sorted(bar.resources, key=lambda x: x.identifier):
            if r.resource_type == "GfxModelRes":
                nl = r.identifier.lower()
                if any(k in nl for k in ("gantry", "bridge", "lights_start", "start_light", "overpass", "podium", "fence_concrete_f.idf", "fence_concrete_g.idf", "sign_over")):
                    if "brake" not in nl and "chunk" not in nl:
                        dump_model_info(bar, r.identifier)
        # Check layers in big ERP for StartLights or gantry instances!
        for r in bar.resources:
            if r.identifier.endswith(".layer"):
                d = r.data()
                if b"lights_start" in d.lower() or b"startlight" in d.lower() or b"gantry" in d.lower():
                    lp = pkg.lesen(d)
                    for ins in lp.instanzen():
                        ex = ins.export()
                        s = str(ex).lower()
                        if "lights_start" in s or "startlight" in s or "start_gantry" in s or "gantry_start" in s:
                            print(f"  LAYER [{r.identifier.split('/')[-1]}] template={ex.get('template')} name={ex.get('name')} mod={ex.get('modell')} pos={np.round(ex['position'],2).tolist() if ex.get('position') else None}")
                            if "lights_start" in s or "startlight" in s:
                                print("    FULL:", ex.get("daten", {}))

print("\n=== 2. SHANTOU EXISTING GANTRIES, BOAI BRIDGE MATRIX, PODIUM & SCON ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    # Check where por_dressing_gantry / bridges / lights_start appear in dressing.layer
    dr = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer")
    lp = pkg.lesen(dr.data())
    for ins in lp.instanzen():
        ex = ins.export()
        s = str(ex).lower()
        if any(k in s for k in ("por_dressing_gantry", "por_dressing_bridge", "core_lights_start", "boai_haibin_footbridge", "s03_chaoshan_podium", "race_day_podium", "s01_pit_complex", "barr_fence")):
            print(f"  DRESSING: name={ex.get('name')} pos={np.round(ex['position'],2).tolist() if ex.get('position') else None} scale={np.round(ex.get('achsenlaengen',[1,1,1]),2).tolist()} mod={str(ex.get('modell')).split('/')[-1]}")
            if "boai_haibin_footbridge" in s or "s03_chaoshan_podium" in s:
                print("    matrix:", [round(x, 4) for x in ex["matrix"]])

    # Inspect Boai Footbridge vertex Y distribution (find exact lower girder underside Y!)
    boai_m = gfx.GfxModell.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model").data())
    print("\nBoai mesh_kennungen:", boai_m.mesh_kennungen)
    # Inspect S03 podium mesh_kennungen & materials
    s03_m = gfx.GfxModell.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?model").data())
    print("S03 podium mesh_kennungen:", s03_m.mesh_kennungen)
    # Inspect por_dressing_gantry_a/b/c materials
    for gn in ["stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?model",
               "stage7/e1e9f8c4ffd18d198cf7378b53488328/por_dressing_gantry_b.idf?model",
               "stage7/64337c752cbafd2fb308ca0968dc9f0a/por_dressing_gantry_c.idf?model",
               "stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?model",
               "stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?model",
               "stage8/0848db6fb32a71ce5260cd806410efb3/por_barr_fence_a_main.idf?model"]:
        dump_model_info(sar, f"eaid://environment_package/tracks/shantou_n_dev/{gn}")

    # Check TRN API
    print("\nTRN dir:", [a for a in dir(TRN) if not a.startswith("_")])
