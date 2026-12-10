import re, sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, streckenlogik as SL

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

for r in ar.resources:
    if "usr_hb_landmass_east_city_west_r02" in r.identifier:
        print("RES:", r.identifier, r.resource_type, len(r.data()))
        if r.resource_type in ("GfxEMB", "GfxMaterialBinding", "EMB") or "emb" in r.identifier.lower() or "context=render" in r.identifier:
            for s in re.findall(rb"eaid://[^\x00]+", r.data()):
                sd = s.decode("ascii", errors="replace")
                if ".material" in sd or ".emb" in sd:
                    print("   ref:", sd)
                    if sd in by_id and sd.endswith(".material"):
                        mat = gfx.Material.aus_bytes(by_id[sd].data())
                        print("      tex:", dict(mat.texturen()))
for r in ar.resources:
    if "landmass_east_city_west_r02" in r.identifier and ".material" in r.identifier:
        mat = gfx.Material.aus_bytes(r.data())
        print("MAT:", Path(r.identifier).name, dict(mat.texturen()))

# Also check nearest maintrack points to world (820, 745) so we know exact track side vs courtyard side!
st = SL.lade(ar, "shantou_n_dev")
pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32)
d = np.hypot(pts[:, 0] - 820.0, pts[:, 2] - 745.0)
ord_i = np.argsort(d)[:8]
print("\nNearest maintrack points to (820, 745):")
for i in ord_i:
    print(f"  idx={i:3d} dist={d[i]:5.1f}m pos=({pts[i,0]:.1f}, {pts[i,1]:.1f}, {pts[i,2]:.1f})")
