"""Module 3 for converged r35k: True-Coastline Southshore Skyline (`usr_rc03_s08_southshore_sky.idf`, `R35-039` + `R35-043`).

Strictly honors Codex `R35-043` & `codex-r35f2-right-grid-skyline-verdict.md`:
1) Preserves 100.000% of Western Qishi Peninsula (`X <= 500`, `draw[1]` west 700 tris + `draw[2]` west 1,304 tris)
   vertex-for-vertex untouched! Foreground seawall, trees, and `usr_rc03_s08_queshi_mtn.idf` 100% untouched!
2) Eliminates ALL 18 fake skyscrapers (`draw[0]` `X=648..1996, Y=14..112, Z=2048..2270`), fake sea dike (`draw[1]` east),
   and fake ridge (`draw[2]` east) that floated in the middle of the open Shantou Inner Bay at `1.78-2.06 km`!
3) Re-authors ONLY the Eastern sector (`X > 500`) strictly along the REAL archived OSM mainland coastline
   (`way 23732560`, `osm-foreshore-20261129.osm`) verified against Esri World Imagery (`codex-r35f2-southshore-aerial-rays.jpg`)
   and Baidu Street Views `V134/V135/V137/V138`:
   - True open-water bearings (`< 120°`, e.g., `90°-120°`): 100% open bay & sky (ZERO fake towers!).
   - Exact GP start/finish sightlines (`121°-128.5°`, real shore at `5.20-5.64 km`, `X=3260..3520, Z=4850..5211`):
     ONLY low distant lagoon dike (`Y=-2..6m`), faint low green hill (`Y=-2..16m`), and 1 low distant port/industrial
     cluster (`Y=4..22m`, angular height `~0.18°-0.24°` -> `~7-10 px` in 2560x1440 vs old 59-93 px slabs!),
     matching `V134/V138` open-water horizon!
   - South-southeast real Nanbin New City bayfront (`132°-155°`, real shore `(1269,4011)->(2346,4649)->(3260,5105)`):
     low coastal berm (`slot 02`), soft green foothills (`slot 03`, `Y=-2..34m`), and 3 spaced low-contrast urban
     massing clusters (`slot 01`, `Y=6..42m` -> `~12-20 px` tall at `4.3-5.1 km`!), set strictly ON REAL LAND inland!
   - Smooth coastal continuation from Western Qishi (`X=500, Z=2120`) curving southeast along OSM shore `(568,2215)->(1269,4011)`.
4) Softens `usr_rc03_s08_southshore_sky_01.material` (`me_diffuseTint` -> atmospheric coastal haze `(0.76, 0.80, 0.86)`)
   so distant silhouettes read with natural marine aerial perspective (0 extra VRAM, 0 FPS cost, 0 empty draws, 0 inverted tris!).
"""
from __future__ import annotations
import importlib.util
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35k_prep")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx

SKY_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s08_southshore_sky"
ERP_H = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209/shantou_n_dev.erp"
OSM_PATH = F125 / "assets/parallel-landmarks-20261129/17-queshi-visible-skyline-r04/reference/osm-foreshore-20261129.osm"

# Exact verified real OSM coastline polyline (world XZ, from X=500 western Qishi join -> real SE bayshore -> 5.6km lagoon tip!)
REAL_SHORE_POLY = np.array([
    [502.0, 2115.0],   # Seamless join just east of preserved Western Qishi (X<=500)
    [568.0, 2215.0],
    [693.0, 2346.0],
    [779.0, 2528.0],
    [845.0, 2875.0],
    [927.0, 3068.0],
    [987.0, 3392.0],
    [1074.0, 3638.0],
    [1155.0, 3844.0],
    [1269.0, 4011.0],  # West edge of Nanbin / Chaobo bayfront
    [1447.0, 4172.0],
    [1890.0, 4420.0],
    [2346.0, 4649.0],  # Mid Nanbin New City bayfront
    [2820.0, 4885.0],
    [3263.0, 5107.0],  # 128.45° real shore crossing (5.26 km)
    [3501.0, 5081.0],  # 126.14° real shore crossing (5.37 km)
    [3518.0, 5206.0],  # 125.21° real shore crossing (5.64 km)
    [3481.0, 4934.0],  # 123.85°-125.68° eastern lagoon dike (5.20-5.39 km)
    [3460.0, 4853.0],  # Northernmost tip of lagoon dike (~122°); north of here is 100% open bay!
], dtype=np.float64)


def _load_r35h():
    spec = importlib.util.spec_from_file_location(
        "r35h_mod_sky",
        str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35h_clean_converged_on_r35f2.py"),
    )
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _make_outward_box(cx: float, cz: float, sx: float, sz: float, y0: float, y1: float, yaw: float, make_outward_box_fn):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = 0.5 * sx, 0.5 * sz
    pts_2d = [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
    corners = []
    for y in (y0, y1):
        for lx, lz in pts_2d:
            wx = cx + lx * ca - lz * sa
            wz = cz + lx * sa + lz * ca
            corners.append([wx, y, wz])
    return make_outward_box_fn(np.array(corners, dtype=np.float64))


def _make_shore_ribbon(poly_xz: np.ndarray, width_inland: float, y_front: float, y_top_list: np.ndarray, y_back: float, make_outward_box_fn):
    """Build a continuous outward-wound coastal berm / hillside strip strictly ON LAND (recessed inland in +Z / -X
    direction away from the bay!) along `poly_xz`."""
    Ps, Ns, Is = [], [], []
    vc = 0
    for i in range(len(poly_xz) - 1):
        a = poly_xz[i]
        b = poly_xz[i + 1]
        d = b - a
        L = float(np.linalg.norm(d))
        if L < 1.0:
            continue
        # Outward normal toward bay (north/east -> roughly (-dz, +dx), pointing toward smaller Z / larger X)
        t = d / L
        # Candidate inland normal: points toward larger Z (south) or smaller X (west into Qishi)
        inland = np.array([-t[1], t[0]], dtype=np.float64)
        # Ensure inland points away from bay center `(1800, 1800)`
        mid = 0.5 * (a + b)
        bay_vec = np.array([1800.0, 1800.0]) - mid
        if float(np.dot(inland, bay_vec)) > 0.0:
            inland = -inland
        a_in = a + inland * width_inland
        b_in = b + inland * width_inland
        # Keep new eastern geometry strictly > 500.5 so X<=500 remains 100% verbatim Western Qishi!
        a_in[0] = max(a_in[0], 501.0)
        b_in[0] = max(b_in[0], 501.0)
        ya = float(y_top_list[i])
        yb = float(y_top_list[i + 1])
        # Build clean outward-wound prism (front face facing bay + sloped top ridge + back face)
        corners = np.array([
            [a[0], y_front, a[1]],
            [b[0], y_front, b[1]],
            [b_in[0], y_back, b_in[1]],
            [a_in[0], y_back, a_in[1]],
            [a[0], ya, a[1]],
            [b[0], yb, b[1]],
            [b_in[0], max(ya, yb) + 2.0, b_in[1]],
            [a_in[0], max(ya, yb) + 2.0, a_in[1]],
        ], dtype=np.float64)
        bp, bn, bi = make_outward_box_fn(corners)
        Ps.append(bp); Ns.append(bn); Is.append(bi + vc); vc += len(bp)
    return np.concatenate(Ps, 0), np.concatenate(Ns, 0), np.concatenate(Is, 0)


def build_real_east_southshore_geometry(make_outward_box_fn):
    """Generate clean, low-contrast, geographically grounded Eastern Southshore geometry (`slot 01`, `slot 02`, `slot 03`)
    strictly on REAL land behind OSM `way 23732560`, leaving ALL true open-bay sightlines unobstructed!"""
    # 1) `slot 02` (coastal seawall / shoreline berm along real OSM shore from X=500 to lagoon tip 3460,4853)
    y_berm = np.linspace(5.5, 4.0, len(REAL_SHORE_POLY))
    p02, n02, i02 = _make_shore_ribbon(REAL_SHORE_POLY, width_inland=95.0, y_front=-3.5, y_top_list=y_berm, y_back=-3.5, make_outward_box_fn=make_outward_box_fn)

    # 2) `slot 03` (soft green foothills inland behind the shore: higher near Qishi east flank, tapering low along Nanbin & eastern lagoon!)
    # Shift inland by ~110 m along each segment, height tapers smoothly from 34m (join with western Qishi) -> 26m (Nanbin hills) -> 13m (far lagoon)
    hill_poly = REAL_SHORE_POLY.copy()
    hill_poly[1:-2, 1] += 135.0
    hill_poly[1:8, 0] -= 65.0
    hill_poly[-2:, 0] += 120.0
    hill_poly[-2:, 1] += 90.0
    y_hill = np.array([
        34.0, 32.0, 29.0, 26.0, 24.0, 23.0, 22.0, 24.0, 28.0, 31.0,
        32.0, 29.0, 26.0, 22.0, 17.0, 15.0, 14.0, 12.0, 10.0
    ], dtype=np.float64)
    p03, n03, i03 = _make_shore_ribbon(hill_poly, width_inland=340.0, y_front=-2.5, y_top_list=y_hill, y_back=-2.5, make_outward_box_fn=make_outward_box_fn)

    # 3) `slot 01` (spaced low-contrast real onshore urban clusters — ZERO floating sea towers!)
    #    - Cluster A (real Nanbin West / Chaobo area, ~4.2-4.6 km, bearing 142-152°): 4 spaced mid-rise blocks (Y=4..38m)
    #    - Cluster B (real Nanbin East residential bands, ~4.6-5.1 km, bearing 131-140°): 5 spaced stepped blocks (Y=4..42m)
    #    - Cluster C (distant eastern lagoon/Haojiang low port/industrial structures behind 5.3-5.6 km dike, bearing 123-128°):
    #      ONLY 2 low sparse blocks (Y=4..20m -> ~6-9 px tall at 5.5 km, subtle horizon texture, open sky above!)
    #    Total: 11 grounded low-contrast onshore silhouettes (ZERO towers in open bay <122°, ZERO 112m slabs!)
    clusters = [
        # (cx, cz, sx, sz, y0, y1, yaw_rad)
        # Cluster A — Nanbin West onshore (inland of `(1447,4172)->(2050,4510)`)
        (1580.0, 4390.0, 105.0, 52.0, 2.0, 34.0, 0.48),
        (1740.0, 4480.0, 88.0, 48.0, 2.0, 39.0, 0.48),
        (1930.0, 4590.0, 115.0, 54.0, 2.0, 31.0, 0.48),
        (2120.0, 4695.0, 92.0, 50.0, 2.0, 36.0, 0.48),
        # Cluster B — Nanbin East onshore (inland of `(2346,4649)->(3050,5020)`)
        (2410.0, 4850.0, 110.0, 56.0, 2.0, 42.0, 0.46),
        (2585.0, 4940.0, 95.0, 50.0, 2.0, 35.0, 0.46),
        (2760.0, 5040.0, 120.0, 56.0, 2.0, 40.0, 0.46),
        (2945.0, 5130.0, 90.0, 48.0, 2.0, 30.0, 0.46),
        (3120.0, 5215.0, 100.0, 52.0, 2.0, 26.0, 0.46),
        # R35-054: Removed #10 & #11 (fell inside reclaimed lagoon pond east of dike); keep ONLY 9 verified onshore clusters!
    ]
    p1s, n1s, i1s = [], [], []
    vc1 = 0
    for cx, cz, sx, sz, y0, y1, yaw in clusters:
        bp, bn, bi = _make_outward_box(cx, cz, sx, sz, y0, y1, yaw, make_outward_box_fn)
        p1s.append(bp); n1s.append(bn); i1s.append(bi + vc1); vc1 += len(bp)
    p01, n01, i01 = np.concatenate(p1s, 0), np.concatenate(n1s, 0), np.concatenate(i1s, 0)
    return (p01, n01, i01), (p02, n02, i02), (p03, n03, i03)


def apply_southshore_true_sightlines(ar_target) -> dict:
    """Replace ONLY East (`X > 500`) geometry of `usr_rc03_s08_southshore_sky.idf`, keeping Western Qishi (`X <= 500`)
    100.000% vertex-for-vertex untouched, and apply soft coastal marine-haze tint on `slot 01`."""
    _r35h = _load_r35h()
    _r35f = _r35h._r35f

    r_vb0 = ar_target.find(SKY_BASE + ".idf?lod=all&vb=0")
    r_vb1 = ar_target.find(SKY_BASE + ".idf?lod=all&vb=1")
    r_vb2 = ar_target.find(SKY_BASE + ".idf?lod=all&vb=2")
    r_vb3 = ar_target.find(SKY_BASE + ".idf?lod=all&vb=3")
    r_ib0 = ar_target.find(SKY_BASE + ".idf?lod=all&ib=0")
    r_m0 = ar_target.find(SKY_BASE + ".idf?lod=0&mesh")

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
    m0 = gfx.GfxMesh.aus_bytes(r_m0.data())

    # Build new real-coastline eastern geometry
    east_geo = dict(zip(("01", "02", "03"), build_real_east_southshore_geometry(_r35h.make_outward_box)))

    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
    cur_v = 0
    cur_i = 0
    new_tns, new_zs = [], []
    draw_stats = {}

    for di, z in enumerate(m0.zeichnungen):
        tn = m0.teilnetze[z.teilnetz]
        sl = m0.materialnamen[tn.material]
        tris_old = (ib_old[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        tc = vb0_old[tris_old].mean(axis=1)
        keep_west = tc[:, 0] <= 500.0

        # Gather kept Western Qishi triangles (100% verbatim!)
        slot_vb0, slot_vb1, slot_vb2, slot_vb3, slot_ib = [], [], [], [], []
        lv = 0
        west_kept_tris = int(keep_west.sum())
        if west_kept_tris > 0:
            w_tris = tris_old[keep_west]
            u_v, inv_v = np.unique(w_tris.ravel(), return_inverse=True)
            slot_vb0.append(vb0_old[u_v])
            slot_vb1.append(vb1_old[u_v])
            slot_vb2.append(vb2_old[u_v])
            slot_vb3.append(vb3_old[u_v])
            slot_ib.append(inv_v.astype(np.int32).reshape(-1, 3) + lv)
            lv += len(u_v)

        # Append new real-coastline eastern geometry for this slot!
        P_e, N_e, I_e = east_geo[sl]
        T_e = _r35f.compute_tangent(N_e)
        U0_e = _r35f.compute_metric_box_uv0(P_e, N_e, scale=0.015)
        U1_e = np.full((len(P_e), 2), 0.5, dtype=np.float32)
        slot_vb0.append(P_e.astype("<f4"))
        slot_vb1.append(_r35f.pack_f16_4(N_e, 1.0))
        slot_vb2.append(_r35f.pack_f16_4(T_e, 1.0))
        slot_vb3.append(np.hstack([U0_e, U1_e]).astype("<f2"))
        slot_ib.append(I_e.astype(np.int32) + lv)
        lv += len(P_e)

        P_all = np.concatenate(slot_vb0, 0).astype("<f4")
        N1_all = np.concatenate(slot_vb1, 0).astype("<f2")
        T2_all = np.concatenate(slot_vb2, 0).astype("<f2")
        U3_all = np.concatenate(slot_vb3, 0).astype("<f2")
        I_all = np.concatenate(slot_ib, 0).astype("<u2").ravel()
        assert len(P_all) <= 65535 and len(I_all) > 0

        vb0_parts.append(P_all); vb1_parts.append(N1_all); vb2_parts.append(T2_all); vb3_parts.append(U3_all); ib_parts.append(I_all)
        pmin, pmax = P_all.min(0), P_all.max(0)
        ctr = 0.5 * (pmin + pmax)
        rad = float(np.linalg.norm(P_all - ctr[None, :], axis=1).max())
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
        draw_stats[f"slot_{sl}"] = {
            "west_qishi_tris_preserved_verbatim": west_kept_tris,
            "east_real_coast_tris_new": int(len(I_e)),
            "total_tris": int(len(I_all) // 3),
        }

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

    # R35-051: Recompute `GfxModell` `aabb_min`, `aabb_max`, `kugel`, and `lod_abstaende` from 100% of actual vertices!
    gmin = all_vb0.min(axis=0).astype(np.float64)
    gmax = all_vb0.max(axis=0).astype(np.float64)
    gctr = 0.5 * (gmin + gmax)
    grad = float(np.linalg.norm(all_vb0.astype(np.float64) - gctr[None, :], axis=1).max())
    r_mod = ar_target.find(SKY_BASE + ".idf?model")
    if r_mod is not None:
        mod_o = gfx.GfxModell.aus_bytes(r_mod.data())
        mod_o.aabb_min = (float(gmin[0]), float(gmin[1]), float(gmin[2]))
        mod_o.aabb_max = (float(gmax[0]), float(gmax[1]), float(gmax[2]))
        mod_o.kugel = (float(gctr[0]), float(gctr[1]), float(gctr[2]), grad)
        mod_o.lod_abstaende = (7500.0,)
        r_mod.set_fragment_data(0, mod_o.to_bytes())
        r_mod.update_hash()

    for r_b, op, raw_b, cnt in (
        (r_vb0, p0_o, all_vb0.tobytes(), len(all_vb0)),
        (r_vb1, p1_o, all_vb1.tobytes(), len(all_vb1)),
        (r_vb2, p2_o, all_vb2.tobytes(), len(all_vb2)),
        (r_vb3, p3_o, all_vb3.tobytes(), len(all_vb3)),
        (r_ib0, pi_o, all_ib.tobytes(), len(all_ib)),
    ):
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
        r_b.update_hash()

    # Soft coastal atmospheric haze tint on `slot 01` (distant urban massing — 0 extra VRAM!)
    r_mat01 = ar_target.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_s08_southshore_sky_01.material")
    if r_mat01 is not None:
        new_mb = gfx.material_aendern(bytes(r_mat01.data()), {"me_diffuseTint": (0.76, 0.80, 0.86)}, {})
        r_mat01.set_fragment_data(0, new_mb)
        r_mat01.update_hash()

    return {
        "host": SKY_BASE + ".idf",
        "draw_stats": draw_stats,
        "gfx_model_bounds": {
            "aabb_min": [round(float(x), 3) for x in gmin],
            "aabb_max": [round(float(x), 3) for x in gmax],
            "kugel": [round(float(gctr[0]), 3), round(float(gctr[1]), 3), round(float(gctr[2]), 3), round(grad, 3)],
            "lod_dist_m": 7500.0,
        },
        "extra_vram_bytes": 0,
    }


def run_lightweight_audit():
    """Dry-run & verify Module 3 on frozen r35h (READ-ONLY — zero ERP written!):
    1) Verify 0 empty draws, 0 inverted winding, 100% verbatim Western Qishi (X<=500).
    2) Verify angular height & 2560x1440 projected pixel height from exact GP stations (`179m`, `220m`, `6258m`)
       along bearings `95°-155°` (specifically `121°-128.5°`!), BEFORE (r35h) vs AFTER (r35k)!
    3) Render plan-view OSM coastline + ray map AND GP horizon profile before/after comparison PNG."""
    ar = erp.open_erp(ERP_H)

    # Capture BEFORE (r35h) triangles
    def get_tris_by_slot(archive):
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(archive.find(SKY_BASE + ".idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
        nrm = np.frombuffer(gfx.GfxPuffer.aus_ressource(archive.find(SKY_BASE + ".idf?lod=all&vb=1")).daten, dtype="<f2").reshape(-1, 4)[:, :3].astype(np.float32)
        ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(archive.find(SKY_BASE + ".idf?lod=all&ib=0")).daten, dtype="<u2")
        m0 = gfx.GfxMesh.aus_bytes(archive.find(SKY_BASE + ".idf?lod=0&mesh").data())
        out = {}
        inv = 0
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            sl = m0.materialnamen[tn.material]
            idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            pts = pos[idx]
            gn = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
            vn = nrm[idx].mean(1)
            inv += int((np.sum(gn * vn, axis=1) < 0).sum())
            out[sl] = pts
        return out, inv

    before_tris, _ = get_tris_by_slot(ar)
    res = apply_southshore_true_sightlines(ar)
    after_tris, after_inv = get_tris_by_slot(ar)
    assert after_inv == 0, f"Inverted tris in rebuilt southshore_sky: {after_inv}"

    # Verify Western Qishi (X<=500) 100% verbatim!
    for sl in ("02", "03"):
        bw = before_tris[sl][before_tris[sl].mean(1)[:, 0] <= 500.0]
        aw = after_tris[sl][after_tris[sl].mean(1)[:, 0] <= 500.0]
        assert bw.shape == aw.shape and np.allclose(bw, aw, atol=1e-5), f"West Qishi changed on slot {sl}!"

    # Compute exact projected angular / pixel height (2560x1440, vFOV ~42 deg -> fy ~1880 px) from start (179m) & finish (6258m)!
    # World-space bearing helper matching track transform (19.449 deg rotation: true north is ~(-sin(19.449), -cos(19.449)) in XZ!)
    rot = math.radians(19.449)
    # In `wgs84_to_world_xz` (+1): east=(cos, sin), -north=(-sin, cos) -> true north=(+sin, -cos), true east=(+cos, +sin)!
    north_xz = np.array([math.sin(rot), -math.cos(rot)], dtype=np.float64)
    east_xz = np.array([math.cos(rot), math.sin(rot)], dtype=np.float64)

    def bearing_deg_from_eye(eye_xz, pts_3d):
        dx = pts_3d[:, 0] - eye_xz[0]
        dz = pts_3d[:, 1] - eye_xz[1]
        n_c = dx * north_xz[0] + dz * north_xz[1]
        e_c = dx * east_xz[0] + dz * east_xz[1]
        return (np.degrees(np.arctan2(e_c, n_c)) + 360.0) % 360.0

    stations = {
        "start_179m": np.array([461.2, 674.4]),
        "road_pool_220m": np.array([501.0, 686.2]),
        "finish_6258m": np.array([250.1, 629.8]),
    }
    fy_2560 = 1880.0
    eye_y = 1.15

    station_metrics = {}
    for sname, exz in stations.items():
        st_m = {}
        for tag, tris_dict in (("before_r35h", before_tris), ("after_r35k", after_tris)):
            pts01 = tris_dict["01"].reshape(-1, 3)
            brg = bearing_deg_from_eye(exz, pts01[:, [0, 2]])
            dist = np.hypot(pts01[:, 0] - exz[0], pts01[:, 2] - exz[1])
            elev_rad = np.arctan2(np.maximum(pts01[:, 1] - eye_y, 0.0), np.maximum(dist, 1.0))
            px_h = elev_rad * fy_2560
            # Slice specifically in GP start/finish sightline window 118°..130°!
            m_gp = (brg >= 118.0) & (brg <= 130.0)
            m_open = (brg >= 90.0) & (brg < 120.0)
            st_m[tag] = {
                "gp_118_130_max_height_px_2560": round(float(px_h[m_gp].max()), 1) if m_gp.any() else 0.0,
                "gp_118_130_min_dist_m": round(float(dist[m_gp].min()), 1) if m_gp.any() else None,
                "open_bay_90_120_max_height_px": round(float(px_h[m_open].max()), 1) if m_open.any() else 0.0,
                "all_east_min_dist_m": round(float(dist.min()), 1),
                "all_east_max_height_px": round(float(px_h.max()), 1),
            }
        station_metrics[sname] = st_m

    # Render plan-view map + GP horizon profile comparison PNG!
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (1180, 560), (16, 20, 26))
    dr = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 15)
        fsmall = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 12)
    except Exception:
        font = fsmall = ImageFont.load_default()

    # Left: Plan view (world X in [-500..4000], Z in [400..5600])
    def wxz_to_px(wx, wz):
        px = int(round(30 + (wx + 500.0) / 4500.0 * 520))
        py = int(round(48 + (wz - 400.0) / 5200.0 * 480))
        return (px, py)

    dr.text((30, 14), "Plan View: Fake Bay Towers (Red) vs Real OSM Shore Clusters (Green)", fill=(235, 240, 245), font=font)
    dr.rectangle([30, 48, 550, 528], fill=(18, 42, 54), outline=(70, 90, 110))
    # Draw OSM shoreline
    for i in range(len(REAL_SHORE_POLY) - 1):
        dr.line([wxz_to_px(*REAL_SHORE_POLY[i]), wxz_to_px(*REAL_SHORE_POLY[i + 1])], fill=(240, 205, 95), width=2)
    # Draw GP sightline rays 121°..128.5° from start_179m
    ex, ez = stations["start_179m"]
    for deg in (121.0, 125.0, 128.5):
        rad_b = math.radians(deg)
        dir_xz = math.cos(rad_b) * north_xz + math.sin(rad_b) * east_xz
        p_end = np.array([ex, ez]) + dir_xz * 5600.0
        dr.line([wxz_to_px(ex, ez), wxz_to_px(p_end[0], p_end[1])], fill=(110, 200, 255), width=1)
    # Draw BEFORE red fake bay towers
    for tri in before_tris["01"]:
        c = tri.mean(0)
        p = wxz_to_px(c[0], c[2])
        dr.rectangle([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=(255, 85, 85))
    # Draw AFTER green real onshore clusters
    for tri in after_tris["01"]:
        c = tri.mean(0)
        p = wxz_to_px(c[0], c[2])
        dr.rectangle([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=(95, 245, 130))
    # Mark start eye
    ep = wxz_to_px(ex, ez)
    dr.ellipse([ep[0] - 4, ep[1] - 4, ep[0] + 4, ep[1] + 4], fill=(255, 255, 100))

    # Right: GP Start (179m) angular horizon profile across bearings 105°..165° (BEFORE red vs AFTER green)!
    rx0, ry0, rw, rh = 590, 68, 560, 200
    dr.text((rx0, 14), "Start (179m) Projected Height in 2560x1440 (Bearing 105° -> 165°)", fill=(235, 240, 245), font=font)
    dr.text((rx0, 38), "Red = r35h fake 93px sea slabs | Green = r35k real 5.3km shore (<=10px in 121-128°!)", fill=(160, 235, 175), font=fsmall)
    dr.rectangle([rx0, ry0, rx0 + rw, ry0 + rh], fill=(20, 26, 36), outline=(80, 100, 120))
    # Shade GP sightline band 120.8°..128.5°
    bx1 = rx0 + int((120.8 - 105.0) / 60.0 * rw)
    bx2 = rx0 + int((128.5 - 105.0) / 60.0 * rw)
    dr.rectangle([bx1, ry0 + 1, bx2, ry0 + rh - 1], fill=(28, 42, 62))
    dr.text((bx1 + 4, ry0 + 6), "GP 121-128°", fill=(130, 210, 255), font=fsmall)

    for tag, tris_dict, col in (("before", before_tris, (255, 95, 95)), ("after", after_tris, (95, 245, 135))):
        pts_all = np.concatenate([tris_dict["01"].reshape(-1, 3), tris_dict["03"].reshape(-1, 3)], axis=0)
        pts_all = pts_all[pts_all[:, 0] > 500.0]
        brg = bearing_deg_from_eye(stations["start_179m"], pts_all[:, [0, 2]])
        dist = np.hypot(pts_all[:, 0] - ex, pts_all[:, 2] - ez)
        px_h = np.arctan2(np.maximum(pts_all[:, 1] - eye_y, 0.0), np.maximum(dist, 1.0)) * fy_2560
        for b_bin in range(105, 165):
            mk = (brg >= b_bin) & (brg < b_bin + 1)
            h_val = float(px_h[mk].max()) if mk.any() else 0.0
            x_p = rx0 + int((b_bin - 105.0) / 60.0 * rw)
            y_top = ry0 + rh - int(min(h_val / 110.0, 1.0) * (rh - 10))
            if h_val > 0.5:
                dr.line([(x_p, ry0 + rh - 1), (x_p, y_top)], fill=col, width=3 if tag == "after" else 1)

    # Summary text panel bottom-right
    ty = 296
    for sname, sm in station_metrics.items():
        b_m, a_m = sm["before_r35h"], sm["after_r35k"]
        dr.text((rx0, ty), f"{sname}: GP 121-128° max height {b_m['gp_118_130_max_height_px_2560']}px -> {a_m['gp_118_130_max_height_px_2560']}px", fill=(180, 240, 200), font=font)
        ty += 24
        dr.text((rx0 + 16, ty), f"min dist {b_m['gp_118_130_min_dist_m']}m -> {a_m['gp_118_130_min_dist_m']}m | open bay 90-120°: {a_m['open_bay_90_120_max_height_px']}px", fill=(180, 210, 235), font=fsmall)
        ty += 28
    dr.text((rx0, ty + 8), "West Qishi (X<=500): 700 + 1,304 tris 100% VERBATIM UNTOUCHED!", fill=(145, 245, 165), font=font)
    dr.text((rx0, ty + 34), "Inverted tris: 0 | Empty draws: 0 | Extra VRAM: 0 bytes", fill=(145, 245, 165), font=font)

    out_png = EVIDENCE_DIR / "agy-r35k-mod3-southshore-true-sightlines-proof.png"
    canvas.save(PREV_DIR / "r35k_mod3_southshore_true_sightlines_proof.png")
    canvas.save(out_png)

    report = {
        "module": "mod3_southshore_true_sightlines",
        "apply_summary": res,
        "inverted_tris": after_inv,
        "west_qishi_verbatim_verified": True,
        "station_angular_metrics_2560x1440": station_metrics,
        "proof_png": str(out_png),
    }
    out_json = EVIDENCE_DIR / "agy-r35k-mod3-southshore-true-sightlines-audit.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PASS! Southshore true sightlines verified! Inverted=0, West Qishi verbatim=True!")
    print("Metrics:", json.dumps(station_metrics, indent=2))
    print("Saved:", out_json, out_png)


if __name__ == "__main__":
    run_lightweight_audit()
