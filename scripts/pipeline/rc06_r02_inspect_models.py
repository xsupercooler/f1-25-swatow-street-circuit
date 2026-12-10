"""Inspect exact dimensions, placements, materials, and F1 25 native reusable assets for:
1. Podium (Shantou vs Baku/Miami/LasVegas/Singapore)
2. Start Lights & Start/Finish Gantry (Shantou + Baku/Singapore/Miami/LasVegas)
3. Overhead Sponsor Bridges (Shantou stage7 + Baku/Singapore/Miami/LasVegas) + Boai Footbridge bounds
4. FIA Catch Fencing (Shantou stage8 core_barr_fence_standard_b / por_barr_fence_a_main + Baku fence_concrete_f)
5. Shantou maintrack spline straight sections & SCON concrete barrier top-edge geometry.
"""
from __future__ import annotations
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

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

def model_bbox(ar, model_id: str):
    r = ar.find(model_id)
    if r is None:
        return None
    m = gfx.GfxModell.aus_bytes(r.data())
    # Get meshes from LOD0
    bmin = np.array([1e9, 1e9, 1e9])
    bmax = np.array([-1e9, -1e9, -1e9])
    mats = set()
    tris = 0
    for mesh_ref in getattr(m, "meshes", []) or []:
        pass
    # Use gfx.Modell fields
    # Print bbox from model or meshes
    try:
        # Check attributes of m
        if hasattr(m, "kasten") and m.kasten:
            return m.kasten
    except Exception:
        pass
    # Fallback: read from mesh resources
    try:
        mp_id = model_id.replace("?model", "?modelproxy")
        mp_r = ar.find(mp_id)
        if mp_r:
            pass
    except Exception:
        pass
    return (type(m).__name__, [a for a in dir(m) if not a.startswith("_")])

with erp.open_erp(str(SHANTOU_ERP)) as ar:
    # Check Modell attributes once
    sample_id = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?model"
    sr = ar.find(sample_id)
    sm = gfx.GfxModell.aus_bytes(sr.data())
    print("Modell attrs:", [a for a in dir(sm) if not a.startswith("_")])
    print("Sample model:", sm.min_pos if hasattr(sm, "min_pos") else "", getattr(sm, "max_pos", ""), getattr(sm, "knoten", None) and len(sm.knoten))

    def inspect_model(ar_obj, mid):
        r = ar_obj.find(mid)
        if r is None:
            print(f"  [MISSING] {mid}")
            return
        m = gfx.GfxModell.aus_bytes(r.data())
        # Collect mesh stats from all nodes
        mesh_ids = []
        for k in getattr(m, "knoten", []):
            for attr in ("mesh", "netz", "mesh_id", "modell"):
                v = getattr(k, attr, None)
                if v:
                    mesh_ids.append(v)
        # Inspect node attributes on first call if empty
        if not mesh_ids and getattr(m, "knoten", []):
            k0 = m.knoten[0]
            print("    Node attrs:", [(a, getattr(k0, a)) for a in dir(k0) if not a.startswith("_") and not callable(getattr(k0, a))][:12])
        # Compute actual vertex bbox from GfxMeshRes referenced by model
        bmin = np.array([1e9, 1e9, 1e9])
        bmax = np.array([-1e9, -1e9, -1e9])
        total_tris = 0
        mats = []
        # Find related GfxMeshRes by prefix or node
        base = mid.split("?")[0]
        m_res = [x for x in ar_obj.resources if x.resource_type == "GfxMeshRes" and x.identifier.startswith(base)]
        for mr in m_res:
            try:
                mesh = gfx.GfxNetz.aus_bytes(mr.data())
                if hasattr(mesh, "min_pos") and hasattr(mesh, "max_pos"):
                    bmin = np.minimum(bmin, mesh.min_pos)
                    bmax = np.maximum(bmax, mesh.max_pos)
                elif hasattr(mesh, "kasten"):
                    bmin = np.minimum(bmin, mesh.kasten[0])
                    bmax = np.maximum(bmax, mesh.kasten[1])
                total_tris += getattr(mesh, "dreiecke", 0) or getattr(mesh, "index_count", 0) // 3
            except Exception as e:
                pass
        # Check MatBind
        mb_r = ar_obj.find(base + "?matbind") or ar_obj.find(mid.replace("?model", "?matbind"))
        if mb_r:
            try:
                mb = gfx.GfxMaterialBindung.aus_bytes(mb_r.data())
                mats = [str(x).split("/")[-1] for x in getattr(mb, "materialien", getattr(mb, "materials", []))][:8]
            except Exception:
                pass
        # Also print bounds directly from m if present
        sz = (bmax - bmin) if bmin[0] < 1e8 else None
        print(f"  {mid.split('/')[-1]} | meshes={len(m_res)} | lods={len(getattr(m,'knoten',[]))} | bmin={np.round(bmin,2).tolist() if sz is not None else '?'} bmax={np.round(bmax,2).tolist() if sz is not None else '?'} size={np.round(sz,2).tolist() if sz is not None else '?'} | mats={mats}")

    print("\n=== SHANTOU KEY MODELS ===")
    check_ids = [
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_r84_facility_race_podium.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage6/5b333b7934ed6ae68a0b282b5d0a0a64/race_day_podium_a.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/e1e9f8c4ffd18d198cf7378b53488328/por_dressing_gantry_b.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/64337c752cbafd2fb308ca0968dc9f0a/por_dressing_gantry_c.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/46757e5733683f974a14a9b940dbf51b/por_dressing_gantry_d.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/d7aa255be5b363aecd46d8744877e496/por_dressing_bridges_a.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage7/e7e0b1bd04e33ae0c158d68c87ce7bae/por_dressing_footbridge_a.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/0848db6fb32a71ce5260cd806410efb3/por_barr_fence_a_main.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex.idf?model",
    ]
    for cid in check_ids:
        inspect_model(ar, cid)

    # Check exact placement of podiums, start lights, gantries, boai bridge in ALL layers
    print("\n=== SHANTOU PLACEMENTS OF THOSE MODELS ===")
    target_subs = ("chaoshan_podium", "race_podium", "race_day_podium", "core_lights_start", "por_dressing_gantry", "por_dressing_bridge", "por_dressing_footbridge", "barr_fence", "boai_haibin_footbridge", "s01_pit_complex")
    for r in sorted(ar.resources, key=lambda x: x.identifier):
        if not r.identifier.endswith(".layer") or "lights_baked" in r.identifier.lower():
            continue
        try:
            lp = pkg.lesen(r.data())
            for ins in lp.instanzen():
                ex = ins.export()
                mod = str(ex.get("modell") or "")
                nm = str(ex.get("name") or "")
                if any(t in mod.lower() or t in nm.lower() for t in target_subs):
                    print(f"  [{r.identifier.split('/')[-1]}] {nm} | pos={np.round(ex['position'], 2).tolist() if ex.get('position') else None} | mod={mod.split('/')[-1]}")
        except Exception:
            pass

# Also check Baku & Singapore & Miami & Las Vegas for Start Lights, Gantries, Overhead Sponsor Bridges, Podiums!
print("\n=== F1 25 OFFICIAL TRACKS: START GANTRIES, BRIDGES, PODIUMS ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname in ["baku", "singapore", "miami", "las_vegas", "jeddah"]:
    erp_p = env_root / tname / f"{tname}_common.erp"
    if not erp_p.exists():
        # find largest non-ai erp
        cand = [e for e in (env_root / tname).rglob("*.erp") if "vehicle_package" not in str(e).lower() and "probes" not in str(e).lower()]
        erp_p = max(cand, key=lambda x: x.stat().st_size) if cand else None
    if not erp_p:
        continue
    with erp.open_erp(str(erp_p)) as tar:
        hits = []
        for r in tar.resources:
            if r.resource_type == "GfxModelRes":
                nl = r.identifier.lower()
                if any(k in nl for k in ("gantry", "start_light", "lights_start", "bridge", "podium", "overpass", "arch_")):
                    if "dynamic_sponsor_brake" not in nl:
                        hits.append(r.identifier)
        print(f"\n  {tname} ({erp_p.name}): {len(hits)} hits")
        for h in sorted(hits)[:35]:
            print("   ", h)
