"""Read-only comparison of midnight road lighting channels:
  1) `shantou_n_dev-lights.layer` (150 lights: count, type, intensity, radius, position along Start Straight & #030)
  2) `baked_maps_radiance` Layer 0 (terrain/road baked night radiance around Start Straight & #030)
  3) Official Singapore (`singapore_common.erp`, read-only if installed) lights.layer & baked_maps_radiance Layer 0!
"""
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as g, licht, pkg

R34C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34c-smallpark-night-art-20261209/shantou_n_dev.erp"
SGP_CANDS = [
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\singapore_common.erp"),
    Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\singapore_common.erp"),
    Path(r"E:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\singapore_common.erp"),
]


def summarize_lights(erp_path: Path, label: str):
    ar = erp.open_erp(str(erp_path))
    lr = next((r for r in ar.resources if r.identifier.endswith("-lights.layer")), None)
    print(f"\n================ {label}: {erp_path.name} ================")
    if lr is not None:
        p = pkg.lesen(lr.data())
        ins = p.instanzen()
        print(f"  lights.layer: {len(ins)} instances")
        # Inspect fields of first 3 instances
        types = {}
        intensities = []
        radii = []
        for idx_i, ob in enumerate(ins):
            # Walk fields of block
            b = ob.block
            d = {}
            for f in b.felder:
                nm = p.wert(f.name)
                try:
                    val = p.wert(f.wert)
                except Exception:
                    val = None
                d[str(nm)] = val
            # Also inspect nested blocks referenced by fields
            if idx_i < 2:
                print(f"    sample[{idx_i}] name={ob.name} pos={getattr(ob, 'position', None)} keys={list(d.keys())[:12]}")
            # Collect scalar floats across nested light block
            for k, v in d.items():
                if isinstance(v, (int, float)):
                    if "intens" in k.lower() or "bright" in k.lower() or "power" in k.lower():
                        intensities.append(float(v))
                    if "rad" in k.lower() or "range" in k.lower() or "dist" in k.lower():
                        radii.append(float(v))
            tp = str(d.get("type", d.get("Type", ob.name.split("_")[0] if ob.name else "?")))
            types[tp] = types.get(tp, 0) + 1
        print(f"  light name prefixes: {list(types.items())[:10]}")
        # Also inspect all blocks inside lights.layer for Light component fields!
        field_stats = {}
        for bl in p.bloecke:
            for f in bl.felder:
                nm = str(p.wert(f.name))
                if any(w in nm.lower() for w in ("intens", "rad", "range", "angle", "cone", "colour", "color", "atten", "falloff", "shadow", "cast", "exposure", "scale")):
                    try:
                        v = p.wert(f.wert)
                        if isinstance(v, (int, float)):
                            field_stats.setdefault(nm, []).append(float(v))
                        elif isinstance(v, (list, tuple)) and v and isinstance(v[0], (int, float)):
                            field_stats.setdefault(nm, []).append(tuple(round(float(x), 3) for x in v[:4]))
                    except Exception:
                        pass
        for fn, vals in sorted(field_stats.items()):
            if vals and isinstance(vals[0], float):
                arr = np.array(vals)
                print(f"    field {fn:28s}: n={len(arr):4d} min={arr.min():.3f} p50={np.median(arr):.3f} p90={np.percentile(arr,90):.3f} max={arr.max():.3f}")
            else:
                print(f"    field {fn:28s}: n={len(vals):4d} sample={vals[:3]}")

    # Inspect baked_maps_radiance Layer 0 stats (mip 2 = 1024x1024 for fast read!)
    bm = next((r for r in ar.resources if "baked_maps_radiance" in r.identifier.lower()), None)
    if bm is not None:
        t = g.Textur.aus_ressource(bm)
        im0 = np.asarray(licht.schicht_bild(t, 0, mip=2), dtype=np.float32)  # 1024x1024 RGB
        nz = im0.max(2) > 2
        print(f"  baked_maps_radiance Layer 0 (Terrain, mip2 1024x1024): nonzero={100*nz.mean():.1f}% | nz p50={np.percentile(im0[nz], 50):.1f} p90={np.percentile(im0[nz], 90):.1f} p99={np.percentile(im0[nz], 99):.1f} max={im0.max():.1f}")
        # Also print por_track_a.material tint if present
        pt = next((r for r in ar.resources if r.identifier.endswith("_track_a.material") or r.identifier.endswith("track_a.material")), None)
        if pt:
            mo = g.Material.aus_bytes(pt.data())
            tints = {pr.name: pr.wert for pr in mo.parameter if any(w in pr.name.lower() for w in ("tint", "rough", "dark", "detail", "modulate"))}
            print(f"  {pt.identifier.rsplit('/',1)[-1]}: {tints}")


summarize_lights(R34C_ERP, "Shantou r34c")
for p_s in SGP_CANDS:
    if p_s.exists():
        summarize_lights(p_s, "Official Singapore")
        break
