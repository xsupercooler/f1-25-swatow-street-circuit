"""Scan official F1 25 street-circuit ERPs (baku, singapore, jeddah, miami, las_vegas, monaco)
for native reusable GfxModelRes: Start/Finish gantry & starting lights, overhead sponsor bridges,
FIA debris/catch fencing, and F1 podiums. Also inspect Shantou's podium, start/finish, and Boai bridge.
"""
from __future__ import annotations
from pathlib import Path
import sys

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
kws = ("start", "gantry", "bridge", "overpass", "arch", "podium", "fence", "debris", "catch", "sponsor", "light", "rostrum", "finish", "overhead", "sign")

for tname in ["baku", "singapore", "jeddah", "miami", "las_vegas"]:
    erps = sorted((env_root / "tracks" / tname).rglob("*.erp"), key=lambda x: -x.stat().st_size)
    # Find the main track ERP (not ai/vehicle)
    main_erps = [e for e in erps if "vehicle_package" not in str(e).lower() and "probes" not in str(e).lower()]
    print(f"\n=== {tname.upper()} main ERPs: {[(e.name, round(e.stat().st_size/1048576, 1)) for e in main_erps[:6]]} ===")
    for me in main_erps[:2]:
        with erp.open_erp(str(me)) as ar:
            models = [r.identifier for r in ar.resources if r.resource_type == "GfxModelRes" and any(k in r.identifier.lower() for k in kws)]
            print(f"  {me.name} matching GfxModelRes ({len(models)}):")
            for m in sorted(models):
                print("    ", m)

# Also check core_assets for any shared start lights / gantries / fences / podiums
print("\n=== CORE_ASSETS ERPs ===")
for ce in sorted((env_root / "core_assets").rglob("*.erp")):
    if ce.stat().st_size > 500_000:
        print(f"  {ce.relative_to(env_root)} ({ce.stat().st_size/1048576:.1f} MiB)")

# Inspect Shantou's own matching GfxModelRes
print("\n=== SHANTOU MATCHING GfxModelRes ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    for r in sorted(sar.resources, key=lambda x: x.identifier):
        if r.resource_type == "GfxModelRes" and any(k in r.identifier.lower() for k in ("podium", "start", "gantry", "fence", "debris", "catch", "boai", "bridge", "s03_", "s01_", "s05_", "barrier")):
            print(" ", r.identifier)
