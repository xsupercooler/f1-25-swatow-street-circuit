"""RC06-r26 Step 24 (ISOLATED CANDIDATE — DOES NOT TOUCH LIVE GAME ERP OR RUNNING SESSION!):
Reads Codex-verified isolated r25 shantou_n_dev.erp (SHA-256 bc0f0340...) -> writes isolated candidate:
  playtest-rc06-20261207/candidates/rc06-r26-20261209/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r26-20261209/shantou_n_dev_city_0.6.0-rc06-r26-20261209.zip

Directly implements ALL 5 engineering directives from Codex 20261209-CODEX-R25-001 & 20261208-CODEX-R24-015:
1. #132 Zhongshan Pavilion Per-Slot Material-Aware Wash:
   - Eliminates r25's y>10.85 blanket V=0.76 (which touched 576 green-tile slot 02 & 1,392 gray slot 04 verts!).
   - Assigns V1 strictly by actual submesh material slot + surface normal + interior-core depth:
     * slot 02 (green glazed roof tiles): LOW V1=0.14..0.19 at ALL heights (authentic emerald green!).
     * slot 04 (gray roof ribs / under-eaves): downward soffits warm 0.62..0.82, upward roof ribs dark 0.15..0.20 at ALL heights!
     * slot 01 (gold finial): warm gold 0.84 on peak (Y>=10.5m), soft 0.34 on lower ridge trim.
     * slot 03 (granite plinth): outward steps 0.86 -> recessed inner floor 0.42.
     * slot 05 (beams/plaques/upper lattice): outward 0.86 -> interior 0.28.
     * slot 06 (8 red lacquered columns): outward column shafts 0.74..0.94 -> dark interior core 0.24..0.34!
2. Xiaogongyuan Qilou 2D Horizontal Column-Bay & Arcade-Depth Wash Modulation (58 Qilou incl. #131/#251/#240/#237/#210/#121/#209):
   - Encodes horizontal bay rhythm (4.2m Qilou pilaster/column spacing) + 3D outward protrusion vs recessed arcade/window depth
     directly into non-glass masonry V1 so every streetfront shows unmistakable bright columns, dark window bays, stucco relief,
     and lateral falloff even with all signs/LEDs turned off (0.0 MiB extra VRAM, Daytime=0.0!).
3. Outer Commercial Streetfronts Pilot (#030 Yuemei Rd, #200 Zhongshan Middle Rd Corner, #116 Zhaoshang Heng Rd SW Corner):
   - Fixes #116 accidental L1/Q01 barrier-bright assignment -> L1/Q00 streetfront, prioritizing its 5-hit oncoming NE/NW corner
     while keeping 0-hit South back wall dark (V1=0.13)!
   - Maps ground-floor commercial storefront rhythm on #030 (s1681-1731) & #200 (s2796-2801) keeping upper residential dark!
4. 2-Team Garage High-Mip Texture/SRV Reuse Pilot (mclaren + red_bull = 38 verified byte-identical pairs, 461.5 MiB nominal):
   - Strictly within-team rewiring from stage29 -> core_assets (NEVER cross-team!), verifies 0 remaining references before
     removing the 38 orphaned stage29 SRV+Surface pairs (76 resources).
5. Top-3 Lossless Geometry Buffer Compaction Pilot (usr_rc03_w7_a04_573786056, usr_rc03_b200_573786086, usr_rc03_b204_1069469010):
   - Deduplicates identical per-draw 36-byte vertex tuples (vb0+vb1+vb2+vb3) preserving uint16 safety, draw boundaries,
     material slots, flags, bboxes & LODs, and hard-asserts 100.000% bitwise equality across all 1,654,248 triangle corners!
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import zipfile
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, licht, pkg
import rc06_r23_step21_codex_joint_8pt_fix as r23
import rc06_r24_step22_isolated_geometry_precision as r24

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r25-20261208/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r25-20261208/shantou_n_dev_city_0.6.0-rc06-r25-20261208.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r26-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r26-20261209.zip"
VER_STR = "0.6.0-rc06-r26-20261209"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
OBJECTS = r23.OBJECTS
DRESSING = r23.DRESSING


# =============================================================================
# 1. #132 ZHONGSHAN PAVILION PER-SLOT MATERIAL-AWARE ARCHITECTURAL WASH
# =============================================================================
def fix_pavilion_132_per_slot_wash_r26(ar):
    print("\n=== [R26 FIX 1] #132 PAVILION PER-SLOT MATERIAL-AWARE ARCHITECTURAL WASH (0 ROOF LEAK!) ===")
    pav_base = f"{OBJECTS}/idf/usr_smallpark_pavilion.idf"
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    pav_ins = next(i for i in lp_d.instanzen() if i.modell and "usr_smallpark_pavilion" in i.modell.lower())
    M_pav = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    R_pav = M_pav[:3, :3].astype(np.float32)

    slot_stats = {}
    for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
        rm = ar.find(pav_base + mesh_suf)
        if rm is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(rm.data())
        vb_cache = {}
        # Process in deterministic slot order: roof tiles (02, 04) first, then stone plinth (03), beams (05), columns (06), finial (01)
        slot_order = {"02": 0, "04": 1, "03": 2, "05": 3, "06": 4, "01": 5}
        ordered_tns = sorted(gm.teilnetze, key=lambda t: slot_order.get(gm.materialnamen[t.material], 9))

        for tn in ordered_tns:
            if tn.index_anzahl <= 0 or tn.strom_anzahl <= 3 or not gm.ib_kennungen:
                continue
            sn = gm.materialnamen[tn.material]
            pos_uri = gm.vb_kennungen[tn.stroeme[0]]
            nrm_uri = gm.vb_kennungen[tn.stroeme[1]]
            uv_uri = gm.vb_kennungen[tn.stroeme[3]]
            ib_uri = gm.ib_kennungen[0]
            r_pos, r_nrm, r_uv, r_ib = ar.find(pos_uri), ar.find(nrm_uri), ar.find(uv_uri), ar.find(ib_uri)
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
                vb_cache[uv_uri] = (r_uv, np.frombuffer(r_uv.fragments[1].read(), dtype=dtype).reshape(-1, 4).copy())
            _, arr_uv = vb_cache[uv_uri]

            p = pts[vi]
            y = p[:, 1]
            rad = np.hypot(p[:, 0], p[:, 2])
            ang = np.arctan2(p[:, 2], p[:, 0])
            if r_nrm:
                gp_n = gfx.GfxPuffer.aus_bytes(r_nrm.fragments[0].read(), r_nrm.fragments[1].read())
                if gp_n.stride == 8:
                    n_loc = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[vi, :3].astype(np.float32)
                else:
                    n_loc = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float32).reshape(-1, gp_n.stride // 4)[vi, :3]
                n_w = n_loc @ R_pav
                n_w = n_w / np.maximum(np.linalg.norm(n_w, axis=1, keepdims=True), 1e-5)
                rx = p[:, 0] / np.maximum(rad, 1e-4)
                rz = p[:, 2] / np.maximum(rad, 1e-4)
                out_dot = np.clip(n_loc[:, 0] * rx + n_loc[:, 2] * rz, -1.0, 1.0)
                ny = n_w[:, 1]
            else:
                out_dot = np.ones_like(y)
                ny = np.zeros_like(y)

            # 8-fold octagonal angular rhythm for column/corner light sources (peaks at 8 corners!)
            corner_glow = 0.78 + 0.22 * np.cos(8.0 * ang)

            if sn == "02":
                # Emerald-green glazed roof tiles -> LOW cool radiance at ALL heights (including Y > 10.85m!)
                # Keeps tiles unmistakably deep emerald-green, NEVER washed yellow!
                v1 = 0.14 + 0.05 * np.clip(1.0 - (y - 5.2) / 6.5, 0.0, 1.0)
            elif sn == "04":
                # Gray stone roof ribs, curved eaves & brackets -> STRICT normal separation at ALL heights!
                # Downward under-eaves catch warm indirect grazing wash; upward roof ribs stay dark neutral!
                t_h = np.clip((y - 5.2) / 6.7, 0.0, 1.0)
                v1 = np.where(
                    ny < -0.20,
                    (0.82 - 0.20 * t_h) * corner_glow,
                    np.where(ny <= 0.25, (0.42 - 0.14 * t_h) * (0.80 + 0.20 * np.clip(out_dot, 0.0, 1.0)), 0.15 + 0.04 * (1.0 - t_h)),
                )
            elif sn == "01":
                # Gold finial & ridge ornaments ONLY -> warm gold highlight on upper gourd finial (Y >= 10.5m)!
                v1 = np.where(y >= 10.5, 0.84, 0.34)
            elif sn == "03":
                # Stepped granite plinth (Y = 0..2.02m) -> outward perimeter steps warm uplight, inner floor recessed softer!
                r_norm = np.clip((rad - 2.2) / 3.5, 0.0, 1.0)
                v1 = 0.44 + 0.42 * r_norm * np.clip(0.55 + 0.45 * out_dot, 0.35, 1.0)
            elif sn == "05":
                # Beams, plaques, upper latticework (Y = 4.59..8.88m) -> outward bright warm wash, interior core dark!
                is_out = np.clip((out_dot + 0.25) / 1.25, 0.0, 1.0)
                v1 = 0.28 + 0.58 * is_out * corner_glow
            elif sn == "06":
                # 8 Red lacquered octagonal columns & upper posts (Y = 1.32..9.04m) ->
                # Outward column shafts strong uplight decaying along shaft (0.94 base/capital -> 0.74 mid),
                # Inward faces toward dark pavilion interior drop cleanly to 0.24..0.34 (matching image-1.png!)
                is_out = np.clip((out_dot + 0.20) / 1.20, 0.0, 1.0)
                t_col = np.clip((y - 1.3) / 4.2, 0.0, 1.0)
                shaft_env = 0.94 - 0.20 * np.sin(t_col * math.pi)
                upper_atten = np.where(y > 5.3, 0.84, 1.0)
                v1 = (0.24 + (shaft_env - 0.24) * is_out) * upper_atten * corner_glow
            else:
                v1 = np.full_like(y, 0.35)

            v1 = np.clip(v1, 0.12, 0.95).astype(np.float32)
            u1 = np.clip(0.05 + 0.90 * ((ang + math.pi) / (2.0 * math.pi)), 0.04, 0.96).astype(np.float32)
            arr_uv[vi, 2] = u1.astype(arr_uv.dtype)
            arr_uv[vi, 3] = v1.astype(arr_uv.dtype)

            if mesh_suf == "?lod=0&mesh":
                hi_mask = y > 10.85
                hi_max = float(v1[hi_mask].max()) if np.any(hi_mask) else 0.0
                slot_stats[sn] = {
                    "verts": int(len(vi)),
                    "v1_min": round(float(v1.min()), 3),
                    "v1_mean": round(float(v1.mean()), 3),
                    "v1_max": round(float(v1.max()), 3),
                    "y_gt_10_85_max_v1": round(hi_max, 3),
                }

        for uv_uri, (r_uv, arr_uv) in vb_cache.items():
            r_uv.set_fragment_data(1, arr_uv.tobytes())
            r_uv.update_hash()

    for sn, st in sorted(slot_stats.items()):
        print(f"  #132 slot {sn}: verts={st['verts']:6d} v1=[{st['v1_min']:.3f}, mean={st['v1_mean']:.3f}, {st['v1_max']:.3f}] y>10.85_max={st['y_gt_10_85_max_v1']:.3f}")
    assert slot_stats["02"]["y_gt_10_85_max_v1"] <= 0.22, "Green tile slot 02 leaked above 10.85m!"
    assert slot_stats["04"]["y_gt_10_85_max_v1"] <= 0.65, "Gray stone slot 04 leaked above 10.85m!"
    return slot_stats


# =============================================================================
# 2. XIAOGONGYUAN QILOU 2D HORIZONTAL COLUMN-BAY & ARCADE-DEPTH WASH MODULATION
# =============================================================================
def apply_2d_lateral_qilou_wash_r26(ar):
    print("\n=== [R26 FIX 2] XIAOGONGYUAN 2D LATERAL COLUMN-BAY & ARCADE-DEPTH WASH (58 QILOU!) ===")
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    seen_bases = set()
    models_patched = 0
    draws_patched = 0
    sample_stats = {}

    for ins in lp_d.instanzen():
        if not ins.modell or ins.matrix is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ["speedtree", "_tree_", "landscape_low", "lamp", "light", "flag", "sign", "barrier", "fence", "kerb", "crowd", "paving", "mark", "lantern", "infill_misc", "landmass", "prop", "car", "van", "truck", "pavilion"]):
            continue
        base = ins.modell.split("?")[0]
        if base in seen_bases:
            continue
        rv0 = ar.find(base + "?lod=all&vb=0")
        if rv0 is None:
            continue
        pts0 = np.frombuffer(rv0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        w0 = r24.ego_local_to_world(pts0, M)
        cx, cz = float(w0[:, 0].mean()), float(w0[:, 2].mean())
        span_x, span_z = float(w0[:, 0].max() - w0[:, 0].min()), float(w0[:, 2].max() - w0[:, 2].min())
        ymax = float(w0[:, 1].max())
        if not (-645.0 <= cx <= -395.0 and -270.0 <= cz <= 85.0 and ymax >= 5.0 and span_x <= 140.0 and span_z <= 140.0):
            continue
        seen_bases.add(base)

        is_nansheng = "usr_smallpark_department_store" in base.lower()
        r_emb = ar.find(base.replace(".idf", ".emb") + "?context=default") or ar.find(base.replace(".idf", ".emb"))
        if r_emb is None:
            continue
        emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        glass_slots = {sn for sn in emb.slots if emb.material_fuer(sn) and ar.find(emb.material_fuer(sn)) and b"lightmap_object_opaque_windows" in ar.find(emb.material_fuer(sn)).data()}

        R = M[:3, :3].astype(np.float32)
        did_any = False
        b_v1_samples = []
        for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
            rm = ar.find(base + mesh_suf)
            if rm is None:
                continue
            gm = gfx.GfxMesh.aus_bytes(rm.data())
            vb_cache = {}
            for tn in gm.teilnetze:
                sn = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
                if sn in glass_slots or tn.index_anzahl <= 0 or tn.strom_anzahl <= 3 or not gm.ib_kennungen:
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

                w_sub = r24.ego_local_to_world(pts_loc[vi], M)
                wx, wy, wz = w_sub[:, 0].astype(np.float32), w_sub[:, 1].astype(np.float32), w_sub[:, 2].astype(np.float32)

                # World normal
                nx = np.zeros_like(wy); ny = np.zeros_like(wy); nz = np.zeros_like(wy)
                if r_nrm:
                    gp_n = gfx.GfxPuffer.aus_bytes(r_nrm.fragments[0].read(), r_nrm.fragments[1].read())
                    if gp_n.stride == 8:
                        n_loc = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[vi, :3].astype(np.float32)
                        n_w = n_loc @ R
                        n_w = n_w / np.maximum(np.linalg.norm(n_w, axis=1, keepdims=True), 1e-5)
                        nx, ny, nz = n_w[:, 0], n_w[:, 1], n_w[:, 2]

                # 1) Lateral column-bay & pilaster modulation along true wall tangent!
                #    Wall tangent t_horiz = (-nz, +nx) / hypot(nx, nz)
                nh = np.maximum(np.hypot(nx, nz), 1e-4)
                tx, tz = -nz / nh, nx / nh
                s_bay = wx * tx + wz * tz
                # Authentic Shantou Qilou arcade bay spacing = 4.20m:
                # Peaks (+1) on protruding column piers / window-pier spandrels, troughs (0) in bay centers / window surrounds!
                bay_wave = 0.5 + 0.5 * np.cos(2.0 * math.pi * s_bay / 4.20)
                # Broad macro streetlamp cone falloff (~16.8m spacing along facade)
                macro_wave = 0.84 + 0.16 * np.cos(2.0 * math.pi * s_bay / 16.80)

                # 2) Outward facade protrusion vs recessed arcade / inner shadow depth!
                dx_c = wx - cx; dz_c = wz - cz
                r_c = np.maximum(np.hypot(dx_c, dz_c), 1e-4)
                # Positive when face points outward toward street; negative/low when inside recessed arcade/courtyard!
                out_face = np.clip((nx * dx_c + nz * dz_c) / r_c, -1.0, 1.0)
                # Protrusion depth factor: recessed ground arcade interior (Y < 4.2m & lower radius) stays shadowed!
                r_p85 = max(float(np.percentile(r_c, 85)), 2.0)
                protrusion = np.clip((r_c / r_p85 - 0.55) / 0.45, 0.0, 1.0)
                # Arcade depth shadow for recessed lower ground walls behind colonnade
                arcade_recess = np.where((wy < 4.0) & (protrusion < 0.72), 0.52, 1.0)
                # Outward vs oblique/side wall contrast (preserves pilasters, stucco frames, side returns!)
                side_contrast = 0.56 + 0.44 * np.clip((out_face + 0.25) / 1.25, 0.0, 1.0)

                # 3) Vertical architectural wash envelope (2F/3F cornice & column uplight, decaying upward!)
                y_norm = np.clip(wy / max(ymax, 11.0), 0.0, 1.0)
                # Slight bright accent near cornice uplight ledge (Y ~ 4.2m & 8.2m) + ground column base!
                cornice_bump = 0.10 * np.exp(-((wy - 4.3) / 1.15) ** 2) + 0.07 * np.exp(-((wy - 8.2) / 1.15) ** 2)
                v_env = np.clip((0.92 - 0.46 * (y_norm ** 0.90)) + cornice_bump, 0.34, 0.96)

                # Combine vertical envelope * lateral column-bay modulation * protrusion/arcade depth!
                lateral_mod = (0.58 + 0.42 * (bay_wave ** 1.35)) * macro_wave
                v_wall = v_env * lateral_mod * side_contrast * arcade_recess

                # Separate flat roofs (dark 0.10), sloping ground-floor awnings/canopies (soft 0.24 — NEVER glowing!),
                # and under-eave soffits (warm bounce 0.68..0.88)!
                is_awning = (wy >= 2.2) & (wy <= 4.3) & (ny > 0.22) & (ny <= 0.72)
                v1 = np.where(
                    ny > 0.60,
                    0.10,
                    np.where(
                        is_awning,
                        0.22,
                        np.where(ny < -0.25, np.clip(0.58 + 0.30 * bay_wave * protrusion, 0.42, 0.88), v_wall),
                    ),
                )
                if is_nansheng:
                    # Keep #121 upper turrets (Y > 14.3m) dark neutral 0.14 for cool-white crown contrast!
                    v1 = np.where(wy > 14.3, 0.14, v1)

                v1 = np.clip(v1, 0.10, 0.96).astype(np.float32)
                u1 = np.clip(0.05 + 0.90 * ((s_bay % 12.0) / 12.0), 0.04, 0.96).astype(np.float32)
                arr_uv[vi, 2] = u1.astype(arr_uv.dtype)
                arr_uv[vi, 3] = v1.astype(arr_uv.dtype)
                draws_patched += 1
                did_any = True
                if mesh_suf == "?lod=0&mesh":
                    b_v1_samples.append(v1)

            for uv_uri, (r_uv, arr_uv) in vb_cache.items():
                r_uv.set_fragment_data(1, arr_uv.tobytes())
                r_uv.update_hash()

        if did_any:
            models_patched += 1
            bn = os.path.basename(base)
            if any(k in bn for k in ["smallpark293", "b251", "b240", "b237", "b210", "queen_201_streetfront", "department_store", "b209"]):
                all_v = np.concatenate(b_v1_samples)
                sample_stats[bn] = {"p10": round(float(np.percentile(all_v, 10)), 3), "p50": round(float(np.percentile(all_v, 50)), 3), "p90": round(float(np.percentile(all_v, 90)), 3), "std": round(float(all_v.std()), 3)}

    print(f"  [OK] 2D lateral column-bay & arcade-depth wash applied to {models_patched} Xiaogongyuan Qilou models ({draws_patched} non-glass draws)!")
    for k, st in sorted(sample_stats.items()):
        print(f"    {k:44s}: p10={st['p10']:.3f} p50={st['p50']:.3f} p90={st['p90']:.3f} std={st['std']:.3f}")
    return models_patched, sample_stats


# =============================================================================
# 3. OUTER COMMERCIAL STREETFRONTS PILOT (#030 YUEMEI, #200 ZHONGSHAN, #116 ZHAOSHANG)
# =============================================================================
def apply_outer_commercial_streetfronts_pilot_r26(ar):
    print("\n=== [R26 FIX 3] OUTER COMMERCIAL STREETFRONTS PILOT (#030, #200, #116) ===")
    # 3A. Fix #116 accidental L1 Q(0,1) barrier-bright assignment -> L1 Q(0,0) commercial streetfront!
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    raw_lml = r_lml.data()
    cnt_lml = struct.unpack_from("<I", raw_lml, 0)[0]
    by_uid = {}
    for i in range(cnt_lml):
        off = 4 + i * 32
        gb = raw_lml[off:off + 16]
        by_uid[gb] = struct.unpack_from("<Ifff", raw_lml, off + 16)

    uid_116 = bytes.fromhex("44e08557798c552a87fd52624ede539e")
    old_116 = by_uid.get(uid_116)
    by_uid[uid_116] = (1, 0.48, 0.01, 0.01)  # Layer 1 Q(0,0) streetfront commercial (NOT Q01 barrier bright!)
    uid_030 = bytes.fromhex("2be44368d9f75f8abddd3348cbaa2a61")
    uid_200 = bytes.fromhex("75ae1b71770846868cc4ddbae34c5be4")
    by_uid[uid_030] = (1, 0.48, 0.01, 0.01)
    by_uid[uid_200] = (1, 0.48, 0.01, 0.01)
    # Per Codex 20261209-CODEX-R25-002: Ensure BOTH co-located #210 Queen Hotel hosts
    # (usr_rc03_b210_582929201 AND usr_smallpark_queen_201_streetfront_r02) are in L1/Q11!
    uid_210_new = bytes.fromhex("1f35e7d4a3ff460590cf8546c08aca55")
    uid_210_old = bytes.fromhex("3d6bc659ec6257e68336f2bafd485335")
    by_uid[uid_210_new] = (1, 0.48, 0.51, 0.51)
    by_uid[uid_210_old] = (1, 0.48, 0.51, 0.51)

    lk = licht.Lichtkarte()
    for gb, (lyr, gr, ou, ov) in by_uid.items():
        lk.hinzufuegen(gb, lyr, gr, ou, ov)
    r_lml.fragments[0].set_data(lk.to_bytes())
    r_lml.update_hash()
    print(f"  [OK] #116 lightmap_locations_radiance fixed: {old_116} -> {by_uid[uid_116]} (removed accidental Q01 barrier-bright!)")

    # 3B. Apply driver-sightline-weighted 2D ground-floor commercial fascia wash (keeping back walls, upper residential & closed bays naturally dark!)
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    pilot_specs = [
        {
            "point": 30, "station_m": "s1681-1731", "street": "月眉路 (邵氏牙科 / 凯美多商住楼)",
            "tag": "yuemei575546344", "podium_h": 4.2, "bay_pitch": 4.4,
            "priority_dir": np.array([-0.35, 0.0, -0.94]),  # street-facing North/West frontage
            "dark_back_dir": np.array([+0.35, 0.0, +0.94]),
        },
        {
            "point": 200, "station_m": "s2796-2801", "street": "中山中路/利安路东南角 (柏岛眼镜 / 荣诚饼家)",
            "tag": "b200_573786086", "podium_h": 7.6, "bay_pitch": 4.6,
            "priority_dir": np.array([-0.70, 0.0, -0.71]),  # NW curved corner facing intersection!
            "dark_back_dir": np.array([+0.70, 0.0, +0.71]),
        },
        {
            "point": 116, "station_m": "s5389-5399", "street": "招商横路西南转角 (1084 切角商业裙楼 — 优先迎面弯角5首命中, 南背墙0命中保持暗区)",
            "tag": "zhaoshang1084_long_wing", "podium_h": 7.8, "bay_pitch": 4.8,
            "priority_dir": np.array([+0.55, 0.0, -0.84]),  # NE oncoming corner (5 hits!), moderate West (1 hit), dark South (0 hits!)
            "dark_back_dir": np.array([0.0, 0.0, +1.0]),
        },
    ]

    pilot_reports = []
    for sp in pilot_specs:
        ins = next(i for i in lp_d.instanzen() if i.modell and sp["tag"] in i.modell.lower())
        base = ins.modell.split("?")[0]
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        R = M[:3, :3].astype(np.float32)
        r_emb = ar.find(base.replace(".idf", ".emb") + "?context=default") or ar.find(base.replace(".idf", ".emb"))
        emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        glass_slots = {sn for sn in emb.slots if emb.material_fuer(sn) and ar.find(emb.material_fuer(sn)) and b"lightmap_object_opaque_windows" in ar.find(emb.material_fuer(sn)).data()}

        pdir = sp["priority_dir"].astype(np.float32)
        bdir = sp["dark_back_dir"].astype(np.float32)
        front_v1s = []
        back_v1s = []
        upper_v1s = []
        for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh", "?lod=2&mesh"):
            rm = ar.find(base + mesh_suf)
            if rm is None:
                continue
            gm = gfx.GfxMesh.aus_bytes(rm.data())
            vb_cache = {}
            for tn in gm.teilnetze:
                sn = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
                if sn in glass_slots or tn.index_anzahl <= 0 or tn.strom_anzahl <= 3 or not gm.ib_kennungen:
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

                w_sub = r24.ego_local_to_world(pts_loc[vi], M)
                wx, wy, wz = w_sub[:, 0].astype(np.float32), w_sub[:, 1].astype(np.float32), w_sub[:, 2].astype(np.float32)
                nx = np.zeros_like(wy); ny = np.zeros_like(wy); nz = np.zeros_like(wy)
                if r_nrm:
                    gp_n = gfx.GfxPuffer.aus_bytes(r_nrm.fragments[0].read(), r_nrm.fragments[1].read())
                    if gp_n.stride == 8:
                        n_loc = np.frombuffer(r_nrm.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[vi, :3].astype(np.float32)
                        n_w = n_loc @ R
                        n_w = n_w / np.maximum(np.linalg.norm(n_w, axis=1, keepdims=True), 1e-5)
                        nx, ny, nz = n_w[:, 0], n_w[:, 1], n_w[:, 2]

                # Sightline facing score: oncoming corner/streetfront bright, 0-hit back wall dark!
                front_dot = nx * pdir[0] + nz * pdir[2]
                back_dot = nx * bdir[0] + nz * bdir[2]
                sight_w = np.clip((front_dot + 0.35) / 1.35, 0.0, 1.0)
                is_back = back_dot > 0.45

                # Horizontal shopfront bay rhythm (alternating open bright shops vs shuttered dark bays!)
                nh = np.maximum(np.hypot(nx, nz), 1e-4)
                s_bay = wx * (-nz / nh) + wz * (nx / nh)
                pier_wave = 0.5 + 0.5 * np.cos(2.0 * math.pi * s_bay / sp["bay_pitch"])
                # Irregular open/closed shop cadence (~3 shops open, 1 shuttered)
                open_shop = np.clip(0.55 + 0.45 * np.sin(2.0 * math.pi * s_bay / (sp["bay_pitch"] * 3.2) + 0.7), 0.25, 1.0)

                # Ground-floor commercial podium vs quiet upper residential floors!
                in_podium = wy <= sp["podium_h"]
                v_podium = (0.34 + 0.60 * sight_w * (0.55 + 0.45 * pier_wave) * open_shop)
                # Subtle fascia signboard bounce band around Y = 3.2..4.0m
                v_podium = np.clip(v_podium + 0.08 * np.exp(-((wy - 3.4) / 0.75) ** 2) * sight_w, 0.22, 0.95)
                # Upper residential stories stay quiet moody dark masonry (0.14..0.32) so lit windows pop!
                v_upper = 0.14 + 0.18 * sight_w * np.clip(1.0 - (wy - sp["podium_h"]) / 18.0, 0.0, 1.0)
                v1 = np.where(ny > 0.60, 0.10, np.where(is_back, 0.13, np.where(in_podium, v_podium, v_upper)))
                v1 = np.clip(v1, 0.10, 0.95).astype(np.float32)

                arr_uv[vi, 2] = np.clip(0.05 + 0.90 * ((s_bay % 12.0) / 12.0), 0.04, 0.96).astype(arr_uv.dtype)
                arr_uv[vi, 3] = v1.astype(arr_uv.dtype)
                if mesh_suf == "?lod=0&mesh":
                    mf = in_podium & (front_dot > 0.25) & (ny <= 0.60)
                    mb = is_back & (ny <= 0.60)
                    mu = (~in_podium) & (ny <= 0.60)
                    if np.any(mf):
                        front_v1s.append(v1[mf])
                    if np.any(mb):
                        back_v1s.append(v1[mb])
                    if np.any(mu):
                        upper_v1s.append(v1[mu])

            for uv_uri, (r_uv, arr_uv) in vb_cache.items():
                r_uv.set_fragment_data(1, arr_uv.tobytes())
                r_uv.update_hash()

        f_mean = round(float(np.concatenate(front_v1s).mean()), 3) if front_v1s else 0.0
        b_mean = round(float(np.concatenate(back_v1s).mean()), 3) if back_v1s else 0.0
        u_mean = round(float(np.concatenate(upper_v1s).mean()), 3) if upper_v1s else 0.0
        rec = {"point": sp["point"], "station_m": sp["station_m"], "street": sp["street"], "model": os.path.basename(base), "front_podium_v1_mean": f_mean, "upper_res_v1_mean": u_mean, "dark_back_v1_mean": b_mean}
        pilot_reports.append(rec)
        print(f"  [OK] #{sp['point']} ({sp['station_m']}): front_podium_v1={f_mean:.3f} | upper_res_v1={u_mean:.3f} | dark_back_v1={b_mean:.3f}")
    return pilot_reports


# =============================================================================
# 4. 2-TEAM GARAGE HIGH-MIP TEXTURE/SRV REUSE PILOT (MCLAREN + RED_BULL, WITHIN-TEAM ONLY!)
# =============================================================================
def apply_2team_garage_texture_reuse_pilot_r26(ar):
    print("\n=== [R26 FIX 4] 2-TEAM GARAGE TEXTURE/SRV REUSE PILOT (mclaren + red_bull — ZERO CROSS-TEAM MERGE!) ===")
    pairs_p = EVIDENCE_DIR / "r24-night-garage-mip-pairs-20261208.json"
    pdata = json.loads(pairs_p.read_text(encoding="utf-8"))

    pilot_teams = ("mclaren", "red_bull")
    remap_srv = {}   # stage29 .tif -> core_assets .tif
    remap_img = {}   # stage29 .tif.image -> core_assets .tif.image
    ext_bytes_covered = 0
    for p in pdata["pairs"]:
        tex_img = p["texture"]  # e.g. garage_livery_mclaren_a_01_da.tif.image
        if not any(f"garage_livery_{tm}_" in tex_img for tm in pilot_teams):
            continue
        assert p["whole_file"] == "same" and p["same_mip_layout"] and p["same_format_header"] and p["same_low_mips"] and p["srv_matches_except_correct_image_reference"]
        tex_srv = tex_img[:-len(".image")]
        st_srv = f"eaid://environment_package/tracks/shantou_n_dev/stage29/core_assets/objects/textures/garage_liveries/{tex_srv}"
        co_srv = f"eaid://environment_package/core_assets/objects/textures/garage_liveries/{tex_srv}"
        st_img = st_srv + ".image"
        co_img = co_srv + ".image"
        # Verify BOTH target core_assets SRV and Surface exist inside ERP!
        if ar.find(co_srv) is None or ar.find(co_img) is None or ar.find(st_srv) is None or ar.find(st_img) is None:
            continue
        remap_srv[st_srv] = co_srv
        remap_img[st_img] = co_img
        ext_bytes_covered += int(p["stage_external_bytes"])

    # Rewire every material referencing any of these 38 stage29 SRVs -> matching same-team core_assets SRV!
    rewired_mats = 0
    rewired_slots = 0
    for r in ar.resources:
        if not r.identifier.endswith(".material"):
            continue
        raw = r.data()
        if b"stage29/core_assets/objects/textures/garage_liveries/" not in raw:
            continue
        m = gfx.Material.aus_bytes(raw)
        texs = m.texturen()
        slot_updates = {}
        for sl_nm, uri in texs.items():
            if uri in remap_srv:
                slot_updates[sl_nm] = remap_srv[uri]
        if slot_updates:
            new_b = r23.material_replace_by_slot(raw, konstanten={}, slot_to_new_uri=slot_updates)
            r.set_fragment_data(0, new_b)
            r.update_hash()
            rewired_mats += 1
            rewired_slots += len(slot_updates)

    # Verify ZERO remaining references in any non-deleted resource before removing the 38 orphaned stage29 pairs!
    delete_ids = set(remap_srv.keys()) | set(remap_img.keys())
    st_bytes_list = [u.encode("utf-8") for u in delete_ids]
    dangling = []
    for r in ar.resources:
        if r.identifier in delete_ids:
            continue
        if r.identifier.endswith((".image", ".dds")) or "?lod=" in r.identifier:
            continue
        raw_all = b"".join(f.read() for f in r.fragments)
        if b"stage29/core_assets/objects/textures/garage_liveries/" in raw_all:
            for u_b in st_bytes_list:
                if u_b in raw_all:
                    dangling.append((r.identifier, u_b.decode()))
    assert len(dangling) == 0, f"Found dangling references to stage29 pilot textures: {dangling[:5]}"

    removed_res = 0
    removed_inline_bytes = 0
    kept = []
    for r in ar.resources:
        if r.identifier in delete_ids:
            removed_res += 1
            removed_inline_bytes += sum(len(f.read()) for f in r.fragments)
        else:
            kept.append(r)
    ar.resources[:] = kept

    report = {
        "pilot_teams": list(pilot_teams),
        "pairs_rewired": len(remap_srv),
        "materials_rewired": rewired_mats,
        "material_slots_rewired": rewired_slots,
        "stage29_resources_removed": removed_res,
        "inline_bytes_removed": removed_inline_bytes,
        "nominal_external_high_mip_bytes_covered": ext_bytes_covered,
        "dangling_refs": 0,
    }
    print(f"  [OK] 2-team garage reuse ({pilot_teams}): {len(remap_srv)} pairs rewired across {rewired_mats} materials ({rewired_slots} slots), removed {removed_res} orphaned stage29 resources ({removed_inline_bytes/(1024*1024):.2f} MiB inline, {ext_bytes_covered/(1024*1024):.1f} MiB nominal external, 0 dangling refs!)")
    return report


# =============================================================================
# 5. TOP-3 LOSSLESS GEOMETRY BUFFER COMPACTION PILOT (BITWISE CORNER-EXACT!)
# =============================================================================
def apply_top3_lossless_geometry_compaction_pilot_r26(ar):
    print("\n=== [R26 FIX 5] TOP-3 LOSSLESS GEOMETRY BUFFER COMPACTION PILOT (100% BITWISE CORNER VERIFIED!) ===")
    targets = [
        "usr_rc03_w7_a04_573786056.idf",
        "usr_rc03_b200_573786086.idf",
        "usr_rc03_b204_1069469010.idf",
    ]
    reports = []

    for fn in targets:
        base = f"{OBJECTS}/idf/{fn}"
        r_m0 = ar.find(base + "?lod=0&mesh")
        r_m1 = ar.find(base + "?lod=1&mesh")
        gm0 = gfx.GfxMesh.aus_bytes(r_m0.data())
        gm1 = gfx.GfxMesh.aus_bytes(r_m1.data()) if r_m1 else None

        vb_uris = list(gm0.vb_kennungen)
        ib_uri = gm0.ib_kennungen[0]
        r_vbs = [ar.find(u) for u in vb_uris]
        r_ib = ar.find(ib_uri)

        gp_vbs = [gfx.GfxPuffer.aus_bytes(r.fragments[0].read(), r.fragments[1].read()) for r in r_vbs]
        gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
        ib_dt = np.uint16 if gp_ib.stride == 2 else np.uint32
        old_idx = np.frombuffer(r_ib.fragments[1].read(), dtype=ib_dt)
        old_vb_rows = [np.frombuffer(r.fragments[1].read(), dtype=np.uint8).reshape(gp.anzahl, gp.stride) for r, gp in zip(r_vbs, gp_vbs)]
        orig_bytes = sum(len(r.fragments[1].read()) for r in r_vbs) + len(r_ib.fragments[1].read())

        # Snapshot exact pre-compaction corner bytes per REAL GPU Zeichnung draw command!
        def extract_zeichnung_corners(gm, vb_rows_list, idx_arr):
            out = []
            for z in gm.zeichnungen:
                tn = gm.teilnetze[z.teilnetz]
                ti = idx_arr[z.start_index:z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                cols = [vb_rows_list[s][ti] for s in tn.stroeme[:tn.strom_anzahl]]
                out.append(np.concatenate(cols, axis=1).copy())
            return out

        pre_corners_0 = extract_zeichnung_corners(gm0, old_vb_rows, old_idx)
        pre_corners_1 = extract_zeichnung_corners(gm1, old_vb_rows, old_idx) if gm1 else []

        # Record original teilnetz start_index before modifying so every Zeichnung keeps its exact relative sub-offset!
        old_tn_start = {}
        for gm in [gm0] + ([gm1] if gm1 else []):
            for tn in gm.teilnetze:
                old_tn_start[id(tn)] = tn.start_index

        # Deduplicate draws by EXACT corner-byte content signature across BOTH lod0 & lod1!
        # When LOD1 has identical geometry to LOD0 (at a shifted basis_vertex), it reuses LOD0's
        # compacted (new_bv, new_si) ZERO-COPY — unlocking ~50% (~20.6 MiB across top 3) lossless reduction!
        new_vb_chunks = [[] for _ in gp_vbs]
        new_ib_chunks = []
        content_remap = {}  # blake2b(full_rows_bytes) -> (new_bv, new_si)
        cur_v_offset = 0
        cur_i_offset = 0

        all_tns = list(gm0.teilnetze) + (list(gm1.teilnetze) if gm1 else [])
        for tn in all_tns:
            ti_old = old_idx[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
            full_rows = np.ascontiguousarray(np.concatenate([vb_r[ti_old] for vb_r in old_vb_rows], axis=1))
            sig = (tn.index_anzahl, hashlib.blake2b(full_rows.tobytes(), digest_size=16).digest())
            if sig not in content_remap:
                row_width = full_rows.shape[1]
                v_view = full_rows.view(np.dtype((np.void, row_width))).ravel()
                uniq_void, first_idx, inv_idx = np.unique(v_view, return_index=True, return_inverse=True)
                order = np.argsort(first_idx)
                inv_rank = np.empty_like(order)
                inv_rank[order] = np.arange(len(order))
                remapped_local = inv_rank[inv_idx]
                ordered_src_corners = first_idx[order]
                n_uniq = len(ordered_src_corners)
                assert n_uniq <= 65535 or gp_ib.stride == 4, f"{fn} draw exceeded uint16: {n_uniq}"

                src_v_indices = ti_old[ordered_src_corners]
                for s_i, vb_r in enumerate(old_vb_rows):
                    new_vb_chunks[s_i].append(vb_r[src_v_indices])
                new_ib_chunks.append(remapped_local.astype(ib_dt))
                content_remap[sig] = (cur_v_offset, cur_i_offset)
                cur_v_offset += n_uniq
                cur_i_offset += len(remapped_local)

            tn.basis_vertex, tn.start_index = content_remap[sig]

        # CRITICAL (Codex R26-001/002/003): Sync EVERY GfxMesh.Zeichnung GPU draw command start_index!
        for gm in [gm0] + ([gm1] if gm1 else []):
            for z in gm.zeichnungen:
                tn = gm.teilnetze[z.teilnetz]
                sub_off = z.start_index - old_tn_start[id(tn)]
                z.start_index = tn.start_index + sub_off
                assert z.start_index + z.index_anzahl <= cur_i_offset, f"{fn} Zeichnung OOB after sync!"

        # Write compacted buffers & meshes back into ERP resources!
        new_vb_bytes = []
        for s_i, (r_vb, gp) in enumerate(zip(r_vbs, gp_vbs)):
            arr = np.concatenate(new_vb_chunks[s_i], axis=0)
            gp.anzahl = int(arr.shape[0])
            b_dat = arr.tobytes()
            r_vb.set_fragment_data(0, gp.kopf_bytes())
            r_vb.set_fragment_data(1, b_dat)
            r_vb.update_hash()
            new_vb_bytes.append(b_dat)

        new_ib_arr = np.concatenate(new_ib_chunks, axis=0)
        gp_ib.anzahl = int(len(new_ib_arr))
        b_ib = new_ib_arr.tobytes()
        r_ib.set_fragment_data(0, gp_ib.kopf_bytes())
        r_ib.set_fragment_data(1, b_ib)
        r_ib.update_hash()

        r_m0.set_fragment_data(0, gm0.to_bytes())
        r_m0.update_hash()
        if r_m1 and gm1:
            r_m1.set_fragment_data(0, gm1.to_bytes())
            r_m1.update_hash()

        # IMMEDIATE SERIALIZED READ-BACK BITWISE VERIFICATION ON EVERY REAL GPU ZEICHNUNG DRAW COMMAND!
        gm0_rb = gfx.GfxMesh.aus_bytes(r_m0.data())
        gm1_rb = gfx.GfxMesh.aus_bytes(r_m1.data()) if r_m1 else None
        gp_vbs_rb = [gfx.GfxPuffer.aus_bytes(r.fragments[0].read(), r.fragments[1].read()) for r in r_vbs]
        gp_ib_rb = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
        rb_vb_rows = [np.frombuffer(r.fragments[1].read(), dtype=np.uint8).reshape(gp.anzahl, gp.stride) for r, gp in zip(r_vbs, gp_vbs_rb)]
        rb_idx = np.frombuffer(r_ib.fragments[1].read(), dtype=ib_dt)

        post_corners_0 = extract_zeichnung_corners(gm0_rb, rb_vb_rows, rb_idx)
        post_corners_1 = extract_zeichnung_corners(gm1_rb, rb_vb_rows, rb_idx) if gm1_rb else []

        corners_verified = 0
        assert len(pre_corners_0) == len(post_corners_0)
        for a, b in zip(pre_corners_0, post_corners_0):
            assert a.shape == b.shape and np.array_equal(a, b), f"BITWISE MISMATCH in {fn} lod0!"
            corners_verified += a.shape[0]
        assert len(pre_corners_1) == len(post_corners_1)
        for a, b in zip(pre_corners_1, post_corners_1):
            assert a.shape == b.shape and np.array_equal(a, b), f"BITWISE MISMATCH in {fn} lod1!"
            corners_verified += a.shape[0]

        new_bytes = sum(len(b) for b in new_vb_bytes) + len(b_ib)
        saved_bytes = orig_bytes - new_bytes
        rec = {
            "model": fn,
            "orig_bytes": orig_bytes,
            "new_bytes": new_bytes,
            "saved_bytes": saved_bytes,
            "saved_mib": round(saved_bytes / (1024 * 1024), 3),
            "orig_verts": int(old_vb_rows[0].shape[0]),
            "new_verts": int(rb_vb_rows[0].shape[0]),
            "draws_lod0": len(gm0_rb.teilnetze),
            "draws_lod1": len(gm1_rb.teilnetze) if gm1_rb else 0,
            "corners_bitwise_verified": corners_verified,
            "bitwise_exact": True,
        }
        reports.append(rec)
        print(f"  [OK] {fn}: {orig_bytes/(1024*1024):.2f} -> {new_bytes/(1024*1024):.2f} MiB (saved {saved_bytes/(1024*1024):.2f} MiB, verts {rec['orig_verts']}->{rec['new_verts']}, {corners_verified} corners 100.000% bitwise exact!)")

    tot_saved = sum(r["saved_bytes"] for r in reports)
    print(f"  [OK] Top-3 pilot total lossless geometry buffer saved: {tot_saved/(1024*1024):.2f} MiB ({tot_saved} bytes), 0 mismatches!")
    return reports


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
    print(f"\nISOLATED R26 CANDIDATE PACKAGED (Live ERP untouched!):")
    print(f"  ERP: {OUT_ERP} ({OUT_ERP.stat().st_size/(1024*1024):.2f} MiB) SHA256={e_h}")
    print(f"  ZIP: {OUT_ZIP} ({OUT_ZIP.stat().st_size/(1024*1024):.2f} MiB) SHA256={z_h}")
    return e_h, z_h


def main():
    print(f"Opening Codex-verified isolated r25 ERP (read-only source): {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)

    pav_stats = fix_pavilion_132_per_slot_wash_r26(ar)
    qilou_cnt, qilou_stats = apply_2d_lateral_qilou_wash_r26(ar)
    outer_reports = apply_outer_commercial_streetfronts_pilot_r26(ar)
    garage_report = apply_2team_garage_texture_reuse_pilot_r26(ar)
    geom_reports = apply_top3_lossless_geometry_compaction_pilot_r26(ar)

    if OUT_ERP.exists():
        OUT_ERP.unlink()
    print(f"\nWriting ISOLATED r26 candidate ERP: {OUT_ERP} ...")
    ar.write(OUT_ERP)
    print(f"  Written! resources={len(ar.resources)}")
    e_h, z_h = package_isolated_zip()

    summary = {
        "build": VER_STR,
        "base_r25_sha256": "bc0f03402b636f3781a67397a0f35aa7f1398eb20bcbaa99896ebea9ff69415c",
        "erp_path": str(OUT_ERP),
        "erp_sha256": e_h,
        "erp_size_mib": round(OUT_ERP.stat().st_size / (1024 * 1024), 2),
        "resources": len(ar.resources),
        "zip_path": str(OUT_ZIP),
        "zip_sha256": z_h,
        "pavilion_132_per_slot": pav_stats,
        "xiaogongyuan_2d_qilou_count": qilou_cnt,
        "xiaogongyuan_2d_qilou_samples": qilou_stats,
        "outer_commercial_pilot": outer_reports,
        "garage_2team_pilot": garage_report,
        "geometry_top3_lossless_pilot": geom_reports,
    }
    (EVIDENCE_DIR / "agy_r26_build_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved build summary -> agy_r26_build_summary.json")


if __name__ == "__main__":
    main()
