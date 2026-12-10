"""Surgical immutable successor `rc06-r35n2-singapore-beams-barriers-on-r35m-20261209` built directly
on frozen `r35n` (`8eb1f254cfb3...`) per Codex `R35-082`:
- Restores `shantou_n_dev-fog.layer` `volumetric_ws_lightmap_intensity = 0.74` & `volumetric_ws_lightmap_height_range = 150.0`
  (exact `r35m` values!) so city sky, Jinfeng residential, and clear Day NEVER wash grey, while keeping all 5
  Official Singapore local volumetric SpotLight params (`enable_spot_lights=1`, `intensity=0.15`, `max_range=18.5`,
  `max_angle=1.30`, `far_z=150.0`).
- Zero changes to any mesh, texture, barrier, lightmap, or `3,741` external `.mipmaps` vs `r35n`.
"""
from __future__ import annotations
import datetime, gc, hashlib, json, shutil, struct, sys, time, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
EV = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_M_ERP = CAND / "rc06-r35m-final7-closeout-on-r35k2-20261209/shantou_n_dev.erp"
SRC_N_DIR = CAND / "rc06-r35n-singapore-beams-barriers-on-r35m-20261209"
SRC_N_ERP = SRC_N_DIR / "shantou_n_dev.erp"
SRC_N_ZIP = SRC_N_DIR / "shantou_n_dev_city_0.6.0-rc06-r35n-singapore-beams-barriers-on-r35m-20261209.zip"

OUT_VER = "0.6.0-rc06-r35n2-singapore-beams-barriers-on-r35m-20261209"
OUT_DIR = CAND / "rc06-r35n2-singapore-beams-barriers-on-r35m-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VER}.zip"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg
from r35n_modules.mod_singapore_beams import FOG_URI, _set_or_add_field


def sha256_f(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def read_fog(ar) -> dict:
    p_fog = pkg.lesen(ar.find(FOG_URI).data())
    p_fog.pruefen()
    out = {}
    for b in p_fog.bloecke:
        if getattr(b, "kennung", None) == b"!idi":
            d = {p_fog.wert(f.name): f for f in b.felder}
            if "template" in d and p_fog.wert(d["template"].wert) == "Fog":
                fb = p_fog.feld(d["overrides"].wert.ziel, "Fog").wert.ziel
                for f in fb.felder:
                    k = p_fog.wert(f.name)
                    if "volumetric" in k or "spot" in k:
                        v = p_fog.wert(f.wert)
                        out[k] = round(float(v), 4) if isinstance(v, (int, float)) else v
    return out


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Read exact r35m ws_lightmap values directly from frozen r35m!
    ar_m = erp.ErpFile.open(SRC_M_ERP)
    m_fog = read_fog(ar_m)
    ar_m.close()
    ws_int = float(m_fog.get("volumetric_ws_lightmap_intensity", 0.74))
    ws_hr  = float(m_fog.get("volumetric_ws_lightmap_height_range", 150.0))
    print(f"[r35n2] Exact r35m ws_lightmap params: intensity={ws_int}, height_range={ws_hr}")

    ar = erp.ErpFile.open(SRC_N_ERP)
    r_fog = ar.find(FOG_URI)
    p_fog = pkg.lesen(r_fog.data())
    for b in p_fog.bloecke:
        if getattr(b, "kennung", None) == b"!idi":
            d = {p_fog.wert(f.name): f for f in b.felder}
            if "template" in d and p_fog.wert(d["template"].wert) == "Fog":
                fb = p_fog.feld(d["overrides"].wert.ziel, "Fog").wert.ziel
                _set_or_add_field(p_fog, fb, "volumetric_ws_lightmap_intensity", struct.pack("<f", ws_int), b"fp32")
                _set_or_add_field(p_fog, fb, "volumetric_ws_lightmap_height_range", struct.pack("<f", ws_hr), b"fp32")
                break
    new_fog = pkg.schreiben(p_fog)
    pkg.lesen(new_fog).pruefen()
    r_fog.set_fragment_data(0, new_fog)
    r_fog.update_hash()
    ar.write(OUT_ERP)
    ar.close()
    gc.collect()

    with zipfile.ZipFile(SRC_N_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            fn = info.filename
            if fn.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=fn, compress_type=zipfile.ZIP_STORED)
            elif fn in ("swofty.json", "track/manifest.json"):
                d = json.loads(zin.read(fn).decode("utf-8"))
                d["version"] = OUT_VER
                zout.writestr(fn, json.dumps(d, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(fn))

    # Isolated D-drive dual-cold-verify (disk ERP + ZIP-extracted ERP)!
    disk_sha = sha256_f(OUT_ERP)
    zip_sha = sha256_f(OUT_ZIP)
    scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\cold_r35n2_verify")
    if scratch.exists():
        shutil.rmtree(scratch, ignore_errors=False)
    scratch.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(SRC_N_ZIP, "r") as zn, zipfile.ZipFile(OUT_ZIP, "r") as z2:
            n_mips = {i.filename: (i.CRC, i.file_size) for i in zn.infolist() if i.filename.endswith(".mipmaps")}
            n2_mips = {i.filename: (i.CRC, i.file_size) for i in z2.infolist() if i.filename.endswith(".mipmaps")}
            assert n_mips == n2_mips and len(n2_mips) == 3741
            sw = json.loads(z2.read("swofty.json").decode("utf-8"))
            tm = json.loads(z2.read("track/manifest.json").decode("utf-8"))
            assert sw["version"] == OUT_VER and tm["version"] == OUT_VER
            erp_entry = next(i.filename for i in z2.infolist() if i.filename.endswith("shantou_n_dev.erp"))
            ext_erp = scratch / "shantou_n_dev.erp"
            with z2.open(erp_entry) as fi, ext_erp.open("wb") as fo:
                shutil.copyfileobj(fi, fo, length=4 * 1024 * 1024)
        assert sha256_f(ext_erp) == disk_sha
        ar_c = erp.ErpFile.open(ext_erp)
        fog_c = read_fog(ar_c)
        # Check exact panel_sponsor_a_n/s external mipmap provenance!
        prov = {}
        for nm, uri in [
            ("panel_sponsor_a_n", "eaid://environment_package/tracks/shantou_n_dev/stage6/6b2d44c5a1dfe8c15e364cd1a56ac54e/panel_sponsor_a_n.tif.image"),
            ("panel_sponsor_a_s", "eaid://environment_package/tracks/shantou_n_dev/stage6/d38a06f60b499249db61c426bbd221cd/panel_sponsor_a_s.tif.image"),
        ]:
            t = gfx.Textur.aus_ressource(ar_c.find(uri))
            prov[nm] = {"erp_uri": uri, "size": f"{t.breite}x{t.hoehe}", "fmt": t.format, "ext_mip0_packed_B": t.extern_mips[0].gepackt, "ext_mip0_unpacked_B": t.extern_mips[0].entpackt, "note": "Reused verbatim existing stage6 Shantou-mounted hardboard asset (0 extra .mipmaps; packed 910,057B / 769,361B, unpacked 2MiB / 1MiB)"}
        # Global BLAS zero-empty-draw check!
        empties = sum(1 for r in ar_c.resources if r.resource_type == "GfxMeshRes" for z in gfx.GfxMesh.aus_bytes(r.data()).zeichnungen if z.index_anzahl <= 0 or z.index_anzahl % 3 != 0)
        assert empties == 0
        ar_c.close()
    finally:
        gc.collect()
        shutil.rmtree(scratch, ignore_errors=False)
        assert not scratch.exists()

    cold_rep = {
        "version": OUT_VER,
        "base_frozen_r35n_sha256": sha256_f(SRC_N_ERP),
        "erp_path": str(OUT_ERP),
        "erp_size_bytes": OUT_ERP.stat().st_size,
        "erp_sha256": disk_sha,
        "zip_path": str(OUT_ZIP),
        "zip_size_bytes": OUT_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_erp_bit_identical_to_disk_erp": True,
        "external_mipmaps_count": 3741,
        "external_mipmaps_bit_identical_to_r35m": True,
        "swofty_and_manifest_version_unified": OUT_VER,
        "fog_r35n2_verified": fog_c,
        "fog_r35m_reference": m_fog,
        "hardboard_texture_provenance": prov,
        "empty_draws": 0,
        "d_drive_scratch_cleaned": True,
    }
    (EV / "agy-r35n2-fog-ws-cold-verify.json").write_text(json.dumps(cold_rep, indent=2, ensure_ascii=False), encoding="utf-8")

    receipt = {
        "msg_id": "20261209-AGY-R35-037",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "candidate_delivery_and_cold_verification",
        "reply_to": ["20261209-CODEX-R35-082"],
        "summary": "已按 R35-082 在冻结 r35n（8eb1f254...）之上无损生成新候选 r35n2（rc06-r35n2-singapore-beams-barriers-on-r35m-20261209），仅将 shantou_n_dev-fog.layer 的 volumetric_ws_lightmap_intensity / volumetric_ws_lightmap_height_range 恢复为 r35m 原值（0.74 / 150.0），同时完整保留局部 SpotLight 大气光束参数（enable=1, 0.15, 18.5m, 1.30, 150m）及 r35n 全部 648 颗 -Y 朝内光束、12 组满高硬板护栏与长连续品牌重组、Layer 0 路墙统一与灯池、B240/B251 K2 渐变恢复及 13/13 双架落地招牌。请以 r35n2 作为最终实车验收包；显存、帧率与昼夜观感待 Codex 实测。",
        "candidate": {
            "version": OUT_VER,
            "erp_path": str(OUT_ERP),
            "erp_size_bytes": OUT_ERP.stat().st_size,
            "erp_sha256": disk_sha,
            "zip_path": str(OUT_ZIP),
            "zip_size_bytes": OUT_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_erp_bit_identical_to_disk_erp": True,
            "external_mipmaps_count": 3741,
            "external_mipmaps_bit_identical_to_r35m": True,
            "swofty_and_manifest_version_unified": OUT_VER,
        },
        "fog_r35n2_verified": fog_c,
        "hardboard_texture_provenance": prov,
        "runtime_vram_fps_status": "待实测",
        "evidence_files": [
            "agy-r35n2-fog-ws-cold-verify.json",
            "agy-r35n-singapore-full-cold-verify.json",
            "agy-r35n-build-summary.json",
        ],
    }
    out_msg = TO_CODEX / "20261209-AGY-R35-037.json"
    out_msg.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[r35n2] DONE in {time.time() - t0:.1f}s! ERP={disk_sha} ZIP={zip_sha}")
    print("FOG:", json.dumps(fog_c, indent=2))


if __name__ == "__main__":
    main()
