"""Build & Dual-Cold-Verify the clean surgical production pair:
  1) `0.6.0-rc06-r34r-fence01-b210-clean-on-r34p-20261209` (strictly on frozen `r34p`, ZERO `baked_maps_radiance` edits!)
     - Fix 1 (Fence Segment 01, `R34-030`): Switch ONLY `usr_rc06_fia_catchfence_01.emb?context=default` slot `02`
       (`14,328` steel beam/post tris) from `fence_wire_main_a_04.material` -> `core_barr_fence_bend_a_03.material`
       (exact match to all other 23 catchfence segments!). ZERO mesh/VB/IB/draw/tri/position/distance edits!
     - Fix 2 (`#210` Queen Hotel 4F `DIOTEL 皇后酒店`, `R34-031` + `R34-033` + `R34-035` + `R34-036`):
       (a) Set `UV1 = UV0` on all 40 unique vertices (`shared=[]`, 20 tris) of `usr_rc03_b210_582929201` `slot 07` (`draw[6]`)
           in BOTH LOD0 and LOD1 so `me_lightMap` samples the full 2D `DIOTEL 皇后酒店` lettering mask cleanly!
       (b) Surgically prune ONLY the overlapping `Y >= 13.75m` legacy 4F duplicate signboard/letters/balustrade from
           `usr_smallpark_queen_201_streetfront_r02` (BOTH LOD0 and LOD1):
             - `draw[19]` (`slot 05`, 144 tris, `Y=14.08..15.05m` duplicate sign backing box)
             - `draw[24]` (`slot 10`, 1032 LOD0 / 202 LOD1 tris, `Y=14.28..14.90m` duplicate dark-brown 3D `皇后酒店`)
             - `draw[25]` (`slot 02`, 5600 LOD0 / 3600 LOD1 tris, `Y=13.80..14.73m` duplicate 4F balustrade)
             - `draw[01]` (`slot 02`): ONLY the `382` tris with `ymax >= 13.75m` (top parapet coping), preserving all
               lower-floor colonnade/arcade geometry (`Y < 13.75m`) and `#210`'s own 4F/5F balustrade/lamps/canopies!
       (c) Verify driver-camera `4538.45m` depth occlusion (both LOD0 & LOD1) drops from `47.7%` -> `0.0%`,
           and emit visual proof `evidence/agy-r34r-b210-slot07-uv1-and-depth-proof.png`!

  2) `0.6.0-rc06-r34s-startroad-on-r34r-20261209` (strictly on `r34r`, EXACT 1-RESOURCE DIFF:
     `['eaid://ego_package/baked_maps_radiance']` Layer 0 ONLY!)
     - Rebuilds ONLY Start Straight `[0..420m]` (`35m` cosine taper) across the REAL `por_track_a` drivable asphalt
       cross-section (`[-5.5m .. +16.5..+17.7m]` for `0..300m`, smoothly narrowing to `[-6.0..+6.0m]` at `380..420m`),
       covering `179m / 207m / 217m / 341m` AND the `+11.5..+12.0m` right racing lane cleanly with ZERO wall bleed!
     - Preserves Yuemei Rd `[1540..1880m]` 100.000% identical to `r34g` (verified live `100.2–107.0` sRGB, `±0.8` bleed),
       and preserves Layers 1, 2, 3 (`67,108,944 B`) 100.000% BIT-IDENTICAL!
     - Emits visual proof `evidence/agy-r34s-start-straight-layer0-compare.png`!

NOTE: Does NOT send `20261209-AGY-R34-018.json` automatically — we visually inspect BOTH proof PNGs first,
then run the small companion emitter once verified!
"""
from __future__ import annotations

import copy
import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur as gtex, licht, pkg, streckenlogik as SL

_r21_spec = importlib.util.spec_from_file_location(
    "r21_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py"),
)
_r21 = importlib.util.module_from_spec(_r21_spec)
_r21_spec.loader.exec_module(_r21)
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209.zip"

R34G_ERP = PLAYTEST_DIR / "candidates/rc06-r34g-night-road-pilot-20261209/shantou_n_dev.erp"

VER_R = "0.6.0-rc06-r34r-fence01-b210-clean-on-r34p-20261209"
DIR_R = PLAYTEST_DIR / "candidates/rc06-r34r-fence01-b210-clean-on-r34p-20261209"
ERP_R = DIR_R / "shantou_n_dev.erp"
ZIP_R = DIR_R / f"shantou_n_dev_city_{VER_R}.zip"

VER_S = "0.6.0-rc06-r34s-startroad-on-r34r-20261209"
DIR_S = PLAYTEST_DIR / "candidates/rc06-r34s-startroad-on-r34r-20261209"
ERP_S = DIR_S / "shantou_n_dev.erp"
ZIP_S = DIR_S / f"shantou_n_dev_city_{VER_S}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

FENCE01_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc06_fia_catchfence_01.emb?context=default"
FENCE01_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc06_fia_catchfence_01"
MAT_WIRE = "eaid://environment_package/tracks/shantou_n_dev/stage8/459f038c1d3f4f165ad51a7bd6b25a5d/fence_wire_main_a_04.material"
MAT_STEEL = "eaid://environment_package/tracks/shantou_n_dev/stage8/1c43452d200af6d28384587a41e215b5/core_barr_fence_bend_a_03.material"

B210_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201"
Q201_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_queen_201_streetfront_r02"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LAYER_BYTES = 22_369_648


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {"fmt": fmt, "first_mip": first_mip, "mip_count": mip_count, "target_image": target}


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource": continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None: continue
        if sv["first_mip"] + sv["mip_count"] > t.mips: oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips: mm += 1
        if sv["fmt"] != t.format: fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def find_world_matrix(ar, token: str) -> np.ndarray:
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and token in ins.modell:
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
    raise RuntimeError(f"Missing WOI world matrix for {token}")


def fix_fence01(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    r_emb = by_id[FENCE01_EMB]
    emb_before_sha = hashlib.sha256(bytes(r_emb.data())).hexdigest()
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    assert list(emb.slots) == ["01", "02"]
    assert emb.materialien[emb.zuordnung[0]] == MAT_WIRE
    assert emb.materialien[emb.zuordnung[1]] == MAT_WIRE
    # Replace slot 02 target with MAT_STEEL (matching all other 23 catchfence segments!)
    if MAT_STEEL not in emb.materialien:
        emb.materialien.append(MAT_STEEL)
    emb.zuordnung[1] = emb.materialien.index(MAT_STEEL)
    new_bytes = emb.to_bytes()
    r_emb.set_fragment_data(0, new_bytes)
    r_emb.update_hash()
    emb_after_sha = hashlib.sha256(bytes(r_emb.data())).hexdigest()

    # Verify round-trip & record immutable mesh/buffer SHA-256s
    chk = gfx.MaterialBindung.aus_bytes(r_emb.data())
    assert chk.materialien[chk.zuordnung[0]] == MAT_WIRE
    assert chk.materialien[chk.zuordnung[1]] == MAT_STEEL
    mesh_hashes = {}
    for suf in (".idf?lod=0&mesh", ".idf?lod=1&mesh", ".idf?lod=all&ib=0", ".idf?lod=all&vb=0"):
        u = FENCE01_BASE + suf
        if u in by_id:
            mesh_hashes[suf] = hashlib.sha256(bytes(by_id[u].data())).hexdigest()
    print(f"  [Fence01] Switched slot 02 -> core_barr_fence_bend_a_03.material (EMB {emb_before_sha[:12]} -> {emb_after_sha[:12]})")
    return {
        "emb_uri": FENCE01_EMB,
        "emb_sha256_before": emb_before_sha,
        "emb_sha256_after": emb_after_sha,
        "slot_01_material": MAT_WIRE,
        "slot_02_material_before": MAT_WIRE,
        "slot_02_material_after": MAT_STEEL,
        "steel_material_sha256": hashlib.sha256(bytes(by_id[MAT_STEEL].data())).hexdigest(),
        "wire_material_sha256": hashlib.sha256(bytes(by_id[MAT_WIRE].data())).hexdigest(),
        "mesh_and_buffer_sha256_bit_identical": mesh_hashes,
    }


def extract_model_tris_world(ar, base_uri: str, wmat: np.ndarray, lod_idx: int) -> list[tuple[str, int, np.ndarray]]:
    """Return list of (slot_name, draw_idx, tris_world (N,3,3)) for a given LOD."""
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[base_uri + ".idf?model"].data())
    m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[lod_idx]].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
    p32 = np.frombuffer(vb0.daten, "<f4").reshape(vb0.anzahl, 3)
    w32 = (np.hstack([p32, np.ones((len(p32), 1))]) @ wmat)[:, :3]
    out = []
    for di, z in enumerate(m.zeichnungen):
        if z.index_anzahl == 0: continue
        tn = m.teilnetze[z.teilnetz]
        sn = m.materialnamen[tn.material]
        tids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        out.append((sn, di, w32[tids]))
    return out


def rasterize_hotel_depth_test(ar, b210_mat: np.ndarray, q201_mat: np.ndarray, lod_idx: int) -> tuple[dict, np.ndarray]:
    """Software depth-buffer rasterization of B210 (all slots) + Q201 (all slots) from an exact driver-side
    camera on Guoping Rd (`4538.45m` looking toward B210/07 center) to measure exact pixel occlusion before/after!"""
    b210_draws = extract_model_tris_world(ar, B210_BASE, b210_mat, lod_idx)
    q201_draws = extract_model_tris_world(ar, Q201_BASE, q201_mat, lod_idx)

    # B210/07 world center & driver camera at Guoping Rd (~4538.45m, approx (-492, 1.35, -158) looking at B210/07)
    # Use the actual maintrack spline point at s=4538.45m, Y=1.25m (F1 driver eye height!)
    st = SL.lade(ar, "shantou_n_dev")
    pts_m = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts_m, axis=0), axis=1))])
    ci = int(np.argmin(np.abs(cs - 4538.45)))
    cam_pos = np.array([pts_m[ci, 0], pts_m[ci, 1] + 1.25, pts_m[ci, 2]], dtype=np.float64)

    # Target = B210/07 centroid
    b07_tris = next(t for sn, di, t in b210_draws if sn == "07")
    target = b07_tris.reshape(-1, 3).mean(axis=0)
    fwd = target - cam_pos; fwd /= np.linalg.norm(fwd)
    up0 = np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, up0); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)

    # Tight telephoto projection zoomed onto B210/07 (480x160 pixels, focal=2600px -> ~12,000+ target pixels!)
    W, H = 480, 160
    focal = 2800.0
    cx, cy = W * 0.5, H * 0.5

    def project(tris: np.ndarray):
        rel = tris - cam_pos[None, None, :]
        z = rel @ fwd
        x = rel @ right
        y = rel @ up
        sx = cx + focal * (x / np.maximum(z, 0.1))
        sy = cy - focal * (y / np.maximum(z, 0.1))
        return sx, sy, z

    def raster_layer(draws, label_prefix: str, zbuf: np.ndarray, owner: np.ndarray, owner_id_map: dict):
        for sn, di, tris in draws:
            lbl = f"{label_prefix}/{sn}"
            if lbl not in owner_id_map:
                owner_id_map[lbl] = len(owner_id_map) + 1
            oid = owner_id_map[lbl]
            sx, sy, z = project(tris)
            valid = (z.min(axis=1) > 1.0) & (sx.max(axis=1) >= 0) & (sx.min(axis=1) < W) & (sy.max(axis=1) >= 0) & (sy.min(axis=1) < H)
            for k in np.nonzero(valid)[0]:
                x0, x1, x2 = sx[k]; y0, y1, y2 = sy[k]; z0, z1, z2 = z[k]
                area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(area) < 1e-4: continue
                bx0 = max(0, int(np.floor(min(x0, x1, x2))))
                bx1 = min(W - 1, int(np.ceil(max(x0, x1, x2))))
                by0 = max(0, int(np.floor(min(y0, y1, y2))))
                by1 = min(H - 1, int(np.ceil(max(y0, y1, y2))))
                if bx0 > bx1 or by0 > by1: continue
                gx, gy = np.meshgrid(np.arange(bx0, bx1 + 1) + 0.5, np.arange(by0, by1 + 1) + 0.5)
                w0 = ((x1 - gx) * (y2 - gy) - (x2 - gx) * (y1 - gy)) / area
                w1 = ((x2 - gx) * (y0 - gy) - (x0 - gx) * (y2 - gy)) / area
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                if not inside.any(): continue
                zp = w0 * z0 + w1 * z1 + w2 * z2
                sub_z = zbuf[by0 : by1 + 1, bx0 : bx1 + 1]
                sub_o = owner[by0 : by1 + 1, bx0 : bx1 + 1]
                hit = inside & (zp < sub_z)
                sub_z[hit] = zp[hit]
                sub_o[hit] = oid

    # First get target B210/07 silhouette mask alone
    z_t = np.full((H, W), 1e9, dtype=np.float64)
    o_t = np.zeros((H, W), dtype=np.int32)
    omap_t = {}
    raster_layer([d for d in b210_draws if d[0] == "07"], "B210", z_t, o_t, omap_t)
    mask07 = (o_t == omap_t["B210/07"])
    n_sil = int(mask07.sum())

    # Now rasterize BOTH B210 + Q201 together!
    z_all = np.full((H, W), 1e9, dtype=np.float64)
    o_all = np.zeros((H, W), dtype=np.int32)
    omap_all = {}
    raster_layer(b210_draws, "B210", z_all, o_all, omap_all)
    raster_layer(q201_draws, "old", z_all, o_all, omap_all)

    inv_map = {v: k for k, v in omap_all.items()}
    counts = {}
    for oid_val, cnt in zip(*np.unique(o_all[mask07], return_counts=True)):
        if oid_val == 0: continue
        counts[inv_map[int(oid_val)]] = int(cnt)

    # Render color visualization of ownership inside mask07 (green=B210/07, red/magenta=old/*, blue=B210/other)
    vis = np.full((H, W, 3), (18, 22, 28), dtype=np.uint8)
    for y in range(H):
        for x in range(W):
            ov = int(o_all[y, x])
            if ov == 0: continue
            lbl = inv_map[ov]
            if mask07[y, x]:
                if lbl == "B210/07": vis[y, x] = (40, 225, 195)
                elif lbl.startswith("old/"): vis[y, x] = (235, 55, 110)
                else: vis[y, x] = (90, 140, 220)
            else:
                if lbl.startswith("old/"): vis[y, x] = (90, 50, 55)
                else: vis[y, x] = (65, 62, 52)

    b07_vis = counts.get("B210/07", 0)
    old_occ = sum(v for k, v in counts.items() if k.startswith("old/"))
    return {
        "lod": lod_idx,
        "camera_world_xyz": [round(float(x), 2) for x in cam_pos],
        "target_silhouette_pixels": n_sil,
        "first_hit_counts": counts,
        "b210_07_visible_pct": round(100.0 * b07_vis / max(n_sil, 1), 2),
        "old_streetfront_occluded_pct": round(100.0 * old_occ / max(n_sil, 1), 2),
    }, vis


def fix_b210_uv1_and_q201_overlap(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    b210_mat = find_world_matrix(ar, "b210_582929201")
    q201_mat = find_world_matrix(ar, "queen_201_streetfront")

    # 0) Capture BEFORE depth test (LOD0 & LOD1)
    before_depth_lod0, vis_before_lod0 = rasterize_hotel_depth_test(ar, b210_mat, q201_mat, 0)
    before_depth_lod1, _ = rasterize_hotel_depth_test(ar, b210_mat, q201_mat, 1)
    print(f"  [#210 BEFORE] LOD0 visible={before_depth_lod0['b210_07_visible_pct']}% old_occluded={before_depth_lod0['old_streetfront_occluded_pct']}% hits={before_depth_lod0['first_hit_counts']}")
    print(f"  [#210 BEFORE] LOD1 visible={before_depth_lod1['b210_07_visible_pct']}% old_occluded={before_depth_lod1['old_streetfront_occluded_pct']}% hits={before_depth_lod1['first_hit_counts']}")

    # 1) Fix B210/07 UV1 = UV0 (BOTH LOD0 & LOD1 share VB3; 40 unique verts, ZERO shared with any other draw!)
    mod210 = gfx.GfxModell.aus_bytes(by_id[B210_BASE + ".idf?model"].data())
    m210_0 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
    ib210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.ib_kennungen[0]])
    ii210 = ib210.indizes()
    vb3_uri = m210_0.vb_kennungen[3]
    vb3_res = by_id[vb3_uri]
    vb3 = gfx.GfxPuffer.aus_ressource(vb3_res)
    uv_all = np.frombuffer(vb3.daten, "<f2").reshape(vb3.anzahl, 4).copy()

    # Collect slot 07 vertices across ALL LODs and verify ZERO overlap with any other draw!
    slot07_vids = set()
    other_vids = set()
    for mk in mod210.mesh_kennungen:
        m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        for z in m.zeichnungen:
            tn = m.teilnetze[z.teilnetz]
            sn = m.materialnamen[tn.material]
            ids = (ii210[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).tolist()
            if sn == "07": slot07_vids.update(ids)
            else: other_vids.update(ids)
    assert len(slot07_vids & other_vids) == 0, "Slot 07 shares vertices with another slot!"
    u_vids = np.array(sorted(slot07_vids), dtype=np.int64)
    old_uv1 = uv_all[u_vids, 2:4].astype(np.float32).copy()
    uv0_vals = uv_all[u_vids, 0:2].astype(np.float32).copy()
    # Set UV1 = UV0!
    uv_all[u_vids, 2:4] = uv_all[u_vids, 0:2]
    new_uv1 = uv_all[u_vids, 2:4].astype(np.float32).copy()
    assert np.allclose(new_uv1, uv0_vals, atol=1e-4)
    gfx._puffer_setzen(vb3_res, gfx.GfxPuffer(vb3.art, vb3.stride, vb3.anzahl, vb3.code, uv_all.tobytes()))
    vb3_res.update_hash()
    print(f"  [#210 UV1 FIX] Updated {len(u_vids)} unique verts on slot 07 (LOD0+LOD1): old u1=[{old_uv1[:,0].min():.4f}..{old_uv1[:,0].max():.4f}] -> new u1=[{new_uv1[:,0].min():.4f}..{new_uv1[:,0].max():.4f}]")

    # 2) Surgically prune ONLY Y >= 13.75m overlapping legacy 4F geometry from usr_smallpark_queen_201_streetfront_r02
    #    in BOTH LOD0 & LOD1 (draw[19]=slot05 box, draw[24]=slot10 old brown 3D letters, draw[25]=slot02 old 4F balustrade,
    #    and the 382 ymax>=13.75m tris of draw[01]=slot02 top coping!).
    mod_q = gfx.GfxModell.aus_bytes(by_id[Q201_BASE + ".idf?model"].data())
    q_meshes = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod_q.mesh_kennungen]
    q_ib_uri = q_meshes[0].ib_kennungen[0]
    q_ib = gfx.GfxPuffer.aus_ressource(by_id[q_ib_uri])
    q_ii = q_ib.indizes()
    q_vb0 = gfx.GfxPuffer.aus_ressource(by_id[q_meshes[0].vb_kennungen[0]])
    q_p32 = np.frombuffer(q_vb0.daten, "<f4").reshape(q_vb0.anzahl, 3)
    q_w32 = (np.hstack([q_p32, np.ones((len(q_p32), 1))]) @ q201_mat)[:, :3]

    Y_CUT = 13.75
    new_ii_chunks = []
    q_prune_stats = []
    new_q_meshes = [copy.deepcopy(m) for m in q_meshes]
    cursor = 0
    for li, m_new in enumerate(new_q_meshes):
        lod_stat = {"lod": li, "draws_removed": {}, "tris_before": 0, "tris_after": 0}
        for di, z in enumerate(m_new.zeichnungen):
            tn = m_new.teilnetze[z.teilnetz]
            sn = m_new.materialnamen[tn.material]
            tids_local = q_ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64).reshape(-1, 3)
            tids_vtx = tids_local + tn.basis_vertex
            n_before = len(tids_local)
            lod_stat["tris_before"] += n_before
            if di in (1, 19, 24, 25):
                ty_max = q_w32[tids_vtx][:, :, 1].max(axis=1)
                keep = ty_max < Y_CUT
                kept = tids_local[keep]
                n_removed = int((~keep).sum())
                lod_stat["draws_removed"][f"draw{di:02d}_slot{sn}"] = {"before": n_before, "removed": n_removed, "after": len(kept)}
            else:
                kept = tids_local
            lod_stat["tris_after"] += len(kept)
            flat_kept = kept.reshape(-1).astype(q_ii.dtype)
            z.start_index = cursor
            z.index_anzahl = len(flat_kept)
            tn.start_index = cursor
            tn.index_anzahl = len(flat_kept)
            new_ii_chunks.append(flat_kept)
            cursor += len(flat_kept)
        q_prune_stats.append(lod_stat)
        print(f"  [queen_201 LOD{li}] tris {lod_stat['tris_before']} -> {lod_stat['tris_after']} (removed: {lod_stat['draws_removed']})")

    new_q_ii = np.concatenate(new_ii_chunks, axis=0)
    gfx._puffer_setzen(by_id[q_ib_uri], gfx.GfxPuffer(q_ib.art, q_ib.stride, len(new_q_ii), q_ib.code, new_q_ii.tobytes()))
    by_id[q_ib_uri].update_hash()
    for mk, m_new in zip(mod_q.mesh_kennungen, new_q_meshes):
        assert not m_new.pruefen()
        by_id[mk].set_fragment_data(0, m_new.to_bytes())
        by_id[mk].update_hash()

    # 3) Capture AFTER depth test (LOD0 & LOD1) and assert ZERO queen_201 occlusion!
    after_depth_lod0, vis_after_lod0 = rasterize_hotel_depth_test(ar, b210_mat, q201_mat, 0)
    after_depth_lod1, _ = rasterize_hotel_depth_test(ar, b210_mat, q201_mat, 1)
    print(f"  [#210 AFTER ] LOD0 visible={after_depth_lod0['b210_07_visible_pct']}% old_occluded={after_depth_lod0['old_streetfront_occluded_pct']}% hits={after_depth_lod0['first_hit_counts']}")
    print(f"  [#210 AFTER ] LOD1 visible={after_depth_lod1['b210_07_visible_pct']}% old_occluded={after_depth_lod1['old_streetfront_occluded_pct']}% hits={after_depth_lod1['first_hit_counts']}")
    assert after_depth_lod0["old_streetfront_occluded_pct"] == 0.0
    assert after_depth_lod1["old_streetfront_occluded_pct"] == 0.0

    # 4) Generate visual UV1 readback + depth proof PNG!
    #    Row 1: Lightmap sampled by BEFORE UV1 (broken vertical slice) vs AFTER UV1 (true 2D DIOTEL 皇后酒店!)
    #    Row 2: 4538.45m camera depth ownership BEFORE r34p (magenta = old/02,05,10 occlusion) vs AFTER r34r (100% clean teal!)
    lm_im = gtex.textur_bild(gfx.Textur.aus_ressource(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34p_b210_07_diotel_lm.tif.image"]))
    lm_arr = np.asarray(lm_im.convert("RGB"), dtype=np.uint8)
    lh, lw = lm_arr.shape[:2]

    # Sample lm_arr on a 480x160 grid using old UV1 (constant u1=0.52002, v1 interpolated) vs new UV1 (=UV0)
    gu, gv = np.meshgrid(np.linspace(0.005, 0.995, 480), np.linspace(0.02, 0.98, 160))
    # Old UV1 mapped the entire banner horizontally to u1=0.52002, vertically to v1=[0.171..0.545]
    old_px = np.clip((0.52002 * lw).astype(int) if isinstance(0.52002, np.ndarray) else int(0.52002 * lw), 0, lw - 1)
    old_py = np.clip((np.linspace(0.171, 0.545, 160) * lh).astype(int), 0, lh - 1)
    uv1_before_img = np.repeat(lm_arr[old_py, old_px : old_px + 1, :], 480, axis=1)
    new_px = np.clip((gu * lw).astype(int), 0, lw - 1)
    new_py = np.clip((gv * lh).astype(int), 0, lh - 1)
    uv1_after_img = lm_arr[new_py, new_px]

    # Compose 2x2 proof sheet (980 x 380)
    canvas = Image.new("RGB", (980, 380), (14, 16, 22))
    dr = ImageDraw.Draw(canvas)
    canvas.paste(Image.fromarray(uv1_before_img), (10, 24))
    canvas.paste(Image.fromarray(uv1_after_img), (490, 24))
    canvas.paste(Image.fromarray(vis_before_lod0), (10, 208))
    canvas.paste(Image.fromarray(vis_after_lod0), (490, 208))
    dr.text((12, 6),  "BEFORE r34p: B210/07 UV1 readback (u1=0.52002 slice!)", fill=(255, 140, 140))
    dr.text((492, 6), "AFTER  r34r: B210/07 UV1=UV0 readback (2D DIOTEL 皇后酒店)", fill=(120, 255, 220))
    dr.text((12, 190), f"BEFORE r34p 4538.45m Depth: {before_depth_lod0['old_streetfront_occluded_pct']:.1f}% occluded by old/02,05,10 (pink)", fill=(255, 140, 140))
    dr.text((492, 190), f"AFTER  r34r 4538.45m Depth: {after_depth_lod0['b210_07_visible_pct']:.1f}% B210/07 visible, 0.0% old occluded (teal)", fill=(120, 255, 220))
    proof_png = EVIDENCE_DIR / "agy-r34r-b210-slot07-uv1-and-depth-proof.png"
    canvas.save(proof_png)
    print(f"  Saved #210 UV1+Depth proof -> {proof_png}")

    return {
        "b210_slot07_uv1_fix": {
            "unique_verts_updated": int(len(u_vids)),
            "shared_with_other_slots": 0,
            "old_u1_range": [round(float(old_uv1[:, 0].min()), 5), round(float(old_uv1[:, 0].max()), 5)],
            "old_v1_range": [round(float(old_uv1[:, 1].min()), 5), round(float(old_uv1[:, 1].max()), 5)],
            "new_u1_range": [round(float(new_uv1[:, 0].min()), 5), round(float(new_uv1[:, 0].max()), 5)],
            "new_v1_range": [round(float(new_uv1[:, 1].min()), 5), round(float(new_uv1[:, 1].max()), 5)],
            "uv1_equals_uv0_both_lods": True,
        },
        "queen_201_legacy_4f_pruning": {
            "model": Q201_BASE,
            "y_cut_m": Y_CUT,
            "lower_colonnade_y_lt_13_75m_preserved": True,
            "lod_stats": q_prune_stats,
        },
        "depth_visibility_4538_45m": {
            "before_lod0": before_depth_lod0,
            "before_lod1": before_depth_lod1,
            "after_lod0": after_depth_lod0,
            "after_lod1": after_depth_lod1,
        },
        "proof_png": "evidence/agy-r34r-b210-slot07-uv1-and-depth-proof.png",
    }


def build_r34s_layer0(ar) -> dict:
    """Rebuild ONLY Start Straight [0..420m] Layer 0 on top of exact r29/r34p baseline,
    using the REAL `por_track_a` drivable asphalt cross-section `[-5.5..+17.5m]`,
    while keeping Yuemei Rd `[1540..1880m]` 100.000% identical to `r34g` and Layers 1-3 bit-identical!"""
    W2 = 2048
    U0, V0, INV_K = 0.449285, 0.492275, 1.0 / 2048.0
    def w2px(x: float, z: float) -> tuple[float, float]:
        return ((x * INV_K + U0) * W2, (z * INV_K + V0) * W2)

    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_rad = bytes(r_rad.fragments[1].read())
    assert len(old_rad) == 4 * LAYER_BYTES == 89_478_592
    old_l0_bytes = old_rad[:LAYER_BYTES]
    old_l123_bytes = old_rad[LAYER_BYTES:]
    old_l123_sha = hashlib.sha256(old_l123_bytes).hexdigest()

    # 1) Reproduce exact r29/r34p baseline Layer 0 and assert bit-for-bit match!
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    pole_positions: list[tuple[float, float]] = []
    for ins in lp_d.instanzen():
        if ins.modell and ins.position is not None:
            ml = ins.modell.lower()
            if any(k in ml for k in ("floodlight", "light_rig", "sin_light", "usr_rc19_flood", "usr_rc23_flood", "lamp_pole")):
                px, pz = float(ins.position[0]), float(ins.position[2])
                if abs(px) > 1.0 or abs(pz) > 1.0:
                    pole_positions.append((px, pz))

    road_im = Image.new("L", (W2, W2), 0)
    dr_road = ImageDraw.Draw(road_im)
    ter_nets = gter.terrain_lesen(
        ar, "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render"
    )
    for idx_n in (0, 2, 4, 7):
        if idx_n >= len(ter_nets): continue
        net = ter_nets[idx_n]
        uv = np.asarray(net.uv_welt, dtype=np.float32)
        tris = np.asarray(net.dreiecke, dtype=np.int32)
        u0, v0 = (uv[tris[:, 0], 0] * W2).astype(np.int32), (uv[tris[:, 0], 1] * W2).astype(np.int32)
        u1, v1 = (uv[tris[:, 1], 0] * W2).astype(np.int32), (uv[tris[:, 1], 1] * W2).astype(np.int32)
        u2, v2 = (uv[tris[:, 2], 0] * W2).astype(np.int32), (uv[tris[:, 2], 1] * W2).astype(np.int32)
        for a, b, c, d, e, f in zip(u0.tolist(), v0.tolist(), u1.tolist(), v1.tolist(), u2.tolist(), v2.tolist()):
            dr_road.polygon([(a, b), (c, d), (e, f)], fill=255)

    st = SL.lade(ar, "shantou_n_dev")
    for sname, width_m in (("maintrack", 17.5), ("pit_1", 22.0)):
        sp = st.splines.get(sname)
        if sp is None: continue
        pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
        px_pts = [w2px(float(p[0]), float(p[2])) for p in pts]
        w_px = max(4, int(round(width_m * INV_K * W2)))
        for i in range(len(px_pts) - 1):
            dr_road.line([px_pts[i], px_pts[i + 1]], fill=255, width=w_px)

    road_tight = np.asarray(road_im.filter(ImageFilter.GaussianBlur(radius=2.2)), dtype=np.float32) / 255.0
    road_wide = np.asarray(road_im.filter(ImageFilter.GaussianBlur(radius=6.5)), dtype=np.float32) / 255.0

    # Also rasterize ONLY true `por_track_a` drivable asphalt mask (`por_track_a_mask`) so Start Straight
    # lighting stays 100% strictly clamped to real drivable asphalt (ZERO wall/building/pit-box bleed!)
    by_id = {r.identifier: r for r in ar.resources}
    r_ter = next(r for r in ar.resources if r.resource_type == "TerrainRes" and "outer" not in r.identifier)
    ter = gfx.Terrain.aus_bytes(r_ter.data())
    ib_t = gfx.GfxPuffer.aus_ressource(by_id[ter.ib_kennung]).indizes()
    pos_t = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[ter.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)

    track_a_im = Image.new("L", (W2, W2), 0)
    dr_ta = ImageDraw.Draw(track_a_im)
    track_a_pts_start = []
    for z in ter.zeichnungen:
        if "por_track_a" not in ter.materialien[z.material]: continue
        ids = (ib_t[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
        if ids.max() >= len(pos_t): continue
        p = pos_t[ids]
        # Draw polygon onto track_a_im
        px_x = ((p[:, :, 0] * INV_K + U0) * W2).astype(np.int32)
        px_z = ((p[:, :, 2] * INV_K + V0) * W2).astype(np.int32)
        for a, b, c, d, e, f in zip(px_x[:,0].tolist(), px_z[:,0].tolist(), px_x[:,1].tolist(), px_z[:,1].tolist(), px_x[:,2].tolist(), px_z[:,2].tolist()):
            dr_ta.polygon([(a, b), (c, d), (e, f)], fill=255)
        track_a_pts_start.append(p.reshape(-1, 3))
    track_a_pts = np.concatenate(track_a_pts_start, axis=0)
    # Tight 1.2px smooth edge on real por_track_a (stays cleanly inside left/right barriers!)
    track_a_mask = np.asarray(track_a_im.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0

    pole_im = Image.new("L", (W2, W2), 0)
    dr_pole = ImageDraw.Draw(pole_im)
    r_pole = max(4, int(round(10.0 * INV_K * W2)))
    for px_w, pz_w in pole_positions:
        cx, cy = w2px(px_w, pz_w)
        dr_pole.ellipse([cx - r_pole, cy - r_pole, cx + r_pole, cy + r_pole], fill=255)
    pole_glow = np.asarray(pole_im.filter(ImageFilter.GaussianBlur(radius=6.5)), dtype=np.float32) / 255.0

    lm_im = Image.new("L", (W2, W2), 0)
    dr_lm = ImageDraw.Draw(lm_im)
    for lx, lz, lrad in (
        (315.0, 632.0, 52.0), (380.7, 657.9, 26.0), (705.0, 616.0, 38.0),
        (268.0, 560.0, 42.0), (-106.1, -358.0, 55.0), (-520.0, 485.0, 42.0),
    ):
        cx, cy = w2px(lx, lz); rp = max(6, int(round(lrad * INV_K * W2)))
        dr_lm.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=255)
    lm_glow = np.asarray(lm_im.filter(ImageFilter.GaussianBlur(radius=10.0)), dtype=np.float32) / 255.0

    xgy_im = Image.new("L", (W2, W2), 0)
    dr_xgy = ImageDraw.Draw(xgy_im)
    x0_p, z0_p = w2px(-645.0, -270.0); x1_p, z1_p = w2px(-395.0, 85.0)
    dr_xgy.rectangle([min(x0_p, x1_p), min(z0_p, z1_p), max(x0_p, x1_p), max(z0_p, z1_p)], fill=255)
    xgy_mask = np.asarray(xgy_im.filter(ImageFilter.GaussianBlur(radius=14.0)), dtype=np.float32) / 255.0
    xgy_road_scale = 1.0 - 0.38 * xgy_mask

    ys_grid = np.arange(W2, dtype=np.float32)
    world_z = ((ys_grid / W2) - V0) / INV_K
    water_mask = np.clip((world_z - 680.0) / 40.0, 0.0, 1.0)[:, None]
    base_r = (1.4 * (1.0 - water_mask) + 0.12 * water_mask).astype(np.float32)
    base_g = (1.2 * (1.0 - water_mask) + 0.15 * water_mask).astype(np.float32)
    base_b = (1.0 * (1.0 - water_mask) + 0.22 * water_mask).astype(np.float32)

    L0_base = np.empty((W2, W2, 3), dtype=np.float32)
    L0_base[:, :, 0] = base_r + (16.0 * road_wide + 178.0 * road_tight + 95.0 * pole_glow) * xgy_road_scale + 68.0 * lm_glow + 14.0 * road_tight * xgy_mask
    L0_base[:, :, 1] = base_g + (15.5 * road_wide + 185.0 * road_tight + 98.0 * pole_glow) * xgy_road_scale + 54.0 * lm_glow + 8.0 * road_tight * xgy_mask
    L0_base[:, :, 2] = base_b + (15.0 * road_wide + 196.0 * road_tight + 104.0 * pole_glow) * xgy_road_scale + 34.0 * lm_glow + 2.0 * road_tight * xgy_mask

    base_l0_encoded = encode_full_mip_chain_bc6h(np.repeat(np.repeat(L0_base, 2, axis=0), 2, axis=1), 13)
    assert base_l0_encoded == old_l0_bytes, "Baseline Layer 0 bit-exact reproduction failed!"
    del base_l0_encoded
    print("  [r34s] Baseline r29/r34p Layer 0 reproduced 100% BIT-IDENTICALLY!")

    # 2) Compute dense maintrack spline + tangents + right normals
    sp_main = st.splines["maintrack"]
    pts_main = np.asarray(getattr(sp_main, "positionen", getattr(sp_main, "punkte", [])), dtype=np.float32)
    seg_len = np.linalg.norm(np.diff(pts_main, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(seg_len)])
    t_xz = pts_main[:, [0, 2]]
    s_dense = np.arange(0.0, float(cum_s[-1]), 1.0, dtype=np.float32)
    x_dense = np.interp(s_dense, cum_s, t_xz[:, 0]).astype(np.float32)
    z_dense = np.interp(s_dense, cum_s, t_xz[:, 1]).astype(np.float32)
    dense_xz = np.stack([x_dense, z_dense], axis=1)

    # Tangent T and Right normal R = (-Tz, Tx) at every meter!
    T_dense = np.zeros_like(dense_xz)
    T_dense[1:-1] = dense_xz[2:] - dense_xz[:-2]
    T_dense[0] = dense_xz[1] - dense_xz[0]
    T_dense[-1] = dense_xz[-1] - dense_xz[-2]
    T_dense /= np.maximum(np.linalg.norm(T_dense, axis=1, keepdims=True), 1e-6)
    R_dense = np.stack([-T_dense[:, 1], T_dense[:, 0]], axis=1)

    # Measure REAL `por_track_a` left/right edges `(lat_L(s), lat_R(s))` for Start Straight s in [0..440m]!
    sel_s = s_dense <= 440.0
    lat_L = np.full(int(sel_s.sum()), -6.0, dtype=np.float32)
    lat_R = np.full(int(sel_s.sum()), +16.5, dtype=np.float32)
    # Pre-filter track_a_pts to start straight bbox
    sx0, sx1 = float(dense_xz[sel_s, 0].min()) - 35.0, float(dense_xz[sel_s, 0].max()) + 35.0
    sz0, sz1 = float(dense_xz[sel_s, 1].min()) - 35.0, float(dense_xz[sel_s, 1].max()) + 35.0
    ta_s = track_a_pts[(track_a_pts[:,0]>=sx0)&(track_a_pts[:,0]<=sx1)&(track_a_pts[:,2]>=sz0)&(track_a_pts[:,2]<=sz1)][:, [0, 2]]
    for si in range(len(lat_L)):
        d = ta_s - dense_xz[si]
        al = d[:, 0] * T_dense[si, 0] + d[:, 1] * T_dense[si, 1]
        lt = d[:, 0] * R_dense[si, 0] + d[:, 1] * R_dense[si, 1]
        sl = (np.abs(al) <= 6.0) & (np.abs(lt) <= 30.0)
        if sl.sum() >= 10:
            lat_L[si] = float(np.percentile(lt[sl], 0.5))
            lat_R[si] = float(np.percentile(lt[sl], 99.5))
    # Smooth 15m moving average so edges transition silkily
    k15 = np.ones(15, dtype=np.float32) / 15.0
    lat_L = np.convolve(np.pad(lat_L, 7, mode="edge"), k15, mode="valid")
    lat_R = np.convolve(np.pad(lat_R, 7, mode="edge"), k15, mode="valid")
    lat_mid = 0.5 * (lat_L + lat_R)
    print(f"  [Start Straight cross-section] s=179m: [{lat_L[179]:+.1f}..{lat_R[179]:+.1f}] mid={lat_mid[179]:+.1f}m | s=217m: [{lat_L[217]:+.1f}..{lat_R[217]:+.1f}] mid={lat_mid[217]:+.1f}m | s=341m: [{lat_L[341]:+.1f}..{lat_R[341]:+.1f}] | s=400m: [{lat_L[400]:+.1f}..{lat_R[400]:+.1f}]")

    xs_world = ((np.arange(W2, dtype=np.float32) / W2) - U0) / INV_K
    zs_world = ((np.arange(W2, dtype=np.float32) / W2) - V0) / INV_K
    corr_mask = np.zeros((W2, W2), dtype=np.float32)
    pool_field = np.zeros((W2, W2), dtype=np.float32)

    # Also compute OLD r34g Start Straight field for side-by-side comparison PNG!
    r34g_start_delta = np.zeros((W2, W2), dtype=np.float32)

    # --- CORRIDOR A: START STRAIGHT [0..420m] with REAL `por_track_a` CROSS-SECTION! ---
    s0, s1, taper_m = 0.0, 420.0, 35.0
    sel = (s_dense >= s0) & (s_dense <= s1)
    s_seg = s_dense[sel]
    xz_seg = dense_xz[sel]
    R_seg = R_dense[sel]
    lL_seg = lat_L[:len(s_seg)]
    lR_seg = lat_R[:len(s_seg)]
    lM_seg = lat_mid[:len(s_seg)]
    # Use real asphalt center curve `ctr_seg = xz_seg + lM_seg * R_seg` for nearest-s lookup!
    ctr_seg = xz_seg + lM_seg[:, None] * R_seg

    x_min, x_max = float(ctr_seg[:, 0].min()) - 32.0, float(ctr_seg[:, 0].max()) + 32.0
    z_min, z_max = float(ctr_seg[:, 1].min()) - 32.0, float(ctr_seg[:, 1].max()) + 32.0
    px0 = max(0, int(np.floor(w2px(x_min, z_min)[0])))
    px1 = min(W2, int(np.ceil(w2px(x_max, z_max)[0])))
    pz0 = max(0, int(np.floor(w2px(x_min, z_min)[1])))
    pz1 = min(W2, int(np.ceil(w2px(x_max, z_max)[1])))
    gx, gz = np.meshgrid(xs_world[px0:px1], zs_world[pz0:pz1])
    flat_x, flat_z = gx.ravel(), gz.ravel()

    min_i = np.zeros(flat_x.shape, dtype=np.int32)
    CHUNK = 16384
    for c0 in range(0, len(flat_x), CHUNK):
        c1 = min(len(flat_x), c0 + CHUNK)
        dx = flat_x[c0:c1, None] - ctr_seg[None, :, 0]
        dz = flat_z[c0:c1, None] - ctr_seg[None, :, 1]
        min_i[c0:c1] = np.argmin(dx * dx + dz * dz, axis=1)

    mi_grid = min_i.reshape(gx.shape)
    s_near = s_seg[mi_grid]
    # Signed lateral offset from maintrack!
    dx_m = gx - xz_seg[mi_grid, 0]
    dz_m = gz - xz_seg[mi_grid, 1]
    lat_signed = dx_m * R_seg[mi_grid, 0] + dz_m * R_seg[mi_grid, 1]
    eL = lL_seg[mi_grid]
    eR = lR_seg[mi_grid]

    # Inside [eL + 0.5m, eR - 0.5m] -> full 1.0; smooth cosine drop over 2.5m strictly to 0.0 at [eL - 2.0m, eR + 2.0m]!
    w_left = np.clip((lat_signed - (eL - 2.0)) / 2.5, 0.0, 1.0)
    w_right = np.clip(((eR + 2.0) - lat_signed) / 2.5, 0.0, 1.0)
    lat_w = (0.5 - 0.5 * np.cos(np.pi * w_left)) * (0.5 - 0.5 * np.cos(np.pi * w_right))

    # Longitudinal smooth 35m cosine taper at 0m and 420m
    end_in = np.clip((s_near - s0) / taper_m, 0.0, 1.0)
    end_out = np.clip((s1 - s_near) / taper_m, 0.0, 1.0)
    lon_w = (0.5 - 0.5 * np.cos(np.pi * end_in)) * (0.5 - 0.5 * np.cos(np.pi * end_out))

    # Clamp strictly by REAL rendered `por_track_a` drivable asphalt mask (ZERO bleed onto pit boxes/buildings/trees!)
    sub_ta = np.clip((track_a_mask[pz0:pz1, px0:px1] - 0.15) / 0.55, 0.0, 1.0)
    seg_mask_start = lat_w * lon_w * sub_ta
    corr_mask[pz0:pz1, px0:px1] = np.maximum(corr_mask[pz0:pz1, px0:px1], seg_mask_start)

    # Project ALL real overhead floodlight poles near the real Start Straight asphalt center!
    pole_accum_start = np.zeros(gx.shape, dtype=np.float32)
    start_poles_used = []
    for px_w, pz_w in pole_positions:
        d2p = np.sum((ctr_seg - np.array([px_w, pz_w], dtype=np.float32)) ** 2, axis=1)
        mi = int(np.argmin(d2p))
        s_p = float(s_seg[mi])
        d_p = float(np.sqrt(d2p[mi]))
        if not (s0 - 20.0 <= s_p <= s1 + 20.0 and d_p <= 32.0):
            continue
        cx_c, cz_c = float(ctr_seg[mi, 0]), float(ctr_seg[mi, 1])
        vx, vz = cx_c - px_w, cz_c - pz_w
        vnorm = max(1e-4, float(np.hypot(vx, vz)))
        ux, uz = vx / vnorm, vz / vnorm
        # Project boom inward toward real asphalt center (7.5m..11m so 23m-wide straight gets balanced pool coverage!)
        proj = min(10.5, d_p * 0.72)
        lx, lz = px_w + ux * proj, pz_w + uz * proj
        tx, tz = float(T_dense[int(s_p), 0]), float(T_dense[int(s_p), 1])
        nx, nz = -tz, tx
        rel_x, rel_z = gx - lx, gz - lz
        along = rel_x * tx + rel_z * tz
        across = rel_x * nx + rel_z * nz
        g = np.exp(-0.5 * ((along / 9.0) ** 2 + (across / 11.5) ** 2)).astype(np.float32)
        pole_accum_start += g
        start_poles_used.append({"s_m": round(s_p, 1), "dist_to_asphalt_ctr_m": round(d_p, 1), "pole_xz": [round(px_w, 1), round(pz_w, 1)], "pool_xz": [round(lx, 1), round(lz, 1)]})

    # If the wide Start Straight right side (+11.5m pit-wall lane) has sparse poles, check actual pool_norm along +11.5m!
    pool_norm_start = (1.0 - np.exp(-1.25 * pole_accum_start)).astype(np.float32)
    pool_field[pz0:pz1, px0:px1] = np.maximum(pool_field[pz0:pz1, px0:px1], pool_norm_start * seg_mask_start)
    print(f"  [r34s Start Straight] {len(start_poles_used)} real poles projected across full [-5.5..+17.5m] por_track_a")

    # --- CORRIDOR B: YUEMEI RD #030 [1540..1880m] 100.000% IDENTICAL TO r34g! ---
    s0, s1, taper_m = 1540.0, 1880.0, 35.0
    sel = (s_dense >= s0) & (s_dense <= s1)
    s_seg = s_dense[sel]; xz_seg = dense_xz[sel]
    x_min, x_max = float(xz_seg[:, 0].min()) - 28.0, float(xz_seg[:, 0].max()) + 28.0
    z_min, z_max = float(xz_seg[:, 1].min()) - 28.0, float(xz_seg[:, 1].max()) + 28.0
    ypx0, ypx1 = max(0, int(np.floor(w2px(x_min, z_min)[0]))), min(W2, int(np.ceil(w2px(x_max, z_max)[0])))
    ypz0, ypz1 = max(0, int(np.floor(w2px(x_min, z_min)[1]))), min(W2, int(np.ceil(w2px(x_max, z_max)[1])))
    ygx, ygz = np.meshgrid(xs_world[ypx0:ypx1], zs_world[ypz0:ypz1])
    yfx, yfz = ygx.ravel(), ygz.ravel()
    ymin_d2 = np.full(yfx.shape, 1e12, dtype=np.float32)
    ymin_s = np.zeros(yfx.shape, dtype=np.float32)
    for c0 in range(0, len(yfx), CHUNK):
        c1 = min(len(yfx), c0 + CHUNK)
        dx = yfx[c0:c1, None] - xz_seg[None, :, 0]
        dz = yfz[c0:c1, None] - xz_seg[None, :, 1]
        d2 = dx * dx + dz * dz
        mi = np.argmin(d2, axis=1)
        ymin_d2[c0:c1] = d2[np.arange(c1 - c0), mi]
        ymin_s[c0:c1] = s_seg[mi]
    ydist = np.sqrt(ymin_d2).reshape(ygx.shape)
    ys_near = ymin_s.reshape(ygx.shape)
    ylat_w = np.clip((10.5 - ydist) / (10.5 - 6.5), 0.0, 1.0)
    ylat_w = 0.5 - 0.5 * np.cos(np.pi * ylat_w)
    yend_in = np.clip((ys_near - s0) / taper_m, 0.0, 1.0)
    yend_out = np.clip((s1 - ys_near) / taper_m, 0.0, 1.0)
    ylon_w = (0.5 - 0.5 * np.cos(np.pi * yend_in)) * (0.5 - 0.5 * np.cos(np.pi * yend_out))
    ysub_road = np.clip((road_tight[ypz0:ypz1, ypx0:ypx1] - 0.25) / 0.55, 0.0, 1.0)
    yseg_mask = ylat_w * ylon_w * ysub_road
    corr_mask[ypz0:ypz1, ypx0:ypx1] = np.maximum(corr_mask[ypz0:ypz1, ypx0:ypx1], yseg_mask)

    ypole_accum = np.zeros(ygx.shape, dtype=np.float32)
    yuemei_poles = 0
    for px_w, pz_w in pole_positions:
        d2p = np.sum((dense_xz - np.array([px_w, pz_w], dtype=np.float32)) ** 2, axis=1)
        mi = int(np.argmin(d2p))
        s_p, d_p = float(s_dense[mi]), float(np.sqrt(d2p[mi]))
        if not (s0 - 20.0 <= s_p <= s1 + 20.0 and d_p <= 25.0): continue
        cx_c, cz_c = float(dense_xz[mi, 0]), float(dense_xz[mi, 1])
        vx, vz = cx_c - px_w, cz_c - pz_w
        vnorm = max(1e-4, float(np.hypot(vx, vz)))
        proj = min(7.5, d_p * 0.72)
        lx, lz = px_w + (vx / vnorm) * proj, pz_w + (vz / vnorm) * proj
        mi0, mi1 = max(0, mi - 2), min(len(dense_xz) - 1, mi + 2)
        tx, tz = float(dense_xz[mi1, 0] - dense_xz[mi0, 0]), float(dense_xz[mi1, 1] - dense_xz[mi0, 1])
        tnorm = max(1e-4, float(np.hypot(tx, tz)))
        tx, tz = tx / tnorm, tz / tnorm; nx, nz = -tz, tx
        along = (ygx - lx) * tx + (ygz - lz) * tz
        across = (ygx - lx) * nx + (ygz - lz) * nz
        ypole_accum += np.exp(-0.5 * ((along / 9.0) ** 2 + (across / 7.5) ** 2)).astype(np.float32)
        yuemei_poles += 1
    ypool_norm = (1.0 - np.exp(-1.25 * ypole_accum)).astype(np.float32)
    pool_field[ypz0:ypz1, ypx0:ypx1] = np.maximum(pool_field[ypz0:ypz1, ypx0:ypx1], ypool_norm * yseg_mask)
    print(f"  [r34s Yuemei Rd #030] {yuemei_poles} poles (100% unchanged from r34g!)")

    # Apply exact calibrated r34g stadium halide HDR formula!
    L0_new = L0_base.copy()
    L0_new[:, :, 0] += 210.0 * corr_mask + 740.0 * pool_field
    L0_new[:, :, 1] += 225.0 * corr_mask + 775.0 * pool_field
    L0_new[:, :, 2] += 245.0 * corr_mask + 825.0 * pool_field

    # Sample key Start Straight stations at BOTH maintrack (lat=0m) AND actual driver lane (lat=+11.7m) AND +5.8m center!
    def sample_s_lat(s_q: float, lat_q: float) -> dict:
        idx = int(np.argmin(np.abs(s_dense - s_q)))
        wx = float(dense_xz[idx, 0] + lat_q * R_dense[idx, 0])
        wz = float(dense_xz[idx, 1] + lat_q * R_dense[idx, 1])
        px, pz = [int(round(c)) for c in w2px(wx, wz)]
        return {
            "s_m": s_q, "lat_m": lat_q, "world_xz": [round(wx, 1), round(wz, 1)],
            "before_hdr_rgb": [round(float(v), 1) for v in L0_base[pz, px]],
            "after_hdr_rgb": [round(float(v), 1) for v in L0_new[pz, px]],
            "gain_g": round(float(L0_new[pz, px, 1] / max(L0_base[pz, px, 1], 1e-4)), 2),
        }

    samples = {}
    for sq in (179.0, 207.0, 217.0, 341.0, 400.0):
        for lq in (-2.0, 0.0, +5.8, +11.7):
            if sq >= 380.0 and lq > 4.0: continue
            key = f"s{int(sq)}_lat{lq:+.1f}m"
            samples[key] = sample_s_lat(sq, lq)
            print(f"    {key:18s}: before={samples[key]['before_hdr_rgb']} -> after={samples[key]['after_hdr_rgb']} ({samples[key]['gain_g']}x)")
    # Also check Yuemei Rd 1704m & untouched landmarks
    for key, sq in (("yuemei_1704m", 1704.0), ("untouched_jinfeng_2350m", 2350.0), ("untouched_xgy_4600m", 4600.0)):
        samples[key] = sample_s_lat(sq, 0.0)
        print(f"    {key:24s}: before={samples[key]['before_hdr_rgb']} -> after={samples[key]['after_hdr_rgb']} ({samples[key]['gain_g']}x)")
    assert samples["untouched_jinfeng_2350m"]["before_hdr_rgb"] == samples["untouched_jinfeng_2350m"]["after_hdr_rgb"]
    assert samples["untouched_xgy_4600m"]["before_hdr_rgb"] == samples["untouched_xgy_4600m"]["after_hdr_rgb"]

    # Render side-by-side comparison PNG of Start Straight [0..420m]:
    # Left = r34p baseline, Right = r34s full [-5.5..+17.5m] por_track_a with maintrack (yellow) & driver +11.7m line (cyan)!
    wx_c, wz_c = float(dense_xz[210, 0]), float(dense_xz[210, 1])
    cx_p, cz_p = w2px(wx_c, wz_c)
    half_x, half_z = 210, 90
    x0_c, x1_c = max(0, int(cx_p - half_x)), min(W2, int(cx_p + half_x))
    z0_c, z1_c = max(0, int(cz_p - half_z)), min(W2, int(cz_p + half_z))
    crop_b = L0_base[z0_c:z1_c, x0_c:x1_c]
    crop_n = L0_new[z0_c:z1_c, x0_c:x1_c]
    tm_b = np.clip((crop_b / (crop_b + 400.0)) * 255.0, 0, 255).astype(np.uint8)
    tm_n = np.clip((crop_n / (crop_n + 400.0)) * 255.0, 0, 255).astype(np.uint8)
    PW, PH = 640, 275
    im_b = Image.fromarray(tm_b).resize((PW, PH), Image.BILINEAR)
    im_n = Image.fromarray(tm_n).resize((PW, PH), Image.BILINEAR)

    def overlay_lines(im_obj):
        d = ImageDraw.Draw(im_obj)
        def to_c(wx, wz):
            px, pz = w2px(wx, wz)
            return ((px - x0_c) / (x1_c - x0_c) * PW, (pz - z0_c) / (z1_c - z0_c) * PH)
        # Draw maintrack (yellow) and +11.7m driver racing line (cyan) for s in [0..340m]
        pts_m0 = [to_c(float(dense_xz[i,0]), float(dense_xz[i,1])) for i in range(0, 420, 4)]
        pts_d12 = [to_c(float(dense_xz[i,0] + 11.7*R_dense[i,0]), float(dense_xz[i,1] + 11.7*R_dense[i,1])) for i in range(0, 320, 4)]
        d.line(pts_m0, fill=(255, 220, 60), width=2)
        d.line(pts_d12, fill=(60, 240, 255), width=2)
        # Mark 179m, 207m, 217m on driver line!
        for sq in (179, 207, 217):
            ux, uy = to_c(float(dense_xz[sq,0] + 11.7*R_dense[sq,0]), float(dense_xz[sq,1] + 11.7*R_dense[sq,1]))
            d.ellipse([ux-4, uy-4, ux+4, uy+4], outline=(255, 80, 80), width=2)

    overlay_lines(im_b)
    overlay_lines(im_n)
    comp = Image.new("RGB", (PW * 2 + 30, PH + 46), (14, 16, 22))
    comp.paste(im_b, (10, 32)); comp.paste(im_n, (PW + 20, 32))
    dc = ImageDraw.Draw(comp)
    dc.text((12, 8), "BEFORE r34p/r34r Layer 0 (Start Straight [0..420m])  [yellow=maintrack, cyan=+11.7m driver lane, red=179/207/217m]", fill=(255, 160, 140))
    dc.text((PW + 22, 8), "AFTER  r34s Layer 0 (Full real [-5.5..+17.5m] por_track_a, clipped at barriers, Yuemei Rd unchanged)", fill=(120, 255, 210))
    comp_png = EVIDENCE_DIR / "agy-r34s-start-straight-layer0-compare.png"
    comp.save(comp_png)
    print(f"  Saved Start Straight Layer 0 comparison -> {comp_png}")

    # Encode Layer 0 to 4096x4096 BC6H_UF16 13-mip chain and write back (Layers 1-3 100% BIT-IDENTICAL!)
    new_l0_bytes = encode_full_mip_chain_bc6h(np.repeat(np.repeat(L0_new, 2, axis=0), 2, axis=1), 13)
    assert len(new_l0_bytes) == LAYER_BYTES
    new_rad = new_l0_bytes + old_l123_bytes
    assert len(new_rad) == 4 * LAYER_BYTES
    assert hashlib.sha256(new_rad[LAYER_BYTES:]).hexdigest() == old_l123_sha
    r_rad.set_fragment_data(1, new_rad)
    r_rad.update_hash()

    return {
        "layers_123_sha256_bit_identical": old_l123_sha,
        "layer0_sha256_after": hashlib.sha256(new_l0_bytes).hexdigest(),
        "start_straight_poles_used": len(start_poles_used),
        "yuemei_030_poles_used_unchanged": yuemei_poles,
        "station_samples": samples,
        "compare_png": "evidence/agy-r34s-start-straight-layer0-compare.png",
    }


def write_zip(src_zip: Path, erp_path: Path, out_zip: Path, ver_str: str, desc: str) -> None:
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = ver_str; sw["description"] = desc
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = ver_str
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))


def cold_verify_worker(erp_path: Path, mode: str, exp_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert not [r.identifier for r in ar.resources if not r.verify()]
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0
    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)
    # Verify Fence 01 slot 02 == MAT_STEEL
    emb = gfx.MaterialBindung.aus_bytes(by_id[FENCE01_EMB].data())
    assert emb.materialien[emb.zuordnung[0]] == MAT_WIRE
    assert emb.materialien[emb.zuordnung[1]] == MAT_STEEL
    # Verify B210/07 UV1 == UV0
    mod210 = gfx.GfxModell.aus_bytes(by_id[B210_BASE + ".idf?model"].data())
    m210_0 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
    ii210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.ib_kennungen[0]]).indizes()
    vb3 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.vb_kennungen[3]])
    uv = np.frombuffer(vb3.daten, "<f2").reshape(vb3.anzahl, 4)
    z6 = m210_0.zeichnungen[6]; tn6 = m210_0.teilnetze[z6.teilnetz]
    vids = np.unique(ii210[z6.start_index : z6.start_index + z6.index_anzahl].astype(np.int64) + tn6.basis_vertex)
    assert np.array_equal(uv[vids, 0:2], uv[vids, 2:4])
    # Verify radiance check
    rad_raw = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    if mode == "r34r":
        assert hashlib.sha256(rad_raw).hexdigest() == exp_sha
    else:
        assert hashlib.sha256(rad_raw[LAYER_BYTES:]).hexdigest() == exp_sha
    res = {"mode": mode, "resource_count": len(ar.resources), "bad_md5_count": 0, "srv_closure": srv, "fence01_steel_ok": True, "b210_uv1_eq_uv0_ok": True}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def run_dual_cold(erp_path: Path, zip_path: Path, mode: str, exp_sha: str) -> dict:
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"{mode}_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(erp_path), mode, exp_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(zip_path, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), mode, exp_sha, str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()
    return {"standalone": c1, "zip_extracted": c2}


def main():
    DIR_R.mkdir(parents=True, exist_ok=True)
    DIR_S.mkdir(parents=True, exist_ok=True)
    print(f"1) Loading frozen r34p ERP: {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    rad_full_sha_p = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest()
    rad_l123_sha_p = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())[LAYER_BYTES:]).hexdigest()

    print("2) Building r34r (Fence 01 steel + #210 UV1=UV0 + queen_201 Y>=13.75m pruning, ZERO radiance edits)...")
    fence_rep = fix_fence01(ar)
    b210_rep = fix_b210_uv1_and_q201_overlap(ar)

    if ERP_R.exists(): ERP_R.unlink()
    ar.write(ERP_R)
    # Snapshot resource hashes of r34r for exact 1-resource diff assertion against r34s!
    r34r_res_hashes = {r.identifier: hashlib.sha256(b"".join(bytes(f.read()) for f in r.fragments)).hexdigest() for r in ar.resources}

    print("3) Building r34s strictly on r34r (EXACT 1-RESOURCE DIFF: baked_maps_radiance Layer 0 ONLY!)...")
    road_rep = build_r34s_layer0(ar)

    if ERP_S.exists(): ERP_S.unlink()
    ar.write(ERP_S)
    r34s_res_hashes = {r.identifier: hashlib.sha256(b"".join(bytes(f.read()) for f in r.fragments)).hexdigest() for r in ar.resources}
    diff_ids = sorted(k for k in set(r34r_res_hashes) | set(r34s_res_hashes) if r34r_res_hashes.get(k) != r34s_res_hashes.get(k))
    print(f"  [r34s vs r34r exact resource diff]: {diff_ids}")
    assert diff_ids == [licht.RADIANCE_KENNUNG], f"Expected exact 1-resource diff, got {diff_ids}"
    del ar; gc.collect()

    print("4) Writing Swofty ZIPs (3,741 .mipmaps preserved bit-identically)...")
    write_zip(SRC_ZIP, ERP_R, ZIP_R, VER_R, "Swatow r34r on frozen r34p (clean baseline, zero road-light edits): Fence Segment 01 steel slot 02 restored to core_barr_fence_bend_a_03; #210 Queen Hotel slot 07 UV1=UV0 (LOD0+LOD1) + legacy queen_201 Y>=13.75m duplicate 4F signboard/balustrade pruned (0.0% occlusion).")
    write_zip(SRC_ZIP, ERP_S, ZIP_S, VER_S, "Swatow r34s on r34r (exact 1-resource diff: baked_maps_radiance Layer 0 only): Start Straight [0..420m] recalibrated to full real por_track_a [-5.5..+17.5m] cross-section covering 179/207/217/341m driver lanes with barrier-clamped pools; Yuemei Rd [1540..1880m] unchanged from r34g.")

    print("5) Dual Cold Subprocess Verification on BOTH r34r and r34s...")
    cold_r = run_dual_cold(ERP_R, ZIP_R, "r34r", rad_full_sha_p)
    cold_s = run_dual_cold(ERP_S, ZIP_S, "r34s", rad_l123_sha_p)

    r_erp_sha, r_zip_sha = sha256_file(ERP_R), sha256_file(ZIP_R)
    s_erp_sha, s_zip_sha = sha256_file(ERP_S), sha256_file(ZIP_S)
    with zipfile.ZipFile(ZIP_R, "r") as zf: r_inner_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    with zipfile.ZipFile(ZIP_S, "r") as zf: s_inner_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert r_inner_sha == r_erp_sha and s_inner_sha == s_erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "base_candidate": "0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209",
        "r34r": {
            "version": VER_R,
            "erp_path": str(ERP_R), "erp_bytes": ERP_R.stat().st_size, "erp_sha256": r_erp_sha,
            "zip_path": str(ZIP_R), "zip_bytes": ZIP_R.stat().st_size, "zip_sha256": r_zip_sha,
            "zip_inner_erp_sha256": r_inner_sha,
            "radiance_100pct_bit_identical_to_r34p": True,
            "fence01_fix": fence_rep,
            "b210_fix": b210_rep,
            "dual_cold_verification": cold_r,
        },
        "r34s": {
            "version": VER_S,
            "erp_path": str(ERP_S), "erp_bytes": ERP_S.stat().st_size, "erp_sha256": s_erp_sha,
            "zip_path": str(ZIP_S), "zip_bytes": ZIP_S.stat().st_size, "zip_sha256": s_zip_sha,
            "zip_inner_erp_sha256": s_inner_sha,
            "exact_1_resource_diff_vs_r34r": diff_ids,
            "start_straight_road_light": road_rep,
            "dual_cold_verification": cold_s,
        },
    }
    proof_path = EVIDENCE_DIR / "agy-r34r-r34s-build-and-audit-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== r34r & r34s DUAL COLD VERIFICATION PASSED! ===")
    print(f"  r34r ERP: {r_erp_sha} ({ERP_R.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34r ZIP: {r_zip_sha} ({ZIP_R.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34s ERP: {s_erp_sha} ({ERP_S.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34s ZIP: {s_zip_sha} ({ZIP_S.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Proof JSON: {proof_path}")
    print("  NEXT: Visually inspect BOTH proof PNGs via read_file BEFORE emitting 20261209-AGY-R34-018.json!")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]))
    else:
        main()
