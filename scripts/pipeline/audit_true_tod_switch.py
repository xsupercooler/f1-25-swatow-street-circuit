"""Forensic investigation of TRUE native F1 25 Day-OFF / Night-ON switching mechanisms for Codex R34-028/029:
1) Decode EventGraph `TODSunAngle` & `show`/`hide` binary structure in singapore_common.wep?event_graph & abu_dhabi!
2) Inspect `sequence_data.tod` & `sequence_test.todconfig` & `trackinfo_singapore` vs `shantou_n_dev`!
3) Scan ALL 390 shader ERPs in `shader_package_2025` for any shader mentioning `night`, `sun`, `tod`, `day`, `illumination`, `WSM`, `lightmap_object_opaque`, `bulb`!
4) Check `swofty.json` / `F125_Shantou/toolchain` for Swofty conditional/TOD file loading support!
"""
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
SHANTOU_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"

# 1) Inspect EventGraph TODSunAngle & show/hide in singapore!
print("=== 1) SINGAPORE EventGraph `TODSunAngle` & `show`/`hide` DECODING ===")
ar_s = erp.open_erp(TRACKS_ROOT / "singapore/wep/singapore_common.erp")
eg_raw = next(r for r in ar_s.resources if r.resource_type == "EventGraph").data()

# Map all layer UIDs in singapore
uid_map = {}
for r in ar_s.resources:
    if r.resource_type != "WOInstances": continue
    try:
        lp = pkg.lesen(r.data())
        for inst in lp.instanzen():
            if getattr(inst, "uniqueid", None):
                uid_map[bytes.fromhex(inst.uniqueid)] = (r.identifier.split("/")[-1], inst.name, str(inst.modell).split("/")[-1] if inst.modell else "")
    except Exception:
        pass

for kw in (b"TODSunAngle", b"show", b"hide", b"Enable", b"Disable"):
    hits = [m.start() for m in re.finditer(re.escape(kw), eg_raw)]
    print(f"\n  Keyword {kw!r}: {len(hits)} hits")
    for pos in hits[:4]:
        # Print readable strings AND any matched UIDs within [-160..+240] bytes!
        win = eg_raw[max(0, pos - 160) : min(len(eg_raw), pos + 260)]
        words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z][A-Za-z0-9_]{2,50}", win)]
        matched_uids = [info for b16, info in uid_map.items() if b16 in win]
        print(f"    @{pos}: words={words[:18]} | uids={matched_uids[:4]}")

# 2) Inspect shantou_n_dev-timeofday.layer & sequence_data.tod!
print("\n=== 2) SHANTOU vs SINGAPORE timeofday.layer & sequence_data.tod ===")
ar_st = erp.open_erp(SHANTOU_ERP)
for lbl, ar_x, lname in (("shantou", ar_st, "shantou_n_dev-timeofday.layer"), ("singapore", ar_s, "singapore-timeofday.layer")):
    r = next(x for x in ar_x.resources if x.identifier.endswith(lname))
    lp = pkg.lesen(r.data())
    print(f"  [{lbl}] {lname}:")
    for inst in lp.instanzen():
        print(f"    INST {inst.name}")
        for f in inst.block.felder:
            fn = lp.wert(f.name) if isinstance(f.name, pkg.Verweis) else f.name
            fv = lp.wert(f.wert) if isinstance(f.wert, pkg.Verweis) else f.wert
            if isinstance(fv, pkg.Block):
                for f2 in fv.felder:
                    fn2 = lp.wert(f2.name) if isinstance(f2.name, pkg.Verweis) else f2.name
                    fv2 = lp.wert(f2.wert) if isinstance(f2.wert, pkg.Verweis) else f2.wert
                    if isinstance(fv2, pkg.Block):
                        for f3 in fv2.felder:
                            print(f"      .{fn}.{fn2}.{lp.wert(f3.name)} = {lp.wert(f3.wert)!r}")
                    else:
                        print(f"      .{fn}.{fn2} = {fv2!r}")
            else:
                print(f"      .{fn} = {fv!r}")

# Check sequence_data.tod in core_assets!
print("\n=== 3) SEARCH CORE_ASSETS FOR sequence_data.tod / sequence_test.todconfig ===")
core_dir = GAME_ROOT / "2025_asset_groups/environment_package/core_assets"
for p in sorted(core_dir.rglob("*.erp")):
    if any(k in p.name.lower() for k in ("tod", "sequence", "light", "common", "sky", "time")):
        print("  core erp:", p.relative_to(core_dir), p.stat().st_size)
        try:
            ar_c = erp.open_erp(p)
            for r in ar_c.resources:
                if any(k in r.identifier.lower() for k in ("sequence", ".tod", "night", "illum", "lightmap")):
                    raw_c = r.data()
                    print(f"    res: {r.resource_type} {r.identifier} ({len(raw_c)} B)")
                    # Print any ASCII keywords in sequence_data.tod!
                    if ".tod" in r.identifier.lower():
                        kws = sorted(set(w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z][A-Za-z0-9_]{3,50}", raw_c)))
                        rel = [w for w in kws if any(x in w.lower() for x in ("night", "day", "illum", "emiss", "light", "sun", "glow", "radiance", "baked", "wsm", "bulb", "window", "sky", "ambient", "env", "exp", "intens"))]
                        print(f"      keywords ({len(rel)}): {rel[:60]}")
        except Exception as ex:
            print("    err:", ex)

# 4) Scan shader_package_2025 for ANY shader referencing night/tod/sun/illumination/WSM in constant buffer names!
print("\n=== 4) SCAN shader_package_2025 FOR NIGHT / TOD / ILLUMINATION / WSM SHADERS ===")
sh_dir = GAME_ROOT / "2025_asset_groups/shader_package_2025"
if not sh_dir.exists():
    sh_dir = GAME_ROOT / "shader_package_2025"
print("  shader dir:", sh_dir, sh_dir.exists())
if sh_dir.exists():
    sh_hits = []
    for p in sorted(sh_dir.rglob("*.erp")):
        if not any(k in p.name.lower() for k in ("object", "light", "bulb", "screen", "window", "emiss", "glow", "decal", "neon", "jumbo")):
            continue
        try:
            ar_sh = erp.open_erp(p)
            for r in ar_sh.resources:
                raw_s = r.data()
                found = [kw.decode() for kw in (b"nightLightIntensity", b"illuminationLevel", b"WorldLightMap", b"sunDirection", b"sunIntensity", b"timeOfDay", b"nightFactor", b"emissiveScale", b"selfIlluminationLevelWSM", b"me_selfIlluminationLevelWSM") if kw in raw_s]
                if found:
                    sh_hits.append((p.name, r.identifier.split("/")[-1], found))
        except Exception:
            pass
    print(f"  Matched {len(sh_hits)} shader resources:")
    for row in sh_hits[:45]:
        print("   ", row)
