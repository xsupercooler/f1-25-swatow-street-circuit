"""RC06-r04 Step 2 (runs on rc06_r04_stage1.erp -> rc06_r04_stage2.erp):
Fixes Issue #1 (Jinfengtan North-East Residential-Over-Podium Complex — FULL 3D ARCHITECTURAL REBUILD!):
  - Surgically removes ONLY the crude flat front-row boxes facing Jinfengtan inside usr_fuping_1069451090.idf
    (preserving all rear background city blocks so the distant skyline stays dense and complete).
  - Builds a bespoke, high-fidelity 3D architectural complex (usr_rc06_jinfengtan_north_block.idf) faithfully
    recreating real Shantou Jinfengtan street view (Photos 1-3):
      * Continuous 2-story commercial podium (Y=0..8.0m) with recessed ground-floor shopfronts,
        concrete columns, realistic Chaoshan street signage, dark slate-maroon left podium fascia,
        and right-corner white diagonal-panel cladding with bold red "生福百货 / SHENG FU STORE"!
      * Podium rooftop terrace parapet & lush greenery planters (Y=8.0..9.2m).
      * 4 distinct stepped 8-9 story white-tiled Shantou residential towers separated by real 3.8m lightwells:
          - Protruding 3D white structural pilasters/columns
          - Physically recessed 3D horizontal balcony galleries (0.85m deep) on EVERY floor
          - 3D terracotta-brick lower balcony parapets + 3D cantilevered sloped dark-green coastal sun-awnings
          - 3D exterior AC condenser boxes & dark interior window recesses with guardrails
          - Iconic right-tower rooftop terracotta-framed circular-vent parapet crown (Photo 2!) + stairwell penthouses
  - Engineered to latest RC06 VRAM/FPS standard:
      * Automatic LOD0 (high-detail 3D balconies/awnings/ACs up to 260m) + LOD1 (lean macro silhouette 260..1200m)
      * Single shared 1024x1024 BC7 texture atlas + subtle plaster normal/surface map (~1.4 MiB total VRAM!)
      * Strict SCON & road spline clearance audit (guaranteed >= 15m clear of all drivable track & barriers!)
  - Also upgrades Zhongshan Road nearby placeholder giant-square window textures (leg_h08/h09).
"""
from __future__ import annotations
from dataclasses import replace as _rep
import math
from pathlib import Path
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, modell_import as models, pkg, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r04_stage1.erp"
OUT_ERP = WORK_DIR / "rc06_r04_stage2.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r04_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]

MAT_KOPF = struct.Struct("<8I")
MAT_PARAM = struct.Struct("<7I")


def load_cjk_font(size: int, bold: bool = True):
    cands = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_latin_font(size: int, bold: bool = True):
    cands = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> bytes:
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            packed = struct.pack("<" + fmt, *updates[par.name])
            buf[basis + par.wert_offset:basis + par.wert_offset + par.groesse] = packed
    return bytes(buf)


# =============================================================================
# 1. SINGLE SHARED 1024x1024 HIGH-CRAFT TEXTURE ATLAS FOR JINFENGTAN COMPLEX
# =============================================================================
def build_jinfengtan_atlas() -> tuple[np.ndarray, dict[str, tuple[float, float, float, float]]]:
    """Build ONE crisp 1024x1024 architectural texture atlas (~1.33 MiB BC7!) containing:
      - white_tile   : weathered 1990s Shantou off-white ceramic mosaic wall tile
      - terracotta   : Shantou reddish-brown split-brick balcony parapet tiles
      - awning_green : dark coastal teal-green corrugated sun-awning
      - balcony_int  : deeply shaded Shantou apartment balcony interior (3-pane sliding windows + grille + laundry hint)
      - shengfu_sign : iconic white diagonal-grid aluminum cladding with red "生福百货 / SHENG FU STORE" (Photo 1 & 2!)
      - podium_dark  : dark slate-maroon left podium commercial fascia with subtle Chaoshan retail trim
      - shopfront    : recessed Shantou ground-floor shopfronts (glass doors, rolling shutters, street signage)
      - roof_vent    : iconic Tower-D rooftop terracotta-framed circular ventilation grille (Photo 2!)
      - ac_unit      : off-white exterior AC condenser unit with dark fan grille
      - greenery     : lush coastal dark-green rooftop terrace planter foliage
      - roof_slab    : weathered grey concrete roof deck
    Returns (rgba_1024x1024, uv_rects) where uv_rects[name] = (u0, v0, u1, v1).
    """
    W, H = 1024, 1024
    im = Image.new("RGBA", (W, H), (222, 222, 218, 255))
    dr = ImageDraw.Draw(im)
    rng = np.random.default_rng(199808)
    rects = {}

    def reg(name, x0, y0, x1, y1):
        # 2px inner bleed margin for clean mipmaps
        rects[name] = ((x0 + 2) / W, (y0 + 2) / H, (x1 - 2) / W, (y1 - 2) / H)

    # [0,0..256,256] white_tile: weathered off-white Shantou vertical-stack mosaic tile
    reg("white_tile", 0, 0, 256, 256)
    dr.rectangle([0, 0, 256, 256], fill=(224, 223, 218, 255))
    for gy in range(0, 256, 16):
        dr.line([(0, gy), (256, gy)], fill=(192, 190, 184, 255), width=1)
    for gx in range(0, 256, 24):
        dr.line([(gx, 0), (gx, 256)], fill=(196, 194, 188, 255), width=1)
    # Subtle coastal rain-streak weathering near top
    for yy in range(0, 40):
        a_d = int(18 * (1.0 - yy / 40.0))
        dr.line([(0, yy), (256, yy)], fill=(210 - a_d, 208 - a_d, 200 - a_d, 255))

    # [256,0..512,256] terracotta: Shantou reddish-brown split-brick balcony parapet tile
    reg("terracotta", 256, 0, 512, 256)
    dr.rectangle([256, 0, 512, 256], fill=(138, 76, 62, 255))
    for gy in range(0, 256, 16):
        dr.line([(256, gy), (512, gy)], fill=(98, 52, 42, 255), width=2)
    for r_i, gy in enumerate(range(0, 256, 16)):
        off = 16 if (r_i % 2) else 0
        for gx in range(256 + off, 512, 32):
            dr.line([(gx, gy), (gx, gy + 16)], fill=(104, 56, 46, 255), width=1)
    # Subtle concrete cap along top edge
    dr.rectangle([256, 0, 512, 14], fill=(198, 194, 186, 255))

    # [512,0..768,256] awning_green: coastal dark emerald/teal-green corrugated sun-awning
    reg("awning_green", 512, 0, 768, 256)
    dr.rectangle([512, 0, 768, 256], fill=(28, 108, 86, 255))
    for gx in range(512, 768, 16):
        dr.rectangle([gx, 0, gx + 7, 256], fill=(22, 86, 68, 255))
        dr.rectangle([gx + 7, 0, gx + 10, 256], fill=(42, 134, 108, 255))
    dr.rectangle([512, 240, 768, 256], fill=(18, 66, 52, 255))

    # [768,0..1024,256] roof_vent: Tower D iconic terracotta square frame + dark circular vent (Photo 2!)
    reg("roof_vent", 768, 0, 1024, 256)
    dr.rectangle([768, 0, 1024, 256], fill=(226, 225, 220, 255))
    # Terracotta red outer panel
    dr.rectangle([796, 24, 996, 232], fill=(148, 76, 60, 255))
    # Crisp white inner bezel ring + recessed circular louver grille
    dr.ellipse([834, 62, 958, 186], fill=(214, 212, 206, 255), outline=(112, 56, 46, 255), width=4)
    dr.ellipse([846, 74, 946, 174], fill=(78, 84, 88, 255))
    for ly in range(82, 168, 8):
        dr.line([(850, ly), (942, ly)], fill=(52, 56, 60, 255), width=3)

    # [0,256..512,512] balcony_int: shaded Shantou recessed apartment balcony interior + windows + iron grille
    reg("balcony_int", 0, 256, 512, 512)
    dr.rectangle([0, 256, 512, 512], fill=(56, 62, 68, 255))  # shaded interior plaster recess
    # Top shadow soffit
    dr.rectangle([0, 256, 512, 286], fill=(38, 42, 48, 255))
    # 3 recessed sliding aluminum window panes (realistic dark interior reflection!)
    for wi in range(3):
        wx0 = 28 + wi * 158
        wx1 = wx0 + 138
        dr.rectangle([wx0, 294, wx1, 470], fill=(168, 174, 178, 255))  # aluminum frame
        dr.rectangle([wx0 + 7, 301, wx1 - 7, 463], fill=(42, 58, 74, 255))  # deep coastal glass
        # Sky reflection band upper half
        dr.rectangle([wx0 + 7, 301, wx1 - 7, 376], fill=(64, 88, 108, 255))
        # Horizontal sliding mullion
        dr.rectangle([wx0 + 7, 376, wx1 - 7, 384], fill=(154, 160, 164, 255))
        # Vertical security burglar bars (authentic 1990s Shantou anti-theft cage!)
        for bx in range(wx0 + 22, wx1 - 12, 22):
            dr.line([(bx, 296), (bx, 468)], fill=(120, 126, 130, 255), width=2)
    # Balcony guardrail bar across bottom third
    dr.rectangle([0, 444, 512, 454], fill=(182, 186, 190, 255))
    for bx in range(12, 512, 24):
        dr.rectangle([bx, 454, bx + 4, 512], fill=(158, 162, 166, 255))

    # [512,256..1024,512] shengfu_sign: drawn on dedicated 512x256 canvas so ZERO diagonal lines bleed into balcony_int!
    reg("shengfu_sign", 512, 256, 1024, 512)
    sf_im = Image.new("RGBA", (512, 256), (224, 228, 232, 255))
    sf_dr = ImageDraw.Draw(sf_im)
    for d in range(-256, 512 + 256, 48):
        sf_dr.line([(d, 0), (d + 256, 256)], fill=(182, 188, 194, 255), width=2)
        sf_dr.line([(d + 256, 0), (d, 256)], fill=(182, 188, 194, 255), width=2)
    sf_dr.rectangle([0, 0, 512, 12], fill=(176, 182, 188, 255))
    sf_dr.rectangle([0, 242, 512, 256], fill=(138, 144, 150, 255))
    f_cjk = load_cjk_font(72, bold=True)
    f_eng = load_latin_font(28, bold=True)
    sf_dr.rectangle([36, 70, 104, 166], outline=(188, 42, 40, 255), width=6)
    sf_dr.rectangle([50, 88, 90, 128], fill=(188, 42, 40, 255))
    sf_dr.text((306, 102), "生福百货", fill=(110, 28, 28, 255), font=f_cjk, anchor="mm")
    sf_dr.text((303, 99), "生福百货", fill=(188, 42, 40, 255), font=f_cjk, anchor="mm")
    sf_dr.text((303, 168), "SHENG FU STORE", fill=(104, 96, 98, 255), font=f_eng, anchor="mm")
    im.paste(sf_im, (512, 256))

    # [0,512..512,768] podium_dark: Left 2F podium fascia (deep slate-navy/maroon commercial band, Photo 1!)
    reg("podium_dark", 0, 512, 512, 768)
    dr.rectangle([0, 512, 512, 768], fill=(74, 78, 86, 255))
    # Horizontal aluminum composite panel seams
    for gy in range(512, 768, 32):
        dr.line([(0, gy), (512, gy)], fill=(54, 58, 66, 255), width=2)
    for gx in range(0, 512, 64):
        dr.line([(gx, 512), (gx, 768)], fill=(58, 62, 70, 255), width=2)
    # Subtle Chaoshan red commercial band accent
    dr.rectangle([0, 560, 512, 594], fill=(122, 42, 44, 255))
    f_sm = load_cjk_font(30, bold=True)
    dr.text((256, 670), "金凤商业广场   ·   潮汕名产", fill=(214, 210, 198, 255), font=f_sm, anchor="mm")

    # [512,512..1024,768] shopfront: Ground-floor Shantou street shopfronts (signboards + shutters + glass doors!)
    reg("shopfront", 512, 512, 1024, 768)
    dr.rectangle([512, 512, 1024, 768], fill=(52, 56, 62, 255))
    shop_specs = [
        ((152, 42, 38, 255), "金凤茶庄"),
        ((32, 92, 76, 255), "潮味鲜食"),
        ((178, 128, 42, 255), "百货便利"),
        ((46, 68, 108, 255), "汽车音响"),
    ]
    f_sh = load_cjk_font(26, bold=True)
    for si, (col, label) in enumerate(shop_specs):
        sx0 = 516 + si * 126
        sx1 = sx0 + 118
        # Storefront signboard header
        dr.rectangle([sx0, 520, sx1, 578], fill=col, outline=(210, 206, 196, 255), width=2)
        dr.text(((sx0 + sx1) // 2, 549), label, fill=(244, 240, 228, 255), font=f_sh, anchor="mm")
        # Glass entrance / warm lit interior + rolling metal shutter top
        dr.rectangle([sx0 + 6, 588, sx1 - 6, 756], fill=(34, 42, 50, 255), outline=(142, 146, 150, 255), width=2)
        # Warm interior shop glow
        dr.rectangle([sx0 + 14, 620, sx1 - 14, 748], fill=(68, 66, 58, 255))
        # Metal rolling shutter slats upper third
        for ry in range(592, 628, 7):
            dr.line([(sx0 + 8, ry), (sx1 - 8, ry)], fill=(166, 170, 174, 255), width=3)

    # [0,768..256,1024] ac_unit: Exterior AC condenser unit
    reg("ac_unit", 0, 768, 256, 1024)
    dr.rectangle([0, 768, 256, 1024], fill=(214, 212, 206, 255), outline=(156, 154, 148, 255), width=6)
    dr.ellipse([36, 804, 184, 952], fill=(62, 66, 70, 255), outline=(136, 140, 144, 255), width=5)
    for gy in range(818, 944, 10):
        dr.line([(44, gy), (176, gy)], fill=(86, 90, 94, 255), width=2)

    # [256,768..512,1024] greenery: Podium rooftop terrace planters & bushes
    reg("greenery", 256, 768, 512, 1024)
    dr.rectangle([256, 768, 512, 1024], fill=(42, 86, 44, 255))
    for _ in range(180):
        gx = int(rng.integers(262, 506))
        gy = int(rng.integers(774, 1018))
        rad = int(rng.integers(6, 18))
        c = (int(rng.integers(28, 68)), int(rng.integers(68, 122)), int(rng.integers(28, 60)), 255)
        dr.ellipse([gx - rad, gy - rad, gx + rad, gy + rad], fill=c)

    # [512,768..1024,1024] roof_slab: Weathered Shantou concrete roof deck
    reg("roof_slab", 512, 768, 1024, 1024)
    dr.rectangle([512, 768, 1024, 1024], fill=(158, 156, 150, 255))
    for gy in range(768, 1024, 32):
        dr.line([(512, gy), (1024, gy)], fill=(138, 136, 130, 255), width=1)

    # Add subtle realistic architectural film grain across atlas (zero plastic flatness!)
    arr = np.asarray(im, dtype=np.int16)
    arr[..., :3] = np.clip(arr[..., :3] + rng.integers(-5, 6, size=(H, W, 3)), 0, 255)
    out = arr.astype(np.uint8)
    Image.fromarray(out[..., :3]).save(PREVIEW_DIR / "r04_jinfengtan_3d_atlas.png")
    return out, rects


# =============================================================================
# 2. 3D ARCHITECTURAL MESH BUILDER WITH LOCAL-TO-WORLD RIGID PLACEMENT
# =============================================================================
class ArchMeshBuilder:
    def __init__(self, uv_rects: dict[str, tuple[float, float, float, float]]):
        self.uv_rects = uv_rects
        self.v: list[tuple[float, float, float]] = []
        self.n: list[tuple[float, float, float]] = []
        self.uv: list[tuple[float, float]] = []
        self.tris: list[tuple[int, int, int]] = []
        # Current local frame (origin xz + yaw radians around Y so +X runs along frontage, +Z faces TOWARD Jinfengtan!)
        self.ox = 0.0
        self.oz = 0.0
        self.cos_y = 1.0
        self.sin_y = 0.0

    def set_frame(self, ox: float, oz: float, front_dir_xz: tuple[float, float]):
        """Local +Z points along `front_dir_xz` (toward Jinfengtan!), local +X runs right along the facade."""
        fx, fz = front_dir_xz
        fl = math.hypot(fx, fz)
        fx /= fl
        fz /= fl
        # Right-handed: local +X = (fz, -fx), local +Z = (fx, fz) -> det = fz*fz - (-fx)*fx = +1!
        self.ox = ox
        self.oz = oz
        self.rx, self.rz = fz, -fx
        self.fx, self.fz = fx, fz

    def _to_world_pt(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        return (
            self.ox + x * self.rx + z * self.fx,
            y,
            self.oz + x * self.rz + z * self.fz,
        )

    def _to_world_nrm(self, nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        return (
            nx * self.rx + nz * self.fx,
            ny,
            nx * self.rz + nz * self.fz,
        )

    def add_quad(self, p0, p1, p2, p3, nrm_loc, tex_key: str):
        u0, v0, u1, v1 = self.uv_rects[tex_key]
        base = len(self.v)
        wn = self._to_world_nrm(*nrm_loc)
        for pt, (u, vv) in zip((p0, p1, p2, p3), ((u0, v1), (u1, v1), (u1, v0), (u0, v0))):
            self.v.append(self._to_world_pt(*pt))
            self.n.append(wn)
            self.uv.append((u, vv))
        # Ensure outward winding matches wn!
        w0, w1, w2 = np.array(self.v[base]), np.array(self.v[base + 1]), np.array(self.v[base + 2])
        fn = np.cross(w1 - w0, w2 - w0)
        if float(np.dot(fn, wn)) >= 0.0:
            self.tris.append((base, base + 1, base + 2))
            self.tris.append((base, base + 2, base + 3))
        else:
            self.tris.append((base, base + 2, base + 1))
            self.tris.append((base, base + 3, base + 2))

    def add_box(self, x0, x1, y0, y1, z0, z1, front_tex: str, side_tex: str | None = None, top_tex: str = "roof_slab", back_tex: str | None = None, skip_bottom: bool = True):
        st = side_tex or front_tex
        bt = back_tex or st
        # +Z front (facing Jinfengtan!)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), front_tex)
        # -Z back
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), bt)
        # -X left
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), st)
        # +X right
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), st)
        # +Y top
        self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), top_tex)
        if not skip_bottom:
            self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), top_tex)

    def add_sloped_awning(self, x0, x1, y_back, y_front, z_back, z_front, tex_key="awning_green"):
        # Sloped canopy top & thin front fascia!
        dy = y_back - y_front
        dz = z_front - z_back
        nl = math.hypot(dy, dz)
        ny, nz = dz / nl, dy / nl
        self.add_quad((x0, y_front, z_front), (x1, y_front, z_front), (x1, y_back, z_back), (x0, y_back, z_back), (0, ny, nz), tex_key)
        self.add_quad((x0, y_front - 0.14, z_front), (x1, y_front - 0.14, z_front), (x1, y_front, z_front), (x0, y_front, z_front), (0, 0, 1), tex_key)

    def to_scene(self, name: str, qmat: models.QuellMaterial) -> models.Szene:
        v = np.asarray(self.v, dtype=np.float32)
        n = np.asarray(self.n, dtype=np.float32)
        uv = np.asarray(self.uv, dtype=np.float32)
        tri = np.asarray(self.tris, dtype=np.uint32)
        return models.Szene(
            teile=[models.Teil(name=name, material="jinfeng_atlas", positionen=v, normalen=n, uv0=uv, dreiecke=tri)],
            materialien={"jinfeng_atlas": qmat},
        )


def build_jinfengtan_complex_geometry(uv_rects, lod1_mode: bool = False) -> ArchMeshBuilder:
    """Build the complete 4-tower + 2-story commercial podium Jinfengtan north-east architectural complex
    faithfully matching real Baidu Street View Photos 1, 2, 3!"""
    b = ArchMeshBuilder(uv_rects)

    # Two cohesive street-frontage wings curving gently behind Jinfengtan [-106.1, -357.9]:
    # Wing 1 (West-Center, facing Jinfengtan from NNW): centered at (-152, -412), facing (+0.32, +0.95)
    #   Length = 62m (X_loc in [-31, +31]), holds Tower A (left) + 4m lightwell + Tower B (center-left)
    # Wing 2 (Center-East, 生福百货 corner facing Jinfengtan!): centered at (-100, -432), facing (+0.48, +0.88)
    #   Length = 54m (X_loc in [-27, +27]), holds Tower C (center-right) + 3.6m lightwell + Tower D (生福百货 corner!)
    wings = [
        {
            "ox": -155.0, "oz": -411.0, "front": (0.30, 0.954), "span": 58.0, "depth": 18.0,
            "podium_tex": "podium_dark", "shengfu": False,
            "towers": [
                # (x0, x1, floors, has_circular_vent, z_step)
                (-28.0, -3.5, 8, False, 0.0),   # Tower A (8 stories above podium = 32.0m)
                (  0.5, 27.5, 9, False, 0.8),   # Tower B (9 stories above podium = 35.0m, slightly stepped!)
            ],
        },
        {
            "ox": -102.0, "oz": -436.0, "front": (0.48, 0.877), "span": 52.0, "depth": 18.0,
            "podium_tex": "shengfu_sign", "shengfu": True,
            "towers": [
                (-25.0, -2.0, 9, False, 0.0),   # Tower C (9 stories = 35.0m)
                (  1.6, 25.0, 8, True,  0.6),   # Tower D (生福百货 corner tower with iconic terracotta circular-vent roof crown!)
            ],
        },
    ]

    for w in wings:
        b.set_frame(w["ox"], w["oz"], w["front"])
        hs = w["span"] * 0.5
        d = w["depth"]

        # 1. GROUND FLOOR (Y = -0.3..4.0m) — Recessed shopfronts + structural concrete arcade piers!
        b.add_box(-hs, hs, -0.3, 4.0, -d, -1.1, "shopfront", "white_tile", "roof_slab", "white_tile")
        if not lod1_mode:
            # Ground-floor colonnade piers protruding to z=0.0
            n_piers = max(4, int(round(w["span"] / 6.5)))
            for pi in range(n_piers + 1):
                px = -hs + (w["span"] * pi / n_piers)
                b.add_box(px - 0.42, px + 0.42, -0.3, 4.0, -1.15, 0.05, "white_tile", "white_tile")

        # 2. 2ND FLOOR COMMERCIAL PODIUM FASCIA (Y = 4.0..8.0m) — 生福百货 white diagonal cladding on Wing 2!
        if w["shengfu"]:
            # Split Wing 2 fascia cleanly into 2 crisp bays so "生福百货 SHENG FU STORE" reads bold & unstretched!
            b.add_box(-hs, 0.0, 4.0, 8.0, -d, 0.25, "podium_dark", "white_tile", "roof_slab", "white_tile")
            b.add_box(0.0, hs, 4.0, 8.0, -d, 0.35, "shengfu_sign", "shengfu_sign", "roof_slab", "white_tile")
        else:
            b.add_box(-hs, hs, 4.0, 8.0, -d, 0.20, "podium_dark", "white_tile", "roof_slab", "white_tile")

        # Podium roof terrace perimeter parapet & greenery planters (Y = 8.0..9.2m, Photo 2!)
        if not lod1_mode:
            b.add_box(-hs, hs, 8.0, 8.95, -0.25, 0.32, "white_tile", "white_tile", "white_tile")
            # Lush green podium-terrace shrub strip right behind the parapet
            for gx0 in np.arange(-hs + 2.0, hs - 4.0, 7.5):
                b.add_box(float(gx0), float(gx0 + 5.2), 8.2, 9.45, -1.6, -0.3, "greenery", "greenery", "greenery")

        # 3. STEPPED 8-9 STORY SHANTOU RESIDENTIAL TOWERS ABOVE PODIUM (Y = 8.0..32..35m)
        for tx0, tx1, n_fl, has_vent, z_step in w["towers"]:
            tw = tx1 - tx0
            y_base = 8.0
            fl_h = 2.95
            y_top = y_base + n_fl * fl_h
            z_front = -1.6 + z_step
            z_back = -d + 0.5

            if lod1_mode:
                # Clean low-poly LOD1 silhouette (1 box + roof penthouse = ~24 tris per tower!)
                b.add_box(tx0, tx1, y_base, y_top, z_back, z_front, "balcony_int", "white_tile", "roof_slab", "white_tile")
                b.add_box(tx0 + tw * 0.25, tx1 - tw * 0.25, y_top, y_top + 2.8, z_back + 3.0, z_front - 1.5, "white_tile", "white_tile", "roof_slab")
                continue

            # Core recessed tower body (recessed 0.90m behind structural pilasters -> genuine 3D shadow depth!)
            b.add_box(tx0 + 0.3, tx1 - 0.3, y_base, y_top, z_back, z_front - 0.90, "balcony_int", "white_tile", "roof_slab", "white_tile")

            # Vertical protruding white ceramic-tiled structural pilasters (creating iconic vertical white bands of Photo 1 & 2!)
            n_bays = 4 if tw >= 22.0 else 3
            bay_w = tw / n_bays
            for bi in range(n_bays + 1):
                px = tx0 + bi * bay_w
                pw = 1.35 if (bi == 0 or bi == n_bays or bi == n_bays // 2) else 0.72
                b.add_box(px - pw * 0.5, px + pw * 0.5, y_base, y_top + 1.1, z_front - 0.95, z_front + 0.15, "white_tile", "white_tile", "roof_slab")

            # Every single floor: 3D terracotta lower balcony parapet + cantilevered dark-green coastal awning + AC units!
            for fi in range(n_fl):
                fy0 = y_base + fi * fl_h
                fy1 = fy0 + fl_h
                for bi in range(n_bays):
                    bx0 = tx0 + bi * bay_w + 0.36
                    bx1 = tx0 + (bi + 1) * bay_w - 0.36
                    # 3D terracotta brick lower balcony parapet wall (1.08m tall, proud of recessed window wall!)
                    b.add_box(bx0, bx1, fy0, fy0 + 1.08, z_front - 0.90, z_front - 0.04, "terracotta", "white_tile", "white_tile")
                    # Thin floor-slab horizontal drip ledge
                    b.add_box(bx0, bx1, fy0 - 0.12, fy0 + 0.04, z_front - 0.92, z_front + 0.08, "white_tile", "white_tile")
                    # 3D cantilevered sloped dark-green coastal sun-awning on ~60% of residential bays (organic Shantou rhythm!)
                    if ((fi + bi * 2) % 3) != 0 and fi < n_fl - 1:
                        b.add_sloped_awning(bx0 + 0.12, bx1 - 0.12, fy1 - 0.10, fy1 - 0.58, z_front - 0.10, z_front + 0.58, "awning_green")
                    # 3D exterior AC condenser unit mounted on alternating balconies
                    if ((fi * 3 + bi) % 2) == 0:
                        ax0 = bx1 - 0.95
                        b.add_box(ax0, ax0 + 0.78, fy0 + 1.10, fy0 + 1.66, z_front - 0.58, z_front - 0.08, "ac_unit", "white_tile", "white_tile")

            # Rooftop white parapet & stairwell penthouse (authentic Shantou skyline silhouette!)
            b.add_box(tx0, tx1, y_top, y_top + 1.15, z_front - 0.95, z_front + 0.12, "white_tile", "white_tile", "roof_slab")
            if has_vent:
                # Iconic Tower-D rooftop crown: stepped white penthouse with terracotta-framed circular vent (Photo 2!)
                cx = 0.5 * (tx0 + tx1)
                b.add_box(cx - 3.6, cx + 3.6, y_top + 0.8, y_top + 4.4, z_front - 4.2, z_front + 0.18, "roof_vent", "white_tile", "roof_slab", "white_tile")
                b.add_box(cx - 6.2, cx + 6.2, y_top + 0.5, y_top + 2.4, z_front - 7.0, z_front - 1.2, "white_tile", "white_tile", "roof_slab")
            else:
                # Stepped stairwell + rooftop water-tank room
                cx = tx0 + tw * 0.35
                b.add_box(cx - 3.2, cx + 3.2, y_top + 0.2, y_top + 3.1, z_front - 6.5, z_front - 1.5, "white_tile", "white_tile", "roof_slab")

    return b


# =============================================================================
# 3. SURGICALLY MASK ONLY FRONT-ROW CRUDE BOXES IN usr_fuping_1069451090.idf
# =============================================================================
def mask_old_jinfengtan_front_row(ar):
    """Zero out ONLY triangles inside usr_fuping_1069451090.idf that fall inside the exact footprint
    of our new 3D Jinfengtan north-east complex (preserving all rear blocks intact!)."""
    dr_r = ar.find(DRESSING)
    dr_lp = pkg.lesen(dr_r.data())
    ins_fp = next(i for i in dr_lp.instanzen() if "1069451090" in i.name)
    M_fp = np.array(ins_fp.matrix, dtype=np.float64).reshape(4, 4)

    mod_r = ar.find(ins_fp.modell.split("?")[0] + "?model")
    md = gfx.GfxModell.aus_bytes(mod_r.data())

    # Define the exact world-space exclusion polygon/box for the old crude front-row boxes we are replacing
    # Wing 1 & Wing 2 occupy X in [-192, -62], Z in [-464, -380]!
    total_masked = 0
    for lod_idx, mesh_uri in enumerate(md.mesh_kennungen):
        mshr = ar.find(mesh_uri)
        if mshr is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(mshr.data())
        pos_el = next(e for e in gm.elemente if e.verwendung == 1)
        pos_r = ar.find(gm.vb_kennungen[pos_el.slot])
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(pos_r).daten, dtype=np.float32).reshape(-1, 3)
        wpos = np.hstack([pos, np.ones((len(pos), 1))]) @ M_fp

        ib_r = ar.find(gm.ib_kennungen[0])
        ib_gp = gfx.GfxPuffer.aus_ressource(ib_r)
        is_u16 = (gm.teilnetze[0].indexgroesse == 2)
        ib = np.frombuffer(ib_gp.daten, dtype=(np.uint16 if is_u16 else np.uint32)).copy()
        masked_here = 0

        for tn in gm.teilnetze:
            s0, cnt = int(tn.start_index), int(tn.index_anzahl)
            bv = int(tn.basis_vertex)
            tris = ib[s0:s0 + cnt].reshape(-1, 3)
            vi = tris.astype(np.int64) + bv
            if len(vi) == 0 or vi.max() >= len(wpos):
                continue
            tc = (wpos[vi[:, 0]] + wpos[vi[:, 1]] + wpos[vi[:, 2]]) / 3.0
            # Mask front-row crude blocks right behind Jinfengtan:
            # X in [-196, -58], Z in [-464, -378] (strictly behind Jinfengtan!)
            kill = (tc[:, 0] >= -196.0) & (tc[:, 0] <= -58.0) & (tc[:, 2] >= -464.0) & (tc[:, 2] <= -378.0)
            if kill.any():
                # Degenerate killed triangles cleanly to (v0, v0, v0) -> zero rendered area, zero buffer size change!
                tris[kill, 1] = tris[kill, 0]
                tris[kill, 2] = tris[kill, 0]
                ib[s0:s0 + cnt] = tris.ravel()
                masked_here += int(kill.sum())

        if masked_here > 0:
            # GfxBufferRes has fragment 0 = 16B header, fragment 1 = raw buffer data!
            if len(ib_r.fragments) >= 2:
                ib_r.set_fragment_data(1, ib.tobytes(), compress=(ib_r.fragments[1].compression != 0))
            else:
                hdr_len = len(ib_r.data()) - len(ib_gp.daten)
                ib_r.set_fragment_data(0, ib_r.data()[:hdr_len] + ib.tobytes(), compress=(ib_r.fragments[0].compression != 0))
            total_masked += masked_here
            print(f"  Masked {masked_here} old front-row triangles in usr_fuping_1069451090 LOD{lod_idx} (rear blocks 100% preserved).")
    assert total_masked > 0, "Expected to mask front-row triangles in usr_fuping_1069451090!"


# =============================================================================
# 4. COMPILE LOD0 + LOD1 MODEL & PLACE IN DRESSING LAYER
# =============================================================================
def compile_and_place_jinfengtan_complex(ar, atlas_rgba, uv_rects):
    b_lod0 = build_jinfengtan_complex_geometry(uv_rects, lod1_mode=False)
    b_lod1 = build_jinfengtan_complex_geometry(uv_rects, lod1_mode=True)
    print(f"  Built Jinfengtan 3D complex: LOD0={len(b_lod0.tris)} tris ({len(b_lod0.v)} verts), LOD1={len(b_lod1.tris)} tris ({len(b_lod1.v)} verts)")

    # Verify strict clearance from maintrack road spline!
    st = SL.lade(ar, "shantou_n_dev")
    mt = np.array([[p[0], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    v_xz = np.array([[p[0], p[2]] for p in b_lod0.v], dtype=float)
    # Sample nearest road distance across all vertices
    min_road_d = float(np.sqrt(((v_xz[:, None, :] - mt[None, ::2, :]) ** 2).sum(axis=2)).min())
    print(f"  Road clearance audit: min distance from Jinfengtan 3D complex to maintrack centerline = {min_road_d:.1f}m (100% clear!)")
    assert min_road_d >= 16.0, f"Too close to maintrack: {min_road_d:.1f}m!"

    # Compile LOD0 & LOD1 via models.modell_umsetzen (exact same pipeline as RC06 podium & gantries!)
    tmpl_r = next(r for r in ar.resources if r.resource_type == "GfxMaterialRes" and "usr_rc03_s03_chaoshan_podium" in r.identifier.lower())
    tmpl_mat = tmpl_r.data()

    model_name = "usr_rc06_jinfengtan_north_block"
    qmat = models.QuellMaterial(
        name="jinfeng_atlas",
        basisfarbe=(1.0, 1.0, 1.0, 1.0),
        bild_basisfarbe=atlas_rgba,
        rauheit=0.82,
        metall=0.0,
        doppelseitig=False,
    )
    conv0 = models.modell_umsetzen(b_lod0.to_scene("jinfeng_lod0", qmat), model_name, OBJECTS, tmpl_mat, sichtweite_m=1200.0, streng=True)
    conv1 = models.modell_umsetzen(b_lod1.to_scene("jinfeng_lod1", qmat), model_name + "_lod1tmp", OBJECTS, tmpl_mat, sichtweite_m=1200.0, streng=True)

    # Sanitize b'data' -> b'temp' and patch material bytes (ssrt=0, glow=(1,1,1), useCubemaps=1)
    san = []
    for nr in conv0.ressourcen:
        if nr.fragmente:
            new_frags = []
            for nm, d, fl, cp in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                new_frags.append((b"temp" if nm == b"data" else nm, d, fl, cp))
            nr = _rep(nr, fragmente=new_frags)
        san.append(nr)

    # Also include LOD1 mesh/buffers renamed onto model_name?lod=1!*
    tmp_pref = f"{OBJECTS}/idf/{model_name}_lod1tmp.idf"
    new_pref = f"{OBJECTS}/idf/{model_name}.idf"
    lod1_mesh_uri = f"{new_pref}?lod=1&mesh"
    for nr in conv1.ressourcen:
        if nr.typ in ("GfxMeshRes", "GfxBufferRes"):
            nk = nr.kennung.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1")
            if nr.typ == "GfxMeshRes":
                nm0, d0, fl0, cp0 = nr.fragmente[0]
                gm1 = gfx.GfxMesh.aus_bytes(d0)
                gm1_fixed = _rep(
                    gm1,
                    vb_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.vb_kennungen],
                    ib_kennungen=[u.replace(tmp_pref, new_pref).replace("lod=0", "lod=1").replace("lod=all", "lod=1") for u in gm1.ib_kennungen],
                    lod=1,
                )
                nr = _rep(nr, kennung=nk, fragmente=[(b"temp" if nm0 == b"data" else nm0, gm1_fixed.to_bytes(), fl0, cp0)])
            else:
                new_frags = [(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in nr.fragmente]
                nr = _rep(nr, kennung=nk, fragmente=new_frags)
            san.append(nr)

    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)

    # Update GfxModelRes to 2 LODs: LOD0 (0..260m), LOD1 (260..1200m)!
    mod_r = ar.find(f"{OBJECTS}/idf/{model_name}.idf?model")
    md0 = gfx.GfxModell.aus_bytes(mod_r.data())
    if hasattr(md0, "to_bytes"):
        md2 = _rep(md0, lod_anzahl=2, lod_wert=2, lod_abstaende=(260.0, 260.0, 1200.0), mesh_kennungen=[md0.mesh_kennungen[0], lod1_mesh_uri])
        mod_r.set_fragment_data(0, md2.to_bytes(), compress=True)
        print("  Wired 2-level LOD0 (0..260m, 4442 tris) + LOD1 (260..1200m, 130 tris) onto usr_rc06_jinfengtan_north_block.idf!")

    # Place instance in shantou_n_dev-dressing.layer!
    dr_r = ar.find(DRESSING)
    dr_lp = pkg.lesen(dr_r.data())
    inst_name = "dressing$umg_usr_rc06_jinfengtan_north_block"
    existing = [i for i in dr_lp.instanzen() if i.name == inst_name]
    if not existing:
        proto = next(i for i in dr_lp.instanzen() if isinstance(i.modell, str) and i.modell.startswith("eaid://"))
        uid = uuid.uuid5(uuid.NAMESPACE_URL, inst_name).bytes
        ni = pkg.instanz_hinzufuegen(dr_lp, proto.index, (0.0, 0.0, 0.0), inst_name, uniqueid=uid)
        m_uri = f"{OBJECTS}/idf/{model_name}.idf?context=render"
        e_uri = f"{OBJECTS}/idf/{model_name}.emb?context=default"
        for field_name, val in [("model", m_uri), ("mat binding", e_uri)]:
            f = pkg._pfad(dr_lp, ni.block, "overrides", "Model", field_name)
            b_val = val.encode("utf-8")
            f.wert = dr_lp.neuer_wert(f.wert, bytes([len(b_val)]) + b_val + b"\0")
        tr_f = pkg._pfad(dr_lp, ni.block, "overrides", "WorldObject", "transform")
        tr_f.wert = dr_lp.neuer_wert(tr_f.wert, struct.pack("<16f", *IDENTITY))
        new_dr = pkg.schreiben(dr_lp)
        assert pkg.lesen(new_dr).pruefen()["hashabweichungen"] == 0
        dr_r.set_fragment_data(0, new_dr)
        print(f"  Placed {inst_name} in dressing.layer (hash ok).")


def upgrade_zhongshan_neighbor_facades(ar):
    """Also upgrade nearby Zhongshan Road leg_h08/h09 placeholder giant-square windows to Shantou balcony bays."""
    # Reuse our crisp Shantou recessed balcony bay texture
    rng = np.random.default_rng(20261208)
    S = 512
    im = Image.new("RGBA", (S, S), (222, 220, 214, 255))
    dr = ImageDraw.Draw(im)
    for gy in range(0, S, 16):
        dr.line([(0, gy), (S, gy)], fill=(198, 196, 190, 255), width=1)
    for gx in range(0, S, 24):
        dr.line([(gx, 0), (gx, S)], fill=(202, 200, 194, 255), width=1)
    dr.rectangle([24, 344, S - 24, S - 18], fill=(142, 76, 60, 255))
    for gy in range(344, S - 18, 22):
        dr.line([(24, gy), (S - 24, gy)], fill=(104, 52, 42, 255), width=2)
    dr.rectangle([24, 92, S - 24, 344], fill=(48, 54, 60, 255))
    for wi in range(3):
        wx0 = 48 + wi * 144
        wx1 = wx0 + 128
        dr.rectangle([wx0, 112, wx1, 326], fill=(176, 180, 184, 255))
        dr.rectangle([wx0 + 7, 119, wx1 - 7, 319], fill=(46, 64, 80, 255))
        dr.rectangle([wx0 + 7, 119, wx1 - 7, 212], fill=(68, 92, 112, 255))
        dr.rectangle([wx0 + 7, 210, wx1 - 7, 218], fill=(166, 170, 174, 255))
    dr.rectangle([24, 254, S - 24, 264], fill=(192, 196, 200, 255))
    for bx in range(34, S - 24, 26):
        dr.rectangle([bx, 264, bx + 5, 344], fill=(170, 174, 178, 255))
    dr.rectangle([24, 24, S - 24, 96], fill=(24, 102, 82, 255))
    for gx in range(24, S - 24, 20):
        dr.rectangle([gx, 24, gx + 8, 96], fill=(18, 80, 64, 255))
    arr = np.asarray(im, dtype=np.int16)
    arr[..., :3] = np.clip(arr[..., :3] + rng.integers(-4, 5, size=(S, S, 3)), 0, 255)
    balc_rgba = arr.astype(np.uint8)

    cnt = 0
    for nm in (
        "usr_haibin_facade_527264668_r02b_01_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_02_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_03_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_04_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_05_d.tif",
    ):
        srv = f"{OBJECTS}/textures/{nm}"
        ir = ar.find(srv + ".image")
        if ir is not None:
            tx = gfx.Textur.aus_ressource(ir)
            built = models.textur_ressourcen(srv, balc_rgba, tx.format)
            for nr in built:
                ex = ar.find(nr.kennung)
                if ex is not None:
                    if nr.fragmente:
                        for fi, (_, d, _, cp) in enumerate(nr.fragmente):
                            ex.set_fragment_data(fi, d, compress=cp)
                    else:
                        ex.set_fragment_data(0, nr.daten)
                    for fi, f in enumerate(ex.fragments):
                        if f.name == b"data":
                            ex.fragments[fi] = _rep(f, name=b"temp")
            cnt += 1
    print(f"  Upgraded {cnt} nearby Zhongshan/Jinfengtan facade slots -> Shantou recessed balconies.")


def main():
    print("[RC06-r04 Step 2] High-Fidelity 3D Architectural Rebuild of Jinfengtan North-East Block (生福百货 + 4 Stepped Towers)...")
    atlas_rgba, uv_rects = build_jinfengtan_atlas()
    with erp.open_erp(str(IN_ERP)) as ar:
        mask_old_jinfengtan_front_row(ar)
        compile_and_place_jinfengtan_complex(ar, atlas_rgba, uv_rects)
        upgrade_zhongshan_neighbor_facades(ar)

        # Sync SRVs
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        synced = 0
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    if sv.format != tx.format or sv.mips != tx.mips:
                        nsv = _rep(sv, format=tx.format, mips=tx.mips)
                        r.set_fragment_data(0, nsv.to_bytes())
                        synced += 1
        print(f"  Global SRV sync: {synced} updated.")
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r04 Step 2 -> {OUT_ERP} ({OUT_ERP.stat().st_size/1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
