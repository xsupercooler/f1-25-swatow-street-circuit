"""Deep forensic survey of official EA F1 25 tracks (singapore, baku, abu_dhabi, las_vegas, bahrain)
to discover the EXACT native engine mechanism used for real Daytime-OFF / Nighttime-ON glowing objects!
Checks:
1) Non-AI ERP file layout per track (time-of-day ERPs? bake ERPs? wep ERPs?)
2) ALL distinct shaders & material constants used on glowing buildings/signs/windows/neons/bulbs in singapore, baku, abu_dhabi!
3) ALL WOInstances layer names & instance component/field names (e.g., NightOnly? TimeOfDay? Illumination? MaterialAnim? Animation? Curve? Trigger? Visibility?)
4) ALL timeofday.layer / lights.layer / postprocess.layer references to object illumination / curves!
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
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

print("=== 1) NON-AI ERP LAYOUT ===")
for trk in ("singapore", "baku", "abu_dhabi", "las_vegas", "bahrain"):
    td = TRACKS_ROOT / trk
    if not td.exists():
        continue
    erps = [p.relative_to(td) for p in sorted(td.rglob("*.erp")) if "ai" not in p.parts and "probes" not in p.parts]
    print(f"\n[{trk}] ({len(erps)} ERPs):")
    for e in erps:
        print(f"  {e}  ({(td / e).stat().st_size / 1048576:.2f} MiB)")

print("\n=== 2) SHADER & MATERIAL SURVEY ON SINGAPORE & BAKU & ABU_DHABI ===")
for trk in ("singapore", "baku", "abu_dhabi"):
    erp_p = TRACKS_ROOT / trk / f"{trk}_common.erp"
    if not erp_p.exists():
        continue
    ar = erp.open_erp(erp_p)
    sh_cnt = Counter()
    illum_mats = []
    glow_shaders = Counter()
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            m = gfx.Material.aus_bytes(r.data())
            sh = Path(m.shader).name
            sh_cnt[sh] += 1
            cs = dict(m.konstanten())
            si = cs.get("me_selfIlluminationLevel", (0.0,))[0]
            gl = cs.get("me_glowLevel", (0.0,))[0]
            if (isinstance(si, (int, float)) and si > 0) or (isinstance(gl, (int, float)) and gl > 0) or any(k in sh.lower() for k in ("light", "emiss", "glow", "bulb", "neon", "night", "illum", "window", "screen", "sign", "led")):
                glow_shaders[sh] += 1
                if len(illum_mats) < 25 and any(k in r.identifier.lower() for k in ("sign", "neon", "hotel", "tower", "win", "light", "led", "screen", "glow", "billboard", "logo")):
                    illum_mats.append((r.identifier.split("/")[-1], sh, {k: v for k, v in cs.items() if any(w in k.lower() for w in ("illum", "glow", "night", "day", "time", "emiss", "bright", "intensity", "fade", "thresh"))}))
    print(f"\n[{trk}_common.erp] Glow/Light shaders ({sum(glow_shaders.values())}):")
    for sh, c in glow_shaders.most_common(30):
        print(f"  {c:4d}x  {sh}")
    print(f"  Sample glowing sign/building materials:")
    for nm, sh, cs in illum_mats[:15]:
        print(f"    {nm:45s} | {sh:38s} | {cs}")

    # Check ALL layer files in wep/{trk}_common.erp too!
    wep_p = TRACKS_ROOT / trk / "wep" / f"{trk}_common.erp"
    if wep_p.exists():
        ar_w = erp.open_erp(wep_p)
        print(f"\n  [{trk}/wep/{trk}_common.erp] Resource types & layer names:")
        rtypes = Counter(r.resource_type for r in ar_w.resources)
        print("   ", dict(rtypes))
        for r in ar_w.resources:
            if r.resource_type == "WOInstances" or "layer" in r.identifier.lower() or "timeofday" in r.identifier.lower() or "light" in r.identifier.lower():
                print(f"    {r.resource_type:22s} {r.identifier.split('/')[-1]}")
        # Inspect ALL unique field names on WOInstances in wep/{trk}_common.erp!
        field_names = Counter()
        tod_values = []
        for r in ar_w.resources:
            if r.resource_type != "WOInstances":
                continue
            try:
                lp = pkg.lesen(r.data())
            except Exception:
                continue
            for inst in lp.instanzen():
                for f in inst.block.felder:
                    fn = str(f.name)
                    field_names[fn] += 1
                    if any(w in fn.lower() for w in ("night", "day", "time", "tod", "illum", "visib", "emiss", "light", "switch", "cond", "mode", "phase", "state")):
                        if len(tod_values) < 25:
                            tod_values.append((r.identifier.split("/")[-1], inst.name, fn, f.wert))
        print(f"  Unique WOInstances field names matching night/day/time/vis/illum/switch:")
        for fn, c in field_names.most_common():
            if any(w in fn.lower() for w in ("night", "day", "time", "tod", "illum", "visib", "emiss", "light", "switch", "cond", "mode", "phase", "state", "anim", "curve", "mat")):
                print(f"    {c:5d}x  {fn}")
        print(f"  Sample TOD/Vis field values:")
        for row in tod_values[:15]:
            print("   ", row)
