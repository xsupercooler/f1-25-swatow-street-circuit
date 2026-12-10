"""Decode `EventGraph` (`singapore_common.wep?event_graph`, `abu_dhabi_common.wep?event_graph`,
`baku_common.wep?event_graph`, and `shantou_n_dev`'s own `EventGraph`) to discover EXACTLY how
official EA F1 25 `TODSunAngle` switches objects/lights/emissives OFF in daytime and ON at night!"""
from __future__ import annotations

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
SHANTOU_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"

def inspect_event_graph(label: str, erp_path: Path):
    ar = erp.open_erp(erp_path)
    eg_res = next((r for r in ar.resources if r.resource_type == "EventGraph"), None)
    if eg_res is None:
        print(f"[{label}] NO EventGraph resource!")
        return
    raw = eg_res.data()
    print(f"\n================ {label}: {eg_res.identifier} ({len(raw)} bytes) ================")
    print("  Magic/header:", raw[:32])
    # Try parsing with pkg.lesen!
    try:
        eg = pkg.lesen(raw)
        print(f"  pkg.lesen SUCCESS! top blocks={len(eg.bloecke)}, string_tables={len(eg.zeichenketten) if hasattr(eg,'zeichenketten') else 'N/A'}")
        # Build UID -> instance name map across all WOInstances layers!
        uid_to_inst = {}
        for r in ar.resources:
            if r.resource_type != "WOInstances":
                continue
            try:
                lp = pkg.lesen(r.data())
                for inst in lp.instanzen():
                    if getattr(inst, "uniqueid", None):
                        uid_to_inst[inst.uniqueid] = (r.identifier.split("/")[-1], inst.name, str(inst.modell).split("/")[-1])
            except Exception:
                pass
        print(f"  Indexed {len(uid_to_inst)} layer instance UUIDs.")

        # Walk blocks recursively to find TODSunAngle nodes & their connected action/target nodes!
        def resolve_val(v):
            if hasattr(v, "typ") and hasattr(v, "index"):
                # Resolve string table reference if possible
                try:
                    return eg.text(v)
                except Exception:
                    return str(v)
            if isinstance(v, (bytes, bytearray)) and len(v) == 16:
                hx = v.hex()
                if hx in uid_to_inst:
                    return f"UID({hx} -> {uid_to_inst[hx]})"
                return f"bytes16({hx})"
            return v

        def walk(blk, depth=0, hits=None):
            if hits is None: hits = []
            bname = eg.text(blk.name) if hasattr(eg, "text") and hasattr(blk, "name") else str(getattr(blk, "name", ""))
            btype = eg.text(blk.typ) if hasattr(eg, "text") and hasattr(blk, "typ") else str(getattr(blk, "typ", ""))
            fdict = {}
            for f in getattr(blk, "felder", []):
                fn = eg.text(f.name) if hasattr(eg, "text") else str(f.name)
                fdict[fn] = resolve_val(f.wert)
            if any("todsunangle" in str(x).lower() or "sunangle" in str(x).lower() or "visibility" in str(x).lower() or "night" in str(x).lower() or "illumination" in str(x).lower() or "enable" in str(x).lower() for x in [bname, btype] + list(fdict.keys()) + list(fdict.values())):
                hits.append((depth, btype, bname, fdict))
            for ch in getattr(blk, "kinder", []):
                walk(ch, depth + 1, hits)
            return hits

        print("  eg attrs:", [a for a in dir(eg) if not a.startswith("_")])
        # Print all strings in string tables matching interesting keywords
        if hasattr(eg, "texte"):
            tlist = [t for t in eg.texte if any(w in t.lower() for w in ("tod", "sun", "night", "day", "vis", "light", "emiss", "mat", "enable", "show", "hide", "set", "node", "switch", "render", "object", "mesh", "layer", "param", "selfillum", "glow", "bulb"))]
            print(f"  eg.texte matching keywords ({len(tlist)}):", tlist[:60])
        elif hasattr(eg, "tabellen"):
            for ti, tab in enumerate(eg.tabellen):
                print(f"  table {ti} len={len(tab)} sample={tab[:15]}")
    except Exception as ex:
        print(f"  pkg.lesen failed: {ex}")
        # Fallback: extract ASCII strings around TODSunAngle
        for m in re.finditer(rb"TODSunAngle", raw):
            s0 = max(0, m.start() - 120)
            s1 = min(len(raw), m.end() + 240)
            chunk = raw[s0:s1]
            words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z0-9_./:\-]{4,80}", chunk)]
            print("  NEAR TODSunAngle:", words)
            break

for lbl, p in (
    ("singapore", TRACKS_ROOT / "singapore/wep/singapore_common.erp"),
    ("abu_dhabi", TRACKS_ROOT / "abu_dhabi/wep/abu_dhabi_common.erp"),
    ("baku", TRACKS_ROOT / "baku/wep/baku_common.erp"),
    ("shantou_r34j", SHANTOU_ERP),
):
    inspect_event_graph(lbl, p)
