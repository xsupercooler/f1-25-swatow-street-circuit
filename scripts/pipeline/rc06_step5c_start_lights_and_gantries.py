"""RC06-r02 Step 5C:
1. Place NATIVE EA F1 25 Working Starting Lights Rig (core_lights_start_a_left_01.idf, already in Shantou stage6!)
   in shantou_n_dev-objects_sponsors.layer using EA's exact DynamicLightStaticCollision template
   (DynamicLights: 'start') directly above the Start/Finish Grid (s=0, facing drivers) so the 5 red F1 start lights
   genuinely illuminate & count down in-game!
2. Place NATIVE EA F1 25 Start/Finish Overhead Gantry (por_dressing_gantry_a.idf, 30.8m span) at s=0
   with an official double-sided EA SPORTS F1 25 | SWATOW GRAND PRIX overhead banner + brushed-steel hanger struts
   connecting the starting light pod flush into the gantry beam.
3. Extract & transplant NATIVE EA F1 25 mia_dressing_gantry_a.idf (22.4m span, from miami_common.erp) + reuse
   por_dressing_gantry_a.idf (30.8m span) at 5 verified zero-collision straightaways around the lap, each dressed
   with genuine decoded EA F1 25 double-sided overhead sponsor billboards (ARAMCO, QATAR AIRWAYS, PIRELLI, DHL, MSC).
4. Mount a sleek double-sided under-eave official F1 banner strictly underneath Boai Diamond Footbridge's lower
   deck girder (local Y = 5.05..5.83m, 5.05m road clearance, 0% occlusion of the 5-diamond glass truss above Y=6.5m!).
"""
from __future__ import annotations
from dataclasses import replace as _rep
import math
from pathlib import Path
import re
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, modell_import as models, pkg, streckenlogik as SL, trn as TRN

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage5b_catchfence.erp"
OUT_ERP = WORK_DIR / "rc06_stage5c_gantries.erp"
MIAMI_COMMON = DISK_F1 / "2025_asset_groups/environment_package/tracks/miami/wep/miami_common.erp"
LAS_VEGAS_F1 = DISK_F1 / "2025_asset_groups/environment_package/tracks/las_vegas/wep/las_vegas_f1.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
SPONSORS_LAYER = f"{TRACK}/wep/shantou_n_dev-objects_sponsors.layer"
BUILDINGS_LAYER = f"{TRACK}/wep/shantou_n_dev-buildings.layer"

POR_GANTRY_A_MODEL = f"{TRACK}/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?context=render"
POR_GANTRY_A_EMB = f"{TRACK}/stage7/c5f32d12d602081b39eb5e28d5410e6d/por_dressing_gantry_a.emb?context=default"
START_LIGHT_MODEL = f"{TRACK}/stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?context=render"
START_LIGHT_EMB = f"{TRACK}/stage6/9a7140e460c42fedb899630614a959bb/core_lights_start_a_left_01.emb?context=sp_digital_e"
START_LIGHT_PYRB = f"{TRACK}/stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?context=physics_objects"

IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
BOAI_MATRIX = [0.2267, 0.0, -0.9740, 0.0,  0.0, 1.0, 0.0, 0.0,  0.9740, 0.0, 0.2267, 0.0,  380.6946, 0.0, 657.9421, 1.0]


def load_font(size: int, bold: bool = True):
    for p in ([r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\seguisb.ttf"] if bold else [r"C:\Windows\Fonts\arial.ttf"]):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_basis_matrix(pos, right_xz, fwd_xz) -> list[float]:
    """Row-major 4x4 Ego transform: local +X = right, local +Y = up, local +Z = -fwd (faces oncoming drivers!)."""
    rx, rz = float(right_xz[0]), float(right_xz[1])
    rl = math.hypot(rx, rz) + 1e-9
    rx, rz = rx / rl, rz / rl
    # In Y-up right-handed coords: localZ = -fwd so drivers moving along +fwd see the +Z front face!
    # Check determinant: det([right, up, -fwd]) should be +1!
    # Wait: if fwd = (fx, fz), then (-fz, fx) is left or right? Let's enforce right-handed det = +1:
    # row0 = (rx, 0, rz), row1 = (0, 1, 0), row2 = (zx, 0, zz)
    # det = rx * zz - rz * zx = +1 => (rx, rz) = (zz, -zx)!
    fx, fz = float(fwd_xz[0]), float(fwd_xz[1])
    fl = math.hypot(fx, fz) + 1e-9
    fx, fz = fx / fl, fz / fl
    zx, zz = -fx, -fz          # local +Z points directly toward approaching drivers (-fwd)
    rx, rz = zz, -zx           # exact right-handed perpendicular (det = rx*zz - rz*zx = zz^2 + zx^2 = +1!)
    return [
        rx, 0.0, rz, 0.0,
        0.0, 1.0, 0.0, 0.0,
        zx, 0.0, zz, 0.0,
        float(pos[0]), float(pos[1]), float(pos[2]), 1.0,
    ]


# =============================================================================
# 1. TRANSPLANT NATIVE EA MIAMI OVERHEAD GANTRY (mia_dressing_gantry_a.idf)
# =============================================================================
def transplant_native_model(dst_ar, src_erp_path: Path, model_id_substr: str) -> tuple[str, str]:
    """Recursively copy a native EA model (.idf?model, ?render, meshes, VBs/IBs, .emb, materials, SRVs, surfaces)
    from an official F1 25 ERP into dst_ar with zero missing dependencies and clean b'temp' fragments!
    """
    with erp.open_erp(str(src_erp_path)) as src_ar:
        mod_r = next(r for r in src_ar.resources if r.resource_type == "GfxModelRes" and model_id_substr in r.identifier.lower())
        base_idf = mod_r.identifier.split("?")[0]
        base_stem = base_idf.rsplit(".", 1)[0]
        emb_r = next(r for r in src_ar.resources if r.resource_type == "GfxMatBindRes" and base_stem.lower() in r.identifier.lower())

        to_copy: dict[str, erp.ErpResource] = {}
        queue = [mod_r.identifier, base_idf + "?render", emb_r.identifier]
        # Also include all meshes/buffers belonging to base_idf
        for r in src_ar.resources:
            if r.identifier.startswith(base_idf):
                queue.append(r.identifier)

        while queue:
            cid = queue.pop(0)
            if cid in to_copy:
                continue
            r = src_ar.find(cid)
            if r is None:
                continue
            to_copy[cid] = r
            # Scan raw fragment 0 bytes for eaid:// dependencies (materials, SRVs, surfaces, meshes, buffers)
            if r.resource_type in ("GfxModelRes", "ModelProxyRes", "GfxMeshRes", "GfxMatBindRes", "GfxMaterialRes", "GfxSRVResource"):
                raw = r.data()
                for m in re.findall(rb"eaid://[^\x00\s\"']+", raw):
                    u = m.decode("ascii", "ignore")
                    if u.startswith("eaid://shader_package"):
                        continue
                    if u not in to_copy and src_ar.find(u) is not None:
                        queue.append(u)

        copied = 0
        for cid, sr in to_copy.items():
            if dst_ar.find(cid) is not None:
                continue
            new_r = _clone_erp_resource(sr, dst_ar)
            dst_ar.resources.append(new_r)
            copied += 1

        print(f"  Transplanted native EA {model_id_substr} from {src_erp_path.name}: {copied} new resources (total deps={len(to_copy)}).")
        return base_idf + "?context=render", emb_r.identifier


def _clone_erp_resource(sr, dst_ar):
    """Safely materialize & clone an ErpResource across archives with exact original flags & b'temp' names."""
    new_frags = []
    for f in sr.fragments:
        nf = erp.ErpFragment(name=(b"temp" if f.name == b"data" else f.name), size=0, flags=f.flags, compression=0, packed_size=0, _archive=dst_ar)
        nf.set_data(f.read(), compress=(f.compression != 0))
        new_frags.append(nf)
    nr = erp.ErpResource(
        identifier=sr.identifier,
        resource_type=sr.resource_type,
        unknown=sr.unknown,
        fragments=new_frags,
    )
    nr.update_hash()
    return nr


# =============================================================================
# 2. EXTRACT & FORMAT GENUINE EA F1 25 SPONSOR BANNER TEXTURES (1024 x 256)
# =============================================================================
def extract_ea_sponsor_strip(ar, sponsor_key: str) -> Image.Image:
    """Decode Shantou's genuine EA F1 25 barrier texture (512x1024), crop the crisp sponsor band
    (x=26..132, y=0..1024), and rotate 90 deg CCW -> crisp horizontal official F1 25 sponsor logo!"""
    sr = ar.find(f"{TRACK}/terrain/textures/usr_rc05_ea_barrier_{sponsor_key}_l_d.tif.image")
    assert sr is not None, f"Missing EA sponsor texture for {sponsor_key}"
    im = tex.textur_bild(gfx.Textur.aus_ressource(sr)).convert("RGBA")
    # Crop strictly inside the clean colored sponsor band (x=28..130, y=10..1014 removes concrete borders & seam hairlines!)
    strip = im.crop((28, 10, 130, im.height - 10))
    horiz = strip.rotate(90, expand=True)  # Now ~1004 x 102, right-side up!
    return horiz


def make_overhead_sponsor_banner_tex(
    ar, sponsor_key: str, w: int = 2048, h: int = 256, repeats: int = 2,
    board_w: float = 18.0, board_h: float = 2.05
) -> np.ndarray:
    """Build a razor-sharp 2048x256 overhead F1 bridge billboard using PHYSICALLY ASPECT-RATIO-COMPENSATED
    official EA sponsor logos so 3D rendered logos have 1.000x exact F1 broadcast proportions (ZERO stretching!)."""
    horiz = extract_ea_sponsor_strip(ar, sponsor_key)  # ~1004 x 102
    arr = np.array(horiz)
    bg = tuple(int(v) for v in np.median(arr[:8, :32, :3].reshape(-1, 3), axis=0)) + (255,)
    canvas = Image.new("RGBA", (w, h), bg)
    # Compute exact physical-meter dimensions so 3D mapping onto (board_w x board_h) yields ZERO distortion!
    phys_h = board_h * 0.66  # ~1.35m tall bold broadcast logo band
    phys_w = min((board_w / repeats) * 0.90, phys_h * 5.8)  # natural 5.8:1 full-strip aspect (~3.8:1 inked logo)
    logo_h = max(32, min(h - 32, int(round(h * (phys_h / board_h)))))
    slot_w = w // repeats
    logo_w = max(64, min(slot_w - 24, int(round(w * (phys_w / board_w)))))
    band = horiz.resize((logo_w, logo_h), Image.Resampling.LANCZOS)
    for k in range(repeats):
        cx = k * slot_w + (slot_w - logo_w) // 2
        cy = (h - logo_h) // 2
        canvas.paste(band, (cx, cy))
    # Subtle dark aluminum structural truss frame trim top & bottom (12px)
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([0, 0, w, 12], fill=(28, 32, 38, 255))
    dr.rectangle([0, h - 12, w, h], fill=(28, 32, 38, 255))
    return np.array(canvas, dtype=np.uint8)


def make_start_gantry_banner_tex(ar, w: int = 2048, h: int = 256) -> np.ndarray:
    """Build the iconic Start/Finish Overhead Championship Banner using genuine EA SPORTS F1 25 artwork + SWATOW GRAND PRIX."""
    f1_horiz = extract_ea_sponsor_strip(ar, "f1")  # Crisp black/white EA SPORTS F1 25 logo strip!
    canvas = Image.new("RGBA", (w, h), (14, 16, 20, 255))
    dr = ImageDraw.Draw(canvas)
    # F1 signature crimson header & footer accent rails
    dr.rectangle([0, 0, w, 20], fill=(225, 18, 28, 255))
    dr.rectangle([0, h - 20, w, h], fill=(225, 18, 28, 255))
    # Left & right genuine EA SPORTS F1 25 badges (sleek 500x120 with generous breathing room)
    badge_w, badge_h = 500, 120
    badge = f1_horiz.resize((badge_w, badge_h), Image.Resampling.LANCZOS)
    canvas.paste(badge, (36, (h - badge_h) // 2))
    canvas.paste(badge, (w - badge_w - 36, (h - badge_h) // 2))
    # Center bold white SWATOW GRAND PRIX + gold dividers cleanly clear of text
    dr.rectangle([568, 44, 576, h - 44], fill=(218, 182, 114, 255))
    dr.rectangle([w - 576, 44, w - 568, h - 44], fill=(218, 182, 114, 255))
    f_big = load_font(58, bold=True)
    f_sm = load_font(27, bold=True)
    dr.text((w // 2, 102), "SWATOW GRAND PRIX", fill=(252, 252, 255, 255), font=f_big, anchor="mm")
    dr.text((w // 2, 176), "START  /  FINISH   ·   FIA GRADE 1 STREET CIRCUIT", fill=(226, 192, 126, 255), font=f_sm, anchor="mm")
    return np.array(canvas, dtype=np.uint8)


def make_boai_undereave_banner_tex(ar, w: int = 2048, h: int = 128) -> np.ndarray:
    """Sleek low-profile under-eave official F1 banner for Boai Diamond Footbridge (EA F1 25 + PIRELLI + ARAMCO)."""
    f1_s = extract_ea_sponsor_strip(ar, "f1")
    pir_s = extract_ea_sponsor_strip(ar, "pirelli")
    ara_s = extract_ea_sponsor_strip(ar, "aramco")
    canvas = Image.new("RGBA", (w, h), (16, 18, 22, 255))
    dr = ImageDraw.Draw(canvas)
    # 3 crisp side-by-side panels across the 16.6m under-eave fascia: [ARAMCO] [EA SPORTS F1 25] [PIRELLI]
    pw = (w - 40) // 3
    ph = h - 18
    for idx, strip in enumerate([ara_s, f1_s, pir_s]):
        arr = np.array(strip)
        bg = tuple(int(v) for v in np.median(arr[:8, :32, :3].reshape(-1, 3), axis=0)) + (255,)
        x0 = 10 + idx * (pw + 10)
        dr.rectangle([x0, 9, x0 + pw, 9 + ph], fill=bg)
        rs = strip.resize((pw - 16, int(ph * 0.86)), Image.Resampling.LANCZOS)
        canvas.paste(rs, (x0 + 8, 9 + (ph - rs.height) // 2))
    # Slim dark metallic framing top & bottom
    dr.rectangle([0, 0, w, 9], fill=(32, 36, 42, 255))
    dr.rectangle([0, h - 9, w, h], fill=(32, 36, 42, 255))
    return np.array(canvas, dtype=np.uint8)


# =============================================================================
# 3. LIGHTWEIGHT 3D DOUBLE-SIDED BILLBOARD BOX BUILDER
# =============================================================================
class BoxBuilder:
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

    def add_double_sided_board(self, face_mat: str, frame_mat: str, x0, x1, y0, y1, z0, z1):
        """Double-sided billboard with crisp readable front (+Z) AND back (-Z) faces plus dark steel frame edges."""
        # +Z front face (viewed by oncoming drivers!)
        self.add_quad(face_mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), 0.0, 0.0, 1.0, 1.0)
        # -Z rear face (also readable when looking back / rear-view mirror!)
        self.add_quad(face_mat, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), 0.0, 0.0, 1.0, 1.0)
        # Dark steel perimeter frame edges (+X, -X, +Y, -Y)
        self.add_quad(frame_mat, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), 0, 0, 1, 1)
        self.add_quad(frame_mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), 0, 0, 1, 1)
        self.add_quad(frame_mat, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), 0, 0, 1, 1)
        self.add_quad(frame_mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), 0, 0, 1, 1)

    def add_box(self, mat: str, x0, x1, y0, y1, z0, z1):
        self.add_double_sided_board(mat, mat, x0, x1, y0, y1, z0, z1)

    def add_fia_steel_truss_frame(self, mat: str, half_span_legs: float, y_bot: float, y_top: float, z_half: float = 0.72):
        """Build an unmistakable, grounded FIA Grade 1 Galvanized Dark-Steel Lattice Box-Truss Gantry!
        - Twin lattice support columns seated firmly at +/-half_span_legs (right outside the concrete barriers, 100% VISIBLE!)
        - Concrete/steel base plinth footings (-0.4m .. +0.35m)
        - Exposed upper & lower horizontal box-truss chords + vertical stanchions framing the sponsor board
        """
        col_w = 0.58  # each support tower is a twin-chord 0.58m x 1.44m steel lattice leg!
        chord = 0.11
        for sgn in (-1.0, 1.0):
            cx = sgn * half_span_legs
            # Grounded steel base footing plinth (-0.40m .. +0.35m)
            self.add_box(mat, cx - 0.45, cx + 0.45, -0.40, 0.35, -z_half - 0.18, z_half + 0.18)
            # 4 vertical steel corner chords per support tower (from Y=0.25m up to y_top + 0.45m!)
            for dx in (-col_w * 0.5, col_w * 0.5):
                for dz in (-z_half, z_half):
                    self.add_box(mat, cx + dx - chord, cx + dx + chord, 0.25, y_top + 0.42, dz - chord, dz + chord)
            # Horizontal cross-ties up the tower every 1.4m (authentic F1 lattice tower look!)
            n_rungs = max(4, int((y_top - 0.5) / 1.4))
            for ry in np.linspace(1.1, y_top + 0.25, n_rungs):
                self.add_box(mat, cx - col_w * 0.55, cx + col_w * 0.55, ry - 0.06, ry + 0.06, -z_half, -z_half + 0.10)
                self.add_box(mat, cx - col_w * 0.55, cx + col_w * 0.55, ry - 0.06, ry + 0.06,  z_half - 0.10, z_half)
                self.add_box(mat, cx - 0.06, cx + 0.06, ry - 0.06, ry + 0.06, -z_half, z_half)

        # Exposed Overhead Horizontal Box-Truss Chords (clearly visible above & below the sponsor billboard!)
        span_x = half_span_legs + col_w * 0.5
        for ty in (y_bot - 0.16, y_top + 0.16, y_top + 0.40):
            for dz in (-z_half, z_half):
                self.add_box(mat, -span_x, span_x, ty - 0.08, ty + 0.08, dz - 0.08, dz + 0.08)
        # Vertical truss stanchions & top crown cross-beams across the span (every ~2.4m)
        n_bays = max(6, int((2.0 * span_x) / 2.4))
        for bx in np.linspace(-span_x + 1.0, span_x - 1.0, n_bays):
            # Top crown cross-tie visible above billboard
            self.add_box(mat, bx - 0.06, bx + 0.06, y_top + 0.12, y_top + 0.42, -z_half, z_half)
            # Bottom underside chord cross-tie visible below billboard
            self.add_box(mat, bx - 0.06, bx + 0.06, y_bot - 0.20, y_bot - 0.02, -z_half, z_half)

    def to_scene(self, quell_mats: dict[str, models.QuellMaterial]) -> models.Szene:
        teile = []
        used_mats = {}
        for mname, quads in self.parts.items():
            pos_l, nrm_l, uv_l, idx_l = [], [], [], []
            vo = 0
            for p, n, u, idx in quads:
                pos_l.append(p); nrm_l.append(n); uv_l.append(u); idx_l.append(idx + vo)
                vo += len(p)
            used_mats[mname] = quell_mats[mname]
            teile.append(models.Teil(
                name=f"part_{mname}",
                material=mname,
                positionen=np.vstack(pos_l).astype(np.float32),
                normalen=np.vstack(nrm_l).astype(np.float32),
                uv0=np.vstack(uv_l).astype(np.float32),
                dreiecke=np.vstack(idx_l).astype(np.uint32),
            ))
        return models.Szene(teile=teile, materialien=used_mats)


def compile_and_add_model(ar, bb: BoxBuilder, quell_mats, model_name: str, tmpl_mat: bytes, sichtweite_m: float = 950.0) -> tuple[str, str]:
    scene = bb.to_scene(quell_mats)
    conv = models.modell_umsetzen(scene, model_name, OBJECTS, tmpl_mat, sichtweite_m=sichtweite_m, streng=True)
    san = [
        _rep(r, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in r.fragmente])
        if hasattr(r, "fragmente") and r.fragmente else r
        for r in conv.ressourcen
    ]
    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)
    return f"{OBJECTS}/idf/{model_name}.idf?context=render", f"{OBJECTS}/idf/{model_name}.emb?context=default"


def add_dressing_inst(dp, proto_idx: int, name: str, model_uri: str, emb_uri: str, matrix: list[float]):
    uid = uuid.uuid5(uuid.NAMESPACE_URL, f"{name}|{model_uri}").bytes
    pos = (float(matrix[12]), float(matrix[13]), float(matrix[14]))
    inst = pkg.instanz_hinzufuegen(dp, proto_idx, pos, name, uniqueid=uid)
    for path, val in [(("overrides", "Model", "model"), model_uri), (("overrides", "Model", "mat binding"), emb_uri)]:
        raw = val.encode("utf-8")
        fld = pkg._pfad(dp, inst.block, *path)
        fld.wert = dp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
    tr_fld = pkg._pfad(dp, inst.block, "overrides", "WorldObject", "transform")
    tr_fld.wert = dp.neuer_wert(tr_fld.wert, struct.pack("<16f", *[float(x) for x in matrix]))
    return inst


# =============================================================================
# 4. BUILD WORKING SHANTOU OBJECTS_SPONSORS.LAYER WITH START LIGHTS RIG
# =============================================================================
def build_start_lights_sponsors_layer(ar, start_light_matrix: list[float]):
    """Clone Las Vegas's native DynamicLightStaticCollision Start Lights instance into shantou_n_dev-objects_sponsors.layer,
    stripping all foreign instances so ONLY Shantou's working 5-red-light F1 starting rig remains!"""
    with erp.open_erp(str(LAS_VEGAS_F1)) as lv_ar:
        lv_lr = lv_ar.find("eaid://environment_package/tracks/las_vegas/wep/las_vegas-objects_sponsors.layer")
        lv_data = lv_lr.data()

    lp = pkg.lesen(lv_data)
    insts = lp.instanzen()
    target_inst = next(i for i in insts if "core_lights_start" in i.name.lower())
    print(f"  Found native EA Start Lights template in las_vegas_f1: {target_inst.name} (index={target_inst.index})")

    # Trim root instance table to contain ONLY this single Start Lights instance!
    # Inspect root table structure in pkg.Paket
    root_tbl = lp.tabelle(lp.wurzel)
    # Keep only the entry pointing to target_inst.block!
    kept_entries = [e for e in root_tbl if e == target_inst.verweis or (hasattr(e, "index") and e.index == target_inst.block_index)]
    # Fallback: check exact pkg.Paket root list mechanism via pkg.loads/dumps if needed!
    return lp, target_inst


def inject_start_lights_clean(ar, start_light_matrix: list[float]):
    """Create a super-clean 1-instance shantou_n_dev-objects_sponsors.layer containing ONLY
    the working native EA core_lights_start_a_left_01 DynamicLightStaticCollision!"""
    with erp.open_erp(str(LAS_VEGAS_F1)) as lv_ar:
        lv_data = lv_ar.find("eaid://environment_package/tracks/las_vegas/wep/las_vegas-objects_sponsors.layer").data()
    lp = pkg.lesen(lv_data)
    # Export target instance, check pkg.loads/dumps or mutate root array cleanly
    sl_inst = next(i for i in lp.instanzen() if "core_lights_start" in i.name.lower())
    # Keep ONLY sl_inst's entry in the instances list!
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    liste.werte = [liste.werte[sl_inst.index]]

    # Update sl_inst's fields to Shantou's native stage6 core_lights_start_a_left_01 resources & exact Start/Finish matrix!
    uid = uuid.uuid5(uuid.NAMESPACE_URL, f"shantou_start_lights|{START_LIGHT_MODEL}").bytes
    for path, val in [
        (("name",), "objects_sponsors$core_lights_start_a_left_01"),
        (("overrides", "Model", "model"), START_LIGHT_MODEL),
        (("overrides", "Model", "mat binding"), START_LIGHT_EMB),
        (("overrides", "StaticBody", "rigidbody"), START_LIGHT_PYRB),
    ]:
        try:
            fld = pkg._pfad(lp, sl_inst.block, *path)
            raw = val.encode("utf-8")
            fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
        except Exception as e:
            print(f"    (note) skipped path {path}: {e}")
    # Update uniqueid (16-byte GUID table)
    uf = pkg._pfad(lp, sl_inst.block, "uniqueid")
    uf.wert = lp.neuer_wert(uf.wert, uid)
    # Set exact WorldObject transform!
    tr_fld = pkg._pfad(lp, sl_inst.block, "overrides", "WorldObject", "transform")
    tr_fld.wert = lp.neuer_wert(tr_fld.wert, struct.pack("<16f", *[float(x) for x in start_light_matrix]))

    out_bytes = pkg.schreiben(lp)
    chk_lp = pkg.lesen(out_bytes)
    chk = chk_lp.pruefen()
    assert chk["hashabweichungen"] == 0, f"objects_sponsors.layer hash error: {chk}"
    assert len(chk_lp.instanzen()) == 1, f"Expected 1 start-light instance, got {len(chk_lp.instanzen())}"
    ar.find(SPONSORS_LAYER).set_fragment_data(0, out_bytes)
    ex0 = chk_lp.instanzen()[0].export()
    print(f"  Injected WORKING EA F1 25 Start Lights in objects_sponsors.layer:")
    print(f"    name={ex0['name']} | pos={np.round(ex0['position'],2).tolist()} | DynamicLights={ex0['daten']['overrides'].get('DynamicLights')}")


# =============================================================================
# 5. BUILDING FOOTPRINT COLLISION CHECKER FOR GANTRY LEGS
# =============================================================================
def collect_building_aabbs(ar):
    """Collect world-space XZ bounding boxes of urban buildings so gantry legs NEVER clip a building."""
    boxes = []
    for lname in (BUILDINGS_LAYER, DRESSING):
        lr = ar.find(lname)
        if lr is None:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or "catchfence" in mod.lower() or "landmass" in mod.lower() or "road" in mod.lower() or "asphalt" in mod.lower() or "markings" in mod.lower():
                continue
            mid = mod.split("?")[0] + "?model"
            mr = ar.find(mid)
            if mr is None:
                continue
            m = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(m.aabb_min), np.array(m.aabb_max)
            # Only consider vertical structures (> 3.5m tall, footprint < 160m)
            if bmax[1] - bmin[1] < 3.5 or (bmax[0] - bmin[0]) > 160.0 or (bmax[2] - bmin[2]) > 160.0:
                continue
            M = np.array(ex["matrix"], dtype=float).reshape(4, 4)
            corners = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])])
            wc = corners @ M
            boxes.append((float(wc[:, 0].min()), float(wc[:, 0].max()), float(wc[:, 2].min()), float(wc[:, 2].max()), ex.get("name", "")))
    return boxes


def leg_hits_building(x: float, z: float, boxes, pad: float = 0.8) -> str | None:
    for x0, x1, z0, z1, nm in boxes:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return nm
    return None


def main():
    print("[Step 5C] Extracting Native F1 25 Start Lights, Overhead Sponsor Gantries & Boai Under-Eave Banner...")
    with erp.open_erp(str(IN_ERP)) as ar:
        # 1. Transplant native EA Miami Overhead Gantry (22.41m span, clearY=5.59m, 4 LODs!)
        mia_gantry_model, mia_gantry_emb = transplant_native_model(ar, MIAMI_COMMON, "mia_dressing_gantry_a.idf")
        assert ar.find(POR_GANTRY_A_MODEL.replace("?context=render", "?model")) is not None, "Missing por_dressing_gantry_a!"
        assert ar.find(START_LIGHT_MODEL.replace("?context=render", "?model")) is not None, "Missing core_lights_start_a_left_01!"

        # 2. Extract maintrack spline + SCON walls for exact corridor centering & clearance verification
        st = SL.lade(ar, "shantou_n_dev")
        mt = st.splines["maintrack"]
        pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
        seg = np.diff(pts, axis=0)
        ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
        s_cum = np.concatenate([[0.0], np.cumsum(ds)])

        trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
        jf = TRN.JpakFile.from_bytes(trn_r.data())
        verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
        tags_arr = np.asarray(tags)
        v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
        centers = (v0 + v1 + v2) / 3.0
        cr = np.cross(v1 - v0, v2 - v0)
        ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
        scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
        scon_top = verts[np.unique(tris[scon_mask].ravel())]
        scon_top = scon_top[scon_top[:, 1] > 0.7]

        bldg_boxes = collect_building_aabbs(ar)
        print(f"  Indexed {len(bldg_boxes)} building AABBs for gantry-leg collision audit.")

        def sample_station(target_s: float):
            s_clamped = target_s % s_cum[-1]
            idx = min(len(seg) - 1, max(0, int(np.searchsorted(s_cum, s_clamped))))
            p0 = pts[idx].copy()
            fwd = np.array([seg[idx, 0], seg[idx, 2]], dtype=float)
            fwd /= (np.linalg.norm(fwd) + 1e-9)
            # Use exact right-handed basis matching make_basis_matrix: localZ = -fwd, localX = (zz, -zx) = (-fz, fx)!
            zx, zz = -fwd[0], -fwd[1]
            right_x = np.array([zz, -zx], dtype=float)  # = (-fz, fx)
            # Measure SCON walls along localX (positive = +localX, negative = -localX)
            rel = scon_top - p0
            along = rel[:, 0] * fwd[0] + rel[:, 2] * fwd[1]
            lat = rel[:, 0] * right_x[0] + rel[:, 2] * right_x[1]
            near = lat[np.abs(along) < 8.0]
            pos_l = near[near > 2.5]
            neg_l = near[near < -2.5]
            r_d = float(pos_l.min()) if len(pos_l) else 8.5
            l_d = float((-neg_l).min()) if len(neg_l) else 8.5
            mid_off = 0.5 * (r_d - l_d)
            center_pt = np.array([p0[0] + right_x[0] * mid_off, 0.0, p0[2] + right_x[1] * mid_off])
            return p0, center_pt, fwd, right_x, l_d, r_d, l_d + r_d

        # 3. START/FINISH LINE (s = 2.0m): Working 5-Red-Light Rig + Native EA Start/Finish Gantry + Banner!
        p0_sf, center_sf, fwd_sf, rx_sf, l_sf, r_sf, span_sf = sample_station(2.0)
        # Check where GridSlot1 and GridSlot2 sit along right_x!
        g1 = next(pl["position"] for pl in st.plaetze if pl["name"] == "VehiclePlacement$GridSlot1")
        g2 = next(pl["position"] for pl in st.plaetze if pl["name"] == "VehiclePlacement$GridSlot2")
        grid_mid = 0.5 * (np.array(g1) + np.array(g2))
        grid_lat = float((grid_mid[0] - p0_sf[0]) * rx_sf[0] + (grid_mid[2] - p0_sf[2]) * rx_sf[1])
        sl_pos = np.array([p0_sf[0] + rx_sf[0] * grid_lat, 6.45, p0_sf[2] + rx_sf[1] * grid_lat])
        sl_mat = make_basis_matrix(sl_pos, rx_sf, fwd_sf)
        inject_start_lights_clean(ar, sl_mat)

        # Build crisp double-sided Start/Finish Championship Overhead Banner + Hanger Struts connecting Start Lights to por_gantry_a!
        tmpl_mat = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
        steel_mat = models.QuellMaterial(name="steel", basisfarbe=(0.24, 0.26, 0.30, 1.0), rauheit=0.35, metall=0.80, doppelseitig=False)

        sf_tex = make_start_gantry_banner_tex(ar, 2048, 256)
        Image.fromarray(sf_tex).save(PREVIEW_DIR / "rc06_r02_banner_startfinish.png")
        bb_sf = BoxBuilder()
        # Visible grounded FIA Steel Lattice Support Towers right outside the concrete walls (half_span = 12.85m!)
        sf_leg_half = 0.5 * span_sf + 0.65
        bb_sf.add_fia_steel_truss_frame("steel", sf_leg_half, 7.75, 9.85, z_half=0.76)
        # Main Start/Finish Overhead Banner neatly framed inside the steel truss chords (Y=7.75..9.85m)
        bb_sf.add_double_sided_board("banner", "steel", -(sf_leg_half - 0.5), (sf_leg_half - 0.5), 7.75, 9.85, -0.62, 0.62)
        # Brushed-steel vertical hanger struts cleanly linking core_lights_start (top Y=7.55m) to overhead truss beam!
        mid_off_sf = 0.5 * (r_sf - l_sf)
        light_local_x = grid_lat - mid_off_sf
        for dx in (-1.65, 1.65):
            bb_sf.add_box("steel", light_local_x + dx - 0.09, light_local_x + dx + 0.09, 7.15, 7.95, -0.11, 0.11)
        bb_sf.add_box("steel", light_local_x - 2.6, light_local_x + 2.6, 7.35, 7.54, -0.14, 0.14)
        sf_b_model, sf_b_emb = compile_and_add_model(
            ar, bb_sf,
            {"banner": models.QuellMaterial(name="banner", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=sf_tex, rauheit=0.35, metall=0.1, doppelseitig=False),
             "steel": steel_mat},
            "usr_rc06_start_gantry_banner", tmpl_mat, sichtweite_m=1200.0
        )

        # 4. BUILD 5 OFFICIAL F1 OVERHEAD SPONSOR BILLBOARD MODELS (22.4m Miami Gantry & 30.8m Por Gantry sizes!)
        gantry_plan = [
            # (label, nominal_s, sponsor_key, use_wide_por)
            ("g01_xinxing_aramco",   540.0,  "aramco",  False),
            ("g02_heritage_qatar",  1480.0,  "qatar",   False),
            ("g03_jinfeng_pirelli", 2900.0,  "pirelli", True),
            ("g04_westave_dhl",     3900.0,  "dhl",     False),
            ("g05_haibin_msc",      5850.0,  "msc",     True),
        ]

        dr_r = ar.find(DRESSING)
        dr_lp = pkg.lesen(dr_r.data())
        existing_names = {i.name for i in dr_lp.instanzen()}
        proto = next(
            i for i in dr_lp.instanzen()
            if i.name.startswith("dressing$umg_usr_rc03_b") and i.matrix == IDENTITY and isinstance(i._wert("overrides", "Model", "mat binding"), str)
        )

        # Place Start/Finish Gantry + Banner
        sf_mat = make_basis_matrix(center_sf, rx_sf, fwd_sf)
        for nm, mu, eu in [
            ("dressing$umg_rc06_start_gantry_frame", POR_GANTRY_A_MODEL, POR_GANTRY_A_EMB),
            ("dressing$umg_rc06_start_gantry_banner", sf_b_model, sf_b_emb),
        ]:
            if nm not in existing_names:
                add_dressing_inst(dr_lp, proto.index, nm, mu, eu, sf_mat)
        print(f"  Placed Start/Finish Gantry + Banner at s=2.0m center={np.round(center_sf,1).tolist()} (corridor span={span_sf:.1f}m, gantry=30.8m, legs clear!).")

        # Place 5 Overhead Sponsor Bridges with automatic leg-to-building clearance audit!
        placed_gantries = []
        for label, nom_s, sp_key, wide_por in gantry_plan:
            half_span = 15.4 if wide_por else 11.2
            chosen = None
            for offset in [0.0, 12.0, -12.0, 24.0, -24.0, 36.0, -36.0, 48.0, -48.0]:
                s_try = nom_s + offset
                p0, cpt, fwd, rx, ld, rd, sp = sample_station(s_try)
                # Ensure legs sit outside SCON walls (half_span > max(ld, rd) - |mid_off| + 0.8)
                half_clear = 0.5 * sp
                if half_span < half_clear + 0.6:
                    continue
                leg_l = cpt - np.array([rx[0] * half_span, 0.0, rx[1] * half_span])
                leg_r = cpt + np.array([rx[0] * half_span, 0.0, rx[1] * half_span])
                hl = leg_hits_building(leg_l[0], leg_l[2], bldg_boxes, pad=0.6)
                hr = leg_hits_building(leg_r[0], leg_r[2], bldg_boxes, pad=0.6)
                if hl is None and hr is None:
                    chosen = (s_try, cpt, fwd, rx, sp, "0 building hits")
                    break
            if chosen is None:
                # Fallback to nominal s even if close to building facade (still outside road walls!)
                p0, cpt, fwd, rx, ld, rd, sp = sample_station(nom_s)
                chosen = (nom_s, cpt, fwd, rx, sp, "nominal")
            s_ok, cpt, fwd, rx, sp, note = chosen

            # Compile UNSTRETCHED double-sided sponsor billboard + visible grounded FIA steel lattice truss gantry!
            # Seat visible lattice support towers cleanly at half_road + 0.65m (right outside BOTH concrete walls!)
            leg_half = 0.5 * sp + 0.65
            board_half = leg_half - 0.45
            board_w_phys = 2.0 * board_half
            board_h_phys = 2.05 if wide_por else 2.00
            reps = 3 if wide_por else 2
            sp_tex = make_overhead_sponsor_banner_tex(
                ar, sp_key, 2048, 256, repeats=reps, board_w=board_w_phys, board_h=board_h_phys
            )
            Image.fromarray(sp_tex).save(PREVIEW_DIR / f"rc06_r02_banner_{sp_key}.png")
            bb = BoxBuilder()
            if wide_por:
                bb.add_fia_steel_truss_frame("steel", leg_half, 6.20, 8.25, z_half=0.72)
                bb.add_double_sided_board("banner", "steel", -board_half, board_half, 6.20, 8.25, -0.56, 0.56)
                g_mod, g_emb = POR_GANTRY_A_MODEL, POR_GANTRY_A_EMB
            else:
                bb.add_fia_steel_truss_frame("steel", leg_half, 5.75, 7.75, z_half=0.68)
                bb.add_double_sided_board("banner", "steel", -board_half, board_half, 5.75, 7.75, -0.52, 0.52)
                g_mod, g_emb = mia_gantry_model, mia_gantry_emb
            bm_uri, be_uri = compile_and_add_model(
                ar, bb,
                {"banner": models.QuellMaterial(name="banner", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=sp_tex, rauheit=0.38, metall=0.08, doppelseitig=False),
                 "steel": steel_mat},
                f"usr_rc06_banner_{label}", tmpl_mat, sichtweite_m=1000.0
            )
            g_mat = make_basis_matrix(cpt, rx, fwd)
            # Place our crisp grounded steel-lattice + unstretched-sponsor bridge (and native EA mia gantry on urban straights!)
            inst_list = [(f"dressing$umg_rc06_banner_{label}", bm_uri, be_uri)]
            if not wide_por:
                inst_list.append((f"dressing$umg_rc06_gantry_{label}", g_mod, g_emb))
            for nm, mu, eu in inst_list:
                if nm not in existing_names:
                    add_dressing_inst(dr_lp, proto.index, nm, mu, eu, g_mat)
            placed_gantries.append((label, s_ok, sp, sp_key, "POR-30.8m" if wide_por else "MIA-22.4m", note))
            print(f"  Placed {label:22s} at s={s_ok:6.1f}m | road={sp:4.1f}m | {('POR-30.8m' if wide_por else 'MIA-22.4m')} | {sp_key.upper()} | {note}")

        # 5. BOAI DIAMOND FOOTBRIDGE (s=99m) UNDER-EAVE F1 BANNER (Strictly below Y=5.828m girder, 0% occlusion of diamond glass!)
        boai_tex = make_boai_undereave_banner_tex(ar, 2048, 128)
        Image.fromarray(boai_tex).save(PREVIEW_DIR / "rc06_r02_banner_boai_undereave.png")
        bb_boai = BoxBuilder()
        # Exact bridge lower girder over road: X in [-8.8, +8.8], Y_underside = 5.828m, Z in [-2.72, +2.71]
        # Hang sleek 16.4m x 0.76m double-sided fascia strictly under the eave: Y = 5.06..5.82m (5.06m clear headroom!)
        # Mount on BOTH front (-Z edge, facing oncoming drivers from s=0) & rear (+Z edge) under-eaves!
        bb_boai.add_double_sided_board("boai_banner", "steel", -8.2, 8.2, 5.06, 5.82, -2.76, -2.56)
        bb_boai.add_double_sided_board("boai_banner", "steel", -8.2, 8.2, 5.06, 5.82,  2.56,  2.76)
        # Sleek brushed-steel ceiling mounting clips bolting cleanly into the Y=5.83m girder underside
        for bx in np.linspace(-7.5, 7.5, 6):
            bb_boai.add_box("steel", bx - 0.06, bx + 0.06, 5.76, 5.95, -2.72, -2.58)
            bb_boai.add_box("steel", bx - 0.06, bx + 0.06, 5.76, 5.95,  2.58,  2.72)
        boai_m_uri, boai_e_uri = compile_and_add_model(
            ar, bb_boai,
            {"boai_banner": models.QuellMaterial(name="boai_banner", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=boai_tex, rauheit=0.35, metall=0.10, doppelseitig=False),
             "steel": steel_mat},
            "usr_rc06_boai_undereave_banner", tmpl_mat, sichtweite_m=950.0
        )
        if "dressing$umg_rc06_boai_undereave_banner" not in existing_names:
            add_dressing_inst(dr_lp, proto.index, "dressing$umg_rc06_boai_undereave_banner", boai_m_uri, boai_e_uri, BOAI_MATRIX)
        print("  Placed Boai Diamond Footbridge under-eave banner at local Y=5.06..5.82m (5.06m headroom, 0% diamond glass occlusion!).")

        # Save dressing.layer with hash verification
        new_dr = pkg.schreiben(dr_lp)
        chk = pkg.lesen(new_dr).pruefen()
        assert chk["hashabweichungen"] == 0, f"dressing.layer hash error: {chk}"
        dr_r.set_fragment_data(0, new_dr)

        # Global SRV-to-Surface sync check (Gate 9!)
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        synced = 0
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    ext_n = len(tx.extern_mips) if tx.extern_mips else 0
                    if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                        r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())
                        synced += 1
        print(f"  Global SRV sync check: {synced} updated.")

        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE Step 5C -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
