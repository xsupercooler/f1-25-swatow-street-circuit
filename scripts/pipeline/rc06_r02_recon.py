"""Deep-dive into F1 25 native track ERPs (baku, singapore, miami, core_assets) and Shantou's podium/barriers/gantries."""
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

from ego import erp, grafik as gfx, pkg

env_root = DISK_F1 / "2025_asset_groups/environment_package"
print("=== A. BAKU & CORE_ASSETS ERPs ===")
for sub in ["tracks/baku", "tracks/singapore", "tracks/las_vegas", "tracks/miami", "core_assets"]:
    p = env_root / sub
    if p.is_dir():
        erps = sorted(p.rglob("*.erp"))
        print(f"  {sub}: {len(erps)} ERPs")
        for e in erps[:15]:
            print(f"    {e.relative_to(env_root)} ({e.stat().st_size/1048576:.1f} MiB)")

print("\n=== B. INSPECT BAKU MAIN ERP FOR START LIGHTS, GANTRIES, OVERHEAD BRIDGES, FENCES, PODIUM ===")
baku_erps = sorted((env_root / "tracks/baku").rglob("*.erp"), key=lambda x: -x.stat().st_size)
if baku_erps:
    main_baku = baku_erps[0]
    print("Opening:", main_baku)
    with erp.open_erp(str(main_baku)) as bar:
        print(f"Total resources in {main_baku.name}: {len(bar.resources)}")
        kws = ("start", "gantry", "bridge", "overpass", "arch", "podium", "fence", "debris", "catch", "sponsor", "lights_start", "startlight", "rolex", "aramco", "pirelli", "dhl", "qatar", "finish")
        # Check GfxModel / GfxIDFile / Resource types
        types = {}
        for r in bar.resources:
            types[r.resource_type] = types.get(r.resource_type, 0) + 1
        print("Resource types:", types)
        # Find models (GfxModel or .idf or PkgObject in objects/)
        models = [r for r in bar.resources if any(k in r.identifier.lower() for k in kws) and r.resource_type in ("GfxModel", "GfxIDFile", "PkgObject", "Mesh")]
        print(f"Matching models/objects ({len(models)}):")
        for r in sorted(models, key=lambda x: x.identifier)[:120]:
            if r.identifier.endswith(".layer") or "/objects/" in r.identifier.lower() or "gantry" in r.identifier.lower() or "bridge" in r.identifier.lower() or "start" in r.identifier.lower() or "podium" in r.identifier.lower() or "fence" in r.identifier.lower():
                print(f"  [{r.resource_type}] {r.identifier}")

print("\n=== C. CHECK SHANTOU EXISTING BARRIERS, SPONSORS, PODIUM, BOAI FOOTBRIDGE ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    types = {}
    for r in sar.resources:
        types[r.resource_type] = types.get(r.resource_type, 0) + 1
    print("Shantou resource types:", types)

    # Check exact instances in barriers_static, objects_sponsors, podium, and specific dressing objects
    for lname in ["shantou_n_dev-podium.layer", "shantou_n_dev-objects_sponsors.layer", "shantou_n_dev-barriers_static.layer", "shantou_n_dev-barriers_dynamic.layer"]:
        lr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if lr:
            lp = pkg.lesen(lr.data())
            insts = lp.instanzen()
            print(f"\nLayer {lname}: {len(insts)} instances")
            for ins in insts[:25]:
                ex = ins.export()
                nm = ex.get("name", "")
                res = ex.get("overrides", {}).get("SceneObject", {}).get("asset", "") or ex.get("overrides", {}).get("StaticMesh", {}).get("model", "") or ex.get("prototype", "")
                pos = None
                for k in ("Transform", "WorldTransform", "Placement"):
                    if k in ex.get("overrides", {}):
                        pos = ex["overrides"][k]
                        break
                print(f"  {nm} | keys={list(ex.get('overrides', {}).keys())}")
                if lname == "shantou_n_dev-podium.layer" and "placement" in nm.lower():
                    print("    DETAIL:", ex)

    # Find ALL model resources in Shantou related to podium, start, gantry, fence, boai
    print("\nShantou matching GfxModel / PkgObject:")
    for r in sorted(sar.resources, key=lambda x: x.identifier):
        n = r.identifier.lower()
        if any(k in n for k in ("podium", "start", "gantry", "fence", "boai", "bridge", "s03_", "s01_", "s05_sign")):
            if r.resource_type in ("GfxModel", "GfxIDFile", "PkgObject") or n.endswith(".idf"):
                if not n.endswith(".layer"):
                    print(f"  [{r.resource_type}] {r.identifier}")
