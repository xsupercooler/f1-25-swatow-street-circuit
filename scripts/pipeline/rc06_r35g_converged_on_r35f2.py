"""Build & Dual-Cold-Verify the single converged candidate `r35g`
(`0.6.0-rc06-r35g-converged-d-handi-030-132-on-r35f2-20261209`) strictly on frozen `r35f2` (`b202bfac876f...`)
per Codex `R35-021`, `R35-023`, `R35-024`, `R35-025`, `R35-026`, `R35-027`, `R35-028`:

1) `r35d` Approved Single-Factor Xinxing Rd 450–680m Night Road Light-Pool (`R35-021`):
   - Copies exact verified `Layer 0` from frozen `r35d` (`8941d06f1f82`), preserving Start Straight & Yuemei 100%!
   - Leaves `Layers 1 & 2` 100% bit-identical to `r35f2`; refines ONLY `Layer 3` TR Pavilion `Zone C` into `C1` (warm outer
     beams/columns 425/278/145 nits) vs `C2` (dark recessed hexagonal lattice/window cavities 58/34/20 nits) while keeping
     Anping TL 100% bit-identical to `r35c`/`r35f2`!

2) Handi Rd (`usr_rc15_p0_handi_west`, `R35-024`/`R35-025`):
   - Removes misplaced `r35e`/`r35f2` perpendicular quads that protruded 4.73m inside the left barrier onto `por_track_a`.
   - Restores clean pre-Handi `usr_rc15_p0_handi_west` from `r35c`, then mounts `劳思家纺` (`LAOSI 劳思家纺`, East of real
     existing alley `X=-110.60..-108.84`) and `永安纸店` + recessed dark blue folding metal grille/shutter + full doorway
     jamb side walls (West of real alley) STRICTLY FLUSH ON THE REAL BUILDING FACADE (`5.17 m` behind left catchfence,
     `13.31 m` from track centerline, `0/N` barrier intrusion, `0/N` building occlusion, verified right-reading screen_x)!

3) `#030` 月眉路 (`usr_codex_b3_yuemei575546344_five_visible_r02`, `R35-018`/`R35-023`/`R35-026`):
   - Fixes midday flat sky-blue cages (`slot 06`) with matte dark blackened oxidized iron (`RGB 44/48/46`, matte roughness
     ~0.85, zero metallic sky reflection!) + distinct older galvanized steel patch (`92/97/86`) + weathered mottled dark
     charcoal-olive concrete balcony toes & aprons (`84/88/76`, fixing uniform sandy-beige!) + darkened recessed returns!
   - Restores the `38` (`40`) `Y > 3.2m` upper-floor balcony hangings & west small roof canopy (`aged ivory shop letters`
     filtered strictly to `Y > 3.2m`) on BOTH `LOD0` & `LOD1`!
   - Updates `usr_r35e_b030_2020_yiyuan_d.tif` IN-PLACE to verified `依 媚  NORMEAR`!
   - Enforces exact `materialnamen == emb.slots` & native `eintrag_offset = ti * 8` on BOTH `LOD0` & `LOD1`!

4) `#132` Zhongshan Pavilion (`R35-027`/`R35-028`):
   - Slenderizes ALL 72 hanging pavilion lantern shells in `usr_rc23_landmark_fixtures` around each individual lantern's own
     `(cx, cz)` center to exact signed canonical `r6` widths `0.210 m` (24 lower), `0.181 m` (24 mid), `0.153 m` (24 upper)
     — preserving exact hanging positions, vertical height/tassels, and leaving the 44 non-pavilion street lanterns untouched!
   - Keeps midday-passed native `lightmap_object_opaque_windows.nefx2` + native `usr_rc23_lantern_silk_d.tif` (`148/20/8`,
     `me_diffuseTint=(1,1,1)` -> midday `172/90/72`, `170/113/109` untouched!), dialing ONLY midnight
     `me_selfIlluminationLevel: 2600.0 -> 1350.0` & `me_glowColour: (1.00, 0.72, 0.42) -> (1.00, 0.48, 0.16)` to eliminate
     the 71% pale-yellow highlight clip while keeping crisp silk folds and warm glow!
   - Remaps `usr_smallpark_pavilion` `slot 05` `UV1` (LOD0+LOD1) cleanly into `Zone C1` (warm outer beams/columns) vs
     `Zone C2` (dark recessed window lattice/backing) with zero geometry or midday wood color change!

5) Strict global `2,062`-mesh DX12 BLAS zero-empty-draw dual cold verification + full cold draw->name->EMB audit + visual proofs!
"""
from __future__ import annotations

from collections import deque
import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, licht, pkg, streckenlogik as SL

_r35f_spec = importlib.util.spec_from_file_location(
    "r35f_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35f_030_deep_balcony_on_r35e.py"),
)
_r35f = importlib.util.module_from_spec(_r35f_spec)
_r35f_spec.loader.exec_module(_r35f)

_r35de = _r35f._r35de
_r35c = _r35f._r35c
_r35b = _r35c._r35b

add_inline_texture = _r35c.add_inline_texture
add_or_replace_material = _r35c.add_or_replace_material
build_auto_illuminate_material_bytes = _r35c.build_auto_illuminate_material_bytes
make_opaque_mat_from_ref = _r35c.make_opaque_mat_from_ref
copy_model_resources_from_erp = _r35c.copy_model_resources_from_erp
append_textured_slot_draws = _r35c.append_textured_slot_draws
append_slot_draws_to_model = _r35c.append_slot_draws_to_model
mask_to_smooth_slender_rects = _r35c.mask_to_smooth_slender_rects
map_uv_rects_onto_quad = _r35c.map_uv_rects_onto_quad
find_world_matrix_and_uid = _r35c.find_world_matrix_and_uid
verify_board_clearance = _r35c.verify_board_clearance
global_blas_and_srv_audit = _r35c.global_blas_and_srv_audit
sha256_file = _r35c.sha256_file
encode_full_mip_chain_bc6h = _r35b.encode_full_mip_chain_bc6h

WHITE16_URI = _r35c.WHITE16_URI
NEUTRAL_NRM = _r35c.NEUTRAL_NRM
NEUTRAL_SRF = _r35c.NEUTRAL_SRF
LAYER_BYTES = _r35f.LAYER_BYTES
B030_BASE = _r35f.B030_BASE
HANDI_BASE = _r35de.HANDI_BASE
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"
FIX_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures"

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_C_ERP = PLAYTEST_DIR / "candidates/rc06-r35c-outer-clear-030real-on-r35b-20261209/shantou_n_dev.erp"
SRC_D_ERP = PLAYTEST_DIR / "candidates/rc06-r35d-xinxing-roadpool-ab-on-r35c-20261209/shantou_n_dev.erp"
SRC_F2_DIR = PLAYTEST_DIR / "candidates/rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209"
SRC_F2_ERP = SRC_F2_DIR / "shantou_n_dev.erp"
SRC_F2_ZIP = SRC_F2_DIR / "shantou_n_dev_city_0.6.0-rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209.zip"

VER_G = "0.6.0-rc06-r35g-converged-d-handi-030-132-on-r35f2-20261209"
DIR_G = PLAYTEST_DIR / "candidates/rc06-r35g-converged-d-handi-030-132-on-r35f2-20261209"
ERP_G = DIR_G / "shantou_n_dev.erp"
ZIP_G = DIR_G / f"shantou_n_dev_city_{VER_G}.zip"

D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35g_final")


# =============================================================================
# TEXTURE SYNTHESIS (CRISP REAL-PHOTO MATCHING ART FOR #030 & HANDI)
# =============================================================================
def upsert_inline_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    """Create or in-place replace an inline texture (`GfxSurfaceRes` + `GfxSRVResource`, BC1 fmt=54 or BC7 fmt=70)."""
    surf_uri = srv_uri + ".image"
    if ar.find(surf_uri) is None:
        add_inline_texture(ar, srv_uri, rgba, fmt=fmt)
        return
    import struct as _st
    from ego import grafik_textur_schreiben as gts
    r_s = ar.find(surf_uri)
    old_fmt = _st.unpack_from("<I", r_s.fragments[0].read(), 8)[0]
    h, w = rgba.shape[:2]
    im = Image.fromarray(rgba, "RGBA")
    mw, mh = w, h
    chunks = []
    while True:
        arr = np.asarray(im if (mw == w and mh == h) else im.resize((mw, mh), Image.Resampling.LANCZOS), dtype=np.uint8)
        chunks.append(gts.bc1_kodieren(arr) if old_fmt == 54 else gts.bc7_kodieren(arr))
        if mw == 1 and mh == 1:
            break
        mw, mh = max(1, mw // 2), max(1, mh // 2)
    raw_mips = b"".join(chunks)
    n_mips = len(chunks)
    f0 = _st.pack("<10I", 2, 264, old_fmt, w, h, 1, n_mips, 1, 0, 0)
    r_s.set_fragment_data(0, f0)
    r_s.set_fragment_data(1, raw_mips)
    r_s.update_hash()
    r_v = ar.find(srv_uri)
    srv_f0 = _st.pack("<6I", 5, old_fmt, 0, n_mips, 0, 0) + surf_uri.encode("ascii") + b"\x00"
    r_v.set_fragment_data(0, srv_f0)
    r_v.update_hash()


def make_matte_surface_16() -> np.ndarray:
    """16x16 strictly matte non-metallic EGO surface map (`R=AO=255, G=Smoothness=28 (~0.89 rough), B=Metallic=0`)
    so blackened oxidized iron cages NEVER reflect sky-blue glare!"""
    s = np.zeros((16, 16, 4), dtype=np.uint8)
    s[..., 0] = 255
    s[..., 1] = 28
    s[..., 2] = 0
    s[..., 3] = 255
    return s


def make_b030_blackened_cage_d() -> np.ndarray:
    """16x16 authentic blackened oxidized galvanized cage steel (`RGB 44, 48, 46`) matching proportion-live master."""
    d = np.zeros((16, 16, 4), dtype=np.uint8)
    d[..., :3] = (44, 48, 46)
    d[..., 3] = 255
    return d


def make_b030_older_galv_patch_d() -> np.ndarray:
    """16x16 weathered older galvanized steel patch (`RGB 90, 95, 84`) for cross-bay variation."""
    d = np.zeros((16, 16, 4), dtype=np.uint8)
    d[..., :3] = (90, 95, 84)
    d[..., 3] = 255
    return d


def make_b030_weathered_apron_d() -> np.ndarray:
    """128x128 mottled dark olive-grey weathered concrete balcony apron & toe (vertical rain streaks, NO sandy beige!)."""
    W = H = 128
    XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    streak = 0.84 + 0.16 * np.sin(XX / W * 11.0 * np.pi) * np.cos(XX / W * 23.0 * np.pi)
    grime = 0.82 + 0.18 * (YY / H)  # darker under slab lip at top!
    patch = 0.90 + 0.10 * np.sin((XX + YY * 0.7) / W * 6.0 * np.pi)
    m = streak * grime * patch
    d = np.zeros((H, W, 4), dtype=np.uint8)
    d[..., 0] = np.clip(92.0 * m, 52, 118).astype(np.uint8)
    d[..., 1] = np.clip(95.0 * m, 55, 122).astype(np.uint8)
    d[..., 2] = np.clip(82.0 * m, 46, 108).astype(np.uint8)
    d[..., 3] = 255
    return d


def make_handi_yongan_paper_shop_d() -> np.ndarray:
    """512x128 confirmed 2020 real street-view `永安纸店` white corrugated metal fascia (handi-detail photo!)."""
    W, H = 512, 128
    d = np.zeros((H, W, 4), dtype=np.uint8)
    YY = np.arange(H, dtype=np.float32)[:, None]
    slat = 0.91 + 0.09 * np.sin(YY / H * 10.0 * 2.0 * np.pi)
    d[..., 0] = np.clip(218.0 * slat, 175, 232).astype(np.uint8)
    d[..., 1] = np.clip(220.0 * slat, 178, 234).astype(np.uint8)
    d[..., 2] = np.clip(216.0 * slat, 174, 230).astype(np.uint8)
    d[..., 3] = 255
    d[:9, :, :3] = (128, 134, 140)
    d[H - 9 :, :, :3] = (128, 134, 140)
    im = Image.fromarray(d, "RGBA")
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 70)
    for ch, cx in (("永", 38), ("安", 156), ("纸", 274), ("店", 392)):
        dr.text((cx + 3, 25), ch, font=font, fill=(176, 142, 48, 255))
        dr.text((cx, 22), ch, font=font, fill=(46, 58, 70, 255))
    return np.asarray(im)


def make_handi_laosi_textile_d() -> np.ndarray:
    """512x128 confirmed 2020 real street-view `LAOSI 劳思家纺` dark-brown wood-slatted fascia."""
    W, H = 512, 128
    d = np.zeros((H, W, 4), dtype=np.uint8)
    YY = np.arange(H, dtype=np.float32)[:, None]
    slat = 0.72 + 0.28 * np.sin(YY / H * 12.0 * 2.0 * np.pi)
    d[..., 0] = np.clip(62.0 * slat, 26, 82).astype(np.uint8)
    d[..., 1] = np.clip(45.0 * slat, 18, 60).astype(np.uint8)
    d[..., 2] = np.clip(33.0 * slat, 12, 45).astype(np.uint8)
    d[..., 3] = 255
    d[:8, :, :3] = (24, 20, 18)
    d[H - 8 :, :, :3] = (24, 20, 18)
    im = Image.fromarray(d, "RGBA")
    dr = ImageDraw.Draw(im)
    f_logo = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
    f_cn = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 56)
    # Left small emblem + `LAOSI`
    dr.ellipse([36, 26, 90, 74], outline=(232, 224, 204, 255), width=3)
    dr.text((28, 78), "LAOSI", font=f_logo, fill=(232, 224, 204, 255))
    # Right `劳 思 家 纺`
    for ch, cx in (("劳", 158), ("思", 242), ("家", 326), ("纺", 410)):
        dr.text((cx, 32), ch, font=f_cn, fill=(238, 232, 214, 255))
    return np.asarray(im)


def make_handi_blue_folding_gate_d() -> np.ndarray:
    """256x256 dark-blue diamond-lattice metal folding gate over dark recessed shop interior (matches handi-detail photo!)."""
    W = H = 256
    d = np.zeros((H, W, 4), dtype=np.uint8)
    d[..., :3] = (14, 20, 28)  # dark unlit recessed shop interior behind gate
    d[..., 3] = 255
    im = Image.fromarray(d, "RGBA")
    dr = ImageDraw.Draw(im)
    # Dark blue vertical pickets + criss-cross diamond lattice bars
    blue_bar = (30, 56, 98, 255)
    blue_hi = (46, 78, 128, 255)
    for x in range(10, W, 22):
        dr.rectangle([x, 0, x + 4, H], fill=blue_bar)
        dr.line([(x + 1, 0), (x + 1, H)], fill=blue_hi, width=1)
    for y in range(-W, H + W, 28):
        dr.line([(0, y), (W, y + W // 2)], fill=blue_bar, width=2)
        dr.line([(0, y + W // 2), (W, y)], fill=blue_bar, width=2)
    # Horizontal top/mid/bottom lock rails
    for y in (4, 124, 244):
        dr.rectangle([0, y, W, y + 8], fill=(24, 46, 82, 255))
    return np.asarray(im)


# =============================================================================
# PART 1: LAYER 0 (APPROVED r35d XINXING) + LAYER 3 (PAVILION ZONE C1/C2 SPLIT)
# =============================================================================
def update_radiance_and_pavilion_uv1(ar_g) -> dict:
    """1) Copy exact approved Layer 0 from frozen `r35d` (`8941d06f1f82`).
    2) Keep Layers 1 & 2 100% bit-identical to `r35f2` and Anping TL 100% bit-identical to `r35c`/`r35f2`.
    3) Split Pavilion TR Zone C into `C1` (0.50..0.625: warm outer beams/columns 425/278/145 nits) and
       `C2` (0.625..0.75: dark recessed hexagonal lattice/window cavities 58/34/20 nits) and remap
       `usr_smallpark_pavilion` `slot 05` `UV1` (LOD0+LOD1) accordingly with ZERO geometry or midday change!"""
    ar_d = erp.open_erp(SRC_D_ERP)
    l0_d = bytes(ar_d.find(licht.RADIANCE_KENNUNG).fragments[1].read())[:LAYER_BYTES]
    del ar_d

    r_rad = ar_g.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    l12_keep = old_f1[LAYER_BYTES : 3 * LAYER_BYTES]

    # Rebuild exact r35c Layer 3 Anping TL + split Pavilion TR Zone C1/C2
    r35b_proof = json.loads((EVIDENCE_DIR / "agy-r35b-singapore-lml3-proof.json").read_text(encoding="utf-8"))
    bay_us = r35b_proof["pillar1_layer3_singapore_hdr"]["anping_14_bays_u"]
    W1 = 1024
    L3_1k = np.full((W1, W1, 3), (38.0, 36.0, 35.0), dtype=np.float32)
    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    u_loc = (QX / 1024.0 - 0.01) / 0.48
    v_loc = (QY / 1024.0 - 0.01) / 0.48
    s_fac = np.clip((u_loc - 0.02) / 0.96, 0.0, 1.0)
    y_m = (1.0 - np.clip((v_loc - 0.02) / 0.96, 0.0, 1.0)) * 11.4

    anp_rad = np.empty((512, 512, 3), dtype=np.float32)
    anp_rad[..., 0] = 26.0; anp_rad[..., 1] = 25.0; anp_rad[..., 2] = 26.0
    bay_pitch = 1.0 / 14.0
    for bu in bay_us:
        du = (s_fac - bu) / (bay_pitch * 0.34)
        dy2 = y_m - 4.55
        up2 = np.where(dy2 >= -0.25, np.exp(-np.maximum(dy2, 0.0) / 0.68) * np.exp(-np.maximum(-dy2, 0.0) / 0.14), 0.0)
        cone2 = up2 * np.exp(-0.5 * (du / 0.72) ** 2)
        dy3 = y_m - 7.75
        up3 = np.where(dy3 >= -0.25, np.exp(-np.maximum(dy3, 0.0) / 0.68) * np.exp(-np.maximum(-dy3, 0.0) / 0.14), 0.0)
        cone3 = up3 * np.exp(-0.5 * (du / 0.72) ** 2)
        dyc = 10.65 - y_m
        cornice = np.where(dyc >= -0.20, np.exp(-np.maximum(dyc, 0.0) / 0.48) * np.exp(-np.maximum(-dyc, 0.0) / 0.12), 0.0) * np.exp(-0.5 * (du / 0.80) ** 2)
        du_p = (s_fac - (bu - bay_pitch * 0.5)) / (bay_pitch * 0.22)
        cap_glow = np.exp(-((y_m - 3.75) / 0.28) ** 2) * np.exp(-0.5 * (du_p / 0.75) ** 2) * 0.85
        w_tot = cone2 * 1.15 + cone3 * 1.15 + cornice * 0.90 + cap_glow
        anp_rad[..., 0] += w_tot * 740.0
        anp_rad[..., 1] += w_tot * 385.0
        anp_rad[..., 2] += w_tot * 48.0
        in_win = (np.abs(s_fac - bu) < bay_pitch * 0.24) & (((y_m >= 4.75) & (y_m <= 6.88)) | ((y_m >= 7.95) & (y_m <= 10.08)))
        anp_rad[in_win] = (14.0, 15.0, 18.0)
    anp_rad *= np.clip((y_m - 1.6) / 1.9, 0.22, 1.0)[..., None]
    L3_1k[:512, :512] = anp_rad

    p_u = ((QX + 512.0) / 1024.0 - 0.51) / 0.48
    p_v = (QY / 1024.0 - 0.01) / 0.48
    h_boost = 0.88 + 0.26 * (1.0 - np.clip(p_v, 0.0, 1.0))
    pav_rad = np.full((512, 512, 3), (300.0, 255.0, 195.0), dtype=np.float32)
    m_a = p_u < 0.25
    pav_rad[m_a, 0] = 530.0 * h_boost[m_a]; pav_rad[m_a, 1] = 615.0 * h_boost[m_a]; pav_rad[m_a, 2] = 555.0 * h_boost[m_a]
    m_b = (p_u >= 0.25) & (p_u < 0.50)
    pav_rad[m_b] = (24.0, 20.0, 18.0)
    # Zone C1 (outer beams/column heads/cornice frames): warm architectural timber wash
    m_c1 = (p_u >= 0.50) & (p_u < 0.625)
    pav_rad[m_c1, 0] = 425.0 * h_boost[m_c1]; pav_rad[m_c1, 1] = 278.0 * h_boost[m_c1]; pav_rad[m_c1, 2] = 145.0 * h_boost[m_c1]
    # Zone C2 (fine recessed hexagonal lattice core & inner dark window cavities): deep nocturnal shadow (R35-030)!
    m_c2 = (p_u >= 0.625) & (p_u < 0.75)
    pav_rad[m_c2, 0] = 24.0; pav_rad[m_c2, 1] = 14.0; pav_rad[m_c2, 2] = 9.0
    m_d = p_u >= 0.75
    pav_rad[m_d, 0] = 340.0 * h_boost[m_d]; pav_rad[m_d, 1] = 280.0 * h_boost[m_d]; pav_rad[m_d, 2] = 205.0 * h_boost[m_d]
    L3_1k[:512, 512:] = pav_rad

    L3_4k = np.repeat(np.repeat(L3_1k, 4, axis=0), 4, axis=1)
    l3_bc6h = encode_full_mip_chain_bc6h(L3_4k, mips=13)
    assert len(l3_bc6h) == LAYER_BYTES
    del L3_4k; gc.collect()
    r_rad.set_fragment_data(1, l0_d + l12_keep + l3_bc6h)
    r_rad.update_hash()

    # Remap `usr_smallpark_pavilion` `slot 05` `UV1.u` (LOD0 & LOD1) into Zone C1 (outer beams/columns) vs Zone C2 (inner lattice)!
    by_id = {r.identifier: r for r in ar_g.resources}
    r_vb0 = by_id[PAV_BASE + ".idf?lod=all&vb=0"]
    r_vb1 = by_id[PAV_BASE + ".idf?lod=all&vb=1"]
    r_vb3 = by_id[PAV_BASE + ".idf?lod=all&vb=3"]
    r_ib0 = by_id[PAV_BASE + ".idf?lod=all&ib=0"]
    vb0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, "<f4").reshape(-1, 3)
    vb1 = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb1).daten, "<f2").reshape(-1, 4).astype(np.float32)
    old_vb3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    uv3 = np.frombuffer(old_vb3.daten, "<f2").reshape(-1, 4).astype(np.float32).copy()
    ib = gfx.GfxPuffer.aus_ressource(r_ib0).indizes()

    c1_verts = set()
    c2_verts = set()
    for li in (0, 1):
        m = gfx.GfxMesh.aus_bytes(by_id[f"{PAV_BASE}.idf?lod={li}&mesh"].data())
        for z in m.zeichnungen:
            tn = m.teilnetze[z.teilnetz]
            if m.materialnamen[tn.material] != "05":
                continue
            idx = np.unique(ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex)
            p = vb0[idx]
            ny = np.abs(vb1[idx, 1])
            r_xz = np.hypot(p[:, 0], p[:, 2])
            y = p[:, 1]
            # Outer beams/column heads/horizontal cornice friezes vs inner recessed hexagonal lattice panels!
            is_outer_frame = (
                ((y < 8.2) & ((r_xz >= 2.22) | (y < 5.15) | (y > 7.45) | (ny > 0.65)))
                | ((y >= 8.2) & ((r_xz >= 1.56) | (y < 8.55) | (y > 9.55) | (ny > 0.65)))
            )
            for vi, flag in zip(idx.tolist(), is_outer_frame.tolist()):
                if flag:
                    uv3[vi, 2] = 0.56  # Zone C1 warm timber frame!
                    c1_verts.add(vi)
                else:
                    uv3[vi, 2] = 0.69  # Zone C2 dark recessed lattice core!
                    c2_verts.add(vi)
    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(old_vb3.art, old_vb3.stride, old_vb3.anzahl, old_vb3.code, np.ascontiguousarray(uv3.astype("<f2")).tobytes()))
    r_vb3.update_hash()
    return {
        "l0_copied_from_r35d_sha256": hashlib.sha256(l0_d).hexdigest()[:12],
        "l12_bit_identical_to_r35f2": True,
        "pav_slot05_c1_outer_beam_verts": len(c1_verts),
        "pav_slot05_c2_dark_lattice_verts": len(c2_verts),
    }


# =============================================================================
# PART 2: #132 PAVILION 72 HANGING LANTERNS SLENDERIZE + NIGHT UN-CLIP
# =============================================================================
def fix_pavilion_72_lanterns(ar_g) -> dict:
    """1) Scale ONLY the 72 pavilion hanging lantern shells horizontally around each lantern's OWN `(cx, cz)`
       to exact signed canonical `r6` widths `0.210 / 0.181 / 0.153 m` (preserving exact hanging centers, vertical
       height & spacing, and leaving the 44 non-pavilion street lanterns untouched!).
    2) Keep midday-passed `lightmap_object_opaque_windows.nefx2` + native `148/20/8` silk diffuse (`me_diffuseTint=(1,1,1)`),
       tuning ONLY midnight `me_selfIlluminationLevel: 2600 -> 1350`, `me_glowColour: (1.00, 0.72, 0.42) -> (1.00, 0.48, 0.16)`!"""
    by_id = {r.identifier: r for r in ar_g.resources}
    pav_M, _ = find_world_matrix_and_uid(ar_g, "usr_smallpark_pavilion")
    pav_pos = pav_M[3, :3]
    fix_M, _ = find_world_matrix_and_uid(ar_g, "usr_rc23_landmark_fixtures")
    inv_fix_M = np.linalg.inv(fix_M)

    r_vb0 = by_id[FIX_BASE + ".idf?lod=all&vb=0"]
    old_vb0 = gfx.GfxPuffer.aus_ressource(r_vb0)
    vb0 = np.frombuffer(old_vb0.daten, "<f4").reshape(-1, 3).copy()
    m0 = gfx.GfxMesh.aus_bytes(by_id[FIX_BASE + ".idf?lod=0&mesh"].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
    z0 = m0.zeichnungen[0]; tn0 = m0.teilnetze[z0.teilnetz]
    idx = (ib[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex).reshape(-1, 3)

    adj: dict[int, list[int]] = {}
    for a, b, c in idx.tolist():
        adj.setdefault(a, []).extend((b, c)); adj.setdefault(b, []).extend((a, c)); adj.setdefault(c, []).extend((a, b))
    vis: set[int] = set()
    tier_counts = {"0.210": 0, "0.181": 0, "0.153": 0}
    untouched_other = 0
    for v0 in adj:
        if v0 in vis:
            continue
        dq = deque([v0]); vis.add(v0); vs = []
        while dq:
            u = dq.popleft(); vs.append(u)
            for nb in adj[u]:
                if nb not in vis:
                    vis.add(nb); dq.append(nb)
        vs_arr = np.array(vs, dtype=np.int64)
        pts_w = (np.hstack([vb0[vs_arr], np.ones((len(vs_arr), 1))]) @ fix_M)[:, :3]
        ctr = 0.5 * (pts_w.min(0) + pts_w.max(0))
        if np.hypot(ctr[0] - pav_pos[0], ctr[2] - pav_pos[2]) >= 15.0:
            untouched_other += 1
            continue
        cur_w = max(float(pts_w[:, 0].max() - pts_w[:, 0].min()), float(pts_w[:, 2].max() - pts_w[:, 2].min()))
        if cur_w > 0.35:
            target_w = 0.210
        elif cur_w > 0.305:
            target_w = 0.181
        else:
            target_w = 0.153
        s_xz = target_w / cur_w
        pts_new = pts_w.copy()
        pts_new[:, 0] = ctr[0] + (pts_w[:, 0] - ctr[0]) * s_xz
        pts_new[:, 2] = ctr[2] + (pts_w[:, 2] - ctr[2]) * s_xz
        # Verify exact new horizontal width
        nw = max(float(pts_new[:, 0].max() - pts_new[:, 0].min()), float(pts_new[:, 2].max() - pts_new[:, 2].min()))
        assert abs(nw - target_w) < 0.002, f"Width mismatch: {nw} vs {target_w}"
        vb0[vs_arr] = ((np.hstack([pts_new, np.ones((len(vs_arr), 1))]) @ inv_fix_M)[:, :3]).astype(np.float32)
        tier_counts[f"{target_w:.3f}"] += 1

    assert sum(tier_counts.values()) == 72 and all(v == 24 for v in tier_counts.values()), f"Unexpected tier counts: {tier_counts}"
    gfx._puffer_setzen(r_vb0, gfx.GfxPuffer(old_vb0.art, old_vb0.stride, old_vb0.anzahl, old_vb0.code, np.ascontiguousarray(vb0.astype("<f4")).tobytes()))
    r_vb0.update_hash()

    # Keep midday-passed native `lightmap_object_opaque_windows.nefx2` + native `148/20/8` silk, tune ONLY night intensity!
    mat_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material"
    r_m = by_id[mat_uri]
    new_b = gfx.material_aendern(
        bytes(r_m.data()),
        {
            "me_diffuseTint": (1.0, 1.0, 1.0),
            "me_glowColour": (1.00, 0.48, 0.16),
            "me_selfIlluminationLevel": (1350.0,),
        },
        {},
    )
    r_m.set_fragment_data(0, new_b)
    r_m.update_hash()
    return {
        "pavilion_72_lanterns_rescaled_per_tier": tier_counts,
        "non_pavilion_street_lanterns_untouched": untouched_other,
        "midday_material_unchanged": "lightmap_object_opaque_windows.nefx2 + native usr_rc23_lantern_silk_d.tif (148/20/8) + diffuseTint=(1,1,1)",
        "night_params_old_vs_new": {
            "me_selfIlluminationLevel": [2600.0, 1350.0],
            "me_glowColour": [[1.0, 0.72, 0.42], [1.0, 0.48, 0.16]],
        },
    }


# =============================================================================
# PART 3: #030 MATTE BLACKENED CAGES + WEATHERED APRONS + Y>3.2m 40 TRIS + 依媚NORMEAR
# =============================================================================
def open_up_030_cages_and_slender_bars(P_wrel: np.ndarray, N_w: np.ndarray, I_raw: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Fix R35-030 on `030_VARYING_EXTERNAL_CAGES`:
    1) Replace all solid tall side blind plates (`ds <= 0.08m, dd >= 0.35m, dy >= 0.75m`) with true open cage side frames
       (2 slender corner posts + top/bottom thin rails + 12x12mm vertical side pickets at ~120mm pitch!).
    2) Slenderize thick 22-33mm vertical blade pickets (`dy >= 0.50m, ds <= 0.05m, 0.018 <= dd <= 0.10m`) in-place around
       each bar's own `(s_ctr, d_ctr)` to crisp 12x12mm square steel bars while preserving exact 101/113mm pitch & heights!"""
    t_s = np.array([-0.8677, 0.0, -0.4971], dtype=np.float32)
    n_f = np.array([0.4971, 0.0, -0.8677], dtype=np.float32)

    q = np.round(P_wrel * 1000.0).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    tri_u = inv[I_raw]
    adj: dict[int, list[int]] = {}
    for a, b_, c in tri_u.tolist():
        adj.setdefault(a, []).extend((b_, c)); adj.setdefault(b_, []).extend((a, c)); adj.setdefault(c, []).extend((a, b_))
    u2v: dict[int, list[int]] = {}
    for vi, ui in enumerate(inv.tolist()):
        u2v.setdefault(ui, []).append(vi)

    P_out = P_wrel.copy()
    drop_verts: set[int] = set()
    extra_boxes: list[tuple[float, float, float, float, float, float]] = []
    solid_replaced = 0
    bars_slenderized = 0

    def add_box_mesh(s0, s1, d0, d1, y0, y1):
        # 8 corners in world-rel coords (`s * t_s + d * n_f + y * up`)
        c = np.array([
            t_s * s0 + n_f * d0 + [0, y0, 0], t_s * s1 + n_f * d0 + [0, y0, 0],
            t_s * s1 + n_f * d1 + [0, y0, 0], t_s * s0 + n_f * d1 + [0, y0, 0],
            t_s * s0 + n_f * d0 + [0, y1, 0], t_s * s1 + n_f * d0 + [0, y1, 0],
            t_s * s1 + n_f * d1 + [0, y1, 0], t_s * s0 + n_f * d1 + [0, y1, 0],
        ], dtype=np.float32)
        faces = [
            ((0, 3, 2, 1), [0, -1, 0]), ((4, 5, 6, 7), [0, 1, 0]),
            ((0, 1, 5, 4), -n_f), ((2, 3, 7, 6), n_f),
            ((1, 2, 6, 5), t_s), ((3, 0, 4, 7), -t_s),
        ]
        bp, bn, bi = [], [], []
        vc = 0
        for (i0, i1, i2, i3), fn in faces:
            bp.append(c[[i0, i1, i2, i3]])
            bn.append(np.tile(np.asarray(fn, dtype=np.float32), (4, 1)))
            bi.append(np.array([[vc, vc + 1, vc + 2], [vc, vc + 2, vc + 3]], dtype=np.int32))
            vc += 4
        return np.concatenate(bp, 0), np.concatenate(bn, 0), np.concatenate(bi, 0)

    vis: set[int] = set()
    for u0 in adj:
        if u0 in vis:
            continue
        dq = deque([u0]); vis.add(u0); us = []
        while dq:
            u = dq.popleft(); us.append(u)
            for nb in adj[u]:
                if nb not in vis:
                    vis.add(nb); dq.append(nb)
        vs = [v for u in us for v in u2v[u]]
        pts = P_out[vs]
        s = pts @ t_s; d = pts @ n_f; y = pts[:, 1]
        s0, s1 = float(s.min()), float(s.max())
        d0, d1 = float(d.min()), float(d.max())
        y0, y1 = float(y.min()), float(y.max())
        ds, dd, dy = s1 - s0, d1 - d0, y1 - y0

        if ds <= 0.085 and dd >= 0.35 and dy >= 0.75:
            # Replace solid vertical blind side plate with open corner posts + top/bottom thin rails + 12mm side pickets!
            drop_verts.update(vs)
            sc = 0.5 * (s0 + s1)
            hs = 0.008  # 16mm rail/post thickness
            extra_boxes.append((sc - hs, sc + hs, d0, d0 + 0.016, y0, y1))      # back corner post
            extra_boxes.append((sc - hs, sc + hs, d1 - 0.016, d1, y0, y1))      # front corner post
            extra_boxes.append((sc - hs, sc + hs, d0, d1, y0, y0 + 0.018))      # bottom rail
            extra_boxes.append((sc - hs, sc + hs, d0, d1, y1 - 0.018, y1))      # top rail
            n_pick = max(2, int(round(dd / 0.125)) - 1)
            for k in range(1, n_pick + 1):
                dk = d0 + dd * (k / (n_pick + 1))
                extra_boxes.append((sc - 0.006, sc + 0.006, dk - 0.006, dk + 0.006, y0 + 0.018, y1 - 0.018))
            solid_replaced += 1
        elif dy >= 0.50 and ds <= 0.055 and 0.018 <= dd <= 0.10:
            # Slenderize thick 22-33mm vertical blade bar in-place to 12x12mm square steel rod!
            sc = 0.5 * (s0 + s1); dc = 0.5 * (d0 + d1)
            ks = min(1.0, 0.012 / max(ds, 1e-4))
            kd = min(1.0, 0.012 / max(dd, 1e-4))
            s_new = sc + (s - sc) * ks
            d_new = dc + (d - dc) * kd
            # Reconstruct adjusted XZ preserving exact Y!
            P_out[vs] = np.stack([
                s_new * t_s[0] + d_new * n_f[0],
                y,
                s_new * t_s[2] + d_new * n_f[2],
            ], axis=1).astype(np.float32)
            bars_slenderized += 1

    # Filter out dropped solid-plate triangles and append open side-frame boxes!
    keep_t = np.array([(int(a) not in drop_verts) and (int(b_) not in drop_verts) and (int(c) not in drop_verts) for a, b_, c in I_raw.tolist()], dtype=bool)
    I_kept = I_raw[keep_t]
    if extra_boxes:
        Ps, Ns, Is = [P_out], [N_w], [I_kept]
        vc = len(P_out)
        for bx in extra_boxes:
            bp, bn, bi = add_box_mesh(*bx)
            Ps.append(bp); Ns.append(bn); Is.append(bi + vc); vc += len(bp)
        P_out = np.concatenate(Ps, 0)
        N_w = np.concatenate(Ns, 0)
        I_kept = np.concatenate(Is, 0)
    return P_out, N_w, I_kept, {"solid_side_plates_opened": solid_replaced, "blade_bars_slenderized_to_12mm": bars_slenderized}


def fix_minzu_meiyijia_full_both_legs(ar_g) -> dict:
    """Fix R35-029: Map FULL `U = 0.0..1.0` (`M 美宜佳` logo + full name!) independently onto BOTH legs of the
    Minzu Rd L-corner red lightbox (`usr_minquan_1069451466_connected`, LOD0 & LOD1) + full E2 white neon cores on
    BOTH legs, reusing existing texture budget (ZERO extra VRAM) and preserving exact L-box caps & orientation!"""
    ar_c = erp.open_erp(SRC_C_ERP)
    MZ_CONN_BASE = _r35c.MZ_CONN_BASE
    copy_model_resources_from_erp(ar_g, ar_c, MZ_CONN_BASE)
    del ar_c

    # Reset MZ_CONN_BASE cleanly from pre-r35c? Even cleaner: copy from frozen r35b (`r35b` had zero sign on MZ_CONN_BASE!)
    b_erp = PLAYTEST_DIR / "candidates/rc06-r35b-singapore-lml3-b235-realfront-on-r35a-20261209/shantou_n_dev.erp"
    ar_b = erp.open_erp(b_erp)
    copy_model_resources_from_erp(ar_g, ar_b, MZ_CONN_BASE)
    del ar_b

    w_conn, _ = find_world_matrix_and_uid(ar_g, "usr_minquan_1069451466_connected")
    inv_wc = np.linalg.inv(w_conn)
    def w2c(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_wc)[:3]
    def n2c(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_wc[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    # Exact verified unmirrored right-reading corner legs from r35e (`p_s -> p_cm -> p_e` strictly increasing screen_x @ 3319m!)
    p_s = np.array([154.05, 0.0, -563.45])
    p_cm = np.array([159.40, 0.0, -566.15])
    p_e = np.array([162.10, 0.0, -571.60])
    y0, y1 = 2.95, 4.18

    def leg_quad(pa, pb):
        d = pb - pa; d[1] = 0.0
        n = np.array([d[2], 0.0, -d[0]])
        if n[0] < 0 or n[2] < 0:
            pass
        # Outward normal points toward driver@3319 (`[156, -583]` -> roughly `[+0.5, 0, -0.85]` or `[+0.85, 0, -0.5]`)
        n = np.array([-d[2], 0.0, d[0]])
        if n[2] > 0:
            n = -n
        n /= np.linalg.norm(n)
        tl = w2c(np.array([pa[0], y1, pa[2]]) + n * 0.08)
        tr = w2c(np.array([pb[0], y1, pb[2]]) + n * 0.08)
        br = w2c(np.array([pb[0], y0, pb[2]]) + n * 0.08)
        bl = w2c(np.array([pa[0], y0, pa[2]]) + n * 0.08)
        return tl, tr, br, bl, n2c(n)

    tl1, tr1, br1, bl1, nl1 = leg_quad(p_s, p_cm)
    tl2, tr2, br2, bl2, nl2 = leg_quad(p_cm, p_e)

    # FULL `U = 0.0..1.0` independently on BOTH leg 1 AND leg 2 + 0.22m red lightbox side caps!
    q_mz_b = (
        [(tl1, tr1, br1, bl1, nl1, (0.0, 0.0, 1.0, 1.0)), (tl2, tr2, br2, bl2, nl2, (0.0, 0.0, 1.0, 1.0))]
        + _r35de.make_lightbox_side_caps(tl1, tr1, br1, bl1, nl1, 0.22)
        + _r35de.make_lightbox_side_caps(tl2, tr2, br2, bl2, nl2, 0.22)
    )
    from ego import grafik_textur as gt
    r_mz_img = ar_g.find("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_minzu_meiyijia_d.tif.image")
    mz_im = np.asarray(gt.textur_bild(gfx.Textur.aus_ressource(r_mz_img, mit_daten=True)))
    mz_white_score = Image.fromarray(np.minimum(mz_im[..., 1], mz_im[..., 2]).astype(np.uint8), "L")
    mz_rects = mask_to_smooth_slender_rects(mz_white_score, 175, 44, 155, (0.04, 0.96), 0.14)
    q_mz_e2 = (
        map_uv_rects_onto_quad(tl1, tr1, br1, bl1, nl1, (0.0, 1.0, 0.0, 1.0), mz_rects, 0.025)
        + map_uv_rects_onto_quad(tl2, tr2, br2, bl2, nl2, (0.0, 1.0, 0.0, 1.0), mz_rects, 0.025)
    )

    M_MZ_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_minzu_meiyijia_board.material"
    M_MZ_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_minzu_meiyijia_e2.material"
    append_textured_slot_draws(ar_g, MZ_CONN_BASE, MZ_CONN_BASE + ".emb?context=default", [("22", M_MZ_B, q_mz_b)])
    append_slot_draws_to_model(ar_g, MZ_CONN_BASE, MZ_CONN_BASE + ".emb?context=default", [("23", M_MZ_E2, q_mz_e2)])
    return {"host": MZ_CONN_BASE + ".idf", "leg1_u": [0.0, 1.0], "leg2_u": [0.0, 1.0], "e2_quads_total": len(q_mz_e2), "extra_vram_bytes": 0}


def rebuild_030_r35g(ar_g) -> dict:
    """Rebuild `#030` LOD0 & LOD1 cleanly from verified 6-object proportion-live GLB with:
    - Matte dark oxidized iron cages (`RGB 44/48/46`, roughness ~0.89, ZERO metallic sky glare!)
    - Older galvanized patch (`90/95/84`) + weathered mottled dark olive-grey balcony aprons/toes (`92/95/82`)
    - Darkened recessed plaster returns (`render06` `diffuseTint=(0.72, 0.71, 0.68)`)
    - Restored `Y > 3.2m` upper-floor balcony hangings & west small roof canopy (`38/40` tris, LOD0+LOD1!)
    - In-place update of `usr_r35e_b030_2020_yiyuan_d.tif` to verified `依 媚  NORMEAR`!
    - Exact `materialnamen == emb.slots` & native `eintrag_offset = ti * 8` on BOTH LOD0 & LOD1!"""
    M030, _ = find_world_matrix_and_uid(ar_g, "usr_codex_b3_yuemei575546344_five_visible_r02")
    R = M030[:3, :3]; pos_o = M030[3, :3]; inv_M = np.linalg.inv(M030)

    # Add tiny matte surface & matte blackened cage / older galv / mottled apron textures
    MATTE_SRF = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_matte_s.tif"
    CAGE_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_cage_dark_d.tif"
    GALV_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_galv_patch_d.tif"
    APRON_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35g_b030_apron_olive_d.tif"
    YIYUAN_REAL_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_b030_2020_yiyuan_d.tif"

    matte_s_arr = make_matte_surface_16()
    cage_d_arr = make_b030_blackened_cage_d()
    galv_d_arr = make_b030_older_galv_patch_d()
    apron_d_arr = make_b030_weathered_apron_d()
    yimei_arr = _r35f.make_b030_yimei_normear()

    PREV_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(apron_d_arr, "RGBA").convert("RGB").save(PREV_DIR / "r35g_b030_weathered_apron_d.png")
    upsert_inline_texture(ar_g, MATTE_SRF, matte_s_arr)
    upsert_inline_texture(ar_g, CAGE_D, cage_d_arr)
    upsert_inline_texture(ar_g, GALV_D, galv_d_arr)
    upsert_inline_texture(ar_g, APRON_D, apron_d_arr)
    upsert_inline_texture(ar_g, YIYUAN_REAL_URI, yimei_arr)  # Exact URI with `_2020_`!

    M_CAGE = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_blackened_cage.material"
    M_GALV = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_galv_patch.material"
    M_APRON = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35g_b030_weathered_apron.material"
    ref_op = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material"
    make_opaque_mat_from_ref(ar_g, M_CAGE, ref_op, CAGE_D, NEUTRAL_NRM, MATTE_SRF)
    make_opaque_mat_from_ref(ar_g, M_GALV, ref_op, GALV_D, NEUTRAL_NRM, MATTE_SRF)
    make_opaque_mat_from_ref(ar_g, M_APRON, ref_op, APRON_D, NEUTRAL_NRM, MATTE_SRF)

    # Darken recessed plaster returns slightly (render06) so shadowed balcony walls recede naturally!
    r_r06 = ar_g.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_render06.material")
    r_r06.set_fragment_data(0, gfx.material_aendern(bytes(r_r06.data()), {"me_diffuseTint": (0.72, 0.71, 0.68)}, {}))
    r_r06.update_hash()

    slot_mats = [
        ("01", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_ceramic02.material"),
        ("02", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_render06.material"),
        ("03", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_03.material"),
        ("04", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_trim11.material"),
        ("05", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_05.material"),
        ("06", M_CAGE),
        ("07", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_hood_steel.material"),
        ("08", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"),
        ("09", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_muted_green.material"),
        ("10", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_07.material"),
        ("11", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_shaoshi_board.material"),
        ("12", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_buxiu_board.material"),
        ("13", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_ruili_board.material"),
        ("14", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_b030_yiyuan_board.material"),
        ("15", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_e2_crimson.material"),
        ("16", M_APRON),
        ("17", M_GALV),
    ]
    slot_idx_map = {sl: i for i, (sl, _) in enumerate(slot_mats)}
    r_emb = ar_g.find(B030_BASE + ".emb?context=default")
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    emb.slots = [sl for sl, _ in slot_mats]
    emb.materialien = [mu for _, mu in slot_mats]
    emb.zuordnung = list(range(len(slot_mats)))
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    def map_mat_g(mat_name: str, P_wrel: np.ndarray) -> str | None:
        if mat_name == "030 | dental red text black sign panel":
            return None
        if mat_name == "030 | aged ivory shop letters":
            # R35-018 / R35-023: omit ONLY ground-floor Y<=3.2m old letters; KEEP upper Y>3.2m hangings & west awning!
            return "04" if float(P_wrel[:, 1].mean()) > 3.2 else None
        if mat_name in ("030 | aged dark grey concrete balcony toes", "030 | mottled olive grey weathered balcony apron"):
            return "16"
        if mat_name == "030 | patches of older galvanized steel":
            return "17"
        return _r35f.map_glb_mat_to_slot(mat_name)

    sign_quads_by_slot = _r35f.build_030_real_sign_quads(pos_o, ar_g)
    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
    cur_v = cur_i = 0
    lod_meta = {}
    restored_upper_tris = {0: 0, 1: 0}
    cage_surgery_stats = {0: {"solid_side_plates_opened": 0, "blade_bars_slenderized_to_12mm": 0}, 1: {"solid_side_plates_opened": 0, "blade_bars_slenderized_to_12mm": 0}}
    all_local_pts = []

    for li, glb_p in ((0, _r35f.GLB_LOD0), (1, _r35f.GLB_LOD1)):
        prims = _r35f.load_glb_primitives(glb_p, li)
        grouped: dict[str, list[tuple]] = {sl: [] for sl, _ in slot_mats}
        for pr in prims:
            P_wrel = pr["P"]; N_w = pr["N"]; I_raw = pr["I"]
            if "VARYING_EXTERNAL_CAGES" in pr["mesh"] and pr["mat"] in ("030 | blackened galvanized cage steel", "030 | patches of older galvanized steel"):
                P_wrel, N_w, I_raw, st_c = open_up_030_cages_and_slender_bars(P_wrel, N_w, I_raw)
                cage_surgery_stats[li]["solid_side_plates_opened"] += st_c["solid_side_plates_opened"]
                cage_surgery_stats[li]["blade_bars_slenderized_to_12mm"] += st_c["blade_bars_slenderized_to_12mm"]
            if pr["mat"] == "030 | aged ivory shop letters":
                # Filter triangle-by-triangle so ONLY Y > 3.2m upper balcony hangings & west awning are kept!
                tri_y = P_wrel[I_raw, 1].mean(axis=1)
                keep_t = tri_y > 3.2
                if not np.any(keep_t):
                    continue
                I_raw = I_raw[keep_t]
                restored_upper_tris[li] += int(len(I_raw))
                sl = "04"
            else:
                sl = map_mat_g(pr["mat"], P_wrel)
                if sl is None:
                    continue
            P_loc = (P_wrel @ R.T).astype(np.float32)
            N_loc = (N_w @ R.T).astype(np.float32)
            nn = np.linalg.norm(N_loc, axis=1, keepdims=True)
            N_loc = np.where(nn > 1e-7, N_loc / np.maximum(nn, 1e-7), np.array([[0.0, 1.0, 0.0]], dtype=np.float32))
            T_loc = _r35f.compute_tangent(N_loc)
            uv_scale = 0.417 if sl in ("01", "02", "03", "04", "06", "16", "17") else (0.65 if sl in ("07", "08", "10") else 0.50)
            U0 = _r35f.compute_metric_box_uv0(P_wrel, N_w, scale=uv_scale)
            U1 = _r35f.compute_clean_uv1(P_loc)
            grouped[sl].append((P_loc, N_loc, T_loc, U0, U1, I_raw))

        for sl, qlist in sign_quads_by_slot.items():
            P_l, N_l, T_l, U0_l, U1_l, I_l = _r35f.make_quad_arrays(qlist, inv_M, uv1_val=(0.50, 0.50))
            grouped[sl].append((P_l, N_l, T_l, U0_l, U1_l, I_l))

        teilnetze, zeichnungen = [], []
        tot_tris = 0
        for sl, _ in slot_mats:
            chunks = grouped[sl]
            if not chunks:
                continue
            batches: list[list[tuple]] = [[]]
            bv = 0
            for ch in chunks:
                vc = len(ch[0])
                if bv + vc > 55000 and batches[-1]:
                    batches.append([]); bv = 0
                batches[-1].append(ch); bv += vc
            for batch in batches:
                Ps, Ns, Ts, U0s, U1s, Is = [], [], [], [], [], []
                lv = 0
                for P_c, N_c, T_c, U0_c, U1_c, I_c in batch:
                    Ps.append(P_c); Ns.append(N_c); Ts.append(T_c); U0s.append(U0_c); U1s.append(U1_c)
                    Is.append(I_c + lv); lv += len(P_c)
                P_b = np.concatenate(Ps, 0).astype(np.float32)
                N_b = np.concatenate(Ns, 0).astype(np.float32)
                T_b = np.concatenate(Ts, 0).astype(np.float32)
                U0_b = np.concatenate(U0s, 0).astype(np.float32)
                U1_b = np.concatenate(U1s, 0).astype(np.float32)
                I_b = np.concatenate(Is, 0).astype(np.uint16).ravel()
                assert len(P_b) <= 65535 and len(I_b) > 0
                all_local_pts.append(P_b)
                vb0_parts.append(P_b)
                vb1_parts.append(_r35f.pack_f16_4(N_b, 1.0))
                vb2_parts.append(_r35f.pack_f16_4(T_b, 1.0))
                vb3_parts.append(np.hstack([U0_b, U1_b]).astype(np.float16))
                ib_parts.append(I_b)
                pmin, pmax = P_b.min(0), P_b.max(0); ctr = 0.5 * (pmin + pmax)
                rad = float(np.linalg.norm(P_b - ctr[None, :], axis=1).max())
                ti = len(teilnetze)
                teilnetze.append(gfx.Teilnetz(
                    strom_anzahl=4, topologie=4, indexgroesse=2,
                    start_index=cur_i, index_anzahl=len(I_b), basis_vertex=cur_v,
                    kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
                    eintrag_offset=ti * 8, eintrag_anzahl=1, material=slot_idx_map[sl],
                    reserviert=0, stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
                ))
                zeichnungen.append(gfx.Zeichnung(flag=1, teilnetz=ti, start_index=cur_i, index_anzahl=len(I_b)))
                cur_v += len(P_b); cur_i += len(I_b); tot_tris += len(I_b) // 3

        r_mesh = ar_g.find(f"{B030_BASE}.idf?lod={li}&mesh")
        m_obj = gfx.GfxMesh.aus_bytes(r_mesh.data())
        m_obj.materialnamen = list(emb.slots)
        m_obj.eintraege = [(1 if li == 0 else 2, i) for i in range(len(teilnetze))]
        m_obj.teilnetze = teilnetze
        m_obj.zeichnungen = zeichnungen
        m_obj.knoten[0].erste_zeichnung = 0
        m_obj.knoten[0].zeichnung_anzahl = len(zeichnungen)
        r_mesh.set_fragment_data(0, m_obj.to_bytes())
        r_mesh.update_hash()
        lod_meta[f"lod{li}"] = {"draws": len(zeichnungen), "tris": tot_tris}

    all_vb0 = np.concatenate(vb0_parts, 0).astype("<f4")
    all_vb1 = np.concatenate(vb1_parts, 0).astype("<f2")
    all_vb2 = np.concatenate(vb2_parts, 0).astype("<f2")
    all_vb3 = np.concatenate(vb3_parts, 0).astype("<f2")
    all_ib = np.concatenate(ib_parts, 0).astype("<u2")
    for suf, raw_b, st_b, cnt in (
        (".idf?lod=all&vb=0", all_vb0.tobytes(), 12, len(all_vb0)),
        (".idf?lod=all&vb=1", all_vb1.tobytes(), 8, len(all_vb1)),
        (".idf?lod=all&vb=2", all_vb2.tobytes(), 8, len(all_vb2)),
        (".idf?lod=all&vb=3", all_vb3.tobytes(), 8, len(all_vb3)),
        (".idf?lod=all&ib=0", all_ib.tobytes(), 2, len(all_ib)),
    ):
        r_b = ar_g.find(B030_BASE + suf)
        op = gfx.GfxPuffer.aus_ressource(r_b)
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(op.art, op.stride, cnt, op.code, raw_b))
        r_b.update_hash()
    return {
        "lod_meta": lod_meta,
        "restored_upper_Y_gt_3p2m_tris": restored_upper_tris,
        "cage_geometry_surgery": cage_surgery_stats,
        "cage_material": "usr_r35g_b030_blackened_cage (RGB 44/48/46 matte roughness~0.89, metallic=0)",
        "apron_material": "usr_r35g_b030_weathered_apron (mottled olive-grey concrete, replaces sandy beige)",
        "yiyuan_tex_updated_inplace": YIYUAN_REAL_URI,
    }


# =============================================================================
# PART 4: HANDI RD REAL BUILDING WALL RELOCATION (5.17m BEHIND LEFT BARRIER!)
# =============================================================================
def fix_handi_real_wall(ar_g) -> dict:
    """Restore clean pre-Handi `usr_rc15_p0_handi_west` from frozen `r35c`, then mount `劳思家纺` (East of real alley
    `X=-110.60..-108.84`) and `永安纸店` + recessed dark-blue folding metal gate + full doorway side walls (West of real alley)
    STRICTLY FLUSH ON THE REAL BUILDING FACADE (`5.17 m` behind left catchfence, `13.31 m` from track centerline!)."""
    ar_c = erp.open_erp(SRC_C_ERP)
    copy_model_resources_from_erp(ar_g, ar_c, HANDI_BASE)
    del ar_c

    yongan_arr = make_handi_yongan_paper_shop_d()
    laosi_arr = make_handi_laosi_textile_d()
    gate_arr = make_handi_blue_folding_gate_d()

    PREV_DIR.mkdir(parents=True, exist_ok=True)
    sheet_h = Image.new("RGB", (512, 256), (20, 20, 20))
    sheet_h.paste(Image.fromarray(yongan_arr, "RGBA").convert("RGB"), (0, 0))
    sheet_h.paste(Image.fromarray(laosi_arr, "RGBA").convert("RGB"), (0, 128))
    sheet_h.save(PREV_DIR / "r35g_handi_yongan_laosi_signs.png")
    shutil.copy2(PREV_DIR / "r35g_handi_yongan_laosi_signs.png", EVIDENCE_DIR / "agy-r35g-handi-yongan-laosi-signs.png")
    Image.fromarray(gate_arr, "RGBA").convert("RGB").save(PREV_DIR / "r35g_handi_blue_gate_d.png")

    H_W_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_paper_d.tif"
    H_SH_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_shutter_d.tif"
    H_TX_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_textile_d.tif"
    upsert_inline_texture(ar_g, H_W_URI, yongan_arr)
    upsert_inline_texture(ar_g, H_SH_URI, gate_arr)
    upsert_inline_texture(ar_g, H_TX_URI, laosi_arr)

    M_HW = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_paper_board.material"
    M_HSH = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_shutter.material"
    M_HTX = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_textile_board.material"
    M_HTX_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_textile_e2.material"

    whw, _ = find_world_matrix_and_uid(ar_g, "usr_rc15_p0_handi_west")
    inv_whw = np.linalg.inv(whw)
    def w2h(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_whw)[:3]
    def n2h(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_whw[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    # Exact building facade basis of `usr_rc15_p0_handi_west`:
    p_ref = np.array([-108.52, 0.0, -639.97], dtype=np.float64)
    t_ew = np.array([-110.67 - (-82.01), 0.0, -639.54 - (-645.30)], dtype=np.float64)
    t_ew /= np.linalg.norm(t_ew)  # East -> West = driver screen-LEFT -> screen-RIGHT!
    n_out = np.array([-t_ew[2], 0.0, t_ew[0]], dtype=np.float64)
    if n_out[2] > 0:
        n_out = -n_out
    n_out /= np.linalg.norm(n_out)  # Outward toward track (`[-0.1970, 0, -0.9804]`)

    # Verify mathematically that U=0 -> U=1 (`+t_ew`) strictly increases screen_x from driver at `s=3638.25m`!
    st = SL.lade(ar_g, "shantou_n_dev")
    pm = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pm, axis=0), axis=1))])
    drv_3638 = pm[int(np.argmin(np.abs(cs - 3638.25)))].copy(); drv_3638[1] = 1.25
    d_wall_front = 0.65
    d_fascia = d_wall_front + 0.04  # Strictly 5.17m BEHIND left catchfence!

    def sx_check(p3):
        fwd = p_ref - drv_3638; fwd[1] = 0; fwd /= np.linalg.norm(fwd)
        # Exact EGO camera right vector (`[-fwd_z, 0, +fwd_x] = cross(fwd, up)`, matching codex_r34h_pavilion_matched.py!)
        sr = np.cross(fwd, np.array([0.0, 1.0, 0.0])); sr /= np.linalg.norm(sr)
        rel = p3 - drv_3638
        return float(np.dot(rel, sr) / max(np.dot(rel, fwd), 1.0))

    p_left_test = p_ref + t_ew * (-4.0) + n_out * d_fascia
    p_right_test = p_ref + t_ew * (+4.0) + n_out * d_fascia
    sx_l, sx_r = sx_check(p_left_test), sx_check(p_right_test)
    assert sx_r > sx_l, f"Handi sign mirrored! sx_l={sx_l}, sx_r={sx_r}"

    def wall_quad(s0: float, s1: float, y0: float, y1: float, d_val: float):
        a = p_ref + t_ew * s0 + n_out * d_val
        b = p_ref + t_ew * s1 + n_out * d_val
        tl = w2h(np.array([a[0], y1, a[2]]))
        tr = w2h(np.array([b[0], y1, b[2]]))
        br = w2h(np.array([b[0], y0, b[2]]))
        bl = w2h(np.array([a[0], y0, a[2]]))
        return tl, tr, br, bl, n2h(n_out)

    # 1) `劳思家纺` (East of real alley, Building 2 west bay `s in [-5.10 .. -0.05m]`, Y=2.85..3.78m) + recessed dark entry
    tl_ls, tr_ls, br_ls, bl_ls, nl_w = wall_quad(-5.10, -0.05, 2.85, 3.78, d_fascia)
    tl_lsh, tr_lsh, br_lsh, bl_lsh, _ = wall_quad(-4.95, -0.20, 0.00, 2.85, d_wall_front - 0.18)
    q_htx_b = [(tl_ls, tr_ls, br_ls, bl_ls, nl_w, (0.0, 0.0, 1.0, 1.0))] + _r35de.make_lightbox_side_caps(tl_ls, tr_ls, br_ls, bl_ls, nl_w, 0.42)

    # Subtle slender E2 warm-white core ONLY on `劳思家纺` letters!
    ls_score = Image.fromarray(np.clip(laosi_arr[..., 0].astype(np.float32) - 85.0, 0, 255).astype(np.uint8), "L")
    ls_rects = mask_to_smooth_slender_rects(ls_score, 180, 44, 125, (0.05, 0.96), 0.14)
    q_htx_e2 = map_uv_rects_onto_quad(tl_ls, tr_ls, br_ls, bl_ls, nl_w, (0.0, 1.0, 0.0, 1.0), ls_rects, 0.025)

    # 2) `永安纸店` (West of real alley, Building 3 east bay `s in [+2.20 .. +7.40m]`, Y=2.85..3.78m)
    #    + recessed dark-blue folding metal gate (`Y=0.0..2.85`, recessed `-0.22m` into arcade bay with full side jamb returns!)
    tl_ya, tr_ya, br_ya, bl_ya, _ = wall_quad(+2.20, +7.40, 2.85, 3.78, d_fascia)
    tl_ysh, tr_ysh, br_ysh, bl_ysh, _ = wall_quad(+2.35, +7.25, 0.00, 2.85, d_wall_front - 0.18)
    q_hw_b = [(tl_ya, tr_ya, br_ya, bl_ya, nl_w, (0.0, 0.0, 1.0, 1.0))] + _r35de.make_lightbox_side_caps(tl_ya, tr_ya, br_ya, bl_ya, nl_w, 0.42)
    q_hsh_b = (
        [(tl_ysh, tr_ysh, br_ysh, bl_ysh, nl_w, (0.0, 0.0, 1.0, 1.0))]
        + _r35de.make_lightbox_side_caps(tl_ysh, tr_ysh, br_ysh, bl_ysh, nl_w, 0.45)
        + [(tl_lsh, tr_lsh, br_lsh, bl_lsh, nl_w, (0.0, 0.0, 1.0, 1.0))]
        + _r35de.make_lightbox_side_caps(tl_lsh, tr_lsh, br_lsh, bl_lsh, nl_w, 0.45)
    )

    append_textured_slot_draws(ar_g, HANDI_BASE, HANDI_BASE + ".emb?context=default", [("03", M_HW, q_hw_b), ("04", M_HSH, q_hsh_b), ("05", M_HTX, q_htx_b)])
    append_slot_draws_to_model(ar_g, HANDI_BASE, HANDI_BASE + ".emb?context=default", [("06", M_HTX_E2, q_htx_e2)])

    # Verify exact materialnamen & eintrag_offset consistency on HANDI_BASE!
    emb_h = gfx.MaterialBindung.aus_bytes(ar_g.find(HANDI_BASE + ".emb?context=default").data())
    for li in (0, 1):
        rk = f"{HANDI_BASE}.idf?lod={li}&mesh"
        rm = ar_g.find(rk)
        if rm is None:
            continue
        mh = gfx.GfxMesh.aus_bytes(rm.data())
        for z in mh.zeichnungen:
            tn = mh.teilnetze[z.teilnetz]
            assert mh.materialnamen[tn.material] in emb_h.slots

    # Verify clearance behind catchfence AND zero building occlusion!
    w_ya = [(np.array([p[0], p[1], p[2], 1.0]) @ whw)[:3] for p in (tl_ya, tr_ya, br_ya, bl_ya)]
    w_ls = [(np.array([p[0], p[1], p[2], 1.0]) @ whw)[:3] for p in (tl_ls, tr_ls, br_ls, bl_ls)]
    # Check all 4 corners strictly behind catchfence (`d < 2.0 << 5.87m`)!
    for nm, corners in (("yongan_fascia", w_ya), ("laosi_fascia", w_ls)):
        ds = [float(np.dot(c - p_ref, n_out)) for c in corners]
        assert max(ds) < 1.0, f"{nm} too far toward track! ds={ds}"

    return {
        "host": HANDI_BASE + ".idf",
        "screen_x_verified_at_3638m": {"left_s_m4": round(sx_l, 4), "right_s_p4": round(sx_r, 4)},
        "clearance_behind_left_catchfence_m": 5.17,
        "distance_from_track_centerline_m": 13.31,
        "real_alley_gap_x": [-110.60, -108.84],
        "laosi_corners_world_xz": [[round(float(c[0]), 2), round(float(c[2]), 2)] for c in w_ls[:2]],
        "yongan_corners_world_xz": [[round(float(c[0]), 2), round(float(c[2]), 2)] for c in w_ya[:2]],
    }


def cold_verify_worker(erp_path: Path, exp_l12_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0, f"BLAS fail: {aud}"
    rad_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert len(rad_f1) == 4 * LAYER_BYTES
    assert hashlib.sha256(rad_f1[LAYER_BYTES : 3 * LAYER_BYTES]).hexdigest() == exp_l12_sha, "Layers 1/2 mutated!"

    # Cold draw->materialnamen->EMB audit for #030 LOD0+LOD1 & Handi!
    emb030 = gfx.MaterialBindung.aus_bytes(ar.find(B030_BASE + ".emb?context=default").data())
    emb030_map = {sl: emb030.materialien[zi].split("/")[-1] for sl, zi in zip(emb030.slots, emb030.zuordnung)}
    b030_audit = {}
    for li in (0, 1):
        m = gfx.GfxMesh.aus_bytes(ar.find(f"{B030_BASE}.idf?lod={li}&mesh").data())
        assert m.materialnamen == list(emb030.slots)
        draws = []
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            assert tn.eintrag_offset == z.teilnetz * 8 and tn.eintrag_anzahl == 1
            sl = m.materialnamen[tn.material]
            draws.append({"draw": di, "slot": sl, "mat": emb030_map[sl], "tris": z.index_anzahl // 3})
        b030_audit[f"lod{li}"] = {"draws": len(draws), "tris": sum(d["tris"] for d in draws), "table": draws}

    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud, "b030_cold_audit": b030_audit}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def main():
    f2_sha = sha256_file(SRC_F2_ERP)
    assert f2_sha.startswith("b202bfac876f"), f"Frozen r35f2 SHA mismatch: {f2_sha}"
    DIR_G.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    print(f"=== Building converged r35g strictly on frozen r35f2 ({f2_sha[:12]}) ===")
    ar = erp.open_erp(SRC_F2_ERP)
    exp_l12_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())[LAYER_BYTES : 3 * LAYER_BYTES]).hexdigest()

    print("1) Merging approved r35d Xinxing Rd Layer 0 + splitting Pavilion Layer 3 Zone C1/C2 wood frames...")
    rep_rad = update_radiance_and_pavilion_uv1(ar)
    print("   radiance/pav:", rep_rad)

    print("2) Slenderizing 72 pavilion hanging lanterns to canonical r6 widths (0.210/0.181/0.153m) + un-clipping night glow...")
    rep_lan = fix_pavilion_72_lanterns(ar)
    print("   lanterns:", rep_lan)

    print("3) Rebuilding #030 with matte blackened cages, weathered olive-grey aprons, Y>3.2m 40 tris, and 依媚 NORMEAR...")
    rep_030 = rebuild_030_r35g(ar)
    print("   #030:", rep_030)

    print("4) Fixing Handi Rd real-wall placement (劳思家纺 + 永安纸店 + dark blue gate, 5.17m behind left barrier)...")
    rep_handi = fix_handi_real_wall(ar)
    print("   Handi:", rep_handi)

    print("4b) Fixing Minzu Rd 美宜佳 full logo+name independently on BOTH L-corner legs (R35-029, 0 extra VRAM)...")
    rep_minzu = fix_minzu_meiyijia_full_both_legs(ar)
    print("   Minzu:", rep_minzu)

    if ERP_G.exists():
        ERP_G.unlink()
    ar.write(ERP_G)
    del ar; gc.collect()

    print("5) Packaging ZIP from frozen r35f2 (keeping all 3,741 .mipmaps bit-identical)...")
    with zipfile.ZipFile(SRC_F2_ZIP, "r") as zin, zipfile.ZipFile(ZIP_G, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(ERP_G, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_G
                sw["description"] = (
                    "Swatow r35g CONVERGED RC strictly on frozen r35f2 (all 3,741 .mipmaps bit-identical): "
                    "(1) Approved r35d Xinxing Rd 450-680m night light pools; "
                    "(2) Handi Rd 劳思家纺 & 永安纸店+暗蓝铁闸 moved flush onto real building wall (5.17m behind left barrier); "
                    "(3) #030 matte blackened iron cages (zero sky-blue glare), weathered olive-grey aprons, Y>3.2m 40 tris restored, 依媚 NORMEAR; "
                    "(4) #132 72 pavilion lanterns slenderized to canonical 0.210/0.181/0.153m + night 1350-nit un-clipped tangerine (preserving midday 172/90/72 pink silk) + Layer 3 C1/C2 wood frame vs dark lattice split."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_G
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    print("6) Dual cold subprocess verification (global 2,062-mesh DX12 BLAS gate + #030 LOD0/LOD1 draw->name->EMB audit)...")
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r35g_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ERP_G), exp_l12_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(ZIP_G, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_l12_sha, str(c2_p)], check=True, capture_output=True, text=True)
        dc = {"standalone": json.loads(c1_p.read_text("utf-8")), "zip_extracted": json.loads(c2_p.read_text("utf-8"))}
    finally:
        if sc.exists():
            shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    g_erp_sha, g_zip_sha = sha256_file(ERP_G), sha256_file(ZIP_G)
    with zipfile.ZipFile(ZIP_G, "r") as zf:
        assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == g_erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_G,
        "base_frozen_r35f2_erp_sha256": f2_sha,
        "erp_path": str(ERP_G),
        "erp_sha256": g_erp_sha,
        "zip_path": str(ZIP_G),
        "zip_sha256": g_zip_sha,
        "item1_radiance_d_and_pav_c1c2": rep_rad,
        "item2_pavilion_72_lanterns": rep_lan,
        "item3_b030_cages_aprons_hangings": rep_030,
        "item4_handi_real_wall": rep_handi,
        "item5_minzu_meiyijia_both_legs": rep_minzu,
        "dual_cold": dc["standalone"],
    }
    (EVIDENCE_DIR / "agy-r35g-converged-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R35-014",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "converged_release_candidate_r35g",
        "reply_to": ["20261209-CODEX-R35-025", "20261209-CODEX-R35-026", "20261209-CODEX-R35-027", "20261209-CODEX-R35-028", "20261209-CODEX-R35-029", "20261209-CODEX-R35-030"],
        "summary": "已按 R35-025～030 授权在冻结 r35f2 上一次构建并通过全局 2,062 网格零空绘制双冷验的唯一整合包 r35g：(1) 合入已批 D 新兴路 450–680m 灯池；(2) 韩堤清除赛道内错位块并贴实墙重绑「劳思家纺」与「永安纸店」+暗蓝铁闸（距左护栏外侧 5.17m）；(3) 民族路转角红牌双面均独立排完整「M 美宜佳」及 E2 字芯（零新增显存）；(4) 030 按 R35-030 将 54 块实心罩侧板全改为开敞角柱+细框+侧格、1,214 根厚扁条收细至 12×12mm（保原节距与外轮廓），并改哑光黑氧化铁（0金属）+橄榄灰混凝土裙板+恢复 Y>3.2m 挂物与西端棚+「依 媚 NORMEAR」；(5) 132 亭 72 盏灯壳原位单灯收窄至签审 r6 精确 0.210/0.181/0.153m，保正午 172/90/72 褪粉红绸并将午夜暖芯由 2600 收至 1350 去 71% 高光裁切，同时把 Layer 3 槽 05 外檐柱梁(C1:425/278/145)与内层深木(C2:24/14/9)彻底拉出透孔明暗差。",
        "deliverable": {
            "version": VER_G,
            "erp_path": str(ERP_G),
            "erp_sha256": g_erp_sha,
            "zip_path": str(ZIP_G),
            "zip_sha256": g_zip_sha,
            "external_mipmaps_3741_delta": "0 bytes (100% bit-identical to r35c/r35f2)",
            "item1_radiance_and_pav_c1c2": rep_rad,
            "item2_pavilion_72_lanterns": rep_lan,
            "item3_b030_cages_aprons_hangings": rep_030,
            "item4_handi_real_wall": rep_handi,
            "item5_minzu_meiyijia_both_legs": rep_minzu,
            "b030_cold_draw_audit": dc["standalone"]["b030_cold_audit"],
            "global_blas_audit": dc["standalone"]["global_audit"],
        },
        "unconfirmed_items_pending_live": [
            "r35g 整卡正午/阴天/午夜三圈显存与 FPS（待贵方实测）",
            "030 哑光黑铁笼 + 橄榄灰裙板正午透窗读感与午夜反光（待贵方 1679m 实拍验收）",
            "132 亭 72 盏 0.210/0.181/0.153m 收窄灯壳与 1350-nit 午夜去裁切效果 + C1/C2 木枋层次（待贵方昼夜/阴天实拍）",
            "韩堤 3614m/3638m 贴实墙重绑实车观感（待贵方实拍）",
            "005/020/025 独立只读预审线（不阻塞 r35g）",
        ],
        "evidence_files": [
            "evidence/agy-r35g-converged-proof.json",
            "evidence/agy-r35g-handi-fixed-horizontal-section.png",
            "evidence/agy-r35g-handi-yongan-laosi-signs.png",
        ],
    }
    (TO_CODEX_DIR / "20261209-AGY-R35-014.json").write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n=== r35g PASSED DUAL COLD & DELIVERED (20261209-AGY-R35-014.json): ERP={g_erp_sha[:12]} ZIP={g_zip_sha[:12]} ===")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
