"""RC06-r28 Single-Factor Garage A/B Candidate (ISOLATED — DOES NOT TOUCH FROZEN R26, R27, LIVE ERP, OR GAME!):
Reads FROZEN r26 shantou_n_dev.erp (SHA-256 2c13578a...) -> writes pure single-factor A/B candidate:
  playtest-rc06-20261207/candidates/rc06-r28-garage-ab-20261209/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r28-garage-ab-20261209/shantou_n_dev_city_0.6.0-rc06-r28-garage-ab-20261209.zip

ONLY change vs frozen r26 (2c13578a):
- Expands verified within-team byte-identical stage29 -> core_assets garage_liveries SRV/Surface reuse
  from 2 pilot teams (38 pairs) to ALL 156/156 verified identical pairs (+118 pairs, 0 cross-team merges,
  0 lighting/geometry/pitwall changes!), enabling a textbook single-factor VRAM A/B measurement in F1 25!
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, pkg
import rc06_r23_step21_codex_joint_8pt_fix as r23

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r26-20261209/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r26-20261209/shantou_n_dev_city_0.6.0-rc06-r26-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r28-garage-ab-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r28-garage-ab-20261209.zip"
VER_STR = "0.6.0-rc06-r28-garage-ab-20261209"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def main():
    print(f"Opening FROZEN r26 ERP (read-only): {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    pairs_p = EVIDENCE_DIR / "r24-night-garage-mip-pairs-20261208.json"
    pdata = json.loads(pairs_p.read_text(encoding="utf-8"))

    remap_srv = {}
    remap_img = {}
    ext_bytes_added = 0
    already_done_in_r26 = 0
    for p in pdata["pairs"]:
        assert p["whole_file"] == "same" and p["same_mip_layout"] and p["same_format_header"] and p["same_low_mips"] and p["srv_matches_except_correct_image_reference"]
        tex_img = p["texture"]
        tex_srv = tex_img[:-len(".image")]
        st_srv = f"eaid://environment_package/tracks/shantou_n_dev/stage29/core_assets/objects/textures/garage_liveries/{tex_srv}"
        co_srv = f"eaid://environment_package/core_assets/objects/textures/garage_liveries/{tex_srv}"
        st_img = st_srv + ".image"
        co_img = co_srv + ".image"
        if ar.find(st_srv) is None and ar.find(st_img) is None:
            already_done_in_r26 += 1
            continue
        assert ar.find(co_srv) is not None and ar.find(co_img) is not None, f"Missing core target {co_srv}"
        remap_srv[st_srv] = co_srv
        remap_img[st_img] = co_img
        ext_bytes_added += int(p["stage_external_bytes"])

    rewired_mats = 0
    rewired_slots = 0
    for r in ar.resources:
        if not r.identifier.endswith(".material"):
            continue
        raw = r.data()
        if b"stage29/core_assets/objects/textures/garage_liveries/" not in raw:
            continue
        m = gfx.Material.aus_bytes(raw)
        slot_updates = {sl: remap_srv[uri] for sl, uri in m.texturen().items() if uri in remap_srv}
        if slot_updates:
            r.set_fragment_data(0, r23.material_replace_by_slot(raw, konstanten={}, slot_to_new_uri=slot_updates))
            r.update_hash()
            rewired_mats += 1
            rewired_slots += len(slot_updates)

    delete_ids = set(remap_srv.keys()) | set(remap_img.keys())
    st_bytes = [u.encode("utf-8") for u in delete_ids]
    dangling = []
    for r in ar.resources:
        if r.identifier in delete_ids or r.identifier.endswith((".image", ".dds")) or "?lod=" in r.identifier:
            continue
        raw_all = b"".join(f.read() for f in r.fragments)
        if b"stage29/core_assets/objects/textures/garage_liveries/" in raw_all:
            for u_b in st_bytes:
                if u_b in raw_all:
                    dangling.append((r.identifier, u_b.decode()))
    assert len(dangling) == 0, f"Dangling refs: {dangling[:5]}"

    removed_res = 0
    removed_inline = 0
    kept = []
    for r in ar.resources:
        if r.identifier in delete_ids:
            removed_res += 1
            removed_inline += sum(len(f.read()) for f in r.fragments)
        else:
            kept.append(r)
    ar.resources[:] = kept

    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)

    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=name)
            elif name in ("swofty.json", "track/manifest.json"):
                obj = json.loads(zin.read(name).decode("utf-8"))
                obj["version"] = VER_STR
                zout.writestr(name, json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    # Cold verify on disk
    ar_chk = erp.open_erp(OUT_ERP)
    bad_md5 = 0; missing_tex = 0
    for r in ar_chk.resources:
        h = hashlib.md5()
        for f in r.fragments:
            h.update(f.read())
        if hasattr(r, "hash") and r.hash and r.hash != h.digest():
            bad_md5 += 1
        if r.identifier.endswith(".material"):
            m = gfx.Material.aus_bytes(r.data())
            for _, uri in m.texturen().items():
                if uri and uri.startswith("eaid://") and ar_chk.find(uri) is None:
                    missing_tex += 1
    assert bad_md5 == 0 and missing_tex == 0

    e_h = sha256(OUT_ERP)
    z_h = sha256(OUT_ZIP)
    rep = {
        "build": VER_STR,
        "base_frozen_r26_sha256": "2c13578a89980e30943ee5bddf8c43f079ba64cf6c59513cbef3e9befdf6e913",
        "single_factor_scope": "ONLY expands verified within-team byte-identical stage29->core_assets garage_liveries SRV/Surface reuse from 38 pairs (r26) to all 156/156 pairs (+118 pairs); 0 lighting/geometry/pitwall changes vs r26!",
        "erp_path": str(OUT_ERP),
        "erp_sha256": e_h,
        "erp_size_mib": round(OUT_ERP.stat().st_size / (1024 * 1024), 2),
        "resources": len(ar_chk.resources),
        "zip_path": str(OUT_ZIP),
        "zip_sha256": z_h,
        "already_done_in_r26_pairs": already_done_in_r26,
        "newly_rewired_pairs": len(remap_srv),
        "total_pairs_reused_cumulative": already_done_in_r26 + len(remap_srv),
        "materials_rewired_in_this_step": rewired_mats,
        "slots_rewired_in_this_step": rewired_slots,
        "stage29_resources_removed": removed_res,
        "inline_bytes_removed_mib": round(removed_inline / (1024 * 1024), 2),
        "nominal_external_high_mip_added_mib": round(ext_bytes_added / (1024 * 1024), 1),
        "nominal_external_high_mip_total_156_mib": 1931.8,
        "cold_audit": {"bad_md5": bad_md5, "missing_tex": missing_tex, "dangling_refs": 0},
    }
    (EVIDENCE_DIR / "agy_r28_garage_ab_summary.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SINGLE-FACTOR GARAGE A/B READY (156/156 pairs, +{len(remap_srv)} pairs, -{removed_res} res, bad_md5=0, missing_tex=0):")
    print(f"  ERP: {OUT_ERP} SHA256={e_h}")
    print(f"  ZIP: {OUT_ZIP} SHA256={z_h}")


if __name__ == "__main__":
    main()
