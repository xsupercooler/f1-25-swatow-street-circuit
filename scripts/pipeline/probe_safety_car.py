"""Check exact position of Shantou's safety_car$VehiclePlacement_safetycar relative to pitlane, maintrack, barriers, and pit complex,
AND compare against Official Singapore's singapore-safety_car.layer!"""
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

def read_splines_any(ar):
    r_sp = next((r for r in ar.resources if r.identifier.endswith(".trackspacespline")), None)
    if r_sp is None:
        return {}
    doc = bxml.read_resource(r_sp)
    out = {}
    def walk(el):
        if isinstance(el, bxml.Element):
            if el.name.lower() == "spline":
                nm = el.attrib.get("name", "")
                pts = []
                for c in el.children:
                    if isinstance(c, bxml.Element) and "position" in c.attrib:
                        pts.append([float(v) for v in c.attrib["position"].split(",")])
                if pts:
                    out[nm] = np.array(pts)
            for c in el.children:
                walk(c)
    walk(doc.root)
    return out

for tag, path in [("SHANTOU", ERP), ("SINGAPORE", SG)]:
    ar = erp.ErpFile.open(path)
    sps = read_splines_any(ar)
    print(f"\n=== {tag} (splines={list(sps.keys())}) ===")
    for r in ar.resources:
        if "safety_car" in r.identifier.lower() and r.identifier.endswith(".layer"):
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances").wert.ziel.werte
            print(f"  LAYER {r.identifier.rsplit('/',1)[-1]} ({len(ins)} instances):")
            for ref in ins:
                b = ref.ziel
                nm = p.wert(p.feld(b, "name").wert)
                tp = p.wert(p.feld(b, "template").wert)
                ov = p.feld(b, "overrides").wert.ziel
                pos = None; r0=r1=r2=None; ex={}
                for f in ov.felder:
                    k = p.wert(f.name)
                    if k == "WorldObject" and f.wert.typ == 0x80:
                        m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                        pos = np.array([float(m[12]), float(m[13]), float(m[14])])
                        r0 = [round(float(v),3) for v in m[0:3]]
                        r2 = [round(float(v),3) for v in m[8:11]]
                    elif f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                        ex[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
                print(f"    [{tp}] {nm}: pos={pos.round(2).tolist()} X={r0} Z={r2} extra={ex}")
                for sn in ["pitlane", "pit", "maintrack", "pit_lane"]:
                    if sn in sps:
                        pa = sps[sn]
                        d = np.hypot(pa[:,0]-pos[0], pa[:,2]-pos[2])
                        i = int(np.argmin(d))
                        # Signed lateral offset relative to spline tangent
                        i1 = min(i+1, len(pa)-1); i0 = max(i-1, 0)
                        t = pa[i1,[0,2]] - pa[i0,[0,2]]
                        t /= max(float(np.linalg.norm(t)), 1e-6)
                        diff = np.array([pos[0]-pa[i,0], pos[2]-pa[i,2]])
                        lat = float(t[0]*diff[1] - t[1]*diff[0])
                        print(f"      vs {sn:10s}: dist={d[i]:.2f}m lat={lat:+.2f}m (nearest knot {i}/{len(pa)} at {pa[i].round(1).tolist()})")

    if tag == "SHANTOU":
        # Check exact TerrainRes cross-section at X = -87.85 (where Safety Car sits!)
        tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
        ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
        print("\n  SHANTOU TerrainRes cross-section at X in [-93..-82] (Safety Car X=-87.85, Z=579.51):")
        for mi_i, m_uri in enumerate(tr.materialien):
            nm = m_uri.rsplit("/",1)[-1]
            if any(k in nm for k in ["track", "barrier", "concrete", "line", "verge"]):
                vb0 = tr.material_puffer[mi_i][0]
                puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
                pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
                zs = []
                for z in tr.zeichnungen:
                    if z.material == mi_i:
                        t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
                        c = pv[t].mean(axis=1)
                        m = (c[:,0] >= -93) & (c[:,0] <= -82) & (c[:,2] >= 540) & (c[:,2] <= 610)
                        if np.any(m): zs.extend(c[m, 2].tolist())
                if zs:
                    za = np.sort(np.array(zs))
                    bands = [[za[0], za[0]]]
                    for v in za[1:]:
                        if v - bands[-1][1] > 1.8: bands.append([v, v])
                        else: bands[-1][1] = v
                    print(f"    {nm:42s} Z_bands={[(round(a,1), round(b,1)) for a,b in bands]}")
        # Also print PitBox & PitGarage near X=-110..-80
        for vu in ["shantou_n_dev-vehicles.layer", "shantou_n_dev-vehicles_myteam.layer", "shantou_n_dev-vehicles_current_myteam.layer"]:
            rv = next((x for x in ar.resources if x.identifier.endswith(vu)), None)
            if rv:
                pv = pkg.lesen(rv.data())
                for inst in pv.instanzen():
                    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                    if M[3, 0] > -130 and M[3, 2] > 565:
                        print(f"  VEH {inst.name:40s} pos={[round(float(v),2) for v in M[3,:3]]}")
    ar.close()
