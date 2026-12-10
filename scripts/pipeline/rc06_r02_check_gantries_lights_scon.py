"""Inspect:
1. How F1 25 binds working Start Lights (core_lights_start_a_left_01) in official track layers.
2. Material & texture names of Shantou stage6/7/8 + LasVegas/Jeddah/Baku/Miami native gantries, bridges & fences.
3. Exact road width at Start/Finish (s=0) & candidate gantry straights, Boai Footbridge underside Y,
   and S03 Podium geometry + SCON wall top-edge summary.
"""
from __future__ import annotations
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

def inspect_mats(ar, model_id: str):
    r = ar.find(model_id)
    if r is None:
        return
    m = gfx.GfxModell.aus_bytes(r.data())
    # Read LOD0 mesh to get its material/shader/matbind references
    lod0 = ar.find(m.mesh_kennungen[0]) if m.mesh_kennungen else None
    mesh_mats = []
    if lod0:
        nz = gfx.GfxNetz.aus_bytes(lod0.data())
        for p in getattr(nz, "teile", getattr(nz, "parts", [])):
            for attr in ("material", "mat_id", "mat", "bindung", "name"):
                v = getattr(p, attr, None)
                if v:
                    mesh_mats.append(str(v).split("/")[-1])
    # Also check matbind
    mb_r = ar.find(model_id.replace("?model", "?matbind"))
    mb_mats = []
    if mb_r:
        mb = gfx.GfxMaterialBindung.aus_bytes(mb_r.data())
        for attr in ("eintraege", "materialien", "zuordnungen", "bindings"):
            v = getattr(mb, attr, None)
            if v:
                mb_mats = [str(x).split("/")[-1] for x in v][:10]
                break
        if not mb_mats:
            mb_mats = [f"attrs:{[a for a in dir(mb) if not a.startswith('_')]}"]
    print(f"  {model_id.split('/')[-1]:42s} | sz={np.round(np.array(m.aabb_max)-np.array(m.aabb_min),2).tolist()} | mb={mb_mats[:8]}")

print("=== 1. HOW OFFICIAL F1 25 PLACES START LIGHTS & OVERHEAD SPONSOR BRIDGES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname in ["baku", "las_vegas", "jeddah", "miami"]:
    # Check ALL non-vehicle, non-probe ERPs for layers!
    erps = [e for e in (env_root / tname).rglob("*.erp") if "vehicle_package" not in str(e).lower() and "probes" not in str(e).lower()]
    for e in sorted(erps):
        try:
            with erp.open_erp(str(e)) as tar:
                for r in tar.resources:
                    if not r.identifier.endswith(".layer"):
                        continue
                    d = r.data()
                    dl = d.lower()
                    if b"lights_start" in dl or b"startgantry" in dl or b"start_gantry" in dl or b"startlight" in dl:
                        print(f"  [{tname}/{e.name} :: {r.identifier.split('/')[-1]}]")
                        lp = pkg.lesen(d)
                        for ins in lp.instanzen():
                            ex = ins.export()
                            s = str(ex).lower()
                            if any(k in s for k in ("lights_start", "startlight", "startgantry", "start_gantry", "gantry_a")):
                                print(f"    name={ex.get('name')} tpl={ex.get('template')} pos={np.round(ex['position'],2).tolist() if ex.get('position') else None} mod={ex.get('modell')}")
                                if "lights_start" in s or "startlight" in s:
                                    print("      overrides:", ex.get("daten", {}).get("overrides", {}))
        except Exception:
            pass

print("\n=== 2. INSPECT MATERIALS OF KEY NATIVE GANTRIES & FENCES ===")
SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"
with erp.open_erp(str(SHANTOU_ERP)) as sar:
    for mid in [
        "eaid://environment_package/tracks/shantou_n_dev/stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/e1e9f8c4ffd18d198cf7378b53488328/por_dressing_gantry_b.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/64337c752cbafd2fb308ca0968dc9f0a/por_dressing_gantry_c.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/0848db6fb32a71ce5260cd806410efb3/por_barr_fence_a_main.idf?model",
    ]:
        inspect_mats(sar, mid)

    # Check Shantou's lights.layer & dressing.layer for ANY existing start lights or start gantry
    print("\n=== 3. SHANTOU LIGHTS.LAYER & BOAI UNDERSIDE & ROAD WIDTHS ===")
    lr = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer")
    if lr:
        lp = pkg.lesen(lr.data())
        print(f"shantou lights.layer instances: {len(lp.instanzen())}")
        for ins in lp.instanzen()[:15]:
            ex = ins.export()
            print(f"  {ex.get('name')} | tpl={ex.get('template')} | pos={np.round(ex['position'],2).tolist() if ex.get('position') else None} | mod={ex.get('modell')}")

    # Inspect Boai Footbridge underside clearance over road (read LOD0 vertices!)
    boai_m = gfx.GfxModell.aus_bytes(sar.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model").data())
    boai_mesh_r = sar.find(boai_m.mesh_kennungen[0])
    boai_mesh = gfx.GfxNetz.aus_bytes(boai_mesh_r.data())
    # Read vertex positions from buffer
    print("Boai mesh attrs:", [a for a in dir(boai_mesh) if not a.startswith("_")])

    # Inspect TRN~ SCON wall geometry & road widths along maintrack!
    trn_r = next(r for r in sar.resources if r.resource_type == "TRN~")
    td = TRN.open_trn(trn_r.data())
    v, f, attrs = TRN.mesh_mit_attributen(td)
    print(f"TRN~ verts={len(v)}, faces={len(f)}, attrs keys={list(attrs.keys()) if isinstance(attrs, dict) else type(attrs)}")
    if isinstance(attrs, dict):
        mats_arr = attrs.get("material") or attrs.get("materials") or next(iter(attrs.values()))
        uniq, cnts = np.unique(mats_arr, return_counts=True)
        for u, c in sorted(zip(uniq, cnts), key=lambda x: -x[1])[:15]:
            print(f"  TRN mat {u}: {c} tris")
        # SCON wall height & road width at Start/Finish (s=0) & straightaways!
        scon_mask = np.array(["SCON" in str(x).upper() for x in mats_arr])
        scon_v_idx = np.unique(f[scon_mask].ravel())
        scon_v = v[scon_v_idx]
        print(f"  SCON vertices: {len(scon_v)}, Y min={scon_v[:,1].min():.2f}, Y max={scon_v[:,1].max():.2f}, p90={np.percentile(scon_v[:,1],90):.2f}")

        # Measure left/right SCON wall distance from maintrack at key stations!
        st = SL.lade(sar, "shantou_n_dev")
        mt = st.splines["maintrack"]
        pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
        seg = np.diff(pts, axis=0)
        ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
        s_cum = np.concatenate([[0.0], np.cumsum(ds)])
        print("\nRoad clear width (left SCON to right SCON) at candidate gantry stations:")
        for target_s in [0, 100, 500, 1200, 1500, 2250, 2900, 3600, 5100, 5850, 6100]:
            idx = min(len(seg) - 1, int(np.searchsorted(s_cum, target_s)))
            p0 = pts[idx]
            fwd = np.array([seg[idx, 0], 0.0, seg[idx, 2]])
            fwd /= (np.linalg.norm(fwd) + 1e-9)
            right = np.array([-fwd[2], 0.0, fwd[0]])  # check sign
            rel = scon_v - p0
            along = rel[:, 0] * fwd[0] + rel[:, 2] * fwd[2]
            lat = rel[:, 0] * right[0] + rel[:, 2] * right[2]
            near = scon_v[np.abs(along) < 6.0]
            lat_n = lat[np.abs(along) < 6.0]
            pos_lat = lat_n[lat_n > 2.0]
            neg_lat = lat_n[lat_n < -2.0]
            r_d = float(pos_lat.min()) if len(pos_lat) else -1
            l_d = float((-neg_lat).min()) if len(neg_lat) else -1
            print(f"  s={target_s:4d}m | pt={np.round(p0,1).tolist()} | dir={np.round(fwd[[0,2]],2).tolist()} | left_wall={l_d:.1f}m right_wall={r_d:.1f}m total_span={l_d+r_d:.1f}m")
