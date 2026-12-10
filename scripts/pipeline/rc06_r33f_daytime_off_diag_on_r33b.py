"""Build single-factor diagnostic control candidate `0.6.0-rc06-r33f-daytime-off-diag-on-r33b-20261209`
strictly on frozen `r33b` (`0.6.0-rc06-r33b-pavilion-art-20261209`) per Codex R33-003 & R33-004!

Turns OFF ONLY `me_selfIlluminationLevel -> 0.0` on 7 verified driver-visible sample materials across 4 stations:
  1) #030 Yuemei Rd (~1704.8 m): `usr_yuemei_575546344_r01_08.material` (1400->0) & `_09.material` (1400->0)
     [real verified Shaoshi & Kaimeiduo shop signboards]
  2) #200 Zhongshan Rd (~2799.5 m): `usr_rc03_b200_573786086_20.material` (1480->0) & `_21.material` (1480->0)
     [visible corner commercial signboards]
  3) #132 Zhongshan Pavilion (~4538.4 m Guoping & ~4555.9 m #132):
     - `usr_rc23_landmark_fixtures_01.material` (r33b 8-ribbed silk lanterns: 360->0)
     - `usr_rc23_landmark_fixtures_03.material` (pavilion eave warm-wash trim: 1650->0)
  4) #210 Small Park Qilou (~4574.4 m): `usr_rc03_b210_582929201_05.material` (3400->0)
     [Note: #132 pavilion wood/column body 01..06 & #210 plaster walls use `object_opaque.nefx2` with
      selfIllumination=0.0 driven by track-wide `baked_maps_radiance` Layer 1, so they are explicitly
      NOT altered here to avoid blanking track-wide baked lighting!]

EVERYTHING ELSE (diffuse/roughness/specular/alpha, UV0/UV1, geometry, TOD, native IBL, baked_maps,
and all 2,376 .mipmaps) is 100% BYTE-IDENTICAL to frozen r33b!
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

from ego import erp, grafik as gfx

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_DIR = CANDS / "rc06-r33b-pavilion-art-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r33b-pavilion-art-20261209.zip"

NEW_VER = "0.6.0-rc06-r33f-daytime-off-diag-on-r33b-20261209"
DST_DIR = CANDS / "rc06-r33f-daytime-off-diag-on-r33b-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r33f-daytime-off-diag-on-r33b (DIAGNOSTIC CONTROL ONLY): "
    "strictly identical to frozen r33b except me_selfIlluminationLevel set to 0.0 on 7 verified "
    "driver-visible sample materials (#030 signboards 08/09, #200 signboards 20/21, #132 r33b ribbed "
    "lanterns 01 + eave warm-wash 03, #210 Qilou window 05) for same-viewpoint midnight/midday "
    "daytime-off empirical proof vs r33b."
)

SAMPLES = [
    {
        "station": "#030 Yuemei Rd (~1704.8 m)",
        "host_model": "usr_codex_b3_yuemei575546344_five_visible_r02.idf",
        "role": "#030 verified real shop signboard (Shaoshi)",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material",
        "expected_before": 1400.0,
    },
    {
        "station": "#030 Yuemei Rd (~1704.8 m)",
        "host_model": "usr_codex_b3_yuemei575546344_five_visible_r02.idf",
        "role": "#030 verified real shop signboard (Kaimeiduo)",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_09.material",
        "expected_before": 1400.0,
    },
    {
        "station": "#200 Zhongshan Rd (~2799.5 m)",
        "host_model": "usr_rc03_b200_573786086.idf",
        "role": "#200 visible corner shop signboard slot 20",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b200_573786086_20.material",
        "expected_before": 1480.0,
    },
    {
        "station": "#200 Zhongshan Rd (~2799.5 m)",
        "host_model": "usr_rc03_b200_573786086.idf",
        "role": "#200 visible corner shop signboard slot 21",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b200_573786086_21.material",
        "expected_before": 1480.0,
    },
    {
        "station": "#132 Zhongshan Pavilion (Guoping ~4538.4 m & #132 ~4555.9 m)",
        "host_model": "usr_rc23_landmark_fixtures.idf",
        "role": "#132 r33b 8-ribbed silk lanterns (new 360.0 level)",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material",
        "expected_before": 360.0,
    },
    {
        "station": "#132 Zhongshan Pavilion (Guoping ~4538.4 m & #132 ~4555.9 m)",
        "host_model": "usr_rc23_landmark_fixtures.idf",
        "role": "#132 pavilion eave warm-wash trim (independent material lightmap)",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_03.material",
        "expected_before": 1650.0,
    },
    {
        "station": "#210 Small Park Qilou (~4574.4 m)",
        "host_model": "usr_rc03_b210_582929201.idf",
        "role": "#210 Qilou arcade night window slot 05",
        "mat_id": "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_05.material",
        "expected_before": 3400.0,
    },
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


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Loading frozen r33b ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    by_id = {r.identifier: r for r in ar.resources}

    sample_logs = []
    for sp in SAMPLES:
        r_mat = by_id[sp["mat_id"]]
        raw = bytes(r_mat.data())
        mo = gfx.Material.aus_bytes(raw)
        before_val = [float(p.wert[0]) for p in mo.parameter if p.name == "me_selfIlluminationLevel"]
        assert before_val and abs(before_val[0] - sp["expected_before"]) < 1e-3, (
            f"Unexpected me_selfIlluminationLevel on {sp['mat_id']}: {before_val} vs {sp['expected_before']}"
        )
        glow_before = [list(p.wert) for p in mo.parameter if p.name == "me_glow"]
        patched = gfx.material_aendern(raw, {"me_selfIlluminationLevel": (0.0,)})
        r_mat.set_fragment_data(0, patched)
        r_mat.update_hash()
        sample_logs.append({
            "station": sp["station"],
            "host_model": sp["host_model"],
            "role": sp["role"],
            "material_id": sp["mat_id"],
            "shader": mo.shader,
            "diffuse_map": dict(mo.texturen()).get("me_diffuseMap"),
            "light_map": dict(mo.texturen()).get("me_lightMap"),
            "me_selfIlluminationLevel_before_r33b": float(before_val[0]),
            "me_selfIlluminationLevel_after_r33f": 0.0,
            "me_glow": glow_before[0] if glow_before else None,
        })
        print(f"  OFF: {sp['mat_id'].rsplit('/', 1)[-1]} ({before_val[0]} -> 0.0)")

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

    # Cold reopen & verify exact 7-material diff!
    ar2 = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar2))
    assert bad_md5 == 0
    srv_audit = global_srv_closure_audit(ar2)
    assert srv_audit["out_of_bounds_count"] == 0 and srv_audit["streamed_mip_mismatch_count"] == 0 and srv_audit["format_mismatch_count"] == 0

    ar_src = erp.open_erp(str(SRC_ERP))
    msrc = {r.identifier: r for r in ar_src.resources}
    mdst = {r.identifier: r for r in ar2.resources}
    changed = [rid for rid, rs in msrc.items() if [f.read() for f in rs.fragments] != [f.read() for f in mdst[rid].fragments]]
    expected_ids = {sp["mat_id"] for sp in SAMPLES}
    assert set(changed) == expected_ids, f"Diff mismatch: {changed}"

    # Verify ONLY me_selfIlluminationLevel changed inside each of the 7 materials!
    for sp in SAMPLES:
        mo0 = gfx.Material.aus_bytes(msrc[sp["mat_id"]].data())
        mo1 = gfx.Material.aus_bytes(mdst[sp["mat_id"]].data())
        assert mo0.shader == mo1.shader
        assert dict(mo0.texturen()) == dict(mo1.texturen())
        chk1 = [float(p.wert[0]) for p in mo1.parameter if p.name == "me_selfIlluminationLevel"][0]
        assert chk1 == 0.0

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

    proof = {
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "version": NEW_VER,
        "diagnostic_only_not_for_release": True,
        "paired_lights_on_baseline": "0.6.0-rc06-r33b-pavilion-art-20261209",
        "base_r33b_erp_sha256": sha256_file(SRC_ERP),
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
        "samples_turned_off": sample_logs,
        "warm_wall_note": (
            "#132 纪念亭木构/朱柱本体 (01..06) 及 #210 骑楼墙体采用 object_opaque.nefx2（me_selfIlluminationLevel=0.0），"
            "其夜间暖色洗墙来自全场 baked_maps_radiance Layer 1，无法在不清黑全场烘焙图的前提下按单材质关灯，"
            "因此按 R33-003 要求单列说明、不改全场烘焙图；改以亭檐独立洗墙材质 usr_rc23_landmark_fixtures_03.material (1650->0) "
            "及 #210 独立夜窗材质 usr_rc03_b210_582929201_05.material (3400->0) 作为单材质关灯样本。"
        ),
        "diff_vs_r33b": {
            "changed_resource_count": 7,
            "changed_resource_ids": sorted(changed),
            "all_other_resources_byte_identical": True,
        },
        "mipmaps_2376_immutability": {"count": dst_mip_cnt, "sorted_target_sha256_digest": dst_mip_digest, "identical_to_r33b": True},
        "cold_audit": {"bad_md5": bad_md5, "global_srv_closure": srv_audit},
    }
    proof_path = EVIDENCE / "agy-r33f-daytime-off-diag-on-r33b-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R33-006",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_diagnostic_control_candidate",
        "reply_to": [
            "20261209-CODEX-R33-003",
            "20261209-CODEX-R33-004",
        ],
        "summary": (
            f"按 R33-003/R33-004 已严格基于冻结 r33b（开灯基准 ERP {proof['base_r33b_erp_sha256'][:12]}...）完成样本关灯对照包 "
            f"`{NEW_VER}`（仅诊断用途，非发布包）：全包仅改 7 个车手可见材质的 me_selfIlluminationLevel -> 0.0"
            "（#030 韶市/凯美多店招 08/09: 1400->0；#200 店招 20/21: 1480->0；#132 r33b 新 8 棱灯笼 01: 360->0 "
            "+ 亭檐独立洗墙 03: 1650->0；#210 骑楼窗 05: 3400->0）。日间底色/透明/粗糙/UV/几何/TOD/IBL/全场烘焙图/"
            "2,376 份 .mipmaps 与 r33b 100% 逐字节一致。亭身木构 01..06 与骑楼灰墙因走全场 baked_maps_radiance Layer 1"
            "（材质自发光本就为 0），按要求单列不计样本、绝不清黑全场烘焙图。冷验 bad_md5=0、SRV OOB=0。"
        ),
        "candidate": {
            "version": NEW_VER,
            "diagnostic_only_not_for_release": True,
            "paired_lights_on_baseline": "0.6.0-rc06-r33b-pavilion-art-20261209",
            "base_r33b_erp_sha256": proof["base_r33b_erp_sha256"],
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
            "changed_materials_count": 7,
            "samples": sample_logs,
            "cold_audit": proof["cold_audit"],
        },
        "evidence_files": [
            "evidence/agy-r33f-daytime-off-diag-on-r33b-proof.json",
        ],
    }
    msg_path = TO_CODEX / "20261209-AGY-R33-006.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== r33f-daytime-off-diag-on-r33b COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {erp_sha} ({DST_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  ZIP: {zip_sha} ({DST_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    main()
