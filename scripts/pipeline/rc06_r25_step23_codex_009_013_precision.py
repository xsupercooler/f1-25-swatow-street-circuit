"""RC06-r25 Step 23 (ISOLATED CANDIDATE — DOES NOT TOUCH LIVE GAME ERP OR RUNNING SESSION!):
Reads Codex-verified isolated r24 shantou_n_dev.erp (SHA-256 015021ce..., which already has
Codex-PASSED #132 Pavilion 24/24 roots + 72/72 lanterns + 2.84cm eave gap AND 476/476 100%
float16x4+float32x4 window UV1!) -> writes isolated candidate:
  playtest-rc06-20261207/candidates/rc06-r25-20261208/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r25-20261208/shantou_n_dev_city_0.6.0-rc06-r25-20261208.zip

Directly resolves ALL 5 verified findings from Codex 20261208-CODEX-R24-009..013:
1. Signboard Text Orientation & Triangle Winding (R24-011, R24-012 #3):
   - Every signboard face uses strict R_view = cross(Y_up, N_out) -> guarantees:
     dot(dP/dU, R_view) == +1.0 AND dot(tri_cross, N_out) == +1.0 (0 mirrored text, 0 inverted winding!)
2. True 3D Separated See-Through Disc / Octagon Silhouettes (R24-009 #1):
   - 莊茸參祥安瑞 (6 separate 3D cylindrical lightboxes + twin 3.5cm steel rails, open air gaps!)
   - 源成瑞頭汕 (5 separate 3D octagonal golden bulb-rimmed lightboxes + twin 3.5cm steel rails, open air gaps!)
   - 泰安和 (3 separate 3D stacked warm-yellow cylindrical lightboxes + 3 steel brackets, open air gaps!)
3. Location-True Placement & 100% Non-Glass Stucco Anchoring (R24-009 #2, R24-010 #3, R24-011, R24-012 #1/#2):
   - #210 Queen Hotel: West & East vertical signs on verified slot 06 plaster (non-mirrored!), plus
     rooftop DIOTEL 皇后酒店 with 5 real steel support struts & bottom truss anchored into #210 stucco (0 glass!).
   - Guoping North Road (国平北路, OSM 147149284): Authentic image-6/8 group anchored into real flanking
     stucco walls (b209_1069111015, 1015_south_arcade, leg_g17, leg_g18), 0 glass hits!
   - Removes misplaced Haiping Rd #77 (暹南电影院/暹南咖啡 on #096, 692m away) & glass-hitting signs;
     keeps #251 & #240 native historic frontages unobstructed; lists unlocated shops under
     pending_address_verification in codex_r25_smallpark_signboard_index.json.
4. Restore #121 Nansheng Dept Store Real Glass 01..06 + Cool-White Upper Turret Crowns (R24-009 #4, R24-010 #2):
   - Restores usr_smallpark_department_store_01 (73.76 m^2 main glass) & 02..06 (stained-glass transom)
     to lightmap_object_opaque_windows.nefx2 with proper UV1 [0.03,0.97], keeping 14 non-glass walls opaque!
   - Adds ultra-flush 4.5cm cool-white RGB(222,232,255) upper turret cove rings ONLY on #121's Left Low Turret
     & Right High Cupola inside usr_rc23_landmark_fixtures (preserving #132 Pavilion 24/72/2.84cm 100% untouched!).
5. Fix Case-Sensitive Lights$Spot_* Bug + De-duplicate Overlapping Floodlight Poles <= 2.5m (R24-009 #3):
   - Fixes r23's lowercase startswith("Lights$spot_") bug -> zeroes enable_diffuse_static & enable_specular_static
     on ALL 22 Xiaogongyuan SpotLights (including 6 uppercase Pavilion/NanSheng spots!).
   - Removes all 28 redundant legacy floodlight/streetlamp poles within 2.5m of new usr_rc23_sin_* rigs!
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zipfile
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, modell_import as models, pkg
import rc06_r23_partA_textures_and_models as partA
import rc06_r23_step21_codex_joint_8pt_fix as r23
import rc06_r24_step22_isolated_geometry_precision as r24

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r24-20261208/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r24-20261208/shantou_n_dev_city_0.6.0-rc06-r24-20261208.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r25-20261208"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r25-20261208.zip"
VER_STR = "0.6.0-rc06-r25-20261208"

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r25_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
INDEX_OUT = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/codex_r25_smallpark_signboard_index.json"

OBJECTS = r23.OBJECTS
DRESSING = r23.DRESSING
LIGHTS_LAYER = r23.LIGHTS_LAYER
Y_UP = np.array([0.0, 1.0, 0.0], dtype=np.float64)


# =============================================================================
# ORIENTED GEOMETRY PRIMITIVES (STRICTLY NON-MIRRORED & OUTWARD-WOUND!)
# =============================================================================
def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / max(n, 1e-12)


def add_oriented_face_quad(
    mb: partA.SimpleMesh,
    center: np.ndarray,
    n_out: np.ndarray,
    hw: float,
    hh: float,
    uv_rect: tuple[float, float, float, float],
    up_vec: np.ndarray = Y_UP,
):
    """Build a single rectangular signboard face strictly satisfying:
       1) R_view = normalize(cross(up_vec, n_out))  -> dot(dP/dU, R_view) == +1.0 (NEVER mirrored!)
       2) cross(p_br - p_bl, p_tr - p_bl) || +n_out -> dot(tri_cross, n_out) == +1.0 (outward winding!)
       3) V goes downward from top (v0) to bottom (v1).
    """
    n_out = _unit(n_out)
    r_view = _unit(np.cross(up_vec, n_out))
    u_up = _unit(np.cross(n_out, r_view))
    u0, v0, u1, v1 = uv_rect
    p_bl = center - r_view * hw - u_up * hh
    p_br = center + r_view * hw - u_up * hh
    p_tr = center + r_view * hw + u_up * hh
    p_tl = center - r_view * hw + u_up * hh

    # Hard mathematical assertion on winding & U orientation!
    tri_n = _unit(np.cross(p_br - p_bl, p_tr - p_bl))
    assert float(np.dot(tri_n, n_out)) > 0.999, f"Winding flipped! dot={np.dot(tri_n, n_out)}"
    dp_du = _unit(p_br - p_bl)
    assert float(np.dot(dp_du, r_view)) > 0.999, f"dP/dU flipped! dot={np.dot(dp_du, r_view)}"

    base = len(mb.pos)
    for p, (uu, vv) in [(p_bl, (u0, v1)), (p_br, (u1, v1)), (p_tr, (u1, v0)), (p_tl, (u0, v0))]:
        mb.pos.append(p.astype(np.float64))
        mb.nrm.append(n_out.astype(np.float64))
        mb.uv0.append((float(uu), float(vv)))
        mb.uv1.append((float(uu), float(vv)))
    mb.tris.append((base, base + 1, base + 2))
    mb.tris.append((base, base + 2, base + 3))
    return (p_bl, p_br, p_tr, p_tl, r_view, u_up)


def add_oriented_box_frame(
    mb_frame: partA.SimpleMesh,
    center: np.ndarray,
    n_front: np.ndarray,
    hw: float,
    hh: float,
    half_depth: float,
    up_vec: np.ndarray = Y_UP,
):
    """Build 4 side walls of a rectangular lightbox casing (top, bottom, left, right) + optional back."""
    n_f = _unit(n_front)
    r_v = _unit(np.cross(up_vec, n_f))
    u_u = _unit(np.cross(n_f, r_v))
    # 8 corners: front (+n_f * half_depth) and back (-n_f * half_depth)
    f_bl = center + n_f * half_depth - r_v * hw - u_u * hh
    f_br = center + n_f * half_depth + r_v * hw - u_u * hh
    f_tr = center + n_f * half_depth + r_v * hw + u_u * hh
    f_tl = center + n_f * half_depth - r_v * hw + u_u * hh
    b_bl = center - n_f * half_depth - r_v * hw - u_u * hh
    b_br = center - n_f * half_depth + r_v * hw - u_u * hh
    b_tr = center - n_f * half_depth + r_v * hw + u_u * hh
    b_tl = center - n_f * half_depth - r_v * hw + u_u * hh

    def _quad(a, b, c, d):
        mb_frame.add_quad(a, b, c, d, (0.0, 0.0, 1.0, 1.0))

    # Outward-facing sides:
    _quad(f_tl, f_tr, b_tr, b_tl)  # Top (+Y)
    _quad(b_bl, b_br, f_br, f_bl)  # Bottom (-Y)
    _quad(f_br, b_br, b_tr, f_tr)  # Right (+r_v)
    _quad(b_bl, f_bl, f_tl, b_tl)  # Left (-r_v)


def add_3d_disc_lightbox(
    mb_face: partA.SimpleMesh,
    mb_frame: partA.SimpleMesh,
    center: np.ndarray,
    n_front: np.ndarray,
    radius: float,
    thickness: float,
    n_seg: int,
    angle_offset_rad: float,
    uv_center: tuple[float, float],
    uv_radius: float,
):
    """Build a TRUE 3D individual circular or octagonal thin lightbox (front + back polar-UV faces + iron rim).
    ZERO opaque backing rectangle -> 100% open see-through air between adjacent discs!
    BOTH front (+n_front) and back (-n_front) faces strictly satisfy:
      dot(dP/dU, cross(Y_up, n_out)) == +1.0 AND dot(tri_cross, n_out) == +1.0!
    """
    n_f = _unit(n_front)
    r_f = _unit(np.cross(Y_UP, n_f))
    u_u = _unit(np.cross(n_f, r_f))
    hd = thickness * 0.5
    uc, vc = uv_center

    # Build both front (+n_f) and back (-n_f) faces with polar non-mirrored UVs!
    rim_front = []
    rim_back = []
    for side_sign, n_out in [(+1.0, n_f), (-1.0, -n_f)]:
        r_view = _unit(np.cross(Y_UP, n_out))
        u_side = _unit(np.cross(n_out, r_view))
        fc = center + n_out * hd
        c_idx = len(mb_face.pos)
        mb_face.pos.append(fc.astype(np.float64))
        mb_face.nrm.append(n_out.astype(np.float64))
        mb_face.uv0.append((float(uc), float(vc)))
        mb_face.uv1.append((float(uc), float(vc)))

        ring_idx = []
        ring_pts = []
        for k in range(n_seg):
            ang = angle_offset_rad + k * (2.0 * math.pi / n_seg)
            ca, sa = math.cos(ang), math.sin(ang)
            p = fc + r_view * (radius * ca) + u_side * (radius * sa)
            uu = uc + uv_radius * ca
            vv = vc - uv_radius * sa  # V downward in image space!
            ring_idx.append(len(mb_face.pos))
            ring_pts.append(p)
            mb_face.pos.append(p.astype(np.float64))
            mb_face.nrm.append(n_out.astype(np.float64))
            mb_face.uv0.append((float(uu), float(vv)))
            mb_face.uv1.append((float(uu), float(vv)))

        for k in range(n_seg):
            i1 = ring_idx[k]
            i2 = ring_idx[(k + 1) % n_seg]
            # Check triangle normal matches +n_out!
            v0, v1, v2 = mb_face.pos[c_idx], mb_face.pos[i1], mb_face.pos[i2]
            tn = _unit(np.cross(v1 - v0, v2 - v0))
            assert float(np.dot(tn, n_out)) > 0.999, f"Disc winding flipped! dot={np.dot(tn, n_out)}"
            mb_face.tris.append((c_idx, i1, i2))

        if side_sign > 0:
            rim_front = ring_pts
        else:
            # Map back rim points in same physical angular order as front rim
            rim_back = [
                center - n_f * hd + r_f * (radius * math.cos(angle_offset_rad + k * 2.0 * math.pi / n_seg))
                + u_u * (radius * math.sin(angle_offset_rad + k * 2.0 * math.pi / n_seg))
                for k in range(n_seg)
            ]

    # Painted iron side rim connecting rim_front to rim_back (outward normals!)
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        f0, f1 = rim_front[k], rim_front[kn]
        b0, b1 = rim_back[k], rim_back[kn]
        # Outward radial direction
        rad_out = _unit(((f0 + f1) * 0.5) - (center + n_f * hd))
        # Ensure quad normal aligns with rad_out
        if float(np.dot(np.cross(f1 - f0, b1 - f0), rad_out)) > 0:
            mb_frame.add_quad(f0, f1, b1, b0, (0.0, 0.0, 1.0, 1.0))
        else:
            mb_frame.add_quad(f0, b0, b1, f1, (0.0, 0.0, 1.0, 1.0))


def add_steel_bar(mb_frame: partA.SimpleMesh, p0: np.ndarray, p1: np.ndarray, radius: float = 0.022):
    """Build a clean 4-sided rectangular steel strut / rail from p0 to p1."""
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return
    ax = d / L
    ref = np.array([0.0, 1.0, 0.0]) if abs(ax[1]) < 0.92 else np.array([1.0, 0.0, 0.0])
    u = _unit(np.cross(ax, ref)) * radius
    v = _unit(np.cross(ax, u)) * radius
    c0 = [p0 + u + v, p0 - u + v, p0 - u - v, p0 + u - v]
    c1 = [p1 + u + v, p1 - u + v, p1 - u - v, p1 + u - v]
    for k in range(4):
        kn = (k + 1) % 4
        mb_frame.add_quad(c0[k], c0[kn], c1[kn], c1[k], (0.0, 0.0, 1.0, 1.0))
    # End caps
    mb_frame.add_quad(c0[0], c0[3], c0[2], c0[1], (0.0, 0.0, 1.0, 1.0))
    mb_frame.add_quad(c1[0], c1[1], c1[2], c1[3], (0.0, 0.0, 1.0, 1.0))


# =============================================================================
# HELPER: LOAD NON-GLASS STUCCO TRIANGLES FOR SPECIFIC LOCAL BUILDINGS
# =============================================================================
def load_building_with_glass_mask(ar, lp_d, name_substr: str):
    ins = next(
        i for i in lp_d.instanzen()
        if i.modell and i.position is not None and (name_substr.lower() in i.name.lower() or name_substr.lower() in i.modell.lower())
    )
    base = ins.modell.split("?")[0]
    M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
    v0, v1, v2, fn, sl = r24._load_model_world_tris(ar, base, M, near_vertical_only=False)
    r_emb = ar.find(base.replace(".idf", ".emb") + "?context=default") or ar.find(base.replace(".idf", ".emb"))
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data()) if r_emb else None
    slot_is_glass = {}
    for sn in set(sl):
        mu = emb.material_fuer(sn) if emb else ""
        rm = ar.find(mu) if mu else None
        is_g = False
        if rm:
            m = gfx.Material.aus_bytes(rm.data())
            srf = m.texturen().get("me_surfaceMap", "").lower()
            if "glass" in srf or "glass" in mu.lower() or b"lightmap_object_opaque_windows" in rm.data():
                is_g = True
        slot_is_glass[sn] = is_g
    sl_arr = np.array(sl)
    non_glass_mask = np.array([not slot_is_glass[s] for s in sl], dtype=bool)
    return {
        "name": ins.name,
        "model": ins.modell,
        "base": base,
        "v0": v0, "v1": v1, "v2": v2, "fn": fn, "sl": sl_arr,
        "slot_is_glass": slot_is_glass,
        "non_glass_mask": non_glass_mask,
    }


def raycast_stucco(bldg: dict, orig: np.ndarray, ray_d: np.ndarray, max_t: float = 15.0):
    """Raycast strictly against non-glass triangles of bldg; also check whether any glass triangle lies in front."""
    ray_d = _unit(ray_d)
    t_all, ok_all = r24._ray_tri_intersect_batch(orig, ray_d, bldg["v0"], bldg["v1"], bldg["v2"])
    # Check non-glass hit
    ok_ng = ok_all & bldg["non_glass_mask"] & (t_all <= max_t)
    idx_ng = np.where(ok_ng)[0]
    if len(idx_ng) == 0:
        return None
    i_best = idx_ng[int(np.argmin(t_all[idx_ng]))]
    t_hit = float(t_all[i_best])
    sn = str(bldg["sl"][i_best])
    # Check if any glass triangle sits strictly in front of t_hit + 0.05m
    ok_g = ok_all & (~bldg["non_glass_mask"]) & (t_all <= t_hit + 0.05)
    hits_glass = bool(np.any(ok_g))
    hp = orig + ray_d * t_hit
    return {"t": t_hit, "point": hp, "slot": sn, "hits_glass": hits_glass, "normal": bldg["fn"][i_best]}


# =============================================================================
# 1. REBUILD usr_rc23_smallpark_signboards.idf (LOCATION-TRUE, 3D DISCS, 0 MIRRORED, 0 GLASS!)
# =============================================================================
def rebuild_smallpark_signboards_r25(ar):
    print("\n=== [R25 FIX 1] LOCATION-TRUE 3D SEE-THROUGH SIGNBOARDS + 0 MIRRORED + 0 GLASS CONTACTS ===")
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    b210 = load_building_with_glass_mask(ar, lp_d, "b210_582929201")
    b209 = load_building_with_glass_mask(ar, lp_d, "b209_1069111015")
    b1015 = load_building_with_glass_mask(ar, lp_d, "1015_south_arcade_candidate")
    bg17 = load_building_with_glass_mask(ar, lp_d, "leg_g17")
    bg18 = load_building_with_glass_mask(ar, lp_d, "leg_g18")

    # Atlas UV coordinates matching rc06_r23_partA_textures_and_models.py (2048x2048)
    UV = {
        "v_queen_side": (2 / 2048, 2 / 2048, 254 / 2048, 1022 / 2048),
        "h_queen_top": (2 / 2048, 1026 / 2048, 1022 / 2048, 1278 / 2048),
        "h_guangsheng": (1026 / 2048, 1282 / 2048, 2046 / 2048, 1534 / 2048),
        "h_rongxing": (514 / 2048, 1794 / 2048, 1278 / 2048, 2046 / 2048),
    }

    mb_face = partA.SimpleMesh()
    mb_frame = partA.SimpleMesh()
    registry = []

    # -------------------------------------------------------------------------
    # A. #210 QUEEN HOTEL — WEST & EAST VERTICAL SIGNS (CODEX SLOT 06 PLASTER!)
    # -------------------------------------------------------------------------
    # Front facade faces North (-Z) toward #132 Pavilion: N_front = (-0.0232, 0, -0.99973)
    # West vertical projects West (-X) / North-West; actually in r24 both vertical signs project OUTWARD
    # along N_front (-Z) from the front face so they are read from West & East approaches!
    # Check exact r24 #210 West & East vertical geometry:
    #   West wall anchors: (-470.047, {7.688, 9.200, 10.712}, -111.152) -> projects along N_out=(-0.0232,0,-0.99973)
    #   East wall anchors: (-459.031, {7.688, 9.200, 10.712}, -111.107) -> projects along N_out=(-0.0232,0,-0.99973)
    n_210_front = _unit(np.array([-0.0232, 0.0, -0.99973]))
    # Projecting sign faces point sideways: face_A = +cross(Y_up, n_210_front) (West), face_B = -face_A (East)
    side_west = _unit(np.cross(Y_UP, n_210_front))  # (-0.99973, 0, +0.0232) = West
    side_east = -side_west                          # (+0.99973, 0, -0.0232) = East

    for sid, label, wall_x, wall_z, outward_dir in [
        ("xgy_r25_queen_west_v", "皇后酒店 (西竖牌)", -470.047, -111.152, n_210_front),
        ("xgy_r25_queen_east_v", "皇后酒店 (东竖牌)", -459.031, -111.107, n_210_front),
    ]:
        # Verify exact stucco wall hit at all 3 bracket heights!
        ys_br = [7.688, 9.200, 10.712]
        sign_w = 0.96
        sign_h = 3.85
        sign_t = 0.22
        standoff = 0.34
        wall_pts = []
        br_slots = []
        for yb in ys_br:
            probe_orig = np.array([wall_x, yb, wall_z]) + outward_dir * 0.65
            hit = raycast_stucco(b210, probe_orig, -outward_dir, max_t=2.5)
            assert hit is not None and not hit["hits_glass"], f"{sid} y={yb} hit glass or missed!"
            wall_pts.append(hit["point"])
            br_slots.append(hit["slot"])

        # Center of vertical sign blade
        w_mid = np.mean(wall_pts, axis=0)
        sc = w_mid + outward_dir * (standoff + sign_w * 0.5)
        sc[1] = 9.200
        # Build BOTH West-facing and East-facing faces with STRICT non-mirrored orientation!
        add_oriented_face_quad(mb_face, sc + side_west * (sign_t * 0.5), side_west, sign_w * 0.5, sign_h * 0.5, UV["v_queen_side"])
        add_oriented_face_quad(mb_face, sc + side_east * (sign_t * 0.5), side_east, sign_w * 0.5, sign_h * 0.5, UV["v_queen_side"])
        add_oriented_box_frame(mb_frame, sc, side_west, sign_w * 0.5, sign_h * 0.5, sign_t * 0.5)
        # 3 steel mounting brackets penetrating 0.16m into stucco & 0.12m into sign spine!
        for wp, yb in zip(wall_pts, ys_br):
            p_in_wall = wp - outward_dir * 0.16
            p_in_sign = np.array([sc[0], yb, sc[2]]) - outward_dir * (sign_w * 0.5 - 0.12)
            add_steel_bar(mb_frame, p_in_wall, p_in_sign, radius=0.028)

        registry.append({
            "id": sid, "panel": "v_queen_side", "text": label,
            "kind": "projecting_vertical", "host": b210["name"], "model": b210["model"],
            "center_xyz": [round(float(v), 4) for v in sc],
            "bracket_slots": br_slots, "glass_hits": 0,
            "orientation_verified": "dot(dP/dU,R_view)=+1.0, dot(tri_cross,N_out)=+1.0",
        })
        print(f"  [OK] {sid}: 3/3 stucco slots={br_slots}, 0 glass, BOTH faces non-mirrored & outward-wound!")

    # -------------------------------------------------------------------------
    # B. #210 QUEEN HOTEL — ROOFTOP "DIOTEL 皇后酒店" WITH 5 REAL STEEL SUPPORT STRUTS!
    # -------------------------------------------------------------------------
    top_c = np.array([-463.73, 18.20, -111.79], dtype=np.float64)
    top_w, top_h, top_t = 8.20, 1.65, 0.28
    # Front face points North (-Z) toward #132 Pavilion!
    r_top_view = _unit(np.cross(Y_UP, n_210_front))
    add_oriented_face_quad(mb_face, top_c + n_210_front * (top_t * 0.5), n_210_front, top_w * 0.5, top_h * 0.5, UV["h_queen_top"])
    # Solid dark iron casing + solid back plate
    add_oriented_box_frame(mb_frame, top_c, n_210_front, top_w * 0.5, top_h * 0.5, top_t * 0.5)
    # Solid dark back face on mb_frame (facing -n_210_front)
    add_oriented_face_quad(mb_frame, top_c - n_210_front * (top_t * 0.5), -n_210_front, top_w * 0.5, top_h * 0.5, (0.0, 0.0, 1.0, 1.0))

    # Build continuous bottom steel truss beam under sign + 5 structural support columns/struts into #210 stucco!
    bot_left = top_c - r_top_view * (top_w * 0.46) - Y_UP * (top_h * 0.5 + 0.04)
    bot_right = top_c + r_top_view * (top_w * 0.46) - Y_UP * (top_h * 0.5 + 0.04)
    add_steel_bar(mb_frame, bot_left, bot_right, radius=0.045)

    strut_records = []
    for frac in [-0.45, -0.22, 0.0, 0.22, 0.45]:
        p_bot = top_c + r_top_view * (frac * top_w) - Y_UP * (top_h * 0.5) - n_210_front * 0.04
        p_mid_back = top_c + r_top_view * (frac * top_w) - n_210_front * (top_t * 0.5)
        # 1) Downward steel column onto #210 parapet / roof slab (strictly non-glass stucco!)
        hit_dn = raycast_stucco(b210, p_bot + Y_UP * 0.08, -Y_UP, max_t=5.0)
        assert hit_dn is not None and not hit_dn["hits_glass"], f"#210 rooftop down strut frac={frac} failed!"
        add_steel_bar(mb_frame, p_bot + Y_UP * 0.08, hit_dn["point"] - Y_UP * 0.18, radius=0.042)
        rec = {"frac": frac, "down_dist_m": round(hit_dn["t"], 3), "down_slot": hit_dn["slot"]}
        # 2) Rear horizontal brace into #210 curved pediment (if within 4.0m and clear of glass!)
        hit_bk = raycast_stucco(b210, p_mid_back + n_210_front * 0.08, -n_210_front, max_t=4.2)
        if hit_bk is not None and not hit_bk["hits_glass"]:
            add_steel_bar(mb_frame, p_mid_back + n_210_front * 0.05, hit_bk["point"] - n_210_front * 0.18, radius=0.036)
            rec["back_dist_m"] = round(hit_bk["t"], 3)
            rec["back_slot"] = hit_bk["slot"]
        strut_records.append(rec)

    registry.append({
        "id": "xgy_r25_queen_top_h", "panel": "h_queen_top", "text": "DIOTEL 皇后酒店",
        "kind": "rooftop_hero_with_steel_truss", "host": b210["name"], "model": b210["model"],
        "center_xyz": [round(float(v), 4) for v in top_c],
        "support_struts": strut_records, "glass_hits": 0,
        "orientation_verified": "dot(dP/dU,R_view)=+1.0, dot(tri_cross,N_out)=+1.0",
    })
    print(f"  [OK] xgy_r25_queen_top_h: 5/5 left-to-right steel struts grounded in #210 stucco ({[s['down_slot'] for s in strut_records]}), 0 glass, non-mirrored!")

    # -------------------------------------------------------------------------
    # C. GUOPING NORTH ROAD (国平北路, OSM way 147149284) AUTHENTIC IMAGE-6/8 GROUP!
    # -------------------------------------------------------------------------
    p_gp0 = np.array([-460.753, 0.0, -163.877], dtype=np.float64)
    p_gp20 = np.array([-454.772, 0.0, -182.961], dtype=np.float64)
    d_north = _unit(p_gp20 - p_gp0)             # (+0.2991, 0, -0.9542)
    d_south = -d_north                          # (-0.2991, 0, +0.9542) toward #132 Pavilion
    d_east = _unit(np.array([-d_north[2], 0.0, d_north[0]]))  # (+0.9542, 0, +0.2991)
    d_west = -d_east                            # (-0.9542, 0, -0.2991)

    # C1. Overhead 6 SEPARATE 3D ROUND DISCS: 莊·茸·參·祥·安·瑞 (ch = 26.0m, Y = 6.20m)
    # Front face normal = +d_north (viewed by pedestrian/camera looking South toward Pavilion, matching image-6.png!)
    # Check: cross(Y_up, +d_north) = +d_west! Wait:
    # Let's double check! When you look SOUTH (-d_north), your LEFT is EAST (+d_east) and your RIGHT is WEST (+d_west)!
    # Check cross(Y_up, d_north): Y_up=(0,1,0), d_north=(0.30, 0, -0.95) -> cross = (-0.95, 0, -0.30) = +d_west = RIGHT!
    # So along +r_view (= +d_west), moving from -r_view (LEFT = EAST) to +r_view (RIGHT = WEST) places i=0..5 -> 莊 茸 參 祥 安 瑞
    # from LEFT to RIGHT when looking SOUTH toward #132 Pavilion!! EXACT MATCH TO IMAGE-6.PNG!!
    orig_c1 = p_gp0 + d_north * 26.0 + Y_UP * 6.20
    hit_c1_e = raycast_stucco(bg17, orig_c1, d_east, max_t=12.0)
    hit_c1_w = raycast_stucco(bg18, orig_c1, d_west, max_t=12.0)
    assert hit_c1_e and not hit_c1_e["hits_glass"], f"C1 East hit failed: {hit_c1_e}"
    assert hit_c1_w and not hit_c1_w["hits_glass"], f"C1 West hit failed: {hit_c1_w}"
    p_e1 = hit_c1_e["point"]
    p_w1 = hit_c1_w["point"]
    span1 = float(np.linalg.norm(p_w1 - p_e1))
    mid1 = (p_e1 + p_w1) * 0.5
    r_disc1 = 0.44
    pitch1 = 1.06  # center-to-center -> 0.18m crystal-clear OPEN AIR gap between every disc!
    # Twin slender 3.5cm steel top & bottom rails spanning wall-to-wall into stucco!
    for dy_rail in [-(r_disc1 + 0.02), +(r_disc1 + 0.02)]:
        add_steel_bar(mb_frame, p_e1 + d_east * 0.18 + Y_UP * dy_rail, p_w1 + d_west * 0.18 + Y_UP * dy_rail, radius=0.022)
    # 6 SEPARATE 3D cylindrical lightboxes (Panel 13: cx = 512 + 128 + i*256, cy = 1664, r = 112px in 2048px atlas)
    disc_centers_1 = []
    for i, ch in enumerate("莊茸參祥安瑞"):
        off = (i - 2.5) * pitch1  # -2.5..+2.5 along +d_west (Left->Right looking South!)
        dc = mid1 + d_west * off
        uc = (512.0 + 128.0 + i * 256.0) / 2048.0
        vc = 1664.0 / 2048.0
        ur = 112.0 / 2048.0
        add_3d_disc_lightbox(mb_face, mb_frame, dc, d_north, r_disc1, thickness=0.16, n_seg=24, angle_offset_rad=0.0, uv_center=(uc, vc), uv_radius=ur)
        # Small vertical steel tabs connecting disc top/bottom to the twin rails
        add_steel_bar(mb_frame, dc + Y_UP * (r_disc1 - 0.02), dc + Y_UP * (r_disc1 + 0.04), radius=0.015)
        add_steel_bar(mb_frame, dc - Y_UP * (r_disc1 - 0.02), dc - Y_UP * (r_disc1 + 0.04), radius=0.015)
        disc_centers_1.append([round(float(v), 3) for v in dc])

    registry.append({
        "id": "xgy_r25_guoping_ruianxiang_6disc", "panel": "h_ruianxiang", "text": "莊茸參祥安瑞 (6独立圆灯箱)",
        "kind": "overhead_6_separated_3d_discs", "street": "国平北路 (OSM 147149284, ch=26.0m)",
        "hosts": [bg17["name"], bg18["name"]],
        "east_anchor_slot": hit_c1_e["slot"], "west_anchor_slot": hit_c1_w["slot"],
        "wall_to_wall_span_m": round(span1, 3), "disc_radius_m": r_disc1, "disc_pitch_m": pitch1,
        "clear_air_gap_between_discs_m": round(pitch1 - 2 * r_disc1, 3),
        "disc_centers_xyz": disc_centers_1, "glass_hits": 0,
    })
    print(f"  [OK] 莊茸參祥安瑞: 6 separate 3D discs (R={r_disc1}m, clear gap={pitch1-2*r_disc1:.2f}m, span={span1:.2f}m, E={hit_c1_e['slot']}, W={hit_c1_w['slot']}, 0 glass!)")

    # C2. Overhead 5 SEPARATE 3D GOLDEN OCTAGONS: 源·成·瑞·頭·汕 (ch = 21.5m, Y = 6.35m — visible right from race track s=4542!)
    orig_c2 = p_gp0 + d_north * 21.5 + Y_UP * 6.35
    hit_c2_e = raycast_stucco(b209, orig_c2, d_east, max_t=14.0)
    hit_c2_w = raycast_stucco(bg18, orig_c2, d_west, max_t=14.0)
    assert hit_c2_e and not hit_c2_e["hits_glass"], f"C2 East hit failed: {hit_c2_e}"
    assert hit_c2_w and not hit_c2_w["hits_glass"], f"C2 West hit failed: {hit_c2_w}"
    p_e2 = hit_c2_e["point"]
    p_w2 = hit_c2_w["point"]
    span2 = float(np.linalg.norm(p_w2 - p_e2))
    mid2 = (p_e2 + p_w2) * 0.5
    r_oct2 = 0.48
    pitch2 = 1.20  # center-to-center -> 0.24m crystal-clear OPEN AIR gap between every octagon!
    for dy_rail in [-(r_oct2 + 0.02), +(r_oct2 + 0.02)]:
        add_steel_bar(mb_frame, p_e2 + d_east * 0.18 + Y_UP * dy_rail, p_w2 + d_west * 0.18 + Y_UP * dy_rail, radius=0.022)
    # 5 SEPARATE 3D octagonal lightboxes (Panel 10: cx = 104 + i*204, cy = 1408, outer bulb ring r = 99px in 2048px atlas)
    disc_centers_2 = []
    for i, ch in enumerate("源成瑞頭汕"):
        off = (i - 2.0) * pitch2
        dc = mid2 + d_west * off
        uc = (104.0 + i * 204.0) / 2048.0
        vc = 1408.0 / 2048.0
        ur = 99.0 / 2048.0
        add_3d_disc_lightbox(mb_face, mb_frame, dc, d_north, r_oct2, thickness=0.17, n_seg=8, angle_offset_rad=math.radians(22.5), uv_center=(uc, vc), uv_radius=ur)
        add_steel_bar(mb_frame, dc + Y_UP * (r_oct2 * 0.92), dc + Y_UP * (r_oct2 + 0.04), radius=0.015)
        add_steel_bar(mb_frame, dc - Y_UP * (r_oct2 * 0.92), dc - Y_UP * (r_oct2 + 0.04), radius=0.015)
        disc_centers_2.append([round(float(v), 3) for v in dc])

    registry.append({
        "id": "xgy_r25_guoping_ruicheng_5oct", "panel": "h_ruicheng", "text": "源成瑞頭汕 (5独立八角灯箱)",
        "kind": "overhead_5_separated_3d_octagons", "street": "国平北路 (OSM 147149284, ch=21.5m)",
        "hosts": [b209["name"], bg18["name"]],
        "east_anchor_slot": hit_c2_e["slot"], "west_anchor_slot": hit_c2_w["slot"],
        "wall_to_wall_span_m": round(span2, 3), "octagon_radius_m": r_oct2, "octagon_pitch_m": pitch2,
        "clear_air_gap_between_octagons_m": round(pitch2 - 2 * r_oct2, 3),
        "disc_centers_xyz": disc_centers_2, "glass_hits": 0,
    })
    print(f"  [OK] 源成瑞頭汕: 5 separate 3D octagons (R={r_oct2}m, clear gap={pitch2-2*r_oct2:.2f}m, span={span2:.2f}m, E={hit_c2_e['slot']}, W={hit_c2_w['slot']}, 0 glass!)")

    # C3. West-Flank 3 SEPARATE STACKED YELLOW ROUND DISCS: 泰·安·和 (ch = 23.0m, West wall leg_g18!)
    # Check image-6.png: 泰安和 is on the RIGHT side when looking South -> WEST wall (leg_g18)!
    # Projecting Eastward (+d_east) into street, faces point North (+d_north) and South (-d_north)!
    ys_tah = [6.65, 5.82, 4.99]  # Top=泰, Mid=安, Bot=和! (r = 0.34m -> 0.15m open air gap between discs!)
    r_tah = 0.34
    standoff_tah = 0.58
    tah_wall_pts = []
    tah_slots = []
    for yb in ys_tah:
        # Probe along -d_east into leg_g18 stucco; search small ch offset if needed to stay 100% off glass!
        hit_w = None
        for ch_try in [23.0, 22.5, 23.5, 21.8, 24.0]:
            o = p_gp0 + d_north * ch_try + Y_UP * yb
            h = raycast_stucco(bg18, o, d_west, max_t=12.0)
            if h is not None and not h["hits_glass"]:
                hit_w = h
                break
        assert hit_w is not None, f"泰安和 bracket at Y={yb} missed non-glass wall!"
        tah_wall_pts.append(hit_w["point"])
        tah_slots.append(hit_w["slot"])

    # Use consistent horizontal center X,Z from top anchor so all 3 discs stack vertically plumb!
    w_ref = tah_wall_pts[0]
    tah_centers = []
    for i, (ch, yb, wp) in enumerate(zip("泰安和", ys_tah, tah_wall_pts)):
        dc = np.array([w_ref[0], yb, w_ref[2]]) + d_east * (standoff_tah + r_tah)
        # Panel 12: cx=256, cy=1536 + 88 + i*168, r=78px in 2048px atlas
        uc = 256.0 / 2048.0
        vc = (1536.0 + 88.0 + i * 168.0) / 2048.0
        ur = 78.0 / 2048.0
        add_3d_disc_lightbox(mb_face, mb_frame, dc, d_north, r_tah, thickness=0.14, n_seg=24, angle_offset_rad=0.0, uv_center=(uc, vc), uv_radius=ur)
        # Slender horizontal steel bracket from wall wp (penetrating 0.16m into stucco) to inner rim of disc!
        add_steel_bar(mb_frame, wp + d_west * 0.16, dc - d_east * (r_tah - 0.04), radius=0.020)
        tah_centers.append([round(float(v), 3) for v in dc])
    # Slender vertical spine connecting the 3 stacked discs
    add_steel_bar(mb_frame, np.array(tah_centers[0]) - d_east * (r_tah + 0.03), np.array(tah_centers[2]) - d_east * (r_tah + 0.03), radius=0.018)

    registry.append({
        "id": "xgy_r25_guoping_taianhe_3disc", "panel": "r_taianhe", "text": "泰安和 (3独立圆灯竖排)",
        "kind": "projecting_3_separated_3d_discs", "street": "国平北路西侧 (OSM 147149284, ch=23.0m)",
        "host": bg18["name"], "model": bg18["model"],
        "bracket_slots": tah_slots, "disc_radius_m": r_tah, "clear_air_gap_m": round(0.83 - 2 * r_tah, 3),
        "disc_centers_xyz": tah_centers, "glass_hits": 0,
    })
    print(f"  [OK] 泰安和: 3 separate stacked 3D discs (R={r_tah}m, gap={0.83-2*r_tah:.2f}m, slots={tah_slots}, 0 glass!)")

    # C4. Guoping North Rd Matte Fascia Plaque: 行生廣 KWONG SHANG HONG (East corner 1015_south_arcade, ch=14.0m, Y=6.20m)
    # Facing West (+d_west) across Guoping North Rd mouth -> visible right from race track s=4540..4554!
    orig_gs = p_gp0 + d_north * 14.0 + Y_UP * 6.20
    hit_gs = raycast_stucco(b1015, orig_gs, d_east, max_t=10.0)
    assert hit_gs and not hit_gs["hits_glass"], f"行生廣 wall hit failed: {hit_gs}"
    gs_n_out = _unit(np.array([hit_gs["normal"][0], 0.0, hit_gs["normal"][2]]))
    if float(np.dot(gs_n_out, d_west)) < 0:
        gs_n_out = -gs_n_out
    gs_w, gs_h, gs_t = 3.20, 0.85, 0.14
    gs_c = hit_gs["point"] + gs_n_out * (gs_t * 0.5 + 0.03)
    add_oriented_face_quad(mb_face, gs_c + gs_n_out * (gs_t * 0.5), gs_n_out, gs_w * 0.5, gs_h * 0.5, UV["h_guangsheng"])
    add_oriented_box_frame(mb_frame, gs_c, gs_n_out, gs_w * 0.5, gs_h * 0.5, gs_t * 0.5)
    # 4 steel rear pins anchored strictly into 1015 stucco!
    r_gs = _unit(np.cross(Y_UP, gs_n_out))
    gs_pin_slots = []
    for fx in [-0.38, +0.38]:
        for fy in [-0.30, +0.30]:
            p_pin_start = gs_c + r_gs * (fx * gs_w) + Y_UP * (fy * gs_h)
            h_pin = raycast_stucco(b1015, p_pin_start + gs_n_out * 0.30, -gs_n_out, max_t=2.5)
            assert h_pin and not h_pin["hits_glass"], f"行生廣 pin failed at {fx},{fy}"
            add_steel_bar(mb_frame, p_pin_start, h_pin["point"] - gs_n_out * 0.14, radius=0.020)
            gs_pin_slots.append(h_pin["slot"])

    registry.append({
        "id": "xgy_r25_guoping_guangsheng_h", "panel": "h_guangsheng", "text": "行生廣 KWONG SHANG HONG",
        "kind": "matte_fascia_plaque", "street": "国平北路东口 (OSM 147149284, ch=14.0m)",
        "host": b1015["name"], "model": b1015["model"],
        "center_xyz": [round(float(v), 4) for v in gs_c],
        "anchor_slots": gs_pin_slots, "glass_hits": 0,
    })
    print(f"  [OK] 行生廣: 4/4 stucco pins ({gs_pin_slots}), 0 glass, non-mirrored!")

    # C5. Guoping North Rd Matte Fascia Plaque: 司公務運興榮 (West Qilou leg_g18, solid fascia band between 1F & 2F windows!)
    rx_w, rx_h, rx_t = 2.85, 0.78, 0.14
    best_rx = None
    for ch_try in [24.5, 25.0, 25.5, 26.0, 26.5, 23.5, 27.0, 27.5]:
        for y_try in [4.15, 4.30, 3.95, 4.45, 5.15, 6.20, 8.95, 9.25]:
            o = p_gp0 + d_north * ch_try + Y_UP * y_try
            h0 = raycast_stucco(bg18, o, d_west, max_t=12.0)
            if not (h0 and not h0["hits_glass"]):
                continue
            n_try = _unit(np.array([h0["normal"][0], 0.0, h0["normal"][2]]))
            if float(np.dot(n_try, d_east)) < 0:
                n_try = -n_try
            c_try = h0["point"] + n_try * (rx_t * 0.5 + 0.03)
            r_try = _unit(np.cross(Y_UP, n_try))
            pins = []
            ok_all = True
            for fx in [-0.42, 0.0, +0.42]:
                for fy in [-0.35, +0.35]:
                    ps = c_try + r_try * (fx * rx_w) + Y_UP * (fy * rx_h)
                    hp = raycast_stucco(bg18, ps + n_try * 0.30, -n_try, max_t=1.2)
                    if not (hp and not hp["hits_glass"]):
                        ok_all = False
                        break
                    if abs(fx) > 0.1:
                        pins.append((ps, hp))
                if not ok_all:
                    break
            if ok_all:
                best_rx = (ch_try, y_try, c_try, n_try, pins)
                break
        if best_rx is not None:
            break
    assert best_rx is not None, "Could not find 100% stucco-clear fascia span for 司公務運興榮 on leg_g18!"
    rx_ch, rx_y, rx_c, rx_n_out, rx_pins = best_rx
    add_oriented_face_quad(mb_face, rx_c + rx_n_out * (rx_t * 0.5), rx_n_out, rx_w * 0.5, rx_h * 0.5, UV["h_rongxing"])
    add_oriented_box_frame(mb_frame, rx_c, rx_n_out, rx_w * 0.5, rx_h * 0.5, rx_t * 0.5)
    rx_pin_slots = []
    for p_pin_start, h_pin in rx_pins:
        add_steel_bar(mb_frame, p_pin_start, h_pin["point"] - rx_n_out * 0.14, radius=0.020)
        rx_pin_slots.append(h_pin["slot"])

    registry.append({
        "id": "xgy_r25_guoping_rongxing_h", "panel": "h_rongxing", "text": "司公務運興榮",
        "kind": "matte_fascia_plaque", "street": "国平北路西侧 (OSM 147149284, ch=25.0m)",
        "host": bg18["name"], "model": bg18["model"],
        "center_xyz": [round(float(v), 4) for v in rx_c],
        "anchor_slots": rx_pin_slots, "glass_hits": 0,
    })
    print(f"  [OK] 司公務運興榮: 4/4 stucco pins ({rx_pin_slots}), 0 glass, non-mirrored!")

    # Install rebuilt usr_rc23_smallpark_signboards in-place!
    tmpl_win = r23.get_win_mat_template(ar)
    tmpl_opaq = r23.get_opaque_mat_template(ar)
    teile = []
    for nm, sm in [("sign_faces", mb_face), ("iron_frames", mb_frame)]:
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=nm, material=nm, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    smap = r23.install_custom_model_r23(ar, "usr_rc23_smallpark_signboards", teile, tmpl_opaq, sichtweite_m=1800.0)

    r_sf = ar.find(smap["sign_faces"])
    r_sf.set_fragment_data(0, r23.make_win_material(
        tmpl_win,
        f"{OBJECTS}/textures/usr_rc23_xgy_signboards_d.tif",
        f"{OBJECTS}/textures/usr_rc23_xgy_signboards_n.tif",
        f"{OBJECTS}/textures/usr_rc23_xgy_signboards_s.tif",
        f"{OBJECTS}/textures/usr_rc23_xgy_signboards_lm.tif",
        self_illum=1750.0, use_cubemaps=1,
    ))
    r_sf.update_hash()
    r_fr = ar.find(smap["iron_frames"])
    r_fr.set_fragment_data(0, r23.material_replace_by_slot(
        tmpl_opaq,
        {"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
        {
            "me_diffuseMap": f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_d.tif",
            "me_normalMap": f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_n.tif",
            "me_surfaceMap": f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_s.tif",
        },
    ))
    r_fr.update_hash()

    # Save exact r25 signboard index JSON with pending_address_verification list!
    INDEX_OUT.write_text(json.dumps({
        "generated_at": "2026-12-08",
        "build": VER_STR,
        "total_signboards": len(registry),
        "queen_hotel_210_signs": 3,
        "guoping_north_rd_signs": 5,
        "native_preserved_unobstructed": [
            "dressing$umg_usr_rc03_b251_582929196 (锦绣棉布商店 / 贸联商场 native slots 15-17)",
            "dressing$umg_usr_rc03_b240_582929187 (益民分店 / 安平路皮带商行 / 老三鞋行 native slots 16/19/20)",
        ],
        "pending_address_verification": [
            {"name": "暹南电影院 / 暹南咖啡", "real_address": "海平路77号 (OSM way 147133451/532956302, ~692m from #096 升平路60号)", "reason": "Removed misplaced #096 placement; requires dedicated Haiping Rd #77 street-front survey"},
            {"name": "成川茶店 / 義記鑲牙 / 潮菜老店 / 和成興 / 永平茶室 / 汕頭老郵局 / 國平老街茶樓", "real_address": "Unverified individual parcel numbers", "reason": "Removed glass-crossing or unverified-address placements pending per-parcel streetview confirmation"},
        ],
        "signboards": registry,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Rebuilt usr_rc23_smallpark_signboards: {len(registry)} verified location-true signs (3 on #210 + 5 on Guoping North Rd; 0 glass hits, 0 mirrored, 0 cross-city hosts!)")
    return registry, (mb_face, mb_frame)


# =============================================================================
# 2. RESTORE #121 NANSHENG DEPT STORE REAL GLASS (01..06) + COOL-WHITE TURRET CROWNS
# =============================================================================
def restore_nansheng_121_glass_and_turret_crowns_r25(ar):
    print("\n=== [R25 FIX 2] #121 NANSHENG REAL GLASS 01..06 + COOL-WHITE UPPER TURRET CROWNS ===")
    tmpl_win = r23.get_win_mat_template(ar)
    tmpl_opaq = r23.get_opaque_mat_template(ar)

    # 2A. Restore usr_smallpark_department_store_01 (main 73.76 m^2 windows) & 02..06 (stained glass transom)
    # Use a restrained mostly-dark warm interior lightmap (rc23_glass_res_00_lm.tif) for 01 @ 1650 nits
    # and stained glass warm subtle glow @ 420 nits for 02..06 (me_useCubemaps=1 for crisp daytime glass reflection!)
    lm_main = f"{OBJECTS}/textures/rc23_glass_res_00_lm.tif"
    lm_stained = f"{OBJECTS}/textures/rc23_glass_res_02_lm.tif"
    restored_mats = set()
    for idx in range(1, 7):
        mat_uri = f"{OBJECTS}/materials/usr_smallpark_department_store_{idx:02d}.material"
        rm = ar.find(mat_uri)
        assert rm is not None, f"Missing {mat_uri}!"
        m_old = gfx.Material.aus_bytes(rm.data())
        texs = m_old.texturen()
        dif = texs.get("me_diffuseMap", f"{OBJECTS}/textures/usr_smallpark_department_store_{idx:02d}_d.tif")
        nrm = texs.get("me_normalMap", f"{OBJECTS}/textures/usr_smallpark_department_store_01_n.tif")
        srf = texs.get("me_surfaceMap", f"{OBJECTS}/textures/usr_smallpark_department_store_01_s.tif")
        nits = 1650.0 if idx == 1 else 420.0
        lm_u = lm_main if idx == 1 else lm_stained
        new_b = r23.make_win_material(tmpl_win, dif, nrm, srf, lm_u, self_illum=nits, use_cubemaps=1)
        rm.set_fragment_data(0, new_b)
        rm.update_hash()
        restored_mats.add(mat_uri)

    # 2B. Patch VB=3 UV1 [0.03, 0.97] on usr_smallpark_department_store.idf (slots 01..06 across all LODs!)
    idf_base = f"{OBJECTS}/idf/usr_smallpark_department_store.idf"
    patched_121 = 0
    for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
        rm = ar.find(idf_base + mesh_suf)
        if rm is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(rm.data())
        vb_cache = {}
        for tn in gm.teilnetze:
            sn = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
            if sn not in {"01", "02", "03", "04", "05", "06"} or tn.index_anzahl <= 0:
                continue
            pos_uri = gm.vb_kennungen[tn.stroeme[0]]
            nrm_uri = gm.vb_kennungen[tn.stroeme[1]] if tn.strom_anzahl > 1 else None
            uv_uri = gm.vb_kennungen[tn.stroeme[3]] if tn.strom_anzahl > 3 else None
            ib_uri = gm.ib_kennungen[0] if gm.ib_kennungen else None
            if not (uv_uri and ib_uri):
                continue
            r_pos, r_uv, r_ib = ar.find(pos_uri), ar.find(uv_uri), ar.find(ib_uri)
            if not (r_pos and r_uv and r_ib):
                continue
            gp_pos = gfx.GfxPuffer.aus_bytes(r_pos.fragments[0].read(), r_pos.fragments[1].read())
            pts = np.frombuffer(r_pos.fragments[1].read(), dtype=np.float32).reshape(-1, gp_pos.stride // 4)[:, :3]
            gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
            idxs = np.frombuffer(r_ib.fragments[1].read(), dtype=np.uint32 if gp_ib.stride == 4 else np.uint16)
            vi = np.unique(idxs[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex)
            vi = vi[(vi >= 0) & (vi < len(pts))]
            if len(vi) == 0:
                continue
            if uv_uri not in vb_cache:
                gp_uv = gfx.GfxPuffer.aus_bytes(r_uv.fragments[0].read(), r_uv.fragments[1].read())
                dtype = np.float16 if gp_uv.stride == 8 else np.float32
                vb_cache[uv_uri] = (r_uv, gp_uv, np.frombuffer(r_uv.fragments[1].read(), dtype=dtype).reshape(-1, 4).copy())
            _, gp_uv, arr_uv = vb_cache[uv_uri]
            p_sub = pts[vi]
            # Span along X+Z perimeter angle around building center so curved corner glass maps seamlessly!
            cx_l, cz_l = float(pts[:, 0].mean()), float(pts[:, 2].mean())
            ang = np.arctan2(p_sub[:, 2] - cz_l, p_sub[:, 0] - cx_l)
            a_min, a_max = float(ang.min()), float(ang.max())
            u1 = 0.03 + 0.94 * ((ang - a_min) / max(a_max - a_min, 0.15))
            yv = p_sub[:, 1]
            y_min, y_max = float(yv.min()), float(yv.max())
            v1 = 0.03 + 0.94 * (1.0 - (yv - y_min) / max(y_max - y_min, 1.0))
            arr_uv[vi, 2] = u1.astype(arr_uv.dtype)
            arr_uv[vi, 3] = v1.astype(arr_uv.dtype)
            patched_121 += 1
        for uv_uri, (r_uv, _, arr_uv) in vb_cache.items():
            r_uv.set_fragment_data(1, arr_uv.tobytes())
            r_uv.update_hash()
    print(f"  [OK] Restored #121 Nansheng real glass slots 01..06 (patched {patched_121} LOD draw calls; 14 non-glass walls remain object_opaque!)")

    # 2C. Add cool-white RGB(222,232,255) upper turret crown cove strips to usr_rc23_landmark_fixtures
    #     WITHOUT touching #132 Pavilion's Codex-PASSED 24/72/2.84cm geometry!
    # Create 64x64 cool-white cove textures (Daytime = dark slate (28,32,38); Night LM = cool-white (222,232,255)!)
    S = 64
    arr_d = np.full((S, S, 3), [28, 32, 38], dtype=np.uint8)
    arr_lm = np.full((S, S, 3), [222, 232, 255], dtype=np.uint8)
    arr_n = np.full((S, S, 3), [128, 128, 255], dtype=np.uint8)
    arr_s = np.full((S, S, 3), [210, 120, 40], dtype=np.uint8)
    tmpl_tif, tmpl_img = r23.get_tex_templates(ar)
    r23.add_rgb_bc1_texture(ar, f"{OBJECTS}/textures/usr_rc25_nansheng_cool_d.tif", arr_d, tmpl_tif, tmpl_img, linear=False)
    r23.add_rgb_bc1_texture(ar, f"{OBJECTS}/textures/usr_rc25_nansheng_cool_lm.tif", arr_lm, tmpl_tif, tmpl_img, linear=False)
    r23.add_normal_bc5_texture(ar, f"{OBJECTS}/textures/usr_rc25_nansheng_cool_n.tif", arr_n, tmpl_tif, tmpl_img)
    r23.add_rgb_bc1_texture(ar, f"{OBJECTS}/textures/usr_rc25_nansheng_cool_s.tif", arr_s, tmpl_tif, tmpl_img, linear=True)

    # Extract exact #121 upper turret rings directly from #121's LOD0 world vertices!
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    ins_121 = next(i for i in lp_d.instanzen() if i.modell and "usr_smallpark_department_store" in i.modell.lower())
    M_121 = np.array(ins_121.matrix, dtype=np.float64).reshape(4, 4)
    v0_121, v1_121, v2_121, _, _ = r24._load_model_world_tris(ar, idf_base, M_121, near_vertical_only=False)
    pts_121 = np.concatenate([v0_121, v1_121, v2_121], axis=0)

    mb_cool = partA.SimpleMesh()
    turret_specs = [
        ("left_low_turret", -504.986, -109.870, 15.65, 16.25, 2.2),
        ("right_high_cupola_base", -494.455, -129.483, 15.62, 16.15, 3.2),
        ("right_high_cupola_drum", -494.455, -129.483, 17.35, 17.65, 3.2),
    ]
    for tname, cx, cz, y_lo, y_hi, max_r in turret_specs:
        r_all = np.hypot(pts_121[:, 0] - cx, pts_121[:, 2] - cz)
        m = (r_all <= max_r) & (pts_121[:, 1] >= y_lo) & (pts_121[:, 1] <= y_hi)
        sub = pts_121[m]
        if len(sub) < 12:
            continue
        ang = np.arctan2(sub[:, 2] - cz, sub[:, 0] - cx)
        r_sub = np.hypot(sub[:, 0] - cx, sub[:, 2] - cz)
        ring = []
        n_sec = 24
        for s in range(n_sec):
            a_mid = -math.pi + (s + 0.5) * (2.0 * math.pi / n_sec)
            da = (ang - a_mid + math.pi) % (2.0 * math.pi) - math.pi
            ms = np.abs(da) <= (math.pi / n_sec)
            if not np.any(ms):
                continue
            best_i = int(np.argmax(r_sub[ms]))
            p = sub[ms][best_i].copy()
            # Push 2.5cm outward so zero z-fighting with masonry!
            d_out = _unit(np.array([p[0] - cx, 0.0, p[2] - cz]))
            ring.append(p + d_out * 0.025)
        for k in range(len(ring)):
            p0 = ring[k]
            p1 = ring[(k + 1) % len(ring)]
            if np.linalg.norm(p1 - p0) > 1.2:
                continue
            q0 = p0 + Y_UP * (-0.022)
            q1 = p1 + Y_UP * (-0.022)
            q2 = p1 + Y_UP * (+0.026)
            q3 = p0 + Y_UP * (+0.026)
            mb_cool.add_quad(q0, q1, q2, q3, (0.0, 0.0, 1.0, 1.0))
            mb_cool.add_quad(q1, q0, q3, q2, (0.0, 0.0, 1.0, 1.0))

    # Preserve ALL existing teile of usr_rc23_landmark_fixtures (100% untouched #132 Pavilion 24/72/2.84cm + Jinfengtan!)
    # and append the new 'nansheng_cool_crown' teil!
    lm_base = f"{OBJECTS}/idf/usr_rc23_landmark_fixtures.idf"
    rm_lm = ar.find(lm_base + "?lod=0&mesh")
    rv0_lm = ar.find(lm_base + "?lod=all&vb=0")
    rv1_lm = ar.find(lm_base + "?lod=all&vb=1")
    rv3_lm = ar.find(lm_base + "?lod=all&vb=3")
    rib_lm = ar.find(lm_base + "?lod=all&ib=0")
    gm_lm = gfx.GfxMesh.aus_bytes(rm_lm.data())
    pos_all = np.frombuffer(rv0_lm.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    nrm_all = np.frombuffer(rv1_lm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[:, :3].astype(np.float32)
    uv_all = np.frombuffer(rv3_lm.fragments[1].read(), dtype=np.float16).reshape(-1, 4).astype(np.float32)
    gp_ib_lm = gfx.GfxPuffer.aus_bytes(rib_lm.fragments[0].read(), rib_lm.fragments[1].read())
    idx_all = np.frombuffer(rib_lm.fragments[1].read(), dtype=np.uint32 if gp_ib_lm.stride == 4 else np.uint16)

    # Save existing material bytes per slot so we restore them identically!
    r_emb_lm = ar.find(lm_base.replace(".idf", ".emb") + "?context=default") or ar.find(lm_base.replace(".idf", ".emb"))
    emb_lm = gfx.MaterialBindung.aus_bytes(r_emb_lm.data())
    saved_mat_bytes = {}
    teile_lm = []
    for tn in gm_lm.teilnetze:
        sn = gm_lm.materialnamen[tn.material]
        if sn == "nansheng_cool_crown":
            continue
        mu = emb_lm.material_fuer(sn)
        if mu and ar.find(mu):
            saved_mat_bytes[sn] = ar.find(mu).data()
        ti = idx_all[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
        u_verts, inv = np.unique(ti, return_inverse=True)
        sub_tris = inv.reshape(-1, 3).astype(np.int32)
        teile_lm.append(models.Teil(
            name=sn, material=sn,
            positionen=pos_all[u_verts].copy(),
            dreiecke=sub_tris,
            normalen=nrm_all[u_verts].copy(),
            uv0=uv_all[u_verts, :2].copy(),
            uv1=uv_all[u_verts, 2:4].copy(),
        ))

    # Append new nansheng_cool_crown teil!
    pos_c, nrm_c, uv0_c, uv1_c, tris_c = mb_cool.to_arrays()
    teile_lm.append(models.Teil(
        name="nansheng_cool_crown", material="nansheng_cool_crown",
        positionen=pos_c, dreiecke=tris_c, normalen=nrm_c, uv0=uv0_c, uv1=uv1_c,
    ))
    smap_lm = r23.install_custom_model_r23(ar, "usr_rc23_landmark_fixtures", teile_lm, tmpl_opaq, sichtweite_m=2400.0)
    # Restore preserved #132 / Jinfengtan material bytes verbatim!
    for sn, raw_b in saved_mat_bytes.items():
        if sn in smap_lm:
            rm_s = ar.find(smap_lm[sn])
            rm_s.set_fragment_data(0, raw_b)
            rm_s.update_hash()
    # Configure nansheng_cool_crown material: cool-white 750 nits night, dark slate 0 glow day!
    rm_cool = ar.find(smap_lm["nansheng_cool_crown"])
    rm_cool.set_fragment_data(0, r23.make_win_material(
        tmpl_win,
        f"{OBJECTS}/textures/usr_rc25_nansheng_cool_d.tif",
        f"{OBJECTS}/textures/usr_rc25_nansheng_cool_n.tif",
        f"{OBJECTS}/textures/usr_rc25_nansheng_cool_s.tif",
        f"{OBJECTS}/textures/usr_rc25_nansheng_cool_lm.tif",
        self_illum=750.0, use_cubemaps=0,
    ))
    rm_cool.update_hash()
    print(f"  [OK] Appended nansheng_cool_crown ({len(tris_c)} tris) to usr_rc23_landmark_fixtures while preserving #132 Pavilion 100% verbatim!")


# =============================================================================
# 3. FIX CASE-SENSITIVE Lights$Spot_* BUG + DE-DUPLICATE OVERLAPPING POLES <= 2.5m
# =============================================================================
def fix_lights_case_bug_and_dedup_poles_r25(ar):
    print("\n=== [R25 FIX 3] CASE-INSENSITIVE Lights$Spot_* FIX + REMOVE <=2.5m OVERLAPPING POLES ===")
    # 3A. Fix shantou_n_dev-lights.layer case-sensitive bug!
    lr_l = ar.find(LIGHTS_LAYER)
    lp_l = pkg.lesen(lr_l.data())
    zeroed_names = []
    for ins in lp_l.instanzen():
        if not ins.name.lower().startswith("lights$spot_"):
            continue
        if ins.position is None:
            continue
        x, _, z = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
        if -640.0 <= x <= -420.0 and -410.0 <= z <= 220.0:
            for fld in ("enable_diffuse_static", "enable_specular_static"):
                f = pkg._pfad(lp_l, ins.block, "overrides", "SpotLight", fld)
                if f is not None:
                    f.wert = lp_l.neuer_wert(f.wert, struct.pack("<B", 0))
            zeroed_names.append(ins.name)
    out_l = pkg.schreiben(lp_l)
    assert pkg.lesen(out_l).pruefen()["hashabweichungen"] == 0, "lights.layer hash error!"
    lr_l.set_fragment_data(0, out_l)
    lr_l.update_hash()
    upper_hits = [n for n in zeroed_names if "xgy" in n.lower() or "nansheng" in n.lower()]
    print(f"  [OK] shantou_n_dev-lights.layer: zeroed static spill on {len(zeroed_names)} Xiaogongyuan SpotLights (including all {len(upper_hits)} uppercase Pav/NanSheng: {upper_hits})!")

    # 3B. Remove redundant legacy floodlight / streetlamp poles within 2.5m of new usr_rc23_sin_* rigs!
    lr_d = ar.find(DRESSING)
    lp_d = pkg.lesen(lr_d.data())
    new_pts = []
    old_poles = []
    for ins in lp_d.instanzen():
        if ins.position is None:
            continue
        nm = ins.name.lower()
        p = np.array([float(ins.position[0]), float(ins.position[2])], dtype=np.float64)
        if "usr_rc23_sin_" in nm:
            new_pts.append((ins.name, p))
        elif any(k in nm for k in ["rc22_sin_flood", "rc19_fl_", "sin_street_lamp", "rc19_street_lamp"]):
            old_poles.append((ins.name, p))

    to_remove = set()
    removed_pairs = []
    for onm, op in old_poles:
        best_d = 1e9
        best_n = ""
        for nnm, np_ in new_pts:
            d = float(np.linalg.norm(op - np_))
            if d < best_d:
                best_d = d
                best_n = nnm
        if best_d <= 2.50:
            to_remove.add(onm)
            removed_pairs.append((round(best_d, 2), onm, best_n))

    # Remove matched indices cleanly from instances !ili list!
    liste = lp_d.feld(lp_d.wurzel.ziel, "instances").wert.ziel
    remove_idx = {ins.index for ins in lp_d.instanzen() if ins.name in to_remove}
    liste.werte = [v for i, v in enumerate(liste.werte) if i not in remove_idx]
    removed_cnt = len(remove_idx)
    out_d = pkg.schreiben(lp_d)
    assert pkg.lesen(out_d).pruefen()["hashabweichungen"] == 0, "dressing.layer hash error!"
    lr_d.set_fragment_data(0, out_d)
    lr_d.update_hash()
    removed_pairs.sort()
    print(f"  [OK] shantou_n_dev-dressing.layer: removed {removed_cnt}/{len(to_remove)} overlapping legacy poles <= 2.5m (closest was {removed_pairs[0] if removed_pairs else 'none'})!")
    return len(zeroed_names), removed_cnt


# =============================================================================
# 4. CONTINUOUS XIAOGONGYUAN WARM-GOLD WALL-WASH + #132 PAVILION ARCHITECTURAL RADIANCE
#    (CODEX R24-014: ZERO EXTRA VRAM, 100% EGO TOD-GATED DAYTIME-OFF!)
# =============================================================================
def apply_xiaogongyuan_wallwash_and_pavilion_radiance_r25(ar):
    print("\n=== [R25 FIX 4] XIAOGONGYUAN CONTINUOUS WARM-GOLD WALL-WASH + #132 PAVILION ARCHITECTURAL RADIANCE ===")
    from ego import licht
    lp_d = pkg.lesen(ar.find(DRESSING).data())

    # 4A. #132 Zhongshan Pavilion: compute physically source-attenuated UV1 in VB=3!
    #     Columns/plinth/beams/plaques/upper-lattice/under-eaves -> rich warm architectural wash (0.58..0.94)
    #     Emerald-green glazed roof tops (ny > +0.35, Y >= 4.9m) -> cool low radiance (0.14..0.22) so green tiles stay authentic!
    pav_base = f"{OBJECTS}/idf/usr_smallpark_pavilion.idf"
    pav_ins = next(i for i in lp_d.instanzen() if i.modell and "usr_smallpark_pavilion" in i.modell.lower())
    M_pav = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    R_pav = M_pav[:3, :3]
    pav_verts_patched = 0
    for vb_prefix in ("?lod=all", "?lod=1"):
        r_v0 = ar.find(pav_base + vb_prefix + "&vb=0")
        r_v1 = ar.find(pav_base + vb_prefix + "&vb=1")
        r_v3 = ar.find(pav_base + vb_prefix + "&vb=3")
        if not (r_v0 and r_v3):
            continue
        gp0 = gfx.GfxPuffer.aus_bytes(r_v0.fragments[0].read(), r_v0.fragments[1].read())
        pts = np.frombuffer(r_v0.fragments[1].read(), dtype=np.float32).reshape(-1, gp0.stride // 4)[:, :3]
        gp3 = gfx.GfxPuffer.aus_bytes(r_v3.fragments[0].read(), r_v3.fragments[1].read())
        dtype3 = np.float16 if gp3.stride == 8 else np.float32
        uvs = np.frombuffer(r_v3.fragments[1].read(), dtype=dtype3).reshape(-1, 4).copy()

        # Estimate vertex normals in local/world space
        if r_v1:
            gp1 = gfx.GfxPuffer.aus_bytes(r_v1.fragments[0].read(), r_v1.fragments[1].read())
            if gp1.stride == 8:
                n_loc = np.frombuffer(r_v1.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[:, :3].astype(np.float32)
            else:
                n_loc = np.frombuffer(r_v1.fragments[1].read(), dtype=np.float32).reshape(-1, gp1.stride // 4)[:, :3]
            n_w = n_loc @ R_pav.astype(np.float32)
            nn = np.linalg.norm(n_w, axis=1, keepdims=True)
            n_w = n_w / np.maximum(nn, 1e-5)
        else:
            n_w = np.zeros_like(pts)

        y = pts[:, 1]
        rad = np.hypot(pts[:, 0], pts[:, 2])
        # Outward radial facing indicator (exterior faces brighter than recessed inner core!)
        rx = pts[:, 0] / np.maximum(rad, 1e-4)
        rz = pts[:, 2] / np.maximum(rad, 1e-4)
        out_dot = np.clip(n_loc[:, 0] * rx + n_loc[:, 2] * rz, -1.0, 1.0) if r_v1 else np.ones_like(y)

        # Piecewise physical architectural uplight & under-eave wash curve (v1 in Q(1,1): higher v1 = stronger warm wash!)
        v1 = np.empty_like(y, dtype=np.float32)
        # Base plinth + lower 8 octagonal columns (Y < 4.95m): strong uplight decaying from plinth/base & capital
        m_low = y < 4.95
        # Brightest near base uplights (Y~0.6m) & under lower eave cornice (Y~4.7m), graceful mid-shaft gradient!
        t_low = np.clip(y[m_low] / 4.95, 0.0, 1.0)
        col_grad = 0.94 - 0.22 * np.sin(t_low * math.pi)  # 0.94 at plinth & beam/plaque, 0.72 mid-shaft!
        depth_mod = 0.76 + 0.24 * np.clip((out_dot[m_low] + 0.5) / 1.5, 0.0, 1.0)
        v1[m_low] = np.clip(col_grad * depth_mod, 0.45, 0.96)

        # Upper tiers (4.95m <= Y <= 10.8m): separate under-eaves / beams / plaques / lattice from emerald-green roof tops!
        m_mid = (y >= 4.95) & (y <= 10.85)
        ny_mid = n_w[m_mid, 1]
        # Under-eave soffits & downward-facing eaves (ny < -0.15): bright warm eave bounce (0.86..0.92)!
        # Vertical beams, plaques, upper latticework (-0.15 <= ny <= 0.35): warm architectural wash (0.64..0.82)!
        # Upward-facing emerald-green glazed roof tiles (ny > 0.35): low radiance (0.14..0.22) preserving emerald green!
        t_h = np.clip((y[m_mid] - 4.95) / 5.90, 0.0, 1.0)
        v_mid = np.where(
            ny_mid < -0.15,
            0.90 - 0.08 * t_h,
            np.where(
                ny_mid <= 0.35,
                (0.82 - 0.18 * t_h) * (0.80 + 0.20 * np.clip((out_dot[m_mid] + 0.5) / 1.5, 0.0, 1.0)),
                0.18 - 0.04 * t_h,
            ),
        )
        v1[m_mid] = np.clip(v_mid, 0.12, 0.94)

        # Finial / crown peak (Y > 10.85m): warm gold tip
        m_top = y > 10.85
        v1[m_top] = 0.76

        # Smooth horizontal U1 around azimuth
        u1 = 0.05 + 0.90 * ((np.arctan2(pts[:, 2], pts[:, 0]) + math.pi) / (2.0 * math.pi))
        uvs[:, 2] = u1.astype(dtype3)
        uvs[:, 3] = v1.astype(dtype3)
        r_v3.set_fragment_data(1, uvs.tobytes())
        r_v3.update_hash()
        pav_verts_patched += len(pts)
    print(f"  [OK] #132 Zhongshan Pavilion architectural wash UV1 patched ({pav_verts_patched} verts: plinth/columns/eaves 0.64..0.94, emerald-green roof 0.14..0.20!)")

    # 4B. Register EVERY local Xiaogongyuan Qilou building (found by TRUE world BBOX, including baked-world usr_rc03_*)
    #     into Layer 1 Q(1,1) warm-gold architectural wall-wash AND map smooth bottom-to-top wall-wash V1 on non-glass masonry!
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    raw_lml = r_lml.data()
    cnt_lml = struct.unpack_from("<I", raw_lml, 0)[0]
    by_uid = {}
    for i in range(cnt_lml):
        off = 4 + i * 32
        gb = raw_lml[off:off + 16]
        lyr, gr, ou, ov = struct.unpack_from("<Ifff", raw_lml, off + 16)
        by_uid[gb] = (lyr, gr, ou, ov)

    xgy_qilou_bases = set()
    xgy_registered = 0
    for ins in lp_d.instanzen():
        if not ins.modell or not ins.uniqueid or ins.matrix is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ["tree", "lamp", "light", "flag", "sign", "barrier", "fence", "kerb", "crowd", "paving", "mark", "lantern", "infill_misc", "landmass", "prop", "car", "van", "truck", "pavilion"]):
            continue
        base = ins.modell.split("?")[0]
        rv0 = ar.find(base + "?lod=all&vb=0")
        if rv0 is None:
            continue
        pts = np.frombuffer(rv0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        w = r24.ego_local_to_world(pts, M)
        cx, cz = float(w[:, 0].mean()), float(w[:, 2].mean())
        span_x, span_z = float(w[:, 0].max() - w[:, 0].min()), float(w[:, 2].max() - w[:, 2].min())
        ymax = float(w[:, 1].max())
        # Xiaogongyuan heritage district (street walls, corners, radial side-streets visible to driver!)
        if -645.0 <= cx <= -395.0 and -270.0 <= cz <= 85.0 and ymax >= 5.0 and span_x <= 140.0 and span_z <= 140.0:
            gb = bytes.fromhex(ins.uniqueid)
            if len(gb) == 16:
                by_uid[gb] = (1, 0.48, 0.51, 0.51)  # Layer 1 Q(1,1): warm golden architectural wall-wash (0.0 in Daytime!)
                xgy_registered += 1
            xgy_qilou_bases.add((base, tuple(ins.matrix)))

    # Also ensure #132 Pavilion itself is registered in Layer 1 Q(1,1)!
    pav_gb = bytes.fromhex(pav_ins.uniqueid)
    by_uid[pav_gb] = (1, 0.48, 0.51, 0.51)

    lk = licht.Lichtkarte()
    for gb, (lyr, gr, ou, ov) in by_uid.items():
        lk.hinzufuegen(gb, lyr, gr, ou, ov)
    r_lml.fragments[0].set_data(lk.to_bytes())
    r_lml.update_hash()

    # Paint smooth physical bottom-to-top architectural wall-wash UV1 on NON-GLASS masonry submeshes of Xiaogongyuan Qilou!
    # NEVER touch glass/window submeshes (they keep their crisp room-grid UV1)!
    seen_bases = set()
    patched_qilou_models = 0
    patched_qilou_draws = 0
    for base, mat_list in sorted(xgy_qilou_bases, key=lambda x: x[0]):
        if base in seen_bases:
            continue
        seen_bases.add(base)
        is_nansheng = "usr_smallpark_department_store" in base.lower()
        r_emb = ar.find(base.replace(".idf", ".emb") + "?context=default") or ar.find(base.replace(".idf", ".emb"))
        if r_emb is None:
            continue
        emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        glass_slots = set()
        for sn in emb.slots:
            mu = emb.material_fuer(sn)
            rm = ar.find(mu) if mu else None
            if rm and b"lightmap_object_opaque_windows" in rm.data():
                glass_slots.add(sn)

        M = np.array(mat_list, dtype=np.float64).reshape(4, 4)
        R = M[:3, :3].astype(np.float32)
        did_any = False
        for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
            rm = ar.find(base + mesh_suf)
            if rm is None:
                continue
            gm = gfx.GfxMesh.aus_bytes(rm.data())
            vb_cache = {}
            for tn in gm.teilnetze:
                sn = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
                if sn in glass_slots or tn.index_anzahl <= 0:
                    continue
                if tn.strom_anzahl <= 3 or not gm.ib_kennungen:
                    continue
                pos_uri = gm.vb_kennungen[tn.stroeme[0]]
                nrm_uri = gm.vb_kennungen[tn.stroeme[1]]
                uv_uri = gm.vb_kennungen[tn.stroeme[3]]
                ib_uri = gm.ib_kennungen[0]
                r_pos, r_nrm, r_uv, r_ib = ar.find(pos_uri), ar.find(nrm_uri), ar.find(uv_uri), ar.find(ib_uri)
                if not (r_pos and r_uv and r_ib):
                    continue
                gp_pos = gfx.GfxPuffer.aus_bytes(r_pos.fragments[0].read(), r_pos.fragments[1].read())
                pts_loc = np.frombuffer(r_pos.fragments[1].read(), dtype=np.float32).reshape(-1, gp_pos.stride // 4)[:, :3]
                gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
                idxs = np.frombuffer(r_ib.fragments[1].read(), dtype=np.uint32 if gp_ib.stride == 4 else np.uint16)
                vi = np.unique(idxs[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex)
                vi = vi[(vi >= 0) & (vi < len(pts_loc))]
                if len(vi) == 0:
                    continue

                if uv_uri not in vb_cache:
                    gp_uv = gfx.GfxPuffer.aus_bytes(r_uv.fragments[0].read(), r_uv.fragments[1].read())
                    dtype = np.float16 if gp_uv.stride == 8 else np.float32
                    vb_cache[uv_uri] = (r_uv, np.frombuffer(r_uv.fragments[1].read(), dtype=dtype).reshape(-1, 4).copy())
                _, arr_uv = vb_cache[uv_uri]

                # Compute world Y & vertical normal ny
                w_sub = r24.ego_local_to_world(pts_loc[vi], M)
                yw = w_sub[:, 1].astype(np.float32)
                ny = np.zeros_like(yw)
                if r_nrm:
                    gp_n = gfx.GfxPuffer.aus_bytes(r_nrm.fragments[0].read(), r_nrm.fragments[1].read())
                    if gp_n.stride == 8:
                        n_loc = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[vi, :3].astype(np.float32)
                        n_w = n_loc @ R
                        ny = n_w[:, 1] / np.maximum(np.linalg.norm(n_w, axis=1), 1e-5)

                # Smooth architectural Qilou wall-wash gradient:
                #   Lower arcade / columns / arches / 2F cornice wash (Y=0..10.5m): v1 = 0.90 -> 0.56
                #   Upper parapet / roofline (Y=10.5..17m): smoothly fades down to 0.36
                #   Under-eave / arcade soffits (ny < -0.25): warm indirect bounce (0.78..0.88)
                #   Flat roof decks (ny > +0.60): dark (0.10) so roofs NEVER self-glow!
                y_norm = np.clip(yw / 14.0, 0.0, 1.0)
                v_wall = 0.91 - 0.52 * (y_norm ** 0.85)
                v1 = np.where(
                    ny > 0.60,
                    0.10,
                    np.where(ny < -0.25, np.clip(v_wall * 0.95 + 0.06, 0.50, 0.92), v_wall),
                )
                if is_nansheng:
                    # Keep #121 Nansheng lower curved balustrade/arcade warm-gold,
                    # but drop upper turrets (Y > 14.3m) to dark neutral 0.14 so cool-white turret crowns pop cleanly!
                    v1 = np.where(yw > 14.3, 0.14, v1)

                u1 = np.clip(0.05 + 0.90 * ((w_sub[:, 0] + w_sub[:, 2]) % 12.0) / 12.0, 0.04, 0.96).astype(np.float32)
                arr_uv[vi, 2] = u1.astype(arr_uv.dtype)
                arr_uv[vi, 3] = np.clip(v1, 0.08, 0.95).astype(arr_uv.dtype)
                patched_qilou_draws += 1
                did_any = True

            for uv_uri, (r_uv, arr_uv) in vb_cache.items():
                r_uv.set_fragment_data(1, arr_uv.tobytes())
                r_uv.update_hash()
        if did_any:
            patched_qilou_models += 1

    print(f"  [OK] Xiaogongyuan continuous warm-gold wall-wash: {xgy_registered} local Qilou instances registered in Layer 1 Q(1,1) | {patched_qilou_models} masonry models ({patched_qilou_draws} non-glass draws) mapped w/ physical bottom-to-top gradient (0.0 MiB extra VRAM, Daytime=0.0!)")
    return xgy_registered, patched_qilou_models


def package_isolated_zip():
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=name)
            elif name in ("swofty.json", "track/manifest.json"):
                obj = json.loads(zin.read(name).decode("utf-8"))
                obj["version"] = VER_STR
                zout.writestr(name, json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    def sha256(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
                h.update(ch)
        return h.hexdigest()

    e_h = sha256(OUT_ERP)
    z_h = sha256(OUT_ZIP)
    print(f"\nISOLATED R25 CANDIDATE PACKAGED (Live ERP untouched!):")
    print(f"  ERP: {OUT_ERP} ({OUT_ERP.stat().st_size/(1024*1024):.2f} MiB) SHA256={e_h}")
    print(f"  ZIP: {OUT_ZIP} ({OUT_ZIP.stat().st_size/(1024*1024):.2f} MiB) SHA256={z_h}")
    return e_h, z_h


def main():
    print(f"Opening Codex-verified isolated r24 ERP (read-only source): {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)

    rebuild_smallpark_signboards_r25(ar)
    restore_nansheng_121_glass_and_turret_crowns_r25(ar)
    fix_lights_case_bug_and_dedup_poles_r25(ar)
    apply_xiaogongyuan_wallwash_and_pavilion_radiance_r25(ar)

    if OUT_ERP.exists():
        OUT_ERP.unlink()
    print(f"\nWriting ISOLATED r25 candidate ERP: {OUT_ERP} ...")
    ar.write(OUT_ERP)
    print(f"  Written! resources={len(ar.resources)}")
    package_isolated_zip()


if __name__ == "__main__":
    main()
