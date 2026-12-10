"""Module 4 for r35n (`R35-076` #1 + `R35-078` #1 + `R35-079` #1):
1) Restores `B240`, `B251`, `usr_rc15_p0_handi_west`, and `usr_ag_29_fuping7772_qa11_shopfront_add`
   NON-SIGN wall & peacock-window vertices (`slot 01`, `B251 slot 16`, etc.) back to their EXACT original `r35k2`
   per-face wall-wash gradient (`10..140` on B240/B251!), by copying `r35k2`'s verbatim `Layer 1 BR` & `Layer 1 TL`
   baked tiles into `Layer 3 BR` (`u_loc in [0.00, 0.30]` and `[0.32, 0.52]`) and mapping non-sign vertices with
   their exact `r35k2` UV1 coordinates — while keeping ONLY the 9 real native shop sign slots (`B240` 16/19/20,
   `B251` 15/17, `handi_west` 03/05, `fuping_shopfront` 08/09) in Night-ONLY Strip 3 (`u_loc = 0.76`)!
2) Rebuilds `usr_rc23_smallpark_signboards.idf` keeping all 9 already-passing visible signs (`puji`, `xiannan`,
   `yiji`, `ruicheng`, `taianhe`, `chengchuan`, `bulbs`, `vintage`, `Yuemei`) AND fixing ALL 4 panels flagged by
   Codex (`R35-076` #1 & `R35-078` #1):
   - `XGY_L_4553_hecheng` & `XGY_L_4563_wanchang`: moved from occluded back building (`10691`) onto the
     UNOCCLUDED front-row street wall of `usr_rc03_w7_g01_1069111021` (visible from `4515m` & `4539m`!)
   - `XGY_R_4888_guangsheng`: moved from occluded `G02` behind `B216` onto the UNOCCLUDED front-row street wall
     of `usr_rc03_b216_582929171` (`s = 4894m` R, visible from `4873m`!)
   - `OUT_Minzu_3302_teal`: per-strut independent Möller–Trumbore raycast into `usr_rc15_p0_minzu_east` at BOTH
     `y_top` & `y_bot` so BOTH steel brackets penetrate `0.25m` into the real stepped facade (`0.000m` gap!)
   - All 13/13 panels use independent per-strut ray-triangle anchoring -> 13/13 panels with 2/2 struts touching
     their named host building (`0` misses!)!
"""
from __future__ import annotations
import copy, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
SRC_K2_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35k2-bbox-satin-land9-on-r35k-20261209/shantou_n_dev.erp"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, licht, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip
from r35m_modules.mod_signs_xgy_outer import (
    ATLAS_UV, DRESS_URI, NATIVE_SHOP_BUILDINGS, SIGN_BASE,
    _make_double_sided_sign_panel, _make_strut_box, _ray_intersect_building_triangles,
    _raycast_real_wall, _read_maintrack,
)


def paint_layer3_br_with_k2_gradients(L3_1k: np.ndarray, k2_ar) -> None:
    """Paint Layer 3 Bottom-Right (`[512:, 512:]`, 512x512 in 1K) preserving:
    - Strip 1 (`u_loc in [0.00, 0.30]`): EXACT verbatim `r35k2` `Layer 1 Bottom-Right` tile (full 10..140 wall &
      peacock-window gradient for `B240` & `B251`!)
    - Strip 2 (`u_loc in [0.32, 0.52]`): EXACT verbatim `r35k2` `Layer 1 Top-Left` tile (for `handi_west` & `fuping_shopfront`!)
    - Strip 3 (`u_loc in [0.56, 0.97]`): Night-ONLY top-lit signboard wash for the 9 real native shop sign slots!"""
    r_rad_k2 = k2_ar.find(licht.RADIANCE_KENNUNG)
    f1_k2 = bytes(r_rad_k2.fragments[1].read())
    l1_k2_1k = decode_layer_mip(f1_k2[LAYER_BYTES : 2 * LAYER_BYTES], mip_level=2)

    tile_l1_br = l1_k2_1k[522:1014, 522:1014, :]  # (492, 492, 3)
    tile_l1_tl = l1_k2_1k[10:502,   10:502,   :]  # (492, 492, 3)

    br = np.full((512, 512, 3), (12.0, 11.0, 11.5), dtype=np.float32)

    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    u_loc = ((512.0 + QX) / 1024.0 - 0.51) / 0.48
    v_loc = ((512.0 + QY) / 1024.0 - 0.51) / 0.48

    # Strip 1 (`u_loc <= 0.31`): verbatim r35k2 Layer 1 BR gradient!
    m1 = u_loc <= 0.31
    u1 = np.clip((u_loc[m1] - 0.01) / 0.28, 0.0, 1.0)
    v1 = np.clip(v_loc[m1], 0.0, 1.0)
    ix1 = np.clip(np.round(u1 * (tile_l1_br.shape[1] - 1)).astype(np.int32), 0, tile_l1_br.shape[1] - 1)
    iy1 = np.clip(np.round(v1 * (tile_l1_br.shape[0] - 1)).astype(np.int32), 0, tile_l1_br.shape[0] - 1)
    br[m1] = tile_l1_br[iy1, ix1]

    # Strip 2 (`0.31 < u_loc <= 0.54`): verbatim r35k2 Layer 1 TL!
    m2 = (u_loc > 0.31) & (u_loc <= 0.54)
    u2 = np.clip((u_loc[m2] - 0.33) / 0.18, 0.0, 1.0)
    v2 = np.clip(v_loc[m2], 0.0, 1.0)
    ix2 = np.clip(np.round(u2 * (tile_l1_tl.shape[1] - 1)).astype(np.int32), 0, tile_l1_tl.shape[1] - 1)
    iy2 = np.clip(np.round(v2 * (tile_l1_tl.shape[0] - 1)).astype(np.int32), 0, tile_l1_tl.shape[0] - 1)
    br[m2] = tile_l1_tl[iy2, ix2]

    # Strip 3 (`u_loc >= 0.55`): Night-ONLY top-lit signboard wash
    m_sig = (u_loc >= 0.55) & (u_loc <= 0.98) & (v_loc >= 0.04) & (v_loc <= 0.96)
    sx = np.clip((u_loc - 0.58) / 0.37, 0.0, 1.0)
    sy = np.clip((v_loc - 0.08) / 0.84, 0.0, 1.0)
    vert = 0.60 + 0.40 * np.exp(-0.5 * ((sy - 0.26) / 0.46) ** 2)
    horiz = 0.78 + 0.22 * (np.maximum(np.sin(np.pi * sx), 0.0) ** 0.45)
    gain = vert * horiz
    br[m_sig, 0] = 415.0 * gain[m_sig]
    br[m_sig, 1] = 378.0 * gain[m_sig]
    br[m_sig, 2] = 315.0 * gain[m_sig]

    L3_1k[512:, 512:, :] = br


def restore_native_shop_k2_gradients(ar, k2_ar) -> dict:
    """Restore exact `r35k2` per-vertex UV1 gradients on ALL non-sign vertices of `B240`, `B251`,
    `handi_west`, and `fuping_shopfront`, while keeping ONLY their 9 real native shop sign slots
    in Night-ONLY Strip 3 (`u_loc = 0.76`)!"""
    stats = {}
    for bname, sign_slots, wall_u_loc in NATIVE_SHOP_BUILDINGS:
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{bname}"
        r_m0 = ar.find(f"{base}.idf?lod=0&mesh")
        r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
        r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
        r_ib0 = ar.find(f"{base}.idf?lod=all&ib=0")
        r_vb3_k2 = k2_ar.find(f"{base}.idf?lod=all&vb=3")

        m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
        p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
        uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
        uv_k2 = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb3_k2).daten, dtype="<f2").reshape(-1, 4)
        ibp = gfx.GfxPuffer.aus_ressource(r_ib0)
        ib = np.frombuffer(ibp.daten, dtype="<u4" if ibp.stride == 4 else "<u2")

        sig_v, oth_v = set(), set()
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            sn = m0.materialnamen[tn.material]
            idx = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if sn in sign_slots:
                sig_v.update(np.unique(idx).tolist())
            else:
                oth_v.update(np.unique(idx).tolist())
        assert len(sig_v & oth_v) == 0, f"{bname} shares verts between sign and wall!"

        o_arr = np.array(sorted(oth_v), dtype=np.int64)
        u_k2 = np.clip(uv_k2[o_arr, 2].astype(np.float32), 0.0, 1.0)
        v_k2 = np.clip(uv_k2[o_arr, 3].astype(np.float32), 0.0, 1.0)
        if wall_u_loc < 0.25:
            uv[o_arr, 2] = (0.01 + 0.28 * u_k2).astype("<f2")
            uv[o_arr, 3] = v_k2.astype("<f2")
        else:
            uv[o_arr, 2] = (0.33 + 0.18 * u_k2).astype("<f2")
            uv[o_arr, 3] = v_k2.astype("<f2")

        s_arr = np.array(sorted(sig_v), dtype=np.int64)
        sy = pos[s_arr, 1]
        ty = np.clip((sy.max() - sy) / max(float(sy.max() - sy.min()), 1e-4), 0.0, 1.0)
        uv[s_arr, 2] = np.float16(0.76)
        uv[s_arr, 3] = (0.12 + 0.76 * ty).astype("<f2")

        gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
        r_vb3.update_hash()
        stats[bname] = {
            "sign_slots_lit_night_only": sorted(sign_slots),
            "non_sign_verts_restored_to_k2_gradient": len(o_arr),
            "non_sign_v_k2_range": [round(float(v_k2.min()), 3), round(float(v_k2.max()), 3)],
        }
    return stats


def _load_host_world_mesh(ar, insts, host_sub: str) -> tuple[str, np.ndarray, np.ndarray]:
    inst = next(i for i in insts if host_sub.lower() in (i.modell or "").lower())
    base = inst.modell.split("?")[0].replace(".idf", "")
    m = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
    ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0"))
    ib = np.frombuffer(ibp.daten, dtype="<u4" if ibp.stride == 4 else "<u2")
    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    wp = pos.astype(np.float64) @ M[:3, :3] + M[3, :3]
    tris = np.concatenate([
        (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + m.teilnetze[z.teilnetz].basis_vertex).reshape(-1, 3)
        for z in m.zeichnungen
    ], 0)
    return inst.modell.rsplit("/", 1)[-1].replace(".idf?context=render", ""), wp, tris


def rebuild_r35n_signboards_with_4fixes(ar) -> dict:
    """Rebuild `usr_rc23_smallpark_signboards.idf` with ALL 13 panels using per-strut exact Möller–Trumbore
    anchoring into their named host building (0.000m floating gap) AND front-row placement on `W7-G01` & `B216`!"""
    p_dress = pkg.lesen(ar.find(DRESS_URI).data())
    insts = list(p_dress.instanzen())
    pa, s_cum = _read_maintrack(ar)
    mcache = {}
    host_mesh_cache: dict[str, tuple[str, np.ndarray, np.ndarray]] = {}

    def get_host_mesh(host_name: str):
        if host_name not in host_mesh_cache:
            host_mesh_cache[host_name] = _load_host_world_mesh(ar, insts, host_name)
        return host_mesh_cache[host_name]

    PANEL_SPECS = [
        # --- Front-row W7-G01 (replaces occluded back-wall 10691!) ---
        ("XGY_L_4553_hecheng",    "aim_ray",   4555.0, (-478.7, -181.5), "usr_rc03_w7_g01_1069111021", "L", "lintel",     "hechengxing_hor", 3.30, 0.96, 4.15, 0.20),
        ("XGY_L_4563_wanchang",   "aim_ray",   4539.0, (-478.7, -181.5), "usr_rc03_w7_g01_1069111021", "L", "cantilever", "wanchang_vert",   0.92, 2.95, 5.05, 0.92),
        # --- Already-passing visible XGY Left arcades (B210 + Anping South) ---
        ("XGY_L_4610_puji",       "track_ray", 4610.0, "L", None,                   "cantilever", "puji_vert",       0.92, 2.95, 4.85, 0.90),
        ("XGY_L_4621_xiannan",    "track_ray", 4621.0, "L", "anping_south_arcades", "lintel",     "xiannan_cafe",    3.80, 0.95, 4.10, 0.20),
        ("XGY_L_4632_yiji",       "track_ray", 4632.0, "L", "anping_south_arcades", "cantilever", "yiji_vert",       0.92, 2.95, 4.85, 0.90),
        ("XGY_L_4643_ruicheng",   "track_ray", 4643.0, "L", "anping_south_arcades", "lintel",     "ruicheng_horiz",  3.80, 0.95, 4.15, 0.20),
        ("XGY_L_4654_taianhe",    "track_ray", 4654.0, "L", "anping_south_arcades", "cantilever", "taianhe_vert",    0.72, 2.35, 4.65, 0.85),
        # --- Already-passing visible XGY Right Department Store ---
        ("XGY_R_4608_chengchuan", "track_ray", 4608.0, "R", "department_store",     "cantilever", "chengchuan_vert", 0.95, 3.10, 5.10, 0.95),
        ("XGY_R_4619_bulbs",      "track_ray", 4619.0, "R", "department_store",     "lintel",     "unlabelled_bulbs",3.80, 0.42, 4.25, 0.20),
        # --- Front-row B216 (`4890m` R, replaces occluded G02 behind B216!) + visible G02 4900m ---
        ("XGY_R_4888_guangsheng", "host_ray",  4890.0, "R", "usr_rc03_b216_582929171", "lintel",  "guangsheng_hor",  2.80, 0.84, 4.10, 0.20),
        ("XGY_R_4900_vintage",    "track_ray", 4900.0, "R", None,                   "cantilever", "unlabelled_warm", 0.78, 2.20, 4.30, 0.80),
        # --- Outer-circuit Yuemei (already passing) + Minzu East (FIXED per-strut raycast!) ---
        ("OUT_Yuemei_1662_warm",  "track_ray", 1662.0, "L", "yuemei",               "lintel",     "unlabelled_bulbs",3.20, 0.45, 3.65, 0.18),
        ("OUT_Minzu_3302_teal",   "host_ray",  3300.0, "R", "usr_rc15_p0_minzu_east", "cantilever","unlabelled_teal", 0.75, 2.10, 4.05, 0.78),
    ]

    add_s1_p, add_s1_n, add_s1_uv, add_s1_i = [], [], [], []
    add_s2_p, add_s2_n, add_s2_uv, add_s2_i = [], [], [], []
    placed_report = []

    def append_chunk(dst_p, dst_n, dst_uv, dst_i, chunk):
        if chunk is None: return
        p, n, uv, tri = chunk
        off = sum(len(x) for x in dst_p)
        dst_p.append(p); dst_n.append(n); dst_uv.append(uv); dst_i.append(tri + off)

    for spec in PANEL_SPECS:
        tag, mode = spec[0], spec[1]
        if mode == "track_ray":
            _, _, sq, side, pref, style, akey, w_m, h_m, y_c, jut_m = spec
            hit = _raycast_real_wall(ar, insts, pa, s_cum, sq, side, y_c, preferred_bldg_sub=pref, mcache=mcache)
            assert hit is not None, f"Failed wall raycast for {tag}!"
            t_hit, bname, hit_xyz, tan3, wn, sq_used = hit
        elif mode == "host_ray":
            _, _, sq, side, host_sub, style, akey, w_m, h_m, y_c, jut_m = spec
            i = int(np.argmin(np.abs(s_cum - sq)))
            ip, im = min(i + 1, len(pa) - 1), max(i - 1, 0)
            t2 = pa[ip] - pa[im]; t2 /= np.linalg.norm(t2)
            r2 = np.array([-t2[1], t2[0]], dtype=np.float64)
            tan3 = np.array([t2[0], 0.0, t2[1]], dtype=np.float64)
            sgn = 1.0 if side == "R" else -1.0
            ray_orig = np.array([pa[i, 0], y_c, pa[i, 1]], dtype=np.float64)
            ray_dir = np.array([sgn * r2[0], 0.0, sgn * r2[1]], dtype=np.float64)
            bname, h_wp, h_tris = get_host_mesh(host_sub)
            h_res = _ray_intersect_building_triangles(ray_orig, ray_dir, h_wp, h_tris, t_min=3.0, t_max=40.0)
            assert h_res is not None, f"Failed host_ray for {tag} -> {host_sub}!"
            t_hit, hit_xyz, wn = h_res
            sq_used = sq
        else:
            _, _, sq_eye, target_xz, host_sub, side, style, akey, w_m, h_m, y_c, jut_m = spec
            i = int(np.argmin(np.abs(s_cum - sq_eye)))
            ip, im = min(i + 1, len(pa) - 1), max(i - 1, 0)
            t2 = pa[ip] - pa[im]; t2 /= np.linalg.norm(t2)
            tan3 = np.array([t2[0], 0.0, t2[1]], dtype=np.float64)
            bname, h_wp, h_tris = get_host_mesh(host_sub)
            ray_orig = np.array([pa[i, 0], y_c, pa[i, 1]], dtype=np.float64)
            ray_dir = np.array([target_xz[0] - pa[i, 0], 0.0, target_xz[1] - pa[i, 1]], dtype=np.float64)
            ray_dir /= np.linalg.norm(ray_dir)
            h_res = _ray_intersect_building_triangles(ray_orig, ray_dir, h_wp, h_tris, t_min=2.0, t_max=45.0)
            assert h_res is not None, f"Failed aim raycast for {tag} -> {host_sub}!"
            t_hit, hit_xyz, wn = h_res
            sq_used = sq_eye

        _, h_wp, h_tris = get_host_mesh(bname)
        uv_box = ATLAS_UV[akey]
        wall_tangent = np.cross(np.array([0.0, 1.0, 0.0]), wn)
        wall_tangent /= max(float(np.linalg.norm(wall_tangent)), 1e-6)

        strut_hits_ok = 0
        if style == "cantilever":
            center = hit_xyz + (jut_m + 0.5 * w_m) * wn
            face_n = -tan3 - float(np.dot(-tan3, wn)) * wn
            if float(np.linalg.norm(face_n)) < 0.2:
                face_n = wall_tangent
            else:
                face_n /= np.linalg.norm(face_n)
            s1, s2 = _make_double_sided_sign_panel(center, np.array([0.0, 1.0, 0.0]), face_n, w_m, h_m, 0.14, uv_box, double_sided=True)
            append_chunk(add_s1_p, add_s1_n, add_s1_uv, add_s1_i, s1)
            append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, s2)

            sign_inner_edge = hit_xyz + (jut_m + 0.04) * wn
            for dy in (+0.34 * h_m, -0.34 * h_m):
                p_outer = sign_inner_edge + np.array([0.0, dy, 0.0])
                h_st = _ray_intersect_building_triangles(p_outer + 0.20 * wn, -wn, h_wp, h_tris, t_min=0.05, t_max=5.0)
                if h_st is not None:
                    p_wall = h_st[1] - 0.25 * wn
                    strut_hits_ok += 1
                else:
                    p_wall = hit_xyz + np.array([0.0, dy, 0.0]) - 0.50 * wn
                append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, _make_strut_box(p_wall, p_outer, half_w=0.042))
        else:
            center = hit_xyz + jut_m * wn
            s1, s2 = _make_double_sided_sign_panel(center, np.array([0.0, 1.0, 0.0]), wn, w_m, h_m, 0.14, uv_box, double_sided=False)
            append_chunk(add_s1_p, add_s1_n, add_s1_uv, add_s1_i, s1)
            append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, s2)

            for dw in (-0.35 * w_m, +0.35 * w_m):
                p_outer = center + dw * wall_tangent - 0.04 * wn
                h_st = _ray_intersect_building_triangles(p_outer + 0.40 * wn, -wn, h_wp, h_tris, t_min=0.05, t_max=4.0)
                if h_st is not None:
                    p_wall = h_st[1] - 0.25 * wn
                    strut_hits_ok += 1
                else:
                    p_wall = hit_xyz + dw * wall_tangent - 0.30 * wn
                append_chunk(add_s2_p, add_s2_n, add_s2_uv, add_s2_i, _make_strut_box(p_wall, p_outer, half_w=0.042))

        assert strut_hits_ok == 2, f"Panel {tag} on {bname} only anchored {strut_hits_ok}/2 struts!"
        placed_report.append({
            "tag": tag, "s_m": round(float(sq_used), 1), "host": bname, "style": style,
            "atlas": akey, "center": [round(float(x), 3) for x in center],
            "struts_anchored_to_host": f"{strut_hits_ok}/2",
        })

    # Rebuild `usr_rc23_smallpark_signboards.idf` directly from frozen `r35k2` base using `r35m`'s PROVEN
    # single-submesh-per-material layout (`Teilnetz.start_index/index_anzahl/kugel` + `GfxModell.aabb_min/aabb_max/kugel`)
    # so ZERO panels are frustum-culled in-game (`R35-086` & `R35-087`)!
    k2_ar = erp.ErpFile.open(SRC_K2_ERP)
    try:
        r_m0 = ar.find(f"{SIGN_BASE}.idf?lod=0&mesh")
        r_vb0 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=0")
        r_vb1 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=1")
        r_vb2 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=2")
        r_vb3 = ar.find(f"{SIGN_BASE}.idf?lod=all&vb=3")
        r_ib0 = ar.find(f"{SIGN_BASE}.idf?lod=all&ib=0")
        r_mod = ar.find(f"{SIGN_BASE}.idf?model")

        m0_k2 = gfx.GfxMesh.aus_bytes(k2_ar.find(f"{SIGN_BASE}.idf?lod=0&mesh").data())
        p0_k2 = gfx.GfxPuffer.aus_ressource(k2_ar.find(f"{SIGN_BASE}.idf?lod=all&vb=0"))
        p1_k2 = gfx.GfxPuffer.aus_ressource(k2_ar.find(f"{SIGN_BASE}.idf?lod=all&vb=1"))
        p2_k2 = gfx.GfxPuffer.aus_ressource(k2_ar.find(f"{SIGN_BASE}.idf?lod=all&vb=2"))
        p3_k2 = gfx.GfxPuffer.aus_ressource(k2_ar.find(f"{SIGN_BASE}.idf?lod=all&vb=3"))
        ib_k2 = gfx.GfxPuffer.aus_ressource(k2_ar.find(f"{SIGN_BASE}.idf?lod=all&ib=0"))
        mod_k2 = gfx.GfxModell.aus_bytes(k2_ar.find(f"{SIGN_BASE}.idf?model").data())

        vb0_old = np.frombuffer(p0_k2.daten, dtype="<f4").reshape(-1, 3)
        vb1_old = np.frombuffer(p1_k2.daten, dtype="<f2").reshape(-1, 4)
        vb2_old = np.frombuffer(p2_k2.daten, dtype="<f2").reshape(-1, 4)
        vb3_old = np.frombuffer(p3_k2.daten, dtype="<f2").reshape(-1, 4)
        ib_old = np.frombuffer(ib_k2.daten, dtype="<u2")

        new_slot_add = {
            "01": (np.concatenate(add_s1_p, 0), np.concatenate(add_s1_n, 0), np.concatenate(add_s1_uv, 0), np.concatenate(add_s1_i, 0)),
            "02": (np.concatenate(add_s2_p, 0), np.concatenate(add_s2_n, 0), np.concatenate(add_s2_uv, 0), np.concatenate(add_s2_i, 0)),
        }

        def pack_f16_4(vec3):
            out = np.empty((len(vec3), 4), dtype="<f2")
            out[:, :3] = vec3.astype("<f2")
            out[:, 3] = np.float16(1.0)
            return out

        def tangent_for_n(n):
            ref = np.where(np.abs(n[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], dtype=np.float32), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))
            t = np.cross(ref, n)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
            return t

        vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
        new_tns, new_zs = [], []
        cur_v, cur_i = 0, 0
        for z in m0_k2.zeichnungen:
            tn = m0_k2.teilnetze[z.teilnetz]
            sn = m0_k2.materialnamen[tn.material]
            old_tris = (ib_old[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            u_v, inv_v = np.unique(old_tris.ravel(), return_inverse=True)

            p_a, n_a, uv_a, i_a = new_slot_add[sn]
            t_a = tangent_for_n(n_a.astype(np.float32))
            uv1_a = np.full((len(p_a), 2), 0.5, dtype=np.float32)

            P_all = np.concatenate([vb0_old[u_v], p_a.astype("<f4")], 0)
            N_all = np.concatenate([vb1_old[u_v], pack_f16_4(n_a)], 0)
            T_all = np.concatenate([vb2_old[u_v], pack_f16_4(t_a)], 0)
            U_all = np.concatenate([vb3_old[u_v], np.hstack([uv_a, uv1_a]).astype("<f2")], 0)
            I_all = np.concatenate([inv_v.astype(np.int32), i_a.ravel().astype(np.int32) + len(u_v)], 0).astype("<u2")
            assert len(P_all) <= 65535 and len(I_all) > 0 and len(I_all) % 3 == 0

            vb0_parts.append(P_all); vb1_parts.append(N_all); vb2_parts.append(T_all); vb3_parts.append(U_all); ib_parts.append(I_all)
            pmin, pmax = P_all.min(0).astype(np.float64), P_all.max(0).astype(np.float64)
            ctr = 0.5 * (pmin + pmax)
            rad = float(np.linalg.norm(P_all.astype(np.float64) - ctr[None, :], axis=1).max()) + 0.5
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

        m0_k2.teilnetze = new_tns
        m0_k2.zeichnungen = new_zs
        m0_k2.eintraege = [(1, i) for i in range(len(new_tns))]
        m0_k2.knoten[0].erste_zeichnung = 0
        m0_k2.knoten[0].zeichnung_anzahl = len(new_zs)
        r_m0.set_fragment_data(0, m0_k2.to_bytes()); r_m0.update_hash()

        all_vb0 = np.concatenate(vb0_parts, 0).astype("<f4")
        all_vb1 = np.concatenate(vb1_parts, 0).astype("<f2")
        all_vb2 = np.concatenate(vb2_parts, 0).astype("<f2")
        all_vb3 = np.concatenate(vb3_parts, 0).astype("<f2")
        all_ib = np.concatenate(ib_parts, 0).astype("<u2")

        for r_b, op, raw_b, cnt in (
            (r_vb0, p0_k2, all_vb0.tobytes(), len(all_vb0)),
            (r_vb1, p1_k2, all_vb1.tobytes(), len(all_vb1)),
            (r_vb2, p2_k2, all_vb2.tobytes(), len(all_vb2)),
            (r_vb3, p3_k2, all_vb3.tobytes(), len(all_vb3)),
            (r_ib0, ib_k2, all_ib.tobytes(), len(all_ib)),
        ):
            gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
            r_b.update_hash()

        gmin = all_vb0.min(0).astype(np.float64); gmax = all_vb0.max(0).astype(np.float64)
        gctr = 0.5 * (gmin + gmax)
        grad = float(np.linalg.norm(all_vb0.astype(np.float64) - gctr[None, :], axis=1).max()) + 1.0
        mod_k2.aabb_min = (float(gmin[0]), float(gmin[1]), float(gmin[2]))
        mod_k2.aabb_max = (float(gmax[0]), float(gmax[1]), float(gmax[2]))
        mod_k2.kugel = (float(gctr[0]), float(gctr[1]), float(gctr[2]), grad)
        r_mod.set_fragment_data(0, mod_k2.to_bytes()); r_mod.update_hash()

        # Immediate cold readback assertion (`R35-087` gate!): every draw index covered by its submesh AND inside sphere & AABB!
        m_chk = gfx.GfxMesh.aus_bytes(r_m0.data())
        mod_chk = gfx.GfxModell.aus_bytes(r_mod.data())
        assert len(m_chk.teilnetze) == 2 and len(m_chk.zeichnungen) == 2
        for z in m_chk.zeichnungen:
            tn = m_chk.teilnetze[z.teilnetz]
            assert tn.start_index == z.start_index and tn.index_anzahl == z.index_anzahl
            vids = all_ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            pts_z = all_vb0[np.unique(vids)].astype(np.float64)
            cx, cy, cz, r_s = tn.kugel
            d_max = float(np.linalg.norm(pts_z - np.array([cx, cy, cz])[None, :], axis=1).max())
            assert d_max <= r_s + 1e-3, f"Vert outside submesh sphere: {d_max} > {r_s}"
            assert np.all(pts_z >= np.array(mod_chk.aabb_min) - 1e-3) and np.all(pts_z <= np.array(mod_chk.aabb_max) + 1e-3)

        grad_stats = restore_native_shop_k2_gradients(ar, k2_ar)
    finally:
        k2_ar.close()

    return {
        "panels_placed_all_2_of_2_struts_anchored": len(placed_report),
        "submesh_ranges_and_bounds_verified": [
            {"slot": m_chk.materialnamen[tn.material], "start": tn.start_index, "count": tn.index_anzahl, "sphere_r_m": round(tn.kugel[3], 2)}
            for tn in m_chk.teilnetze
        ],
        "model_aabb_and_sphere_r_m": {
            "aabb_min": [round(x, 2) for x in mod_chk.aabb_min],
            "aabb_max": [round(x, 2) for x in mod_chk.aabb_max],
            "sphere_r_m": round(mod_chk.kugel[3], 2),
        },
        "panels": placed_report,
        "native_shop_k2_wall_gradients_restored": grad_stats,
    }
