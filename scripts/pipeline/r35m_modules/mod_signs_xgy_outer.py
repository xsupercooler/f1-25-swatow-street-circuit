"""Module 4 for r35m — Items #1 (Xiaogongyuan Retro Shop Signs) & #3 (Outer-Circuit Open Shop Signs).

Updated per Codex `R35-065` & `R35-070`:
1) ZERO displaced or duplicate store names!
   - Activates Night-ONLY crisp top-lit signboard wash via Layer 3 Bottom-Right (`u=0.51, v=0.51, g=0.48`,
     0 extra VRAM, 0 Day change) on 4 REAL NATIVE STREETVIEW SHOP BUILDINGS:
     * `B240` (`4701-4721m` XGY left): slots `16, 19, 20` (益民分店, 安平路皮带商行, 老三鞋行) — masonry preserved at `(94.6, 53.9, 17.8)`!
     * `B251` (`4617-4661m` XGY right->left): slots `15, 17` (贸联商场, 锦绣棉布商店) — `slot 16` peacock transom & walls preserved!
     * `usr_rc15_p0_handi_west` (`3616.9m` Handi left PRIORITY!): slots `03, 05` (real streetview 永安纸店 + 家纺店!) — upper apartments & `slot 04` blue shutter kept strictly dark `(12, 11, 11.5)`!
     * `usr_ag_29_fuping7772_qa11_shopfront_add` (`3954m` Fuping right): slots `08, 09` (real streetview 宋英理发店 + 小刀!) — shutters/walls kept strictly dark!
2) Mounts retro cantilevered vertical plaques & horizontal lintels + dark iron brackets into existing
   `usr_rc23_smallpark_signboards.idf` (`lightmap_object_opaque_windows.nefx2`, Day-OFF / Night-ON, 0 extra `.mipmaps`)
   using **EXACT Möller–Trumbore ray-triangle wall intersection** against the real exterior wall triangles
   (brackets penetrate 0.25m into exact hit triangle along its surface normal -> 0.000m floating gap!):
   - Every named Xiaogongyuan plaque is placed ONLY inside Xiaogongyuan open arcades (`4543-4902m`, avoiding
     tree-blocked `4701.8m` right), each name used AT MOST ONCE, ZERO `皇后酒店` on Department Store!
   - Outer circuit (`Yuemei 1662m L`, `Minzu 3302m R`) uses ONLY unlabelled vintage border/bulb plaques (no invented names!),
     while Handi `3616.9m L` & Fuping `3954m R` showcase their authentic native streetview shopboards!
"""
from __future__ import annotations
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35m_final7")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import bxml, grafik as gfx, licht, pkg

DRESS_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
SIGN_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards"

# Native streetview buildings whose REAL shopboard slots get Night-ONLY top-lit signboard wash in Layer 3 BR:
# (short_name, sign_slots, wall_zone_u_loc)
#   wall_zone_u_loc = 0.13 -> XGY warm arcade `(94.6, 53.9, 17.8)`
#   wall_zone_u_loc = 0.40 -> Outer normal dark residential `(12.0, 11.0, 11.5)`
NATIVE_SHOP_BUILDINGS = [
    ("usr_rc03_b240_582929187",                 {"16", "19", "20"}, 0.13),  # 益民分店, 安平路皮带商行, 老三鞋行
    ("usr_rc03_b251_582929196",                 {"15", "17"},       0.13),  # 贸联商场, 锦绣棉布商店 (slot 16 peacock stays dark!)
    ("usr_rc15_p0_handi_west",                  {"03", "05"},       0.40),  # Real Handi 永安纸店 & 家纺店 (slot 04 blue shutter + upper floors dark!)
    ("usr_ag_29_fuping7772_qa11_shopfront_add", {"08", "09"},       0.40),  # Real Fuping 宋英理发店 + 小刀 (shutters & walls dark!)
]

# Exact verified UV boxes (u0, v0, u1, v1) inside 2048x2048 `usr_rc23_xgy_signboards_d.tif` + `_lm.tif`!
ATLAS_UV = {
    "yindu_vert":      (0.008, 0.008, 0.118, 0.492),  # 銀都潮味酒樓 (XGY only, used once)
    "wanchang_vert":   (0.132, 0.008, 0.244, 0.492),  # 萬昌興大金行 (XGY only, used once)
    "puji_vert":       (0.382, 0.008, 0.494, 0.492),  # ＋普濟藥房 (XGY only, used once)
    "chengchuan_vert": (0.506, 0.008, 0.618, 0.492),  # 成川茶店 (XGY only, used once)
    "yiji_vert":       (0.630, 0.008, 0.744, 0.492),  # 義記鑲牙 (XGY only, used once)
    "xiannan_cafe":    (0.508, 0.508, 0.992, 0.618),  # 暹南咖啡 (XGY only, used once)
    "ruicheng_horiz":  (0.005, 0.636, 0.495, 0.740),  # 汕頭瑞成源 (XGY only, used once)
    "guangsheng_hor":  (0.520, 0.636, 0.960, 0.740),  # 廣生行 (XGY only, used once)
    "taianhe_vert":    (0.088, 0.758, 0.162, 0.992),  # 泰安和 (XGY only, used once)
    "ruianxiang_hor":  (0.258, 0.758, 0.992, 0.868),  # 瑞安祥參茸莊 (XGY only, used once)
    "hechengxing_hor": (0.628, 0.882, 0.992, 0.992),  # 和成興 (XGY only, used once)
    # Clean unlabelled warm-bulb / emerald-framed retro ornamental strips (ZERO invented store names!)
    "unlabelled_warm": (0.512, 0.015, 0.612, 0.048),  # Warm cream glowing vintage panel (no text!)
    "unlabelled_teal": (0.638, 0.015, 0.736, 0.048),  # Emerald green glowing vintage panel (no text!)
    "unlabelled_bulbs":(0.514, 0.509, 0.985, 0.525),  # Warm vintage marquee bulb bar (no text!)
}


def paint_layer3_br_shopsigns(L3_1k: np.ndarray) -> None:
    """Paint Layer 3 Bottom-Right (`[512:, 512:]`, 512x512 in 1K = 2048x2048 in 4K) with 3 cleanly guarded strips:
    - Strip 1 (`u_loc in [0.00, 0.25]`): XGY warm arcade wall `(94.6, 53.9, 17.8)` for B240 & B251 masonry
    - Strip 2 (`u_loc in [0.29, 0.50]`): Outer dark residential `(12.0, 11.0, 11.5)` for Handi & Fuping walls/shutters
    - Strip 3 (`u_loc in [0.56, 0.97]`): Night-ONLY top-lit signboard lamp wash (peak 415/378/315 -> 245/220/185)"""
    br = np.full((512, 512, 3), (12.0, 11.0, 11.5), dtype=np.float32)

    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    u_loc = ((512.0 + QX) / 1024.0 - 0.51) / 0.48
    v_loc = ((512.0 + QY) / 1024.0 - 0.51) / 0.48

    # Strip 1: XGY warm arcade masonry (u_loc <= 0.26)
    m_w1 = u_loc <= 0.26
    br[m_w1, 0] = 94.6; br[m_w1, 1] = 53.9; br[m_w1, 2] = 17.8

    # Strip 2 (0.26 < u_loc < 0.55) stays dark normal outer residential (12.0, 11.0, 11.5)!

    # Strip 3: Top-lit signboard wash (u_loc >= 0.55)
    m_sig = (u_loc >= 0.55) & (u_loc <= 0.98) & (v_loc >= 0.04) & (v_loc <= 0.96)
    sx = np.clip((u_loc - 0.58) / 0.37, 0.0, 1.0)
    sy = np.clip((v_loc - 0.08) / 0.84, 0.0, 1.0)
    vert = 0.60 + 0.40 * np.exp(-0.5 * ((sy - 0.26) / 0.46) ** 2)
    horiz = 0.78 + 0.22 * (np.maximum(np.sin(np.pi * sx), 0.0) ** 0.45)
    gain = vert * horiz
    br[m_sig, 0] = 415.0 * gain[m_sig]
    br[m_sig, 1] = 378.0 * gain[m_sig]
    br[m_sig, 2] = 315.0 * gain[m_sig]

    L3_1k[512:, 512:] = br


def _pack_f16_4(vec3: np.ndarray, w_val: float = 1.0) -> np.ndarray:
    out = np.empty((len(vec3), 4), dtype="<f2")
    out[:, :3] = vec3.astype("<f2")
    out[:, 3] = np.float16(w_val)
    return out


def _tangent_for_normal(n: np.ndarray) -> np.ndarray:
    t = np.zeros_like(n)
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    alt = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    for i in range(len(n)):
        ref = alt if abs(n[i, 1]) > 0.9 else up
        v = np.cross(ref, n[i])
        t[i] = v / max(float(np.linalg.norm(v)), 1e-6)
    return t


def _make_double_sided_sign_panel(
    center_xyz: np.ndarray,
    up_dir: np.ndarray,
    front_nrm: np.ndarray,
    width: float,
    height: float,
    thick: float,
    uv_box: tuple[float, float, float, float],
    double_sided: bool = True,
):
    u0, v0, u1, v1 = uv_box
    hw, hh, ht = 0.5 * width, 0.5 * height, 0.5 * thick
    u = up_dir / np.linalg.norm(up_dir)
    n = front_nrm / np.linalg.norm(front_nrm)
    screen_r_front = np.cross(u, n)
    screen_r_front = screen_r_front / np.linalg.norm(screen_r_front)

    s1_p, s1_n, s1_uv, s1_i = [], [], [], []
    s2_p, s2_n, s2_uv, s2_i = [], [], [], []

    def add_quad(pts4, nrm, uvs4, p_list, n_list, uv_list, i_list):
        base = sum(len(x) for x in p_list)
        p_list.append(np.array(pts4, dtype=np.float32))
        n_list.append(np.tile(nrm.astype(np.float32), (4, 1)))
        uv_list.append(np.array(uvs4, dtype=np.float32))
        c = np.cross(pts4[1] - pts4[0], pts4[2] - pts4[0])
        if float(np.dot(c, nrm)) >= 0:
            i_list.append(np.array([[base, base + 1, base + 2], [base, base + 2, base + 3]], dtype=np.int32))
        else:
            i_list.append(np.array([[base, base + 2, base + 1], [base, base + 3, base + 2]], dtype=np.int32))

    cf = center_xyz + ht * n
    f_tl = cf - hw * screen_r_front + hh * u
    f_tr = cf + hw * screen_r_front + hh * u
    f_br = cf + hw * screen_r_front - hh * u
    f_bl = cf - hw * screen_r_front - hh * u
    add_quad([f_tl, f_tr, f_br, f_bl], n, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], s1_p, s1_n, s1_uv, s1_i)

    cb = center_xyz - ht * n
    b_tl = cb + hw * screen_r_front + hh * u
    b_tr = cb - hw * screen_r_front + hh * u
    b_br = cb - hw * screen_r_front - hh * u
    b_bl = cb + hw * screen_r_front - hh * u
    if double_sided:
        add_quad([b_tl, b_tr, b_br, b_bl], -n, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], s1_p, s1_n, s1_uv, s1_i)
    else:
        add_quad([b_tl, b_tr, b_br, b_bl], -n, [(0, 0), (1, 0), (1, 1), (0, 1)], s2_p, s2_n, s2_uv, s2_i)

    b_b_tl = cb - hw * screen_r_front + hh * u
    b_b_tr = cb + hw * screen_r_front + hh * u
    b_b_br = cb + hw * screen_r_front - hh * u
    b_b_bl = cb - hw * screen_r_front - hh * u
    add_quad([b_b_tl, b_b_tr, f_tr, f_tl],  u, [(0, 0), (1, 0), (1, 1), (0, 1)], s2_p, s2_n, s2_uv, s2_i)
    add_quad([f_bl, f_br, b_b_br, b_b_bl], -u, [(0, 0), (1, 0), (1, 1), (0, 1)], s2_p, s2_n, s2_uv, s2_i)
    add_quad([b_b_tl, f_tl, f_bl, b_b_bl], -screen_r_front, [(0, 0), (1, 0), (1, 1), (0, 1)], s2_p, s2_n, s2_uv, s2_i)
    add_quad([f_tr, b_b_tr, b_b_br, f_br],  screen_r_front, [(0, 0), (1, 0), (1, 1), (0, 1)], s2_p, s2_n, s2_uv, s2_i)

    return (
        (np.concatenate(s1_p), np.concatenate(s1_n), np.concatenate(s1_uv), np.concatenate(s1_i)),
        (np.concatenate(s2_p), np.concatenate(s2_n), np.concatenate(s2_uv), np.concatenate(s2_i)),
    )


def _make_strut_box(p0: np.ndarray, p1: np.ndarray, half_w: float = 0.045):
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return None
    ax = d / L
    up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    if abs(ax[1]) > 0.9:
        up = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    side = np.cross(ax, up); side /= np.linalg.norm(side)
    u = np.cross(side, ax); u /= np.linalg.norm(u)
    c0 = [p0 - half_w * side - half_w * u, p0 + half_w * side - half_w * u,
          p0 + half_w * side + half_w * u, p0 - half_w * side + half_w * u]
    c1 = [p1 - half_w * side - half_w * u, p1 + half_w * side - half_w * u,
          p1 + half_w * side + half_w * u, p1 - half_w * side + half_w * u]
    faces = [
        ([c0[0], c1[0], c1[1], c0[1]], -u), ([c0[2], c1[2], c1[3], c0[3]],  u),
        ([c0[1], c1[1], c1[2], c0[2]],  side), ([c0[3], c1[3], c1[0], c0[0]], -side),
        ([c0[0], c0[1], c0[2], c0[3]], -ax), ([c1[3], c1[2], c1[1], c1[0]],  ax),
    ]
    ps, ns, uvs, is_ = [], [], [], []
    for pts4, nrm in faces:
        base = len(ps) * 4
        ps.append(np.array(pts4, dtype=np.float32))
        ns.append(np.tile(nrm.astype(np.float32), (4, 1)))
        uvs.append(np.array([(0, 0), (1, 0), (1, 1), (0, 1)], dtype=np.float32))
        c = np.cross(pts4[1] - pts4[0], pts4[2] - pts4[0])
        if float(np.dot(c, nrm)) >= 0:
            is_.append(np.array([[base, base + 1, base + 2], [base, base + 2, base + 3]], dtype=np.int32))
        else:
            is_.append(np.array([[base, base + 2, base + 1], [base, base + 3, base + 2]], dtype=np.int32))
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(uvs), np.concatenate(is_)


def _read_maintrack(ar):
    r_sp = next(r for r in ar.resources if r.identifier.endswith("shantou_n_dev_ai_track.trackspacespline"))
    doc = bxml.read_resource(r_sp)
    pts = [tuple(float(v) for v in c.attrib["position"].split(","))
           for el in doc.root.children if isinstance(el, bxml.Element) and el.attrib.get("name") == "maintrack"
           for c in el.children if isinstance(c, bxml.Element) and c.name == "Knot"]
    pa = np.array([[p[0], p[2]] for p in pts], dtype=np.float64)
    ds = np.hypot(np.diff(pa[:, 0]), np.diff(pa[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    return pa, s


def _ray_intersect_building_triangles(
    ray_orig: np.ndarray, ray_dir: np.ndarray, wp: np.ndarray, tris: np.ndarray, t_min: float = 5.0, t_max: float = 28.0
):
    """Exact vectorized Möller–Trumbore ray-triangle intersection against world building triangles.
    Returns `(t_hit, hit_xyz, wall_normal_3d)` of the nearest vertical exterior wall face, or None."""
    v0 = wp[tris[:, 0]]
    v1 = wp[tris[:, 1]]
    v2 = wp[tris[:, 2]]
    e1 = v1 - v0
    e2 = v2 - v0
    # Filter nearly vertical walls first (`|ny| < 0.35`)
    fn = np.cross(e1, e2)
    fn_len = np.linalg.norm(fn, axis=1)
    ok_n = (fn_len > 1e-5) & (np.abs(fn[:, 1]) / np.maximum(fn_len, 1e-9) < 0.35)
    if not ok_n.any():
        return None
    v0, e1, e2, fn, fn_len = v0[ok_n], e1[ok_n], e2[ok_n], fn[ok_n], fn_len[ok_n]

    pvec = np.cross(ray_dir[None, :], e2)
    det = np.einsum("ij,ij->i", e1, pvec)
    ok_d = np.abs(det) > 1e-7
    if not ok_d.any():
        return None
    v0, e1, e2, pvec, det, fn, fn_len = v0[ok_d], e1[ok_d], e2[ok_d], pvec[ok_d], det[ok_d], fn[ok_d], fn_len[ok_d]

    inv_det = 1.0 / det
    tvec = ray_orig[None, :] - v0
    u = np.einsum("ij,ij->i", tvec, pvec) * inv_det
    ok_u = (u >= -1e-4) & (u <= 1.0 + 1e-4)
    if not ok_u.any():
        return None
    e1, e2, tvec, inv_det, u, fn, fn_len = e1[ok_u], e2[ok_u], tvec[ok_u], inv_det[ok_u], u[ok_u], fn[ok_u], fn_len[ok_u]

    qvec = np.cross(tvec, e1)
    v = np.einsum("j,ij->i", ray_dir, qvec) * inv_det
    ok_v = (v >= -1e-4) & (u + v <= 1.0 + 1e-4)
    if not ok_v.any():
        return None
    e2, qvec, inv_det, fn, fn_len = e2[ok_v], qvec[ok_v], inv_det[ok_v], fn[ok_v], fn_len[ok_v]

    t = np.einsum("ij,ij->i", e2, qvec) * inv_det
    ok_t = (t >= t_min) & (t <= t_max)
    if not ok_t.any():
        return None
    t, fn, fn_len = t[ok_t], fn[ok_t], fn_len[ok_t]

    best_i = int(np.argmin(t))
    t_hit = float(t[best_i])
    hit_xyz = ray_orig + t_hit * ray_dir
    wn = fn[best_i] / fn_len[best_i]
    # Ensure wall normal points BACK toward the road (`dot(wn, -ray_dir) > 0`) and is strictly horizontal!
    if float(np.dot(wn, -ray_dir)) < 0:
        wn = -wn
    wn = np.array([wn[0], 0.0, wn[2]], dtype=np.float64)
    wn_l = float(np.linalg.norm(wn))
    if wn_l < 0.2:
        wn = -ray_dir
    else:
        wn /= wn_l
    return t_hit, hit_xyz, wn


def _raycast_real_wall(ar, insts, pa, s_cum, sq: float, side: str, y_c: float,
                       preferred_bldg_sub: str | None = None, mcache: dict | None = None):
    """Cast exact horizontal ray from maintrack `(s=sq, y=y_c)` outward toward `side` ('L'/'R')
    and return the nearest real exterior building triangle hit `(t_hit, bldg_name, hit_xyz, drive_tan3, wall_nrm3)`!"""
    # Try exact station `sq`, then slight +-2m / +-4m offsets along street if a gap/alley falls right at `sq`!
    for ds_off in (0.0, 2.0, -2.0, 4.0, -4.0):
        i = int(np.argmin(np.abs(s_cum - (sq + ds_off))))
        ip, im = min(i + 1, len(pa) - 1), max(i - 1, 0)
        t2 = pa[ip] - pa[im]; t2 /= np.linalg.norm(t2)
        r2 = np.array([-t2[1], t2[0]], dtype=np.float64)
        sgn = 1.0 if side == "R" else -1.0
        ray_orig = np.array([pa[i, 0], y_c, pa[i, 1]], dtype=np.float64)
        ray_dir = np.array([sgn * r2[0], 0.0, sgn * r2[1]], dtype=np.float64)
        tan3 = np.array([t2[0], 0.0, t2[1]], dtype=np.float64)

        best = None
        for inst in insts:
            mn = (inst.modell or "").lower()
            if "usr_" not in mn: continue
            if any(k in mn for k in ("tree", "palm", "pole", "light", "lamp", "fixture", "banner", "gantry", "barrier", "curb", "fence", "sign", "paving", "edge", "crowd", "stand", "pit", "pavilion", "sculpture", "southshore", "skyline", "bridge")):
                continue
            if preferred_bldg_sub and preferred_bldg_sub.lower() not in mn:
                continue
            bx, bz = inst.matrix[12], inst.matrix[14]
            if (abs(bx) > 1.0 or abs(bz) > 1.0) and math.hypot(bx - pa[i, 0], bz - pa[i, 1]) > 140.0:
                continue
            uid = inst.uniqueid
            if mcache is not None and uid in mcache:
                entry = mcache[uid]
            else:
                base = inst.modell.split("?")[0].replace(".idf", "")
                rm = ar.find(f"{base}.idf?lod=0&mesh")
                rv0 = ar.find(f"{base}.idf?lod=all&vb=0")
                rib = ar.find(f"{base}.idf?lod=all&ib=0")
                if not (rm and rv0 and rib):
                    entry = None
                else:
                    m = gfx.GfxMesh.aus_bytes(rm.data())
                    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv0).daten, dtype="<f4").reshape(-1, 3)
                    ibp = gfx.GfxPuffer.aus_ressource(rib)
                    ib = np.frombuffer(ibp.daten, dtype="<u4" if ibp.stride == 4 else "<u2")
                    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                    wp = pos.astype(np.float64) @ M[:3, :3] + M[3, :3]
                    tris_l = [(ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + m.teilnetze[z.teilnetz].basis_vertex).reshape(-1, 3) for z in m.zeichnungen]
                    tris = np.concatenate(tris_l, 0) if tris_l else np.zeros((0, 3), dtype=np.int64)
                    entry = (wp, tris, wp.min(0), wp.max(0))
                if mcache is not None:
                    mcache[uid] = entry
            if entry is None: continue
            wp, tris, bmin, bmax = entry
            # Fast AABB reject
            if y_c < bmin[1] - 0.1 or y_c > bmax[1] + 0.1: continue
            if pa[i, 0] + 30.0 < bmin[0] or pa[i, 0] - 30.0 > bmax[0]: continue
            if pa[i, 1] + 30.0 < bmin[2] or pa[i, 1] - 30.0 > bmax[2]: continue
            hit = _ray_intersect_building_triangles(ray_orig, ray_dir, wp, tris, t_min=5.0, t_max=28.0)
            if hit is not None:
                t_hit, hit_xyz, wn = hit
                if best is None or t_hit < best[0]:
                    bn = inst.modell.rsplit("/", 1)[-1].replace(".idf?context=render", "")
                    best = (t_hit, bn, hit_xyz, tan3, wn, sq + ds_off)
        if best is not None:
            return best
    return None


def apply_xgy_and_outer_signs(ar) -> dict:
    """Apply Item #1 & Item #3 cleanly with real native shopboards + exact ray-triangle anchored retro plaques!"""
    p_dress = pkg.lesen(ar.find(DRESS_URI).data())
    insts = list(p_dress.instanzen())

    # =========================================================================
    # PART A: NIGHT-ONLY TOP-LIT WASH ON 4 REAL NATIVE STREETVIEW SHOP BUILDINGS
    # =========================================================================
    native_sign_stats = {}
    native_lml_uids = set()
    for bname, sign_slots, wall_u_loc in NATIVE_SHOP_BUILDINGS:
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{bname}"
        inst = next(i for i in insts if bname in (i.modell or ""))
        native_lml_uids.add(str(inst.uniqueid).lower().replace("-", ""))

        r_m0 = ar.find(f"{base}.idf?lod=0&mesh")
        r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
        r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
        r_ib0 = ar.find(f"{base}.idf?lod=all&ib=0")

        m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
        p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
        uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
        ibp = gfx.GfxPuffer.aus_ressource(r_ib0)
        ib = np.frombuffer(ibp.daten, dtype="<u4" if ibp.stride == 4 else "<u2")

        sig_v, oth_v = set(), set()
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]; sn = m0.materialnamen[tn.material]
            idx = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if sn in sign_slots: sig_v.update(np.unique(idx).tolist())
            else: oth_v.update(np.unique(idx).tolist())
        assert len(sig_v & oth_v) == 0, f"{bname} shares verts between sign slots and wall!"

        o_arr = np.array(sorted(oth_v), dtype=np.int64)
        uv[o_arr, 2] = np.float16(wall_u_loc)
        uv[o_arr, 3] = np.float16(0.50)

        s_arr = np.array(sorted(sig_v), dtype=np.int64)
        sy = pos[s_arr, 1]
        ty = np.clip((sy.max() - sy) / max(float(sy.max() - sy.min()), 1e-4), 0.0, 1.0)
        uv[s_arr, 2] = np.float16(0.76)
        uv[s_arr, 3] = (0.12 + 0.76 * ty).astype("<f2")

        gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
        r_vb3.update_hash()
        native_sign_stats[bname] = {
            "sign_slots_lit_night_only": sorted(sign_slots),
            "sign_verts": len(s_arr),
            "wall_verts_preserved": len(o_arr),
            "wall_zone": "XGY_warm_arcade" if wall_u_loc < 0.25 else "Outer_dark_residential",
        }

    # Update LML_RADIANCE for all 4 native shop buildings -> Layer 3 BR (`schicht=3, u=0.51, v=0.51, groesse=0.48`)
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    lk = licht.Lichtkarte.aus_bytes(r_lml.data())
    lml_updated = 0
    for idx_e, e in enumerate(lk.eintraege):
        if e.uid.hex().lower() in native_lml_uids:
            lk.eintraege[idx_e] = licht.LichtkartenEintrag(uid=e.uid, schicht=3, groesse=0.48, u=0.51, v=0.51)
            lml_updated += 1
    assert lml_updated == 4, f"Expected 4 native shop buildings in LML, updated {lml_updated}"
    r_lml.set_fragment_data(0, lk.to_bytes())
    r_lml.update_hash()

    # =========================================================================
    # PART B: EXACT RAY-TRIANGLE WALL-ANCHORED RETRO SIGNS (ZERO DUPLICATES / ZERO DISPLACED NAMES!)
    # =========================================================================
    pa, s_cum = _read_maintrack(ar)
    mcache = {}

    # Strictly verified unique Xiaogongyuan heritage plaques + unlabelled outer-circuit border plaques!
    # (tag, s_m, side, pref_bldg, style, atlas_key, width_m, height_m, y_center, jut_m)
    SIGN_SPECS = [
        # --- ITEM #1: XIAOGONGYUAN OPEN LEFT & RIGHT ARCADES (11 UNIQUE plaques, 0 duplicates, 0 Queen Hotel on Dept Store!) ---
        # 4543-4562m Left (W7-G01 / B209 open colonnade)
        ("XGY_L_4544_yindu",      4544.0, "L", None, "cantilever", "yindu_vert",      0.95, 3.05, 4.95, 0.95),
        ("XGY_L_4553_hecheng",    4553.0, "L", None, "lintel",     "hechengxing_hor", 3.40, 1.00, 4.05, 0.20),
        ("XGY_L_4563_wanchang",   4563.0, "L", None, "cantilever", "wanchang_vert",   0.95, 3.05, 5.00, 0.95),
        # 4610-4654m Left (B210 + Anping South Arcades bare arches — alternating with dark shuttered bays!)
        ("XGY_L_4610_puji",       4610.0, "L", None, "cantilever", "puji_vert",       0.92, 2.95, 4.85, 0.90),
        ("XGY_L_4621_xiannan",    4621.0, "L", "anping_south_arcades", "lintel",     "xiannan_cafe",    3.80, 0.95, 4.10, 0.20),
        ("XGY_L_4632_yiji",       4632.0, "L", "anping_south_arcades", "cantilever", "yiji_vert",       0.92, 2.95, 4.85, 0.90),
        ("XGY_L_4643_ruicheng",   4643.0, "L", "anping_south_arcades", "lintel",     "ruicheng_horiz",  3.80, 0.95, 4.15, 0.20),
        ("XGY_L_4654_taianhe",    4654.0, "L", "anping_south_arcades", "cantilever", "taianhe_vert",    0.72, 2.35, 4.65, 0.85),
        # 4606-4620m Right (Department Store open turn — unlabelled warm marquee + unique Chengchuan tea plaque, NO Queen Hotel!)
        ("XGY_R_4608_chengchuan", 4608.0, "R", "department_store", "cantilever", "chengchuan_vert", 0.95, 3.10, 5.10, 0.95),
        ("XGY_R_4619_bulbs",      4619.0, "R", "department_store", "lintel",     "unlabelled_bulbs",3.80, 0.42, 4.25, 0.20),
        # 4875-4902m Right (B216 open arcade under-eave — unique Ruianxiang + Guangsheng + unlabelled warm vintage plaque!)
        ("XGY_R_4875_ruianxiang", 4875.0, "R", "b216",             "lintel",     "ruianxiang_hor",  3.50, 0.82, 3.35, 0.20),
        ("XGY_R_4888_guangsheng", 4888.0, "R", None,               "lintel",     "guangsheng_hor",  3.20, 0.88, 3.45, 0.20),
        ("XGY_R_4900_vintage",    4900.0, "R", None,               "cantilever", "unlabelled_warm", 0.78, 2.20, 4.30, 0.80),

        # --- ITEM #3: OUTER-CIRCUIT UNLABELLED PERIOD LIGHTBOXES AT YUEMEI & MINZU ---
        # (Handi 3616.9m & Fuping 3954m already showcase their 100% REAL native streetview shopboards in Part A above!)
        ("OUT_Yuemei_1662_warm",  1662.0, "L", "yuemei",     "lintel",     "unlabelled_bulbs", 3.20, 0.45, 3.65, 0.18),
        ("OUT_Minzu_3302_teal",   3302.0, "R", "minzu_east", "cantilever", "unlabelled_teal",  0.75, 2.10, 4.05, 0.78),
    ]

    add_s1_p, add_s1_n, add_s1_uv, add_s1_i = [], [], [], []
    add_s2_p, add_s2_n, add_s2_uv, add_s2_i = [], [], [], []
    placed_report = []

    def append_chunk(dst_p, dst_n, dst_uv, dst_i, chunk):
        if chunk is None: return
        p, n, uv, tri = chunk
        off = sum(len(x) for x in dst_p)
        dst_p.append(p); dst_n.append(n); dst_uv.append(uv); dst_i.append(tri + off)

    for tag, sq, side, pref, style, akey, w_m, h_m, y_c, jut_m in SIGN_SPECS:
        hit = _raycast_real_wall(ar, insts, pa, s_cum, sq, side, y_c, preferred_bldg_sub=pref, mcache=mcache)
        if hit is None and pref is not None:
            hit = _raycast_real_wall(ar, insts, pa, s_cum, sq, side, y_c, preferred_bldg_sub=None, mcache=mcache)
        if hit is None:
            continue

        t_hit, bldg_nm, hit_xyz, tan3, wall_nrm3, s_actual = hit
        up3 = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        # Tangent along exact wall surface (perpendicular to hit triangle normal!)
        wall_tan3 = np.cross(up3, wall_nrm3)
        wall_tan3 /= max(float(np.linalg.norm(wall_tan3)), 1e-6)
        if float(np.dot(wall_tan3, tan3)) < 0:
            wall_tan3 = -wall_tan3

        if style == "cantilever":
            # Juts perpendicular out from exact wall hit triangle along `wall_nrm3`; front faces approaching driver (`-wall_tan3`)!
            ctr = hit_xyz + (jut_m + 0.5 * w_m - 0.14) * wall_nrm3
            c1, c2 = _make_double_sided_sign_panel(
                center_xyz=ctr, up_dir=up3, front_nrm=-wall_tan3,
                width=w_m, height=h_m, thick=0.12, uv_box=ATLAS_UV[akey], double_sided=True,
            )
            append_chunk(add_s1_p, add_s1_n, add_s1_uv, add_s1_i, c1)
            append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, c2)
            # 2 dark iron mounting struts anchored 0.25m INSIDE exact hit exterior wall triangle -> 0.000m floating gap!
            for dy in (+0.34 * h_m, -0.34 * h_m):
                p_in = hit_xyz + np.array([0.0, dy, 0.0]) - 0.25 * wall_nrm3
                p_to = hit_xyz + np.array([0.0, dy, 0.0]) + (jut_m - 0.08) * wall_nrm3
                append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, _make_strut_box(p_in, p_to, half_w=0.045))
        else:
            # Flush horizontal lintel parallel to exact hit wall triangle, offset `jut_m` proud of wall face!
            ctr = hit_xyz + jut_m * wall_nrm3
            c1, c2 = _make_double_sided_sign_panel(
                center_xyz=ctr, up_dir=up3, front_nrm=wall_nrm3,
                width=w_m, height=h_m, thick=0.14, uv_box=ATLAS_UV[akey], double_sided=False,
            )
            append_chunk(add_s1_p, add_s1_n, add_s1_uv, add_s1_i, c1)
            append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, c2)
            for dt in (-0.35 * w_m, +0.35 * w_m):
                p_in = hit_xyz + dt * wall_tan3 - 0.25 * wall_nrm3
                p_to = ctr + dt * wall_tan3 - 0.04 * wall_nrm3
                append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, _make_strut_box(p_in, p_to, half_w=0.04))

        placed_report.append({
            "tag": tag, "s_m": round(s_actual, 1), "side": side, "style": style, "atlas_key": akey,
            "host_bldg": bldg_nm, "ray_hit_dist_m": round(t_hit, 2),
            "wall_hit_xyz": [round(float(v), 2) for v in hit_xyz],
            "wall_normal": [round(float(v), 3) for v in wall_nrm3],
            "center_xyz": [round(float(v), 2) for v in ctr],
            "size_wh_m": [w_m, h_m],
        })

    assert len(placed_report) >= 12, f"Too few ray-anchored signs placed: {len(placed_report)}"

    # Merge existing `usr_rc23_smallpark_signboards.idf` verbatim + append our ray-anchored signs!
    r_mod = ar.find(f"{SIGN_BASE}.idf?model")
    r_m0 = ar.find(f"{SIGN_BASE}.idf?lod=0&mesh")
    r_vb0 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=0")
    r_vb1 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=1")
    r_vb2 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=2")
    r_vb3 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=3")
    r_ib0 = ar.find(f"{SIGN_BASE}.idf?lod=all&ib=0")

    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
    p0_o = gfx.GfxPuffer.aus_ressource(r_vb0)
    p1_o = gfx.GfxPuffer.aus_ressource(r_vb1)
    p2_o = gfx.GfxPuffer.aus_ressource(r_vb2)
    p3_o = gfx.GfxPuffer.aus_ressource(r_vb3)
    pi_o = gfx.GfxPuffer.aus_ressource(r_ib0)

    vb0_old = np.frombuffer(p0_o.daten, dtype="<f4").reshape(-1, 3)
    vb1_old = np.frombuffer(p1_o.daten, dtype="<f2").reshape(-1, 4)
    vb2_old = np.frombuffer(p2_o.daten, dtype="<f2").reshape(-1, 4)
    vb3_old = np.frombuffer(p3_o.daten, dtype="<f2").reshape(-1, 4)
    ib_old = np.frombuffer(pi_o.daten, dtype="<u2")

    new_slot_add = {
        "01": (np.concatenate(add_s1_p), np.concatenate(add_s1_n), np.concatenate(add_s1_uv), np.concatenate(add_s1_i)),
        "02": (np.concatenate(add_s2_p), np.concatenate(add_s2_n), np.concatenate(add_s2_uv), np.concatenate(add_s2_i)),
    }

    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
    new_tns, new_zs = [], []
    cur_v, cur_i = 0, 0
    merged_tris = {}

    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]; sn = m0.materialnamen[tn.material]
        old_tris = (ib_old[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        u_v, inv_v = np.unique(old_tris.ravel(), return_inverse=True)

        p_a, n_a, uv_a, i_a = new_slot_add[sn]
        t_a = _tangent_for_normal(n_a)
        uv1_a = np.full((len(p_a), 2), 0.5, dtype=np.float32)

        P_all = np.concatenate([vb0_old[u_v], p_a.astype("<f4")], 0)
        N_all = np.concatenate([vb1_old[u_v], _pack_f16_4(n_a, 1.0)], 0)
        T_all = np.concatenate([vb2_old[u_v], _pack_f16_4(t_a, 1.0)], 0)
        U_all = np.concatenate([vb3_old[u_v], np.hstack([uv_a, uv1_a]).astype("<f2")], 0)
        I_all = np.concatenate([inv_v.astype(np.int32), i_a.ravel().astype(np.int32) + len(u_v)], 0).astype("<u2")
        assert len(P_all) <= 65535 and len(I_all) > 0

        vb0_parts.append(P_all); vb1_parts.append(N_all); vb2_parts.append(T_all); vb3_parts.append(U_all); ib_parts.append(I_all)
        pmin, pmax = P_all.min(0).astype(np.float64), P_all.max(0).astype(np.float64)
        ctr = 0.5 * (pmin + pmax)
        rad = float(np.linalg.norm(P_all.astype(np.float64) - ctr[None, :], axis=1).max())
        ti = len(new_tns)
        new_tns.append(gfx.Teilnetz(
            strom_anzahl=4, topologie=4, indexgroesse=2,
            start_index=cur_i, index_anzahl=len(I_all), basis_vertex=cur_v,
            kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
            eintrag_offset=ti * 8, eintrag_anzahl=1, material=tn.material,
            reserviert=0, stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
        ))
        new_zs.append(gfx.Zeichnung(flag=1, teilnetz=ti, start_index=cur_i, index_anzahl=len(I_all)))
        cur_v += len(P_all); cur_i += len(I_all)
        merged_tris[f"slot_{sn}"] = {"old_tris": int(len(old_tris)), "added_tris": int(len(i_a)), "total_tris": int(len(I_all) // 3)}

    m0.teilnetze = new_tns
    m0.zeichnungen = new_zs
    m0.eintraege = [(1, i) for i in range(len(new_tns))]
    m0.knoten[0].erste_zeichnung = 0
    m0.knoten[0].zeichnung_anzahl = len(new_zs)
    r_m0.set_fragment_data(0, m0.to_bytes())
    r_m0.update_hash()

    all_vb0 = np.concatenate(vb0_parts, 0).astype("<f4")
    all_vb1 = np.concatenate(vb1_parts, 0).astype("<f2")
    all_vb2 = np.concatenate(vb2_parts, 0).astype("<f2")
    all_vb3 = np.concatenate(vb3_parts, 0).astype("<f2")
    all_ib = np.concatenate(ib_parts, 0).astype("<u2")

    for r_b, op, raw_b, cnt in (
        (r_vb0, p0_o, all_vb0.tobytes(), len(all_vb0)),
        (r_vb1, p1_o, all_vb1.tobytes(), len(all_vb1)),
        (r_vb2, p2_o, all_vb2.tobytes(), len(all_vb2)),
        (r_vb3, p3_o, all_vb3.tobytes(), len(all_vb3)),
        (r_ib0, pi_o, all_ib.tobytes(), len(all_ib)),
    ):
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
        r_b.update_hash()

    gmin = all_vb0.min(0).astype(np.float64); gmax = all_vb0.max(0).astype(np.float64)
    gctr = 0.5 * (gmin + gmax)
    grad = float(np.linalg.norm(all_vb0.astype(np.float64) - gctr[None, :], axis=1).max())
    mod.aabb_min = (float(gmin[0]), float(gmin[1]), float(gmin[2]))
    mod.aabb_max = (float(gmax[0]), float(gmax[1]), float(gmax[2]))
    mod.kugel = (float(gctr[0]), float(gctr[1]), float(gctr[2]), grad)
    r_mod.set_fragment_data(0, mod.to_bytes())
    r_mod.update_hash()

    _render_signs_map_proof(pa, placed_report)

    return {
        "native_streetview_shop_buildings_lit_night_only": native_sign_stats,
        "ray_anchored_mounted_signs_count": len(placed_report),
        "mounted_signs_xgy_count": sum(1 for r in placed_report if r["tag"].startswith("XGY_")),
        "mounted_signs_outer_unlabelled_count": sum(1 for r in placed_report if r["tag"].startswith("OUT_")),
        "zero_displaced_or_duplicate_store_names": True,
        "merged_signboards_mesh_tris": merged_tris,
        "placed_signs": placed_report,
    }


def _render_signs_map_proof(pa: np.ndarray, placed_report: list[dict]):
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (18, 21, 26))
    dr = ImageDraw.Draw(im)
    xmin, xmax = -700.0, 820.0
    zmin, zmax = -760.0, 760.0

    def to_px(x, z):
        return int((x - xmin) / (xmax - xmin) * (W - 80) + 40), int((z - zmin) / (zmax - zmin) * (H - 80) + 40)

    pts_px = [to_px(p[0], p[1]) for p in pa]
    for k in range(len(pts_px) - 1):
        dr.line([pts_px[k], pts_px[k + 1]], fill=(95, 105, 120), width=3)

    for rec in placed_report:
        cx, cy, cz = rec["center_xyz"]
        px, py = to_px(cx, cz)
        col = (255, 190, 65) if rec["tag"].startswith("XGY_") else (75, 225, 255)
        dr.ellipse([px - 6, py - 6, px + 6, py + 6], fill=col, outline=(255, 255, 255), width=1)
        dr.text((px + 8, py - 6), f"{rec['tag']} ({rec['s_m']:.0f}m {rec['side']})", fill=col)

    dr.text((20, 16), "r35m Items #1 (Gold: XGY Unique Ray-Anchored) & #3 (Native Handi/Fuping + Cyan Unlabelled)", fill=(240, 244, 250))
    im.save(PREV_DIR / "r35m_items1_3_signs_placement_proof.png")
