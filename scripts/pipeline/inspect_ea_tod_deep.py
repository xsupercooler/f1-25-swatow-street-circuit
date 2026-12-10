import re, sys
from pathlib import Path

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")

# 1) Find where *.nefx2*.erp live & check which ones contain `nightLightIntensity` or `tod` or `selfIllumination`
shader_erps = sorted(GAME_ROOT.rglob("*.nefx2*.erp"))
print(f"Found {len(shader_erps)} .nefx2*.erp files under {GAME_ROOT}")
for sp in shader_erps:
    nm = sp.name.lower()
    if any(k in nm for k in ("light", "illum", "bulb", "emiss", "night", "window", "sign", "screen", "opaque", "alpha", "glow", "neon", "tod")):
        try:
            sa = erp.open_erp(sp)
            hits = []
            for r in sa.resources:
                raw = b"".join(f.read() for f in r.fragments)
                if b"nightLightIntensity" in raw:
                    # Check if cb4[330].z or similar is near it, or list which shaders are inside
                    hits.append(Path(r.identifier).name)
            if hits:
                print(f"  {sp.name:42s}: {len(hits)} res mention nightLightIntensity -> {hits[:6]}")
        except Exception:
            pass

# 2) Inspect abu_dhabi-timeofday.layer, abu_dhabi-objects_lights.layer, abu_dhabi-floodlights.layer, and abu_dhabi-buildings.layer!
abu = erp.open_erp(GAME_ROOT / "environment_package/tracks/abu_dhabi/wep/abu_dhabi_common.erp")
for lname in ("abu_dhabi-timeofday.layer", "abu_dhabi-env-objects-animations.layer", "abu_dhabi-objects_lights.layer", "abu_dhabi-buildings.layer"):
    lr = next((r for r in abu.resources if r.identifier.endswith(lname)), None)
    if not lr:
        continue
    lp = pkg.lesen(lr.data())
    ins_list = lp.instanzen()
    print(f"\n=== {lname}: {len(ins_list)} instances ===")
    # Print unique template types & component names across all instances!
    tmpls = set()
    comp_keys = set()
    tod_ex = []
    for ins in ins_list:
        ih = lp.inhalt(ins.block)
        tmpls.add(ih.get("template"))
        ov = ih.get("overrides", {})
        if isinstance(ov, dict):
            for ck, cv in ov.items():
                comp_keys.add(ck)
                if any(k in ck.lower() for k in ("tod", "time", "night", "visib", "light", "illum", "state", "enable", "anim")):
                    if len(tod_ex) < 4:
                        tod_ex.append((ins.name, ck, str(cv)[:220]))
    print("  templates:", sorted(str(x) for x in tmpls)[:12])
    print("  override components:", sorted(str(x) for x in comp_keys)[:25])
    for ex in tod_ex:
        print("  TOD/Light component example:", ex)
    if lname == "abu_dhabi-timeofday.layer":
        for ins in ins_list[:4]:
            print("  TIMEOFDAY full:", str(lp.inhalt(ins.block))[:500])
