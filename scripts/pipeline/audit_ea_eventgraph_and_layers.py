"""1) Resolve ALL real field names & component types inside singapore/abu_dhabi/baku WOInstances layers
   (especially objects_lights, floodlights, buildings, dressing, lights, timeofday).
2) Dump ALL node types and UUID targets inside singapore_common.wep?event_graph & abu_dhabi_common.wep?event_graph
   (especially around TODSunAngle!) and check if TODSunAngle toggles layer objects/components/lights!
3) Also check Swofty's swofty.json schema / installed Swofty files in F125_Shantou for any TOD file-selection capability.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, pkg

TRACKS_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")

def inspect_track_layers_and_eg(trk: str):
    wep_p = TRACKS_ROOT / trk / "wep" / f"{trk}_common.erp"
    ar = erp.open_erp(wep_p)
    print(f"\n================ {trk} ================")

    # Build full UID -> (layer, name, modell, components) map AND collect ALL resolved string-table field names!
    uid_map = {}
    all_field_names = Counter()
    all_comp_types = Counter()
    interesting_fields = {}

    for r in ar.resources:
        if r.resource_type != "WOInstances":
            continue
        lname = r.identifier.split("/")[-1]
        raw = r.data()
        try:
            lp = pkg.lesen(raw)
        except Exception:
            continue
        # Resolve string table from Paket (`pkg.zeichenketten_bloecke` or `lp.namen` / `lp.werte`?)
        # Check lp attrs once
        if not all_field_names:
            print("  Paket attrs:", [a for a in dir(lp) if not a.startswith("_")])
        # Extract all ASCII strings in interesting layers
        if any(w in lname for w in ("objects_lights", "floodlights", "buildings", "timeofday", "emissive", "windows", "signs", "lights")):
            s_hits = sorted(set(x.decode("ascii", "ignore") for x in re.findall(rb"[A-Za-z0-9_./:-]{4,80}", raw) if any(k in x.lower() for k in (b"night", b"day", b"tod", b"sun", b"illum", b"vis", b"switch", b"light", b"emiss", b"glow", b"component", b"state", b"mode", b"phase", b"time", b"fade", b"enable", b"active"))))
            # Filter out eaid:// paths
            non_uri = [s for s in s_hits if not s.startswith("eaid://") and "eaid://" not in s and not s.endswith(".tif") and not s.endswith(".idf")]
            if non_uri:
                print(f"  [{lname}] non-URI keywords ({len(non_uri)}): {non_uri[:35]}")

        for inst in lp.instanzen():
            uid = getattr(inst, "uniqueid", None)
            if uid:
                uid_map[uid] = (lname, inst.name, str(inst.modell).split("/")[-1] if inst.modell else "")

    # Now inspect EventGraph: find ALL strings + check which layer instance UUIDs appear in EventGraph binary!
    eg_res = next((r for r in ar.resources if r.resource_type == "EventGraph"), None)
    if eg_res:
        raw_eg = eg_res.data()
        # Check every 16-byte UUID in uid_map!
        eg_matched_layers = Counter()
        eg_matched_samples = {}
        for uid_hex, info in uid_map.items():
            b16 = bytes.fromhex(uid_hex)
            if b16 in raw_eg:
                eg_matched_layers[info[0]] += 1
                eg_matched_samples.setdefault(info[0], []).append((uid_hex, info[1], info[2]))
        print(f"  EventGraph ({len(raw_eg)} B) references {sum(eg_matched_layers.values())} layer instances across layers:")
        for ln, c in eg_matched_layers.most_common(25):
            print(f"    {c:4d}x {ln:42s} e.g. {eg_matched_samples[ln][:3]}")

        # Find ALL unique readable action/event/node strings in EventGraph!
        eg_words = sorted(set(x.decode("ascii", "ignore") for x in re.findall(rb"[A-Za-z][A-Za-z0-9_]{3,60}", raw_eg)))
        eg_tod_act = [w for w in eg_words if any(k in w.lower() for k in ("tod", "sun", "night", "day", "vis", "show", "hide", "enable", "disable", "light", "illum", "emiss", "glow", "mat", "render", "object", "switch", "toggle", "fade", "set", "activate", "deactivate"))]
        print(f"  EventGraph action/TOD/vis/light node names ({len(eg_tod_act)}):")
        print("   ", eg_tod_act[:80])

for t in ("singapore", "abu_dhabi", "baku"):
    inspect_track_layers_and_eg(t)
