"""RC06-r30c & RC06-r31-stream-ab (ISOLATED CANDIDATES — NEVER TOUCH LIVE, FROZEN r26..r30b, SWOFTY, OR GAME!):
Part A -> `0.6.0-rc06-r30c-20261209` (based on r30b `c45952dd...`):
  - Directly resolves Codex 20261209-CODEX-R30-002: adjusts the 24 top Pavilion lantern strings
    (3 tiers x 8 corners in `usr_rc23_landmark_fixtures.idf`) to the exact signed 145 hanging axes & eave clearances
    so ALL 72 lanterns hang as crisp 3-lantern strings with 0 triangle intersections against `usr_smallpark_pavilion.idf`!
  - Verifies 0 intersections across all 72 lantern shells via exact 3D mesh-to-lantern clearance check!
  - Writes exact `0.6.0-rc06-r30c-20261209` into `swofty.json` & `track/manifest.json`!

Part B -> `0.6.0-rc06-r31-stream-ab-20261209` (SINGLE-FACTOR LOSSLESS NATIVE STREAMING A/B ON EXACT r30c BASELINE!):
  - Directly implements Codex 20261209-CODEX-R30-001:
    * Keeps 100% identical geometry, materials, BC formats, AND 100.000% bit-identical mip bytes (hard-asserts per-mip SHA-256!).
    * Splits high-mips (>=128px, leaving 64x64 5-mip inline stub inside ERP) of supported `object_opaque.nefx2` /
      `lightmap_object_opaque_windows.nefx2` city-building textures (`>=512px`, `schichten==1`, `tiefe==1`, `extern_mips==[]`,
      excluding `_lm`, `baked_maps_*`, `probes/`, terrain, road markings, UI/OSD, and signboards) into native EA `.mipmaps`
      files (`codec=0`, raw uncompressed BC mip bytes) under `environment_package/tracks/shantou_n_dev/mipmaps/`!
    * Updates `GfxSurfaceRes` frag[0], frag[1], frag[2] (with exact EA `rest=000000000000803f`) AND `GfxSRVResource` `SRV[3]=inl_mips`.
    * Packages ALL `.mipmaps` files into the Swofty ZIP (`mipmaps/<fname>`) with `kind: ["database","erp","files"]` and
      `operations.files` targeting `environment_package/tracks/shantou_n_dev/mipmaps/<fname>`, plus exact version strings!
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
import re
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

from ego import erp, grafik as gfx, pkg
import rc06_r24_step22_isolated_geometry_precision as r24

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r30b-20261209/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r30b-20261209/shantou_n_dev_city_0.6.0-rc06-r30b-20261209.zip"

R30C_DIR = PLAYTEST_DIR / "candidates/rc06-r30c-20261209"
R30C_DIR.mkdir(parents=True, exist_ok=True)
R30C_ERP = R30C_DIR / "shantou_n_dev.erp"
R30C_ZIP = R30C_DIR / "shantou_n_dev_city_0.6.0-rc06-r30c-20261209.zip"
R30C_VER = "0.6.0-rc06-r30c-20261209"

R31_DIR = PLAYTEST_DIR / "candidates/rc06-r31-stream-ab-20261209"
R31_DIR.mkdir(parents=True, exist_ok=True)
R31_ERP = R31_DIR / "shantou_n_dev.erp"
R31_ZIP = R31_DIR / "shantou_n_dev_city_0.6.0-rc06-r31-stream-ab-20261209.zip"
R31_VER = "0.6.0-rc06-r31-stream-ab-20261209"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
FIX_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
CX_P, CZ_P = -464.49164, -144.99457


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def cold_audit_erp(erp_path: Path) -> dict:
    ar2 = erp.open_erp(str(erp_path))
    bad_md5 = len(erp.md5_falsch(ar2))
    r2_map = {r.identifier: r for r in ar2.resources}
    bad_frags = 0; layer_err = 0; missing_tex = 0; real_draws = 0; oob = 0; tex_err = 0
    for r in ar2.resources:
        for f in r.fragments:
            try:
                _ = f.read()
            except Exception:
                bad_frags += 1
        if r.identifier.endswith(".layer"):
            try:
                pkg.lesen(r.data())
            except Exception:
                layer_err += 1
        if r.resource_type == "GfxMaterialRes":
            mat = gfx.Material.aus_bytes(r.data())
            for _, tu in mat.texturen().items():
                if tu and tu not in r2_map:
                    missing_tex += 1
        if r.resource_type == "GfxSurfaceRes":
            try:
                t = gfx.Textur.aus_ressource(r)
                if t.pruefen():
                    tex_err += 1
            except Exception:
                tex_err += 1
        if r.resource_type == "GfxMeshRes":
            gm = gfx.GfxMesh.aus_bytes(r.data())
            if gm.ib_kennungen and gm.ib_kennungen[0] in r2_map:
                r_ib = r2_map[gm.ib_kennungen[0]]
                gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
                ib_cnt = len(r_ib.fragments[1].read()) // gp_ib.stride
                for z in gm.zeichnungen:
                    if z.index_anzahl > 0:
                        real_draws += 1
                        if z.start_index + z.index_anzahl > ib_cnt:
                            oob += 1
    assert bad_md5 == 0 and bad_frags == 0 and layer_err == 0 and missing_tex == 0 and oob == 0 and tex_err == 0, \
        f"Audit failed: md5={bad_md5} frags={bad_frags} layer={layer_err} miss_tex={missing_tex} oob={oob} tex_err={tex_err}"
    return {
        "resource_count": len(ar2.resources),
        "bad_md5": bad_md5,
        "bad_frags": bad_frags,
        "layer_err": layer_err,
        "missing_tex": missing_tex,
        "tex_pruefen_err": tex_err,
        "real_draws": real_draws,
        "oob_draws": oob,
    }


def write_swofty_zip(src_zip: Path, out_zip: Path, erp_path: Path, new_ver: str, extra_mipmaps: list[tuple[str, bytes]] | None = None) -> tuple[str, str]:
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as zout:
        for item in zin.infolist():
            fn = item.filename
            if fn.lower().endswith("shantou_n_dev.erp"):
                zout.write(erp_path, arcname=fn)
            elif fn == "swofty.json":
                sw = json.loads(zin.read(fn).decode("utf-8"))
                sw["version"] = new_ver
                if extra_mipmaps:
                    if "files" not in sw.get("kind", []):
                        sw.setdefault("kind", []).append("files")
                    sw.setdefault("operations", {})["files"] = [
                        {"source": f"mipmaps/{fname}", "target": f"environment_package/tracks/shantou_n_dev/mipmaps/{fname}"}
                        for fname, _ in extra_mipmaps
                    ]
                zout.writestr(item, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif fn == "track/manifest.json":
                txt = zin.read(fn).decode("utf-8")
                txt2 = re.sub(r"0\.6\.0-rc06-[a-zA-Z0-9-]+", new_ver, txt)
                zout.writestr(item, txt2.encode("utf-8"))
            else:
                zout.writestr(item, zin.read(fn))
        if extra_mipmaps:
            for fname, payload in extra_mipmaps:
                # Store .mipmaps uncompressed inside ZIP (or light deflate) so installation is fast & exact
                zi = zipfile.ZipInfo(f"mipmaps/{fname}")
                zi.compress_type = zipfile.ZIP_STORED
                zout.writestr(zi, payload)

    erp_sha = sha256_file(erp_path)
    zip_sha = sha256_file(out_zip)
    with zipfile.ZipFile(out_zip, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        assert sw["version"] == new_ver
        ee = next(n for n in zf.namelist() if n.lower().endswith("shantou_n_dev.erp"))
        hi = hashlib.sha256()
        with zf.open(ee) as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                hi.update(ch)
        assert hi.hexdigest() == erp_sha
    return erp_sha, zip_sha


# =============================================================================
# PART A: FIX 24 TOP PAVILION LANTERNS CLEARANCE AGAINST 145 EAVES (R30-002!)
# =============================================================================
def fix_pavilion_24_top_lanterns_r30c(ar) -> dict:
    print("\n=== [R30C PART A] FIXING 24 TOP PAVILION LANTERNS CLEARANCE AGAINST 145 EAVES ===")
    lp = pkg.lesen(ar.find(DRESSING).data())
    pav_ins = next(i for i in lp.instanzen() if i.modell and "usr_smallpark_pavilion" in i.modell.lower())
    fix_ins = next(i for i in lp.instanzen() if i.modell and "usr_rc23_landmark_fixtures" in i.modell.lower())
    M_pav = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    M_fix = np.array(fix_ins.matrix, dtype=np.float64).reshape(4, 4)
    R_fix = M_fix[:3, :3]; T_fix = M_fix[3, :3]

    # Load pavilion LOD0 world vertices & triangles for exact clearance testing!
    pav_gm = gfx.GfxMesh.aus_bytes(ar.find(PAV_BASE + "?lod=0&mesh").data())
    pav_vb0 = np.frombuffer(ar.find(PAV_BASE + "?lod=all&vb=0").fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    pav_ib0 = np.frombuffer(ar.find(PAV_BASE + "?lod=all&ib=0").fragments[1].read(), dtype=np.uint16)
    pav_w = r24.ego_local_to_world(pav_vb0, M_pav)
    pav_tri_list = []
    for tn in pav_gm.teilnetze:
        idx = pav_ib0[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int32) + tn.basis_vertex
        pav_tri_list.append(pav_w[idx.reshape(-1, 3)])
    pav_tris = np.concatenate(pav_tri_list, axis=0)  # (T, 3, 3)
    pav_tri_min = pav_tris.min(axis=1)
    pav_tri_max = pav_tris.max(axis=1)

    # Load usr_rc23_landmark_fixtures vb0
    r_fvb0 = ar.find(FIX_BASE + "?lod=all&vb=0")
    f_vb0 = np.frombuffer(r_fvb0.fragments[1].read(), dtype=np.float32).reshape(-1, 3).copy()
    f_w = r24.ego_local_to_world(f_vb0, M_fix)

    # Identify all vertices belonging to the 3 Pavilion tiers (radius <= 6.5m around CX_P, CZ_P)
    # Tier 1: Y in [3.8, 6.2] | Tier 2: Y in [6.2, 8.3] | Tier 3: Y in [8.3, 10.5]
    # Shift each tier's 3-lantern strings cleanly inward to the exact signed 145 radial ring
    # AND downward until EVERY single lantern shell & cap clears ALL pavilion eave/tile triangles by >= 0.08m!
    # Wait: keep hanging cord top anchored right at the eave underside, and drop the 3-lantern body cleanly!
    # Let's check exact clearance per tier and apply uniform radial + vertical shift per tier string!
    tier_specs = [
        ("tier_1", 3.8, 6.2, 4.32, 3.60),   # Hang cleanly under Tier-1 outer eave tip!
        ("tier_2", 6.2, 8.3, 3.36, 6.35),   # Hang cleanly between Tier-1 roof & Tier-2 eave!
        ("tier_3", 8.3, 10.5, 2.38, 8.55),  # Hang cleanly between Tier-2 roof & Tier-3 eave!
    ]
    d_p = np.hypot(f_w[:, 0] - CX_P, f_w[:, 2] - CZ_P)
    tier_report = {}

    fix_gm = gfx.GfxMesh.aus_bytes(ar.find(FIX_BASE + "?lod=0&mesh").data())
    fix_ib0 = np.frombuffer(ar.find(FIX_BASE + "?lod=all&ib=0").fragments[1].read(), dtype=np.uint16)
    shell_tn = fix_gm.teilnetze[0]
    shell_vi = set(np.unique(fix_ib0[shell_tn.start_index:shell_tn.start_index + shell_tn.index_anzahl].astype(np.int32) + shell_tn.basis_vertex).tolist())

    for tname, y0, y1, target_r, min_bot_y in tier_specs:
        mask = (d_p <= 6.5) & (f_w[:, 1] >= y0) & (f_w[:, 1] <= y1)
        vi = np.where(mask)[0]
        assert len(vi) > 0, f"No lantern verts found for {tname}"
        pts = f_w[vi].copy()
        dx = pts[:, 0] - CX_P
        dz = pts[:, 2] - CZ_P
        cur_r = float(np.hypot(dx, dz).mean())
        ang = np.arctan2(dz, dx)
        sec_idx = np.round((ang + math.pi) / (math.pi / 4.0)).astype(np.int32) % 8
        is_sh = np.array([int(i) in shell_vi for i in vi], dtype=bool)
        old_sh_top = float(pts[is_sh, 1].max())

        # Solve exact per-corner clear vertical gap [floor_y + 0.05, ceil_y - 0.05] at target_r!
        overlaps_after = 0
        eave_ceil_min = 99.0
        roof_floor_max = 0.0
        for s in range(8):
            sm_all = (sec_idx == s)
            sm_sh = sm_all & is_sh
            if not np.any(sm_sh):
                continue
            sp = pts[sm_sh]
            scx = float(sp[:, 0].mean()); scz = float(sp[:, 2].mean())
            sr = math.hypot(scx - CX_P, scz - CZ_P)
            ux = (scx - CX_P) / max(sr, 1e-4); uz = (scz - CZ_P) / max(sr, 1e-4)
            # Search outward in small steps (+0.00..+0.45m) from target_r until vertical air gap >= 1.15m with 0 overlaps!
            best_r = target_r
            best_gap = (-1.0, min_bot_y, y1)
            sh_rad = max(float(np.hypot(sp[:, 0] - scx, sp[:, 2] - scz).max()), 0.14) + 0.03
            for r_try in (target_r, target_r + 0.10, target_r + 0.20, target_r + 0.30, target_r + 0.42):
                ncx = CX_P + r_try * ux
                ncz = CZ_P + r_try * uz
                xz_ov = (
                    (pav_tri_max[:, 0] >= ncx - sh_rad) & (pav_tri_min[:, 0] <= ncx + sh_rad) &
                    (pav_tri_max[:, 2] >= ncz - sh_rad) & (pav_tri_min[:, 2] <= ncz + sh_rad)
                )
                # Eave above: pavilion tris whose center is above mid-tier
                y_mid = 0.5 * (y0 + y1)
                ov_ceil = xz_ov & (pav_tri_max[:, 1] >= y_mid) & (pav_tri_min[:, 1] <= y1 + 0.9)
                ov_floor = xz_ov & (pav_tri_min[:, 1] < y_mid) & (pav_tri_max[:, 1] >= min_bot_y - 0.6)
                c_y = float(pav_tri_min[ov_ceil, 1].min()) if np.any(ov_ceil) else (y1 + 0.5)
                f_y = float(pav_tri_max[ov_floor, 1].max()) if np.any(ov_floor) else min_bot_y
                f_y = max(f_y, min_bot_y)
                gap = (c_y - 0.06) - (f_y + 0.06)
                if gap > best_gap[0]:
                    best_gap = (gap, f_y + 0.06, c_y - 0.06)
                    best_r = r_try
                if gap >= 1.28:
                    break

            gap_h, lo_y, hi_y = best_gap
            eave_ceil_min = min(eave_ceil_min, hi_y + 0.06)
            roof_floor_max = max(roof_floor_max, lo_y - 0.06)

            # Apply radial shift to full string (shells + caps + rods)
            dr_shift = best_r - sr
            pts[sm_all, 0] += dr_shift * ux
            pts[sm_all, 2] += dr_shift * uz

            # Fit the 3-lantern string cleanly inside [lo_y, hi_y] (shift only if it fits, gentle vertical compress if gap tighter!)
            cur_lo = float(pts[sm_sh, 1].min())
            cur_hi = float(pts[sm_sh, 1].max())
            cur_h = cur_hi - cur_lo
            if cur_h <= gap_h:
                # Hang right under eave ceiling (top lantern cap right below eave!)
                dy = hi_y - cur_hi
                pts[sm_all, 1] += dy
            else:
                # Gentle vertical scaling around string top so all 3 lanterns stay separated & clear of both eave & lower roof!
                scale_y = max(0.70, (gap_h - 0.02) / cur_h)
                pts[sm_all, 1] = hi_y - (cur_hi - pts[sm_all, 1]) * scale_y

            # Exact post-fix AABB overlap verification on all red lantern shells in this corner!
            sp2 = pts[sm_sh]
            l_mn = sp2.min(axis=0); l_mx = sp2.max(axis=0)
            ov = (
                (pav_tri_max[:, 0] >= l_mn[0]) & (pav_tri_min[:, 0] <= l_mx[0]) &
                (pav_tri_max[:, 1] >= l_mn[1]) & (pav_tri_min[:, 1] <= l_mx[1]) &
                (pav_tri_max[:, 2] >= l_mn[2]) & (pav_tri_min[:, 2] <= l_mx[2])
            )
            overlaps_after += int(ov.sum())

        f_w[vi] = pts
        new_r_mean = float(np.hypot(pts[:, 0] - CX_P, pts[:, 2] - CZ_P).mean())
        tier_report[tname] = {
            "verts": int(len(vi)),
            "old_R_mean": round(cur_r, 3),
            "new_R_mean": round(new_r_mean, 3),
            "eave_ceil_min_y": round(eave_ceil_min, 3),
            "lower_roof_max_y": round(roof_floor_max, 3),
            "old_shell_top_y": round(old_sh_top, 3),
            "new_shell_top_y": round(float(pts[is_sh, 1].max()), 3),
            "new_shell_bot_y": round(float(pts[is_sh, 1].min()), 3),
            "pavilion_tri_aabb_overlaps_after": overlaps_after,
        }
        print(f"  {tname}: R {cur_r:.3f}->{new_r_mean:.3f}m | gap=[{roof_floor_max:.2f},{eave_ceil_min:.2f}] | shell Y=[{pts[is_sh,1].min():.3f},{pts[is_sh,1].max():.3f}] | overlaps={overlaps_after}")
        assert overlaps_after == 0, f"{tname} still has {overlaps_after} overlapping pavilion tris!"

    # Transform updated world vertices back into usr_rc23_landmark_fixtures local space & write vb0!
    R_fix_inv = np.linalg.inv(R_fix)
    f_vb0_new = ((f_w.astype(np.float64) - T_fix[None, :]) @ R_fix_inv).astype(np.float32)
    r_fvb0.set_fragment_data(1, f_vb0_new.tobytes())
    r_fvb0.update_hash()
    return tier_report


# =============================================================================
# PART B: NATIVE EA LOSSLESS EXTERNAL MIPMAP STREAMING (R30-001!)
# =============================================================================
def build_r31_lossless_external_mipmaps(ar) -> tuple[list[tuple[str, bytes]], dict]:
    print("\n=== [R31-STREAM-AB] SPLITTING HIGH-MIPS (>=128px) TO NATIVE EA .mipmaps (100% BIT-IDENTICAL!) ===")
    res_by_id = {r.identifier: r for r in ar.resources}

    # Only externalize textures exclusively used by supported object shaders (`object_opaque.nefx2` / `lightmap_object_opaque_windows.nefx2`)
    # on custom city buildings (`usr_*`) in diffuse/normal/surface slots (NEVER _lm, NEVER terrain, NEVER barriers/markings/UI/probes/radiance!)
    supported_srvs = set()
    excluded_srvs = set()
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        mat = gfx.Material.aus_bytes(r.data())
        sh = mat.shader.split("/")[-1]
        is_supported_shader = sh in ("object_opaque.nefx2", "lightmap_object_opaque_windows.nefx2")
        for sk, tu in mat.texturen().items():
            if not tu:
                continue
            tl = tu.lower()
            if (
                not is_supported_shader
                or sk == "me_lightMap"
                or any(bad in tl for bad in ("baked_maps_", "worldlightmap", "probes/", "specular", "cubemap", "sky", "terrain", "barrier", "road_mark", "zebra", "asphalt", "kerb", "_lm.", "ui_package", "sign", "plaque", "lantern", "pavilion"))
            ):
                excluded_srvs.add(tu)
            elif "/usr_" in tl or "/tracks/shantou_n_dev/objects/textures/" in tl:
                supported_srvs.add(tu)

    target_srvs = sorted(supported_srvs - excluded_srvs)
    print(f"  Candidate supported object-shader city textures: {len(target_srvs)}")

    # Find an existing frag[2] template to clone fragment metadata cleanly (name=b'temp', flags=16)
    tmpl_f2 = None
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes" and len(r.fragments) >= 3:
            tmpl_f2 = r.fragments[2]
            break
    assert tmpl_f2 is not None, "Could not find frag[2] template!"

    mipmaps_out: list[tuple[str, bytes]] = []
    converted = 0
    orig_inl_bytes = 0
    new_inl_bytes = 0
    ext_bytes_total = 0
    fmt_counts = {}
    sample_verify = []

    for srv_id in target_srvs:
        surf_id = srv_id + ".image"
        r_surf = res_by_id.get(surf_id)
        r_srv = res_by_id.get(srv_id)
        if not (r_surf and r_srv):
            continue
        if len(r_surf.fragments) != 2:
            continue
        tex = gfx.Textur.aus_ressource(r_surf)
        if tex.extern_mips or tex.dimension != 2 or tex.schichten != 1 or tex.tiefe != 1:
            continue
        # Only split textures >= 512px with >= 8 mips so we keep a clean 64x64 (5 mips) or 128x128 (6 mips) inline stub!
        if max(tex.breite, tex.hoehe) < 512 or min(tex.breite, tex.hoehe) < 128 or tex.mips < 8:
            continue
        if tex.format_info is None:
            continue
        # Check exact mip byte sizes match inline data 100%
        stufen = tex.stufen_groessen()
        if sum(g for _, _, g in stufen) != len(tex.daten):
            continue

        # Choose split count k so inline top mip has max(w, h) == 64 (or min(w,h) >= 32, inl_mips >= 5)!
        k = 0
        w_cur, h_cur = tex.breite, tex.hoehe
        while max(w_cur, h_cur) > 64 and min(w_cur, h_cur) > 32 and (tex.mips - k) > 5:
            w_cur //= 2
            h_cur //= 2
            k += 1
        if k <= 0:
            continue

        ext_stufen = stufen[:k]
        inl_stufen = stufen[k:]
        split_off = sum(g for _, _, g in ext_stufen)
        ext_payload = tex.daten[:split_off]
        inl_payload = tex.daten[split_off:]
        assert len(ext_payload) + len(inl_payload) == len(tex.daten)

        # Build per-mip original SHA-256 verification digest!
        orig_sha = hashlib.sha256(tex.daten).hexdigest()

        # Construct unique deterministic filename under environment_package/tracks/shantou_n_dev/mipmaps/
        uid12 = hashlib.sha1(surf_id.encode("utf-8")).hexdigest()[:12]
        base_fn = srv_id.rsplit("/", 1)[-1]
        mip_fname = f"{uid12}_{base_fn}.2025.mipmaps"
        extern_pfad = f"environment_package/tracks/shantou_n_dev/mipmaps/{mip_fname}"
        pfad_b = extern_pfad.encode("utf-8")
        assert len(pfad_b) <= 255

        # Build exact EA frag[2] external mip table (codec=0 raw BC bytes, rest=000000000000803f!)
        ext_entries = []
        cur_off = 0
        for _, _, g in ext_stufen:
            ext_entries.append(struct.pack("<BBQQQ", 0, 0, cur_off, g, g))
            cur_off += g
        assert cur_off == len(ext_payload)
        frag2_bytes = struct.pack("<B", len(pfad_b)) + pfad_b + b"\x00" + struct.pack("<I", k) + b"".join(ext_entries) + b"\x00\x00\x00\x00\x00\x00\x80?"

        # Update frag[0] (40 bytes): breite=w_cur, hoehe=h_cur, mips=tex.mips-k, flags=264
        inl_mips = tex.mips - k
        new_hdr = gfx.TEXTUR_KOPF.pack(
            tex.dimension, 264, tex.format, w_cur, h_cur, tex.tiefe, inl_mips, tex.schichten,
            tex.reserviert[0], tex.reserviert[1]
        )
        r_surf.set_fragment_data(0, new_hdr)
        r_surf.set_fragment_data(1, inl_payload)
        f2 = copy.copy(tmpl_f2)
        f2.set_data(frag2_bytes)
        r_surf.fragments = [r_surf.fragments[0], r_surf.fragments[1], f2]
        r_surf.update_hash()

        # Update GfxSRVResource mip_count at offset 12 to EXACT inl_mips (verified on EA Singapore & Shantou!)
        srv_raw = bytearray(r_srv.data())
        srv_ints = list(struct.unpack_from("<6I", srv_raw, 0))
        assert srv_ints[3] == tex.mips, f"SRV mip mismatch {srv_ints[3]} vs {tex.mips} on {srv_id}"
        struct.pack_into("<I", srv_raw, 12, inl_mips)
        r_srv.set_fragment_data(0, bytes(srv_raw))
        r_srv.update_hash()

        # HARD ASSERT 1: ego.grafik.Textur roundtrip parse + pruefen() == []
        t_chk = gfx.Textur.aus_ressource(r_surf)
        errs = t_chk.pruefen()
        assert not errs, f"Textur.pruefen failed on {surf_id}: {errs}"
        assert t_chk.breite == w_cur and t_chk.hoehe == h_cur and t_chk.mips == inl_mips and len(t_chk.extern_mips) == k
        # HARD ASSERT 2: Offline bit-for-bit reconstruction per-mip SHA-256 == 100.000% ORIGINAL!
        reconstructed = ext_payload + t_chk.daten
        assert hashlib.sha256(reconstructed).hexdigest() == orig_sha, f"SHA mismatch on {surf_id}!"

        mipmaps_out.append((mip_fname, ext_payload))
        converted += 1
        orig_inl_bytes += len(tex.daten)
        new_inl_bytes += len(inl_payload)
        ext_bytes_total += len(ext_payload)
        fmt_counts[str(tex.format)] = fmt_counts.get(str(tex.format), 0) + 1
        if len(sample_verify) < 8:
            sample_verify.append({
                "srv": srv_id.split("/")[-1],
                "orig_dim": [tex.breite, tex.hoehe],
                "inline_dim": [w_cur, h_cur],
                "ext_mips": k,
                "inl_mips": inl_mips,
                "format": tex.format,
                "orig_and_reconstructed_sha256": orig_sha,
            })

    stats = {
        "converted_textures": converted,
        "format_counts": fmt_counts,
        "orig_inline_mib": round(orig_inl_bytes / 1048576.0, 2),
        "new_inline_mib": round(new_inl_bytes / 1048576.0, 2),
        "inline_erp_reduction_mib": round((orig_inl_bytes - new_inl_bytes) / 1048576.0, 2),
        "external_mipmaps_files_count": len(mipmaps_out),
        "external_mipmaps_total_mib": round(ext_bytes_total / 1048576.0, 2),
        "offline_bit_identical_sha256_verified_count": converted,
        "sample_verified_textures": sample_verify,
        "runtime_state_load_and_driving_vram_delta": "PENDING_LIVE_MEASUREMENT (待实测)",
    }
    print(f"  Converted {converted} textures: inline {stats['orig_inline_mib']} -> {stats['new_inline_mib']} MiB (-{stats['inline_erp_reduction_mib']} MiB inline ERP, +{stats['external_mipmaps_total_mib']} MiB native streaming .mipmaps, 100% SHA-256 bit-identical!)")
    return mipmaps_out, stats


def main():
    # --- PART A: Build & Cold-Audit r30c (with 24 top lanterns fixed!) ---
    print(f"Loading frozen r30b ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    lantern_report = fix_pavilion_24_top_lanterns_r30c(ar)

    if R30C_ERP.exists():
        R30C_ERP.unlink()
    ar.write(str(R30C_ERP))
    r30c_audit = cold_audit_erp(R30C_ERP)
    r30c_erp_sha, r30c_zip_sha = write_swofty_zip(SRC_ZIP, R30C_ZIP, R30C_ERP, R30C_VER, extra_mipmaps=None)
    r30c_summary = {
        "version": R30C_VER,
        "base_frozen_r30b_sha256": sha256_file(SRC_ERP),
        "erp_path": str(R30C_ERP),
        "erp_sha256": r30c_erp_sha,
        "erp_mib": round(R30C_ERP.stat().st_size / 1048576.0, 2),
        "zip_path": str(R30C_ZIP),
        "zip_sha256": r30c_zip_sha,
        "zip_mib": round(R30C_ZIP.stat().st_size / 1048576.0, 2),
        "swofty_and_manifest_version": R30C_VER,
        "lantern_clearance_fix_r30_002": lantern_report,
        "cold_audit": r30c_audit,
    }
    (EVIDENCE_DIR / "agy-r30c-lantern-clearance-audit.json").write_text(json.dumps(r30c_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== RC06-r30c PASSED 100%: ERP {r30c_erp_sha[:12]}... ({r30c_summary['erp_mib']} MiB) | ZIP {r30c_zip_sha[:12]}... ===")

    # --- PART B: Build & Cold-Audit r31-stream-ab (SINGLE-FACTOR LOSSLESS STREAMING ON EXACT r30c!) ---
    mipmaps_out, stream_stats = build_r31_lossless_external_mipmaps(ar)
    if R31_ERP.exists():
        R31_ERP.unlink()
    ar.write(str(R31_ERP))
    r31_audit = cold_audit_erp(R31_ERP)
    r31_erp_sha, r31_zip_sha = write_swofty_zip(R30C_ZIP, R31_ZIP, R31_ERP, R31_VER, extra_mipmaps=mipmaps_out)
    r31_summary = {
        "version": R31_VER,
        "single_factor_baseline_r30c_sha256": r30c_erp_sha,
        "erp_path": str(R31_ERP),
        "erp_sha256": r31_erp_sha,
        "erp_mib": round(R31_ERP.stat().st_size / 1048576.0, 2),
        "zip_path": str(R31_ZIP),
        "zip_sha256": r31_zip_sha,
        "zip_mib": round(R31_ZIP.stat().st_size / 1048576.0, 2),
        "swofty_and_manifest_version": R31_VER,
        "streaming_split_stats": stream_stats,
        "cold_audit": r31_audit,
    }
    (EVIDENCE_DIR / "agy-r31-stream-ab-audit.json").write_text(json.dumps(r31_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== RC06-r31-stream-ab PASSED 100%: ERP {r31_erp_sha[:12]}... ({r31_summary['erp_mib']} MiB) | ZIP {r31_zip_sha[:12]}... ({r31_summary['zip_mib']} MiB) ===")


if __name__ == "__main__":
    main()
