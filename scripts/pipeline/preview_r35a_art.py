"""Generate & preview r35a slender E2 neon tube quad layouts (#030 Shaoshi, #030 Kaimeiduo, #210 DIOTEL)
and #132 Zhongshan Pavilion celadon/ivory roof tile & carved wood lattice textures BEFORE building r35a."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt

ERP_S = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34s-startroad-on-r34r-20261209/shantou_n_dev.erp"
OUT = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35a_art")
OUT.mkdir(parents=True, exist_ok=True)


def binary_erode(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    m = mask.astype(bool).copy()
    for _ in range(iters):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        m = (
            p[1:-1, 1:-1]
            & p[:-2, 1:-1]
            & p[2:, 1:-1]
            & p[1:-1, :-2]
            & p[1:-1, 2:]
        )
    return m


def mask_to_slender_rects(
    gray_img: Image.Image,
    grid_w: int,
    grid_h: int,
    thresh: int = 180,
    erode_iters: int = 0,
    inset_frac: float = 0.22,
    v_clip: tuple[float, float] = (0.0, 1.0),
) -> list[tuple[float, float, float, float]]:
    """Extract continuous slender inner-core neon-tube quads from a grayscale brightness image:
    - Keeps every letter stroke 100% continuous (never breaks thin stems into dots!)
    - Leaves outer painted stroke rims (~25-35%) and ALL inner letter holes (`口,日,白,D,O`) open & readable!
    - Coalesces identical horizontal runs across rows into minimal low-poly UV quads."""
    im = gray_img.resize((grid_w, grid_h), Image.Resampling.BICUBIC)
    arr = np.asarray(im, dtype=np.float32)
    g = arr >= float(thresh)
    y_lo = int(round(v_clip[0] * grid_h))
    y_hi = int(round(v_clip[1] * grid_h))
    g[:y_lo, :] = False
    g[y_hi:, :] = False
    if erode_iters > 0:
        # Topology-preserving gentle erosion: never erase pixels that have no 8-neighbor core
        er = binary_erode(g, erode_iters)
        # Keep any pixel that is a local brightness peak (preserves thin continuous stems!)
        p = np.pad(arr, 1, mode="edge")
        is_ridge_x = (arr >= p[1:-1, :-2]) & (arr >= p[1:-1, 2:]) & g
        is_ridge_y = (arr >= p[:-2, 1:-1]) & (arr >= p[2:, 1:-1]) & g
        g = er | is_ridge_x | is_ridge_y
    H, W = g.shape
    row_runs: list[list[tuple[int, int]]] = []
    for y in range(H):
        runs = []
        x = 0
        while x < W:
            if g[y, x]:
                x0 = x
                while x < W and g[y, x]:
                    x += 1
                runs.append((x0, x))
            else:
                x += 1
        row_runs.append(runs)

    active: dict[tuple[int, int], int] = {}
    rects_px: list[tuple[int, int, int, int]] = []
    for y in range(H):
        cur = set(row_runs[y])
        for seg in list(active.keys()):
            if seg not in cur:
                rects_px.append((seg[0], active.pop(seg), seg[1], y))
        for seg in cur:
            if seg not in active:
                active[seg] = y
    for seg, y0 in active.items():
        rects_px.append((seg[0], y0, seg[1], H))

    rects_uv = []
    for x0, y0, x1, y1 in rects_px:
        dx = (x1 - x0) * inset_frac if (x1 - x0) <= 3 else 0.18
        dy = (y1 - y0) * inset_frac if (y1 - y0) <= 3 else 0.18
        u0 = (x0 + min(dx, 0.32)) / W
        u1 = (x1 - min(dx, 0.32)) / W
        v0 = (y0 + min(dy, 0.32)) / H
        v1 = (y1 - min(dy, 0.32)) / H
        if u1 > u0 and v1 > v0:
            rects_uv.append((u0, v0, u1, v1))
    return rects_uv


def render_sign_triptych(
    name: str,
    day_img: Image.Image,
    rects_uv: list[tuple[float, float, float, float]],
    glow_rgb: tuple[int, int, int],
    tube_day_rgb: tuple[int, int, int] = (92, 98, 102),
    scale_w: int = 512,
    scale_h: int = 192,
) -> Path:
    d = day_img.convert("RGB").resize((scale_w, scale_h), Image.Resampling.BILINEAR)
    day_with_tube = d.copy()
    dr1 = ImageDraw.Draw(day_with_tube)
    # Midnight darkened painted base + glowing neon tubes
    night_base = Image.fromarray((np.asarray(d, dtype=np.float32) * 0.24).astype(np.uint8), mode="RGB")
    dr2 = ImageDraw.Draw(night_base)
    for u0, v0, u1, v1 in rects_uv:
        box = [int(round(u0 * scale_w)), int(round(v0 * scale_h)), int(round(u1 * scale_w)), int(round(v1 * scale_h))]
        dr1.rectangle(box, fill=tube_day_rgb)
        dr2.rectangle(box, fill=glow_rgb)

    pad = 12
    canvas = Image.new("RGB", (scale_w * 3 + pad * 4, scale_h + 44), (24, 24, 28))
    canvas.paste(d, (pad, 32))
    canvas.paste(day_with_tube, (pad * 2 + scale_w, 32))
    canvas.paste(night_base, (pad * 3 + scale_w * 2, 32))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 8), f"{name}: (1) Pure Daytime Paint", fill=(230, 230, 230))
    dr.text((pad * 2 + scale_w, 8), f"(2) Day + Slender Unlit Tube ({len(rects_uv)} quads)", fill=(230, 230, 230))
    dr.text((pad * 3 + scale_w * 2, 8), f"(3) Midnight + E2 Auto Glow", fill=(120, 240, 255))
    out_p = OUT / f"{name}_triptych.png"
    canvas.save(out_p)
    return out_p


def make_pavilion_04_tiles() -> tuple[np.ndarray, np.ndarray]:
    """256x256 authentic Zhongshan Pavilion celadon-jade glazed bamboo roof tiles (image-1.png):
    muted weathered sage-celadon troughs (`瓦沟灰绿`) + bright pale-ivory grazed convex tile ridges
    and tile end lips (`瓦脊/瓦头近白`) so midday stays authentic jade-celadon and midnight catches
    crisp pale-ivory grazing highlights along every ridge instead of dark emerald."""
    W = H = 256
    rng = np.random.default_rng(13204)
    d = np.zeros((H, W, 4), dtype=np.uint8)
    s = np.zeros((H, W, 4), dtype=np.uint8)

    # 8 bamboo tile columns across 256px (32px pitch), 4 overlapping courses vertically (64px pitch)
    xs = np.arange(W, dtype=np.float32)
    ys = np.arange(H, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)

    u_col = (XX % 32.0) / 32.0  # 0..1 across one bamboo ridge + valley
    v_row = (YY % 64.0) / 64.0  # 0..1 down one tile course

    # Convex semicylindrical ridge centered at u_col = 0.50 (width ~0.58), recessed valley near 0.0/1.0
    dist_ridge = np.abs(u_col - 0.50) / 0.30
    ridge_h = np.clip(1.0 - dist_ridge ** 2, 0.0, 1.0)
    # Specular grazing crest right along the ridge spine & overhanging tile drip-lip (v_row in [0.02..0.14])
    crest = np.power(ridge_h, 2.2)
    drip_lip = np.exp(-((v_row - 0.09) / 0.055) ** 2) * np.clip(ridge_h * 1.35, 0.0, 1.0)
    # Deep shadow groove right under the tile overlap lip (v_row in [0.88..1.00])
    overlap_shadow = np.clip(1.0 - np.exp(-((v_row - 0.96) / 0.06) ** 2) * 0.72, 0.25, 1.0)
    # Subtle ceramic glaze micro-variation
    noise = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)
    # Smooth 3x3 noise
    noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, -1, 0) + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 5.0

    # Base muted celadon-sage valley (dark weathered gray-jade: RGB ~ 34, 58, 44)
    # Mid glazed jade body (RGB ~ 78, 126, 94)
    # Grazed ivory-celadon ridge crest & tile end lip (RGB ~ 188, 212, 194)
    r = (32.0 + 54.0 * ridge_h + 106.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 4.5
    g = (56.0 + 76.0 * ridge_h + 88.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 5.0
    b = (42.0 + 56.0 * ridge_h + 98.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 4.5

    d[..., 0] = np.clip(r, 12, 238).astype(np.uint8)
    d[..., 1] = np.clip(g, 18, 242).astype(np.uint8)
    d[..., 2] = np.clip(b, 14, 232).astype(np.uint8)
    d[..., 3] = 255

    # Surface map (F1 25 convention: R=specular/gloss or AO, G=roughness, B=metalness -> glossy glazed ridges, rougher valleys)
    rough = np.clip(0.62 - 0.36 * ridge_h - 0.12 * drip_lip, 0.16, 0.78)
    ao = np.clip(0.55 + 0.45 * overlap_shadow * (0.45 + 0.55 * ridge_h), 0.25, 1.0)
    s[..., 0] = (ao * 255).astype(np.uint8)
    s[..., 1] = (rough * 255).astype(np.uint8)
    s[..., 2] = 18  # dielectric ceramic glaze
    s[..., 3] = 255
    return d, s


def make_pavilion_05_wood() -> np.ndarray:
    """256x256 Zhongshan Pavilion carved warm-vermilion wood beams & lattice (image-1.png):
    rich lacquered cinnabar/vermilion wood grain with crisp dark carved-groove shadow contrast
    so illuminated wooden frames pop clearly against dark recessed holes."""
    W = H = 256
    rng = np.random.default_rng(13205)
    d = np.zeros((H, W, 4), dtype=np.uint8)
    xs = np.arange(W, dtype=np.float32)
    ys = np.arange(H, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)

    # Subtle horizontal wood grain streaks + carved molding grooves
    grain = np.sin(YY * 0.45 + np.sin(XX * 0.08) * 1.4) * 0.5 + 0.5
    fine = rng.normal(0.0, 4.0, (H, W)).astype(np.float32)
    molding = 1.0 - 0.38 * (np.exp(-((YY % 64.0 - 3.0) / 2.2) ** 2) + np.exp(-((YY % 64.0 - 61.0) / 2.2) ** 2))
    # Warm sunlit-friendly lacquered cinnabar/red-ochre wood (matches image-1.png lit columns & lattice frames!)
    r = (142.0 + 26.0 * grain) * molding + fine
    g = (58.0 + 18.0 * grain) * molding + fine * 0.5
    b = (36.0 + 11.0 * grain) * molding + fine * 0.4
    d[..., 0] = np.clip(r, 42, 205).astype(np.uint8)
    d[..., 1] = np.clip(g, 16, 110).astype(np.uint8)
    d[..., 2] = np.clip(b, 10, 75).astype(np.uint8)
    d[..., 3] = 255
    return d


def main():
    ar = erp.open_erp(ERP_S)
    by_id = {r.identifier: r for r in ar.resources}

    def load_img(tn):
        t = gfx.Textur.aus_ressource(by_id[f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{tn}.image"], mit_daten=True)
        return gt.textur_bild(t)

    # 1) #030 Shaoshi Dental — crisp slender inner-core of `邵氏牙科` (ridge-preserving!)
    sh_d = load_img("usr_rc28_b030_shaoshi_d.tif")
    sh_gray = sh_d.convert("L")
    sh_rects = mask_to_slender_rects(sh_gray, grid_w=160, grid_h=48, thresh=165, erode_iters=1, inset_frac=0.18, v_clip=(0.06, 0.66))
    p1 = render_sign_triptych("b030_shaoshi", sh_d, sh_rects, (255, 245, 224))
    print(f"Shaoshi: {len(sh_rects)} quads ({len(sh_rects)*2} tris/board) -> {p1}")

    # 2) #030 Kaimeiduo — crisp slender inner-core of `凯美多`
    km_d = load_img("usr_rc28_b030_kaimeiduo_d.tif")
    km_arr = np.asarray(km_d.convert("RGB"), dtype=np.float32)
    # Use warm gold channel score (high R & G vs dark maroon bg)
    km_score = Image.fromarray(np.clip((km_arr[..., 0] * 0.55 + km_arr[..., 1] * 0.45 - 50.0) * 1.4, 0, 255).astype(np.uint8), "L")
    km_rects = mask_to_slender_rects(km_score, grid_w=160, grid_h=48, thresh=145, erode_iters=1, inset_frac=0.18, v_clip=(0.06, 0.66))
    p2 = render_sign_triptych("b030_kaimeiduo", km_d, km_rects, (255, 214, 96))
    print(f"Kaimeiduo: {len(km_rects)} quads ({len(km_rects)*2} tris/board) -> {p2}")

    # 3) #210 DIOTEL Queen Hotel (512x256 razor-sharp glyph mask — ridge-preserving continuous strokes!)
    b210_d = load_img("usr_rc03_b210_582929201_07_d.tif")
    b210_lm = load_img("usr_r34p_b210_07_diotel_lm.tif")
    lm_arr = np.asarray(b210_lm.convert("RGB"), dtype=np.float32)
    b210_score = Image.fromarray(np.clip(np.maximum(lm_arr[..., 1], lm_arr[..., 2]), 0, 255).astype(np.uint8), "L")
    b210_rects = mask_to_slender_rects(b210_score, grid_w=180, grid_h=64, thresh=140, erode_iters=1, inset_frac=0.14, v_clip=(0.15, 0.92))
    p3 = render_sign_triptych("b210_diotel", b210_d.resize((512, 256), Image.Resampling.BILINEAR), b210_rects, (48, 238, 255), scale_w=512, scale_h=256)
    print(f"B210 DIOTEL: {len(b210_rects)} quads ({len(b210_rects)*2} tris total across 5 arc segs) -> {p3}")

    # 4) #132 Pavilion celadon-ivory tiles & carved vermilion wood
    pav04_d, pav04_s = make_pavilion_04_tiles()
    pav05_d = make_pavilion_05_wood()
    Image.fromarray(pav04_d, "RGBA").save(OUT / "pav04_tiles_d.png")
    Image.fromarray(pav04_s, "RGBA").save(OUT / "pav04_tiles_s.png")
    Image.fromarray(pav05_d, "RGBA").save(OUT / "pav05_wood_d.png")
    print(f"Pavilion 04 tiles meanRGB={pav04_d[...,:3].mean(axis=(0,1)).round(1).tolist()} max={pav04_d[...,:3].max(axis=(0,1)).tolist()}")
    print(f"Pavilion 05 wood  meanRGB={pav05_d[...,:3].mean(axis=(0,1)).round(1).tolist()}")


if __name__ == "__main__":
    main()
