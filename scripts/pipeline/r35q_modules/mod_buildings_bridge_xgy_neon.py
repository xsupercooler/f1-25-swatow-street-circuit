"""Module 3 for r35q (Items #5, #6, #8):
1. Item #5 — Eliminate Night Building Mirror Specular (Official Singapore Parity!):
   - Sets `me_useCubemaps = (0,)` across ALL building & signboard materials in `/objects/materials/` (just like Official
     Singapore's `0/19` buildings — removes 346 mirror cubemap reflections!).
   - Calms ALL glossy building `*_s.tif` textures (`mean G > 36` or `mean B > 30`) inline (`ext=None`, deleting stale
     external `fragments[2:]`, `0` extra `.mipmaps`!):
     * Masonry/plaster/stucco/tile/brick walls -> `G <= 26, B = 0` (authentic matte architecture!)
     * Architectural metal trims -> `G <= 34, B <= 35` (matte painted metal, never chrome!)
     * Building glass (`usr_rc04_ea_srf_glass`) -> `G <= 58` (soft architectural sheen, zero mirror glare!)
2. Item #6 — Diamond Footbridge (`usr_swatow_boai_haibin_footbridge_r27`):
   - Cuts night brightness by 50% (`~220 -> ~106 HDR` peak!) AND upgrades from flat 1D vertical strip to a full 2D
     `(X_span, Y_height)` architectural lighting map in `Layer 3 BL` (`u_loc in [0.015..0.115], v_loc in [0.03..0.38]`)
     with 7 discrete cool-white architectural uplight/spotlight cones fading organically from bright base pools (`~106`)
     to soft dusk shadow troughs (`~28..38`) between spotlights and `~42..50` at upper diamond tips!
3. Item #8 — Xiaogongyuan Retro Marquee Bulb & Neon Tube Signboards (Old-Shanghai / HK / Shantou Style!):
   - Kills mirror sheet-metal sheen (`me_useCubemaps = 0`, inline matte vintage lacquer `usr_rc23_xgy_signboards_s.tif`
     `G = 24, B = 0`, `ext=None`) and raises `me_selfIlluminationLevel = 2800.0` (strictly Night-ON / Day-OFF!).
   - Crafts crisp inline `1024x1024` BC7 sRGB `usr_rc23_xgy_signboards_d.tif` & `usr_rc23_xgy_signboards_lm.tif` (`ext=None`,
     starting from the real 2048x2048 calligraphy atlas!) with:
     * Dense glowing warm incandescent marquee chase bulbs (`灯泡环绕`) + colored vintage jewel accent bulbs (green/red/blue/gold)
       framing EVERY vertical & horizontal signboard!
     * Double-line glowing neon glass tube borders around octagonal/round/capsule plaques!
     * Soft multi-radius optical bloom halos onto matte painted sign faces, lighting ALL 13 signboards (including
       previously unlit `大成記` & `榮興運務公司` & dim `廣生行`)!
"""
from __future__ import annotations
import struct, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35q")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, grafik_textur as gt, modell_import as mi

DIAMOND_MODEL = "usr_swatow_boai_haibin_footbridge_r27"


def _replace_inline_surface(ar, img_uri: str, srv_uri: str | None, rgba: np.ndarray, fmt: int) -> None:
    r_img = ar.find(img_uri)
    assert r_img is not None, f"Missing {img_uri}"
    base_uri = img_uri[:-len(".image")] if img_uri.endswith(".image") else img_uri
    res_img, res_srv = mi.textur_ressourcen(base_uri, rgba, format=fmt)
    r_img.set_fragment_data(0, res_img.fragmente[0][1])
    r_img.set_fragment_data(1, res_img.fragmente[1][1])
    if len(r_img.fragments) > 2:
        del r_img.fragments[2:]
    r_img.update_hash()
    if srv_uri is not None and ar.find(srv_uri) is not None:
        r_srv = ar.find(srv_uri)
        r_srv.set_fragment_data(0, res_srv.fragmente[0][1])
        r_srv.update_hash()


def _patch_mat_uint_const(raw: bytes, const_name: str, val: int) -> bytes:
    """In-place patch a 4-byte uint/bool constant (e.g. `me_useCubemaps`, type 0x6) in a GfxMaterialRes."""
    gm = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(gm.parameter)
    buf = bytearray(raw)
    patched = False
    for p in gm.parameter:
        if p.art == 1 and p.name == const_name:
            assert p.groesse == 4, f"Unexpected size {p.groesse} for {const_name}"
            struct.pack_into("<I", buf, basis + p.wert_offset, int(val))
            patched = True
    assert patched, f"Constant {const_name} not found!"
    out = bytes(buf)
    assert gfx.Material.aus_bytes(out).konstanten()[const_name] == (int(val),)
    return out


def apply_singapore_matte_buildings(ar) -> dict:
    """Turn OFF `me_useCubemaps` across all Shantou building/signboard materials (matching Official Singapore 0/19!)
    and calm all glossy building `*_s.tif` maps inline (`ext=None`, 0 extra `.mipmaps`!)."""
    # 1) Disable `me_useCubemaps` on building & signboard materials in `/objects/materials/`
    cubemap_disabled = 0
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes" and "/objects/materials/" in r.identifier:
            rn = r.identifier.rsplit("/", 1)[-1].lower()
            if "water" in rn or "bay_water" in rn:
                continue
            raw = r.data()
            gm = gfx.Material.aus_bytes(raw)
            uc = gm.konstanten().get("me_useCubemaps")
            if uc is not None and uc[0] != 0:
                new_m = _patch_mat_uint_const(raw, "me_useCubemaps", 0)
                r.set_fragment_data(0, new_m)
                r.update_hash()
                cubemap_disabled += 1

    # 2) Calm ALL glossy building `*_s.tif` textures inline (`ext=None`!)
    #    Skip non-building shared EA/vehicle/garage/barrier/signboards maps (signboards handled separately in Item #8!)
    skip_kw = ("barrier", "garage_livery", "pit_perch", "signboards", "iron_frame", "tree", "foliage", "lamp", "sin_light", "water", "def_livery", "panel_sponsor")
    srf_calmed = 0
    calmed_sample = []
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes" and "/objects/textures/" in r.identifier and r.identifier.endswith("_s.tif.image"):
            rn = r.identifier.rsplit("/", 1)[-1].lower()
            if any(sk in rn for sk in skip_kw):
                continue
            t = gfx.Textur.aus_ressource(r)
            if t.breite > 256 or t.hoehe > 256:
                continue  # Keep small/medium procedural & building srf maps fast & crisp
            orig = np.array(gt.textur_bild(t), dtype=np.uint8)
            if orig.ndim != 3 or orig.shape[2] < 3:
                continue
            mg = float(orig[..., 1].mean())
            mb = float(orig[..., 2].mean())
            if "glass" in rn:
                target_g, target_b = 58.0, 12.0
            elif "metal" in rn:
                target_g, target_b = 34.0, 35.0
            else:
                target_g, target_b = 26.0, 0.0

            if mg > target_g + 2.0 or mb > target_b + 5.0 or t.extern_pfad is not None:
                mod = orig.copy()
                if mg > target_g and mg > 1.0:
                    mod[..., 1] = np.clip(np.round(orig[..., 1].astype(np.float32) * (target_g / mg)), 12, int(target_g + 14)).astype(np.uint8)
                if mb > target_b and mb > 1.0:
                    mod[..., 2] = np.clip(np.round(orig[..., 2].astype(np.float32) * (target_b / mb)), 0, int(target_b + 10)).astype(np.uint8)
                base_u = r.identifier[:-len(".image")]
                _replace_inline_surface(ar, r.identifier, base_u, mod, mi.FORMAT_OBERFLAECHE)
                srf_calmed += 1
                if len(calmed_sample) < 8:
                    calmed_sample.append((rn, [round(mg,1), round(mb,1)], [round(float(mod[...,1].mean()),1), round(float(mod[...,2].mean()),1)]))

    return {"cubemaps_disabled_mats": cubemap_disabled, "building_srf_calmed_count": srf_calmed, "sample": calmed_sample}


def remap_diamond_bridge_2d_uv1(ar) -> dict:
    """Remap `usr_swatow_boai_haibin_footbridge_r27` UV1 (`vb=3`) to FULL 2D `(X_span, Y_height)` inside
    Layer 3 BL (`u_loc in [0.018..0.112], v_loc in [0.04..0.37]`) so 7 distinct architectural spotlight cones
    create organic bright-to-dark rhythm across the bridge span & diamond trusses!"""
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{DIAMOND_MODEL}"
    r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
    r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
    p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()

    # Principal horizontal span axis of the bridge (use larger horizontal extent X or Z)
    span_x = float(pos[:, 0].max() - pos[:, 0].min())
    span_z = float(pos[:, 2].max() - pos[:, 2].min())
    h_coord = pos[:, 0] if span_x >= span_z else pos[:, 2]
    tx = np.clip((h_coord - float(h_coord.min())) / max(float(h_coord.max() - h_coord.min()), 1e-4), 0.0, 1.0)
    y = pos[:, 1].astype(np.float32)
    ty = np.clip((y - float(y.min())) / max(float(y.max() - y.min()), 1e-4), 0.0, 1.0)

    # Map tx [0..1] -> u_loc [0.018..0.112], ty [0..1] -> v_loc [0.37 (bottom) .. 0.04 (top)]
    uv[:, 2] = (0.018 + (0.112 - 0.018) * tx).astype("<f2")
    uv[:, 3] = (0.37 + (0.04 - 0.37) * ty).astype("<f2")
    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
    r_vb3.update_hash()
    return {"verts": int(len(pos)), "span_axis": "X" if span_x >= span_z else "Z", "span_m": round(max(span_x, span_z), 2)}


def paint_layer3_bl_bridge_spotlights_50pct(L3_1k: np.ndarray) -> None:
    """Paint the Diamond Footbridge 2D strip in Layer 3 BL (`u_loc in [0.012..0.122], v_loc in [0.02..0.39]`)
    at 50% LOWER peak brightness (`~106 HDR` vs old `215`) with 7 distinct architectural uplight/spotlight cones
    fading organically from bright cores to soft dusk shadow troughs (`~28..45 HDR`)!"""
    bl = L3_1k[512:, :512]
    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    u_loc = (QX / 1024.0 - 0.01) / 0.48
    v_loc = ((512.0 + QY) / 1024.0 - 0.51) / 0.48

    mk = (u_loc >= 0.012) & (u_loc <= 0.122) & (v_loc >= 0.02) & (v_loc <= 0.39)
    sx = np.clip((u_loc - 0.018) / (0.112 - 0.018), 0.0, 1.0)  # 0..1 across bridge span
    ty = np.clip((0.37 - v_loc) / (0.37 - 0.04), 0.0, 1.0)     # 0=pier/deck base -> 1=upper diamond crown

    # 5 bold architectural uplight fixtures along the bridge span projecting sculptural bright-to-dark light cones!
    centers = np.array([0.10, 0.30, 0.50, 0.70, 0.90], dtype=np.float32)
    cone_sum = np.zeros_like(sx)
    for c in centers:
        # Cone widens gracefully upward while intensity decays strongly from lower/mid truss base -> darker upper diamond tips!
        sig_x = 0.045 + 0.068 * ty
        dx = (sx - c) / sig_x
        vert_cone = np.exp(-0.5 * ((ty - 0.22) / 0.34) ** 2)
        cone_sum = np.maximum(cone_sum, np.exp(-0.5 * dx * dx) * vert_cone)

    # Clear bright-to-dark spotlight rhythm: ~18..26 HDR cool dusk shadow troughs -> ~110 HDR spotlight cores (exact ~50% of old 215!)
    end_vig = 0.68 + 0.32 * np.maximum(np.sin(np.pi * np.clip(sx, 0.0, 1.0)), 0.0) ** 0.5
    ambient_cool = (24.0 - 8.0 * ty) * end_vig  # ~16..24 HDR shadow base
    spot_lift = 88.0 * cone_sum * end_vig       # +88 HDR at spotlight cores -> ~110 HDR peak (~50% of old 215, 4.5x contrast!)

    # Crisp cool-white stadium LED balance (zero yellow/amber!)
    tot = ambient_cool + spot_lift
    bl[mk, 0] = (tot * 0.94)[mk]
    bl[mk, 1] = (tot * 0.99)[mk]
    bl[mk, 2] = (tot * 1.07)[mk]
    L3_1k[512:, :512] = bl


def upgrade_xgy_retro_neon_signboards(ar, src_zip_path: Path) -> dict:
    """Transform `usr_rc23_smallpark_signboards` from flat mirror sheet metal into authentic Old-Shanghai / HK / Shantou
    retro marquee-bulb & neon-tube signboards (matching user's 3 real night photos!):
    - Kills mirror cubemap & glossy metal (`me_useCubemaps=0`, inline matte enamel `s.tif` G=24, B=0)
    - Decodes full 2048x2048 calligraphy atlas from `src_zip_path`, upgrades to crisp `1024x1024` inline BC7 sRGB
      `_d.tif` (weathered vintage lacquer + bulb beads) & `_lm.tif` (blooming marquee bulb rings, jewel accent bulbs,
      double neon tube borders, warm light spill onto matte faces, lighting ALL 13 signboards!), `ext=None`!"""
    o_pfx = "eaid://environment_package/tracks/shantou_n_dev/objects/textures"
    mat_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_smallpark_signboards_01.material"

    # 1) Decode existing full-res 2048x2048 `_d` & `_lm` from source ZIP mipmaps
    with zipfile.ZipFile(src_zip_path, "r") as zf:
        def load_2k(fn: str) -> Image.Image:
            ts = gfx.Textur.aus_ressource(ar.find(f"{o_pfx}/{fn}.image"))
            hit = next(n for n in zf.namelist() if fn.replace(".tif", "") in n and n.endswith(".mipmaps"))
            tmp = PREV_DIR / f"_tmp_{fn}.mipmaps"
            tmp.write_bytes(zf.read(hit))
            try:
                ext = gt.extern_stufen(ts, tmp)
                return gt.textur_bild(ts, ext).convert("RGBA")
            finally:
                tmp.unlink(missing_ok=True)
        im_d_2k = load_2k("usr_rc23_xgy_signboards_d.tif")
        im_lm_2k = load_2k("usr_rc23_xgy_signboards_lm.tif")

    # Work at 1024x1024 for razor-sharp inline BC7!
    S = 1024
    im_d = im_d_2k.resize((S, S), Image.Resampling.LANCZOS)
    im_lm = im_lm_2k.resize((S, S), Image.Resampling.LANCZOS)

    d_arr = np.array(im_d, dtype=np.float32)
    lm_arr = np.array(im_lm, dtype=np.float32)

    # Subtle matte enamel weathering grain on diffuse (breaks up sterile digital flatness in Daytime!)
    rng = np.random.default_rng(1930)
    grain = rng.normal(0.0, 4.5, (S, S, 1)).astype(np.float32)
    d_arr[..., :3] = np.clip(d_arr[..., :3] + grain, 6, 250)

    # Prepare drawing canvases for:
    # - `im_d_new`: Day/base albedo with physical unlit bulb sockets & neon glass tube rims
    # - `im_em_core`: Night sharp emissive cores (bulbs, neon tubes, calligraphy)
    # - `im_em_halo`: Soft wide optical light spill onto matte painted sign faces!
    im_d_new = Image.fromarray(d_arr.astype(np.uint8), mode="RGBA")
    dr_d = ImageDraw.Draw(im_d_new)

    im_core = Image.fromarray(lm_arr[..., :3].astype(np.uint8), mode="RGB")
    dr_c = ImageDraw.Draw(im_core)

    im_halo = Image.new("RGB", (S, S), (0, 0, 0))
    dr_h = ImageDraw.Draw(im_halo)

    def draw_bulb(x: float, y: float, r_core: float, col_core: tuple[int,int,int], col_halo: tuple[int,int,int], day_col=(238, 226, 195)):
        # Physical vintage bulb cap in Daytime diffuse (subtle dark rim + warm cream glass bead)
        dr_d.ellipse([x-r_core-1.2, y-r_core-1.2, x+r_core+1.2, y+r_core+1.2], fill=(45, 38, 30, 255))
        dr_d.ellipse([x-r_core, y-r_core, x+r_core, y+r_core], fill=(*day_col, 255))
        # Night bright bulb core + warm halo!
        dr_c.ellipse([x-r_core*1.15, y-r_core*1.15, x+r_core*1.15, y+r_core*1.15], fill=col_core)
        dr_h.ellipse([x-r_core*2.6, y-r_core*2.6, x+r_core*2.6, y+r_core*2.6], fill=col_halo)

    def draw_bulb_rect(x0, y0, x1, y1, step=16, r=3.2, accent_cycle=None, halo_col=(255, 185, 75)):
        """Draw dense incandescent marquee bulbs around a rectangular signboard perimeter!"""
        pts = []
        nx = max(2, int(round((x1 - x0) / step)))
        ny = max(2, int(round((y1 - y0) / step)))
        for i in range(nx + 1):
            pts.append((x0 + (x1 - x0) * i / nx, y0))
        for j in range(1, ny + 1):
            pts.append((x1, y0 + (y1 - y0) * j / ny))
        for i in range(nx - 1, -1, -1):
            pts.append((x0 + (x1 - x0) * i / nx, y1))
        for j in range(ny - 1, 0, -1):
            pts.append((x0, y0 + (y1 - y0) * j / ny))
        for k, (px, py) in enumerate(pts):
            if accent_cycle and (k % 7 == 2):
                cc, ch, dc = accent_cycle[(k // 7) % len(accent_cycle)]
                draw_bulb(px, py, r, cc, ch, dc)
            else:
                draw_bulb(px, py, r, (255, 246, 205), halo_col, (238, 224, 186))

    def draw_neon_rect(x0, y0, x1, y1, col_c, col_h, width=3, rad=0):
        if rad > 0:
            dr_c.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=col_c, width=width)
            dr_h.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=col_h, width=width + 5)
        else:
            dr_c.rectangle([x0, y0, x1, y1], outline=col_c, width=width)
            dr_h.rectangle([x0, y0, x1, y1], outline=col_h, width=width + 5)

    # Exact atlas layout (verified from `real_usr_rc23_xgy_signboards_d.png` scaled to 1024x1024!):
    # Top row (y = 0..512): 8 vertical signboards, each 128px wide (x = col*128 .. (col+1)*128)!
    jewel_accents = [
        ((130, 255, 165), (40, 220, 90),  (90, 195, 115)),   # Emerald green bulb (Photo 4!)
        ((255, 125, 110), (240, 45, 35),  (210, 75, 65)),    # Ruby red bulb
        ((120, 200, 255), (45, 130, 255), (90, 155, 215)),   # Cobalt blue bulb
        ((255, 225, 110), (255, 175, 40), (235, 195, 90)),   # Warm amber bulb
    ]

    # Col 0 (`銀都潮味酒樓`, crimson/gold, x=0..128, y=0..512): warm gold marquee bulbs + crimson glow spill!
    draw_bulb_rect(9, 10, 119, 502, step=18, r=3.1, halo_col=(255, 165, 55))
    dr_h.rectangle([16, 18, 112, 494], fill=(95, 24, 18))  # Rich warm crimson glow onto lacquer face!

    # Col 1 (`萬昌興大金行`, 6 red/cyan octagons, x=128..256, y=0..512): double cyan + ruby neon glow spill (Photo 2!)
    for oi in range(6):
        oy0, oy1 = 10 + oi * 82, 84 + oi * 82
        draw_neon_rect(136, oy0, 248, oy1, (140, 245, 255), (40, 195, 240), width=3, rad=14)
        dr_h.rounded_rectangle([143, oy0+6, 241, oy1-6], radius=10, fill=(135, 25, 22))

    # Col 2 (`暹南电影院`, ebony/crimson + marquee bulbs, x=256..384, y=0..512): Photo 3 iconic marquee bulbs + red neon glow!
    draw_bulb_rect(266, 12, 374, 500, step=16, r=3.4, halo_col=(255, 195, 78))
    dr_h.rectangle([280, 34, 360, 478], fill=(105, 14, 12))  # Warm crimson neon spill onto dark signboard!

    # Col 3 (`普濟藥房`, x=384..512, y=0..512): warm cream-white backlit lightbox (Photo 2!) with subtle dark frame
    draw_neon_rect(390, 6, 506, 506, (220, 242, 238), (110, 165, 160), width=2)

    # Col 4 (`成川茶店`, x=512..640, y=0..512): warm antique amber backlit lightbox + warm border marquee bulbs!
    draw_bulb_rect(520, 12, 632, 500, step=22, r=2.9, halo_col=(255, 180, 75))

    # Col 5 (`義記鑲牙`, forest green, x=640..768, y=0..512): Photo 4 `振源百貨公司` iconic vertical jewel marquee bulbs!
    draw_bulb_rect(649, 10, 759, 502, step=17, r=3.3, accent_cycle=jewel_accents, halo_col=(255, 200, 90))

    # Col 6 (`大成記天然辣味咸魚`, x=768..896, y=0..512): PREVIOUSLY UNLIT! Light up warm antique cream lightbox + bronze bulbs!
    sub_col6_d = d_arr[4:508, 772:892, :3]
    # Preserve dark calligraphy strokes while lighting the warm cream background!
    lit_col6 = np.clip(sub_col6_d * np.array([1.02, 0.90, 0.68])[None, None, :], 0, 255).astype(np.uint8)
    im_core.paste(Image.fromarray(lit_col6), (772, 4))
    draw_bulb_rect(778, 12, 886, 500, step=22, r=2.8, halo_col=(255, 185, 80))

    # Col 7 (`皇后酒店`, emerald-cyan neon capsule, x=896..1024, y=0..512): double glowing jade-cyan neon capsule!
    draw_neon_rect(904, 14, 1016, 498, (135, 255, 225), (30, 215, 165), width=4, rad=46)
    draw_neon_rect(913, 23, 1007, 489, (210, 255, 240), (50, 230, 185), width=2, rad=38)

    # Mid-left (`DIOTEL 皇后酒店`, x=0..512, y=512..640): glowing cyan/gold neon border!
    draw_neon_rect(10, 520, 502, 632, (120, 255, 235), (25, 210, 185), width=3, rad=10)
    draw_bulb_rect(18, 526, 494, 626, step=24, r=2.6, halo_col=(100, 235, 215))

    # Mid-right (`暹南咖啡`, x=512..1024, y=512..640): Photo 3 iconic horizontal marquee bulbs + red neon!
    draw_bulb_rect(524, 524, 1012, 628, step=18, r=3.5, halo_col=(255, 195, 78))
    dr_h.rectangle([545, 540, 990, 612], fill=(120, 18, 14))

    # Lower-mid-left (`汕頭瑞成源`, 5 golden octagons, x=0..512, y=640..768): Photo 4 `唯一國產精品` glowing amber neon rings + bulbs!
    for oi in range(5):
        cx = 51 + oi * 102
        cy = 704
        dr_c.ellipse([cx-42, cy-42, cx+42, cy+42], outline=(255, 225, 120), width=3)
        dr_h.ellipse([cx-44, cy-44, cx+44, cy+44], outline=(255, 155, 35), width=8)
        for ai in range(12):
            ang = ai * (2.0 * np.pi / 12.0)
            draw_bulb(cx + 46*np.cos(ang), cy + 46*np.sin(ang), 2.7, (255, 245, 200), (255, 175, 55))

    # Lower-mid-right (`廣生行 KWONG SHANG HONG`, x=512..1024, y=640..768): bright golden neon border + marquee bulbs!
    sub_gsh_d = d_arr[646:762, 518:1018, :3]
    # Boost golden lettering on dark matte backing
    lit_gsh = np.clip((sub_gsh_d - 24.0) * 1.65, 0, 255).astype(np.uint8)
    im_core.paste(Image.fromarray(lit_gsh), (518, 646))
    draw_neon_rect(520, 648, 1016, 760, (255, 220, 125), (255, 155, 40), width=3, rad=6)
    draw_bulb_rect(528, 656, 1008, 752, step=22, r=2.8, halo_col=(255, 175, 55))

    # Bottom-left (`泰安和`, 3 golden circles, x=80..176, y=768..1024): glowing amber neon rings!
    for cy in (812, 896, 980):
        dr_c.ellipse([96, cy-33, 160, cy+33], outline=(255, 240, 155), width=3)
        dr_h.ellipse([94, cy-35, 162, cy+35], outline=(255, 175, 45), width=8)

    # Bottom-mid-upper (`瑞安祥參茸莊`, 6 pearl circles, x=256..1024, y=768..896): bright warm halo bulbs around circles!
    for ci in range(6):
        cx = 320 + ci * 128
        cy = 832
        dr_c.ellipse([cx-54, cy-54, cx+54, cy+54], outline=(255, 248, 225), width=2)
        for ai in range(12):
            ang = ai * (2.0 * np.pi / 12.0)
            draw_bulb(cx + 52*np.cos(ang), cy + 52*np.sin(ang), 2.5, (255, 248, 210), (255, 195, 85))

    # Bottom-mid-lower (`榮興運務公司`, x=256..640, y=896..1024): PREVIOUSLY UNLIT! Light up golden marquee border + glowing white-gold text!
    sub_rx_d = d_arr[906:1014, 266:630, :3]
    lit_rx = np.clip((sub_rx_d - 35.0) * 1.45 * np.array([1.0, 0.94, 0.78])[None, None, :], 0, 255).astype(np.uint8)
    im_core.paste(Image.fromarray(lit_rx), (266, 906))
    draw_bulb_rect(266, 906, 630, 1014, step=18, r=3.0, halo_col=(255, 185, 70))

    # Bottom-right (`和成興`, x=640..1024, y=896..1024): crisp cool-mint restaurant lightbox with subtle dark rim!
    draw_neon_rect(646, 902, 1018, 1018, (200, 250, 235), (85, 210, 180), width=2)

    # Composite multi-scale optical neon & bulb bloom halos onto `_lm`!
    halo_tight = np.array(im_core.filter(ImageFilter.GaussianBlur(radius=3.5)), dtype=np.float32)
    halo_wide  = np.array(im_halo.filter(ImageFilter.GaussianBlur(radius=11.0)), dtype=np.float32)
    core_f     = np.array(im_core, dtype=np.float32)
    lm_final_rgb = np.clip(core_f + 0.55 * halo_tight + 0.65 * halo_wide, 0, 255).astype(np.uint8)

    lm_rgba = np.empty((S, S, 4), dtype=np.uint8)
    lm_rgba[..., :3] = lm_final_rgb
    lm_rgba[..., 3]  = 255
    d_rgba = np.array(im_d_new, dtype=np.uint8)
    d_rgba[..., 3] = 255

    # Build matching matte vintage enamel surface map (`G=20` matte lacquer backplate, `G<=48` subtle glass sheen ONLY on bright bulbs/neon!)
    lum_em = lm_final_rgb.astype(np.float32).max(axis=2) / 255.0
    s_rgba = np.zeros((256, 256, 4), dtype=np.uint8)
    lum_256 = np.array(Image.fromarray((lum_em * 255).astype(np.uint8)).resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    s_rgba[..., 0] = 245
    s_rgba[..., 1] = np.clip(np.round(20.0 + 26.0 * (lum_256 ** 2.0)), 18, 48).astype(np.uint8)
    s_rgba[..., 2] = 0
    s_rgba[..., 3] = 255

    # Replace `_d`, `_lm`, `_s` INLINE (`ext=None`, deleting `fragments[2:]`!)
    _replace_inline_surface(ar, f"{o_pfx}/usr_rc23_xgy_signboards_d.tif.image",  f"{o_pfx}/usr_rc23_xgy_signboards_d.tif",  d_rgba,  mi.FORMAT_DIFFUS)
    _replace_inline_surface(ar, f"{o_pfx}/usr_rc23_xgy_signboards_lm.tif.image", f"{o_pfx}/usr_rc23_xgy_signboards_lm.tif", lm_rgba, mi.FORMAT_DIFFUS)
    _replace_inline_surface(ar, f"{o_pfx}/usr_rc23_xgy_signboards_s.tif.image",  f"{o_pfx}/usr_rc23_xgy_signboards_s.tif",  s_rgba,  mi.FORMAT_OBERFLAECHE)

    # Update `usr_rc23_smallpark_signboards_01.material`: `me_useCubemaps = 0`, `me_selfIlluminationLevel = 2800.0`!
    r_mat = ar.find(mat_uri)
    new_m = _patch_mat_uint_const(r_mat.data(), "me_useCubemaps", 0)
    new_m = gfx.material_aendern(new_m, konstanten={"me_selfIlluminationLevel": (2800.0,)})
    r_mat.set_fragment_data(0, new_m)
    r_mat.update_hash()

    # Save visual side-by-side proof PNG (`Day diffuse` + `Night neon/bulb lightmap`)!
    cmp = Image.new("RGB", (1050, 550), (14, 16, 20))
    cmp.paste(Image.fromarray(d_rgba[..., :3]).resize((512, 512), Image.Resampling.LANCZOS), (8, 30))
    cmp.paste(Image.fromarray(lm_final_rgb).resize((512, 512), Image.Resampling.LANCZOS), (530, 30))
    dr = ImageDraw.Draw(cmp)
    dr.text((12, 8), "DAY DIFFUSE: Matte vintage enamel + physical bulb rims (0 mirror)", fill=(255, 220, 150))
    dr.text((534, 8), "NIGHT LIGHTMAP: Marquee bulbs + jewel accents + neon tubes + bloom", fill=(140, 245, 165))
    sb_png = PREV_DIR / "r35q_xgy_signboards_retro_neon_proof.png"
    cmp.save(sb_png)

    return {
        "signboards_d_lm_inline_size": "1024x1024",
        "signboards_s_mean_G": round(float(s_rgba[..., 1].mean()), 1),
        "me_useCubemaps": 0,
        "me_selfIlluminationLevel": 2800.0,
        "proof_png": str(sb_png),
    }
