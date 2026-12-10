"""Fix the single stale alias GfxSRVResource (`usr_ag_401_night_materials_wm25_corner_paving_01_d.tif`: MipLevels 8->5)
per Codex 20261209-CODEX-R31-006 on TWO isolated candidates (NEVER touching frozen r30c, r30d, r31-stream-ab, r31b, or Live!):
  1) 0.6.0-rc06-r31-stream-ab-srvfix-20261209        (strictly on frozen r31-stream-ab)
  2) 0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209 (strictly on frozen r31b-stream-cubemapfix)

Performs FULL global reverse-index SRV->GfxSurfaceRes closure verification across ALL GfxSRVResource entries in the ERP,
verifies 2,376 .mipmaps ZIP members match the exact mounted digest, cross-verifies against base & r30d,
and programmatically generates `to-codex/20261209-AGY-R31-002.json` with 100% computed SHA-256 hashes.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

R30D_ERP = CANDS / "rc06-r30d-cubemapfix-20261209/shantou_n_dev.erp"
R31_ERP = CANDS / "rc06-r31-stream-ab-20261209/shantou_n_dev.erp"
R31_ZIP = CANDS / "rc06-r31-stream-ab-20261209/shantou_n_dev_city_0.6.0-rc06-r31-stream-ab-20261209.zip"

R31B_ERP = CANDS / "rc06-r31b-stream-cubemapfix-20261209/shantou_n_dev.erp"
R31B_ZIP = CANDS / "rc06-r31b-stream-cubemapfix-20261209/shantou_n_dev_city_0.6.0-rc06-r31b-stream-cubemapfix-20261209.zip"

TARGET_ALIAS_SRV = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_ag_401_night_materials_wm25_corner_paving_01_d.tif"
TARGET_SHARED_IMG = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_ag_306_m2_zhenping40_left_tail_paving_d.tif.image"

V1 = "0.6.0-rc06-r31-stream-ab-srvfix-20261209"
D1 = CANDS / "rc06-r31-stream-ab-srvfix-20261209"
E1 = D1 / "shantou_n_dev.erp"
Z1 = D1 / f"shantou_n_dev_city_{V1}.zip"
DESC1 = (
    "Swatow Street Circuit RC06-r31-stream-ab-srvfix: built strictly on r31-stream-ab "
    "(2,376 lossless external .mipmaps on exact r30c baseline), repairing ONLY the 1 stale alias "
    "GfxSRVResource (usr_ag_401_night_materials_wm25_corner_paving_01_d.tif MipLevels 8->5) "
    "so all 2,377 SRVs referencing the 2,376 split surfaces pass global reverse-index closure."
)

V2 = "0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209"
D2 = CANDS / "rc06-r31c-stream-cubemapfix-srvfix-20261209"
E2 = D2 / "shantou_n_dev.erp"
Z2 = D2 / f"shantou_n_dev_city_{V2}.zip"
DESC2 = (
    "Swatow Street Circuit RC06-r31c-stream-cubemapfix-srvfix: built strictly on r31b-stream-cubemapfix "
    "(2,376 lossless external .mipmaps + 109 signboard me_useCubemaps=0 Midnight FPS fix on exact r30c baseline), "
    "repairing ONLY the 1 stale alias GfxSRVResource (usr_ag_401_night_materials_wm25_corner_paving_01_d.tif "
    "MipLevels 8->5) for 100% global SRV->Surface closure vs r30d."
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


def parse_srv(raw: bytes) -> dict:
    # GfxSRVResource layout: 6 uint32 header (dim, fmt, first_mip, mip_count, first_slice, slice_count),
    # followed by null-terminated eaid://... target image URI!
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {
        "dim": dim,
        "fmt": fmt,
        "first_mip": first_mip,
        "mip_count": mip_count,
        "first_slice": first_slice,
        "slice_count": slice_count,
        "target_image": target,
    }


def global_srv_closure_audit(ar) -> dict:
    rmap = {r.identifier: r for r in ar.resources}
    surfaces = {}
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes":
            surfaces[r.identifier] = gfx.Textur.aus_ressource(r)

    total_srvs = 0
    resolved_srvs = 0
    alias_srvs = 0
    streamed_srvs = 0
    r31_split_srvs = 0
    mismatches = []
    out_of_bounds = []
    fmt_mismatches = []

    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        total_srvs += 1
        sv = parse_srv(r.data())
        tgt = sv["target_image"]
        if not tgt or tgt not in surfaces:
            continue
        resolved_srvs += 1
        t = surfaces[tgt]
        is_alias = (tgt != r.identifier + ".image")
        if is_alias:
            alias_srvs += 1
        if t.extern_mips:
            streamed_srvs += 1
        if t.extern_pfad and "shantou_n_dev/mipmaps/" in t.extern_pfad:
            r31_split_srvs += 1

        if sv["first_mip"] + sv["mip_count"] > t.mips:
            out_of_bounds.append({
                "srv": r.identifier,
                "target": tgt,
                "first_mip": sv["first_mip"],
                "mip_count": sv["mip_count"],
                "surface_mips": t.mips,
                "surface_wh": [t.breite, t.hoehe],
                "is_alias": is_alias,
            })
        if t.extern_mips and sv["mip_count"] != t.mips:
            mismatches.append({
                "srv": r.identifier,
                "target": tgt,
                "srv_mips": sv["mip_count"],
                "surface_mips": t.mips,
                "is_alias": is_alias,
            })
        if sv["fmt"] != t.format:
            fmt_mismatches.append({"srv": r.identifier, "srv_fmt": sv["fmt"], "surf_fmt": t.format})

    return {
        "total_srvs": total_srvs,
        "resolved_srvs": resolved_srvs,
        "alias_srvs": alias_srvs,
        "streamed_srvs_total": streamed_srvs,
        "r31_split_srvs_total": r31_split_srvs,
        "out_of_bounds_count": len(out_of_bounds),
        "streamed_mip_mismatch_count": len(mismatches),
        "format_mismatch_count": len(fmt_mismatches),
        "out_of_bounds": out_of_bounds,
        "streamed_mip_mismatches": mismatches,
        "format_mismatches": fmt_mismatches,
    }


def compute_zip_mipmaps_digest(zip_path: Path) -> tuple[int, str]:
    entries = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        file_ops = sw.get("operations", {}).get("files", [])
        target_by_src = {op["source"]: op["target"] for op in file_ops}
        mip_members = sorted(n for n in zf.namelist() if n.startswith("mipmaps/"))
        assert len(mip_members) == 2376
        for m in mip_members:
            tgt = target_by_src[m]
            h = hashlib.sha256(zf.read(m)).hexdigest()
            entries.append((tgt, h))
    entries.sort()
    payload = "\n".join(f"{t}  {h}" for t, h in entries).encode("utf-8")
    return len(entries), hashlib.sha256(payload).hexdigest()


def build_srvfix_candidate(
    src_erp: Path,
    src_zip: Path,
    dst_dir: Path,
    dst_erp: Path,
    dst_zip: Path,
    new_ver: str,
    new_desc: str,
    expected_mip_digest: str,
) -> dict:
    dst_dir.mkdir(parents=True, exist_ok=True)
    ar = erp.open_erp(str(src_erp))
    rmap = {r.identifier: r for r in ar.resources}

    # Pre-fix audit: confirm exact 1 mismatch before fixing
    pre_audit = global_srv_closure_audit(ar)
    assert pre_audit["out_of_bounds_count"] == 1, f"Expected exact 1 OOB SRV before fix, got {pre_audit['out_of_bounds_count']}"
    assert pre_audit["out_of_bounds"][0]["srv"] == TARGET_ALIAS_SRV
    assert pre_audit["out_of_bounds"][0]["target"] == TARGET_SHARED_IMG
    assert pre_audit["r31_split_srvs_total"] == 2377

    # Fix ONLY that 1 alias SRV MipLevels 8 -> 5 at offset 12
    r_srv = rmap[TARGET_ALIAS_SRV]
    raw_before = bytearray(r_srv.data())
    sv_before = parse_srv(bytes(raw_before))
    assert sv_before["target_image"] == TARGET_SHARED_IMG
    assert sv_before["first_mip"] == 0 and sv_before["mip_count"] == 8
    struct.pack_into("<I", raw_before, 12, 5)
    raw_after = bytes(raw_before)
    r_srv.fragments[0].set_data(raw_after)
    r_srv.update_hash()

    # Post-fix in-memory check
    sv_after = parse_srv(r_srv.data())
    assert sv_after["mip_count"] == 5 and sv_after["target_image"] == TARGET_SHARED_IMG

    if dst_erp.exists():
        dst_erp.unlink()
    ar.write(str(dst_erp))

    # Build Swofty ZIP preserving ALL 2,376 .mipmaps & metadata members byte-identically
    with zipfile.ZipFile(src_zip, "r") as zsrc, zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        for info in zsrc.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zdst.write(dst_erp, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = new_ver
                sw["description"] = new_desc
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = new_ver
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                raw = zsrc.read(name)
                comp = zipfile.ZIP_STORED if name.endswith(".mipmaps") else zipfile.ZIP_DEFLATED
                zdst.writestr(name, raw, compress_type=comp)

    # Cold reopen & exhaustive verification
    ar2 = erp.open_erp(str(dst_erp))
    bad_md5 = len(erp.md5_falsch(ar2))
    assert bad_md5 == 0
    post_audit = global_srv_closure_audit(ar2)
    assert post_audit["out_of_bounds_count"] == 0, f"Post-fix OOB SRVs: {post_audit['out_of_bounds']}"
    assert post_audit["streamed_mip_mismatch_count"] == 0, f"Post-fix streamed mismatches: {post_audit['streamed_mip_mismatches']}"
    assert post_audit["format_mismatch_count"] == 0
    assert post_audit["r31_split_srvs_total"] == 2377

    # Exact resource diff vs src_erp
    ar_src = erp.open_erp(str(src_erp))
    msrc = {r.identifier: r for r in ar_src.resources}
    mdst = {r.identifier: r for r in ar2.resources}
    changed = []
    for rid, rs in msrc.items():
        if [f.read() for f in rs.fragments] != [f.read() for f in mdst[rid].fragments]:
            changed.append(rid)
    assert changed == [TARGET_ALIAS_SRV], f"Expected exact 1 changed resource, got {changed}"
    # Confirm single-byte diff at offset 12 (8->5)
    b0 = msrc[TARGET_ALIAS_SRV].data()
    b1 = mdst[TARGET_ALIAS_SRV].data()
    byte_diffs = [(i, b0[i], b1[i]) for i in range(len(b0)) if b0[i] != b1[i]]
    assert byte_diffs == [(12, 8, 5)], f"Unexpected byte diff: {byte_diffs}"

    # Verify 2,376 .mipmaps digest identical
    mip_cnt, mip_digest = compute_zip_mipmaps_digest(dst_zip)
    assert mip_cnt == 2376 and mip_digest == expected_mip_digest, (
        f"Mipmaps digest mismatch: {mip_digest} vs {expected_mip_digest}"
    )

    erp_sha = sha256_file(dst_erp)
    zip_sha = sha256_file(dst_zip)
    inner_sha, inner_bytes = sha256_zip_member(dst_zip, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == dst_erp.stat().st_size

    with zipfile.ZipFile(dst_zip, "r") as zc:
        sw_c = json.loads(zc.read("swofty.json").decode("utf-8"))
        mf_c = json.loads(zc.read("track/manifest.json").decode("utf-8"))
        assert sw_c["version"] == new_ver and mf_c["version"] == new_ver
        assert "RC06-r20" not in sw_c["description"]

    return {
        "version": new_ver,
        "base_erp_sha256": sha256_file(src_erp),
        "erp_path": str(dst_erp),
        "erp_bytes": dst_erp.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(dst_zip),
        "zip_bytes": dst_zip.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "swofty_version": sw_c["version"],
        "track_manifest_version": mf_c["version"],
        "swofty_description": sw_c["description"],
        "diff_vs_base": {
            "changed_resource_count": 1,
            "changed_resource_id": TARGET_ALIAS_SRV,
            "byte_diffs": [{"offset": 12, "before": 8, "after": 5, "field": "GfxSRVResource.MipLevels"}],
        },
        "mipmaps_2376_immutability": {
            "file_count": mip_cnt,
            "sorted_target_sha256_digest": mip_digest,
            "identical_to_r31_stream_ab": True,
        },
        "cold_audit": {
            "resource_count": len(ar2.resources),
            "bad_md5": bad_md5,
        },
        "global_srv_closure_post_fix": {
            "total_srvs": post_audit["total_srvs"],
            "resolved_srvs": post_audit["resolved_srvs"],
            "alias_srvs": post_audit["alias_srvs"],
            "streamed_srvs_total": post_audit["streamed_srvs_total"],
            "r31_split_srvs_total": post_audit["r31_split_srvs_total"],
            "out_of_bounds_count": 0,
            "streamed_mip_mismatch_count": 0,
            "format_mismatch_count": 0,
        },
    }


def main():
    print("Computing reference 2,376 .mipmaps digest from frozen r31-stream-ab ZIP...")
    ref_cnt, ref_digest = compute_zip_mipmaps_digest(R31_ZIP)
    print(f"  Reference 2376 .mipmaps digest: {ref_digest} (count={ref_cnt})")

    print("1) Building Candidate 1: 0.6.0-rc06-r31-stream-ab-srvfix-20261209 ...")
    c1 = build_srvfix_candidate(R31_ERP, R31_ZIP, D1, E1, Z1, V1, DESC1, ref_digest)
    print(f"   C1 PASS: ERP={c1['erp_sha256']} ZIP={c1['zip_sha256']} OOB=0")

    print("2) Building Candidate 2: 0.6.0-rc06-r31c-stream-cubemapfix-srvfix-20261209 ...")
    c2 = build_srvfix_candidate(R31B_ERP, R31B_ZIP, D2, E2, Z2, V2, DESC2, ref_digest)
    print(f"   C2 PASS: ERP={c2['erp_sha256']} ZIP={c2['zip_sha256']} OOB=0")

    # Cross-check C2 (r31c-stream-cubemapfix-srvfix) vs r30d-cubemapfix: ONLY 2376 GfxSurfaceRes + 2377 GfxSRVResource!
    print("3) Cross-checking C2 (r31c-stream-cubemapfix-srvfix) vs r30d-cubemapfix...")
    ar_d = erp.open_erp(str(R30D_ERP))
    ar_c2 = erp.open_erp(str(E2))
    md = {r.identifier: r for r in ar_d.resources}
    mc2 = {r.identifier: r for r in ar_c2.resources}
    diff_types = {}
    same = 0
    for rid, rd in md.items():
        if [f.read() for f in rd.fragments] == [f.read() for f in mc2[rid].fragments]:
            same += 1
        else:
            diff_types[rd.resource_type] = diff_types.get(rd.resource_type, 0) + 1
    assert diff_types == {"GfxSurfaceRes": 2376, "GfxSRVResource": 2377}, f"Unexpected diff vs r30d: {diff_types}"
    print(f"   CROSS-CHECK PASS: identical={same}/{len(md)}, diff={diff_types}")

    proof = {
        "generated_by": "rc06_r31_srvfix_and_r31c_cubemap_srvfix.py",
        "reference_r31_zip_mipmaps_digest": ref_digest,
        "candidate_1_r31_srvfix": c1,
        "candidate_2_r31c_cubemap_srvfix": c2,
        "cross_check_r31c_vs_r30d": {
            "total_resources": len(md),
            "byte_identical_resources": same,
            "diff_by_type": diff_types,
            "note": "Exact 2376 GfxSurfaceRes + 2377 GfxSRVResource (including alias 401->306); all 109 cubemapfix mats, Pavilion, layers, lightmaps, radiance 100% byte-identical to r30d.",
        },
    }
    proof_path = EVIDENCE / "agy-r31-srvfix-and-r31c-closure-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    # Programmatically write 20261209-AGY-R31-002.json!
    msg = {
        "msg_id": "20261209-AGY-R31-002",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_srvfix_streaming_candidates_with_global_closure",
        "reply_to": ["20261209-CODEX-R31-004", "20261209-CODEX-R31-005", "20261209-CODEX-R31-006"],
        "summary": (
            "已按 20261209-CODEX-R31-006 立即完成全库 GfxSRVResource->GfxSurfaceRes 反向索引闭合修复，产出两份独立冻结候选："
            "1) r31-stream-ab-srvfix（基于冻结 r31-stream-ab 仅修复 1 处别名视图 usr_ag_401_night_materials_wm25_corner_paving_01_d.tif MipLevels 8->5，全库 1 字节差异）；"
            "2) r31c-stream-cubemapfix-srvfix（基于冻结 r31b-stream-cubemapfix 同步移植同一 1 字节修复）。"
            "全库冷核证：2377/2377 分流视图及全库所有 SRV 零越界、零格式失配、2376 份 .mipmaps 与原挂载包逐文件 SHA-256 摘要完全一致；"
            "r31c 与 r30d 跨包核对 24549/29302 资源全字节一致，唯一差异为 2376 GfxSurfaceRes + 2377 GfxSRVResource。实际运行载入与显存待实测。"
        ),
        "candidates": {
            "1_r31_stream_ab_srvfix": c1,
            "2_r31c_stream_cubemapfix_srvfix": c2,
        },
        "cross_check_r31c_vs_r30d": proof["cross_check_r31c_vs_r30d"],
        "untouched_frozen_assets": [
            "Live ERP / Swofty / F1 25 process",
            "rc06-r30c-20261209",
            "rc06-r30d-cubemapfix-20261209",
            "rc06-r31-stream-ab-20261209",
            "rc06-r31b-stream-cubemapfix-20261209",
        ],
        "evidence_files": [
            "evidence/agy-r31-srvfix-and-r31c-closure-proof.json"
        ],
        "note_all_hashes_programmatic": True,
        "next_visual_polish_plan": (
            "按 20261209-CODEX-R31-002/003/005，下一步将另开独立视觉精修候选（不动上述冻结包）："
            "1) 仅局部修复 usr_rc15_p1_zhongshan_bend.idf / 01 与 usr_rc15_p0_zhaoshang_east.idf / 01 临街底层立面（绝不全局覆盖共享的 usr_rc15_p0_haibin_west_01_d.tif，避免牵连其他3处宿主）；"
            "2) 对 usr_rc23_landmark_fixtures.idf 亭外 71 盏街灯逐盏核查并锚固至真实骑楼檐底/墙体挑杆，移除开阔广场无宿主的悬空红球，亭内72盏零交叉保持不动。"
        ),
    }
    msg_path = TO_CODEX / "20261209-AGY-R31-002.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote programmatic proof & receipt:\n  {proof_path}\n  {msg_path}")


if __name__ == "__main__":
    main()
