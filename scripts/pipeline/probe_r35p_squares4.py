"""Find the 150m brake board in Haibin (from Night Fig 3!) and list EVERY mesh/TerrainRes/layer instance within 25m of it,
PLUS dump lightmap_locations_radiance Layer 3 & Diamond Bridge & Chaoshan Podium!"""
import sys, re
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
ar = erp.ErpFile.open(ST)

print("=== 1) CHECK ALL TerrainRes MATERIALS GLOBAL & NEAR PIT ENTRY X=[-350..-280], Z=[530..565] ===")
tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
print(f"  Total TerrainRes materials: {len(tr.materialien)}")
for mi_i, m_uri in enumerate(tr.materialien):
    vb0 = tr.material_puffer[mi_i][0]
    puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
    pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
    tot = 0; pit_n = 0; hai_n = 0
    for z in tr.zeichnungen:
        if z.material == mi_i:
            t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
            tot += len(t)
            c = pv[t].mean(axis=1)
            pit_n += int(((c[:,0]>=-360)&(c[:,0]<=-270)&(c[:,2]>=525)&(c[:,2]<=565)).sum())
            hai_n += int(((c[:,0]>=450)&(c[:,0]<=660)&(c[:,2]>=650)&(c[:,2]<=725)).sum())
    print(f"  [{mi_i:2d}] {m_uri.rsplit('/',1)[-1]:44s} tot={tot:6d} pitent={pit_n:5d} haibinE={hai_n:5d}")

print("\n=== 2) CHECK ALL IDF MESHES WHOSE NAME OR MATERIAL HAS kerb/drain/marker/pad/board/plate/box/grid/green ===")
# Also check ALL non-terrain IDF instances in dressing.layer & ALL other layers in Haibin East X=[450..660], Z=[650..725] (where 150 board is!)
r_dr = next(x for x in ar.resources if x.identifier.endswith("shantou_n_dev-dressing.layer"))
p_dr = pkg.lesen(r_dr.data())
ins_dr = p_dr.feld(p_dr.wurzel.ziel, "instances").wert.ziel.werte
print("  dressing.layer instances in Haibin East X=[500..650], Z=[650..725]:")
dr_e = []
for ref in ins_dr:
    b = ref.ziel; nm = p_dr.wert(p_dr.feld(b,"name").wert)
    ov = p_dr.feld(b, "overrides").wert.ziel
    pos = None; idf = None
    for f in ov.felder:
        k = p_dr.wert(f.name)
        if k == "WorldObject" and f.wert.typ == 0x80:
            tf = p_dr.feld(f.wert.ziel, "transform")
            if tf: m = p_dr.wert(tf.wert); pos = (float(m[12]), float(m[13]), float(m[14]))
        elif k == "RenderModel" and f.wert.typ == 0x80:
            for ff in f.wert.ziel.felder:
                v = p_dr.wert(ff.wert)
                if isinstance(v, str) and ".idf" in v: idf = v.rsplit("/",1)[-1]
    if pos and 500 <= pos[0] <= 650 and 650 <= pos[2] <= 725:
        dr_e.append((nm, idf, [round(v,1) for v in pos]))
for item in dr_e:
    print("   ", item)

# Also check ALL GfxMeshRes in ERP that have vertices inside Haibin East X=[520..620], Z=[670..715], Y=[-0.1..0.3]!
print("\n  World-space IDF meshes with verts in Haibin East X=[520..620], Z=[670..715], Y=[-0.1..0.3]:")
for r in ar.resources:
    if r.identifier.endswith(".idf?lod=0&mesh") and "shantou_n_dev/objects/idf/" in r.identifier:
        base = r.identifier[:-len(".idf?lod=0&mesh")]
        rv = ar.find(f"{base}.idf?lod=all&vb=0")
        if rv is None: continue
        pf = gfx.GfxPuffer.aus_ressource(rv)
        if pf.stride < 12: continue
        pts = np.frombuffer(pf.daten, "<f4").reshape(-1, pf.stride//4)[:, :3]
        m = (pts[:,0]>=520)&(pts[:,0]<=620)&(pts[:,2]>=670)&(pts[:,2]<=715)&(pts[:,1]>=-0.1)&(pts[:,1]<=0.3)
        if np.any(m):
            sub = pts[m]
            print(f"    {base.rsplit('/',1)[-1]:48s} cnt={int(m.sum()):5d} Y=[{sub[:,1].min():.3f},{sub[:,1].max():.3f}]")

# Also check ALL GfxMeshRes in ERP with verts in Pit Entry X=[-350..-285], Z=[530..560], Y=[-0.1..0.3]!
print("\n  World-space IDF meshes with verts in Pit Entry X=[-350..-285], Z=[530..560], Y=[-0.1..0.3]:")
for r in ar.resources:
    if r.identifier.endswith(".idf?lod=0&mesh") and "shantou_n_dev/objects/idf/" in r.identifier:
        base = r.identifier[:-len(".idf?lod=0&mesh")]
        rv = ar.find(f"{base}.idf?lod=all&vb=0")
        if rv is None: continue
        pf = gfx.GfxPuffer.aus_ressource(rv)
        if pf.stride < 12: continue
        pts = np.frombuffer(pf.daten, "<f4").reshape(-1, pf.stride//4)[:, :3]
        m = (pts[:,0]>=-350)&(pts[:,0]<=-285)&(pts[:,2]>=530)&(pts[:,2]<=560)&(pts[:,1]>=-0.1)&(pts[:,1]<=0.3)
        if np.any(m):
            sub = pts[m]
            print(f"    {base.rsplit('/',1)[-1]:48s} cnt={int(m.sum()):5d} Y=[{sub[:,1].min():.3f},{sub[:,1].max():.3f}]")

print("\n=== 3) CHECK ALL .layer FILES FOR ANY INSTANCE IN HAIBIN EAST X=[520..620], Z=[670..715] ===")
for r in ar.resources:
    if r.identifier.endswith(".layer") and not any(k in r.identifier for k in ["crowd", "tree", "camera", "audio"]):
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        if ins is None: continue
        hits = []
        for ref in ins.wert.ziel.werte:
            b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
            ov = p.feld(b, "overrides").wert.ziel
            for f in ov.felder:
                if p.wert(f.name) == "WorldObject" and f.wert.typ == 0x80:
                    tf = p.feld(f.wert.ziel, "transform")
                    if tf:
                        m = p.wert(tf.wert)
                        x, y, z = float(m[12]), float(m[13]), float(m[14])
                        if 520 <= x <= 620 and 665 <= z <= 720 and -2 <= y <= 15:
                            hits.append((nm, tp, round(x,1), round(y,2), round(z,1)))
        if hits:
            print(f"  LAYER {r.identifier.rsplit('/',1)[-1]:40s} hits={len(hits)}: {hits[:8]}")

print("\n=== 4) CHECK lightmap_locations_radiance WITH PROPER UID FIELD ===")
# Print fields of first instance in dressing.layer to see exact uid field name!
b0 = ins_dr[0].ziel
print("  dressing instance fields:", [p_dr.wert(f.name) for f in b0.felder])
uid_to_nm = {}
for ref in ins_dr:
    b = ref.ziel
    nm = p_dr.wert(p_dr.feld(b, "name").wert)
    for f in b.felder:
        fn = p_dr.wert(f.name)
        if fn in ("guid", "id", "uid", "uuid", "instance_id"):
            v = p_dr.wert(f.wert)
            if isinstance(v, bytes) and len(v) == 16:
                uid_to_nm[v] = nm
r_rad = ar.find("eaid://ego_package/lightmap_locations_radiance")
lml = licht.Lichtkarte.aus_bytes(r_rad.data())
print(f"  Radiance LML entries: {len(lml.eintraege)}, uid_map size: {len(uid_to_nm)}")
by_l = {}
for e in lml.eintraege:
    by_l[e.schicht] = by_l.get(e.schicht, 0) + 1
    nm = uid_to_nm.get(e.uid, "")
    if any(k in nm.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
        print(f"  TARGET: {nm:58s} schicht={e.schicht} g={e.groesse:.4f} u={e.u:.4f} v={e.v:.4f}")
print("  By layer:", sorted(by_l.items()))
l3 = [(uid_to_nm.get(e.uid, e.uid.hex()[:12]), e) for e in lml.eintraege if e.schicht == 3]
print(f"  Layer 3 entries ({len(l3)}):")
for nm, e in sorted(l3, key=lambda x: (round(x[1].v,3), round(x[1].u,3))):
    print(f"    {nm:58s} g={e.groesse:.4f} u=[{e.u:.4f},{e.u+e.groesse:.4f}] v=[{e.v:.4f},{e.v+e.groesse:.4f}]")

ar.close()
