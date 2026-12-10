"""Pinpoint the exact UV/quads causing the pale-green road-edge squares + inspect lightmap_locations for Diamond Bridge, Podium, and Layer 3."""
import sys, struct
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

print("=== 1) INSPECT usr_rc03_s06_road_markings QUADS IN HAIBIN (X=[320..420],Z=[630..670]) & PIT ENTRY ===")
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s06_road_markings"
m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
# Decode vb=1, vb=2, vb=3 (check float16 or float32 or int16)
uv1 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=1")).daten, "<f4").reshape(-1, 2)
ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0"))
ib = np.frombuffer(ibp.daten, "<u4" if ibp.stride == 4 else "<u2")

# Inspect triangles in X=[340..400], Z=[630..665] grouped by U-band!
u_buckets = {}
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]
    tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = p0[tris]
    c = pts.mean(axis=1)
    u_m = uv1[tris].mean(axis=1)
    # Check Haibin
    mask = (c[:,0] >= 340) & (c[:,0] <= 400) & (c[:,2] >= 630) & (c[:,2] <= 665)
    for idx_t in np.where(mask)[0]:
        u0 = float(u_m[idx_t, 0]); v0 = float(u_m[idx_t, 1])
        b = round(u0 * 10) / 10.0
        # Compute triangle edge lengths
        p = pts[idx_t]
        el = [float(np.linalg.norm(p[1]-p[0])), float(np.linalg.norm(p[2]-p[1])), float(np.linalg.norm(p[0]-p[2]))]
        u_buckets.setdefault(b, []).append((c[idx_t].round(2).tolist(), round(u0,3), round(v0,3), round(max(el),2)))

print("  Haibin road_markings triangles by U-bucket:")
for b, items in sorted(u_buckets.items()):
    print(f"    U~{b:.1f}: count={len(items):4d} sample={items[:3]}")

# Also check ALL triangles in road_markings across whole map by U-bucket (histogram)
all_u = []
all_v = []
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]
    tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    um = uv1[tris].mean(axis=1)
    all_u.append(um[:, 0]); all_v.append(um[:, 1])
all_u = np.concatenate(all_u); all_v = np.concatenate(all_v)
print("  Global road_markings U histogram (10 bins [0..1]):")
for bi in range(10):
    cnt = int(((all_u >= bi/10) & (all_u < (bi+1)/10)).sum())
    if cnt:
        print(f"    U in [{bi/10:.1f}, {(bi+1)/10:.1f}): {cnt:6d} tris")

# ALSO check usr_rc05_pit_entry_kit and usr_rc22_pit_entry_wall bounding boxes!
print("\n=== 2) CHECK PIT ENTRY KIT & WALL & ANY MESH AT PIT ENTRY ===")
for name in ["usr_rc05_pit_entry_kit", "usr_rc22_pit_entry_wall", "usr_rc03_s01_pit_markings"]:
    rv = ar.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{name}.idf?lod=all&vb=0")
    if rv:
        p = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3)
        print(f"  {name:32s} verts={len(p):5d} X=[{p[:,0].min():.1f},{p[:,0].max():.1f}] Y=[{p[:,1].min():.3f},{p[:,1].max():.3f}] Z=[{p[:,2].min():.1f},{p[:,2].max():.1f}]")

# Check road_markings at pit entry X=[-350..-250], Z=[530..570]
print("  Pit entry road_markings triangles by U-bucket:")
pb = {}
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]
    tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = p0[tris]; c = pts.mean(axis=1); um = uv1[tris].mean(axis=1)
    mask = (c[:,0] >= -350) & (c[:,0] <= -250) & (c[:,2] >= 530) & (c[:,2] <= 570)
    for idx_t in np.where(mask)[0]:
        u0 = float(um[idx_t, 0]); v0 = float(um[idx_t, 1])
        b = round(u0 * 10) / 10.0
        pb.setdefault(b, []).append((c[idx_t].round(2).tolist(), round(u0,3), round(v0,3)))
for b, items in sorted(pb.items()):
    print(f"    U~{b:.1f}: count={len(items):4d} sample={items[:2]}")

# Check road_markings_01_da.tif RGB+Alpha in each 10%-wide vertical strip!
tex_rm = gfx.Textur.aus_ressource(ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_s06_road_markings_01_da.tif.image"))
arr_rm = np.array(gt.textur_bild(tex_rm), dtype=np.float32)
H, W = arr_rm.shape[:2]
print(f"  road_markings_01_da.tif ({W}x{H}) RGB+A by U-strip:")
for bi in range(10):
    sub = arr_rm[:, int(bi*W/10):int((bi+1)*W/10)]
    a = sub[..., 3]; m = a > 100
    rgb = sub[..., :3][m].mean(axis=0).round(0).tolist() if m.any() else None
    print(f"    U [{bi/10:.1f}-{(bi+1)/10:.1f}]: opaque_pct={100*m.mean():.1f}% meanRGB={rgb}")

print("\n=== 3) LIGHTMAP LOCATIONS (Diamond Bridge, Chaoshan Podium, Layer 3) ===")
r_lml = ar.find("eaid://ego_package/lightmap_locations")
lml = licht.LightMapLocations.aus_bytes(r_lml.data())
print(f"  Total LML entries: {len(lml.eintraege)}")
for e in lml.eintraege:
    if any(k in e.name.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
        print(f"  TARGET: {e.name:54s} schicht={e.schicht} u={e.u:.4f} v={e.v:.4f} su={e.su:.4f} sv={e.sv:.4f}")
l3 = [e for e in lml.eintraege if e.schicht == 3]
print(f"  Layer 3 entries ({len(l3)}):")
for e in sorted(l3, key=lambda x: (round(x.v,3), round(x.u,3))):
    print(f"    {e.name:54s} u=[{e.u:.4f},{e.u+e.su:.4f}] v=[{e.v:.4f},{e.v+e.sv:.4f}]")

ar.close()
