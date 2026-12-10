"""Ruthless forensic diff for Black Driver Portraits (Item #3):
1. Compare EVERY non-SpotLight instance in `lights.layer` (Sun, Skylight, WorldLightMap, Ambient, Directional, etc.) between SG, ZV, and Shantou!
2. Compare `sky.layer`, `timeofday.layer`, `postprocess.layer`, `fog.layer`, `podium.layer` (ALL instances & fields!) between SG, ZV, and Shantou!
3. Check `EventGraph` resources in Shantou vs SG & ZV (does EventGraph drive RTT lighting / podium / tunnel?)!
4. Search `ui_package/flow_race.erp` & `post_race_results.erp` for `rtt` / `driver` / `portrait` / `starting_grid` / `podium` / `tunnel`!
5. Compare `shantou_n_dev` `TimeOfDay` (`sequence_data.*.tod`) against official F1 25 `core_assets`!
"""
from __future__ import annotations
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")
SG = GAME / r"2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
ZV = GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\wep\zandvoort_common.erp"

def dump_layer_nonspot(ar, suf, tag):
    r = next((rr for rr in ar.resources if rr.identifier.endswith(suf)), None)
    if r is None:
        print(f"  [{tag}] {suf}: MISSING")
        return
    pk = pkg.lesen(r.data())
    counts = {}
    specials = []
    for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = str(pk.wert(pk.feld(b, "name").wert))
        tpl = str(pk.wert(pk.feld(b, "template").wert))
        counts[tpl] = counts.get(tpl, 0) + 1
        if tpl not in ("SpotLight", "PointLight"):
            ov = pk.feld(b, "overrides").wert.ziel
            d = {}
            for f in ov.felder:
                fn = str(pk.wert(f.name))
                if f.wert.typ == 0x80 and fn != "WorldObject":
                    sub = {}
                    for sf in f.wert.ziel.felder:
                        sfn = str(pk.wert(sf.name))
                        try:
                            v = pk.wert(sf.wert)
                            if not isinstance(v, (bytes, bytearray)) and len(str(v)) < 120:
                                sub[sfn] = v
                        except: pass
                    d[fn] = sub
            specials.append((nm, tpl, d))
    print(f"  [{tag}] {suf} counts={counts}")
    for nm, tpl, d in specials[:20]:
        print(f"    {nm} ({tpl}): {d}")

print("=== 1) LIGHTS / SKY / TOD / POSTPROCESS / FOG COMPARISON ===")
for tag, p in [("SG", SG), ("ZV", ZV), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    for suf in ("-lights.layer", "-sky.layer", "-timeofday.layer", "-fog.layer"):
        dump_layer_nonspot(ar, suf, tag)
    ar.close()

print("\n=== 2) EVENTGRAPH RESOURCES IN ST vs SG vs ZV ===")
for tag, p in [("SG", SG), ("ZV", ZV), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    egs = [(r.identifier.split("/")[-1], len(r.data())) for r in ar.resources if r.resource_type == "EventGraph"]
    print(f"  [{tag}] EventGraphs ({len(egs)}):", egs)
    ar.close()

print("\n=== 3) CHECK IF SHANTOU HAS `sequence_data` OVERRIDING CORE F1 25 TOD! ===")
ar_st = erp.ErpFile.open(ST)
for r in ar_st.resources:
    if r.resource_type in ("TimeOfDay", "TimeOfDayConfig") or "sequence_data" in r.identifier or "sky" in r.identifier:
        if not r.identifier.endswith((".tif", ".tif.image", ".dds", ".dds.image")):
            print("  ST:", r.resource_type, r.identifier, len(r.data()))
ar_st.close()

print("\n=== 4) CHECK F1 25 CORE `sequence_data` / `rtt` IN `environment_package/core_assets` ===")
for ep in sorted((GAME / "2025_asset_groups" / "environment_package" / "core_assets").rglob("*.erp")):
    nm = ep.name.lower()
    if any(k in nm for k in ("sky", "tod", "light", "rtt", "sequence", "probe", "podium", "driver", "common")):
        print(" ", ep.relative_to(GAME / "2025_asset_groups"))
