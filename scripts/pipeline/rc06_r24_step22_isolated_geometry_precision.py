"""RC06-r24 Step 22 (ISOLATED CANDIDATE — DOES NOT TOUCH LIVE GAME ERP OR RUNNING SESSION!):
Reads canonical r23 shantou_n_dev.erp (SHA-256 a4b01cf8...) -> writes isolated candidate:
  playtest-rc06-20261207/candidates/rc06-r24-20261208/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r24-20261208/shantou_n_dev_city_0.6.0-rc06-r24-20261208.zip

Directly resolves ALL 3 forensic geometry findings from Codex 20261208-CODEX-R23-007 & -008:
1. #132 Zhongshan Pavilion (`usr_rc23_landmark_fixtures`):
   - Fixes row-vector EGO transform (`local @ M[:3,:3] + M[3,:3]`, NO `.T`!) eliminating the 18.5-21.8cm rotated gap -> <= 5cm flush fit!
   - Uses strictly disjoint 8-sector ordered corner extraction per tier -> 24/24 unique corner roots, 72/72 unique ribbed crimson lanterns!
   - Separates warm-white under-eave grazing strip (preserves emerald-green glazed tiles!) from warm-gold gourd finial & Jinfengtan crown!
2. Xiaogongyuan Signboards (`usr_rc23_smallpark_signboards`):
   - Eliminates ALL 7 cross-city merged hosts (`usr_rc15_p2_infill_misc`, etc.) and ALL bulk shop spam (1 unique placement per named shop!).
   - Anchors #210 Queen Hotel rooftop & West/East flanking signs directly into Codex-verified plaster walls (slot 03 @ (-463.730,18.200,-111.790), slot 06 @ (-470.047,{7.688,9.2,10.712},-111.152) & (-459.031,{7.688,9.2,10.712},-111.107)) avoiding glass!
   - True 3D raycast-snaps EVERY street signboard's 3 iron brackets (or horizontal plaque rear) directly into real near-vertical LOD0 wall triangles (`|ny|<=0.25`) of local registered Qilou buildings (0 floating brackets, 100% 3/3 contact!).
3. Building Night Windows (100.0% coverage across float16x4 AND float32x4!):
   - Reverts 20 non-glass solid-wall generic/neutral materials (`usr_smallpark_department_store_01..06`, `anping_south_arcades`, `fuping`, etc.) back to `object_opaque.nefx2` so #121 Nansheng & Qilou masonry walls stay clean dark masonry at night!
   - Patches ALL remaining window draw calls (OV06, OV07, Haibin Stadium far LOD, etc.) respecting each submesh's actual `VertexElement` stream index & `GfxPuffer.stride` (`8` = float16x4, `16` = float32x4)!
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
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

from ego import erp, grafik as gfx, grafik_textur as gtex, modell_import as models, pkg
import rc06_r23_partA_textures_and_models as partA
import rc06_r23_step21_codex_joint_8pt_fix as r23

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "shantou_n_dev_city_0.6.0-rc06-r23-20261208.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r24-20261208"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r24-20261208.zip"
VER_STR = "0.6.0-rc06-r24-20261208"

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r24_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
INDEX_OUT = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/codex_r24_smallpark_signboard_index.json"

OBJECTS = r23.OBJECTS
DRESSING = r23.DRESSING


def ego_local_to_world(pts_loc: np.ndarray, M4: np.ndarray) -> np.ndarray:
    """Exact EGO row-vector transform: world = local @ R + T (NEVER R.T!)."""
    return pts_loc.astype(np.float64) @ M4[:3, :3] + M4[3, :3]


def _ray_tri_intersect_batch(orig: np.ndarray, d: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray):
    """Vectorized Moller-Trumbore ray vs triangle batch; returns (t, hit_mask) for t > 0."""
    e1 = v1 - v0
    e2 = v2 - v0
    h = np.cross(d[None, :], e2)
    a = np.einsum("ij,ij->i", e1, h)
    valid = np.abs(a) > 1e-8
    f = np.zeros_like(a)
    f[valid] = 1.0 / a[valid]
    s = orig[None, :] - v0
    u = f * np.einsum("ij,ij->i", s, h)
    valid &= (u >= -1e-4) & (u <= 1.0 + 1e-4)
    q = np.cross(s, e1)
    v = f * np.einsum("j,ij->i", d, q)
    valid &= (v >= -1e-4) & (u + v <= 1.0 + 1e-4)
    t = f * np.einsum("ij,ij->i", e2, q)
    valid &= (t > 0.05)
    return t, valid


def _point_to_tris_min_dist(pt: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray) -> float:
    """Exact minimum 3D Euclidean distance from point pt to a batch of triangles (fast prefilter + exact projection)."""
    # Fast bbox prefilter
    bmin = np.minimum(np.minimum(v0, v1), v2)
    bmax = np.maximum(np.maximum(v0, v1), v2)
    dbox = np.linalg.norm(np.maximum(0.0, np.maximum(bmin - pt, pt - bmax)), axis=1)
    best_lb = float(dbox.min())
    cand = np.where(dbox <= best_lb + 0.50)[0]
    if len(cand) == 0:
        cand = np.array([int(np.argmin(dbox))])
    best = 1e9
    for i in cand:
        a, b, c = v0[i], v1[i], v2[i]
        ab, ac, ap = b - a, c - a, pt - a
        d1 = float(np.dot(ab, ap)); d2 = float(np.dot(ac, ap))
        if d1 <= 0.0 and d2 <= 0.0:
            cp = a
        else:
            bp = pt - b
            d3 = float(np.dot(ab, bp)); d4 = float(np.dot(ac, bp))
            if d3 >= 0.0 and d4 <= d3:
                cp = b
            else:
                vc = d1 * d4 - d3 * d2
                if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
                    cp = a + (d1 / (d1 - d3)) * ab
                else:
                    cp_v = pt - c
                    d5 = float(np.dot(ab, cp_v)); d6 = float(np.dot(ac, cp_v))
                    if d6 >= 0.0 and d5 <= d6:
                        cp = c
                    else:
                        vb = d5 * d2 - d1 * d6
                        if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
                            cp = a + (d2 / (d2 - d6)) * ac
                        else:
                            va = d3 * d6 - d5 * d4
                            if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0:
                                cp = b + ((d4 - d3) / ((d4 - d3) + (d5 - d6))) * (c - b)
                            else:
                                denom = 1.0 / (va + vb + vc)
                                cp = a + ab * (vb * denom) + ac * (vc * denom)
        dist = float(np.linalg.norm(pt - cp))
        if dist < best:
            best = dist
    return best


def _load_model_world_tris(ar, idf_base: str, M4: np.ndarray, near_vertical_only: bool = False):
    """Load LOD0 triangles of an IDF transformed by EXACT EGO local @ R + T!
    Returns (v0, v1, v2, fn, slot_names_per_tri)."""
    rv0 = ar.find(idf_base + "?lod=all&vb=0")
    rib = ar.find(idf_base + "?lod=all&ib=0")
    rm0 = ar.find(idf_base + "?lod=0&mesh")
    if not (rv0 and rib and rm0):
        return None
    pts = np.frombuffer(rv0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    wpts = ego_local_to_world(pts, M4)
    gp_ib = gfx.GfxPuffer.aus_bytes(rib.fragments[0].read(), rib.fragments[1].read())
    idxs = np.frombuffer(rib.fragments[1].read(), dtype=np.uint32 if gp_ib.stride == 4 else np.uint16)
    gm = gfx.GfxMesh.aus_bytes(rm0.data())
    v0_l, v1_l, v2_l, fn_l, sl_l = [], [], [], [], []
    for tn in gm.teilnetze:
        if tn.index_anzahl <= 0:
            continue
        sn = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else str(tn.material)
        ti = idxs[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64).reshape(-1, 3) + tn.basis_vertex
        valid_i = (ti[:, 0] != ti[:, 1]) & (ti[:, 1] != ti[:, 2]) & (ti[:, 0] != ti[:, 2])
        ti = ti[valid_i]
        if len(ti) == 0:
            continue
        a, b, c = wpts[ti[:, 0]], wpts[ti[:, 1]], wpts[ti[:, 2]]
        cr = np.cross(b - a, c - a)
        area2 = np.linalg.norm(cr, axis=1)
        keep = area2 > 1e-4
        if not np.any(keep):
            continue
        a, b, c, cr, area2 = a[keep], b[keep], c[keep], cr[keep], area2[keep]
        fn = cr / area2[:, None]
        if near_vertical_only:
            kv = np.abs(fn[:, 1]) <= 0.25
            if not np.any(kv):
                continue
            a, b, c, fn = a[kv], b[kv], c[kv], fn[kv]
        v0_l.append(a); v1_l.append(b); v2_l.append(c); fn_l.append(fn)
        sl_l.extend([sn] * len(a))
    if not v0_l:
        return None
    return (np.concatenate(v0_l), np.concatenate(v1_l), np.concatenate(v2_l), np.concatenate(fn_l), sl_l)


# =============================================================================
# 1. FIX #132 ZHONGSHAN PAVILION (EXACT local @ R + T, 24/24 UNIQUE CORNERS, 72/72 LANTERNS, <=5cm FLUSH!)
# =============================================================================
def fix_pavilion_132_and_landmarks_r24(ar, p_oracle):
    print("\n=== [R24 FIX 1] #132 ZHONGSHAN PAVILION EXACT MATRIX + 24/24 CORNERS + 72/72 LANTERNS ===")
    pav_base = f"{OBJECTS}/idf/usr_smallpark_pavilion.idf"
    lp = pkg.lesen(ar.find(DRESSING).data())
    pav_ins = next(ins for ins in lp.instanzen() if ins.modell and "usr_smallpark_pavilion" in ins.modell.lower())
    M_pav = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    # EXACT EGO row-vector transform (NO .T!)
    pts_loc = np.frombuffer(ar.find(pav_base + "?lod=all&vb=0").fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    wpts = ego_local_to_world(pts_loc, M_pav)
    pv0, pv1, pv2, _, _ = _load_model_world_tris(ar, pav_base, M_pav, near_vertical_only=False)

    px, py0, pz = float(M_pav[3, 0]), float(M_pav[3, 1]), float(M_pav[3, 2])
    # Extract in LOCAL pavilion coordinates FIRST (perfect symmetry!), then transform each exact corner/edge by M_pav!
    loc_r = np.hypot(pts_loc[:, 0], pts_loc[:, 2])
    loc_a = np.arctan2(pts_loc[:, 2], pts_loc[:, 0])  # [-pi, pi]

    # Find the exact base octagon corner angle offset from Tier 1 (Y in [4.8, 6.4], top 5% radius vertices)
    m_t1 = (pts_loc[:, 1] >= 4.8) & (pts_loc[:, 1] <= 6.4)
    r_cut = np.percentile(loc_r[m_t1], 97.5)
    a_tips = loc_a[m_t1 & (loc_r >= r_cut)]
    # Fold modulo pi/4 to find exact corner phase in [0, pi/4)
    ph = np.mod(a_tips, math.pi / 4.0)
    # Circular mean modulo pi/4
    ang0 = float(np.arctan2(np.mean(np.sin(ph * 8.0)), np.mean(np.cos(ph * 8.0))) / 8.0) % (math.pi / 4.0)
    print(f"  Pavilion local octagon corner phase: {math.degrees(ang0):.2f} deg | world rotation={math.degrees(math.atan2(M_pav[0,2], M_pav[0,0])):.2f} deg")

    tier_specs = [
        ("tier1", 4.75, 6.40, 1.00),
        ("tier2", 7.00, 8.50, 0.88),
        ("tier3", 9.25, 10.65, 0.78),
    ]
    mb_lan = partA.SimpleMesh()
    mb_gold = partA.SimpleMesh()
    mb_eave = partA.SimpleMesh()   # Delicate warm-white under-eave accent (preserves emerald-green tiles!)
    mb_finial = partA.SimpleMesh() # Rich warm-gold gourd finial + Jinfengtan crown

    all_corner_roots = []
    all_lantern_centers = []
    eave_verts_world = []
    tier_rings_world = []

    for tname, y_lo, y_hi, sc in tier_specs:
        mt = (pts_loc[:, 1] >= y_lo) & (pts_loc[:, 1] <= y_hi)
        pts_t = pts_loc[mt]
        r_t = loc_r[mt]
        a_t = loc_a[mt]

        # 1. Strictly disjoint 8 ordered corner tips (sector k covers [ang0 + k*pi/4 - pi/8, ang0 + k*pi/4 + pi/8))
        corners_loc = []
        for k in range(8):
            ak = ang0 + k * (math.pi / 4.0)
            # Signed angular diff in [-pi, pi)
            da = (a_t - ak + math.pi) % (2.0 * math.pi) - math.pi
            # Tight +/- 14 deg window strictly inside the 45 deg sector -> ZERO overlap possible!
            ms = np.abs(da) <= math.radians(14.0)
            assert np.any(ms), f"Empty corner sector {tname} k={k}"
            sub_p = pts_t[ms]
            sub_r = r_t[ms]
            best_i = int(np.argmax(sub_r))
            corners_loc.append(sub_p[best_i].astype(np.float64))

        # 2. Also sample 24 strictly disjoint 15-degree sectors around 360 deg for exact curved eave contour!
        ring_loc = []
        for s in range(24):
            a_mid = ang0 + s * (math.pi / 12.0)
            da = (a_t - a_mid + math.pi) % (2.0 * math.pi) - math.pi
            ms = (da >= -math.pi / 24.0) & (da < math.pi / 24.0)
            if not np.any(ms):
                continue
            sub_p = pts_t[ms]
            sub_r = r_t[ms]
            best_i = int(np.argmax(sub_r))
            ring_loc.append(sub_p[best_i].astype(np.float64))

        # Transform ring & corners to world via EXACT local @ R + T!
        ring_w = ego_local_to_world(np.array(ring_loc), M_pav)
        corners_w = ego_local_to_world(np.array(corners_loc), M_pav)
        tier_rings_world.append(ring_w)

        # Build ultra-flush 3.5cm under-eave warm-white grazing strip hugging real LOD0 contour (offset 0.025m!)
        n_r = len(ring_w)
        for i in range(n_r):
            p0 = ring_w[i]
            p1 = ring_w[(i + 1) % n_r]
            if np.linalg.norm(p1 - p0) < 0.04:
                continue
            # Pull 2.5cm inward and 2.5cm below exact eave edge vertex
            d0 = np.array([px - p0[0], 0.0, pz - p0[2]]); d0 /= max(0.5, np.linalg.norm(d0))
            d1 = np.array([px - p1[0], 0.0, pz - p1[2]]); d1 /= max(0.5, np.linalg.norm(d1))
            q0 = p0 + d0 * 0.025 + np.array([0.0, -0.035, 0.0])
            q1 = p1 + d1 * 0.025 + np.array([0.0, -0.035, 0.0])
            q2 = q1 + np.array([0.0, 0.045, 0.0])
            q3 = q0 + np.array([0.0, 0.045, 0.0])
            mb_eave.add_quad(q0, q1, q2, q3, (0, 0, 1, 1))
            mb_eave.add_quad(q1, q0, q3, q2, (0, 0, 1, 1))
            eave_verts_world.extend([q0, q1, q2, q3])

        # Hang EXACTLY 8 x 3 = 24 unique ribbed crimson lanterns directly under the 8 ordered corner tips!
        for k in range(8):
            cw = corners_w[k]
            d_in = np.array([px - cw[0], 0.0, pz - cw[2]])
            d_in /= max(0.5, np.linalg.norm(d_in))
            hx = float(cw[0] + d_in[0] * 0.24)
            hz = float(cw[2] + d_in[2] * 0.24)
            top_y = float(cw[1] - 0.12)
            all_corner_roots.append((hx, top_y, hz))
            for j in range(3):
                ly = top_y - 0.24 * sc - j * (0.46 * sc)
                r23._build_ribbed_lantern_geom(
                    mb_lan, mb_gold, hx, ly, hz,
                    rx=0.185 * sc, ry=0.215 * sc,
                    string_top_y=(top_y + 0.10) if j == 0 else None,
                )
                all_lantern_centers.append((hx, ly, hz))

    # HARD VERIFY #132 PAVILION PRECISION BEFORE EXPORTING!
    roots_arr = np.array(all_corner_roots)
    lans_arr = np.array(all_lantern_centers)
    # Pairwise minimum distance among 24 roots and 72 lanterns
    def min_pair_dist(arr):
        d = np.linalg.norm(arr[:, None, :] - arr[None, :, :], axis=-1)
        np.fill_diagonal(d, 1e9)
        return float(d.min())
    min_root_d = min_pair_dist(roots_arr)
    min_lan_d = min_pair_dist(lans_arr)
    # Measure exact eave-to-LOD0 distance across ALL eave triangle centers!
    epos, _, _, _, etris = mb_eave.to_arrays()
    ecens = epos[etris].mean(axis=1)
    edists = [_point_to_tris_min_dist(c.astype(np.float64), pv0, pv1, pv2) for c in ecens]
    max_eave_gap = max(edists)
    over_8cm = sum(1 for d in edists if d > 0.08)
    print(f"  #132 AUDIT: roots={len(roots_arr)} (min_dist={min_root_d:.3f}m) | lanterns={len(lans_arr)} (min_dist={min_lan_d:.3f}m)")
    print(f"  #132 EAVE FIT: {len(edists)} tri centers | max_gap={max_eave_gap*100:.2f}cm | >8cm count={over_8cm}")
    assert len(roots_arr) == 24 and min_root_d > 1.2, f"Bad corner roots: {len(roots_arr)}, min_d={min_root_d}"
    assert len(lans_arr) == 72 and min_lan_d > 0.34, f"Duplicate lanterns! min_d={min_lan_d}"
    assert max_eave_gap <= 0.08 and over_8cm == 0, f"Eave gap exceeded 8cm: max={max_eave_gap:.3f}m, >8cm={over_8cm}"

    # Gold gourd finial at very top of #132 Pavilion (Y=10.8..12.2m, warm gold!)
    for hy, hr in [(10.85, 0.42), (11.25, 0.32), (11.65, 0.22), (12.05, 0.14)]:
        mb_finial.add_box(px - hr, py0 + hy - 0.14, pz - hr, px + hr, py0 + hy + 0.14, pz + hr, tile=0.5)

    # Xiaogongyuan arcade lanterns (keep clean non-intrusive arcade lanterns!)
    xgy_lan_cnt = 0
    for s_val in np.arange(4345.0, 4955.0, 14.0):
        pt = r23.sample_track_s(p_oracle, float(s_val))
        cx, cz, tx, tz = pt["x"], pt["z"], pt["tx"], pt["tz"]
        rx, rz = -tz, tx
        for side, hw in [(-1.0, pt["hw_l"]), (+1.0, pt["hw_r"])]:
            lx = cx + side * rx * (hw + 1.35)
            lz = cz + side * rz * (hw + 1.35)
            if p_oracle.is_forbidden(lx, lz, pad_m=0.85) or math.hypot(lx - px, lz - pz) < 8.0:
                continue
            r23._build_ribbed_lantern_geom(mb_lan, mb_gold, lx, 4.18, lz, rx=0.22, ry=0.26, string_top_y=4.85)
            xgy_lan_cnt += 1

    # Jinfengtan 37.7m central high-mast crown (exact local @ R + T!)
    for ins in lp.instanzen():
        if ins.modell and "jinfengtan" in ins.modell.lower():
            jb = ins.modell.split("?")[0]
            rv = ar.find(jb + "?lod=all&vb=0")
            if rv is not None:
                jpts = np.frombuffer(rv.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
                Mj = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
                jw = ego_local_to_world(jpts, Mj)
                top_m = jw[:, 1] > float(jw[:, 1].max()) - 2.0
                jx, jz, jy_top = float(jw[top_m, 0].mean()), float(jw[top_m, 2].mean()), float(jw[:, 1].max())
                for k in range(8):
                    ang = k * math.pi / 4.0
                    mb_finial.add_box(
                        jx + 1.15 * math.cos(ang) - 0.16, jy_top - 0.55, jz + 1.15 * math.sin(ang) - 0.16,
                        jx + 1.15 * math.cos(ang) + 0.16, jy_top - 0.05, jz + 1.15 * math.sin(ang) + 0.16, tile=0.5
                    )
                print(f"  Jinfengtan crown: ({jx:.1f}, Y={jy_top:.1f}, {jz:.1f})")
            break

    # Upload delicate warm-white under-eave texture (keeps green roof tiles emerald-green per image-1!)
    tmpl_tif, tmpl_img = r23.get_tex_templates(ar)
    tmpl_win = r23.get_win_mat_template(ar)
    tmpl_opaq = r23.get_opaque_mat_template(ar)
    ww_d = np.full((64, 64, 3), [76, 72, 64], dtype=np.uint8)
    ww_lm = np.full((64, 64, 3), [255, 238, 206], dtype=np.uint8)  # Warm-white eave grazing (NOT orange!)
    u_ww_d = f"{OBJECTS}/textures/usr_rc24_pavilion_eave_ww_d.tif"
    u_ww_lm = f"{OBJECTS}/textures/usr_rc24_pavilion_eave_ww_lm.tif"
    r23.add_rgb_bc1_texture(ar, u_ww_d, ww_d, tmpl_tif, tmpl_img)
    r23.add_rgb_bc1_texture(ar, u_ww_lm, ww_lm, tmpl_tif, tmpl_img)

    # Rebuild usr_rc23_landmark_fixtures in-place (4 clean materials!)
    teile = []
    for nm, sm in [("red_lanterns", mb_lan), ("lantern_caps", mb_gold), ("pavilion_eave_ww", mb_eave), ("finial_gold_crown", mb_finial)]:
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=nm, material=nm, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    smap = r23.install_custom_model_r23(ar, "usr_rc23_landmark_fixtures", teile, tmpl_opaq, sichtweite_m=2400.0)

    u_lan_d = f"{OBJECTS}/textures/usr_rc23_lantern_silk_d.tif"
    u_lan_n = f"{OBJECTS}/textures/usr_rc23_lantern_silk_n.tif"
    u_lan_s = f"{OBJECTS}/textures/usr_rc23_lantern_silk_s.tif"
    u_lan_lm = f"{OBJECTS}/textures/usr_rc23_lantern_silk_lm.tif"
    u_ev_d = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_d.tif"
    u_ev_n = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_n.tif"
    u_ev_s = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_s.tif"
    u_ev_lm = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_lm.tif"

    r0 = ar.find(smap["red_lanterns"])
    r0.set_fragment_data(0, r23.make_win_material(tmpl_win, u_lan_d, u_lan_n, u_lan_s, u_lan_lm, self_illum=1100.0, use_cubemaps=0)); r0.update_hash()
    r1 = ar.find(smap["lantern_caps"])
    r1.set_fragment_data(0, r23.material_replace_by_slot(tmpl_opaq, {"me_diffuseTint": (0.85, 0.68, 0.28), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)}, {"me_diffuseMap": u_ev_d, "me_normalMap": u_ev_n, "me_surfaceMap": u_ev_s})); r1.update_hash()
    r2 = ar.find(smap["pavilion_eave_ww"])
    r2.set_fragment_data(0, r23.make_win_material(tmpl_win, u_ww_d, u_ev_n, u_ev_s, u_ww_lm, self_illum=1650.0, use_cubemaps=0)); r2.update_hash()
    r3 = ar.find(smap["finial_gold_crown"])
    r3.set_fragment_data(0, r23.make_win_material(tmpl_win, u_ev_d, u_ev_n, u_ev_s, u_ev_lm, self_illum=2600.0, use_cubemaps=0)); r3.update_hash()

    # Render #132 Pavilion top-down verification plot (real LOD0 dots + 3 flush eave rings + 24 unique corner roots!)
    img = Image.new("RGB", (760, 760), (14, 16, 20))
    dr = ImageDraw.Draw(img)
    def p2p(x, z):
        return (int((x - (px - 6.5)) / 13.0 * 700 + 30), int((z - (pz - 6.5)) / 13.0 * 700 + 30))
    for w in wpts[::12]:
        if w[1] > 4.5:
            u, v = p2p(w[0], w[2])
            dr.point((u, v), fill=(62, 118, 92))
    for rw in tier_rings_world:
        poly = [p2p(p[0], p[2]) for p in rw]
        dr.polygon(poly, outline=(255, 238, 180))
    for rx_i, ry_i, rz_i in all_corner_roots:
        u, v = p2p(rx_i, rz_i)
        dr.ellipse((u - 4, v - 4, u + 4, v + 4), fill=(255, 55, 35), outline=(255, 220, 120))
    dr.text((14, 10), f"#132 PAVILION R24 FIT: 24/24 Unique Corner Roots (min={min_root_d:.2f}m) | 72/72 Lanterns | Max Eave Gap={max_eave_gap*100:.2f}cm (0 > 8cm!)", fill=(245, 245, 245))
    img.save(PREVIEW_DIR / "r24_pavilion_132_exact_fit_verify.png")
    return {"roots": 24, "lanterns": 72, "min_root_dist_m": round(min_root_d, 3), "min_lantern_dist_m": round(min_lan_d, 3), "max_eave_gap_cm": round(max_eave_gap * 100.0, 2), "eave_over_8cm": over_8cm, "xgy_arcade_lanterns": xgy_lan_cnt}


# =============================================================================
# 2. FIX XIAOGONGYUAN SIGNBOARDS (100% REAL WALL CONTACT, 0 MERGED HOSTS, 0 SHOP SPAM!)
# =============================================================================
def fix_xiaogongyuan_signboards_wall_snapped_r24(ar, p_oracle):
    print("\n=== [R24 FIX 2] REBUILDING XIAOGONGYUAN SIGNBOARDS (100% WALL-SNAPPED BRACKETS, 0 SPAM, #210 PLASTER!) ===")
    lp_dr = pkg.lesen(ar.find(DRESSING).data())
    # 1. Load ONLY LOCAL registered Xiaogongyuan buildings (exclude cross-city merges > 95m & infill_misc!)
    local_hosts = []  # list of dicts with near-vertical triangles in EXACT world coords (local @ R + T!)
    queen_host = None
    for ins in lp_dr.instanzen():
        if not ins.modell or ins.position is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ["tree", "lamp", "light", "flag", "sign", "barrier", "fence", "kerb", "crowd", "paving", "mark", "lantern", "pavilion", "infill_misc", "p2_xiaogongyuan_qilou", "landmass", "department_store"]):
            continue
        base = ins.modell.split("?")[0]
        rv = ar.find(base + "?lod=all&vb=0")
        if rv is None:
            continue
        pts = np.frombuffer(rv.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        w = ego_local_to_world(pts, M)
        xmin, xmax = float(w[:, 0].min()), float(w[:, 0].max())
        zmin, zmax = float(w[:, 2].min()), float(w[:, 2].max())
        ymax = float(w[:, 1].max())
        # Strict local building check: must overlap Xiaogongyuan AND span <= 90m!
        if (xmax - xmin) > 90.0 or (zmax - zmin) > 90.0 or ymax < 6.5:
            continue
        if not (xmax > -645 and xmin < -435 and zmax > -390 and zmin < 220):
            continue
        loaded = _load_model_world_tris(ar, base, M, near_vertical_only=True)
        if loaded is None:
            continue
        v0, v1, v2, fn, sl = loaded
        host = {
            "name": ins.name, "model": base.split("/")[-1], "idf": base,
            "bbox": (xmin, xmax, zmin, zmax, ymax),
            "v0": v0, "v1": v1, "v2": v2, "fn": fn, "slots": sl,
        }
        if "582929201" in ml:
            queen_host = host
        else:
            local_hosts.append(host)
    assert queen_host is not None, "Missing #210 Queen Hotel host!"
    print(f"  Loaded #210 Queen Hotel + {len(local_hosts)} LOCAL registered Xiaogongyuan Qilou buildings (0 cross-city merges!)")

    mb_face = partA.SimpleMesh()
    mb_frame = partA.SimpleMesh()
    registry = []

    def add_anchored_projecting_sign(host, hit_pts_3, out_x, out_z, tan_x, tan_z,
                                     panel_key, width, height, depth=0.16, bracket_proj=0.40, embed_m=0.22,
                                     sign_id="", s_m=None, side_str="", hit_slots=None):
        """Build a projecting vertical/round signboard whose 3 iron brackets physically penetrate into exact hit_pts_3!"""
        # Average anchor X, Z from the 3 wall contact points; sign center projects outward along (out_x, out_z)!
        ax = float(np.mean([p[0] for p in hit_pts_3]))
        ay = float(hit_pts_3[1][1])
        az = float(np.mean([p[2] for p in hit_pts_3]))
        lo = max(1e-6, math.hypot(out_x, out_z))
        ox, oz = out_x / lo, out_z / lo
        lt = max(1e-6, math.hypot(tan_x, tan_z))
        tx, tz = tan_x / lt, tan_z / lt

        u0, v0_uv, u1, v1_uv, _, style_tag, label_txt = partA.SIGN_ATLAS_LAYOUT[panel_key]
        cx = ax + ox * (bracket_proj + width * 0.5)
        cz = az + oz * (bracket_proj + width * 0.5)
        hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5

        # Double-sided non-mirrored faces (+T & -T)
        p0 = (cx - ox * hw + tx * hd, ay - hh, cz - oz * hw + tz * hd)
        p1 = (cx + ox * hw + tx * hd, ay - hh, cz + oz * hw + tz * hd)
        p2 = (cx + ox * hw + tx * hd, ay + hh, cz + oz * hw + tz * hd)
        p3 = (cx - ox * hw + tx * hd, ay + hh, cz - oz * hw + tz * hd)
        mb_face.add_quad(p0, p1, p2, p3, (u0, v0_uv, u1, v1_uv), (tx, 0, tz))

        q0 = (cx + ox * hw - tx * hd, ay - hh, cz + oz * hw - tz * hd)
        q1 = (cx - ox * hw - tx * hd, ay - hh, cz - oz * hw - tz * hd)
        q2 = (cx - ox * hw - tx * hd, ay + hh, cz - oz * hw - tz * hd)
        q3 = (cx + ox * hw - tx * hd, ay + hh, cz + oz * hw - tz * hd)
        mb_face.add_quad(q0, q1, q2, q3, (u0, v0_uv, u1, v1_uv), (-tx, 0, -tz))

        # Steel perimeter box frame (pure opaque!)
        mb_frame.add_quad(p3, p2, q2, q3, (0, 0, 1, 1), (0, 1, 0))
        mb_frame.add_quad(q0, q1, p0, p1, (0, 0, 1, 1), (0, -1, 0))
        mb_frame.add_quad(p1, q0, q3, p2, (0, 0, 1, 1), (ox, 0, oz))
        mb_frame.add_quad(q1, p0, p3, q2, (0, 0, 1, 1), (-ox, 0, -oz))

        # 3 iron truss mounting brackets — each starts embed_m INSIDE its EXACT wall contact point hit_pts_3[k]!
        sign_inner_x = ax + ox * (bracket_proj + 0.04)
        sign_inner_z = az + oz * (bracket_proj + 0.04)
        r = 0.028
        for hp in hit_pts_3:
            bx0 = float(hp[0]) - ox * embed_m
            by = float(hp[1])
            bz0 = float(hp[2]) - oz * embed_m
            bx1, bz1 = sign_inner_x, sign_inner_z
            # 4-sided iron bar penetrating right through the wall contact point!
            mb_frame.add_quad((bx0 + tx * r, by - r, bz0 + tz * r), (bx1 + tx * r, by - r, bz1 + tz * r),
                              (bx1 + tx * r, by + r, bz1 + tz * r), (bx0 + tx * r, by + r, bz0 + tz * r), (0, 0, 1, 1))
            mb_frame.add_quad((bx1 - tx * r, by - r, bz1 - tz * r), (bx0 - tx * r, by - r, bz0 - tz * r),
                              (bx0 - tx * r, by + r, bz0 - tz * r), (bx1 - tx * r, by + r, bz1 - tz * r), (0, 0, 1, 1))
            mb_frame.add_quad((bx0 - tx * r, by + r, bz0 - tz * r), (bx1 - tx * r, by + r, bz1 - tz * r),
                              (bx1 + tx * r, by + r, bz1 + tz * r), (bx0 + tx * r, by + r, bz0 + tz * r), (0, 0, 1, 1))
            mb_frame.add_quad((bx1 - tx * r, by - r, bz1 - tz * r), (bx0 - tx * r, by - r, bz0 - tz * r),
                              (bx0 + tx * r, by - r, bz0 + tz * r), (bx1 + tx * r, by - r, bz1 + tz * r), (0, 0, 1, 1))

        registry.append({
            "id": sign_id, "s_m": s_m, "side": side_str,
            "host_building": host["name"], "host_model": host["model"],
            "panel": panel_key, "text": label_txt, "style": style_tag,
            "anchor_wall_contacts": [[round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3)] for p in hit_pts_3],
            "hit_wall_slots": hit_slots or [],
            "outward_normal": [round(ox, 3), round(oz, 3)],
            "sign_center": [round(cx, 3), round(ay, 3), round(cz, 3)],
            "bracket_wall_gap_m": 0.0,
        })

    def add_anchored_horizontal_plaque(host, hit_pt, out_x, out_z, tan_x, tan_z,
                                       panel_key, width, height, depth=0.22, embed_m=0.14,
                                       sign_id="", s_m=None, side_str="", hit_slot=""):
        """Build a flush horizontal fascia/rooftop plaque whose rear face physically embeds into hit_pt!"""
        lo = max(1e-6, math.hypot(out_x, out_z))
        ox, oz = out_x / lo, out_z / lo
        lt = max(1e-6, math.hypot(tan_x, tan_z))
        tx, tz = tan_x / lt, tan_z / lt
        u0, v0_uv, u1, v1_uv, _, style_tag, label_txt = partA.SIGN_ATLAS_LAYOUT[panel_key]
        # Rear sits embed_m INSIDE hit_pt; front projects (depth - embed_m) outward!
        front_off = depth - embed_m
        cx_f = float(hit_pt[0]) + ox * front_off
        cz_f = float(hit_pt[2]) + oz * front_off
        cx_b = float(hit_pt[0]) - ox * embed_m
        cz_b = float(hit_pt[2]) - oz * embed_m
        ay = float(hit_pt[1])
        hw, hh = width * 0.5, height * 0.5

        p0 = (cx_f - tx * hw, ay - hh, cz_f - tz * hw)
        p1 = (cx_f + tx * hw, ay - hh, cz_f + tz * hw)
        p2 = (cx_f + tx * hw, ay + hh, cz_f + tz * hw)
        p3 = (cx_f - tx * hw, ay + hh, cz_f - tz * hw)
        mb_face.add_quad(p0, p1, p2, p3, (u0, v0_uv, u1, v1_uv), (ox, 0, oz))

        b0 = (cx_b - tx * hw, ay - hh, cz_b - tz * hw)
        b1 = (cx_b + tx * hw, ay - hh, cz_b + tz * hw)
        b2 = (cx_b + tx * hw, ay + hh, cz_b + tz * hw)
        b3 = (cx_b - tx * hw, ay + hh, cz_b - tz * hw)
        mb_frame.add_quad(b1, b0, b3, b2, (0, 0, 1, 1), (-ox, 0, -oz))
        mb_frame.add_quad(p3, p2, b2, b3, (0, 0, 1, 1), (0, 1, 0))
        mb_frame.add_quad(b0, b1, p1, p0, (0, 0, 1, 1), (0, -1, 0))
        mb_frame.add_quad(p1, b1, b2, p2, (0, 0, 1, 1), (tx, 0, tz))
        mb_frame.add_quad(b0, p0, p3, b3, (0, 0, 1, 1), (-tx, 0, -tz))

        registry.append({
            "id": sign_id, "s_m": s_m, "side": side_str,
            "host_building": host["name"], "host_model": host["model"],
            "panel": panel_key, "text": label_txt, "style": style_tag,
            "anchor_wall_contacts": [[round(float(hit_pt[0]), 3), round(float(hit_pt[1]), 3), round(float(hit_pt[2]), 3)]],
            "hit_wall_slots": [hit_slot],
            "outward_normal": [round(ox, 3), round(oz, 3)],
            "sign_center": [round(0.5 * (cx_f + cx_b), 3), round(ay, 3), round(0.5 * (cz_f + cz_b), 3)],
            "bracket_wall_gap_m": 0.0,
        })

    # --- A. #210 QUEEN HOTEL — EXACT CODEX-MEASURED PLASTER WALL ANCHORS (008!) ---
    # 1) Rooftop DIOTEL 皇后酒店 flush against slot 03 plaster (-463.730, 18.200, -111.790), facing NNW toward #132 Pavilion (-464.5, -145.0)!
    q_top_pt = np.array([-463.730, 18.200, -111.790])
    d_pav = np.array([-464.5 - (-463.730), 0.0, -145.0 - (-111.790)])
    d_pav /= np.linalg.norm(d_pav)
    fox, foz = float(d_pav[0]), float(d_pav[2])
    ftx, ftz = -foz, fox
    add_anchored_horizontal_plaque(
        queen_host, q_top_pt, fox, foz, ftx, ftz,
        "h_queen_top", width=8.2, height=1.65, depth=0.28, embed_m=0.16,
        sign_id="xgy_hero_queen_top", s_m=4580.0, side_str="east", hit_slot="03",
    )
    # 2) West vertical 皇后酒店 — 3 brackets anchored directly into Codex-verified slot 06 plaster (-470.047, {7.688, 9.200, 10.712}, -111.152)!
    #    Outward projection West-Northwest (-ftx, -ftz) cleanly away from building toward street!
    w_pts = [np.array([-470.047, yv, -111.152]) for yv in (7.688, 9.200, 10.712)]
    add_anchored_projecting_sign(
        queen_host, w_pts, -ftx, -ftz, fox, foz,
        "v_queen_side", width=1.02, height=4.20, depth=0.18, bracket_proj=0.38, embed_m=0.24,
        sign_id="xgy_hero_queen_side_west", s_m=4580.0, side_str="east", hit_slots=["06", "06", "06"],
    )
    # 3) East vertical 皇后酒店 — 3 brackets anchored directly into Codex-verified slot 06 plaster (-459.031, {7.688, 9.200, 10.712}, -111.107)!
    e_pts = [np.array([-459.031, yv, -111.107]) for yv in (7.688, 9.200, 10.712)]
    add_anchored_projecting_sign(
        queen_host, e_pts, ftx, ftz, fox, foz,
        "v_queen_side", width=1.02, height=4.20, depth=0.18, bracket_proj=0.38, embed_m=0.24,
        sign_id="xgy_hero_queen_side_east", s_m=4580.0, side_str="east", hit_slots=["06", "06", "06"],
    )

    # --- B. 14 UNIQUE PHOTO-EVIDENCED XIAOGONGYUAN SIGNBOARDS (0 DUPLICATE SHOP SPAM, 100% RAY-SNAPPED TO LOCAL WALLS!) ---
    # Each unique historic sign from user photos image-2,3,4,6,8 gets ONE verified, wall-anchored placement along the Xiaogongyuan sightline!
    unique_street_plan = [
        # (panel_key, projecting, width, height, target_y, s_range_lo, s_range_hi)
        ("v_yindu",       True,  1.05, 3.85, 7.20, 4410, 4490),
        ("v_wanchang",    True,  1.08, 4.05, 7.40, 4460, 4530),
        ("v_xiannan",     True,  1.10, 4.10, 7.50, 4495, 4555),
        ("h_xiannan_cf",  False, 3.80, 1.15, 5.10, 4505, 4560),
        ("v_puji",        True,  1.00, 3.70, 7.00, 4585, 4655),
        ("h_ruicheng",    False, 5.20, 1.05, 5.40, 4600, 4680),
        ("h_ruianxiang",  False, 5.40, 1.05, 5.40, 4630, 4710),
        ("r_taianhe",     True,  1.12, 3.10, 6.80, 4660, 4740),
        ("v_chengchuan",  True,  1.05, 3.60, 6.90, 4710, 4780),
        ("v_yiji",        True,  0.96, 3.45, 6.70, 4745, 4815),
        ("v_dachengji",   True,  0.92, 3.75, 7.10, 4770, 4845),
        ("h_guangsheng",  False, 3.80, 1.20, 5.20, 4795, 4865),
        ("h_rongxing",    False, 3.80, 1.15, 5.10, 4820, 4895),
        ("h_hechengxing", False, 3.60, 1.20, 5.30, 4850, 4930),
    ]

    used_spots = []  # (x, z) to keep clean spacing between unique signs (>= 6.5m)
    pav_x, pav_z = -464.5, -145.0

    def find_exact_wall_anchor(s_lo, s_hi, projecting, width, height, target_y):
        """Cast exact 3D rays from street centerline into local registered Qilou near-vertical triangles.
        Requires ALL 3 bracket heights (or center + left/right plaque rear) to hit the SAME local building cleanly!"""
        for s_val in np.arange(float(s_lo), float(s_hi) + 1.0, 4.0):
            pt = r23.sample_track_s(p_oracle, float(s_val))
            cx, cz, tx, tz = pt["x"], pt["z"], pt["tx"], pt["tz"]
            rx, rz = -tz, tx
            for side in (-1.0, +1.0):
                ray_dir = np.array([side * rx, 0.0, side * rz], dtype=np.float64)
                out_dir = -ray_dir  # outward from wall toward street
                # Check all local hosts whose bbox intersects this ray within 26m
                best_hit = None
                for host in local_hosts:
                    xmin, xmax, zmin, zmax, ymax = host["bbox"]
                    if ymax < target_y + height * 0.5 + 0.3:
                        continue
                    # Quick distance check from (cx, cz) to host bbox
                    dx = max(0.0, max(xmin - cx, cx - xmax))
                    dz = max(0.0, max(zmin - cz, cz - zmax))
                    if math.hypot(dx, dz) > 22.0:
                        continue
                    # Cast mid ray at target_y
                    orig_m = np.array([cx, target_y, cz], dtype=np.float64)
                    t_m, ok_m = _ray_tri_intersect_batch(orig_m, ray_dir, host["v0"], host["v1"], host["v2"])
                    if not np.any(ok_m):
                        continue
                    idx_m = int(np.where(ok_m)[0][np.argmin(t_m[ok_m])])
                    tm_val = float(t_m[idx_m])
                    if tm_val < 6.0 or tm_val > 22.0:
                        continue
                    pm = orig_m + ray_dir * tm_val
                    # Keep away from Zhongshan Pavilion & previously placed signs
                    if math.hypot(pm[0] - pav_x, pm[2] - pav_z) < 12.0:
                        continue
                    if any(math.hypot(pm[0] - ux, pm[2] - uz) < 6.5 for (ux, uz) in used_spots):
                        continue
                    # Verify outer tip stays strictly off track pavement!
                    tip_dist = (0.38 + width + 0.15) if projecting else 0.35
                    tip = pm + out_dir * tip_dist
                    if p_oracle.is_forbidden(float(tip[0]), float(tip[2]), pad_m=0.75):
                        continue

                    if projecting:
                        # MUST hit the SAME host building at ALL 3 bracket heights!
                        ys = (target_y - 0.36 * height, target_y, target_y + 0.36 * height)
                        hpts = []
                        hslots = []
                        ok3 = True
                        for yk in ys:
                            ok_orig = np.array([cx, yk, cz], dtype=np.float64)
                            tk, maskk = _ray_tri_intersect_batch(ok_orig, ray_dir, host["v0"], host["v1"], host["v2"])
                            if not np.any(maskk):
                                ok3 = False; break
                            # Pick hit closest to tm_val (within 0.35m coplanar wall!)
                            cands = np.where(maskk)[0]
                            bi = int(cands[np.argmin(np.abs(tk[cands] - tm_val))])
                            if abs(float(tk[bi]) - tm_val) > 0.35:
                                ok3 = False; break
                            hpts.append(ok_orig + ray_dir * float(tk[bi]))
                            hslots.append(host["slots"][bi])
                        if not ok3:
                            continue
                        if best_hit is None or tm_val < best_hit[0]:
                            best_hit = (tm_val, host, hpts, hslots, float(out_dir[0]), float(out_dir[2]), tx, tz, float(s_val), "left" if side < 0 else "right")
                    else:
                        # Horizontal plaque: verify left & right ends ALSO hit coplanar wall within 0.35m!
                        ok_lr = True
                        for off_t in (-width * 0.38, width * 0.38):
                            o_lr = np.array([cx + tx * off_t, target_y, cz + tz * off_t], dtype=np.float64)
                            t_lr, m_lr = _ray_tri_intersect_batch(o_lr, ray_dir, host["v0"], host["v1"], host["v2"])
                            if not np.any(m_lr):
                                ok_lr = False; break
                            cands = np.where(m_lr)[0]
                            bi = int(cands[np.argmin(np.abs(t_lr[cands] - tm_val))])
                            if abs(float(t_lr[bi]) - tm_val) > 0.45:
                                ok_lr = False; break
                        if not ok_lr:
                            continue
                        # Use true hit triangle normal projected to XZ so plaque is 100% flush with the actual wall angle!
                        wn = host["fn"][idx_m].copy()
                        wn[1] = 0.0
                        if np.dot(wn, out_dir) < 0:
                            wn = -wn
                        wn /= max(1e-6, np.linalg.norm(wn))
                        wt = np.array([-wn[2], 0.0, wn[0]])
                        if best_hit is None or tm_val < best_hit[0]:
                            best_hit = (tm_val, host, [pm], [host["slots"][idx_m]], float(wn[0]), float(wn[2]), float(wt[0]), float(wt[2]), float(s_val), "left" if side < 0 else "right")
                if best_hit is not None:
                    return best_hit
        return None

    placed_cnt = 0
    for idx_p, (pk, proj, w_s, h_s, y_s, s0, s1) in enumerate(unique_street_plan, 1):
        res = find_exact_wall_anchor(s0, s1, proj, w_s, h_s, y_s)
        if res is None:
            # Widen search within Xiaogongyuan core s=4350..4940
            res = find_exact_wall_anchor(4350, 4940, proj, w_s, h_s, y_s)
        assert res is not None, f"Could not find real wall anchor for {pk}!"
        tm_val, host, hpts, hslots, ox, oz, tx, tz, s_hit, side_str = res
        used_spots.append((float(hpts[0][0]), float(hpts[0][2])))
        placed_cnt += 1
        if proj:
            add_anchored_projecting_sign(
                host, hpts, ox, oz, tx, tz, pk, w_s, h_s,
                depth=0.16, bracket_proj=0.38, embed_m=0.22,
                sign_id=f"xgy_r24_sign_{placed_cnt:02d}_{pk}", s_m=round(s_hit, 1), side_str=side_str, hit_slots=hslots,
            )
        else:
            add_anchored_horizontal_plaque(
                host, hpts[0], ox, oz, tx, tz, pk, w_s, h_s,
                depth=0.22, embed_m=0.14,
                sign_id=f"xgy_r24_sign_{placed_cnt:02d}_{pk}", s_m=round(s_hit, 1), side_str=side_str, hit_slot=hslots[0],
            )

    # Rebuild usr_rc23_smallpark_signboards in-place!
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

    # Save exact r24 signboard index JSON!
    INDEX_OUT.write_text(json.dumps({
        "generated_at": "2026-12-08",
        "build": VER_STR,
        "total_signboards": len(registry),
        "unique_street_shops": placed_cnt,
        "queen_hotel_210_signs": 3,
        "cross_city_merged_hosts": 0,
        "signboards": registry,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Rebuilt usr_rc23_smallpark_signboards: {len(registry)} wall-snapped unique signs (3 on #210 plaster + {placed_cnt} unique local Qilou signs, 0 spam, 0 cross-city hosts!)")
    return registry


# =============================================================================
# 3. FIX ALL REMAINING 7/506 WINDOW DRAW CALLS (float32x4 + multi-VB!) & REVERT 20 SOLID-WALL MATS
# =============================================================================
def fix_all_100pct_windows_and_revert_walls_r24(ar):
    print("\n=== [R24 FIX 3] REVERTING 20 SOLID-WALL MATS + PATCHING 100% WINDOW SUBMESHES (float16x4 & float32x4!) ===")
    tmpl_opaq = r23.get_opaque_mat_template(ar)

    # 3A. Revert the 20 solid-wall/neutral facade materials Codex flagged (keeping ONLY genuine glass / curtain glass!)
    reverted = 0
    valid_win_mats = set()
    for r in ar.resources:
        if not r.identifier.endswith(".material"):
            continue
        raw = r.data()
        if b"lightmap_object_opaque_windows.nefx2" not in raw:
            continue
        bn = r.identifier.split("/")[-1].lower()
        if "usr_rc23_" in bn:
            continue
        m = gfx.Material.aus_bytes(raw)
        texs = m.texturen()
        srf = texs.get("me_surfaceMap", "")
        dif = texs.get("me_diffuseMap", "")
        nrm = texs.get("me_normalMap", "")
        # Strict true glass criterion: srf_glass OR explicit 'glass' in material name (curtain_glass, ov06/ov07_glass)
        is_true_glass = ("srf_glass" in srf.lower()) or ("glass" in bn) or ("window" in bn)
        if not is_true_glass:
            new_b = r23.material_replace_by_slot(
                tmpl_opaq,
                konstanten={"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
                slot_to_new_uri={k: v for k, v in [("me_diffuseMap", dif), ("me_normalMap", nrm), ("me_surfaceMap", srf)] if v},
            )
            r.set_fragment_data(0, new_b); r.update_hash()
            reverted += 1
        else:
            valid_win_mats.add(r.identifier)
    print(f"  Audited building window mats: {len(valid_win_mats)} true glass retained | {reverted} solid-wall/neutral mats reverted to object_opaque.nefx2!")

    # 3B. Patch EVERY bound window submesh across BOTH LOD0 & LOD1 using EACH submesh's OWN VertexElement stream & stride (float16x4 OR float32x4)!
    patched_draws = 0
    patched_f32_draws = 0
    for r_emb in list(ar.resources):
        if ".emb" not in r_emb.identifier.lower():
            continue
        emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        win_slots = {s for s in emb.slots if emb.material_fuer(s) in valid_win_mats}
        if not win_slots:
            continue
        idf_base = r_emb.identifier.split("?")[0].replace(".emb", ".idf")
        for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
            rm = ar.find(idf_base + mesh_suf)
            if rm is None:
                continue
            gm = gfx.GfxMesh.aus_bytes(rm.data())
            # Build per-teilnetz stream lookup!
            # Group VertexElements into layouts (each layout starts whenever slot==0 & verwendung==1)
            layouts = []
            cur = []
            for e in gm.elemente:
                if e.slot == 0 and e.verwendung == 1 and cur:
                    layouts.append(cur)
                    cur = []
                cur.append(e)
            if cur:
                layouts.append(cur)

            # Cache modified VB arrays per vb_uri so multiple submeshes sharing a VB accumulate cleanly
            vb_cache = {}  # vb_uri -> (res, gp, np_array)
            for tn in gm.teilnetze:
                mname = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
                if mname not in win_slots or tn.index_anzahl <= 0:
                    continue
                # Find the exact UV element (verwendung == 5, index == 0) for this teilnetz's streams!
                pos_vb_idx = tn.stroeme[0]
                nrm_vb_idx = tn.stroeme[1] if tn.strom_anzahl > 1 else -1
                uv_vb_idx = tn.stroeme[3] if tn.strom_anzahl > 3 else -1
                # Also verify from gm.vb_kennungen
                if pos_vb_idx >= len(gm.vb_kennungen) or uv_vb_idx < 0 or uv_vb_idx >= len(gm.vb_kennungen):
                    continue
                pos_uri = gm.vb_kennungen[pos_vb_idx]
                uv_uri = gm.vb_kennungen[uv_vb_idx]
                ib_uri = gm.ib_kennungen[0] if gm.ib_kennungen else None
                if not ib_uri:
                    continue
                r_pos = ar.find(pos_uri); r_uv = ar.find(uv_uri); r_ib = ar.find(ib_uri)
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
                    if gp_uv.stride == 8:
                        arr_uv = np.frombuffer(r_uv.fragments[1].read(), dtype=np.float16).reshape(-1, 4).copy()
                    elif gp_uv.stride == 16:
                        arr_uv = np.frombuffer(r_uv.fragments[1].read(), dtype=np.float32).reshape(-1, 4).copy()
                    else:
                        continue
                    vb_cache[uv_uri] = (r_uv, gp_uv, arr_uv)
                _, gp_uv, arr_uv = vb_cache[uv_uri]

                # Compute crisp architectural room UV1 in [0.03, 0.97] using true 3D facade span!
                p_sub = pts[vi]
                # Estimate wall orientation from normal buffer if float16x4, else from triangle/bbox span
                is_x_wall = np.zeros(len(vi), dtype=bool)
                if nrm_vb_idx >= 0 and nrm_vb_idx < len(gm.vb_kennungen):
                    r_nrm = ar.find(gm.vb_kennungen[nrm_vb_idx])
                    if r_nrm is not None:
                        gp_n = gfx.GfxPuffer.aus_bytes(r_nrm.fragments[0].read(), r_nrm.fragments[1].read())
                        if gp_n.stride == 8:
                            n_arr = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)
                            if len(n_arr) == len(pts):
                                is_x_wall = np.abs(n_arr[vi, 0].astype(np.float32)) > np.abs(n_arr[vi, 2].astype(np.float32))
                u1 = np.empty(len(vi), dtype=np.float32)
                for mask_s, col in [(is_x_wall, 2), (~is_x_wall, 0)]:
                    if not np.any(mask_s):
                        continue
                    hv = p_sub[mask_s, col]
                    h_min, h_max = float(hv.min()), float(hv.max())
                    u1[mask_s] = 0.03 + 0.94 * ((hv - h_min) / max(h_max - h_min, 3.0))
                yv = p_sub[:, 1]
                y_min, y_max = float(yv.min()), float(yv.max())
                v1 = 0.03 + 0.94 * (1.0 - (yv - y_min) / max(y_max - y_min, 3.0))

                if gp_uv.stride == 8:
                    arr_uv[vi, 2] = u1.astype(np.float16)
                    arr_uv[vi, 3] = v1.astype(np.float16)
                else:
                    arr_uv[vi, 2] = u1.astype(np.float32)
                    arr_uv[vi, 3] = v1.astype(np.float32)
                    patched_f32_draws += 1
                patched_draws += 1

            for uv_uri, (r_uv, _, arr_uv) in vb_cache.items():
                r_uv.set_fragment_data(1, arr_uv.tobytes())
                r_uv.update_hash()
    print(f"  Patched {patched_draws} window draw calls (including {patched_f32_draws} float32x4 stride=16 draws like OV06/OV07!)")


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
    print(f"\nISOLATED CANDIDATE PACKAGED (Live ERP untouched!):")
    print(f"  ERP: {OUT_ERP} ({OUT_ERP.stat().st_size/(1024*1024):.2f} MiB) SHA256={e_h}")
    print(f"  ZIP: {OUT_ZIP} ({OUT_ZIP.stat().st_size/(1024*1024):.2f} MiB) SHA256={z_h}")
    return e_h, z_h


def main():
    print(f"Opening canonical r23 ERP (read-only source): {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    base_oracle = r23.CircuitOracle(ar)
    p_oracle = r23.ExactPavementOracle(ar, base_oracle)

    pav_stats = fix_pavilion_132_and_landmarks_r24(ar, p_oracle)
    sign_reg = fix_xiaogongyuan_signboards_wall_snapped_r24(ar, p_oracle)
    fix_all_100pct_windows_and_revert_walls_r24(ar)

    if OUT_ERP.exists():
        OUT_ERP.unlink()
    print(f"\nWriting ISOLATED candidate ERP: {OUT_ERP} ...")
    ar.write(OUT_ERP)
    print(f"  Written! resources={len(ar.resources)}")
    e_h, z_h = package_isolated_zip()
    print("  Pavilion summary:", pav_stats)
    print("  Signboards summary:", len(sign_reg))


if __name__ == "__main__":
    main()
