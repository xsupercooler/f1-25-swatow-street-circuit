import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik_terrain as gter, licht, pkg, streckenlogik as SL

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)

st = SL.lade(ar, "shantou_n_dev")
sp = st.splines["maintrack"]
pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
seg_len = np.linalg.norm(np.diff(pts, axis=0), axis=1)
cum_s = np.concatenate([[0.0], np.cumsum(seg_len)])
t_xz = pts[:, [0, 2]]

DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
lp_d = pkg.lesen(ar.find(DRESSING).data())

poles = []
for ins in lp_d.instanzen():
    if ins.modell and ins.position is not None:
        ml = ins.modell.lower()
        if any(k in ml for k in ("floodlight", "light_rig", "sin_light", "usr_rc19_flood", "usr_rc23_flood", "lamp_pole")):
            px, py, pz = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
            if abs(px) > 1.0 or abs(pz) > 1.0:
                d2 = np.sum((t_xz - np.array([px, pz])) ** 2, axis=1)
                mi = int(np.argmin(d2))
                poles.append((float(cum_s[mi]), float(np.sqrt(d2[mi])), px, py, pz, Path(ins.modell).name))

print(f"Total dressing light poles: {len(poles)}")
p_start = sorted([p for p in poles if 0.0 <= p[0] <= 440.0 and p[1] <= 30.0])
p_yuemei = sorted([p for p in poles if 1520.0 <= p[0] <= 1900.0 and p[1] <= 30.0])
print(f"\nStart Straight [0..440m] poles ({len(p_start)}):")
for p in p_start:
    print(f"  s={p[0]:6.1f}m d={p[1]:4.1f}m pos=({p[2]:6.1f},{p[3]:4.1f},{p[4]:6.1f}) {p[5]}")
print(f"\nYuemei Rd [1520..1900m] poles ({len(p_yuemei)}):")
for p in p_yuemei:
    print(f"  s={p[0]:6.1f}m d={p[1]:4.1f}m pos=({p[2]:6.1f},{p[3]:4.1f},{p[4]:6.1f}) {p[5]}")

# Also check Lights$Spot_Circuit_* in shantou_n_dev-lights.layer
LIGHTS = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
lp_l = pkg.lesen(ar.find(LIGHTS).data())
spots_start, spots_yuemei = [], []
for ins in lp_l.instanzen():
    if ins.position is not None:
        px, py, pz = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
        d2 = np.sum((t_xz - np.array([px, pz])) ** 2, axis=1)
        mi = int(np.argmin(d2))
        s_v, d_v = float(cum_s[mi]), float(np.sqrt(d2[mi]))
        if d_v <= 30.0:
            if 0.0 <= s_v <= 440.0:
                spots_start.append((s_v, d_v, px, py, pz, ins.name))
            elif 1520.0 <= s_v <= 1900.0:
                spots_yuemei.append((s_v, d_v, px, py, pz, ins.name))
print(f"\nLights layer SpotLights in Start Straight ({len(spots_start)}), Yuemei Rd ({len(spots_yuemei)})")
for s_it in sorted(spots_start)[:10]:
    print(f"  START spot: s={s_it[0]:6.1f}m d={s_it[1]:4.1f}m ({s_it[2]:.1f},{s_it[3]:.1f},{s_it[4]:.1f}) {s_it[5]}")
for s_it in sorted(spots_yuemei)[:10]:
    print(f"  YUEMEI spot: s={s_it[0]:6.1f}m d={s_it[1]:4.1f}m ({s_it[2]:.1f},{s_it[3]:.1f},{s_it[4]:.1f}) {s_it[5]}")

# Check #090 (s=3947m) trees & buildings across all layers
p090 = pts[int(np.argmin(np.abs(cum_s - 3947.0)))]
trees_090, bldgs_090 = [], []
for res in ar.resources:
    if not res.identifier.endswith(".layer"):
        continue
    lp = pkg.lesen(res.data())
    for ins in lp.instanzen():
        if not ins.modell or ins.position is None:
            continue
        px, py, pz = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
        d = float(np.hypot(px - p090[0], pz - p090[2]))
        if d < 100.0:
            ml = ins.modell.lower()
            if any(k in ml for k in ("tree", "oak", "palm", "banyan", "foliage", "ficus", "bush")):
                trees_090.append((round(d, 1), Path(ins.modell).name, round(px, 1), round(py, 1), round(pz, 1)))
            elif any(k in ml for k in ("090", "bldg", "rc15", "rc03_b", "ag_")):
                bldgs_090.append((round(d, 1), Path(ins.modell).name, ins.uniqueid, round(px, 1), round(py, 1), round(pz, 1)))

print(f"\n#090 (s=3947m, pos=({p090[0]:.1f},{p090[2]:.1f})) within 100m: trees={len(trees_090)}, bldgs={len(bldgs_090)}")
tree_types = {}
for item in trees_090:
    tree_types[item[1]] = tree_types.get(item[1], 0) + 1
print("  Tree species:", tree_types)
for b in sorted(bldgs_090)[:10]:
    print("  Bldg:", b)

# Check lightmap_locations_radiance entries for #090 nearby buildings
lml = licht.Lichtkarte.aus_bytes(ar.find(licht.LML_RADIANCE_KENNUNG).data())
lml_map = {}
for e in getattr(lml, "eintraege", []):
    lml_map[e.uid.hex()] = (e.schicht, round(e.groesse, 3), round(e.u, 3), round(e.v, 3))
for b in sorted(bldgs_090)[:10]:
    uid = b[2]
    print(f"  LML {b[1]} ({uid}): {lml_map.get(uid)}")
