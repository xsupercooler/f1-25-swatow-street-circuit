"""Polish 512x512 8-panel #116 atlas (soft top-cornice aging patina, ZERO harsh vertical scratch lines!)
and verify exact #132 slot 04 & slot 05 LML HDR distributions against r34h per Codex R34-027."""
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
    for cand in (r"C:\Windows\Fonts\STXINGKA.TTF", r"C:\Windows\Fonts\simkai.ttf", r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simsun.ttc"):
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()

def make_r34p_116_atlas() -> np.ndarray:
    rng = np.random.default_rng(1162028)
    W, H = 512, 512
    im = Image.new("RGBA", (W, H), (36, 30, 26, 255))
    dr = ImageDraw.Draw(im)

    # Row 0 Left (0..256, 0..128): 裕盛行 (USED ONCE at West Bay 2!)
    dr.rectangle([0, 0, 255, 127], fill=(82, 54, 34, 255))
    for x in range(0, 256, 6):
        sh = int(rng.integers(-8, 9))
        dr.rectangle([x, 4, min(255, x + 4), 123], fill=(86 + sh, 56 + sh // 2, 35 + sh // 2, 255))
        dr.line([(x + 5, 4), (x + 5, 123)], fill=(44, 28, 18, 255), width=1)
    dr.rectangle([0, 0, 255, 6], fill=(42, 28, 20, 255)); dr.rectangle([0, 121, 255, 127], fill=(38, 25, 18, 255))
    dr.rectangle([0, 0, 5, 127], fill=(42, 28, 20, 255)); dr.rectangle([250, 0, 255, 127], fill=(42, 28, 20, 255))
    dr.rectangle([6, 7, 249, 120], outline=(142, 108, 62, 255), width=1)
    f_big = load_cjk_font(62)
    for ch, cx in (("裕", 36), ("盛", 104), ("行", 172)):
        dr.text((cx + 2, 32), ch, font=f_big, fill=(38, 12, 10, 255))
        dr.text((cx, 30), ch, font=f_big, fill=(198, 34, 24, 255))

    # Row 0 Right (256..512, 0..128): 民泰行 (USED ONCE at West Bay 1!)
    dr.rectangle([256, 0, 511, 127], fill=(52, 32, 24, 255))
    for y in range(6, 122, 4):
        sh = int(rng.integers(-4, 5))
        dr.line([(260, y), (506, y)], fill=(56 + sh, 35 + sh // 2, 26 + sh // 2, 255), width=2)
    dr.rectangle([256, 0, 511, 6], fill=(34, 20, 16, 255)); dr.rectangle([256, 121, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([256, 0, 261, 127], fill=(34, 20, 16, 255)); dr.rectangle([506, 0, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([264, 9, 503, 118], outline=(186, 142, 62, 255), width=2)
    f_med = load_cjk_font(54)
    for ch, cx in (("民", 296), ("泰", 358), ("行", 420)):
        dr.text((cx + 2, 36), ch, font=f_med, fill=(28, 16, 10, 255))
        dr.text((cx, 34), ch, font=f_med, fill=(232, 182, 68, 255))

    # Row 1 Left: Variant 1 — Burgundy-mahogany fluted wood w/ double gold molding & corner fretwork
    dr.rectangle([0, 128, 255, 255], fill=(92, 26, 24, 255))
    for x in range(6, 250, 5):
        sh = int(rng.integers(-5, 6))
        dr.rectangle([x, 134, min(249, x + 3), 249], fill=(95 + sh, 28 + sh // 2, 25 + sh // 2, 255))
        dr.line([(x + 4, 134), (x + 4, 249)], fill=(66, 18, 16, 255), width=1)
    dr.rectangle([0, 128, 255, 134], fill=(44, 20, 18, 255)); dr.rectangle([0, 249, 255, 255], fill=(40, 18, 16, 255))
    dr.rectangle([0, 128, 5, 255], fill=(44, 20, 18, 255)); dr.rectangle([250, 128, 255, 255], fill=(44, 20, 18, 255))
    dr.rectangle([9, 138, 246, 245], outline=(184, 142, 68, 255), width=2)
    dr.rectangle([15, 144, 240, 239], outline=(146, 108, 52, 255), width=1)
    for (cx0, cy0, dx, dy) in ((15, 144, 14, 14), (240, 144, -14, 14), (15, 239, 14, -14), (240, 239, -14, -14)):
        dr.line([(cx0, cy0 + dy), (cx0 + dx, cy0 + dy), (cx0 + dx, cy0)], fill=(192, 150, 74, 255), width=2)
    dr.rectangle([30, 160, 225, 223], fill=(78, 22, 20, 255), outline=(168, 128, 62, 255), width=1)

    # Row 1 Right: Variant 2 — Dark bronze-teak 3-bay louvered fascia
    dr.rectangle([256, 128, 511, 255], fill=(48, 42, 37, 255))
    for x in range(262, 506, 6):
        sh = int(rng.integers(-5, 6))
        dr.rectangle([x, 134, min(505, x + 4), 249], fill=(52 + sh, 46 + sh, 40 + sh, 255))
        dr.line([(x + 5, 134), (x + 5, 249)], fill=(32, 28, 24, 255), width=1)
    dr.rectangle([256, 128, 511, 134], fill=(30, 26, 24, 255)); dr.rectangle([256, 249, 511, 255], fill=(28, 24, 22, 255))
    dr.rectangle([256, 128, 261, 255], fill=(30, 26, 24, 255)); dr.rectangle([506, 128, 511, 255], fill=(30, 26, 24, 255))
    dr.rectangle([265, 137, 502, 246], outline=(156, 128, 78, 255), width=1)
    dr.rectangle([274, 152, 493, 155], fill=(166, 136, 82, 255)); dr.rectangle([274, 228, 493, 231], fill=(166, 136, 82, 255))
    for bx0, bx1 in ((276, 342), (350, 417), (425, 491)):
        dr.rectangle([bx0, 162, bx1, 221], fill=(40, 34, 30, 255), outline=(128, 104, 64, 255), width=1)

    # Row 2 Left: Variant 3 — Weathered vermilion-oxblood horizontal plank fascia w/ vintage left roundel & brass bars
    dr.rectangle([0, 256, 255, 383], fill=(112, 34, 27, 255))
    for y in range(262, 378, 10):
        sh = int(rng.integers(-6, 7))
        dr.rectangle([6, y, 249, min(377, y + 8)], fill=(112 + sh, 34 + sh // 2, 27 + sh // 2, 255))
        dr.line([(6, y + 9), (249, y + 9)], fill=(74, 22, 18, 255), width=1)
    dr.rectangle([0, 256, 255, 262], fill=(54, 22, 18, 255)); dr.rectangle([0, 377, 255, 383], fill=(48, 20, 16, 255))
    dr.rectangle([0, 256, 5, 383], fill=(54, 22, 18, 255)); dr.rectangle([250, 256, 255, 383], fill=(54, 22, 18, 255))
    dr.rectangle([12, 268, 243, 371], outline=(206, 182, 134, 255), width=2)
    dr.ellipse([28, 294, 78, 344], fill=(88, 24, 20, 255), outline=(204, 170, 98, 255), width=2)
    dr.ellipse([36, 302, 70, 336], outline=(168, 136, 74, 255), width=1)
    dr.rectangle([94, 304, 226, 309], fill=(192, 160, 98, 255))
    dr.rectangle([94, 330, 198, 333], fill=(164, 134, 82, 255))

    # Row 2 Right: Variant 4 — Warm weathered teak-walnut signbox w/ recessed ivory-parchment fascia band
    dr.rectangle([256, 256, 511, 383], fill=(74, 54, 38, 255))
    for x in range(262, 506, 8):
        sh = int(rng.integers(-6, 7))
        dr.rectangle([x, 262, min(505, x + 6), 377], fill=(76 + sh, 55 + sh // 2, 39 + sh // 2, 255))
        dr.line([(x + 7, 262), (x + 7, 377)], fill=(48, 34, 24, 255), width=1)
    dr.rectangle([256, 256, 511, 262], fill=(38, 28, 20, 255)); dr.rectangle([256, 377, 511, 383], fill=(34, 24, 18, 255))
    dr.rectangle([256, 256, 261, 383], fill=(38, 28, 20, 255)); dr.rectangle([506, 256, 511, 383], fill=(38, 28, 20, 255))
    dr.rectangle([272, 274, 495, 365], fill=(192, 178, 150, 255), outline=(62, 44, 30, 255), width=2)
    dr.rectangle([278, 280, 489, 359], outline=(138, 112, 76, 255), width=1)

    # Row 3 Left: Variant 5 — Deep heritage teal-slate metal fascia w/ brushed brass perimeter & twin panels
    dr.rectangle([0, 384, 255, 511], fill=(32, 52, 50, 255))
    for y in range(390, 506, 6):
        sh = int(rng.integers(-4, 5))
        dr.line([(6, y), (249, y)], fill=(35 + sh, 56 + sh, 54 + sh, 255), width=3)
    dr.rectangle([0, 384, 255, 390], fill=(22, 34, 34, 255)); dr.rectangle([0, 505, 255, 511], fill=(20, 32, 32, 255))
    dr.rectangle([0, 384, 5, 511], fill=(22, 34, 34, 255)); dr.rectangle([250, 384, 255, 511], fill=(22, 34, 34, 255))
    dr.rectangle([10, 394, 245, 501], outline=(176, 152, 98, 255), width=2)
    dr.rectangle([18, 404, 122, 491], fill=(26, 44, 42, 255), outline=(124, 108, 72, 255), width=1)
    dr.rectangle([132, 404, 237, 491], fill=(26, 44, 42, 255), outline=(124, 108, 72, 255), width=1)

    # Row 3 Right: Variant 6 — Dark espresso-slate horizontal ribbed metal shopboard w/ bronze border
    dr.rectangle([256, 384, 511, 511], fill=(56, 46, 40, 255))
    for y in range(394, 504, 14):
        dr.line([(264, y), (503, y)], fill=(38, 30, 26, 255), width=2)
        dr.line([(264, y + 2), (503, y + 2)], fill=(76, 64, 54, 255), width=1)
    dr.rectangle([256, 384, 511, 390], fill=(32, 26, 24, 255)); dr.rectangle([256, 505, 511, 511], fill=(30, 24, 22, 255))
    dr.rectangle([256, 384, 261, 511], fill=(32, 26, 24, 255)); dr.rectangle([506, 384, 511, 511], fill=(32, 26, 24, 255))
    dr.rectangle([268, 398, 499, 497], outline=(164, 134, 84, 255), width=2)
    dr.rectangle([282, 412, 485, 483], fill=(46, 38, 34, 255), outline=(112, 92, 62, 255), width=1)

    # Apply subtle smooth top-cornice AO shading & soft mottled coastal patina per 256x128 cell (ZERO harsh lines!)
    arr = np.asarray(im, dtype=np.float32)
    yy = (np.arange(H, dtype=np.float32) % 128) / 128.0
    xx = (np.arange(W, dtype=np.float32) % 256) / 256.0
    top_ao = 0.88 + 0.12 * np.clip(yy / 0.16, 0.0, 1.0)
    bot_ao = 0.93 + 0.07 * np.clip((1.0 - yy) / 0.12, 0.0, 1.0)
    # Soft low-frequency coastal aging patina
    coarse = rng.normal(1.0, 0.045, (H // 16, W // 16)).astype(np.float32)
    patina = np.asarray(Image.fromarray(np.clip(coarse * 128.0, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 128.0
    mult = (top_ao * bot_ao)[:, None] * patina
    arr[:, :, :3] = np.clip(arr[:, :, :3] * mult[:, :, None] + rng.normal(0.0, 1.8, (H, W, 3)), 8, 248)
    rgba = arr.astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(EVIDENCE_DIR / "agy-r34p-116-shopsigns-atlas-d.png")
    return rgba

make_r34p_116_atlas()
print("Saved polished agy-r34p-116-shopsigns-atlas-d.png")

# Exact LML Q(1,1) HDR calibration for #132 slot 04 & slot 05
def eval_q11_hdr(u1: np.ndarray, v1: np.ndarray) -> np.ndarray:
    def ss(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    w_v = np.power(np.clip(v1, 0.0, 1.0), 1.45)[:, None]
    t_ab = ss(0.28, 0.36, u1)[:, None]
    t_bc = ss(0.64, 0.72, u1)[:, None]
    col_a = (5.0 + (260.0 - 5.0) * w_v) * np.array([[0.72, 1.05, 0.96]], dtype=np.float32)
    col_b = (4.5 + (245.0 - 4.5) * w_v) * np.array([[1.00, 0.56, 0.17]], dtype=np.float32)
    col_c = (8.0 + (780.0 - 8.0) * w_v) * np.array([[1.00, 0.62, 0.21]], dtype=np.float32)
    return (1.0 - t_ab) * col_a + (t_ab * (1.0 - t_bc)) * col_b + t_bc * col_c

ar = erp.open_erp(R34J_ERP)
by = {r.identifier: r for r in ar.resources}
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
mod = gfx.GfxModell.aus_bytes(by[PAV_BASE + "?model"].data())
m0 = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
vb0 = gfx.GfxPuffer.aus_ressource(by[m0.vb_kennungen[0]])
vb1 = gfx.GfxPuffer.aus_ressource(by[m0.vb_kennungen[1]])
vb3 = gfx.GfxPuffer.aus_ressource(by[m0.vb_kennungen[3]])
ib = gfx.GfxPuffer.aus_ressource(by[m0.ib_kennungen[0]]).indizes()

pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
nrm = np.frombuffer(vb1.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
uv4_h = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)

x, y, zc = pos[:, 0], pos[:, 1], pos[:, 2]
r_xz = np.hypot(x, zc)
rad_x = np.where(r_xz > 1e-4, x / np.maximum(r_xz, 1e-4), 1.0)
rad_z = np.where(r_xz > 1e-4, zc / np.maximum(r_xz, 1e-4), 0.0)
nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
n_out = np.clip(nx * rad_x + nz * rad_z, -1.0, 1.0)
key_dir = np.array([0.62, 0.30, -0.73], dtype=np.float32); key_dir /= np.linalg.norm(key_dir)
n_key = np.clip(nx * key_dir[0] + ny * key_dir[1] + nz * key_dir[2], -1.0, 1.0)

# SLOT 04: preserve r34h mean energy (~78..85, 102..112, 86..96) while shifting lit crests & outer eaves toward pale grey-celadon / warm-white grazing (higher R/G on P90!) & deepening shaded valleys (P10 ~30/45/41)!
tier_rim = np.where(y < 6.5, 4.35, np.where(y < 9.4, 3.30, 2.30))
rim_fac = np.clip((r_xz - (tier_rim - 1.25)) / 1.35, 0.0, 1.0)
up_fac = np.clip(ny, 0.0, 1.0)
lit_key = np.clip(0.55 + 0.45 * n_key, 0.0, 1.0)
crest_fac = np.power(up_fac, 1.15) * np.power(lit_key, 0.95)
hip_peak = np.power(np.abs(np.cos(4.0 * np.arctan2(zc, x))), 2.2)
tier_boost = np.where(y > 9.3, 0.10, np.where(y > 6.5, 0.06, 0.02))
eave_edge = np.clip((rim_fac - 0.55) / 0.45, 0.0, 1.0) * np.clip((ny + 0.25) / 0.55, 0.0, 1.0)

u1_04_p = np.clip(0.18 + 0.140 * crest_fac + 0.055 * eave_edge, 0.18, 0.355)
v1_04_p = np.clip(0.20 + 0.58 * crest_fac + 0.24 * np.power(rim_fac, 1.30) + 0.09 * hip_peak + tier_boost, 0.19, 0.99)

# SLOT 05: preserve r34h mean (~265..285) & P90 (~505..540) near lanterns, while deepening recessed shadows (P10 ~80..100)!
out_lit = np.clip(n_out, 0.0, 1.0) * np.clip(0.40 + 0.60 * lit_key, 0.0, 1.0)
near_lantern = np.clip(1.0 - np.minimum(np.minimum(np.abs(y - 4.0), np.abs(y - 6.8)), np.abs(y - 9.4)) / 1.6, 0.0, 1.0)
wood_light = np.clip(0.68 * np.power(out_lit, 0.85) + 0.32 * near_lantern - 0.28 * np.clip(-ny, 0.0, 1.0), 0.0, 1.0)
u1_05_p = np.clip(0.66 + 0.22 * wood_light, 0.66, 0.88)
v1_05_p = np.clip(0.18 + 0.72 * np.power(wood_light, 1.05), 0.16, 0.93)

def report_slot(slot_name, u1_new, v1_new):
    ids_list = []
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        if m0.materialnamen[tn.material] == slot_name:
            ids_list.append((ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3))
    tris = np.concatenate(ids_list, axis=0)
    p = pos[tris]
    areas = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    w = areas / areas.sum()
    for tag, u_arr, v_arr in (("r34h_orig", uv4_h[:, 2], uv4_h[:, 3]), ("r34p_final", u1_new, v1_new)):
        rgb_v = eval_q11_hdr(u_arr, v_arr)
        rgb_t = rgb_v[tris].mean(axis=1)
        mean_aw = (rgb_t * w[:, None]).sum(axis=0)
        p10 = np.percentile(rgb_t, 10, axis=0)
        p50 = np.percentile(rgb_t, 50, axis=0)
        p90 = np.percentile(rgb_t, 90, axis=0)
        print(f"  slot {slot_name} ({len(tris):5d} tris) [{tag:10s}]: area_mean={mean_aw.round(2).tolist()} | P10={p10.round(1).tolist()} | P50={p50.round(1).tolist()} | P90={p90.round(1).tolist()}")

print("\n=== #132 PAVILION AREA-WEIGHTED LML HDR FINAL CALIBRATION (r34h vs r34p) ===")
report_slot("04", u1_04_p, v1_04_p)
report_slot("05", u1_05_p, v1_05_p)
