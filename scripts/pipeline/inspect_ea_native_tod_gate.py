"""Investigate ALL native EA F1 25 Time-of-Day (Day->Night) visibility & emissive gating mechanisms across:
  1) Official Day-to-Night tracks: Abu Dhabi (yas_marina), Bahrain, Las Vegas, Singapore, Jeddah, Qatar
     - Layer names & WOInstances properties/components (e.g. TOD visibility, NightOnly, LightingState, Trigger, EventGraph!)
     - What layers exist in each track's common.erp & how night-only objects/lights/signs are gated!
  2) All shader ERPs in 2025_asset_groups/shader_package/ searching for `nightLightIntensity` or TOD gate strings!
"""
import re, sys
from pathlib import Path
from collections import Counter

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

TRACKS_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
SHADER_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\shader_package")

# 1) Check layer names & night/tod keywords in official Day-to-Night tracks!
for trk in ("abu_dhabi", "bahrain", "jeddah", "las_vegas", "lasvegas", "qatar", "singapore"):
    tdir = TRACKS_ROOT / trk / "wep"
    if not tdir.exists():
        continue
    cerp = tdir / f"{trk}_common.erp"
    if not cerp.exists():
        cands = list(tdir.glob("*common*.erp"))
        if not cands:
            continue
        cerp = cands[0]
    ar = erp.open_erp(cerp)
    layers = [r for r in ar.resources if r.identifier.endswith(".layer")]
    print(f"\n=== {trk.upper()} ({cerp.name}): {len(layers)} layers ===")
    for lr in layers:
        raw = lr.data()
        # Look for TOD / night / dusk / visibility / lighting state strings in layer!
        hits = sorted(set(m.decode("ascii", errors="ignore") for m in re.findall(rb"[A-Za-z0-9_]{3,40}(?:night|Night|NIGHT|tod|TOD|dusk|Dusk|illum|Illum|emiss|Emiss|visib|Visib|state|State|gate|Gate|switch|Switch)[A-Za-z0-9_]{0,30}", raw)))
        print(f"  {Path(lr.identifier).name:40s} ({len(raw):7d} B) hits={hits[:12]}")
    # Also check scene/manifest/track/xml/lighting files in this ERP
    other_tod = [r.identifier for r in ar.resources if any(k in r.identifier.lower() for k in ("night", "tod", "lighting", "time", "emiss", "sign", "neon")) and not r.identifier.endswith((".tif", ".image", ".vb=0", ".vb=1", ".vb=2", ".vb=3", ".ib=0")) and "?lod=" not in r.identifier]
    print(f"  Other night/tod/sign resources ({len(other_tod)}): {[Path(x).name for x in other_tod[:15]]}")

# 2) Check what properties `object_auto_illuminate.nefx2` & other shaders have in shader_package!
print("\n=== SCANNING SHADER_PACKAGE FOR NIGHT/TOD/ILLUM/EMISSIVE SHADERS ===")
all_sh_erps = sorted(SHADER_ROOT.rglob("*.erp")) if SHADER_ROOT.exists() else []
print(f"Total shader ERPs: {len(all_sh_erps)}")
for sp in all_sh_erps:
    nm = sp.name.lower()
    if any(k in nm for k in ("object_opaque", "lightmap", "bulb", "illum", "emiss", "night", "sign", "screen", "window", "neon", "glow", "led")):
        print(f"  SHADER ERP: {sp.relative_to(SHADER_ROOT)}")
        try:
            sa = erp.open_erp(sp)
            for r in sa.resources:
                raw = b"".join(f.read() for f in r.fragments)
                has_nli = b"nightLightIntensity" in raw
                has_il = b"illuminationLevel" in raw
                has_tod = b"timeOfDay" in raw or b"TimeOfDay" in raw
                if has_nli or has_tod or ("lightmap" in r.identifier.lower() or "illum" in r.identifier.lower() or "bulb" in r.identifier.lower()):
                    print(f"    {Path(r.identifier).name:45s} nli={has_nli} il={has_il} tod={has_tod}")
        except Exception as e:
            print(f"    err: {e}")
