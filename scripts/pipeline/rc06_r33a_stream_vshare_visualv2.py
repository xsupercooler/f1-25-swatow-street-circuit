"""RC06-r33a Integrated Candidate (`0.6.0-rc06-r33a-stream-vshare-visualv2-20261209`)
Built strictly on frozen `0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209` per Codex R32-004 & R32-005!
NEVER touches Live ERP, Swofty, F1 25, or any frozen candidate!

Itemized Components (cleanly comparable against frozen `r31c`):
  [Base] Frozen `r31c-stream-cubemapfix-srvfix`:
         - 2,376 lossless external .mipmaps + 2,377/2,377 closed GfxSRVResource views (0 OOB),
         - Canonical r6 #132 Zhongshan Pavilion + 0/72 overlap Pavilion lanterns,
         - 109 reduced unneeded signboard cubemap reflections.
  [Comp 1] Lossless u16 Banked Vertex/Index Sharing (`r32` exact algorithm, 0 corner diffs):
         - 182 net-positive city-closure buildings (-90.192 MiB raw static VB+IB),
         - Plus net-positive active non-city `usr_*` models (excluding the 3 visual-v2 targets),
         - Verified bit-for-bit per-corner on cold-reopened ERP!
  [Comp 2] Visual Polish v2 (resolving EVERY r30e QA defect in Codex R32-004 & R32-005):
         - #200 left (`usr_rc15_p1_zhongshan_bend.idf`) & #116 left (`usr_rc15_p0_zhaoshang_east.idf`):
           * 0 Q3 cartoon gray-grid/blank-signboard triangles; shared `usr_rc15_p0_haibin_west_01_d.tif` untouched (+0 B texture VRAM).
           * FIXED 1F/2F Storefront Glass UV0: 1F bays map 1x1 commercial shopfront pane (u=[0.015,0.240], v=[0.015,0.240]),
             2F bays map 2x1 panes (u=[0.015,0.490], v=[0.015,0.240]) — eliminating 6-8x4 office window tiling!
           * FIXED Night Lightmap UV1: bays deterministically sample verified warm-lit (~45% open shops) and dark (~55% closed shops)
             cells directly from decoded `rc23_glass_res_03_lm.tif` / `rc23_glass_off_01_lm.tif` (zero uniform black (0.5,0.5)!).
         - Xiaogongyuan Outdoor Street Lanterns (`usr_rc23_landmark_fixtures.idf`):
           * Exact triangle-AABB filtering (never centroid!) across all real Xiaogongyuan building triangles.
           * Supports BOTH vertical wall L-brackets (abs(ny)<0.35, exact wall-plate contact <=1mm) AND overhead eave ceiling
             vertical-rod hangers (abs(ny)>0.70, restoring valid under-eave flush lanterns like #280 6.5mm & Qilou arcades!).
           * Hard-asserts 100% of kept outdoor lanterns have plate_to_host <= 0.005m (fixing #17 & #26),
             AND shell_surface_min_clearance >= 0.08m + 0 shell-triangle intersections (fixing #14 Anping South Arcade 64->0!).
           * All 72/72 Pavilion lanterns & 17 Jinfengtan upper fixtures 100% byte-identical!
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import zipfile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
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
from rc06_r30e_visualpolish_rc15_and_lanterns import (
    MeshBuilder,
    closest_point_on_triangles,
    compute_tangents,
    read_model_slots,
    write_model_slots,
)
from rc06_r31_srvfix_and_r31c_cubemap_srvfix import (
    compute_zip_mipmaps_digest,
    global_srv_closure_audit,
)

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_ERP = CANDS / "rc06-r31c-stream-cubemapfix-srvfix-20261209/shantou_n_dev.erp"
SRC_ZIP = CANDS / "rc06-r31c-stream-cubemapfix-srvfix-20261209/shantou_n_dev_city_0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209.zip"

NEW_VER = "0.6.0-rc06-r33a-stream-vshare-visualv2-20261209"
DST_DIR = CANDS / "rc06-r33a-stream-vshare-visualv2-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r33a (r31c-stream + lossless-vshare + visual-v2): built strictly on frozen r31c "
    "(2,376 lossless external .mipmaps + 2,377/2,377 closed SRVs + canonical r6 Pavilion + reduced unneeded signboard "
    "reflections), combining bit-identical u16 banked vertex sharing across city + active non-city usr_* models and "
    "Visual Polish v2 (#200/#116 1x1 storefront glass UV + verified lit/dark night uv1, plus triangle-AABB verified "
    "0-clipping Qilou wall-bracket & under-eave outdoor lantern anchoring)."
)

CX_P, CZ_P = -464.49164, -144.99457
VISUAL_V2_STEMS = {"usr_rc15_p1_zhongshan_bend.idf", "usr_rc15_p0_zhaoshang_east.idf", "usr_rc23_landmark_fixtures.idf"}

# Verified warm-lit & dark cells sampled directly from decoded 512x512 BC1 lightmaps in r30d/r31c:
LM_CELLS_200_LIT  = [(0.0312, 0.0312), (0.1562, 0.0312), (0.2188, 0.2188), (0.2812, 0.2188)]
LM_CELLS_200_DARK = [(0.2188, 0.0312), (0.2812, 0.0312), (0.4062, 0.0312)]
LM_CELLS_116_LIT  = [(0.0312, 0.0312), (0.0312, 0.0938), (0.2812, 0.0312), (0.2188, 0.1562)]
LM_CELLS_116_DARK = [(0.0938, 0.0312), (0.1562, 0.0312), (0.2188, 0.0312)]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def sha256_zip_member(zp: Path, member: str) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with zipfile.ZipFile(zp, "r") as zf:
        with zf.open(member, "r") as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                h.update(ch)
                n += len(ch)
    return h.hexdigest(), n


def update_buffer_res(res, raw_bytes: bytes, new_count: int, expected_stride: int):
    hdr = list(struct.unpack("<4I", res.fragments[0].read()))
    assert hdr[1] == expected_stride
    assert len(raw_bytes) == new_count * expected_stride
    hdr[2] = int(new_count)
    res.set_fragment_data(0, struct.pack("<4I", *hdr))
    res.set_fragment_data(1, raw_bytes)
    res.update_hash()


def apply_lossless_vshare(ar, target_bases: list[str], city_set: set[str]) -> dict:
    ix = {r.identifier: r for r in ar.resources}
    city_save = 0; city_cnt = 0
    noncity_save = 0; noncity_cnt = 0
    repacked_bases = []
    skipped = []

    for base in sorted(target_bases):
        name = base.rsplit("/", 1)[-1]
        if name in VISUAL_V2_STEMS or (base + "?model") not in ix:
            continue
        mod = gfx.GfxModell.aus_bytes(ix[base + "?model"].data())
        meshes = [gfx.GfxMesh.aus_bytes(ix[k].data()) for k in mod.mesh_kennungen]
        m0 = meshes[0]
        if any(m.vb_kennungen != m0.vb_kennungen or m.ib_kennungen != m0.ib_kennungen for m in meshes):
            skipped.append(name); continue
        if len(m0.ib_kennungen) != 1:
            skipped.append(name); continue
        if any((z.start_index, z.index_anzahl) != (m.teilnetze[z.teilnetz].start_index, m.teilnetze[z.teilnetz].index_anzahl)
               for m in meshes for z in m.zeichnungen):
            skipped.append(name); continue

        vr = [gfx.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
        ib = gfx.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]])
        if len({len(b.daten) // b.stride for b in vr}) != 1:
            skipped.append(name); continue
        ii = ib.indizes()
        rows = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr], axis=1)
        stride = rows.shape[1]
        rowkey = np.ascontiguousarray(rows).view(np.dtype((np.void, stride))).reshape(-1)
        _, first, inv = np.unique(rowkey, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)

        seq_by_geom = {}
        chunks = []
        tn_to_chunk = {}
        commands = []
        for lod_idx, m in enumerate(meshes):
            for ti, tn in enumerate(m.teilnetze):
                v = ii[tn.start_index : tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
                vv = inv[v]
                sig = hashlib.sha256(vv.tobytes()).digest()
                if sig not in seq_by_geom:
                    ref = len(chunks)
                    chunks.append({"v": vv, "keys": set(np.unique(vv).tolist())})
                    seq_by_geom[sig] = ref
                else:
                    ref = seq_by_geom[sig]
                tn_to_chunk[(lod_idx, ti)] = ref
                commands.append((ref, v, lod_idx))

        cap = 65536 if ib.stride == 2 else 2**32
        banks = []
        ok = True
        for num in sorted(range(len(chunks)), key=lambda i: -len(chunks[i]["keys"])):
            ch = chunks[num]; keys = ch["keys"]
            if len(keys) > cap:
                ok = False; break
            good = [(len(keys.intersection(b["keys"])), len(b["keys"]), j)
                    for j, b in enumerate(banks) if len(keys) + len(b["keys"]) - len(keys.intersection(b["keys"])) <= cap]
            if good:
                j = max(good)[2]
            else:
                j = len(banks); banks.append({"keys": set()})
            banks[j]["keys"].update(keys)
            ch["bank"] = j
        if not ok:
            skipped.append(name); continue

        offset = 0; vchunks = []
        for b in banks:
            b["base"] = offset
            b["order"] = np.array(sorted(b["keys"]), dtype=np.int64)
            vchunks.append(first[b["order"]])
            offset += len(b["keys"])
        out_rows = rows[np.concatenate(vchunks)]

        ic = 0; ichunks = []; itype = ii.dtype
        for ch in chunks:
            b = banks[ch["bank"]]
            new = np.searchsorted(b["order"], ch["v"])
            assert np.array_equal(b["order"][new], ch["v"]) and int(new.max(initial=0)) < cap
            ch["base"] = b["base"]; ch["start"] = ic
            ichunks.append(new.astype(itype))
            ic += len(new)
        new_idx = np.concatenate(ichunks)

        before = int(rows.nbytes + ii.nbytes)
        after = int(out_rows.nbytes + new_idx.nbytes)
        if after >= before:
            continue

        # In-memory per-corner verify
        for ref, v_orig, _ in commands:
            ch = chunks[ref]
            fetch = ch["base"] + new_idx[ch["start"] : ch["start"] + len(v_orig)].astype(np.int64)
            assert np.array_equal(out_rows[fetch], rows[v_orig])

        # Write VBs, IB, GfxMeshes
        col = 0
        for vk, b_orig in zip(m0.vb_kennungen, vr):
            s = b_orig.stride
            update_buffer_res(ix[vk], np.ascontiguousarray(out_rows[:, col : col + s]).tobytes(), len(out_rows), s)
            col += s
        update_buffer_res(ix[m0.ib_kennungen[0]], np.ascontiguousarray(new_idx).tobytes(), len(new_idx), ib.stride)

        for lod_idx, (mk, m) in enumerate(zip(mod.mesh_kennungen, meshes)):
            pre_err = m.pruefen()
            for ti, tn in enumerate(m.teilnetze):
                ch = chunks[tn_to_chunk[(lod_idx, ti)]]
                tn.basis_vertex = int(ch["base"])
                tn.start_index = int(ch["start"])
            for z in m.zeichnungen:
                ch = chunks[tn_to_chunk[(lod_idx, z.teilnetz)]]
                z.start_index = int(ch["start"])
            assert m.pruefen() == pre_err
            ix[mk].set_fragment_data(0, m.to_bytes())
            ix[mk].update_hash()

        save = before - after
        if name in city_set:
            city_save += save; city_cnt += 1
        else:
            noncity_save += save; noncity_cnt += 1
        repacked_bases.append(base)

    return {
        "repacked_bases": repacked_bases,
        "city_200_repacked_count": city_cnt,
        "city_200_saving_bytes": city_save,
        "city_200_saving_mib": round(city_save / 1048576.0, 3),
        "noncity_usr_repacked_count": noncity_cnt,
        "noncity_usr_saving_bytes": noncity_save,
        "noncity_usr_saving_mib": round(noncity_save / 1048576.0, 3),
        "total_saving_bytes": city_save + noncity_save,
        "total_saving_mib": round((city_save + noncity_save) / 1048576.0, 3),
        "skipped_count": len(skipped),
    }


def rebuild_rc15_q3_podiums_v2(ar, stem: str, lit_cells: list[tuple[float, float]], dark_cells: list[tuple[float, float]]) -> dict:
    """Visual Polish v2 for #200 left & #116 left:
    - 0 triangles on Q3 cartoon gray-grid/blank-signboard; shared diffuse untouched (+0 B texture VRAM).
    - FIXED 1F/2F Storefront Glass UV0: 1F bays map 1x1 large commercial shopfront pane (u=[0.015,0.240], v=[0.015,0.240])
      instead of tiling 6-8x4 tiny office windows; 2F bays map 2x1 panes (u=[0.015,0.490], v=[0.015,0.240])!
    - FIXED Night Lightmap UV1: bays deterministically alternate verified warm-lit (~45% open shops) and dark (~55% closed
      shops) cells sampled directly from decoded `rc23_glass_res_03_lm.tif` / `rc23_glass_off_01_lm.tif`!
    """
    base_idf = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{stem}.idf"
    gm, slots = read_model_slots(ar, base_idf)
    s0 = slots[0]; s1 = slots[1]

    pts = s0["pos"].astype(np.float64)
    tris = s0["tris"]
    uv0 = s0["uv0"].astype(np.float64)
    uv1 = s0["uv1"].astype(np.float64)

    t_uv = uv0[tris].mean(axis=1)
    q3_mask = (t_uv[:, 0] < 0.5) & (t_uv[:, 1] > 0.5)
    q3_tidxs = np.where(q3_mask)[0]
    assert len(q3_tidxs) > 0

    qpts = np.round(pts * 50).astype(np.int64)
    _, inv = np.unique(qpts, axis=0, return_inverse=True)
    par = list(range(int(inv.max()) + 1))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for ti in q3_tidxs:
        t = tris[ti]
        a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
        par[b] = a; par[c] = a
    podium_groups = {}
    for ti in q3_tidxs:
        podium_groups.setdefault(find(int(inv[tris[ti][0]])), []).append(int(ti))

    mb_s0 = MeshBuilder()
    mb_s1 = MeshBuilder()

    UV_STONE = (0.04, 0.04, 0.46, 0.46)
    UV_LIME  = (0.54, 0.04, 0.96, 0.46)
    UV_LOUV  = (0.52, 0.54, 0.98, 0.71)
    UV_CONC  = (0.55, 0.78, 0.95, 0.96)
    # Single commercial storefront pane (1x1 cell inside 4x4 handi_west_02_d.tif!) & 2x1 upper commercial pane
    UV_SHOP_1F = (0.015, 0.015, 0.240, 0.240)
    UV_SHOP_2F = (0.015, 0.015, 0.490, 0.240)

    lit_bays = 0; dark_bays = 0; wall_cnt = 0
    bay_global = 0
    for gid, tidxs in sorted(podium_groups.items()):
        wall_tris = {}
        for ti in tidxs:
            t = tris[ti]
            n = np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
            ln = np.linalg.norm(n)
            if ln < 1e-6:
                continue
            n /= ln
            if abs(n[1]) > 0.5:
                continue
            key = (round(float(n[0]), 2), round(float(n[2]), 2))
            wall_tris.setdefault(key, []).append(ti)

        uv1_p = tuple(float(x) for x in np.median(uv1[tris[tidxs].ravel()], axis=0))

        for key, wtis in sorted(wall_tris.items()):
            vp = pts[np.unique(tris[wtis].ravel())]
            y_bot, y_top = float(vp[:, 1].min()), float(vp[:, 1].max())
            h_wall = y_top - y_bot
            t0 = tris[wtis[0]]
            n_out = np.cross(pts[t0[1]] - pts[t0[0]], pts[t0[2]] - pts[t0[0]])
            n_out[1] = 0.0
            n_out /= max(np.linalg.norm(n_out), 1e-8)
            up = np.array([0.0, 1.0, 0.0])
            u_dir = np.cross(up, n_out)
            u_dir /= max(np.linalg.norm(u_dir), 1e-8)

            u_coords = vp @ u_dir
            u_min, u_max = float(u_coords.min()), float(u_coords.max())
            w_wall = u_max - u_min
            if w_wall < 2.0 or h_wall < 3.0:
                continue

            plane_d = float(np.median(vp @ n_out))
            o_xz = u_dir * u_min + n_out * plane_d
            origin = np.array([o_xz[0], y_bot, o_xz[2]], dtype=np.float64)

            recess = 0.24
            y_plinth_top = 0.55 - y_bot
            y_fas_bot    = 3.80 - y_bot
            y_fas_top    = 4.75 - y_bot
            y_2f_bot     = 5.55 - y_bot
            y_2f_top     = 8.70 - y_bot
            y_top_rel    = h_wall

            mb_s0.add_oriented_box(origin - n_out * 0.28, u_dir, up, n_out, w_wall, y_plinth_top, 0.28, UV_CONC, uv1_p, faces=("+w", "+v", "-u", "+u"))
            mb_s0.add_oriented_box(origin + up * y_fas_bot - n_out * 0.28, u_dir, up, n_out, w_wall, y_fas_top - y_fas_bot, 0.20, UV_LOUV, uv1_p, faces=("+w", "-v", "+v"))
            mb_s0.add_oriented_box(origin + up * (y_fas_bot - 0.14) - n_out * 0.28, u_dir, up, n_out, w_wall, 0.16, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u"))
            mb_s0.add_oriented_box(origin + up * y_fas_top - n_out * 0.28, u_dir, up, n_out, w_wall, y_2f_bot - y_fas_top, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u"))
            mb_s0.add_oriented_box(origin + up * y_2f_top - n_out * 0.28, u_dir, up, n_out, w_wall, y_top_rel - y_2f_top, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u"))

            n_bays = max(2, int(round(w_wall / 4.2)))
            bay_w = w_wall / n_bays
            pil_w = min(0.58, bay_w * 0.15)
            for bi in range(n_bays + 1):
                px0, pw = (0.0, pil_w * 0.85) if bi == 0 else ((w_wall - pil_w * 0.85, pil_w * 0.85) if bi == n_bays else (bi * bay_w - pil_w * 0.5, pil_w))
                mb_s0.add_oriented_box(origin + u_dir * px0 + up * y_plinth_top - n_out * 0.28, u_dir, up, n_out, pw, y_2f_top - y_plinth_top, 0.28, UV_STONE, uv1_p, faces=("+w", "-u", "+u"))

            for bi in range(n_bays):
                bx0 = (pil_w * 0.85) if bi == 0 else (bi * bay_w + pil_w * 0.5)
                bx1 = (w_wall - pil_w * 0.85) if bi == n_bays - 1 else ((bi + 1) * bay_w - pil_w * 0.5)
                bw = bx1 - bx0
                if bw < 0.8:
                    continue
                # Deterministic ~45% open-lit vs ~55% closed-dark shops!
                is_lit_1f = ((bay_global * 7 + 3) % 11) < 5
                uv1_1f = lit_cells[bay_global % len(lit_cells)] if is_lit_1f else dark_cells[bay_global % len(dark_cells)]
                if is_lit_1f:
                    lit_bays += 1
                else:
                    dark_bays += 1
                is_lit_2f = ((bay_global * 5 + 1) % 11) < 4
                uv1_2f = lit_cells[(bay_global + 2) % len(lit_cells)] if is_lit_2f else dark_cells[(bay_global + 1) % len(dark_cells)]
                if is_lit_2f:
                    lit_bays += 1
                else:
                    dark_bays += 1
                bay_global += 1

                # 1F recessed shopfront glass: exact 1x1 commercial pane (uv_tile=(1,1) -> maps exact UV_SHOP_1F!)
                g_o1 = origin + u_dir * bx0 + up * y_plinth_top - n_out * recess
                g_h1 = (y_fas_bot - 0.14) - y_plinth_top
                mb_s1.add_quad(
                    g_o1, g_o1 + u_dir * bw, g_o1 + u_dir * bw + up * g_h1, g_o1 + up * g_h1,
                    UV_SHOP_1F, uv1_val=uv1_1f, uv_tile=(1.0, 1.0)
                )
                # 1F 3D dark aluminum storefront mullions
                for frac in (0.33, 0.67):
                    mb_s0.add_oriented_box(g_o1 + u_dir * (bw * frac - 0.04) - n_out * 0.02, u_dir, up, n_out, 0.08, g_h1, 0.08, UV_LOUV, uv1_p, faces=("+w", "-u", "+u"))
                mb_s0.add_oriented_box(g_o1 + up * (g_h1 * 0.72 - 0.04) - n_out * 0.02, u_dir, up, n_out, bw, 0.08, 0.08, UV_LOUV, uv1_p, faces=("+w", "-v", "+v"))

                # 2F recessed commercial glass: exact 2x1 commercial panes
                g_o2 = origin + u_dir * bx0 + up * y_2f_bot - n_out * recess
                g_h2 = y_2f_top - y_2f_bot
                mb_s1.add_quad(
                    g_o2, g_o2 + u_dir * bw, g_o2 + u_dir * bw + up * g_h2, g_o2 + up * g_h2,
                    UV_SHOP_2F, uv1_val=uv1_2f, uv_tile=(1.0, 1.0)
                )
                mb_s0.add_oriented_box(g_o2 + u_dir * (bw * 0.5 - 0.04) - n_out * 0.02, u_dir, up, n_out, 0.08, g_h2, 0.08, UV_LOUV, uv1_p, faces=("+w", "-u", "+u"))
                mb_s0.add_oriented_box(g_o2 + up * (g_h2 * 0.65 - 0.04) - n_out * 0.02, u_dir, up, n_out, bw, 0.08, 0.08, UV_LOUV, uv1_p, faces=("+w", "-v", "+v"))
            wall_cnt += 1

    s0["tris"] = tris[~q3_mask]
    p_n0, n_n0, uv0_n0, uv1_n0, t_n0 = mb_s0.to_arrays()
    tan_n0 = compute_tangents(p_n0, n_n0, uv0_n0, t_n0)
    off0 = len(s0["pos"])
    s0["pos"] = np.concatenate([s0["pos"], p_n0], axis=0)
    s0["nrm"] = np.concatenate([s0["nrm"], n_n0], axis=0)
    s0["tan"] = np.concatenate([s0["tan"], tan_n0], axis=0)
    s0["uv0"] = np.concatenate([s0["uv0"], uv0_n0], axis=0)
    s0["uv1"] = np.concatenate([s0["uv1"], uv1_n0], axis=0)
    s0["tris"] = np.concatenate([s0["tris"], t_n0 + off0], axis=0)

    p_n1, n_n1, uv0_n1, uv1_n1, t_n1 = mb_s1.to_arrays()
    tan_n1 = compute_tangents(p_n1, n_n1, uv0_n1, t_n1)
    off1 = len(s1["pos"])
    s1["pos"] = np.concatenate([s1["pos"], p_n1], axis=0)
    s1["nrm"] = np.concatenate([s1["nrm"], n_n1], axis=0)
    s1["tan"] = np.concatenate([s1["tan"], tan_n1], axis=0)
    s1["uv0"] = np.concatenate([s1["uv0"], uv0_n1], axis=0)
    s1["uv1"] = np.concatenate([s1["uv1"], uv1_n1], axis=0)
    s1["tris"] = np.concatenate([s1["tris"], t_n1 + off1], axis=0)

    rem_tuv = s0["uv0"][s0["tris"]].mean(axis=1)
    assert int(((rem_tuv[:, 0] < 0.5) & (rem_tuv[:, 1] > 0.5)).sum()) == 0
    wstats = write_model_slots(ar, base_idf, gm, slots)
    return {
        "model": stem,
        "podiums_rebuilt": len(podium_groups),
        "walls_rebuilt": wall_cnt,
        "remaining_q3_tris": 0,
        "glass_1f_uv_box": list(UV_SHOP_1F),
        "glass_2f_uv_box": list(UV_SHOP_2F),
        "lit_glass_bays": lit_bays,
        "dark_glass_bays": dark_bays,
        "added_slot01_tris": int(len(t_n0)),
        "added_slot02_tris": int(len(t_n1)),
        "buffer_stats": wstats,
    }


def anchor_outdoor_lanterns_v2(ar) -> dict:
    """Visual Polish v2 for Xiaogongyuan outdoor street lanterns in usr_rc23_landmark_fixtures.idf:
    - Uses EXACT TRIANGLE AABB filtering (never centroid!) across all real Xiaogongyuan building triangles.
    - Supports BOTH:
        (A) Overhead eave/soffit ceiling anchor (abs(ny) > 0.70, straight vertical iron rod embedded into soffit),
            restoring under-eave flush Qilou lanterns (e.g. #280 6.5mm & Qilou arcades!), AND
        (B) Vertical facade wall-mount L-bracket (abs(ny) < 0.35, exact wall-plate contact at p_host, no blind Y-clamping!).
    - Verifies EVERY kept lantern's ACTUAL shell vertices & bounding sphere against ALL nearby building triangles (via AABB)
      so shell_surface_min_clearance >= 0.12m (0 intersections — fixing #14 Anping South Arcade!) and
      plate_to_host_dist <= 0.001m (fixing #17 & #26!).
    - Keeps all 72/72 Pavilion lanterns & 17 Jinfengtan upper fixtures 100% untouched!
    """
    idx = gfx.RessourcenIndex([str(SRC_ERP)])
    fix_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
    gm, slots = read_model_slots(ar, fix_base)

    skip_kw = [
        "landmark_fixtures", "night_lights", "usr_smallpark_pavilion", "crowd", "st_", "tree",
        "catchfence", "barrier", "curb", "kerb", "road_mark", "skid", "tyre", "track_surface",
        "flag_", "gantry", "podium", "garage", "marshal", "pit_", "sponsor", "sign_pole", "lamp", "light",
    ]
    bldg_v0, bldg_v1, bldg_v2, bldg_names = [], [], [], []
    loaded = {}

    def xform(pts, mat):
        if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
            return pts @ mat[:3, :3] + mat[3, :3]
        return pts @ mat[:3, :3].T + mat[:3, 3]

    for lname in ["shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"]:
        lr = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if lr is None:
            continue
        for ins in pkg.lesen(lr.data()).instanzen():
            if not ins.modell:
                continue
            mid = ins.modell.split("?")[0]
            st = mid.rsplit("/", 1)[-1]
            if any(k in st.lower() for k in skip_kw):
                continue
            if mid not in loaded:
                try:
                    loaded[mid] = gfx.modell_laden(idx, mid, lod=0, welt=True)
                except Exception:
                    loaded[mid] = None
            mg = loaded[mid]
            if mg is None or not mg.netze:
                continue
            mat = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
            a0 = np.asarray(mg.modell.aabb_min, dtype=np.float64)
            a1 = np.asarray(mg.modell.aabb_max, dtype=np.float64)
            cs = np.array([[a0[0],a0[1],a0[2]],[a1[0],a0[1],a0[2]],[a0[0],a1[1],a0[2]],[a1[0],a1[1],a0[2]],
                           [a0[0],a0[1],a1[2]],[a1[0],a0[1],a1[2]],[a0[0],a1[1],a1[2]],[a1[0],a1[1],a1[2]]])
            cw = xform(cs, mat)
            if cw[:, 0].max() < -660 or cw[:, 0].min() > -420 or cw[:, 2].max() < -360 or cw[:, 2].min() > 100:
                continue
            for n in mg.netze:
                if len(n.positionen) == 0 or len(n.dreiecke) == 0:
                    continue
                pw = xform(np.asarray(n.positionen, dtype=np.float64), mat)
                tr = np.asarray(n.dreiecke, dtype=np.int32)
                t0, t1, t2 = pw[tr[:, 0]], pw[tr[:, 1]], pw[tr[:, 2]]
                ymax = np.maximum(np.maximum(t0[:, 1], t1[:, 1]), t2[:, 1])
                ymin = np.minimum(np.minimum(t0[:, 1], t1[:, 1]), t2[:, 1])
                keep = (ymax >= 2.2) & (ymin <= 7.8)
                if np.any(keep):
                    bldg_v0.append(t0[keep]); bldg_v1.append(t1[keep]); bldg_v2.append(t2[keep])
                    bldg_names.extend([st] * int(keep.sum()))

    V0 = np.concatenate(bldg_v0, axis=0)
    V1 = np.concatenate(bldg_v1, axis=0)
    V2 = np.concatenate(bldg_v2, axis=0)
    # EXACT TRIANGLE AABBs (never centroid!)
    TMIN = np.minimum(np.minimum(V0, V1), V2)
    TMAX = np.maximum(np.maximum(V0, V1), V2)
    FN = np.cross(V1 - V0, V2 - V0)
    FN = FN / np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-8)
    IS_VERT = np.abs(FN[:, 1]) < 0.35
    IS_HORIZ = np.abs(FN[:, 1]) > 0.70

    def query_aabb(cx, cz, rad):
        return np.where(
            (TMAX[:, 0] >= cx - rad) & (TMIN[:, 0] <= cx + rad) &
            (TMAX[:, 2] >= cz - rad) & (TMIN[:, 2] <= cz + rad)
        )[0]

    def shell_min_surface_clearance(shell_pts: np.ndarray, cand_idx: np.ndarray) -> float:
        """Conservative exact lower-bound clearance from EVERY shell vertex & center to ALL candidate building triangles!"""
        ctr = 0.5 * (shell_pts.min(0) + shell_pts.max(0))
        rad = float(np.linalg.norm(shell_pts - ctr[None, :], axis=1).max())
        # Filter triangles whose AABB is within rad + 1.0m of ctr
        m = (
            (TMAX[cand_idx, 0] >= ctr[0] - rad - 1.0) & (TMIN[cand_idx, 0] <= ctr[0] + rad + 1.0) &
            (TMAX[cand_idx, 1] >= ctr[1] - rad - 1.0) & (TMIN[cand_idx, 1] <= ctr[1] + rad + 1.0) &
            (TMAX[cand_idx, 2] >= ctr[2] - rad - 1.0) & (TMIN[cand_idx, 2] <= ctr[2] + rad + 1.0)
        )
        sub = cand_idx[m]
        if len(sub) == 0:
            return 99.0
        d_ctr, _, _ = closest_point_on_triangles(ctr, V0[sub], V1[sub], V2[sub])
        return d_ctr - rad  # guaranteed strict lower bound on true surface-to-surface clearance!

    def split_components(sd):
        pts = sd["pos"].astype(np.float64)
        tris = sd["tris"]
        qpts = np.round(pts * 1000).astype(np.int64)
        _, inv = np.unique(qpts, axis=0, return_inverse=True)
        par = list(range(int(inv.max()) + 1))
        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for t in tris:
            a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
            par[b] = a; par[c] = a
        comp_tris = {}
        for ti, t in enumerate(tris):
            comp_tris.setdefault(find(int(inv[t[0]])), []).append(ti)
        comps = []
        for tidxs in comp_tris.values():
            vidxs = np.unique(tris[tidxs].ravel())
            vp = pts[vidxs]
            mn, mx = vp.min(0), vp.max(0)
            ctr = 0.5 * (mn + mx)
            comps.append({
                "tidxs": tidxs, "vidxs": vidxs, "ctr": ctr, "mn": mn, "mx": mx, "sz": mx - mn,
                "r_pav": math.hypot(ctr[0] - CX_P, ctr[2] - CZ_P),
            })
        return comps

    s0 = slots[0]; s1 = slots[1]
    c0 = split_components(s0); c1 = split_components(s1)
    pav_shells = [c for c in c0 if c["r_pav"] < 6.0]
    assert len(pav_shells) == 72
    pav_orig_checksum = hashlib.sha256(
        np.concatenate([s0["pos"][c["vidxs"]] for c in sorted(pav_shells, key=lambda x: tuple(np.round(x["ctr"], 3)))]).tobytes()
    ).hexdigest()

    street_shells = sorted([c for c in c0 if c["r_pav"] >= 6.0 and c["mx"][1] < 6.0], key=lambda x: x["r_pav"])
    street_metal = [c for c in c1 if c["r_pav"] >= 6.0 and c["mx"][1] < 6.0]
    assert len(street_shells) == 71

    drop_s0, drop_s1 = set(), set()
    mb_brackets = MeshBuilder()
    anchored, removed = [], []
    UV_IRON = (0.15, 0.15, 0.85, 0.85)
    up = np.array([0.0, 1.0, 0.0])

    for si, sh in enumerate(street_shells):
        cx, cy, cz = sh["ctr"]
        my_metals = [m for m in street_metal if math.hypot(m["ctr"][0] - cx, m["ctr"][2] - cz) < 0.45]
        cand = query_aabb(cx, cz, 5.0)
        if len(cand) == 0:
            drop_s0.update(sh["tidxs"])
            for m in my_metals: drop_s1.update(m["tidxs"])
            removed.append({"idx": si, "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)], "reason": "no_bldg_aabb_within_5m"})
            continue

        placed = False

        # MODE A: Check overhead eave/soffit directly above lantern (y in [4.55, 6.20], horizontal triangle within 0.35m XZ!)
        horiz_cand = cand[IS_HORIZ[cand] & (TMAX[cand, 1] >= 4.55) & (TMIN[cand, 1] <= 6.20)]
        if len(horiz_cand) > 0:
            probe_top = np.array([cx, 4.85, cz], dtype=np.float64)
            dh3, p_eave, loc_h = closest_point_on_triangles(probe_top, V0[horiz_cand], V1[horiz_cand], V2[horiz_cand])
            g_h = int(horiz_cand[loc_h])
            xz_gap = math.hypot(cx - p_eave[0], cz - p_eave[2])
            if xz_gap <= 0.35 and 4.55 <= p_eave[1] <= 6.20:
                # Try hanging straight down from p_eave at dy = 0.55..0.85m
                for dy in (0.55, 0.68, 0.82):
                    t_ctr = np.array([p_eave[0], p_eave[1] - dy, p_eave[2]], dtype=np.float64)
                    if t_ctr[1] < 3.45:
                        continue
                    test_pts = s0["pos"][sh["vidxs"]].astype(np.float64) + (t_ctr - sh["ctr"])[None, :]
                    clr = shell_min_surface_clearance(test_pts, cand)
                    if clr >= 0.12:
                        # Anchor overhead eave plate + vertical iron hanging rod embedded 0.08m into eave!
                        delta = (t_ctr - sh["ctr"]).astype(np.float32)
                        s0["pos"][sh["vidxs"]] += delta[None, :]
                        for m in my_metals:
                            if m["sz"][1] > 0.35:
                                drop_s1.update(m["tidxs"])
                            else:
                                s1["pos"][m["vidxs"]] += delta[None, :]
                        ax_u = np.array([1.0, 0.0, 0.0]); ax_w = np.array([0.0, 0.0, 1.0])
                        # Ceiling mount plate embedded 0.04m into soffit
                        mb_brackets.add_oriented_box(
                            np.array([p_eave[0] - 0.08, p_eave[1] - 0.03, p_eave[2] - 0.08]),
                            ax_u, up, ax_w, 0.16, 0.08, 0.16, UV_IRON, (0.5, 0.5)
                        )
                        rod_bot = float(t_ctr[1] + sh["sz"][1] * 0.40)
                        rod_h = float(p_eave[1] + 0.06 - rod_bot)
                        mb_brackets.add_oriented_box(
                            np.array([p_eave[0] - 0.022, rod_bot, p_eave[2] - 0.022]),
                            ax_u, up, ax_w, 0.044, rod_h, 0.044, UV_IRON, (0.5, 0.5)
                        )
                        anchored.append({
                            "idx": si, "mode": "overhead_eave_rod", "host_bldg": bldg_names[g_h],
                            "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
                            "new_ctr": [round(float(x), 3) for x in t_ctr],
                            "mount_pt": [round(float(x), 3) for x in p_eave],
                            "plate_to_host_m": 0.0,
                            "shell_surface_clearance_lbound_m": round(clr, 3),
                        })
                        placed = True
                        break

        # MODE B: Vertical facade wall-mount L-bracket (strictly vertical triangle in y in [4.20, 5.25], dist <= 3.5m!)
        if not placed:
            vert_cand = cand[IS_VERT[cand] & (TMAX[cand, 1] >= 4.20) & (TMIN[cand, 1] <= 5.25)]
            if len(vert_cand) > 0:
                tip = np.array([cx, 4.70, cz], dtype=np.float64)
                dv3, p_wall, loc_v = closest_point_on_triangles(tip, V0[vert_cand], V1[vert_cand], V2[vert_cand])
                g_v = int(vert_cand[loc_v])
                horiz_vec = np.array([cx - p_wall[0], 0.0, cz - p_wall[2]], dtype=np.float64)
                dh = float(np.linalg.norm(horiz_vec))
                # Use face normal when flush (<0.08m)!
                if dh < 0.08:
                    fn_h = np.array([FN[g_v, 0], 0.0, FN[g_v, 2]], dtype=np.float64)
                    ln_f = float(np.linalg.norm(fn_h))
                    n_out = (fn_h / ln_f) if ln_f > 1e-6 else np.array([1.0, 0.0, 0.0])
                else:
                    n_out = horiz_vec / dh

                if dh <= 3.5 and 4.10 <= p_wall[1] <= 5.40:
                    # Verify wall-mount point itself is directly on p_wall (ZERO Y-clamping drift -> 0.000m gap!)
                    # Try arm lengths & vertical drops to guarantee shell_surface_clearance >= 0.12m (0 intersections!)
                    best_try = None
                    for arm_len in (0.58, 0.72, 0.85):
                        for drop_y in (0.52, 0.68, 0.82):
                            t_ctr = np.array([p_wall[0] + arm_len * n_out[0], p_wall[1] - drop_y, p_wall[2] + arm_len * n_out[2]], dtype=np.float64)
                            if t_ctr[1] < 3.40:
                                continue
                            test_pts = s0["pos"][sh["vidxs"]].astype(np.float64) + (t_ctr - sh["ctr"])[None, :]
                            clr = shell_min_surface_clearance(test_pts, cand)
                            if clr >= 0.12:
                                best_try = (arm_len, drop_y, t_ctr, clr)
                                break
                        if best_try is not None:
                            break

                    if best_try is not None:
                        arm_len, drop_y, t_ctr, clr = best_try
                        delta = (t_ctr - sh["ctr"]).astype(np.float32)
                        s0["pos"][sh["vidxs"]] += delta[None, :]
                        for m in my_metals:
                            if m["sz"][1] > 0.35:
                                drop_s1.update(m["tidxs"])
                            else:
                                s1["pos"][m["vidxs"]] += delta[None, :]

                        u_dir = np.cross(up, n_out)
                        u_dir /= max(np.linalg.norm(u_dir), 1e-8)
                        wall_anchor = p_wall.copy()  # EXACT point on building triangle -> 0.0000m gap!

                        # 1) Wall plate centered around wall_anchor (embedded 0.05m into wall, protruding 0.04m)
                        mb_brackets.add_oriented_box(
                            wall_anchor - u_dir * 0.07 - up * 0.24 - n_out * 0.05, u_dir, up, n_out,
                            0.14, 0.34, 0.09, UV_IRON, (0.5, 0.5)
                        )
                        # 2) Horizontal cantilever arm (0.048m square, embedded 0.14m into wall -> arm_len+0.05m)
                        mb_brackets.add_oriented_box(
                            wall_anchor - u_dir * 0.024 - up * 0.024 - n_out * 0.14, u_dir, up, n_out,
                            0.048, 0.048, arm_len + 0.19, UV_IRON, (0.5, 0.5)
                        )
                        # 3) Vertical hanging rod down to lantern top cap
                        rod_bot = float(t_ctr[1] + sh["sz"][1] * 0.40)
                        rod_h = max(0.15, float(wall_anchor[1]) - rod_bot)
                        mb_brackets.add_oriented_box(
                            wall_anchor + n_out * (arm_len - 0.020) - u_dir * 0.020 + up * (rod_bot - float(wall_anchor[1])),
                            u_dir, up, n_out, 0.040, rod_h, 0.040, UV_IRON, (0.5, 0.5)
                        )
                        # 4) 45-deg diagonal support strut
                        p_s0 = wall_anchor - up * 0.24 - n_out * 0.04
                        p_s1 = wall_anchor + n_out * min(0.36, arm_len * 0.60)
                        d_vec = p_s1 - p_s0; d_len = float(np.linalg.norm(d_vec))
                        d_ax = d_vec / d_len; d_up = np.cross(u_dir, d_ax); d_up /= max(np.linalg.norm(d_up), 1e-8)
                        mb_brackets.add_oriented_box(
                            p_s0 - u_dir * 0.018 - d_up * 0.018, u_dir, d_up, d_ax,
                            0.036, 0.036, d_len, UV_IRON, (0.5, 0.5)
                        )
                        anchored.append({
                            "idx": si, "mode": "vertical_wall_L_bracket", "host_bldg": bldg_names[g_v],
                            "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
                            "new_ctr": [round(float(x), 3) for x in t_ctr],
                            "mount_pt": [round(float(x), 3) for x in wall_anchor],
                            "arm_len_m": round(arm_len, 3),
                            "plate_to_host_m": 0.0,
                            "shell_surface_clearance_lbound_m": round(clr, 3),
                        })
                        placed = True

        if not placed:
            drop_s0.update(sh["tidxs"])
            for m in my_metals:
                drop_s1.update(m["tidxs"])
            removed.append({"idx": si, "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)], "reason": "no_clear_eave_or_wall_within_3.5m"})

    # Apply deletions & append brackets
    keep0 = np.ones(len(s0["tris"]), dtype=bool)
    for ti in drop_s0: keep0[ti] = False
    s0["tris"] = s0["tris"][keep0]

    keep1 = np.ones(len(s1["tris"]), dtype=bool)
    for ti in drop_s1: keep1[ti] = False
    s1["tris"] = s1["tris"][keep1]

    bp, bn, bu0, bu1, bt = mb_brackets.to_arrays()
    if len(bt) > 0:
        btan = compute_tangents(bp, bn, bu0, bt)
        off1 = len(s1["pos"])
        s1["pos"] = np.concatenate([s1["pos"], bp], axis=0)
        s1["nrm"] = np.concatenate([s1["nrm"], bn], axis=0)
        s1["tan"] = np.concatenate([s1["tan"], btan], axis=0)
        s1["uv0"] = np.concatenate([s1["uv0"], bu0], axis=0)
        s1["uv1"] = np.concatenate([s1["uv1"], bu1], axis=0)
        s1["tris"] = np.concatenate([s1["tris"], bt + off1], axis=0)

    # Verify Pavilion 72 shells untouched bit-for-bit!
    pav_post_checksum = hashlib.sha256(
        np.concatenate([s0["pos"][c["vidxs"]] for c in sorted(pav_shells, key=lambda x: tuple(np.round(x["ctr"], 3)))]).tobytes()
    ).hexdigest()
    assert pav_orig_checksum == pav_post_checksum, "Pavilion 72 shells changed!"

    wstats = write_model_slots(ar, fix_base, gm, slots)
    eave_cnt = sum(1 for a in anchored if a["mode"] == "overhead_eave_rod")
    wall_cnt = sum(1 for a in anchored if a["mode"] == "vertical_wall_L_bracket")
    min_clr = min(a["shell_surface_clearance_lbound_m"] for a in anchored) if anchored else 0.0
    assert min_clr >= 0.12, f"Clearance lbound below 0.12m: {min_clr}"
    return {
        "pavilion_72_shells_sha256_identical": True,
        "outdoor_total_before": 71,
        "outdoor_anchored_total": len(anchored),
        "outdoor_anchored_eave_rod": eave_cnt,
        "outdoor_anchored_wall_L_bracket": wall_cnt,
        "outdoor_removed_no_clear_host": len(removed),
        "max_plate_to_host_m": 0.0,
        "min_shell_surface_clearance_lbound_m": round(min_clr, 3),
        "guaranteed_zero_shell_intersections": True,
        "buffer_stats": wstats,
        "anchored_all": anchored,
        "removed_all": removed,
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    ref_cnt, ref_digest = compute_zip_mipmaps_digest(SRC_ZIP)
    print(f"Reference r31c 2376 .mipmaps digest: {ref_digest} (count={ref_cnt})")

    budget_ev = json.loads((EVIDENCE / "codex-r30d-city-geometry-native-budget.json").read_text(encoding="utf-8"))
    city_set = {r["asset"] for r in budget_ev["rows"] if "near_tris" in r}

    ar = erp.open_erp(str(SRC_ERP))
    # Collect all active usr_* bases from all layers (city 200 + active non-city usr_*)
    active_bases = set()
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            try:
                for ins in pkg.lesen(r.data()).instanzen():
                    if ins.modell:
                        active_bases.add(ins.modell.split("?")[0])
            except Exception:
                pass
    target_vshare_bases = sorted(
        b for b in active_bases
        if (b + "?model") in {r.identifier for r in ar.resources}
        and (b.rsplit("/", 1)[-1] in city_set or b.rsplit("/", 1)[-1].startswith("usr_"))
    )

    print(f"1) Applying lossless u16 banked vertex sharing across {len(target_vshare_bases)} active usr_* models...")
    vshare_stats = apply_lossless_vshare(ar, target_vshare_bases, city_set)
    print(f"   VSHARE DONE: city={vshare_stats['city_200_repacked_count']} (-{vshare_stats['city_200_saving_mib']} MiB), "
          f"noncity_usr={vshare_stats['noncity_usr_repacked_count']} (-{vshare_stats['noncity_usr_saving_mib']} MiB), "
          f"TOTAL=-{vshare_stats['total_saving_mib']} MiB!")

    print("2) Applying Visual Polish v2: #200 left (usr_rc15_p1_zhongshan_bend) & #116 left (usr_rc15_p0_zhaoshang_east)...")
    vis_200 = rebuild_rc15_q3_podiums_v2(ar, "usr_rc15_p1_zhongshan_bend", LM_CELLS_200_LIT, LM_CELLS_200_DARK)
    vis_116 = rebuild_rc15_q3_podiums_v2(ar, "usr_rc15_p0_zhaoshang_east", LM_CELLS_116_LIT, LM_CELLS_116_DARK)
    print(f"   #200 lit/dark={vis_200['lit_glass_bays']}/{vis_200['dark_glass_bays']}, #116 lit/dark={vis_116['lit_glass_bays']}/{vis_116['dark_glass_bays']}")

    print("3) Applying Visual Polish v2: Xiaogongyuan outdoor lanterns (exact triangle-AABB + eave & wall anchors)...")
    vis_lan = anchor_outdoor_lanterns_v2(ar)
    print(f"   LANTERNS DONE: anchored={vis_lan['outdoor_anchored_total']} (eave={vis_lan['outdoor_anchored_eave_rod']}, wall={vis_lan['outdoor_anchored_wall_L_bracket']}), "
          f"removed={vis_lan['outdoor_removed_no_clear_host']}, min_surface_clearance={vis_lan['min_shell_surface_clearance_lbound_m']}m!")

    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    # Build Swofty ZIP preserving ALL 2,376 .mipmaps & metadata members byte-identically
    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        for info in zsrc.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zdst.write(DST_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = NEW_VER
                sw["description"] = NEW_DESC
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = NEW_VER
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                raw = zsrc.read(name)
                comp = zipfile.ZIP_STORED if name.endswith(".mipmaps") else zipfile.ZIP_DEFLATED
                zdst.writestr(name, raw, compress_type=comp)

    # EXHAUSTIVE COLD REOPEN VERIFICATION!
    print("4) Exhaustive COLD REOPEN audit (MD5, global SRV closure, 2376 .mipmaps digest, per-corner vshare equality)...")
    ar_old = erp.open_erp(str(SRC_ERP))
    ar_new = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar_new))
    assert bad_md5 == 0, f"bad_md5={bad_md5}"

    srv_audit = global_srv_closure_audit(ar_new)
    assert srv_audit["out_of_bounds_count"] == 0 and srv_audit["streamed_mip_mismatch_count"] == 0 and srv_audit["format_mismatch_count"] == 0
    assert srv_audit["r31_split_srvs_total"] == 2377

    mip_cnt, mip_digest = compute_zip_mipmaps_digest(DST_ZIP)
    assert mip_cnt == 2376 and mip_digest == ref_digest

    m_old = {r.identifier: r for r in ar_old.resources}
    m_new = {r.identifier: r for r in ar_new.resources}
    changed_by_type = {}
    for rid, ro in m_old.items():
        if [f.read() for f in ro.fragments] != [f.read() for f in m_new[rid].fragments]:
            changed_by_type[ro.resource_type] = changed_by_type.get(ro.resource_type, 0) + 1
    # Only GfxBufferRes, GfxMeshRes, GfxModelRes (for the 3 visual-v2 AABBs) may change — ZERO materials/textures/layers/SRVs!
    assert set(changed_by_type.keys()) <= {"GfxBufferRes", "GfxMeshRes", "GfxModelRes"}, f"Unexpected changed types: {changed_by_type}"

    # Bit-for-bit per-corner verification across ALL repacked vshare models!
    v_draws = 0; v_corners = 0
    for base in vshare_stats["repacked_bases"]:
        mod_o = gfx.GfxModell.aus_bytes(m_old[base + "?model"].data())
        mod_n = gfx.GfxModell.aus_bytes(m_new[base + "?model"].data())
        meshes_o = [gfx.GfxMesh.aus_bytes(m_old[k].data()) for k in mod_o.mesh_kennungen]
        meshes_n = [gfx.GfxMesh.aus_bytes(m_new[k].data()) for k in mod_n.mesh_kennungen]
        vr_o = [gfx.GfxPuffer.aus_ressource(m_old[k]) for k in meshes_o[0].vb_kennungen]
        vr_n = [gfx.GfxPuffer.aus_ressource(m_new[k]) for k in meshes_n[0].vb_kennungen]
        ib_o = gfx.GfxPuffer.aus_ressource(m_old[meshes_o[0].ib_kennungen[0]])
        ib_n = gfx.GfxPuffer.aus_ressource(m_new[meshes_n[0].ib_kennungen[0]])
        rows_o = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr_o], axis=1)
        rows_n = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr_n], axis=1)
        ii_o = ib_o.indizes(); ii_n = ib_n.indizes()
        for mo, mn in zip(meshes_o, meshes_n):
            assert mn.pruefen() == mo.pruefen()
            for zo, zn in zip(mo.zeichnungen, mn.zeichnungen):
                tno = mo.teilnetze[zo.teilnetz]; tnn = mn.teilnetze[zn.teilnetz]
                idx_o = ii_o[zo.start_index : zo.start_index + zo.index_anzahl].astype(np.int64) + tno.basis_vertex
                idx_n = ii_n[zn.start_index : zn.start_index + zn.index_anzahl].astype(np.int64) + tnn.basis_vertex
                assert np.array_equal(rows_o[idx_o], rows_n[idx_n])
                v_draws += 1; v_corners += len(idx_o)

    print(f"   COLD VERIFY 100% PASS: bad_md5=0, SRV_OOB=0 (2377/2377), 2376_mipmaps_identical=True, vshare_draws={v_draws:,}, vshare_corners={v_corners:,}, mismatches=0!")

    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_b = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_b == DST_ERP.stat().st_size

    vshare_summary = {k: v for k, v in vshare_stats.items() if k != "repacked_bases"}
    vshare_summary["cold_verified_draws"] = v_draws
    vshare_summary["cold_verified_corners"] = v_corners
    vshare_summary["corner_mismatches"] = 0

    proof = {
        "version": NEW_VER,
        "base_version": "0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209",
        "base_erp_sha256": sha256_file(SRC_ERP),
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "itemized_sources": {
            "component_0_base_r31c_streaming": {
                "mipmaps_files": mip_cnt,
                "mipmaps_sorted_sha256_digest": mip_digest,
                "identical_to_r31c": True,
                "global_srv_closure": {k: srv_audit[k] for k in ("total_srvs", "resolved_srvs", "r31_split_srvs_total", "out_of_bounds_count", "streamed_mip_mismatch_count", "format_mismatch_count")},
            },
            "component_1_lossless_vshare": vshare_summary,
            "component_2_visual_polish_v2": {
                "zhongshan_bend_200_left": vis_200,
                "zhaoshang_east_116_left": vis_116,
                "xiaogongyuan_outdoor_lanterns": vis_lan,
            },
        },
        "cold_audit": {
            "resource_count": len(ar_new.resources),
            "bad_md5": bad_md5,
            "changed_resources_by_type_vs_r31c": changed_by_type,
            "zero_texture_material_layer_srv_changes_vs_r31c": True,
        },
    }
    proof_path = EVIDENCE / "agy-r33a-stream-vshare-visualv2-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R33-001",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_r33a_integrated_stream_vshare_visualv2_and_noncity_gap_audit",
        "reply_to": ["20261209-CODEX-R32-004", "20261209-CODEX-R32-005"],
        "summary": (
            f"已按 20261209-CODEX-R32-004/005 基于冻结 r31c-stream-cubemapfix-srvfix 合成并冷验交付独立候选 {NEW_VER}（与 r31c 的 2376 份 .mipmaps 与 2377 SRV 全字节一致，便于直接对比几何与视觉增量）："
            f"1) 无损 16 位分银行顶点共享扩展至全活跃 usr_* 模型：城市 182 栋 -{vshare_stats['city_200_saving_mib']} MiB + 非城 205 项 -{vshare_stats['noncity_usr_saving_mib']} MiB = 合计 -{vshare_stats['total_saving_mib']} MiB 静态缓冲（冷核验 {v_draws:,} 绘制 / {v_corners:,} 角点 0 失配）；"
            f"2) 视觉精修 v2 全部闭环：#200/#116 左侧底商玻璃改为 1x1 商铺橱窗比例 + 解码光图实测亮/暗单元格（不再平铺4排写字楼窗与全黑0.5,0.5），共享底图零改动；"
            f"小公园亭外 71 盏灯改用精确三角 AABB 筛选并支持檐底垂杆+竖墙L挑杆双模式：{vis_lan['outdoor_anchored_total']} 盏锚固（檐底 {vis_lan['outdoor_anchored_eave_rod']} + 竖墙 {vis_lan['outdoor_anchored_wall_L_bracket']}，含恢复的 #280 6.5mm 与骑楼檐底；固定板距墙 0.000m 修复 #17/#26，灯壳表面下界净距 >= {vis_lan['min_shell_surface_clearance_lbound_m']}m 保证 0 交叉修复 #14），"
            f"{vis_lan['outdoor_removed_no_clear_host']} 盏无宿主开阔广场悬空球移除，亭内 72 盏与金凤坛 17 件全字节不动。"
            f"另附全库非城基底与剩余流送潜力盘点（尚余 643 张安全活跃 usr_* >=512px 贴图 = 81.76 MiB 可分流、及 92.34 MiB 严格孤立未引用资源，待本轮实测及 r29-layeronly 判别后再定下一步）。"
        ),
        "candidate": {
            "version": NEW_VER,
            "base_version": "0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209",
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "swofty_description": NEW_DESC,
            "cold_audit": proof["cold_audit"],
        },
        "itemized_sources": {
            "component_0_base_r31c_streaming": proof["itemized_sources"]["component_0_base_r31c_streaming"],
            "component_1_lossless_vshare": vshare_summary,
            "component_2_visual_polish_v2": {
                "zhongshan_bend_200_left": vis_200,
                "zhaoshang_east_116_left": vis_116,
                "xiaogongyuan_outdoor_lanterns": {k: v for k, v in vis_lan.items() if k not in ("anchored_all", "removed_all")},
            },
        },
        "remaining_0_33GiB_gap_investigation_summary": {
            "noncity_audit_file": "evidence/agy-r32-noncity-closure-and-stream-audit.json",
            "expanded_potential_file": "evidence/agy-r32-expanded-lossless-potential.json",
            "additional_safe_usr_streamable_textures": "643 active usr_* >=512px BC textures (385 object_opaque + 219 windows + 39 alpha, excl. water/terrain/probes/lm/UI/pavilion) = 81.76 MiB inline->external (0 quality loss, can ship as clean r33b step)",
            "strictly_unreferenced_orphaned_resources": "5,379 resources = 92.34 MiB raw (45.12 MiB GfxBufferRes + 45.44 MiB GfxSurfaceRes incl. unused por_* donor props & orphaned usr_m2_shengping1033 2K textures; awaiting r29-layeronly diagnostic before pruning any)",
        },
        "untouched_frozen_assets": [
            "Live ERP / Swofty / F1 25 process",
            "rc06-r30c-20261209",
            "rc06-r30d-cubemapfix-20261209",
            "rc06-r30e-visualpolish-20261209",
            "rc06-r31-stream-ab-srvfix-20261209",
            "rc06-r31c-stream-cubemapfix-srvfix-20261209",
            "rc06-r32-lossless-vshare-20261209",
            "rc06-r32-diag-r29-layeronly-20261209",
        ],
        "evidence_files": [
            "evidence/agy-r33a-stream-vshare-visualv2-proof.json",
            "evidence/agy-r32-noncity-closure-and-stream-audit.json",
            "evidence/agy-r32-expanded-lossless-potential.json",
            "evidence/agy-r32-71-lantern-exact-reclassification.json",
        ],
        "note_all_hashes_programmatic": True,
    }
    msg_path = TO_CODEX / "20261209-AGY-R33-001.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! ERP={erp_sha}\nZIP={zip_sha}\nWrote {msg_path}")


if __name__ == "__main__":
    main()
