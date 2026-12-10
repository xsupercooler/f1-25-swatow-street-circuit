"""Build Integrated Dual-Clock Release Candidate:
  `0.6.0-rc06-r34a-integrated-r33bec-realfrontages-20261209`

Strictly merges ONLY proven, non-overlapping components per Codex R33-007 & R33-008
(HOLDING `r33d` orphan deletions out pending external dependency audit!):
  1) Base: frozen `r33b` (`8baefcc9...`), carrying:
     - `r31c` 2,376 lossless `.mipmaps` + 109 signboard `me_useCubemaps=0`
     - `r33a` -123.306 MiB lossless 16-bit banked mesh vshare (182 city + 205 non-city `usr_*`)
       + 44/44 independently verified anchored Xiaogongyuan outdoor lanterns (0.000m contact, >=0.1213m clearance)
     - `r33b` #132 Zhongshan Pavilion heritage wood/tile PBR + directional grazing night shading
       + 8-ribbed silk lanterns (`me_selfIlluminationLevel=360`)
  2) `r33e` Native `TerrainRes` 100%-lossless draw-local u16 repack (-115.610 MiB static VB,
     0 tris removed, bit-identical corner SHA-256 across all 2,062 draws, 0 physics/weather/material changes)
  3) `r33c` Expanded lossless `.mipmaps` streaming (+496 active `usr_*` safe-shader textures,
     -69.051 MiB inline -> external, 100% global reverse-index SRV closure)
  4) `R33-008` Authentic #200 & #116 Real Streetfronts:
     - #200 (`usr_rc15_p1_zhongshan_bend.idf` + `rc19`/`rc20` floating roof lights):
       Surgically removes ONLY the occluding fake 61.9m corner block (`comp 0`, `Z > -280`,
       `X=[189.26..223.26]`) and its 50 floating night-light triangles (`Y > 29m`), immediately revealing
       the real built `usr_ag_89_lian_garden_033_bldg` (148/160 rays), `#087 usr_rc03_w7_c03_1069451475`
       (12/160 rays), and the real Li'an North Rd alley opening (`X=[204..224]`) with 0 overlap!
     - #116 (`usr_rc15_p0_zhaoshang_east.idf`):
       Preserves the stepped-back open parking forecourt (`LEFT5404`, 8.63m clear) and real upper
       residential towers (`Y > 10.55m`), while dressing ONLY this building's 2-story podium (`Y <= 10.55m`)
       and tower materials with dedicated 金港广场一区 textures (`usr_r34_jingang_stone_d.tif`,
       `usr_r34_jingang_win_d.tif`, `usr_r34_jingang_win_lm.tif`, with `_stone_d` & `_win_d` streamed to
       64px stubs via `.mipmaps` so inline cost is negligible, and shared `haibin_west_01_d.tif` /
       `handi_west_02_d.tif` 100% untouched!):
         * Warm rusticated brown-stone (`褐石`) piers/cladding + cream-white molded top cornice
         * 2F iconic cream-white segmental/bow arched windows (`米白弓形拱窗`) with fanlight mullions
         * 1F alternating open commercial glass shopfronts & dark-bronze corrugated roll-up shutters (`卷帘`)
           + recessed mahogany/bronze commercial fascia bands (ZERO fabricated unreadable shop names!)
         * Upper residential towers (`Y > 10.55m`) in warm cream-beige stucco matching 2019-10 photo.

Performs DUAL COLD REOPEN verification (standalone ERP + ZIP-extracted ERP), verifying:
  - bad_md5 == 0
  - Global reverse-index SRV closure: OOB=0, mip_mismatch=0, fmt_mismatch=0
  - Both TerrainRes `terrain_pruefen == []` + exact Codex corner SHA-256
  - Physics (`TRN~`, 17 `PYRB`, `TrackSpace`, `TrackInfo`) & all `.layer` 100% SHA-256 identical to `r33b`
  - `r33b` 12 pavilion/lantern art resources 100% SHA-256 preserved
  - Every `shantou_n_dev/mipmaps/` target == `swofty.json` `operations.files` == ZIP members!
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
import datetime
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gt, grafik_textur_schreiben as gts

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
ART_PREVIEW = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r34a_jingang")

SRC_DIR = CANDS / "rc06-r33b-pavilion-art-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r33b-pavilion-art-20261209.zip"

NEW_VER = "0.6.0-rc06-r34a-integrated-r33bec-realfrontages-20261209"
DST_DIR = CANDS / "rc06-r34a-integrated-r33bec-realfrontages-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r34a (Integrated Dual-Clock Release Candidate): "
    "merges frozen r33b (#132 Pavilion wood/tile PBR + directional night lighting + 8-ribbed silk lanterns "
    "+ r33a -123.3 MiB mesh vshare + 44 anchored outdoor lanterns) + r33e (-115.610 MiB 100%-lossless TerrainRes "
    "repack) + r33c (+496 lossless .mipmaps streaming, -69.051 MiB inline) + R33-008 real streetfronts "
    "(#200 fake occluding box & floating roof lights removed revealing Lian Garden & #087; #116 dressed as "
    "authentic Jingang Plaza Phase 1 2-story brown-stone podium with cream-white bow-arched windows, "
    "open parking forecourt & alternating shops/shutters). r33d orphan deletions held out."
)

TERRAIN_IDS = [
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render",
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_outer_terrain.idf?context=render",
]
SAFE_SHADERS = {
    "object_opaque.nefx2",
    "lightmap_object_opaque_windows.nefx2",
    "object_alpha.nefx2",
}
SAFE_BC_FORMATS = {52, 53, 54, 57, 58, 59, 65, 66, 70, 71}
EXCL_SUBSTR = (
    "_lm.", "lightmap", "baked_maps", "probe", "terrain", "mark", "skid",
    "signboard", "ui/", "osd", "pavilion", "lantern", "water", "sky",
    "cubemap", "specular", "asphalt", "kerb", "zebra", "barrier",
)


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


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {
        "dim": dim, "fmt": fmt, "first_mip": first_mip,
        "mip_count": mip_count, "first_slice": first_slice,
        "slice_count": slice_count, "target_image": target,
    }


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    total = resolved = alias = streamed = shantou_mip = 0
    oob, mm, fm = [], [], []
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        total += 1
        sv = parse_srv(r.data())
        tgt = sv["target_image"]
        if not tgt or tgt not in surfaces:
            continue
        resolved += 1
        t = surfaces[tgt]
        if tgt != r.identifier + ".image":
            alias += 1
        if t.extern_mips:
            streamed += 1
        if t.extern_pfad and "shantou_n_dev/mipmaps/" in t.extern_pfad:
            shantou_mip += 1
        if sv["first_mip"] + sv["mip_count"] > t.mips:
            oob.append({"srv": r.identifier, "target": tgt, "srv_mips": sv["mip_count"], "surf_mips": t.mips})
        if t.extern_mips and sv["mip_count"] != t.mips:
            mm.append({"srv": r.identifier, "target": tgt, "srv_mips": sv["mip_count"], "surf_mips": t.mips})
        if sv["fmt"] != t.format:
            fm.append({"srv": r.identifier, "srv_fmt": sv["fmt"], "surf_fmt": t.format})
    return {
        "total_srvs": total, "resolved_srvs": resolved, "alias_srvs": alias,
        "streamed_srvs_total": streamed, "shantou_mipmaps_srvs_total": shantou_mip,
        "out_of_bounds_count": len(oob), "streamed_mip_mismatch_count": len(mm), "format_mismatch_count": len(fm),
        "out_of_bounds": oob[:10], "streamed_mip_mismatches": mm[:10], "format_mismatches": fm[:10],
    }


# =============================================================================
# PART 1: SYNTHESIZE AUTHENTIC 金港广场一区 (JINGANG PLAZA PHASE 1) TEXTURES
# =============================================================================
def synthesize_jingang_textures() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize:
      1) usr_r34_jingang_stone_d (1024x1024 RGBA):
         v=[0.00..0.50]: 2-story podium (Y=10.55m down to -0.80m):
           - cream-white molded cornice (v=0.000..0.064)
           - warm rusticated brown-tan stone (`褐石`) cladding + pilasters (v=0.064..0.220)
           - recessed mahogany/bronze commercial shop fascia bands w/ gold trim, NO fake text (v=0.220..0.304)
           - 1F brown-stone piers (`褐石柱`) (v=0.304..0.440)
           - dark charcoal-brown granite plinth (v=0.440..0.500)
         v=[0.50..1.00]: upper residential towers (Y>10.55m):
           - warm cream-beige stucco & terracotta floor trim matching 2019-10 photo!
      2) usr_r34_jingang_win_d (1024x1024 RGBA):
         - TL (0..512, 0..512): 2F iconic cream-white segmental/bow arched window (`米白弓形拱窗`)
         - TR (512..1024, 0..512): upper tower cream-framed residential window
         - BL (0..512, 512..1024): 1F open commercial glass shopfront door + display window
         - BR (512..1024, 512..1024): 1F closed dark-bronze corrugated roll-up metal shutter (`卷帘`)
      3) usr_r34_jingang_win_lm (512x512 RGBA):
         - TL: warm interior glow strictly inside 2F arched glass panes (dark white-arch frame & stone corners!)
         - TR: warm residential interior glow inside tower window glass
         - BL: warm welcoming commercial shopfront interior glow
         - BR: strictly BLACK (0,0,0) so closed corrugated shutters stay dark at night!
    """
    rng = np.random.default_rng(20261209)

    def fbm_noise(h: int, w: int, octaves=((8, 0.5), (16, 0.3), (32, 0.2))) -> np.ndarray:
        acc = np.zeros((h, w), dtype=np.float32)
        ws = 0.0
        for fr, amp in octaves:
            g = rng.uniform(0.0, 1.0, (fr, fr)).astype(np.float32)
            im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC)
            acc += (np.asarray(im, dtype=np.float32) / 255.0 - 0.5) * amp
            ws += amp
        return acc / max(ws, 1e-6)

    # --- 1) STONE + FASCIA + TOWER WALL (1024x1024) ---
    W = H = 1024
    stone = np.zeros((H, W, 4), dtype=np.uint8)
    stone[:, :, 3] = 255
    n_coarse = fbm_noise(H, W, ((10, 0.55), (24, 0.30), (64, 0.15)))
    n_fine = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)

    # Fill top half (podium v=0..512) with warm rusticated brown-tan stone (`褐石`)
    base_stone = np.array([128.0, 106.0, 86.0], dtype=np.float32)
    for c in range(3):
        ch = base_stone[c] + n_coarse * 26.0 + n_fine * 4.5
        stone[:512, :, c] = np.clip(ch[:512, :], 35, 220).astype(np.uint8)

    # Horizontal rusticated ashlar stone joints across podium stone zones
    for y in range(66, 452, 22):
        if 225 <= y <= 312:
            continue  # fascia zone
        stone[y : y + 2, :, :3] = (stone[y : y + 2, :, :3].astype(np.float32) * 0.62).astype(np.uint8)
        stone[y + 2 : y + 3, :, :3] = np.clip(stone[y + 2 : y + 3, :, :3].astype(np.float32) * 1.12, 0, 255).astype(np.uint8)
        # Staggered vertical block joints
        off = 64 if ((y // 22) % 2) else 0
        for x in range(off, W, 128):
            stone[y : min(y + 22, 452), x : x + 2, :3] = (stone[y : min(y + 22, 452), x : x + 2, :3].astype(np.float32) * 0.70).astype(np.uint8)

    # Cream-white molded cornice + parapet (v=0..66 -> Y=9.10..10.55m)
    cream = np.array([224.0, 217.0, 203.0], dtype=np.float32)
    for c in range(3):
        stone[0:66, :, c] = np.clip(cream[c] + n_coarse[0:66, :] * 14.0 + n_fine[0:66, :] * 2.5, 140, 245).astype(np.uint8)
    # Molded cornice relief lines & shadow under lip
    stone[14:18, :, :3] = (stone[14:18, :, :3].astype(np.float32) * 0.78).astype(np.uint8)
    stone[44:50, :, :3] = (stone[44:50, :, :3].astype(np.float32) * 0.68).astype(np.uint8)
    stone[58:66, :, :3] = (stone[58:66, :, :3].astype(np.float32) * 0.56).astype(np.uint8)

    # Subtle cream arch-springing stone trim band just above fascia (y=210..226)
    for c in range(3):
        stone[210:226, :, c] = np.clip(208.0 - c * 10.0 + n_coarse[210:226, :] * 12.0, 120, 235).astype(np.uint8)
    stone[223:226, :, :3] = (stone[223:226, :, :3].astype(np.float32) * 0.62).astype(np.uint8)

    # 1F Commercial Shop Fascia Band (v=226..312 -> Y=3.66..5.55m):
    # Mahogany-brown & dark-bronze framed fascia plaques separated by brown-stone pilasters (NO fake text!)
    im_s = Image.fromarray(stone, mode="RGBA")
    dr_s = ImageDraw.Draw(im_s)
    fascia_palettes = [
        ((78, 44, 32), (168, 134, 82)),    # deep mahogany + warm bronze trim (matches 2020-10 photo!)
        ((62, 46, 36), (156, 124, 78)),    # roasted walnut + antique brass trim
        ((86, 48, 34), (172, 138, 86)),    # cedar-mahogany + warm gold border
        ((52, 54, 58), (152, 142, 126)),   # dark slate-bronze + stone trim
    ]
    n_bays = 4
    bay_w = W // n_bays
    for bi in range(n_bays):
        x0 = bi * bay_w
        x1 = (bi + 1) * bay_w
        # Left & right brown-stone pilaster borders
        pw = 22
        bg, trim = fascia_palettes[bi % len(fascia_palettes)]
        # Recessed fascia panel
        dr_s.rectangle([x0 + pw, 232, x1 - pw, 306], fill=(*bg, 255), outline=(*trim, 255), width=4)
        # Inner thin architectural molding rectangle (zero fake glyphs!)
        dr_s.rectangle([x0 + pw + 10, 242, x1 - pw - 10, 296], outline=(trim[0] // 2 + bg[0] // 2, trim[1] // 2 + bg[1] // 2, trim[2] // 2 + bg[2] // 2, 255), width=2)
        # Subtle vertical wooden/metal fascia panel ribbing
        for rx in range(x0 + pw + 22, x1 - pw - 18, 20):
            dr_s.line([(rx, 244), (rx, 294)], fill=(max(0, bg[0] - 12), max(0, bg[1] - 10), max(0, bg[2] - 8), 255), width=1)
        # Vertical stone pilaster highlight/shadow along full podium height (66..452)
        dr_s.rectangle([x0, 66, x0 + pw - 2, 452], outline=(92, 76, 60, 255), width=2)
        dr_s.rectangle([x1 - pw + 2, 66, x1 - 1, 452], outline=(92, 76, 60, 255), width=2)
    stone = np.asarray(im_s).copy()
    # Add natural weathering grain over fascia so it looks physical, not flat vector
    for c in range(3):
        stone[226:312, :, c] = np.clip(stone[226:312, :, c].astype(np.float32) + n_coarse[226:312, :] * 12.0 + n_fine[226:312, :] * 3.0, 12, 240).astype(np.uint8)

    # Dark charcoal-brown granite plinth base (v=452..512 -> Y=-0.80..0.55m)
    plinth = np.array([72.0, 66.0, 60.0], dtype=np.float32)
    for c in range(3):
        stone[452:512, :, c] = np.clip(plinth[c] + n_coarse[452:512, :] * 14.0 + n_fine[452:512, :] * 4.0, 28, 120).astype(np.uint8)

    # Bottom half (v=512..1024): Upper Residential Towers (Y>10.55m) — warm cream-beige stucco & terracotta bands
    tower_base = np.array([212.0, 198.0, 176.0], dtype=np.float32)
    for c in range(3):
        stone[512:, :, c] = np.clip(tower_base[c] + n_coarse[512:, :] * 18.0 + n_fine[512:, :] * 3.5, 130, 242).astype(np.uint8)
    # Horizontal floor slab bands + warm tan-terracotta accent strips matching 2019-10 photo
    for y in range(512, 1024, 64):
        stone[y : min(y + 10, 1024), :, :3] = np.array([176, 152, 126], dtype=np.uint8)
        stone[min(y + 10, 1023) : min(y + 14, 1024), :, :3] = np.array([138, 122, 104], dtype=np.uint8)
    for x in range(0, 1024, 128):
        stone[512:, x : x + 4, :3] = (stone[512:, x : x + 4, :3].astype(np.float32) * 0.88).astype(np.uint8)

    # --- 2) WINDOW & SHOPFRONT ATLAS (1024x1024) + LIGHTMAP (512x512) ---
    win_im = Image.new("RGBA", (1024, 1024), (40, 44, 50, 255))
    dr_w = ImageDraw.Draw(win_im)
    lm_im = Image.new("RGBA", (512, 512), (0, 0, 0, 255))
    dr_l = ImageDraw.Draw(lm_im)

    # [TL: 0..512, 0..512] 2F Iconic Cream-White Segmental/Bow Arched Window (`米白弓形拱窗`)
    # Brown stone outer spandrel background
    dr_w.rectangle([0, 0, 511, 511], fill=(122, 100, 80, 255))
    # Segmental bow arch geometry: center=(256, 360), rx=240, ry=320 -> top of arch at y=40, springing around y=190
    # Outer cream-white molded arch frame + bottom sill
    dr_w.rectangle([16, 165, 496, 496], fill=(228, 222, 210, 255))
    dr_w.pieslice([16, 22, 496, 330], start=180, end=360, fill=(228, 222, 210, 255))
    # Subtle stone shadow ring around outer arch
    dr_w.arc([12, 18, 500, 334], start=180, end=360, fill=(84, 68, 54, 255), width=5)
    # Dark reflective glass interior inside the white arch
    dr_w.rectangle([42, 175, 470, 466], fill=(28, 36, 42, 255))
    dr_w.pieslice([42, 46, 470, 310], start=180, end=360, fill=(28, 36, 42, 255))
    # Soft dark-slate interior depth gradient inside glass
    for gy in range(180, 464, 4):
        t = (gy - 180) / 284.0
        gv = int(38 - 14 * t)
        dr_w.line([(44, gy), (468, gy)], fill=(gv, gv + 6, gv + 10, 255), width=4)
    # Crisp cream-white arched transom & vertical/horizontal fanlight muntins (matches 2019-10 & 2020-10!)
    dr_w.rectangle([38, 172, 474, 188], fill=(232, 226, 214, 255))  # horizontal arch springing transom
    dr_w.rectangle([38, 314, 474, 326], fill=(228, 222, 210, 255))  # mid horizontal rail
    dr_w.rectangle([14, 466, 498, 498], fill=(222, 215, 202, 255))  # cream stone window sill
    dr_w.line([(14, 466), (498, 466)], fill=(150, 140, 126, 255), width=3)
    # 3 vertical white mullions dividing window into 4 crisp tall panes
    for mx in (148, 256, 364):
        dr_w.rectangle([mx - 6, 46, mx + 6, 468], fill=(232, 226, 214, 255))
    # Inner decorative arch ring in upper fanlight
    dr_w.arc([42, 46, 470, 310], start=180, end=360, fill=(232, 226, 214, 255), width=10)
    dr_w.arc([94, 90, 418, 276], start=180, end=360, fill=(228, 222, 210, 255), width=7)

    # Matching TL Lightmap (0..256, 0..256): soft warm interior light strictly inside the glass panes!
    dr_l.rectangle([21, 88, 235, 233], fill=(230, 178, 112, 255))
    dr_l.pieslice([21, 23, 235, 155], start=180, end=360, fill=(215, 162, 98, 255))
    # Mask mullions & transom DARK in lightmap so white arch bars silhouette crisply at night!
    dr_l.rectangle([19, 86, 237, 94], fill=(0, 0, 0, 255))
    dr_l.rectangle([19, 157, 237, 163], fill=(0, 0, 0, 255))
    for mx in (74, 128, 182):
        dr_l.rectangle([mx - 3, 23, mx + 3, 234], fill=(0, 0, 0, 255))
    dr_l.arc([21, 23, 235, 155], start=180, end=360, fill=(0, 0, 0, 255), width=6)
    dr_l.arc([47, 45, 209, 138], start=180, end=360, fill=(0, 0, 0, 255), width=4)

    # [TR: 512..1024, 0..512] Upper Tower Cream-Framed Residential Window
    dr_w.rectangle([512, 0, 1023, 511], fill=(208, 196, 176, 255))
    dr_w.rectangle([538, 32, 998, 480], fill=(190, 180, 164, 255))
    dr_w.rectangle([552, 46, 984, 466], fill=(30, 38, 46, 255))
    # 2x2 residential sliding glass panes with subtle curtain fold
    dr_w.rectangle([552, 46, 610, 466], fill=(56, 54, 52, 255))  # left drape
    dr_w.rectangle([926, 46, 984, 466], fill=(56, 54, 52, 255))  # right drape
    dr_w.rectangle([762, 46, 774, 466], fill=(214, 208, 198, 255))
    dr_w.rectangle([552, 160, 984, 172], fill=(214, 208, 198, 255))
    # Matching TR Lightmap (256..512, 0..256)
    dr_l.rectangle([280, 24, 488, 232], fill=(225, 182, 126, 255))
    dr_l.rectangle([276, 23, 305, 233], fill=(95, 76, 54, 255))
    dr_l.rectangle([463, 23, 492, 233], fill=(95, 76, 54, 255))
    dr_l.rectangle([381, 23, 387, 233], fill=(0, 0, 0, 255))
    dr_l.rectangle([276, 80, 492, 86], fill=(0, 0, 0, 255))

    # [BL: 0..512, 512..1024] 1F Open Commercial Glass Shopfront Door + Retail Display Window
    dr_w.rectangle([0, 512, 511, 1023], fill=(54, 48, 44, 255))  # dark bronze shopframe
    # Upper transom glass
    dr_w.rectangle([18, 530, 494, 624], fill=(44, 48, 52, 255))
    # Main display glass + center double glass entrance doors
    dr_w.rectangle([18, 638, 172, 996], fill=(38, 42, 44, 255))   # left showcase
    dr_w.rectangle([186, 638, 326, 996], fill=(32, 36, 40, 255))  # center double door
    dr_w.rectangle([340, 638, 494, 996], fill=(38, 42, 44, 255))  # right showcase
    # Subtle warm interior retail shelf silhouettes & ceiling strip inside showcases
    for sy in (710, 790, 870):
        dr_w.rectangle([26, sy, 164, sy + 8], fill=(64, 56, 48, 255))
        dr_w.rectangle([348, sy, 486, sy + 8], fill=(64, 56, 48, 255))
    # Stainless steel door push handles & vertical door seam
    dr_w.line([(256, 638), (256, 996)], fill=(62, 58, 54, 255), width=5)
    dr_w.rectangle([238, 790, 246, 886], fill=(176, 174, 168, 255))
    dr_w.rectangle([266, 790, 274, 886], fill=(176, 174, 168, 255))
    # Bottom kickplate
    dr_w.rectangle([18, 968, 494, 1004], fill=(66, 60, 54, 255))
    # Matching BL Lightmap (0..256, 256..512): warm welcoming shop interior glow!
    dr_l.rectangle([10, 266, 246, 312], fill=(220, 176, 122, 255))
    dr_l.rectangle([10, 320, 86, 484], fill=(242, 198, 138, 255))
    dr_l.rectangle([94, 320, 162, 484], fill=(215, 172, 118, 255))
    dr_l.rectangle([170, 320, 246, 484], fill=(242, 198, 138, 255))
    dr_l.line([(128, 320), (128, 496)], fill=(0, 0, 0, 255), width=3)
    for sy in (355, 395, 435):
        dr_l.rectangle([12, sy, 84, sy + 4], fill=(130, 96, 60, 255))
        dr_l.rectangle([172, sy, 244, sy + 4], fill=(130, 96, 60, 255))

    # [BR: 512..1024, 512..1024] 1F Closed Dark-Bronze Corrugated Roll-Up Metal Shutter (`卷帘`)
    dr_w.rectangle([512, 512, 1023, 1023], fill=(56, 52, 48, 255))
    # Top shutter housing box
    dr_w.rectangle([524, 522, 1012, 594], fill=(74, 68, 62, 255), outline=(42, 38, 34, 255), width=4)
    # Corrugated horizontal slats (matches 2020-10 photo!)
    for sy in range(598, 996, 14):
        dr_w.rectangle([528, sy, 1008, sy + 6], fill=(96, 88, 80, 255))
        dr_w.rectangle([528, sy + 6, 1008, sy + 11], fill=(72, 66, 60, 255))
        dr_w.rectangle([528, sy + 11, 1008, sy + 14], fill=(48, 44, 40, 255))
    # Vertical guide rails & bottom lock bar
    dr_w.rectangle([516, 522, 530, 1012], fill=(52, 48, 44, 255))
    dr_w.rectangle([1006, 522, 1020, 1012], fill=(52, 48, 44, 255))
    dr_w.rectangle([528, 988, 1008, 1014], fill=(64, 58, 52, 255))
    # BR Lightmap (256..512, 256..512): STRICTLY BLACK (0,0,0)! (already initialized to 0!)

    win_arr = np.asarray(win_im).copy()
    # Add fine realistic surface grain to windows/stone spandrels/shutters
    for c in range(3):
        win_arr[:, :, c] = np.clip(win_arr[:, :, c].astype(np.float32) + n_fine * 3.0 + n_coarse * 8.0, 8, 248).astype(np.uint8)
    lm_arr = np.asarray(lm_im).copy()

    # Save visual QA preview PNGs!
    ART_PREVIEW.mkdir(parents=True, exist_ok=True)
    Image.fromarray(stone, mode="RGBA").save(ART_PREVIEW / "usr_r34_jingang_stone_d.png")
    Image.fromarray(win_arr, mode="RGBA").save(ART_PREVIEW / "usr_r34_jingang_win_d.png")
    Image.fromarray(lm_arr, mode="RGBA").save(ART_PREVIEW / "usr_r34_jingang_win_lm.png")
    return stone, win_arr, lm_arr


def add_new_bc1_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54):
    """Install a brand-new full-mipchain BC1 GfxSurfaceRes + matching GfxSRVResource cleanly into ar."""
    surf_uri = srv_uri + ".image"
    assert ar.find(srv_uri) is None and ar.find(surf_uri) is None, f"Texture already exists: {srv_uri}"
    proto_surf = next(r for r in ar.resources if r.resource_type == "GfxSurfaceRes" and "usr_rc04_ea_srf_stucco.tif.image" in r.identifier)
    proto_srv = next(r for r in ar.resources if r.resource_type == "GfxSRVResource" and "usr_rc04_ea_srf_stucco.tif" in r.identifier)

    sv = gfx.TexturSicht.aus_bytes(proto_srv.data())
    nsv = _rep(sv, bild=surf_uri, format=fmt, mips=1)

    r_surf = ar.add_resource(
        surf_uri,
        "GfxSurfaceRes",
        [(b"temp", proto_surf.fragments[0].read()), (b"temp", proto_surf.fragments[1].read())],
        unknown=proto_surf.unknown,
    )
    r_surf.fragments[0].flags, r_surf.fragments[1].flags = proto_surf.fragments[0].flags, proto_surf.fragments[1].flags
    r_srv = ar.add_resource(
        srv_uri,
        "GfxSRVResource",
        [(b"temp", nsv.to_bytes())],
        unknown=proto_srv.unknown,
    )
    r_srv.fragments[0].flags = proto_srv.fragments[0].flags

    gts.textur_ersetzen(ar, srv_uri, rgba, format=fmt, mips="voll")
    for u in (srv_uri, surf_uri):
        r = ar.find(u)
        for fi, f in enumerate(r.fragments):
            if f.name != b"temp":
                f.name = b"temp"
        r.update_hash()


# =============================================================================
# PART 2: REPACK & FILTER REGULAR MESHES (#200 CROP + FLOATING LIGHTS + #116 UV)
# =============================================================================
def rebuild_single_lod_mesh_lossless(ar, base_uri: str, per_draw_tris_fn) -> dict:
    """Generic lossless single-LOD GfxMesh rebuild (u16, <=65536 verts) updating VB0..3, IB0, GfxMesh, update_hash."""
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[base_uri + "?model"].data())
    assert len(mod.mesh_kennungen) == 1, f"Expected 1 LOD on {base_uri}, got {len(mod.mesh_kennungen)}"
    mk = mod.mesh_kennungen[0]
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    assert ib.stride == 2 and len(vbs) == 4 and vbs[0].stride == 12 and vbs[3].stride == 8

    # Raw byte arrays per VB
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)

    out_chunks = []  # per draw: list of corner row arrays (N_corners, sum_stride)
    stats = []
    for zi, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        tris = ids.reshape(-1, 3)
        c_pos = pos_all[tris]  # (T, 3, 3)
        c_vb = [arr[tris].copy() for arr in vb_bytes]  # each (T, 3, stride)

        kept_c_vb, draw_stat = per_draw_tris_fn(zi, c_pos, c_vb)
        stats.append(draw_stat)
        # Concatenate strides for corners: (T_kept * 3, total_stride)
        flat = [a.reshape(-1, a.shape[-1]) for a in kept_c_vb]
        rows_draw = np.ascontiguousarray(np.concatenate(flat, axis=1))
        out_chunks.append(rows_draw)

    # Deduplicate all corners across draws into single u16 VB bank (verified <= 65536!)
    all_rows = np.ascontiguousarray(np.concatenate(out_chunks, axis=0))
    total_stride = all_rows.shape[1]
    rowkey = all_rows.view(np.dtype((np.void, total_stride))).reshape(-1)
    _, first_idx, inv = np.unique(rowkey, return_index=True, return_inverse=True)
    order = np.argsort(first_idx)
    first_ord = first_idx[order]
    remap = np.empty(len(order), dtype=np.int64)
    remap[order] = np.arange(len(order), dtype=np.int64)
    all_idx = remap[inv.reshape(-1)]
    n_verts = len(first_ord)
    assert n_verts <= 65536, f"Vertex count {n_verts} > 65536 on {base_uri}"
    uniq_rows = all_rows[first_ord]

    # Split back into VB0..3
    off = 0
    for bi, (bk, old_b) in enumerate(zip(m.vb_kennungen, vbs)):
        s = old_b.stride
        new_dat = np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes()
        off += s
        nb = gfx.GfxPuffer(old_b.art, s, n_verts, old_b.code, new_dat)
        gfx._puffer_setzen(by_id[bk], nb)
        by_id[bk].update_hash()

    # Build new IB0 & update Teilnetze + Zeichnungen
    new_ii = all_idx.astype("<u2")
    new_ib = gfx.GfxPuffer(ib.art, 2, len(new_ii), ib.code, new_ii.tobytes())
    gfx._puffer_setzen(by_id[m.ib_kennungen[0]], new_ib)
    by_id[m.ib_kennungen[0]].update_hash()

    cur = 0
    for zi, (z, ch) in enumerate(zip(m.zeichnungen, out_chunks)):
        n_idx = len(ch)
        tn = m.teilnetze[z.teilnetz]
        tn.start_index = cur
        tn.index_anzahl = n_idx
        tn.basis_vertex = 0
        z.start_index = cur
        z.index_anzahl = n_idx
        cur += n_idx
    assert cur == len(new_ii)

    # Update mesh bounding box from surviving verts
    p_new = np.frombuffer(uniq_rows[:, :12].tobytes(), "<f4").reshape(-1, 3)
    if hasattr(m, "grenzen") and m.grenzen is not None and len(p_new) > 0:
        mn = p_new.min(0)
        mx = p_new.max(0)
        if hasattr(m.grenzen, "minimum"):
            m.grenzen.minimum = tuple(float(v) for v in mn)
            m.grenzen.maximum = tuple(float(v) for v in mx)

    errs = m.pruefen()
    assert not errs, f"GfxMesh.pruefen failed on {base_uri}: {errs}"
    by_id[mk].set_fragment_data(0, m.to_bytes())
    by_id[mk].update_hash()
    return {"base": base_uri, "verts_after": int(n_verts), "tris_after": int(len(new_ii) // 3), "draws": stats}


def apply_200_crop_and_floating_lights(ar) -> dict:
    """Remove ONLY the occluding fake 61.9m block (`comp 0`, Z > -280) of `usr_rc15_p1_zhongshan_bend.idf`
    plus the 50 floating night-light triangles (`Y > 29m` in `X=[188..224], Z=[-268..-250]`) in `rc19`/`rc20`!
    For draw 0 (which was 100% inside `comp 0`), leaves 1 invisible micro-triangle buried at Y=-25m so
    material slot indices for draw 1 & draw 2 stay 100% unchanged and crash-proof!
    """
    # 1) Crop usr_rc15_p1_zhongshan_bend.idf
    b200 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p1_zhongshan_bend.idf"

    def fn_200(zi, c_pos, c_vb):
        cz = c_pos[:, :, 2].mean(1)
        keep = cz <= -280.0
        removed = int((~keep).sum())
        kept = int(keep.sum())
        if kept == 0:
            # Keep 1 invisible 1cm micro-tri buried underground at Y=-25.0m so draw slot 0 stays structurally non-empty!
            t0 = [a[:1].copy() for a in c_vb]
            p_micro = np.array([[[199.0, -25.0, -260.0], [199.01, -25.0, -260.0], [199.0, -25.0, -260.01]]], dtype="<f4")
            t0[0] = p_micro.view(np.uint8).reshape(1, 3, 12)
            return t0, {"draw": zi, "tris_before": len(c_pos), "removed_comp0": removed, "tris_after_visible": 0, "buried_stub_tris": 1}
        return [a[keep] for a in c_vb], {"draw": zi, "tris_before": len(c_pos), "removed_comp0": removed, "tris_after_visible": kept, "buried_stub_tris": 0}

    rep_200 = rebuild_single_lod_mesh_lossless(ar, b200, fn_200)

    # 2) Clean floating night-light triangles on #200 fake 61.9m tower in rc19 & rc20 (multi-LOD safe!)
    by_id = {r.identifier: r for r in ar.resources}
    light_reps = {}
    for nm in ("usr_rc19_shantou_night_lights.idf", "usr_rc20_shantou_night_lights.idf"):
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
        mod = gfx.GfxModell.aus_bytes(by_id[base + "?model"].data())
        removed_total = 0
        # Filter triangles in IB0 directly per mesh LOD (keeping exact VBs untouched!)
        m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
        ib_res = by_id[m0.ib_kennungen[0]]
        ib = gfx.GfxPuffer.aus_ressource(ib_res)
        ii = ib.indizes().copy()
        # Check whether all LODs share IB0
        lods = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod.mesh_kennungen]
        assert all(m.ib_kennungen == m0.ib_kennungen and m.vb_kennungen == m0.vb_kennungen for m in lods)
        # Degenerate floating tris inside X=[188..224], Z=[-268..-250], Y>29 by collapsing tri indices to (v0, v0, v0)
        # (Wait: even cleaner, collapse to v0,v0,v0 in IB0 — zero buffer reallocation, zero draw/LOD offset shift, 0 area!)
        for m in lods:
            for z in m.zeichnungen:
                tn = m.teilnetze[z.teilnetz]
                s0, s1 = z.start_index, z.start_index + z.index_anzahl
                loc = ii[s0:s1].reshape(-1, 3)
                gids = loc.astype(np.int64) + tn.basis_vertex
                c = pos[gids].mean(1)
                bad = (c[:, 0] >= 188.0) & (c[:, 0] <= 224.0) & (c[:, 2] >= -268.0) & (c[:, 2] <= -250.0) & (c[:, 1] > 29.0)
                if bad.any():
                    loc[bad, 1] = loc[bad, 0]
                    loc[bad, 2] = loc[bad, 0]
                    ii[s0:s1] = loc.reshape(-1)
                    removed_total += int(bad.sum())
        new_ib = gfx.GfxPuffer(ib.art, ib.stride, len(ii), ib.code, ii.astype("<u2").tobytes())
        gfx._puffer_setzen(ib_res, new_ib)
        ib_res.update_hash()
        light_reps[nm] = {"floating_tris_collapsed_above_y29": removed_total, "lods_checked": len(lods)}

    return {"zhongshan_bend_crop": rep_200, "floating_night_lights_cleanup": light_reps}


def apply_116_jingang_podium_art(ar, stone_rgba, win_rgba, win_lm_rgba) -> dict:
    """Install dedicated 金港广场一区 textures on `usr_rc15_p0_zhaoshang_east` ONLY
    (leaving shared `haibin_west_01_d.tif` & `handi_west_02_d.tif` 100% UNTOUCHED!)
    and remap `usr_rc15_p0_zhaoshang_east.idf` UV0/UV1 cleanly for:
      - 2-story warm rusticated brown-stone podium (`Y <= 10.55m`) with cream cornice & mahogany shop fascia
      - 2F iconic cream-white segmental/bow arched windows (`Y in [5.55, 8.70]`)
      - 1F alternating open commercial glass shopfront doors (~60%) & closed corrugated shutters (~40%)
      - Upper residential towers (`Y > 10.55m`) in warm cream-beige stucco & residential windows
    """
    u_stone = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_stone_d.tif"
    u_win_d = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_win_d.tif"
    u_win_lm = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_win_lm.tif"

    add_new_bc1_texture(ar, u_stone, stone_rgba, fmt=54)
    add_new_bc1_texture(ar, u_win_d, win_rgba, fmt=54)
    add_new_bc1_texture(ar, u_win_lm, win_lm_rgba, fmt=54)

    # Bind ONLY to usr_rc15_p0_zhaoshang_east_01.material & _02.material!
    m1_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"
    m2_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_02.material"
    r_m1 = ar.find(m1_uri)
    r_m2 = ar.find(m2_uri)
    r_m1.set_fragment_data(0, gfx.material_aendern(bytes(r_m1.data()), {}, {"me_diffuseMap": u_stone}))
    r_m1.update_hash()
    r_m2.set_fragment_data(0, gfx.material_aendern(bytes(r_m2.data()), {"me_selfIlluminationLevel": (2200.0,)}, {"me_diffuseMap": u_win_d, "me_lightMap": u_win_lm}))
    r_m2.update_hash()

    # Remap UV0 & UV1 cleanly on usr_rc15_p0_zhaoshang_east.idf
    b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"

    def fn_116(zi, c_pos, c_vb):
        T = len(c_pos)
        uv_f16 = np.frombuffer(np.ascontiguousarray(c_vb[3]).tobytes(), "<f2").reshape(T, 3, 4).astype(np.float32)

        if zi == 0:
            # Wall/Podium/Tower (draw 0): world-aligned horizontal & vertical projection!
            yc = c_pos[:, :, 1].mean(1)
            # Dominant horizontal axis per triangle (normal-based)
            cr = np.cross(c_pos[:, 1] - c_pos[:, 0], c_pos[:, 2] - c_pos[:, 0])
            horiz = np.where(np.abs(cr[:, 0:1]) >= np.abs(cr[:, 2:3]), c_pos[:, :, 2], c_pos[:, :, 0])
            pod_mask = yc <= 10.60
            # Podium: tile horizontally every 16m (4 fascia bays = 4m/bay!), vertically Y=10.55 -> v=0.00 to Y=-0.80 -> v=0.50
            u_pod = (horiz[pod_mask] / 16.0) % 1.0
            v_pod = np.clip((10.55 - c_pos[pod_mask, :, 1]) / (10.55 - (-0.80)), 0.0, 1.0) * 0.496 + 0.002
            uv_f16[pod_mask, :, 0] = u_pod
            uv_f16[pod_mask, :, 1] = v_pod
            # Upper towers (Y > 10.60): tile horizontally every 12m, vertically inside v=[0.505..0.995]
            tow_mask = ~pod_mask
            if tow_mask.any():
                u_tow = (horiz[tow_mask] / 12.0) % 1.0
                v_tow = 0.505 + (((c_pos[tow_mask, :, 1] - 10.55) / 16.0) % 1.0) * 0.485
                uv_f16[tow_mask, :, 0] = u_tow
                uv_f16[tow_mask, :, 1] = v_tow
            c_vb[3] = uv_f16.astype("<f2").view(np.uint8).reshape(T, 3, 8)
            return c_vb, {"draw": 0, "podium_tris": int(pod_mask.sum()), "tower_tris": int(tow_mask.sum())}

        else:
            # Windows & Shopfronts (draw 1): group triangles into individual quad bays by centroid (round X/Z to 0.5m, Y band)!
            yc = c_pos[:, :, 1].mean(1)
            bay_stats = {"1f_open_glass_lit": 0, "1f_open_glass_dark": 0, "1f_closed_shutter": 0, "2f_bow_arch_lit": 0, "2f_bow_arch_dark": 0, "tower_win": 0}
            # Compute local quad (s, t) in [0, 1] per window bay!
            # Group by (int(round(cx/1.2)), int(round(cy/1.5)), int(round(cz/1.2)))
            groups = {}
            for ti in range(T):
                pts = c_pos[ti]
                cx, cy, cz = float(pts[:, 0].mean()), float(pts[:, 1].mean()), float(pts[:, 2].mean())
                # Identify floor band: 1F (<4.5m), 2F (4.5..9.8m), tower (>9.8m)
                fband = 0 if cy < 4.5 else (1 if cy < 9.8 else 2)
                key = (fband, int(round(cx * 0.5)), int(round(cz * 0.5)), int(round(cy * 0.25)) if fband == 2 else 0)
                groups.setdefault(key, []).append(ti)

            for key, tis in groups.items():
                fband = key[0]
                pts_g = c_pos[tis]  # (K, 3, 3)
                # Horizontal axis of this window quad
                span_x = float(pts_g[:, :, 0].max() - pts_g[:, :, 0].min())
                span_z = float(pts_g[:, :, 2].max() - pts_g[:, :, 2].min())
                h_idx = 2 if span_z >= span_x else 0
                h_min, h_max = float(pts_g[:, :, h_idx].min()), float(pts_g[:, :, h_idx].max())
                y_min, y_max = float(pts_g[:, :, 1].min()), float(pts_g[:, :, 1].max())
                hd = max(h_max - h_min, 1e-3)
                yd = max(y_max - y_min, 1e-3)

                # Deterministic bay hash from world position
                bx = float(pts_g[:, :, 0].mean())
                bz = float(pts_g[:, :, 2].mean())
                by = float(pts_g[:, :, 1].mean())
                hval = int(hashlib.sha1(f"{bx:.1f}_{by:.1f}_{bz:.1f}".encode()).hexdigest()[:8], 16) % 100

                # Choose quadrant (u0_range, v0_range) and night lightmap (u1_range, v1_range)
                if fband == 1:
                    # 2F Iconic Cream-White Bow-Arched Window (TL quadrant: u=[0.008..0.492], v=[0.008..0.492])
                    u_lo, u_hi, v_lo, v_hi = 0.008, 0.492, 0.008, 0.492
                    is_lit = (hval < 48)
                    if is_lit:
                        u1_lo, u1_hi, v1_lo, v1_hi = 0.008, 0.492, 0.008, 0.492
                        bay_stats["2f_bow_arch_lit"] += len(tis)
                    else:
                        # Map UV1 into BR strictly-black shutter region of _lm!
                        u1_lo, u1_hi, v1_lo, v1_hi = 0.70, 0.80, 0.70, 0.80
                        bay_stats["2f_bow_arch_dark"] += len(tis)
                elif fband == 0:
                    # 1F Commercial Bays: ~62% open glass shopfront (BL), ~38% closed corrugated shutter (BR)
                    is_shutter = (hval >= 62)
                    if is_shutter:
                        u_lo, u_hi, v_lo, v_hi = 0.508, 0.992, 0.508, 0.992
                        u1_lo, u1_hi, v1_lo, v1_hi = 0.70, 0.80, 0.70, 0.80  # strictly dark at night!
                        bay_stats["1f_closed_shutter"] += len(tis)
                    else:
                        u_lo, u_hi, v_lo, v_hi = 0.008, 0.492, 0.508, 0.992
                        is_lit = (hval < 44)  # ~70% of open shops lit at midnight
                        if is_lit:
                            u1_lo, u1_hi, v1_lo, v1_hi = 0.008, 0.492, 0.508, 0.992
                            bay_stats["1f_open_glass_lit"] += len(tis)
                        else:
                            u1_lo, u1_hi, v1_lo, v1_hi = 0.70, 0.80, 0.70, 0.80
                            bay_stats["1f_open_glass_dark"] += len(tis)
                else:
                    # Upper residential towers (TR quadrant: u=[0.508..0.992], v=[0.008..0.492])
                    u_lo, u_hi, v_lo, v_hi = 0.508, 0.992, 0.008, 0.492
                    is_lit = (hval < 38)
                    if is_lit:
                        u1_lo, u1_hi, v1_lo, v1_hi = 0.508, 0.992, 0.008, 0.492
                    else:
                        u1_lo, u1_hi, v1_lo, v1_hi = 0.70, 0.80, 0.70, 0.80
                    bay_stats["tower_win"] += len(tis)

                for ti in tis:
                    pts = c_pos[ti]
                    s = np.clip((pts[:, h_idx] - h_min) / hd, 0.0, 1.0)
                    t = np.clip((y_max - pts[:, 1]) / yd, 0.0, 1.0)  # top=0, bottom=1!
                    uv_f16[ti, :, 0] = u_lo + s * (u_hi - u_lo)
                    uv_f16[ti, :, 1] = v_lo + t * (v_hi - v_lo)
                    uv_f16[ti, :, 2] = u1_lo + s * (u1_hi - u1_lo)
                    uv_f16[ti, :, 3] = v1_lo + t * (v1_hi - v1_lo)

            c_vb[3] = uv_f16.astype("<f2").view(np.uint8).reshape(T, 3, 8)
            return c_vb, {"draw": 1, "bay_stats_tris": bay_stats}

    rep_116 = rebuild_single_lod_mesh_lossless(ar, b116, fn_116)
    return {
        "new_textures": [u_stone, u_win_d, u_win_lm],
        "shared_haibin_west_and_handi_west_untouched": True,
        "mesh_rebuild": rep_116,
    }


# =============================================================================
# PART 3: MERGE r33e LOSSLESS TERRAIN REPACK (-115.610 MiB)
# =============================================================================
def replay_terrain_group_digests(ar, tid: str) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    t = gfx.Terrain.aus_bytes(by_id[tid].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[t.ib_kennung])
    ii = ib.indizes()
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in t.vb_kennungen]
    groups = {}
    for z in t.zeichnungen:
        g = tuple(v for v in t.material_puffer[z.material] if v >= 0)
        groups.setdefault(g, []).append(z)
    out = {}
    for g_tuple, draws in sorted(groups.items()):
        rows = np.concatenate([np.frombuffer(vbs[v].daten, np.uint8).reshape(vbs[v].anzahl, vbs[v].stride) for v in g_tuple], axis=1)
        h = hashlib.sha256()
        for z in draws:
            idx = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
            h.update(np.ascontiguousarray(rows[idx]).tobytes())
        out[str(g_tuple)] = {"vertex_records": int(rows.shape[0]), "vertex_bytes": int(rows.nbytes), "corner_sha256": h.hexdigest()}
    return out


def apply_r33e_terrain_repack(ar, codex_ref: dict) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    tot_save = 0
    per_t = {}
    for tid in TERRAIN_IDS:
        r_t = by_id[tid]
        t = gfx.Terrain.aus_bytes(r_t.data())
        ib_res = by_id[t.ib_kennung]
        ib = gfx.GfxPuffer.aus_ressource(ib_res)
        ii = ib.indizes()
        vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in t.vb_kennungen]

        groups_of_draw = [tuple(v for v in t.material_puffer[z.material] if v >= 0) for z in t.zeichnungen]
        unique_groups = sorted(set(groups_of_draw))
        group_rows = {}
        group_offsets = {}
        for g_tuple in unique_groups:
            group_rows[g_tuple] = np.ascontiguousarray(
                np.concatenate([np.frombuffer(vbs[v].daten, np.uint8).reshape(vbs[v].anzahl, vbs[v].stride) for v in g_tuple], axis=1)
            )
            offs, o = [], 0
            for v in g_tuple:
                offs.append((v, o, o + vbs[v].stride))
                o += vbs[v].stride
            group_offsets[g_tuple] = offs

        before = replay_terrain_group_digests(ar, tid)
        new_vb_chunks = {v: [] for v in range(len(vbs))}
        new_vb_counts = {v: 0 for v in range(len(vbs))}
        new_ii = np.empty_like(ii)
        new_draws = []

        for z, g_tuple in zip(t.zeichnungen, groups_of_draw):
            rows_g = group_rows[g_tuple]
            stride = rows_g.shape[1]
            gids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
            crows = np.ascontiguousarray(rows_g[gids])
            rowkey = crows.view(np.dtype((np.void, stride))).reshape(-1)
            _, first_idx, inv = np.unique(rowkey, return_index=True, return_inverse=True)
            order = np.argsort(first_idx)
            first_ord = first_idx[order]
            remap = np.empty(len(order), dtype=np.int64)
            remap[order] = np.arange(len(order), dtype=np.int64)
            local_idx = remap[inv.reshape(-1)]
            n_uniq = len(first_ord)
            assert n_uniq <= 65536
            uniq_rows = crows[first_ord]
            new_base = new_vb_counts[g_tuple[0]]
            for v, o0, o1 in group_offsets[g_tuple]:
                new_vb_chunks[v].append(np.ascontiguousarray(uniq_rows[:, o0:o1]).tobytes())
                new_vb_counts[v] += n_uniq
            new_ii[z.start_index : z.start_index + z.index_anzahl] = local_idx.astype(np.uint16)
            new_draws.append(gfx.TerrainZeichnung(z.start_index, z.index_anzahl, new_base, z.feld3, z.material))

        t.zeichnungen = new_draws
        new_ib_buf = gfx.GfxPuffer(ib.art, ib.stride, len(new_ii), ib.code, new_ii.astype("<u2").tobytes())
        new_puf_map = {t.ib_kennung: new_ib_buf}
        for v, k in enumerate(t.vb_kennungen):
            old_b = vbs[v]
            new_puf_map[k] = gfx.GfxPuffer(old_b.art, old_b.stride, new_vb_counts[v], old_b.code, b"".join(new_vb_chunks[v]))

        errs = gt.terrain_pruefen(t, new_puf_map)
        assert not errs, f"terrain_pruefen failed on {tid}: {errs}"
        for k, buf in new_puf_map.items():
            gfx._puffer_setzen(by_id[k], buf)
            by_id[k].update_hash()
        r_t.set_fragment_data(0, t.to_bytes())
        r_t.update_hash()

        after = replay_terrain_group_digests(ar, tid)
        save_t = 0
        for gk, bd in before.items():
            ad = after[gk]
            assert ad["corner_sha256"] == bd["corner_sha256"] == codex_ref["terrain"][tid][gk]["corner_sha256"]
            save_t += bd["vertex_bytes"] - ad["vertex_bytes"]
        tot_save += save_t
        per_t[tid] = {"saving_bytes": save_t, "saving_mib": round(save_t / 1048576.0, 3), "groups": after}
    return {"total_vb_saving_bytes": tot_save, "total_vb_saving_mib": round(tot_save / 1048576.0, 3), "per_terrain": per_t}


# =============================================================================
# PART 4: MERGE r33c EXPANDED LOSSLESS .mipmaps STREAMING (+496 + 2 new Jingang!)
# =============================================================================
def apply_r33c_extra_streaming(ar) -> tuple[list[tuple[str, str, bytes]], dict]:
    surf_to_srvs: dict[str, list] = {}
    srv_to_surf: dict[str, str] = {}
    for r in ar.resources:
        if r.resource_type == "GfxSRVResource":
            sv = parse_srv(r.data())
            tgt = sv["target_image"]
            if tgt:
                surf_to_srvs.setdefault(tgt, []).append(r)
                srv_to_surf[r.identifier] = tgt

    surf_shaders: dict[str, set[str]] = {}
    surf_slots: dict[str, set[str]] = {}
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            mo = gfx.Material.aus_bytes(r.data())
            sh = mo.shader.rsplit("/", 1)[-1]
            for slot, uri in dict(mo.texturen()).items():
                img = srv_to_surf.get(uri, uri + ".image")
                surf_shaders.setdefault(img, set()).add(sh)
                surf_slots.setdefault(img, set()).add(slot)

    tmpl_f2 = None
    existing_ext = set()
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes":
            if len(r.fragments) >= 3 and tmpl_f2 is None:
                tmpl_f2 = r.fragments[2]
            t = gfx.Textur.aus_ressource(r)
            if t.extern_pfad:
                existing_ext.add(t.extern_pfad)
    assert tmpl_f2 is not None

    new_mipmaps = []
    converted = 0
    updated_srvs = 0
    alias_cnt = 0
    ext_bytes = 0
    for r_surf in ar.resources:
        if r_surf.resource_type != "GfxSurfaceRes":
            continue
        surf_id = r_surf.identifier
        sl = surf_id.lower()
        if "/shantou_n_dev/objects/textures/usr_" not in sl:
            continue
        if any(k in sl for k in EXCL_SUBSTR):
            continue
        if len(r_surf.fragments) != 2:
            continue
        tex = gfx.Textur.aus_ressource(r_surf)
        if tex.extern_mips or tex.dimension != 2 or tex.schichten != 1 or tex.tiefe != 1 or tex.flags != 264:
            continue
        if max(tex.breite, tex.hoehe) < 512 or min(tex.breite, tex.hoehe) < 64 or tex.mips < 6:
            continue
        if tex.format not in SAFE_BC_FORMATS or tex.format_info is None:
            continue
        shs = surf_shaders.get(surf_id, set())
        slots = surf_slots.get(surf_id, set())
        if not shs or not shs.issubset(SAFE_SHADERS) or "me_lightMap" in slots:
            continue
        srvs = surf_to_srvs.get(surf_id, [])
        if not srvs:
            continue
        if any(parse_srv(rs.data())["first_mip"] != 0 or parse_srv(rs.data())["mip_count"] != tex.mips or parse_srv(rs.data())["fmt"] != tex.format for rs in srvs):
            continue
        stufen = tex.stufen_groessen()
        if sum(g for _, _, g in stufen) != len(tex.daten):
            continue

        k = 0
        w_cur, h_cur = tex.breite, tex.hoehe
        while max(w_cur, h_cur) > 64 and min(w_cur, h_cur) >= 64 and (tex.mips - k) > 4:
            if (w_cur // 2) < 4 or (h_cur // 2) < 4:
                break
            w_cur //= 2
            h_cur //= 2
            k += 1
        if k <= 0:
            continue

        split_off = sum(g for _, _, g in stufen[:k])
        ext_payload = tex.daten[:split_off]
        inl_payload = tex.daten[split_off:]
        orig_sha = hashlib.sha256(tex.daten).hexdigest()

        uid12 = hashlib.sha1(surf_id.encode("utf-8")).hexdigest()[:12]
        base_fn = surf_id[:-6].rsplit("/", 1)[-1] if surf_id.endswith(".image") else surf_id.rsplit("/", 1)[-1]
        mip_fname = f"{uid12}_{base_fn}.2025.mipmaps"
        extern_pfad = f"environment_package/tracks/shantou_n_dev/mipmaps/{mip_fname}"
        assert extern_pfad not in existing_ext
        existing_ext.add(extern_pfad)
        pfad_b = extern_pfad.encode("utf-8")

        ext_entries, cur_off = [], 0
        for _, _, g in stufen[:k]:
            ext_entries.append(struct.pack("<BBQQQ", 0, 0, cur_off, g, g))
            cur_off += g
        frag2_bytes = struct.pack("<B", len(pfad_b)) + pfad_b + b"\x00" + struct.pack("<I", k) + b"".join(ext_entries) + b"\x00\x00\x00\x00\x00\x00\x80?"

        inl_mips = tex.mips - k
        new_hdr = gfx.TEXTUR_KOPF.pack(
            tex.dimension, 264, tex.format, w_cur, h_cur, tex.tiefe, inl_mips, tex.schichten,
            tex.reserviert[0], tex.reserviert[1]
        )
        r_surf.set_fragment_data(0, new_hdr)
        r_surf.set_fragment_data(1, inl_payload)
        f2 = copy.copy(tmpl_f2)
        f2.set_data(frag2_bytes)
        r_surf.fragments = [r_surf.fragments[0], r_surf.fragments[1], f2]
        r_surf.update_hash()

        for rs in srvs:
            raw_s = bytearray(rs.data())
            struct.pack_into("<I", raw_s, 12, inl_mips)
            rs.set_fragment_data(0, bytes(raw_s))
            rs.update_hash()
            updated_srvs += 1
            if rs.identifier + ".image" != surf_id:
                alias_cnt += 1

        t_chk = gfx.Textur.aus_ressource(r_surf)
        assert not t_chk.pruefen()
        assert hashlib.sha256(ext_payload + t_chk.daten).hexdigest() == orig_sha

        new_mipmaps.append((f"mipmaps/{mip_fname}", extern_pfad, ext_payload))
        converted += 1
        ext_bytes += len(ext_payload)

    return new_mipmaps, {
        "newly_split_surfaces": converted,
        "newly_updated_srvs": updated_srvs,
        "newly_updated_alias_srvs": alias_cnt,
        "inline_erp_reduction_bytes": ext_bytes,
        "inline_erp_reduction_mib": round(ext_bytes / 1048576.0, 3),
        "offline_bit_identical_sha256_verified": converted,
    }


def cold_verify_erp_full(erp_path: Path, ref_r33b_hashes: dict, codex_ref: dict, expected_mip_targets: set[str], label: str) -> dict:
    ar = erp.open_erp(str(erp_path))
    bad_md5 = len(erp.md5_falsch(ar))
    assert bad_md5 == 0, f"[{label}] bad_md5={bad_md5}"

    srv_audit = global_srv_closure_audit(ar)
    assert srv_audit["out_of_bounds_count"] == 0, f"[{label}] OOB: {srv_audit['out_of_bounds']}"
    assert srv_audit["streamed_mip_mismatch_count"] == 0, f"[{label}] mip_mismatch: {srv_audit['streamed_mip_mismatches']}"
    assert srv_audit["format_mismatch_count"] == 0, f"[{label}] fmt_mismatch: {srv_audit['format_mismatches']}"

    by_id = {r.identifier: r for r in ar.resources}

    # 1) Verify both TerrainRes pruefen == [] & exact Codex corner SHA-256!
    for tid in TERRAIN_IDS:
        t = gfx.Terrain.aus_bytes(by_id[tid].data())
        puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
        assert not gt.terrain_pruefen(t, puf), f"[{label}] terrain_pruefen failed on {tid}"
        dg = replay_terrain_group_digests(ar, tid)
        for gk, d in dg.items():
            assert d["corner_sha256"] == codex_ref["terrain"][tid][gk]["corner_sha256"], f"[{label}] terrain corner SHA mismatch!"

    # 2) Verify ALL protected physics / layers / r33b pavilion art / shared fascia textures 100% SHA-256 unchanged vs r33b!
    for rid, exp_h in ref_r33b_hashes.items():
        assert rid in by_id, f"[{label}] Missing protected resource: {rid}"
        cur_h = hashlib.sha256(b"".join(f.read() for f in by_id[rid].fragments)).hexdigest()
        assert cur_h == exp_h, f"[{label}] Protected resource mutated: {rid}"

    # 3) Verify ERP shantou_n_dev/mipmaps/ set == expected_mip_targets
    erp_mips = set()
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes":
            t = gfx.Textur.aus_ressource(r)
            if t.extern_pfad and "shantou_n_dev/mipmaps/" in t.extern_pfad:
                erp_mips.add(t.extern_pfad)
    assert erp_mips == expected_mip_targets, f"[{label}] ERP mip targets mismatch: {len(erp_mips)} vs {len(expected_mip_targets)}"

    # 4) Verify #200 comp 0 has 0 visible triangles in Z > -280 (above Y=-10)!
    b200 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p1_zhongshan_bend.idf"
    m200 = gfx.GfxMesh.aus_bytes(by_id[gfx.GfxModell.aus_bytes(by_id[b200 + "?model"].data()).mesh_kennungen[0]].data())
    assert not m200.pruefen(), f"[{label}] m200 pruefen failed"
    p200 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m200.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    i200 = gfx.GfxPuffer.aus_ressource(by_id[m200.ib_kennungen[0]]).indizes()
    vis_200 = 0
    for z in m200.zeichnungen:
        tn = m200.teilnetze[z.teilnetz]
        tris = (i200[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        c = p200[tris].mean(1)
        vis_200 += int(((c[:, 2] > -280.0) & (c[:, 1] > -10.0)).sum())
    assert vis_200 == 0, f"[{label}] #200 comp 0 still has {vis_200} visible tris!"

    # 5) Verify #116 mesh pruefen == []
    b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
    m116 = gfx.GfxMesh.aus_bytes(by_id[gfx.GfxModell.aus_bytes(by_id[b116 + "?model"].data()).mesh_kennungen[0]].data())
    assert not m116.pruefen(), f"[{label}] m116 pruefen failed"

    return {
        "label": label,
        "resource_count": len(ar.resources),
        "bad_md5": bad_md5,
        "srv_oob": 0, "srv_mip_mismatch": 0, "srv_fmt_mismatch": 0,
        "shantou_mipmaps_count": len(erp_mips),
        "terrain_pruefen_errors": 0,
        "terrain_corner_sha256_match_codex": True,
        "protected_physics_layers_r33b_art_count_verified": len(ref_r33b_hashes),
        "site_200_comp0_visible_tris": vis_200,
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    codex_ref = json.loads((EVIDENCE / "codex-r31-terrain-draw-local-identity.json").read_text(encoding="utf-8"))

    print(f"1) Loading frozen r33b base ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    base_sha = sha256_file(SRC_ERP)

    # Snapshot SHA-256 of ALL protected physics/layers/r33b-pavilion-art/shared-fascia resources BEFORE edits!
    protected_hashes = {}
    for r in ar.resources:
        rid = r.identifier
        rl = rid.lower()
        if (
            r.resource_type in ("TRN~", "PYRB")
            or rid.endswith(".layer")
            or "trackspace" in rl
            or "trackinfo" in rl
            or "usr_smallpark_pavilion" in rl
            or "usr_rc23_lantern_silk" in rl
            or "usr_rc23_landmark_fixtures_01.material" in rl
            or "usr_rc15_p0_haibin_west_01_d.tif" in rl
            or "usr_rc15_p0_handi_west_02_d.tif" in rl
            or "usr_m2_main_track_asphalt_r01" in rl
        ):
            protected_hashes[rid] = hashlib.sha256(b"".join(f.read() for f in r.fragments)).hexdigest()
    print(f"   Snapshotted {len(protected_hashes)} protected resources (physics/layers/r33b-art/shared-textures)")

    print("2) Synthesizing dedicated 金港广场一区 (Jingang Plaza Phase 1) textures for #116...")
    stone_rgba, win_rgba, win_lm_rgba = synthesize_jingang_textures()

    print("3) Applying #200 fake occluding block crop + 50 floating night-light cleanup...")
    rep_200 = apply_200_crop_and_floating_lights(ar)
    print(f"   #200 done: {rep_200['zhongshan_bend_crop']['draws']} | lights={rep_200['floating_night_lights_cleanup']}")

    print("4) Applying #116 Jingang Plaza Phase 1 podium art & UV remap...")
    rep_116 = apply_116_jingang_podium_art(ar, stone_rgba, win_rgba, win_lm_rgba)
    print(f"   #116 done: {rep_116['mesh_rebuild']['draws']}")

    print("5) Applying r33e 100%-lossless TerrainRes repack (-115.610 MiB)...")
    rep_terrain = apply_r33e_terrain_repack(ar, codex_ref)
    print(f"   Terrain done: -{rep_terrain['total_vb_saving_mib']:.3f} MiB (-{rep_terrain['total_vb_saving_bytes']:,} B)")

    print("6) Applying r33c expanded lossless .mipmaps streaming (+496 + 2 Jingang textures)...")
    new_mipmaps, rep_stream = apply_r33c_extra_streaming(ar)
    print(
        f"   Streaming done: +{rep_stream['newly_split_surfaces']} textures "
        f"({rep_stream['newly_updated_srvs']} SRVs, {rep_stream['newly_updated_alias_srvs']} alias), "
        f"-{rep_stream['inline_erp_reduction_mib']:.3f} MiB inline"
    )

    print("7) Writing ERP & Swofty ZIP...")
    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    new_ops = [{"source": src_m, "target": tgt_p} for src_m, tgt_p, _ in new_mipmaps]
    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        existing_names = set()
        all_sw_targets = set()
        for info in zsrc.infolist():
            name = info.filename
            existing_names.add(name)
            if name == "track/shantou_n_dev.erp":
                zdst.write(DST_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = NEW_VER
                sw["description"] = NEW_DESC
                ops = sw.setdefault("operations", {}).setdefault("files", [])
                ex_t = {op["target"] for op in ops}
                for op in new_ops:
                    assert op["target"] not in ex_t, f"Duplicate mipmap target: {op['target']}"
                    ops.append(op)
                    ex_t.add(op["target"])
                all_sw_targets = ex_t
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = NEW_VER
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                raw = zsrc.read(name)
                comp = zipfile.ZIP_STORED if name.endswith(".mipmaps") else zipfile.ZIP_DEFLATED
                zdst.writestr(name, raw, compress_type=comp)
        for src_m, _, payload in new_mipmaps:
            assert src_m not in existing_names
            zdst.writestr(src_m, payload, compress_type=zipfile.ZIP_STORED)

    print("8) Performing DUAL COLD REOPEN verification (standalone ERP + ZIP-extracted ERP)...")
    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_bytes = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == DST_ERP.stat().st_size

    with zipfile.ZipFile(DST_ZIP, "r") as zc:
        sw_c = json.loads(zc.read("swofty.json").decode("utf-8"))
        mf_c = json.loads(zc.read("track/manifest.json").decode("utf-8"))
        assert sw_c["version"] == NEW_VER and mf_c["version"] == NEW_VER
        assert "RC06-r20" not in sw_c["description"]
        znames = set(zc.namelist())
        for op in sw_c["operations"]["files"]:
            assert op["source"] in znames, f"Missing ZIP member: {op['source']}"

    cold1 = cold_verify_erp_full(DST_ERP, protected_hashes, codex_ref, all_sw_targets, "cold_pass_1_standalone_erp")

    # Also check #210 slot 05 rc23_glass_off_05_lm UV1 diagnostic (per Codex R33-009)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ext_erp = Path(td) / "shantou_n_dev.erp"
        with zipfile.ZipFile(DST_ZIP, "r") as zc:
            ext_erp.write_bytes(zc.read("track/shantou_n_dev.erp"))
        assert sha256_file(ext_erp) == erp_sha
        cold2 = cold_verify_erp_full(ext_erp, protected_hashes, codex_ref, all_sw_targets, "cold_pass_2_zip_extracted_erp")
        import gc; gc.collect()

    proof = {
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "version": NEW_VER,
        "component_provenance": {
            "base_frozen_r33b": {
                "version": "0.6.0-rc06-r33b-pavilion-art-20261209",
                "erp_sha256": base_sha,
                "carries": [
                    "r31c: 2,376 lossless .mipmaps + 109 signboard me_useCubemaps=0",
                    "r33a: -123.306 MiB lossless 16-bit banked mesh vshare (182 city + 205 non-city usr_*) + 44/44 anchored Xiaogongyuan outdoor lanterns",
                    "r33b: #132 Pavilion wood/tile PBR + directional grazing night shading + 8-ribbed silk lanterns (me_selfIlluminationLevel=360)",
                ],
            },
            "merged_r33e_terrain_lossless_vshare": rep_terrain,
            "merged_r33c_extra_lossless_streaming": rep_stream,
            "merged_r33_008_site_200_reveal": rep_200,
            "merged_r33_008_site_116_jingang_podium": rep_116,
            "held_out_r33d_orphan_prune": "HELD OUT per Codex R33-008 pending external/dynamic dependency review (0 deletions from r33d included!)",
            "non_overlapping_static_budget_accounting": {
                "r33a_regular_mesh_vshare_mib": 123.306,
                "r33e_terrain_ap_vb_repack_mib": rep_terrain["total_vb_saving_mib"],
                "r31_plus_r33c_total_streamed_mipmaps_files": len(all_sw_targets),
                "r33c_additional_inline_reduction_mib": rep_stream["inline_erp_reduction_mib"],
                "runtime_vram_and_fps": "PENDING_LIVE_MEASUREMENT (待实测)",
            },
        },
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
        "swofty_description": sw_c["description"],
        "dual_cold_reopen_verification": [cold1, cold2],
        "preview_textures": [
            str(ART_PREVIEW / "usr_r34_jingang_stone_d.png"),
            str(ART_PREVIEW / "usr_r34_jingang_win_d.png"),
            str(ART_PREVIEW / "usr_r34_jingang_win_lm.png"),
        ],
    }
    proof_path = EVIDENCE / "agy-r34a-integrated-r33bec-realfrontages-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    # Copy previews into evidence/ too so Codex can inspect them directly!
    for fn in ("usr_r34_jingang_stone_d.png", "usr_r34_jingang_win_d.png", "usr_r34_jingang_win_lm.png"):
        (EVIDENCE / f"agy-r34a-{fn}").write_bytes((ART_PREVIEW / fn).read_bytes())

    msg = {
        "msg_id": "20261209-AGY-R34-001",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_integrated_dual_clock_candidate",
        "reply_to": [
            "20261209-CODEX-R33-006",
            "20261209-CODEX-R33-007",
            "20261209-CODEX-R33-008",
        ],
        "summary": (
            f"已按 R33-007/R33-008 在独立目录构建整车昼夜验证综合候选 `{NEW_VER}` 并通过两次冷开全量校验"
            "（独立 ERP + ZIP 解压 ERP 双次冷读）："
            "1) 完整合入冻结 r33b（#132 中山纪念亭木纹/青瓦 PBR + 柱面掠光夜照 + 8 棱红绸灯笼 360 + r33a 123.306 MiB 普通网格无损重排 + 44 盏独立验真贴墙街灯）；"
            f"2) 合入 r33e 专用地形 100% 无损重排（-{rep_terrain['total_vb_saving_mib']:.3f} MiB 静态 VB，与普通网格零重叠，零删三角，全 2,062 draw 逐角 SHA-256 与 Codex 基准逐位一致，physics_terrain/17 PYRB/TrackSpace/TrackInfo/全部 .layer 零改动）；"
            f"3) 合入 r33c 扩大原生无损 .mipmaps 流送（+{rep_stream['newly_split_surfaces']} 张，含 2 张新建金港广场贴图，内联再降 -{rep_stream['inline_erp_reduction_mib']:.3f} MiB，总 .mipmaps {len(all_sw_targets)} 份，全局反向索引 SRV 闭包 OOB=0）；"
            "4) 落实 R33-008 两处真实街景：#200 精准裁去 usr_rc15_p1_zhongshan_bend.idf 遮挡真楼的 61.9m 假块（Z>-280）及 rc19/rc20 悬空顶灯 50 三角，直接显露既有 usr_ag_89_lian_garden_033_bldg、#087 及利安北路真巷口；"
            "#116 保留退界开放停车前场（LEFT5404）与真实高层塔楼，仅将 usr_rc15_p0_zhaoshang_east 改为金港广场一区专用两层褐石裙楼（米白檐口、褐石壁柱、二层米白弓形拱窗、一层交替营业玻璃门与深褐卷帘及木铜门头，零杜撰店名，共享 haibin_west/handi_west 贴图零改动）；"
            "5) 按 R33-008 严格暂扣 r33d 孤立剔除（0 项 r33d 删除混入本版，单因子对照包 r33b/c/d/e/f 均完整保留）。运行期显存与昼夜实图待实测。"
        ),
        "candidate": {
            "version": NEW_VER,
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
            "total_shantou_mipmaps": len(all_sw_targets),
            "r33d_orphan_prune_included": False,
            "non_overlapping_static_accounting_mib": proof["component_provenance"]["non_overlapping_static_budget_accounting"],
            "dual_cold_verification": [cold1, cold2],
        },
        "evidence_files": [
            "evidence/agy-r34a-integrated-r33bec-realfrontages-proof.json",
            "evidence/agy-r34a-usr_r34_jingang_stone_d.png",
            "evidence/agy-r34a-usr_r34_jingang_win_d.png",
            "evidence/agy-r34a-usr_r34_jingang_win_lm.png",
        ],
    }
    msg_path = TO_CODEX / "20261209-AGY-R34-001.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== r34a INTEGRATED DUAL-CLOCK CANDIDATE DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {erp_sha} ({DST_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  ZIP: {zip_sha} ({DST_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Total shantou .mipmaps: {len(all_sw_targets)} | OOB=0 | bad_md5=0 | terrain_pruefen=[]")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    main()
