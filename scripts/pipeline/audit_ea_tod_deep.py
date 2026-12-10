"""Surgical forensic check of:
1) WorldLightMap & SkyLight across singapore, abu_dhabi, baku, las_vegas, shantou_n_dev
2) Full recursive overrides of 1 instance from singapore-floodlights, baku-floodlights, abu_dhabi-floodlights, singapore-objects_lights
3) Exact binary neighborhood of `show`, `hide`, `TODSunAngle`, and `WorldObjectNode` inside singapore_common.wep?event_graph
4) Search F125_Shantou for swofty documentation / manifest schema regarding TOD/weather/session conditional loading.
"""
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

def dump_block_rec(lp, blk, indent="    ", depth=0):
    if depth > 4:
        return
    for f in blk.felder:
        fn = lp.wert(f.name) if isinstance(f.name, pkg.Verweis) else f.name
        fv = lp.wert(f.wert) if isinstance(f.wert, pkg.Verweis) else f.wert
        if isinstance(fv, pkg.Block):
            print(f"{indent}.{fn}:")
            dump_block_rec(lp, fv, indent + "  ", depth + 1)
        else:
            if isinstance(fv, (list, tuple)) and len(fv) > 8:
                fv = f"list({len(fv)}): {fv[:4]}..."
            print(f"{indent}.{fn} = {fv!r}")

print("=== 1) WorldLightMap & SkyLight COMPARISON ===")
for lbl, erp_p, lname in (
    ("singapore", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-lights.layer"),
    ("abu_dhabi", TRACKS_ROOT / "abu_dhabi/wep/abu_dhabi_common.erp", "abu_dhabi-lights.layer"),
    ("baku", TRACKS_ROOT / "baku/wep/baku_common.erp", "baku-lights.layer"),
    ("las_vegas", TRACKS_ROOT / "las_vegas/wep/las_vegas_common.erp", "las_vegas-lights.layer"),
    ("shantou_r34j", SHANTOU_ERP, "shantou_n_dev-lights.layer"),
):
    ar = erp.open_erp(erp_p)
    r = next(x for x in ar.resources if x.identifier.endswith(lname))
    lp = pkg.lesen(r.data())
    print(f"\n[{lbl} - {lname}]")
    for inst in lp.instanzen():
        if any(k in inst.name.lower() for k in ("worldlight", "skylight", "lightmap")):
            print(f"  INST {inst.name} (uid={inst.uniqueid})")
            dump_block_rec(lp, inst.block, "    ")

print("\n=== 2) FLOODLIGHTS & OBJECTS_LIGHTS FIRST INSTANCE RECURSIVE OVERRIDES ===")
for lbl, erp_p, lname in (
    ("singapore-floodlights", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-floodlights.layer"),
    ("baku-floodlights", TRACKS_ROOT / "baku/wep/baku_common.erp", "baku-floodlights.layer"),
    ("abu_dhabi-floodlights", TRACKS_ROOT / "abu_dhabi/wep/abu_dhabi_common.erp", "abu_dhabi-floodlights.layer"),
    ("singapore-objects_lights", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-objects_lights.layer"),
    ("abu_dhabi-lightmap_wsm", TRACKS_ROOT / "abu_dhabi/wep/abu_dhabi_common.erp", "abu_dhabi-lightmap_wsm.layer"),
):
    ar = erp.open_erp(erp_p)
    r = next((x for x in ar.resources if x.identifier.endswith(lname)), None)
    if r is None: continue
    lp = pkg.lesen(r.data())
    insts = list(lp.instanzen())
    print(f"\n[{lbl}] total={len(insts)} first 2:")
    for inst in insts[:2]:
        print(f"  INST {inst.name} (uid={inst.uniqueid})")
        dump_block_rec(lp, inst.block, "    ")

print("\n=== 3) CHECK SINGAPORE EventGraph `show`/`hide` & `TODSunAngle` NEIGHBORHOOD ===")
ar_s = erp.open_erp(TRACKS_ROOT / "singapore/wep/singapore_common.erp")
eg_raw = next(r for r in ar_s.resources if r.resource_type == "EventGraph").data()
for kw in (b"show", b"hide", b"TODSunAngle"):
    hits = [m.start() for m in re.finditer(rb"\x00" + kw + rb"\x00", eg_raw)]
    print(f"  Exact string {kw!r}: {len(hits)} occurrences")
    for pos in hits[:3]:
        s0, s1 = max(0, pos - 90), min(len(eg_raw), pos + 130)
        words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z0-9_./:-]{3,60}", eg_raw[s0:s1])]
        print(f"    @{pos}: {words}")

# Also check if shantou_n_dev EventGraph has TODSunAngle / show / hide!
ar_st = erp.open_erp(SHANTOU_ERP)
eg_st = next((r for r in ar_st.resources if r.resource_type == "EventGraph"), None)
if eg_st:
    raw_st = eg_st.data()
    st_words = sorted(set(x.decode("ascii", "ignore") for x in re.findall(rb"[A-Za-z][A-Za-z0-9_]{3,60}", raw_st)))
    print("\n  [shantou_n_dev EventGraph] matching tod/sun/show/hide/vis/enable/worldobject:", [w for w in st_words if any(k in w.lower() for k in ("tod", "sun", "show", "hide", "vis", "enable", "disable", "worldobject", "night", "day"))][:40])

print("\n=== 4) CHECK SWOFTY FILES/DOCS IN F125_SHANTOU ===")
for p in sorted(F125.rglob("*swofty*")):
    if p.is_file() and p.suffix.lower() in (".md", ".txt", ".py", ".json", ".yaml", ".yml") and "candidates" not in str(p) and "evidence" not in str(p):
        print(" ", p.relative_to(F125))
