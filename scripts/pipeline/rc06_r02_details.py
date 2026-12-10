"""Detailed engineering audit of:
1. Exact AABB & materials of Shantou's native stage6/7/8 models (start lights, gantries, bridges, fences, podiums) + Boai bridge + S03 podium.
2. Exact placement & template of Start Lights + Overhead Bridges in official Baku & Las Vegas ERPs (so starting lights ACTUALLY WORK in-game!).
3. Exact Shantou maintrack spline straights, Start/Finish grid geometry, Boai Footbridge under-eave Y clearance, and SCON wall lengths.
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

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

def dump_model_info(ar, mid: str):
    r = ar.find(mid)
    if r is None:
        print(f"  [MISSING] {mid}")
        return
    m = gfx.GfxModell.aus_bytes(r.data())
    bmin = np.array(m.aabb_min, dtype=float)
    bmax = np.array(m.aabb_max, dtype=float)
    sz = bmax - bmin
    # Matbind
    mb_id = mid.replace("?model", "?matbind")
    mb_r = ar.find(mb_id)
    mats = []
    if mb_r:
        try:
            mb = gfx.GfxMaterialBindung.aus_bytes(mb_r.data())
            mats = [str(x).split("/")[-1] for x in getattr(mb, "materialien", [])][:8]
        except Exception:
            pass
    print(f"  {mid.split('/')[-1]:45s} | size={np.round(sz,2).tolist()} | min={np.round(bmin,2).tolist()} max={np.round(bmax,2).tolist()} | lods={m.lod_anzahl} | mats={mats}")

with erp.open_erp(str(SHANTOU_ERP)) as ar:
    print("=== 1. SHANTOU NATIVE MODELS (AABB + MATERIALS) ===")
    mids = [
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
        "eaid://environment_package/tracks/shantou_n_dev/stage8/f155fcee0fc125e200a18c6909ec96c2/core_barr_fence_standard_b_half.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/0848db6fb32a71ce5260cd806410efb3/por_barr_fence_a_main.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/stage8/cde397d396ac6529cdaffebc65a7ce82/por_barr_fence_a_short_main.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?model",
        "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex.idf?model",
    ]
    for mid in mids:
        dump_model_info(ar, mid)

    # Check if start lights or start gantry are placed in ANY Shantou layer (search raw bytes/text of all layers!)
    print("\n=== 2. SEARCH ALL SHANTOU LAYERS FOR START LIGHTS / GANTRIES / BRIDGES / FENCES ===")
    for r in sorted(ar.resources, key=lambda x: x.identifier):
        if not r.identifier.endswith(".layer"):
            continue
        d = r.data()
        for kw in [b"core_lights_start", b"StartLight", b"start_light", b"por_dressing_gantry", b"por_dressing_bridge", b"core_barr_fence", b"por_barr_fence", b"race_day_podium"]:
            if kw.lower() in d.lower():
                print(f"  HIT {kw.decode()} in {r.identifier.split('/')[-1]}")

    # Check Shantou TrackSpace + maintrack spline + SCON walls
    print("\n=== 3. SHANTOU TRACK GEOMETRY & SCON WALLS ===")
    st = SL.lade(ar, "shantou_n_dev")
    print("TrackSpace attrs:", [a for a in dir(st) if not a.startswith("_")])
    mt = st.hauptstrecke if hasattr(st, "hauptstrecke") else st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    print(f"maintrack points={len(pts)}, start_pt={np.round(pts[0], 2).tolist()}, p1={np.round(pts[1], 2).tolist()}")
    # Compute cumulative s & road heading
    seg = np.diff(pts, axis=0)
    ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    print(f"Total lap length ~ {s_cum[-1]:.1f} m")

    # Find Boai bridge station along maintrack
    boai_pos = np.array([380.69, 0.0, 657.94])
    d_boai = np.linalg.norm(pts[:, [0, 2]] - boai_pos[[0, 2]], axis=1)
    bi = int(np.argmin(d_boai))
    print(f"Boai footbridge nearest maintrack idx={bi}, s={s_cum[bi]:.1f}m, pt={np.round(pts[bi],2).tolist()}, dist={d_boai[bi]:.2f}m")

    # Find Podium station
    pod_pos = np.array([-312.39, 4.56, 550.93])
    d_pod = np.linalg.norm(pts[:, [0, 2]] - pod_pos[[0, 2]], axis=1)
    pi = int(np.argmin(d_pod))
    print(f"Podium nearest maintrack idx={pi}, s={s_cum[pi]:.1f}m, pt={np.round(pts[pi],2).tolist()}, dist={d_pod[pi]:.2f}m")

    # Find long straight segments (|heading change| < 3 deg over >= 140m)
    hdg = np.arctan2(seg[:, 2], seg[:, 0])
    print("\nCandidate straightaway stations (every 200m, showing local heading change over +/-30m):")
    for target_s in range(0, int(s_cum[-1]), 150):
        idx = int(np.searchsorted(s_cum, target_s))
        i0 = max(0, int(np.searchsorted(s_cum, max(0, target_s - 35))))
        i1 = min(len(hdg) - 1, int(np.searchsorted(s_cum, min(s_cum[-1] - 1, target_s + 35))))
        dh = abs(math.degrees(math.atan2(math.sin(hdg[i1] - hdg[i0]), math.cos(hdg[i1] - hdg[i0]))))
        if dh < 8.0:
            print(f"  s={target_s:4d}m | idx={idx:4d} | pt={np.round(pts[idx],1).tolist()} | dir={np.round(seg[min(idx,len(seg)-1)]/max(1e-6,ds[min(idx,len(ds)-1)]),2).tolist()} | bend70m={dh:.1f}deg")

    # Check SCON walls in TRN~
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    td = TRN.lesen(trn_r.data())
    scon_tris = 0
    scon_y_vals = []
    for sub in td.flaechen:
        if "SCON" in str(sub.material).upper():
            scon_tris += len(sub.dreiecke)
            scon_y_vals.append(sub.punkte[:, 1])
    if scon_y_vals:
        all_y = np.concatenate(scon_y_vals)
        print(f"\nTRN~ SCON walls: {scon_tris} tris, Y range=[{all_y.min():.2f}, {all_y.max():.2f}], median={np.median(all_y):.2f}")

print("\n=== 4. INSPECT BIG BAKU_COMMON.ERP (122 MiB) & LAS_VEGAS FOR START LIGHTS + OVERHEAD BRIDGES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
baku_big = sorted((env_root / "baku").rglob("baku_common.erp"), key=lambda x: -x.stat().st_size)[0]
print("Baku big:", baku_big)
with erp.open_erp(str(baku_big)) as bar:
    for r in sorted(bar.resources, key=lambda x: x.identifier):
        if r.resource_type == "GfxModelRes":
            nl = r.identifier.lower()
            if any(k in nl for k in ("gantry", "bridge", "start", "lights_start", "podium", "fence_concrete_f.idf", "fence_concrete_g", "overpass", "arch")):
                if "brake" not in nl:
                    dump_model_info(bar, r.identifier)
    # Check how Baku places core_lights_start or start gantry in layers!
    for r in bar.resources:
        if r.identifier.endswith(".layer"):
            d = r.data()
            if b"lights_start" in d.lower() or b"start_light" in d.lower() or b"bak_bridge" in d.lower() or b"gantry" in d.lower():
                print(f"  Baku layer hit: {r.identifier.split('/')[-1]}")
                try:
                    lp = pkg.lesen(d)
                    for ins in lp.instanzen():
                        ex = ins.export()
                        s = str(ex).lower()
                        if any(k in s for k in ("lights_start", "start_light", "gantry", "bak_bridge", "startgantry")):
                            print(f"    inst: name={ex.get('name')} template={ex.get('template')} pos={np.round(ex['position'],2).tolist() if ex.get('position') else None} mod={ex.get('modell')}")
                except Exception as e:
                    print("    err:", e)
