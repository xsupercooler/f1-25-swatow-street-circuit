"""Decode the exact binary format of EA F1 25 `EventGraph` (specifically `TODSunAngle`, `WorldObjectNode`,
`show`, `hide`, `Enable`, `Disable`) AND check what official F1 25 tracks actually wire `TODSunAngle` and
`show`/`hide` to! Also search all ERPs in F1 25 for `sequence_data.tod`!"""
from __future__ import annotations

from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, pkg

GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
TRACKS_ROOT = GAME_ROOT / "2025_asset_groups/environment_package/tracks"

# 1) Inspect EventGraph binary header & string table structure in singapore_common.wep?event_graph!
ar_s = erp.open_erp(TRACKS_ROOT / "singapore/wep/singapore_common.erp")
eg = next(r for r in ar_s.resources if r.resource_type == "EventGraph").data()
print(f"Singapore EventGraph len={len(eg)}")
# Find where the string table starts (around offset 508000!)
# Notice from earlier: 'TODSunAngle' was at 508971, 'show' at 513310!
# Let's check the structure around the start of strings and at the beginning of the file!
print("First 128 bytes as uint32:", struct.unpack_from("<32I", eg, 0))
# Find all null-terminated strings in the tail (offset > 500000)
tail = eg[500000:]
# Look for magic or table boundary before first ASCII string in tail
m0 = re.search(rb"[A-Za-z_]{5,}\x00[A-Za-z_]{5,}\x00", eg[450000:])
if m0:
    st_off = 450000 + m0.start()
    print(f"String table region starts around offset {st_off} (bytes before: {eg[st_off-32:st_off].hex()})")

# Inspect ALL 24 tracks' EventGraph for `TODSunAngle` & `show`/`hide` + which layer objects they reference!
print("\n=== SCAN ALL OFFICIAL TRACKS FOR EventGraph `TODSunAngle` & `show`/`hide` TARGET LAYERS ===")
for td in sorted(TRACKS_ROOT.iterdir()):
    if not td.is_dir(): continue
    wep = td / "wep" / f"{td.name}_common.erp"
    if not wep.exists(): continue
    ar = erp.open_erp(wep)
    eg_r = next((r for r in ar.resources if r.resource_type == "EventGraph"), None)
    if not eg_r: continue
    raw = eg_r.data()
    has_tod = b"TODSunAngle" in raw
    has_show = b"show" in raw
    # Check if ANY building/dressing/floodlight/lights/scenery instance UUID appears in EventGraph!
    non_vfx_hits = []
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        ln = r.identifier.split("/")[-1]
        if any(k in ln for k in ("camera", "vfx", "vehicle", "podium", "audio", "crowd", "trackmarkup")):
            continue
        try:
            lp = pkg.lesen(r.data())
            for inst in lp.instanzen():
                if getattr(inst, "uniqueid", None) and bytes.fromhex(inst.uniqueid) in raw:
                    non_vfx_hits.append((ln, inst.name, str(inst.modell).split("/")[-1] if inst.modell else ""))
        except Exception:
            pass
    if has_tod or non_vfx_hits:
        print(f"  [{td.name:18s}] TODSunAngle={has_tod!s:5s} show={has_show!s:5s} non_vfx_targets={len(non_vfx_hits)}: {non_vfx_hits[:4]}")

# 2) Also check ALL ERPs in 2025_asset_groups for `sequence_data.tod`!
print("\n=== LOCATE sequence_data.tod IN GAME FILES ===")
for p in (GAME_ROOT / "2025_asset_groups").rglob("*.erp"):
    if "ai" in p.parts or "vehicle" in p.name.lower() or "character" in p.name.lower() or "audio" in p.name.lower():
        continue
    if p.stat().st_size > 80_000_000:
        continue
    try:
        # Fast raw substring check before opening ERP!
        data_head = p.read_bytes()
        if b"sequence_data.tod" in data_head:
            print("  FOUND sequence_data.tod in:", p.relative_to(GAME_ROOT))
            ar_x = erp.open_erp(p)
            for r in ar_x.resources:
                if "sequence_data" in r.identifier or ".tod" in r.identifier:
                    print("   ", r.resource_type, r.identifier, len(r.data()), "bytes")
    except Exception:
        pass
