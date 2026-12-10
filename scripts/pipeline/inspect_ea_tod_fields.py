import sys
from pathlib import Path
from collections import Counter

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25")

# 1) Find where object_opaque.nefx2.sm51.erp lives!
sh_hits = list(GAME_DIR.rglob("*object_opaque*.erp"))
print("Found object_opaque shader ERPs:", sh_hits[:5])
if sh_hits:
    sh_dir = sh_hits[0].parent
    print(f"Shader dir ({sh_dir}):")
    all_sh = sorted(sh_dir.glob("*.erp"))
    print(f"  Total shader ERPs in {sh_dir.name}: {len(all_sh)}")
    for p in all_sh:
        if any(k in p.name.lower() for k in ("illum", "light", "bulb", "emiss", "night", "window", "sign", "screen", "neon", "glow", "led", "tod", "opaque")):
            print("   ", p.name)

# 2) Inspect ALL unique component & field keys inside RenderModel/Visibility across Abu Dhabi, Bahrain, Las Vegas, Singapore!
TRACKS_ROOT = GAME_DIR / "2025_asset_groups/environment_package/tracks"
for trk in ("abu_dhabi", "bahrain", "singapore"):
    cerp = TRACKS_ROOT / trk / "wep" / f"{trk}_common.erp"
    if not cerp.exists():
        continue
    ar = erp.open_erp(cerp)
    vis_fields = Counter()
    ren_fields = Counter()
    tod_vals = []
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            ih = lp.inhalt(ins.block)
            ov = ih.get("overrides", {})
            if not isinstance(ov, dict):
                continue
            for ck, cv in ov.items():
                if ck == "Visibility" and isinstance(cv, dict):
                    for fk, fv in cv.items():
                        vis_fields[(fk, str(fv))] += 1
                elif ck == "Render" and isinstance(cv, dict):
                    for fk, fv in cv.items():
                        ren_fields[(fk, str(fv)[:30])] += 1
                elif any(k in ck.lower() for k in ("night", "tod", "day", "illum", "switch", "cond")):
                    if len(tod_vals) < 6:
                        tod_vals.append((Path(r.identifier).name, ins.name, ck, str(cv)[:150]))
    print(f"\n=== {trk.upper()} Visibility & Render override fields ===")
    print("  Visibility:", vis_fields.most_common(15))
    print("  Render:", ren_fields.most_common(20))
    if tod_vals:
        print("  Other TOD comps:", tod_vals)
