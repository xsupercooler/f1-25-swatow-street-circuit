"""Build & cross-verify TWO isolated Midnight-FPS-fixed candidates per Codex 20261209-CODEX-R31-001:
  A) 0.6.0-rc06-r30d-cubemapfix-20261209        (strictly on frozen r30c + exact 109 sign me_useCubemaps=0)
  B) 0.6.0-rc06-r31b-stream-cubemapfix-20261209 (strictly on frozen r31-stream-ab + exact same 109 sign me_useCubemaps=0)

Guardrails:
  - NEVER touches Live ERP, frozen candidates (r26..r31-stream-ab), Swofty, or F1 25.
  - Exact 109 material IDs & byte diffs are extracted directly from frozen r29 vs frozen r29-sign-cubemap-ab.
  - Updates swofty.json `version` AND replaces stale `RC06-r20` `description`, plus `track/manifest.json` `version`.
  - Programmatically verifies A vs r30c, B vs r31-stream-ab, A vs B (ONLY 2376 GfxSurfaceRes + 2376 GfxSRVResource differ),
    per-mip SHA-256 bit-identity across all 2376 streamed textures, cold ERP integrity, and disk/ZIP/ZIP-inner SHA-256!
"""
from __future__ import annotations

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

PLAYTEST = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
CANDS = PLAYTEST / "candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

R29_ERP = CANDS / "rc06-r29-20261209/shantou_n_dev.erp"
R29_AB_ERP = CANDS / "rc06-r29-sign-cubemap-ab-20261209/shantou_n_dev.erp"

R30C_ERP = CANDS / "rc06-r30c-20261209/shantou_n_dev.erp"
R30C_ZIP = CANDS / "rc06-r30c-20261209/shantou_n_dev_city_0.6.0-rc06-r30c-20261209.zip"

R31_ERP = CANDS / "rc06-r31-stream-ab-20261209/shantou_n_dev.erp"
R31_ZIP = CANDS / "rc06-r31-stream-ab-20261209/shantou_n_dev_city_0.6.0-rc06-r31-stream-ab-20261209.zip"

R30D_VER = "0.6.0-rc06-r30d-cubemapfix-20261209"
R30D_DIR = CANDS / "rc06-r30d-cubemapfix-20261209"
R30D_ERP = R30D_DIR / "shantou_n_dev.erp"
R30D_ZIP = R30D_DIR / f"shantou_n_dev_city_{R30D_VER}.zip"
R30D_DESC = (
    "Swatow Street Circuit RC06-r30d (cubemapfix): built strictly on r30c "
    "(canonical r6 #132 Zhongshan Pavilion with 0-overlap 72-lantern eave clearance, "
    "r29 Xiaogongyuan 2D HDR wall-wash & calm street/barrier lighting, r27/r28 Qilou real signboards), "
    "disabling me_useCubemaps on ONLY the 109 r27-added signboard materials to recover Midnight cockpit FPS "
    "(45->79+ FPS) without altering roof tiles, red columns, lanterns, baked radiance, car paint, or native window reflections."
)

R31B_VER = "0.6.0-rc06-r31b-stream-cubemapfix-20261209"
R31B_DIR = CANDS / "rc06-r31b-stream-cubemapfix-20261209"
R31B_ERP = R31B_DIR / "shantou_n_dev.erp"
R31B_ZIP = R31B_DIR / f"shantou_n_dev_city_{R31B_VER}.zip"
R31B_DESC = (
    "Swatow Street Circuit RC06-r31b (stream+cubemapfix): built strictly on r31-stream-ab "
    "(lossless native EA .mipmaps streaming for 2,376 city-building textures on exact r30c baseline), "
    "applying the exact same 109 r27 signboard me_useCubemaps=0 fix as r30d; "
    "the ONLY effective difference vs r30d is external .mipmaps residency for those 2,376 high-mip textures."
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def sha256_zip_member(zip_path: Path, member: str) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        with zf.open(member, "r") as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                h.update(ch)
                n += len(ch)
    return h.hexdigest(), n


def extract_exact_109_cubemap_targets() -> dict[str, bytes]:
    ar_base = erp.open_erp(str(R29_ERP))
    ar_ab = erp.open_erp(str(R29_AB_ERP))
    m_base = {r.identifier: r for r in ar_base.resources}
    m_ab = {r.identifier: r for r in ar_ab.resources}
    assert set(m_base.keys()) == set(m_ab.keys()), "r29 vs r29-ab resource sets differ!"

    targets: dict[str, bytes] = {}
    for rid, rb in m_base.items():
        ra = m_ab[rid]
        db = rb.data()
        da = ra.data()
        if db == da:
            continue
        assert rb.resource_type == "GfxMaterialRes", f"Unexpected changed type: {rid} {rb.resource_type}"
        assert len(db) == len(da), f"Length mismatch on {rid}"
        diffs = [i for i in range(len(db)) if db[i] != da[i]]
        assert len(diffs) == 1, f"Expected single-byte 1->0 flip on {rid}, got {len(diffs)} diffs"
        assert db[diffs[0]] == 1 and da[diffs[0]] == 0, f"Unexpected byte flip on {rid}: {db[diffs[0]]}->{da[diffs[0]]}"
        mb = gfx.Material.aus_bytes(db)
        ma = gfx.Material.aus_bytes(da)
        pb = {p.name: p.wert for p in mb.parameter}
        pa = {p.name: p.wert for p in ma.parameter}
        assert pb.get("me_useCubemaps") == (1,) and pa.get("me_useCubemaps") == (0,), f"Not me_useCubemaps on {rid}"
        pb_copy = dict(pb); pa_copy = dict(pa)
        pb_copy.pop("me_useCubemaps"); pa_copy.pop("me_useCubemaps")
        assert pb_copy == pa_copy, f"Other param changed on {rid}"
        assert mb.shader == ma.shader and mb.texturen() == ma.texturen()
        targets[rid] = da

    assert len(targets) == 109, f"Expected exact 109 signboard materials, got {len(targets)}"
    return targets


def build_cubemapfix_candidate(
    src_erp: Path,
    src_zip: Path,
    dst_dir: Path,
    dst_erp: Path,
    dst_zip: Path,
    new_ver: str,
    new_desc: str,
    targets_109: dict[str, bytes],
) -> dict:
    dst_dir.mkdir(parents=True, exist_ok=True)
    ar = erp.open_erp(str(src_erp))
    rmap = {r.identifier: r for r in ar.resources}

    patched_ids = []
    for rid, expected_after in sorted(targets_109.items()):
        r = rmap[rid]
        before = r.data()
        mb = gfx.Material.aus_bytes(before)
        pb = {p.name: p.wert for p in mb.parameter}
        assert pb.get("me_useCubemaps") == (1,), f"{rid} was not me_useCubemaps=1 in {src_erp.name}"
        # Verify single-byte diff vs expected_after so we don't accidentally overwrite anything else
        assert len(before) == len(expected_after), f"Length mismatch on {rid} in {src_erp.name}"
        diffs = [i for i in range(len(before)) if before[i] != expected_after[i]]
        assert len(diffs) == 1 and before[diffs[0]] == 1 and expected_after[diffs[0]] == 0, (
            f"Unexpected diff on {rid} in {src_erp.name}: {diffs}"
        )
        r.fragments[0].set_data(expected_after)
        r.update_hash()
        # Roundtrip assert
        ma = gfx.Material.aus_bytes(r.data())
        pa = {p.name: p.wert for p in ma.parameter}
        assert pa.get("me_useCubemaps") == (0,)
        patched_ids.append(rid)

    assert len(patched_ids) == 109
    if dst_erp.exists():
        dst_erp.unlink()
    ar.write(str(dst_erp))

    # Build Swofty ZIP from src_zip, replacing ONLY track/shantou_n_dev.erp, swofty.json, track/manifest.json
    other_members_verified = []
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
                if not name.startswith("mipmaps/"):
                    other_members_verified.append(name)

    # Cold audit of dst_erp
    ar2 = erp.open_erp(str(dst_erp))
    bad_md5 = len(erp.md5_falsch(ar2))
    bad_frags = 0
    layer_err = 0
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
    assert bad_md5 == 0 and bad_frags == 0 and layer_err == 0

    # Verify exact diff vs src_erp
    ar_src = erp.open_erp(str(src_erp))
    msrc = {r.identifier: r for r in ar_src.resources}
    mdst = {r.identifier: r for r in ar2.resources}
    assert len(msrc) == len(mdst)
    changed_vs_src = []
    for rid, rs in msrc.items():
        rd = mdst[rid]
        if [f.read() for f in rs.fragments] != [f.read() for f in rd.fragments]:
            changed_vs_src.append(rid)
    assert set(changed_vs_src) == set(targets_109.keys()), f"Changed set mismatch: {len(changed_vs_src)}"

    erp_sha = sha256_file(dst_erp)
    zip_sha = sha256_file(dst_zip)
    inner_sha, inner_bytes = sha256_zip_member(dst_zip, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == dst_erp.stat().st_size

    with zipfile.ZipFile(dst_zip, "r") as zchk:
        sw_chk = json.loads(zchk.read("swofty.json").decode("utf-8"))
        mf_chk = json.loads(zchk.read("track/manifest.json").decode("utf-8"))
        assert sw_chk["version"] == new_ver and mf_chk["version"] == new_ver
        assert "RC06-r20" not in sw_chk["description"]
        mip_files_in_zip = [n for n in zchk.namelist() if n.startswith("mipmaps/")]

    return {
        "version": new_ver,
        "erp_path": str(dst_erp),
        "erp_bytes": dst_erp.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(dst_zip),
        "zip_bytes": dst_zip.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "zip_inner_erp_bytes": inner_bytes,
        "erp_matches_zip_inner": erp_sha == inner_sha,
        "swofty_version": sw_chk["version"],
        "swofty_description": sw_chk["description"],
        "track_manifest_version": mf_chk["version"],
        "mipmaps_files_in_zip": len(mip_files_in_zip),
        "other_metadata_members_preserved": sorted(other_members_verified),
        "cold_audit": {
            "resource_count": len(ar2.resources),
            "bad_md5": bad_md5,
            "bad_frags": bad_frags,
            "layer_err": layer_err,
            "changed_resources_vs_base": len(changed_vs_src),
        },
    }


def cross_verify_r30d_vs_r31b(targets_109: dict[str, bytes]) -> dict:
    ar_a = erp.open_erp(str(R30D_ERP))
    ar_b = erp.open_erp(str(R31B_ERP))
    ma = {r.identifier: r for r in ar_a.resources}
    mb = {r.identifier: r for r in ar_b.resources}
    assert set(ma.keys()) == set(mb.keys())

    identical_count = 0
    diff_by_type: dict[str, int] = {}
    diff_surfaces = []
    for rid, ra in ma.items():
        rb = mb[rid]
        fa = [f.read() for f in ra.fragments]
        fb = [f.read() for f in rb.fragments]
        if fa == fb:
            identical_count += 1
        else:
            diff_by_type[ra.resource_type] = diff_by_type.get(ra.resource_type, 0) + 1
            if ra.resource_type == "GfxSurfaceRes":
                diff_surfaces.append(rid)

    assert diff_by_type == {"GfxSurfaceRes": 2376, "GfxSRVResource": 2376}, f"Unexpected A vs B diff: {diff_by_type}"
    assert identical_count == len(ma) - 4752
    # Confirm all 109 fixed signboard materials are 100% byte-identical between A and B
    for rid in targets_109:
        assert ma[rid].data() == mb[rid].data()

    # Verify per-mip SHA-256 bit-identity on ALL 2376 streamed textures directly between r30d inline & r31b inline+ZIP!
    mip_checked_tex = 0
    mip_checked_ext_levels = 0
    mip_checked_inl_levels = 0
    with zipfile.ZipFile(R31B_ZIP, "r") as zb:
        for rid in diff_surfaces:
            ta = gfx.Textur.aus_ressource(ma[rid])
            tb = gfx.Textur.aus_ressource(mb[rid])
            assert ta.format == tb.format and ta.flags == tb.flags == 264
            sz_a = ta.stufen_groessen()
            raw_a = ta.daten
            # Reconstruct full mip chain from r31b: external mips from ZIP + inline stub from tb.daten
            assert tb.extern_pfad and tb.extern_pfad.startswith("environment_package/tracks/shantou_n_dev/mipmaps/")
            zmember = "mipmaps/" + tb.extern_pfad.rsplit("/", 1)[-1]
            ext_blob = zb.read(zmember)
            pos_a = 0
            for em in tb.extern_mips:
                assert em.codec == 0 and em.gepackt == em.entpackt
                slice_b = ext_blob[em.offset : em.offset + em.entpackt]
                slice_a = raw_a[pos_a : pos_a + em.entpackt]
                assert slice_a == slice_b, f"External mip mismatch on {rid}"
                pos_a += em.entpackt
                mip_checked_ext_levels += 1
            # Inline tail
            inl_a = raw_a[pos_a:]
            inl_b = tb.daten
            assert inl_a == inl_b, f"Inline mip tail mismatch on {rid}"
            mip_checked_inl_levels += tb.mips
            mip_checked_tex += 1

    assert mip_checked_tex == 2376
    return {
        "total_resources": len(ma),
        "byte_identical_resources": identical_count,
        "diff_resources_by_type": diff_by_type,
        "all_109_signboard_mats_identical_between_A_and_B": True,
        "all_layers_idfs_lightmaps_radiance_probes_identical": True,
        "per_mip_byte_identity_verified": {
            "textures": mip_checked_tex,
            "external_levels": mip_checked_ext_levels,
            "inline_levels": mip_checked_inl_levels,
            "mismatches": 0,
        },
    }


def main():
    print("1) Extracting exact 109 signboard cubemap targets from frozen r29 vs r29-sign-cubemap-ab...")
    targets_109 = extract_exact_109_cubemap_targets()
    print(f"   Confirmed exact {len(targets_109)} GfxMaterialResource targets (single-byte me_useCubemaps 1->0).")

    print("2) Building Candidate A (r30d-cubemapfix on frozen r30c)...")
    res_a = build_cubemapfix_candidate(
        R30C_ERP, R30C_ZIP, R30D_DIR, R30D_ERP, R30D_ZIP, R30D_VER, R30D_DESC, targets_109
    )
    print(f"   A DONE: ERP={res_a['erp_sha256']} ({res_a['erp_bytes']} B), ZIP={res_a['zip_sha256']} ({res_a['zip_bytes']} B)")

    print("3) Building Candidate B (r31b-stream-cubemapfix on frozen r31-stream-ab)...")
    res_b = build_cubemapfix_candidate(
        R31_ERP, R31_ZIP, R31B_DIR, R31B_ERP, R31B_ZIP, R31B_VER, R31B_DESC, targets_109
    )
    print(f"   B DONE: ERP={res_b['erp_sha256']} ({res_b['erp_bytes']} B), ZIP={res_b['zip_sha256']} ({res_b['zip_bytes']} B)")

    print("4) Cross-verifying Candidate A (r30d) vs Candidate B (r31b) byte-for-byte & per-mip...")
    xver = cross_verify_r30d_vs_r31b(targets_109)
    print(f"   CROSS-VERIFY PASS: identical={xver['byte_identical_resources']}/{xver['total_resources']}, diff={xver['diff_resources_by_type']}, per-mip mismatches=0!")

    proof = {
        "generated_by": "rc06_r30d_and_r31b_cubemapfix_parallel.py",
        "source_109_reference": {
            "r29_erp_sha256": sha256_file(R29_ERP),
            "r29_sign_cubemap_ab_erp_sha256": sha256_file(R29_AB_ERP),
            "target_material_count": len(targets_109),
            "target_material_ids": sorted(targets_109.keys()),
        },
        "candidate_A_r30d": res_a,
        "candidate_B_r31b": res_b,
        "cross_verification_A_vs_B": xver,
    }
    proof_path = EVIDENCE / "agy-r30d-r31b-cubemapfix-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved full programmatic proof: {proof_path}")


if __name__ == "__main__":
    main()
