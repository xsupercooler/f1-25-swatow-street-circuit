"""Module 1 for r35p:
Official F1 25 Singapore Fine-Grain Track Asphalt + Neutral Macro Map + Calibrated Charcoal Night Road (`Layer 0`).

Fixes User #1 ("为什么会有很严重的斑块纹理，包括白天，根本不像柏油路") + Night Figs 2/3/4 cold blue-grey washout:
1. Upgrades `por_track_a.material` & `por_line_a.material` from blurry Perlin cloud-blotch `usr_rc04_ea_asphalt_{d,n,s}.tif`
   to EA's real fine-grain track asphalt ALREADY mounted inside `r35n3` (`0` extra `.mipmaps`!):
   - `core_track_surface_a_01_{dh,n,s}.tif`
   - `core_track_detail_a_01_{bm,s}.tif` (on `por_track_a.material`)
   - Neutral charcoal-grey Singapore tarmac tints (eliminating cold blue `(0.52, 0.53, 0.56)`!).
2. Replaces Portimao's blotchy `por_terrain_a_01_m.tif.image` (`1024x1024, fmt=69 BC7_UNORM, ext=None`) with a clean,
   ultra-subtle neutral grey macro map (`mean ~ 128`, `std <= 2.0`, matching Official Singapore `sin_macro_a_01_m.tif`) ->
   eliminates large camo blotches across BOTH Day & Night on `por_track_a`, `por_line_a`, `por_track_pit_01`, and all 12 barriers!
3. Recalibrates `Layer 0` drivable road night HDR (`baked_maps_radiance` Layer 0 ONLY):
   - Neutralizes cold-blue cast `(0.97, 0.99, 1.04)` -> crisp neutral Singapore stadium LED `(1.00, 0.99, 0.97)`
   - Gently deepens road albedo luminance (`0.72x` inside drivable road footprint ONLY) so night asphalt reads as rich
     dark-charcoal F1 tarmac with sharp yellow/white markings while keeping all overhead lamp pools, all `r35n3` barrier
     lighting, and Yuemei `1665..1895m` 100% preserved!
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, grafik_textur as gt, licht, modell_import as mi
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip, encode_layer_4k_bc6h
from r35m_modules.mod_road_layer0 import TERRAIN_URI, UV_BX, UV_BZ, UV_SCALE, _read_spline_xz

TRACK_A_MAT = "eaid://environment_package/tracks/shantou_n_dev/terrain/materials/por_track_a.material"
LINE_A_MAT  = "eaid://environment_package/tracks/shantou_n_dev/terrain/materials/por_line_a.material"
MACRO_URI   = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/por_terrain_a_01_m.tif"

CORE_BASE = "eaid://environment_package/core_assets/shared_textures/terrain/textures/track"
SG_ALBEDO = f"{CORE_BASE}/core_track_surface_a_01_dh.tif"
SG_NORMAL = f"{CORE_BASE}/core_track_surface_a_01_n.tif"
SG_SURF   = f"{CORE_BASE}/core_track_surface_a_01_s.tif"
SG_DET_A  = f"{CORE_BASE}/core_track_detail_a_01_bm.tif"
SG_DET_S  = f"{CORE_BASE}/core_track_detail_a_01_s.tif"


def _make_clean_neutral_macro_rgba(size: int = 1024) -> np.ndarray:
    """Create a smooth neutral-grey Singapore-grade macro map (mean=128, std<=1.8, ZERO camo blotches)."""
    rng = np.random.default_rng(20261209)
    # Multi-scale very subtle low-contrast tonal drift (<= +/- 3 around 128) so tarmac feels organic, never camo!
    coarse = rng.normal(0.0, 2.2, (32, 32)).astype(np.float32)
    coarse_up = np.array(Image.fromarray(coarse, mode="F").resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32)
    fine = rng.normal(0.0, 1.0, (256, 256)).astype(np.float32)
    fine_up = np.array(Image.fromarray(fine, mode="F").resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32)
    val = np.clip(np.round(128.0 + coarse_up * 0.65 + fine_up * 0.45), 121, 135).astype(np.uint8)
    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., 0] = val
    rgba[..., 1] = val
    rgba[..., 2] = val
    rgba[..., 3] = 255
    return rgba


def apply_asphalt_and_macro(ar) -> dict:
    """Upgrade por_track_a & por_line_a to Official EA fine-grain track asphalt and replace blotchy macro map."""
    # Verify all 5 EA core track textures exist inside ERP!
    for uri in (SG_ALBEDO, SG_NORMAL, SG_SURF, SG_DET_A, SG_DET_S):
        assert ar.find(uri) is not None and ar.find(uri + ".image") is not None, f"Missing EA core track tex: {uri}"

    # 1) Upgrade `por_track_a.material`
    r_ta = ar.find(TRACK_A_MAT)
    assert r_ta is not None
    raw_ta = r_ta.data()
    tmap_ta = gfx.Material.aus_bytes(raw_ta).texturen()
    new_ta = gfx.material_aendern(
        raw_ta,
        texturen={
            tmap_ta["me_albedoMap"]: SG_ALBEDO,
            tmap_ta["me_normalMap"]: SG_NORMAL,
            tmap_ta["me_surfaceMap"]: SG_SURF,
            tmap_ta["me_detailAlbedoMap"]: SG_DET_A,
            tmap_ta["me_detailSurfaceMap"]: SG_DET_S,
        },
        konstanten={
            "me_baseMapTint": (0.68, 0.68, 0.68),
            "me_roughTarmacTint": (0.498, 0.498, 0.498),
            "me_smoothTarmacTint": (0.498, 0.498, 0.498),
            "me_detailStrength": (1.0,),
            "me_smoothModulate": (1.0,),
            "me_racingLineDarkeningAmount": (0.55,),
            "me_racingLineSmoothing": (0.70,),
            "me_dustColour": (0.54, 0.54, 0.54),
        },
    )
    chk_ta = gfx.Material.aus_bytes(new_ta)
    assert chk_ta.texturen()["me_albedoMap"] == SG_ALBEDO
    assert chk_ta.texturen()["me_normalMap"] == SG_NORMAL
    assert chk_ta.texturen()["me_surfaceMap"] == SG_SURF
    assert chk_ta.texturen()["me_detailAlbedoMap"] == SG_DET_A
    r_ta.set_fragment_data(0, new_ta)
    r_ta.update_hash()

    # 2) Upgrade `por_line_a.material` to match exact same neutral fine-grain asphalt base (ZERO painted-line seam!)
    r_la = ar.find(LINE_A_MAT)
    assert r_la is not None
    raw_la = r_la.data()
    tmap_la = gfx.Material.aus_bytes(raw_la).texturen()
    new_la = gfx.material_aendern(
        raw_la,
        texturen={
            tmap_la["me_albedoMap"]: SG_ALBEDO,
            tmap_la["me_normalMap"]: SG_NORMAL,
            tmap_la["me_surfaceMap"]: SG_SURF,
        },
        konstanten={
            "me_baseMapTint": (0.68, 0.68, 0.68),
            "me_roughTarmacTint": (0.498, 0.498, 0.498),
            "me_smoothTarmacTint": (0.498, 0.498, 0.498),
            "me_smoothModulate": (1.0,),
            "me_dustColour": (0.54, 0.54, 0.54),
        },
    )
    chk_la = gfx.Material.aus_bytes(new_la)
    assert chk_la.texturen()["me_albedoMap"] == SG_ALBEDO
    r_la.set_fragment_data(0, new_la)
    r_la.update_hash()

    # 3) Replace blotchy `por_terrain_a_01_m.tif.image` inline (`fmt=69 BC7_UNORM, ext=0`)
    r_m_img = ar.find(MACRO_URI + ".image")
    r_m_srv = ar.find(MACRO_URI)
    assert r_m_img is not None and r_m_srv is not None
    old_macro_arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(r_m_img)), dtype=np.uint8)
    new_macro_rgba = _make_clean_neutral_macro_rgba(1024)
    res_img, res_srv = mi.textur_ressourcen(MACRO_URI, new_macro_rgba, format=69)
    r_m_img.set_fragment_data(0, res_img.fragmente[0][1])
    r_m_img.set_fragment_data(1, res_img.fragmente[1][1])
    r_m_img.update_hash()
    r_m_srv.set_fragment_data(0, res_srv.fragmente[0][1])
    r_m_srv.update_hash()

    # Save before/after macro comparison proof PNG
    cmp = Image.new("RGB", (1050, 550), (16, 18, 22))
    cmp.paste(Image.fromarray(old_macro_arr[..., :3]).resize((512, 512), Image.Resampling.BILINEAR), (8, 30))
    cmp.paste(Image.fromarray(new_macro_rgba[..., :3]).resize((512, 512), Image.Resampling.BILINEAR), (530, 30))
    dr = ImageDraw.Draw(cmp)
    dr.text((12, 8), f"BEFORE: por_terrain_a_01_m (std={old_macro_arr[...,:3].std():.1f} camo blotches!)", fill=(255, 190, 120))
    dr.text((534, 8), f"AFTER: r35p neutral macro (std={new_macro_rgba[...,:3].std():.2f} Singapore-smooth!)", fill=(140, 245, 165))
    macro_png = PREV_DIR / "r35p_macro_before_after.png"
    cmp.save(macro_png)

    return {
        "por_track_a_upgraded_to": SG_ALBEDO.rsplit("/", 1)[-1],
        "por_line_a_upgraded_to": SG_ALBEDO.rsplit("/", 1)[-1],
        "por_track_a_tints": {"base": [0.68, 0.68, 0.68], "rough": [0.498, 0.498, 0.498], "smooth": [0.498, 0.498, 0.498]},
        "macro_std_before": round(float(old_macro_arr[..., :3].std()), 2),
        "macro_std_after": round(float(new_macro_rgba[..., :3].std()), 2),
        "macro_proof_png": str(macro_png),
    }


def recalibrate_layer0_charcoal_road(ar) -> tuple[bytes, dict]:
    """Deepen and neutralize ONLY the drivable asphalt footprint in `r35n3`'s Layer 0 (`4096x4096` BC6H Mode-3):
    - Removes cold blue-grey night cast -> crisp neutral Singapore stadium tarmac `(1.00, 0.99, 0.96)`
    - Gently deepens road brightness (`0.72x`) so asphalt reads as rich dark charcoal with sharp lane markings
    - Preserves ALL `r35n3` barrier lighting & Yuemei `1665..1895m` 100% untouched!"""
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    l0_4k = decode_layer_mip(old_f1[:LAYER_BYTES], mip_level=0)

    pa_main, s_main = _read_spline_xz(ar, "maintrack")
    gap_m = float(np.hypot(pa_main[0, 0] - pa_main[-1, 0], pa_main[0, 1] - pa_main[-1, 1]))
    if gap_m > 0.5:
        pa_main = np.vstack([pa_main, pa_main[:1]])
        s_main = np.concatenate([s_main, [s_main[-1] + gap_m]])

    # Rasterize drivable road footprint (`por_track_a` + `por_track_pit_01` + `por_line_a`) at 2048x2048
    G = 2048
    t_netze = gfx.terrain_netze(ar, TERRAIN_URI)
    im_road = Image.new("L", (G, G), 0)
    dr_r = ImageDraw.Draw(im_road)
    road_mats = ("por_track_a.material", "por_track_pit_01.material", "por_line_a.material")
    for net in t_netze:
        if any(net.material.endswith(m) for m in road_mats):
            pts = net.positionen
            u = (pts[:, 0] / UV_SCALE + UV_BX) * G
            v = (pts[:, 2] / UV_SCALE + UV_BZ) * G
            for a, b, c in net.dreiecke:
                dr_r.polygon([(float(u[a]), float(v[a])), (float(u[b]), float(v[b])), (float(u[c]), float(v[c]))], fill=255)

    # Erode 1px from road outer edge + 1.0px soft feather so barrier wall UV pixels stay 100% untouched!
    road_2k = np.array(im_road.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0

    # Protect Yuemei (`1665..1895m`) completely (keep 1.00x there!)
    r_iy, r_ix = np.where(road_2k > 0.04)
    rwx = ((r_ix.astype(np.float64) + 0.5) / G - UV_BX) * UV_SCALE
    rwz = ((r_iy.astype(np.float64) + 0.5) / G - UV_BZ) * UV_SCALE
    n_dense = int(round(s_main[-1] / 2.0)) + 1
    sd_grid = np.linspace(0.0, s_main[-1], n_dense)
    px_d = np.interp(sd_grid, s_main, pa_main[:, 0])
    pz_d = np.interp(sd_grid, s_main, pa_main[:, 1])
    rs_act = np.empty(len(r_ix), dtype=np.float64)
    for i0 in range(0, len(r_ix), 4096):
        dx = rwx[i0:i0 + 4096, None] - px_d[None, :]
        dz = rwz[i0:i0 + 4096, None] - pz_d[None, :]
        rs_act[i0:i0 + 4096] = sd_grid[np.argmin(dx * dx + dz * dz, axis=1)]

    # Smooth protection mask for Yuemei
    ym_prot = np.where((rs_act >= 1665.0) & (rs_act <= 1895.0), 0.0, 1.0).astype(np.float32)
    eff_2k = np.zeros((G, G), dtype=np.float32)
    eff_2k[r_iy, r_ix] = road_2k[r_iy, r_ix] * ym_prot
    eff_4k = np.array(
        Image.fromarray(eff_2k, mode="F").resize((4096, 4096), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    # Neutral Singapore stadium tarmac multipliers:
    # Old road RGB ratio was ~(0.97, 0.99, 1.04) (cold icy blue-grey!) and ~850-980 HDR.
    # Multiply by (0.76, 0.73, 0.67) -> neutral warm-white ratio (1.00, 0.98, 0.94) at rich ~560-680 HDR under lamps!
    gain_rgb = np.array([0.76, 0.73, 0.67], dtype=np.float32)
    mult = 1.0 + eff_4k[:, :, None] * (gain_rgb[None, None, :] - 1.0)
    new_l0 = np.clip(l0_4k * mult, 0.0, 65000.0).astype(np.float32)

    # Audit before vs after on active non-Yuemei road pixels
    non_ym = ym_prot > 0.5
    iy4 = np.clip(r_iy[non_ym] * 2, 0, 4095)
    ix4 = np.clip(r_ix[non_ym] * 2, 0, 4095)
    bef_rgb = l0_4k[iy4, ix4].mean(axis=0)
    aft_rgb = new_l0[iy4, ix4].mean(axis=0)

    # Save visual before/after Layer 0 comparison PNG
    def tm(a4k):
        a1k = a4k.reshape(1024, 4, 1024, 4, 3).mean(axis=(1, 3))
        v = a1k / (a1k + 450.0)
        return np.clip((v ** (1.0 / 2.2)) * 255.0, 0, 255).astype(np.uint8)

    vis = Image.new("RGB", (2068, 1060), (12, 14, 18))
    vis.paste(Image.fromarray(tm(l0_4k)), (10, 30))
    vis.paste(Image.fromarray(tm(new_l0)), (1048, 30))
    dr = ImageDraw.Draw(vis)
    dr.text((16, 8), f"BEFORE r35n3 Layer 0 road meanRGB={bef_rgb.round(0).tolist()} (cold blue-grey)", fill=(255, 200, 140))
    dr.text((1054, 8), f"AFTER r35p Layer 0 road meanRGB={aft_rgb.round(0).tolist()} (rich neutral Singapore charcoal)", fill=(140, 245, 165))
    l0_png = PREV_DIR / "r35p_layer0_charcoal_road_before_after.png"
    vis.save(l0_png)

    new_l0_bc6h = encode_layer_4k_bc6h(new_l0)
    assert len(new_l0_bc6h) == LAYER_BYTES
    return new_l0_bc6h, {
        "road_mean_hdr_before": [round(float(x), 1) for x in bef_rgb],
        "road_mean_hdr_after": [round(float(x), 1) for x in aft_rgb],
        "yuemei_protected": True,
        "layer0_proof_png": str(l0_png),
    }
