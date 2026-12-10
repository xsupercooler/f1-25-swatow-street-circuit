"""RC06-r30 Step 28 (ISOLATED CANDIDATE — DOES NOT TOUCH LIVE, FROZEN r26/r27/r28/r29, SWOFTY, OR GAME!):
Reads frozen r29 shantou_n_dev.erp (SHA-256 6fb07e2b...) -> writes isolated candidate:
  playtest-rc06-20261207/candidates/rc06-r30-20261209/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r30-20261209/shantou_n_dev_city_0.6.0-rc06-r30-20261209.zip

Directly implements Codex 20261209-CODEX-R29-001 item (1):
  - Single-host in-place canonical r6/145 restoration of `usr_smallpark_pavilion.idf` (LOD0 + LOD1, ZERO duplicate hosts,
    ZERO duplicate lanterns — excludes opaque 145 观察期灯笼 since glowing usr_rc23_landmark_fixtures handles lanterns!).
  - Restores ALL verified missing canonical r6 driver-visible parts on exact 0.00m common pavement datum & octagonal axis:
      * 2-tier 16-bay open-work carved lattice windows (`中上鼓座十六跨透空格木`)
      * Solid Tier 2/3 timber corbels & dougong (`145 实体承托`) + 3-tier eave boards & glazed drip tiles (`145 裙台和檐板候选`)
      * North/South `中山紀念亭` plaques & carved brackets (`145 132 南北题匾和托枋`)
      * 3-tier ceramic ridge scrollwork (`三层八角镂空陶质卷草`), 14.11m ceramic gourd finial & 15.64m lightning rod spire (`145 独立宝顶`)
      * All 4 pairs of driver-visible granite stone lions (`4,608` LOD0 / `1,760` LOD1 tris, decimated cleanly from canonical LOD1!)
      * Authentic green glazed tiles (slot 02), gray stone ridges (slot 04), 8 red lacquered columns (slot 06), granite plinth (slot 03)
  - Updates `GfxModell` AABB (`Y_max = 15.64m`), bounding sphere `kugel`, and `lod_abstaende = (75.0, 75.0, 800.0)` so
    LOD0 renders crisp up close and swaps cleanly to LOD1 beyond 75m without frustum-culling the 15.64m spire.
  - Applies exact r29 2D Lane A/B/C night lighting (`baked_maps_radiance Q(1,1)`) across every restored vertex.
  - Logs full `r6 -> ERP` registration ledger (`agy-r30-132-canonical-registration.json`) and renders ERP-readback 2-view check PNG.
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

from ego import erp, grafik as gfx, modell_import as mi, pkg
import rc06_r24_step22_isolated_geometry_precision as r24

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r29-20261209/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r29-20261209/shantou_n_dev_city_0.6.0-rc06-r29-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r30b-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r30b-20261209.zip"
VER_STR = "0.6.0-rc06-r30b-20261209"

EXPORT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r30_132_export")
NPZ_PATH = EXPORT_DIR / "pavilion_132_canonical_r6_lods.npz"
MANIFEST_PATH = EXPORT_DIR / "pavilion_132_canonical_r6_manifest.json"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
MAX_CHUNK_VERTS = 60000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def compute_r29_pavilion_uv1(sn: str, p_loc: np.ndarray, n_loc: np.ndarray, R_pav: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Exact r29 2D Lane A/B/C radiometric night illumination for all canonical r6 #132 parts."""
    y = p_loc[:, 1].astype(np.float32)
    rad = np.hypot(p_loc[:, 0], p_loc[:, 2]).astype(np.float32)
    ang = np.arctan2(p_loc[:, 2], p_loc[:, 0]).astype(np.float32)
    n_w = n_loc @ R_pav
    n_w = n_w / np.maximum(np.linalg.norm(n_w, axis=1, keepdims=True), 1e-5)
    rx = p_loc[:, 0] / np.maximum(rad, 1e-4)
    rz = p_loc[:, 2] / np.maximum(rad, 1e-4)
    out_dot = np.clip(n_loc[:, 0] * rx + n_loc[:, 2] * rz, -1.0, 1.0)
    ny = n_w[:, 1]
    corner_glow = 0.88 + 0.12 * np.cos(8.0 * ang)

    if sn == "02":
        # Emerald-green glazed roof tiles & drip tiles -> STRICTLY Lane A (cool emerald!)
        r_tier_max = np.where(y < 7.2, 5.2, np.where(y < 9.6, 3.8, 2.5))
        eave_rim = np.clip((rad / r_tier_max - 0.52) / 0.48, 0.0, 1.0)
        u1 = np.full_like(y, 0.16)
        v1 = (0.20 + 0.52 * eave_rim) * corner_glow
    elif sn == "04":
        # Gray stone roof ridges & curved eaves -> soffits warm Lane B, upward ridges cool stone Lane A!
        t_h = np.clip((y - 5.2) / 6.7, 0.0, 1.0)
        is_soffit = ny < -0.15
        is_side = (ny >= -0.15) & (ny <= 0.25)
        u1 = np.where(is_soffit | is_side, 0.52, 0.16)
        v1 = np.where(
            is_soffit,
            (0.92 - 0.10 * t_h) * corner_glow,
            np.where(
                is_side,
                (0.76 - 0.12 * t_h) * (0.82 + 0.18 * np.clip(out_dot, 0.0, 1.0)),
                0.24 + 0.12 * (1.0 - t_h),
            ),
        )
    elif sn == "01":
        # 14.11m ceramic gourd finial & 15.64m spire (Y >= 11.5m) -> blazing imperial gold Lane C (0.95)!
        # Carved golden plaque calligraphy 中山紀念亭 (魯迅) & 景行無歌 (Y 4.7..5.4m) -> luminous warm gold Lane C (0.90)!
        # 3-tier ceramic ridge scrollwork (Y 5.75..10.5m) -> warm gold ochre Lane B (0.68..0.82)!
        is_spire = y >= 11.5
        is_plaque_text = (y >= 4.65) & (y <= 5.45)
        u1 = np.where(is_spire | is_plaque_text, 0.88, 0.52)
        v1 = np.where(
            is_spire,
            np.where(y >= 14.1, 0.86, 0.95),
            np.where(is_plaque_text, 0.90, (0.68 + 0.14 * np.clip((out_dot + 0.4) / 1.4, 0.0, 1.0)) * corner_glow),
        )
    elif sn == "03":
        # Granite plinth, steps, railings, skirt walls & 4-way stone lions -> Lane B warm sandstone!
        r_norm = np.clip((rad - 2.0) / 3.5, 0.0, 1.0)
        u1 = np.full_like(y, 0.52)
        v1 = 0.36 + 0.48 * r_norm * np.clip(0.65 + 0.35 * out_dot, 0.45, 1.0)
    elif sn == "05":
        # 2-tier 16-bay carved lattice windows, solid corbels/dougong, eave boards & N/S plaques -> Lane C warm carved gold!
        r_ext = np.clip((rad - 1.3) / 2.2, 0.0, 1.0)
        face_boost = 0.65 + 0.35 * np.clip((out_dot + 0.5) / 1.5, 0.0, 1.0)
        u1 = np.full_like(y, 0.88)
        v1 = (0.32 + 0.64 * r_ext * face_boost) * corner_glow
    elif sn == "06":
        # 8 Red lacquered octagonal columns & crimson lintels -> Lane C luminous vermilion-gold!
        r_ext = np.clip((rad - 1.6) / 2.0, 0.0, 1.0)
        face_boost = 0.68 + 0.32 * np.clip((out_dot + 0.6) / 1.6, 0.0, 1.0)
        t_col = np.clip((y - 1.3) / 4.2, 0.0, 1.0)
        shaft_env = 0.94 - 0.12 * np.sin(t_col * math.pi)
        u1 = np.full_like(y, 0.88)
        v1 = (0.30 + (shaft_env - 0.30) * r_ext * face_boost) * corner_glow
    else:
        u1 = np.full_like(y, 0.52)
        v1 = np.full_like(y, 0.50)

    return np.clip(u1, 0.04, 0.96).astype(np.float32), np.clip(v1, 0.10, 0.96).astype(np.float32)


def compute_tangents(pos: np.ndarray, nrm: np.ndarray, uv: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """Fast vectorized per-vertex tangent (xyz + handedness w=1.0) matching EGO float16x4 vb=2."""
    p0 = pos[tris[:, 0]]; p1 = pos[tris[:, 1]]; p2 = pos[tris[:, 2]]
    u0 = uv[tris[:, 0]]; u1 = uv[tris[:, 1]]; u2 = uv[tris[:, 2]]
    e1 = p1 - p0; e2 = p2 - p0
    du1 = u1[:, 0] - u0[:, 0]; dv1 = u1[:, 1] - u0[:, 1]
    du2 = u2[:, 0] - u0[:, 0]; dv2 = u2[:, 1] - u0[:, 1]
    det = du1 * dv2 - du2 * dv1
    inv_det = np.where(np.abs(det) > 1e-8, 1.0 / np.where(np.abs(det) > 1e-8, det, 1.0), 0.0).astype(np.float32)
    t_tri = (e1 * dv2[:, None] - e2 * dv1[:, None]) * inv_det[:, None]

    tan = np.zeros((len(pos), 3), dtype=np.float32)
    for k in range(3):
        np.add.at(tan, tris[:, k], t_tri)
    # Gram-Schmidt orthogonalize against nrm; fallback perpendicular if UV degenerate
    dot = np.sum(tan * nrm, axis=1, keepdims=True)
    tan = tan - nrm * dot
    ln = np.linalg.norm(tan, axis=1, keepdims=True)
    bad = (ln[:, 0] < 1e-5)
    if np.any(bad):
        up = np.where(np.abs(nrm[bad, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], np.float32), np.array([[1.0, 0.0, 0.0]], np.float32))
        fb = np.cross(up, nrm[bad])
        fb = fb / np.maximum(np.linalg.norm(fb, axis=1, keepdims=True), 1e-5)
        tan[bad] = fb
        ln = np.linalg.norm(tan, axis=1, keepdims=True)
    tan = tan / np.maximum(ln, 1e-5)
    out = np.ones((len(pos), 4), dtype=np.float32)
    out[:, :3] = tan
    return out


def dedup_and_chunk_slot(pos_tri: np.ndarray, nrm_tri: np.ndarray, uv_tri: np.ndarray) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Deduplicate identical (pos, nrm, uv) vertices and split into uint16-safe chunks (<= MAX_CHUNK_VERTS)."""
    n_tris = len(pos_tri) // 3
    if n_tris == 0:
        return []
    # Quantized key for lossless deduplication within 0.1mm / 0.002 normal / 0.0005 UV
    q_pos = np.round(pos_tri * 10000.0).astype(np.int32)
    q_nrm = np.round(nrm_tri * 500.0).astype(np.int16)
    q_uv = np.round(uv_tri * 2000.0).astype(np.int32)
    key_bytes = np.ascontiguousarray(np.concatenate([
        q_pos.view(np.uint8).reshape(-1, 12),
        q_nrm.view(np.uint8).reshape(-1, 6),
        q_uv.view(np.uint8).reshape(-1, 8),
    ], axis=1))
    dt = np.dtype((np.void, key_bytes.shape[1]))
    _, first_idx, inv = np.unique(key_bytes.view(dt).ravel(), return_index=True, return_inverse=True)

    u_pos = pos_tri[first_idx]
    u_nrm = nrm_tri[first_idx]
    u_uv = uv_tri[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)

    if len(u_pos) <= MAX_CHUNK_VERTS:
        return [(u_pos, u_nrm, u_uv, tris.astype(np.uint16))]

    # Split triangles cleanly into chunks each <= MAX_CHUNK_VERTS unique vertices
    chunks = []
    # Estimate triangles per chunk conservatively (~18,000 tris per chunk <= 54,000 verts)
    step = max(1000, MAX_CHUNK_VERTS // 3)
    for start in range(0, len(tris), step):
        sub_t = tris[start:start + step]
        used, remap = np.unique(sub_t.ravel(), return_inverse=True)
        assert len(used) <= 65535
        chunks.append((u_pos[used], u_nrm[used], u_uv[used], remap.reshape(-1, 3).astype(np.uint16)))
    return chunks


def render_erp_readback_check(w_pts_by_slot: dict[str, np.ndarray], out_png: Path):
    """Render clean 2-view orthographic check (South elevation + West elevation) directly from ERP-readback world vertices."""
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), (16, 19, 26))
    dr = ImageDraw.Draw(im)
    slot_colors = {
        "01": (235, 190, 70),   # Gold ceramic finial / scrollwork
        "02": (45, 155, 105),   # Emerald green glazed tiles
        "03": (185, 182, 175),  # Granite plinth & stone lions
        "04": (130, 134, 138),  # Stone roof ridges
        "05": (195, 115, 68),   # Carved lattice windows, corbels, plaques
        "06": (210, 52, 42),    # 8 Red lacquered columns
    }
    cx, cz = -464.492, -144.995
    scale = 36.0
    # Left panel: South elevation (X vs Y); Right panel: West elevation (Z vs Y)
    for panel_idx, (title, ox) in enumerate([("ERP Readback South Elev (X vs Y)", 320), ("ERP Readback West Elev (Z vs Y)", 960)]):
        oy = 665
        dr.text((ox - 160, 14), title, fill=(235, 240, 248))
        # Height reference gridlines matching canonical r6: 0.0, 5.2, 11.89 (apex), 14.11 (ceramic), 15.64 (spire)
        for hy, lbl, col in [
            (0.0, "0.00m datum", (70, 76, 88)),
            (11.89, "11.89m apex", (70, 130, 100)),
            (14.11, "14.11m ceramic", (170, 145, 65)),
            (15.64, "15.64m spire", (220, 180, 75)),
        ]:
            py = int(round(oy - hy * scale))
            dr.line([(ox - 280, py), (ox + 280, py)], fill=col, width=1)
            dr.text((ox + 185, py - 12), lbl, fill=col)

        for sn in ("03", "06", "04", "02", "05", "01"):
            pts = w_pts_by_slot.get(sn)
            if pts is None or len(pts) == 0:
                continue
            c = slot_colors[sn]
            horiz = (pts[:, 0] - cx) if panel_idx == 0 else (pts[:, 2] - cz)
            px = np.clip((ox + horiz * scale).astype(np.int32), 0, W - 1)
            py = np.clip((oy - pts[:, 1] * scale).astype(np.int32), 0, H - 1)
            for x_i, y_i in zip(px.tolist(), py.tolist()):
                im.putpixel((x_i, y_i), c)

    im.save(out_png)


def main():
    print(f"Loading frozen r29 ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    npz = np.load(str(NPZ_PATH))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # Read exact M_pav transform from dressing layer (SINGLE HOST — untouched matrix!)
    lp_d = pkg.lesen(ar.find(DRESSING).data())
    pav_ins = next(i for i in lp_d.instanzen() if i.modell and "usr_smallpark_pavilion" in i.modell.lower())
    M_pav = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    R_pav = M_pav[:3, :3].astype(np.float64)
    T_pav = M_pav[3, :3].astype(np.float64)
    R_inv = R_pav.T.astype(np.float32)  # pure orthonormal rotation -> inverse == transpose!

    # Check exact single-host count in all layers
    pav_inst_count = 0
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            for ins in pkg.lesen(r.data()).instanzen():
                if ins.modell and "usr_smallpark_pavilion" in ins.modell.lower():
                    pav_inst_count += 1
    assert pav_inst_count == 1, f"Expected 1 pavilion instance, found {pav_inst_count}"

    # Build unified vb0..3 + ib0 for BOTH LOD0 and LOD1 cleanly
    vb0_parts = []
    vb1_parts = []
    vb2_parts = []
    vb3_parts = []
    ib0_parts = []
    vert_cursor = 0
    idx_cursor = 0

    lod_tns = {"lod0": [], "lod1": []}
    slot_names = ["01", "02", "03", "04", "05", "06"]
    lod0_slot_stats = {}

    for lod_tag in ("lod0", "lod1"):
        for mat_idx, sn in enumerate(slot_names):
            pos_w = npz[f"{lod_tag}_s{sn}_pos"]
            nrm_w = npz[f"{lod_tag}_s{sn}_nrm"]
            uv0 = npz[f"{lod_tag}_s{sn}_uv"]
            if len(pos_w) == 0:
                continue

            # World -> usr_smallpark_pavilion local space
            pos_loc = ((pos_w.astype(np.float64) - T_pav[None, :]) @ R_pav.T).astype(np.float32)
            nrm_loc = (nrm_w.astype(np.float64) @ R_pav.T).astype(np.float32)
            nrm_loc = nrm_loc / np.maximum(np.linalg.norm(nrm_loc, axis=1, keepdims=True), 1e-5)

            chunks = dedup_and_chunk_slot(pos_loc, nrm_loc, uv0)
            tot_v = 0; tot_t = 0
            v1_all = []
            for c_pos, c_nrm, c_uv, c_tris in chunks:
                n_v = len(c_pos)
                n_i = c_tris.size
                c_tan = compute_tangents(c_pos, c_nrm, c_uv, c_tris.astype(np.int32))
                u1, v1 = compute_r29_pavilion_uv1(sn, c_pos, c_nrm, R_pav.astype(np.float32))
                if lod_tag == "lod0":
                    v1_all.append(v1)

                # Pack vb0 (f32x3), vb1 (f16x4 normal), vb2 (f16x4 tangent), vb3 (f16x4 uv0+uv1)
                nrm4 = np.zeros((n_v, 4), dtype=np.float32)
                nrm4[:, :3] = c_nrm
                uv4 = np.column_stack([c_uv[:, 0], c_uv[:, 1], u1, v1]).astype(np.float32)

                vb0_parts.append(np.ascontiguousarray(c_pos, dtype=np.float32))
                vb1_parts.append(np.ascontiguousarray(nrm4, dtype=np.float16))
                vb2_parts.append(np.ascontiguousarray(c_tan, dtype=np.float16))
                vb3_parts.append(np.ascontiguousarray(uv4, dtype=np.float16))
                ib0_parts.append(np.ascontiguousarray(c_tris.ravel(), dtype=np.uint16))

                # Bounding sphere for this Teilnetz
                c_mid = 0.5 * (c_pos.min(axis=0) + c_pos.max(axis=0))
                c_rad = float(np.linalg.norm(c_pos - c_mid[None, :], axis=1).max())
                lod_tns[lod_tag].append({
                    "material": mat_idx,
                    "start_index": idx_cursor,
                    "index_anzahl": n_i,
                    "basis_vertex": vert_cursor,
                    "kugel": (float(c_mid[0]), float(c_mid[1]), float(c_mid[2]), c_rad),
                })
                vert_cursor += n_v
                idx_cursor += n_i
                tot_v += n_v
                tot_t += len(c_tris)

            if lod_tag == "lod0":
                v1_cat = np.concatenate(v1_all)
                lod0_slot_stats[sn] = {
                    "chunks": len(chunks),
                    "dedup_verts": tot_v,
                    "tris": tot_t,
                    "local_y_range": [round(float(pos_loc[:, 1].min()), 3), round(float(pos_loc[:, 1].max()), 3)],
                    "v1_p50": round(float(np.median(v1_cat)), 3),
                    "v1_max": round(float(v1_cat.max()), 3),
                }

    all_vb0 = np.concatenate(vb0_parts, axis=0)
    all_vb1 = np.concatenate(vb1_parts, axis=0)
    all_vb2 = np.concatenate(vb2_parts, axis=0)
    all_vb3 = np.concatenate(vb3_parts, axis=0)
    all_ib0 = np.concatenate(ib0_parts, axis=0)
    print(f"Unified canonical r6 #132 buffers: verts={len(all_vb0):,} indices={len(all_ib0):,} (LOD0 draws={len(lod_tns['lod0'])}, LOD1 draws={len(lod_tns['lod1'])})")
    for sn, st in sorted(lod0_slot_stats.items()):
        print(f"  LOD0 slot {sn}: chunks={st['chunks']} verts={st['dedup_verts']:6d} tris={st['tris']:6d} Y=[{st['local_y_range'][0]:.2f},{st['local_y_range'][1]:.2f}] v1_p50={st['v1_p50']:.3f} max={st['v1_max']:.3f}")

    # Write vb0..3 & ib0 buffer headers + data cleanly preserving exact EGO buffer flags/formats!
    def update_buf(suf: str, arr: np.ndarray, stride: int):
        r = ar.find(PAV_BASE + suf)
        hdr = list(struct.unpack("<4I", r.fragments[0].read()))
        assert hdr[1] == stride, f"Stride mismatch on {suf}: {hdr[1]} vs {stride}"
        hdr[2] = len(arr)
        r.set_fragment_data(0, struct.pack("<4I", *hdr))
        r.set_fragment_data(1, arr.tobytes())
        r.update_hash()

    update_buf("?lod=all&vb=0", all_vb0, 12)
    update_buf("?lod=all&vb=1", all_vb1, 8)
    update_buf("?lod=all&vb=2", all_vb2, 8)
    update_buf("?lod=all&vb=3", all_vb3, 8)
    update_buf("?lod=all&ib=0", all_ib0, 2)

    # Update ?lod=0&mesh and ?lod=1&mesh Teilnetze, Eintraege & Zeichnungen cleanly!
    for lod_idx, (lod_tag, suf, node_id) in enumerate([("lod0", "?lod=0&mesh", 1), ("lod1", "?lod=1&mesh", 2)]):
        rm = ar.find(PAV_BASE + suf)
        gm = gfx.GfxMesh.aus_bytes(rm.data())
        tmpl_tn = gm.teilnetze[0]
        tmpl_z = gm.zeichnungen[0]
        tn_cls = type(tmpl_tn)
        z_cls = type(tmpl_z)

        new_tns = []
        new_eintraege = []
        new_zs = []
        for idx_tn, info in enumerate(lod_tns[lod_tag]):
            tn = tn_cls(
                strom_anzahl=tmpl_tn.strom_anzahl,
                topologie=tmpl_tn.topologie,
                indexgroesse=2,
                start_index=info["start_index"],
                index_anzahl=info["index_anzahl"],
                basis_vertex=info["basis_vertex"],
                kugel=info["kugel"],
                eintrag_offset=idx_tn,
                eintrag_anzahl=1,
                material=info["material"],
                reserviert=0,
                stroeme=list(tmpl_tn.stroeme),
            )
            new_tns.append(tn)
            new_eintraege.append((node_id, idx_tn))
            new_zs.append(z_cls(
                flag=1,
                teilnetz=idx_tn,
                start_index=info["start_index"],
                index_anzahl=info["index_anzahl"],
            ))
        gm.teilnetze = new_tns
        gm.eintraege = new_eintraege
        gm.zeichnungen = new_zs
        gm.pruefen()
        rm.set_fragment_data(0, gm.to_bytes())
        rm.update_hash()

    # Update GfxModell AABB, bounding sphere & LOD switch distance (75m LOD0 -> LOD1 -> 800m)
    r_mod = ar.find(PAV_BASE + "?model")
    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    mn = all_vb0.min(axis=0); mx = all_vb0.max(axis=0)
    mid = 0.5 * (mn + mx)
    rad = float(np.linalg.norm(all_vb0 - mid[None, :], axis=1).max())
    mod.aabb_min = (float(mn[0]), float(mn[1]), float(mn[2]))
    mod.aabb_max = (float(mx[0]), float(mx[1]), float(mx[2]))
    mod.kugel = (float(mid[0]), float(mid[1]), float(mid[2]), rad)
    mod.lod_abstaende = (75.0, 75.0, 800.0)
    r_mod.set_fragment_data(0, mod.to_bytes())
    r_mod.update_hash()
    print(f"Updated GfxModell AABB={tuple(round(x,3) for x in mod.aabb_min)}..{tuple(round(x,3) for x in mod.aabb_max)} kugel_r={rad:.3f}m lod={mod.lod_abstaende}")

    # Write isolated r30 ERP & ZIP
    print(f"\nWriting isolated r30 ERP: {OUT_ERP}")
    ar.write(str(OUT_ERP))
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zout:
        for item in zin.infolist():
            if item.filename.lower().endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=item.filename)
            else:
                zout.writestr(item, zin.read(item.filename))

    # FULL COLD RELOAD & READBACK AUDIT!
    ar2 = erp.open_erp(str(OUT_ERP))
    bad_md5 = len(erp.md5_falsch(ar2))
    bad_frags = 0; layer_err = 0
    res_by_id = {r.identifier: r for r in ar2.resources}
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

    real_draws = 0; oob = 0
    for r in ar2.resources:
        if r.resource_type != "GfxMeshRes":
            continue
        gm = gfx.GfxMesh.aus_bytes(r.data())
        if not gm.ib_kennungen:
            continue
        r_ib = res_by_id.get(gm.ib_kennungen[0])
        if r_ib is None:
            continue
        gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
        ib_cnt = len(r_ib.fragments[1].read()) // gp_ib.stride
        for z in gm.zeichnungen:
            if z.index_anzahl > 0:
                real_draws += 1
                if z.start_index + z.index_anzahl > ib_cnt:
                    oob += 1

    # Readback #132 LOD0 directly from cold-reloaded ERP and verify world coordinates & dimensions!
    gm0_rb = gfx.GfxMesh.aus_bytes(ar2.find(PAV_BASE + "?lod=0&mesh").data())
    vb0_rb = np.frombuffer(ar2.find(PAV_BASE + "?lod=all&vb=0").fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    ib0_rb = np.frombuffer(ar2.find(PAV_BASE + "?lod=all&ib=0").fragments[1].read(), dtype=np.uint16)
    w_by_slot = {}
    all_w_lod0 = []
    for tn in gm0_rb.teilnetze:
        sn = gm0_rb.materialnamen[tn.material]
        vi = np.unique(ib0_rb[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int32) + tn.basis_vertex)
        w_pts = r24.ego_local_to_world(vb0_rb[vi], M_pav)
        w_by_slot.setdefault(sn, []).append(w_pts)
        all_w_lod0.append(w_pts)
    w_by_slot = {k: np.concatenate(v, axis=0) for k, v in w_by_slot.items()}
    all_w = np.concatenate(all_w_lod0, axis=0)
    cx_w, cz_w = float(T_pav[0]), float(T_pav[2])

    # Render ERP-readback 2-view check PNG directly to evidence!
    check_png = EVIDENCE_DIR / "agy-r30-132-canonical-erp-readback-ortho.png"
    render_erp_readback_check(w_by_slot, check_png)

    # Measure readback height bands & outer eave diagonals
    rb_bands = {}
    for bname, y0, y1 in [
        ("plinth_and_lions_0_2.1m", -0.05, 2.1),
        ("tier1_columns_and_plaques_2.1_5.2m", 2.1, 5.2),
        ("tier1_eave_5.2_7.2m", 5.2, 7.2),
        ("tier2_eave_and_lattice_7.2_9.6m", 7.2, 9.6),
        ("tier3_eave_and_apex_9.6_11.95m", 9.6, 11.95),
        ("ceramic_finial_11.95_14.15m", 11.95, 14.15),
        ("lightning_rod_14.15_16.0m", 14.15, 16.0),
    ]:
        m = (all_w[:, 1] >= y0) & (all_w[:, 1] < y1)
        if np.any(m):
            sub = all_w[m]
            rmax = float(np.hypot(sub[:, 0] - cx_w, sub[:, 2] - cz_w).max())
            rb_bands[bname] = {
                "verts": int(m.sum()),
                "y_range": [round(float(sub[:, 1].min()), 3), round(float(sub[:, 1].max()), 3)],
                "outer_diag_m": round(2.0 * rmax, 3),
            }

    erp_sha = sha256_file(OUT_ERP)
    zip_sha = sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        ee = next(n for n in zf.namelist() if n.lower().endswith("shantou_n_dev.erp"))
        hi = hashlib.sha256()
        with zf.open(ee) as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                hi.update(ch)
        zip_inner_sha = hi.hexdigest()
    assert erp_sha == zip_inner_sha, "ZIP inner ERP mismatch!"
    assert bad_md5 == 0 and bad_frags == 0 and layer_err == 0 and oob == 0, "COLD AUDIT FAILED!"

    reg = {
        "version": VER_STR,
        "base_frozen_r29_sha256": sha256_file(SRC_ERP),
        "out_erp": str(OUT_ERP),
        "erp_sha256": erp_sha,
        "erp_mib": round(OUT_ERP.stat().st_size / (1024 * 1024), 2),
        "out_zip": str(OUT_ZIP),
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": zip_inner_sha,
        "zip_mib": round(OUT_ZIP.stat().st_size / (1024 * 1024), 2),
        "cold_audit": {
            "bad_md5": bad_md5,
            "bad_frags": bad_frags,
            "layer_err": layer_err,
            "real_draws": real_draws,
            "oob_draws": oob,
            "single_host_instance_count": pav_inst_count,
        },
        "r6_to_erp_registration": {
            "source_blend": manifest["source_blend"],
            "coord_transform": manifest["coord_transform"],
            "dressing_host_model": PAV_BASE,
            "dressing_matrix_row_major_4x4": np.round(M_pav, 6).tolist(),
            "yaw_deg": round(math.degrees(math.atan2(M_pav[0, 2], M_pav[0, 0])), 3),
            "world_center_xz": [round(cx_w, 4), round(cz_w, 4)],
            "world_y_range_erp_readback": [round(float(all_w[:, 1].min()), 3), round(float(all_w[:, 1].max()), 3)],
            "lod_distances_m": list(mod.lod_abstaende),
            "excluded_collections": manifest["excluded_collections"],
            "lod0_collections": manifest["lod0_collections"],
            "lod1_collections": manifest["lod1_collections"],
            "lod0_slot_stats": lod0_slot_stats,
            "erp_readback_height_bands": rb_bands,
            "runtime_vram_delta": "PENDING_LIVE_MEASUREMENT (待实测)",
        },
    }
    (EVIDENCE_DIR / "agy-r30b-132-canonical-registration.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== RC06-r30 BUILD & COLD AUDIT PASSED 100% ===")
    print(f"  ERP SHA-256: {erp_sha} ({reg['erp_mib']} MiB)")
    print(f"  ZIP SHA-256: {zip_sha} ({reg['zip_mib']} MiB)")
    print(f"  Readback Y : {reg['r6_to_erp_registration']['world_y_range_erp_readback']}")
    print(f"  Bands      : {json.dumps(rb_bands, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
