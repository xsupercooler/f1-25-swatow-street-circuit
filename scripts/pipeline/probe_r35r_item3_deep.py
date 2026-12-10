"""Deep forensic check #2 for Item #3 (Black Driver Silhouettes):
1. Compare ALL DDGIRes volumes in SG, ZV, ST.
2. Check if `shantou_n_dev_common.wep` (and ALL World resources in `shantou_n_dev.erp`) actually load `podium.layer`, `lightprobes.layer`, `lights.layer`, etc.
3. Check ALL resources in `shantou_n_dev.erp` vs `zandvoort` / `singapore` `World` (`*.wep`) & `EventGraph` & `TimeOfDay` & `BakedLightList` & `probes_garage_*.shprobes`!
4. Check `swofty` track config / `track_info` / `shantou_n_dev.assetgroup` on disk!
"""
from __future__ import annotations
import sys, xml.etree.ElementTree as ET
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

print("=== 1) DDGI VOLUMES ===")
for tag, p in [
    ("ST_DDGI", ST),
    ("SG_DDGI", GAME / r"2025_asset_groups\environment_package\tracks\singapore\probes\config.ddgi.erp"),
    ("ZV_DDGI", GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\probes\config.ddgi.erp"),
]:
    ar = erp.ErpFile.open(p)
    txt = ar.find("eaid://ego_package/ddgi_resource").data().decode("utf-8", errors="replace")
    root = ET.fromstring(txt)
    vols = root.findall("volume")
    print(f"  {tag}: {len(vols)} volumes")
    for v in vols:
        nm = v.attrib.get("name")
        act = v.find("active").attrib.get("value") if v.find("active") is not None else None
        gs = v.find("grid_settings")
        org = gs.find("origin").attrib if (gs is not None and gs.find("origin") is not None) else None
        cnt = v.find("counts").attrib if v.find("counts") is not None else None
        print(f"    - {nm}: active={act} origin={org} counts={cnt}")
    ar.close()

print("\n=== 2) WORLD (.wep) LAYERS IN SHANTOU vs SINGAPORE ===")
for tag, p in [
    ("ST", ST),
    ("SG_COMMON", GAME / r"2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"),
    ("SG_F1", GAME / r"2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"),
]:
    ar = erp.ErpFile.open(p)
    for r in ar.resources:
        if r.resource_type == "World":
            txt = r.data().decode("utf-8", errors="replace")
            has_pod = "podium" in txt
            has_lp = "lightprobes" in txt
            has_pb = "pitboard" in txt
            print(f"  [{tag}] World {r.identifier.split('/')[-1]}: len={len(txt)} podium={has_pod} lightprobes={has_lp} pitboard={has_pb}")
            if "common" in r.identifier or "f1.wep" in r.identifier:
                import re
                lays = re.findall(r'eaid://[^\s"<>]+\.layer', txt)
                print(f"    layers ({len(lays)}):", [x.split('/')[-1] for x in lays])
    ar.close()

print("\n=== 3) CHECK SHANTOU FILES ON DISK IN GAME FOLDER ===")
for p in sorted(GAME.rglob("*shantou*")):
    if not p.name.endswith(".mipmaps"):
        print(" ", p.relative_to(GAME), p.stat().st_size if p.is_file() else "<DIR>")

print("\n=== 4) CHECK F1 25 GLOBAL RTT / TUNNEL / DRIVER PORTRAIT ERPs ===")
for p in sorted((GAME / "2025_asset_groups").rglob("*.erp")):
    nm = p.name.lower()
    if any(k in nm for k in ("rtt", "tunnel", "portrait", "grid", "podium", "driver", "broadcast", "ui_character", "standings", "presentation", "pre_race", "post_race")):
        print(" ", p.relative_to(GAME / "2025_asset_groups"))
