import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg, streckenlogik as SL

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

# 1) Inspect #223 lod=0 and lod=1 geometry directly
for suffix in ("?lod=0&mesh", "?lod=1&mesh"):
    key = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b223_572662019.idf" + suffix
    if key not in by_id:
        continue
    m = gfx.GfxMesh.aus_bytes(by_id[key].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    pos = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)
    print(f"\n#223 {suffix}: vbs={[b.anzahl for b in vbs]}, draws={len(m.zeichnungen)}")
    total_tris = 0
    total_area = 0.0
    total_deg = 0
    max_area = 0.0
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos[ids]
        areas = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
        total_tris += len(ids)
        total_area += float(areas.sum())
        total_deg += int((areas < 1e-6).sum())
        if len(areas):
            max_area = max(max_area, float(areas.max()))
        if di < 5:
            print(f"  draw {di:2d}: tris={len(ids):5d} area={areas.sum():.4f} deg={(areas<1e-6).sum()} max_a={areas.max() if len(areas) else 0:.4f} bv={tn.basis_vertex} mat={m.materialnamen[tn.material]}")
    print(f"  TOTAL: tris={total_tris}, area={total_area:.4f}, deg(<1e-6)={total_deg}, max_a={max_area:.4f}")

# 2) Inspect baked_maps_radiance resource & header in r34f
for r in ar.resources:
    if "baked_maps_radiance" in r.identifier.lower():
        raw = r.data()
        print("\nRADIANCE:", r.identifier, "type:", r.resource_type, "len:", len(raw))
        if r.resource_type == "GfxSurfaceRes":
            tx = gfx.Textur.aus_ressource(r)
            print("  Textur:", {k: getattr(tx, k) for k in dir(tx) if not k.startswith("_") and not callable(getattr(tx, k)) and not isinstance(getattr(tx, k), (bytes, bytearray))})

# 3) Inspect maintrack spline & poles along Start Straight (0..420m) and Yuemei Rd (1540..1880m) + #090 (3947m)
st = SL.lade(ar, "shantou_n_dev")
sp = st.splines["maintrack"]
pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
seg_len = np.linalg.norm(np.diff(pts, axis=0), axis=1)
cum_s = np.concatenate([[0.0], np.cumsum(seg_len)])
print(f"\nmaintrack points={len(pts)}, total_len={cum_s[-1]:.2f}m")
for target_s, label in [(0, "Start 0m"), (179, "Start 179m"), (420, "Start 420m"), (1540, "Yuemei 1540m"), (1704, "Yuemei #030 1704m"), (1880, "Yuemei 1880m"), (3947, "#090 3947m")]:
    idx = int(np.argmin(np.abs(cum_s - target_s)))
    print(f"  {label}: s={cum_s[idx]:.1f}m pos=({pts[idx,0]:.1f}, {pts[idx,1]:.1f}, {pts[idx,2]:.1f})")

# 4) Inspect Lights$Spot_Circuit_* and WOInstances for light poles & trees near #090
p090 = pts[int(np.argmin(np.abs(cum_s - 3947.0)))]
lights_r = by_id.get("eaid://environment_package/tracks/shantou_n_dev/layer/shantou_n_dev-lights.layer")
if lights_r:
    root = pkg.paket_laden(lights_r.data())
    spots = []
    def walk_pkg(obj):
        if hasattr(obj, "typ") and "Spot" in str(obj.typ):
            pass
        if isinstance(obj, dict):
            for v in obj.values():
                walk_pkg(v)
        elif isinstance(obj, (list, tuple)):
            for it in obj:
                walk_pkg(it)
    print("\nshantou_n_dev-lights.layer type:", type(root), [a for a in dir(root) if not a.startswith("_")][:20])
