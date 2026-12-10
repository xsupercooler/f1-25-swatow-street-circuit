"""RC06-r23 Part A: High-Craft Textures, Signboard Atlas, Ribbed Red Lanterns, Window Maps, and 360-Degree Chaoshan Podium.
Produces museum-grade PBR assets + offline visual verification renders for Codex & Antigravity review.
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = Path(r"C:\Windows\Fonts")
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r23_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


def load_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for n in names:
        p = FONT_DIR / n
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def height_to_normal_rgb(h: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """Convert 2D float heightfield [0..1] into tangent-space RGB normal map (uint8, OpenGL/DX green-up)."""
    gy, gx = np.gradient(h.astype(np.float32))
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.maximum(np.sqrt(nx * nx + ny * ny + nz * nz), 1e-6)
    nx *= inv
    ny *= inv
    nz *= inv
    out = np.zeros((h.shape[0], h.shape[1], 3), dtype=np.uint8)
    out[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


# =============================================================================
# 1. VINTAGE XIAOGONGYUAN SIGNBOARD ATLAS (2048x2048 D / N / S / LM)
# =============================================================================
# UV panel dictionary: name -> (u0, v0, u1, v1, aspect_w_over_h, style_tag)
SIGN_ATLAS_LAYOUT = {
    # Row 0-1 (top half Y=0..1024): 8 tall vertical projecting signs (256x1024 each)
    "v_yindu":      (0/8, 0.0, 1/8, 0.5, 0.28, "vertical_projecting", "銀都潮味酒樓"),
    "v_wanchang":   (1/8, 0.0, 2/8, 0.5, 0.28, "vertical_projecting", "萬昌興大金行"),
    "v_xiannan":    (2/8, 0.0, 3/8, 0.5, 0.30, "vertical_projecting", "暹南电影院"),
    "v_puji":       (3/8, 0.0, 4/8, 0.5, 0.27, "vertical_projecting", "普濟藥房"),
    "v_chengchuan": (4/8, 0.0, 5/8, 0.5, 0.30, "vertical_projecting", "成川茶店"),
    "v_yiji":       (5/8, 0.0, 6/8, 0.5, 0.26, "vertical_projecting", "義記鑲牙"),
    "v_dachengji":  (6/8, 0.0, 7/8, 0.5, 0.24, "vertical_projecting", "大成記天然辣味咸魚"),
    "v_queen_side": (7/8, 0.0, 8/8, 0.5, 0.26, "vertical_projecting", "皇后酒店"),
    # Row 2 (Y=1024..1536): 4 horizontal fascia plaques (1024x256 each in 2x2 grid)
    "h_queen_top":  (0.0, 0.500, 0.5, 0.625, 4.0, "rooftop_hero",       "DIOTEL 皇后酒店"),
    "h_xiannan_cf": (0.5, 0.500, 1.0, 0.625, 2.8, "horizontal_plaque",  "暹南咖啡"),
    "h_ruicheng":   (0.0, 0.625, 0.5, 0.750, 4.2, "horizontal_plaque",  "汕頭瑞成源"),
    "h_guangsheng": (0.5, 0.625, 1.0, 0.750, 3.4, "horizontal_plaque",  "廣生行 KWONG SHANG HONG"),
    # Row 3 (Y=1536..2048): 6-disc horizontal 莊茸參祥安瑞 + 3 stacked round 泰安和 + 榮興務公司 + 和成興!
    "r_taianhe":    (0.00, 0.750, 0.25, 1.000, 0.38, "round_disc_stack",  "泰安和"),
    "h_ruianxiang": (0.25, 0.750, 1.00, 0.875, 5.80, "round_disc_row",    "莊茸參祥安瑞"),
    "h_rongxing":   (0.25, 0.875, 0.625, 1.000, 3.00, "horizontal_plaque", "榮興務公司"),
    "h_hechengxing":(0.625, 0.875, 1.00, 1.000, 2.80, "horizontal_plaque", "和成興 HOK SENG HENG"),
}


def _draw_centered_char(draw, cx, cy, ch, font, fill):
    bb = draw.textbbox((0, 0), ch, font=font)
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    draw.text((cx - w * 0.5 - bb[0], cy - h * 0.5 - bb[1]), ch, font=font, fill=fill)


def _draw_bulb_ring(d_diff, d_lm, d_h, pts, r=5, bulb_col=(255, 232, 168), off_col=(228, 218, 192)):
    for (bx, by) in pts:
        d_diff.ellipse((bx - r, by - r, bx + r, by + r), fill=off_col, outline=(60, 52, 46), width=1)
        d_lm.ellipse((bx - r, by - r, bx + r, by + r), fill=bulb_col)
        d_h.ellipse((bx - r, by - r, bx + r, by + r), fill=245)


def generate_vintage_signboard_atlas() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate 2048x2048 authentic Chaoshan/Shantou Xiaogongyuan signboard PBR + selective emissive atlas."""
    W = H = 2048
    img_d = Image.new("RGB", (W, H), (28, 26, 24))
    img_lm = Image.new("RGB", (W, H), (0, 0, 0))
    img_h = Image.new("L", (W, H), 120)
    img_s = Image.new("RGB", (W, H), (240, 175, 18))  # R=AO, G=Smoothness (enamel ~175), B=Metallic

    dd = ImageDraw.Draw(img_d)
    dl = ImageDraw.Draw(img_lm)
    dh = ImageDraw.Draw(img_h)
    ds = ImageDraw.Draw(img_s)

    f_kai_lg = load_font(["simkai.ttf", "NotoSerifSC-VF.ttf"], 112)
    f_kai_md = load_font(["simkai.ttf", "NotoSerifSC-VF.ttf"], 88)
    f_kai_sm = load_font(["simkai.ttf", "NotoSerifSC-VF.ttf"], 68)
    f_ser_lg = load_font(["NotoSerifSC-VF.ttf", "mingliub.ttc", "simsun.ttc"], 108)
    f_ser_md = load_font(["NotoSerifSC-VF.ttf", "mingliub.ttc", "simsun.ttc"], 82)
    f_hei_lg = load_font(["simhei.ttf", "msyhbd.ttc"], 104)
    f_hei_md = load_font(["simhei.ttf", "msyhbd.ttc"], 76)
    f_lat_lg = load_font(["msyhbd.ttc", "simhei.ttf"], 92)

    # Helper to draw metallic dark border frame (unlit in LM!)
    def frame_box(x0, y0, x1, y1, bg_col, frame_col=(42, 38, 36), bw=10, gloss=182):
        dd.rectangle((x0, y0, x1, y1), fill=frame_col)
        dd.rectangle((x0 + bw, y0 + bw, x1 - bw, y1 - bw), fill=bg_col)
        dh.rectangle((x0, y0, x1, y1), fill=175)
        dh.rectangle((x0 + bw, y0 + bw, x1 - bw, y1 - bw), fill=125)
        ds.rectangle((x0, y0, x1, y1), fill=(220, 95, 155))
        ds.rectangle((x0 + bw, y0 + bw, x1 - bw, y1 - bw), fill=(245, gloss, 12))

    # --- Panel 0: 銀都潮味酒樓 (Crimson enamel + gold Greek-key border + gold calligraphy) ---
    x0, y0, x1, y1 = 0, 0, 256, 1024
    frame_box(x0, y0, x1, y1, (148, 18, 28), (58, 48, 36), bw=12, gloss=195)
    dd.rectangle((x0 + 22, y0 + 22, x1 - 22, y1 - 22), outline=(235, 198, 72), width=4)
    dl.rectangle((x0 + 22, y0 + 22, x1 - 22, y1 - 22), outline=(255, 198, 52), width=3)
    dh.rectangle((x0 + 22, y0 + 22, x1 - 22, y1 - 22), outline=210, width=4)
    for i, ch in enumerate("銀都潮味酒樓"):
        cy = y0 + 115 + i * 158
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (246, 212, 74))
        _draw_centered_char(dl, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (255, 206, 56))
        _draw_centered_char(dh, (x0 + x1) * 0.5, cy, ch, f_kai_lg, 235)

    # --- Panel 1: 萬昌興大金行 (6 stacked octagonal red/white/cyan/gold neon boxes, photo image-2!) ---
    x0, y0, x1, y1 = 256, 0, 512, 1024
    dd.rectangle((x0, y0, x1, y1), fill=(22, 24, 28))
    ds.rectangle((x0, y0, x1, y1), fill=(230, 120, 110))
    for i, ch in enumerate("萬昌興大金行"):
        by0 = y0 + 18 + i * 165
        by1 = by0 + 150
        bx0, bx1 = x0 + 22, x1 - 22
        cut = 28
        oct_pts = [(bx0 + cut, by0), (bx1 - cut, by0), (bx1, by0 + cut), (bx1, by1 - cut),
                   (bx1 - cut, by1), (bx0 + cut, by1), (bx0, by1 - cut), (bx0, by0 + cut)]
        dd.polygon(oct_pts, fill=(172, 24, 22), outline=(235, 245, 250))
        dd.line(oct_pts + [oct_pts[0]], fill=(65, 215, 235), width=7)
        dl.line(oct_pts + [oct_pts[0]], fill=(55, 220, 245), width=5)
        dh.polygon(oct_pts, fill=145, outline=220)
        # Gold corner blocks inside octagon (photo image-2 authentic detail!)
        dd.rectangle((bx0 + 34, by0 + 12, bx0 + 62, by0 + 36), fill=(240, 198, 48))
        dd.rectangle((bx1 - 62, by0 + 12, bx1 - 34, by0 + 36), fill=(240, 198, 48))
        dl.rectangle((bx0 + 34, by0 + 12, bx0 + 62, by0 + 36), fill=(255, 190, 40))
        dl.rectangle((bx1 - 62, by0 + 12, bx1 - 34, by0 + 36), fill=(255, 190, 40))
        _draw_centered_char(dd, (bx0 + bx1) * 0.5, (by0 + by1) * 0.5 + 4, ch, f_ser_lg, (248, 248, 246))
        _draw_centered_char(dl, (bx0 + bx1) * 0.5, (by0 + by1) * 0.5 + 4, ch, f_ser_lg, (255, 246, 232))
        _draw_centered_char(dh, (bx0 + bx1) * 0.5, (by0 + by1) * 0.5 + 4, ch, f_ser_lg, 240)

    # --- Panel 2: 暹南电影院 (Black marquee + glowing warm-white bulb ring + red neon calligraphy, image-3!) ---
    x0, y0, x1, y1 = 512, 0, 768, 1024
    frame_box(x0, y0, x1, y1, (16, 15, 16), (34, 32, 30), bw=14, gloss=155)
    # Perimeter incandescent bulb ring
    bpts = []
    for by in range(y0 + 34, y1 - 28, 36):
        bpts.append((x0 + 28, by))
        bpts.append((x1 - 28, by))
    for bx in range(x0 + 60, x1 - 45, 36):
        bpts.append((bx, y0 + 28))
        bpts.append((bx, y1 - 28))
    _draw_bulb_ring(dd, dl, dh, bpts, r=7, bulb_col=(255, 232, 156))
    for i, ch in enumerate("暹南电影院"):
        cy = y0 + 145 + i * 182
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (218, 28, 18))
        _draw_centered_char(dl, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (255, 26, 8))
        _draw_centered_char(dh, (x0 + x1) * 0.5, cy, ch, f_kai_lg, 245)

    # --- Panel 3: 普濟藥房 (Vintage white backlit pharmacy lightbox + dark cross, image-2!) ---
    x0, y0, x1, y1 = 768, 0, 1024, 1024
    frame_box(x0, y0, x1, y1, (228, 234, 228), (46, 52, 50), bw=14, gloss=195)
    dl.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), fill=(195, 224, 212))
    # Dark green medical cross at top
    cx, cy = (x0 + x1) // 2, y0 + 122
    dd.rectangle((cx - 54, cy - 18, cx + 54, cy + 18), fill=(20, 56, 42))
    dd.rectangle((cx - 18, cy - 54, cx + 18, cy + 54), fill=(20, 56, 42))
    dl.rectangle((cx - 54, cy - 18, cx + 54, cy + 18), fill=(8, 22, 16))
    dl.rectangle((cx - 18, cy - 54, cx + 18, cy + 54), fill=(8, 22, 16))
    for i, ch in enumerate("普濟藥房"):
        cy2 = y0 + 310 + i * 182
        _draw_centered_char(dd, cx, cy2, ch, f_ser_lg, (22, 48, 38))
        _draw_centered_char(dl, cx, cy2, ch, f_ser_lg, (10, 24, 18))
        _draw_centered_char(dh, cx, cy2, ch, f_ser_lg, 215)

    # --- Panel 4: 成川茶店 (Warm cream parchment backlit lightbox + bold black brush calligraphy, image-4!) ---
    x0, y0, x1, y1 = 1024, 0, 1280, 1024
    frame_box(x0, y0, x1, y1, (238, 224, 198), (38, 34, 30), bw=14, gloss=185)
    dl.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), fill=(232, 194, 134))
    for i, ch in enumerate("成川茶店"):
        cy = y0 + 150 + i * 225
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (24, 20, 16))
        _draw_centered_char(dl, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (12, 10, 8))
        _draw_centered_char(dh, (x0 + x1) * 0.5, cy, ch, f_kai_lg, 210)

    # --- Panel 5: 義記鑲牙 (Jade green enamel vertical plaque + crisp white calligraphy, image-6!) ---
    x0, y0, x1, y1 = 1280, 0, 1536, 1024
    frame_box(x0, y0, x1, y1, (26, 124, 86), (40, 44, 42), bw=14, gloss=195)
    dl.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), fill=(22, 128, 86))
    for i, ch in enumerate("義記鑲牙"):
        cy = y0 + 155 + i * 225
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (244, 246, 240))
        _draw_centered_char(dl, (x0 + x1) * 0.5, cy, ch, f_kai_lg, (248, 255, 245))
        _draw_centered_char(dh, (x0 + x1) * 0.5, cy, ch, f_kai_lg, 230)

    # --- Panel 6: 大成記天然辣味咸魚 (Aged matte painted vertical board — UNLIT in LM per Codex-006!) ---
    x0, y0, x1, y1 = 1536, 0, 1792, 1024
    frame_box(x0, y0, x1, y1, (220, 218, 208), (48, 46, 42), bw=12, gloss=155)
    # No whole-board self-glow (receives street ambient bounce only, matching image-6!)
    for i, ch in enumerate("大成記天然辣味咸魚"):
        cy = y0 + 68 + i * 108
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_kai_md, (24, 26, 28))

    # --- Panel 7: 皇后酒店 (Emerald neon vertical side sign for #210 Queen Hotel, queen-real-2024-front.jpg!) ---
    x0, y0, x1, y1 = 1792, 0, 2048, 1024
    frame_box(x0, y0, x1, y1, (18, 44, 38), (34, 40, 38), bw=14, gloss=190)
    dd.rounded_rectangle((x0 + 24, y0 + 28, x1 - 24, y1 - 28), radius=68, outline=(52, 235, 178), width=8)
    dl.rounded_rectangle((x0 + 24, y0 + 28, x1 - 24, y1 - 28), radius=68, outline=(42, 255, 185), width=7)
    dh.rounded_rectangle((x0 + 24, y0 + 28, x1 - 24, y1 - 28), radius=68, outline=240, width=8)
    for i, ch in enumerate("皇后酒店"):
        cy = y0 + 175 + i * 215
        _draw_centered_char(dd, (x0 + x1) * 0.5, cy, ch, f_ser_lg, (195, 255, 232))
        _draw_centered_char(dl, (x0 + x1) * 0.5, cy, ch, f_ser_lg, (85, 255, 205))
        _draw_centered_char(dh, (x0 + x1) * 0.5, cy, ch, f_ser_lg, 242)

    # --- Row 2 (Y=1024..1536): 4 Horizontal Fascia Plaques (1024x256 each) ---
    # Panel 8: DIOTEL 皇后酒店 (Rooftop Hero #210 Queen Hotel, queen-real-2024-front.jpg & image-8!)
    x0, y0, x1, y1 = 0, 1024, 1024, 1280
    frame_box(x0, y0, x1, y1, (16, 26, 24), (30, 34, 34), bw=10, gloss=165)
    txt = "DIOTEL 皇后酒店"
    _draw_centered_char(dd, (x0 + x1) * 0.5, (y0 + y1) * 0.5, txt, f_lat_lg, (118, 248, 214))
    _draw_centered_char(dl, (x0 + x1) * 0.5, (y0 + y1) * 0.5, txt, f_lat_lg, (68, 255, 208))
    _draw_centered_char(dh, (x0 + x1) * 0.5, (y0 + y1) * 0.5, txt, f_lat_lg, 248)

    # Panel 9: 暹南咖啡 (Horizontal marquee w/ bulb ring + crimson neon calligraphy, image-3!)
    x0, y0, x1, y1 = 1024, 1024, 2048, 1280
    frame_box(x0, y0, x1, y1, (18, 16, 16), (38, 34, 32), bw=12, gloss=160)
    bpts = []
    for bx in range(x0 + 34, x1 - 28, 42):
        bpts.append((bx, y0 + 26))
        bpts.append((bx, y1 - 26))
    for by in range(y0 + 64, y1 - 54, 42):
        bpts.append((x0 + 28, by))
        bpts.append((x1 - 28, by))
    _draw_bulb_ring(dd, dl, dh, bpts, r=8, bulb_col=(255, 238, 178))
    for i, ch in enumerate("啡咖南暹"):
        cx = x0 + 185 + i * 218
        _draw_centered_char(dd, cx, (y0 + y1) * 0.5, ch, f_kai_lg, (220, 30, 18))
        _draw_centered_char(dl, cx, (y0 + y1) * 0.5, ch, f_kai_lg, (255, 28, 10))
        _draw_centered_char(dh, cx, (y0 + y1) * 0.5, ch, f_kai_lg, 244)

    # Panel 10: 汕頭瑞成源 (5 golden octagons w/ glowing bulb beads, image-8!)
    x0, y0, x1, y1 = 0, 1280, 1024, 1536
    dd.rectangle((x0, y0, x1, y1), fill=(18, 18, 20))
    for i, ch in enumerate("源成瑞頭汕"):
        cx = x0 + 104 + i * 204
        cy = (y0 + y1) // 2
        rad = 86
        pts = [(cx + rad * math.cos(math.radians(22.5 + 45 * k)), cy + rad * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
        dd.polygon(pts, fill=(214, 152, 34), outline=(44, 38, 32))
        dl.polygon(pts, fill=(210, 140, 26))
        dh.polygon(pts, fill=155, outline=220)
        bpts = []
        for k in range(16):
            ang = math.radians(k * 22.5)
            bpts.append((cx + 94 * math.cos(ang), cy + 94 * math.sin(ang)))
        _draw_bulb_ring(dd, dl, dh, bpts, r=5, bulb_col=(255, 245, 215))
        _draw_centered_char(dd, cx, cy + 2, ch, f_kai_lg, (22, 18, 16))
        _draw_centered_char(dl, cx, cy + 2, ch, f_kai_lg, (12, 10, 8))

    # Panel 11: 廣生行 KWONG SHANG HONG (Exact matte dark plaque from image-6, split from Nansheng per Codex-006!)
    x0, y0, x1, y1 = 1024, 1280, 2048, 1536
    frame_box(x0, y0, x1, y1, (22, 20, 18), (44, 40, 36), bw=12, gloss=140)
    f_eng_sm = load_font(["arial.ttf", "calibrib.ttf", "msyhbd.ttc"], 42)
    _draw_centered_char(dd, (x0 + x1) * 0.5, y0 + 96, "行  生  廣", f_ser_lg, (218, 188, 106))
    _draw_centered_char(dd, (x0 + x1) * 0.5, y0 + 188, "KWONG SHANG HONG", f_eng_sm, (198, 172, 98))
    # Subtle soft gold lettering highlight only (no whole-board glow!)
    _draw_centered_char(dl, (x0 + x1) * 0.5, y0 + 96, "行  生  廣", f_ser_lg, (95, 76, 36))

    # --- Row 3 (Y=1536..2048): 泰安和 (3 stacked round) + 6-disc horizontal 莊茸參祥安瑞 + 榮興務公司 + 和成興! ---
    # Panel 12: 泰安和 (3 stacked glowing warm-yellow discs, image-6!)
    x0, y0, x1, y1 = 0, 1536, 512, 2048
    dd.rectangle((x0, y0, x1, y1), fill=(20, 20, 22))
    for i, ch in enumerate("泰安和"):
        cx, cy = x0 + 256, y0 + 88 + i * 168
        r = 76
        dd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(246, 232, 146), outline=(24, 24, 24), width=8)
        dl.ellipse((cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6), fill=(255, 224, 108))
        dh.ellipse((cx - r, cy - r, cx + r, cy + r), fill=165, outline=235, width=6)
        _draw_centered_char(dd, cx, cy + 2, ch, f_hei_lg, (18, 18, 18))
        _draw_centered_char(dl, cx, cy + 2, ch, f_hei_lg, (10, 10, 10))

    # Panel 13: 莊茸參祥安瑞 (EXACT 6 SEPARATE bulb-rimmed round discs, 1 char per disc, image-6 per Codex-006!)
    x0, y0, x1, y1 = 512, 1536, 2048, 1792
    dd.rectangle((x0, y0, x1, y1), fill=(18, 20, 22))
    for i, ch in enumerate("莊茸參祥安瑞"):
        cx = x0 + 128 + i * 256
        cy = (y0 + y1) // 2
        r = 112
        dd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(236, 242, 238), outline=(40, 44, 46), width=8)
        dl.ellipse((cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10), fill=(208, 228, 220))
        dh.ellipse((cx - r, cy - r, cx + r, cy + r), fill=165, outline=235, width=8)
        bpts = [(cx + 102 * math.cos(math.radians(k * 20)), cy + 102 * math.sin(math.radians(k * 20))) for k in range(18)]
        _draw_bulb_ring(dd, dl, dh, bpts, r=5, bulb_col=(255, 248, 220))
        _draw_centered_char(dd, cx, cy + 2, ch, f_kai_lg, (20, 22, 24))
        _draw_centered_char(dl, cx, cy + 2, ch, f_kai_lg, (10, 12, 12))

    # Panel 14: 榮興務公司 (Matte black painted plaque w/ white frame & bold calligraphy, image-6/8 — UNLIT in LM per Codex-006!)
    x0, y0, x1, y1 = 512, 1792, 1280, 2048
    frame_box(x0, y0, x1, y1, (20, 20, 22), (218, 216, 206), bw=14, gloss=145)
    _draw_centered_char(dd, (x0 + x1) * 0.5, (y0 + y1) * 0.5, "司公務運興榮", f_hei_lg, (236, 236, 230))
    _draw_centered_char(dh, (x0 + x1) * 0.5, (y0 + y1) * 0.5, "司公務運興榮", f_hei_lg, 220)

    # Panel 15: 和成興 HOK SENG HENG (Authentic backlit teal-white vintage lightbox from image-3!)
    x0, y0, x1, y1 = 1280, 1792, 2048, 2048
    frame_box(x0, y0, x1, y1, (222, 242, 236), (34, 42, 40), bw=14, gloss=195)
    dl.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), fill=(182, 232, 218))
    f_eng_md = load_font(["arial.ttf", "calibrib.ttf", "msyhbd.ttc"], 40)
    _draw_centered_char(dd, x0 + 310, y0 + 96, "和  成  興", f_ser_lg, (24, 96, 62))
    _draw_centered_char(dd, x0 + 310, y0 + 188, "HOK SENG HENG RESTAURANT", f_eng_md, (24, 68, 56))
    _draw_centered_char(dl, x0 + 310, y0 + 96, "和  成  興", f_ser_lg, (16, 56, 36))
    _draw_centered_char(dl, x0 + 310, y0 + 188, "HOK SENG HENG RESTAURANT", f_eng_md, (14, 38, 30))
    for i, ch in enumerate("和成興"):
        _draw_centered_char(dd, x1 - 82, y0 + 60 + i * 68, ch, f_kai_sm, (24, 96, 62))
        _draw_centered_char(dl, x1 - 82, y0 + 60 + i * 68, ch, f_kai_sm, (16, 56, 36))

    # Add subtle vintage enamel patina micro-grain on Diffuse only (keeps LM razor-clean!)
    rng = np.random.default_rng(20261208)
    arr_d = np.array(img_d, dtype=np.int16)
    grain = rng.integers(-6, 7, size=(H, W, 1), dtype=np.int16)
    arr_d = np.clip(arr_d + grain, 0, 255).astype(np.uint8)
    arr_lm = np.array(img_lm, dtype=np.uint8)
    arr_s = np.array(img_s, dtype=np.uint8)
    h_blur = np.array(img_h.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    arr_n = height_to_normal_rgb(h_blur, strength=3.2)

    # Save side-by-side preview for visual inspection!
    p_d = Image.fromarray(arr_d).resize((768, 768), Image.Resampling.LANCZOS)
    p_l = Image.fromarray(arr_lm).resize((768, 768), Image.Resampling.LANCZOS)
    comb = Image.new("RGB", (1556, 800), (16, 16, 18))
    comb.paste(p_d, (8, 24))
    comb.paste(p_l, (780, 24))
    dc = ImageDraw.Draw(comb)
    dc.text((12, 4), "DAYTIME DIFFUSE (Vintage Enamel / Zero Glow)", fill=(240, 240, 240))
    dc.text((784, 4), "NIGHT SELECTIVE LIGHTMAP (Neon Tubes / Bulb Beads ONLY)", fill=(255, 220, 120))
    comb.save(PREVIEW_DIR / "r23_signboard_atlas_d_vs_lm.png")
    return arr_d, arr_n, arr_s, arr_lm


# =============================================================================
# 2. RIBBED CHINESE RED SILK LANTERN TEXTURES (512x512 D / N / S / LM)
# =============================================================================
def generate_ribbed_red_lantern_textures() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Textured ribbed Chinese crimson silk lantern — rich deep red under ACES, NEVER pale pink-white!"""
    S = 512
    u = np.linspace(0.0, 1.0, S, endpoint=False)[None, :]
    v = np.linspace(0.0, 1.0, S)[:, None]

    # 16 vertical fluted bamboo ribs + subtle horizontal silk thread weave
    ribs = np.abs(np.sin(u * math.pi * 16.0)) ** 0.55  # 0 at rib crease, 1 at silk puff
    weave = 0.96 + 0.04 * np.sin(v * math.pi * 96.0)
    # Top/bottom gathered collar shadow
    belly = np.sin(np.clip(v, 0.0, 1.0) * math.pi) ** 0.65
    collar_mask = np.broadcast_to((v < 0.09) | (v > 0.91), (S, S))

    # Diffuse: rich royal Chinese crimson silk (zero pink!) + gold collar bands
    d = np.zeros((S, S, 3), dtype=np.float32)
    d[..., 0] = (145.0 + 52.0 * ribs * belly) * weave
    d[..., 1] = (10.0 + 10.0 * ribs * belly) * weave
    d[..., 2] = (7.0 + 6.0 * ribs * belly) * weave
    # Gold embroidered trim at top & bottom collar
    d[collar_mask] = np.array([196.0, 152.0, 44.0], dtype=np.float32)
    arr_d = np.clip(d, 0, 255).astype(np.uint8)

    # Normal: crisp fluted ribs
    h_field = (0.35 + 0.65 * ribs * belly) * np.where(collar_mask, 0.9, 1.0)
    arr_n = height_to_normal_rgb(h_field, strength=4.0)

    # Surface: satin silk (G=125, B=8), metallic gold collars (G=175, B=215)
    arr_s = np.zeros((S, S, 3), dtype=np.uint8)
    arr_s[..., 0] = np.clip(185 + 70 * ribs, 0, 255).astype(np.uint8)
    arr_s[..., 1] = np.where(collar_mask, 178, 122)
    arr_s[..., 2] = np.where(collar_mask, 215, 6)

    # Lightmap: ULTRA-SATURATED deep Chinese crimson red (low G/B prevents ACES desaturation!)
    # Plus tiny warm candle heart at exact equator (v ~ 0.5) so folds, ribs & dark seams remain crystal clear!
    candle = np.exp(-((v - 0.50) / 0.19) ** 2) * (0.45 + 0.55 * ribs)
    lm = np.zeros((S, S, 3), dtype=np.float32)
    rib_mod = 0.28 + 0.72 * (ribs ** 1.35)
    lm[..., 0] = (105.0 + 150.0 * belly) * rib_mod
    lm[..., 1] = (5.0 + 16.0 * belly + 44.0 * candle) * rib_mod
    lm[..., 2] = (1.0 + 3.0 * belly + 8.0 * candle) * rib_mod
    lm[collar_mask] = 0.0  # Gold caps NEVER emit!
    arr_lm = np.clip(lm, 0, 255).astype(np.uint8)

    # Preview
    prev = Image.new("RGB", (1048, 540), (14, 14, 16))
    prev.paste(Image.fromarray(arr_d), (8, 22))
    prev.paste(Image.fromarray(arr_lm), (528, 22))
    dp = ImageDraw.Draw(prev)
    dp.text((12, 4), "RIBBED RED LANTERN DIFFUSE (Daytime Deep Silk)", fill=(240, 240, 240))
    dp.text((532, 4), "RIBBED RED LANTERN LIGHTMAP (Night Saturated Crimson + Dark Ribs)", fill=(255, 160, 120))
    prev.save(PREVIEW_DIR / "r23_lantern_ribbed_silk_d_vs_lm.png")
    return arr_d, arr_n, arr_s, arr_lm


# =============================================================================
# 3. CRISP 512x512 ARCHITECTURAL INTERIOR WINDOW LIGHTMAPS (16 VARIANTS)
# =============================================================================
def generate_rc23_window_lightmaps() -> dict[str, np.ndarray]:
    """Generate 16 crisp 512x512 BC1 architectural interior window lightmaps (ZERO dead black center!)."""
    out = {}
    palettes_res = [
        (255, 198, 112),  # 2700K cozy apartment
        (255, 214, 148),  # 3000K living room
        (246, 222, 178),  # 3500K kitchen/study
        (255, 176, 86),   # 2400K warm lamp
        (195, 224, 255),  # TV/desk cool accent (rare)
    ]
    palettes_off = [
        (245, 244, 232),  # 4500K office floor
        (224, 236, 252),  # 5200K bright commercial
        (255, 224, 168),  # 3300K lobby/meeting room
        (210, 228, 248),  # 5000K corridor
    ]
    tiles = []
    for kind, count in [("res", 10), ("off", 6)]:
        for idx in range(count):
            rng = np.random.default_rng(23000 + (0 if kind == "res" else 100) + idx)
            S = 512
            img = np.zeros((S, S, 3), dtype=np.float32)
            rows = 12 if kind == "res" else 14
            cols = 10 if kind == "res" else 12
            cw = S / cols
            ch = S / rows
            pal = palettes_res if kind == "res" else palettes_off
            p_weights = [0.38, 0.28, 0.18, 0.12, 0.04] if kind == "res" else [0.42, 0.26, 0.20, 0.12]
            lit_prob = 0.44 if kind == "res" else 0.48
            for r in range(rows):
                # Subtle floor-to-floor occupancy clustering + slight vertical gradient
                floor_boost = 1.12 if r >= rows - 2 else (0.78 if r <= 1 else 1.0)
                floor_prob = min(0.72, lit_prob * floor_boost * rng.uniform(0.75, 1.25))
                y0 = int(round(r * ch)) + 5
                y1 = int(round((r + 1) * ch)) - 5
                for c in range(cols):
                    x0 = int(round(c * cw)) + 5
                    x1 = int(round((c + 1) * cw)) - 5
                    # Guarantee center region also has natural lit rooms (never uniform black!)
                    is_lit = rng.random() < floor_prob
                    if not is_lit:
                        # Subtle dim interior glow on ~15% of unlit rooms for depth
                        if rng.random() < 0.18:
                            img[y0:y1, x0:x1] = np.array([26.0, 20.0, 14.0])
                        continue
                    col_rgb = np.array(pal[int(rng.choice(len(pal), p=p_weights))], dtype=np.float32)
                    inten = rng.uniform(0.55, 1.05)
                    # Ceiling-to-floor interior gradient + vertical window curtain/blind modulation!
                    yy = np.linspace(0.0, 1.0, max(1, y1 - y0))[:, None]
                    xx = np.linspace(0.0, 1.0, max(1, x1 - x0))[None, :]
                    # Top ceiling fixture brighter, slight blind/curtain on left/right edge
                    grad_y = 0.72 + 0.36 * np.exp(-((yy - 0.35) / 0.45) ** 2)
                    curtain_side = rng.choice([0, 1, 2])
                    if curtain_side == 1:
                        grad_x = np.where(xx < 0.24, 0.38, 1.0)
                    elif curtain_side == 2:
                        grad_x = np.where(xx > 0.76, 0.38, 1.0)
                    else:
                        grad_x = np.ones_like(xx)
                    # Thin center vertical window mullion
                    mx = (x0 + x1) // 2
                    pane = col_rgb[None, None, :] * (inten * grad_y * grad_x)[..., None]
                    img[y0:y1, x0:x1] = pane
                    img[y0:y1, max(x0, mx - 1):min(x1, mx + 2)] *= 0.18
            arr = np.clip(img, 0, 255).astype(np.uint8)
            name = f"rc23_glass_{kind}_{idx:02d}_lm.tif"
            out[name] = arr
            tiles.append((name, arr))

    # Contact sheet preview (4x4)
    sheet = Image.new("RGB", (4 * 260 + 8, 4 * 260 + 8), (12, 12, 14))
    ds = ImageDraw.Draw(sheet)
    for i, (nm, arr) in enumerate(tiles[:16]):
        gx, gy = i % 4, i // 4
        t = Image.fromarray(arr).resize((252, 252), Image.Resampling.LANCZOS)
        sheet.paste(t, (8 + gx * 260, 8 + gy * 260))
        ds.text((12 + gx * 260, 10 + gy * 260), nm.replace("_lm.tif", ""), fill=(255, 240, 160))
    sheet.save(PREVIEW_DIR / "r23_window_lm_contact_sheet.png")
    return out


# =============================================================================
# 4. PODIUM HIGH-CRAFT PBR TEXTURES (FRONT + SIDES + REAR ARCHITECTURAL)
# =============================================================================
def generate_podium_pbr_textures() -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Returns dict of slot_key -> (diffuse_rgb, normal_rgb, surface_rgb) at 1024x1024 / 512x512."""
    rng = np.random.default_rng(23600)
    res = {}

    # A. Basalt & Travertine Architectural Stone (1024x1024)
    S = 1024
    base = np.full((S, S, 3), [72, 74, 78], dtype=np.float32)
    h = np.full((S, S), 0.72, dtype=np.float32)
    # Coursed stone ashlar joints
    for row in range(8):
        y0, y1 = row * 128, (row + 1) * 128
        offset = 128 if (row % 2) else 0
        for col in range(5):
            x0 = (col * 256 + offset) % S
            tint = rng.uniform(-7, 7)
            base[y0 + 3:y1 - 3, :] += tint * 0.35
            h[y0:y0 + 3, :] = 0.25
            h[y1 - 3:y1, :] = 0.25
            h[y0:y1, x0:min(S, x0 + 4)] = 0.25
    noise = rng.normal(0, 3.2, size=(S, S, 1))
    d_stone = np.clip(base + noise, 0, 255).astype(np.uint8)
    n_stone = height_to_normal_rgb(h + rng.normal(0, 0.015, size=(S, S)), strength=3.0)
    s_stone = np.zeros((S, S, 3), dtype=np.uint8)
    s_stone[..., 0] = np.clip(180 + h * 75, 0, 255).astype(np.uint8)
    s_stone[..., 1] = 88   # satin honed basalt
    s_stone[..., 2] = 12
    res["stone"] = (d_stone, n_stone, s_stone)

    # B. Rear Brushed Aluminum Architectural Composite Cladding Panels (1024x1024)
    S = 1024
    # Horizontal brushed aluminum micro-streaks
    streak = rng.normal(0, 4.0, size=(S, 1, 1)) + rng.normal(0, 1.8, size=(S, S, 1))
    base = np.full((S, S, 3), [176, 180, 186], dtype=np.float32) + streak
    h = np.full((S, S), 0.78, dtype=np.float32)
    # Architectural composite shadow-gap seams (4x8 crisp modules)
    for y in range(0, S, 128):
        base[y:y + 5, :] *= 0.42
        h[y:y + 5, :] = 0.15
    for x in range(0, S, 256):
        base[:, x:x + 5] *= 0.45
        h[:, x:x + 5] = 0.18
    # Corner fastener dimples
    for y in range(0, S, 128):
        for x in range(0, S, 256):
            for dy, dx in [(12, 12), (12, 244), (116, 12), (116, 244)]:
                h[min(S - 1, y + dy - 2):min(S, y + dy + 2), min(S - 1, x + dx - 2):min(S, x + dx + 2)] = 0.45
    d_clad = np.clip(base, 0, 255).astype(np.uint8)
    n_clad = height_to_normal_rgb(h, strength=3.4)
    s_clad = np.zeros((S, S, 3), dtype=np.uint8)
    s_clad[..., 0] = np.clip(150 + h * 105, 0, 255).astype(np.uint8)
    s_clad[..., 1] = 158  # brushed satin aluminum
    s_clad[..., 2] = 185  # metallic!
    res["rear_cladding"] = (d_clad, n_clad, s_clad)

    # C. Champagne-Gold Canopy & Trim Metal (512x512)
    S = 512
    streak = rng.normal(0, 3.5, size=(1, S, 1)) + rng.normal(0, 1.5, size=(S, S, 1))
    d_gold = np.clip(np.full((S, S, 3), [204, 174, 118], dtype=np.float32) + streak, 0, 255).astype(np.uint8)
    h_g = np.full((S, S), 0.75, dtype=np.float32)
    h_g[::64, :] = 0.35
    h_g[:, ::128] = 0.35
    n_gold = height_to_normal_rgb(h_g, strength=2.6)
    s_gold = np.zeros((S, S, 3), dtype=np.uint8)
    s_gold[..., 0] = 245; s_gold[..., 1] = 185; s_gold[..., 2] = 225
    res["gold_trim"] = (d_gold, n_gold, s_gold)

    # D. Dark Structural Steel & Stair Diamond Plate (512x512)
    S = 512
    yy, xx = np.mgrid[0:S, 0:S]
    diam = ((np.sin((xx + yy) * 0.25) > 0.65) | (np.sin((xx - yy) * 0.25) > 0.65)).astype(np.float32)
    d_steel = np.clip(48.0 + diam[..., None] * 14.0 + rng.normal(0, 2.0, (S, S, 1)), 0, 255).astype(np.uint8)
    d_steel = np.repeat(d_steel, 3, axis=2) if d_steel.shape[2] == 1 else d_steel
    n_steel = height_to_normal_rgb(0.5 + 0.35 * diam, strength=2.8)
    s_steel = np.zeros((S, S, 3), dtype=np.uint8)
    s_steel[..., 0] = 225; s_steel[..., 1] = 142; s_steel[..., 2] = 195
    res["steel"] = (d_steel, n_steel, s_steel)

    # E. Ceremonial Shantou GP Podium Backdrop & Media Wall (1024x512)
    W, H = 1024, 512
    img_b = Image.new("RGB", (W, H), (18, 26, 40))
    db = ImageDraw.Draw(img_b)
    # Architectural dark navy + crimson-gold Chaoshan racing stripe motif
    for i in range(0, W, 32):
        db.line([(i, 0), (i, H)], fill=(24, 34, 52), width=2)
    db.rectangle((0, 0, W, 38), fill=(186, 22, 28))
    db.rectangle((0, 38, W, 46), fill=(218, 178, 86))
    db.rectangle((0, H - 46, W, H - 38), fill=(218, 178, 86))
    db.rectangle((0, H - 38, W, H), fill=(186, 22, 28))
    # Subtle golden wave lines
    for y_off in (110, 400):
        pts = [(x, y_off + 12 * math.sin(x * 0.025)) for x in range(0, W + 16, 16)]
        db.line(pts, fill=(145, 118, 58), width=3)
    f_t1 = load_font(["msyhbd.ttc", "simhei.ttf"], 66)
    f_t2 = load_font(["simkai.ttf", "msyhbd.ttc"], 52)
    _draw_centered_char(db, W * 0.5, 195, "SWATOW STREET CIRCUIT", f_t1, (242, 244, 248))
    _draw_centered_char(db, W * 0.5, 295, "汕 頭 街 道 賽 · SHANTOU GP", f_t2, (238, 196, 98))
    d_back = np.array(img_b, dtype=np.uint8)
    h_b = np.full((H, W), 0.72, dtype=np.float32)
    h_b[:, ::128] = 0.35
    h_b[::128, :] = 0.35
    n_back = height_to_normal_rgb(h_b, strength=2.2)
    s_back = np.zeros((H, W, 3), dtype=np.uint8)
    s_back[..., 0] = 242; s_back[..., 1] = 148; s_back[..., 2] = 28
    res["backdrop"] = (d_back, n_back, s_back)

    # F. Tinted Architectural Balustrade Glass (512x512)
    S = 512
    d_gl = np.full((S, S, 3), [34, 48, 56], dtype=np.uint8)
    h_gl = np.full((S, S), 0.5, dtype=np.float32)
    h_gl[:, :6] = 0.85; h_gl[:, -6:] = 0.85; h_gl[:6, :] = 0.85; h_gl[-6:, :] = 0.85
    n_gl = height_to_normal_rgb(h_gl, strength=1.8)
    s_gl = np.zeros((S, S, 3), dtype=np.uint8)
    s_gl[..., 0] = 250; s_gl[..., 1] = 232; s_gl[..., 2] = 18
    res["glass"] = (d_gl, n_gl, s_gl)

    # G. Rear Technical Louvered Ventilation Grille (512x512)
    S = 512
    yy = np.arange(S)[:, None]
    slat = ((yy % 16) / 16.0).astype(np.float32)
    d_lv = np.clip(42.0 + slat * 62.0, 0, 255).astype(np.uint8)
    d_lv = np.repeat(d_lv[:, :, None], 3, axis=2)
    d_lv = np.broadcast_to(d_lv, (S, S, 3)).copy()
    h_lv = np.broadcast_to(slat, (S, S)).copy()
    n_lv = height_to_normal_rgb(h_lv, strength=4.5)
    s_lv = np.zeros((S, S, 3), dtype=np.uint8)
    s_lv[..., 0] = np.clip(110 + h_lv * 135, 0, 255).astype(np.uint8)
    s_lv[..., 1] = 135; s_lv[..., 2] = 190
    res["louver"] = (d_lv, n_lv, s_lv)

    # Save preview collage
    p = Image.new("RGB", (1050, 540), (16, 16, 18))
    p.paste(Image.fromarray(d_back).resize((512, 256), Image.Resampling.LANCZOS), (8, 8))
    p.paste(Image.fromarray(d_clad).resize((256, 256), Image.Resampling.LANCZOS), (528, 8))
    p.paste(Image.fromarray(n_clad).resize((256, 256), Image.Resampling.LANCZOS), (790, 8))
    p.paste(Image.fromarray(d_stone).resize((256, 256), Image.Resampling.LANCZOS), (8, 274))
    p.paste(Image.fromarray(d_gold).resize((256, 256), Image.Resampling.LANCZOS), (270, 274))
    p.paste(Image.fromarray(d_steel).resize((256, 256), Image.Resampling.LANCZOS), (532, 274))
    p.paste(Image.fromarray(d_lv).resize((256, 256), Image.Resampling.LANCZOS), (794, 274))
    p.save(PREVIEW_DIR / "r23_podium_pbr_textures.png")
    return res


# =============================================================================
# 5. HIGH-CRAFT 360-DEGREE CHAOSHAN PODIUM GEOMETRY (FRONT + STEPPED SIDES + REAR!)
# =============================================================================
class SimpleMesh:
    """Clean indexed mesh builder with explicit per-face outward normals & crisp tiled UVs (both UV0 & UV1)."""
    def __init__(self):
        self.pos = []
        self.nrm = []
        self.uv0 = []
        self.uv1 = []
        self.tris = []

    def add_quad(self, p0, p1, p2, p3, uv_box=(0.0, 0.0, 1.0, 1.0), nrm_override=None):
        p0 = np.asarray(p0, dtype=np.float32)
        p1 = np.asarray(p1, dtype=np.float32)
        p2 = np.asarray(p2, dtype=np.float32)
        p3 = np.asarray(p3, dtype=np.float32)
        if nrm_override is None:
            n = np.cross(p1 - p0, p2 - p0)
            ln = float(np.linalg.norm(n))
            n = n / ln if ln > 1e-8 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
        else:
            n = np.asarray(nrm_override, dtype=np.float32)
        u0, v0, u1, v1 = uv_box
        base = len(self.pos)
        for p, uv in [(p0, (u0, v1)), (p1, (u1, v1)), (p2, (u1, v0)), (p3, (u0, v0))]:
            self.pos.append(p)
            self.nrm.append(n)
            self.uv0.append(uv)
            self.uv1.append(uv)
        self.tris.append((base, base + 1, base + 2))
        self.tris.append((base, base + 2, base + 3))

    def add_box(self, x0, y0, z0, x1, y1, z1, tile=3.0, uv_front=None):
        dx = max(0.01, abs(x1 - x0))
        dy = max(0.01, abs(y1 - y0))
        dz = max(0.01, abs(z1 - z0))
        ux, uy, uz = dx / tile, dy / tile, dz / tile
        # +Z front face (facing outward +Z)
        uf = uv_front if uv_front is not None else (0.0, 0.0, ux, uy)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), uf, (0, 0, 1))
        # -Z rear face
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0.0, 0.0, ux, uy), (0, 0, -1))
        # -X left
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (0.0, 0.0, uz, uy), (-1, 0, 0))
        # +X right
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (0.0, 0.0, uz, uy), (1, 0, 0))
        # +Y top
        self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0.0, 0.0, ux, uz), (0, 1, 0))
        # -Y bottom
        self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0.0, 0.0, ux, uz), (0, -1, 0))

    def to_arrays(self):
        return (
            np.array(self.pos, dtype=np.float32),
            np.array(self.nrm, dtype=np.float32),
            np.array(self.uv0, dtype=np.float32),
            np.array(self.uv1, dtype=np.float32),
            np.array(self.tris, dtype=np.int64),
        )


def build_chaoshan_podium_360_meshes() -> dict[str, SimpleMesh]:
    """Build 7-part architectural 360-degree Chaoshan Podium matching exact envelope:
    X in [-26, +26], Y in [-4.85, +5.48], Z in [-4.40, +3.60], main podium deck at Y=0.0!
    Note: podium$podium_placement faces local +Z toward track/crowd (check mat: r2=(+0.23,0,-0.97) -> South toward bay/track!).
    So +Z is FRONT (facing crowd & race_day_podium_a), -Z is REAR (backstage facade!)."""
    m_stone = SimpleMesh()
    m_rear = SimpleMesh()
    m_gold = SimpleMesh()
    m_steel = SimpleMesh()
    m_back = SimpleMesh()
    m_glass = SimpleMesh()
    m_louver = SimpleMesh()

    # 1. Lower structural plinth & main podium deck (Y = -4.85 .. 0.0, X = -19.5 .. +19.5, Z = -4.0 .. +3.2)
    # Recessed dark basalt base plinth + cantilevered upper deck slab!
    m_stone.add_box(-19.2, -4.85, -3.70, 19.2, -0.55, 2.75, tile=4.0)
    # Upper deck terrace slab (Y = -0.55 .. 0.0, wider cantilevered front apron to Z=+3.45!)
    m_stone.add_box(-20.2, -0.55, -4.15, 20.2, 0.00, 3.45, tile=3.5)
    # Front ceremonial fascia trim strip in champagne gold
    m_gold.add_box(-20.25, -0.58, 3.42, 20.25, 0.04, 3.55, tile=2.5)
    m_gold.add_box(-20.25, -0.58, -4.22, 20.25, 0.04, -4.12, tile=2.5)

    # 2. Front Podium Ceremonial Backdrop Wall (behind race_day_podium_a at Z=-1.62 -> wall front at Z=-2.05!)
    # Sculpted structural core wall with recessed front media bay + refined rear architectural facade!
    m_stone.add_box(-17.6, 0.00, -3.65, 17.6, 4.65, -2.15, tile=4.0)
    # Front recessed Shantou GP ceremonial media backdrop panels (3 framed bays on +Z face at Z=-2.15..-2.02)
    m_back.add_box(-6.8, 0.35, -2.15, 6.8, 4.25, -2.02, tile=10.0, uv_front=(0.0, 0.0, 1.0, 1.0))
    m_back.add_box(-16.2, 0.45, -2.15, -7.8, 4.10, -2.04, tile=10.0, uv_front=(0.0, 0.0, 1.0, 1.0))
    m_back.add_box(7.8, 0.45, -2.15, 16.2, 4.10, -2.04, tile=10.0, uv_front=(0.0, 0.0, 1.0, 1.0))
    # 3D champagne-gold beveled frame mullions around front media bays
    for fx in (-16.4, -7.6, -7.0, 7.0, 7.6, 16.4):
        m_gold.add_box(fx - 0.14, 0.00, -2.18, fx + 0.14, 4.68, -1.96, tile=2.0)
    m_gold.add_box(-16.5, 4.25, -2.18, 16.5, 4.46, -1.96, tile=3.0)
    m_gold.add_box(-16.5, 0.22, -2.18, 16.5, 0.36, -1.96, tile=3.0)

    # 3. Sculpted Cantilevered Canopy Roof (Y = 4.65 .. 5.45, overhanging front to Z=+2.65 & rear to Z=-4.38!)
    m_rear.add_box(-19.8, 4.72, -4.35, 19.8, 5.22, 2.55, tile=4.0)
    m_gold.add_box(-20.0, 5.18, -4.40, 20.0, 5.46, 2.70, tile=3.0)
    m_gold.add_box(-19.8, 4.64, 2.38, 19.8, 4.76, 2.65, tile=3.0)
    # Recessed roof soffit structural steel ribs (under canopy, visible from podium cameras!)
    for rx in np.linspace(-18.0, 18.0, 13):
        m_steel.add_box(rx - 0.12, 4.52, -4.20, rx + 0.12, 4.74, 2.42, tile=2.0)
    # Two front architectural flanking steel support columns (outside podium camera view at X=±16.8)
    for cx in (-16.8, 16.8):
        m_steel.add_box(cx - 0.28, 0.00, 1.70, cx + 0.28, 4.74, 2.26, tile=2.0)
        m_gold.add_box(cx - 0.34, 0.00, 1.64, cx + 0.34, 0.38, 2.32, tile=1.5)
        m_gold.add_box(cx - 0.34, 4.42, 1.64, cx + 0.34, 4.74, 2.32, tile=1.5)

    # 4. Front & Side Architectural Glass Balustrades + Stainless Steel Stanchions & Handrails
    # Front parapet (leaving central race_day_podium_a zone X=[-3.8,+3.8] clear for official stand!)
    for (bx0, bx1) in [(-19.8, -3.85), (3.85, 19.8)]:
        m_glass.add_box(bx0, 0.08, 3.24, bx1, 1.06, 3.30, tile=2.0)
        m_steel.add_box(bx0, 1.06, 3.21, bx1, 1.14, 3.33, tile=2.0)
        m_steel.add_box(bx0, 0.00, 3.20, bx1, 0.10, 3.34, tile=2.0)
        for px in np.linspace(bx0, bx1, max(3, int((bx1 - bx0) / 1.8) + 1)):
            m_steel.add_box(px - 0.04, 0.00, 3.22, px + 0.04, 1.10, 3.32, tile=1.0)
    # Left & Right terrace wing balustrades
    for sx in (-19.95, 19.85):
        m_glass.add_box(sx, 0.08, -3.90, sx + 0.06, 1.06, 3.24, tile=2.0)
        m_steel.add_box(sx - 0.03, 1.06, -3.95, sx + 0.09, 1.14, 3.30, tile=2.0)

    # 5. TRUE 3D STEPPED SIDE STAIRCASES (Left X=-25.8..-19.8 & Right X=+19.8..+25.8, Y=-4.85..0.0!)
    n_steps = 22
    for side in (-1, +1):
        x_top = side * 19.85
        x_bot = side * 25.65
        z0_st, z1_st = -2.20, 0.20
        # Twin sloped steel stringer beams under steps (approximated by stepped segments for crisp 3D underside)
        for i in range(n_steps):
            t0 = i / n_steps
            t1 = (i + 1) / n_steps
            xa = x_top + (x_bot - x_top) * t0
            xb = x_top + (x_bot - x_top) * t1
            xa_lo, xb_hi = min(xa, xb), max(xa, xb)
            y_hi = -4.85 * t0
            y_lo = -4.85 * t1
            # Individual anti-slip steel tread & riser + under-stringer
            m_steel.add_box(xa_lo, y_lo - 0.18, z0_st, xb_hi, y_hi, z1_st, tile=1.5)
            # Champagne gold nosing lip on each step!
            m_gold.add_box(xa_lo, y_hi - 0.04, z0_st - 0.02, xb_hi, y_hi + 0.01, z1_st + 0.02, tile=1.5)
            # Tubular handrail posts every 3rd step on BOTH front and rear edges of stairs
            if i % 3 == 0 or i == n_steps - 1:
                xm = 0.5 * (xa_lo + xb_hi)
                for zr in (z0_st + 0.06, z1_st - 0.06):
                    m_steel.add_box(xm - 0.04, y_hi, zr - 0.04, xm + 0.04, y_hi + 1.04, zr + 0.04, tile=1.0)
        # Sloped double handrail bars (front & rear of staircase)
        for zr in (z0_st + 0.06, z1_st - 0.06):
            for h_off in (0.55, 1.02):
                p_top = (x_top, h_off, zr)
                p_bot = (x_bot, -4.85 + h_off, zr)
                # Build thick rectangular rail bar via 2 quads (top + outer side)
                dx_n = 0.05
                m_steel.add_quad((p_top[0], p_top[1] + 0.04, zr - dx_n), (p_bot[0], p_bot[1] + 0.04, zr - dx_n),
                                 (p_bot[0], p_bot[1] + 0.04, zr + dx_n), (p_top[0], p_top[1] + 0.04, zr + dx_n), (0, 0, 4, 0.2))
                m_steel.add_quad((p_top[0], p_top[1] - 0.04, zr + dx_n), (p_bot[0], p_bot[1] - 0.04, zr + dx_n),
                                 (p_bot[0], p_bot[1] + 0.04, zr + dx_n), (p_top[0], p_top[1] + 0.04, zr + dx_n), (0, 0, 4, 0.2))
                m_steel.add_quad((p_bot[0], p_bot[1] - 0.04, zr - dx_n), (p_top[0], p_top[1] - 0.04, zr - dx_n),
                                 (p_top[0], p_top[1] + 0.04, zr - dx_n), (p_bot[0], p_bot[1] + 0.04, zr - dx_n), (0, 0, 4, 0.2))
        # Landing pad at bottom of stairs
        lx0, lx1 = (x_bot - 1.1, x_bot) if side < 0 else (x_bot, x_bot + 1.1)
        m_stone.add_box(max(-26.0, lx0), -4.85, z0_st - 0.1, min(26.0, lx1), -4.65, z1_st + 0.1, tile=2.0)

    # 6. HIGH-CRAFT ARCHITECTURAL REAR ELEVATION (Z = -3.65 .. -4.40, facing -Z!)
    # Brushed aluminum composite cladding panels wrapping BOTH upper backdrop rear & lower plinth rear!
    m_rear.add_box(-17.8, 0.00, -3.96, 17.8, 4.72, -3.65, tile=4.0)
    m_rear.add_box(-19.3, -4.85, -3.92, 19.3, -0.55, -3.68, tile=4.0)
    # 9 Exposed Structural Steel Vertical H-Column Ribs along the entire rear elevation (from ground Y=-4.85 to canopy Y=5.2!)
    rib_xs = np.linspace(-17.4, 17.4, 9)
    for rx in rib_xs:
        m_steel.add_box(rx - 0.18, -4.85, -4.26, rx + 0.18, 5.18, -3.92, tile=2.0)
        # Champagne gold cap flanges on each rear rib
        m_gold.add_box(rx - 0.22, -0.58, -4.30, rx + 0.22, 0.06, -3.90, tile=1.5)
        m_gold.add_box(rx - 0.22, 4.65, -4.30, rx + 0.22, 5.20, -3.90, tile=1.5)
    # Horizontal steel structural girt beams + subtle architectural rear horizontal bands
    for hy in (-2.65, -0.58, 2.35, 4.62):
        m_steel.add_box(-17.8, hy - 0.10, -4.14, 17.8, hy + 0.10, -3.94, tile=3.0)
    # Central Rear VIP / Driver Backstage Double-Door Entrance Vestibule (ground level Y=-4.85..-1.85, X=-2.4..+2.4!)
    m_steel.add_box(-2.55, -4.85, -4.36, -2.25, -1.75, -3.88, tile=1.5)
    m_steel.add_box(2.25, -4.85, -4.36, 2.55, -1.75, -3.88, tile=1.5)
    m_gold.add_box(-2.85, -1.85, -4.40, 2.85, -1.62, -3.88, tile=2.0)  # Rear VIP doorway cantilevered canopy!
    m_glass.add_box(-2.22, -4.82, -4.04, -0.05, -1.88, -3.96, tile=1.5)  # Left tinted glass door
    m_glass.add_box(0.05, -4.82, -4.04, 2.22, -1.88, -3.96, tile=1.5)   # Right tinted glass door
    m_steel.add_box(-0.08, -4.85, -4.08, 0.08, -1.85, -3.94, tile=1.0)  # Center door mullion
    m_gold.add_box(-0.36, -3.85, -4.12, -0.26, -3.25, -4.02, tile=0.5)  # Left door pull handle
    m_gold.add_box(0.26, -3.85, -4.12, 0.36, -3.25, -4.02, tile=0.5)    # Right door pull handle
    # Flanking Rear Technical Louvered HVAC Ventilation Grilles (left & right lower service bays)
    for (lx0, lx1) in [(-15.5, -10.8), (-8.8, -4.6), (4.6, 8.8), (10.8, 15.5)]:
        m_louver.add_box(lx0, -4.25, -4.06, lx1, -2.85, -3.90, tile=2.5)
        m_steel.add_box(lx0 - 0.08, -4.32, -4.10, lx1 + 0.08, -4.23, -3.90, tile=1.5)
        m_steel.add_box(lx0 - 0.08, -2.87, -4.10, lx1 + 0.08, -2.78, -3.90, tile=1.5)
    # Upper Rear Architectural Branded Panel + Glass Mezzanine Clerestory Windows (Y = 2.65..4.15!)
    for (gx0, gx1) in [(-15.8, -10.2), (-7.8, -2.2), (2.2, 7.8), (10.2, 15.8)]:
        m_glass.add_box(gx0, 2.65, -4.04, gx1, 4.10, -3.92, tile=2.0)
        m_gold.add_box(gx0 - 0.08, 2.58, -4.08, gx1 + 0.08, 2.66, -3.92, tile=2.0)
        m_gold.add_box(gx0 - 0.08, 4.08, -4.08, gx1 + 0.08, 4.16, -3.92, tile=2.0)

    return {
        "stone": m_stone,
        "rear_cladding": m_rear,
        "gold_trim": m_gold,
        "steel": m_steel,
        "backdrop": m_back,
        "glass": m_glass,
        "louver": m_louver,
    }


def render_podium_3d_preview(meshes: dict[str, SimpleMesh]):
    """Render crisp shaded 3D Front (+Z), Rear (-Z), and 3/4 Rear-Side previews via pure numpy+PIL."""
    colors = {
        "stone": np.array([86, 88, 96], dtype=np.float32),
        "rear_cladding": np.array([188, 192, 200], dtype=np.float32),
        "gold_trim": np.array([220, 184, 114], dtype=np.float32),
        "steel": np.array([56, 62, 70], dtype=np.float32),
        "backdrop": np.array([34, 52, 86], dtype=np.float32),
        "glass": np.array([64, 116, 138], dtype=np.float32),
        "louver": np.array([82, 86, 94], dtype=np.float32),
    }
    W, H = 640, 440
    canvas = Image.new("RGB", (W * 3, H + 30), (16, 18, 24))
    dc = ImageDraw.Draw(canvas)
    views = [
        ("FRONT ELEVATION (+Z Crowd View)", 16.0, 16.0),
        ("REAR ELEVATION (-Z Backstage Facade + VIP Door)", 16.0, 196.0),
        ("REAR-SIDE 3/4 (Stepped Stairs + Rear Cladding)", 22.0, 226.0),
    ]
    light_dir = np.array([0.45, 0.72, 0.52], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)

    for vi, (title, elev_deg, azim_deg) in enumerate(views):
        panel = Image.new("RGB", (W, H), (22, 26, 34))
        dp = ImageDraw.Draw(panel)
        el = math.radians(elev_deg)
        az = math.radians(azim_deg)
        # Camera basis looking toward origin from (az, el)
        cam_fwd = np.array([-math.sin(az) * math.cos(el), -math.sin(el), -math.cos(az) * math.cos(el)], dtype=np.float32)
        cam_right = np.array([math.cos(az), 0.0, -math.sin(az)], dtype=np.float32)
        cam_up = np.cross(cam_right, cam_fwd)
        cam_up /= np.linalg.norm(cam_up)

        draw_list = []
        for k, sm in meshes.items():
            pos, _, _, _, tris = sm.to_arrays()
            if len(tris) == 0:
                continue
            v0, v1, v2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
            fn = np.cross(v1 - v0, v2 - v0)
            fn_l = np.linalg.norm(fn, axis=1, keepdims=True)
            fn = fn / np.maximum(fn_l, 1e-8)
            # Backface cull relative to orthographic view ray
            dot_v = fn @ (-cam_fwd)
            vis = dot_v > -0.05
            if not np.any(vis):
                continue
            tv0, tv1, tv2, tfn = v0[vis], v1[vis], v2[vis], fn[vis]
            cen = (tv0 + tv1 + tv2) / 3.0
            depth = cen @ cam_fwd  # larger = further away
            shade = np.clip(0.32 + 0.68 * np.abs(tfn @ light_dir), 0.25, 1.0)
            base_c = colors[k]
            for i in range(len(tv0)):
                pts2d = []
                for p in (tv0[i], tv1[i], tv2[i]):
                    px = float(p @ cam_right)
                    py = float(p @ cam_up)
                    sx = W * 0.5 + px * 11.2
                    sy = H * 0.54 - py * 11.2
                    pts2d.append((sx, sy))
                col = tuple(int(np.clip(c * shade[i], 0, 255)) for c in base_c)
                draw_list.append((float(depth[i]), pts2d, col))
        # Painter's sort back-to-front (largest depth first)
        draw_list.sort(key=lambda x: -x[0])
        for _, pts2d, col in draw_list:
            dp.polygon(pts2d, fill=col, outline=(18, 20, 24))
        canvas.paste(panel, (vi * W, 30))
        dc.text((vi * W + 12, 8), title, fill=(245, 240, 220))
    canvas.save(PREVIEW_DIR / "r23_podium_360_front_rear_verify.png")


if __name__ == "__main__":
    print("Generating r23 Part A high-craft textures & 360-degree podium preview...")
    generate_vintage_signboard_atlas()
    generate_ribbed_red_lantern_textures()
    generate_rc23_window_lightmaps()
    generate_podium_pbr_textures()
    pm = build_chaoshan_podium_360_meshes()
    tot_tris = sum(len(m.tris) for m in pm.values())
    print(f"  Chaoshan Podium 360 mesh built: {tot_tris} tris across {len(pm)} architectural materials!")
    render_podium_3d_preview(pm)
    print(f"  Saved all previews to {PREVIEW_DIR}")
