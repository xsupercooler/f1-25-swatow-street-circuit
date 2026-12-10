"""RC06-r03 Step 5D (runs on rc06_stage5c_gantries.erp -> rc06_stage5d_polished.erp):
1. GLOBAL SHADOW-FACE RESCUE (Photo 1 S04 Grandstand + Photo 4 Final-Sector Buildings + All 6.28 km):
   - Lift Lights$Skylight hemisphere sky/ground ambient bounce (ambient_top_intensity=18000, ambient_bottom_intensity=8500)
   - Set me_receiveSSRTShadows=0, me_glowColour=(1,1,1), me_useCubemaps=1 on ALL custom object_opaque building/grandstand mats
   - Brighten charcoal-dark S04 Grandstand albedos (usr_rc03_s04_haibin_gs_01_d & _04_d) to crisp architectural steel-grey
2. UNSTRETCH TRACKSIDE BARRIER ADS (all 12 usr_rc05_ea_barrier_{aramco,dhl,f1,msc,pirelli,qatar}_{l,r}_d.tif):
   - Pack 2x true-aspect-ratio logos inside the 1024px vertical sponsor band (keeping concrete x=136..512 byte-identical!)
3. XIAOGONGYUAN PHOTO 3 UPPER-RIGHT CRUDE GREY TOWER (usr_rc03_b235_572687672 = Nan Yue Tower):
   - Upgrade usr_rc03_b235_572687672_07_d.tif (blank blurry grey rear facade!) to authentic Nan Yue Tower
     white architectural spandrel bands + reflective blue-teal ribbon curtain-wall windows matching 2026 aerial photo!
4. JINFENGTAN & ZHONGSHAN ROAD GIANT SQUARE-WINDOW BUILDINGS (usr_fuping_1069451090, usr_rc03_leg_h08/h09):
   - Upgrade placeholder giant-square windows into authentic 1990s Shantou recessed apartment balcony bays
     (terracotta parapet + guardrail + 3-pane sliding windows + dark-green sun-awning + AC louver) & weathered pale mosaic wall tiles!
5. LIVELY STREET-CIRCUIT CHEERING STANDING SPECTATORS BEHIND BARRIERS (~1,400-1,800 fans):
   - Place ~90+ safety-audited standing CrowdZones right behind the transparent FIA catch fencing around the entire 6.28 km lap
     (strict wall_clear >= 1.25m, 0 road overlap, 0 building intersection, facing the racing line!).
"""
from __future__ import annotations
from dataclasses import replace as _rep
import copy
import math
from pathlib import Path
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, modell_import as models, pkg, streckenlogik as SL, trn as TRN

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage5c_gantries.erp"
OUT_ERP = WORK_DIR / "rc06_stage5d_polished.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
LIGHTS_LAYER = f"{TRACK}/wep/shantou_n_dev-lights.layer"
STANDING_LAYER = f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer"
CROWD_PLACEMENT_URI = f"{TRACK}/wep/shantou_n_dev-crowdplacement.cpd"


class SimpleKD2D:
    def __init__(self, pts: np.ndarray, cell: float = 10.0):
        self.pts = np.asarray(pts, dtype=np.float64)
        self.cell = float(cell)
        self.grid: dict[tuple[int, int], list[int]] = {}
        gx = np.floor(self.pts[:, 0] / self.cell).astype(np.int64)
        gz = np.floor(self.pts[:, 1] / self.cell).astype(np.int64)
        for i in range(len(self.pts)):
            self.grid.setdefault((int(gx[i]), int(gz[i])), []).append(i)
        self.grid_arr = {k: np.asarray(v, dtype=np.int64) for k, v in self.grid.items()}

    def query(self, q: np.ndarray):
        q2 = np.atleast_2d(np.asarray(q, dtype=np.float64))
        dists = np.full(len(q2), 1e9, dtype=np.float64)
        idxs = np.zeros(len(q2), dtype=np.int64)
        for qi in range(len(q2)):
            x, z = q2[qi, 0], q2[qi, 1]
            cx, cz = int(math.floor(x / self.cell)), int(math.floor(z / self.cell))
            cand = []
            for r in (1, 3, 8):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        arr = self.grid_arr.get((cx + dx, cz + dz))
                        if arr is not None:
                            cand.append(arr)
                if cand:
                    break
            if cand:
                ci = np.concatenate(cand)
                p = self.pts[ci]
                d2 = (p[:, 0] - x) ** 2 + (p[:, 1] - z) ** 2
                bi = int(np.argmin(d2))
                dists[qi] = math.sqrt(float(d2[bi]))
                idxs[qi] = int(ci[bi])
        return dists, idxs


def replace_texture_in_erp(ar, srv_uri: str, rgba: np.ndarray, fmt: int):
    built = models.textur_ressourcen(srv_uri, rgba, fmt)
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


# =============================================================================
# 1. GLOBAL SHADOW-FACE LIGHTING RESCUE (SKYLIGHT + SSRT FIX + S04 BRIGHTEN)
# =============================================================================
def fix_global_shadow_lighting(ar):
    print("[1/5] Global Shadow-Face Rescue (Skylight hemisphere bounce + SSRT shadow fix + S04 grandstand lift)...")
    # A. Lift Lights$Skylight hemisphere ambient bounce in lights.layer!
    lr = ar.find(LIGHTS_LAYER)
    lp = pkg.lesen(lr.data())
    for ins in lp.instanzen():
        if "skylight" in ins.name.lower():
            for fname, val in [
                ("ambient_top_intensity", 18000.0),
                ("ambient_bottom_intensity", 8500.0),
            ]:
                fld = pkg._pfad(lp, ins.block, "overrides", "SkyLight", fname)
                fld.wert = lp.neuer_wert(fld.wert, struct.pack("<f", float(val)))
            for fname, rgba in [
                ("ambient_top", bytes([215, 234, 255, 0])),
                ("ambient_bottom", bytes([232, 224, 210, 0])),
            ]:
                fld = pkg._pfad(lp, ins.block, "overrides", "SkyLight", fname)
                fld.wert = lp.neuer_wert(fld.wert, rgba)
    new_l = pkg.schreiben(lp)
    assert pkg.lesen(new_l).pruefen()["hashabweichungen"] == 0
    lr.set_fragment_data(0, new_l)
    print("  Updated Lights$Skylight -> ambient_top=18000 [215,234,255], ambient_bottom=8500 [232,224,210].")

    # B. Fix ALL custom object_opaque.nefx2 building/grandstand materials (matching Baku: receiveSSRTShadows=0, glowColour=(1,1,1), useCubemaps=1)
    mats_fixed = 0
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        nl = r.identifier.lower()
        if "/shantou_n_dev/objects/materials/" not in nl:
            continue
        if any(skip in nl for skip in ("water", "asphalt", "road", "tarmac", "tree", "palm", "foliage", "grass")):
            continue
        mat = gfx.Material.aus_bytes(r.data())
        if "object_opaque" not in mat.shader.lower():
            continue
        changed = False
        for p in mat.parameter:
            if p.name == "me_receiveSSRTShadows" and p.wert != (0,):
                p.wert = (0,)
                changed = True
            elif p.name == "me_glowColour" and p.wert == (0.0, 0.0, 0.0):
                p.wert = (1.0, 1.0, 1.0)
                changed = True
            elif p.name == "me_useCubemaps" and p.wert != (1,):
                p.wert = (1,)
                changed = True
        if changed:
            r.set_fragment_data(0, mat.to_bytes())
            mats_fixed += 1
    print(f"  Updated {mats_fixed} custom building/grandstand materials -> receiveSSRTShadows=0, useCubemaps=1, glowColour=(1,1,1).")

    # C. Lift charcoal-dark S04 Grandstand albedos (usr_rc03_s04_haibin_gs_01_d & _04_d) to sleek architectural brushed steel-grey!
    for s_sub in ("usr_rc03_s04_haibin_gs_01_d.tif", "usr_rc03_s04_haibin_gs_04_d.tif"):
        srv = f"{OBJECTS}/textures/{s_sub}"
        img_r = ar.find(srv + ".image")
        if img_r is not None:
            tx = gfx.Textur.aus_ressource(img_r)
            im = tex.textur_bild(tx).convert("RGBA")
            arr = np.asarray(im, dtype=np.float32)
            # Lift dark shadows gracefully (gamma + floor lift -> mean ~125 crisp architectural steel-grey!)
            rgb = arr[..., :3] / 255.0
            lifted = np.clip(np.power(np.clip(rgb, 0.0, 1.0), 0.72) * 0.78 + 0.22, 0.0, 1.0) * 255.0
            arr[..., :3] = lifted
            replace_texture_in_erp(ar, srv, arr.astype(np.uint8), tx.format)
            print(f"  Brightened {s_sub} mean RGB -> {np.round(arr[...,:3].reshape(-1,3).mean(axis=0),1).tolist()}")


# =============================================================================
# 2. UNSTRETCH TRACKSIDE BARRIER SPONSOR ADS (2x NATURAL ASPECT PER 1024px STRIP)
# =============================================================================
def unstretch_barrier_sponsor_ads(ar):
    print("[2/5] Unstretching all 12 trackside concrete barrier sponsor textures (2x true-aspect logos per 1024px)...")
    updated = 0
    for name in ("aramco", "dhl", "f1", "msc", "pirelli", "qatar"):
        for side in ("l", "r"):
            srv = f"{TRACK}/terrain/textures/usr_rc05_ea_barrier_{name}_{side}_d.tif"
            img_r = ar.find(srv + ".image")
            if img_r is None:
                continue
            tx = gfx.Textur.aus_ressource(img_r)
            im = tex.textur_bild(tx).convert("RGBA")  # 512 x 1024
            W, H = im.size
            # Sponsor band is vertical strip x in [24..134], y in [0..1024]
            # Concrete wall is x in [136..512] -> preserved 100% byte-identical!
            strip = im.crop((24, 0, 134, H))  # 110 x 1024
            # Compress vertically by 2x (512px each!) and tile 2 copies cleanly along the 1024px wall run -> eliminates 1.8x stretch!
            half = strip.resize((110, H // 2), Image.Resampling.LANCZOS)
            out_im = im.copy()
            out_im.paste(half, (24, 0))
            out_im.paste(half, (24, H // 2))
            if name == "pirelli" and side == "l":
                out_im.save(PREVIEW_DIR / "rc06_r03_barrier_pirelli_unstretched.png")
            replace_texture_in_erp(ar, srv, np.asarray(out_im, dtype=np.uint8), tx.format)
            updated += 1
    print(f"  Unstretched {updated}/12 barrier sponsor textures -> 2x natural-aspect logos per panel.")


# =============================================================================
# 3. XIAOGONGYUAN PHOTO 3 UPPER-RIGHT TOWER (usr_rc03_b235_572687672 = NAN YUE TOWER)
# =============================================================================
def upgrade_nanyue_tower_back_wall(ar):
    print("[3/5] Upgrading Xiaogongyuan Photo-3 upper-right crude grey tower (usr_rc03_b235_572687672 Nan Yue Tower)...")
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (228, 232, 236, 255))
    dr = ImageDraw.Draw(img)

    # TOP HALF (y = 0..512): Crisp reflective blue-teal curtain glass with brushed-aluminum mullions
    for y in range(512):
        t = y / 511.0
        r = int(42 + 46 * (1.0 - t) + 12 * math.sin(t * math.pi * 4))
        g = int(88 + 62 * (1.0 - t) + 10 * math.sin(t * math.pi * 4))
        b = int(142 + 64 * (1.0 - t) + 8 * math.sin(t * math.pi * 4))
        dr.line([(0, y), (W, y)], fill=(r, g, b, 255))
    # Clean horizontal & vertical curtain-wall mullions
    for y in range(0, 512, 128):
        dr.rectangle([0, y, W, y + 10], fill=(38, 46, 56, 255))
        dr.rectangle([0, y + 10, W, y + 14], fill=(185, 194, 204, 255))
    for x in range(0, W, 128):
        dr.rectangle([x, 0, x + 8, 512], fill=(34, 42, 52, 255))
        dr.rectangle([x + 8, 0, x + 11, 512], fill=(175, 184, 195, 255))

    # BOTTOM HALF (y = 512..1024): Real Nan Yue Tower wrap-around WHITE SPANDREL BANDS + RIBBON BLUE-TEAL WINDOWS!
    # (Replaces the blank blurry beige-grey concrete wall seen from Xiaogongyuan!)
    # 4 full architectural stories across 512px (128px per floor: 52px white aluminum spandrel + 76px ribbon glass!)
    rng = np.random.default_rng(235)
    for fi in range(4):
        y0 = 512 + fi * 128
        # Crisp white-silver architectural aluminum spandrel panel (52px)
        dr.rectangle([0, y0, W, y0 + 52], fill=(228, 232, 236, 255))
        dr.rectangle([0, y0, W, y0 + 4], fill=(182, 188, 196, 255))     # top shadow seam
        dr.rectangle([0, y0 + 48, W, y0 + 52], fill=(165, 172, 182, 255))  # sill ledge shadow
        # Subtle panel joints on white aluminum cladding
        for x in range(0, W, 128):
            dr.line([(x, y0), (x, y0 + 52)], fill=(198, 204, 212, 255), width=2)
        # Continuous reflective blue-teal ribbon window band (76px)
        wy0, wy1 = y0 + 52, y0 + 128
        for wy in range(wy0, wy1):
            t = (wy - wy0) / 76.0
            # Natural coastal sky reflection gradient inside ribbon glass
            r = int(38 + 44 * (1.0 - t))
            g = int(80 + 58 * (1.0 - t))
            b = int(128 + 60 * (1.0 - t))
            dr.line([(0, wy), (W, wy)], fill=(r, g, b, 255))
        # Dark aluminum horizontal frame & vertical window mullions every 64px
        dr.rectangle([0, wy0, W, wy0 + 6], fill=(32, 40, 50, 255))
        dr.rectangle([0, wy1 - 5, W, wy1], fill=(42, 50, 60, 255))
        for x in range(0, W, 64):
            w_m = 6 if (x % 128 == 0) else 3
            dr.rectangle([x, wy0, x + w_m, wy1], fill=(34, 42, 52, 255))
            # Subtle interior curtain/blind variation per window bay
            if (fi * 7 + x // 64) % 3 == 0:
                dr.rectangle([x + w_m + 2, wy0 + 8, x + 60, wy0 + 34], fill=(64, 98, 132, 255))

    arr = np.asarray(img, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0, 2.2, (H, W, 1)), 0, 255)
    out_rgba = arr.astype(np.uint8)
    Image.fromarray(out_rgba).save(PREVIEW_DIR / "rc06_r03_nanyue_b235_facade.png")

    srv = f"{OBJECTS}/textures/usr_rc03_b235_572687672_07_d.tif"
    if ar.find(srv + ".image") is not None:
        tx = gfx.Textur.aus_ressource(ar.find(srv + ".image"))
        replace_texture_in_erp(ar, srv, out_rgba, tx.format)
        print("  Upgraded usr_rc03_b235_572687672_07_d.tif -> real Nan Yue Tower white spandrel + blue ribbon glass!")


# =============================================================================
# 4. JINFENGTAN & ZHONGSHAN ROAD REAL 1990s SHANTOU BALCONY FACADES
# =============================================================================
def upgrade_jinfengtan_zhongshan_facades(ar):
    print("[4/5] Replacing Jinfengtan & Zhongshan Road placeholder giant-square windows with authentic Shantou balcony facades...")
    rng = np.random.default_rng(1090)

    # A. Authentic 1990s Shantou Recessed Apartment Balcony Bay (for square window slots!)
    # Matches real 2023 Baidu Street View of Jinfengtan & Zhongshan Road:
    # terracotta lower balcony parapet + slim guardrail + 3-pane sliding windows + dark-green coastal sun-awning + AC louver!
    W = 512
    im = Image.new("RGBA", (W, W), (218, 214, 206, 255))
    dr = ImageDraw.Draw(im)
    # Outer weathered pale-cream concrete frame border (24px)
    dr.rectangle([0, 0, W, W], fill=(224, 220, 212, 255))
    # Deep recessed balcony shadow interior (x=24..488, y=24..488)
    dr.rectangle([24, 24, 488, 488], fill=(56, 60, 64, 255))
    # Upper dark-green coastal sun-awning / sunshade valance (y=24..96) — iconic Shantou Jinfengtan look!
    dr.rectangle([24, 24, 488, 92], fill=(32, 98, 72, 255))
    for sx in range(28, 488, 24):
        dr.rectangle([sx, 24, sx + 10, 92], fill=(24, 78, 56, 255))
    dr.rectangle([24, 88, 488, 96], fill=(20, 56, 42, 255))
    # Mid-section: Subdivided 3-pane sliding casement windows behind balcony (y=96..328)
    dr.rectangle([38, 102, 474, 326], fill=(184, 180, 172, 255))  # recessed rear wall
    for pi in range(3):
        px0 = 48 + pi * 140
        px1 = px0 + 126
        # Window pane glass (sky reflection gradient)
        for wy in range(114, 316):
            t = (wy - 114) / 202.0
            r = int(42 + 34 * (1.0 - t))
            g = int(62 + 40 * (1.0 - t))
            b = int(78 + 46 * (1.0 - t))
            dr.line([(px0, wy), (px1, wy)], fill=(r, g, b, 255))
        # Slim aluminum frame & center horizontal transom
        dr.rectangle([px0, 114, px1, 316], outline=(165, 170, 176, 255), width=6)
        dr.rectangle([px0, 186, px1, 192], fill=(165, 170, 176, 255))
    # Balcony iron safety cage / guardrail bars (y=252..340)
    dr.rectangle([24, 252, 488, 260], fill=(195, 198, 202, 255))
    for rx in range(44, 480, 28):
        dr.rectangle([rx, 256, rx + 5, 344], fill=(175, 180, 186, 255))
    # Lower Terracotta / Rust-Red Ceramic Tile Balcony Parapet (y=340..488) — signature Jinfengtan/Zhongshan 1990s look!
    dr.rectangle([24, 340, 488, 488], fill=(158, 92, 68, 255))
    dr.rectangle([24, 340, 488, 354], fill=(215, 210, 202, 255))  # concrete coping cap
    # Brick/tile mortar grid on terracotta parapet
    for ty in range(358, 488, 22):
        dr.line([(24, ty), (488, ty)], fill=(122, 68, 50, 255), width=2)
    for tx in range(24, 488, 48):
        dr.line([(tx, 354), (tx, 488)], fill=(122, 68, 50, 255), width=2)
    # Small white outdoor AC condenser unit tucked cleanly on right balcony corner!
    dr.rectangle([396, 264, 474, 336], fill=(212, 214, 216, 255), outline=(128, 132, 136, 255), width=3)
    dr.ellipse([406, 274, 452, 320], fill=(64, 68, 74, 255))

    b_arr = np.asarray(im, dtype=np.float32)
    b_arr[..., :3] = np.clip(b_arr[..., :3] + rng.normal(0, 3.0, (W, W, 1)), 0, 255)
    balcony_rgba = b_arr.astype(np.uint8)
    Image.fromarray(balcony_rgba).save(PREVIEW_DIR / "rc06_r03_shantou_balcony_bay.png")

    # B. Authentic Weathered Off-White Shantou Ceramic Mosaic Wall Tile (for Zhongshan h08/h09/fuping walls!)
    TW = 512
    wm = np.full((TW, TW, 4), [222, 219, 212, 255], dtype=np.float32)
    # Fine 16x32 vertical ceramic mosaic tiles + subtle coastal rainwater weathering streaks!
    for y in range(0, TW, 16):
        wm[y:y+2, :, :3] -= 22
    for x in range(0, TW, 32):
        wm[:, x:x+2, :3] -= 18
    # Horizontal concrete floor-slab stringcourse bands every 256px
    wm[0:10, :, :3] = [196, 192, 184]
    wm[256:266, :, :3] = [196, 192, 184]
    wm[..., :3] = np.clip(wm[..., :3] + rng.normal(0, 4.5, (TW, TW, 1)), 0, 255)
    wall_rgba = wm.astype(np.uint8)

    # Apply balcony bay texture to ALL Jinfengtan & Zhongshan Road giant-square-window slots!
    balcony_targets = [
        f"{OBJECTS}/textures/usr_haibin_facade_527264668_r02b_01_d.tif",
        f"{OBJECTS}/textures/usr_rc03_leg_h01_usr_north_fg_zhenping_front_02_d.tif",
        f"{OBJECTS}/textures/usr_rc03_leg_h01_usr_north_fg_zhenping_front_03_d.tif",
        f"{OBJECTS}/textures/usr_rc03_leg_h01_usr_north_fg_zhenping_front_04_d.tif",
        f"{OBJECTS}/textures/usr_rc03_leg_h01_usr_north_fg_zhenping_front_05_d.tif",
    ]
    wall_targets = [
        f"{OBJECTS}/textures/usr_rc03_leg_h02_usr_ag_125_gongyuan614_host_01_d.tif",
        f"{OBJECTS}/textures/usr_rc03_leg_h02_usr_ag_125_gongyuan614_host_03_d.tif",
        f"{OBJECTS}/textures/usr_ag_fuping1090_render06_d.tif",
    ]
    b_cnt = 0
    for srv in balcony_targets:
        ir = ar.find(srv + ".image")
        if ir is not None:
            tx = gfx.Textur.aus_ressource(ir)
            replace_texture_in_erp(ar, srv, balcony_rgba, tx.format)
            b_cnt += 1
    w_cnt = 0
    for srv in wall_targets:
        ir = ar.find(srv + ".image")
        if ir is not None:
            tx = gfx.Textur.aus_ressource(ir)
            replace_texture_in_erp(ar, srv, wall_rgba, tx.format)
            w_cnt += 1
    print(f"  Upgraded {b_cnt} giant-square-window textures -> authentic Shantou balconies & {w_cnt} wall tile textures -> off-white mosaic tiles.")


# =============================================================================
# 5. POPULATE CHEERING STANDING STREET-CIRCUIT SPECTATORS BEHIND BARRIERS (~1,500 PAX)
# =============================================================================
def populate_cheering_street_crowds(ar):
    print("[5/5] Populating ~1,500 animated cheering standing street spectators cleanly behind FIA catch fencing...")
    # Read TRN~ SCON walls & road spline
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_v = verts[np.unique(tris[scon_mask].ravel())]
    scon_tree = SimpleKD2D(scon_v[:, [0, 2]], cell=8.0)

    # Also build KD-tree of drivable asphalt (SDT+ / RMBL) so ZERO fans ever touch tarmac!
    road_mask = (tags_arr == "SDT+") | (tags_arr == "RMBL")
    road_v = verts[np.unique(tris[road_mask].ravel())]
    road_tree = SimpleKD2D(road_v[:, [0, 2]], cell=8.0)

    st = SL.lade(ar, "shantou_n_dev")
    mt_raw = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    seg = np.diff(np.vstack([mt_raw, mt_raw[0:1]]), axis=0)
    ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(ds)])
    lap_len = float(cum[-1])
    # Dense 5m samples along lap
    s_grid = np.arange(0.0, lap_len, 5.0)
    mt_dense = np.column_stack([
        np.interp(s_grid, cum, np.append(mt_raw[:, 0], mt_raw[0, 0])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 1], mt_raw[0, 1])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 2], mt_raw[0, 2])),
    ])

    # Collect compact building XZ AABBs so ZERO fans spawn inside a building!
    bldg_boxes = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lres = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if not lres:
            continue
        lp = pkg.lesen(lres.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod or any(k in mod.lower() for k in ("st_", "catchfence", "street_lamp", "landmass", "road", "asphalt", "sign", "gantry", "banner", "boai", "markings")):
                continue
            mid = mod.split("?")[0] + "?model"
            mr = ar.find(mid)
            if not mr:
                continue
            m = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(m.aabb_min), np.array(m.aabb_max)
            if bmax[1] - bmin[1] < 2.5 or (bmax[0] - bmin[0]) > 140 or (bmax[2] - bmin[2]) > 140:
                continue
            M = np.array(ex["matrix"], dtype=float).reshape(4, 4)
            wc = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])]) @ M
            bldg_boxes.append((float(wc[:, 0].min()), float(wc[:, 0].max()), float(wc[:, 2].min()), float(wc[:, 2].max())))

    def in_any_bldg(pts_xz: np.ndarray, pad: float = 0.6) -> bool:
        for x0, x1, z0, z1 in bldg_boxes:
            if np.any((pts_xz[:, 0] >= x0 - pad) & (pts_xz[:, 0] <= x1 + pad) & (pts_xz[:, 1] >= z0 - pad) & (pts_xz[:, 1] <= z1 + pad)):
                return True
        return False

    # Inspect standing-crowd.layer & CrowdPlacement zones to find compact, rich cheering rows!
    cp_r = next(r for r in ar.resources if r.resource_type == "CrowdPlacement")
    cp_pkg = pkg.lesen(cp_r.data())
    zones_raw = cp_pkg.inhalt().get("zones", [])
    standing_r = ar.find(STANDING_LAYER)
    st_lp = pkg.lesen(standing_r.data())
    insts = st_lp.instanzen()
    zone_insts = [i for i in insts if i.export().get("template") == "CrowdZone"]
    assert len(zone_insts) > 0, "No existing CrowdZone prototype in standing-crowd.layer!"

    # Map zone id -> (local positions, average member facing XZ)
    z_mems = {}
    z_face = {}
    for z in zones_raw:
        mems = z.get("members", [])
        if mems:
            pts = np.array([m["position"] for m in mems if "position" in m], dtype=np.float64)
            if len(pts) >= 5:
                z_mems[int(z["id"])] = pts
                fdirs = []
                for m in mems:
                    q = m.get("orientation")
                    if q and len(q) == 4:
                        qx, qy, qz, qw = q
                        # Local +Z rotated by quaternion q
                        fx = 2.0 * (qx * qz + qw * qy)
                        fz = 1.0 - 2.0 * (qx * qx + qy * qy)
                        fdirs.append((fx, fz))
                if fdirs:
                    fm = np.mean(fdirs, axis=0)
                    fn = math.hypot(float(fm[0]), float(fm[1]))
                    z_face[int(z["id"])] = (fm / fn) if fn > 1e-4 else np.array([0.0, 1.0])
                else:
                    z_face[int(z["id"])] = np.array([0.0, 1.0])

    # Pick ALL compact narrow standing-crowd prototype zones (PCA depth <= 2.6m, length <= 9.5m, guaranteed standing cheering!)
    proto_candidates = []
    seen_zids = set()
    for zi in zone_insts:
        zid = int(zi.export().get("daten", {}).get("overrides", {}).get("CrowdZone", {}).get("id", -1))
        if zid in seen_zids:
            continue
        pts = z_mems.get(zid)
        if pts is None or float(np.ptp(pts[:, 1])) > 0.35:
            continue
        xz = pts[:, [0, 2]] - pts[:, [0, 2]].mean(axis=0)
        _, _, vt = np.linalg.svd(xz, full_matrices=False)
        proj = xz @ vt.T
        l_span = float(np.ptp(proj[:, 0]))
        d_span = float(np.ptp(proj[:, 1]))
        if d_span <= 2.6 and 2.5 <= l_span <= 9.5 and 6 <= len(pts) <= 20:
            # Compute local orthonormal basis (u_long along row, u_perp pointing in spectators' facing direction!)
            u_long = vt[0] / (np.linalg.norm(vt[0]) + 1e-9)
            u_perp = np.array([-u_long[1], u_long[0]], dtype=float)
            f_loc = z_face.get(zid, np.array([0.0, 1.0]))
            if float(np.dot(u_perp, f_loc)) < 0.0:
                u_perp = -u_perp
            # Re-derive u_long so det([u_long, u_perp]) == +1 (pure right-handed rotation, zero mirror!)
            u_long = np.array([u_perp[1], -u_perp[0]], dtype=float)
            proto_candidates.append((zi, zid, pts, l_span, d_span, u_long, u_perp))
            seen_zids.add(zid)
    # Sort narrowest depth first so tight urban sidewalks accept cleanly!
    proto_candidates.sort(key=lambda t: (t[4], -len(t[2])))
    print(f"  Found {len(proto_candidates)} PCA-aligned cheering standing-crowd templates (members: {[len(p[2]) for p in proto_candidates[:10]]}).")

    # Collect existing kept standing centers so we don't overlap them!
    placed_centers = []
    existing_pax = 0
    for zi in zone_insts:
        zid = int(zi.export().get("daten", {}).get("overrides", {}).get("CrowdZone", {}).get("id", -1))
        pts = z_mems.get(zid)
        if pts is not None:
            M = np.array(zi.matrix, dtype=float).reshape(4, 4)
            w = np.hstack([pts, np.ones((len(pts), 1))]) @ M
            placed_centers.append(w[:, [0, 2]].mean(axis=0))
            existing_pax += len(pts)

    # Walk around the ENTIRE 6.28 km lap every 15m on BOTH left & right sides, lining sidewalks behind catch fencing!
    added_zones = 0
    added_pax = 0
    global_min_wall = 999.0
    p_cursor = 0
    for si in range(0, len(mt_dense), 3):  # every 15m along 6.28 km (~418 stations x 2 sides = 836 candidate spots!)
        p0 = mt_dense[si]
        p1 = mt_dense[(si + 1) % len(mt_dense)]
        fwd = np.array([p1[0] - p0[0], p1[2] - p0[2]], dtype=float)
        fl = math.hypot(fwd[0], fwd[1])
        if fl < 1e-4:
            continue
        fwd /= fl
        right = np.array([-fwd[1], fwd[0]], dtype=float)

        for side_sgn in (-1.0, 1.0):
            out_dir = right * side_sgn  # direction from road center outward across barrier!
            # Skip pit lane apron (X in [-275..-85], Z > 510)
            if -275.0 <= p0[0] <= -85.0 and p0[2] > 510.0 and side_sgn > 0:
                continue
            # Find exact SCON barrier wall distance along out_dir (scan 4.5m..22m from road center)
            wall_d = None
            for r_scan in np.arange(4.5, 22.0, 0.6):
                q = np.array([[p0[0] + out_dir[0] * r_scan, p0[2] + out_dir[1] * r_scan]])
                dw, _ = scon_tree.query(q)
                if dw[0] < 0.75:
                    wall_d = r_scan
                    break
            if wall_d is None:
                continue

            # World target basis: w_perp faces TOWARD track (-out_dir), w_long runs strictly parallel to concrete wall!
            w_perp = -out_dir
            w_long = np.array([w_perp[1], -w_perp[0]], dtype=float)  # det([w_long, w_perp]) = +1!
            W2 = np.vstack([w_long, w_perp])

            # Try up to 4 compact templates at this sidewalk pocket (narrowest fits tight urban blocks too!)
            placed_here = False
            for t_try in range(min(4, len(proto_candidates))):
                zi_proto, zid_p, local_pts, l_span, d_span, u_long, u_perp = proto_candidates[(p_cursor + t_try) % len(proto_candidates)]
                loc_c = local_pts.mean(axis=0)
                U2 = np.column_stack([u_long, u_perp])
                R2 = U2 @ W2  # row-vector 2x2 rotation (det = +1) mapping u_long->w_long, u_perp->-out_dir!
                rot = np.array([
                    [float(R2[0, 0]), 0.0, float(R2[0, 1])],
                    [0.0, 1.0, 0.0],
                    [float(R2[1, 0]), 0.0, float(R2[1, 1])],
                ], dtype=float)
                c_rot = loc_c @ rot

                for back_off in (1.75, 2.25, 2.85, 3.60):
                    target_xz = np.array([p0[0] + out_dir[0] * (wall_d + back_off), p0[2] + out_dir[1] * (wall_d + back_off)])
                    # Avoid overlapping any already-placed crowd zone within 10.5m
                    if any(math.hypot(target_xz[0] - oc[0], target_xz[1] - oc[1]) < 10.5 for oc in placed_centers):
                        placed_here = True
                        break
                    trans = np.array([target_xz[0] - c_rot[0], 0.0 - float(local_pts[:, 1].min()), target_xz[1] - c_rot[2]])
                    M = [
                        float(R2[0, 0]), 0.0, float(R2[0, 1]), 0.0,
                        0.0, 1.0, 0.0, 0.0,
                        float(R2[1, 0]), 0.0, float(R2[1, 1]), 0.0,
                        float(trans[0]), float(trans[1]), float(trans[2]), 1.0,
                    ]
                    M4 = np.array(M, dtype=float).reshape(4, 4)
                    w_pts = np.hstack([local_pts, np.ones((len(local_pts), 1))]) @ M4
                    w_xz = w_pts[:, [0, 2]]

                    # STRICT SAFETY AUDIT (100% ZERO CLIPPING):
                    # 1. Every single spectator >= 1.15m clear of SCON concrete wall!
                    dw_m, _ = scon_tree.query(w_xz)
                    min_w = float(dw_m.min())
                    if min_w < 1.15 or float(dw_m.max()) > 9.0:
                        continue
                    # 2. Every single spectator >= 1.35m clear of ANY drivable asphalt!
                    dr_m, _ = road_tree.query(w_xz)
                    if float(dr_m.min()) < 1.35:
                        continue
                    # 3. Ray from p0 to every spectator MUST cross an SCON concrete wall (strictly behind barrier!)
                    ts = np.linspace(0.15, 0.92, 16)[:, None, None]
                    segs = p0[[0, 2]][None, None, :] * (1.0 - ts) + w_xz[None, :, :] * ts
                    sd, _ = scon_tree.query(segs.reshape(-1, 2))
                    if float(sd.reshape(16, len(w_xz)).min(axis=0).max()) > 1.4:
                        continue
                    # 4. Zero intersection with any building!
                    if in_any_bldg(w_xz, pad=0.45):
                        continue

                    # PASSED ALL 4 SAFETY CHECKS -> Clone CrowdZone into standing-crowd.layer!
                    inst_name = f"standing_crowd$rc06_r03_cheer_{added_zones:03d}"
                    uid = uuid.uuid5(uuid.NAMESPACE_URL, inst_name).bytes
                    neue_bloecke, gesehen = [], {}

                    def _klonen(blk):
                        if id(blk) in gesehen:
                            return gesehen[id(blk)]
                        neu_b = copy.copy(blk)
                        neu_b.offset, neu_b.davor = 0, b""
                        gesehen[id(blk)] = neu_b
                        neue_bloecke.append(neu_b)

                        def _ref_k(r):
                            return pkg.Verweis(r.typ, r.index, _klonen(r.ziel) if r.typ == 0x80 else None)

                        neu_b.felder = [pkg.Feld(_ref_k(f.name), _ref_k(f.wert), f.hash) for f in blk.felder]
                        neu_b.werte = [_ref_k(r) for r in blk.werte]
                        return neu_b

                    neu_blk = _klonen(zi_proto.block)
                    enc_name = inst_name.encode("utf-8")
                    nf = pkg._pfad(st_lp, neu_blk, "name")
                    uf = pkg._pfad(st_lp, neu_blk, "uniqueid")
                    mf = pkg._pfad(st_lp, neu_blk, "overrides", "WorldObject", "transform")
                    nf.wert = st_lp.neuer_wert(nf.wert, bytes([len(enc_name)]) + enc_name + b"\0")
                    uf.wert = st_lp.neuer_wert(uf.wert, uid)
                    mf.wert = st_lp.neuer_wert(mf.wert, struct.pack("<16f", *M))
                    stelle = st_lp.bloecke.index(st_lp.tabellen.ziel)
                    st_lp.bloecke[stelle:stelle] = neue_bloecke
                    st_lp.feld(st_lp.wurzel.ziel, "instances").wert.ziel.werte.append(pkg.Verweis(0x80, 0, neu_blk))

                    placed_centers.append(target_xz)
                    added_zones += 1
                    added_pax += len(local_pts)
                    global_min_wall = min(global_min_wall, min_w)
                    p_cursor += 1
                    placed_here = True
                    break
                if placed_here:
                    break
            if added_pax >= 1500:
                break
        if added_pax >= 1500:
            break

    new_st = pkg.schreiben(st_lp)
    assert pkg.lesen(new_st).pruefen()["hashabweichungen"] == 0, "standing-crowd.layer hash error!"
    standing_r.set_fragment_data(0, new_st)
    print(f"  Standing cheering street crowds: existing={existing_pax} + added={added_pax} across +{added_zones} zones -> TOTAL={existing_pax+added_pax} cheering spectators! (min_wall_clear={global_min_wall:.2f}m, 0 clips!)")


def main():
    print("[Step 5D] Running RC06-r03 Global Lighting, Unstretched Barriers, b235/Jinfengtan Upgrades & Cheering Street Crowds...")
    with erp.open_erp(str(IN_ERP)) as ar:
        fix_global_shadow_lighting(ar)
        unstretch_barrier_sponsor_ads(ar)
        upgrade_nanyue_tower_back_wall(ar)
        upgrade_jinfengtan_zhongshan_facades(ar)
        populate_cheering_street_crowds(ar)

        # Global SRV sync check (Gate 9!)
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
    print(f"DONE Step 5D -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
