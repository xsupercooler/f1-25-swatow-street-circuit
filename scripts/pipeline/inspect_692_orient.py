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

for res in ar.resources:
    if res.identifier.endswith(".layer"):
        lp = pkg.lesen(res.data())
        for ins in lp.instanzen():
            if not ins.modell or ins.position is None:
                continue
            ml = ins.modell.lower()
            if any(k in ml for k in ("usr_smallpark_pavilion", "science_museum", "science_rear_crown", "tuodao", "landmass_east_city_west_r02")):
                print(f"INST {Path(res.identifier).name:28s} {Path(ins.modell).name:45s} pos={[round(float(v),2) for v in ins.position]} rot={getattr(ins, 'rotation', None)}")
