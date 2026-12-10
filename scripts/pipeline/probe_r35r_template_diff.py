"""EXHAUSTIVE diff of ALL templates, layers, non-mesh resources, and World/AssetGroup settings
between Official F1 25 tracks (Singapore, Zandvoort, Monza) and Shantou (`r35q`)!
Goal: find EVERY single missing or broken component that could cause black driver portraits!"""
from __future__ import annotations
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")

def collect_templates(erp_paths):
    tpls = Counter()
    by_tpl = {}
    for p in erp_paths:
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if r.identifier.endswith(".layer"):
                ln = r.identifier.split("/")[-1]
                pk = pkg.lesen(r.data())
                for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
                    b = ref.ziel
                    tpl = str(pk.wert(pk.feld(b, "template").wert))
                    nm = str(pk.wert(pk.feld(b, "name").wert))
                    tpls[tpl] += 1
                    by_tpl.setdefault(tpl, []).append((ln, nm))
        ar.close()
    return tpls, by_tpl

sg_t, sg_m = collect_templates([
    GAME / r"environment_package\tracks\singapore\wep\singapore_common.erp",
    GAME / r"environment_package\tracks\singapore\wep\singapore_f1.erp",
])
zv_t, zv_m = collect_templates([
    GAME / r"environment_package\tracks\zandvoort\wep\zandvoort_common.erp",
    GAME / r"environment_package\tracks\zandvoort\wep\zandvoort_f1.erp",
])
mz_t, mz_m = collect_templates([
    GAME / r"environment_package\tracks\monza\wep\monza_common.erp",
    GAME / r"environment_package\tracks\monza\wep\monza_f1.erp",
])
st_t, st_m = collect_templates([ST])

all_off = set(sg_t) & set(zv_t) & set(mz_t)
missing_in_st = sorted(all_off - set(st_t))
print(f"=== TEMPLATES IN ALL 3 OFFICIAL TRACKS (SG & ZV & MZ) BUT MISSING IN SHANTOU ({len(missing_in_st)}) ===")
for t in missing_in_st:
    print(f"  MISSING: {t:35s} (SG={sg_t[t]}, ZV={zv_t[t]}, MZ={mz_t[t]}) ex={sg_m[t][:2]}")

# Also check templates present in SG/ZV/MZ with LOWER count in ST (for lighting/camera/cutscene/probe/podium/zone templates)
print("\n=== LIGHTING / CAMERA / CUTSCENE / PROBE / ZONE TEMPLATE COUNTS ===")
for t in sorted(all_off | set(st_t)):
    if any(k in t.lower() for k in ("light", "probe", "sun", "sky", "rtt", "cutscene", "cam", "zone", "podium", "override", "reflect", "fog", "post", "tod", "time", "weather", "driver", "char", "tunnel")):
        print(f"  {t:38s}: SG={sg_t[t]:4d}  ZV={zv_t[t]:4d}  MZ={mz_t[t]:4d}  ST={st_t[t]:4d}")
