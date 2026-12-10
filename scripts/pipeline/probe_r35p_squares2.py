"""Check actual UV buffer of usr_rc03_s06_road_markings + usr_rc05_pit_entry_kit + lightmap_locations."""
import sys, re
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
ar = erp.ErpFile.open(ST)

print("=== 1) road_markings REAL UVs (vb=2, vb=3) ===")
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s06_road_markings"
m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
for bi in [1, 2, 3]:
    raw = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb={bi}")).daten
    f32 = np.frombuffer(raw, "<f4").reshape(-1, 2)
    f16 = np.frombuffer(raw, "<f2").reshape(-1, 4)
    print(f"  vb={bi}: f32 min={np.nanmin(f32,axis=0).round(3)} max={np.nanmax(f32,axis=0).round(3)} | f16 sample={f16[0].tolist()}")

uv = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=2")).daten, "<f4").reshape(-1, 2)
ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0"))
ib = np.frombuffer(ibp.daten, "<u4" if ibp.stride == 4 else "<u2")

# Inspect triangles in Haibin X=[340..400], Z=[630..665] AND Pit Entry X=[-360..-280], Z=[530..560]
for label, box in [("HAIBIN", (340, 400, 630, 665)), ("PIT_ENTRY", (-360, -280, 530, 560))]:
    print(f"\n  --- {label} road_markings tris by U-strip ---")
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
            # bounding box of triangle in XZ
            dx = float(p[:,0].max() - p[:,0].min()); dz = float(p[:,2].max() - p[:,2].min())
            buckets.setdefault(b, []).append((c[ti].round(2).tolist(), round(u0,3), round(v0,3), round(dx,2), round(dz,2)))
    for b, items in sorted(buckets.items()):
        print(f"    U [{b/10:.1f}-{(b+1)/10:.1f}]: tris={len(items):4d} sample={items[:3]}")

# Global U histogram with vb=2
all_u = []
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]
    tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    all_u.append(uv[tris].mean(axis=1)[:, 0])
all_u = np.concatenate(all_u)
print("\n  Global road_markings vb=2 U histogram:")
for bi in range(10):
    cnt = int(((all_u >= bi/10) & (all_u < (bi+1)/10)).sum())
    if cnt:
        print(f"    U [{bi/10:.1f}-{(bi+1)/10:.1f}): {cnt:6d} tris")

print("\n=== 2) CHECK usr_rc05_pit_entry_kit & usr_rc22_pit_entry_wall MATERIALS ===")
for nm in ["usr_rc05_pit_entry_kit", "usr_rc22_pit_entry_wall"]:
    b = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
    emb = ar.find(f"{b}.emb?context=default")
    mats = [s.decode("ascii") for s in re.findall(rb"eaid://[a-zA-Z0-9_/:.?-]+?\.material", emb.data())]
    for mu in mats:
        gm = gfx.Material.aus_bytes(ar.find(mu).data())
        dm = gm.texturen().get("me_diffuseMap","")
        rgb = None
        if dm and ar.find(dm+".image"):
            arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar.find(dm+".image"))), dtype=np.float32)
            rgb = arr.mean(axis=(0,1)).round(0).tolist()
        print(f"  {nm}: {mu.rsplit('/',1)[-1]:34s} tint={gm.konstanten().get('me_diffuseTint')} dRGB={rgb}")

print("\n=== 3) CHECK ego.licht API & LMLs ===")
print("  licht exports:", [a for a in dir(licht) if not a.startswith("_")])
r_lml = ar.find("eaid://ego_package/lightmap_locations")
lml = licht.LichtkartenListe.aus_bytes(r_lml.data()) if hasattr(licht, "LichtkartenListe") else licht.LichtkartenOrte.aus_bytes(r_lml.data()) if hasattr(licht, "LichtkartenOrte") else None
if lml is None:
    # Try first class in licht with aus_bytes
    for a in dir(licht):
        cls = getattr(licht, a)
        if hasattr(cls, "aus_bytes"):
            print(f"  trying {a}.aus_bytes...")
            try:
                lml = cls.aus_bytes(r_lml.data())
                print(f"  SUCCESS with {a}: dir={[x for x in dir(lml) if not x.startswith('_')]}")
                break
            except Exception as ex:
                print(f"    failed {a}: {ex}")
if lml is not None:
    entries = getattr(lml, "eintraege", None) or getattr(lml, "orte", None) or []
    print(f"  entries count: {len(entries)}")
    if entries:
        print("  sample entry:", entries[0])
    for e in entries:
        s = str(e)
        if any(k in s.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
            print("  TARGET:", e)
    l3 = [e for e in entries if getattr(e, "schicht", -1) == 3]
    print(f"  Layer 3 count: {len(l3)}")
    for e in sorted(l3, key=lambda x: (round(getattr(x,'v',0),3), round(getattr(x,'u',0),3))):
        print("   ", e)

ar.close()
