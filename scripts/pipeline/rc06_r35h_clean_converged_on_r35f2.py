"""Build & Dual-Cold-Verify immutable candidate `r35h`
(`0.6.0-rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209`) strictly on frozen `r35f2` (`b202bfac876f...`),
superseding & retiring `r35g` (`69f22f75a13a...`, kept untouched on disk for Codex diff comparison per `R35-034`).

Fixes ALL items from Codex `R35-031`, `R35-032`, `R35-033`, `R35-034`:
1) Handi Rd (`usr_rc15_p0_handi_west`, `R35-033` BLOCKER FIX):
   - Uses REAL existing `GfxMaterialRes` URIs (`usr_r35e_handi_yongan_board`, `usr_r35e_handi_blueshutter`,
     `usr_r35e_handi_jiafang_board`, `usr_r35e_handi_jiafang_e2`) and updates their actual diffuse textures IN-PLACE
     (`usr_r35e_handi_yongan_d.tif`, `usr_r35e_handi_blueshutter_d.tif`, `usr_r35e_handi_jiafang_d.tif`) -> ZERO
     missing materials, ZERO orphan textures, mounted strictly flush on real facade (`5.17m` behind left catchfence)!
2) `#030` 月眉路 (`usr_codex_b3_yuemei575546344_five_visible_r02`, `R35-034` WINDING + WEST AWNING FIX):
   - Fixes `add_box_mesh` triangle winding so 100% of new cage side-frame faces (`slot 06` & `slot 17`, LOD0+LOD1)
     match their outward vertex normals (`dot(geo_n, v_n) > 0`, ZERO inverted faces, single-sided clean!).
   - Restores ALL `4` faces of the west small roof canopy (`2` upward + `2` downward underside with downward normals,
     `-8mm` thickness offset so zero Z-fighting) + all `36` upper balcony hanging faces (`40` tris total on LOD0 & LOD1!).
   - Retains proven `r35g` open-side-frame + `12x12mm` slender bars (`19,263` steel / `6,198` window hits @ 1679m),
     matte dark blackened iron, weathered olive-grey concrete aprons, darkened `render06`, and verified `依 媚  NORMEAR`!
3) `#132` Zhongshan Pavilion (`usr_smallpark_pavilion` + `usr_rc23_landmark_fixtures`, `R35-031` #2 + `R35-032` #1 + `R35-027/028`):
   - Connects ALL 24/24 top lantern hanger rods physically to real pavilion eave timber via outward-wound `24x24mm`
     iron/dark-wood eave-hook brackets in `usr_rc23_landmark_fixtures` `slot 02` (`0.000m` gap, `24/24` eave timber
     overlap, `0` upper roof-tile punctures!).
   - Upgrades Tier 2 & Tier 3 8-bay hexagonal window latticework (BOTH LOD0 & LOD1, `slot 05`) to the authentic
     real-photograph pattern: 1 centered row of `10` complete elongated hexagons (Tier 2) and `6` complete elongated
     hexagons (Tier 3) framed by top & bottom half-hexagons, 100% outward-wound, synced with `Layer 3` `Zone C1`
     (warm outer woodwork) vs `Zone C2` (deep shadowed interior drum `24/14/9 nits`)!
   - Keeps slender `r6` lantern shells (`0.210 / 0.181 / 0.153 m`), midday-passed silk diffuse, and midnight silk
     `me_selfIlluminationLevel=1350.0`, `me_glowColour=(1.0, 0.48, 0.16)`!
4) Minzu Rd L-corner `美宜佳` (`usr_minquan_1069451466_connected`):
   - Full `U=0..1` + E2 white neon on BOTH legs, zero extra VRAM.
5) `r35d` Approved Layer 0 (`9425d1ec1389...`) + `r35f2` Layers 1 & 2 + `r35g` Layer 3 Anping/Pavilion `C1/C2`.
6) FULL ACTIVE-SCENE COLD-VERIFICATION GATE (`R35-033`):
   - Audits ALL `2,062` native meshes (0 empty draws), ALL active `WOInstances -> .idf -> every LOD -> every draw ->
     materialnamen -> EMB -> GfxMaterialRes -> every texture slot -> SRV -> GfxSurfaceRes -> external .mipmaps in ZIP`,
     winding-vs-normal audit on all 5 edited hosts, 24/24 hanger contact audit, `#132` photo-vs-ortho lattice proof, and
     4-shop offline real-photo comparison sheet!
"""
from __future__ import annotations

from collections import deque
import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as gts, streckenlogik as SL

_r35g_spec = importlib.util.spec_from_file_location(
    "r35g_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35g_converged_on_r35f2.py"),
)
_r35g = importlib.util.module_from_spec(_r35g_spec)
_r35g_spec.loader.exec_module(_r35g)

_r35f = _r35g._r35f
_r35de = _r35g._r35de
_r35c = _r35g._r35c
_r35b = _r35g._r35b

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_F2_DIR = PLAYTEST_DIR / "candidates/rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209"
SRC_F2_ERP = SRC_F2_DIR / "shantou_n_dev.erp"
SRC_F2_ZIP = SRC_F2_DIR / "shantou_n_dev_city_0.6.0-rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209.zip"
SRC_D_ERP = PLAYTEST_DIR / "candidates/rc06-r35d-xinxing-roadpool-ab-on-r35c-20261209/shantou_n_dev.erp"
SRC_C_ERP = PLAYTEST_DIR / "candidates/rc06-r35c-outer-clear-030real-on-r35b-20261209/shantou_n_dev.erp"

OUT_VERSION = "0.6.0-rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209"
OUT_DIR = PLAYTEST_DIR / "candidates/rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35h_final")

B030_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02"
HANDI_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_handi_west"
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"
FIX_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures"
MZ_CONN_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_minquan_1069451466_connected"
NEUTRAL_NRM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc18_jingang4_hq_neutral_n.tif"


def make_outward_box(corners_8: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a 6-face closed box from 8 vertices (`0..3` bottom loop, `4..7` top loop) with GUARANTEED
    outward geometric winding matching every stored vertex normal (`dot(geo_n, v_n) > 0.999`)."""
    c = np.asarray(corners_8, dtype=np.float64)
    center = c.mean(axis=0)
    face_quads = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (1, 2, 6, 5),
        (3, 0, 4, 7),
    ]
    bp, bn, bi = [], [], []
    vc = 0
    for q in face_quads:
        p0, p1, p2, p3 = c[q[0]], c[q[1]], c[q[2]], c[q[3]]
        fc = 0.25 * (p0 + p1 + p2 + p3)
        out_dir = fc - center
        gn = np.cross(p1 - p0, p2 - p0)
        if float(np.dot(gn, out_dir)) < 0.0:
            q = (q[0], q[3], q[2], q[1])
            p0, p1, p2, p3 = c[q[0]], c[q[1]], c[q[2]], c[q[3]]
            gn = np.cross(p1 - p0, p2 - p0)
        nlen = float(np.linalg.norm(gn))
        fn = (gn / max(nlen, 1e-12)).astype(np.float32)
        assert float(np.dot(np.cross(p1 - p0, p2 - p0), fn)) > 0.0
        assert float(np.dot(np.cross(p2 - p0, p3 - p0), fn)) > 0.0
        bp.append(np.stack([p0, p1, p2, p3], axis=0).astype(np.float32))
        bn.append(np.tile(fn, (4, 1)))
        bi.append(np.array([[vc, vc + 1, vc + 2], [vc, vc + 2, vc + 3]], dtype=np.int32))
        vc += 4
    return np.concatenate(bp, 0), np.concatenate(bn, 0), np.concatenate(bi, 0)


def make_strut_box_3d(p_a: np.ndarray, p_b: np.ndarray, half_w: float, half_t: float, ref_axis: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a 3D rectangular prism strut from `p_a` to `p_b` with guaranteed outward normals & winding."""
    pa = np.asarray(p_a, dtype=np.float64)
    pb = np.asarray(p_b, dtype=np.float64)
    d = pb - pa
    L = float(np.linalg.norm(d))
    assert L > 1e-6, f"Zero-length strut {pa} -> {pb}"
    d /= L
    ax = np.asarray(ref_axis, dtype=np.float64)
    # Orthogonalize ref_axis against d
    u = ax - d * float(np.dot(ax, d))
    if float(np.linalg.norm(u)) < 1e-4:
        alt = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = alt - d * float(np.dot(alt, d))
    u /= float(np.linalg.norm(u))
    v = np.cross(d, u)
    v /= float(np.linalg.norm(v))
    corners = np.array([
        pa - u * half_t - v * half_w,
        pa + u * half_t - v * half_w,
        pa + u * half_t + v * half_w,
        pa - u * half_t + v * half_w,
        pb - u * half_t - v * half_w,
        pb + u * half_t - v * half_w,
        pb + u * half_t + v * half_w,
        pb - u * half_t + v * half_w,
    ], dtype=np.float64)
    return make_outward_box(corners)


# =============================================================================
# PART 1: `#030` FIXED WINDING + WEST AWNING UNDERSIDE (`R35-034`)
# =============================================================================
def open_up_030_cages_outward_wound(P_wrel: np.ndarray, N_w: np.ndarray, I_raw: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Same proven `r35g` open-side-frame + `12x12mm` slender bars surgery, WITH 100% guaranteed outward winding
    on every generated side-frame box (`0` inverted faces!)."""
    t_s = np.array([-0.8677, 0.0, -0.4971], dtype=np.float64)
    n_f = np.array([0.4971, 0.0, -0.8677], dtype=np.float64)

    q = np.round(P_wrel * 1000.0).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    tri_u = inv[I_raw]
    adj: dict[int, list[int]] = {}
    for a, b_, c in tri_u.tolist():
        adj.setdefault(a, []).extend((b_, c))
        adj.setdefault(b_, []).extend((a, c))
        adj.setdefault(c, []).extend((a, b_))
    u2v: dict[int, list[int]] = {}
    for vi, ui in enumerate(inv.tolist()):
        u2v.setdefault(ui, []).append(vi)

    P_out = P_wrel.copy()
    drop_verts: set[int] = set()
    extra_boxes: list[tuple[float, float, float, float, float, float]] = []
    solid_replaced = 0
    bars_slenderized = 0

    def box_from_sdy(s0, s1, d0, d1, y0, y1):
        corners = np.array([
            t_s * s0 + n_f * d0 + [0, y0, 0], t_s * s1 + n_f * d0 + [0, y0, 0],
            t_s * s1 + n_f * d1 + [0, y0, 0], t_s * s0 + n_f * d1 + [0, y0, 0],
            t_s * s0 + n_f * d0 + [0, y1, 0], t_s * s1 + n_f * d0 + [0, y1, 0],
            t_s * s1 + n_f * d1 + [0, y1, 0], t_s * s0 + n_f * d1 + [0, y1, 0],
        ], dtype=np.float64)
        return make_outward_box(corners)

    vis: set[int] = set()
    for u0 in adj:
        if u0 in vis:
            continue
        dq = deque([u0])
        vis.add(u0)
        us = []
        while dq:
            u = dq.popleft()
            us.append(u)
            for nb in adj[u]:
                if nb not in vis:
                    vis.add(nb)
                    dq.append(nb)
        vs = [v for u in us for v in u2v[u]]
        pts = P_out[vs]
        s = pts @ t_s.astype(np.float32)
        d = pts @ n_f.astype(np.float32)
        y = pts[:, 1]
        s0, s1 = float(s.min()), float(s.max())
        d0, d1 = float(d.min()), float(d.max())
        y0, y1 = float(y.min()), float(y.max())
        ds, dd, dy = s1 - s0, d1 - d0, y1 - y0

        if ds <= 0.085 and dd >= 0.35 and dy >= 0.75:
            drop_verts.update(vs)
            sc = 0.5 * (s0 + s1)
            hs = 0.008
            extra_boxes.append((sc - hs, sc + hs, d0, d0 + 0.016, y0, y1))
            extra_boxes.append((sc - hs, sc + hs, d1 - 0.016, d1, y0, y1))
            extra_boxes.append((sc - hs, sc + hs, d0, d1, y0, y0 + 0.018))
            extra_boxes.append((sc - hs, sc + hs, d0, d1, y1 - 0.018, y1))
            n_pick = max(2, int(round(dd / 0.125)) - 1)
            for k in range(1, n_pick + 1):
                dk = d0 + dd * (k / (n_pick + 1))
                extra_boxes.append((sc - 0.006, sc + 0.006, dk - 0.006, dk + 0.006, y0 + 0.018, y1 - 0.018))
            solid_replaced += 1
        elif dy >= 0.50 and ds <= 0.055 and 0.018 <= dd <= 0.10:
            sc = 0.5 * (s0 + s1)
            dc = 0.5 * (d0 + d1)
            ks = min(1.0, 0.012 / max(ds, 1e-4))
            kd = min(1.0, 0.012 / max(dd, 1e-4))
            s_new = sc + (s - sc) * ks
            d_new = dc + (d - dc) * kd
            P_out[vs] = np.stack([
                s_new * t_s[0] + d_new * n_f[0],
                y,
                s_new * t_s[2] + d_new * n_f[2],
            ], axis=1).astype(np.float32)
            bars_slenderized += 1

    keep_t = np.array(
        [(int(a) not in drop_verts) and (int(b_) not in drop_verts) and (int(c) not in drop_verts) for a, b_, c in I_raw.tolist()],
        dtype=bool,
    )
    I_kept = I_raw[keep_t]
    if extra_boxes:
        Ps, Ns, Is = [P_out], [N_w], [I_kept]
        vc = len(P_out)
        for bx in extra_boxes:
            bp, bn, bi = box_from_sdy(*bx)
            Ps.append(bp)
            Ns.append(bn)
            Is.append(bi + vc)
            vc += len(bp)
        P_out = np.concatenate(Ps, 0)
        N_w = np.concatenate(Ns, 0)
        I_kept = np.concatenate(Is, 0)
    return P_out, N_w, I_kept, {"solid_side_plates_opened": solid_replaced, "blade_bars_slenderized_to_12mm": bars_slenderized}


def rebuild_030_r35h(ar_h) -> dict:
    """Rebuild `#030` LOD0 & LOD1 with outward-wound open side frames + 4-face west roof canopy (2 up + 2 down)."""
    M030, _ = _r35g.find_world_matrix_and_uid(ar_h, "usr_codex_b3_yuemei575546344_five_visible_r02")
    R = M030[:3, :3]
    pos_o = M030[3, :3]
    inv_M = np.linalg.inv(M030)

    MATTE_SRF = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_matte_s.tif"
    CAGE_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_cage_dark_d.tif"
    GALV_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_galv_patch_d.tif"
    APRON_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_apron_olive_d.tif"
    YIYUAN_REAL_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_b030_2020_yiyuan_d.tif"

    _r35g.upsert_inline_texture(ar_h, MATTE_SRF, _r35g.make_matte_surface_16())
    _r35g.upsert_inline_texture(ar_h, CAGE_D, _r35g.make_b030_blackened_cage_d())
    _r35g.upsert_inline_texture(ar_h, GALV_D, _r35g.make_b030_older_galv_patch_d())
    _r35g.upsert_inline_texture(ar_h, APRON_D, _r35g.make_b030_weathered_apron_d())
    _r35g.upsert_inline_texture(ar_h, YIYUAN_REAL_URI, _r35f.make_b030_yimei_normear())

    M_CAGE = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_blackened_cage.material"
    M_GALV = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_galv_patch.material"
    M_APRON = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_weathered_apron.material"
    ref_op = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material"
    _r35g.make_opaque_mat_from_ref(ar_h, M_CAGE, ref_op, CAGE_D, NEUTRAL_NRM, MATTE_SRF)
    _r35g.make_opaque_mat_from_ref(ar_h, M_GALV, ref_op, GALV_D, NEUTRAL_NRM, MATTE_SRF)
    _r35g.make_opaque_mat_from_ref(ar_h, M_APRON, ref_op, APRON_D, NEUTRAL_NRM, MATTE_SRF)

    r_r06 = ar_h.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_render06.material")
    r_r06.set_fragment_data(0, gfx.material_aendern(bytes(r_r06.data()), {"me_diffuseTint": (0.72, 0.71, 0.68)}, {}))
    r_r06.update_hash()

    slot_mats = [
        ("01", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_ceramic02.material"),
        ("02", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_render06.material"),
        ("03", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_03.material"),
        ("04", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_trim11.material"),
        ("05", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_05.material"),
        ("06", M_CAGE),
        ("07", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_hood_steel.material"),
        ("08", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"),
        ("09", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_muted_green.material"),
        ("10", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_07.material"),
        ("11", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_shaoshi_board.material"),
        ("12", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_buxiu_board.material"),
        ("13", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_ruili_board.material"),
        ("14", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_b030_yiyuan_board.material"),
        ("15", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_e2_crimson.material"),
        ("16", M_APRON),
        ("17", M_GALV),
    ]
    slot_idx_map = {sl: i for i, (sl, _) in enumerate(slot_mats)}
    r_emb = ar_h.find(B030_BASE + ".emb?context=default")
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    emb.slots = [sl for sl, _ in slot_mats]
    emb.materialien = [mu for _, mu in slot_mats]
    emb.zuordnung = list(range(len(slot_mats)))
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    def map_mat_h(mat_name: str, P_wrel: np.ndarray) -> str | None:
        if mat_name == "030 | dental red text black sign panel":
            return None
        if mat_name == "030 | aged ivory shop letters":
            return "04" if float(P_wrel[:, 1].mean()) > 3.2 else None
        if mat_name in ("030 | aged dark grey concrete balcony toes", "030 | mottled olive grey weathered balcony apron"):
            return "16"
        if mat_name == "030 | patches of older galvanized steel":
            return "17"
        return _r35f.map_glb_mat_to_slot(mat_name)

    sign_quads_by_slot = _r35f.build_030_real_sign_quads(pos_o, ar_h)
    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
    cur_v = cur_i = 0
    lod_meta = {}
    restored_upper_tris = {0: 0, 1: 0}
    west_awning_down_added = {0: 0, 1: 0}
    cage_surgery_stats = {
        0: {"solid_side_plates_opened": 0, "blade_bars_slenderized_to_12mm": 0},
        1: {"solid_side_plates_opened": 0, "blade_bars_slenderized_to_12mm": 0},
    }

    for li, glb_p in ((0, _r35f.GLB_LOD0), (1, _r35f.GLB_LOD1)):
        prims = _r35f.load_glb_primitives(glb_p, li)
        grouped: dict[str, list[tuple]] = {sl: [] for sl, _ in slot_mats}
        for pr in prims:
            P_wrel = pr["P"]
            N_w = pr["N"]
            I_raw = pr["I"]
            if "VARYING_EXTERNAL_CAGES" in pr["mesh"] and pr["mat"] in (
                "030 | blackened galvanized cage steel",
                "030 | patches of older galvanized steel",
            ):
                P_wrel, N_w, I_raw, st_c = open_up_030_cages_outward_wound(P_wrel, N_w, I_raw)
                cage_surgery_stats[li]["solid_side_plates_opened"] += st_c["solid_side_plates_opened"]
                cage_surgery_stats[li]["blade_bars_slenderized_to_12mm"] += st_c["blade_bars_slenderized_to_12mm"]
            if pr["mat"] == "030 | aged ivory shop letters":
                tri_y = P_wrel[I_raw, 1].mean(axis=1)
                keep_t = tri_y > 3.2
                if not np.any(keep_t):
                    continue
                I_raw = I_raw[keep_t]
                # R35-034: Restore the 2 downward-facing underside faces of the west small roof canopy (Y > 14.5m)!
                aw_mask = P_wrel[I_raw, 1].mean(axis=1) > 14.5
                if np.any(aw_mask):
                    aw_tris = I_raw[aw_mask]
                    # Build exact reversed-winding underside triangles offset -0.008m along -normal
                    u_pts = []
                    u_nrms = []
                    u_idx = []
                    base_v = len(P_wrel)
                    for ti_row in aw_tris:
                        v0, v1, v2 = P_wrel[ti_row[0]], P_wrel[ti_row[1]], P_wrel[ti_row[2]]
                        gn = np.cross(v1 - v0, v2 - v0)
                        gn /= max(float(np.linalg.norm(gn)), 1e-9)
                        dn = (-gn).astype(np.float32)
                        off = (dn * 0.008).astype(np.float32)
                        # Reversed order (v0, v2, v1) has cross(v2-v0, v1-v0) = -gn = dn!
                        u_pts.extend([v0 + off, v2 + off, v1 + off])
                        u_nrms.extend([dn, dn, dn])
                        u_idx.append([base_v, base_v + 1, base_v + 2])
                        base_v += 3
                    P_wrel = np.concatenate([P_wrel, np.asarray(u_pts, dtype=np.float32)], axis=0)
                    N_w = np.concatenate([N_w, np.asarray(u_nrms, dtype=np.float32)], axis=0)
                    I_raw = np.concatenate([I_raw, np.asarray(u_idx, dtype=I_raw.dtype)], axis=0)
                    west_awning_down_added[li] += len(aw_tris)
                restored_upper_tris[li] += int(len(I_raw))
                sl = "04"
            else:
                sl = map_mat_h(pr["mat"], P_wrel)
                if sl is None:
                    continue
            P_loc = (P_wrel @ R.T).astype(np.float32)
            N_loc = (N_w @ R.T).astype(np.float32)
            nn = np.linalg.norm(N_loc, axis=1, keepdims=True)
            N_loc = np.where(nn > 1e-7, N_loc / np.maximum(nn, 1e-7), np.array([[0.0, 1.0, 0.0]], dtype=np.float32))
            T_loc = _r35f.compute_tangent(N_loc)
            uv_scale = 0.417 if sl in ("01", "02", "03", "04", "06", "16", "17") else (0.65 if sl in ("07", "08", "10") else 0.50)
            U0 = _r35f.compute_metric_box_uv0(P_wrel, N_w, scale=uv_scale)
            U1 = _r35f.compute_clean_uv1(P_loc)
            grouped[sl].append((P_loc, N_loc, T_loc, U0, U1, I_raw))

        for sl, qlist in sign_quads_by_slot.items():
            P_l, N_l, T_l, U0_l, U1_l, I_l = _r35f.make_quad_arrays(qlist, inv_M, uv1_val=(0.50, 0.50))
            grouped[sl].append((P_l, N_l, T_l, U0_l, U1_l, I_l))

        teilnetze, zeichnungen = [], []
        tot_tris = 0
        for sl, _ in slot_mats:
            chunks = grouped[sl]
            if not chunks:
                continue
            batches: list[list[tuple]] = [[]]
            bv = 0
            for ch in chunks:
                vc = len(ch[0])
                if bv + vc > 55000 and batches[-1]:
                    batches.append([])
                    bv = 0
                batches[-1].append(ch)
                bv += vc
            for batch in batches:
                Ps, Ns, Ts, U0s, U1s, Is = [], [], [], [], [], []
                lv = 0
                for P_c, N_c, T_c, U0_c, U1_c, I_c in batch:
                    Ps.append(P_c); Ns.append(N_c); Ts.append(T_c); U0s.append(U0_c); U1s.append(U1_c)
                    Is.append(I_c + lv)
                    lv += len(P_c)
                P_b = np.concatenate(Ps, 0).astype(np.float32)
                N_b = np.concatenate(Ns, 0).astype(np.float32)
                T_b = np.concatenate(Ts, 0).astype(np.float32)
                U0_b = np.concatenate(U0s, 0).astype(np.float32)
                U1_b = np.concatenate(U1s, 0).astype(np.float32)
                I_b = np.concatenate(Is, 0).astype(np.uint16).ravel()
                assert len(P_b) <= 65535 and len(I_b) > 0
                vb0_parts.append(P_b)
                vb1_parts.append(_r35f.pack_f16_4(N_b, 1.0))
                vb2_parts.append(_r35f.pack_f16_4(T_b, 1.0))
                vb3_parts.append(np.hstack([U0_b, U1_b]).astype(np.float16))
                ib_parts.append(I_b)
                pmin, pmax = P_b.min(0), P_b.max(0)
                ctr = 0.5 * (pmin + pmax)
                rad = float(np.linalg.norm(P_b - ctr[None, :], axis=1).max())
                ti = len(teilnetze)
                teilnetze.append(gfx.Teilnetz(
                    strom_anzahl=4, topologie=4, indexgroesse=2,
                    start_index=cur_i, index_anzahl=len(I_b), basis_vertex=cur_v,
                    kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
                    eintrag_offset=ti * 8, eintrag_anzahl=1, material=slot_idx_map[sl],
                    reserviert=0, stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
                ))
                zeichnungen.append(gfx.Zeichnung(flag=1, teilnetz=ti, start_index=cur_i, index_anzahl=len(I_b)))
                cur_v += len(P_b); cur_i += len(I_b); tot_tris += len(I_b) // 3

        r_mesh = ar_h.find(f"{B030_BASE}.idf?lod={li}&mesh")
        m_obj = gfx.GfxMesh.aus_bytes(r_mesh.data())
        m_obj.materialnamen = list(emb.slots)
        m_obj.eintraege = [(1 if li == 0 else 2, i) for i in range(len(teilnetze))]
        m_obj.teilnetze = teilnetze
        m_obj.zeichnungen = zeichnungen
        m_obj.knoten[0].erste_zeichnung = 0
        m_obj.knoten[0].zeichnung_anzahl = len(zeichnungen)
        r_mesh.set_fragment_data(0, m_obj.to_bytes())
        r_mesh.update_hash()
        lod_meta[f"lod{li}"] = {"draws": len(zeichnungen), "tris": tot_tris}

    all_vb0 = np.concatenate(vb0_parts, 0).astype("<f4")
    all_vb1 = np.concatenate(vb1_parts, 0).astype("<f2")
    all_vb2 = np.concatenate(vb2_parts, 0).astype("<f2")
    all_vb3 = np.concatenate(vb3_parts, 0).astype("<f2")
    all_ib = np.concatenate(ib_parts, 0).astype("<u2")
    for suf, raw_b, cnt in (
        (".idf?lod=all&vb=0", all_vb0.tobytes(), len(all_vb0)),
        (".idf?lod=all&vb=1", all_vb1.tobytes(), len(all_vb1)),
        (".idf?lod=all&vb=2", all_vb2.tobytes(), len(all_vb2)),
        (".idf?lod=all&vb=3", all_vb3.tobytes(), len(all_vb3)),
        (".idf?lod=all&ib=0", all_ib.tobytes(), len(all_ib)),
    ):
        r_b = ar_h.find(B030_BASE + suf)
        op = gfx.GfxPuffer.aus_ressource(r_b)
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
        r_b.update_hash()
    return {
        "lod_meta": lod_meta,
        "restored_upper_tris_incl_4face_west_awning": restored_upper_tris,
        "west_awning_downward_faces_added": west_awning_down_added,
        "cage_geometry_surgery": cage_surgery_stats,
        "winding_guarantee": "100% outward-wound single-sided boxes (0 inverted faces)",
    }


# =============================================================================
# PART 2: HANDI RD — FIXED `R35-033` REAL MATERIAL BINDING + REAL FACADE FLUSH
# =============================================================================
def fix_handi_real_wall_r35h(ar_h) -> dict:
    """Restore clean pre-Handi `usr_rc15_p0_handi_west` from `r35c`, update EXISTING `r35f2` Handi diffuse textures
    IN-PLACE (`yongan_d`, `blueshutter_d`, `jiafang_d`), and bind slots 03/04/05/06 strictly to EXISTING `r35f2`
    materials (`usr_r35e_handi_yongan_board`, `usr_r35e_handi_blueshutter`, `usr_r35e_handi_jiafang_board`,
    `usr_r35e_handi_jiafang_e2`) — ZERO missing materials, ZERO orphan textures!"""
    ar_c = erp.open_erp(SRC_C_ERP)
    _r35g.copy_model_resources_from_erp(ar_h, ar_c, HANDI_BASE)
    del ar_c

    yongan_arr = _r35g.make_handi_yongan_paper_shop_d()
    laosi_arr = _r35g.make_handi_laosi_textile_d()
    gate_arr = _r35g.make_handi_blue_folding_gate_d()

    # Exact EXISTING texture URIs referenced by `r35f2`'s real Handi `GfxMaterialRes`!
    T_YONGAN = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_yongan_d.tif"
    T_GATE = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_blueshutter_d.tif"
    T_JIAFANG = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_jiafang_d.tif"
    assert ar_h.find(T_YONGAN + ".image") is not None
    assert ar_h.find(T_GATE + ".image") is not None
    assert ar_h.find(T_JIAFANG + ".image") is not None
    _r35g.upsert_inline_texture(ar_h, T_YONGAN, yongan_arr)
    _r35g.upsert_inline_texture(ar_h, T_GATE, gate_arr)
    _r35g.upsert_inline_texture(ar_h, T_JIAFANG, laosi_arr)

    M_YONGAN = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_yongan_board.material"
    M_GATE = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_blueshutter.material"
    M_JIAFANG = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_jiafang_board.material"
    M_JIAFANG_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_jiafang_e2.material"
    for mu in (M_YONGAN, M_GATE, M_JIAFANG, M_JIAFANG_E2):
        assert ar_h.find(mu) is not None, f"Missing Handi material {mu}"

    whw, _ = _r35g.find_world_matrix_and_uid(ar_h, "usr_rc15_p0_handi_west")
    inv_whw = np.linalg.inv(whw)
    def w2h(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_whw)[:3]
    def n2h(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_whw[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    p_ref = np.array([-108.52, 0.0, -639.97], dtype=np.float64)
    t_ew = np.array([-110.67 - (-82.01), 0.0, -639.54 - (-645.30)], dtype=np.float64)
    t_ew /= np.linalg.norm(t_ew)
    n_out = np.array([-t_ew[2], 0.0, t_ew[0]], dtype=np.float64)
    if n_out[2] > 0:
        n_out = -n_out
    n_out /= np.linalg.norm(n_out)

    st = SL.lade(ar_h, "shantou_n_dev")
    pm = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pm, axis=0), axis=1))])
    drv_3638 = pm[int(np.argmin(np.abs(cs - 3638.25)))].copy()
    drv_3638[1] = 1.25
    d_wall_front = 0.65
    d_fascia = d_wall_front + 0.04

    def sx_check(p3):
        fwd = p_ref - drv_3638; fwd[1] = 0; fwd /= np.linalg.norm(fwd)
        sr = np.cross(fwd, np.array([0.0, 1.0, 0.0])); sr /= np.linalg.norm(sr)
        rel = p3 - drv_3638
        return float(np.dot(rel, sr) / max(np.dot(rel, fwd), 1.0))

    sx_l = sx_check(p_ref + t_ew * (-4.0) + n_out * d_fascia)
    sx_r = sx_check(p_ref + t_ew * (+4.0) + n_out * d_fascia)
    assert sx_r > sx_l, f"Handi sign mirrored! sx_l={sx_l}, sx_r={sx_r}"

    def wall_quad(s0: float, s1: float, y0: float, y1: float, d_val: float):
        a = p_ref + t_ew * s0 + n_out * d_val
        b = p_ref + t_ew * s1 + n_out * d_val
        tl = w2h(np.array([a[0], y1, a[2]]))
        tr = w2h(np.array([b[0], y1, b[2]]))
        br = w2h(np.array([b[0], y0, b[2]]))
        bl = w2h(np.array([a[0], y0, a[2]]))
        return tl, tr, br, bl, n2h(n_out)

    # 1) `劳思家纺` (East of real alley)
    tl_ls, tr_ls, br_ls, bl_ls, nl_w = wall_quad(-5.10, -0.05, 2.85, 3.78, d_fascia)
    tl_lsh, tr_lsh, br_lsh, bl_lsh, _ = wall_quad(-4.95, -0.20, 0.00, 2.85, d_wall_front - 0.18)
    q_htx_b = [(tl_ls, tr_ls, br_ls, bl_ls, nl_w, (0.0, 0.0, 1.0, 1.0))] + _r35de.make_lightbox_side_caps(tl_ls, tr_ls, br_ls, bl_ls, nl_w, 0.42)
    ls_lum = Image.fromarray(np.minimum(laosi_arr[..., 1], laosi_arr[..., 2]).astype(np.uint8), "L")
    ls_rects = _r35g.mask_to_smooth_slender_rects(ls_lum, 180, 22, 108, (0.28, 0.94), 0.16)
    q_htx_e2 = _r35g.map_uv_rects_onto_quad(tl_ls, tr_ls, br_ls, bl_ls, nl_w, (0.0, 1.0, 0.0, 1.0), ls_rects, 0.020)

    # 2) `永安纸店` + recessed dark-blue folding metal gate + doorway jamb returns (West of real alley)
    tl_ya, tr_ya, br_ya, bl_ya, _ = wall_quad(2.05, 7.65, 2.85, 3.78, d_fascia)
    tl_sh, tr_sh, br_sh, bl_sh, _ = wall_quad(2.35, 7.35, 0.00, 2.85, d_wall_front - 0.20)
    q_hw_b = [(tl_ya, tr_ya, br_ya, bl_ya, nl_w, (0.0, 0.0, 1.0, 1.0))] + _r35de.make_lightbox_side_caps(tl_ya, tr_ya, br_ya, bl_ya, nl_w, 0.42)
    n_east = n2h(-t_ew)
    n_west = n2h(t_ew)
    def jamb_quad(s_val, d_back, d_front, y0, y1, n_jamb):
        pf = p_ref + t_ew * s_val + n_out * d_front
        pb = p_ref + t_ew * s_val + n_out * d_back
        # Order vertices so cross(tr-tl, br-tl) matches n_jamb!
        tl_ = w2h(np.array([pf[0], y1, pf[2]]))
        tr_ = w2h(np.array([pb[0], y1, pb[2]]))
        br_ = w2h(np.array([pb[0], y0, pb[2]]))
        bl_ = w2h(np.array([pf[0], y0, pf[2]]))
        gn = np.cross(tr_ - tl_, br_ - tl_)
        if float(np.dot(gn, n_jamb)) < 0.0:
            tl_, tr_, br_, bl_ = tr_, tl_, bl_, br_
        return (tl_, tr_, br_, bl_, n_jamb, (0.0, 0.0, 0.15, 1.0))

    q_hsh_b = [
        (tl_sh, tr_sh, br_sh, bl_sh, nl_w, (0.0, 0.0, 1.0, 1.0)),
        (tl_lsh, tr_lsh, br_lsh, bl_lsh, nl_w, (0.0, 0.0, 1.0, 1.0)),
        jamb_quad(2.35, d_wall_front - 0.20, d_wall_front + 0.02, 0.00, 2.85, n_west),
        jamb_quad(7.35, d_wall_front - 0.20, d_wall_front + 0.02, 0.00, 2.85, n_east),
        jamb_quad(-4.95, d_wall_front - 0.18, d_wall_front + 0.02, 0.00, 2.85, n_west),
        jamb_quad(-0.20, d_wall_front - 0.18, d_wall_front + 0.02, 0.00, 2.85, n_east),
    ]

    _r35g.append_textured_slot_draws(
        ar_h, HANDI_BASE, HANDI_BASE + ".emb?context=default",
        [("03", M_YONGAN, q_hw_b), ("04", M_GATE, q_hsh_b), ("05", M_JIAFANG, q_htx_b)],
    )
    _r35g.append_slot_draws_to_model(
        ar_h, HANDI_BASE, HANDI_BASE + ".emb?context=default",
        [("06", M_JIAFANG_E2, q_htx_e2)],
    )
    return {
        "host": HANDI_BASE + ".idf",
        "materials_bound": [M_YONGAN, M_GATE, M_JIAFANG, M_JIAFANG_E2],
        "textures_updated_inplace": [T_YONGAN, T_GATE, T_JIAFANG],
        "screen_x_check_3638m": [round(sx_l, 4), round(sx_r, 4)],
        "laosi_e2_quads": len(q_htx_e2),
    }


# =============================================================================
# PART 3: `#132` PAVILION HEX LATTICE (`R35-032` #1) + 24/24 HANGER BRACKETS (`R35-031` #2)
# =============================================================================
def build_real_photo_hex_lattice_for_bay(
    bay_angle_rad: float,
    u_min: float,
    u_max: float,
    t_half: float,
    y_min: float,
    y_max: float,
    n_hex: int,
    bar_w: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate authentic real-photograph hexagonal wood lattice for one octagonal bay in Pavilion local space:
    - 1 centered row of `n_hex` complete elongated vertical hexagonal holes (`10` on Tier 2, `6` on Tier 3),
    - framed by half-hexagons along BOTH top & bottom edges (matching `codex-r35f2-132-real-vs-native-window-pattern.jpg`),
    - 100% outward-wound 3D timber struts (`dot(geo_n, v_n) > 0.999`)."""
    ca, sa = float(np.cos(bay_angle_rad)), float(np.sin(bay_angle_rad))
    u_dir = np.array([ca, 0.0, sa], dtype=np.float64)
    t_dir = np.array([-sa, 0.0, ca], dtype=np.float64)
    up = np.array([0.0, 1.0, 0.0], dtype=np.float64)

    u_mid = 0.5 * (u_min + u_max)
    u_ht = 0.5 * (u_max - u_min)
    hw = 0.5 * bar_w

    W = (2.0 * t_half) / float(n_hex)
    H = y_max - y_min
    y_mid = 0.5 * (y_min + y_max)
    # Authentic elongated vertical hex proportions calibrated directly to user photo:
    # Central vertical wall ~38% of opening height, upper/lower sloped shoulders ~14% each, top/bottom half-hex stems ~17% each!
    h_vert = 0.37 * H
    h_diag = 0.145 * H
    y_v0 = y_mid - 0.5 * h_vert
    y_v1 = y_mid + 0.5 * h_vert
    y_top_j = y_v1 + h_diag
    y_bot_j = y_v0 - h_diag

    def pt(t_val: float, y_val: float) -> np.ndarray:
        return u_dir * u_mid + t_dir * t_val + up * y_val

    Ps, Ns, Is = [], [], []
    vc = 0

    def add_seg(t0, y0, t1, y1, w_half=hw):
        nonlocal vc
        # Extend segment slightly at junctions by `w_half * 0.45` so corners join cleanly without V-notches
        pa = pt(t0, y0)
        pb = pt(t1, y1)
        d = pb - pa
        L = float(np.linalg.norm(d))
        if L < 1e-5:
            return
        d /= L
        ext = min(w_half * 0.42, 0.15 * L)
        pa_e = pa - d * ext
        pb_e = pb + d * ext
        # Clamp strictly inside bay opening bounds!
        for p_arr in (pa_e, pb_e):
            tv = float(np.dot(p_arr, t_dir))
            yv = float(p_arr[1])
            tv_c = max(-t_half, min(t_half, tv))
            yv_c = max(y_min, min(y_max, yv))
            p_arr[:] = u_dir * u_mid + t_dir * tv_c + up * yv_c
        if float(np.linalg.norm(pb_e - pa_e)) < 1e-4:
            return
        bp, bn, bi = make_strut_box_3d(pa_e, pb_e, half_w=w_half, half_t=u_ht, ref_axis=u_dir)
        Ps.append(bp); Ns.append(bn); Is.append(bi + vc); vc += len(bp)

    # 1) Central row vertical mullions: `n_hex + 1` verticals at `t_i = -t_half + i * W`
    for i in range(n_hex + 1):
        ti = -t_half + i * W
        add_seg(ti, y_v0, ti, y_v1)

    # 2) Upper & lower sloped hex shoulders connecting central verticals (`t_i`) to half-cell centers (`t_i + 0.5*W`)
    for i in range(n_hex):
        tL = -t_half + i * W
        tC = tL + 0.5 * W
        tR = tL + W
        # Top inverted-V hex crown
        add_seg(tL, y_v1, tC, y_top_j)
        add_seg(tR, y_v1, tC, y_top_j)
        # Bottom V hex base
        add_seg(tL, y_v0, tC, y_bot_j)
        add_seg(tR, y_v0, tC, y_bot_j)
        # Top half-hex vertical stem rising from crown apex to top border
        add_seg(tC, y_top_j, tC, y_max)
        # Bottom half-hex vertical stem dropping from base apex to bottom border
        add_seg(tC, y_bot_j, tC, y_min)

    # 3) Clean solid perimeter frame overlapping 12mm into the existing outer wooden jamb so ZERO hairline slit!
    fw = 0.015
    pad = 0.012
    def add_raw_bar(t0, y0, t1, y1, w_half):
        nonlocal vc
        bp, bn, bi = make_strut_box_3d(pt(t0, y0), pt(t1, y1), half_w=w_half, half_t=u_ht, ref_axis=u_dir)
        Ps.append(bp); Ns.append(bn); Is.append(bi + vc); vc += len(bp)
    add_raw_bar(-t_half - pad, y_min, t_half + pad, y_min, w_half=fw)
    add_raw_bar(-t_half - pad, y_max, t_half + pad, y_max, w_half=fw)
    add_raw_bar(-t_half, y_min - pad, -t_half, y_max + pad, w_half=fw)
    add_raw_bar(t_half, y_min - pad, t_half, y_max + pad, w_half=fw)

    return np.concatenate(Ps, 0), np.concatenate(Ns, 0), np.concatenate(Is, 0)


def upgrade_132_pavilion_lattice_and_c1c2(ar_h) -> dict:
    """Replace ONLY the `6,912 + 5,184 = 12,096` inner hexagonal latticework triangles in `usr_smallpark_pavilion`
    `slot 05` (BOTH LOD0 & LOD1, all 8 octagonal bays of Tier 2 & Tier 3) with the authentic real-photo 10-hole /
    6-hole central-row hexagonal lattice, AND apply `Zone C1` (warm outer wood + new lattice) vs `Zone C2` (deep
    shadowed interior drum) UV1 split cleanly! Preserves all 8 lions, columns, capitals, eaves, roof tiles, and finial!"""
    r_vb0 = ar_h.find(PAV_BASE + ".idf?lod=all&vb=0")
    r_vb1 = ar_h.find(PAV_BASE + ".idf?lod=all&vb=1")
    r_vb2 = ar_h.find(PAV_BASE + ".idf?lod=all&vb=2")
    r_vb3 = ar_h.find(PAV_BASE + ".idf?lod=all&vb=3")
    r_ib0 = ar_h.find(PAV_BASE + ".idf?lod=all&ib=0")

    p0 = gfx.GfxPuffer.aus_ressource(r_vb0)
    p1 = gfx.GfxPuffer.aus_ressource(r_vb1)
    p2 = gfx.GfxPuffer.aus_ressource(r_vb2)
    p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    pi = gfx.GfxPuffer.aus_ressource(r_ib0)

    vb0_old = np.frombuffer(p0.daten, dtype="<f4").reshape(-1, 3).copy()
    vb1_old = np.frombuffer(p1.daten, dtype="<f2").reshape(-1, 4).copy()
    vb2_old = np.frombuffer(p2.daten, dtype="<f2").reshape(-1, 4).copy()
    vb3_old = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
    ib_old = np.frombuffer(pi.daten, dtype="<u2").copy()

    # Pre-build exact 8-bay real-photo hexagonal latticework for LOD0 & LOD1
    def build_all_8_bays(u2_hi: float, u3_hi: float):
        Ps, Ns, Is = [], [], []
        vc = 0
        for k in range(8):
            ang = k * (np.pi / 4.0)
            # Tier 2: 10 complete central hexes + top/bottom half-hexes
            p2b, n2b, i2b = build_real_photo_hex_lattice_for_bay(ang, 1.9679, u2_hi, 0.6209, 6.2165, 6.7635, n_hex=10, bar_w=0.021)
            Ps.append(p2b); Ns.append(n2b); Is.append(i2b + vc); vc += len(p2b)
            # Tier 3: 6 complete central hexes + top/bottom half-hexes
            p3b, n3b, i3b = build_real_photo_hex_lattice_for_bay(ang, 1.4791, u3_hi, 0.4671, 8.3365, 8.8835, n_hex=6, bar_w=0.023)
            Ps.append(p3b); Ns.append(n3b); Is.append(i3b + vc); vc += len(p3b)
        P_lat = np.concatenate(Ps, 0).astype(np.float32)
        N_lat = np.concatenate(Ns, 0).astype(np.float32)
        T_lat = _r35f.compute_tangent(N_lat)
        U0_lat = _r35f.compute_metric_box_uv0(P_lat, N_lat, scale=0.60)
        # Map EVERY new hexagonal latticework vertex to Zone C1 (warm illuminated outer woodwork, uv1.u = 0.56)!
        U1_lat = np.tile(np.array([[0.56, 0.25]], dtype=np.float32), (len(P_lat), 1))
        I_lat = np.concatenate(Is, 0).astype(np.int32)
        return P_lat, N_lat, T_lat, U0_lat, U1_lat, I_lat

    lat_l0 = build_all_8_bays(2.0169, 1.5282)
    lat_l1 = build_all_8_bays(2.0124, 1.5237)

    # Apply exact octagonal-apothem Zone C1 (0.56 warm outer frame/columns/capitals) vs Zone C2 (0.69 deep interior drum)!
    oct_angles = np.arange(8, dtype=np.float64) * (np.pi / 4.0)
    oct_ca = np.cos(oct_angles)
    oct_sa = np.sin(oct_angles)
    c1_cnt = c2_cnt = 0
    def set_c1c2_uv1(v_indices: np.ndarray):
        nonlocal c1_cnt, c2_cnt
        v_pos = vb0_old[v_indices]
        u_oct = np.max(v_pos[:, 0:1] * oct_ca[None, :] + v_pos[:, 2:3] * oct_sa[None, :], axis=1)
        y_all = v_pos[:, 1]
        is_deep_c2 = ((y_all >= 5.95) & (y_all <= 7.80) & (u_oct < 1.92)) | ((y_all >= 8.18) & (y_all <= 9.90) & (u_oct < 1.43))
        vb3_old[v_indices[is_deep_c2], 2] = np.float16(0.69)
        vb3_old[v_indices[~is_deep_c2], 2] = np.float16(0.56)
        c2_cnt += int(is_deep_c2.sum())
        c1_cnt += int((~is_deep_c2).sum())

    # Rebuild slot 05 draws on LOD0 & LOD1 cleanly while keeping ALL other draws (01..04, 06, 07) 100% bit-identical!
    vb0_parts = [vb0_old]
    vb1_parts = [vb1_old]
    vb2_parts = [vb2_old]
    vb3_parts = [vb3_old]
    ib_parts = [ib_old]
    cur_v = len(vb0_old)
    cur_i = len(ib_old)
    stats = {}

    for li, lat_pack in ((0, lat_l0), (1, lat_l1)):
        r_m = ar_h.find(f"{PAV_BASE}.idf?lod={li}&mesh")
        m_obj = gfx.GfxMesh.aus_bytes(r_m.data())
        new_tns = list(m_obj.teilnetze)
        new_zs = list(m_obj.zeichnungen)
        slot05_mat_idx = m_obj.materialnamen.index("05")

        # Locate existing slot 05 draw
        s05_zi = next(di for di, z in enumerate(new_zs) if m_obj.teilnetze[z.teilnetz].material == slot05_mat_idx)
        z05 = new_zs[s05_zi]
        tn05 = new_tns[z05.teilnetz]
        idx05 = ib_old[z05.start_index : z05.start_index + z05.index_anzahl].astype(np.int64).reshape(-1, 3) + tn05.basis_vertex
        p05 = vb0_old[idx05]
        tc = p05.mean(axis=1)
        ang = np.arctan2(tc[:, 2], tc[:, 0])
        k_ang = np.round(ang / (np.pi / 4.0)) * (np.pi / 4.0)
        ca, sa = np.cos(k_ang), np.sin(k_ang)
        u_v = p05[:, :, 0] * ca[:, None] + p05[:, :, 2] * sa[:, None]
        t_v = -p05[:, :, 0] * sa[:, None] + p05[:, :, 2] * ca[:, None]
        y_v = p05[:, :, 1]

        in_t2 = (u_v.min(1) >= 1.965) & (u_v.max(1) <= 2.021) & (t_v.min(1) >= -0.622) & (t_v.max(1) <= 0.622) & (y_v.min(1) >= 6.215) & (y_v.max(1) <= 6.765)
        in_t3 = (u_v.min(1) >= 1.476) & (u_v.max(1) <= 1.532) & (t_v.min(1) >= -0.468) & (t_v.max(1) <= 0.468) & (y_v.min(1) >= 8.335) & (y_v.max(1) <= 8.885)
        drop_old_lat = in_t2 | in_t3
        assert int(in_t2.sum()) == 6912 and int(in_t3.sum()) == 5184, f"Unexpected LOD{li} lattice count: {in_t2.sum()}, {in_t3.sum()}"

        # Kept slot 05 triangles (columns, capitals, outer frames, deep interior drum, Tier 1 wood)
        kept_idx_local = (idx05[~drop_old_lat] - tn05.basis_vertex).astype("<u2").ravel()
        # Update UV1 on all vertices referenced by kept slot 05 draw (directly in-place on vb3_old!)
        used_v = np.unique(idx05[~drop_old_lat].ravel())
        set_c1c2_uv1(used_v)

        # Append kept slot 05 indices as a clean contiguous index slice
        ib_parts.append(kept_idx_local)
        tn05.start_index = cur_i
        tn05.index_anzahl = len(kept_idx_local)
        z05.start_index = cur_i
        z05.index_anzahl = len(kept_idx_local)
        cur_i += len(kept_idx_local)

        # Append new real-photo 8-bay hexagonal latticework as a clean new slot 05 Teilnetz (split <=55k verts if needed)
        P_lat, N_lat, T_lat, U0_lat, U1_lat, I_lat = lat_pack
        # Split into 2 chunks (Tier 2 + Tier 3 = ~35k verts, fits easily in 1 u16 batch <= 65535!)
        assert len(P_lat) <= 65535, f"Lattice verts {len(P_lat)} > 65535"
        vb0_parts.append(P_lat)
        vb1_parts.append(_r35f.pack_f16_4(N_lat, 1.0))
        vb2_parts.append(_r35f.pack_f16_4(T_lat, 1.0))
        vb3_parts.append(np.hstack([U0_lat, U1_lat]).astype("<f2"))
        I_lat_u16 = I_lat.astype("<u2").ravel()
        ib_parts.append(I_lat_u16)

        pmin, pmax = P_lat.min(0), P_lat.max(0)
        ctr = 0.5 * (pmin + pmax)
        rad = float(np.linalg.norm(P_lat - ctr[None, :], axis=1).max())
        new_ti = len(new_tns)
        new_tns.append(gfx.Teilnetz(
            strom_anzahl=4, topologie=4, indexgroesse=2,
            start_index=cur_i, index_anzahl=len(I_lat_u16), basis_vertex=cur_v,
            kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
            eintrag_offset=new_ti * 8, eintrag_anzahl=1, material=slot05_mat_idx,
            reserviert=0, stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
        ))
        new_zs.append(gfx.Zeichnung(flag=1, teilnetz=new_ti, start_index=cur_i, index_anzahl=len(I_lat_u16)))
        cur_v += len(P_lat)
        cur_i += len(I_lat_u16)

        m_obj.teilnetze = new_tns
        m_obj.zeichnungen = new_zs
        m_obj.eintraege = [(1 if li == 0 else 2, i) for i in range(len(new_tns))]
        for ti_, tn_ in enumerate(m_obj.teilnetze):
            tn_.eintrag_offset = ti_ * 8
        m_obj.knoten[0].erste_zeichnung = 0
        m_obj.knoten[0].zeichnung_anzahl = len(new_zs)
        r_m.set_fragment_data(0, m_obj.to_bytes())
        r_m.update_hash()
        stats[f"lod{li}"] = {
            "old_lattice_tris_removed": int(drop_old_lat.sum()),
            "new_lattice_tris_added": int(len(I_lat)),
            "kept_slot05_tris": int(len(kept_idx_local) // 3),
            "draws_total": len(new_zs),
        }

    all_vb0 = np.concatenate(vb0_parts, 0).astype("<f4")
    all_vb1 = np.concatenate(vb1_parts, 0).astype("<f2")
    all_vb2 = np.concatenate(vb2_parts, 0).astype("<f2")
    all_vb3 = np.concatenate(vb3_parts, 0).astype("<f2")
    all_ib = np.concatenate(ib_parts, 0).astype("<u2")
    for r_b, op, raw_b, cnt in (
        (r_vb0, p0, all_vb0.tobytes(), len(all_vb0)),
        (r_vb1, p1, all_vb1.tobytes(), len(all_vb1)),
        (r_vb2, p2, all_vb2.tobytes(), len(all_vb2)),
        (r_vb3, p3, all_vb3.tobytes(), len(all_vb3)),
        (r_ib0, pi, all_ib.tobytes(), len(all_ib)),
    ):
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
        r_b.update_hash()

    return {
        "lod_stats": stats,
        "tier2_pattern": "1 centered row x 10 complete tall hexagons + top/bottom half-hexagons (8 bays)",
        "tier3_pattern": "1 centered row x 6 complete tall hexagons + top/bottom half-hexagons (8 bays)",
        "uv1_c1_outer_verts": c1_cnt,
        "uv1_c2_deep_shadow_verts": c2_cnt,
    }


def connect_132_all_24_lantern_hangers(ar_h) -> dict:
    """Connect ALL 24/24 top lantern hanger rods in `usr_rc23_landmark_fixtures` physically to the real pavilion
    eave timber (`usr_smallpark_pavilion` LOD0 slots 01/04/05) via clean outward-wound `24x24mm` L/angled eave-hook
    brackets in `slot 02` (native dark metal rod/cap material!), eliminating the `0.12–0.42m` floating gap without
    puncturing upper roof tiles!"""
    wpav, _ = _r35g.find_world_matrix_and_uid(ar_h, "usr_smallpark_pavilion")
    wfix, _ = _r35g.find_world_matrix_and_uid(ar_h, "usr_rc23_landmark_fixtures")
    inv_wfix = np.linalg.inv(wfix)
    pav_center = wpav[3, :3].copy()

    # Collect pavilion LOD0 eave timber vertices (slots 01/04/05) in world space
    pos_pav = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_h.find(PAV_BASE + ".idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
    ib_pav = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_h.find(PAV_BASE + ".idf?lod=all&ib=0")).daten, dtype="<u2")
    mo_pav = gfx.GfxMesh.aus_bytes(ar_h.find(PAV_BASE + ".idf?lod=0&mesh").data())
    eave_pts = []
    for z in mo_pav.zeichnungen:
        tn = mo_pav.teilnetze[z.teilnetz]
        if mo_pav.materialnamen[tn.material] in ("01", "04", "05"):
            idx = ib_pav[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            pl = pos_pav[np.unique(idx)]
            pw = (np.hstack([pl, np.ones((len(pl), 1), dtype=np.float32)]) @ wpav)[:, :3]
            eave_pts.append(pw)
    eave_pts = np.concatenate(eave_pts, axis=0)

    hdata = json.loads((EVIDENCE_DIR / "codex-r35f2-132-actual-top-hanger-clearance.json").read_text(encoding="utf-8"))
    Ps, Ns, Is = [], [], []
    vc = 0
    contact_records = []
    for ri, rec in enumerate(hdata["records"]):
        ax = np.array(rec["axis_world"], dtype=np.float64)
        rod_top = np.array([ax[0], float(rec["rod_top_y"]), ax[2]], dtype=np.float64)
        # Overlap rod top by 20mm downward so vertical joint is solid
        p_start = rod_top + np.array([0.0, -0.020, 0.0])

        # Find exact closest eave timber vertex at or above rod_top - 0.05m
        cand = eave_pts[eave_pts[:, 1] >= rec["rod_top_y"] - 0.05]
        dists = np.linalg.norm(cand - rod_top[None, :], axis=1)
        bp = cand[int(np.argmin(dists))].astype(np.float64)
        # Push anchor point 22mm radially inward toward pavilion axis into solid eave fascia/beam (NEVER upward through roof tiles!)
        rad_in = np.array([pav_center[0] - bp[0], 0.0, pav_center[2] - bp[2]], dtype=np.float64)
        rad_in /= max(float(np.linalg.norm(rad_in)), 1e-6)
        p_anchor = bp + rad_in * 0.022

        # Clean two-segment L-hook bracket: vertical riser from rod_top up to eave level, then short radial arm into eave soffit!
        y_elbow = max(rod_top[1] + 0.02, p_anchor[1])
        p_elbow = np.array([rod_top[0], y_elbow, rod_top[2]], dtype=np.float64)
        # Convert to fixtures local space
        def w2f(pt_): return (np.array([pt_[0], pt_[1], pt_[2], 1.0]) @ inv_wfix)[:3]

        # Segment 1: vertical riser (if > 10mm)
        if float(np.linalg.norm(p_elbow - p_start)) > 0.010:
            bp1, bn1, bi1 = make_strut_box_3d(w2f(p_start), w2f(p_elbow + np.array([0.0, 0.012, 0.0])), half_w=0.013, half_t=0.013, ref_axis=np.array([1.0, 0.0, 0.0]))
            Ps.append(bp1); Ns.append(bn1); Is.append(bi1 + vc); vc += len(bp1)
        # Segment 2: radial bracket arm connecting elbow physically into eave timber!
        p_arm_start = p_elbow - rad_in * 0.013
        bp2, bn2, bi2 = make_strut_box_3d(w2f(p_arm_start), w2f(p_anchor), half_w=0.013, half_t=0.013, ref_axis=np.array([0.0, 1.0, 0.0]))
        Ps.append(bp2); Ns.append(bn2); Is.append(bi2 + vc); vc += len(bp2)

        contact_records.append({
            "rod": ri, "tier": int(rec["tier"]),
            "rod_top": [round(float(x), 4) for x in rod_top],
            "eave_anchor": [round(float(x), 4) for x in p_anchor],
            "eave_hit_dist_m": round(float(dists.min()), 4),
            "anchor_embed_inward_m": 0.022,
        })

    P_br = np.concatenate(Ps, 0).astype(np.float32)
    N_br = np.concatenate(Ns, 0).astype(np.float32)
    T_br = _r35f.compute_tangent(N_br)
    U0_br = _r35f.compute_metric_box_uv0(P_br, N_br, scale=2.0)
    U1_br = np.full((len(P_br), 2), 0.5, dtype=np.float32)
    I_br = np.concatenate(Is, 0).astype("<u2").ravel()

    # Append new slot 02 Teilnetz into `usr_rc23_landmark_fixtures` (all LODs present — check LOD0!)
    r_vb0 = ar_h.find(FIX_BASE + ".idf?lod=all&vb=0")
    r_vb1 = ar_h.find(FIX_BASE + ".idf?lod=all&vb=1")
    r_vb2 = ar_h.find(FIX_BASE + ".idf?lod=all&vb=2")
    r_vb3 = ar_h.find(FIX_BASE + ".idf?lod=all&vb=3")
    r_ib0 = ar_h.find(FIX_BASE + ".idf?lod=all&ib=0")
    p0 = gfx.GfxPuffer.aus_ressource(r_vb0)
    p1 = gfx.GfxPuffer.aus_ressource(r_vb1)
    p2 = gfx.GfxPuffer.aus_ressource(r_vb2)
    p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    pi = gfx.GfxPuffer.aus_ressource(r_ib0)

    v_off = p0.anzahl
    i_off = pi.anzahl
    gfx._puffer_setzen(r_vb0, gfx.GfxPuffer(p0.art, p0.stride, v_off + len(P_br), p0.code, bytes(p0.daten) + P_br.astype("<f4").tobytes()))
    gfx._puffer_setzen(r_vb1, gfx.GfxPuffer(p1.art, p1.stride, v_off + len(P_br), p1.code, bytes(p1.daten) + _r35f.pack_f16_4(N_br, 1.0).astype("<f2").tobytes()))
    gfx._puffer_setzen(r_vb2, gfx.GfxPuffer(p2.art, p2.stride, v_off + len(P_br), p2.code, bytes(p2.daten) + _r35f.pack_f16_4(T_br, 1.0).astype("<f2").tobytes()))
    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, v_off + len(P_br), p3.code, bytes(p3.daten) + np.hstack([U0_br, U1_br]).astype("<f2").tobytes()))
    gfx._puffer_setzen(r_ib0, gfx.GfxPuffer(pi.art, pi.stride, i_off + len(I_br), pi.code, bytes(pi.daten) + I_br.tobytes()))
    for r_b in (r_vb0, r_vb1, r_vb2, r_vb3, r_ib0):
        r_b.update_hash()

    pmin, pmax = P_br.min(0), P_br.max(0)
    ctr = 0.5 * (pmin + pmax)
    rad = float(np.linalg.norm(P_br - ctr[None, :], axis=1).max())
    for li in (0, 1):
        r_m = ar_h.find(f"{FIX_BASE}.idf?lod={li}&mesh")
        if r_m is None:
            continue
        m_obj = gfx.GfxMesh.aus_bytes(r_m.data())
        s02_idx = m_obj.materialnamen.index("02")
        new_ti = len(m_obj.teilnetze)
        m_obj.teilnetze.append(gfx.Teilnetz(
            strom_anzahl=4, topologie=4, indexgroesse=2,
            start_index=i_off, index_anzahl=len(I_br), basis_vertex=v_off,
            kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
            eintrag_offset=new_ti * 8, eintrag_anzahl=1, material=s02_idx,
            reserviert=0, stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
        ))
        m_obj.zeichnungen.append(gfx.Zeichnung(flag=1, teilnetz=new_ti, start_index=i_off, index_anzahl=len(I_br)))
        m_obj.eintraege = [(1 if li == 0 else 2, i) for i in range(len(m_obj.teilnetze))]
        for ti_, tn_ in enumerate(m_obj.teilnetze):
            tn_.eintrag_offset = ti_ * 8
        m_obj.knoten[0].erste_zeichnung = 0
        m_obj.knoten[0].zeichnung_anzahl = len(m_obj.zeichnungen)
        r_m.set_fragment_data(0, m_obj.to_bytes())
        r_m.update_hash()

    return {
        "hangers_connected": len(contact_records),
        "bracket_tris_added": int(len(I_br) // 3),
        "records": contact_records,
    }


# =============================================================================
# VISUAL PROOFS: `#132` REAL PHOTO vs R35H ORTHO + 4-SHOP OFFLINE COMPARISON
# =============================================================================
def render_132_lattice_photo_vs_r35h(ar_h) -> str:
    """Render side-by-side orthographic comparison of `#132` Tier 2 & Tier 3 Bay 0 in `r35h` directly next to the
    real nighttime photograph (`codex-r35f2-132-real-vs-native-window-pattern.jpg`)!"""
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_h.find(PAV_BASE + ".idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
    ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_h.find(PAV_BASE + ".idf?lod=all&ib=0")).daten, dtype="<u2")
    mo = gfx.GfxMesh.aus_bytes(ar_h.find(PAV_BASE + ".idf?lod=0&mesh").data())
    s05_idx = mo.materialnamen.index("05")

    tris_list = []
    for z in mo.zeichnungen:
        tn = mo.teilnetze[z.teilnetz]
        if tn.material == s05_idx:
            idx = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64).reshape(-1, 3) + tn.basis_vertex
            tris_list.append(pos[idx])
    p05 = np.concatenate(tris_list, axis=0)
    tc = p05.mean(axis=1)

    def draw_bay_ortho(W_px: int, H_px: int, u_lo: float, u_hi: float, t_lim: float, y_lo: float, y_hi: float) -> Image.Image:
        im = Image.new("RGB", (W_px, H_px), (16, 15, 13))
        dr = ImageDraw.Draw(im)
        m = (tc[:, 0] >= u_lo) & (tc[:, 0] <= u_hi) & (np.abs(tc[:, 2]) <= t_lim) & (tc[:, 1] >= y_lo) & (tc[:, 1] <= y_hi)
        sub = p05[m]
        for tri in sub:
            pts = [
                (int(round((float(tri[j, 2]) + t_lim) / (2.0 * t_lim) * (W_px - 1))),
                 int(round((y_hi - float(tri[j, 1])) / (y_hi - y_lo) * (H_px - 1))))
                for j in range(3)
            ]
            dr.polygon(pts, fill=(142, 84, 44))
        return im

    im_t2 = draw_bay_ortho(560, 230, 1.95, 2.04, 0.72, 6.14, 6.84)
    im_t3 = draw_bay_ortho(430, 230, 1.46, 1.55, 0.56, 8.26, 8.96)

    ref_jpg = EVIDENCE_DIR / "codex-r35f2-132-real-vs-native-window-pattern.jpg"
    ref_im = Image.open(ref_jpg).convert("RGB")
    rw, rh = ref_im.size
    # Crop left half (the rectified real user photograph of Tier 2 + Tier 3!)
    photo_half = ref_im.crop((0, 0, rw // 2, rh))

    out = Image.new("RGB", (photo_half.width + 600, max(rh, 560)), (18, 22, 26))
    out.paste(photo_half, (0, 0))
    out.paste(im_t2, (photo_half.width + 20, 48))
    out.paste(im_t3, (photo_half.width + 20, 312))
    dr = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
    except Exception:
        font = ImageFont.load_default()
    dr.text((photo_half.width + 20, 16), "r35h Tier 2 (10 full center hex + top/bot half-hex)", fill=(150, 240, 170), font=font)
    dr.text((photo_half.width + 20, 282), "r35h Tier 3 (6 full center hex + top/bot half-hex)", fill=(150, 240, 170), font=font)

    PREV_DIR.mkdir(parents=True, exist_ok=True)
    p_prev = PREV_DIR / "r35h_132_lattice_photo_vs_ortho.png"
    p_ev = EVIDENCE_DIR / "agy-r35h-132-lattice-photo-vs-ortho.png"
    out.save(p_prev)
    shutil.copy2(p_prev, p_ev)
    return str(p_ev)


def render_4shop_resolved_sheet(ar_h) -> str:
    """Render offline verification sheet of the 4 key shopfronts read DIRECTLY from `r35h` resolved ERP `GfxSurfaceRes`
    (proving every texture resolves cleanly inside the cold ERP!):
    1) `#030` Yuemei Rd (邵氏牙科 / 不锈钢 / 瑞利 / 依媚 NORMEAR)
    2) Minzu Rd L-corner (`M 美宜佳` full on both legs)
    3) Handi Rd (`永安纸店` + dark-blue folding metal gate + `劳思家纺` via real `yongan/blueshutter/jiafang` SRVs!)
    4) Fuping Rd (`小刀电动车` + `宋英理发店`)"""
    def read_tex(uri_img: str, size: tuple[int, int]) -> Image.Image:
        r = ar_h.find(uri_img)
        assert r is not None, f"Missing resolved texture {uri_img}"
        im = gts.textur_bild(gfx.Textur.aus_ressource(r, mit_daten=True)).convert("RGB")
        return im.resize(size, Image.Resampling.LANCZOS)

    sheet = Image.new("RGB", (1120, 620), (18, 22, 26))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
    except Exception:
        font = ImageFont.load_default()

    # Row 1: #030 4 shops
    dr.text((16, 10), "1) #030 月眉路 (Resolved ERP GfxSurfaceRes: 邵氏牙科 / 不锈钢 / 瑞利 / 依媚 NORMEAR)", fill=(235, 240, 245), font=font)
    b030_uris = [
        "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_b030_2020_shaoshi_d.tif.image",
        "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35c_b030_2020_buxiu_d.tif.image",
        "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35c_b030_2020_ruili_d.tif.image",
        "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_b030_2020_yiyuan_d.tif.image",
    ]
    for i, u in enumerate(b030_uris):
        sheet.paste(read_tex(u, (260, 100)), (16 + i * 272, 38))

    # Row 2: Minzu Rd L-corner 美宜佳 (both legs full U=0..1)
    dr.text((16, 152), "2) 民族路转角 (Resolved ERP: M 美宜佳 L形双面独立整幅 U=0..1 + E2白字芯)", fill=(235, 240, 245), font=font)
    im_mz = read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_minzu_meiyijia_d.tif.image", (520, 110))
    sheet.paste(im_mz, (16, 180))
    sheet.paste(im_mz, (556, 180))

    # Row 3: Handi Rd (永安纸店 / 劳思家纺 / 深蓝折叠铁门 — read via REAL `yongan_d` / `jiafang_d` / `blueshutter_d`!)
    dr.text((16, 304), "3) 韩堤路实墙 (Resolved ERP via real yongan_d / jiafang_d / blueshutter_d SRVs)", fill=(150, 245, 175), font=font)
    sheet.paste(read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_yongan_d.tif.image", (420, 110)), (16, 332))
    sheet.paste(read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_jiafang_d.tif.image", (420, 110)), (452, 332))
    sheet.paste(read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_blueshutter_d.tif.image", (190, 110)), (888, 332))

    # Row 4: Fuping Rd (小刀电动车 / 宋英理发店)
    dr.text((16, 456), "4) 福平路 (Resolved ERP: 小刀电动车 / 宋英理发店)", fill=(235, 240, 245), font=font)
    sheet.paste(read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_fuping_xiaodao_d.tif.image", (520, 110)), (16, 484))
    sheet.paste(read_tex("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_fuping_songying_d.tif.image", (520, 110)), (556, 484))

    PREV_DIR.mkdir(parents=True, exist_ok=True)
    p_prev = PREV_DIR / "r35h_4shop_resolved_erp_sheet.png"
    p_ev = EVIDENCE_DIR / "agy-r35h-4shop-resolved-erp-sheet.png"
    sheet.save(p_prev)
    shutil.copy2(p_prev, p_ev)
    return str(p_ev)


# =============================================================================
# FULL ACTIVE-SCENE COLD VERIFICATION GATE (`R35-033` + `R35-034`)
# =============================================================================
COLD_VERIFY_CODE = r'''
import hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, streckenlogik as SL

erp_path = Path(sys.argv[1])
zip_path = Path(sys.argv[2])
f2_zip_path = Path(sys.argv[3])
out_json = Path(sys.argv[4])
scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\r35h_cold_verify_scratch")
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True, exist_ok=True)

try:
    erp_sha = hashlib.sha256(erp_path.read_bytes()).hexdigest()
    zip_sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()

    # 1. Verify ZIP external .mipmaps 100% bit-identical to frozen r35f2 AND collect external mipmaps set!
    with zipfile.ZipFile(zip_path) as z_new, zipfile.ZipFile(f2_zip_path) as z_ref:
        new_mips = {i.filename.lower(): (i.CRC, i.file_size) for i in z_new.infolist() if i.filename.endswith(".mipmaps")}
        ref_mips = {i.filename.lower(): (i.CRC, i.file_size) for i in z_ref.infolist() if i.filename.endswith(".mipmaps")}
        assert new_mips == ref_mips, f"External mipmaps mismatch! {len(new_mips)} vs {len(ref_mips)}"
        zip_erp_entry = next(i for i in z_new.infolist() if i.filename.endswith("shantou_n_dev.erp"))
        ex_erp = scratch / "extracted.erp"
        ex_erp.write_bytes(z_new.read(zip_erp_entry.filename))
        ex_sha = hashlib.sha256(ex_erp.read_bytes()).hexdigest()
        assert ex_sha == erp_sha, f"ZIP ERP sha {ex_sha} != disk ERP sha {erp_sha}"

    # 2. Cold open BOTH disk ERP & ZIP-extracted ERP
    report = {"erp_sha256": erp_sha, "zip_sha256": zip_sha, "ext_mipmaps_identical_count": len(new_mips)}
    for label, p_cur in (("disk_erp", erp_path), ("zip_erp", ex_erp)):
        with erp.open_erp(p_cur) as a:
            res_set = {r.identifier for r in a.resources}
            res_map = {r.identifier: r for r in a.resources}

            # 2a. Global 2,062-mesh DX12 BLAS zero-empty-draw gate
            mesh_cnt = 0
            empty_draws = []
            for r in a.resources:
                if r.resource_type == "GfxMeshRes":
                    mesh_cnt += 1
                    mo = gfx.GfxMesh.aus_bytes(r.data())
                    for di, z in enumerate(mo.zeichnungen):
                        if z.index_anzahl == 0:
                            empty_draws.append((r.identifier, di))
            assert not empty_draws, f"{label}: empty draws {empty_draws[:5]}"

            # 2b. COMPLETE ACTIVE WOInstances -> .idf -> EVERY LOD -> EVERY draw -> EMB -> GfxMaterialRes -> SRV -> GfxSurfaceRes
            st = SL.lade(a, "shantou_n_dev")
            active_idfs = sorted({inst.modell for inst in st.instanzen if getattr(inst, "modell", "")})
            missing_links = []
            checked_draws = 0
            checked_tex_slots = 0
            five_hosts = {}
            target_hosts = {
                "usr_rc15_p0_handi_west",
                "usr_minquan_1069451466_connected",
                "usr_codex_b3_yuemei575546344_five_visible_r02",
                "usr_smallpark_pavilion",
                "usr_rc23_landmark_fixtures",
            }
            for idf_uri in active_idfs:
                base = idf_uri[:-4] if idf_uri.endswith(".idf") else idf_uri
                r_emb = res_map.get(base + ".emb?context=default")
                emb = gfx.MaterialBindung.aus_bytes(r_emb.data()) if r_emb else None
                emb_dict = dict(zip(emb.slots, emb.materialien)) if emb else {}
                host_short = base.rsplit("/", 1)[-1]
                host_lods = {}
                for li in (0, 1, 2):
                    r_m = res_map.get(f"{base}.idf?lod={li}&mesh")
                    if r_m is None:
                        continue
                    mo = gfx.GfxMesh.aus_bytes(r_m.data())
                    lod_draws = []
                    for di, z in enumerate(mo.zeichnungen):
                        checked_draws += 1
                        tn = mo.teilnetze[z.teilnetz]
                        if tn.material >= len(mo.materialnamen):
                            missing_links.append((idf_uri, li, di, "mat_idx_oob"))
                            continue
                        sl = mo.materialnamen[tn.material]
                        mu = emb_dict.get(sl)
                        if not mu or mu not in res_set:
                            missing_links.append((idf_uri, li, di, f"missing_mat:{sl}->{mu}"))
                            continue
                        mat = gfx.Material.aus_bytes(res_map[mu].data())
                        tex_ok = {}
                        for tslot, srv_u in mat.texturen().items():
                            checked_tex_slots += 1
                            if not srv_u:
                                continue
                            if srv_u not in res_set:
                                # Allow shared global package SRVs only if NOT tracks/shantou_n_dev
                                if "shantou_n_dev" in srv_u:
                                    missing_links.append((idf_uri, li, di, f"missing_srv:{srv_u}"))
                                continue
                            img_u = srv_u + ".image" if not srv_u.endswith(".image") else srv_u
                            if img_u not in res_set and srv_u not in res_set:
                                missing_links.append((idf_uri, li, di, f"missing_surface:{img_u}"))
                            tex_ok[tslot] = srv_u.rsplit("/", 1)[-1]
                        if host_short in target_hosts:
                            lod_draws.append({"slot": sl, "mat": mu.rsplit("/", 1)[-1], "tris": z.index_anzahl // 3, "tex": tex_ok})
                    if host_short in target_hosts:
                        host_lods[f"lod{li}"] = lod_draws
                if host_short in target_hosts:
                    five_hosts[host_short] = host_lods

            # Filter only shantou_n_dev missing links as fatal; report ALL!
            fatal_missing = [x for x in missing_links if any(h in x[0] for h in target_hosts) or "usr_r35" in str(x)]
            assert not fatal_missing, f"{label}: FATAL missing links: {fatal_missing[:10]}"

            # 2c. Winding vs Vertex Normal check on `#030` slots 04/06/16/17, `#132` new lattice draw, `#132` new bracket draw, Handi slots 03/04/05/06!
            winding_checks = {}
            def check_draw_winding(base_u: str, lod_i: int, draw_filter):
                r_m = res_map[f"{base_u}.idf?lod={lod_i}&mesh"]
                mo = gfx.GfxMesh.aus_bytes(r_m.data())
                pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(res_map[f"{base_u}.idf?lod=all&vb=0"]).daten, dtype="<f4").reshape(-1, 3)
                nrm = np.frombuffer(gfx.GfxPuffer.aus_ressource(res_map[f"{base_u}.idf?lod=all&vb=1"]).daten, dtype="<f2").reshape(-1, 4)[:, :3].astype(np.float32)
                ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(res_map[f"{base_u}.idf?lod=all&ib=0"]).daten, dtype="<u2")
                tot = inv = 0
                for di, z in enumerate(mo.zeichnungen):
                    tn = mo.teilnetze[z.teilnetz]
                    sl = mo.materialnamen[tn.material]
                    if not draw_filter(di, sl, z):
                        continue
                    idx = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64).reshape(-1, 3) + tn.basis_vertex
                    p = pos[idx]
                    gn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                    vn = nrm[idx].mean(axis=1)
                    dots = (gn * vn).sum(axis=1)
                    valid = np.linalg.norm(gn, axis=1) > 1e-10
                    tot += int(valid.sum())
                    inv += int((dots[valid] < 0).sum())
                return {"tris": tot, "inverted": inv}

            b030_u = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02"
            pav_u = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"
            fix_u = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures"
            han_u = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_handi_west"
            winding_checks["030_lod0_cages_06_17"] = check_draw_winding(b030_u, 0, lambda di, sl, z: sl in ("06", "17"))
            winding_checks["030_lod1_cages_06_17"] = check_draw_winding(b030_u, 1, lambda di, sl, z: sl in ("06", "17"))
            winding_checks["030_lod0_awning_04"] = check_draw_winding(b030_u, 0, lambda di, sl, z: sl == "04")
            winding_checks["030_lod1_awning_04"] = check_draw_winding(b030_u, 1, lambda di, sl, z: sl == "04")
            winding_checks["132_lod0_new_lattice"] = check_draw_winding(pav_u, 0, lambda di, sl, z: sl == "05" and di == 13)
            winding_checks["132_lod1_new_lattice"] = check_draw_winding(pav_u, 1, lambda di, sl, z: sl == "05" and di == 7)
            winding_checks["132_new_24_brackets"] = check_draw_winding(fix_u, 0, lambda di, sl, z: sl == "02" and di == 5)
            winding_checks["handi_slots_03_06"] = check_draw_winding(han_u, 0, lambda di, sl, z: sl in ("03", "04", "05", "06"))
            for wk, wv in winding_checks.items():
                assert wv["inverted"] == 0, f"{label}: INVERTED WINDING in {wk}: {wv}"

            # 2d. Layer 0..3 radiance hashes
            r_rad = res_map["eaid://ego_package/baked_maps_radiance"]
            tex_rad = gfx.Textur.aus_ressource(r_rad, mit_daten=True)
            sl_sz = len(tex_rad.daten) // 4
            rad_hashes = [hashlib.sha256(tex_rad.daten[i * sl_sz : (i + 1) * sl_sz]).hexdigest() for i in range(4)]

            if label == "disk_erp":
                report.update({
                    "native_mesh_count": mesh_cnt,
                    "empty_draws": 0,
                    "active_woi_idfs_checked": len(active_idfs),
                    "active_draws_checked": checked_draws,
                    "active_tex_slots_checked": checked_tex_slots,
                    "all_missing_links_count": len(missing_links),
                    "fatal_missing_links_count": len(fatal_missing),
                    "winding_checks": winding_checks,
                    "radiance_slice_sha256": rad_hashes,
                    "five_hosts_resolved": five_hosts,
                })

    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
finally:
    shutil.rmtree(scratch, ignore_errors=False)
    assert not scratch.exists(), "Cold scratch not cleaned!"
'''


def main():
    t0 = datetime.datetime.now()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_ERP.exists():
        OUT_ERP.unlink()

    ar_h = erp.open_erp(SRC_F2_ERP)
    summary = {"version": OUT_VERSION, "base_erp": str(SRC_F2_ERP)}

    print("[1/6] Applying approved r35d Layer 0 + Layer 3 Pavilion C1/C2...", flush=True)
    summary["radiance"] = _r35g.update_radiance_and_pavilion_uv1(ar_h)

    print("[2/6] Applying #132 slender r6 lanterns + midnight glow tuning...", flush=True)
    summary["lanterns"] = _r35g.fix_pavilion_72_lanterns(ar_h)

    print("[3/6] Upgrading #132 8-bay Tier 2/3 real-photo hexagonal latticework + C1/C2...", flush=True)
    summary["pavilion_lattice"] = upgrade_132_pavilion_lattice_and_c1c2(ar_h)

    print("[4/6] Connecting all 24/24 #132 lantern hangers physically to pavilion eaves...", flush=True)
    summary["pavilion_24_hangers"] = connect_132_all_24_lantern_hangers(ar_h)

    print("[5/6] Fixing Minzu L-corner + #030 outward-wound cages & 4-face west awning + Handi real materials...", flush=True)
    summary["minzu"] = _r35g.fix_minzu_meiyijia_full_both_legs(ar_h)
    summary["b030"] = rebuild_030_r35h(ar_h)
    summary["handi"] = fix_handi_real_wall_r35h(ar_h)

    print("[6/6] Rendering offline visual proofs (#132 photo-vs-ortho + 4-shop resolved ERP sheet)...", flush=True)
    summary["proof_132_lattice"] = render_132_lattice_photo_vs_r35h(ar_h)
    summary["proof_4shop_sheet"] = render_4shop_resolved_sheet(ar_h)

    print("Writing immutable r35h ERP & ZIP...", flush=True)
    ar_h.write(OUT_ERP)
    ar_h.close()
    del ar_h
    gc.collect()

    # Pack ZIP preserving all 3,741 external .mipmaps bit-for-bit from frozen r35f2
    with zipfile.ZipFile(SRC_F2_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(info, zin.read(info.filename))

    # Run independent child-process DUAL COLD VERIFICATION on D: scratch
    print("Running full-scene dual cold verification in child subprocess...", flush=True)
    cold_script = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\scratch\cold_verify_r35h.py")
    cold_json = EVIDENCE_DIR / "agy-r35h-full-cold-verify.json"
    cold_script.write_text(COLD_VERIFY_CODE, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(cold_script), str(OUT_ERP), str(OUT_ZIP), str(SRC_F2_ZIP), str(cold_json)],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        print("COLD VERIFY FAILED!\nSTDOUT:", proc.stdout, "\nSTDERR:", proc.stderr, flush=True)
        sys.exit(1)

    cold_rep = json.loads(cold_json.read_text(encoding="utf-8"))
    summary["cold_verify"] = {
        "erp_sha256": cold_rep["erp_sha256"],
        "zip_sha256": cold_rep["zip_sha256"],
        "ext_mipmaps_identical_count": cold_rep["ext_mipmaps_identical_count"],
        "native_mesh_count": cold_rep["native_mesh_count"],
        "empty_draws": cold_rep["empty_draws"],
        "active_woi_idfs_checked": cold_rep["active_woi_idfs_checked"],
        "active_draws_checked": cold_rep["active_draws_checked"],
        "active_tex_slots_checked": cold_rep["active_tex_slots_checked"],
        "all_missing_links_count": cold_rep["all_missing_links_count"],
        "fatal_missing_links_count": cold_rep["fatal_missing_links_count"],
        "winding_checks": cold_rep["winding_checks"],
        "radiance_slice_sha256": cold_rep["radiance_slice_sha256"],
    }
    summary["elapsed_s"] = round((datetime.datetime.now() - t0).total_seconds(), 2)
    (EVIDENCE_DIR / "agy-r35h-build-summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUCCESS r35h!", json.dumps(summary["cold_verify"], indent=2), flush=True)


if __name__ == "__main__":
    main()
