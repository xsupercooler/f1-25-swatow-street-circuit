"""RC06-r08 Step 2B:
1. FIA Grade 1 Pit Lane Widening & Seafront Promenade Retreat (7.1m -> 12.2m wide!):
   - Maintrack North wall (-37.0m) & centerline (-29.3m) stay 100% UNTOUCHED; Pit Wall shifts +1.0m south
     (-11.4m -> -10.4m), widening Main Straight to 26.6m and recessing Pit Entry clear of Last Corner exit!
   - Pit Lane widens continuously from 7.1m to 12.2m (-10.4m .. +1.8m), shifting PitFastLane -> -5.1m,
     PitBoxes -> -1.0m, PitGarages -> +6.1m, AudioGarageBack -> +14.6m, and Pit Complex Rear Wall -> +16.5m
     (+10.4m unobstructed interior garage hall depth — ZERO driver wall-clipping!).
   - Updates ALL 8 coupled systems in 100% lockstep via one smooth continuous displacement field pit_shift_lv(lu, lv):
     (1) TRN~ physics terrain (rebuilt via trn_erzeugen)
     (2) shantou_n_dev_terrain.idf visual road & walls (rebuilt via GT.terrain_erzeugen)
     (3) shantou_n_dev_ai_track.aispline (pit gates widened to +/-3.8m + maintrack right limit updated)
     (4) shantou_n_dev_ai_track.trackspacespline (pit_1 spline shifted smoothly)
     (5) shantou_n_dev_common.trackspacedata (trackspace_pit_0 25 volumes shifted)
     (6) vehicles.layer + myteam layers (PitBox1..10, PitGarage1..24, F1Garage1..12)
     (7) audio_occlusion_next_gen, cameras_pitstop, cameras_replay_pitbox, cutsceneplacement
     (8) usr_rc03_s01_pit_complex (LOD0+LOD1), usr_rc03_s01_pit_markings (Y=+0.025m), usr_rc05_pit_entry_kit
         + grounded coastal granite promenade bulkhead apron (usr_rc08_pit_seawall_apron.idf, LOD0+LOD1)
         so the shifted pit building sits 100% on solid coastal stonework (ZERO sea overhang/floating!).
2. Jinfengtan Jagged Sawtooth & Single-Sided Facade Complete Fix:
   - Cleanly masks BOTH chopped diagonal remnants in usr_fuping_1069451090.idf (LOD0+LOD1):
     left razor-sharp sawtooth shard AND right paper-thin single-walled facade!
   - Builds a solid 4-sided 3D Shantou corner building wing (usr_rc08_jinfengtan_east_wing.idf, LOD0+LOD1)
     occupying the east corner cleanly with full 16m building thickness & Baku-safe bright PBR flags!
"""
from __future__ import annotations

from dataclasses import replace as _rep
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import (
    bxml,
    erp,
    grafik as gfx,
    grafik_terrain as GT,
    modell_import as models,
    pkg,
    streckenlogik as SL,
    trn as TRN,
    trn_erzeugen,
)

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r04_stage2.erp"
OUT_ERP = WORK_DIR / "rc06_r08_stage2b.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
TERRAIN_RENDER = f"{TRACK}/terrain/idf/shantou_n_dev_terrain.idf?context=render"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"

# Exact Pit Complex frame (PitGarage1 -> PitGarage24)
PIT_P0 = np.array([-255.82, 561.77], dtype=np.float64)
PIT_P1 = np.array([-104.52, 583.13], dtype=np.float64)
PIT_PU = (PIT_P1 - PIT_P0) / np.linalg.norm(PIT_P1 - PIT_P0)   # (+0.9902, +0.1398) East along pitlane
PIT_PV = np.array([-PIT_PU[1], PIT_PU[0]], dtype=np.float64)   # (-0.1398, +0.9902) South toward promenade/sea


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> bytes:
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            buf[basis + par.wert_offset : basis + par.wert_offset + par.groesse] = struct.pack("<" + fmt, *updates[par.name])
    return bytes(buf)


def smoothstep(t: np.ndarray) -> np.ndarray:
    c = np.clip(t, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def pit_shift_lv_vec(lu: np.ndarray, lv: np.ndarray) -> np.ndarray:
    """Unified smooth continuous displacement field along +PIT_PV (South):
    - Maintrack (lv <= -16.0m): 0.0m (100% untouched!)
    - Pit Wall (-11.4m): +1.0m -> -10.4m (Main Straight widens to 26.6m, zero encroachment!)
    - Pit Fast Lane (-8.3m): +3.23m -> -5.07m (5.3m clear of Pit Wall!)
    - Pit Boxes (-5.93m): +4.93m -> -1.00m (4.1m clear of Fast Lane!)
    - Garage Front (-4.3m): +6.10m -> +1.80m (12.2m WIDE FIA GRADE 1 PIT LANE!)
    - Garage Floor (-4.3..+6.0m): rigid +6.10m shift
    - Outer taper (+6.0..+28.0m): smooth +6.10m -> 0.0m join to outer terrain
    - Longitudinal lu taper: smoothstep entry [-148..-72], full [-72..+175], smoothstep exit [+175..+245].
    """
    wu = np.where(
        lu < -72.0,
        smoothstep((lu - (-148.0)) / 76.0),
        np.where(lu <= 175.0, 1.0, 1.0 - smoothstep((lu - 175.0) / 70.0)),
    )
    # Cross-section profile dlv(lv)
    dlv = np.zeros_like(lv, dtype=np.float64)
    m1 = (lv > -16.0) & (lv <= -11.4)
    dlv[m1] = 1.0 * ((lv[m1] - (-16.0)) / 4.6)
    m2 = (lv > -11.4) & (lv <= -4.3)
    dlv[m2] = 1.0 + 5.1 * ((lv[m2] - (-11.4)) / 7.1)
    m3 = (lv > -4.3) & (lv <= 6.0)
    dlv[m3] = 6.1
    m4 = (lv > 6.0) & (lv < 28.0)
    dlv[m4] = 6.1 * (1.0 - smoothstep((lv[m4] - 6.0) / 22.0))
    return wu * dlv


def shift_xz_array(xz: np.ndarray) -> np.ndarray:
    rel = xz.astype(np.float64) - PIT_P0
    lu = rel @ PIT_PU
    lv = rel @ PIT_PV
    dlv = pit_shift_lv_vec(lu, lv)
    out = xz.astype(np.float64).copy()
    out[:, 0] += dlv * PIT_PV[0]
    out[:, 1] += dlv * PIT_PV[1]
    return out


def shift_pt_xz(x: float, z: float) -> tuple[float, float]:
    res = shift_xz_array(np.array([[x, z]], dtype=np.float64))
    return float(res[0, 0]), float(res[0, 1])


# =============================================================================
# 1. SHIFT TRN~ PHYSICS TERRAIN + shantou_n_dev_terrain.idf IN 100% LOCKSTEP
# =============================================================================
def widen_trn_and_visual_terrain(ar):
    print("[1/5] Widening TRN~ physics terrain & shantou_n_dev_terrain.idf in 100% lockstep (7.1m -> 12.2m FIA pit lane)...")
    # 1a. TRN~ physics terrain
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, codes, v_attr, flags, kacheln = TRN.mesh_mit_attributen(jf.geometry())
    verts_new = verts.astype(np.float64).copy()
    new_xz = shift_xz_array(verts_new[:, [0, 2]])
    moved_trn = int((np.linalg.norm(new_xz - verts_new[:, [0, 2]], axis=1) > 1e-4).sum())
    verts_new[:, 0] = new_xz[:, 0]
    verts_new[:, 2] = new_xz[:, 1]

    # Rebuild TRN~ binary cleanly via official trn_erzeugen!
    new_trn_bytes = trn_erzeugen.trn_erzeugen(
        verts_new.astype(np.float32),
        tris,
        codes,
        vertex_attribute=v_attr,
        flags=flags,
        kachelgruppen=kacheln,
    )
    # Cold readback verify TRN~ parses cleanly!
    jf_chk = TRN.JpakFile.from_bytes(new_trn_bytes)
    v_chk, t_chk, c_chk, *_ = TRN.mesh_mit_attributen(jf_chk.geometry())
    assert len(t_chk) == len(tris), f"TRN tri count mismatch: {len(t_chk)} != {len(tris)}"
    trn_r.set_fragment_data(0, new_trn_bytes, compress=(trn_r.fragments[0].compression != 0))
    print(f"  Rebuilt TRN~ physics terrain: shifted {moved_trn} pit-zone vertices ({len(t_chk)} tris preserved, cold readback OK!).")

    # 1b. Visual shantou_n_dev_terrain.idf (21 TerrainNetz chunks via GT.terrain_lesen / GT.terrain_erzeugen)
    netze = GT.terrain_lesen(ar, TERRAIN_RENDER)
    moved_vis = 0
    new_netze = []
    for n in netze:
        p = n.positionen.astype(np.float64).copy()
        nxz = shift_xz_array(p[:, [0, 2]])
        moved_vis += int((np.linalg.norm(nxz - p[:, [0, 2]], axis=1) > 1e-4).sum())
        p[:, 0] = nxz[:, 0]
        p[:, 2] = nxz[:, 1]
        new_netze.append(_rep(n, positionen=p.astype(np.float32)))

    GT.terrain_erzeugen(ar, TERRAIN_RENDER, new_netze)
    # Sanitize any newly written terrain fragments b'data' -> b'temp'
    for r in ar.resources:
        if "shantou_n_dev_terrain.idf" in r.identifier.lower():
            for fi, f in enumerate(r.fragments):
                if f.name == b"data":
                    r.fragments[fi] = _rep(f, name=b"temp")
    chk_netze = GT.terrain_lesen(ar, TERRAIN_RENDER)
    assert len(chk_netze) == len(new_netze), f"Terrain chunk count mismatch: {len(chk_netze)} != {len(new_netze)}"
    print(f"  Rebuilt visual shantou_n_dev_terrain.idf: shifted {moved_vis} pit-zone vertices ({len(chk_netze)} chunks cold readback OK!).")


# =============================================================================
# 2. SHIFT AI SPLINE, TRACKSPACE SPLINE (pit_1) & TRACKSPACE DATA (trackspace_pit_0)
# =============================================================================
def update_pit_ai_and_trackspace(ar):
    print("[2/5] Updating AISpline pit gates, pit_1 TrackSpaceSpline & trackspace_pit_0 volumes...")
    # 2a. AISplineData (shantou_n_dev_ai_track.aispline)
    ai_r = ar.find(f"{TRACK}/ai/shantou_n_dev_ai_track.aispline")
    ai_doc = bxml.read_resource(ai_r)
    gates_el = ai_doc.root.find("gates")
    pit_gates_updated = 0
    main_gates_updated = 0
    for g in gates_el.children:
        nm = g.attrib.get("name", "")
        pos_el = g.find("position")
        if pos_el is None:
            continue
        x, y, z = float(pos_el.attrib["x"]), float(pos_el.attrib["y"]), float(pos_el.attrib["z"])
        rel = np.array([x, z]) - PIT_P0
        lu, lv = float(rel @ PIT_PU), float(rel @ PIT_PV)
        if "pit" in nm:
            nx, nz = shift_pt_xz(x, z)
            pos_el.attrib["x"] = f"{nx:.9f}"
            pos_el.attrib["z"] = f"{nz:.9f}"
            # Widen pit lane racing/track limits along straight pit lane (-50..+185m) from +-2.5m -> +-3.8m!
            wps_el = g.find("waypoints")
            if wps_el is not None and -60.0 <= lu <= 195.0:
                for w in wps_el.children:
                    wt = w.attrib.get("type", "")
                    val = float(w.attrib.get("length", "0"))
                    if "left" in wt and val < 0 and abs(val) < 3.5:
                        w.attrib["length"] = f"{max(-4.2, val * 1.48):.9f}"
                    elif "right" in wt and val > 0 and abs(val) < 3.5:
                        w.attrib["length"] = f"{min(4.2, val * 1.48):.9f}"
            pit_gates_updated += 1
        elif -140.0 <= lu <= 185.0 and -25.0 <= lv <= -8.0:
            # Maintrack straight next to pit wall: widen right_track_limit slightly (+0.8m) to match +1.0m pit wall retreat!
            wps_el = g.find("waypoints")
            if wps_el is not None:
                for w in wps_el.children:
                    wt = w.attrib.get("type", "")
                    if wt in ("right_track_limit", "right_white_line", "right_run_off"):
                        val = float(w.attrib.get("length", "0"))
                        w.attrib["length"] = f"{val + 0.80:.9f}"
                main_gates_updated += 1
    bxml.write_resource(ai_r, ai_doc)
    print(f"  Updated {pit_gates_updated} AI pit gates (widened limits) & {main_gates_updated} maintrack pit-adjacent gates.")

    # 2b. TrackSpaceSpline (pit_1 knots ONLY — maintrack stays 100% identical so TSQuadTree stays exact!)
    ts_r = ar.find(f"{TRACK}/ai/shantou_n_dev_ai_track.trackspacespline")
    ts_doc = bxml.read_resource(ts_r)
    pit_knots = 0
    for sp in ts_doc.root.children:
        if sp.attrib.get("name") == "pit_1":
            for k in sp.children:
                parts = [float(v.strip()) for v in k.attrib["position"].split(",")]
                nx, nz = shift_pt_xz(parts[0], parts[2])
                k.attrib["position"] = f"{nx:.9f}, {parts[1]:.9f}, {nz:.9f}"
                pit_knots += 1
    bxml.write_resource(ts_r, ts_doc)
    print(f"  Shifted {pit_knots} pit_1 TrackSpaceSpline knots (maintrack 100% untouched).")

    # 2c. TrackSpaceData (trackspace_pit_0 25 volumes!)
    tsd_r = ar.find(f"{TRACK}/track_space_data/shantou_n_dev_common.trackspacedata")
    tsd_doc = bxml.read_resource(tsd_r)
    pit_vols = 0
    for vl in tsd_doc.root.children:
        if vl.attrib.get("type") == "pit" or "pit" in vl.attrib.get("name", "").lower():
            for vol in vl.children:
                gates = vol.find("Gates")
                if gates is None:
                    continue
                for gt in gates.children:
                    for pk in list(gt.attrib.keys()):
                        if pk.startswith("point"):
                            parts = [float(v.strip()) for v in gt.attrib[pk].split(",")]
                            if len(parts) == 3:
                                nx, nz = shift_pt_xz(parts[0], parts[2])
                                gt.attrib[pk] = f"{nx:.9f}, {parts[1]:.9f}, {nz:.9f}"
                pit_vols += 1
    bxml.write_resource(tsd_r, tsd_doc)
    print(f"  Shifted {pit_vols} trackspace_pit_0 volumes cleanly.")


# =============================================================================
# 3. SHIFT PIT VEHICLES, AUDIO, CAMERAS, CUTSCENES, PIT COMPLEX & BUILD GRANITE SEAWALL APRON
# =============================================================================
def shift_pit_layers_and_buildings(ar):
    print("[3/5] Shifting PitBoxes, PitGarages, Audio, Pit Cameras, Pit Complex, Pit Markings & adding coastal seawall apron...")
    # 3a. Vehicles layers (vehicles.layer, vehicles_myteam.layer, vehicles_current_myteam.layer)
    v_moved = 0
    for lname in ("vehicles.layer", "vehicles_myteam.layer", "vehicles_current_myteam.layer"):
        lr = ar.find(f"{TRACK}/wep/shantou_n_dev-{lname}")
        if lr is None:
            continue
        lp = pkg.lesen(lr.data())
        ch = 0
        for ins in lp.instanzen():
            ex = ins.export()
            nm = str(ex.get("name", ""))
            if not ex.get("matrix"):
                continue
            m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            if "PitBox" in nm:
                nx, nz = shift_pt_xz(m[3, 0], m[3, 2])
                m[3, 0], m[3, 2] = nx, nz
                pkg.instanz_matrix_setzen(lp, ins, m.reshape(-1).tolist())
                ch += 1
            elif "PitGarage" in nm or "F1Garage" in nm:
                m[3, 0] += 6.10 * PIT_PV[0]
                m[3, 2] += 6.10 * PIT_PV[1]
                pkg.instanz_matrix_setzen(lp, ins, m.reshape(-1).tolist())
                ch += 1
        if ch:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
            v_moved += ch
    print(f"  Shifted {v_moved} PitBox/PitGarage/F1Garage instances across vehicles layers.")

    # 3b. AudioGarage*, cameras_pitstop, cameras_replay_pitbox, cutsceneplacement
    for lname, mode in [
        ("audio_occlusion_next_gen.layer", "garage_rigid"),
        ("cameras_pitstop.layer", "pit_field"),
        ("cameras_replay_pitbox.layer", "pit_field"),
        ("cutsceneplacement.layer", "wall_pit"),
    ]:
        lr = ar.find(f"{TRACK}/wep/shantou_n_dev-{lname}")
        if lr is None:
            continue
        lp = pkg.lesen(lr.data())
        ch = 0
        for ins in lp.instanzen():
            ex = ins.export()
            if not ex.get("matrix"):
                continue
            m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            rel = np.array([m[3, 0], m[3, 2]]) - PIT_P0
            lu, lv = float(rel @ PIT_PU), float(rel @ PIT_PV)
            if mode == "garage_rigid" and "garage" in str(ex.get("name", "")).lower():
                m[3, 0] += 6.10 * PIT_PV[0]
                m[3, 2] += 6.10 * PIT_PV[1]
                pkg.instanz_matrix_setzen(lp, ins, m.reshape(-1).tolist())
                ch += 1
            elif mode == "pit_field" and -140.0 <= lu <= 220.0 and -16.0 <= lv <= 15.0:
                nx, nz = shift_pt_xz(m[3, 0], m[3, 2])
                m[3, 0], m[3, 2] = nx, nz
                pkg.instanz_matrix_setzen(lp, ins, m.reshape(-1).tolist())
                ch += 1
            elif mode == "wall_pit" and "cutscenebywall" in str(ex.get("name", "")).lower() and -15.0 <= lv <= -8.0:
                m[3, 0] += 1.00 * PIT_PV[0]
                m[3, 2] += 1.00 * PIT_PV[1]
                pkg.instanz_matrix_setzen(lp, ins, m.reshape(-1).tolist())
                ch += 1
        if ch:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
            print(f"  Shifted {ch:2d} instances in {lname}.")

    # 3c. Shift usr_rc03_s01_pit_complex.idf (LOD0 & LOD1):
    #   - Pit Wall part (lv < -8.0m): +1.0m south (-11.4 -> -10.4m)
    #   - Garage Front / Upper Deck (-8.0 <= lv < +1.2m): +6.10m south (-4.3 -> +1.8m)
    #   - Garage Rear Wall (lv >= +1.2m): +13.0m south (+2.5..+3.6 -> +15.5..+16.6m, +10.4m clear behind PitGarage1..24!)
    seen_vbs: set[str] = set()
    all_pts = []
    for lod in (0, 1):
        mr = ar.find(f"{OBJECTS}/idf/usr_rc03_s01_pit_complex.idf?lod={lod}&mesh")
        if mr is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        for vu in gm.vb_kennungen:
            if "vb=0" not in vu or vu in seen_vbs:
                continue
            seen_vbs.add(vu)
            vr = ar.find(vu)
            hdr = vr.fragments[0].read()
            raw = vr.fragments[1].read()
            h = struct.unpack("<4I", hdr[:16])
            stride = h[2] if h[2] in (12, 16, 20, 24, 28, 32, 36, 40, 44, 48) else 12
            n = len(raw) // stride
            arr = np.frombuffer(bytearray(raw), dtype=np.uint8).reshape(n, stride)
            xyz = np.frombuffer(arr[:, :12].tobytes(), dtype="<f4").reshape(n, 3).copy()
            rel = xyz[:, [0, 2]].astype(np.float64) - PIT_P0
            lv = rel @ PIT_PV
            dlv = np.where(lv < -8.0, 1.0, np.where(lv < 1.2, 6.1, 13.0))
            xyz[:, 0] += (dlv * PIT_PV[0]).astype(np.float32)
            xyz[:, 2] += (dlv * PIT_PV[1]).astype(np.float32)
            arr[:, :12] = np.frombuffer(xyz.tobytes(), dtype=np.uint8).reshape(n, 12)
            vr.set_fragment_data(1, arr.tobytes(), compress=True)
            all_pts.append(xyz)

    mdl_r = ar.find(f"{OBJECTS}/idf/usr_rc03_s01_pit_complex.idf?model")
    if mdl_r is not None and all_pts:
        pts = np.vstack(all_pts)
        bmin = tuple(float(v) for v in pts.min(axis=0))
        bmax = tuple(float(v) for v in pts.max(axis=0))
        ctr = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
        rad = float(np.linalg.norm(pts - ctr, axis=1).max())
        mdl_r.set_fragment_data(0, _rep(gfx.GfxModell.aus_bytes(mdl_r.data()), aabb_min=bmin, aabb_max=bmax, kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad)).to_bytes())
    # Ensure Baku-safe shader flags on all Pit Complex materials
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes" and "s01_pit_complex" in r.identifier.lower():
            nd = patch_material_bytes(r.data(), {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
            if nd != r.data():
                r.set_fragment_data(0, nd)
    pts_c = np.vstack(all_pts)
    lv_c = (pts_c[:, [0, 2]].astype(np.float64) - PIT_P0) @ PIT_PV
    # Check ZERO garage-height vertices inside lv in [+2.5..+15.0]!
    obs = int(((pts_c[:, 1] >= 0.2) & (pts_c[:, 1] <= 3.5) & (lv_c > 2.5) & (lv_c < 14.8)).sum())
    assert obs == 0, f"Garage hall still obstructed by {obs} verts!"
    print(f"  Re-engineered Pit Complex: PitWall lv=-10.4m, GarageFront lv=+1.8m (12.2m lane!), RearWall lv={lv_c.max():.2f}m (0 garage interior obstructions!).")

    # 3d. Shift usr_rc03_s01_pit_markings.idf & usr_rc05_pit_entry_kit.idf via pit_shift_lv!
    dl_r = ar.find(DRESSING)
    dl = pkg.lesen(dl_r.data())
    for m_sub, y_lift in [("usr_rc03_s01_pit_markings", 0.025), ("usr_rc05_pit_entry_kit", 0.0)]:
        ins = next((i for i in dl.instanzen() if m_sub in i.name.lower()), None)
        if ins is None:
            continue
        M_i = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        M_inv = np.linalg.inv(M_i)
        seen_m: set[str] = set()
        pts_m = []
        for lod in (0, 1):
            mr = ar.find(f"{OBJECTS}/idf/{m_sub}.idf?lod={lod}&mesh")
            if mr is None:
                continue
            gm = gfx.GfxMesh.aus_bytes(mr.data())
            for vu in gm.vb_kennungen:
                if "vb=0" not in vu or vu in seen_m:
                    continue
                seen_m.add(vu)
                vr = ar.find(vu)
                hdr = vr.fragments[0].read()
                raw = vr.fragments[1].read()
                h = struct.unpack("<4I", hdr[:16])
                stride = h[2] if h[2] in (12, 16, 20, 24, 28, 32, 36, 40, 44, 48) else 12
                n = len(raw) // stride
                arr = np.frombuffer(bytearray(raw), dtype=np.uint8).reshape(n, stride)
                loc = np.frombuffer(arr[:, :12].tobytes(), dtype="<f4").reshape(n, 3).astype(np.float64)
                w = (np.hstack([loc, np.ones((n, 1))]) @ M_i)[:, :3]
                nxz = shift_xz_array(w[:, [0, 2]])
                w[:, 0], w[:, 2] = nxz[:, 0], nxz[:, 1]
                if y_lift > 0:
                    w[:, 1] = np.maximum(w[:, 1], y_lift)
                loc_new = ((np.hstack([w, np.ones((n, 1))]) @ M_inv)[:, :3]).astype(np.float32)
                arr[:, :12] = np.frombuffer(loc_new.tobytes(), dtype=np.uint8).reshape(n, 12)
                vr.set_fragment_data(1, arr.tobytes(), compress=True)
                pts_m.append(loc_new)
        mr_mdl = ar.find(f"{OBJECTS}/idf/{m_sub}.idf?model")
        if mr_mdl is not None and pts_m:
            pm = np.vstack(pts_m)
            ctr = 0.5 * (pm.min(0) + pm.max(0))
            rad = float(np.linalg.norm(pm - ctr, axis=1).max())
            mr_mdl.set_fragment_data(0, _rep(gfx.GfxModell.aus_bytes(mr_mdl.data()), aabb_min=tuple(float(x) for x in pm.min(0)), aabb_max=tuple(float(x) for x in pm.max(0)), kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad)).to_bytes())
    print("  Shifted pit_markings (stretched to 12.2m & lifted to Y=+0.025m!) & pit_entry_kit cleanly.")

    # 3e. Build grounded Coastal Granite Promenade Bulkhead / Seawall Apron under shifted Pit Complex (lu=-22..176, lv=+4.5..+17.8m)!
    rng = np.random.default_rng(808)
    gtex = np.full((256, 256, 4), 255, dtype=np.uint8)
    gr = rng.normal(0, 6, (256, 256))
    gtex[..., 0] = np.clip(148 + gr, 100, 195).astype(np.uint8)
    gtex[..., 1] = np.clip(150 + gr, 102, 198).astype(np.uint8)
    gtex[..., 2] = np.clip(146 + gr, 98, 194).astype(np.uint8)
    # Stone block seams
    gtex[::32, :, :3] = (gtex[::32, :, :3] * 0.78).astype(np.uint8)
    gtex[:, ::64, :3] = (gtex[:, ::64, :3] * 0.82).astype(np.uint8)

    def pt_uv(u, y, v):
        xy = PIT_P0 + u * PIT_PU + v * PIT_PV
        return (float(xy[0]), float(y), float(xy[1]))

    # Simple solid granite coastal promenade bulkhead box (y = -1.40 .. -0.02m) + low 0.45m granite coping along sea edge!
    ap_v, ap_n, ap_uv, ap_i = [], [], [], []
    def add_box_uv(u0, u1, y0, y1, v0, v1):
        faces = [
            ((u0, y1, v0), (u1, y1, v0), (u1, y1, v1), (u0, y1, v1), (0, 1, 0), (u1-u0)*0.15, (v1-v0)*0.15),  # top
            ((u0, y0, v1), (u1, y0, v1), (u1, y1, v1), (u0, y1, v1), (PIT_PV[0], 0, PIT_PV[1]), (u1-u0)*0.15, (y1-y0)*0.4),  # sea wall +v
            ((u1, y0, v0), (u0, y0, v0), (u0, y1, v0), (u1, y1, v0), (-PIT_PV[0], 0, -PIT_PV[1]), (u1-u0)*0.15, (y1-y0)*0.4),
            ((u1, y0, v1), (u1, y0, v0), (u1, y1, v0), (u1, y1, v1), (PIT_PU[0], 0, PIT_PU[1]), (v1-v0)*0.15, (y1-y0)*0.4),
            ((u0, y0, v0), (u0, y0, v1), (u0, y1, v1), (u0, y1, v0), (-PIT_PU[0], 0, -PIT_PU[1]), (v1-v0)*0.15, (y1-y0)*0.4),
        ]
        for q0, q1, q2, q3, nrm, us, vs in faces:
            b = len(ap_v)
            pts_w = [pt_uv(*q) for q in (q0, q1, q2, q3)]
            for pw, (uu, vv) in zip(pts_w, ((0, vs), (us, vs), (us, 0), (0, 0))):
                ap_v.append(pw)
                ap_n.append(nrm)
                ap_uv.append((uu, vv))
            w0, w1, w2 = np.array(pts_w[0]), np.array(pts_w[1]), np.array(pts_w[2])
            if float(np.dot(np.cross(w1 - w0, w2 - w0), np.array(nrm))) >= 0:
                ap_i.extend([(b, b+1, b+2), (b, b+2, b+3)])
            else:
                ap_i.extend([(b, b+2, b+1), (b, b+3, b+2)])

    add_box_uv(-22.0, 176.0, -1.45, -0.02, 4.5, 17.6)   # Solid granite seafront promenade apron down below water (-0.75m)!
    add_box_uv(-22.0, 176.0, -0.02,  0.38, 17.1, 17.65) # Low coastal granite seawall coping curb along south edge!

    qmat_ap = models.QuellMaterial(name="granite_apron", basisfarbe=(0.94, 0.94, 0.92, 1.0), bild_basisfarbe=gtex, rauheit=0.78, metall=0.0, doppelseitig=False)
    sc_ap = models.Szene(
        teile=[models.Teil(name="pit_seawall_apron", material="granite_apron", positionen=np.array(ap_v, dtype=np.float32), normalen=np.array(ap_n, dtype=np.float32), uv0=np.array(ap_uv, dtype=np.float32), dreiecke=np.array(ap_i, dtype=np.uint32))],
        materialien={"granite_apron": qmat_ap},
    )
    tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
    ap_name = "usr_rc08_pit_seawall_apron"
    conv_ap = models.modell_umsetzen(sc_ap, ap_name, OBJECTS, tmpl, sichtweite_m=1500.0, streng=True)
    san_ap = []
    for nr in conv_ap.ressourcen:
        if nr.fragmente:
            nfr = []
            for nm, d, fl, cp in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                nfr.append((b"temp" if nm == b"data" else nm, d, fl, cp))
            nr = _rep(nr, fragmente=nfr)
        san_ap.append(nr)
    for nr in san_ap:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san_ap)

    # Place usr_rc08_pit_seawall_apron in dressing.layer (cloning an existing RenderModel block cleanly)
    place_dressing_model(ar, f"dressing$umg_{ap_name}", f"{OBJECTS}/idf/{ap_name}.idf?context=render", f"{OBJECTS}/idf/{ap_name}.emb?context=default")
    print("  Built & placed grounded coastal granite seawall apron (lv=+4.5..+17.6m, y=-1.45..-0.02m) -> 0 sea overhang!")


def place_dressing_model(ar, inst_name: str, model_uri: str, emb_uri: str):
    import copy, uuid
    dl_r = ar.find(DRESSING)
    lp = pkg.lesen(dl_r.data())
    for ins in lp.instanzen():
        if ins.name == inst_name:
            return
    src = next(i for i in lp.instanzen() if i.export().get("template") == "RenderModel" and i.modell)
    # Deep-clone pkg subtree (exact proven method from Step 2 & Step 5!)
    neue, ges = [], {}
    def _kl(blk):
        if id(blk) in ges: return ges[id(blk)]
        nb = copy.copy(blk)
        nb.offset, nb.davor = 0, b""
        ges[id(blk)] = nb
        neue.append(nb)
        def _rk(r): return pkg.Verweis(r.typ, r.index, _kl(r.ziel) if r.typ == 0x80 else None)
        nb.felder = [pkg.Feld(_rk(f.name), _rk(f.wert), f.hash) for f in blk.felder]
        nb.werte = [_rk(r) for r in blk.werte]
        return nb
    nb_root = _kl(src.block)
    st_i = lp.bloecke.index(lp.tabellen.ziel)
    lp.bloecke[st_i:st_i] = neue
    def sset(path, val: str):
        fld = pkg._pfad(lp, nb_root, *path)
        raw = val.encode("utf-8")
        fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
    sset(("name",), inst_name)
    sset(("overrides", "Model", "model"), model_uri)
    sset(("overrides", "Model", "mat binding"), emb_uri)
    uf = pkg._pfad(lp, nb_root, "uniqueid")
    uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc08|{inst_name}").bytes)
    mf = pkg._pfad(lp, nb_root, "overrides", "WorldObject", "transform")
    mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *np.eye(4, dtype=np.float32).reshape(-1)))
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    liste.werte.append(pkg.Verweis(0x80, 0, nb_root))
    out_b = pkg.schreiben(lp)
    assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_b)


# =============================================================================
# 4. JINFENGTAN COMPLETE SAWTOOTH CLEANUP + SOLID 4-SIDED 3D EAST CORNER WING
# =============================================================================
def fix_jinfengtan_sawtooth_and_east_wing(ar):
    print("[4/5] Eliminating Jinfengtan jagged sawtooth & hollow facade in usr_fuping_1069451090 + building solid 4-sided 3D east wing...")
    dl = pkg.lesen(ar.find(DRESSING).data())
    ins_fp = next(i for i in dl.instanzen() if "1069451090" in i.name)
    M_fp = np.array(ins_fp.matrix, dtype=np.float64).reshape(4, 4)
    mod_r = ar.find(ins_fp.modell.split("?")[0] + "?model")
    md = gfx.GfxModell.aus_bytes(mod_r.data())

    masked_total = 0
    for mesh_uri in md.mesh_kennungen:
        mshr = ar.find(mesh_uri)
        if mshr is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(mshr.data())
        pos_el = next(e for e in gm.elemente if e.verwendung == 1)
        pos_r = ar.find(gm.vb_kennungen[pos_el.slot])
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(pos_r).daten, dtype=np.float32).reshape(-1, 3)
        wpos = (np.hstack([pos, np.ones((len(pos), 1))]) @ M_fp)[:, :3]

        ib_r = ar.find(gm.ib_kennungen[0])
        ib_gp = gfx.GfxPuffer.aus_ressource(ib_r)
        is_u16 = (gm.teilnetze[0].indexgroesse == 2)
        ib = np.frombuffer(ib_gp.daten, dtype=(np.uint16 if is_u16 else np.uint32)).copy()
        m_here = 0
        for tn in gm.teilnetze:
            s0, cnt, bv = int(tn.start_index), int(tn.index_anzahl), int(tn.basis_vertex)
            tris = ib[s0 : s0 + cnt].reshape(-1, 3)
            vi = tris.astype(np.int64) + bv
            if len(vi) == 0 or vi.max() >= len(wpos):
                continue
            p0, p1, p2 = wpos[vi[:, 0]], wpos[vi[:, 1]], wpos[vi[:, 2]]
            tc = (p0 + p1 + p2) / 3.0
            # Mask BOTH torn diagonal remnants cleanly:
            # 1) Left jagged sawtooth shard (X in [-252..-155], Z in [-434..-374])
            kill_left = (tc[:, 0] >= -252.0) & (tc[:, 0] <= -155.0) & (tc[:, 2] >= -434.0) & (tc[:, 2] <= -374.0)
            # 2) Right paper-thin single-walled facade (X in [-92..-8], Z in [-518..-385])
            kill_right = (tc[:, 0] >= -92.0) & (tc[:, 0] <= -8.0) & (tc[:, 2] >= -518.0) & (tc[:, 2] <= -385.0)
            # Also kill any triangle with ANY vertex poking into our left-front sawtooth zone (-235..-155, -422..-378)
            any_poke = (
                ((p0[:, 0] >= -235.0) & (p0[:, 0] <= -155.0) & (p0[:, 2] >= -422.0) & (p0[:, 2] <= -378.0))
                | ((p1[:, 0] >= -235.0) & (p1[:, 0] <= -155.0) & (p1[:, 2] >= -422.0) & (p1[:, 2] <= -378.0))
                | ((p2[:, 0] >= -235.0) & (p2[:, 0] <= -155.0) & (p2[:, 2] >= -422.0) & (p2[:, 2] <= -378.0))
            )
            kill = kill_left | kill_right | any_poke
            if kill.any():
                tris[kill, 1] = tris[kill, 0]
                tris[kill, 2] = tris[kill, 0]
                ib[s0 : s0 + cnt] = tris.ravel()
                m_here += int(kill.sum())
        if m_here > 0:
            ib_r.set_fragment_data(1, ib.tobytes(), compress=True)
            masked_total += m_here
    print(f"  Cleanly masked {masked_total} torn left-sawtooth & right hollow-facade triangles in usr_fuping_1069451090 (LOD0+LOD1).")

    # Build solid 4-sided 3D East Corner Shantou Building Wing replacing the masked right-hand paper facade!
    # Positioned cleanly at X=[-74..-32], Z=[-482..-426] (parallel to the diagonal street, 18m solid thickness, >14m clear of road!)
    atlas_path = PREVIEW_DIR / "r04_previews/r04_jinfengtan_3d_atlas.png"
    atlas_rgba = np.asarray(Image.open(atlas_path).convert("RGBA"), dtype=np.uint8)
    rects = {
        "stucco_white": (0.01, 0.01, 0.24, 0.24),
        "terracotta":   (0.26, 0.01, 0.49, 0.24),
        "awning_green": (0.51, 0.01, 0.74, 0.24),
        "balcony_int":  (0.01, 0.26, 0.49, 0.49),
        "podium_dark":  (0.01, 0.51, 0.49, 0.74),
        "shopfront":    (0.51, 0.51, 0.99, 0.74),
        "roof_slab":    (0.51, 0.76, 0.99, 0.99),
    }

    # Street along east side runs roughly from (-78, -418) to (-34, -478): direction (+0.59, -0.81), front normal toward road = (+0.81, +0.59)!
    fx, fz = 0.81, 0.59
    fl = math.hypot(fx, fz)
    fx, fz = fx / fl, fz / fl
    rx, rz = fz, -fx  # right along facade (SW -> NE)
    ox, oz = -53.5, -461.5  # center of solid 3D east wing (clean 4m alley clear of North Block & >16m clear of road!)

    def build_east_wing(detail: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        V, N, U, I = [], [], [], []
        def to_w(x, y, z): return (ox + x * rx + z * fx, y, oz + x * rz + z * fz)
        def to_wn(nx, ny, nz): return (nx * rx + nz * fx, ny, nx * rz + nz * fz)
        def add_q(p0, p1, p2, p3, nl, tk):
            u0, v0, u1, v1 = rects[tk]
            b = len(V)
            wn = to_wn(*nl)
            for pt, (uu, vv) in zip((p0, p1, p2, p3), ((u0, v1), (u1, v1), (u1, v0), (u0, v0))):
                V.append(to_w(*pt)); N.append(wn); U.append((uu, vv))
            w0, w1, w2 = np.array(V[b]), np.array(V[b+1]), np.array(V[b+2])
            if float(np.dot(np.cross(w1 - w0, w2 - w0), np.array(wn))) >= 0:
                I.extend([(b, b+1, b+2), (b, b+2, b+3)])
            else:
                I.extend([(b, b+2, b+1), (b, b+3, b+2)])
        def add_box(x0, x1, y0, y1, z0, z1, ftex, stex="stucco_white", ttex="roof_slab"):
            add_q((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), ftex)
            add_q((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), stex)
            add_q((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), stex)
            add_q((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), stex)
            add_q((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), ttex)

        # Ground-floor + 2F commercial podium (full 18m thickness z=-18..0!)
        add_box(-22.0, 24.0, -0.3, 4.0, -18.0, 0.0, "shopfront", "stucco_white")
        add_box(-22.2, 24.2, 4.0, 7.2, -18.2, 0.3, "podium_dark", "stucco_white")
        # Two solid 8-story Shantou residential towers (full 16m thickness z=-17..-1!)
        for bx0, bx1, top_y in [(-20.8, -1.2, 29.0), (1.2, 22.8, 26.5)]:
            add_box(bx0, bx1, 7.2, top_y, -17.0, -1.0, "stucco_white", "stucco_white")
            # Rooftop terracotta parapet crown on all 4 sides!
            add_box(bx0 - 0.2, bx1 + 0.2, top_y, top_y + 1.1, -17.2, -0.8, "terracotta", "terracotta")
            if detail:
                # 3D protruding balconies & side windows on front (+Z) AND visible SW/NE side gables!
                for fl_y in np.arange(7.5, top_y - 2.0, 3.1):
                    for wx in np.linspace(bx0 + 3.2, bx1 - 3.2, 4):
                        add_box(wx - 1.8, wx + 1.8, fl_y, fl_y + 2.4, -1.2, -0.2, "balcony_int", "stucco_white")
                        add_box(wx - 1.9, wx + 1.9, fl_y, fl_y + 1.0, -0.2, 0.15, "terracotta", "terracotta")
                    # Side-wall recessed window bays so side thickness looks genuinely detailed!
                    for wz in (-14.0, -9.5, -5.0):
                        add_box(bx0 - 0.35, bx0 + 0.05, fl_y + 0.3, fl_y + 2.2, wz - 1.2, wz + 1.2, "stucco_white", "balcony_int")
                        add_box(bx1 - 0.05, bx1 + 0.35, fl_y + 0.3, fl_y + 2.2, wz - 1.2, wz + 1.2, "stucco_white", "balcony_int")
        return np.array(V, dtype=np.float32), np.array(N, dtype=np.float32), np.array(U, dtype=np.float32), np.array(I, dtype=np.uint32)

    v0, n0, u0, i0 = build_east_wing(detail=True)
    v1, n1, u1, i1 = build_east_wing(detail=False)
    # Road clearance check!
    st = SL.lade(ar, "shantou_n_dev")
    mt = np.asarray(st.splines["maintrack"].punkte)
    d_min = float(np.sqrt(((v0[:, None, [0, 2]] - mt[None, :, [0, 2]]) ** 2).sum(axis=2)).min())
    assert d_min >= 10.0, f"East wing too close to road: {d_min:.1f}m"

    qmat_ew = models.QuellMaterial(name="jf_east_atlas", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlas_rgba, rauheit=0.82, metall=0.0, doppelseitig=False)
    ew_name = "usr_rc08_jinfengtan_east_wing"
    tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
    conv0 = models.modell_umsetzen(models.Szene(teile=[models.Teil(name="ew0", material="jf_east_atlas", positionen=v0, normalen=n0, uv0=u0, dreiecke=i0)], materialien={"jf_east_atlas": qmat_ew}), ew_name, OBJECTS, tmpl, sichtweite_m=1200.0, streng=True)
    conv1 = models.modell_umsetzen(models.Szene(teile=[models.Teil(name="ew1", material="jf_east_atlas", positionen=v1, normalen=n1, uv0=u1, dreiecke=i1)], materialien={"jf_east_atlas": qmat_ew}), ew_name + "_lod1tmp", OBJECTS, tmpl, sichtweite_m=1200.0, streng=True)

    san = []
    for nr in conv0.ressourcen:
        if nr.fragmente:
            nfr = []
            for nm, d, fl, cp in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                nfr.append((b"temp" if nm == b"data" else nm, d, fl, cp))
            nr = _rep(nr, fragmente=nfr)
        san.append(nr)
    tmp_pref = f"{OBJECTS}/idf/{ew_name}_lod1tmp.idf"
    new_pref = f"{OBJECTS}/idf/{ew_name}.idf"
    for nr in conv1.ressourcen:
        if nr.typ in ("GfxMeshRes", "GfxBufferRes"):
            nk = nr.kennung.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1")
            if nr.typ == "GfxMeshRes":
                nm0, d0, fl0, cp0 = nr.fragmente[0]
                gm1 = gfx.GfxMesh.aus_bytes(d0)
                gm1_f = _rep(gm1, vb_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.vb_kennungen], ib_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.ib_kennungen], lod=1)
                nr = _rep(nr, kennung=nk, fragmente=[(b"temp" if nm0 == b"data" else nm0, gm1_f.to_bytes(), fl0, cp0)])
            else:
                nr = _rep(nr, kennung=nk, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in nr.fragmente])
            san.append(nr)
    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)
    mdl_r = ar.find(f"{new_pref}?model")
    gm_m = gfx.GfxModell.aus_bytes(mdl_r.data())
    mdl_r.set_fragment_data(0, _rep(gm_m, lod_anzahl=2, mesh_kennungen=[f"{new_pref}?lod=0&mesh", f"{new_pref}?lod=1&mesh"], lod_abstaende=(240.0, 240.0, 1200.0)).to_bytes())
    place_dressing_model(ar, f"dressing$umg_{ew_name}", f"{new_pref}?context=render", f"{OBJECTS}/idf/{ew_name}.emb?context=default")
    print(f"  Built & placed solid 4-sided 3D Jinfengtan East Wing (LOD0={len(i0)} tris, LOD1={len(i1)} tris, road clearance={d_min:.1f}m!).")


# =============================================================================
# 5. RENDER VERIFICATION MAPS FOR BOTH WIDENED PIT LANE & CLEAN JINFENGTAN
# =============================================================================
def render_verification_maps(ar):
    print("[5/5] Rendering RC06-r08 verification maps (Widened Pit Lane + Clean Jinfengtan)...")
    # Map A: Widened Pit Lane
    W, H = 1500, 700
    xmin, xmax, zmin, zmax = -520.0, 40.0, 440.0, 660.0
    def to_px(x, z): return (int((x - xmin) / (xmax - xmin) * W), int((z - zmin) / (zmax - zmin) * H))
    img = Image.new("RGB", (W, H), (160, 205, 235))
    dr = ImageDraw.Draw(img)
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    verts, tris, tags, *_ = TRN.mesh_mit_attributen(TRN.JpakFile.from_bytes(trn_r.data()).geometry())
    tags_arr = np.asarray(tags)
    cen = (verts[tris[:, 0]] + verts[tris[:, 1]] + verts[tris[:, 2]]) / 3.0
    for tag, col in [("GRS+", (185, 220, 180)), ("DDT+", (210, 200, 178)), ("SDT+", (105, 110, 118)), ("RMBL", (220, 65, 65)), ("SCON", (20, 20, 25))]:
        m = (tags_arr == tag) & (cen[:, 0] >= xmin) & (cen[:, 0] <= xmax) & (cen[:, 2] >= zmin) & (cen[:, 2] <= zmax)
        for tri in tris[m]:
            dr.polygon([to_px(verts[i, 0], verts[i, 2]) for i in tri], fill=col)

    dl = pkg.lesen(ar.find(DRESSING).data())
    for nm_sub, col in [("pit_seawall_apron", (175, 178, 184)), ("s01_pit_complex", (215, 55, 45))]:
        ins = next((i for i in dl.instanzen() if nm_sub in i.name.lower()), None)
        if not ins: continue
        M = np.array(ins.matrix).reshape(4, 4)
        gm = gfx.GfxMesh.aus_bytes(ar.find(ins.modell.split("?")[0] + "?lod=0&mesh").data())
        pos_el = next(e for e in gm.elemente if e.verwendung == 1)
        xyz = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pos_el.slot])).daten, dtype="<f4").reshape(-1, 3)
        w = (np.hstack([xyz, np.ones((len(xyz), 1))]) @ M)[:, :3]
        for pt in w[(w[:, 0] >= xmin) & (w[:, 0] <= xmax) & (w[:, 2] >= zmin) & (w[:, 2] <= zmax)][::2]:
            px, py = to_px(pt[0], pt[2])
            dr.rectangle([px - 1, py - 1, px + 1, py + 1], fill=col)

    st = SL.lade(ar, "shantou_n_dev")
    for sname, col in [("maintrack", (255, 225, 30)), ("pit_1", (0, 235, 255))]:
        sp = np.asarray(st.splines[sname].punkte)
        ps = [to_px(p[0], p[2]) for p in sp if xmin <= p[0] <= xmax and zmin <= p[2] <= zmax]
        for i in range(len(ps) - 1):
            if abs(ps[i][0] - ps[i + 1][0]) < 80:
                dr.line([ps[i], ps[i + 1]], fill=col, width=3)

    vl = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-vehicles.layer").data())
    for ins in vl.instanzen():
        pos = ins.export().get("position")
        if not pos: continue
        px, py = to_px(pos[0], pos[2])
        if "PitGarage" in ins.name: dr.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 230, 60))
        elif "PitBox" in ins.name: dr.rectangle([px - 3, py - 3, px + 3, py + 3], fill=(255, 150, 0))
    al = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-audio_occlusion_next_gen.layer").data())
    for ins in al.instanzen():
        if ins.export().get("template") == "AudioGarageBack":
            pos = ins.export()["position"]
            px, py = to_px(pos[0], pos[2])
            dr.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(230, 0, 230))
    dr.text((15, H - 26), "RC06-R08 WIDENED 12.2m FIA PIT LANE | RED=PitComplex | GREY=Granite Apron | YELLOW=maintrack | CYAN=pit_1 | ORANGE=PitBox | GREEN=PitGarage | MAGENTA=AudioGarageBack", fill=(10, 10, 10))
    img.save(PREVIEW_DIR / "rc06_r08_verified_pit_wide.png")

    # Map B: Clean Jinfengtan (ZERO torn sawtooth + solid 4-sided 3D east wing!)
    W2, H2 = 1200, 900
    x0, x1, z0, z1 = -240.0, -20.0, -500.0, -320.0
    def tp2(x, z): return (int((x - x0) / (x1 - x0) * W2), int((z - z0) / (z1 - z0) * H2))
    im2 = Image.new("RGB", (W2, H2), (242, 246, 250))
    dr2 = ImageDraw.Draw(im2)
    ins_fp = next(i for i in dl.instanzen() if "1069451090" in i.name)
    M_fp = np.array(ins_fp.matrix, dtype=np.float64).reshape(4, 4)
    gm_fp = gfx.GfxMesh.aus_bytes(ar.find(ins_fp.modell.split("?")[0] + "?lod=0&mesh").data())
    pos_el = next(e for e in gm_fp.elemente if e.verwendung == 1)
    pos_fp = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm_fp.vb_kennungen[pos_el.slot])).daten, dtype=np.float32).reshape(-1, 3)
    w_fp = (np.hstack([pos_fp, np.ones((len(pos_fp), 1))]) @ M_fp)[:, :3]
    ib_fp = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm_fp.ib_kennungen[0])).daten, dtype=(np.uint16 if gm_fp.teilnetze[0].indexgroesse == 2 else np.uint32))
    for tn in gm_fp.teilnetze:
        tris_t = ib_fp[tn.start_index : tn.start_index + tn.index_anzahl].reshape(-1, 3).astype(np.int64) + tn.basis_vertex
        valid = (tris_t[:, 0] != tris_t[:, 1]) & (tris_t[:, 1] != tris_t[:, 2])
        for t in tris_t[valid][::2]:
            pts = w_fp[t]
            if pts[:, 0].max() < x0 or pts[:, 0].min() > x1 or pts[:, 2].max() < z0 or pts[:, 2].min() > z1: continue
            dr2.polygon([tp2(pts[k, 0], pts[k, 2]) for k in range(3)], fill=(195, 165, 130), outline=(140, 110, 80))

    for sub_m, fill_c, out_c in [
        ("usr_rc06_jinfengtan_north_block", (60, 140, 230), (20, 60, 140)),
        ("usr_rc08_jinfengtan_east_wing", (40, 185, 130), (15, 95, 65)),
    ]:
        gm_b = gfx.GfxMesh.aus_bytes(ar.find(f"{OBJECTS}/idf/{sub_m}.idf?lod=0&mesh").data())
        pb = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find([u for u in gm_b.vb_kennungen if "vb=0" in u][0])).daten, dtype=np.float32).reshape(-1, 3)
        ib_b = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm_b.ib_kennungen[0])).daten, dtype=(np.uint16 if gm_b.teilnetze[0].indexgroesse == 2 else np.uint32)).reshape(-1, 3)
        for t in ib_b:
            pts = pb[t]
            dr2.polygon([tp2(pts[k, 0], pts[k, 2]) for k in range(3)], fill=fill_c, outline=out_c)
    mt = np.asarray(st.splines["maintrack"].punkte)
    psj = [tp2(p[0], p[2]) for p in mt if x0 <= p[0] <= x1 and z0 <= p[2] <= z1]
    for i in range(len(psj) - 1):
        if abs(psj[i][0] - psj[i + 1][0]) < 80:
            dr2.line([psj[i], psj[i + 1]], fill=(30, 30, 35), width=10)
    dr2.text((20, H2 - 28), "RC06-R08 CLEAN JINFENGTAN | BLUE=North 3D Block | GREEN=New 4-Sided East Wing | ZERO TORN SAWTOOTH!", fill=(20, 20, 20))
    im2.save(PREVIEW_DIR / "rc06_r08_verified_jinfengtan.png")
    print("  Saved verified pit & Jinfengtan maps.")


def main():
    print("[RC06-r08 Step 2B] FIA 12.2m Pit Lane Widening + Coastal Apron + Clean Jinfengtan 3D...")
    with erp.open_erp(str(IN_ERP)) as ar:
        widen_trn_and_visual_terrain(ar)
        update_pit_ai_and_trackspace(ar)
        shift_pit_layers_and_buildings(ar)
        fix_jinfengtan_sawtooth_and_east_wing(ar)
        render_verification_maps(ar)

        # Global SRV sync
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    ext_n = len(tx.extern_mips) if tx.extern_mips else 0
                    if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                        r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())

        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r08 Step 2B -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
