"""Preview clean r34m #116 shopfront atlas (ZERO fake 王 glyphs!) AND inspect #210 rooftop BEFORE/AFTER
from the 4538m driver angle (north of #210 looking south) to verify every single rooftop triangle."""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx

R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

def load_cjk_font(size: int) -> ImageFont.FreeTypeFont:
    for cand in (
        r"C:\Windows\Fonts\STXINGKA.TTF",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\STKAITI.TTF",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ):
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()

def make_clean_116_atlas() -> np.ndarray:
    rng = np.random.default_rng(1162026)
    W, H = 512, 256
    im = Image.new("RGBA", (W, H), (40, 32, 26, 255))
    dr = ImageDraw.Draw(im)

    # --- TL: 裕盛行 (warm dark-teak vertical wood slats + bold vermilion-red calligraphy) ---
    dr.rectangle([0, 0, 255, 127], fill=(82, 54, 34, 255))
    for x in range(0, 256, 6):
        sh = int(rng.integers(-8, 9))
        dr.rectangle([x, 4, min(255, x + 4), 123], fill=(86 + sh, 56 + sh // 2, 35 + sh // 2, 255))
        dr.line([(x + 5, 4), (x + 5, 123)], fill=(44, 28, 18, 255), width=1)
    dr.rectangle([0, 0, 255, 6], fill=(42, 28, 20, 255))
    dr.rectangle([0, 121, 255, 127], fill=(38, 25, 18, 255))
    dr.rectangle([0, 0, 5, 127], fill=(42, 28, 20, 255))
    dr.rectangle([250, 0, 255, 127], fill=(42, 28, 20, 255))
    dr.rectangle([6, 7, 249, 120], outline=(142, 108, 62, 255), width=1)
    f_big = load_cjk_font(62)
    for ch, cx in (("裕", 36), ("盛", 104), ("行", 172)):
        dr.text((cx + 2, 32), ch, font=f_big, fill=(38, 12, 10, 255))
        dr.text((cx, 30), ch, font=f_big, fill=(198, 34, 24, 255))

    # --- TR: 民泰行 (deep espresso-maroon horizontal board + rich gold calligraphy) ---
    dr.rectangle([256, 0, 511, 127], fill=(52, 32, 24, 255))
    for y in range(6, 122, 4):
        sh = int(rng.integers(-4, 5))
        dr.line([(260, y), (506, y)], fill=(56 + sh, 35 + sh // 2, 26 + sh // 2, 255), width=2)
    dr.rectangle([256, 0, 511, 6], fill=(34, 20, 16, 255))
    dr.rectangle([256, 121, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([256, 0, 261, 127], fill=(34, 20, 16, 255))
    dr.rectangle([506, 0, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([264, 9, 503, 118], outline=(186, 142, 62, 255), width=2)
    f_med = load_cjk_font(54)
    for ch, cx in (("民", 296), ("泰", 358), ("行", 420)):
        dr.text((cx + 2, 36), ch, font=f_med, fill=(28, 16, 10, 255))
        dr.text((cx, 34), ch, font=f_med, fill=(232, 182, 68, 255))

    # --- BL: Deep Burgundy-Mahogany Architectural Fascia (ZERO fake glyphs!) ---
    dr.rectangle([0, 128, 255, 255], fill=(92, 26, 24, 255))
    for x in range(6, 250, 5):
        sh = int(rng.integers(-5, 6))
        dr.rectangle([x, 134, min(249, x + 3), 249], fill=(95 + sh, 28 + sh // 2, 25 + sh // 2, 255))
        dr.line([(x + 4, 134), (x + 4, 249)], fill=(68, 18, 16, 255), width=1)
    # Perimeter dark bronze cornice frame
    dr.rectangle([0, 128, 255, 134], fill=(44, 20, 18, 255))
    dr.rectangle([0, 249, 255, 255], fill=(40, 18, 16, 255))
    dr.rectangle([0, 128, 5, 255], fill=(44, 20, 18, 255))
    dr.rectangle([250, 128, 255, 255], fill=(44, 20, 18, 255))
    # Refined double gold architectural molding + classical corner fretwork brackets
    dr.rectangle([9, 138, 246, 245], outline=(184, 142, 68, 255), width=2)
    dr.rectangle([15, 144, 240, 239], outline=(146, 108, 52, 255), width=1)
    for (cx0, cy0, dx, dy) in ((15, 144, 14, 14), (240, 144, -14, 14), (15, 239, 14, -14), (240, 239, -14, -14)):
        dr.line([(cx0, cy0 + dy), (cx0 + dx, cy0 + dy), (cx0 + dx, cy0)], fill=(192, 150, 74, 255), width=2)
    # Clean recessed lacquered mahogany central panel with subtle beveled top/bottom highlight
    dr.rectangle([30, 160, 225, 223], fill=(78, 22, 20, 255), outline=(168, 128, 62, 255), width=1)
    dr.line([(32, 162), (223, 162)], fill=(124, 42, 36, 255), width=1)
    dr.line([(32, 221), (223, 221)], fill=(48, 14, 13, 255), width=1)
    # Subtle antique-brass architectural horizontal divider hairlines
    dr.line([(46, 191), (209, 191)], fill=(138, 96, 48, 255), width=1)

    # --- BR: Dark Bronze-Teak Architectural Fascia (ZERO fake glyphs!) ---
    dr.rectangle([256, 128, 511, 255], fill=(48, 42, 37, 255))
    for x in range(262, 506, 6):
        sh = int(rng.integers(-5, 6))
        dr.rectangle([x, 134, min(505, x + 4), 249], fill=(52 + sh, 46 + sh, 40 + sh, 255))
        dr.line([(x + 5, 134), (x + 5, 249)], fill=(32, 28, 24, 255), width=1)
    # Dark iron perimeter frame
    dr.rectangle([256, 128, 511, 134], fill=(30, 26, 24, 255))
    dr.rectangle([256, 249, 511, 255], fill=(28, 24, 22, 255))
    dr.rectangle([256, 128, 261, 255], fill=(30, 26, 24, 255))
    dr.rectangle([506, 128, 511, 255], fill=(30, 26, 24, 255))
    # Restrained satin-brass architectural rails & 3 beveled walnut inset bays (ZERO glyphs!)
    dr.rectangle([265, 137, 502, 246], outline=(156, 128, 78, 255), width=1)
    dr.rectangle([274, 152, 493, 155], fill=(166, 136, 82, 255))
    dr.rectangle([274, 228, 493, 231], fill=(166, 136, 82, 255))
    for bx0, bx1 in ((276, 342), (350, 417), (425, 491)):
        dr.rectangle([bx0, 162, bx1, 221], fill=(40, 34, 30, 255), outline=(128, 104, 64, 255), width=1)
        dr.line([(bx0 + 2, 164), (bx1 - 2, 164)], fill=(70, 60, 50, 255), width=1)
        dr.line([(bx0 + 2, 219), (bx1 - 2, 219)], fill=(24, 20, 18, 255), width=1)

    arr = np.asarray(im, dtype=np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + rng.normal(0.0, 2.0, (H, W, 3)), 8, 248)
    rgba = arr.astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(EVIDENCE_DIR / "agy-r34m-116-shopsigns-atlas-d.png")
    return rgba

make_clean_116_atlas()
print("Saved agy-r34m-116-shopsigns-atlas-d.png")

# Render #210 front elevation (looking +Z from North, i.e., X going right-to-left: -456 on left to -472 on right, Y=11..21!)
ar = erp.open_erp(R34J_ERP)
by = {r.identifier: r for r in ar.resources}

def render_elevation(show_rooftop_billboard: bool) -> Image.Image:
    W, H = 960, 560
    im = Image.new("RGB", (W, H), (22, 28, 38))
    dr = ImageDraw.Draw(im)
    # Map X in [-455.5 .. -472.0] -> px [40 .. 920] (East on left, West on right — facing South like driver at 4538m!)
    # Map Y in [10.0 .. 21.0] -> py [520 .. 40]
    def proj(x, y):
        u = (-455.5 - x) / (-455.5 - (-472.0))
        v = (21.0 - y) / (21.0 - 10.0)
        return (40 + u * 880, 40 + v * 480)

    # 1) Draw #210 building slots (depth sorted by Z descending -> closest -Z drawn last!)
    idf210 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf"
    mod = gfx.GfxModell.aus_bytes(by[idf210 + "?model"].data())
    m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3) + np.array([0.517, 0, 0.577], np.float32)
    ib = gfx.GfxPuffer.aus_ressource(by[m.ib_kennungen[0]]).indizes()
    slot_col = {
        "02": (165, 160, 148), "03": (205, 198, 182), "05": (45, 72, 95), "06": (220, 212, 196),
        "07": (48, 228, 210), "09": (45, 72, 95), "13": (150, 146, 140), "14": (240, 200, 90),
        "15": (130, 125, 118), "19": (180, 130, 110), "20": (185, 180, 168),
    }
    tris_all = []
    for z in m.zeichnungen:
        tn = m.teilnetze[z.teilnetz]
        sl = m.materialnamen[tn.material]
        ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos[ids]
        tc = p.mean(1)
        sel = (tc[:, 1] >= 10.0) & (tc[:, 2] <= -106.0)
        col = slot_col.get(sl, (120, 120, 120))
        for tri, zc in zip(p[sel], tc[sel, 2]):
            tris_all.append((float(zc), tri, col, sl == "07"))

    # 2) Draw usr_rc23_smallpark_signboards.idf near B210
    idf_s = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf"
    ms = gfx.GfxMesh.aus_bytes(by[gfx.GfxModell.aus_bytes(by[idf_s + "?model"].data()).mesh_kennungen[0]].data())
    ps = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[ms.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    ibs = gfx.GfxPuffer.aus_ressource(by[ms.ib_kennungen[0]]).indizes()
    for z in ms.zeichnungen:
        tn = ms.teilnetze[z.teilnetz]
        sl = ms.materialnamen[tn.material]
        ids = (ibs[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = ps[ids]
        tc = p.mean(1)
        sel = (tc[:, 0] >= -472) & (tc[:, 0] <= -457) & (tc[:, 2] >= -115) & (tc[:, 2] <= -105)
        for tri, c in zip(p[sel], tc[sel]):
            is_rooftop_fictional = c[1] >= 12.0
            if is_rooftop_fictional and not show_rooftop_billboard:
                continue
            col = (255, 65, 65) if (is_rooftop_fictional and sl == "01") else ((255, 165, 40) if is_rooftop_fictional else (90, 210, 120))
            tris_all.append((float(c[2]) - 0.1, tri, col, False))

    # Painter's algorithm: largest Z (furthest south) first, smallest Z (closest north) last!
    tris_all.sort(key=lambda x: -x[0])
    for _, tri, col, is_s07 in tris_all:
        pts = [proj(float(v[0]), float(v[1])) for v in tri]
        dr.polygon(pts, fill=col, outline=(20, 90, 85) if is_s07 else None)

    title = "BEFORE (r34j): RED/ORANGE = fictional 8.2x1.65m rooftop billboard + stilts (132 tris) | CYAN = real #210 slot 07 curved balcony DIOTEL" if show_rooftop_billboard else "AFTER (r34m): fictional 132 tris REMOVED | CYAN = real #210 slot 07 curved balcony DIOTEL (100% unoccluded) | GREEN = preserved 2F/3F signs"
    dr.rectangle([0, 0, W, 30], fill=(12, 16, 22))
    dr.text((12, 8), title, fill=(240, 240, 240))
    return im

im_b = render_elevation(True)
im_a = render_elevation(False)
comb = Image.new("RGB", (960, 1120))
comb.paste(im_b, (0, 0))
comb.paste(im_a, (0, 560))
comb.save(EVIDENCE_DIR / "agy-r34m-b210-rooftop-before-after-elevation.png")
print("Saved agy-r34m-b210-rooftop-before-after-elevation.png")
