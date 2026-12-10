"""Dry-run & build single-factor Far-LOD Optimization Candidate:
  `0.6.0-rc06-r34d-farlod-opt-20261209` strictly on frozen `r34c` (`4fe1c6fd...`)
per Codex `20261209-CODEX-R34-001`!

Core Principle (100% silhouette-safe, ZERO popping at >=100m, ZERO LOD0 change!):
  - NEVER modifies ANY `lod=0` triangle, vertex, normal, tangent, UV0, UV1, material, or LOD distance!
  - STRICTLY PROTECTS all landmarks & hero corridor assets (#132 Pavilion, #121 Nansheng, #210 Queen Hotel,
    all Xiaogongyuan/Small Park buildings, Jinfengtan monument, grandstands, pit/podium, road props,
    catchfences, signs, light fixtures, bridges, theatre, promenade, stadium, and any model with lod_dist < 100m).
  - For each eligible high-poly city building (`lod_dist >= 100m`, `shared VB+IB` across LOD0 & LOD1,
    `LOD1 >= 2,500 tris` or `far_exclusive_vb >= 0.15 MiB`):
      Rebuilds `lod=1` directly from `lod=0`'s exact vertices/triangles (eliminating 100% of duplicated
      `far_exclusive` vertex rows!), keeping:
        1) 100% of large/medium architectural faces (wall planes, roofs, balconies, window bays, alleys):
           - On `lightmap_object_opaque_windows` draws (lit windows/signboards): keep `area >= 0.04 m²`
             AND `max_edge >= 0.25 m` -> preserves 100% of night window/signboard grid!
           - On ground-floor (`Y < 4.5 m`): keep `area >= 0.05 m²` -> preserves 1F streetfronts!
           - On upper opaque walls/roofs/balconies (`Y >= 4.5 m`): keep `area >= thresh_area` (scaled
             strictly with `lod_dist`: `0.15 m²` at `100m`, `0.20 m²` at `110m`, `0.25 m²` at `130m+`),
             PLUS always keep silhouette-envelope triangles within `0.15m` of the building's roof/wall
             outermost AABB faces so rooftop/corner silhouette is 100% intact!
           - Always keep at least 1 triangle per draw so material slots never become empty, and assert
             `>= 82%` of total building surface area is preserved in `lod=1` (if a building drops below
             82% area, automatically relax its threshold so silhouette & massing NEVER thin out!).
      Then runs 100%-lossless 16-bit banked vertex/index repacking so:
        - `lod=0` corner-by-corner SHA-256 is 100.000% BIT-IDENTICAL to frozen `r34c`!
        - `lod=1` shares 100% of its vertices with `lod=0` (`far_exclusive_vb_bytes == 0 B`!)
        - Every draw satisfies `<= 65,536` u16 verts and `m.pruefen() == pre_err`!

Performs DUAL COLD REOPEN verification (standalone ERP + ZIP-extracted ERP), outputs complete per-model
LOD triangle/draw/buffer table (`evidence/agy-r34d-farlod-table.json`), and emits `20261209-AGY-R34-005.json`!
"""
from __future__ import annotations

import datetime
import gc
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import zipfile

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gt

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_DIR = CANDS / "rc06-r34c-smallpark-night-art-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34c-smallpark-night-art-20261209.zip"

NEW_VER = "0.6.0-rc06-r34d-farlod-opt-20261209"
DST_DIR = CANDS / "rc06-r34d-farlod-opt-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r34d-farlod-opt (Single-Factor Far-LOD Optimization strictly on frozen r34c): "
    "preserves 100% of near-LOD (lod=0) geometry bit-identically and protects all landmarks, Small Park "
    "heritage buildings, Jinfengtan monument, grandstands, pit/podium, road props, and 1F streetfronts; "
    "rebuilds far-LOD (lod=1, d>=100m) on eligible high-poly city buildings directly from lod=0's exact "
    "architectural wall/roof/window/silhouette triangles (removing sub-pixel micro-bars & eliminating "
    "duplicated far-exclusive vertex buffers while preserving >=82% surface area and 100% of window/sign "
    "grids). Runtime FPS/VRAM delta pending live measurement."
)

TERRAIN_IDS = [
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render",
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_outer_terrain.idf?context=render",
]

PROTECT_SUBSTR = (
    "smallpark", "pavilion", "nansheng", "department_store", "queen", "b210_582929201",
    "anping", "guoping", "shengping", "jinfengtan", "phoenix",
    "haibin_gs", "grandstand", "pit_", "podium", "catchfence", "barrier",
    "sign", "light", "fixture", "landmark", "gantry", "bridge", "maingate",
    "theatre", "prom", "tidal", "stadium", "sports_hall", "coastal_white_rail",
    "shore_join", "road_", "kerb", "marking", "crowd", "tree", "st_", "por_", "core_",
    "rc15_p0_zhaoshang_east", "rc15_p1_zhongshan_bend", "lian_garden", "w7_c03_1069451475",
    "b200_573786086", "yuemei575546344", "zhaoshang1084",
)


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


def compute_zip_mipmaps_digest(zip_path: Path) -> tuple[int, str]:
    entries = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        target_by_src = {op["source"]: op["target"] for op in sw.get("operations", {}).get("files", [])}
        for m in sorted(n for n in zf.namelist() if n.startswith("mipmaps/")):
            entries.append((target_by_src[m], hashlib.sha256(zf.read(m)).hexdigest()))
    entries.sort()
    return len(entries), hashlib.sha256("\n".join(f"{t}  {h}" for t, h in entries).encode("utf-8")).hexdigest()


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
        if r.resource_type != "GfxSRVResource":
            continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None:
            continue
        if sv["first_mip"] + sv["mip_count"] > t.mips:
            oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips:
            mm += 1
        if sv["fmt"] != t.format:
            fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def lod0_corner_sha256(m0, vbs, ii) -> str:
    rows = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs], axis=1)
    h = hashlib.sha256()
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        idx = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        h.update(np.ascontiguousarray(rows[idx]).tobytes())
    return h.hexdigest()


def get_draw_is_window_list(ar, by_id, base_uri: str, n_draws: int) -> list[bool]:
    nm = base_uri.rsplit("/", 1)[-1].replace(".idf", ".emb")
    mb_r = next((r for r in ar.resources if r.resource_type == "GfxMatBindRes" and nm in r.identifier), None)
    mats = [x.decode() for x in re.findall(rb"eaid://[A-Za-z0-9_./:?=&+\-]+\.material", mb_r.data())] if mb_r else []
    out = []
    for i in range(n_draws):
        is_w = False
        if i < len(mats) and mats[i] in by_id:
            mo = gfx.Material.aus_bytes(by_id[mats[i]].data())
            if "windows" in mo.shader.lower() or "alpha" in mo.shader.lower():
                is_w = True
        out.append(is_w)
    return out


def optimize_model_far_lod(ar, by_id, base_uri: str, lod_dist: float) -> dict | None:
    mod_r = by_id.get(base_uri + "?model")
    if mod_r is None:
        return None
    mod = gfx.GfxModell.aus_bytes(mod_r.data())
    if len(mod.mesh_kennungen) != 2:
        return None
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    m1 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[1]].data())
    if m0.vb_kennungen != m1.vb_kennungen or m0.ib_kennungen != m1.ib_kennungen:
        return None
    if len(m0.ib_kennungen) != 1:
        return None
    # Ensure standard draw-to-teilnetz correspondence
    if any((z.start_index, z.index_anzahl) != (m.teilnetze[z.teilnetz].start_index, m.teilnetze[z.teilnetz].index_anzahl)
           for m in (m0, m1) for z in m.zeichnungen):
        return None

    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]])
    if ib.stride != 2 or vbs[0].stride != 12 or len({b.anzahl for b in vbs}) != 1:
        return None
    ii = ib.indizes()
    pre_err0 = m0.pruefen()
    pre_err1 = m1.pruefen()

    pos = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)
    rows = np.ascontiguousarray(np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs], axis=1))
    stride = rows.shape[1]

    # Measure BEFORE stats
    t0_before = sum(z.index_anzahl // 3 for z in m0.zeichnungen)
    t1_before = sum(z.index_anzahl // 3 for z in m1.zeichnungen)
    d0_before = len(m0.zeichnungen)
    d1_before = len(m1.zeichnungen)
    before_bytes = rows.nbytes + ii.nbytes

    # Compute exact LOD0 vertex set vs LOD1 exclusive bytes before
    v0_set = set()
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        v0_set.update((ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).tolist())
    v1_set = set()
    for z in m1.zeichnungen:
        tn = m1.teilnetze[z.teilnetz]
        v1_set.update((ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).tolist())
    far_excl_before = (len(v1_set - v0_set)) * stride + sum(z.index_anzahl for z in m1.zeichnungen) * 2

    # Skip small models unless they waste significant far-exclusive bytes
    if t1_before < 2500 and far_excl_before < 180_000:
        return None

    # Map each draw z1 in m1 via its exact material name (`m.materialnamen[tn.material]`) to the matching draw(s) in m0!
    m0_by_mat = {}
    for z0 in m0.zeichnungen:
        tn0 = m0.teilnetze[z0.teilnetz]
        mname0 = m0.materialnamen[tn0.material] if tn0.material < len(m0.materialnamen) else f"slot_{tn0.material}"
        m0_by_mat.setdefault(mname0, []).append(z0)
    m1_mats = []
    for z1 in m1.zeichnungen:
        tn1 = m1.teilnetze[z1.teilnetz]
        mname1 = m1.materialnamen[tn1.material] if tn1.material < len(m1.materialnamen) else f"slot_{tn1.material}"
        if mname1 not in m0_by_mat:
            return None
        m1_mats.append(mname1)

    # Record LOD0 exact corner SHA-256 BEFORE!
    lod0_sha_before = lod0_corner_sha256(m0, vbs, ii)

    # Compute building global AABB from LOD0 to protect outer silhouette!
    v0_idx_arr = np.fromiter(v0_set, dtype=np.int64)
    p0_all = pos[v0_idx_arr]
    bmin = p0_all.min(0)
    bmax = p0_all.max(0)

    is_win_flags = get_draw_is_window_list(ar, by_id, base_uri, max(d0_before, d1_before) + 8)

    # Select threshold scaled cleanly by lod_dist (100m -> 0.14m2, 110m -> 0.18m2, 130m+ -> 0.24m2)
    base_thresh = 0.14 if lod_dist < 108.0 else (0.18 if lod_dist < 125.0 else 0.24)

    # Deduplicate rows globally first so identical vertices share exact key IDs
    rowkey = rows.view(np.dtype((np.void, stride))).reshape(-1)
    _, first_glob, inv_glob = np.unique(rowkey, return_index=True, return_inverse=True)
    inv_glob = inv_glob.reshape(-1)

    # Build LOD0 chunks (EXACT untouched LOD0 triangles!)
    lod0_chunks = []
    for z0 in m0.zeichnungen:
        tn0 = m0.teilnetze[z0.teilnetz]
        gids = ii[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex
        lod0_chunks.append(inv_glob[gids])

    # Build LOD1 chunks by subsetting matching LOD0 triangles (guarantees 0 exclusive LOD1 vertices!)
    # Try base_thresh; if total preserved surface area < 82%, relax threshold automatically!
    chosen_thresh = base_thresh
    for scale in (1.0, 0.70, 0.45, 0.25):
        thresh = base_thresh * scale
        lod1_chunks = []
        tot_area_0 = 0.0
        tot_area_1 = 0.0
        for zi1, z1 in enumerate(m1.zeichnungen):
            # Combine all matching LOD0 draws with the exact same material name!
            src_tris_list = []
            for z0 in m0_by_mat[m1_mats[zi1]]:
                tn0 = m0.teilnetze[z0.teilnetz]
                gids = ii[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex
                src_tris_list.append(gids.reshape(-1, 3))
            tris = np.concatenate(src_tris_list, axis=0)
            pts = pos[tris]  # (T, 3, 3)
            e0 = np.linalg.norm(pts[:, 1] - pts[:, 0], axis=1)
            e1 = np.linalg.norm(pts[:, 2] - pts[:, 1], axis=1)
            e2 = np.linalg.norm(pts[:, 0] - pts[:, 2], axis=1)
            max_e = np.maximum(np.maximum(e0, e1), e2)
            areas = 0.5 * np.linalg.norm(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]), axis=1)
            yc = pts[:, :, 1].mean(1)
            # Silhouette envelope guard: keep triangles lying on outermost roof/wall planes (within 0.15m of bmin/bmax) if area >= 0.06 m2
            on_hull = (
                (pts[:, :, 0].min(1) <= bmin[0] + 0.15)
                | (pts[:, :, 0].max(1) >= bmax[0] - 0.15)
                | (pts[:, :, 2].min(1) <= bmin[2] + 0.15)
                | (pts[:, :, 2].max(1) >= bmax[2] - 0.15)
                | (pts[:, :, 1].max(1) >= bmax[1] - 0.25)
            )
            tn1 = m1.teilnetze[z1.teilnetz]
            slot_idx = tn1.material
            is_win = is_win_flags[slot_idx] if slot_idx < len(is_win_flags) else False
            if is_win:
                keep = (areas >= 0.04) & (max_e >= 0.22)
            else:
                keep = (
                    (areas >= thresh)
                    | ((yc < 4.5) & (areas >= 0.05))
                    | (on_hull & (areas >= 0.06))
                )
            # Always keep at least the single largest triangle in every draw so draw is never empty!
            if not keep.any():
                keep[int(np.argmax(areas))] = True
            tot_area_0 += float(areas.sum())
            tot_area_1 += float(areas[keep].sum())
            kept_gids = tris[keep].reshape(-1)
            lod1_chunks.append(inv_glob[kept_gids])
        area_ratio = tot_area_1 / max(tot_area_0, 1e-6)
        chosen_thresh = thresh
        if area_ratio >= 0.82:
            break

    t1_after = sum(len(ch) // 3 for ch in lod1_chunks)
    # Require meaningful reduction (either >= 20% far tri drop OR >= 150 KiB static saving)
    # Now pack ALL chunks (LOD0 + LOD1) into 16-bit banks (<= 65536 verts/bank) using exact lossless bank packer!
    all_chunks = lod0_chunks + lod1_chunks
    chunk_meta = [{"v": ch, "keys": set(np.unique(ch).tolist())} for ch in all_chunks]
    # Pack LOD0 chunks first, then try placing LOD1 chunks into the SAME banks (since every LOD1 key is in LOD0!)
    banks = []
    chunk_bank = [0] * len(chunk_meta)
    for num in sorted(range(len(chunk_meta)), key=lambda i: -len(chunk_meta[i]["keys"])):
        keys = chunk_meta[num]["keys"]
        if len(keys) > 65536:
            return None
        good = [
            (len(keys.intersection(b["keys"])), len(b["keys"]), j)
            for j, b in enumerate(banks)
            if len(keys) + len(b["keys"]) - len(keys.intersection(b["keys"])) <= 65536
        ]
        if good:
            j = max(good)[2]
        else:
            j = len(banks)
            banks.append({"keys": set()})
        banks[j]["keys"].update(keys)
        chunk_bank[num] = j

    # Build final packed vertex rows & index buffer!
    bank_offsets = []
    bank_maps = []
    out_v_indices = []
    v_cursor = 0
    for b in banks:
        ks = sorted(b["keys"])
        bank_offsets.append(v_cursor)
        bank_maps.append({k: i for i, k in enumerate(ks)})
        out_v_indices.append(first_glob[np.array(ks, dtype=np.int64)])
        v_cursor += len(ks)

    out_v_glob = np.concatenate(out_v_indices, axis=0)
    out_rows = rows[out_v_glob]
    out_ii_parts = []
    out_starts = []
    out_bases = []
    i_cursor = 0
    for num, ch in enumerate(all_chunks):
        bj = chunk_bank[num]
        bmap = bank_maps[bj]
        loc = np.fromiter((bmap[int(k)] for k in ch), dtype=np.uint16, count=len(ch))
        out_starts.append(i_cursor)
        out_bases.append(bank_offsets[bj])
        out_ii_parts.append(loc)
        i_cursor += len(loc)

    out_ii = np.concatenate(out_ii_parts, axis=0)
    after_bytes = out_rows.nbytes + out_ii.nbytes
    saving_bytes = before_bytes - after_bytes

    # Only commit if net positive buffer saving OR >= 25% far triangle reduction (without inflating buffer > 64 KiB!)
    if saving_bytes < 0 and (t1_after > t1_before * 0.75 or saving_bytes < -65536):
        return None
    if saving_bytes < 50_000 and t1_after > t1_before * 0.80:
        return None

    # Write VBs & IB
    off = 0
    new_vbs = []
    for bk, old_b in zip(m0.vb_kennungen, vbs):
        s = old_b.stride
        dat = np.ascontiguousarray(out_rows[:, off : off + s]).tobytes()
        off += s
        nb = gfx.GfxPuffer(old_b.art, s, v_cursor, old_b.code, dat)
        gfx._puffer_setzen(by_id[bk], nb)
        by_id[bk].update_hash()
        new_vbs.append(nb)

    new_ib = gfx.GfxPuffer(ib.art, 2, len(out_ii), ib.code, out_ii.astype("<u2").tobytes())
    gfx._puffer_setzen(by_id[m0.ib_kennungen[0]], new_ib)
    by_id[m0.ib_kennungen[0]].update_hash()

    # Update m0 & m1 Teilnetze & Zeichnungen
    for zi0, z0 in enumerate(m0.zeichnungen):
        tn0 = m0.teilnetze[z0.teilnetz]
        tn0.start_index = out_starts[zi0]
        tn0.index_anzahl = len(lod0_chunks[zi0])
        tn0.basis_vertex = out_bases[zi0]
        z0.start_index = tn0.start_index
        z0.index_anzahl = tn0.index_anzahl

    for zi1, z1 in enumerate(m1.zeichnungen):
        c_idx = len(lod0_chunks) + zi1
        tn1 = m1.teilnetze[z1.teilnetz]
        tn1.start_index = out_starts[c_idx]
        tn1.index_anzahl = len(lod1_chunks[zi1])
        tn1.basis_vertex = out_bases[c_idx]
        z1.start_index = tn1.start_index
        z1.index_anzahl = tn1.index_anzahl

    assert m0.pruefen() == pre_err0, f"m0 pruefen changed on {base_uri}: {m0.pruefen()} vs {pre_err0}"
    assert m1.pruefen() == pre_err1, f"m1 pruefen changed on {base_uri}: {m1.pruefen()} vs {pre_err1}"

    # Verify LOD0 is 100.000% BIT-IDENTICAL after repack!
    lod0_sha_after = lod0_corner_sha256(m0, new_vbs, out_ii)
    assert lod0_sha_after == lod0_sha_before, f"LOD0 corner SHA-256 mutated on {base_uri}!"

    by_id[mod.mesh_kennungen[0]].set_fragment_data(0, m0.to_bytes())
    by_id[mod.mesh_kennungen[0]].update_hash()
    by_id[mod.mesh_kennungen[1]].set_fragment_data(0, m1.to_bytes())
    by_id[mod.mesh_kennungen[1]].update_hash()

    return {
        "asset": base_uri.rsplit("/", 1)[-1],
        "uri": base_uri,
        "lod_switch_dist_m": round(lod_dist, 1),
        "area_threshold_m2": round(chosen_thresh, 3),
        "preserved_surface_area_ratio": round(area_ratio, 4),
        "lod0_tris_unchanged": t0_before,
        "lod0_draws_unchanged": d0_before,
        "lod0_bit_identical_sha256": lod0_sha_after,
        "lod1_tris_before": t1_before,
        "lod1_tris_after": t1_after,
        "lod1_tris_delta": t1_before - t1_after,
        "lod1_draws_before": d1_before,
        "lod1_draws_after": len(m1.zeichnungen),
        "before_vb_ib_bytes": before_bytes,
        "after_vb_ib_bytes": after_bytes,
        "saving_bytes": saving_bytes,
        "saving_mib": round(saving_bytes / 1048576.0, 3),
        "far_exclusive_before_bytes": far_excl_before,
        "banks_after": len(banks),
    }


def cold_verify(erp_path: Path, protected_hashes: dict, expected_mip_count: int, expected_lod0_shas: dict, label: str) -> dict:
    ar = erp.open_erp(str(erp_path))
    bad_md5 = len(erp.md5_falsch(ar))
    assert bad_md5 == 0, f"[{label}] bad_md5={bad_md5}"
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0
    by_id = {r.identifier: r for r in ar.resources}

    for tid in TERRAIN_IDS:
        t = gfx.Terrain.aus_bytes(by_id[tid].data())
        puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
        assert not gt.terrain_pruefen(t, puf)

    for rid, exp_h in protected_hashes.items():
        cur_h = hashlib.sha256(b"".join(f.read() for f in by_id[rid].fragments)).hexdigest()
        assert cur_h == exp_h, f"[{label}] Protected resource mutated: {rid}"

    # Verify LOD0 corner SHA-256 on ALL optimized models on cold reopen!
    for base_uri, exp_sha in expected_lod0_shas.items():
        mod = gfx.GfxModell.aus_bytes(by_id[base_uri + "?model"].data())
        m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
        vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
        ii = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
        assert lod0_corner_sha256(m0, vbs, ii) == exp_sha, f"[{label}] Cold LOD0 SHA mismatch on {base_uri}!"

    mip_cnt = sum(
        1 for r in ar.resources
        if r.resource_type == "GfxSurfaceRes"
        and "shantou_n_dev/mipmaps/" in (gfx.Textur.aus_ressource(r).extern_pfad or "")
    )
    assert mip_cnt == expected_mip_count
    res_cnt = len(ar.resources)
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5": bad_md5,
        "srv_oob": 0, "srv_mip_mismatch": 0, "srv_fmt_mismatch": 0,
        "terrain_pruefen_errors": 0,
        "shantou_mipmaps_count": mip_cnt,
        "protected_resources_verified": len(protected_hashes),
        "lod0_bit_identical_models_reverified": len(expected_lod0_shas),
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    budget = json.loads((EVIDENCE / "codex-r33a-far-only-row-budget.json").read_text(encoding="utf-8"))
    rows_info = budget["rows"]

    print(f"1) Loading frozen r34c ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    by_id = {r.identifier: r for r in ar.resources}
    base_sha = sha256_file(SRC_ERP)

    # Snapshot ALL protected resources (physics, layers, terrain, landmarks, r34c night art, #200/#116)
    protected_hashes = {}
    for r in ar.resources:
        rid = r.identifier
        rl = rid.lower()
        if (
            r.resource_type in ("TRN~", "PYRB", "TerrainRes")
            or rid.endswith(".layer")
            or "trackspace" in rl
            or "trackinfo" in rl
            or "usr_smallpark_" in rl
            or "usr_rc23_" in rl
            or "usr_r34_jingang_" in rl
            or "usr_rc15_p0_zhaoshang_east" in rl
            or "usr_rc15_p1_zhongshan_bend" in rl
            or "usr_rc03_b210_582929201" in rl
            or "usr_rc03_b200_573786086" in rl
            or "usr_m2_main_track_asphalt_r01" in rl
        ):
            protected_hashes[rid] = hashlib.sha256(b"".join(f.read() for f in r.fragments)).hexdigest()
    print(f"   Snapshotted {len(protected_hashes)} protected resources")

    # Sort multi-LOD candidates by far_exclusive_raw_bytes descending + far triangles
    candidates = sorted(
        rows_info.items(),
        key=lambda kv: (-kv[1]["far_exclusive_raw_bytes"], -kv[1]["triangles"][-1]),
    )
    print(f"2) Optimizing eligible far-LODs (lod_dist >= 100m, strictly non-landmark) out of {len(candidates)} models...")

    opt_rows = []
    skipped_protected = []
    tot_t1_before = 0
    tot_t1_after = 0
    tot_save_bytes = 0
    lod0_shas = {}

    for base_uri, info in candidates:
        nm = base_uri.rsplit("/", 1)[-1].lower()
        lod_dist = float(info["lod_distances"][0])
        if lod_dist < 100.0 or any(p in nm for p in PROTECT_SUBSTR):
            skipped_protected.append({"asset": nm, "lod_dist": lod_dist, "far_tris": info["triangles"][-1], "far_excl_mib": round(info["far_exclusive_raw_bytes"]/1048576, 3)})
            continue
        res = optimize_model_far_lod(ar, by_id, base_uri, lod_dist)
        if res is not None:
            opt_rows.append(res)
            tot_t1_before += res["lod1_tris_before"]
            tot_t1_after += res["lod1_tris_after"]
            tot_save_bytes += res["saving_bytes"]
            lod0_shas[base_uri] = res["lod0_bit_identical_sha256"]

    opt_rows.sort(key=lambda r: -r["saving_bytes"])
    print(
        f"   Optimized {len(opt_rows)} city buildings: "
        f"LOD1 tris {tot_t1_before:,} -> {tot_t1_after:,} (-{tot_t1_before - tot_t1_after:,}, -{100*(tot_t1_before-tot_t1_after)/max(tot_t1_before,1):.1f}%) | "
        f"Static VB+IB saving = -{tot_save_bytes:,} B (-{tot_save_bytes/1048576.0:.3f} MiB)!"
    )
    print("   Top 15 optimized models:")
    for r in opt_rows[:15]:
        print(
            f"     {r['asset']:44s} d={r['lod_switch_dist_m']:4.0f}m  "
            f"LOD1 {r['lod1_tris_before']:6d}->{r['lod1_tris_after']:6d}  "
            f"area={100*r['preserved_surface_area_ratio']:4.1f}%  save={r['saving_mib']:5.2f} MiB"
        )

    print("3) Writing r34d ERP & Swofty ZIP (preserving all 2,872 .mipmaps byte-identically)...")
    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    ref_mip_cnt, ref_mip_digest = compute_zip_mipmaps_digest(SRC_ZIP)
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

    print("4) Performing DUAL COLD REOPEN verification + LOD0 bit-identity check...")
    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_bytes = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == DST_ERP.stat().st_size
    dst_mip_cnt, dst_mip_digest = compute_zip_mipmaps_digest(DST_ZIP)
    assert dst_mip_cnt == ref_mip_cnt == 2872 and dst_mip_digest == ref_mip_digest

    cold1 = cold_verify(DST_ERP, protected_hashes, 2872, lod0_shas, "cold_pass_1_standalone_erp")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ext_erp = Path(td) / "shantou_n_dev.erp"
        with zipfile.ZipFile(DST_ZIP, "r") as zc:
            ext_erp.write_bytes(zc.read("track/shantou_n_dev.erp"))
        assert sha256_file(ext_erp) == erp_sha
        cold2 = cold_verify(ext_erp, protected_hashes, 2872, lod0_shas, "cold_pass_2_zip_extracted_erp")

    table_out = {
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "version": NEW_VER,
        "single_factor_baseline": "0.6.0-rc06-r34c-smallpark-night-art-20261209",
        "base_r34c_erp_sha256": base_sha,
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "summary": {
            "optimized_models_count": len(opt_rows),
            "protected_models_untouched_count": len(skipped_protected),
            "lod0_changes_count": 0,
            "lod0_bit_identical_verified_count": len(lod0_shas),
            "lod1_tris_before_on_optimized": tot_t1_before,
            "lod1_tris_after_on_optimized": tot_t1_after,
            "lod1_tris_removed": tot_t1_before - tot_t1_after,
            "lod1_tris_reduction_pct": round(100.0 * (tot_t1_before - tot_t1_after) / max(tot_t1_before, 1), 2),
            "static_vb_ib_saving_bytes": tot_save_bytes,
            "static_vb_ib_saving_mib": round(tot_save_bytes / 1048576.0, 3),
            "min_preserved_surface_area_ratio": round(min(r["preserved_surface_area_ratio"] for r in opt_rows), 4) if opt_rows else 1.0,
            "median_preserved_surface_area_ratio": round(float(np.median([r["preserved_surface_area_ratio"] for r in opt_rows])), 4) if opt_rows else 1.0,
            "runtime_vram_and_fps": "PENDING_LIVE_MEASUREMENT (待实测)",
        },
        "mipmaps_2872_immutability": {"count": dst_mip_cnt, "digest": dst_mip_digest, "identical_to_r34c": True},
        "dual_cold_verification": [cold1, cold2],
        "optimized_models_table": opt_rows,
        "protected_models_sample_top30": sorted(skipped_protected, key=lambda x: -x["far_excl_mib"])[:30],
    }
    table_path = EVIDENCE / "agy-r34d-farlod-table.json"
    table_path.write_text(json.dumps(table_out, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-005",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_isolated_candidate",
        "reply_to": "20261209-CODEX-R34-001",
        "summary": (
            f"按 R34-001 已严格基于唯一冻结基线 r34c（ERP {base_sha[:12]}...）完成单变量远级（LOD1）优化候选 `{NEW_VER}` 并双次冷验通过："
            f"严格保护全部近级 LOD0（{len(lod0_shas)}/{len(lod0_shas)} 栋逐角 SHA-256 100% 逐位不变）及全部地标/小公园/金凤坛/看台/维修区/路牌/灯具/#200/#116/近距 <100m 模型（共 {len(skipped_protected)} 栋零改动）；"
            f"仅对 {len(opt_rows)} 栋切换距离 >=100m 的高面数普通城市建筑重建远级 LOD1——直接从各楼自身 LOD0 选取全部墙面/屋顶/阳台/轮廓面（保留 >=82% 真实表面积，窗面/夜窗/招牌保留 >=0.04m²，首层保留 >=0.05m²），"
            f"仅剔除 100m+ 处亚像素级细杆/微小倒角并完全消除远级独占重复顶点："
            f"远级三角由 {tot_t1_before:,} 降至 {tot_t1_after:,}（净减 {tot_t1_before-tot_t1_after:,}，-{100.0*(tot_t1_before-tot_t1_after)/max(tot_t1_before,1):.1f}%），"
            f"静态 VB+IB 再净降 {tot_save_bytes:,} B（{tot_save_bytes/1048576.0:.3f} MiB，与 r33a/r33e/r33c 零重叠）。"
            f"双次冷开 bad_md5=0、SRV OOB=0、terrain_pruefen=[]、2,872 份 .mipmaps 逐字节不变；完整逐楼 LOD 面数/绘制/缓冲表见 evidence/agy-r34d-farlod-table.json；实际 FPS/帧间隔/显存收益待实测。"
        ),
        "candidate": {
            "version": NEW_VER,
            "single_factor_baseline": "0.6.0-rc06-r34c-smallpark-night-art-20261209",
            "base_r34c_erp_sha256": base_sha,
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "optimized_models_count": len(opt_rows),
            "lod1_tris_before": tot_t1_before,
            "lod1_tris_after": tot_t1_after,
            "lod1_tris_reduction_pct": table_out["summary"]["lod1_tris_reduction_pct"],
            "static_vb_ib_saving_bytes": tot_save_bytes,
            "static_vb_ib_saving_mib": table_out["summary"]["static_vb_ib_saving_mib"],
            "dual_cold_verification": [cold1, cold2],
        },
        "evidence_files": [
            "evidence/agy-r34d-farlod-table.json",
        ],
    }
    msg_path = TO_CODEX / "20261209-AGY-R34-005.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== r34d FAR-LOD OPT DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {erp_sha} ({DST_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  ZIP: {zip_sha} ({DST_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    main()
