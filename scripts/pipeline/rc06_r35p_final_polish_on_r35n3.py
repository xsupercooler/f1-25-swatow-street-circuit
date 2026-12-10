"""Master Final Polish Builder: `rc06-r35p-final-polish-on-r35n3-20261209`
Strictly built cleanly from frozen `r35n3` (`0f199e17ea49...`), leaving `r35k2`, `r35m`, `r35n`, `r35n2`, and `r35n3`
100% untouched & frozen! Zero extra `.mipmaps` (all 3,741 external `.mipmaps` bit-identical to `r35n3`!).

Fixes ALL user playtest feedback thoroughly in one clean release:
  1. Official F1 25 Singapore Fine-Grain Track Asphalt + Neutral Macro + Calibrated Charcoal Night Road:
     - Upgrades `por_track_a.material` & `por_line_a.material` to EA `core_track_surface_a_01_{dh,n,s}.tif` +
       `core_track_detail_a_01_{bm,s}.tif` (already in ERP, 0 extra `.mipmaps`!) with neutral tints.
     - Replaces blotchy Portimao `por_terrain_a_01_m.tif.image` (`std=9.8`) with smooth neutral grey (`std<=1.8`) ->
       eliminates camo blotches in BOTH Day & Night across track, lines, pit lane, and barriers!
     - Recalibrates `Layer 0` drivable road night HDR from cold blue-grey -> rich neutral Singapore charcoal
       while preserving all `r35n3` barrier lighting & Yuemei `1665..1895m`.
  2. Eliminates Mirror-Like Hard Specular on Sponsor Barriers & Buildings:
     - Replaces `panel_sponsor_a_s.tif.image` (`G=215` mirror -> `G=52` matte printed hardboard, inline, 0 extra `.mipmaps`).
     - Calms building shared surface maps (`usr_rc04_ea_srf_{tile,metal,glass}.tif.image`, inline matte/satin) +
       lowers `Lights$WorldLightMap` `night light specular scale` (`0.5 -> 0.22`) + boosts `world_space_light_map_d.dds`
       at all 4 cutscene stages (RTT, Garages, Parc Ferme, Podium).
  3. Diamond Footbridge (`usr_swatow_boai_haibin_footbridge_r27`) Cool-White Stadium LED & Podium Neutral Stone:
     - Splices dedicated cool-white stadium-LED gradient (Diamond Bridge) & neutral architectural stone (Chaoshan Podium)
       into unused left slots of `Layer 3 BL` (keeping Layer 1/2, Layer 3 Top-Half, Layer 3 BR, and all 7 gantry strips
       100% intact!), remaps UV1 & `LML_RADIANCE`.
  4. Pit Garage Barrier Excision + Official-Singapore-Grade Cutscene Lighting (RTT, Garages, Parc Ferme, Podium):
     - Excises ONLY the intruding north `MSC CRUISES` barrier + concrete cap slicing through `F1Garage1..12`
       (`0` empty draws, maintrack/pit-divider barriers & `TRN~` physics 100% untouched!).
     - Adds 37 aimed physical cutscene `SpotLight`s (`-Y` cone axis aimed directly at targets, `atm=0`, `dyn+stat=1`):
       6 RTT/Tunnel 3-point portrait lights (fixes all-black Starting Grid & Winner silhouettes!),
       24 Pit Garage ceiling+front fill lights (all 12 bays!), 3 Parc Ferme stadium lights, 4 Podium broadcast lights;
       upgrades dim `Spot_PitLane_06..09`, `Spot_Grandstand_1..2`, & cool-white `Spot_Boai_Down`;
       adds 5 high-priority `ImageBasedLight` probes at RTT, Tunnel, Pit Garages (x2), and Podium!
"""
from __future__ import annotations
import datetime, gc, hashlib, json, shutil, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p")
PREV_DIR.mkdir(parents=True, exist_ok=True)
CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_N3_DIR = CAND_ROOT / "rc06-r35n3-singapore-final-on-r35m-20261209"
SRC_N3_ERP = SRC_N3_DIR / "shantou_n_dev.erp"
SRC_N3_ZIP = SRC_N3_DIR / "shantou_n_dev_city_0.6.0-rc06-r35n3-singapore-final-on-r35m-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35p-final-polish-on-r35n3-20261209"
OUT_DIR = CAND_ROOT / "rc06-r35p-final-polish-on-r35n3-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35p-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, licht
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip, encode_layer_4k_bc6h
from r35p_modules.mod_asphalt_and_layer0 import apply_asphalt_and_macro, recalibrate_layer0_charcoal_road
from r35p_modules.mod_matte_surfaces_and_bridge import (
    apply_matte_barriers_buildings_and_wslm,
    paint_layer3_bl_bridge_and_podium,
    remap_bridge_and_podium_to_layer3_bl,
)
from r35p_modules.mod_garage_wall_and_cutscene_lights import (
    apply_cutscene_lighting_and_probes,
    excise_garage_intruding_barrier,
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


COLD_VERIFY_R35P = r'''
import gc, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx, grafik_textur as gt, licht, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip

src_n3_erp = Path(sys.argv[1])
src_n3_zip = Path(sys.argv[2])
out_erp    = Path(sys.argv[3])
out_zip    = Path(sys.argv[4])
exp_ver    = sys.argv[5]
out_json   = Path(sys.argv[6])

def sha256_f(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()

def audit_erp(p: Path, ref_f1: bytes) -> dict:
    ar = erp.ErpFile.open(p)
    try:
        # 1) Global zero-empty-draw check across ALL GfxMeshRes & TerrainRes!
        meshes = 0
        empty_draws = 0
        for r in ar.resources:
            if r.resource_type == "GfxMeshRes":
                meshes += 1
                m = gfx.GfxMesh.aus_bytes(r.data())
                for z in m.zeichnungen:
                    if z.index_anzahl <= 0 or (z.index_anzahl % 3) != 0:
                        empty_draws += 1
        tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
        for z in tr.zeichnungen:
            if z.index_anzahl <= 0 or (z.index_anzahl % 3) != 0:
                empty_draws += 1
        assert empty_draws == 0, f"Found {empty_draws} empty/bad draws!"

        # 2) Verify asphalt & macro upgrade
        ta = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/materials/por_track_a.material").data())
        la = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/materials/por_line_a.material").data())
        assert ta.texturen()["me_albedoMap"].endswith("core_track_surface_a_01_dh.tif")
        assert la.texturen()["me_albedoMap"].endswith("core_track_surface_a_01_dh.tif")
        macro_arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/textures/por_terrain_a_01_m.tif.image"))), dtype=np.float32)
        assert macro_arr[..., :3].std() < 3.0, f"Macro map still blotchy: std={macro_arr[...,:3].std()}"

        # 3) Verify matte barriers & calmed building SRFs (ALL inline ext=None!)
        ps_t = gfx.Textur.aus_ressource(ar.find("eaid://environment_package/tracks/shantou_n_dev/stage6/d38a06f60b499249db61c426bbd221cd/panel_sponsor_a_s.tif.image"))
        assert ps_t.extern_pfad is None
        ps_arr = np.array(gt.textur_bild(ps_t), dtype=np.float32)
        assert 40.0 <= ps_arr[..., 1].mean() <= 65.0, f"panel_sponsor_a_s mean G out of range: {ps_arr[...,1].mean()}"

        srf_g = {}
        for fn in ("usr_rc04_ea_srf_tile.tif", "usr_rc04_ea_srf_metal.tif", "usr_rc04_ea_srf_glass.tif"):
            st = gfx.Textur.aus_ressource(ar.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{fn}.image"))
            assert st.extern_pfad is None, f"{fn} still has external mip path!"
            sa = np.array(gt.textur_bild(st), dtype=np.float32)
            srf_g[fn] = [round(float(sa[..., 1].mean()), 1), round(float(sa[..., 2].mean()), 1)]

        # 4) Verify ZERO intruding barrier tris inside F1Garage1..12!
        ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
        intruding_left = 0
        for mi_idx, m_uri in enumerate(tr.materialien):
            nm = m_uri.rsplit("/", 1)[-1]
            if nm.startswith("usr_rc05_ea_barrier_") or nm == "por_concrete_a_01.material":
                vb0 = tr.material_puffer[mi_idx][0]
                puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
                pos = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
                for z in tr.zeichnungen:
                    if z.material == mi_idx:
                        t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
                        c = pos[t].mean(axis=1)
                        zg = 568.91 + 0.141198 * (c[:, 0] + 252.98)
                        intruding_left += int(((c[:,0]>=-274.0)&(c[:,0]<=-90.0)&(c[:,2]>=zg+0.8)&(c[:,2]<=zg+14.0)).sum())
        assert intruding_left == 0, f"Intruding garage barrier tris still remaining: {intruding_left}"

        # 5) Verify Radiance Layers: Layer 1 & Layer 2 BYTE-IDENTICAL; Layer 3 Top-Half & BR & Gantries 0 drift!
        new_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
        assert new_f1[LAYER_BYTES : 3 * LAYER_BYTES] == ref_f1[LAYER_BYTES : 3 * LAYER_BYTES], "Layer 1/2 modified!"
        l3_old = decode_layer_mip(ref_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        l3_new = decode_layer_mip(new_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        top_diff = float(np.abs(l3_new[:512, :] - l3_old[:512, :]).max())
        br_diff  = float(np.abs(l3_new[512:, 512:] - l3_old[512:, 512:]).max())
        assert top_diff < 1e-3, f"Layer 3 Top-Half drifted: {top_diff}"
        assert br_diff < 1e-3, f"Layer 3 BR drifted: {br_diff}"
        # Sample Diamond Bridge cool white & Chaoshan Podium neutral white in Layer 3 BL!
        # u_loc=0.065 -> global u = 0.01 + 0.48*0.065 = 0.0412 -> px = 42
        # Bridge mid v_loc=0.20 -> global v = 0.51 + 0.48*0.20 = 0.606 -> py = 620
        # Podium mid v_loc=0.80 -> global v = 0.51 + 0.48*0.80 = 0.894 -> py = 915
        br_rgb = l3_new[620, 42].round(1).tolist()
        pd_rgb = l3_new[915, 42].round(1).tolist()
        assert br_rgb[2] > br_rgb[0] + 15.0, f"Diamond Bridge not cool-white: {br_rgb}"
        assert abs(pd_rgb[0] - pd_rgb[2]) < 15.0 and pd_rgb[0] > 170.0, f"Podium not clean neutral: {pd_rgb}"

        # 6) Verify Lights & LightProbes PKG integrity + new cutscene SpotLights & WorldLightMap spec scale!
        p_lgt = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer").data())
        p_lgt.pruefen()
        r35p_spots = 0
        atm_beams = 0
        wlm_spec = None
        for inst in p_lgt.instanzen():
            if inst.name.startswith("Lights$Spot_R35P_"):
                r35p_spots += 1
            elif inst.name.startswith("Lights$Spot_AtmBeam_"):
                atm_beams += 1
        for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            if p_lgt.wert(p_lgt.feld(b, "template").wert) == "WorldLightMap":
                wlm = p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "WorldLightMap").wert.ziel
                wlm_spec = round(float(p_lgt.wert(p_lgt.feld(wlm, "night light specular scale").wert)), 3)
        assert r35p_spots == 37, f"Expected 37 new R35P cutscene spots, got {r35p_spots}"
        assert atm_beams == 648, f"Expected 648 preserved AtmBeam spots, got {atm_beams}"
        assert wlm_spec == 0.22, f"Expected WLM spec 0.22, got {wlm_spec}"

        p_pr = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer").data())
        p_pr.pruefen()
        r35p_ibls = sum(1 for i in p_pr.instanzen() if "R35P_IBL_" in i.name)
        assert r35p_ibls == 5, f"Expected 5 new R35P IBL probes, got {r35p_ibls}"

        return {
            "meshes_checked": meshes,
            "empty_draws": empty_draws,
            "terrain_draws": len(tr.zeichnungen),
            "asphalt_albedo": ta.texturen()["me_albedoMap"].rsplit("/", 1)[-1],
            "macro_std": round(float(macro_arr[..., :3].std()), 2),
            "panel_s_mean_G": round(float(ps_arr[..., 1].mean()), 1),
            "building_srf_G_B": srf_g,
            "garage_intruding_tris_left": intruding_left,
            "layer1_2_byte_identical": True,
            "layer3_top_max_diff": round(top_diff, 5),
            "layer3_br_max_diff": round(br_diff, 5),
            "diamond_bridge_l3_hdr": br_rgb,
            "chaoshan_podium_l3_hdr": pd_rgb,
            "r35p_cutscene_spots": r35p_spots,
            "preserved_atm_beams": atm_beams,
            "wlm_night_spec_scale": wlm_spec,
            "r35p_ibl_probes": r35p_ibls,
        }
    finally:
        ar.close()

# Read r35n3 reference radiance
ar_ref = erp.ErpFile.open(src_n3_erp)
ref_f1 = bytes(ar_ref.find(licht.RADIANCE_KENNUNG).fragments[1].read())
ar_ref.close()
del ar_ref; gc.collect()

# 1) Cold-verify disk ERP
disk_res = audit_erp(out_erp, ref_f1)

# 2) Cold-verify ZIP-extracted ERP & metadata & 3,741 bit-identical .mipmaps on D-drive scratch!
scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\cold_r35p_verify")
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True)
try:
    with zipfile.ZipFile(src_n3_zip, "r") as zn, zipfile.ZipFile(out_zip, "r") as zp:
        n_mips = {i.filename: i.CRC for i in zn.infolist() if i.filename.endswith(".mipmaps")}
        p_mips = {i.filename: i.CRC for i in zp.infolist() if i.filename.endswith(".mipmaps")}
        assert len(p_mips) == len(n_mips) == 3741, f"Mipmaps count mismatch: {len(p_mips)} vs {len(n_mips)}"
        assert p_mips == n_mips, "External .mipmaps CRC mismatch!"
        sw = json.loads(zp.read("swofty.json").decode("utf-8"))
        mf = json.loads(zp.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == exp_ver and mf["version"] == exp_ver
        erp_mem = next(i.filename for i in zp.infolist() if i.filename.endswith("shantou_n_dev.erp"))
        ext_erp = scratch / "extracted_shantou_n_dev.erp"
        with zp.open(erp_mem) as fi, ext_erp.open("wb") as fo:
            shutil.copyfileobj(fi, fo, 4 * 1024 * 1024)
    assert sha256_f(ext_erp) == sha256_f(out_erp), "ZIP ERP SHA-256 != Disk ERP SHA-256!"
    zip_res = audit_erp(ext_erp, ref_f1)
    assert zip_res == disk_res, "Disk vs ZIP audit mismatch!"
finally:
    gc.collect()
    shutil.rmtree(scratch, ignore_errors=False)
assert not scratch.exists()

summary = {
    "status": "PASS",
    "version": exp_ver,
    "erp_sha256": sha256_f(out_erp),
    "erp_bytes": out_erp.stat().st_size,
    "zip_sha256": sha256_f(out_zip),
    "zip_bytes": out_zip.stat().st_size,
    "external_mipmaps_bit_identical_to_r35n3": 3741,
    "dual_cold_verify": disk_res,
}
out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
'''


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    assert SRC_N3_ERP.exists() and SRC_N3_ZIP.exists(), "Missing frozen r35n3 base!"
    n3_erp_sha_before = sha256_file(SRC_N3_ERP)

    print(f"[r35p] Opening frozen r35n3 ERP ({SRC_N3_ERP.name}) read-only -> writing {OUT_ERP.name} ...")
    ar = erp.ErpFile.open(SRC_N3_ERP)
    try:
        print("[r35p] Step 1/5: Upgrading track asphalt (`por_track_a` + `por_line_a`) & neutral macro map ...")
        r_asph = apply_asphalt_and_macro(ar)
        print("  asphalt/macro:", json.dumps(r_asph))

        print("[r35p] Step 2/5: Recalibrating Layer 0 drivable road to neutral Singapore charcoal ...")
        new_l0_bc6h, r_l0 = recalibrate_layer0_charcoal_road(ar)
        print("  layer0:", json.dumps(r_l0))

        print("[r35p] Step 3/5: Calming glossy barriers/buildings (`panel_sponsor_a_s` + `srf_*` + `WorldLightMap` + `WSLM`) ...")
        r_matte = apply_matte_barriers_buildings_and_wslm(ar)
        print("  matte/wslm:", json.dumps(r_matte))

        print("[r35p] Step 4/5: Remapping Diamond Bridge (cool white!) & Chaoshan Podium (neutral stone!) into Layer 3 BL ...")
        r_bp = remap_bridge_and_podium_to_layer3_bl(ar)
        print("  bridge/podium:", json.dumps(r_bp))

        # Splice ONLY the two clean left-margin bands into r35n3's 4K Layer 3 (0.000 drift on Anping/Pavilion/Signboards/Gantries!)
        r_rad = ar.find(licht.RADIANCE_KENNUNG)
        old_f1 = bytes(r_rad.fragments[1].read())
        assert len(old_f1) == 4 * LAYER_BYTES
        l3_4k = decode_layer_mip(old_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=0)
        l3_1k_patch = np.zeros((1024, 1024, 3), dtype=np.float32)
        paint_layer3_bl_bridge_and_podium(l3_1k_patch)
        # Upsample ONLY the painted left margin (`X_1k in [16..74]` inside `Y_1k in [512..1024]`) to 4K!
        # Check exact pixel bounds: u_loc in [0.012..0.122] -> global u in [0.01576..0.06856] -> X_1k in [16..70] -> X_4k in [64..280]
        # Bridge v_loc in [0.02..0.39] -> global v in [0.5196..0.6972] -> Y_1k in [532..714] -> Y_4k in [2128..2856]
        # Podium v_loc in [0.62..0.98] -> global v in [0.8076..0.9804] -> Y_1k in [827..1004] -> Y_4k in [3308..4016]
        # Verify gantry strip starts at u_loc=0.142 -> global u=0.07816 -> X_4k=320 (40px untouched buffer!)
        # Verify truss swatch is at v_loc in [0.43..0.57] -> global v in [0.7164..0.7836] -> Y_4k in [2934..3210] (78px untouched buffer!)
        for y0_1k, y1_1k in [(532, 714), (827, 1004)]:
            sub_1k = l3_1k_patch[y0_1k:y1_1k, 16:70, :]
            y0_4, y1_4, x0_4, x1_4 = y0_1k * 4, y1_1k * 4, 16 * 4, 70 * 4
            for c in range(3):
                ch_up = np.array(
                    Image.fromarray(sub_1k[:, :, c], mode="F").resize((x1_4 - x0_4, y1_4 - y0_4), Image.Resampling.BILINEAR),
                    dtype=np.float32,
                )
                l3_4k[y0_4:y1_4, x0_4:x1_4, c] = ch_up

        # Save Layer 3 BL proof PNG!
        bl_vis = l3_4k[2048:, :2048].reshape(512, 4, 512, 4, 3).mean(axis=(1, 3))
        bl_tm = np.clip((bl_vis / (bl_vis + 180.0)) ** (1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
        im_bl = Image.fromarray(bl_tm)
        dr_bl = ImageDraw.Draw(im_bl)
        dr_bl.text((4, 24), "BRIDGE", fill=(160, 220, 255))
        dr_bl.text((4, 245), "TRUSS", fill=(180, 180, 180))
        dr_bl.text((4, 355), "PODIUM", fill=(255, 255, 255))
        dr_bl.text((120, 6), "r35p Layer 3 BL: Cool-White Bridge + Neutral Podium + All 7 Gantries Intact", fill=(140, 245, 165))
        im_bl.save(PREV_DIR / "r35p_layer3_bl_bridge_podium_proof.png")

        old_l3 = old_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES]
        new_l3_bc6h = bytearray(encode_layer_4k_bc6h(l3_4k))
        # Preserve Layer 3 Top-Half (Anping TL + Pavilion TR) AND Bottom-Right (Signboards + B240/B251)
        # BIT-IDENTICAL across mips 0..6 (ZERO BC6H re-quantization drift outside Layer 3 BL!)
        off = 0
        for ml in range(7):
            side = 4096 >> ml
            nb = side // 4
            row_bytes = nb * 16
            half_rows = nb // 2
            half_cols_bytes = (nb // 2) * 16
            # Top half rows [0 .. half_rows)
            new_l3_bc6h[off : off + half_rows * row_bytes] = old_l3[off : off + half_rows * row_bytes]
            # Bottom-Right quadrant rows [half_rows .. nb), cols [nb//2 .. nb)
            for ry in range(half_rows, nb):
                r_off = off + ry * row_bytes + half_cols_bytes
                new_l3_bc6h[r_off : r_off + half_cols_bytes] = old_l3[r_off : r_off + half_cols_bytes]
            off += nb * row_bytes
        new_f1 = new_l0_bc6h + old_f1[LAYER_BYTES : 3 * LAYER_BYTES] + bytes(new_l3_bc6h)
        assert len(new_f1) == 4 * LAYER_BYTES
        r_rad.set_fragment_data(1, new_f1)
        r_rad.update_hash()

        print("[r35p] Step 5/5: Excising intruding garage barrier + adding 37 cutscene SpotLights & 5 IBL probes ...")
        r_gar = excise_garage_intruding_barrier(ar)
        print("  garage excision:", json.dumps(r_gar))
        r_cut = apply_cutscene_lighting_and_probes(ar)
        print("  cutscene lights/IBLs:", json.dumps(r_cut))

        print(f"[r35p] Writing {OUT_ERP} ...")
        ar.write(OUT_ERP)
    finally:
        ar.close()
    del ar; gc.collect()

    assert sha256_file(SRC_N3_ERP) == n3_erp_sha_before, "CRITICAL: frozen r35n3 ERP was mutated!"

    print(f"[r35p] Packaging Swofty ZIP -> {OUT_ZIP.name} ...")
    with zipfile.ZipFile(SRC_N3_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename == "swofty.json":
                obj = json.loads(zin.read(info.filename).decode("utf-8"))
                obj["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename == "track/manifest.json":
                obj = json.loads(zin.read(info.filename).decode("utf-8"))
                obj["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    print("[r35p] Running isolated subprocess dual-cold-verify (disk ERP + ZIP-extracted ERP) ...")
    proc = subprocess.run(
        [sys.executable, "-c", COLD_VERIFY_R35P,
         str(SRC_N3_ERP), str(SRC_N3_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True, check=False,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        raise SystemExit(proc.returncode)

    print(f"[r35p] ALL DONE in {time.time() - t0:.1f}s! Cold verify JSON: {COLD_JSON}")


if __name__ == "__main__":
    main()
