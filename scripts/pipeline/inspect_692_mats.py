import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

lm_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_hb_landmass_east_city_west_r02.idf"
mod2 = gfx.GfxModell.aus_bytes(by_id[lm_base + "?model"].data())
print("Model attrs:", [a for a in dir(mod2) if not a.startswith("_")])
for k, v in getattr(mod2, "materialien", {}).items() if isinstance(getattr(mod2, "materialien", None), dict) else enumerate(getattr(mod2, "material_kennungen", [])):
    print("  mat ref:", k, v)
# Also inspect model raw eaid strings for materials
raw_m = by_id[lm_base + "?model"].data()
import re
for s in re.findall(rb"eaid://[^\x00]+", raw_m):
    sd = s.decode("ascii", errors="replace")
    if ".material" in sd:
        print("  model mat URI:", sd)
        if sd in by_id:
            mat = gfx.Material.aus_bytes(by_id[sd].data())
            print("    shader:", mat.shader, "tex:", dict(mat.texturen()))

# Also check existing trees near world (780..870, 700..790)
trees = []
for res in ar.resources:
    if res.identifier.endswith(".layer"):
        lp = pkg.lesen(res.data())
        for ins in lp.instanzen():
            if ins.modell and ins.position is not None:
                px, py, pz = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
                if 760.0 <= px <= 880.0 and 680.0 <= pz <= 800.0:
                    trees.append((Path(res.identifier).name, Path(ins.modell).name, round(px, 1), round(py, 1), round(pz, 1)))
print(f"\nExisting instances in world X[760..880] Z[680..800]: {len(trees)}")
for t in trees[:25]:
    print(" ", t)
