"""Inspect wep/{singapore,abu_dhabi,las_vegas,baku}_common.erp for REAL native Day-OFF / Night-ON switching:
1) ALL WOInstances layer names & World resource text/XML (does World gate layers by TimeOfDay?!)
2) ALL GfxMaterialRes shaders & constants in wep/*_common.erp (esp. lightmap_object_opaque vs windows, bulb_*, neon, hotel!)
3) ALL fields on WOInstances in wep/singapore_common.erp (not just matching substrings — check ALL field names!)
4) Check shader_package_2025 for ANY shader whose name or constant buffer mentions day/night/tod/sun/illumination!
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

from ego import erp, grafik as gfx, pkg

TRACKS_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")

for trk in ("singapore", "abu_dhabi", "las_vegas", "baku"):
    wep_p = TRACKS_ROOT / trk / "wep" / f"{trk}_common.erp"
    ar = erp.open_erp(wep_p)
    print(f"\n================ {trk}/wep/{trk}_common.erp ================")
    layers = sorted(r.identifier.split("/")[-1] for r in ar.resources if r.resource_type == "WOInstances")
    print(f"WOInstances layers ({len(layers)}):", layers)

    # Check World & EventGraph & timeofday.layer raw strings!
    for r in ar.resources:
        if r.resource_type in ("World", "EventGraph") or "timeofday" in r.identifier.lower():
            raw = r.data()
            strs = sorted(set(re.findall(rb"[A-Za-z0-9_./:-]{5,80}", raw)))
            interesting = [s.decode("ascii", "ignore") for s in strs if any(w in s.lower() for w in (b"night", b"day", b"dusk", b"sunset", b"dawn", b"tod", b"time", b"illum", b"light", b"emiss", b"glow", b"switch", b"visib", b"layer", b"nefx", b"sun", b"moon", b"sky", b"bulb", b"window"))]
            print(f"  [{r.resource_type}] {r.identifier.split('/')[-1]} ({len(raw)} B) interesting strings ({len(interesting)}):")
            for s in interesting[:35]:
                print(f"    {s}")

    # Check ALL shaders used in wep/{trk}_common.erp!
    sh_cnt = Counter()
    sh_consts = {}
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        m = gfx.Material.aus_bytes(r.data())
        sh = Path(m.shader).name
        sh_cnt[sh] += 1
        cs = dict(m.konstanten())
        if sh not in sh_consts:
            sh_consts[sh] = (r.identifier.split("/")[-1], sorted(cs.keys()))
    print(f"  All glowing/emissive/light/window/bulb/sign shaders in {trk}:")
    for sh, c in sh_cnt.most_common():
        if any(w in sh.lower() for w in ("light", "bulb", "emiss", "glow", "illum", "window", "night", "day", "screen", "jumbo", "sign", "neon", "led", "sky", "city")):
            sample_m, ks = sh_consts[sh]
            rel_k = [k for k in ks if any(w in k.lower() for w in ("illum", "glow", "night", "day", "time", "emiss", "bright", "intensity", "thresh", "fade", "light", "colour", "color", "tint", "sun"))]
            print(f"    {c:4d}x  {sh:42s} (e.g. {sample_m}) -> {rel_k}")

    # Check ALL unique field names across ALL WOInstances in singapore & abu_dhabi!
    if trk in ("singapore", "abu_dhabi"):
        all_fields = Counter()
        sample_non_std = {}
        for r in ar.resources:
            if r.resource_type != "WOInstances":
                continue
            try:
                lp = pkg.lesen(r.data())
            except Exception:
                continue
            for inst in lp.instanzen():
                for f in inst.block.felder:
                    fn = f.name.text if hasattr(f.name, "text") else str(f.name)
                    all_fields[fn] += 1
                    if fn not in sample_non_std and any(w in fn.lower() for w in ("night", "day", "time", "tod", "illum", "vis", "emiss", "light", "switch", "cond", "mode", "phase", "state", "glow", "intensity", "sun", "weather", "rain")):
                        sample_non_std[fn] = (r.identifier.split("/")[-1], inst.name, f.wert)
        print(f"  ALL WOInstances field names (top 40 of {len(all_fields)}):")
        print("   ", [k for k, _ in all_fields.most_common(40)])
        print(f"  Matching TOD/Vis/Light/Illum field names ({len(sample_non_std)}):")
        for fn, ex in sorted(sample_non_std.items()):
            print(f"    {all_fields[fn]:5d}x {fn:35s} e.g. {ex}")
