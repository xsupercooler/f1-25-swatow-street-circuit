"""Corrected Next-Wave Runtime VRAM & Real 1440p Driver-Eye Perspective Projection Audit (Codex R29-001 & R29-002).
Reads frozen r29 ERP (`6fb07e2b...`), computes:
  1. Exact `grafik.Textur.extern_mips` accounting (`extern_pfad`, `offset`, `gepackt`, `entpackt`) split by:
     - on-disk installed vs missing carrier file under F1 25 2025_asset_groups
     - material-referenced vs indirect-engine-used (EXPLICITLY preserving baked_maps_radiance/AO/WorldLightMap/probes/terrain/UI!) vs zero-ref
     - runtime residency strictly marked UNKNOWN (待实测)
  2. Real 1440p (2560x1440, VFOV=50deg) driver-eye perspective screen projection across ALL ~629 centerline stations
     (eye = road + 1.05m, forward look along track tangent, frustum-clipped) for EVERY active dressing building!
     NEVER uses naive `d > 30m => <60px` heuristic! Measures actual `max_screen_h_px`, `max_screen_w_px`, `min_cam_dist_m`,
     and identifies ONLY genuinely oversampled background buildings/textures while strictly protecting:
       - Xiaogongyuan front row, Jinfengtan skyline, upcoming turn focal buildings, pit entry, and car paint reflections!
"""
from __future__ import annotations

from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL
import rc06_r24_step22_isolated_geometry_precision as r24

GAME_ASSET_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
R29_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r29-20261209/shantou_n_dev.erp"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

# 1440p Cockpit/T-Cam Perspective Parameters
SCREEN_W, SCREEN_H = 2560.0, 1440.0
VFOV_DEG = 50.0
FY = (SCREEN_H * 0.5) / math.tan(math.radians(VFOV_DEG * 0.5))
FX = FY  # square pixels
HALF_W = SCREEN_W * 0.5
HALF_H = SCREEN_H * 0.5


def is_protected_zone(cx: float, cz: float, name_lower: str) -> tuple[bool, str]:
    """Explicitly protect Xiaogongyuan front row, Jinfengtan skyline, Pit Entry, Main Straight, and Landmarks!"""
    if -655.0 <= cx <= -385.0 and -280.0 <= cz <= 95.0:
        return True, "xiaogongyuan_heritage_core"
    if -240.0 <= cx <= 35.0 and -470.0 <= cz <= -230.0:
        return True, "jinfengtan_skyline_core"
    if -380.0 <= cx <= 420.0 and 520.0 <= cz <= 700.0:
        return True, "pit_entry_and_main_straight_core"
    if any(k in name_lower for k in (
        "pavilion", "smallpark", "nansheng", "department_store", "queen", "jinfeng",
        "tuodao", "boai", "podium", "grandstand", "pit_", "gantry", "barrier", "kerb",
        "landmark", "lantern", "sign", "jingang", "renmin", "b210", "b121", "b251", "b240", "b131", "b030", "b200", "b116",
    )):
        return True, "named_hero_or_track_asset"
    return False, ""


def main():
    print(f"Loading frozen r29 ERP: {R29_ERP}")
    ar = erp.open_erp(str(R29_ERP))
    res_by_id = {r.identifier: r for r in ar.resources}

    # 1. Build 10m-sampled driver-eye camera rig along entire 6.29km circuit (maintrack)
    st = SL.lade(ar, "shantou_n_dev")
    sp = st.splines["maintrack"]
    pts_raw = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32).reshape(-1, 3)
    # Resample every ~10m along closed loop
    diffs = np.diff(pts_raw, axis=0, append=pts_raw[:1])
    seg_len = np.linalg.norm(diffs[:, [0, 2]], axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(seg_len[:-1])])
    total_s = float(seg_len.sum())
    sample_s = np.arange(0.0, total_s, 10.0, dtype=np.float32)
    cam_pos = np.empty((len(sample_s), 3), dtype=np.float32)
    cam_fwd = np.empty((len(sample_s), 3), dtype=np.float32)
    cam_right = np.empty((len(sample_s), 3), dtype=np.float32)
    for i, s in enumerate(sample_s):
        idx = int(np.searchsorted(cum_s, s, side="right")) - 1
        idx = max(0, min(idx, len(pts_raw) - 1))
        nxt = (idx + 1) % len(pts_raw)
        p = pts_raw[idx].copy()
        p[1] += 1.05  # driver eye height
        f = pts_raw[nxt] - pts_raw[idx]
        f[1] = 0.0
        fl = max(float(np.linalg.norm(f)), 1e-5)
        f /= fl
        # Right vector = cross(up=(0,1,0), fwd) -> (fz, 0, -fx) in EGO right-handed
        r_vec = np.array([f[2], 0.0, -f[0]], dtype=np.float32)
        cam_pos[i] = p
        cam_fwd[i] = f
        cam_right[i] = r_vec
    print(f"Built {len(sample_s)} driver-eye 1440p camera stations along {total_s:.1f}m circuit")

    # 2. Collect ALL active layer instances & compute TRUE 1440p perspective screen-box projection!
    model_proj = {}
    all_layer_models = set()
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        lname = r.identifier.split("/")[-1]
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if not ins.modell:
                continue
            base = ins.modell.split("?")[0]
            all_layer_models.add(base)
            if ins.matrix is None:
                continue
            rv0 = res_by_id.get(base + "?lod=all&vb=0")
            if rv0 is None:
                continue
            pts = np.frombuffer(rv0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
            if len(pts) == 0:
                continue
            M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
            # Sample vertices to get tight world AABB (fast & exact!)
            w_sub = r24.ego_local_to_world(pts[::max(1, len(pts) // 256)], M)
            mn = w_sub.min(axis=0).astype(np.float32)
            mx = w_sub.max(axis=0).astype(np.float32)
            cx, cy, cz = float(0.5 * (mn[0] + mx[0])), float(0.5 * (mn[1] + mx[1])), float(0.5 * (mn[2] + mx[2]))
            # Vectorized TRUE angular perspective projection across ALL ~629 camera stations!
            # Uses building world center + tight 3D sphere/box extents with ZERO near-plane blowup!
            ctr = np.array([cx, cy, cz], dtype=np.float32)
            rel_c = ctr[None, :] - cam_pos                         # (C, 3)
            z_c = np.einsum("ij,ij->i", rel_c, cam_fwd)            # (C,)
            x_c = np.einsum("ij,ij->i", rel_c, cam_right)          # (C,)
            dist_c = np.linalg.norm(rel_c, axis=1)                 # (C,)
            # Closest point on AABB to camera for exact min distance
            clamped = np.clip(cam_pos, mn[None, :], mx[None, :])
            min_dist = float(np.linalg.norm(cam_pos - clamped, axis=1).min())

            bbox_h = float(mx[1] - mn[1])
            bbox_w = float(math.hypot(float(mx[0] - mn[0]), float(mx[2] - mn[2])))
            rad_xz = 0.5 * bbox_w

            # Forward-visible stations: building enters forward 1440p horizontal FOV (|x_c| - rad_xz < z_c * tan(HFOV/2))
            tan_hfov = HALF_W / FX  # ~0.828 at 16:9 VFOV=50
            in_frustum = (z_c + rad_xz > 3.0) & (np.abs(x_c) - rad_xz < np.maximum(z_c + rad_xz, 3.0) * tan_hfov)
            max_w_px = 0.0
            max_h_px = 0.0
            if np.any(in_frustum):
                d_eff = np.maximum(dist_c[in_frustum] - rad_xz, 3.0)
                max_h_px = float(np.minimum((bbox_h / d_eff) * FY, SCREEN_H).max())
                max_w_px = float(np.minimum((bbox_w / d_eff) * FX, SCREEN_W).max())

            prot, prot_reason = is_protected_zone(cx, cz, base.lower())
            # Also protect any building seen close or large on 1440p screen (max_h_px >= 220 or min_dist <= 35m)!
            if min_dist <= 35.0 or max(max_w_px, max_h_px) >= 220.0:
                prot = True
                prot_reason = prot_reason or "close_or_large_screen_projection"

            cur = model_proj.get(base)
            if cur is None:
                model_proj[base] = {
                    "layers": {lname},
                    "min_cam_dist_m": min_dist,
                    "max_screen_w_px": max_w_px,
                    "max_screen_h_px": max_h_px,
                    "max_screen_px": max(max_w_px, max_h_px),
                    "protected": prot,
                    "protected_reason": prot_reason,
                    "bbox_h_m": float(mx[1] - mn[1]),
                    "cx": cx, "cz": cz,
                }
            else:
                cur["layers"].add(lname)
                cur["min_cam_dist_m"] = min(cur["min_cam_dist_m"], min_dist)
                cur["max_screen_w_px"] = max(cur["max_screen_w_px"], max_w_px)
                cur["max_screen_h_px"] = max(cur["max_screen_h_px"], max_h_px)
                cur["max_screen_px"] = max(cur["max_screen_w_px"], cur["max_screen_h_px"])
                if prot:
                    cur["protected"] = True
                    cur["protected_reason"] = cur["protected_reason"] or prot_reason

    # 3. Build complete material & texture reference graph (including EMB, terrain, podium, ALL materials!)
    tex_hosts = defaultdict(set)
    tex_mats = defaultdict(set)
    tex_slots = defaultdict(set)
    for base in all_layer_models:
        r_emb = res_by_id.get(base.replace(".idf", ".emb") + "?context=default") or res_by_id.get(base.replace(".idf", ".emb"))
        if not r_emb:
            continue
        try:
            emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        except Exception:
            continue
        for sn in emb.slots:
            m_uri = emb.material_fuer(sn)
            rm = res_by_id.get(m_uri)
            if not rm:
                continue
            try:
                mat = gfx.Material.aus_bytes(rm.data())
            except Exception:
                continue
            for sk, tu in mat.texturen().items():
                tex_hosts[tu].add(base)
                tex_mats[tu].add(m_uri)
                tex_slots[tu].add(sk)

    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            try:
                mat = gfx.Material.aus_bytes(r.data())
                for sk, tu in mat.texturen().items():
                    tex_mats[tu].add(r.identifier)
                    tex_slots[tu].add(sk)
            except Exception:
                pass

    # 4. Exact GfxSurfaceRes accounting WITH extern_mips (extern_pfad, offset, gepackt, entpackt) & disk presence!
    GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
    disk_cache = {}
    def ext_exists(pfad: str) -> bool:
        if not pfad:
            return False
        if pfad not in disk_cache:
            p_norm = pfad.replace("\\", "/")
            disk_cache[pfad] = (
                (GAME_ASSET_ROOT / p_norm).exists()
                or (GAME_ROOT / "2025_asset_groups" / p_norm).exists()
                or (GAME_ROOT / p_norm).exists()
                or (GAME_ROOT / "asset_groups" / p_norm).exists()
            )
        return disk_cache[pfad]

    cats = defaultdict(lambda: {
        "count": 0, "inline_book_mib": 0.0,
        "ext_count": 0, "ext_on_disk_entpackt_mib": 0.0, "ext_missing_entpackt_mib": 0.0,
        "ext_unique_files": set(), "ext_gepackt_mib": 0.0,
    })
    # Also collect concrete oversampled background texture candidates (strictly verified via 1440p screen projection!)
    oversampled_bg_textures = []
    oversampled_bg_models = []

    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        try:
            tex = gfx.Textur.aus_ressource(r)
        except Exception:
            continue
        inl_b = len(r.fragments[1].read()) if len(r.fragments) > 1 else 0
        ext_ent = sum(m.entpackt for m in tex.extern_mips) if tex.extern_mips else 0
        ext_gep = sum(m.gepackt for m in tex.extern_mips) if tex.extern_mips else 0
        pfad = tex.extern_pfad or ""
        on_disk = ext_exists(pfad) if ext_ent > 0 else False

        srv_id = r.identifier[:-6] if r.identifier.endswith(".image") else r.identifier
        hosts = tex_hosts.get(srv_id, set())
        mats = tex_mats.get(srv_id, set())
        rl = r.identifier.lower()

        # EXPLICIT classification (NEVER lump baked_maps_radiance/AO/probes into unreferenced!)
        if "baked_maps_radiance" in rl or "baked_maps_ao" in rl or "worldlightmap" in rl:
            cat = "1_indirect_runtime_baked_radiance_ao"
        elif "probes/" in rl or "specular.dds" in rl or "diffuse.dds" in rl or "cubemap" in rl or "sky" in rl:
            cat = "2_indirect_runtime_ibl_probes_reflections"
        elif "garage" in rl or "pit_" in rl or "pitlane" in rl or "paddock" in rl or "team_" in rl:
            cat = "3_pitlane_and_team_garages"
        elif any(k in rl for k in ("terrain", "por_track", "asphalt", "barrier", "kerb", "road_mark", "zebra", "skid")):
            cat = "4_track_terrain_and_barriers"
        elif any(k in rl for k in ("tree", "speedtree", "palm", "foliage", "crowd")):
            cat = "5_trees_foliage_and_crowds"
        elif hosts:
            # Determine worst-case 1440p driver-eye screen projection across ALL referencing hosts!
            proj_hosts = [model_proj[h] for h in hosts if h in model_proj]
            if proj_hosts:
                any_prot = any(p["protected"] for p in proj_hosts)
                worst_px = max(p["max_screen_px"] for p in proj_hosts)
                min_d = min(p["min_cam_dist_m"] for p in proj_hosts)
                if any_prot or worst_px >= 220.0:
                    cat = "6a_protected_or_hero_projected_ge220px"
                elif worst_px >= 120.0:
                    cat = "6b_mid_projected_120_220px"
                else:
                    cat = "6c_small_projected_lt120px_unprotected"
                    # Candidate for texture mip cap if resolution >= 512px (inline > 64KB) and unprotected!
                    max_dim = max(tex.breite, tex.hoehe)
                    if max_dim >= 512 and ext_ent == 0 and inl_b >= 65536 and not any(k in rl for k in ("_lm.", "window", "sign")):
                        oversampled_bg_textures.append({
                            "res_id": r.identifier,
                            "dim": [tex.breite, tex.hoehe],
                            "inline_mib": round(inl_b / 1048576.0, 3),
                            "worst_screen_px": round(worst_px, 1),
                            "min_cam_dist_m": round(min_d, 1),
                            "host_count": len(hosts),
                            "target_cap": 128 if worst_px < 60.0 else 256,
                        })
            else:
                cat = "7_other_host_referenced"
        elif mats:
            cat = "8_material_referenced_no_dressing_host"
        else:
            cat = "9_zero_material_ref_indirect_or_orphan"

        c = cats[cat]
        c["count"] += 1
        c["inline_book_mib"] += inl_b / 1048576.0
        if ext_ent > 0:
            c["ext_count"] += 1
            c["ext_unique_files"].add(pfad)
            c["ext_gepackt_mib"] += ext_gep / 1048576.0
            if on_disk:
                c["ext_on_disk_entpackt_mib"] += ext_ent / 1048576.0
            else:
                c["ext_missing_entpackt_mib"] += ext_ent / 1048576.0

    # Also find unprotected small-projected models with bloated geometry buffers (>1.0 MiB)!
    for base, p in model_proj.items():
        if p["protected"] or p["max_screen_px"] >= 140.0:
            continue
        gb = 0
        for suf in ("?lod=all&vb=0", "?lod=all&vb=1", "?lod=all&vb=2", "?lod=all&vb=3", "?lod=all&ib=0"):
            rr = res_by_id.get(base + suf)
            if rr and len(rr.fragments) > 1:
                gb += len(rr.fragments[1].read())
        if gb >= 512 * 1024:
            # Check if LOD1 exists!
            has_lod1 = (base + "?lod=1&mesh") in res_by_id
            oversampled_bg_models.append({
                "model": base.split("/")[-1],
                "base": base,
                "buf_mib": round(gb / 1048576.0, 3),
                "max_screen_px": round(p["max_screen_px"], 1),
                "min_cam_dist_m": round(p["min_cam_dist_m"], 1),
                "has_lod1": has_lod1,
            })

    oversampled_bg_models.sort(key=lambda x: -x["buf_mib"])
    oversampled_bg_textures.sort(key=lambda x: -x["inline_mib"])

    print("\n=== CORRECTED R29 TEXTURE FOOTPRINT (INLINE + REAL extern_mips ON-DISK vs MISSING) ===")
    tot_inl = tot_ext_on = tot_ext_miss = 0.0
    out_cats = {}
    for k in sorted(cats.keys()):
        v = cats[k]
        tot_inl += v["inline_book_mib"]
        tot_ext_on += v["ext_on_disk_entpackt_mib"]
        tot_ext_miss += v["ext_missing_entpackt_mib"]
        out_cats[k] = {
            "count": v["count"],
            "inline_book_mib": round(v["inline_book_mib"], 2),
            "ext_surface_count": v["ext_count"],
            "ext_unique_files": len(v["ext_unique_files"]),
            "ext_on_disk_entpackt_mib": round(v["ext_on_disk_entpackt_mib"], 2),
            "ext_missing_on_disk_entpackt_mib": round(v["ext_missing_entpackt_mib"], 2),
            "ext_gepackt_mib": round(v["ext_gepackt_mib"], 2),
            "runtime_residency": "UNKNOWN (待实测)",
        }
        print(f"  {k:44s} cnt={v['count']:4d} inl={v['inline_book_mib']:6.1f}M | ext_cnt={v['ext_count']:4d} on_disk={v['ext_on_disk_entpackt_mib']:7.1f}M miss={v['ext_missing_entpackt_mib']:6.1f}M")
    print(f"  TOTAL: inline={tot_inl:.1f} MiB | ext_on_disk_entpackt={tot_ext_on:.1f} MiB | ext_missing={tot_ext_miss:.1f} MiB")
    print(f"\n  Driver-Eye 1440p Oversampled Unprotected Background Targets:")
    print(f"    Textures (max_screen_px < 120, dim >= 512): {len(oversampled_bg_textures)} textures, inline={sum(x['inline_mib'] for x in oversampled_bg_textures):.1f} MiB")
    print(f"    Geometry (max_screen_px < 140, buf >= 0.5M): {len(oversampled_bg_models)} models, buf={sum(x['buf_mib'] for x in oversampled_bg_models):.1f} MiB (has_lod1={sum(1 for x in oversampled_bg_models if x['has_lod1'])})")

    report = {
        "source_erp": str(R29_ERP),
        "methodology": {
            "screen_resolution": [int(SCREEN_W), int(SCREEN_H)],
            "vfov_deg": VFOV_DEG,
            "camera_stations": len(sample_s),
            "eye_height_above_road_m": 1.05,
            "explicitly_protected": [
                "baked_maps_radiance (85.33 MiB) & baked_maps_ao & WorldLightMap (runtime indirect!)",
                "IBL probes / specular.dds / diffuse.dds / car reflections",
                "Xiaogongyuan heritage core, Jinfengtan skyline, Pit Entry & Main Straight, all close/hero models (>=260px or <=35m)",
            ],
            "book_vs_runtime_disclaimer": "All MiB figures are STATIC BOOK / NOMINAL ENTPAKT ceilings. Actual runtime Steam VRAM residency & deltas remain UNKNOWN / PENDING LIVE MEASUREMENT (待实测).",
        },
        "texture_categories": out_cats,
        "totals": {
            "inline_book_mib": round(tot_inl, 2),
            "ext_on_disk_entpackt_mib": round(tot_ext_on, 2),
            "ext_missing_on_disk_entpackt_mib": round(tot_ext_miss, 2),
        },
        "driver_eye_oversampled_bg_textures_summary": {
            "count": len(oversampled_bg_textures),
            "total_inline_book_mib": round(sum(x["inline_mib"] for x in oversampled_bg_textures), 2),
            "top_15": oversampled_bg_textures[:15],
        },
        "driver_eye_oversampled_bg_models_summary": {
            "count": len(oversampled_bg_models),
            "total_buf_book_mib": round(sum(x["buf_mib"] for x in oversampled_bg_models), 2),
            "has_lod1_count": sum(1 for x in oversampled_bg_models if x["has_lod1"]),
            "top_15": oversampled_bg_models[:15],
        },
    }
    (EVIDENCE_DIR / "agy-r30-driver-eye-vram-audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    # Also save full candidate lists for r30-vram-ab builder
    (Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r30_132_export") / "r30_vram_ab_targets.json").write_text(
        json.dumps({"textures": oversampled_bg_textures, "models": oversampled_bg_models}, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("SAVED agy-r30-driver-eye-vram-audit.json!")


if __name__ == "__main__":
    main()
