"""Build single-factor isolated candidate `0.6.0-rc06-r33e-terrain-lossless-vshare-20261209`
strictly on frozen `r33a` (`rc06-r33a-stream-vshare-visualv2-20261209`) per Codex 20261209-CODEX-R33-002.

Performs 100% lossless draw-local u16 vertex deduplication on BOTH `TerrainRes` resources:
  - `shantou_n_dev_terrain.idf?context=render` (VB group (6..10) -93.325 MiB, VB group (0..5) -0.551 MiB)
  - `shantou_n_dev_outer_terrain.idf?context=render` (VB group (0..4) -21.734 MiB)
Total static vertex buffer saving: -121,226,512 B (-115.610 MiB), ZERO triangles removed,
EXACT draw order, EXACT grid nodes/bounds, EXACT materials, EXACT road elevation, ZERO physics/weather edits!
Cold-verifies corner-by-corner SHA-256 == BEFORE == Codex `codex-r31-terrain-draw-local-identity.json`,
`terrain_pruefen() == []`, `bad_md5 == 0`, `SRV OOB == 0`, and emits `to-codex/20261209-AGY-R33-003.json`.
"""
from __future__ import annotations

import datetime
import hashlib
import json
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
]

from ego import erp, grafik as gfx, grafik_terrain as gt

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_DIR = CANDS / "rc06-r33a-stream-vshare-visualv2-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r33a-stream-vshare-visualv2-20261209.zip"

NEW_VER = "0.6.0-rc06-r33e-terrain-lossless-vshare-20261209"
DST_DIR = CANDS / "rc06-r33e-terrain-lossless-vshare-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r33e-terrain-lossless-vshare: single-factor 100%-lossless "
    "draw-local u16 vertex deduplication on both TerrainRes resources (main terrain + outer terrain) "
    "strictly on frozen r33a baseline (-115.610 MiB static VB reduction, zero triangles removed, "
    "bit-identical per-corner SHA-256 across all 2,062 draws, zero physics/weather/material changes)."
)

TERRAIN_IDS = [
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render",
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_outer_terrain.idf?context=render",
]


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
        mip_members = sorted(n for n in zf.namelist() if n.startswith("mipmaps/"))
        for m in mip_members:
            entries.append((target_by_src[m], hashlib.sha256(zf.read(m)).hexdigest()))
    entries.sort()
    payload = "\n".join(f"{t}  {h}" for t, h in entries).encode("utf-8")
    return len(entries), hashlib.sha256(payload).hexdigest()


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
    oob = 0
    mm = 0
    fm = 0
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


def replay_terrain_group_digests(ar, tid: str) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    t = gfx.Terrain.aus_bytes(by_id[tid].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[t.ib_kennung])
    ii = ib.indizes()
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in t.vb_kennungen]

    # Group draws by VB tuple
    groups: dict[tuple[int, ...], list] = {}
    for z in t.zeichnungen:
        g = tuple(v for v in t.material_puffer[z.material] if v >= 0)
        groups.setdefault(g, []).append(z)

    out = {}
    for g_tuple, draws in sorted(groups.items()):
        rows = np.concatenate(
            [np.frombuffer(vbs[v].daten, np.uint8).reshape(vbs[v].anzahl, vbs[v].stride) for v in g_tuple],
            axis=1,
        )
        h = hashlib.sha256()
        total_corners = 0
        for z in draws:
            idx = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
            c = np.ascontiguousarray(rows[idx])
            h.update(c.tobytes())
            total_corners += len(idx)
        out[str(g_tuple)] = {
            "stride": int(rows.shape[1]),
            "vertex_records": int(rows.shape[0]),
            "vertex_bytes": int(rows.nbytes),
            "draws": len(draws),
            "corners": int(total_corners),
            "corner_sha256": h.hexdigest(),
        }
    return out


def repack_terrain_lossless(ar, tid: str) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    r_t = by_id[tid]
    t = gfx.Terrain.aus_bytes(r_t.data())
    ib_res = by_id[t.ib_kennung]
    ib = gfx.GfxPuffer.aus_ressource(ib_res)
    assert ib.art == gfx.PUFFER_INDEX_TERRAIN and ib.stride == 2
    ii = ib.indizes()
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in t.vb_kennungen]

    # Verify NO other resource in the ERP references these terrain VB/IB URIs!
    target_bufs = set([t.ib_kennung] + list(t.vb_kennungen))
    other_refs = []
    for r in ar.resources:
        if r.identifier == tid or r.identifier in target_bufs:
            continue
        for f in r.fragments:
            raw = f.read()
            if b"ap3b=terrain" in raw:
                for b_uri in target_bufs:
                    if b_uri.encode("ascii") in raw:
                        other_refs.append((r.identifier, b_uri))
    assert not other_refs, f"External references to terrain buffers found: {other_refs}"

    before_digests = replay_terrain_group_digests(ar, tid)

    # Pre-concatenate raw attribute rows per VB group
    groups_of_draw = [tuple(v for v in t.material_puffer[z.material] if v >= 0) for z in t.zeichnungen]
    unique_groups = sorted(set(groups_of_draw))
    # Verify VB groups are disjoint!
    seen_v = set()
    for g_tuple in unique_groups:
        for v in g_tuple:
            assert v not in seen_v, f"VB {v} shared across multiple groups in {tid}!"
            seen_v.add(v)
    assert seen_v == set(range(len(vbs))), f"Unused VBs in {tid}: {set(range(len(vbs))) - seen_v}"

    group_rows = {}
    group_offsets = {}
    for g_tuple in unique_groups:
        arrs = [np.frombuffer(vbs[v].daten, np.uint8).reshape(vbs[v].anzahl, vbs[v].stride) for v in g_tuple]
        group_rows[g_tuple] = np.ascontiguousarray(np.concatenate(arrs, axis=1))
        offs = []
        o = 0
        for v in g_tuple:
            offs.append((v, o, o + vbs[v].stride))
            o += vbs[v].stride
        group_offsets[g_tuple] = offs

    new_vb_chunks = {v: [] for v in range(len(vbs))}
    new_vb_counts = {v: 0 for v in range(len(vbs))}
    new_ii = np.empty_like(ii)
    new_draws = []
    max_draw_verts = {str(g_tuple): 0 for g_tuple in unique_groups}

    for z, g_tuple in zip(t.zeichnungen, groups_of_draw):
        rows_g = group_rows[g_tuple]
        stride = rows_g.shape[1]
        gids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
        crows = np.ascontiguousarray(rows_g[gids])
        rowkey = crows.view(np.dtype((np.void, stride))).reshape(-1)
        _, first_idx, inv = np.unique(rowkey, return_index=True, return_inverse=True)
        # Preserve first-appearance order within each draw for optimal vertex cache locality!
        order = np.argsort(first_idx)
        first_ordered = first_idx[order]
        remap = np.empty(len(order), dtype=np.int64)
        remap[order] = np.arange(len(order), dtype=np.int64)
        local_idx = remap[inv.reshape(-1)]
        n_uniq = len(first_ordered)
        assert n_uniq <= 65536, f"Draw exceeds u16 limit ({n_uniq}) in {tid}"
        if n_uniq > max_draw_verts[str(g_tuple)]:
            max_draw_verts[str(g_tuple)] = int(n_uniq)

        uniq_rows = crows[first_ordered]
        # Verify exact corner reconstruction before committing
        assert np.array_equal(uniq_rows[local_idx], crows), f"Corner mismatch in draw at {z.start_index}"

        new_base = new_vb_counts[g_tuple[0]]
        for v, o0, o1 in group_offsets[g_tuple]:
            new_vb_chunks[v].append(np.ascontiguousarray(uniq_rows[:, o0:o1]).tobytes())
            new_vb_counts[v] += n_uniq

        new_ii[z.start_index : z.start_index + z.index_anzahl] = local_idx.astype(np.uint16)
        new_draws.append(gfx.TerrainZeichnung(z.start_index, z.index_anzahl, new_base, z.feld3, z.material))

    t.zeichnungen = new_draws

    # Build new GfxPuffer objects
    new_ib_buf = gfx.GfxPuffer(ib.art, ib.stride, len(new_ii), ib.code, new_ii.astype("<u2").tobytes())
    new_puf_map = {t.ib_kennung: new_ib_buf}
    for v, k in enumerate(t.vb_kennungen):
        old_b = vbs[v]
        new_data = b"".join(new_vb_chunks[v])
        assert len(new_data) == new_vb_counts[v] * old_b.stride
        new_puf_map[k] = gfx.GfxPuffer(old_b.art, old_b.stride, new_vb_counts[v], old_b.code, new_data)

    # Validate with official ego.grafik_terrain.terrain_pruefen BEFORE writing to ERP!
    errs = gt.terrain_pruefen(t, new_puf_map)
    assert not errs, f"terrain_pruefen failed on {tid}: {errs}"

    # Apply to ERP resources + update_hash on EVERY modified resource!
    changed_ids = []
    for k, buf in new_puf_map.items():
        r_buf = by_id[k]
        gfx._puffer_setzen(r_buf, buf)
        r_buf.update_hash()
        changed_ids.append(k)
    r_t.set_fragment_data(0, t.to_bytes())
    r_t.update_hash()
    changed_ids.append(tid)

    after_digests = replay_terrain_group_digests(ar, tid)
    group_summary = {}
    tot_before = 0
    tot_after = 0
    for gk, bd in before_digests.items():
        ad = after_digests[gk]
        assert bd["corner_sha256"] == ad["corner_sha256"], f"Corner SHA mismatch on {tid} {gk}!"
        assert bd["corners"] == ad["corners"] and bd["draws"] == ad["draws"]
        tot_before += bd["vertex_bytes"]
        tot_after += ad["vertex_bytes"]
        group_summary[gk] = {
            "stride": bd["stride"],
            "draws": bd["draws"],
            "corners": bd["corners"],
            "input_vertex_records": bd["vertex_records"],
            "output_vertex_records": ad["vertex_records"],
            "max_draw_distinct_records": max_draw_verts[gk],
            "input_vertex_bytes": bd["vertex_bytes"],
            "output_vertex_bytes": ad["vertex_bytes"],
            "saving_bytes": bd["vertex_bytes"] - ad["vertex_bytes"],
            "saving_mib": round((bd["vertex_bytes"] - ad["vertex_bytes"]) / 1048576.0, 3),
            "before_corner_sha256": bd["corner_sha256"],
            "after_corner_sha256": ad["corner_sha256"],
            "bit_identical": True,
        }

    return {
        "terrain_id": tid,
        "changed_resource_ids": changed_ids,
        "terrain_pruefen_errors": errs,
        "external_buffer_refs_count": 0,
        "total_vb_before_bytes": tot_before,
        "total_vb_after_bytes": tot_after,
        "total_vb_saving_bytes": tot_before - tot_after,
        "total_vb_saving_mib": round((tot_before - tot_after) / 1048576.0, 3),
        "groups": group_summary,
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Loading frozen r33a ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))

    # Load Codex's reference corner SHA-256 digests from codex-r31-terrain-draw-local-identity.json
    codex_ref = json.loads((EVIDENCE / "codex-r31-terrain-draw-local-identity.json").read_text(encoding="utf-8"))

    reports = {}
    all_changed = set()
    total_saving_bytes = 0
    for tid in TERRAIN_IDS:
        print(f"Repacking {tid.rsplit('/', 1)[-1]} ...")
        rep = repack_terrain_lossless(ar, tid)
        reports[tid] = rep
        all_changed.update(rep["changed_resource_ids"])
        total_saving_bytes += rep["total_vb_saving_bytes"]
        for gk, ginfo in rep["groups"].items():
            ref_sha = codex_ref["terrain"][tid][gk]["corner_sha256"]
            ref_delta = codex_ref["terrain"][tid][gk]["delta_bytes"]
            assert ginfo["after_corner_sha256"] == ref_sha, (
                f"Mismatch vs Codex corner_sha256 on {tid} {gk}: {ginfo['after_corner_sha256']} vs {ref_sha}"
            )
            assert ginfo["saving_bytes"] == ref_delta, (
                f"Mismatch vs Codex delta_bytes on {tid} {gk}: {ginfo['saving_bytes']} vs {ref_delta}"
            )
            print(
                f"  {gk}: {ginfo['input_vertex_records']:,} -> {ginfo['output_vertex_records']:,} verts "
                f"(-{ginfo['saving_mib']:.3f} MiB / -{ginfo['saving_bytes']:,} B) | "
                f"corner_sha256 == Codex ({ref_sha[:12]}...)!"
            )

    print(f"TOTAL LOSSLESS TERRAIN VB SAVING: -{total_saving_bytes:,} B (-{total_saving_bytes/1048576.0:.3f} MiB)")

    # Write ERP
    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    # Write Swofty ZIP preserving ALL 2,376 .mipmaps & metadata from r33a byte-identically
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

    # COLD REOPEN & EXHAUSTIVE INDEPENDENT VERIFICATION!
    print("Cold reopening r33e ERP & verifying corner SHA-256, terrain_pruefen, MD5, SRV closure, diff...")
    ar2 = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar2))
    assert bad_md5 == 0, f"bad_md5={bad_md5}"
    srv_audit = global_srv_closure_audit(ar2)
    assert srv_audit["out_of_bounds_count"] == 0
    assert srv_audit["streamed_mip_mismatch_count"] == 0
    assert srv_audit["format_mismatch_count"] == 0

    by_id2 = {r.identifier: r for r in ar2.resources}
    cold_recheck = {}
    for tid in TERRAIN_IDS:
        t2 = gfx.Terrain.aus_bytes(by_id2[tid].data())
        puf2 = {k: gfx.GfxPuffer.aus_ressource(by_id2[k]) for k in [t2.ib_kennung] + t2.vb_kennungen}
        errs2 = gt.terrain_pruefen(t2, puf2)
        assert not errs2, f"Cold terrain_pruefen failed on {tid}: {errs2}"
        dg2 = replay_terrain_group_digests(ar2, tid)
        for gk, d in dg2.items():
            ref_sha = codex_ref["terrain"][tid][gk]["corner_sha256"]
            assert d["corner_sha256"] == ref_sha, f"Cold replay SHA mismatch on {tid} {gk}!"
        cold_recheck[tid] = {"terrain_pruefen_errors": errs2, "groups": dg2}

    # Exact resource diff vs r33a
    ar_src = erp.open_erp(str(SRC_ERP))
    assert len(ar_src.resources) == len(ar2.resources)
    msrc = {r.identifier: r for r in ar_src.resources}
    actual_changed = []
    for rid, rs in msrc.items():
        if [f.read() for f in rs.fragments] != [f.read() for f in by_id2[rid].fragments]:
            actual_changed.append(rid)
    assert set(actual_changed) == all_changed, (
        f"Changed set mismatch: extra={set(actual_changed)-all_changed}, missing={all_changed-set(actual_changed)}"
    )

    # Verify ZIP integrity & 2,376 .mipmaps immutability
    dst_mip_cnt, dst_mip_digest = compute_zip_mipmaps_digest(DST_ZIP)
    assert dst_mip_cnt == ref_mip_cnt == 2376 and dst_mip_digest == ref_mip_digest
    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_bytes = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == DST_ERP.stat().st_size
    with zipfile.ZipFile(DST_ZIP, "r") as zc:
        sw_c = json.loads(zc.read("swofty.json").decode("utf-8"))
        mf_c = json.loads(zc.read("track/manifest.json").decode("utf-8"))
        assert sw_c["version"] == NEW_VER and mf_c["version"] == NEW_VER
        assert "RC06-r20" not in sw_c["description"]

    proof = {
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "version": NEW_VER,
        "single_factor_baseline": "0.6.0-rc06-r33a-stream-vshare-visualv2-20261209",
        "base_r33a_erp_sha256": sha256_file(SRC_ERP),
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "swofty_version": sw_c["version"],
        "track_manifest_version": mf_c["version"],
        "swofty_description": sw_c["description"],
        "lossless_terrain_repack": {
            "total_vb_saving_bytes": total_saving_bytes,
            "total_vb_saving_mib": round(total_saving_bytes / 1048576.0, 3),
            "matches_codex_r31_terrain_draw_local_identity_exact_bytes_and_sha256": True,
            "triangles_removed": 0,
            "physics_or_weather_or_material_or_layer_changed": 0,
            "per_terrain": reports,
        },
        "diff_vs_r33a": {
            "total_resources_before": len(ar_src.resources),
            "total_resources_after": len(ar2.resources),
            "changed_resource_count": len(actual_changed),
            "changed_resource_ids": sorted(actual_changed),
        },
        "mipmaps_2376_immutability": {
            "count": dst_mip_cnt,
            "sorted_target_sha256_digest": dst_mip_digest,
            "identical_to_r33a": True,
        },
        "cold_audit": {
            "bad_md5": bad_md5,
            "global_srv_closure": srv_audit,
            "cold_terrain_pruefen_and_corner_sha256": cold_recheck,
        },
        "runtime_vram_and_fps": "PENDING_LIVE_MEASUREMENT (待实测)",
    }
    proof_path = EVIDENCE / "agy-r33e-terrain-lossless-vshare-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    # Programmatically emit to-codex/20261209-AGY-R33-003.json with 100% computed hashes!
    msg = {
        "msg_id": "20261209-AGY-R33-003",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_isolated_candidate",
        "reply_to": [
            "20261209-CODEX-R33-002",
            "20261209-CODEX-R33-004",
        ],
        "summary": (
            "按 R33-002 优先级已立即基于冻结 r33a 完成单变量专用地形 100% 无损重打包候选 "
            "`0.6.0-rc06-r33e-terrain-lossless-vshare-20261209` 并冷验通过："
            "仅修改主/外围两份 TerrainRes 及对应 2 个 IB + 16 个 AP VB（共 20 项资源），"
            "静态顶点缓冲净降 121,226,512 B（115.610 MiB：主地形 93.325 + 0.551 MiB，外围 21.734 MiB），"
            "与 codex-r31-terrain-draw-local-identity.json 逐组字节差和全 2,062 条 draw 逐角全属性 SHA-256 完全逐位一致；"
            "零三角删减，物理/天气/材质/图层/2,376 份 .mipmaps 零改动，冷读 terrain_pruefen=[]、bad_md5=0、SRV OOB=0。"
            "实际运行期显存与帧时待实测。r33b 12 项美术增量保持冻结待合并；下一步立即补齐 643 张额外无损流送单变量包、严格孤立清理单变量包，以及基于 r33b 新灯罩的样本关灯对照包。"
        ),
        "candidate": {
            "version": NEW_VER,
            "single_factor_baseline": "0.6.0-rc06-r33a-stream-vshare-visualv2-20261209",
            "base_r33a_erp_sha256": proof["base_r33a_erp_sha256"],
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "swofty_version": sw_c["version"],
            "track_manifest_version": mf_c["version"],
            "mipmaps_2376_digest": dst_mip_digest,
            "changed_resources_vs_r33a": 20,
            "static_vb_saving_bytes": total_saving_bytes,
            "static_vb_saving_mib": round(total_saving_bytes / 1048576.0, 3),
            "non_overlapping_accounting_note": (
                "115.610 MiB 为 TerrainRes 专用 AP 顶点缓冲独立静态节省，与 r33a 普通网格 123.306 MiB 无损重排零重叠；"
                "合并清单将按项独立登记，实际运行期显存收益待实测。"
            ),
            "cold_audit": {
                "bad_md5": bad_md5,
                "srv_oob": 0,
                "srv_mip_mismatch": 0,
                "srv_fmt_mismatch": 0,
                "main_terrain_pruefen_errors": 0,
                "outer_terrain_pruefen_errors": 0,
                "all_3_vb_group_corner_sha256_match_codex_ref": True,
            },
        },
        "evidence_files": [
            "evidence/agy-r33e-terrain-lossless-vshare-proof.json",
        ],
    }
    msg_path = TO_CODEX / "20261209-AGY-R33-003.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== r33e-terrain-lossless-vshare COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {erp_sha} ({DST_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  ZIP: {zip_sha} ({DST_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    main()
