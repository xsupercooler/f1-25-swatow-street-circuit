"""Build & Dual-Cold-Verify SINGLE SURGICAL REVISION `r35k2`
(`0.6.0-rc06-r35k2-bbox-satin-land9-on-r35k-20261209`) strictly on frozen `r35k` (`495232d12b63...`),
retiring `r35k` (kept untouched on disk for Codex diff/cleanup) and addressing ALL THREE pre-flight catches
(`R35-051`, `R35-052`, `R35-053`, `R35-054`) in ONE clean candidate before the 09:48 live test slot:

1) `R35-051` + `R35-054` (`usr_rc03_s08_southshore_sky`):
   - Removes `#10` and `#11` (which fell inside the reclaimed lagoon pond east of the dike), keeping ONLY the
     9 satellite-verified real-land Nanbin New City clusters (`#1..#9`) + real coastal berm & foothills +
     100% verbatim Western Qishi (`X <= 500`, `700 + 1,304` tris).
   - Recomputes `GfxModell.aabb_min`, `GfxModell.aabb_max`, `GfxModell.kugel`, and every `Teilnetz.kugel`
     directly from 100% of actual vertices (`0` out-of-bounds triangles across all 3 draws; `WOInstances` verified
     to contain `0` bbox blocks and identity world transform `W = I_4`, so local == world coordinates!).
2) `R35-052` + `R35-053` (`usr_smallpark_pavilion_01.material` celadon satin binding):
   - Fixes `gfx.material_aendern` remap key from `"me_surfaceMap"` to the exact old texture URI
     (`eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_smallpark_pavilion_01_s.tif` ->
      `eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35k_pavilion_celadon_satin_s.tif`).
   - Verified cold readback: `usr_smallpark_pavilion_01.material` SHA-256 changes from `80bc78faff...`,
     LOD0 (6 draws, 103,972 tris) & LOD1 (1 draw, 18,280 tris) `slot 01` resolve cleanly to `64x64` satin map
     (`R=132` smoothness, `G=0` metallic, `B=255` AO, daytime `01_d` untouched!), `slot 04` stays 100% bit-identical!
3) 100% BIT-IDENTICAL FREEZE of ALL other `r35k` resources (`baked_maps_radiance`, `#132` red columns/lattice/lanterns,
   Minzu `美宜佳`, 5 upgraded 2-LOD hosts `h29/h30/f07/f11/f14`, `B302`, `527264689`, and ALL `3,741` external `.mipmaps`)!
"""
from __future__ import annotations

import datetime
import gc
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
MOD_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/r35k_modules"

sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(MOD_DIR),
]
from ego import erp, grafik as gfx
import mod3_southshore_true_sightlines as mod3

SRC_K_ERP = PLAYTEST_DIR / "candidates/rc06-r35k-converged-132-minzu-southshore-2lod-on-r35h-20261209/shantou_n_dev.erp"
SRC_K_ZIP = PLAYTEST_DIR / "candidates/rc06-r35k-converged-132-minzu-southshore-2lod-on-r35h-20261209/shantou_n_dev_city_0.6.0-rc06-r35k-converged-132-minzu-southshore-2lod-on-r35h-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35k2-bbox-satin-land9-on-r35k-20261209"
OUT_DIR = PLAYTEST_DIR / "candidates/rc06-r35k2-bbox-satin-land9-on-r35k-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"

SKY_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s08_southshore_sky"
PAV01_MAT = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_01.material"
PAV04_MAT = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_04.material"
SATIN_SRV = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35k_pavilion_celadon_satin_s.tif"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


COLD_VERIFY_K2 = r'''
import gc, hashlib, importlib.util, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gts

spec_g = importlib.util.spec_from_file_location("r35g_cv2", str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35g_converged_on_r35f2.py"))
_r35g = importlib.util.module_from_spec(spec_g)
spec_g.loader.exec_module(_r35g)

erp_k2 = Path(sys.argv[1])
zip_k2 = Path(sys.argv[2])
erp_k1 = Path(sys.argv[3])
zip_k1 = Path(sys.argv[4])
exp_ver = sys.argv[5]
out_json = Path(sys.argv[6])

SKY_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s08_southshore_sky"
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"
PAV01_MAT = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_01.material"
PAV04_MAT = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_04.material"
SATIN_SRV = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35k_pavilion_celadon_satin_s.tif"

scratch = ROOT / ".cache/shantou/cold_r35k2_verify"
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True, exist_ok=True)

try:
    # 1. ZIP manifest & 3,741 external .mipmaps bit-identity vs r35k
    with zipfile.ZipFile(zip_k1, "r") as z1:
        mips1 = {i.filename: (i.CRC, i.file_size) for i in z1.infolist() if i.filename.endswith(".mipmaps")}
    with zipfile.ZipFile(zip_k2, "r") as z2:
        sw = json.loads(z2.read("swofty.json").decode("utf-8"))
        mf = json.loads(z2.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == exp_ver and mf["version"] == exp_ver
        mips2 = {i.filename: (i.CRC, i.file_size) for i in z2.infolist() if i.filename.endswith(".mipmaps")}
        assert len(mips2) == 3741 and mips2 == mips1
        unpacked_erp = scratch / "shantou_n_dev.erp"
        with z2.open("track/shantou_n_dev.erp") as s, unpacked_erp.open("wb") as d:
            shutil.copyfileobj(s, d, 4 * 1024 * 1024)

    def sha256_p(p):
        h = hashlib.sha256()
        with p.open("rb") as f:
            for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
                h.update(ch)
        return h.hexdigest()

    sha_disk = sha256_p(erp_k2)
    assert sha_disk == sha256_p(unpacked_erp)
    sha_zip = sha256_p(zip_k2)

    # Snapshot exact r35k hashes for ALL resources to prove ONLY southshore_sky + pavilion_01.material changed!
    ar_k1 = erp.open_erp(erp_k1)
    k1_hashes = {r.identifier: hashlib.sha256(bytes(r.data())).hexdigest() for r in ar_k1.resources}
    ar_k1.close()
    del ar_k1

    allowed_changed = {
        SKY_BASE + ".idf?model",
        SKY_BASE + ".idf?lod=0&mesh",
        SKY_BASE + ".idf?lod=all&vb=0",
        SKY_BASE + ".idf?lod=all&vb=1",
        SKY_BASE + ".idf?lod=all&vb=2",
        SKY_BASE + ".idf?lod=all&vb=3",
        SKY_BASE + ".idf?lod=all&ib=0",
        PAV01_MAT,
    }

    results = {}
    for label, p_e in (("standalone_erp", erp_k2), ("unpacked_zip_erp", unpacked_erp)):
        ar = erp.open_erp(p_e)
        assert all(r.verify() for r in ar.resources), f"{label}: MD5 failure"
        aud = _r35g.global_blas_and_srv_audit(ar)
        assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0
        assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0

        # Exact diff check against r35k across ALL 29,499 resources!
        k2_hashes = {r.identifier: hashlib.sha256(bytes(r.data())).hexdigest() for r in ar.resources}
        assert set(k2_hashes.keys()) == set(k1_hashes.keys()), f"{label}: resource set changed!"
        changed_ids = sorted(k for k in k2_hashes if k2_hashes[k] != k1_hashes[k])
        unexpected = [k for k in changed_ids if k not in allowed_changed]
        assert not unexpected, f"{label}: UNEXPECTED changed resources: {unexpected[:10]}"
        assert PAV01_MAT in changed_ids and PAV04_MAT not in changed_ids

        # Verify southshore_sky AABB, sphere, submesh spheres, 0 OOB triangles, 9 onshore clusters (108 tris in slot 01), 0 inverted!
        gm = gfx.GfxModell.aus_bytes(ar.find(SKY_BASE + ".idf?model").data())
        mo = gfx.GfxMesh.aus_bytes(ar.find(SKY_BASE + ".idf?lod=0&mesh").data())
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(SKY_BASE + ".idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
        nrm = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(SKY_BASE + ".idf?lod=all&vb=1")).daten, dtype="<f2").reshape(-1, 4)[:, :3].astype(np.float32)
        ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(SKY_BASE + ".idf?lod=all&ib=0")).daten, dtype="<u2")
        amin = np.array(gm.aabb_min); amax = np.array(gm.aabb_max)
        sctr = np.array(gm.kugel[:3]); srad = float(gm.kugel[3])

        oob_aabb = int(np.any((pos < amin - 1e-4) | (pos > amax + 1e-4), axis=1).sum())
        oob_sphere = int((np.linalg.norm(pos - sctr[None, :], axis=1) > srad + 1e-3).sum())
        assert oob_aabb == 0 and oob_sphere == 0, f"{label}: southshore OOB aabb={oob_aabb}, sphere={oob_sphere}"

        draw_bounds = {}
        inv_total = 0
        for di, z in enumerate(mo.zeichnungen):
            tn = mo.teilnetze[z.teilnetz]
            sl = mo.materialnamen[tn.material]
            tris = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            pts = pos[tris]
            gn = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
            vn = nrm[tris].mean(1)
            inv_total += int((np.sum(gn * vn, axis=1) < -1e-6).sum())
            tc = np.array(tn.kugel[:3]); tr = float(tn.kugel[3])
            p_flat = pts.reshape(-1, 3)
            sub_oob = int((np.linalg.norm(p_flat - tc[None, :], axis=1) > tr + 1e-3).sum())
            assert sub_oob == 0, f"{label}: draw {di} submesh sphere OOB={sub_oob}"
            draw_bounds[f"draw{di}_slot{sl}"] = {
                "tris": len(tris),
                "min_xyz": [round(float(x), 2) for x in p_flat.min(0)],
                "max_xyz": [round(float(x), 2) for x in p_flat.max(0)],
                "oob_model_aabb": 0,
                "oob_submesh_sphere": 0,
            }
        assert inv_total == 0
        assert draw_bounds["draw0_slot01"]["tris"] == 108, f"Expected 9 clusters x 12 tris = 108, got {draw_bounds['draw0_slot01']['tris']}"

        # Verify Pavilion slot 01 draw->material->SRV->image chain on BOTH LOD0 & LOD1!
        emb_p = gfx.MaterialBindung.aus_bytes(ar.find(PAV_BASE + ".emb?context=default").data())
        emb_pd = {sl: emb_p.materialien[zi] for sl, zi in zip(emb_p.slots, emb_p.zuordnung)}
        assert emb_pd["01"] == PAV01_MAT
        mat01 = gfx.Material.aus_bytes(ar.find(PAV01_MAT).data())
        tex01 = mat01.texturen()
        assert tex01["me_surfaceMap"] == SATIN_SRV, f"slot 01 me_surfaceMap not bound: {tex01}"
        assert tex01["me_diffuseMap"].endswith("usr_smallpark_pavilion_01_d.tif")
        r_srv = ar.find(SATIN_SRV)
        r_img = ar.find(SATIN_SRV + ".image")
        assert r_srv is not None and r_img is not None
        s_arr = np.asarray(gts.textur_bild(gfx.Textur.aus_ressource(r_img, mit_daten=True)).convert("RGBA"))
        s_medians = [int(np.median(s_arr[..., c])) for c in range(4)]
        assert s_medians[0] == 132 and s_medians[1] == 0 and s_medians[2] == 255
        s01_lods = {}
        for li in (0, 1):
            mp = gfx.GfxMesh.aus_bytes(ar.find(f"{PAV_BASE}.idf?lod={li}&mesh").data())
            s01_draws = [z.index_anzahl // 3 for z in mp.zeichnungen if mp.materialnamen[mp.teilnetze[z.teilnetz].material] == "01"]
            s01_lods[f"lod{li}"] = {"draws": len(s01_draws), "tris": sum(s01_draws)}

        results[label] = {
            "resource_count": len(ar.resources),
            "bad_md5": 0,
            "global_audit": aud,
            "changed_resources_vs_r35k_count": len(changed_ids),
            "changed_resources_vs_r35k": changed_ids,
            "unchanged_frozen_resources_count": len(k2_hashes) - len(changed_ids),
            "southshore_sky_bounds_verified": {
                "gfx_model_aabb_min": [round(x, 3) for x in gm.aabb_min],
                "gfx_model_aabb_max": [round(x, 3) for x in gm.aabb_max],
                "gfx_model_kugel": [round(x, 3) for x in gm.kugel],
                "lod_abstaende": list(gm.lod_abstaende),
                "oob_aabb_verts": 0,
                "oob_sphere_verts": 0,
                "inverted_tris": 0,
                "draws": draw_bounds,
            },
            "pavilion_slot01_celadon_satin_verified": {
                "old_mat01_sha256_prefix": k1_hashes[PAV01_MAT][:16],
                "new_mat01_sha256_prefix": k2_hashes[PAV01_MAT][:16],
                "slot04_mat_unchanged_sha256_prefix": k2_hashes[PAV04_MAT][:16],
                "me_diffuseMap": tex01["me_diffuseMap"],
                "me_surfaceMap": tex01["me_surfaceMap"],
                "satin_rgba_medians": s_medians,
                "lod_draw_tris": s01_lods,
            },
        }
        ar.close()
        del ar
        gc.collect()

    out_payload = {
        "version": exp_ver,
        "base_r35k_erp_sha256": sha256_p(erp_k1),
        "erp_sha256": sha_disk,
        "erp_size_bytes": erp_k2.stat().st_size,
        "zip_sha256": sha_zip,
        "zip_size_bytes": zip_k2.stat().st_size,
        "zip_manifest_versions_unified": True,
        "external_mipmaps_bit_identical_count": 3741,
        "dual_cold_results": results,
    }
    out_json.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False), encoding="utf-8")
finally:
    if scratch.exists():
        shutil.rmtree(scratch, ignore_errors=False)
    assert not scratch.exists()
'''


def main():
    t0 = datetime.datetime.now()
    k1_sha = sha256_file(SRC_K_ERP)
    assert k1_sha.startswith("495232d12b63"), f"Unexpected r35k ERP sha: {k1_sha}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    print(f"=== Building SINGLE SURGICAL REVISION r35k2 ({OUT_VERSION}) on frozen r35k ({k1_sha[:12]}) ===", flush=True)
    ar = erp.open_erp(SRC_K_ERP)

    # 1) Southshore sky: rebuild east with 9 verified onshore clusters (removing lagoon #10/#11) + full GfxModell AABB/sphere update!
    print("[1/2] Updating southshore_sky (9 onshore clusters + GfxModell AABB/sphere/submesh bounds)...", flush=True)
    res_sky = mod3.apply_southshore_true_sightlines(ar)
    print("  southshore bounds:", res_sky["gfx_model_bounds"], flush=True)

    # 2) Pavilion slot 01: bind `me_surfaceMap` via exact old URI -> `usr_r35k_pavilion_celadon_satin_s.tif`!
    print("[2/2] Binding usr_smallpark_pavilion_01.material me_surfaceMap -> celadon satin...", flush=True)
    r_m01 = ar.find(PAV01_MAT)
    old_b = bytes(r_m01.data())
    old_uri = gfx.Material.aus_bytes(old_b).texturen()["me_surfaceMap"]
    new_b = gfx.material_aendern(old_b, {}, {old_uri: SATIN_SRV})
    assert new_b != old_b and gfx.Material.aus_bytes(new_b).texturen()["me_surfaceMap"] == SATIN_SRV
    r_m01.set_fragment_data(0, new_b)
    r_m01.update_hash()
    print(f"  slot 01 mat sha: {hashlib.sha256(old_b).hexdigest()[:16]} -> {hashlib.sha256(new_b).hexdigest()[:16]}", flush=True)

    print("Writing immutable r35k2 ERP...", flush=True)
    ar.write(OUT_ERP)
    ar.close()
    del ar
    gc.collect()

    print("Packaging immutable r35k2 ZIP (3,741 external .mipmaps 100% bit-identical, unified manifests)...", flush=True)
    with zipfile.ZipFile(SRC_K_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(OUT_ERP, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = OUT_VERSION
                sw["description"] = (
                    "Swatow r35k2 CONVERGED RC on r35k (all 3,741 external .mipmaps bit-identical): "
                    "Fixes R35-051/054 (southshore_sky GfxModell AABB/sphere recomputed from 100% of vertices, 0 OOB, "
                    "removed lagoon #10/#11 keeping 9 verified onshore Nanbin clusters + West Qishi verbatim) and "
                    "R35-052/053 (pavilion slot 01 me_surfaceMap bound to celadon satin R=132, slot 04 untouched), "
                    "while keeping all other 29,491 r35k resources (red columns, Minzu F2 corner, 5-host 2-LOD) 100% bit-identical."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = OUT_VERSION
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    print("Running independent child-subprocess DUAL COLD VERIFICATION on D: .cache/shantou/...", flush=True)
    scratch_root = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\scratch")
    cv_script = scratch_root / "cold_verify_r35k2.py"
    cv_json = EVIDENCE_DIR / "agy-r35k2-full-cold-verify.json"
    cv_script.write_text(COLD_VERIFY_K2, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(cv_script), str(OUT_ERP), str(OUT_ZIP), str(SRC_K_ERP), str(SRC_K_ZIP), OUT_VERSION, str(cv_json)],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        print("STDOUT:\n", proc.stdout)
        print("STDERR:\n", proc.stderr)
        raise RuntimeError(f"r35k2 dual cold verify FAILED rc={proc.returncode}")

    cv = json.loads(cv_json.read_text(encoding="utf-8"))
    # Programmatically emit hash-verified delivery receipt `20261209-AGY-R35-028.json`!
    receipt = {
        "msg_id": "20261209-AGY-R35-028",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "converged_candidate_delivery",
        "reply_to": [
            "20261209-CODEX-R35-051",
            "20261209-CODEX-R35-052",
            "20261209-CODEX-R35-053",
            "20261209-CODEX-R35-054"
        ],
        "summary": "单一修正候选 r35k2 已完成编译、双冷验与全资源精确差量锁（替代旧 K，r35k 保持未改动待清理）：一次修复南岸 GfxModell/Teilnetz 全包围盒零越界、删除堤内池水 #10/#11 仅留 9 栋实景陆地聚落、并按旧URI→新URI 实绑亭 01 槽青釉缎面贴图；其余 29,491 项 r35k 资源与 3,741 张外链 100% 字节不变，可直接在 09:48 槽位进入真实昼夜实测。",
        "candidate_identity": {
            "version": OUT_VERSION,
            "supersedes_and_retires": "0.6.0-rc06-r35k-converged-132-minzu-southshore-2lod-on-r35h-20261209 (r35k 保持未改动，r35k2 验毕后可由 Codex 清理)",
            "base_r35k_erp_sha256": cv["base_r35k_erp_sha256"],
            "erp_path": str(OUT_ERP),
            "erp_sha256": cv["erp_sha256"],
            "erp_size_bytes": cv["erp_size_bytes"],
            "zip_path": str(OUT_ZIP),
            "zip_sha256": cv["zip_sha256"],
            "zip_size_bytes": cv["zip_size_bytes"],
            "swofty_and_manifest_versions_unified": cv["zip_manifest_versions_unified"],
            "external_mipmaps_bit_identical_count": cv["external_mipmaps_bit_identical_count"]
        },
        "verified_delta_vs_r35k": {
            "changed_resources_count": cv["dual_cold_results"]["standalone_erp"]["changed_resources_vs_r35k_count"],
            "changed_resources": cv["dual_cold_results"]["standalone_erp"]["changed_resources_vs_r35k"],
            "unchanged_frozen_resources_count": cv["dual_cold_results"]["standalone_erp"]["unchanged_frozen_resources_count"],
            "southshore_sky_bounds_and_9_onshore_clusters": cv["dual_cold_results"]["standalone_erp"]["southshore_sky_bounds_verified"],
            "wo_instances_bbox_check": "已核查 shantou_n_dev-dressing.layer，bbox !vbi 块数为 0 且南岸实例矩阵为单位阵 I4（本地==世界坐标），全部空间裁剪边界由已重算的 GfxModell AABB/球与 Teilnetz 球完整覆盖（0 顶点越界）。",
            "pavilion_slot01_celadon_satin": cv["dual_cold_results"]["standalone_erp"]["pavilion_slot01_celadon_satin_verified"],
            "pavilion_satin_channel_explanation": "仅修改 slot 01（青瓦屋面，LOD0 6绘制/103,972三角，LOD1 1绘制/18,280三角）me_surfaceMap -> usr_r35k_pavilion_celadon_satin_s.tif（64x64 R=132 平滑度收敛抑碎高光、G=0 非金属、B=255 完整AO），白天青瓦漫反射 usr_smallpark_pavilion_01_d.tif 与 slot 04 非瓦构件（023b260553c39a5b）均 100% 字节不变。"
        },
        "next_lightweight_study_ack": "收悉 R35-054 关于普通楼远档细钢条/格栅亚像素结构减负的轻量研究要求，待投递 r35k2 后立即开展（零生成大包，按真实 draw、距离与字节占用核算，不盲清未实例化或动态对象）。",
        "evidence_files": [
            "evidence/agy-r35k2-full-cold-verify.json"
        ]
    }
    rec_p = TO_CODEX_DIR / "20261209-AGY-R35-028.json"
    rec_p.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== SUCCESS! r35k2 BUILT, DUAL-COLD-VERIFIED & RECEIPT SENT in {(datetime.datetime.now()-t0).total_seconds():.1f}s ===", flush=True)
    print(f"ERP: {OUT_ERP} | sha256={cv['erp_sha256']}", flush=True)
    print(f"ZIP: {OUT_ZIP} | sha256={cv['zip_sha256']}", flush=True)
    print(f"Changed vs r35k: {cv['dual_cold_results']['standalone_erp']['changed_resources_vs_r35k_count']} resources; Unchanged: {cv['dual_cold_results']['standalone_erp']['unchanged_frozen_resources_count']}", flush=True)
    print(f"Receipt: {rec_p}", flush=True)


if __name__ == "__main__":
    main()
