"""Check Official Singapore Safety Car offset from pitlane spline, AND check Shantou pit_complex & pitlane spline near X=-110..-50!"""
import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg, bxml, grafik as gfx

ERP = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p-final-polish-on-r35n3-20261209\shantou_n_dev.erp"
SG  = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"

def read_splines_debug(ar):
    r_sp = next((r for r in ar.resources if r.identifier.endswith(".trackspacespline")), None)
    if r_sp is None:
        return {}
    doc = bxml.read_resource(r_sp)
    out = {}
    for el in doc.root.children:
        if isinstance(el, bxml.Element):
            # Print structure of first child
            if not out:
                pass
            if el.name == "Spline":
                nm = el.attrib.get("name", "")
                pts = [[float(v) for v in c.attrib["position"].split(",")] for c in el.children if isinstance(c, bxml.Element) and c.name == "Knot"]
                out[nm] = np.array(pts)
            else:
                for sub in el.children:
                    if isinstance(sub, bxml.Element) and sub.name == "Spline":
                        nm = sub.attrib.get("name", "")
                        pts = [[float(v) for v in c.attrib["position"].split(",")] for c in sub.children if isinstance(c, bxml.Element) and c.name == "Knot"]
                        out[nm] = np.array(pts)
    return out

for tag, path in [("SHANTOU", ERP), ("SINGAPORE", SG)]:
    ar = erp.ErpFile.open(path)
    sps = read_splines_debug(ar)
    print(f"=== {tag} splines: { {k: len(v) for k,v in sps.items()} } ===")
    r_sc = next((r for r in ar.resources if "safety_car.layer" in r.identifier), None)
    p = pkg.lesen(r_sc.data())
    for inst in p.instanzen():
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        pos = M[3, :3]
        print(f"  SC: {inst.name} pos={pos.round(2).tolist()} fwd={M[2,:3].round(3).tolist()}")
        for sn, pa in sps.items():
            if len(pa) == 0: continue
            d = np.hypot(pa[:,0]-pos[0], pa[:,2]-pos[2])
            i = int(np.argmin(d))
            if d[i] < 40:
                print(f"    vs {sn:16s}: dist={d[i]:.2f}m knot={i}/{len(pa)} pt={pa[i].round(2).tolist()}")
    if tag == "SHANTOU":
        # Check pit_complex bounding box & vertices near X=-110..-70!
        base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
        p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
        print(f"  usr_rc03_s01_pit_complex: X=[{p0[:,0].min():.1f},{p0[:,0].max():.1f}] Y=[{p0[:,1].min():.1f},{p0[:,1].max():.1f}] Z=[{p0[:,2].min():.1f},{p0[:,2].max():.1f}]")
        # Also print pitlane spline knots for X in [-125 .. +20]
        for sn in sps:
            if "pit" in sn.lower():
                pa = sps[sn]
                sub = pa[(pa[:,0] >= -125) & (pa[:,0] <= 20)]
                print(f"  spline {sn} in X[-125..20] ({len(sub)} knots):")
                for pt in sub[::max(1, len(sub)//8)]:
                    print(f"    {pt.round(2).tolist()}")
    ar.close()
