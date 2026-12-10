"""Synthesize & visually preview all r35b art assets BEFORE building r35b:
  1) B235 南粤大厦 North-Face 2016 architectural facade (512x512 diffuse + satin surface)
  2) #030 Yuemei Rd authentic 2020 yellow-slat streetfront (black-panel red 邵氏牙科 + plain yellow slats + tea bay)
  3) Minzu Rd 3304m 美宜佳 MEIYIJIA authentic red/white curved signboard + slender E2 core
  4) Fuping Rd 3949m 小刀电动车 & 宋英理发店 authentic signboards + slender E2 cores
  5) Layer 3 ZERO-VRAM HDR Night Wall-Wash Lightmap preview (Anping South Arcades + #132 Zhongshan Pavilion)
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35b_art")
OUT.mkdir(parents=True, exist_ok=True)


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc"]
    )
    for c in cands:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def make_b235_north_facade() -> tuple[np.ndarray, np.ndarray]:
    """512x512 north-facing tower facade of 南粤大厦 (B235, 28..58m) matching 2016 street view
    (`132-axis-street-20160306...jpg` & `codex-r34p-nanyue-street-and-driver.jpg`):
    - Left solid white architectural aluminum cladding pier (with clean architectural panel joints)
    - Center-left deep dark blue-gray recessed vertical glass shaft
    - Center-right 14 neat horizontal office window rows framed by crisp white aluminum spandrels
    - Right solid white aluminum pier + stepped white parapet crown
    - Smooth satin cladding roughness (`metal=0.14, rough=0.36`, zero harsh metal blotches!)."""
    W = H = 512
    rng = np.random.default_rng(2352016)
    # Base clean cool-white/silver architectural aluminum cladding (matches daylight & midnight balanced luminance)
    base = np.full((H, W, 4), (196, 200, 204, 255), dtype=np.uint8)
    srf = np.full((H, W, 4), (218, 102, 36, 255), dtype=np.uint8)  # AO~0.85, rough~0.40, metal~0.14

    # Subtle architectural cladding panel grid (32px x 24px aluminum cassette seams, NOT noisy blotches!)
    for y in range(0, H, 24):
        base[y : y + 1, :, :3] = (164, 168, 174)
    for x in range(0, W, 32):
        base[:, x : x + 1, :3] = (174, 178, 184)
    # Very gentle panel-to-panel tonal variation (+-3 RGB)
    for py in range(0, H, 24):
        for px in range(0, W, 32):
            dv = int(rng.integers(-3, 4))
            sl = base[py + 1 : min(H, py + 24), px + 1 : min(W, px + 32), :3].astype(np.int16) + dv
            base[py + 1 : min(H, py + 24), px + 1 : min(W, px + 32), :3] = np.clip(sl, 160, 215).astype(np.uint8)

    im = Image.fromarray(base, "RGBA")
    dr = ImageDraw.Draw(im)
    im_s = Image.fromarray(srf, "RGBA")
    drs = ImageDraw.Draw(im_s)

    # Top crown parapet band (v in [0..46px]) stays clean solid white aluminum with subtle horizontal coping lines
    dr.rectangle([0, 0, W, 44], fill=(204, 208, 212, 255))
    dr.line([(0, 44), (W, 44)], fill=(138, 144, 152, 255), width=2)
    dr.line([(0, 18), (W, 18)], fill=(168, 174, 180, 255), width=1)

    # Zone 1: Left solid white aluminum cladding wall (`x in [0..162]`) — authentic solid white side pier!
    # Vertical architectural reveal seam separating left solid wall from vertical glass shaft
    dr.rectangle([156, 44, 164, H], fill=(142, 148, 156, 255))

    # Zone 2: Center-left deep dark blue-gray vertical glass window shaft (`x in [164..216]`)
    dr.rectangle([164, 48, 216, H - 10], fill=(38, 52, 66, 255))
    drs.rectangle([164, 48, 216, H - 10], fill=(195, 58, 24, 255))  # smooth glossy glass
    # Narrow vertical aluminum mullion + horizontal floor transoms inside the vertical shaft
    dr.rectangle([188, 48, 192, H - 10], fill=(110, 122, 134, 255))
    for y in range(60, H - 10, 30):
        dr.rectangle([164, y, 216, y + 4], fill=(82, 94, 108, 255))

    # Narrow solid white structural column between vertical shaft and horizontal window wing (`x in [216..244]`)
    dr.rectangle([216, 44, 244, H], fill=(198, 202, 206, 255))
    dr.line([(216, 44), (216, H)], fill=(138, 144, 152, 255), width=2)
    dr.line([(244, 44), (244, H)], fill=(138, 144, 152, 255), width=2)

    # Zone 3: Center-right 14 neat horizontal rows of recessed blue-gray office windows (`x in [248..426]`)
    # with crisp white aluminum spandrel bands & vertical mullions (matches 2016 street view!)
    n_rows = 14
    y_top, y_bot = 52, H - 12
    row_h = (y_bot - y_top) / n_rows
    for r_i in range(n_rows):
        ry0 = int(round(y_top + r_i * row_h))
        ry1 = int(round(ry0 + row_h * 0.54))  # dark blue-gray glass ribbon (~54% of floor height)
        # Deep recessed lintel shadow line
        dr.rectangle([248, ry0, 426, ry0 + 2], fill=(22, 30, 38, 255))
        # Dark blue-gray office glass panes (subtle cool slate reflection variation)
        for c_i in range(6):
            cx0 = 248 + c_i * 30
            cx1 = min(426, cx0 + 27)
            shade = int(rng.integers(-6, 7))
            col = (max(24, 42 + shade), max(34, 58 + shade), max(46, 74 + shade), 255)
            dr.rectangle([cx0, ry0 + 2, cx1, ry1], fill=col)
            drs.rectangle([cx0, ry0 + 2, cx1, ry1], fill=(190, 52, 22, 255))
            # Thin crisp mullion between window bays
            dr.rectangle([cx1, ry0, min(426, cx1 + 3), ry1], fill=(132, 140, 148, 255))
        # Crisp white aluminum spandrel panel below each window row
        dr.line([(248, ry1), (426, ry1)], fill=(150, 156, 162, 255), width=1)

    # Zone 4: Right solid white architectural aluminum pier (`x in [430..512]`) + subtle second narrow vertical slot (`x in [446..464]`)
    dr.rectangle([426, 44, 444, H], fill=(196, 200, 204, 255))
    dr.rectangle([444, 52, 464, H - 12], fill=(40, 54, 68, 255))
    drs.rectangle([444, 52, 464, H - 12], fill=(195, 58, 24, 255))
    for y in range(66, H - 12, 32):
        dr.rectangle([444, y, 464, y + 4], fill=(92, 102, 114, 255))

    return np.asarray(im, dtype=np.uint8), np.asarray(im_s, dtype=np.uint8)


def make_b030_2020_authentic_signs() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Authentic 2020 #030 Yuemei Rd ground-floor continuous corrugated golden-yellow aluminum lintel
    (`reference-front-20201101.jpg`):
      - Panel A (left active dental shop): matte black inset panel with bold crimson-red `邵氏牙科` + yellow slat edge
      - Panel B (plain yellow corrugated aluminum slats + phone number `电话: 183443...` / quiet residential lintel)
      - Panel C (right tea shop bay): yellow corrugated aluminum slats with red calligraphy `茗香茶业`"""
    W, H = 512, 128

    def make_yellow_slats() -> Image.Image:
        im = Image.new("RGBA", (W, H), (206, 164, 34, 255))
        dr = ImageDraw.Draw(im)
        # Horizontal corrugated aluminum slat ribs (authentic 2020 Yuemei street lintel!)
        for y in range(0, H, 10):
            dr.rectangle([0, y, W, y + 6], fill=(214, 172, 38, 255))
            dr.rectangle([0, y + 7, W, y + 8], fill=(154, 118, 22, 255))
            dr.rectangle([0, y + 9, W, y + 9], fill=(182, 142, 28, 255))
        dr.rectangle([0, 0, W, 5], fill=(138, 106, 22, 255))
        dr.rectangle([0, H - 5, W, H], fill=(124, 94, 18, 255))
        return im

    # Panel A: Left bay — black inset box with bold crimson-red `邵氏牙科` + yellow phone strip on right!
    im_a = make_yellow_slats()
    dra = ImageDraw.Draw(im_a)
    dra.rectangle([18, 10, 326, H - 10], fill=(24, 24, 28, 255), outline=(140, 108, 24, 255), width=2)
    f_big = load_font(66, bold=True)
    for ch, cx in (("邵", 36), ("氏", 106), ("牙", 176), ("科", 246)):
        dra.text((cx + 2, 28), ch, font=f_big, fill=(75, 10, 10, 255))
        dra.text((cx, 26), ch, font=f_big, fill=(218, 34, 28, 255))
    f_sm = load_font(22, bold=True)
    dra.text((342, 54), "电话: 183443...", font=f_sm, fill=(38, 30, 16, 255))

    # Panel B: Quiet plain yellow corrugated slats (authentic closed/residential bays — ZERO repeated text!)
    im_b = make_yellow_slats()

    # Panel C: Right tea shop bay — yellow slats with classic red Chinese signage
    im_c = make_yellow_slats()
    drc = ImageDraw.Draw(im_c)
    f_tea = load_font(62, bold=True)
    for ch, cx in (("茗", 90), ("香", 176), ("茶", 262), ("庄", 348)):
        drc.text((cx + 2, 30), ch, font=f_tea, fill=(92, 18, 12, 255))
        drc.text((cx, 28), ch, font=f_tea, fill=(196, 30, 24, 255))

    return np.asarray(im_a), np.asarray(im_b), np.asarray(im_c)


def make_minzu_meiyijia() -> np.ndarray:
    """512x128 authentic Minzu Rd 3304m curved-corner `美宜佳 MEIYIJIA` red-backing white-letter signboard."""
    W, H = 512, 128
    im = Image.new("RGBA", (W, H), (186, 26, 28, 255))
    dr = ImageDraw.Draw(im)
    # Subtle glossy red fascia trim bands (matching 2021/2023 street photos!)
    dr.rectangle([0, 0, W, 10], fill=(142, 18, 20, 255))
    dr.rectangle([0, H - 14, W, H], fill=(224, 224, 226, 255))
    dr.rectangle([0, H - 18, W, H - 14], fill=(134, 18, 20, 255))
    # Iconic white circular `M` emblem on left-center
    dr.ellipse([54, 24, 126, 96], fill=(244, 244, 246, 255))
    dr.ellipse([62, 32, 118, 88], fill=(186, 26, 28, 255))
    f_m = load_font(44, bold=True)
    dr.text((71, 34), "M", font=f_m, fill=(248, 248, 250, 255))
    # Crisp bold white `美宜佳` + `MEIYIJIA`
    f_zh = load_font(56, bold=True)
    f_en = load_font(22, bold=True)
    dr.text((150, 28), "美宜佳", font=f_zh, fill=(248, 248, 250, 255))
    dr.text((346, 56), "MEIYIJIA", font=f_en, fill=(240, 240, 244, 255))
    return np.asarray(im, dtype=np.uint8)


def make_fuping_signs() -> tuple[np.ndarray, np.ndarray]:
    """512x128 authentic Fuping Rd 3949m `小刀电动车` (white slats + crimson red) & `宋英理发店` (espresso brown + warm gold)."""
    W, H = 512, 128
    # 1) 小刀电动车
    im_xd = Image.new("RGBA", (W, H), (226, 226, 222, 255))
    dr1 = ImageDraw.Draw(im_xd)
    for y in range(0, H, 14):
        dr1.line([(0, y), (W, y)], fill=(194, 194, 190, 255), width=1)
    dr1.rectangle([0, 0, W, 10], fill=(162, 24, 26, 255))
    dr1.rectangle([0, H - 10, W, H], fill=(162, 24, 26, 255))
    f_xd = load_font(62, bold=True)
    dr1.text((54, 28), "小刀", font=f_xd, fill=(188, 22, 24, 255))
    f_xd2 = load_font(48, bold=True)
    dr1.text((208, 38), "电动车", font=f_xd2, fill=(44, 44, 52, 255))

    # 2) 宋英理发店 (dark espresso brown fascia + warm gold characters, NO fabricated phone numbers!)
    im_sy = Image.new("RGBA", (W, H), (54, 42, 34, 255))
    dr2 = ImageDraw.Draw(im_sy)
    dr2.rectangle([6, 6, W - 6, H - 6], outline=(182, 152, 86, 255), width=2)
    f_sy = load_font(60, bold=True)
    dr2.text((76, 30), "宋英理发店", font=f_sy, fill=(224, 196, 124, 255))
    return np.asarray(im_xd, dtype=np.uint8), np.asarray(im_sy, dtype=np.uint8)


def make_anping_layer3_hdr_preview() -> Image.Image:
    """Preview the exact ZERO-VRAM Layer 3 HDR wall-wash gradient map for Anping South Arcades (`image-4.png`):
    14 bays horizontally (U=0..1) x height Y=0..11.2m vertically (V=0..1, bottom=0m, top=11.2m):
    - Ground colonnade (Y < 3.6m): cool dark shadow (0.08..0.14)
    - 2F sill (Y=4.55m) & 3F sill (Y=7.75m) & cornice (Y=10.55m): smooth 1/r^2 warm-gold upward cones on pilasters/walls
    - Recessed window cavities: deeply shadowed dark holes (0.04)!"""
    W, H = 512, 256
    u = np.linspace(0.0, 1.0, W, dtype=np.float32)
    y = np.linspace(11.2, 0.0, H, dtype=np.float32)  # top=11.2m, bottom=0.0m
    UU, YY = np.meshgrid(u, y)

    # Ambient baseline (soft nocturnal cool-neutral stone shadow)
    rad = np.zeros((H, W, 3), dtype=np.float32)
    rad[..., 0] = 0.06; rad[..., 1] = 0.065; rad[..., 2] = 0.075

    # 14 rhythmic facade bays
    n_bays = 14
    bay_pos = (np.arange(n_bays) + 0.5) / n_bays
    bay_w = 1.0 / n_bays
    for bi, bu in enumerate(bay_pos):
        du = (UU - bu) / (bay_w * 0.42)
        # 2F sill uplight cone (peaks at Y=4.60m, washes upward to Y=6.6m on sill & jambs!)
        dy2 = YY - 4.55
        up2 = np.where(dy2 >= -0.35, np.exp(-np.maximum(dy2, 0.0) / 0.85) * np.exp(-np.maximum(-dy2, 0.0) / 0.18), 0.0)
        cone2 = up2 * np.exp(-0.5 * (du / 0.85) ** 2)
        # 3F sill uplight cone (peaks at Y=7.75m, washes upward to Y=9.8m!)
        dy3 = YY - 7.75
        up3 = np.where(dy3 >= -0.35, np.exp(-np.maximum(dy3, 0.0) / 0.85) * np.exp(-np.maximum(-dy3, 0.0) / 0.18), 0.0)
        cone3 = up3 * np.exp(-0.5 * (du / 0.85) ** 2)
        # Top cornice soffit golden wash (peaks at Y=10.55m, washes downward under eaves!)
        dyc = 10.65 - YY
        cornice = np.where(dyc >= -0.25, np.exp(-np.maximum(dyc, 0.0) / 0.55) * np.exp(-np.maximum(-dyc, 0.0) / 0.15), 0.0) * np.exp(-0.5 * (du / 1.05) ** 2)
        # 1F->2F belt cornice warm line (Y=3.85m)
        belt = np.exp(-((YY - 3.85) / 0.22) ** 2) * np.exp(-0.5 * (du / 0.95) ** 2) * 0.55

        w_tot = cone2 * 1.15 + cone3 * 1.15 + cornice * 0.95 + belt
        rad[..., 0] += w_tot * 1.95
        rad[..., 1] += w_tot * 1.18
        rad[..., 2] += w_tot * 0.24

        # Carve deeply shadowed recessed window openings (`Y in [4.75..6.85]` & `[7.95..10.05]`, inner 42% of bay!)
        in_win = (np.abs(UU - bu) < bay_w * 0.22) & (((YY >= 4.78) & (YY <= 6.88)) | ((YY >= 7.98) & (YY <= 10.08)))
        rad[in_win] *= 0.14

    # Ground colonnade (`Y < 3.45m`) stays deeply shadowed with only faint warm spill near capitals
    col_fade = np.clip((YY - 2.2) / 1.4, 0.18, 1.0)
    rad *= col_fade[..., None]

    # Tonemap for visual preview (Reinhard -> sRGB)
    ldr = np.power(np.clip(rad / (1.0 + rad), 0.0, 1.0), 1.0 / 2.2)
    return Image.fromarray((ldr * 255).astype(np.uint8), "RGB")


def main():
    b235_d, b235_s = make_b235_north_facade()
    Image.fromarray(b235_d, "RGBA").save(OUT / "b235_north_facade_d.png")
    Image.fromarray(b235_s, "RGBA").save(OUT / "b235_north_facade_s.png")

    a, b, c = make_b030_2020_authentic_signs()
    # Combine into one contact sheet for fast visual review
    sh_sheet = Image.new("RGB", (512, 128 * 3 + 24), (20, 20, 24))
    sh_sheet.paste(Image.fromarray(a).convert("RGB"), (0, 0))
    sh_sheet.paste(Image.fromarray(b).convert("RGB"), (0, 136))
    sh_sheet.paste(Image.fromarray(c).convert("RGB"), (0, 272))
    sh_sheet.save(OUT / "b030_2020_authentic_sheet.png")

    mz = make_minzu_meiyijia()
    xd, sy = make_fuping_signs()
    outer_sheet = Image.new("RGB", (512, 128 * 3 + 24), (20, 20, 24))
    outer_sheet.paste(Image.fromarray(mz).convert("RGB"), (0, 0))
    outer_sheet.paste(Image.fromarray(xd).convert("RGB"), (0, 136))
    outer_sheet.paste(Image.fromarray(sy).convert("RGB"), (0, 272))
    outer_sheet.save(OUT / "outer_city_real_signs_sheet.png")

    anp_hdr = make_anping_layer3_hdr_preview()
    anp_hdr.save(OUT / "anping_layer3_hdr_wallwash_preview.png")
    print("Saved all r35b visual proofs to:", OUT)


if __name__ == "__main__":
    main()
