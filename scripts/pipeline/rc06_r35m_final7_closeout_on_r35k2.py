"""Master Final-7 Closeout Builder: `rc06-r35m-final7-closeout-on-r35k2-20261209`
Strictly built on frozen `r35k2` (`3da6cdf3f218d022f32d0e401f802b8f45bb7c3648f48030107a78995fca1f53`).

Integrates ALL 7 final closeout items cleanly into ONE single installable package with ZERO extra `.mipmaps`:
  #5 (Priority 1): Pit Entry First Gantry exposed inner leg encased inside SCON divider wall + outer leg behind outer SCON wall
  #7 (Priority 2): Final Corner Exit +50m DRS (`drs_activation_1`) & 2026 Active Aero (`x_mode_1`) + pre-corner `drs_detection_1`
  #4: Unblock G01/G02/G04 (remove 3 overlapping `mia_dressing_gantry_a`) + Brand-calibrated Night-ON/Day-OFF wash on all 7 gantries
  #6: Remap 5 Jinfeng residential/podium LML entries to Layer 1 dark (0.01, 0.01) + remove 48+48=96 twin-tower roof gold-band tris
  #2: Singapore-calibrated Night Road & Braking-Zone Illumination in Layer 0 (Start/Xinxing/troughs lifted, Yuemei 1809m protected, barrier-safe taper)
  #1 & #3: Native B240/B251 Night-ONLY signboard wash (Layer 3 BR) + wall-snapped non-mirrored retro & outer-circuit signs (Handi priority) in existing `usr_rc23_smallpark_signboards`
"""
from __future__ import annotations
import datetime, gc, hashlib, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35m_final7")
PREV_DIR.mkdir(parents=True, exist_ok=True)

CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
SRC_K2_DIR = CAND_ROOT / "rc06-r35k2-bbox-satin-land9-on-r35k-20261209"
SRC_K2_ERP = SRC_K2_DIR / "shantou_n_dev.erp"
SRC_K2_ZIP = SRC_K2_DIR / "shantou_n_dev_city_0.6.0-rc06-r35k2-bbox-satin-land9-on-r35k-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35m-final7-closeout-on-r35k2-20261209"
OUT_DIR = CAND_ROOT / "rc06-r35m-final7-closeout-on-r35k2-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = EVIDENCE_DIR / "agy-r35m-final7-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, licht
from r35k_modules.mod1_pavilion_132_s06_zone_e import build_layer3_1k_r35k
from r35m_modules.bc6h_io import LAYER_BYTES, encode_layer_4k_bc6h
from r35m_modules.mod_pit_and_drs import apply_pit_entry_and_drs
from r35m_modules.mod_gantries_and_jinfeng import apply_gantries_and_jinfeng, paint_layer3_bl_gantries
from r35m_modules.mod_road_layer0 import build_calibrated_layer0_4k
from r35m_modules.mod_signs_xgy_outer import apply_xgy_and_outer_signs, paint_layer3_br_shopsigns


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


COLD_VERIFY_M = r'''
import gc, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import bxml, erp, grafik as gfx, licht, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip

erp_m = Path(sys.argv[1])
zip_m = Path(sys.argv[2])
erp_k2 = Path(sys.argv[3])
zip_k2 = Path(sys.argv[4])
exp_ver = sys.argv[5]
out_json = Path(sys.argv[6])

def sha256_p(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()

scratch = ROOT / ".cache/shantou/cold_r35m_verify"
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True, exist_ok=True)

try:
    # 1. ZIP manifest unification + 3,741 external .mipmaps 100% bit-identity vs frozen r35k2
    with zipfile.ZipFile(zip_k2, "r") as zk:
        mips_k2 = {i.filename: (i.CRC, i.file_size) for i in zk.infolist() if i.filename.endswith(".mipmaps")}
    with zipfile.ZipFile(zip_m, "r") as zm:
        sw = json.loads(zm.read("swofty.json").decode("utf-8"))
        mf = json.loads(zm.read("track/manifest.json").decode("utf-8"))
        assert sw.get("version") == exp_ver, f"swofty version mismatch: {sw.get('version')}"
        assert mf.get("version") == exp_ver, f"manifest version mismatch: {mf.get('version')}"
        mips_m = {i.filename: (i.CRC, i.file_size) for i in zm.infolist() if i.filename.endswith(".mipmaps")}
        assert len(mips_m) == 3741 and mips_m == mips_k2, f"External mipmaps drift! {len(mips_m)} vs {len(mips_k2)}"
        erp_entry = next(n for n in zm.namelist() if n.endswith("/shantou_n_dev.erp"))
        zip_erp_path = scratch / "zip_extracted_shantou_n_dev.erp"
        with zm.open(erp_entry) as src, zip_erp_path.open("wb") as dst:
            shutil.copyfileobj(src, dst, 4 * 1024 * 1024)

    sha_disk = sha256_p(erp_m)
    sha_zip_erp = sha256_p(zip_erp_path)
    sha_zip = sha256_p(zip_m)
    assert sha_disk == sha_zip_erp, "Disk ERP and ZIP-extracted ERP SHA-256 mismatch!"

    # Grab frozen r35k2 radiance bytes for exact Layer 1/2 & Layer 3 Top-Half block comparison
    ar_k2 = erp.open_erp(erp_k2)
    f1_k2 = bytes(ar_k2.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    l1_k2 = f1_k2[LAYER_BYTES : 2 * LAYER_BYTES]
    l2_k2 = f1_k2[2 * LAYER_BYTES : 3 * LAYER_BYTES]
    l3_k2 = f1_k2[3 * LAYER_BYTES : 4 * LAYER_BYTES]
    ar_k2.close()
    del ar_k2
    gc.collect()

    dual_results = {}
    for tag, target_erp in (("disk_erp", erp_m), ("zip_extracted_erp", zip_erp_path)):
        ar = erp.open_erp(target_erp)
        res_ids = {r.identifier for r in ar.resources}

        # (a) Global DX12 BLAS zero-empty-draw gate across EVERY GfxMeshRes!
        empty_draws = 0
        mesh_cnt = 0
        for r in ar.resources:
            if r.resource_type == "GfxMeshRes":
                mesh_cnt += 1
                m = gfx.GfxMesh.aus_bytes(r.data())
                for z in m.zeichnungen:
                    if z.index_anzahl <= 0:
                        empty_draws += 1
        assert empty_draws == 0, f"{tag}: found {empty_draws} empty draws!"

        # (b) Active-scene PKG integrity + zero overlapping mia_dressing_gantry_a + full link closure!
        p_dress = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
        p_dress.pruefen()
        dress_insts = list(p_dress.instanzen())
        mia_rem = [i.name for i in dress_insts if "mia_dressing_gantry_a" in (i.modell or "")]
        assert len(mia_rem) == 0, f"{tag}: mia_dressing_gantry_a still present: {mia_rem}"

        missing_links = 0
        for r in ar.resources:
            if r.identifier.endswith(".layer"):
                pl = pkg.lesen(r.data())
                for inst in pl.instanzen():
                    mod_u = inst.modell or ""
                    if mod_u.startswith("eaid://environment_package/tracks/shantou_n_dev/"):
                        m_key = mod_u.split("?")[0] + "?model"
                        if m_key not in res_ids:
                            missing_links += 1
        assert missing_links == 0, f"{tag}: {missing_links} broken shantou_n_dev links!"

        # (c) Radiance Layer 1/2 byte-identical + Layer 3 Top-Half (Anping TL & Pavilion TR) 0 diff BC6H blocks across mip0..mip5!
        f1_m = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
        assert len(f1_m) == 4 * LAYER_BYTES
        assert f1_m[LAYER_BYTES : 2 * LAYER_BYTES] == l1_k2, f"{tag}: Layer 1 drifted!"
        assert f1_m[2 * LAYER_BYTES : 3 * LAYER_BYTES] == l2_k2, f"{tag}: Layer 2 drifted!"
        l3_m = f1_m[3 * LAYER_BYTES : 4 * LAYER_BYTES]
        off = 0; w = 4096; top_diff_blocks = {}
        for mi in range(6):
            bw = w // 4; sz = bw * bw * 16; half = bw // 2
            b_k2 = np.frombuffer(l3_k2[off : off + sz], dtype=np.uint8).reshape(bw, bw, 16)
            b_m = np.frombuffer(l3_m[off : off + sz], dtype=np.uint8).reshape(bw, bw, 16)
            # Check Anping TL ([:half, :half]) AND Pavilion TR ([:half, half:])
            d_tl = int(np.any(b_k2[:half, :half] != b_m[:half, :half], axis=-1).sum())
            d_tr = int(np.any(b_k2[:half, half:] != b_m[:half, half:], axis=-1).sum())
            top_diff_blocks[f"mip{mi}_{w}"] = {"anping_tl_diff": d_tl, "pavilion_tr_diff": d_tr}
            assert d_tl == 0 and d_tr == 0, f"{tag}: Layer 3 top-half drift at mip{mi}: TL={d_tl} TR={d_tr}"
            off += sz; w //= 2

        # (d) Item #2 Layer 0 decoded BC6H readback at Codex's EXACT photographed `por_track_a` UV points (`R35-069`/`R35-070`)!
        l0_1k = decode_layer_mip(f1_m[:LAYER_BYTES], mip_level=2)
        l0_k2_1k = decode_layer_mip(f1_k2[:LAYER_BYTES], mip_level=2)
        assert np.isfinite(l0_1k).all()
        def samp_uv(img, u, v):
            px = int(np.clip(u * 1024.0, 0, 1023))
            pz = int(np.clip(v * 1024.0, 0, 1023))
            return [round(float(val), 1) for val in img[pz, px]]
        def samp_xz(img, x, z):
            return samp_uv(img, x / 2048.0 + 0.44928214, z / 2048.0 + 0.49229777)
        l0_rb = {
            "Start_182m_right_asphalt_uv": samp_uv(l0_1k, 0.6826881, 0.828548),
            "RoadPool_220m_right_asphalt_uv": samp_uv(l0_1k, 0.6997217, 0.8330534),
            "Xinxing_511m_mid_uv": samp_uv(l0_1k, 0.7761142, 0.7515885),
            "YuemeiPool_1809m_new": samp_xz(l0_1k, 472.8, -372.2),
            "YuemeiPool_1809m_k2": samp_xz(l0_k2_1k, 472.8, -372.2),
            "Jinfeng_2884m_drv_lane": samp_xz(l0_1k, 128.0, -308.0),
            "MainStr_6200m": samp_xz(l0_1k, 201.5, 608.8),
        }
        assert l0_rb["Start_182m_right_asphalt_uv"][1] > 720.0, f"{tag}: Start right lane missed! {l0_rb}"
        assert l0_rb["Xinxing_511m_mid_uv"][1] > 750.0 and l0_rb["MainStr_6200m"][1] > 800.0
        assert abs(l0_rb["YuemeiPool_1809m_new"][1] - l0_rb["YuemeiPool_1809m_k2"][1]) <= 15.0

        # (e) Item #5 Pit Entry leg clearance readback!
        kit_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc05_pit_entry_kit"
        kp = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{kit_base}.idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
        kib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{kit_base}.idf?lod=all&ib=0")).daten, dtype="<u2")
        km = gfx.GfxMesh.aus_bytes(ar.find(f"{kit_base}.idf?lod=0&mesh").data())
        s04_v = np.unique(np.concatenate([kib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64)+km.teilnetze[z.teilnetz].basis_vertex for z in km.zeichnungen if km.materialnamen[km.teilnetze[z.teilnetz].material]=="04"]))
        p04 = kp[s04_v]
        race_ctr = np.array([-315.6449, 541.4397]); race_nrm = np.array([-0.09743, 0.995242])
        low_in = p04[(p04[:, 1] < 2.0) & (p04[:, 2] < 550.0)]
        in_off = (low_in[:, [0, 2]] - race_ctr[None, :]) @ race_nrm
        assert float(in_off.min()) >= 4.243 and float(in_off.max()) <= 5.083, f"{tag}: pit inner leg OOB: {in_off.min()}..{in_off.max()}"

        # (f) Item #6 LML 5 Jinfeng dark + 0 twin-tower roof tris in usr_rc22_landmark_fixtures slot 03!
        lk = licht.Lichtkarte.aus_bytes(ar.find(licht.LML_RADIANCE_KENNUNG).data())
        lml_map = {e.uid.hex().lower(): e for e in lk.eintraege}
        for uid_pref in ("fb58c77d3182", "fe916ea39fab", "129fb95d2c57", "3df7f98aeb04", "4559a62793b0"):
            e = next(v for k, v in lml_map.items() if k.startswith(uid_pref))
            assert e.schicht == 1 and abs(e.u - 0.01) < 0.005 and abs(e.v - 0.01) < 0.005, f"{tag}: Jinfeng LML wrong: {e}"
        lm22_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc22_landmark_fixtures"
        lm_p = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{lm22_base}.idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
        lm_ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{lm22_base}.idf?lod=all&ib=0"))
        lm_ib = np.frombuffer(lm_ibp.daten, dtype="<u4" if lm_ibp.stride == 4 else "<u2")
        lm_m = gfx.GfxMesh.aus_bytes(ar.find(f"{lm22_base}.idf?lod=0&mesh").data())
        s03_tris = np.concatenate([(lm_ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64)+lm_m.teilnetze[z.teilnetz].basis_vertex).reshape(-1,3) for z in lm_m.zeichnungen if lm_m.materialnamen[lm_m.teilnetze[z.teilnetz].material]=="03"])
        tc03 = lm_p[s03_tris].mean(1)
        rem_ne = int(((tc03[:,0]>=-223.5)&(tc03[:,0]<=-187.5)&(tc03[:,1]>=96.5)&(tc03[:,1]<=98.2)&(tc03[:,2]>=-338.5)&(tc03[:,2]<=-300.0)).sum())
        rem_sw = int(((tc03[:,0]>=-288.5)&(tc03[:,0]<=-253.0)&(tc03[:,1]>=121.5)&(tc03[:,1]<=123.5)&(tc03[:,2]>=-321.5)&(tc03[:,2]<=-284.0)).sum())
        assert rem_ne == 0 and rem_sw == 0 and len(s03_tris) == 1164

        # (g) Item #7 Trackmarkup BXML readback!
        doc_tm = bxml.read_resource(ar.find("eaid://environment_package/tracks/shantou_n_dev/track_space_data/shantou_n_dev_common.trackmarkup"))
        tm_z = {}
        def w_tm(el):
            if not isinstance(el, bxml.Element): return
            if el.name == "MarkupElement" and el.attrib.get("Name") in ("drs_detection_1","drs_activation_1","x_mode_1","x_mode_2","ers_override_detection_1","ers_override_activation_1"):
                tm_z[el.attrib["Name"]] = [el.attrib.get("Start"), el.attrib.get("End")]
            for c in el.children: w_tm(c)
        w_tm(doc_tm.root)
        assert tm_z["drs_activation_1"] == ["0.893512321739", "0.050735684061"]
        assert tm_z["x_mode_1"] == ["0.893512321739", "0.070987978828"]
        assert tm_z["drs_detection_1"] == ["0.866800662", "0.869800662"]

        # (h) Item #1/#3/#4 LML Layer 3 user count = 2 (Anping+Pavilion) + 7 (Gantries) + 4 (B240/B251/Handi/Fuping) = 13!
        l3_cnt = sum(1 for e in lk.eintraege if e.schicht == 3)
        assert l3_cnt == 13, f"{tag}: expected 13 Layer 3 users, got {l3_cnt}"

        # (i) Pavilion slot 01 celadon satin preserved from r35k2!
        pav01_s = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_01.material").data()).texturen()["me_surfaceMap"]
        assert pav01_s.endswith("usr_r35k_pavilion_celadon_satin_s.tif")

        dual_results[tag] = {
            "gfx_mesh_count": mesh_cnt,
            "empty_draws": empty_draws,
            "missing_links": missing_links,
            "mia_gantry_a_remaining": 0,
            "layer1_and_2_byte_identical_to_r35k2": True,
            "layer3_top_half_bc6h_diff_blocks_mip0_to_mip5": top_diff_blocks,
            "layer3_total_users": l3_cnt,
            "layer0_bc6h_readback": l0_rb,
            "pit_inner_leg_race_off_m": [round(float(in_off.min()), 3), round(float(in_off.max()), 3)],
            "twin_tower_crown_tris_remaining": {"ne": rem_ne, "sw": rem_sw, "slot03_kept": int(len(s03_tris))},
            "trackmarkup_zones": tm_z,
            "pavilion_celadon_satin_preserved": True,
        }
        ar.close()
        del ar
        gc.collect()

    out_payload = {
        "version": exp_ver,
        "base_frozen_r35k2_erp_sha256": sha256_p(erp_k2),
        "erp_sha256": sha_disk,
        "erp_size_bytes": erp_m.stat().st_size,
        "zip_sha256": sha_zip,
        "zip_size_bytes": zip_m.stat().st_size,
        "zip_manifest_versions_unified": True,
        "external_mipmaps_bit_identical_count": 3741,
        "dual_cold_results": dual_results,
    }
    out_json.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False), encoding="utf-8")
finally:
    if scratch.exists():
        shutil.rmtree(scratch, ignore_errors=False)
    assert not scratch.exists()
'''


def main():
    t0 = datetime.datetime.now()
    k2_sha = sha256_file(SRC_K2_ERP)
    assert k2_sha == "3da6cdf3f218d022f32d0e401f802b8f45bb7c3648f48030107a78995fca1f53", f"Unexpected r35k2 SHA: {k2_sha}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for p in (OUT_ERP, OUT_ZIP):
        if p.exists():
            p.unlink()

    print(f"=== Building FINAL-7 CLOSEOUT r35m ({OUT_VERSION}) on frozen r35k2 ({k2_sha[:12]}) ===", flush=True)
    ar = erp.open_erp(SRC_K2_ERP)

    # 1) Items #5 & #7 (Priority #1 & #2)
    print("[1/5] Applying #5 Pit Entry Gantry Leg Protection & #7 DRS / 2026 Active Aero...", flush=True)
    res_5_7 = apply_pit_entry_and_drs(ar)

    # 2) Items #4 & #6
    print("[2/5] Applying #4 Cross-Track Gantries (Unblock + Night Wash) & #6 Jinfengtan/148...", flush=True)
    res_4_6 = apply_gantries_and_jinfeng(ar)

    # 3) Items #1 & #3
    print("[3/5] Applying #1 Xiaogongyuan Retro Signs & #3 Outer-Circuit Open Shop Signs...", flush=True)
    res_1_3 = apply_xgy_and_outer_signs(ar)

    # 4) Item #2 (Layer 0) + Single Layer 3 Assembly (preserving r35k2 Top-Half bit-identically + Layer 1/2 byte-identically!)
    print("[4/5] Calibrating #2 Layer 0 Road BC6H + Assembling Layer 3 (Top-Half exact r35k2 + BL Gantries + BR B240/B251)...", flush=True)
    l0_bc6h, res_2 = build_calibrated_layer0_4k(ar)

    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    assert len(old_f1) == 4 * LAYER_BYTES
    l1_keep = old_f1[LAYER_BYTES : 2 * LAYER_BYTES]
    l2_keep = old_f1[2 * LAYER_BYTES : 3 * LAYER_BYTES]

    # Build Layer 3 1K: Top-Half EXACTLY from r35k2 (`build_layer3_1k_r35k()`), Bottom-Left = #4 Gantries, Bottom-Right = #1 B240/B251!
    L3_1k = build_layer3_1k_r35k()
    paint_layer3_bl_gantries(L3_1k)
    paint_layer3_br_shopsigns(L3_1k)
    assert np.isfinite(L3_1k).all()
    # Save full 1K Layer 3 preview PNG!
    l3_tm = (np.clip(L3_1k / (L3_1k + 180.0), 0.0, 1.0) ** (1.0 / 2.2) * 255.0).astype(np.uint8)
    Image.fromarray(l3_tm).save(PREV_DIR / "r35m_layer3_full_quadrants_proof.png")

    L3_4k = np.repeat(np.repeat(L3_1k, 4, axis=0), 4, axis=1)
    l3_bc6h = encode_layer_4k_bc6h(L3_4k)
    del L3_4k; gc.collect()

    r_rad.set_fragment_data(1, l0_bc6h + l1_keep + l2_keep + l3_bc6h)
    r_rad.update_hash()

    # Save ERP
    print(f"[5/5] Writing immutable ERP -> {OUT_ERP} ...", flush=True)
    ar.write(OUT_ERP)
    ar.close()
    del ar
    gc.collect()

    # Pack unified ZIP preserving all 3,741 external .mipmaps bit-identically!
    print(f"Packing unified ZIP -> {OUT_ZIP} ...", flush=True)
    with zipfile.ZipFile(SRC_K2_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w") as zout:
        for info in zin.infolist():
            fn = info.filename
            if fn == "swofty.json":
                sw = json.loads(zin.read(fn).decode("utf-8"))
                sw["version"] = OUT_VERSION
                zout.writestr(fn, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif fn == "track/manifest.json":
                mf = json.loads(zin.read(fn).decode("utf-8"))
                mf["version"] = OUT_VERSION
                zout.writestr(fn, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif fn.endswith("/shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=fn, compress_type=zipfile.ZIP_STORED)
            else:
                # Copy raw external .mipmaps & metadata verbatim (preserving exact CRC & compression!)
                data = zin.read(fn)
                zout.writestr(info, data)

    # Run isolated D-drive dual-cold-verify child subprocess!
    print("Running isolated D-drive dual-cold-verify subprocess...", flush=True)
    env = os.environ.copy()
    env["TMP"] = env["TEMP"] = str(ROOT / ".cache/shantou")
    subprocess.run(
        [sys.executable, "-c", COLD_VERIFY_M, str(OUT_ERP), str(OUT_ZIP), str(SRC_K2_ERP), str(SRC_K2_ZIP), OUT_VERSION, str(COLD_JSON)],
        check=True,
        env=env,
    )
    cv = json.loads(COLD_JSON.read_text(encoding="utf-8"))
    # Merge build summary into cold verify JSON for single-source evidence!
    cv["build_summary_7_items"] = {
        "item_5_and_7": res_5_7,
        "item_4_and_6": res_4_6,
        "item_1_and_3": res_1_3,
        "item_2_road_layer0": res_2,
    }
    COLD_JSON.write_text(json.dumps(cv, indent=2, ensure_ascii=False), encoding="utf-8")

    dt = (datetime.datetime.now() - t0).total_seconds()
    print(f"\n=== ALL 7 ITEMS BUILT & DUAL-COLD-VERIFIED IN {dt:.1f}s! ===", flush=True)
    print(f"ERP SHA-256: {cv['erp_sha256']} ({cv['erp_size_bytes']} B)")
    print(f"ZIP SHA-256: {cv['zip_sha256']} ({cv['zip_size_bytes']} B)")
    print(f"Cold-Verify JSON: {COLD_JSON}")


if __name__ == "__main__":
    main()
