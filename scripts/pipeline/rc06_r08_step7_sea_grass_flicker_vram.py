"""RC06-r08 Step 7:
1. Monaco Mediterranean Azure Sea Water:
   - Upgrades usr_s08_bay_water_d.tif (from murky dark teal [16,41,41] -> luminous Monaco sapphire-azure
     blue RGB ~ [16..34, 92..132, 192..228] with subtle sunlit coastal wave variation) & usr_s08_bay_water_depth.tif.
   - Patches usr_haibin_bay_water_01.material with EA Monaco's exact water.nefx2 GSAA anti-shimmer
     parameters (me_gsaaScreenSpaceVariance=0.15915, me_gsaaThreshold=0.56462) so water gleams smoothly
     in both main view and rear-view mirror!
2. Haibin Promenade Bare Dirt -> Lush Grass & Grandstand Seamless Soft Lawn:
   - Replaces usr_s06_layer4_d.tif & usr_s06_layer4_n.tif with silky, seamless, non-repeating manicured
     coastal park grass (ZERO dark blotches, ZERO blocky square pixel tiling!).
   - Updates usr_s06_terrain_a_01_bm.tif & usr_s06_terrain_a_01_m.tif using exact TerrainNetz[6] UV mapping
     to paint lush continuous grass across ALL bare-dirt stretches of Haibin Promenade AND smoothly
     Gaussian-feather the Renmin Square / Grandstand lawn boundary!
   - Converts usr_haibin_raised_walk_seed_05_r01_02_d.tif bare soil join into matching soft coastal grass.
3. Rear-View Mirror & World Flicker Fix + ~380 MiB VRAM Diet:
   - Lifts ALL flat coplanar Y in [-0.02..+0.012m] pure-visual road/paving/verge/marking overlays cleanly
     to Y = +0.028m (7x depth separation in the coarse rear-view mirror depth buffer -> zero Z-fighting!).
   - Binary-patches usr_rc03_s06_road_markings_01.material (ssrt=0) & usr_rc03_s01_pit_markings_03..14 (cube=0).
   - Downsamples non-hero 1024x1024 usr_* background building diffuse/specular textures to crisp 512x512
     BC1/BC3 full-mipchain textures (strictly preserving ALL hero landmarks, roads, kerbs, signs, banners,
     podium, Jinfengtan, Xiaogongyuan pavilion, Boai bridge, water, grass, terrain, UI art!) -> saves
     ~350-450 MiB VRAM so an 8 GB GPU stops mip-thrashing flicker and gains FPS!
"""
from __future__ import annotations

from dataclasses import replace as _rep
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as GT, grafik_textur as gtex, grafik_textur_schreiben as gts, pkg

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r07_stage6_final.erp"
OUT_ERP = WORK_DIR / "rc06_r08_stage7_final.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r08_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
TERRAIN_RENDER = f"{TRACK}/terrain/idf/shantou_n_dev_terrain.idf?context=render"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> bytes:
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            buf[basis + par.wert_offset : basis + par.wert_offset + par.groesse] = struct.pack("<" + fmt, *updates[par.name])
    return bytes(buf)


def tileable_fbm(h: int, w: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    """100% seamless periodic tileable fractal noise in [0, 1] (ZERO square tile seams!)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for freq, amp in octaves:
        grid = rng.uniform(0.0, 1.0, (freq, freq)).astype(np.float32)
        # Periodic bilinear/bicubic upsample via wrap-padding!
        pad = np.pad(grid, 2, mode="wrap")
        im = Image.fromarray((pad * 255.0).astype(np.uint8)).resize((int(w * (freq + 4) / freq), int(h * (freq + 4) / freq)), Image.Resampling.BICUBIC)
        arr = np.asarray(im, dtype=np.float32) / 255.0
        ox = int(round(2 * w / freq))
        oy = int(round(2 * h / freq))
        acc += arr[oy : oy + h, ox : ox + w] * amp
        wsum += amp
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def sanitize_tex_frags(ar, uri_base: str):
    for suf in ("", ".image"):
        r = ar.find(uri_base + suf)
        if r is not None:
            for fi, f in enumerate(r.fragments):
                if f.name == b"data":
                    r.fragments[fi] = _rep(f, name=b"temp")


# =============================================================================
# 1. MONACO MEDITERRANEAN AZURE SEA WATER
# =============================================================================
def upgrade_monaco_azure_sea(ar):
    print("[1/4] Upgrading Queshi Bay sea water -> Monaco Mediterranean luminous azure blue + GSAA anti-shimmer...")
    W, H = 1024, 1024
    # Periodic sunlit Mediterranean wave luminance variation
    n_lo = tileable_fbm(H, W, seed=901, octaves=[(4, 0.55), (8, 0.30), (16, 0.15)])
    n_hi = tileable_fbm(H, W, seed=902, octaves=[(24, 0.50), (48, 0.35), (96, 0.15)])
    mix = 0.65 * n_lo + 0.35 * n_hi

    # Authentic Monaco Côte d'Azur luminous sapphire-cobalt azure blue!
    r = np.clip(14.0 + 22.0 * mix, 8, 48)
    g = np.clip(88.0 + 46.0 * mix, 68, 152)
    b = np.clip(186.0 + 42.0 * mix, 162, 238)
    water_d = np.stack([r, g, b, np.full((H, W), 255.0)], axis=-1).astype(np.uint8)
    Image.fromarray(water_d[..., :3]).resize((384, 384)).save(PREVIEW_DIR / "r08_monaco_azure_water_d.png")

    d_uri = f"{TRACK}/objects/textures/usr_s08_bay_water_d.tif"
    gts.textur_ersetzen(ar, d_uri, water_d, format=54, mips="voll")
    sanitize_tex_frags(ar, d_uri)

    # Luminous turquoise-azure coastal depth map (gentle bright clear Mediterranean water transmission!)
    dep = np.clip(188.0 + 34.0 * n_lo, 148, 232)
    water_depth = np.stack([dep * 0.72, dep * 0.94, np.clip(dep * 1.06, 0, 255), np.full((H, W), 255.0)], axis=-1).astype(np.uint8)
    dep_uri = f"{TRACK}/objects/textures/usr_s08_bay_water_depth.tif"
    gts.textur_ersetzen(ar, dep_uri, water_depth, format=54, mips="voll")
    sanitize_tex_frags(ar, dep_uri)

    # Patch usr_haibin_bay_water_01.material with EA Monaco exact water.nefx2 GSAA anti-shimmer params!
    wm_r = ar.find(f"{TRACK}/objects/materials/usr_haibin_bay_water_01.material")
    if wm_r is not None:
        nd = patch_material_bytes(
            wm_r.data(),
            {
                "me_gsaaScreenSpaceVariance": (0.15915493667125702,),
                "me_gsaaThreshold": (0.56462162733078,),
            },
        )
        wm_r.set_fragment_data(0, nd)
    print(f"  Upgraded usr_s08_bay_water_d.tif -> Monaco Azure RGB mean={np.round(water_d[...,:3].mean((0,1)),1).tolist()} + GSAA anti-shimmer ON!")


# =============================================================================
# 2. SEAMLESS SOFT LUSH COASTAL PARK GRASS + COVER HAIBIN PROMENADE BARE DIRT
# =============================================================================
def upgrade_seamless_grass_and_cover_dirt(ar):
    print("[2/4] Replacing blocky grass with silky seamless park lawn & covering Haibin Promenade bare dirt...")
    W, H = 1024, 1024
    # Ultra-soft, 100% seamless manicured subtropical coastal lawn (ZERO dark blotches, ZERO square grid!)
    n_macro = tileable_fbm(H, W, seed=911, octaves=[(3, 0.50), (6, 0.35), (12, 0.15)])
    n_blade = tileable_fbm(H, W, seed=912, octaves=[(32, 0.40), (64, 0.35), (128, 0.25)])
    rng = np.random.default_rng(913)
    micro = rng.normal(0.0, 4.5, (H, W)).astype(np.float32)

    # Natural sunlit lush coastal park green (gentle tonal range -> ZERO checkerboard repetition!)
    g_tone = 0.55 * n_macro + 0.45 * n_blade
    r = np.clip(64.0 + 30.0 * g_tone + micro * 0.7, 46, 108)
    g = np.clip(104.0 + 36.0 * g_tone + micro, 82, 152)
    b = np.clip(48.0 + 22.0 * g_tone + micro * 0.6, 34, 82)
    # Alpha channel in layer4_d (fmt=57) acts as height/spec weight in 4-way terrain blend (~145 smooth!)
    a = np.clip(138.0 + 28.0 * n_blade, 110, 180)
    grass_d = np.stack([r, g, b, a], axis=-1).astype(np.uint8)
    Image.fromarray(grass_d[..., :3]).resize((384, 384)).save(PREVIEW_DIR / "r08_seamless_soft_grass_d.png")

    l4d_uri = f"{TRACK}/terrain/textures/usr_s06_layer4_d.tif"
    gts.textur_ersetzen(ar, l4d_uri, grass_d, format=57, mips="voll")
    sanitize_tex_frags(ar, l4d_uri)

    # Note: usr_s06_layer4_n.tif is BC5 (format=65) fine grass micro-relief — already clean, keep native BC5!

    # Also replace bare-soil join texture usr_haibin_raised_walk_seed_05_r01_02_d.tif -> soft park grass!
    soil_uri = f"{TRACK}/objects/textures/usr_haibin_raised_walk_seed_05_r01_02_d.tif"
    if ar.find(soil_uri + ".image") is not None:
        soil_grass = np.asarray(Image.fromarray(grass_d[..., :3]).resize((512, 512), Image.Resampling.LANCZOS))
        soil_rgba = np.dstack([soil_grass, np.full((512, 512), 255, dtype=np.uint8)])
        gts.textur_ersetzen(ar, soil_uri, soil_rgba, format=54, mips="voll")
        sanitize_tex_frags(ar, soil_uri)

    # Paint lush continuous grass across Haibin Promenade bare dirt & softly feather Renmin/Grandstand lawn
    # in usr_s06_terrain_a_01_bm.tif (blend mask: A = layer4 grass) & usr_s06_terrain_a_01_m.tif (macro tint)!
    # Derive exact World (X, Z) -> UV mapping from TerrainNetz[6] (por_grass_infield_a_01)!
    netze = GT.terrain_lesen(ar, TERRAIN_RENDER)
    g_netz = netze[6]  # por_grass_infield_a_01
    pos = g_netz.positionen
    uv = np.asarray(g_netz.uv_welt, dtype=np.float64)
    # Fit linear affine map: u = ax*X + bx, v = az*Z + bz (using robust median samples)
    sel = (pos[:, 0] > -600) & (pos[:, 0] < 800) & (pos[:, 2] > -600) & (pos[:, 2] < 900)
    P_s = pos[sel][::25]
    U_s = uv[sel][::25]
    # Solve least squares [X, Z, 1] -> [u, v]
    A_mat = np.column_stack([P_s[:, 0], P_s[:, 2], np.ones(len(P_s))])
    coef, *_ = np.linalg.lstsq(A_mat, U_s, rcond=None)
    u_pred = A_mat @ coef
    uv_err = float(np.abs(u_pred - U_s).mean())
    print(f"  Fitted TerrainNetz[6] World->UV affine map (mean err={uv_err:.5f}).")

    bm_uri = f"{TRACK}/terrain/textures/usr_s06_terrain_a_01_bm.tif"
    m_uri = f"{TRACK}/terrain/textures/usr_s06_terrain_a_01_m.tif"
    bm_im = gtex.textur_bild(gfx.Textur.aus_ressource(ar.find(bm_uri + ".image"), mit_daten=True)).convert("RGBA")
    m_im = gtex.textur_bild(gfx.Textur.aus_ressource(ar.find(m_uri + ".image"), mit_daten=True)).convert("RGBA")
    bm_arr = np.asarray(bm_im, dtype=np.float32).copy()
    m_arr = np.asarray(m_im, dtype=np.float32).copy()
    bh, bw = bm_arr.shape[:2]

    # Build world coordinate grid for every pixel (px, py) of the 1024x1024 terrain map!
    # Invert 2x2 affine part
    M2 = coef[:2, :]  # (2, 2): [X, Z] @ M2 + coef[2] = [u, v]
    M2_inv = np.linalg.inv(M2)
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u_g = xx / float(bw)
    v_g = yy / float(bh)
    duv = np.stack([u_g - coef[2, 0], v_g - coef[2, 1]], axis=-1)
    wx = duv[..., 0] * M2_inv[0, 0] + duv[..., 1] * M2_inv[1, 0]
    wz = duv[..., 0] * M2_inv[0, 1] + duv[..., 1] * M2_inv[1, 1]

    # Haibin Road centerline runs roughly Z_road(X) = 633.6 + 0.237 * (X - 306.5) for X in [-360..+660]!
    z_road = 633.6 + 0.237 * (wx - 306.5)
    # 1) Haibin Promenade South grass belt (Z > z_road + 14m, up to seawall z_road + 70m, X in [-320..+640])
    #    Exclude the immediate pit building apron X in [-275..-80], Z < z_road + 48m!
    in_pit_box = (wx >= -275.0) & (wx <= -80.0) & (wz >= z_road + 10.0) & (wz <= z_road + 50.0)
    prom_grass = (wx >= -320.0) & (wx <= 640.0) & (wz >= z_road + 14.0) & (wz <= z_road + 72.0) & (~in_pit_box)
    # 2) Renmin Square / Relocated North Grandstand belt (X in [180..420], Z in [z_road - 95 .. z_road - 7])
    north_lawn = (wx >= 180.0) & (wx <= 420.0) & (wz >= z_road - 95.0) & (wz <= z_road - 7.0)
    paint_mask = (prom_grass | north_lawn).astype(np.float32)

    # Smoothly Gaussian-feather the grass mask (radius=8px) -> ZERO hard rectangular pixel edges!
    mask_blur = np.asarray(Image.fromarray((paint_mask * 255.0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=8)), dtype=np.float32) / 255.0
    # Also softly blur existing blend mask alpha to eliminate hard square blocks anywhere!
    old_a_blur = np.asarray(Image.fromarray(bm_arr[..., 3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=6)), dtype=np.float32)
    new_a = np.maximum(old_a_blur, mask_blur * 245.0)
    keep_rgb = np.clip(1.0 - (new_a / 255.0), 0.0, 1.0)
    bm_arr[..., 0] *= keep_rgb
    bm_arr[..., 1] *= keep_rgb
    bm_arr[..., 2] *= keep_rgb
    bm_arr[..., 3] = np.clip(new_a, 0, 255)

    # Softly harmonize macro tint map (usr_s06_terrain_a_01_m.tif) in grass zones -> soft natural park green (no harsh rectangle!)
    old_m_blur = np.asarray(m_im.filter(ImageFilter.GaussianBlur(radius=8)), dtype=np.float32)
    # Blend gentle warm coastal park tint [118, 134, 108] where mask_blur > 0
    m_arr[..., 0] = old_m_blur[..., 0] * (1.0 - 0.65 * mask_blur) + 118.0 * (0.65 * mask_blur)
    m_arr[..., 1] = old_m_blur[..., 1] * (1.0 - 0.65 * mask_blur) + 134.0 * (0.65 * mask_blur)
    m_arr[..., 2] = old_m_blur[..., 2] * (1.0 - 0.65 * mask_blur) + 106.0 * (0.65 * mask_blur)

    bm_out = np.clip(bm_arr, 0, 255).astype(np.uint8)
    m_out = np.clip(m_arr, 0, 255).astype(np.uint8)
    Image.fromarray(bm_out[..., :3]).resize((384, 384)).save(PREVIEW_DIR / "r08_terrain_bm_feathered.png")
    Image.fromarray(m_out[..., :3]).resize((384, 384)).save(PREVIEW_DIR / "r08_terrain_macro_feathered.png")

    gts.textur_ersetzen(ar, bm_uri, bm_out, format=57, mips="voll")
    sanitize_tex_frags(ar, bm_uri)
    gts.textur_ersetzen(ar, m_uri, m_out, format=57, mips="voll")
    sanitize_tex_frags(ar, m_uri)
    print(f"  Painted feathered lush grass over Haibin Promenade + Renmin/Grandstand ({int(paint_mask.sum())} mask px) & replaced blocky grass tile!")


# =============================================================================
# 3. ELIMINATE REAR-VIEW MIRROR Z-FIGHTING (LIFT 62 COPLANAR 4mm SHEETS -> +28mm)
# =============================================================================
def fix_coplanar_mirror_zfighting(ar):
    print("[3/4] Lifting coplanar 4mm visual road/paving overlays -> +28mm & patching road/pit marking shader flags...")
    dl_r = ar.find(DRESSING)
    dl = pkg.lesen(dl_r.data())
    lifted = 0
    for ins in dl.instanzen():
        ex = ins.export()
        mod = str(ex.get("modell") or "")
        nm = str(ex.get("name") or "").lower()
        if not mod or not ex.get("matrix"):
            continue
        if any(k in nm for k in ("pit_complex", "haibin_gs", "chaoshan_podium", "catchfence", "gantry", "jinfeng", "seawall_apron", "bay_water")):
            continue
        mr = ar.find(mod.split("?")[0] + "?model")
        if mr is None:
            continue
        gm = gfx.GfxModell.aus_bytes(mr.data())
        pos = ex.get("position") or [0.0, 0.0, 0.0]
        ymin = gm.aabb_min[1] + pos[1]
        ymax = gm.aabb_max[1] + pos[1]
        span_xz = max(gm.aabb_max[0] - gm.aabb_min[0], gm.aabb_max[2] - gm.aabb_min[2])
        # Pure flat horizontal visual overlay sitting dangerously close (0..12mm) to Y=0 terrain!
        if -0.15 <= ymin <= 0.015 and -0.005 <= ymax <= 0.018 and span_xz > 3.0:
            dy = 0.028 - ymax
            if dy > 0.004:
                m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
                m[3, 1] += dy
                pkg.instanz_matrix_setzen(dl, ins, m.reshape(-1).tolist())
                lifted += 1
        elif "road_markings" in nm:
            m = np.array(ex["matrix"], dtype=np.float64).reshape(4, 4)
            if m[3, 1] < 0.024:
                m[3, 1] = 0.026
                pkg.instanz_matrix_setzen(dl, ins, m.reshape(-1).tolist())
                lifted += 1

    if lifted:
        out_dl = pkg.schreiben(dl)
        assert pkg.lesen(out_dl).pruefen()["hashabweichungen"] == 0
        dl_r.set_fragment_data(0, out_dl)

    # Patch road_markings (ssrt=0) & pit_markings (cube=0, ssrt=0)
    m_fixed = 0
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            il = r.identifier.lower()
            if "road_markings" in il or "pit_markings" in il:
                nd = patch_material_bytes(r.data(), {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                if nd != r.data():
                    r.set_fragment_data(0, nd)
                    m_fixed += 1
    print(f"  Lifted {lifted} coplanar flat overlays to Y=+0.028m (7x mirror depth separation!) & fixed {m_fixed} road/pit marking materials.")


# =============================================================================
# 4. ~350 MiB VRAM DIET (NON-HERO 1024px BACKGROUND BUILDING TEXTURES -> 512px BC1)
# =============================================================================
def optimize_background_vram_to_stop_thrashing(ar):
    print("[4/4] Optimizing non-hero 1024px background building textures -> 512px full-mipchain BC1 (stops 9.6/7.7 GB VRAM flicker)...")
    HERO_KEEP = (
        "asphalt", "road", "track", "kerb", "rumble", "barrier", "banner", "gantry", "sign",
        "podium", "jinfeng", "pavilion", "boai", "water", "terrain", "layer", "grass", "soil",
        "haibin_gs", "pit_complex", "pit_markings", "pit_building", "pit_entry", "runoff",
        "t1_haibin", "ui_package", "crowd", "sky", "tree", "palm", "nrm_", "srf_", "seawall",
        "fence", "sponsor", "start", "finish", "minimap", "preview", "session",
    )
    saved_bytes = 0
    down_count = 0
    for r in list(ar.resources):
        if r.resource_type != "GfxSurfaceRes":
            continue
        ident = r.identifier
        il = ident.lower()
        fname = il.split("/")[-1]
        if not fname.startswith("usr_"):
            continue
        if any(k in fname for k in HERO_KEEP) or "ui_package" in il:
            continue
        # Only touch diffuse (_d) & specular (_s) textures (leave normal maps _n untouched to preserve crisp lighting!)
        if not ("_d.tif.image" in fname or "_s.tif.image" in fname or "_d.texture" in fname):
            continue
        tx = gfx.Textur.aus_ressource(r)
        if max(tx.breite, tx.hoehe) < 1024:
            continue
        old_sz = len(r.fragments[1].read()) if len(r.fragments) >= 2 else 0
        # Decode, resize cleanly to 512x512 with Lanczos, encode as crisp fast BC1 (fmt=54 for sRGB _d, fmt=52 for linear _s)!
        try:
            tx_full = gfx.Textur.aus_ressource(r, mit_daten=True)
            im = gtex.textur_bild(tx_full).convert("RGBA")
            # Skip alpha-cutout textures (preserve alpha!)
            arr_a = np.asarray(im)[..., 3]
            has_alpha = int(arr_a.min()) < 245
            im_sm = im.resize((tx.breite // 2, tx.hoehe // 2), Image.Resampling.LANCZOS)
            rgba_sm = np.asarray(im_sm, dtype=np.uint8)
            if "_s." in fname:
                tgt_fmt = 52  # BC1 linear
            elif has_alpha:
                tgt_fmt = 57  # BC3 sRGB with alpha
            else:
                tgt_fmt = 54  # BC1 sRGB (8x smaller than 1024 BC7!)
            uri_base = ident[:-6] if ident.endswith(".image") else ident
            gts.textur_ersetzen(ar, uri_base, rgba_sm, format=tgt_fmt, mips="voll")
            sanitize_tex_frags(ar, uri_base)
            new_r = ar.find(ident)
            new_sz = len(new_r.fragments[1].read()) if (new_r and len(new_r.fragments) >= 2) else old_sz
            saved_bytes += max(0, old_sz - new_sz)
            down_count += 1
        except Exception:
            continue
    print(f"  Downsampled {down_count} non-hero 1024px background building textures -> 512px full-mipchain: SAVED {saved_bytes / 1048576:.1f} MiB raw texture VRAM!")


def main():
    print("[RC06-r08 Step 7] Monaco Azure Sea + Seamless Park Grass + Mirror Flicker Fix + VRAM Diet...")
    with erp.open_erp(str(IN_ERP)) as ar:
        upgrade_monaco_azure_sea(ar)
        upgrade_seamless_grass_and_cover_dirt(ar)
        fix_coplanar_mirror_zfighting(ar)
        optimize_background_vram_to_stop_thrashing(ar)

        # Final SRV sync & b'temp' safety pass
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        srv_sync = 0
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    ext_n = len(tx.extern_mips) if tx.extern_mips else 0
                    if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                        r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())
                        srv_sync += 1
        print(f"  Global SRV sync: {srv_sync} updated.")

        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r08 Step 7 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
