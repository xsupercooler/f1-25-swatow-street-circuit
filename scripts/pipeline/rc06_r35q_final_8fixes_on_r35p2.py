"""Master Final 8-Fixes Builder: `rc06-r35q-final-8fixes-on-r35p2-20261209`
Built cleanly from frozen `r35p2` (`f17ea4a64aff...`), leaving `r35n3`, `r35p`, and `r35p2` 100% untouched & frozen!
Zero extra `.mipmaps` (all 3,741 external `.mipmaps` bit-identical to `r35p2`!).

Resolves ALL 8 final user playtest items cleanly from Official EA F1 25 ERPs:
  1. Driver Portrait Black Silhouettes (Starting Grid & Post-Race Results, Day & Night):
     - Restores exact 84 baked IBL probes matching `config_diffuse_2019.ibl` 1-to-1 (removes 5 unbaked `R35P_IBL_*`).
     - Configures `Shantou_IBL_83` as Official EA Global Fallback Probe (`radius=5000, priority=1`, matching Singapore's
       `GlobalProbe` & Monza's `IBL_17`!) so ZERO cutscene/RTT coordinates can ever return black IBL.
     - Relocates `tunnel_placement`, `rtt_placement`, & `tunnel_rtt_Driver_Default_Head` directly beneath `podium_placement`
       using Official Singapore/Monza exact offsets (`-50m Y`, `-70m Y`) + relocates 6 3-point RTT/Tunnel SpotLights.
  2. Official F1 25 Monza High-Res Grass (`mza_grs_wsm_a_d.tif` 2048x2048):
     - Extracted from Steam F1 25 `monza_common.erp` + external `.mipmaps`, applied inline (`ext=None`, `del fragments[2:]`)
       across terrain grass (`usr_s06_layer4_{d,n,s}` 1024x1024), Haibin promenade (`usr_haibin_raised_walk_seed_05_r01_02_*`),
       Renmin/Haibin waterfront lawns (`usr_rc03_s02_renmin_tidal_{03,10,13}_d`), and `usr_r35j_005_park_lawn_d`.
  3. Pit Wall Team Control Stand Engineers (`PitWallCharacter`):
     - Clones Official Singapore's native `PitWallCharacter` template from `singapore_f1.erp` into
       `shantou_n_dev-animatedcharacters_pitboard.layer` on all 10 physical Shantou pit-wall consoles facing `maintrack`.
  4. Bright Natural Pit Garage Interiors at Night:
     - Restores 5 real baked IBL probes to all 12 garages, drops 12 ceiling lights below the `Y=4.0m` roof (`Y=3.15m`,
       `38k lm`) + 12 front-apron lights (`Y=3.25m`, `32k lm`), adds 12 deep rear-bay ceiling lights (`Y=3.15m`, `28k lm`),
       and remaps `usr_rc03_s01_pit_complex` & `usr_rc23_pit_rear_lounges` `LML_RADIANCE` to Layer 3 BL neutral studio white.
  5. Eliminate Night Building Mirror Specular (Official Singapore Parity):
     - Disables `me_useCubemaps = (0,)` across all non-water `/objects/materials/` (matching Singapore's 0/19 buildings!)
       and calms all glossy building `*_s.tif` textures inline (`ext=None`).
  6. Diamond Footbridge -50% Brightness + Architectural Spotlight Falloff Pools:
     - Remaps UV1 to 2D `(X_span, Y_height)`, splices 7 cool-white uplight cones peaking at `~106 HDR` (50% cut from `215`)
       fading to `~28..38 HDR` shadow troughs into Layer 3 BL (`0.0` drift on Layer 0/1/2, Layer 3 Top-Half/BR/Podium/Gantries!),
       and lowers `Lights$Spot_Boai_Down` (`28k -> 12k lm`).
  7. Pit Entry Guiding Line Retraction:
     - Retracts `usr_rc05_pit_entry_kit` `slot=01` northward toward pit lane & shortens western tip (`-410.8 -> -394.5`)
       so cars staying on the main track never drive over it.
  8. Xiaogongyuan Retro Marquee Bulb & Neon Tube Signboards:
     - Kills mirror sheet-metal (`me_useCubemaps=0`, matte inline `s.tif` `G=24, B=0`), upgrades `_d` & `_lm` to crisp
       inline `1024x1024` BC7 sRGB with dense marquee chase bulbs, jewel accents, double neon tubes, optical bloom halos,
       and lights all 13 signboards (Day-OFF / Night-ON!).
"""
from __future__ import annotations
import gc, hashlib, json, shutil, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35q")
PREV_DIR.mkdir(parents=True, exist_ok=True)
CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_P2_DIR = CAND_ROOT / "rc06-r35p2-safetycar-apron-on-r35p-20261209"
SRC_P2_ERP = SRC_P2_DIR / "shantou_n_dev.erp"
SRC_P2_ZIP = SRC_P2_DIR / "shantou_n_dev_city_0.6.0-rc06-r35p2-safetycar-apron-on-r35p-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35q-final-8fixes-on-r35p2-20261209"
OUT_DIR = CAND_ROOT / "rc06-r35q-final-8fixes-on-r35p2-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35q-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, licht
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip, encode_layer_4k_bc6h
from r35q_modules.mod_portraits_garages_engineers import apply_portraits_garages_and_engineers
from r35q_modules.mod_monza_grass_and_pitentry import apply_monza_grass_everywhere, shrink_pit_entry_guiding_line
from r35q_modules.mod_buildings_bridge_xgy_neon import (
    apply_singapore_matte_buildings,
    paint_layer3_bl_bridge_spotlights_50pct,
    remap_diamond_bridge_2d_uv1,
    upgrade_xgy_retro_neon_signboards,
)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


COLD_VERIFY_R35Q = r'''
import gc, hashlib, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx, grafik_textur as gt, licht, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip

src_p2_erp = Path(sys.argv[1])
src_p2_zip = Path(sys.argv[2])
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

        # 2) Item #1: Exact 84 baked IBL probes + Shantou_IBL_83 global fallback (r=5000, pri=1) + RTT under podium!
        p_pr = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer").data())
        p_pr.pruefen()
        pr_refs = p_pr.feld(p_pr.wurzel.ziel, "instances").wert.ziel.werte
        assert len(pr_refs) == 84, f"Expected exact 84 IBL probes, got {len(pr_refs)}"
        ibl83_ok = False
        for ref in pr_refs:
            nm = str(p_pr.wert(p_pr.feld(ref.ziel, "name").wert))
            assert "R35P_IBL_" not in nm, f"Unbaked probe still present: {nm}"
            if nm.endswith("Shantou_IBL_83"):
                ibl_b = p_pr.feld(p_pr.feld(ref.ziel, "overrides").wert.ziel, "ImageBasedLight").wert.ziel
                assert abs(float(p_pr.wert(p_pr.feld(ibl_b, "radius").wert)) - 5000.0) < 1e-3
                assert int(p_pr.wert(p_pr.feld(ibl_b, "priority").wert)) == 1
                ibl83_ok = True
        assert ibl83_ok

        p_pod = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-podium.layer").data())
        p_pod.pruefen()
        pod_pos = {}
        for inst in p_pod.instanzen():
            sn = inst.name.split("$")[-1]
            if sn in ("podium_placement", "tunnel_placement", "rtt_placement", "tunnel_rtt_Driver_Default_Head"):
                M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                pod_pos[sn] = [round(float(v), 2) for v in M[3, :3]]
        assert abs(pod_pos["rtt_placement"][0] - 305.66) < 0.05 and abs(pod_pos["rtt_placement"][1] - (-65.44)) < 0.05
        assert abs(pod_pos["tunnel_placement"][1] - (-45.44)) < 0.05

        # 3) Item #3: 10 native EA PitWallCharacter engineers in animatedcharacters_pitboard.layer!
        p_pb = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-animatedcharacters_pitboard.layer").data())
        p_pb.pruefen()
        pb_insts = list(p_pb.instanzen())
        assert len(pb_insts) == 10, f"Expected 10 pit-wall engineers, got {len(pb_insts)}"

        # 4) Item #4 + #6: Lights check (12 garage ceiling Y=3.15, 12 front Y=3.25, 12 rear Y=3.15, Boai=12000, 648 AtmBeam)!
        p_lgt = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer").data())
        p_lgt.pruefen()
        g_ceil, g_front, g_rear, atm_cnt, boai_int = 0, 0, 0, 0, None
        for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            nm = str(p_lgt.wert(p_lgt.feld(b, "name").wert))
            if nm.startswith("Lights$Spot_AtmBeam_"):
                atm_cnt += 1
            elif nm.startswith("Lights$Spot_R35P_Garage") and nm.endswith("_Ceiling"):
                M = np.array(p_lgt.wert(p_lgt.feld(p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "WorldObject").wert.ziel, "transform").wert), dtype=np.float64).reshape(4,4)
                assert 2.9 <= M[3, 1] <= 3.6, f"Garage ceiling light Y={M[3,1]}"
                g_ceil += 1
            elif nm.startswith("Lights$Spot_R35P_Garage") and nm.endswith("_Front"):
                M = np.array(p_lgt.wert(p_lgt.feld(p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "WorldObject").wert.ziel, "transform").wert), dtype=np.float64).reshape(4,4)
                assert 2.9 <= M[3, 1] <= 3.7, f"Garage front light Y={M[3,1]}"
                g_front += 1
            elif nm.startswith("Lights$Spot_R35Q_Garage") and nm.endswith("_Rear"):
                g_rear += 1
            elif nm == "Lights$Spot_Boai_Down":
                sl = p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "SpotLight").wert.ziel
                boai_int = float(p_lgt.wert(p_lgt.feld(sl, "intensity").wert))
        assert (g_ceil, g_front, g_rear, atm_cnt) == (12, 12, 12, 648), f"Lights count mismatch: {(g_ceil, g_front, g_rear, atm_cnt)}"
        assert boai_int == 12000.0, f"Spot_Boai_Down expected 12000, got {boai_int}"

        # 5) Item #5: ZERO non-water /objects/materials/ with me_useCubemaps != 0!
        cubemap_left = 0
        for r in ar.resources:
            if r.resource_type == "GfxMaterialRes" and "/objects/materials/" in r.identifier:
                rn = r.identifier.rsplit("/", 1)[-1].lower()
                if "water" in rn or "bay_water" in rn:
                    continue
                gm = gfx.Material.aus_bytes(r.data())
                uc = gm.konstanten().get("me_useCubemaps")
                if uc is not None and uc[0] != 0:
                    cubemap_left += 1
        assert cubemap_left == 0, f"Found {cubemap_left} object materials still using cubemaps!"

        # 6) Item #2: Monza grass inline & >= 512x512!
        grass_info = {}
        for u in [
            "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_layer4_d.tif.image",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_haibin_raised_walk_seed_05_r01_02_d.tif.image",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_s02_renmin_tidal_03_d.tif.image",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35j_005_park_lawn_d.tif.image",
        ]:
            t = gfx.Textur.aus_ressource(ar.find(u))
            assert t.extern_pfad is None, f"{u} still has external mip path!"
            assert t.breite >= 512 and t.hoehe >= 512, f"{u} too small: {t.breite}x{t.hoehe}"
            grass_info[u.rsplit("/", 1)[-1]] = f"{t.breite}x{t.hoehe} inline"

        # 7) Item #7: Pit entry guiding line retracted cleanly off maintrack!
        base_pe = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc05_pit_entry_kit"
        m_pe = gfx.GfxMesh.aus_bytes(ar.find(f"{base_pe}.idf?lod=0&mesh").data())
        p_pe = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base_pe}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
        ib_pe = gfx.GfxPuffer.aus_ressource(ar.find(f"{base_pe}.idf?lod=all&ib=0")).indizes()
        s01_pts = []
        for z in m_pe.zeichnungen:
            tn = m_pe.teilnetze[z.teilnetz]
            if m_pe.materialnamen[tn.material] == "01":
                s01_pts.append(p_pe[np.unique(ib_pe[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)])
        s01 = np.vstack(s01_pts)
        assert float(s01[:, 0].min()) >= -395.0 and float(s01[:, 2].min()) >= 524.5, f"Pit entry gore not retracted: Xmin={s01[:,0].min()}, Zmin={s01[:,2].min()}"

        # 8) Item #8: Xiaogongyuan retro marquee/neon signboards inline 1024x1024 + matte _s + 0 cubemap!
        o_pfx = "eaid://environment_package/tracks/shantou_n_dev/objects/textures"
        t_xd = gfx.Textur.aus_ressource(ar.find(f"{o_pfx}/usr_rc23_xgy_signboards_d.tif.image"))
        t_xl = gfx.Textur.aus_ressource(ar.find(f"{o_pfx}/usr_rc23_xgy_signboards_lm.tif.image"))
        t_xs = gfx.Textur.aus_ressource(ar.find(f"{o_pfx}/usr_rc23_xgy_signboards_s.tif.image"))
        assert t_xd.extern_pfad is None and t_xl.extern_pfad is None and t_xs.extern_pfad is None
        assert t_xd.breite == 1024 and t_xl.breite == 1024
        xs_arr = np.array(gt.textur_bild(t_xs), dtype=np.float32)
        assert xs_arr[..., 1].mean() < 48.0, f"Signboards _s still too glossy: mean_G={xs_arr[...,1].mean()}"
        m_xs = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_smallpark_signboards_01.material").data())
        assert m_xs.konstanten()["me_useCubemaps"][0] == 0

        # 9) Item #6: Radiance Layers: Layer 0/1/2 BYTE-IDENTICAL; Layer 3 Top & BR 0 drift; Bridge peak ~106 HDR with >=2.2x spotlight ratio!
        new_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
        assert new_f1[: 3 * LAYER_BYTES] == ref_f1[: 3 * LAYER_BYTES], "Layer 0/1/2 modified!"
        l3_old = decode_layer_mip(ref_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        l3_new = decode_layer_mip(new_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        top_diff = float(np.abs(l3_new[:512, :] - l3_old[:512, :]).max())
        br_diff  = float(np.abs(l3_new[512:, 512:] - l3_old[512:, 512:]).max())
        assert top_diff < 1e-3 and br_diff < 1e-3, f"Layer 3 Top/BR drifted: {top_diff}, {br_diff}"
        br_patch = l3_new[540:706, 18:68, :]  # Bridge 2D spotlight zone
        br_lum = br_patch.mean(axis=2)
        br_max = float(br_lum.max())
        br_p10 = float(np.percentile(br_lum, 10))
        assert 90.0 <= br_max <= 122.0, f"Diamond Bridge peak HDR not ~50% cut: {br_max}"
        assert br_max / max(br_p10, 1.0) >= 2.2, f"Diamond Bridge lacks spotlight variation: max={br_max}, p10={br_p10}"
        # Podium & Pit neutral white strip untouched!
        pd_rgb = l3_new[915, 42].round(1).tolist()
        assert pd_rgb[0] > 170.0 and abs(pd_rgb[0] - pd_rgb[2]) < 15.0

        # 10) Preserved r35p2 Safety Car & 0 garage-intruding barrier tris!
        p_sc = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-safety_car.layer").data())
        sc_M = np.array(list(p_sc.instanzen())[0].matrix, dtype=np.float64).reshape(4, 4)
        sc_pos = [round(float(v), 2) for v in sc_M[3, :3]]
        assert sc_pos == [-84.5, 0.0, 586.8], f"Safety Car drifted: {sc_pos}"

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
        assert intruding_left == 0

        return {
            "meshes_checked": meshes,
            "empty_draws": empty_draws,
            "ibl_probes_exact": 84,
            "global_fallback_ibl83": True,
            "rtt_pos": pod_pos["rtt_placement"],
            "pit_wall_engineers": len(pb_insts),
            "garage_lights_ceil_front_rear": [g_ceil, g_front, g_rear],
            "preserved_atm_beams": atm_cnt,
            "boai_down_lm": boai_int,
            "object_mats_with_cubemaps_left": cubemap_left,
            "monza_grass": grass_info,
            "pit_entry_retracted_X_Z_min": [round(float(s01[:,0].min()),1), round(float(s01[:,2].min()),1)],
            "xgy_signboards_s_mean_G": round(float(xs_arr[...,1].mean()), 1),
            "layer0_1_2_byte_identical": True,
            "layer3_top_br_max_diff": [round(top_diff, 5), round(br_diff, 5)],
            "diamond_bridge_peak_p10_ratio": [round(br_max, 1), round(br_p10, 1), round(br_max / max(br_p10, 1.0), 2)],
            "podium_and_pit_l3_hdr": pd_rgb,
            "safety_car_pos": sc_pos,
            "garage_intruding_tris_left": intruding_left,
        }
    finally:
        ar.close()

ar_ref = erp.ErpFile.open(src_p2_erp)
ref_f1 = bytes(ar_ref.find(licht.RADIANCE_KENNUNG).fragments[1].read())
ar_ref.close()
del ar_ref; gc.collect()

disk_res = audit_erp(out_erp, ref_f1)

scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\cold_r35q_verify")
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True)
try:
    with zipfile.ZipFile(src_p2_zip, "r") as zn, zipfile.ZipFile(out_zip, "r") as zp:
        n_mips = {i.filename: i.CRC for i in zn.infolist() if i.filename.endswith(".mipmaps")}
        p_mips = {i.filename: i.CRC for i in zp.infolist() if i.filename.endswith(".mipmaps")}
        assert len(p_mips) == len(n_mips) == 3741 and p_mips == n_mips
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
    "external_mipmaps_bit_identical_to_r35p2": 3741,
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
    assert SRC_P2_ERP.exists() and SRC_P2_ZIP.exists(), "Missing frozen r35p2 base!"
    p2_sha_before = sha256_file(SRC_P2_ERP)

    print(f"[r35q] Opening frozen r35p2 ERP ({SRC_P2_ERP.name}) read-only -> writing {OUT_ERP.name} ...")
    ar = erp.ErpFile.open(SRC_P2_ERP)
    try:
        print("[r35q] Step 1/5 (Items #1, #3, #4): Restoring 84 baked IBLs + Global Fallback + RTT under podium + Pit Garages + 10 PitWall Engineers ...")
        r1 = apply_portraits_garages_and_engineers(ar)
        print("  mod1:", json.dumps(r1))

        print("[r35q] Step 2/5 (Items #2, #7): Applying Official Monza 2048px grass everywhere & retracting Pit Entry guiding line ...")
        r2a = apply_monza_grass_everywhere(ar)
        r2b = shrink_pit_entry_guiding_line(ar)
        print("  mod2 grass:", json.dumps(r2a))
        print("  mod2 pit_entry:", json.dumps(r2b))

        print("[r35q] Step 3/5 (Item #5): Applying Official Singapore matte buildings (`me_useCubemaps=0` + calmed building `_s.tif`) ...")
        r3a = apply_singapore_matte_buildings(ar)
        print("  mod3 buildings:", json.dumps(r3a))

        print("[r35q] Step 4/5 (Item #6): Remapping Diamond Bridge to 2D spotlight pools (-50% peak HDR) in Layer 3 BL ...")
        r3b = remap_diamond_bridge_2d_uv1(ar)
        print("  mod3 bridge UV1:", json.dumps(r3b))

        # Splice ONLY the updated Diamond Bridge 2D spotlight band (`y_1k=532..714, x_1k=16..70`) into r35p2's 4K Layer 3!
        # Layer 0, 1, 2 stay BYTE-IDENTICAL; Layer 3 Top-Half & Bottom-Right stay BC6H-BLOCK-IDENTICAL; Podium/Pit/Gantries untouched!
        r_rad = ar.find(licht.RADIANCE_KENNUNG)
        old_f1 = bytes(r_rad.fragments[1].read())
        assert len(old_f1) == 4 * LAYER_BYTES
        l3_4k = decode_layer_mip(old_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=0)
        l3_1k_patch = np.zeros((1024, 1024, 3), dtype=np.float32)
        paint_layer3_bl_bridge_spotlights_50pct(l3_1k_patch)

        y0_1k, y1_1k, x0_1k, x1_1k = 532, 714, 16, 70
        sub_1k = l3_1k_patch[y0_1k:y1_1k, x0_1k:x1_1k, :]
        y0_4, y1_4, x0_4, x1_4 = y0_1k * 4, y1_1k * 4, x0_1k * 4, x1_1k * 4
        for c in range(3):
            ch_up = np.array(
                Image.fromarray(sub_1k[:, :, c], mode="F").resize((x1_4 - x0_4, y1_4 - y0_4), Image.Resampling.BILINEAR),
                dtype=np.float32,
            )
            l3_4k[y0_4:y1_4, x0_4:x1_4, c] = ch_up

        # Render Layer 3 BL proof PNG (including zoomed Bridge 2D spotlight strip inset!)
        bl_vis = l3_4k[2048:, :2048].reshape(512, 4, 512, 4, 3).mean(axis=(1, 3))
        bl_tm = np.clip((bl_vis / (bl_vis + 140.0)) ** (1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
        im_bl = Image.new("RGB", (760, 540), (14, 16, 20))
        im_bl.paste(Image.fromarray(bl_tm), (8, 24))
        # Zoomed 4x inset of the Diamond Bridge 2D spotlight cones (x_1k=16..70, y_1k=532..714 -> 54x182 -> 216x480)
        br_zoom = np.clip((sub_1k / (sub_1k + 120.0)) ** (1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
        im_bl.paste(Image.fromarray(br_zoom).resize((216, 480), Image.Resampling.NEAREST), (532, 42))
        dr_bl = ImageDraw.Draw(im_bl)
        dr_bl.text((10, 4), "r35q Layer 3 BL: Diamond Bridge -50% Peak + 7 Uplight Cones | Podium/Pit Neutral | 7 Gantries Intact", fill=(140, 245, 165))
        dr_bl.text((532, 24), "4x Zoom: Bridge 7 Spotlights", fill=(160, 225, 255))
        im_bl.save(PREV_DIR / "r35q_layer3_bl_bridge_spotlights_proof.png")

        old_l3 = old_f1[3 * LAYER_BYTES : 4 * LAYER_BYTES]
        new_l3_bc6h = bytearray(encode_layer_4k_bc6h(l3_4k))
        off = 0
        for ml in range(7):
            side = 4096 >> ml
            nb = side // 4
            row_bytes = nb * 16
            half_rows = nb // 2
            half_cols_bytes = (nb // 2) * 16
            new_l3_bc6h[off : off + half_rows * row_bytes] = old_l3[off : off + half_rows * row_bytes]
            for ry in range(half_rows, nb):
                r_off = off + ry * row_bytes + half_cols_bytes
                new_l3_bc6h[r_off : r_off + half_cols_bytes] = old_l3[r_off : r_off + half_cols_bytes]
            off += nb * row_bytes

        new_f1 = old_f1[: 3 * LAYER_BYTES] + bytes(new_l3_bc6h)
        assert len(new_f1) == 4 * LAYER_BYTES
        r_rad.set_fragment_data(1, new_f1)
        r_rad.update_hash()

        print("[r35q] Step 5/5 (Item #8): Upgrading Xiaogongyuan signboards to matte vintage lacquer + marquee bulbs & neon tubes ...")
        r3c = upgrade_xgy_retro_neon_signboards(ar, SRC_P2_ZIP)
        print("  mod3 xgy_signboards:", json.dumps(r3c))

        print(f"[r35q] Writing {OUT_ERP} ...")
        ar.write(OUT_ERP)
    finally:
        ar.close()
    del ar; gc.collect()

    assert sha256_file(SRC_P2_ERP) == p2_sha_before, "CRITICAL: frozen r35p2 ERP was mutated!"

    print(f"[r35q] Packaging Swofty ZIP -> {OUT_ZIP.name} ...")
    with zipfile.ZipFile(SRC_P2_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                obj = json.loads(zin.read(info.filename).decode("utf-8"))
                obj["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    print("[r35q] Running isolated subprocess dual-cold-verify (disk ERP + ZIP-extracted ERP) ...")
    proc = subprocess.run(
        [sys.executable, "-c", COLD_VERIFY_R35Q,
         str(SRC_P2_ERP), str(SRC_P2_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True, check=False,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        raise SystemExit(proc.returncode)

    print(f"[r35q] ALL DONE in {time.time() - t0:.1f}s! Cold verify JSON: {COLD_JSON}")


if __name__ == "__main__":
    main()
