"""Verify vb=3 float16 UVs of usr_rc03_s06_road_markings + inspect lightmap_locations_radiance Layer 3 & Diamond Bridge & Chaoshan Podium."""
import sys, struct
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
ar = erp.ErpFile.open(ST)

print("=== 1) road_markings REAL UVs (vb=3 float16) ===")
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s06_road_markings"
m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
uv = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=3")).daten, "<f2").reshape(-1, 4)[:, :2].astype(np.float32)
ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0"))
ib = np.frombuffer(ibp.daten, "<u4" if ibp.stride == 4 else "<u2")

# Global U histogram
all_u = []
all_dx = []
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]
    tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    all_u.append(uv[tris].mean(axis=1)[:, 0])
all_u = np.concatenate(all_u)
print("  Global vb=3 U histogram:")
for bi in range(10):
    cnt = int(((all_u >= bi/10) & (all_u < (bi+1)/10)).sum())
    if cnt:
        print(f"    U [{bi/10:.1f}-{(bi+1)/10:.1f}): {cnt:6d} tris")

for label, box in [("HAIBIN", (340, 410, 630, 668)), ("PIT_ENTRY", (-365, -280, 530, 565))]:
    print(f"\n  --- {label} tris by U-strip ---")
    buckets = {}
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        pts = p0[tris]; c = pts.mean(axis=1); um = uv[tris].mean(axis=1)
        m = (c[:,0]>=box[0])&(c[:,0]<=box[1])&(c[:,2]>=box[2])&(c[:,2]<=box[3])
        for ti in np.where(m)[0]:
            u0 = float(um[ti, 0]); v0 = float(um[ti, 1])
            b = int(np.floor(u0 * 10))
            p = pts[ti]
            dx = float(p[:,0].max() - p[:,0].min()); dz = float(p[:,2].max() - p[:,2].min())
            buckets.setdefault(b, []).append((c[ti].round(2).tolist(), round(u0,3), round(v0,3), round(dx,2), round(dz,2)))
    for b, items in sorted(buckets.items()):
        print(f"    U [{b/10:.1f}-{(b+1)/10:.1f}]: tris={len(items):4d} sample={items[:3]}")

print("\n=== 2) CHECK lightmap_locations_radiance (Layer 3 + Diamond Bridge + Chaoshan Podium) ===")
# Build uid -> instance name map from dressing.layer
r_dr = next(x for x in ar.resources if x.identifier.endswith("shantou_n_dev-dressing.layer"))
p_dr = pkg.lesen(r_dr.data())
uid_to_nm = {}
for ref in p_dr.feld(p_dr.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel
    nm = p_dr.wert(p_dr.feld(b, "name").wert)
    uid = p_dr.wert(p_dr.feld(b, "uid").wert)
    if isinstance(uid, bytes):
        uid_to_nm[uid] = nm

r_rad = ar.find("eaid://ego_package/lightmap_locations_radiance")
lml = licht.Lichtkarte.aus_bytes(r_rad.data())
print(f"  Radiance LML entries: {len(lml.eintraege)}")
by_layer = {}
for e in lml.eintraege:
    by_layer[e.schicht] = by_layer.get(e.schicht, 0) + 1
    nm = uid_to_nm.get(e.uid, e.uid.hex()[:12])
    if any(k in nm.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
        print(f"  TARGET: {nm:58s} schicht={e.schicht} g={e.groesse:.4f} u={e.u:.4f} v={e.v:.4f}")
print("  Entries by layer:", sorted(by_layer.items()))
l3 = [(uid_to_nm.get(e.uid, e.uid.hex()[:12]), e) for e in lml.eintraege if e.schicht == 3]
print(f"  Layer 3 entries ({len(l3)}):")
for nm, e in sorted(l3, key=lambda x: (round(x[1].v,3), round(x[1].u,3))):
    print(f"    {nm:58s} g={e.groesse:.4f} u=[{e.u:.4f},{e.u+e.groesse:.4f}] v=[{e.v:.4f},{e.v+e.groesse:.4f}]")

ar.close()
