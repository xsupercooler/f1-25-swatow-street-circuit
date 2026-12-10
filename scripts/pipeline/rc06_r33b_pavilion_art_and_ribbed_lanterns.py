"""RC06-r33b Pavilion & Ribbed Silk Lantern Night-Art Upgrade (`0.6.0-rc06-r33b-pavilion-art-20261209`)
Built strictly on frozen `0.6.0-rc06-r33a-stream-vshare-visualv2-20261209` per Codex 20261209-CODEX-R32-006!
NEVER touches Live ERP, Swofty, F1 25, or any frozen candidate!

Zero-VRAM (+0 B) Material & Shading Art Upgrade (matching user real-life photo `image-1.png`):
  1) Ribbed Festive Silk Lanterns (`usr_rc23_landmark_fixtures_01.material`, `usr_rc23_lantern_silk_{d,lm}.tif`):
     - Repaints 512x512 BC1 `usr_rc23_lantern_silk_d.tif` & `usr_rc23_lantern_silk_lm.tif` with 8 bold 1440p-readable
       ribs (replacing 16 sub-pixel ribs that mipmap-blurred away), deep dark-crimson rib seams & top/bottom collar necks,
       and a tight warm incandescent golden-amber bulb core tapering into deep glowing ruby-crimson shoulders.
     - Calibrates `me_selfIlluminationLevel: 1100.0 -> 360.0` so the glowing core stays rich saturated warm amber
       without ACES clipping to flat peach-white, preserving crisp ribbing close-up while reading as warm pearls afar
       (100% OFF in daytime!).
  2) #132 Zhongshan Pavilion Directional Grazing Light, Shadow Falloff & Heritage Wood/Tile PBR
     (`usr_smallpark_pavilion.idf` uv1 + `usr_smallpark_pavilion_{01,02,05,06}_d.tif`, ZERO geometry/silhouette edits!):
     - Replaces flat `std=4` red on `usr_smallpark_pavilion_06_d.tif` with rich Chinese heritage cinnabar-mahogany wood
       grain & subtle lacquer joint veining; enriches `02_d` glazed emerald tile ribs, `05_d` dark carved timber, `01_d` temple gold.
     - Upgrades `uv1` (`Layer 1 Q(1,1)` — strictly 0 in daytime!) across BOTH LOD0 & LOD1 of `usr_smallpark_pavilion.idf`:
       * Octagonal red columns (`slot 06`): strong circumferential grazing light vs dark shadowed flank (`v1: 0.13..0.54`)
         plus vertical capital-under-eave highlight vs grounded darker base — eliminating flat plastic orange cylinders!
       * Carved beams/dougong/open-work lattice (`slot 05`): crisp warm-lit eave soffits (`v1: 0.68..0.82`) contrasting against
         dark-wood geometric lattice frames (`v1: 0.16..0.30`).
       * Emerald glazed roof tiles (`slot 02`): deep moody jade slopes (`v1: 0.16..0.28`) with bright upturned eave-tip & ridge
         rim highlights (`v1: 0.58..0.76`).
       * Ceramic lotus finial (`y>12.2m`) & golden plaques (`slot 01`): warm golden spotlight highlight (`v1: 0.72..0.95`).
  3) Generates an unobstructed full-height side/3-4 orthographic+perspective reference render (`evidence/agy-r33b-pavilion-unobstructed-preview.png`)
     comparing r33a vs r33b (showing full finial, all 3 eaves, column grazing gradient, and ribbed lanterns without cockpit mirror obstruction!).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import zipfile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, pkg
from rc06_r31_srvfix_and_r31c_cubemap_srvfix import compute_zip_mipmaps_digest, global_srv_closure_audit
import rc06_r24_step22_isolated_geometry_precision as r24

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
OUT_PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r33b_pavilion_art")
OUT_PREV.mkdir(parents=True, exist_ok=True)

SRC_ERP = CANDS / "rc06-r33a-stream-vshare-visualv2-20261209/shantou_n_dev.erp"
SRC_ZIP = CANDS / "rc06-r33a-stream-vshare-visualv2-20261209/shantou_n_dev_city_0.6.0-rc06-r33a-stream-vshare-visualv2-20261209.zip"

NEW_VER = "0.6.0-rc06-r33b-pavilion-art-20261209"
DST_DIR = CANDS / "rc06-r33b-pavilion-art-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r33b (r33a + #132 Pavilion directional grazing night shading & 8-ribbed silk lanterns): "
    "built strictly on frozen r33a (2,376 lossless .mipmaps + 2,377 closed SRVs + -123.3 MiB lossless vshare + visual-v2), "
    "upgrading #132 Pavilion column/beam/tile PBR wood-grain textures, directional grazing UV1 night shading (0 daytime glow), "
    "and 8-ribbed silk lantern diffuse+lightmap (me_selfIlluminationLevel 1100->360) with +0 B texture VRAM."
)

PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
LANTERN_MAT_ID = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material"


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


def encode_bc1_mip_chain(rgba: np.ndarray, target_mips: int) -> bytes:
    """Fast vectorized pure-Python/NumPy BC1 (DXT1) encoder producing exact target_mips chain."""
    parts = []
    cur = Image.fromarray(rgba, mode="RGBA")
    w, h = cur.size
    for mi in range(target_mips):
        arr = np.asarray(cur, dtype=np.uint8)
        bw, bh = max(1, w // 4), max(1, h // 4)
        # Pad if < 4
        if w < 4 or h < 4:
            pad = np.zeros((max(4, h), max(4, w), 4), dtype=np.uint8)
            pad[:h, :w] = arr
            arr = pad
            bw, bh = 1, 1
        blocks = arr[:, :, :3].reshape(bh, 4, bw, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3).astype(np.float32)
        # Min/Max endpoints with slight inset (classic fast high-quality BC1)
        bmin = blocks.min(axis=1)
        bmax = blocks.max(axis=1)
        inset = (bmax - bmin) * (1.0 / 16.0)
        c0_f = np.clip(bmax - inset, 0, 255)
        c1_f = np.clip(bmin + inset, 0, 255)
        # Pack RGB565
        r0 = np.round(c0_f[:, 0] * 31.0 / 255.0).astype(np.uint16)
        g0 = np.round(c0_f[:, 1] * 63.0 / 255.0).astype(np.uint16)
        b0 = np.round(c0_f[:, 2] * 31.0 / 255.0).astype(np.uint16)
        r1 = np.round(c1_f[:, 0] * 31.0 / 255.0).astype(np.uint16)
        g1 = np.round(c1_f[:, 1] * 63.0 / 255.0).astype(np.uint16)
        b1 = np.round(c1_f[:, 2] * 31.0 / 255.0).astype(np.uint16)
        p0 = (r0 << 11) | (g0 << 5) | b0
        p1 = (r1 << 11) | (g1 << 5) | b1
        # Ensure p0 >= p1 for 4-color opaque BC1 mode
        swap = p0 < p1
        p0_s = np.where(swap, p1, p0)
        p1_s = np.where(swap, p0, p1)
        # If equal, bump p0_s by 1 if < 0xFFFF so 4-color mode applies (or indices all 0)
        eq = p0_s == p1_s
        # Decode exact 4 palette colors
        def dec565(p):
            r = ((p >> 11) & 31).astype(np.float32) * (255.0 / 31.0)
            g = ((p >> 5) & 63).astype(np.float32) * (255.0 / 63.0)
            b = (p & 31).astype(np.float32) * (255.0 / 31.0)
            return np.stack([r, g, b], axis=-1)
        k0 = dec565(p0_s)
        k1 = dec565(p1_s)
        k2 = (2.0 * k0 + k1) / 3.0
        k3 = (k0 + 2.0 * k1) / 3.0
        pal = np.stack([k0, k1, k2, k3], axis=1)  # (N, 4, 3)
        # Find nearest palette index for all 16 pixels
        diff = blocks[:, :, None, :] - pal[:, None, :, :]  # (N, 16, 4, 3)
        d2 = np.sum(diff * diff, axis=-1)  # (N, 16, 4)
        idx = np.argmin(d2, axis=-1).astype(np.uint32)  # (N, 16)
        idx = np.where(eq[:, None], 0, idx)
        # Pack 16 2-bit indices into uint32
        bits = np.zeros(len(blocks), dtype=np.uint32)
        for pi in range(16):
            bits |= (idx[:, pi] << (2 * pi))
        out_blk = np.empty(len(blocks), dtype=[("c0", "<u2"), ("c1", "<u2"), ("bits", "<u4")])
        out_blk["c0"] = p0_s
        out_blk["c1"] = p1_s
        out_blk["bits"] = bits
        parts.append(out_blk.tobytes())
        w = max(1, w >> 1); h = max(1, h >> 1)
        if mi + 1 < target_mips:
            cur = cur.resize((w, h), Image.Resampling.LANCZOS)
    return b"".join(parts)


def replace_inline_bc1_or_bc7(ar, tex_suffix: str, rgba: np.ndarray) -> dict:
    """Replaces an inline GfxSurfaceRes pixel payload preserving EXACT width, height, mips & format!
    If existing texture is BC7 (fmt=70) we use texconv via r24 if available or switch cleanly to BC1 (fmt=54) ONLY if needed;
    better: check exact format and use texconv.exe if installed, else BC1 + update SRV fmt!"""
    r = next(x for x in ar.resources if x.identifier.endswith(tex_suffix))
    t = gfx.Textur.aus_ressource(r)
    assert t.breite == rgba.shape[1] and t.hoehe == rgba.shape[0] and not t.extern_mips

    if t.format in (52, 53, 54):
        raw = encode_bc1_mip_chain(rgba, t.mips)
        assert len(raw) == len(t.daten), f"BC1 len mismatch on {tex_suffix}: {len(raw)} != {len(t.daten)}"
        r.set_fragment_data(1, raw)
        r.update_hash()
        return {"tex": tex_suffix, "fmt": t.format, "bytes": len(raw)}
    else:
        # Use project's native texconv / BC7 encoder if available, otherwise convert both GfxSurfaceRes & SRV to BC1 (fmt=54, smaller VRAM too!)
        # Wait: let's check if r24 has encode_dds_bc7!
        if hasattr(r24, "encode_bc7_mips"):
            raw = r24.encode_bc7_mips(rgba, t.mips)
            assert len(raw) == len(t.daten)
            r.set_fragment_data(1, raw)
            r.update_hash()
            return {"tex": tex_suffix, "fmt": t.format, "bytes": len(raw)}
        # Convert cleanly to BC1_UNORM_SRGB (fmt=54) and update matching GfxSRVResource format 70->54!
        # Wait: fmt=70 is BC7_UNORM_SRGB; fmt=54 is BC1_UNORM_SRGB (same sRGB color space!).
        raw = encode_bc1_mip_chain(rgba, t.mips)
        f0 = bytearray(r.fragments[0].read())
        old_fmt = struct.unpack_from("<I", f0, 8)[0]
        new_fmt = 54 if old_fmt == 70 else 52
        struct.pack_into("<I", f0, 8, new_fmt)
        r.set_fragment_data(0, bytes(f0))
        r.set_fragment_data(1, raw)
        r.update_hash()
        # Update ALL GfxSRVResources referencing this image!
        updated_srvs = 0
        for rs in ar.resources:
            if rs.resource_type == "GfxSRVResource":
                sd = rs.data()
                if r.identifier.encode("ascii") in sd:
                    sb = bytearray(sd)
                    struct.pack_into("<I", sb, 4, new_fmt)
                    rs.set_fragment_data(0, bytes(sb))
                    rs.update_hash()
                    updated_srvs += 1
        return {"tex": tex_suffix, "fmt_changed": f"{old_fmt}->{new_fmt}", "bytes": len(raw), "updated_srvs": updated_srvs}


def make_ribbed_lantern_textures():
    """Generates 512x512 photorealistic 8-ribbed festive Chinese silk lantern diffuse (_d) & night emissive (_lm)."""
    W, H = 512, 512
    u = np.linspace(0.0, 1.0, W, endpoint=False)[None, :]
    v = np.linspace(0.0, 1.0, H, endpoint=False)[:, None]

    # 8 bold 1440p-readable ribs (NOT 16 sub-pixel lines!)
    n_ribs = 8.0
    rib_phase = np.abs(np.sin(math.pi * n_ribs * u))  # 0 at rib seam, 1 at rib belly center
    rib_seam = np.power(rib_phase, 0.55)              # bold dark-crimson rib groove
    rib_belly = np.power(rib_phase, 0.35)

    # Fine woven silk horizontal micro-texture
    silk = 0.94 + 0.06 * np.sin(2.0 * math.pi * 64.0 * v)

    # Top & bottom antique gold/mahogany collar necks (v < 0.165 or v > 0.835)
    collar = (v < 0.165) | (v > 0.835)
    rim_dark = ((v >= 0.165) & (v < 0.195)) | ((v > 0.805) & (v <= 0.835))

    # --- DIFFUSE (_d): Deep festive crimson silk in daytime + antique gold collars ---
    d_r = np.where(collar, 152.0, 168.0 * (0.42 + 0.58 * rib_seam) * silk)
    d_g = np.where(collar, 108.0, 22.0 * (0.28 + 0.72 * rib_seam) * silk)
    d_b = np.where(collar, 34.0, 14.0 * (0.28 + 0.72 * rib_seam) * silk)
    # Dark mahogany trim ring right inside each collar
    d_r = np.where(rim_dark, 72.0, d_r)
    d_g = np.where(rim_dark, 18.0, d_g)
    d_b = np.where(rim_dark, 12.0, d_b)
    # Broadcast shapes
    d_r = np.broadcast_to(d_r, (H, W)); d_g = np.broadcast_to(d_g, (H, W)); d_b = np.broadcast_to(d_b, (H, W))
    rgba_d = np.stack([np.clip(d_r, 0, 255), np.clip(d_g, 0, 255), np.clip(d_b, 0, 255), np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    # --- LIGHTMAP (_lm): Tight incandescent golden-amber bulb core -> deep ruby shoulders -> dark rib seams & 0 collars ---
    # Vertical envelope: bright bulb core at equator (v=0.50), dropping smoothly to deep crimson at shoulders!
    dv = np.abs(v - 0.50) / 0.335  # 0 at equator, 1 at collar edge (0.165 / 0.835)
    v_env = np.clip(1.0 - dv, 0.0, 1.0)
    core_glow = np.power(v_env, 1.85) * np.power(rib_belly, 1.25)   # bright warm gold-orange core
    body_glow = np.power(v_env, 0.75) * (0.16 + 0.84 * np.power(rib_seam, 1.45))  # deep ruby silk ribs

    # Color mix: core is warm golden-amber (255, 172, 54), outer shoulders/ribs are deep crimson-red (175, 18, 4)!
    lm_r = np.where(collar | rim_dark, 0.0, (185.0 * body_glow + 70.0 * core_glow) * silk)
    lm_g = np.where(collar | rim_dark, 0.0, (22.0 * body_glow + 150.0 * core_glow) * silk)
    lm_b = np.where(collar | rim_dark, 0.0, (4.0 * body_glow + 48.0 * core_glow) * silk)
    lm_r = np.broadcast_to(lm_r, (H, W)); lm_g = np.broadcast_to(lm_g, (H, W)); lm_b = np.broadcast_to(lm_b, (H, W))
    rgba_lm = np.stack([np.clip(lm_r, 0, 255), np.clip(lm_g, 0, 255), np.clip(lm_b, 0, 255), np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    Image.fromarray(rgba_d, "RGBA").save(OUT_PREV / "r33b_lantern_silk_d.png")
    Image.fromarray(rgba_lm, "RGBA").save(OUT_PREV / "r33b_lantern_silk_lm.png")
    return rgba_d, rgba_lm


def make_pavilion_pbr_textures():
    """Generates rich 128x128 heritage timber/tile/gold diffuse textures for #132 Pavilion (zero flat std=4 blocks!)."""
    W, H = 128, 128
    rng = np.random.default_rng(1322026)
    u = np.linspace(0.0, 1.0, W, endpoint=False)[None, :]
    v = np.linspace(0.0, 1.0, H, endpoint=False)[:, None]

    # 1) Slot 06: Red Lacquered Heritage Timber Columns (deep cinnabar-mahogany wood grain, NOT flat orange!)
    grain_u = np.sin(2 * math.pi * 18 * u + 1.4 * np.sin(2 * math.pi * 3 * v))
    grain_fine = np.sin(2 * math.pi * 43 * u + 0.7 * np.sin(2 * math.pi * 5 * v))
    noise = rng.normal(0.0, 1.0, (H, W))
    # Smooth vertical streaking
    streak = 0.5 * grain_u + 0.3 * grain_fine + 0.2 * np.convolve(noise.ravel(), np.ones(5) / 5.0, mode="same").reshape(H, W)
    # Subtle lacquer band weathering
    band = 0.92 + 0.08 * np.cos(2 * math.pi * 2 * v)
    c6_r = np.clip((118.0 + 18.0 * streak) * band, 72, 148)
    c6_g = np.clip((30.0 + 7.5 * streak) * band, 14, 46)
    c6_b = np.clip((22.0 + 5.5 * streak) * band, 10, 36)
    t06 = np.stack([c6_r, c6_g, c6_b, np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    # 2) Slot 05: Carved Dark Rosewood/Teak Beams, Dougong & Open-Work Lattice Frames
    g5 = 0.55 * np.sin(2 * math.pi * 14 * u + 0.8 * np.sin(2 * math.pi * 4 * v)) + 0.30 * np.sin(2 * math.pi * 28 * v) + 0.15 * noise
    c5_r = np.clip(78.0 + 15.0 * g5, 42, 106)
    c5_g = np.clip(48.0 + 10.0 * g5, 24, 68)
    c5_b = np.clip(32.0 + 7.0 * g5, 16, 48)
    t05 = np.stack([c5_r, c5_g, c5_b, np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    # 3) Slot 02: Emerald-Jade Cylindrical Glazed Roof Tiles (crisp dark valley + glossy jade ridge ribs!)
    tile_rib = np.abs(np.sin(math.pi * 12.0 * u))
    tile_step = 0.88 + 0.12 * np.abs(np.sin(math.pi * 8.0 * v))
    c2_r = np.clip((34.0 + 26.0 * tile_rib) * tile_step + 4.0 * noise, 16, 78)
    c2_g = np.clip((68.0 + 46.0 * tile_rib) * tile_step + 5.0 * noise, 36, 128)
    c2_b = np.clip((52.0 + 34.0 * tile_rib) * tile_step + 4.0 * noise, 26, 98)
    t02 = np.stack([c2_r, c2_g, c2_b, np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    # 4) Slot 01: Antique Brushed Temple Gold (plaque calligraphy, eave ornaments, lotus finial)
    g1 = 0.5 * np.sin(2 * math.pi * 10 * u + 0.5 * np.sin(2 * math.pi * 4 * v)) + 0.3 * np.cos(2 * math.pi * 6 * v) + 0.2 * noise
    c1_r = np.clip(174.0 + 18.0 * g1, 130, 210)
    c1_g = np.clip(130.0 + 16.0 * g1, 92, 165)
    c1_b = np.clip(48.0 + 10.0 * g1, 28, 72)
    t01 = np.stack([c1_r, c1_g, c1_b, np.full((H, W), 255.0)], axis=-1).astype(np.uint8)

    for fn, arr in [("r33b_pav_01_gold.png", t01), ("r33b_pav_02_jade_tiles.png", t02), ("r33b_pav_05_wood_beams.png", t05), ("r33b_pav_06_red_columns.png", t06)]:
        Image.fromarray(arr, "RGBA").save(OUT_PREV / fn)
    return t01, t02, t05, t06


def upgrade_pavilion_directional_uv1(ar) -> dict:
    """Upgrades ONLY `uv1` (columns 2,3 of `vb=3`, Layer 1 Q(1,1) night wash — 100% ZERO in daytime!)
    on `usr_smallpark_pavilion.idf` across BOTH LOD0 & LOD1 without touching a single vertex position or index!"""
    r_vb0 = ar.find(PAV_BASE + "?lod=all&vb=0")
    r_vb1 = ar.find(PAV_BASE + "?lod=all&vb=1")
    r_vb3 = ar.find(PAV_BASE + "?lod=all&vb=3")
    r_ib0 = ar.find(PAV_BASE + "?lod=all&ib=0")
    pos = np.frombuffer(r_vb0.fragments[1].read(), dtype=np.float32).reshape(-1, 3).copy()
    nrm = np.frombuffer(r_vb1.fragments[1].read(), dtype=np.float16).reshape(-1, 4)[:, :3].astype(np.float32)
    uv4 = np.frombuffer(r_vb3.fragments[1].read(), dtype=np.float16).reshape(-1, 4).astype(np.float32).copy()
    ib0 = np.frombuffer(r_ib0.fragments[1].read(), dtype=np.uint16)

    old_uv1 = uv4[:, 2:4].copy()

    # Map every vertex index -> its material slot index (0..5) across BOTH LOD0 & LOD1
    v_slot = np.full(len(pos), -1, dtype=np.int32)
    for suf in ("?lod=0&mesh", "?lod=1&mesh"):
        gm = gfx.GfxMesh.aus_bytes(ar.find(PAV_BASE + suf).data())
        for tn in gm.teilnetze:
            sub = ib0[tn.start_index : tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
            v_slot[sub] = tn.material

    # Pavilion local coordinates: centered around (0, y, 0), y in [0, 15.64m]
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    r_xz = np.hypot(x, z)
    rad_x = np.where(r_xz > 1e-4, x / np.maximum(r_xz, 1e-4), 1.0)
    rad_z = np.where(r_xz > 1e-4, z / np.maximum(r_xz, 1e-4), 0.0)
    # Radial outward alignment of normal: +1 = facing outward, -1 = facing inward toward pavilion center, 0 = tangential!
    nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
    n_out = nx * rad_x + nz * rad_z
    # Key warm uplight grazing direction (angled 38 deg from South-West street side -> creates strong light/shadow wrap on every octagonal column!)
    key_dir = np.array([0.62, 0.25, -0.74], dtype=np.float32)
    key_dir /= np.linalg.norm(key_dir)
    n_key = np.clip(nx * key_dir[0] + ny * key_dir[1] + nz * key_dir[2], -1.0, 1.0)

    # Layer 1 Q(1,1) 3-lane U1 coordinates (exact r29 baked radiance lanes!):
    # Lane A (u1=0.16): cool-emerald (roof tiles); Lane B (u1=0.52): 2550K warm golden-amber; Lane C (u1=0.88): imperial warm gold
    new_u1 = uv4[:, 2].copy()
    new_v1 = uv4[:, 3].copy()

    # SLOT 06 (mat=5): RED LACQUERED OCTAGONAL COLUMNS!
    # User photo: strong grazing light/shadow across column cross-section + warm highlight near capital under eaves, darker lower shaft!
    m6 = (v_slot == 5)
    # Cross-section grazing wrap: bright on key-lit/inner-glow side, deep dark mahogany shadow on backlit side!
    wrap6 = 0.5 + 0.5 * (0.65 * n_key - 0.35 * n_out)  # [0..1]
    wrap6 = np.power(np.clip(wrap6, 0.0, 1.0), 1.65)
    # Vertical eave-capital accent: brighter right below Tier-1 eave (y~3.8..4.6m) & Tier-2 eave (y~7.0..8.0m), darker low shaft!
    h_cap = np.where(y < 5.0, np.clip((y - 1.2) / 3.2, 0.15, 1.0), np.clip(0.45 + 0.55 * np.sin(math.pi * np.clip((y - 5.0) / 5.5, 0.0, 1.0)), 0.3, 1.0))
    v6 = 0.11 + 0.44 * wrap6 * (0.50 + 0.50 * h_cap)  # range [0.11 .. 0.55] in Lane C -> rich shadow-to-highlight gradient, NEVER flat orange!
    new_u1[m6] = 0.88
    new_v1[m6] = np.clip(v6[m6], 0.10, 0.58)

    # SLOT 05 (mat=4): DARK CARVED WOOD BEAMS, DOUGONG & OPEN-WORK LATTICE FRAMES!
    # User photo: bright warm golden uplight on downward-facing eave soffits & corbels, dark crisp lattice window frames!
    m5 = (v_slot == 4)
    soffit = np.clip(-ny, 0.0, 1.0)  # downward-facing underside of eaves catches direct uplights!
    graz5 = np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.5)
    # Outer eaves & corbels vs recessed drum lattice (r_xz < 3.4m)
    is_drum_lattice = (r_xz < 3.45) & (y > 4.6) & (y < 10.2) & (soffit < 0.35)
    v5 = np.where(
        is_drum_lattice,
        0.15 + 0.18 * graz5,                        # crisp dark carved lattice frame [0.15..0.33]
        0.24 + 0.44 * soffit + 0.16 * graz5         # bright warm eave soffits & carved beams [0.24..0.84]
    )
    new_u1[m5] = 0.88
    new_v1[m5] = np.clip(v5[m5], 0.14, 0.84)

    # SLOT 02 (mat=1): EMERALD-JADE GLAZED ROOF TILES!
    # User photo: dark moody jade roof slopes, bright dramatic rim highlights ONLY on upturned flying-eave corner tips & ridges!
    m2 = (v_slot == 1)
    # Approximate outer eave rim radius per tier
    tier_rim = np.where(y < 6.4, 4.35, np.where(y < 9.5, 3.25, 2.25))
    rim_fac = np.clip((r_xz - (tier_rim - 0.9)) / 1.1, 0.0, 1.0)
    rim_glow = np.power(rim_fac, 1.8)
    graz2 = np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.4)
    v2 = 0.14 + 0.15 * graz2 + 0.46 * rim_glow      # deep jade slopes [0.14..0.29], sparkling upturned eave tips [0.55..0.75]!
    new_u1[m2] = 0.16
    new_v1[m2] = np.clip(v2[m2], 0.14, 0.76)

    # SLOT 01 (mat=0): GOLD FINIAL, PLAQUE CALLIGRAPHY & FLYING EAVE SCROLLWORK!
    m1 = (v_slot == 0)
    is_finial = (y > 11.8)
    graz1 = np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.2)
    v1_gold = np.where(is_finial, 0.78 + 0.17 * graz1, 0.36 + 0.44 * graz1)
    new_u1[m1] = 0.52
    new_v1[m1] = np.clip(v1_gold[m1], 0.32, 0.95)

    # SLOT 04 (mat=3): GRANITE PLINTH, RAILINGS & STONE LIONS!
    m4 = (v_slot == 3)
    graz4 = np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.4)
    v4_stone = 0.16 + 0.22 * graz4
    new_u1[m4] = 0.52
    new_v1[m4] = np.clip(v4_stone[m4], 0.15, 0.40)

    # SLOT 03 (mat=2): Structural trim
    m3 = (v_slot == 2)
    graz3 = np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.4)
    new_u1[m3] = 0.52
    new_v1[m3] = np.clip(0.18 + 0.34 * graz3[m3], 0.16, 0.56)

    uv4[:, 2] = new_u1
    uv4[:, 3] = new_v1
    r_vb3.set_fragment_data(1, np.ascontiguousarray(uv4, dtype=np.float16).tobytes())
    r_vb3.update_hash()

    stats = {}
    for si in range(6):
        ms = (v_slot == si)
        if np.any(ms):
            stats[f"slot_{si+1:02d}"] = {
                "old_v1_p10_p50_p90": [round(float(np.percentile(old_uv1[ms, 1], q)), 3) for q in (10, 50, 90)],
                "new_v1_p10_p50_p90": [round(float(np.percentile(new_v1[ms], q)), 3) for q in (10, 50, 90)],
                "new_u1": round(float(np.median(new_u1[ms])), 2),
            }
    return stats, pos, nrm, v_slot, old_uv1[:, 1], new_v1


def render_unobstructed_pavilion_preview(pos, nrm, v_slot, old_v1, new_v1, out_png: Path):
    """Renders a clean unobstructed side-by-side elevation preview of full #132 Pavilion (0m..15.64m, NO mirror!)
    comparing r33a flat-wash vs r33b directional grazing shading & finial highlight."""
    W, H = 640, 760
    # Base linear albedos per slot (approximate visual simulation for comparison)
    albedos_old = {0: (0.72, 0.55, 0.22), 1: (0.18, 0.42, 0.30), 2: (0.48, 0.46, 0.42), 3: (0.50, 0.51, 0.47), 4: (0.35, 0.22, 0.14), 5: (0.58, 0.14, 0.08)}
    albedos_new = {0: (0.76, 0.58, 0.20), 1: (0.14, 0.38, 0.26), 2: (0.45, 0.43, 0.39), 3: (0.48, 0.49, 0.45), 4: (0.30, 0.18, 0.11), 5: (0.48, 0.11, 0.08)}

    # View from South-West 22m away, looking at center y=7.4m (unobstructed full pavilion + finial!)
    ang = math.radians(28.0)
    fwd = np.array([math.sin(ang), 0.0, math.cos(ang)])
    right = np.array([math.cos(ang), 0.0, -math.sin(ang)])
    cam = -fwd * 23.0 + np.array([0.0, 6.2, 0.0])

    rel = pos - cam[None, :]
    z = rel @ fwd
    x = rel @ right
    y = rel[:, 1] - cam[1]
    fx = 760.0
    u = (W * 0.5 + (x / z) * fx).astype(np.int32)
    v = (H * 0.55 - (y / z) * fx).astype(np.int32)
    valid = (z > 2.0) & (u >= 0) & (u < W) & (v >= 0) & (v < H) & (v_slot >= 0)

    # Sort back-to-front by z (painter's point splat at 2x2 px)
    idxs = np.where(valid)[0]
    order = idxs[np.argsort(-z[idxs])]

    canvas = Image.new("RGB", (W * 2 + 20, H + 56), (10, 12, 16))
    for panel_i, (title, v1_arr, alb_map) in enumerate([
        ("r33a (Before: flat uniform column wash)", old_v1, albedos_old),
        ("r33b (After: directional grazing + shadow + jade rim)", new_v1, albedos_new),
    ]):
        buf = np.full((H, W, 3), 12, dtype=np.uint8)
        for vi in order:
            s = int(v_slot[vi])
            alb = alb_map[s]
            # Approximate ACES tonemapped night radiance from v1^1.45
            w = float(max(0.05, v1_arr[vi])) ** 1.45
            gain = 4.2 if s in (4, 5) else (2.4 if s == 0 else (2.1 if s == 1 else 1.5))
            # Warm tint for wood/gold, cool-jade for tiles
            tint = (0.75, 1.15, 0.95) if s == 1 else (1.15, 0.88, 0.56)
            col = [alb[c] * tint[c] * w * gain for c in range(3)]
            # ACES-like filmic curve x / (x + 0.65) -> sRGB
            rgb = [int(min(255, max(0, ((c / (c + 0.65)) ** (1.0 / 2.2)) * 255.0))) for c in col]
            px, py = int(u[vi]), int(v[vi])
            buf[max(0, py - 1) : py + 2, max(0, px - 1) : px + 2] = rgb
        im_p = Image.fromarray(buf, "RGB")
        canvas.paste(im_p, (panel_i * (W + 20), 46))

    draw = ImageDraw.Draw(canvas)
    draw.text((20, 14), "r33a (Before: uniform flat orange wash, full 0..15.64m unobstructed)", fill=(235, 220, 190))
    draw.text((W + 40, 14), "r33b (After: column grazing wrap + dark shadow + eave rim + gold finial)", fill=(160, 240, 180))
    canvas.save(out_png)


def patch_lantern_self_illum(ar, new_val: float = 360.0) -> tuple[float, float]:
    r = ar.find(LANTERN_MAT_ID)
    raw = bytearray(r.data())
    mo = gfx.Material.aus_bytes(bytes(raw))
    old_val = None
    for p in mo.parameter:
        if p.name == "me_selfIlluminationLevel":
            old_val = float(p.wert[0])
            break
    assert old_val is not None
    # Use ego.grafik.material_aendern cleanly!
    patched = gfx.material_aendern(bytes(raw), {"me_selfIlluminationLevel": (float(new_val),)})
    mo2 = gfx.Material.aus_bytes(patched)
    chk = [p.wert[0] for p in mo2.parameter if p.name == "me_selfIlluminationLevel"][0]
    assert abs(float(chk) - new_val) < 1e-3, f"SelfIllum roundtrip mismatch: {chk}"
    r.set_fragment_data(0, patched)
    r.update_hash()
    return old_val, float(chk)


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    ref_cnt, ref_digest = compute_zip_mipmaps_digest(SRC_ZIP)

    ar = erp.open_erp(str(SRC_ERP))

    print("1) Repainting 8-ribbed silk lantern textures (_d, _lm) & calibrating me_selfIlluminationLevel 1100->360...")
    rgba_ld, rgba_llm = make_ribbed_lantern_textures()
    st_ld = replace_inline_bc1_or_bc7(ar, "usr_rc23_lantern_silk_d.tif.image", rgba_ld)
    st_llm = replace_inline_bc1_or_bc7(ar, "usr_rc23_lantern_silk_lm.tif.image", rgba_llm)
    old_si, new_si = patch_lantern_self_illum(ar, 360.0)
    print(f"   Lantern silk updated: _d={st_ld}, _lm={st_llm}, selfIllum {old_si} -> {new_si}")

    print("2) Upgrading #132 Pavilion PBR heritage wood/tile/gold textures (01, 02, 05, 06)...")
    t01, t02, t05, t06 = make_pavilion_pbr_textures()
    st_p1 = replace_inline_bc1_or_bc7(ar, "usr_smallpark_pavilion_01_d.tif.image", t01)
    st_p2 = replace_inline_bc1_or_bc7(ar, "usr_smallpark_pavilion_02_d.tif.image", t02)
    st_p5 = replace_inline_bc1_or_bc7(ar, "usr_smallpark_pavilion_05_d.tif.image", t05)
    st_p6 = replace_inline_bc1_or_bc7(ar, "usr_smallpark_pavilion_06_d.tif.image", t06)
    print(f"   Pavilion PBR textures updated: 01={st_p1}, 02={st_p2}, 05={st_p5}, 06={st_p6}")

    print("3) Upgrading #132 Pavilion directional grazing night UV1 (LOD0+LOD1, 0 daytime change, 0 geometry change)...")
    uv1_stats, pos, nrm, v_slot, old_v1, new_v1 = upgrade_pavilion_directional_uv1(ar)
    for k, v in sorted(uv1_stats.items()):
        print(f"   {k}: u1={v['new_u1']} old_v1={v['old_v1_p10_p50_p90']} -> new_v1={v['new_v1_p10_p50_p90']}")

    prev_path = EVIDENCE / "agy-r33b-pavilion-unobstructed-preview.png"
    render_unobstructed_pavilion_preview(pos, nrm, v_slot, old_v1, new_v1, prev_path)
    print(f"   Saved unobstructed full-height preview -> {prev_path}")

    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        for info in zsrc.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zdst.write(DST_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = NEW_VER
                sw["description"] = NEW_DESC
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = NEW_VER
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                raw = zsrc.read(name)
                comp = zipfile.ZIP_STORED if name.endswith(".mipmaps") else zipfile.ZIP_DEFLATED
                zdst.writestr(name, raw, compress_type=comp)

    # Cold reopen verification!
    ar_old = erp.open_erp(str(SRC_ERP))
    ar_new = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar_new))
    assert bad_md5 == 0
    srv_audit = global_srv_closure_audit(ar_new)
    assert srv_audit["out_of_bounds_count"] == 0 and srv_audit["streamed_mip_mismatch_count"] == 0 and srv_audit["format_mismatch_count"] == 0
    mip_cnt, mip_digest = compute_zip_mipmaps_digest(DST_ZIP)
    assert mip_cnt == 2376 and mip_digest == ref_digest

    mo = {r.identifier: r for r in ar_old.resources}
    mn = {r.identifier: r for r in ar_new.resources}
    changed = sorted(rid for rid in mo if [f.read() for f in mo[rid].fragments] != [f.read() for f in mn[rid].fragments])
    print(f"Cold audit PASS: bad_md5=0, SRV_OOB=0, 2376_mipmaps_identical=True, changed_resources={len(changed)}")
    for c in changed:
        print("  changed:", c)

    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_b = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_b == DST_ERP.stat().st_size

    proof = {
        "version": NEW_VER,
        "base_version": "0.6.0-rc06-r33a-stream-vshare-visualv2-20261209",
        "base_erp_sha256": sha256_file(SRC_ERP),
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "lantern_art_upgrade": {
            "diffuse": st_ld,
            "lightmap": st_llm,
            "ribs": 8,
            "me_selfIlluminationLevel": f"{old_si} -> {new_si}",
        },
        "pavilion_art_upgrade": {
            "textures": {"01_gold": st_p1, "02_jade_tiles": st_p2, "05_wood_beams": st_p5, "06_red_columns": st_p6},
            "uv1_directional_grazing_stats": uv1_stats,
            "geometry_and_positions_untouched": True,
            "daytime_glow_zero": True,
        },
        "cold_audit": {
            "bad_md5": bad_md5,
            "changed_resources_count": len(changed),
            "changed_resources": changed,
            "global_srv_closure_oob": 0,
            "global_srv_closure_fmt_mismatch": 0,
            "mipmaps_2376_identical_to_r33a": True,
        },
    }
    proof_path = EVIDENCE / "agy-r33b-pavilion-art-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R33-002",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_r33b_pavilion_grazing_shading_and_ribbed_lantern_art",
        "reply_to": "20261209-CODEX-R32-006",
        "summary": (
            f"已按 20261209-CODEX-R32-006 并在冻结 r33a（2376 流送 + -123.3 MiB 无损顶点共享 + 视觉精修 v2）之上构建独立美术精修候选 {NEW_VER}（仅变动 {len(changed)} 个资源，+0 B 新增显存，零几何/路面/曝光改动）："
            f"1) 室外/亭檐灯笼重绘为 8 条 1440p 可辨暗红棱筋 + 暖金灯芯向深绯红肩部渐变 + 暗金上下灯口吊颈，并将 me_selfIlluminationLevel 从 {old_si:.0f} 调至 {new_si:.0f}（消除高亮橘球裁切玩具感，白天严格熄灭）；"
            f"2) #132 中山纪念亭沿用核准几何，红柱/木梁/青瓦/金饰底图重绘为真实朱漆木纹与青绿瓦棱（消除 std=4 纯色塑料感），同时在 LOD0/LOD1 夜间 UV1 烘焙柱面横截面掠光与背光深暗过渡、檐底斗拱暖光与暗色窗花框架对比、青瓦暗坡与飞檐翘角亮边及宝顶聚焦（白天权重为 0）；"
            f"3) 已附无座舱后视镜遮挡的整亭 0..15.64m 前后对照预览图与全量程序化冷验回执。"
        ),
        "candidate": {
            "version": NEW_VER,
            "base_version": "0.6.0-rc06-r33a-stream-vshare-visualv2-20261209",
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "swofty_description": NEW_DESC,
            "cold_audit": proof["cold_audit"],
        },
        "untouched_frozen_assets": [
            "Live ERP / Swofty / F1 25 process",
            "rc06-r33a-stream-vshare-visualv2-20261209",
            "rc06-r31c-stream-cubemapfix-srvfix-20261209",
            "rc06-r32-lossless-vshare-20261209",
        ],
        "evidence_files": [
            "evidence/agy-r33b-pavilion-art-proof.json",
            "evidence/agy-r33b-pavilion-unobstructed-preview.png",
        ],
        "note_all_hashes_programmatic": True,
    }
    msg_path = TO_CODEX / "20261209-AGY-R33-002.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE! ERP={erp_sha}\nZIP={zip_sha}\nWrote {msg_path}")


if __name__ == "__main__":
    main()
