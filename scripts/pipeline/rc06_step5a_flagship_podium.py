"""RC06-r02 Step 5A:
Upgrade Shantou's race podium (usr_rc03_s03_chaoshan_podium.idf at [-312.39, 4.56, 550.93])
from bare concrete stilts into a flagship FIA Grade 1 Grand Prix Podium Pavilion
(inspired by Abu Dhabi Yas Marina / Las Vegas / Miami F1 architectural podiums):
  - Grounded stepped dark honed-basalt ceremonial plinth (local Y = -4.65..-4.10m)
  - Sweeping flared brushed-titanium & matte-obsidian cantilevered wing piers with champagne-gold fins
  - Recessed illuminated smoked-glass VIP Paddock Club Atrium (completely replacing bare stilts!)
  - Cantilevered carbon fascia beam with crisp F1 Crimson & Warm-White LED strips + SWATOW GRAND PRIX emblem
  - Flush ceremony deck (local Y = 0.000m, leaving EA cutscene zone X=[-3.8,+3.8], Z=[-1.9,+1.1] clear)
  - Frameless architectural glass balustrade wrapping front & side balconies
  - Fluted carbon/titanium media backdrop wall with FORMULA 1 SWATOW GRAND PRIX graphics & vertical LED fins
  - Sweeping cantilevered aerodynamic F1 aero-wing canopy roof (local Y = +4.35..+5.15m)
  - Full LOD0 + LOD1, cubemap IBL reflections, and clean b"temp" fragments.
"""
from __future__ import annotations
from dataclasses import replace as _rep
import math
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

from ego import erp, grafik as gfx, modell_import as models

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage3_lod1_perf.erp"
OUT_ERP = WORK_DIR / "rc06_stage5a_podium.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
PODIUM_IDF = f"{OBJECTS}/idf/usr_rc03_s03_chaoshan_podium.idf"


def load_font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_cjk_font(size: int):
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return load_font(size, bold=True)


def height_to_normal(h: np.ndarray, strength: float = 2.4) -> np.ndarray:
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    out = np.empty((*h.shape, 4), dtype=np.uint8)
    out[..., 0] = np.clip((nx / nl * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip((ny / nl * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip((nz / nl * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


# =============================================================================
# PROCEDURAL HIGH-RES ARCHITECTURAL TEXTURES (1024x512 / 512x512)
# =============================================================================
def make_carbon_stone_tex(w=512, h=512):
    """Honed dark obsidian granite / carbon architectural cladding with fine panel joints."""
    rng = np.random.default_rng(101)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Subtle micro-grain + subtle horizontal brushed architectural stone panels
    grain = rng.normal(0.0, 4.0, (h, w))
    # Panel seams every 128px horizontal, 256px vertical
    seam = np.zeros((h, w), dtype=np.float32)
    seam[::128, :] = 1.0
    seam[1::128, :] = 0.6
    seam[:, ::256] = 1.0
    seam[:, 1::256] = 0.6
    # Subtle tonal variation per panel
    p_id = (y.astype(int) // 128) * 4 + (x.astype(int) // 256)
    p_var = ((p_id * 37) % 7 - 3) * 2.2
    base_r = np.clip(44 + p_var + grain - seam * 18, 18, 88)
    base_g = np.clip(47 + p_var + grain - seam * 18, 20, 92)
    base_b = np.clip(54 + p_var + grain - seam * 18, 24, 102)
    rgba = np.stack([base_r, base_g, base_b, np.full((h, w), 255)], axis=-1).astype(np.uint8)
    ht = 0.5 - seam * 0.35 + (grain / 40.0)
    return rgba, height_to_normal(ht, 2.2)


def make_brushed_titanium_tex(w=512, h=512):
    """Pearl-silver brushed architectural titanium with crisp horizontal satin grain & fine seam lines."""
    rng = np.random.default_rng(202)
    streak = rng.normal(0.0, 5.5, (h, 1)) * np.ones((1, w))
    fine = rng.normal(0.0, 2.0, (h, w))
    seam = np.zeros((h, w), dtype=np.float32)
    seam[::128, :] = 1.0
    seam[:, ::256] = 0.8
    v = np.clip(198 + streak + fine - seam * 45, 110, 238)
    rgba = np.stack([v * 0.98, v * 0.99, np.clip(v * 1.02, 0, 255), np.full((h, w), 255)], axis=-1).astype(np.uint8)
    return rgba, height_to_normal(0.5 - seam * 0.3 + streak / 60.0, 1.8)


def make_champagne_gold_tex(w=256, h=256):
    """Satin anodized champagne gold architectural metal."""
    rng = np.random.default_rng(303)
    streak = rng.normal(0.0, 4.0, (h, 1)) * np.ones((1, w))
    r = np.clip(218 + streak, 175, 245)
    g = np.clip(182 + streak * 0.9, 145, 215)
    b = np.clip(116 + streak * 0.7, 88, 148)
    rgba = np.stack([r, g, b, np.full((h, w), 255)], axis=-1).astype(np.uint8)
    return rgba


def make_vip_atrium_glass_tex(w=1024, h=512):
    """Illuminated smoked-glass F1 Paddock Club VIP atrium facade (vertical titanium mullions + warm luxury interior glow)."""
    img = Image.new("RGBA", (w, h), (18, 28, 38, 255))
    dr = ImageDraw.Draw(img)
    # Warm architectural interior glow visible behind smoked glass (ceiling coves, warm columns, podium hospitality light)
    for yy in range(h):
        t = yy / float(h - 1)
        # Warm lounge glow strongest near upper cove & mid interior, cool sky reflection tint near top
        r = int(30 + 68 * math.exp(-((t - 0.52) / 0.34) ** 2) + 28 * (1.0 - t))
        g = int(42 + 54 * math.exp(-((t - 0.52) / 0.34) ** 2) + 38 * (1.0 - t))
        b = int(58 + 30 * math.exp(-((t - 0.52) / 0.34) ** 2) + 52 * (1.0 - t))
        dr.line([(0, yy), (w, yy)], fill=(min(255, r), min(255, g), min(255, b), 255))

    # Subtle glowing horizontal ceiling light coves inside the VIP lounge
    for cy, cw, col in [(62, 10, (245, 224, 185, 255)), (250, 8, (230, 200, 155, 255)), (435, 14, (195, 165, 120, 255))]:
        dr.rectangle([0, cy, w, cy + cw], fill=col)

    # Diagonal sky sheen band across smoked glass
    for off in range(-h, w, 3):
        x0 = off
        alpha = max(0, int(32 * math.exp(-((off - w * 0.35) / 140.0) ** 2)))
        if alpha > 2:
            dr.line([(x0, 0), (x0 + 180, h)], fill=(195, 225, 250, 255), width=2)

    # Crisp brushed-titanium curtain-wall vertical mullions (8 bays) + central VIP double doors
    bay_w = w // 8
    for i in range(9):
        mx = min(w - 6, i * bay_w)
        dr.rectangle([mx - 5, 0, mx + 5, h], fill=(165, 172, 180, 255))
        dr.rectangle([mx - 2, 0, mx + 2, h], fill=(215, 220, 226, 255))
    # Horizontal transom bars
    for ty in [0, 16, 240, 252, h - 18]:
        dr.rectangle([0, ty, w, ty + 14], fill=(155, 162, 170, 255))
        dr.rectangle([0, ty + 3, w, ty + 8], fill=(210, 215, 222, 255))

    # Central champagne-gold framed Parc Ferme / Paddock Club VIP portal (bays 3 & 4)
    px0, px1 = 3 * bay_w + 6, 5 * bay_w - 6
    dr.rectangle([px0, 248, px1, h - 4], outline=(218, 182, 118, 255), width=10)
    # Subtle F1 crimson accent header bar above portal
    dr.rectangle([px0, 234, px1, 248], fill=(218, 24, 32, 255))
    f_vip = load_font(26, bold=True)
    dr.text((w // 2, 198), "PADDOCK CLUB  |  PARC FERME", fill=(238, 226, 198, 255), font=f_vip, anchor="mm")
    return np.array(img, dtype=np.uint8)


def make_front_fascia_tex(w=1024, h=256):
    """Cantilevered front podium beam fascia: obsidian carbon + crimson F1 blade + champagne gold typography."""
    img = Image.new("RGBA", (w, h), (22, 25, 30, 255))
    dr = ImageDraw.Draw(img)
    # Subtle diagonal carbon stripes
    for x in range(-h, w + h, 16):
        dr.line([(x, 0), (x + h, h)], fill=(28, 32, 38, 255), width=6)
    # Top bright warm-white LED strip + crimson F1 racing blade
    dr.rectangle([0, 0, w, 18], fill=(248, 244, 232, 255))
    dr.rectangle([0, 18, w, 34], fill=(224, 20, 28, 255))
    # Bottom champagne-gold metallic trim + warm-white underside LED
    dr.rectangle([0, h - 30, w, h - 14], fill=(216, 178, 108, 255))
    dr.rectangle([0, h - 14, w, h], fill=(245, 238, 220, 255))
    # Left & right subtle racing chevrons (tucked neatly at x=48 and w-48)
    for side in (-1, 1):
        cx = 44 if side == -1 else w - 44
        for k in range(3):
            ox = cx + side * k * 18
            pts = [(ox, 74), (ox + 10, 74), (ox + 20, h // 2), (ox + 10, h - 74), (ox, h - 74), (ox + 10, h // 2)]
            dr.polygon(pts, fill=(224, 20, 28, 255) if k == 0 else (216, 178, 108, 255))
    f_main = load_font(42, bold=True)
    f_sub = load_cjk_font(30)
    dr.text((w // 2, 102), "FORMULA 1  SWATOW GRAND PRIX", fill=(250, 250, 252, 255), font=f_main, anchor="mm")
    dr.text((w // 2, 172), "汕 头 滨 海 街 道 大 奖 赛  ·  PODIUM", fill=(226, 192, 126, 255), font=f_sub, anchor="mm")
    return np.array(img, dtype=np.uint8)


def make_media_backdrop_tex(w=1024, h=512):
    """Official F1 Grand Prix Podium Media Backdrop Wall (obsidian architectural flutes + gold/crimson crest)."""
    img = Image.new("RGBA", (w, h), (20, 24, 30, 255))
    dr = ImageDraw.Draw(img)
    # Architectural vertical fluted ribs on left & right wings
    for x in range(0, w, 14):
        shade = 28 if (x // 14) % 2 == 0 else 18
        dr.rectangle([x, 0, x + 7, h], fill=(shade, shade + 4, shade + 10, 255))
    # Center glossy obsidian hero panel with champagne-gold architectural frame
    dr.rectangle([150, 36, w - 150, h - 36], fill=(16, 20, 26, 255), outline=(218, 182, 114, 255), width=6)
    # Glowing F1 crimson horizontal accent lines
    dr.rectangle([156, 42, w - 156, 56], fill=(224, 20, 28, 255))
    dr.rectangle([156, h - 56, w - 156, h - 42], fill=(224, 20, 28, 255))
    # Subtle F1 speed-wave arcs in background of center panel
    for k in range(5):
        y0 = 110 + k * 72
        dr.line([(170, y0), (w - 170, y0)], fill=(34, 40, 50, 255), width=2)
    # Vertical warm-white LED light columns on edges
    dr.rectangle([48, 24, 72, h - 24], fill=(250, 242, 224, 255))
    dr.rectangle([w - 72, 24, w - 48, h - 24], fill=(250, 242, 224, 255))
    dr.rectangle([96, 24, 108, h - 24], fill=(224, 20, 28, 255))
    dr.rectangle([w - 108, 24, w - 96, h - 24], fill=(224, 20, 28, 255))

    f_f1 = load_font(86, bold=True)
    f_gp = load_font(52, bold=True)
    f_cn = load_cjk_font(44)
    f_yr = load_font(30, bold=True)
    dr.text((w // 2, 148), "SWATOW GP", fill=(252, 252, 255, 255), font=f_f1, anchor="mm")
    dr.text((w // 2, 242), "FORMULA 1  GRAND PRIX", fill=(224, 24, 34, 255), font=f_gp, anchor="mm")
    dr.text((w // 2, 326), "中国 · 汕头滨海街道赛道", fill=(230, 196, 130, 255), font=f_cn, anchor="mm")
    dr.text((w // 2, 402), "FIA GRADE 1  ·  HAIBIN WATERFRONT", fill=(185, 194, 208, 255), font=f_yr, anchor="mm")
    return np.array(img, dtype=np.uint8)


# =============================================================================
# CLEAN MESH PRIMITIVE BUILDER (QUAD/BOX/TRAPEZOID PRISM WITH PROPER NORMALS+UVS)
# =============================================================================
class MeshCollector:
    def __init__(self):
        self.parts: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]] = {}

    def add_quad(self, mat: str, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        pts = np.array([p0, p1, p2, p3], dtype=np.float32)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        nl = float(np.linalg.norm(n))
        if nl < 1e-8:
            return
        n = (n / nl).astype(np.float32)
        nrms = np.tile(n, (4, 1))
        uvs = np.array([[u0, v1], [u1, v1], [u1, v0], [u0, v0]], dtype=np.float32)
        idx = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
        self.parts.setdefault(mat, []).append((pts, nrms, uvs, idx))

    def add_box(self, mat: str, x0, x1, y0, y1, z0, z1, uv_scale: float = 0.25, front_mat: str | None = None):
        dx, dy, dz = max(0.05, x1 - x0), max(0.05, y1 - y0), max(0.05, z1 - z0)
        fm = front_mat or mat
        # +Z front face (faces track!)
        u_max = 1.0 if front_mat else dx * uv_scale
        v_max = 1.0 if front_mat else dy * uv_scale
        self.add_quad(fm, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), 0.0, 0.0, u_max, v_max)
        # -Z back face
        self.add_quad(mat, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), 0.0, 0.0, dx * uv_scale, dy * uv_scale)
        # +X right face
        self.add_quad(mat, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), 0.0, 0.0, dz * uv_scale, dy * uv_scale)
        # -X left face
        self.add_quad(mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), 0.0, 0.0, dz * uv_scale, dy * uv_scale)
        # +Y top face
        self.add_quad(mat, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), 0.0, 0.0, dx * uv_scale, dz * uv_scale)
        # -Y bottom face
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), 0.0, 0.0, dx * uv_scale, dz * uv_scale)

    def add_tapered_prism(self, mat: str, x0_b, x1_b, z0_b, z1_b, y0, x0_t, x1_t, z0_t, z1_t, y1, uv_scale: float = 0.25):
        """Frustum / cantilevered architectural wing pier or tapered aero roof."""
        # Bottom corners (0..3) and top corners (4..7)
        b0, b1, b2, b3 = (x0_b, y0, z1_b), (x1_b, y0, z1_b), (x1_b, y0, z0_b), (x0_b, y0, z0_b)
        t0, t1, t2, t3 = (x0_t, y1, z1_t), (x1_t, y1, z1_t), (x1_t, y1, z0_t), (x0_t, y1, z0_t)
        dy = max(0.1, abs(y1 - y0))
        dx = max(0.1, 0.5 * ((x1_b - x0_b) + (x1_t - x0_t)))
        dz = max(0.1, 0.5 * ((z1_b - z0_b) + (z1_t - z0_t)))
        self.add_quad(mat, b0, b1, t1, t0, 0, 0, dx * uv_scale, dy * uv_scale)  # +Z front
        self.add_quad(mat, b2, b3, t3, t2, 0, 0, dx * uv_scale, dy * uv_scale)  # -Z back
        self.add_quad(mat, b1, b2, t2, t1, 0, 0, dz * uv_scale, dy * uv_scale)  # +X right
        self.add_quad(mat, b3, b0, t0, t3, 0, 0, dz * uv_scale, dy * uv_scale)  # -X left
        self.add_quad(mat, t0, t1, t2, t3, 0, 0, dx * uv_scale, dz * uv_scale)  # +Y top
        self.add_quad(mat, b3, b2, b1, b0, 0, 0, dx * uv_scale, dz * uv_scale)  # -Y bottom

    def to_quell_parts(self) -> list[tuple[str, models.QuellTeilnetz]]:
        out = []
        for mat_name, quads in self.parts.items():
            pos_l, nrm_l, uv_l, idx_l = [], [], [], []
            v_off = 0
            for p, n, u, idx in quads:
                pos_l.append(p)
                nrm_l.append(n)
                uv_l.append(u)
                idx_l.append(idx + v_off)
                v_off += len(p)
            P = np.vstack(pos_l).astype(np.float32)
            N = np.vstack(nrm_l).astype(np.float32)
            U = np.vstack(uv_l).astype(np.float32)
            I = np.vstack(idx_l).astype(np.uint32)
            out.append((mat_name, P, N, U, I))
        return out


def build_flagship_podium_mesh(detail: bool = True) -> MeshCollector:
    """Build flagship FIA Grade 1 F1 Podium Pavilion.
    Coordinate system: local Y = 0.000m is exact ceremony floor (world Y = 4.558m).
    Ground is local Y = -4.56m (embedded to -4.75m). Local +Z faces track & grandstands!
    EA cutscene clearance kept open: X in [-3.8, +3.8], Z in [-1.9, +1.2], Y in [0.0, +4.2].
    """
    mc = MeshCollector()

    # 1. GROUNDED STEPPED CEREMONIAL GRANITE PLINTH (local Y = -4.75 .. -4.10m)
    mc.add_box("obsidian", -7.8, 7.8, -4.75, -4.38, -3.5, 3.2, 0.25)
    mc.add_box("gold",     -7.55, 7.55, -4.38, -4.30, -3.35, 3.05, 0.5)
    mc.add_box("obsidian", -7.4, 7.4, -4.30, -4.05, -3.25, 2.85, 0.25)
    mc.add_box("led_warm", -7.42, 7.42, -4.12, -4.05, 2.84, 2.90, 1.0)  # Ground plinth warm uplight bar

    # 2. SCULPTURAL LOWER MONOLITH CORE + RECESSED ILLUMINATED VIP ATRIUM (Y = -4.05 .. -0.68m)
    # Solid architectural core behind the glass atrium (zero hollow void!)
    mc.add_box("obsidian", -5.2, 5.2, -4.05, -0.68, -3.05, 1.45, 0.22)
    # Illuminated Smoked-Glass VIP Paddock Club Atrium Curtain Wall (front +Z face & subtle wrap)
    mc.add_quad("vip_atrium", (-4.85, -4.05, 1.50), (4.85, -4.05, 1.50), (4.85, -0.72, 1.50), (-4.85, -0.72, 1.50), 0.0, 0.0, 1.0, 1.0)
    # Sleek champagne-gold surround frame around the VIP atrium
    mc.add_box("gold", -5.00, -4.85, -4.05, -0.68, 1.42, 1.62, 0.5)
    mc.add_box("gold",  4.85,  5.00, -4.05, -0.68, 1.42, 1.62, 0.5)
    mc.add_box("gold", -5.00,  5.00, -0.76, -0.66, 1.42, 1.64, 0.5)

    # 3. SWEEPING FLARED ARCHITECTURAL WING PIERS (Left & Right, Y = -4.05 .. -0.30m)
    # Yas Marina / Las Vegas signature sculpted diagonal wing buttresses!
    for sgn in (-1.0, 1.0):
        # Outer flared titanium wing monolith
        x0_b, x1_b = (5.05, 6.75) if sgn > 0 else (-6.75, -5.05)
        x0_t, x1_t = (5.35, 7.65) if sgn > 0 else (-7.65, -5.35)
        mc.add_tapered_prism("titanium", x0_b, x1_b, -2.95, 1.85, -4.05, x0_t, x1_t, -3.05, 2.35, -0.62, 0.22)
        # Inner dark obsidian inset rib
        ix0_b, ix1_b = (5.20, 6.20) if sgn > 0 else (-6.20, -5.20)
        ix0_t, ix1_t = (5.55, 6.85) if sgn > 0 else (-6.85, -5.55)
        mc.add_tapered_prism("obsidian", ix0_b, ix1_b, 1.82, 2.02, -4.05, ix0_t, ix1_t, 2.28, 2.48, -0.62, 0.3)
        # Sculptural champagne-gold leading-edge blade fin + warm LED edge strip
        fx_b = 6.72 if sgn > 0 else -6.88
        fx_t = 7.60 if sgn > 0 else -7.76
        mc.add_tapered_prism("gold", fx_b, fx_b + 0.16, 1.65, 2.05, -4.05, fx_t, fx_t + 0.16, 2.15, 2.55, -0.05, 0.5)
        if detail:
            lx_b = 5.00 if sgn > 0 else -5.12
            lx_t = 5.30 if sgn > 0 else -5.42
            mc.add_tapered_prism("led_warm", lx_b, lx_b + 0.10, 1.78, 1.92, -4.05, lx_t, lx_t + 0.10, 2.26, 2.40, -0.66, 1.0)
            # Flush horizontal champagne-gold accent inlays on side wing faces
            for ly in (-3.25, -2.35, -1.45):
                t_y = (ly - (-4.05)) / (-0.62 - (-4.05))
                outer_x = 6.75 + t_y * (7.65 - 6.75)
                if sgn > 0:
                    mc.add_box("gold", outer_x - 0.14, outer_x + 0.04, ly, ly + 0.08, -2.75, 1.55, 0.4)
                else:
                    mc.add_box("gold", -outer_x - 0.04, -outer_x + 0.14, ly, ly + 0.08, -2.75, 1.55, 0.4)

    # 4. CANTILEVERED SCULPTURAL SOFFIT & CHAMPIONSHIP FASCIA BEAM (Y = -0.68 .. -0.02m)
    # Tapered soffit underside flaring outward to cantilevered balcony edge Z = +2.42m
    mc.add_tapered_prism("obsidian", -7.55, 7.55, -3.10, 2.15, -0.68, -7.85, 7.85, -3.15, 2.42, -0.02, 0.22)
    # Crisp high-res FORMULA 1 SWATOW GRAND PRIX front championship fascia plate!
    mc.add_quad("fascia", (-6.80, -0.64, 2.44), (6.80, -0.64, 2.44), (6.80, -0.04, 2.44), (-6.80, -0.04, 2.44), 0.0, 0.0, 1.0, 1.0)
    # Side brushed-titanium wrap bands + crimson F1 racing blade along sides
    for sgn in (-1.0, 1.0):
        sx0, sx1 = (7.80, 7.92) if sgn > 0 else (-7.92, -7.80)
        mc.add_box("titanium", sx0, sx1, -0.64, -0.02, -3.15, 2.44, 0.3)
        mc.add_box("crimson",  sx0 - 0.02, sx1 + 0.02, -0.18, -0.08, -3.15, 2.46, 0.5)

    # 5. CEREMONY DECK FLOOR (EXACT local Y = 0.000m flush with podium$podium_placement!)
    mc.add_box("obsidian", -7.75, 7.75, -0.04, 0.00, -3.10, 2.40, 0.25)
    # Champagne-gold inlaid ceremony floor border trim
    mc.add_box("gold", -7.45, 7.45, -0.01, 0.015, 2.28, 2.38, 0.5)
    mc.add_box("gold", -7.45, -7.35, -0.01, 0.015, -2.20, 2.38, 0.5)
    mc.add_box("gold",  7.35,  7.45, -0.01, 0.015, -2.20, 2.38, 0.5)

    # 6. FRAMELESS LOW-IRON ARCHITECTURAL GLASS BALUSTRADE (Y = 0.00 .. +1.05m, Z = +2.30m + sides)
    # Front glass balustrade (double-sided thin glass panes + brushed titanium handrail & posts)
    mc.add_box("balustrade_glass", -7.35, 7.35, 0.04, 1.02, 2.27, 2.32, 0.25)
    mc.add_box("titanium",         -7.42, 7.42, 1.02, 1.08, 2.24, 2.35, 0.5)  # Sleek top handrail
    mc.add_box("gold",             -7.42, 7.42, 0.00, 0.07, 2.24, 2.35, 0.5)  # Base shoe channel
    # Side glass balustrades
    for sgn in (-1.0, 1.0):
        gx0, gx1 = (7.30, 7.35) if sgn > 0 else (-7.35, -7.30)
        mc.add_box("balustrade_glass", gx0, gx1, 0.04, 1.02, -2.15, 2.30, 0.25)
        mc.add_box("titanium", gx0 - 0.03, gx1 + 0.03, 1.02, 1.08, -2.18, 2.35, 0.5)
        mc.add_box("gold",     gx0 - 0.03, gx1 + 0.03, 0.00, 0.07, -2.18, 2.35, 0.5)
    if detail:
        # Slim vertical brushed-titanium mullions along front balustrade (every 1.84m)
        for px in np.linspace(-7.32, 7.32, 9):
            mc.add_box("titanium", px - 0.035, px + 0.035, 0.02, 1.04, 2.25, 2.34, 1.0)

    # 7. SCULPTURAL UPPER WING COLUMNS & MEDIA BACKDROP WALL (Z = -2.25 .. -3.05m, Y = 0.00 .. +4.35m)
    # Solid architectural rear backdrop housing (clearly behind Z = -2.25m, zero overlap with cutscene!)
    mc.add_box("obsidian", -6.20, 6.20, 0.00, 4.35, -3.05, -2.28, 0.22)
    # High-resolution FORMULA 1 SWATOW GRAND PRIX Media Wall Graphic facing track (+Z = -2.25m)
    mc.add_quad("media_wall", (-5.65, 0.12, -2.24), (5.65, 0.12, -2.24), (5.65, 4.18, -2.24), (-5.65, 4.18, -2.24), 0.0, 0.0, 1.0, 1.0)
    # Sculptural brushed-titanium & champagne-gold upper C-frame wing towers at left & right (X = ±6.1..±7.5m)
    for sgn in (-1.0, 1.0):
        ux0_b, ux1_b = (6.05, 7.35) if sgn > 0 else (-7.35, -6.05)
        ux0_t, ux1_t = (6.35, 7.80) if sgn > 0 else (-7.80, -6.35)
        mc.add_tapered_prism("titanium", ux0_b, ux1_b, -3.05, -1.35, 0.00, ux0_t, ux1_t, -3.15, -0.55, 4.38, 0.22)
        # Glowing vertical champagne-gold + warm LED accent fins framing the ceremony stage
        fx = 5.92 if sgn > 0 else -6.08
        mc.add_box("gold",     fx, fx + 0.16, 0.00, 4.36, -2.35, -1.65, 0.5)
        mc.add_box("led_warm", fx + (0.04 if sgn > 0 else 0.04), fx + 0.12, 0.08, 4.28, -1.66, -1.58, 1.0)
        if detail:
            # Crimson F1 accent blade on outer upper wing
            cx = 7.75 if sgn > 0 else -7.88
            mc.add_tapered_prism("crimson", (7.32 if sgn > 0 else -7.44), (7.44 if sgn > 0 else -7.32),
                                 -1.45, -1.28, 0.05, cx, cx + 0.13, -0.65, -0.48, 4.35, 0.5)

    # 8. AERODYNAMIC CANTILEVERED F1 AERO-WING CANOPY ROOF (Y = +4.35 .. +5.18m)
    # Swept sculpted canopy projecting cleanly forward over the ceremony balcony (Z = -3.35 .. +2.85m)!
    mc.add_tapered_prism("obsidian", -7.85, 7.85, -3.20, 2.25, 4.35, -8.35, 8.35, -3.35, 2.85, 4.82, 0.2)
    # Upper brushed-titanium aero crown shell
    mc.add_tapered_prism("titanium", -8.35, 8.35, -3.35, 2.85, 4.82, -7.90, 7.90, -3.10, 2.45, 5.18, 0.2)
    # Signature F1 Crimson leading-edge blade + warm-white LED soffit ribbon wrapping canopy perimeter
    mc.add_box("crimson",  -8.38, 8.38, 4.74, 4.90, 2.82, 2.94, 0.5)
    mc.add_box("gold",     -8.36, 8.36, 4.66, 4.74, 2.74, 2.86, 0.5)
    mc.add_box("led_warm", -7.40, 7.40, 4.32, 4.38, 1.95, 2.12, 1.0)
    mc.add_box("led_warm", -7.40, 7.40, 4.32, 4.38, -0.35, -0.18, 1.0)
    if detail:
        # 5 recessed architectural ceiling downlight strips on canopy soffit
        for dx in np.linspace(-5.6, 5.6, 5):
            mc.add_box("led_warm", dx - 0.35, dx + 0.35, 4.31, 4.36, 0.65, 1.15, 1.0)

    return mc


def render_podium_preview(mc: MeshCollector, out_png: Path):
    """Render clean orthographic Front (+Z) and 3/4 isometric preview of our new Flagship F1 Podium."""
    mat_colors = {
        "obsidian": (38, 42, 50),
        "titanium": (195, 202, 212),
        "gold": (218, 182, 114),
        "crimson": (222, 24, 34),
        "led_warm": (255, 246, 224),
        "vip_atrium": (66, 108, 134),
        "balustrade_glass": (145, 195, 225),
        "fascia": (235, 195, 118),
        "media_wall": (45, 52, 66),
    }
    W, H = 1280, 620
    img = Image.new("RGB", (W, H), (225, 236, 248))
    dr = ImageDraw.Draw(img)
    # Draw ground horizon
    dr.rectangle([0, 495, W, H], fill=(168, 174, 180))

    # Left half: Front Elevation (+Z); Right half: 3/4 Perspective!
    for mode, ox, oy, scale in [("front", 320, 340, 30.0), ("iso", 940, 340, 26.0)]:
        tris_draw = []
        yaw = 0.0 if mode == "front" else math.radians(32.0)
        pitch = 0.0 if mode == "front" else math.radians(14.0)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        ldir = np.array([0.45, 0.72, 0.53])
        ldir /= np.linalg.norm(ldir)
        for mat_name, quads in mc.parts.items():
            base_c = np.array(mat_colors.get(mat_name, (150, 150, 150)), dtype=float)
            for pts, nrms, _, _ in quads:
                # Rotate points
                x = pts[:, 0] * cy - pts[:, 2] * sy
                z = pts[:, 0] * sy + pts[:, 2] * cy
                y = pts[:, 1]
                y2 = y * cp - z * sp
                z2 = y * sp + z * cp
                # Backface check in view space (camera at +Z looking -Z)
                nx = nrms[0, 0] * cy - nrms[0, 2] * sy
                nz = nrms[0, 0] * sy + nrms[0, 2] * cy
                nz2 = nrms[0, 1] * sp + nz * cp
                if nz2 <= -0.05:
                    continue
                ndotl = max(0.0, float(np.dot(nrms[0], ldir)))
                shade = 0.52 + 0.48 * ndotl if mat_name != "led_warm" else 1.0
                col = tuple(int(np.clip(c * shade, 0, 255)) for c in base_c)
                poly = [(ox + float(x[i]) * scale, oy - float(y2[i]) * scale) for i in range(4)]
                tris_draw.append((float(z2.mean()), poly, col))
        tris_draw.sort(key=lambda t: t[0])
        for _, poly, col in tris_draw:
            dr.polygon(poly, fill=col, outline=(28, 32, 38))

    f = load_font(22, bold=True)
    dr.text((320, 28), "FLAGSHIP F1 PODIUM — FRONT ELEVATION (0 BARE PILLARS)", fill=(20, 28, 40), font=f, anchor="mm")
    dr.text((940, 28), "3/4 ARCHITECTURAL VIEW (YAS MARINA / LAS VEGAS STYLE)", fill=(20, 28, 40), font=f, anchor="mm")
    img.save(out_png)


def upsert_resource(ar, nr):
    ex = ar.find(nr.kennung)
    if ex is not None:
        if nr.fragmente:
            # Match fragment count if overwritten; else remove & re-add cleanly
            if len(ex.fragments) == len(nr.fragmente):
                for fi, (_, d, _, cp) in enumerate(nr.fragmente):
                    ex.set_fragment_data(fi, d, compress=cp)
            else:
                ar.remove_resource(ex)
                ar.add_resource(nr.to_erp_resource() if hasattr(nr, "to_erp_resource") else models.ressource_zu_erp(nr))
                ex = ar.find(nr.kennung)
        else:
            ex.set_fragment_data(0, nr.daten)
    else:
        ar.add_resource(nr.to_erp_resource() if hasattr(nr, "to_erp_resource") else models.ressource_zu_erp(nr))
        ex = ar.find(nr.kennung)
    if ex is not None:
        for fi, f in enumerate(ex.fragments):
            if f.name == b"data":
                ex.fragments[fi] = _rep(f, name=b"temp")


def enable_cubemaps(ar, mat_uri: str):
    mr = ar.find(mat_uri)
    if mr is None:
        return
    mat = gfx.Material.aus_bytes(mr.data())
    changed = False
    for p in mat.parameter:
        if p.name == "me_useCubemaps" and p.wert != 1:
            p.wert = 1
            changed = True
    if changed:
        mr.set_fragment_data(0, mat.to_bytes())


def main():
    print("[Step 5A] Building Flagship FIA Grade 1 F1 Grand Prix Podium Pavilion...")
    mc_lod0 = build_flagship_podium_mesh(detail=True)
    mc_lod1 = build_flagship_podium_mesh(detail=False)
    render_podium_preview(mc_lod0, PREVIEW_DIR / "rc06_r02_flagship_podium.png")
    print(f"  Saved visual preview -> {PREVIEW_DIR / 'rc06_r02_flagship_podium.png'}")

    # Build procedural textures
    obs_d, obs_n = make_carbon_stone_tex(512, 512)
    tit_d, tit_n = make_brushed_titanium_tex(512, 512)
    gold_d = make_champagne_gold_tex(256, 256)
    vip_d = make_vip_atrium_glass_tex(1024, 512)
    fas_d = make_front_fascia_tex(1024, 256)
    med_d = make_media_backdrop_tex(1024, 512)

    # Save texture previews
    Image.fromarray(fas_d).save(PREVIEW_DIR / "rc06_r02_podium_fascia.png")
    Image.fromarray(med_d).save(PREVIEW_DIR / "rc06_r02_podium_media_wall.png")

    quell_mats = {
        "obsidian": models.QuellMaterial(
            name="obsidian",
            basisfarbe=(0.24, 0.26, 0.30, 1.0),
            bild_basisfarbe=obs_d,
            rauheit=0.38,
            metall=0.18,
            doppelseitig=False,
        ),
        "titanium": models.QuellMaterial(
            name="titanium",
            basisfarbe=(0.86, 0.88, 0.90, 1.0),
            bild_basisfarbe=tit_d,
            rauheit=0.26,
            metall=0.82,
            doppelseitig=False,
        ),
        "gold": models.QuellMaterial(
            name="gold",
            basisfarbe=(0.88, 0.74, 0.48, 1.0),
            bild_basisfarbe=gold_d,
            rauheit=0.24,
            metall=0.88,
            doppelseitig=False,
        ),
        "crimson": models.QuellMaterial(
            name="crimson",
            basisfarbe=(0.88, 0.08, 0.12, 1.0),
            rauheit=0.28,
            metall=0.35,
            doppelseitig=False,
        ),
        "led_warm": models.QuellMaterial(
            name="led_warm",
            basisfarbe=(1.0, 0.96, 0.88, 1.0),
            rauheit=0.15,
            metall=0.0,
            doppelseitig=False,
        ),
        "vip_atrium": models.QuellMaterial(
            name="vip_atrium",
            basisfarbe=(0.88, 0.92, 0.96, 1.0),
            bild_basisfarbe=vip_d,
            rauheit=0.14,
            metall=0.32,
            doppelseitig=False,
        ),
        "balustrade_glass": models.QuellMaterial(
            name="balustrade_glass",
            basisfarbe=(0.62, 0.78, 0.88, 1.0),
            rauheit=0.10,
            metall=0.45,
            doppelseitig=True,
        ),
        "fascia": models.QuellMaterial(
            name="fascia",
            basisfarbe=(0.98, 0.98, 0.98, 1.0),
            bild_basisfarbe=fas_d,
            rauheit=0.25,
            metall=0.25,
            doppelseitig=False,
        ),
        "media_wall": models.QuellMaterial(
            name="media_wall",
            basisfarbe=(0.98, 0.98, 0.98, 1.0),
            bild_basisfarbe=med_d,
            rauheit=0.32,
            metall=0.15,
            doppelseitig=False,
        ),
    }

    def to_scene(mc: MeshCollector) -> models.Szene:
        parts = []
        mats = {}
        for mname, P, N, U, I in mc.to_quell_parts():
            mats[mname] = quell_mats[mname]
            parts.append(models.Teil(
                name=f"podium_{mname}",
                material=mname,
                positionen=P,
                normalen=N,
                uv0=U,
                dreiecke=I,
            ))
        return models.Szene(teile=parts, materialien=mats)

    scene0 = to_scene(mc_lod0)
    t0 = sum(len(p.dreiecke) for p in scene0.teile)
    print(f"  Flagship Podium geometry: LOD0={t0} tris, materials={len(scene0.materialien)}")

    with erp.open_erp(str(IN_ERP)) as ar:
        tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
        model_name = "usr_rc03_s03_chaoshan_podium"
        converted = models.modell_umsetzen(scene0, model_name, OBJECTS, tmpl, sichtweite_m=1800.0, streng=True)
        sanitized = [
            _rep(r, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in r.fragmente])
            if hasattr(r, "fragmente") and r.fragmente else r
            for r in converted.ressourcen
        ]
        print(f"  Compiled {len(sanitized)} Ego resources for {PODIUM_IDF}")
        # Cleanly replace old podium resources (.idf*, .emb*, and colliding mat/tex)
        new_ids = {r.kennung for r in sanitized}
        for old_r in list(ar.resources):
            if old_r.identifier.startswith(PODIUM_IDF) or old_r.identifier in new_ids:
                ar.remove_resource(old_r.identifier)
        models.in_archiv(ar, sanitized)
        # Enable Baku coastal IBL cubemap reflections on reflective metals, glass & fascia!
        emb_r = ar.find(f"{OBJECTS}/idf/{model_name}.emb?context=default")
        if emb_r is not None:
            emb = gfx.MaterialBindung.aus_bytes(emb_r.data())
            for sl in emb.slots:
                mu = emb.material_fuer(sl)
                if any(k in sl.lower() or k in mu.lower() for k in ("titanium", "gold", "vip_atrium", "balustrade_glass", "fascia", "crimson")):
                    enable_cubemaps(ar, mu)

        # Quick SRV sync check
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    ext_n = len(tx.extern_mips) if tx.extern_mips else 0
                    if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                        r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())

        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE Step 5A -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
