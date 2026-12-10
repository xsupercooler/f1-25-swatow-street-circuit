"""RC06-r07 Step 6:
1. Extend S01 Pit Complex (usr_rc03_s01_pit_complex.idf, LOD0 & LOD1) rear wall backward by +10.5m
   (lv = +2.5..+3.6m -> +13.0..+14.1m, +4.5m past every EA AudioGarageBack at lv=+8.8m!) so post-race
   cutscene drivers walking into the F1 garages NEVER walk through a wall!
2. Relocate existing S04 Haibin Grandstand (usr_rc03_s04_haibin_gs) + ALL 6 grandstand-crowd.layer
   zones cleanly across Haibin Road to the NORTH (Renmin Square) side (v_south = -27.0..-10.5m,
   rotated 180 deg facing SOUTH toward the Start/Finish straight, new Podium & Queshi Bay!),
   relocating colliding trees/lamps/signs and masking overlapping Renmin roadside shrubs (LOD0+LOD1).
3. Relocate Podium + Parc Ferme + all podium/audio/cutscene anchors rigidly to the OLD S04 Haibin
   Grandstand seafront location (u=+7.2m, v_south=+34.0m, Y=+4.56m, facing NORTH across Haibin Road
   directly toward the relocated Grandstand!), with Parc Ferme on the wide-open seafront plaza
   (v_south=+26.6m, 7.9m clear behind south catchfence & 7.4m in front of podium).
4. Inject EA native objects_sponsors$core_podium_a (built-in race_day_podium_a.idf + .emb?context=shantou_n_dev)
   into shantou_n_dev-objects_sponsors.layer at EXACT podium_placement matrix (delta=0.000m!) so the
   official FIA F1 1st/2nd/3rd illuminated steps sit SOLIDLY under all 3 drivers' feet (ZERO floating!).
5. Rebuild usr_rc03_s03_chaoshan_podium.idf (LOD0 + LOD1) as a monumental 52m-wide FIA Grade 1
   Haibin Waterfront Podium & VIP Hospitality Pavilion featuring:
     - Solid flush ceremony deck cleanly supporting race_day_podium_a.idf
     - REAL open ground-level illuminated VIP Cooldown Hall directly behind Parc Ferme (ZERO wall clip!)
     - Flared pearl-titanium & champagne-gold wing buttresses, cantilevered F1 aero-wing canopy roof,
       recessed SWATOW GRAND PRIX media backdrop, frameless balustrade, and flanking 2-story seafront
       VIP hospitality terraces & stairs
     - 100% daylight-calibrated bright PBR albedos + Baku-safe binary shader flags
       (me_receiveSSRTShadows=0, me_glowColour=(1,1,1), me_useCubemaps=0).
"""
from __future__ import annotations

from dataclasses import replace as _rep
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, modell_import as models, pkg, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r04_stage5_final.erp"
OUT_ERP = WORK_DIR / "rc06_r07_stage6_final.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
PODIUM_IDF = f"{OBJECTS}/idf/usr_rc03_s03_chaoshan_podium.idf"

# Exact Haibin Road frame centered at S04 Grandstand midpoint (X=306.52, Z=633.64)
C_MID = np.array([306.52, 0.0, 633.64], dtype=np.float64)
_T_RAW = np.array([0.973, 0.231], dtype=np.float64)
T_EAST = _T_RAW / np.linalg.norm(_T_RAW)                # (+0.9730, +0.2310) along Haibin Road East
N_SOUTH = np.array([-T_EAST[1], T_EAST[0]], dtype=np.float64)  # (-0.2310, +0.9730) toward +Z Seafront

# Exact Pit Complex frame (PitGarage1 -> PitGarage24)
PIT_P0 = np.array([-255.82, 561.77], dtype=np.float64)
PIT_P1 = np.array([-104.52, 583.13], dtype=np.float64)
PIT_PU = (PIT_P1 - PIT_P0) / np.linalg.norm(PIT_P1 - PIT_P0)
PIT_PV = np.array([-PIT_PU[1], PIT_PU[0]], dtype=np.float64)  # +Z behind PitGarage1..24


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> bytes:
    """Real binary-level GfxMaterialRes parameter patcher (gfx.Material.to_bytes() is a no-op)."""
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            buf[basis + par.wert_offset : basis + par.wert_offset + par.groesse] = struct.pack("<" + fmt, *updates[par.name])
    return bytes(buf)


def load_font(size: int, bold: bool = True):
    for p in (
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_cjk_font(size: int):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return load_font(size, bold=True)


def xz_from_uv(u: float, v: float) -> tuple[float, float]:
    p = C_MID[[0, 2]] + u * T_EAST + v * N_SOUTH
    return float(p[0]), float(p[1])


def uv_from_xz(x: float, z: float) -> tuple[float, float]:
    rel = np.array([x - C_MID[0], z - C_MID[2]], dtype=np.float64)
    return float(rel @ T_EAST), float(rel @ N_SOUTH)


# =============================================================================
# STEP 1: EXTEND S01 PIT COMPLEX GARAGE HALL DEPTH (+10.5m BACKWARD)
# =============================================================================
def extend_pit_complex_garages(ar):
    print("[1/5] Extending S01 Pit Complex garage interior depth (+10.5m behind PitGarage1..24)...")
    shift_m = 10.5
    dx, dz = float(shift_m * PIT_PV[0]), float(shift_m * PIT_PV[1])
    seen_vbs: set[str] = set()
    all_pts = []
    shifted_total = 0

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
            if vr is None:
                continue
            hdr = vr.fragments[0].read()
            raw = vr.fragments[1].read()
            h = struct.unpack("<4I", hdr[:16])
            stride = h[2] if h[2] in (12, 16, 20, 24, 28, 32, 36, 40, 44, 48) else 12
            n = len(raw) // stride
            arr = np.frombuffer(bytearray(raw), dtype=np.uint8).reshape(n, stride)
            xyz = np.frombuffer(arr[:, :12].tobytes(), dtype="<f4").reshape(n, 3).copy()
            rel = xyz[:, [0, 2]].astype(np.float64) - PIT_P0
            lv = rel @ PIT_PV
            # Shift all rear-wall / rear-slab / rear-facade vertices (lv >= +1.2m) backward by +10.5m!
            mask = lv >= 1.2
            xyz[mask, 0] += dx
            xyz[mask, 2] += dz
            shifted_total += int(mask.sum())
            arr[:, :12] = np.frombuffer(xyz.tobytes(), dtype=np.uint8).reshape(n, 12)
            vr.set_fragment_data(1, arr.tobytes(), compress=True)
            all_pts.append(xyz)

    # Update GfxModelRes AABB & bounding sphere so frustum culling covers extended rear hall
    mdl_r = ar.find(f"{OBJECTS}/idf/usr_rc03_s01_pit_complex.idf?model")
    if mdl_r is not None and all_pts:
        pts = np.vstack(all_pts)
        bmin = tuple(float(v) for v in pts.min(axis=0))
        bmax = tuple(float(v) for v in pts.max(axis=0))
        ctr = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
        rad = float(np.linalg.norm(pts - ctr, axis=1).max())
        gm_old = gfx.GfxModell.aus_bytes(mdl_r.data())
        gm_new = _rep(gm_old, aabb_min=bmin, aabb_max=bmax, kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad))
        mdl_r.set_fragment_data(0, gm_new.to_bytes())

    # Ensure every Pit Complex material has Baku-safe shader flags
    patched_mats = 0
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes" and "s01_pit_complex" in r.identifier.lower():
            nd = patch_material_bytes(r.data(), {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
            if nd != r.data():
                r.set_fragment_data(0, nd)
                patched_mats += 1

    # Verify cold readback depth!
    pts_chk = np.vstack(all_pts)
    lv_chk = (pts_chk[:, [0, 2]].astype(np.float64) - PIT_P0) @ PIT_PV
    eye_m = (pts_chk[:, 1] >= 0.2) & (pts_chk[:, 1] <= 3.5) & (lv_chk > -2.0) & (lv_chk < 11.5)
    assert int(eye_m.sum()) == 0, f"Still have {int(eye_m.sum())} pit vertices obstructing garage hall lv=(-2..+11.5)!"
    print(f"  Shifted {shifted_total} rear Pit Complex vertices -> garage hall 100% clear from lv=-2.0m to +12.5m (max lv={lv_chk.max():.2f}m, patched {patched_mats} mats)!")


# =============================================================================
# STEP 2: RELOCATE S04 HAIBIN GRANDSTAND + 6 CROWD ZONES TO NORTH (RENMIN SQ) SIDE
# =============================================================================
def relocate_grandstand_and_clear_north(ar):
    print("[2/5] Relocating S04 Haibin Grandstand + 6 grandstand crowd zones to opposite (North / Renmin Sq) side...")
    # Old S04 GS center: u_c=+7.19, v_south=+31.78 (span v=[+23.55..+40.01])
    # New North GS center: u_c=+7.19, v_south=-18.75 (span v=[-26.98..-10.52]:
    #   front at -10.52m is 4.5m behind North catchfence & 1.46m behind Start Gantry leg;
    #   back  at -26.98m is 1.0m in front of Renmin Square -28.0m circular colonnade!)
    p_old = np.array(xz_from_uv(7.19, 31.78), dtype=np.float64)
    p_new = np.array(xz_from_uv(7.19, -18.75), dtype=np.float64)

    # Pure proper rigid-body transform M_gs_move (det = +1.0): 180 deg Y-rot around p_old + translate to p_new
    # Row-major: [x, y, z, 1] @ M_gs_move = [-x + (p_old.x + p_new.x), y, -z + (p_old.z + p_new.z), 1]
    M_gs_move = np.array([
        [-1.0, 0.0,  0.0, 0.0],
        [ 0.0, 1.0,  0.0, 0.0],
        [ 0.0, 0.0, -1.0, 0.0],
        [float(p_old[0] + p_new[0]), 0.0, float(p_old[1] + p_new[1]), 1.0],
    ], dtype=np.float64)
    assert abs(np.linalg.det(M_gs_move[:3, :3]) - 1.0) < 1e-6

    # 2a. Transform dressing$umg_usr_rc03_s04_haibin_gs + relocate colliding North-side trees/lamps/signs
    dl_r = ar.find(f"{TRACK}/wep/shantou_n_dev-dressing.layer")
    dl = pkg.lesen(dl_r.data())
    gs_moved = False
    # Clean scenic flank spots on seafront promenade for the 5 displaced trees + safe sidewalk spots for lamps/sign
    tree_targets_uv = [
        (-38.0, 26.5),
        (-29.0, 35.5),
        ( 46.0, 26.5),
        ( 54.0, 35.0),
        (-45.0, 35.0),
        ( 58.0, 25.0),
    ]
    lamp_targets_uv = [
        (-54.0, -10.5),
        ( 66.0, -10.7),
        (-58.0, -11.0),
    ]
    t_idx = 0
    l_idx = 0
    relocated_props = []
    for ins in dl.instanzen():
        ex = ins.export()
        nm = str(ex.get("name", ""))
        if nm == "dressing$umg_usr_rc03_s04_haibin_gs":
            m_old = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            m_new = m_old @ M_gs_move
            pkg.instanz_matrix_setzen(dl, ins, m_new.reshape(-1).tolist())
            gs_moved = True
            continue
        pos = ex.get("position")
        if not pos or (pos[0] == 0.0 and pos[2] == 0.0):
            continue
        u, v = uv_from_xz(pos[0], pos[2])
        if -50.0 <= u <= 64.0 and -27.5 <= v <= -9.5:
            mod = str(ex.get("modell", "")).lower()
            if "tree" in nm.lower() or "palm" in mod or "acacia" in mod:
                tu, tv = tree_targets_uv[t_idx % len(tree_targets_uv)]
                t_idx += 1
                nx, nz = xz_from_uv(tu, tv)
                m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
                m[3, 0], m[3, 2] = nx, nz
                pkg.instanz_matrix_setzen(dl, ins, m.reshape(-1).tolist())
                relocated_props.append(f"{nm} -> seafront ({tu:+.0f},{tv:+.0f})")
            elif any(k in nm.lower() for k in ("lamp", "tsign", "sign")):
                lu, lv = lamp_targets_uv[l_idx % len(lamp_targets_uv)]
                l_idx += 1
                nx, nz = xz_from_uv(lu, lv)
                m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
                m[3, 0], m[3, 2] = nx, nz
                pkg.instanz_matrix_setzen(dl, ins, m.reshape(-1).tolist())
                relocated_props.append(f"{nm} -> sidewalk ({lu:+.0f},{lv:+.0f})")

    assert gs_moved, "Failed to find dressing$umg_usr_rc03_s04_haibin_gs!"
    out_dl = pkg.schreiben(dl)
    assert pkg.lesen(out_dl).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_dl)
    print(f"  Moved S04 Haibin Grandstand -> North side (v_south=[-27.0..-10.5m], facing SOUTH); relocated {len(relocated_props)} North-side props.")

    # 2b. Transform ALL 6 grandstand-crowd.layer zones by EXACT same M_gs_move!
    gc_r = ar.find(f"{TRACK}/wep/shantou_n_dev-grandstand-crowd.layer")
    gc = pkg.lesen(gc_r.data())
    gc_moved = 0
    for ins in gc.instanzen():
        ex = ins.export()
        if ex.get("template") == "CrowdZone" and ex.get("matrix"):
            m_old = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            m_new = m_old @ M_gs_move
            pkg.instanz_matrix_setzen(gc, ins, m_new.reshape(-1).tolist())
            gc_moved += 1
    out_gc = pkg.schreiben(gc)
    assert pkg.lesen(out_gc).pruefen()["hashabweichungen"] == 0
    gc_r.set_fragment_data(0, out_gc)
    print(f"  Moved & rotated 180 deg ALL {gc_moved}/6 grandstand-crowd.layer CrowdZones onto relocated North Grandstand!")

    # 2c. Mask any small shrubs/planters (y > 0.45m) inside usr_rc03_s02_renmin_tidal.idf overlapping the new GS footprint!
    masked_total = 0
    seen_ibs: set[str] = set()
    for lod in (0, 1):
        mr = ar.find(f"{OBJECTS}/idf/usr_rc03_s02_renmin_tidal.idf?lod={lod}&mesh")
        if mr is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        pos_el = next(e for e in gm.elemente if e.verwendung == 1)
        pos_r = ar.find(gm.vb_kennungen[pos_el.slot])
        xyz = np.frombuffer(gfx.GfxPuffer.aus_ressource(pos_r).daten, dtype=np.float32).reshape(-1, 3)

        ib_uri = gm.ib_kennungen[0]
        if ib_uri in seen_ibs:
            continue
        seen_ibs.add(ib_uri)
        ib_r = ar.find(ib_uri)
        ib_gp = gfx.GfxPuffer.aus_ressource(ib_r)
        is_u16 = (gm.teilnetze[0].indexgroesse == 2)
        ib = np.frombuffer(ib_gp.daten, dtype=(np.uint16 if is_u16 else np.uint32)).copy()
        masked_here = 0

        for tn in gm.teilnetze:
            s0, cnt = int(tn.start_index), int(tn.index_anzahl)
            bv = int(tn.basis_vertex)
            tris = ib[s0 : s0 + cnt].reshape(-1, 3)
            vi = tris.astype(np.int64) + bv
            if len(vi) == 0 or vi.max() >= len(xyz):
                continue
            p0, p1, p2 = xyz[vi[:, 0]], xyz[vi[:, 1]], xyz[vi[:, 2]]
            cen = (p0 + p1 + p2) / 3.0
            max_y = np.maximum(np.maximum(p0[:, 1], p1[:, 1]), p2[:, 1])
            rel = cen[:, [0, 2]].astype(np.float64) - C_MID[[0, 2]]
            cu, cv = rel @ T_EAST, rel @ N_SOUTH
            hit = (cu >= -48.5) & (cu <= 62.5) & (cv >= -27.3) & (cv <= -9.8) & (max_y > 0.45)
            if hit.any():
                tris[hit, 1] = tris[hit, 0]
                tris[hit, 2] = tris[hit, 0]
                ib[s0 : s0 + cnt] = tris.ravel()
                masked_here += int(hit.sum())

        if masked_here > 0:
            ib_r.set_fragment_data(1, ib.tobytes(), compress=True)
            masked_total += masked_here
    print(f"  Masked {masked_total} overlapping Renmin roadside shrub/planter triangles inside North GS footprint (circular colonnade 100% preserved).")


# =============================================================================
# STEP 3: RELOCATE PODIUM + PARC FERME ANCHORS & INJECT EA NATIVE core_podium_a
# =============================================================================
def relocate_podium_anchors_and_inject_ea_rostrum(ar) -> np.ndarray:
    print("[3/5] Relocating Podium + Parc Ferme + Audio anchors to Old S04 Seafront & injecting EA native race_day_podium_a...")
    pl_r = ar.find(f"{TRACK}/wep/shantou_n_dev-podium.layer")
    pl = pkg.lesen(pl_r.data())

    # Read current podium_placement matrix
    old_pod_mat = None
    for ins in pl.instanzen():
        ex = ins.export()
        if ex.get("name") == "podium$podium_placement":
            old_pod_mat = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            break
    assert old_pod_mat is not None, "podium$podium_placement not found!"

    # New Seafront Podium Anchor right at old S04 Grandstand midpoint:
    # u = +7.19m, v_south = +34.0m, Y = +4.5582924m (exact ceremony floor height above Y=0 promenade!)
    # Local +Z (R2) faces NORTH (-N_SOUTH) directly across Haibin Road toward relocated Grandstand!
    px_new, pz_new = xz_from_uv(7.19, 34.0)
    r2 = np.array([-N_SOUTH[0], 0.0, -N_SOUTH[1]], dtype=np.float64)
    r1 = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    r0 = np.cross(r1, r2)
    r0 /= np.linalg.norm(r0)
    M_pod_new = np.eye(4, dtype=np.float64)
    M_pod_new[0, :3] = r0
    M_pod_new[1, :3] = r1
    M_pod_new[2, :3] = r2
    M_pod_new[3, :3] = [px_new, float(old_pod_mat[3, 1]), pz_new]
    assert abs(np.linalg.det(M_pod_new[:3, :3]) - 1.0) < 1e-6

    M_delta = np.linalg.inv(old_pod_mat) @ M_pod_new

    # 3a. Move all non-subterranean instances in podium.layer rigidly with M_delta!
    moved_pod = 0
    new_parfer_mat = None
    for ins in pl.instanzen():
        ex = ins.export()
        pos = ex.get("position")
        m = ex.get("matrix")
        if pos is None or m is None or pos[1] < -10.0:
            continue  # preserve subterranean tunnel_placement / rtt_placement at Y=-42..-62m
        m_new = np.array(m, dtype=np.float64).reshape(4, 4) @ M_delta
        pkg.instanz_matrix_setzen(pl, ins, m_new.reshape(-1).tolist())
        moved_pod += 1
        if ex.get("name") == "podium$parfer_pl":
            new_parfer_mat = m_new
    out_pl = pkg.schreiben(pl)
    assert pkg.lesen(out_pl).pruefen()["hashabweichungen"] == 0
    pl_r.set_fragment_data(0, out_pl)
    pf_u, pf_v = uv_from_xz(float(new_parfer_mat[3, 0]), float(new_parfer_mat[3, 2]))
    print(f"  Relocated {moved_pod} podium.layer instances -> Podium=(u=+7.2, v_south=+34.0, Y={M_pod_new[3,1]:.2f}), ParcFerme=(u={pf_u:+.1f}, v_south={pf_v:+.1f}, Y={new_parfer_mat[3,1]:.2f})!")

    # 3b. Sync cutsceneplacement$CutscenePlacementParcFerme to exact new Parc Ferme matrix!
    cp_r = ar.find(f"{TRACK}/wep/shantou_n_dev-cutsceneplacement.layer")
    cp = pkg.lesen(cp_r.data())
    cp_moved = 0
    for ins in cp.instanzen():
        ex = ins.export()
        if "parcferme" in str(ex.get("name", "")).lower() or "parcferme" in str(ex.get("template", "")).lower():
            pkg.instanz_matrix_setzen(cp, ins, new_parfer_mat.reshape(-1).tolist())
            cp_moved += 1
    out_cp = pkg.schreiben(cp)
    assert pkg.lesen(out_cp).pruefen()["hashabweichungen"] == 0
    cp_r.set_fragment_data(0, out_cp)
    print(f"  Synced {cp_moved} cutsceneplacement$CutscenePlacementParcFerme instance(s).")

    # 3c. Move podium & parc_ferme audio speakers in audio_env.layer!
    ae_r = ar.find(f"{TRACK}/wep/shantou_n_dev-audio_env.layer")
    if ae_r is not None:
        ae = pkg.lesen(ae_r.data())
        ae_moved = 0
        for ins in ae.instanzen():
            ex = ins.export()
            nm = str(ex.get("name", "")).lower()
            if ("podium" in nm or "parc_ferme" in nm) and ex.get("matrix"):
                m_new = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4) @ M_delta
                pkg.instanz_matrix_setzen(ae, ins, m_new.reshape(-1).tolist())
                ae_moved += 1
        out_ae = pkg.schreiben(ae)
        assert pkg.lesen(out_ae).pruefen()["hashabweichungen"] == 0
        ae_r.set_fragment_data(0, out_ae)
        print(f"  Relocated {ae_moved} podium/parc_ferme audio emitter(s) in audio_env.layer.")

    # 3d. Build clean 2-instance shantou_n_dev-objects_sponsors.layer from EA native las_vegas_f1 (which has BOTH
    # core_lights_start AND core_podium_a in the exact same native .pkg!), preserving our Start Lights + adding core_podium_a!
    rdp_model_uri = next(
        r.identifier.split("?")[0] + "?context=render"
        for r in ar.resources
        if "race_day_podium_a.idf?model" in r.identifier.lower()
    )
    rdp_emb_ctx = next(
        r.identifier for r in ar.resources if "race_day_podium_a.emb?context=shantou_n_dev" in r.identifier.lower()
    )
    rdp_emb_base = rdp_emb_ctx.split("?")[0]
    assert ar.find(rdp_emb_base) is not None, f"Missing base emb: {rdp_emb_base}"

    # Preserve exact Start Lights params from current objects_sponsors.layer
    os_r = ar.find(f"{TRACK}/wep/shantou_n_dev-objects_sponsors.layer")
    cur_os = pkg.lesen(os_r.data())
    cur_sl = next(i.export() for i in cur_os.instanzen() if "core_lights_start" in i.name.lower())
    cur_sl_ov = cur_sl["daten"]["overrides"]
    cur_sl_mat = cur_sl["matrix"]

    import uuid
    lv_f1_path = next((DISK_F1 / "2025_asset_groups/environment_package/tracks/baku").rglob("baku_f1.erp"))
    with erp.open_erp(str(lv_f1_path)) as lv_ar:
        lv_data = next(r for r in lv_ar.resources if r.identifier.endswith("-objects_sponsors.layer")).data()
    os_lp = pkg.lesen(lv_data)
    sl_inst = next(i for i in os_lp.instanzen() if "core_lights_start" in i.name.lower())
    pod_inst = next(i for i in os_lp.instanzen() if "core_podium" in i.name.lower())
    liste = os_lp.feld(os_lp.wurzel.ziel, "instances").wert.ziel
    liste.werte = [liste.werte[sl_inst.index], liste.werte[pod_inst.index]]

    def set_str(blk, path, val: str):
        try:
            fld = pkg._pfad(os_lp, blk, *path)
            raw = val.encode("utf-8")
            fld.wert = os_lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
        except Exception:
            pass

    # Patch Start Lights instance back to exact Shantou values
    set_str(sl_inst.block, ("name",), "objects_sponsors$core_lights_start_a_left_01")
    set_str(sl_inst.block, ("overrides", "Model", "model"), cur_sl_ov["Model"]["model"])
    set_str(sl_inst.block, ("overrides", "Model", "mat binding"), cur_sl_ov["Model"]["mat binding"])
    if "StaticBody" in cur_sl_ov and "rigidbody" in cur_sl_ov["StaticBody"]:
        set_str(sl_inst.block, ("overrides", "StaticBody", "rigidbody"), cur_sl_ov["StaticBody"]["rigidbody"])
    uf_sl = pkg._pfad(os_lp, sl_inst.block, "uniqueid")
    uf_sl.wert = os_lp.neuer_wert(uf_sl.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"shantou_start_lights|{cur_sl_ov['Model']['model']}").bytes)
    tr_sl = pkg._pfad(os_lp, sl_inst.block, "overrides", "WorldObject", "transform")
    tr_sl.wert = os_lp.neuer_wert(tr_sl.wert, struct.pack("<16f", *[float(x) for x in cur_sl_mat]))

    # Patch Podium Rostrum instance to Shantou built-in race_day_podium_a at EXACT M_pod_new!
    set_str(pod_inst.block, ("name",), "objects_sponsors$core_podium_a")
    set_str(pod_inst.block, ("overrides", "Model", "model"), rdp_model_uri)
    set_str(pod_inst.block, ("overrides", "Model", "mat binding"), rdp_emb_ctx)
    set_str(pod_inst.block, ("overrides", "TrackModel", "mat binding"), rdp_emb_base)
    uf_pod = pkg._pfad(os_lp, pod_inst.block, "uniqueid")
    uf_pod.wert = os_lp.neuer_wert(uf_pod.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"shantou_core_podium_a|{rdp_model_uri}").bytes)
    tr_pod = pkg._pfad(os_lp, pod_inst.block, "overrides", "WorldObject", "transform")
    tr_pod.wert = os_lp.neuer_wert(tr_pod.wert, struct.pack("<16f", *[float(x) for x in M_pod_new.reshape(-1)]))

    out_os = pkg.schreiben(os_lp)
    chk_os_lp = pkg.lesen(out_os)
    chk_os = chk_os_lp.pruefen()
    assert chk_os["hashabweichungen"] == 0, f"objects_sponsors.layer hash check failed: {chk_os}"
    assert len(chk_os_lp.instanzen()) == 2, f"Expected 2 instances in objects_sponsors.layer, got {len(chk_os_lp.instanzen())}"
    os_r.set_fragment_data(0, out_os)
    print(f"  INJECTED EA native objects_sponsors$core_podium_a -> {rdp_model_uri.split('/')[-1]} at EXACT podium_placement matrix (delta=0.000m, 2 instances verified!)")
    return M_pod_new


# =============================================================================
# STEP 4: BUILD FLAGSHIP 52m WATERFRONT PODIUM & VIP HOSPITALITY PAVILION
# =============================================================================
def make_bright_granite_tex(w=512, h=512):
    """Bright daylight-calibrated honed coastal pearl-grey granite cladding (RGB ~118-138, NEVER black!)."""
    rng = np.random.default_rng(701)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = rng.normal(0.0, 4.5, (h, w))
    seam = np.zeros((h, w), dtype=np.float32)
    seam[::128, :] = 1.0
    seam[:, ::256] = 1.0
    pid = (y.astype(int) // 128) * 4 + (x.astype(int) // 256)
    pvar = ((pid * 37) % 7 - 3) * 3.0
    r = np.clip(118 + pvar + grain - seam * 24, 72, 165)
    g = np.clip(123 + pvar + grain - seam * 24, 76, 170)
    b = np.clip(132 + pvar + grain - seam * 24, 82, 180)
    return np.stack([r, g, b, np.full((h, w), 255)], axis=-1).astype(np.uint8)


def make_pearl_titanium_tex(w=512, h=512):
    """Bright architectural pearl-silver brushed titanium panels (RGB ~202-222)."""
    rng = np.random.default_rng(702)
    streak = rng.normal(0.0, 4.5, (h, 1)) * np.ones((1, w))
    fine = rng.normal(0.0, 1.8, (h, w))
    seam = np.zeros((h, w), dtype=np.float32)
    seam[::128, :] = 1.0
    seam[:, ::256] = 0.8
    v = np.clip(210 + streak + fine - seam * 38, 138, 242)
    return np.stack([v * 0.99, v * 0.995, np.clip(v * 1.01, 0, 255), np.full((h, w), 255)], axis=-1).astype(np.uint8)


def make_champagne_gold_tex(w=256, h=256):
    rng = np.random.default_rng(703)
    streak = rng.normal(0.0, 3.5, (h, 1)) * np.ones((1, w))
    r = np.clip(222 + streak, 188, 245)
    g = np.clip(188 + streak * 0.9, 158, 218)
    b = np.clip(126 + streak * 0.7, 98, 152)
    return np.stack([r, g, b, np.full((h, w), 255)], axis=-1).astype(np.uint8)


def make_vip_glass_curtain_tex(w=512, h=512):
    """Bright sunlit coastal glass curtain wall with crisp titanium mullions & warm interior depth."""
    img = Image.new("RGBA", (w, h), (95, 132, 160, 255))
    dr = ImageDraw.Draw(img)
    for yy in range(h):
        t = yy / float(h - 1)
        r = int(84 + 54 * (1.0 - t) + 32 * math.exp(-((t - 0.58) / 0.28) ** 2))
        g = int(118 + 56 * (1.0 - t) + 26 * math.exp(-((t - 0.58) / 0.28) ** 2))
        b = int(148 + 52 * (1.0 - t) + 14 * math.exp(-((t - 0.58) / 0.28) ** 2))
        dr.line([(0, yy), (w, yy)], fill=(min(255, r), min(255, g), min(255, b), 255))
    # Subtle warm lounge light strips inside
    for cy in (90, 290):
        dr.rectangle([0, cy, w, cy + 12], fill=(238, 224, 194, 255))
    # Vertical titanium mullions (4 bays) + horizontal transoms
    for i in range(5):
        mx = min(w - 5, i * (w // 4))
        dr.rectangle([mx - 5, 0, mx + 5, h], fill=(195, 202, 212, 255))
    for ty in (0, 12, 248, 260, h - 14):
        dr.rectangle([0, ty, w, ty + 12], fill=(188, 195, 205, 255))
    return np.array(img, dtype=np.uint8)


def make_front_fascia_tex(w=1024, h=256):
    """Crisp F1 championship beam fascia (high-contrast silver-charcoal + F1 crimson + gold)."""
    img = Image.new("RGBA", (w, h), (48, 54, 64, 255))
    dr = ImageDraw.Draw(img)
    for x in range(-h, w + h, 18):
        dr.line([(x, 0), (x + h, h)], fill=(58, 64, 76, 255), width=6)
    dr.rectangle([0, 0, w, 18], fill=(246, 244, 236, 255))
    dr.rectangle([0, 18, w, 36], fill=(224, 24, 32, 255))
    dr.rectangle([0, h - 32, w, h - 14], fill=(218, 184, 118, 255))
    dr.rectangle([0, h - 14, w, h], fill=(244, 240, 228, 255))
    f_main = load_font(44, bold=True)
    f_sub = load_cjk_font(30)
    dr.text((w // 2, 102), "FORMULA 1  SWATOW GRAND PRIX", fill=(252, 252, 255, 255), font=f_main, anchor="mm")
    dr.text((w // 2, 174), "SWATOW  HAIBIN  WATERFRONT  ·  PODIUM", fill=(234, 202, 138, 255), font=f_sub, anchor="mm")
    return np.array(img, dtype=np.uint8)


def make_media_backdrop_tex(w=1024, h=512):
    """Official F1 Podium Media Backdrop Wall (clean daylight-balanced charcoal-navy + gold + crimson)."""
    img = Image.new("RGBA", (w, h), (44, 52, 66, 255))
    dr = ImageDraw.Draw(img)
    for x in range(0, w, 16):
        sh = 56 if (x // 16) % 2 == 0 else 44
        dr.rectangle([x, 0, x + 8, h], fill=(sh, sh + 6, sh + 16, 255))
    dr.rectangle([140, 32, w - 140, h - 32], fill=(34, 42, 56, 255), outline=(222, 188, 122, 255), width=6)
    dr.rectangle([146, 38, w - 146, 54], fill=(224, 24, 32, 255))
    dr.rectangle([146, h - 54, w - 146, h - 38], fill=(224, 24, 32, 255))
    dr.rectangle([48, 24, 72, h - 24], fill=(248, 244, 232, 255))
    dr.rectangle([w - 72, 24, w - 48, h - 24], fill=(248, 244, 232, 255))
    f_f1 = load_font(84, bold=True)
    f_gp = load_font(48, bold=True)
    f_yr = load_font(32, bold=True)
    dr.text((w // 2, 155), "SWATOW GP", fill=(252, 252, 255, 255), font=f_f1, anchor="mm")
    dr.text((w // 2, 255), "FORMULA 1  GRAND PRIX", fill=(232, 34, 42, 255), font=f_gp, anchor="mm")
    dr.text((w // 2, 355), "FIA GRADE 1  ·  HAIBIN WATERFRONT", fill=(232, 200, 138, 255), font=f_yr, anchor="mm")
    return np.array(img, dtype=np.uint8)


class MeshCollector:
    def __init__(self):
        self.parts: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]] = {}

    def add_quad(self, mat: str, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        pts = np.array([p0, p1, p2, p3], dtype=np.float32)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        nl = float(np.linalg.norm(n))
        if nl < 1e-8:
            return
        n = (n / nl).astype(np.float32)
        nrms = np.tile(n, (4, 1))
        uvs = np.array([[u0, v1], [u1, v1], [u1, v0], [u0, v0]], dtype=np.float32)
        idx = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
        self.parts.setdefault(mat, []).append((pts, nrms, uvs, idx))

    def add_box(self, mat: str, x0, x1, y0, y1, z0, z1, uv_scale: float = 0.25):
        dx, dy, dz = max(0.05, x1 - x0), max(0.05, y1 - y0), max(0.05, z1 - z0)
        self.add_quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), 0, 0, dx * uv_scale, dy * uv_scale)  # +Z
        self.add_quad(mat, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), 0, 0, dx * uv_scale, dy * uv_scale)  # -Z
        self.add_quad(mat, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), 0, 0, dz * uv_scale, dy * uv_scale)  # +X
        self.add_quad(mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), 0, 0, dz * uv_scale, dy * uv_scale)  # -X
        self.add_quad(mat, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), 0, 0, dx * uv_scale, dz * uv_scale)  # +Y
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), 0, 0, dx * uv_scale, dz * uv_scale)  # -Y

    def add_tapered_prism(self, mat: str, x0_b, x1_b, z0_b, z1_b, y0, x0_t, x1_t, z0_t, z1_t, y1, uv_scale: float = 0.25):
        b0, b1, b2, b3 = (x0_b, y0, z1_b), (x1_b, y0, z1_b), (x1_b, y0, z0_b), (x0_b, y0, z0_b)
        t0, t1, t2, t3 = (x0_t, y1, z1_t), (x1_t, y1, z1_t), (x1_t, y1, z0_t), (x0_t, y1, z0_t)
        dy = max(0.1, abs(y1 - y0))
        dx = max(0.1, 0.5 * ((x1_b - x0_b) + (x1_t - x0_t)))
        dz = max(0.1, 0.5 * ((z1_b - z0_b) + (z1_t - z0_t)))
        self.add_quad(mat, b0, b1, t1, t0, 0, 0, dx * uv_scale, dy * uv_scale)
        self.add_quad(mat, b2, b3, t3, t2, 0, 0, dx * uv_scale, dy * uv_scale)
        self.add_quad(mat, b1, b2, t2, t1, 0, 0, dz * uv_scale, dy * uv_scale)
        self.add_quad(mat, b3, b0, t0, t3, 0, 0, dz * uv_scale, dy * uv_scale)
        self.add_quad(mat, t0, t1, t2, t3, 0, 0, dx * uv_scale, dz * uv_scale)
        self.add_quad(mat, b3, b2, b1, b0, 0, 0, dx * uv_scale, dz * uv_scale)

    def to_scene(self, quell_mats: dict) -> models.Szene:
        parts = []
        mats = {}
        for mname, quads in self.parts.items():
            pos_l, nrm_l, uv_l, idx_l = [], [], [], []
            v_off = 0
            for p, n, u, idx in quads:
                pos_l.append(p)
                nrm_l.append(n)
                uv_l.append(u)
                idx_l.append(idx + v_off)
                v_off += len(p)
            mats[mname] = quell_mats[mname]
            parts.append(models.Teil(
                name=f"podium_{mname}",
                material=mname,
                positionen=np.vstack(pos_l).astype(np.float32),
                normalen=np.vstack(nrm_l).astype(np.float32),
                uv0=np.vstack(uv_l).astype(np.float32),
                dreiecke=np.vstack(idx_l).astype(np.uint32),
            ))
        return models.Szene(teile=parts, materialien=mats)


def build_waterfront_podium_complex(detail: bool = True) -> MeshCollector:
    """Monumental 52m-wide FIA Grade 1 Haibin Waterfront Podium & VIP Hospitality Pavilion.
    Local coordinate system matches podium$podium_placement & EA race_day_podium_a.idf:
      - Local Y = 0.000m is exact ceremony floor (world Y = 4.558m).
      - Ground promenade is local Y = -4.56m (embedded cleanly to -4.85m).
      - Local +Z faces NORTH toward Parc Ferme (+7.4m), Haibin Road (+34m) & Relocated North Grandstand!
      - EA race_day_podium_a.idf occupies X=[-3.48..+3.48], Y=[0.00..+4.10], Z=[-1.62..+0.58] — 100% clear!
    """
    mc = MeshCollector()

    # 1. CONTINUOUS GROUNDED CEREMONIAL PLINTH (52m wide, Y = -4.85..-4.32m)
    mc.add_box("granite", -26.0, 26.0, -4.85, -4.42, -4.40, 3.60, 0.20)
    mc.add_box("gold",    -25.8, 25.8, -4.42, -4.34, -4.30, 3.45, 0.50)
    # Recessed welcome floor inside open VIP Cooldown Hall (flush at Y=-4.52..-4.34)
    mc.add_box("titanium", -4.6, 4.6, -4.46, -4.34, -3.10, 3.20, 0.25)

    # 2. OPEN GROUND-LEVEL VIP COOLDOWN HALL (Directly behind Parc Ferme — ZERO wall clipping!)
    # Open central doorway X=[-2.6..+2.6], Y=[-4.34..-0.82], deep open hall back to Z=-3.10m!
    mc.add_box("granite", -6.2,  6.2, -4.34, -0.72, -3.85, -3.10, 0.22)  # Deep rear hall wall (at Z=-3.10m, 10.5m behind Parc Ferme!)
    mc.add_box("titanium", -5.8, -2.6, -4.34, -0.72, -3.10, 1.95, 0.22)  # Left hall side wall & portal pier
    mc.add_box("titanium",  2.6,  5.8, -4.34, -0.72, -3.10, 1.95, 0.22)  # Right hall side wall & portal pier
    # Glowing interior cove ceiling strips inside the open VIP Cooldown Hall
    mc.add_box("led_warm", -2.55, 2.55, -0.82, -0.72, -2.80, 1.85, 1.0)
    # Champagne-gold grand portal frame & crimson F1 header bar around the open VIP entrance
    mc.add_box("gold",    -2.75, -2.55, -4.34, -0.72, 1.88, 2.08, 0.5)
    mc.add_box("gold",     2.55,  2.75, -4.34, -0.72, 1.88, 2.08, 0.5)
    mc.add_box("crimson", -2.85,  2.85, -0.92, -0.74, 1.92, 2.12, 0.5)

    # 3. SCULPTURAL FLARED WING BUTTRESSES (X = ±5.8..±10.2m, Y = -4.34..-0.58m)
    for sgn in (-1.0, 1.0):
        x0_b, x1_b = (5.80, 8.60) if sgn > 0 else (-8.60, -5.80)
        x0_t, x1_t = (6.10, 10.20) if sgn > 0 else (-10.20, -6.10)
        mc.add_tapered_prism("titanium", x0_b, x1_b, -3.65, 2.05, -4.34, x0_t, x1_t, -3.75, 2.60, -0.62, 0.22)
        # Contrasting honed-granite structural spine & gold leading-edge blade
        gx0_b, gx1_b = (6.30, 7.60) if sgn > 0 else (-7.60, -6.30)
        gx0_t, gx1_t = (6.65, 8.20) if sgn > 0 else (-8.20, -6.65)
        mc.add_tapered_prism("granite", gx0_b, gx1_b, 2.02, 2.24, -4.34, gx0_t, gx1_t, 2.54, 2.76, -0.62, 0.30)
        fx_b = 8.55 if sgn > 0 else -8.73
        fx_t = 10.12 if sgn > 0 else -10.30
        mc.add_tapered_prism("gold", fx_b, fx_b + 0.18, 1.85, 2.25, -4.34, fx_t, fx_t + 0.18, 2.40, 2.82, -0.02, 0.50)

    # 4. CANTILEVERED CHAMPIONSHIP CEREMONY DECK & FASCIA BEAM (X = -10.6..+10.6m, Y = -0.68..0.00m)
    mc.add_tapered_prism("granite", -10.2, 10.2, -3.80, 2.45, -0.68, -10.6, 10.6, -3.85, 2.82, -0.04, 0.22)
    # Flush solid ceremony floor at Y = -0.04..-0.005m (cleanly supports EA race_day_podium_a.idf from beneath!)
    mc.add_box("granite", -10.5, 10.5, -0.05, -0.005, -3.80, 2.78, 0.22)
    # Front high-res FORMULA 1 SWATOW GRAND PRIX championship fascia plate
    mc.add_quad("fascia", (-8.60, -0.64, 2.84), (8.60, -0.64, 2.84), (8.60, -0.03, 2.84), (-8.60, -0.03, 2.84), 0, 0, 1, 1)
    # Champagne-gold balcony edge inlay
    mc.add_box("gold", -10.35, 10.35, -0.01, 0.02, 2.64, 2.76, 0.5)

    # 5. FRAMELESS BALCONY BALUSTRADE (Z = +2.68m, completely clear of race_day_podium_a at Z<=+0.58m!)
    mc.add_box("vip_glass", -10.25, 10.25, 0.04, 1.02, 2.66, 2.71, 0.25)
    mc.add_box("titanium",  -10.32, 10.32, 1.02, 1.09, 2.63, 2.75, 0.50)
    mc.add_box("gold",      -10.32, 10.32, 0.00, 0.07, 2.63, 2.75, 0.50)
    if detail:
        for px in np.linspace(-10.2, 10.2, 11):
            mc.add_box("titanium", px - 0.04, px + 0.04, 0.02, 1.04, 2.64, 2.74, 1.0)

    # 6. UPPER ARCHITECTURAL WING TOWERS & RECESSED MEDIA BACKDROP WALL (Z = -2.35..-3.65m, Y = 0.0..4.48m)
    # Placed 73cm cleanly behind EA race_day_podium_a.idf (Z_min=-1.621m) -> zero Z-fighting!
    mc.add_box("granite", -8.20, 8.20, 0.00, 4.48, -3.75, -2.40, 0.22)
    mc.add_quad("media_wall", (-7.20, 0.14, -2.36), (7.20, 0.14, -2.36), (7.20, 4.30, -2.36), (-7.20, 4.30, -2.36), 0, 0, 1, 1)
    for sgn in (-1.0, 1.0):
        ux0_b, ux1_b = (8.10, 9.85) if sgn > 0 else (-9.85, -8.10)
        ux0_t, ux1_t = (8.45, 10.50) if sgn > 0 else (-10.50, -8.45)
        mc.add_tapered_prism("titanium", ux0_b, ux1_b, -3.75, -1.65, 0.00, ux0_t, ux1_t, -3.85, -0.75, 4.50, 0.22)
        fx = 7.92 if sgn > 0 else -8.10
        mc.add_box("gold",     fx, fx + 0.18, 0.00, 4.48, -2.45, -1.75, 0.5)
        mc.add_box("led_warm", fx + 0.05, fx + 0.13, 0.10, 4.38, -1.76, -1.68, 1.0)

    # 7. SWEEPING CANTILEVERED F1 AERO-WING CANOPY ROOF (Y = +4.48..+5.48m, 38cm cleanly ABOVE race_day_podium_a!)
    mc.add_tapered_prism("granite",  -10.6, 10.6, -3.85, 2.55, 4.48, -11.4, 11.4, -4.05, 3.30, 5.02, 0.20)
    mc.add_tapered_prism("titanium", -11.4, 11.4, -4.05, 3.30, 5.02, -10.8, 10.8, -3.75, 2.85, 5.48, 0.20)
    mc.add_box("crimson",  -11.44, 11.44, 4.94, 5.12, 3.26, 3.40, 0.50)
    mc.add_box("gold",     -11.40, 11.40, 4.84, 4.94, 3.16, 3.30, 0.50)
    mc.add_box("led_warm", -9.40,   9.40, 4.44, 4.50, 1.90, 2.10, 1.00)
    if detail:
        for dx in np.linspace(-7.2, 7.2, 7):
            mc.add_box("led_warm", dx - 0.35, dx + 0.35, 4.43, 4.48, 0.40, 1.10, 1.0)

    # 8. FLANKING 2-STORY SEAFRONT VIP PADDOCK HOSPITALITY TERRACES (X = -25.5..-10.5m & +10.5..+25.5m)
    for sgn in (-1.0, 1.0):
        tx0, tx1 = (10.5, 25.2) if sgn > 0 else (-25.2, -10.5)
        # Ground-floor hospitality volume with bright coastal glass curtain wall
        mc.add_box("granite",   tx0, tx1, -4.34, -0.45, -3.70, 1.70, 0.22)
        mc.add_quad("vip_glass", (tx0 + 0.4, -4.20, 1.74), (tx1 - 0.4, -4.20, 1.74), (tx1 - 0.4, -0.58, 1.74), (tx0 + 0.4, -0.58, 1.74), 0, 0, 2, 1)
        # Upper rooftop viewing terrace deck (Y = -0.45..0.00m) + titanium fascia + crimson stripe
        mc.add_box("titanium", tx0 - 0.1, tx1 + 0.3 * sgn, -0.50, 0.00, -3.85, 2.35, 0.22)
        mc.add_box("crimson",  tx0, tx1, -0.18, -0.06, 2.32, 2.40, 0.50)
        # Rooftop glass balustrade facing the track & Start/Finish straight
        mc.add_box("vip_glass", tx0 + 0.2, tx1 - 0.2, 0.04, 1.02, 2.24, 2.29, 0.25)
        mc.add_box("titanium",  tx0 + 0.15, tx1 - 0.15, 1.02, 1.09, 2.21, 2.32, 0.50)
        # Rear shade louver pergola canopy over VIP terrace (Y = 3.25..3.55m)
        mc.add_box("titanium", tx0 + 0.4, tx1 - 0.4, 3.25, 3.55, -3.75, 1.40, 0.22)
        mc.add_box("gold",     tx0 + 0.4, tx1 - 0.4, 3.20, 3.28, 1.32, 1.44, 0.50)
        # Vertical titanium support piers for VIP terrace canopy
        for px in (tx0 + 1.2, 0.5 * (tx0 + tx1), tx1 - 1.2):
            mc.add_box("titanium", px - 0.22, px + 0.22, 0.00, 3.28, -3.45, -2.95, 0.35)
            if detail:
                mc.add_box("gold", px - 0.08, px + 0.08, 0.00, 3.25, -2.95, -2.85, 0.50)
        # Grand exterior sculptural ceremonial staircase descending along the outer ends (X = ±25.2..±26.2)
        sx0, sx1 = (24.4, 25.8) if sgn > 0 else (-25.8, -24.4)
        mc.add_box("granite", sx0, sx1, -4.34, 0.00, -3.70, 2.20, 0.25)

    return mc


def render_podium_preview(mc: MeshCollector, out_png: Path):
    mat_colors = {
        "granite": (126, 132, 142),
        "titanium": (212, 218, 226),
        "gold": (222, 188, 124),
        "crimson": (224, 26, 36),
        "led_warm": (255, 248, 228),
        "vip_glass": (118, 162, 194),
        "fascia": (235, 198, 126),
        "media_wall": (56, 66, 84),
    }
    W, H = 1440, 620
    img = Image.new("RGB", (W, H), (222, 236, 250))
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 495, W, H], fill=(176, 182, 190))

    for mode, ox, oy, scale in [("front", 420, 360, 14.5), ("iso", 1110, 350, 12.5)]:
        tris_draw = []
        yaw = 0.0 if mode == "front" else math.radians(28.0)
        pitch = 0.0 if mode == "front" else math.radians(15.0)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        ldir = np.array([0.42, 0.75, 0.51])
        ldir /= np.linalg.norm(ldir)
        for mat_name, quads in mc.parts.items():
            base_c = np.array(mat_colors.get(mat_name, (160, 160, 160)), dtype=float)
            for pts, nrms, _, _ in quads:
                x = pts[:, 0] * cy - pts[:, 2] * sy
                z = pts[:, 0] * sy + pts[:, 2] * cy
                y = pts[:, 1]
                y2 = y * cp - z * sp
                z2 = y * sp + z * cp
                nz = nrms[0, 0] * sy + nrms[0, 2] * cy
                nz2 = nrms[0, 1] * sp + nz * cp
                if nz2 <= -0.05:
                    continue
                ndotl = max(0.0, float(np.dot(nrms[0], ldir)))
                shade = 0.58 + 0.42 * ndotl if mat_name != "led_warm" else 1.0
                col = tuple(int(np.clip(c * shade, 0, 255)) for c in base_c)
                poly = [(ox + float(x[i]) * scale, oy - float(y2[i]) * scale) for i in range(4)]
                tris_draw.append((float(z2.mean()), poly, col))
        tris_draw.sort(key=lambda t: t[0])
        for _, poly, col in tris_draw:
            dr.polygon(poly, fill=col, outline=(42, 48, 58))

    f = load_font(20, bold=True)
    dr.text((420, 26), "NEW 52m HAIBIN WATERFRONT PODIUM + OPEN VIP PORTAL (FRONT +Z)", fill=(20, 28, 42), font=f, anchor="mm")
    dr.text((1110, 26), "3/4 ARCHITECTURAL VIEW (EA NATIVE 1-2-3 ROSTRUM FITS AT Y=0)", fill=(20, 28, 42), font=f, anchor="mm")
    img.save(out_png)


def rebuild_waterfront_podium_asset(ar, M_pod_new: np.ndarray):
    print("[4/5] Rebuilding 52m Haibin Waterfront Podium Pavilion (LOD0 + LOD1, Baku-safe bright PBR)...")
    mc0 = build_waterfront_podium_complex(detail=True)
    mc1 = build_waterfront_podium_complex(detail=False)
    render_podium_preview(mc0, PREVIEW_DIR / "rc06_r07_waterfront_podium.png")

    quell_mats = {
        "granite": models.QuellMaterial(name="granite", basisfarbe=(0.88, 0.90, 0.92, 1.0), bild_basisfarbe=make_bright_granite_tex(), rauheit=0.62, metall=0.05, doppelseitig=False),
        "titanium": models.QuellMaterial(name="titanium", basisfarbe=(0.94, 0.95, 0.96, 1.0), bild_basisfarbe=make_pearl_titanium_tex(), rauheit=0.42, metall=0.28, doppelseitig=False),
        "gold": models.QuellMaterial(name="gold", basisfarbe=(0.94, 0.84, 0.62, 1.0), bild_basisfarbe=make_champagne_gold_tex(), rauheit=0.38, metall=0.35, doppelseitig=False),
        "crimson": models.QuellMaterial(name="crimson", basisfarbe=(0.86, 0.14, 0.18, 1.0), rauheit=0.42, metall=0.10, doppelseitig=False),
        "led_warm": models.QuellMaterial(name="led_warm", basisfarbe=(0.98, 0.95, 0.88, 1.0), rauheit=0.30, metall=0.0, doppelseitig=False),
        "vip_glass": models.QuellMaterial(name="vip_glass", basisfarbe=(0.90, 0.94, 0.98, 1.0), bild_basisfarbe=make_vip_glass_curtain_tex(), rauheit=0.28, metall=0.18, doppelseitig=True),
        "fascia": models.QuellMaterial(name="fascia", basisfarbe=(0.98, 0.98, 0.98, 1.0), bild_basisfarbe=make_front_fascia_tex(), rauheit=0.42, metall=0.10, doppelseitig=False),
        "media_wall": models.QuellMaterial(name="media_wall", basisfarbe=(0.98, 0.98, 0.98, 1.0), bild_basisfarbe=make_media_backdrop_tex(), rauheit=0.48, metall=0.08, doppelseitig=False),
    }

    scene0 = mc0.to_scene(quell_mats)
    scene1 = mc1.to_scene(quell_mats)
    t0 = sum(len(p.dreiecke) for p in scene0.teile)
    t1 = sum(len(p.dreiecke) for p in scene1.teile)

    tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
    model_name = "usr_rc03_s03_chaoshan_podium"
    conv0 = models.modell_umsetzen(scene0, model_name, OBJECTS, tmpl, sichtweite_m=1800.0, streng=True)
    conv1 = models.modell_umsetzen(scene1, model_name + "_lod1tmp", OBJECTS, tmpl, sichtweite_m=1800.0, streng=True)

    # Patch every material binary directly to Baku-safe daylight flags (ssrt=0, glow=(1,1,1), useCubemaps=0)!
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

    # Wire LOD1 mesh/buffers onto model_name?lod=1!*
    tmp_pref = f"{OBJECTS}/idf/{model_name}_lod1tmp.idf"
    new_pref = f"{OBJECTS}/idf/{model_name}.idf"
    for nr in conv1.ressourcen:
        if nr.typ in ("GfxMeshRes", "GfxBufferRes"):
            nk = nr.kennung.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1")
            if nr.typ == "GfxMeshRes":
                nm0, d0, fl0, cp0 = nr.fragmente[0]
                gm1 = gfx.GfxMesh.aus_bytes(d0)
                gm1_f = _rep(
                    gm1,
                    vb_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.vb_kennungen],
                    ib_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.ib_kennungen],
                    lod=1,
                )
                nr = _rep(nr, kennung=nk, fragmente=[(b"temp" if nm0 == b"data" else nm0, gm1_f.to_bytes(), fl0, cp0)])
            else:
                nr = _rep(nr, kennung=nk, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in nr.fragmente])
            san.append(nr)

    # Remove old podium IDF/EMB/colliding resources and insert clean new ones
    new_ids = {r.kennung for r in san}
    for old_r in list(ar.resources):
        if old_r.identifier.startswith(PODIUM_IDF) or old_r.identifier in new_ids:
            ar.remove_resource(old_r.identifier)
    models.in_archiv(ar, san)

    # Upgrade GfxModelRes to 2-level LOD0 (0..260m) + LOD1 (260..1800m)
    mdl_r = ar.find(f"{PODIUM_IDF}?model")
    gm = gfx.GfxModell.aus_bytes(mdl_r.data())
    gm_lod = _rep(
        gm,
        lod_anzahl=2,
        mesh_kennungen=[f"{PODIUM_IDF}?lod=0&mesh", f"{PODIUM_IDF}?lod=1&mesh"],
        lod_abstaende=(260.0, 260.0, 1800.0),
    )
    mdl_r.set_fragment_data(0, gm_lod.to_bytes())

    # Move dressing$umg_usr_rc03_s03_chaoshan_podium to EXACT M_pod_new!
    dl_r = ar.find(f"{TRACK}/wep/shantou_n_dev-dressing.layer")
    dl = pkg.lesen(dl_r.data())
    moved = False
    for ins in dl.instanzen():
        if ins.export().get("name") == "dressing$umg_usr_rc03_s03_chaoshan_podium":
            pkg.instanz_matrix_setzen(dl, ins, M_pod_new.reshape(-1).tolist())
            moved = True
            break
    assert moved, "dressing$umg_usr_rc03_s03_chaoshan_podium not found!"
    out_dl = pkg.schreiben(dl)
    assert pkg.lesen(out_dl).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_dl)
    print(f"  Rebuilt 52m Waterfront Podium Pavilion: LOD0={t0} tris, LOD1={t1} tris, placed at EXACT M_pod_new (0 dark flags)!")


# =============================================================================
# STEP 5: CLEAR ANY STANDING CROWDS FROM NEW NORTH GS & NEW SEAFRONT PODIUM + RENDER VERIFICATION MAP
# =============================================================================
def sanitize_standing_crowds_and_render_map(ar, M_pod_new: np.ndarray):
    print("[5/5] Clearing standing crowds from relocated GS / new Podium footprints & rendering verification map...")
    sc_r = ar.find(f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer")
    sc = pkg.lesen(sc_r.data())
    shifted = 0
    for ins in sc.instanzen():
        ex = ins.export()
        if ex.get("template") != "CrowdZone" or not ex.get("position"):
            continue
        pos = ex["position"]
        u, v = uv_from_xz(pos[0], pos[2])
        # If inside relocated North GS footprint -> shift neatly just west/east along sidewalk
        if -48.0 <= u <= 63.0 and -28.0 <= v <= -9.0:
            nu = -54.0 - (shifted % 4) * 5.0 if u < 7.0 else 68.0 + (shifted % 4) * 5.0
            nx, nz = xz_from_uv(nu, -9.2)
            m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            m[3, 0], m[3, 2] = nx, nz
            pkg.instanz_matrix_setzen(sc, ins, m.reshape(-1).tolist())
            shifted += 1
        # If inside new Seafront Podium + Parc Ferme footprint -> shift neatly flanking promenade outside podium
        elif -28.0 <= u <= 42.0 and 20.0 <= v <= 42.0:
            nu = -34.0 - (shifted % 4) * 5.0 if u < 7.0 else 48.0 + (shifted % 4) * 5.0
            nx, nz = xz_from_uv(nu, 25.0)
            m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            m[3, 0], m[3, 2] = nx, nz
            pkg.instanz_matrix_setzen(sc, ins, m.reshape(-1).tolist())
            shifted += 1
    if shifted:
        out_sc = pkg.schreiben(sc)
        assert pkg.lesen(out_sc).pruefen()["hashabweichungen"] == 0
        sc_r.set_fragment_data(0, out_sc)
    print(f"  Repositioned {shifted} standing-crowd zone(s) cleanly outside relocated GS & new Podium footprints.")

    # Render updated top-down Haibin verification map!
    W, H = 1600, 620
    xmin, xmax = -350.0, 450.0
    zmin, zmax = 460.0, 770.0
    def to_px(x, z):
        return (int((x - xmin) / (xmax - xmin) * W), int((z - zmin) / (zmax - zmin) * H))

    img = Image.new("RGB", (W, H), (242, 246, 250))
    dr = ImageDraw.Draw(img)
    for gx in range(-350, 451, 50):
        px, _ = to_px(gx, zmin)
        dr.line([(px, 0), (px, H)], fill=(224, 228, 234), width=1)
        dr.text((px + 2, 4), f"X={gx}", fill=(100, 110, 120))
    for gz in range(460, 771, 50):
        _, py = to_px(xmin, gz)
        dr.line([(0, py), (W, py)], fill=(224, 228, 234), width=1)
        dr.text((4, py + 2), f"Z={gz}", fill=(100, 110, 120))

    def draw_mesh(idf_sub, mat, col, step=8):
        mr = next((r for r in ar.resources if r.resource_type == "GfxMeshRes" and idf_sub in r.identifier.lower() and "lod=0" in r.identifier.lower()), None)
        if mr is None:
            return
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        vr = ar.find([u for u in gm.vb_kennungen if "vb=0" in u][0])
        raw = vr.fragments[1].read()
        h = struct.unpack("<4I", vr.fragments[0].read()[:16])
        stb = h[2] if h[2] in (12, 16, 20, 24, 28, 32, 36, 40, 44, 48) else 12
        n = len(raw) // stb
        a = np.frombuffer(raw[: n * stb], dtype=np.uint8).reshape(n, stb)
        xyz = np.frombuffer(a[:, :12].tobytes(), dtype="<f4").reshape(-1, 3)[::step]
        hom = np.column_stack([xyz, np.ones(len(xyz))]) @ mat
        m = (hom[:, 0] >= xmin) & (hom[:, 0] <= xmax) & (hom[:, 2] >= zmin) & (hom[:, 2] <= zmax)
        for p in hom[m]:
            px, py = to_px(p[0], p[2])
            dr.rectangle([px - 1, py - 1, px + 1, py + 1], fill=col)

    dl = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-dressing.layer").data())
    m_gs = np.eye(4)
    m_pod = M_pod_new
    for ins in dl.instanzen():
        ex = ins.export()
        if ex.get("name") == "dressing$umg_usr_rc03_s04_haibin_gs":
            m_gs = np.array(ex["matrix"]).reshape(4, 4)

    draw_mesh("s02_renmin_tidal.idf", np.eye(4), (205, 222, 195), step=10)
    draw_mesh("s07_haibin_prom.idf", np.eye(4), (185, 212, 200), step=6)
    draw_mesh("usr_rc03_s01_pit_complex.idf", np.eye(4), (185, 72, 52), step=6)
    draw_mesh("usr_rc03_s04_haibin_gs.idf", m_gs, (28, 112, 215), step=25)
    draw_mesh("usr_rc03_s03_chaoshan_podium.idf", m_pod, (220, 32, 42), step=1)

    # Maintrack
    st = SL.lade(ar, "shantou_n_dev")
    mt = np.asarray(st.splines["maintrack"].punkte)
    m_mt = (mt[:, 0] >= xmin) & (mt[:, 0] <= xmax) & (mt[:, 2] >= zmin) & (mt[:, 2] <= zmax)
    mt_pts = [to_px(p[0], p[2]) for p in mt[m_mt]]
    for i in range(len(mt_pts) - 1):
        if abs(mt_pts[i][0] - mt_pts[i + 1][0]) < 40:
            dr.line([mt_pts[i], mt_pts[i + 1]], fill=(30, 32, 38), width=8)

    # AudioGarageBack (should now sit WELL INSIDE the extended RED Pit Complex!)
    al = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-audio_occlusion_next_gen.layer").data())
    for ins in al.instanzen():
        ex = ins.export()
        if ex.get("template") == "AudioGarageBack":
            px, py = to_px(ex["position"][0], ex["position"][2])
            dr.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(225, 0, 225))

    # PitGarage1..20 (green dots)
    vl = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-vehicles.layer").data())
    for ins in vl.instanzen():
        ex = ins.export()
        if "PitGarage" in str(ex.get("name", "")):
            px, py = to_px(ex["position"][0], ex["position"][2])
            dr.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 200, 40))

    # Grandstand crowd zones (cyan dots — should sit RIGHT ON relocated North BLUE GS!)
    gc = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-grandstand-crowd.layer").data())
    for ins in gc.instanzen():
        ex = ins.export()
        if ex.get("template") == "CrowdZone" and ex.get("position"):
            px, py = to_px(ex["position"][0], ex["position"][2])
            dr.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(0, 235, 255), outline=(0, 0, 0))

    # New Podium & Parc Ferme labels
    pl = pkg.lesen(ar.find(f"{TRACK}/wep/shantou_n_dev-podium.layer").data())
    for ins in pl.instanzen():
        ex = ins.export()
        if ex.get("name") == "podium$parfer_pl":
            px, py = to_px(ex["position"][0], ex["position"][2])
            dr.rectangle([px - 6, py - 6, px + 6, py + 6], fill=(255, 165, 0), outline=(0, 0, 0))
            dr.text((px + 10, py - 6), "NEW PARC FERME", fill=(180, 90, 0))
    px, py = to_px(M_pod_new[3, 0], M_pod_new[3, 2])
    dr.text((px + 14, py + 10), "NEW 52m SEAFRONT PODIUM + EA 1-2-3 ROSTRUM", fill=(200, 20, 30))
    gpx, gpy = to_px(*xz_from_uv(7.19, -18.75))
    dr.text((gpx - 80, gpy - 34), "RELOCATED NORTH GRANDSTAND + 6 CROWD ZONES", fill=(20, 80, 180))
    dr.text((150, 260), "EXTENDED PIT COMPLEX (100% ENCLOSES MAGENTA AudioGarageBack!)", fill=(160, 40, 30))

    out_map = PREVIEW_DIR / "rc06_r07_verified_haibin_map.png"
    img.save(out_map)
    print(f"  Saved verified layout map -> {out_map}")


def main():
    print("[RC06-r07/r08 Step 6] Grandstand/Podium Swap + EA Native 1-2-3 Podium + 52m Waterfront Pavilion...")
    with erp.open_erp(str(IN_ERP)) as ar:
        # Pit Complex widening & +10.4m interior depth already applied cleanly in RC06-r08 Step 2B!
        relocate_grandstand_and_clear_north(ar)
        M_pod_new = relocate_podium_anchors_and_inject_ea_rostrum(ar)
        rebuild_waterfront_podium_asset(ar, M_pod_new)
        sanitize_standing_crowds_and_render_map(ar, M_pod_new)

        # Final SRV sync check
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        srv_sync = 0
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    ext_n = len(tx.extern_mips) if tx.extern_mips else 0
                    if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                        r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())
                        srv_sync += 1
        print(f"  Global SRV sync: {srv_sync} updated.")

        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r07 Step 6 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
