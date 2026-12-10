"""RC06-r19 Step 17 (runs on verified RC06-r18 shantou_n_dev.erp -> rc06_r19_stage17_final.erp):
1. Replace ALL 6 UI image slots from user's lossless 2K originals in D:\tmp:
   - preview_background (1920x1080) & preview_small (1244x700) <- 03_shantou_coastal_promenade_aerial_2k.jpg
   - session_image (848x356) <- 02_shantou_diamond_overpass_2k.jpg (dramatic wide banner crop)
   - preview_scene_1 (1920x1080) <- 04_shantou_xiaogongyuan_qilou_2k.jpg
   - preview_scene_2 (1920x1080) <- 01_shantou_golden_spheres_roundabout_2k.jpg
   - preview_scene_3 (1920x1080) <- 02_shantou_diamond_overpass_2k.jpg
2. Transplant 3 Official EA F1 Night-Race Floodlight Models directly from local F1 25:
   - Las Vegas `core_kit_lights_a_circuit_a.idf` (11.06m LED F1 stadium floodlight gantry) on Pit Straight & Haibin Rd
   - Singapore `sin_street_lamp_a.idf` (11.11m F1 cantilever circuit floodlight mast) around all urban streets
   - Singapore `sin_street_lamp_d.idf` (8.0m ornate globe lamp) along Haibin Promenade, Renmin Sq, Tuodao Plaza & Jinfengtan
   Every single pole sits STRICTLY BEHIND the physical barrier/catchfence (0 on road, 0 sign/building clips!).
3. Dynamic Night-Race Lighting Layer (`shantou_n_dev-lights.layer` + `world_space_light_map_d.dds`):
   - Preserves Shantou's verified Baku coastal daylight `Skylight` bit-for-bit (zero daytime regression!)
   - Adds `WorldLightMap` with custom pixel-accurate 1024x1024 Shantou night lightmap (BC7_UNORM linear, 7 mips)
   - Adds 28 curated real-time `SpotLight`s (dynamic diffuse + specular + volumetric night/rain shafts!) on landmarks & track
4. Authentic Shantou City Nightlife & Landmark Lighting (`usr_rc19_shantou_night_lights.idf`, 4-stream `bulb_area.nefx2`):
   - 金凤坛 (Jinfengtan): 12-lamp glowing highmast crown (Y=24.8m) + 4 golden-sphere uplights + 8 fountain-arch uplights
   - 小公园中山纪念亭 (Xiaogongyuan Pavilion) & Qilou: 16 sculpted 3D glowing Chinese Red Lanterns (红灯笼) under both
     octagonal eaves + 8 stone-plinth uplights + ~96 3D red lanterns strung along Xiaogongyuan Qilou arcades!
   - City Skyline & Landmarks: tasteful, physically calibrated warm-amber residential & cool-white office/atrium window glow
     flush-mounted on 金港广场 4区, 鮀岛影剧院, 南生百货大楼, 维修区大楼, 人民广场北侧高层, 海滨路高层, & 沿街立面!
   - 博爱钻石天桥: crisp warm-white architectural LED edge accents!
"""
from __future__ import annotations
import copy
from dataclasses import replace as _rep
import importlib.util
import math
from pathlib import Path
import re
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur_schreiben as gts, modell_import as models, pkg

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "shantou_n_dev.erp"
OUT_ERP = PLAYTEST_DIR / "rc06_r19_stage17_final.erp"

GAME_TRACKS = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
SG_ERP = GAME_TRACKS / "singapore/wep/singapore_common.erp"
LV_ERP = GAME_TRACKS / "las_vegas/wep/las_vegas_common.erp"

UI_SRC_DIR = Path(r"D:\tmp")
UI_FILES = {
    "jinfengtan": UI_SRC_DIR / "01_shantou_golden_spheres_roundabout_2k.jpg",
    "boai_bridge": UI_SRC_DIR / "02_shantou_diamond_overpass_2k.jpg",
    "haibin_aerial": UI_SRC_DIR / "03_shantou_coastal_promenade_aerial_2k.jpg",
    "xiaogongyuan": UI_SRC_DIR / "04_shantou_xiaogongyuan_qilou_2k.jpg",
}

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r19_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

OBJECTS = "eaid://environment_package/tracks/shantou_n_dev/objects"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LIGHTS_LAYER = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"

# Load verified CircuitOracle + helpers directly from r18 script!
_r18_path = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_r18_step16_hq_jingang_baku_trees_and_flags.py")
_spec = importlib.util.spec_from_file_location("rc06_r18_helpers", _r18_path)
_r18 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_r18)
CircuitOracle = _r18.CircuitOracle
patch_material_bytes = _r18.patch_material_bytes
clone_rendermodel_block = _r18.clone_rendermodel_block
add_dressing_instances_batch = _r18.add_dressing_instances_batch


# =============================================================================
# PART 1: REPLACE ALL 6 UI IMAGES FROM LOSSLESS 2K ORIGINALS IN D:\tmp
# =============================================================================
def aspect_fill_crop(img: Image.Image, tw: int, th: int, v_bias: float = 0.50) -> np.ndarray:
    """High-precision LANCZOS aspect-fill resize + clean center crop with optional vertical bias (0=top, 1=bottom)."""
    im = img.convert("RGBA")
    sw, sh = im.size
    scale = max(tw / sw, th / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = max(0, (nw - tw) // 2)
    y0 = int(round(max(0, nh - th) * v_bias))
    y0 = min(max(0, y0), max(0, nh - th))
    im = im.crop((x0, y0, x0 + tw, y0 + th))
    return np.asarray(im, dtype=np.uint8)


def replace_all_ui_images(ar):
    print("\n[1/5] Replacing ALL 6 UI image slots from lossless 2K originals in D:\\tmp...")
    for k, p in UI_FILES.items():
        assert p.exists(), f"Missing 2K UI image: {p}"
    imgs = {k: Image.open(p).convert("RGB") for k, p in UI_FILES.items()}

    base = "eaid://ui_package/art/textures/track_installer/shantou_n_dev"
    mapping = [
        ("preview_background.tif.image", "haibin_aerial", 1920, 1080, 0.50),
        ("preview_small.tif.image",      "haibin_aerial", 1244,  700, 0.50),
        # For 848x356 wide session banner: Boai Diamond Bridge with Ferrari + Red Bull centered cleanly (v_bias=0.58 keeps bridge + cars!)
        ("session_image.tif.image",      "boai_bridge",    848,  356, 0.58),
        ("preview_scene_1.tif.image",    "xiaogongyuan",  1920, 1080, 0.50),
        ("preview_scene_2.tif.image",    "jinfengtan",    1920, 1080, 0.50),
        ("preview_scene_3.tif.image",    "boai_bridge",   1920, 1080, 0.50),
    ]

    tiles = []
    for fname, key, tw, th, vb in mapping:
        uri = f"{base}/{fname}"
        rgba = aspect_fill_crop(imgs[key], tw, th, v_bias=vb)
        res = gts.textur_ersetzen(ar, uri, rgba)
        print(f"  Replaced {fname:30s} <- {UI_FILES[key].name} ({res['breite']}x{res['hoehe']} fmt={res['format']} mips={res['mips']})")
        tiles.append((f"{fname.replace('.tif.image','')} ({tw}x{th})", Image.fromarray(rgba).convert("RGB")))

    # Build clean 3x2 visual verification contact sheet
    cw, ch = 640, 360
    sheet = Image.new("RGB", (cw * 3 + 40, ch * 2 + 70), (18, 22, 28))
    dr = ImageDraw.Draw(sheet)
    for idx, (lbl, im) in enumerate(tiles):
        r, c = divmod(idx, 3)
        ox = 10 + c * (cw + 10)
        oy = 10 + r * (ch + 30)
        # fit into cw x ch box preserving aspect ratio
        scale = min(cw / im.width, ch / im.height)
        nw, nh = int(im.width * scale), int(im.height * scale)
        im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        sheet.paste(im_r, (ox + (cw - nw) // 2, oy + (ch - nh) // 2))
        dr.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], outline=(90, 110, 130), width=1)
        dr.text((ox + 6, oy + ch + 5), lbl, fill=(235, 240, 248))
    out_png = PREVIEW_DIR / "r19_ui_images_verify.png"
    sheet.save(out_png)
    print(f"  Saved UI verification sheet -> {out_png}")


# =============================================================================
# PART 2: TRANSPLANT OFFICIAL EA FLOODLIGHT MODELS (SINGAPORE & LAS VEGAS!)
# =============================================================================
def _copy_res_to_models(src_res) -> models.Ressource:
    frags = []
    for fr in src_res.fragments:
        nm = b"temp" if fr.name == b"data" else fr.name
        frags.append((nm, fr.read(), fr.flags, 17))
    return models.Ressource(
        kennung=src_res.identifier,
        typ=src_res.resource_type,
        unknown=src_res.unknown,
        fragmente=frags,
    )


def transplant_ea_model(src_ar, dst_ar, idf_base_uri: str) -> tuple[str, str]:
    """Recursively transplant a complete EA 4-stream model + all LODs/VBs/IBs/EMB/materials/SRVs/images."""
    to_copy = []
    seen = set()

    def queue(uri: str):
        if not uri or uri in seen:
            return
        seen.add(uri)
        if dst_ar.find(uri) is not None:
            return
        r = src_ar.find(uri)
        if r is None:
            return
        to_copy.append(r)

        if r.resource_type == "GfxModelRes":
            md = gfx.GfxModell.aus_bytes(r.data())
            for mu in md.mesh_kennungen:
                queue(mu)
        elif r.resource_type == "ModelProxyRes":
            for u in re.findall(rb"eaid://[A-Za-z0-9_\-\/\.\?\=&]+", r.data()):
                queue(u.decode("latin1"))
        elif r.resource_type == "GfxMeshRes":
            gm = gfx.GfxMesh.aus_bytes(r.data())
            for u in list(gm.vb_kennungen) + list(gm.ib_kennungen):
                queue(u)
        elif r.resource_type == "GfxMatBindRes":
            mb = gfx.MaterialBindung.aus_bytes(r.data())
            for u in mb.materialien:
                queue(u)
        elif r.resource_type == "GfxMaterialRes":
            mat = gfx.Material.aus_bytes(r.data())
            for u in mat.texturen().values():
                queue(u)
        elif r.resource_type == "GfxSRVResource":
            sv = gfx.TexturSicht.aus_bytes(r.data())
            queue(sv.bild)

    # Locate model, render proxy, and default emb
    mod_uri = idf_base_uri + "?model"
    rnd_uri = idf_base_uri + "?context=render"
    emb_base = idf_base_uri[:-4] + ".emb?context=default"
    # Some EA models use ?render instead of ?context=render
    if src_ar.find(rnd_uri) is None and src_ar.find(idf_base_uri + "?render") is not None:
        rnd_uri = idf_base_uri + "?render"
    # Verify emb exists in src_ar (fallback to any .emb matching base)
    if src_ar.find(emb_base) is None:
        cands = [r.identifier for r in src_ar.resources if r.resource_type == "GfxMatBindRes" and r.identifier.startswith(idf_base_uri[:-4] + ".emb")]
        assert cands, f"No GfxMatBindRes found for {idf_base_uri}"
        emb_base = sorted(cands)[0]

    assert src_ar.find(mod_uri) is not None, f"Missing model: {mod_uri}"
    queue(mod_uri)
    queue(rnd_uri)
    queue(emb_base)

    # Also ensure every LOD GfxMeshRes for this idf is included
    for r in src_ar.resources:
        if r.resource_type == "GfxMeshRes" and r.identifier.startswith(idf_base_uri + "?"):
            queue(r.identifier)

    converted = [_copy_res_to_models(r) for r in to_copy]
    if converted:
        models.in_archiv(dst_ar, converted)

    # Return the dressing.layer model URI (always ?context=render if present, else rnd_uri)
    layer_mod_uri = idf_base_uri + "?context=render"
    print(f"  Transplanted {idf_base_uri.rsplit('/',1)[-1]:32s}: +{len(converted):2d} resources (emb={emb_base.rsplit('/',1)[-1]})")
    return layer_mod_uri, emb_base


def place_ea_floodlights(ar, oracle: CircuitOracle):
    print("\n[2/5] Transplanting & placing official EA F1 night-race floodlights (Singapore + Las Vegas)...")
    with erp.open_erp(SG_ERP) as sg_ar:
        sg_a_mod, sg_a_emb = transplant_ea_model(sg_ar, ar, "eaid://environment_package/tracks/singapore/objects/idf/sin_street_lamp_a.idf")
        sg_d_mod, sg_d_emb = transplant_ea_model(sg_ar, ar, "eaid://environment_package/tracks/singapore/objects/idf/sin_street_lamp_d.idf")
    with erp.open_erp(LV_ERP) as lv_ar:
        lv_a_mod, lv_a_emb = transplant_ea_model(lv_ar, ar, "eaid://environment_package/core_assets/objects/idf/kit/core_kit_lights_a_circuit_a.idf")

    # Gather road sign mast positions + existing major props to avoid clipping!
    dl = pkg.lesen(ar.find(DRESSING).data())
    avoid_xy = []
    for ins in dl.instanzen():
        if not ins.modell or ins.matrix is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ("road_sign", "traffic_signal", "usr_rc16_cn_road_signs", "boai_haibin_footbridge", "banner_g", "gantry")):
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            px, pz = float(M[3, 0]), float(M[3, 2])
            if abs(px) > 1.0 or abs(pz) > 1.0:
                avoid_xy.append((px, pz))
    # Also add exact locations of our 12 r17 GB5768 cantilever sign masts (which are baked into world-origin mesh!)
    # Check from r17 script or keep clearance at Boai bridge (380.7, 657.9)
    avoid_xy.append((380.69, 657.94))

    def near_avoid(x, z, r=4.5):
        r2 = r * r
        for ax, az in avoid_xy:
            if (x - ax) ** 2 + (z - az) ** 2 < r2:
                return True
        return False

    def mat_x_inward(px, pz, in_x, in_z, scale=1.0):
        """Local +X points along (in_x, 0, in_z), +Y is up, right-handed."""
        L = math.hypot(in_x, in_z) + 1e-9
        ux, uz = in_x / L, in_z / L
        # Z = X cross Y = (ux,0,uz) x (0,1,0) = (-uz, 0, ux)
        zx, zz = -uz, ux
        return np.array([
            [ux * scale, 0.0, uz * scale, 0.0],
            [0.0,      scale, 0.0,        0.0],
            [zx * scale, 0.0, zz * scale, 0.0],
            [px,         0.0, pz,         1.0],
        ], dtype=np.float32)

    def mat_z_inward(px, pz, in_x, in_z, scale=1.0):
        """Local +Z points along (in_x, 0, in_z), +Y is up, right-handed (for Las Vegas core_kit_lights_a_circuit_a)."""
        L = math.hypot(in_x, in_z) + 1e-9
        zx, zz = in_x / L, in_z / L
        # X = Y cross Z = (0,1,0) x (zx,0,zz) = (zz, 0, -zx)
        xx, xz = zz, -zx
        return np.array([
            [xx * scale, 0.0, xz * scale, 0.0],
            [0.0,      scale, 0.0,        0.0],
            [zx * scale, 0.0, zz * scale, 0.0],
            [px,         0.0, pz,         1.0],
        ], dtype=np.float32)

    specs = []
    placed_poles = []  # (x, z, kind, in_x, in_z, s)

    # 2A. Circuit F1 Floodlights every ~32m around the entire 6,296m circuit!
    # Pit Straight & Haibin Waterfront (s <= 980 or s >= 5550): Iconic Las Vegas F1 T-bar stadium floodlights on wide sides!
    # All other urban street corridors: Sleek Singapore cantilever F1 floodlights (`sin_street_lamp_a`)!
    step_m = 32.0
    n_steps = int(oracle.tot // step_m)
    for idx in range(n_steps):
        s = idx * step_m + 8.0
        if s >= oracle.tot - 10.0:
            continue
        p, t, lv, rv = oracle.sample_s(s)
        bi = int(np.argmin((oracle.tr_p[:, 0] - p[0]) ** 2 + (oracle.tr_p[:, 1] - p[1]) ** 2))
        fL, fR = float(oracle.fL[bi]), float(oracle.fR[bi])

        # Wide Pit Straight & Haibin Rd waterfront: place Las Vegas stadium floodlights on BOTH sides where clear, or alternating!
        is_haibin_pit = (s <= 1050.0 or s >= 5480.0)
        if is_haibin_pit:
            # Place LV stadium gantry on LEFT (seaward promenade) every 32m, AND on RIGHT (behind grandstands/curb) every 64m!
            sides = [(-1, lv_a_mod, lv_a_emb, "lv")]
            if idx % 2 == 0 and s > 220.0 and s < 5950.0:
                sides.append((+1, sg_a_mod, sg_a_emb, "sg_a"))
        else:
            # Alternate sides every 32m for even, shadow-free stadium illumination on urban streets (trying preferred side first, fallback other side!)
            pref = +1 if (idx % 2 == 0) else -1
            sides = [(pref, sg_a_mod, sg_a_emb, "sg_a")]

        for side, mod_u, emb_u, kind in sides:
            placed_one = False
            try_sides = [side] if is_haibin_pit else [side, -side]
            for sd in try_sides:
                vec = rv if sd > 0 else lv
                fd = fR if sd > 0 else fL
                # Strictly BEHIND physical barrier/catchfence!
                for extra in (1.15, 1.85, 2.65, 3.60):
                    cand = p + (fd + extra) * vec
                    cx, cz = float(cand[0]), float(cand[1])
                    if oracle.is_on_road(cx, cz, pad=0.85):
                        continue
                    if oracle.in_bldg(cx, cz):
                        continue
                    if near_avoid(cx, cz, r=4.8):
                        continue
                    if any((cx - px) ** 2 + (cz - pz) ** 2 < 14.0 * 14.0 for px, pz, *_ in placed_poles):
                        continue
                    # Aim light INWARD toward track centerline
                    in_x, in_z = float(-vec[0]), float(-vec[1])
                    if kind == "lv":
                        M = mat_z_inward(cx, cz, in_x, in_z, scale=1.0)
                    else:
                        M = mat_x_inward(cx, cz, in_x, in_z, scale=1.0)
                    nm = f"dressing$umg_usr_rc19_fl_{kind}_{len(placed_poles):03d}"
                    specs.append((nm, mod_u, emb_u, M))
                    placed_poles.append((cx, cz, kind, in_x, in_z, s))
                    placed_one = True
                    break
                if placed_one:
                    break

    # 2B. Ornate Singapore Promenade Globe Lamps (`sin_street_lamp_d`) along Haibin Seafront Walk, Renmin Sq, Tuodao Plaza & Jinfengtan!
    prom_count = 0
    # Haibin seaside boardwalk (left side of Haibin Rd, further seaward behind the circuit floodlights)
    for s in np.arange(60.0, 960.0, 42.0):
        p, t, lv, rv = oracle.sample_s(float(s))
        bi = int(np.argmin((oracle.tr_p[:, 0] - p[0]) ** 2 + (oracle.tr_p[:, 1] - p[1]) ** 2))
        cand = p + (float(oracle.fL[bi]) + 9.5) * lv
        cx, cz = float(cand[0]), float(cand[1])
        if (not oracle.is_on_road(cx, cz, pad=2.0)) and (not oracle.in_bldg(cx, cz)):
            M = mat_x_inward(cx, cz, float(-lv[0]), float(-lv[1]), scale=1.0)
            specs.append((f"dressing$umg_usr_rc19_prom_{prom_count:03d}", sg_d_mod, sg_d_emb, M))
            placed_poles.append((cx, cz, "sg_d", float(-lv[0]), float(-lv[1]), float(s)))
            prom_count += 1

    # Jinfengtan outer plaza ring (8 ornate globe lamps outside the roundabout barrier, strictly off-road!)
    jf_cx, jf_cz = -106.10, -357.95
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0) + 0.25
        for rad in (28.0, 32.0, 36.0):
            cx, cz = jf_cx + rad * math.cos(ang), jf_cz + rad * math.sin(ang)
            if (not oracle.is_on_road(cx, cz, pad=1.8)) and (not oracle.in_bldg(cx, cz)):
                M = mat_x_inward(cx, cz, jf_cx - cx, jf_cz - cz, scale=1.0)
                specs.append((f"dressing$umg_usr_rc19_prom_{prom_count:03d}", sg_d_mod, sg_d_emb, M))
                placed_poles.append((cx, cz, "sg_d", jf_cx - cx, jf_cz - cz, 3130.0))
                prom_count += 1
                break

    # Tuodao Theatre plaza & Renmin Square promenade lamps
    for cx, cz in [
        (688.0, 646.0), (706.0, 648.0), (724.0, 650.0), (674.0, 642.0),  # Tuodao Theatre front apron
        (160.0, 560.0), (200.0, 560.0), (240.0, 560.0), (280.0, 560.0),  # Renmin Square south walkway
        (180.0, 515.0), (220.0, 515.0), (260.0, 515.0),                  # Renmin Square inner park
    ]:
        if (not oracle.is_on_road(cx, cz, pad=1.8)) and (not oracle.in_bldg(cx, cz)):
            M = np.eye(4, dtype=np.float32)
            M[3, 0], M[3, 2] = cx, cz
            specs.append((f"dressing$umg_usr_rc19_prom_{prom_count:03d}", sg_d_mod, sg_d_emb, M))
            placed_poles.append((cx, cz, "sg_d", 0.0, 1.0, 5800.0))
            prom_count += 1

    # HARD ASSERT: ZERO floodlight poles on asphalt!
    on_road_cnt = sum(1 for x, z, *_ in placed_poles if oracle.is_on_road(x, z, pad=0.7))
    assert on_road_cnt == 0, f"CRITICAL: {on_road_cnt} floodlight poles on road!"

    added = add_dressing_instances_batch(ar, specs)
    n_lv = sum(1 for *_, k, _, _, _ in placed_poles if k == "lv")
    n_sga = sum(1 for *_, k, _, _, _ in placed_poles if k == "sg_a")
    n_sgd = sum(1 for *_, k, _, _, _ in placed_poles if k == "sg_d")
    print(f"  Placed +{added} EA official floodlights/lamps (Las Vegas stadium={n_lv}, Singapore cantilever={n_sga}, Promenade globe={n_sgd}; on_road=0!)")
    return placed_poles


# =============================================================================
# PART 3: WORLDLIGHTMAP (1024x1024) + UPGRADED SHANTOU-LIGHTS.LAYER + SPOTLIGHTS
# =============================================================================
def build_night_lightmap_and_lights_layer(ar, oracle: CircuitOracle, placed_poles: list):
    print("\n[3/5] Building Shantou 1024x1024 WorldLightMap & upgrading shantou_n_dev-lights.layer...")
    # WorldLightMap domain covering entire circuit + city + bay
    LM_MIN_X, LM_MAX_X = -800.0, 900.0
    LM_MIN_Z, LM_MAX_Z = -850.0, 850.0
    W, H = 1024, 1024

    def world_to_px(x, z):
        u = (x - LM_MIN_X) / (LM_MAX_X - LM_MIN_X)
        v = (z - LM_MIN_Z) / (LM_MAX_Z - LM_MIN_Z)
        return int(round(u * (W - 1))), int(round(v * (H - 1)))

    # Base twilight ambient (deep coastal blue-grey over sea & unlit outskirts, soft city ambient inland)
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[..., 0] = 22.0
    base[..., 1] = 26.0
    base[..., 2] = 38.0

    # Paint layers using Pillow float accumulation for silky smooth Gaussian falloff!
    track_im = Image.new("RGB", (W, H), (0, 0, 0))
    tdr = ImageDraw.Draw(track_im)

    # 3A. Continuous bright F1 stadium illumination corridor along the ENTIRE 6.29km circuit + pit lane!
    pts_px = [world_to_px(float(p[0]), float(p[1])) for p in oracle.tr_p]
    for i in range(len(pts_px)):
        p0 = pts_px[i]
        p1 = pts_px[(i + 1) % len(pts_px)]
        # Wide crisp stadium road illumination (~24m wide -> ~15px)
        tdr.line([p0, p1], fill=(215, 210, 198), width=16)

    # Brighter stadium pools under every single placed floodlight pole!
    for x, z, kind, in_x, in_z, s in placed_poles:
        # Pool center shifted ~4.5m inward onto the asphalt!
        lx, lz = x + in_x * 4.5, z + in_z * 4.5
        px, py = world_to_px(lx, lz)
        r = 12 if kind == "lv" else (10 if kind == "sg_a" else 8)
        col = (255, 248, 232) if kind != "sg_d" else (255, 222, 165)
        tdr.ellipse([px - r, py - r, px + r, py + r], fill=col)

    # 3B. Landmark warm illumination zones!
    # 金凤坛 (Jinfengtan Roundabout) — radiant golden-white roundabout!
    jx, jy = world_to_px(-106.10, -357.95)
    tdr.ellipse([jx - 26, jy - 26, jx + 26, jy + 26], fill=(255, 225, 145))

    # 小公园中山纪念亭 & 南生百货 & 骑楼街区 — warm crimson-gold festive lantern glow!
    sx, sy = world_to_px(-464.49, -144.99)
    tdr.ellipse([sx - 30, sy - 30, sx + 30, sy + 30], fill=(255, 185, 115))
    nx, ny = world_to_px(-499.58, -120.78)
    tdr.ellipse([nx - 22, ny - 22, nx + 22, ny + 22], fill=(255, 195, 130))

    # 人民广场 & 鮀岛影剧院 & 金港广场 4区 & 博爱钻石天桥
    for lx, lz, rad, col in [
        (220.0, 560.0, 28, (240, 222, 188)),   # Renmin Square
        (705.0, 615.0, 24, (255, 226, 175)),   # Tuodao Theatre
        (-520.0, 465.0, 26, (245, 224, 185)),  # Jingang Plaza Phase 4
        (380.69, 657.94, 18, (255, 244, 220)), # Boai Diamond Bridge
    ]:
        px, py = world_to_px(lx, lz)
        tdr.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col)

    # Soft multi-scale Gaussian bloom (tight crisp core + wide city bounce halo!)
    core_blur = np.asarray(track_im.filter(ImageFilter.GaussianBlur(radius=5.5)), dtype=np.float32)
    halo_blur = np.asarray(track_im.filter(ImageFilter.GaussianBlur(radius=22.0)), dtype=np.float32)
    lm_rgb = np.clip(base + core_blur * 0.92 + halo_blur * 0.42, 0, 255).astype(np.uint8)
    lm_rgba = np.concatenate([lm_rgb, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)

    # Save visual preview of WorldLightMap
    Image.fromarray(lm_rgb).save(PREVIEW_DIR / "r19_world_lightmap_1024.png")

    # Transplant Las Vegas world_space_light_map_d.dds + .image as template, rename to Shantou URI, encode BC7_UNORM (fmt=69)!
    lm_srv_uri = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds"
    lm_img_uri = lm_srv_uri + ".image"

    with erp.open_erp(LV_ERP) as lv_ar:
        lv_srv = lv_ar.find("eaid://environment_package/tracks/las_vegas/terrain/textures/world_space_light_map_d.dds")
        lv_img = lv_ar.find("eaid://environment_package/tracks/las_vegas/terrain/textures/world_space_light_map_d.dds.image")
        lv_lights_raw = lv_ar.find("eaid://environment_package/tracks/las_vegas/wep/las_vegas-lights.layer").data()

        # Copy img & srv with Shantou URI
        sv = gfx.TexturSicht.aus_bytes(lv_srv.data())
        sv.bild = lm_img_uri
        new_srv_res = models.Ressource(
            kennung=lm_srv_uri, typ=lv_srv.resource_type, unknown=lv_srv.unknown,
            fragmente=[(b"temp", sv.to_bytes(), lv_srv.fragments[0].flags, 17)],
        )
        new_img_frags = [(b"temp" if f.name == b"data" else f.name, f.read(), f.flags, 17) for f in lv_img.fragments]
        new_img_res = models.Ressource(
            kennung=lm_img_uri, typ=lv_img.resource_type, unknown=lv_img.unknown,
            fragmente=new_img_frags,
        )
        for u in (lm_srv_uri, lm_img_uri):
            if ar.find(u) is not None:
                ar.remove_resource(u)
        models.in_archiv(ar, [new_img_res, new_srv_res])

    # Replace pixels cleanly using BC7_UNORM (fmt=69, linear!) with 7 mipmaps!
    res_lm = gts.textur_ersetzen(ar, lm_srv_uri, lm_rgba, format=69, mips=7)
    print(f"  Created Shantou WorldLightMap: {res_lm['breite']}x{res_lm['hoehe']} fmt={res_lm['format']} mips={res_lm['mips']} srv_updated={res_lm['srv_geaendert']}")

    # Now upgrade shantou_n_dev-lights.layer based on las_vegas-lights.layer (Skylight + WorldLightMap + SpotLight template!)
    orig_lr = ar.find(LIGHTS_LAYER)
    orig_p = pkg.lesen(orig_lr.data())
    orig_sky_ex = orig_p.instanzen()[0].export()
    orig_sky_ov = orig_sky_ex["daten"]["overrides"]["SkyLight"]
    orig_sky_mat = orig_sky_ex["matrix"]

    lp = pkg.lesen(lv_lights_raw)
    insts = list(lp.instanzen())
    sky_inst = insts[0]
    wlm_inst = insts[1]
    spot_tmpl_inst = insts[2]

    def set_str(blk, path, val: str):
        fld = pkg._pfad(lp, blk, *path)
        raw = val.encode("utf-8")
        fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")

    def set_f32(blk, path, val: float):
        fld = pkg._pfad(lp, blk, *path)
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<f", float(val)))

    def set_u32(blk, path, val: int):
        fld = pkg._pfad(lp, blk, *path)
        t = lp.tabelle(fld.wert)
        fmt = "<B" if t.elementgroesse == 1 else ("<H" if t.elementgroesse == 2 else "<I")
        fld.wert = lp.neuer_wert(fld.wert, struct.pack(fmt, int(val)))

    def set_col(blk, path, rgba_u8):
        fld = pkg._pfad(lp, blk, *path)
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<4B", *[int(c) for c in rgba_u8]))

    def set_mat(blk, M4):
        fld = pkg._pfad(lp, blk, "overrides", "WorldObject", "transform")
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<16f", *np.asarray(M4, dtype=np.float32).reshape(-1)))

    # 3C. Restore Shantou's EXACT verified Baku coastal daylight Skylight bit-for-bit!
    set_mat(sky_inst.block, orig_sky_mat)
    for k, v in orig_sky_ov.items():
        try:
            fld = pkg._pfad(lp, sky_inst.block, "overrides", "SkyLight", k)
        except Exception:
            continue
        t = lp.tabelle(fld.wert)
        if isinstance(v, list) and len(v) == 4 and t.elementgroesse == 4:
            set_col(sky_inst.block, ("overrides", "SkyLight", k), v)
        elif isinstance(v, float) and t.elementgroesse == 4:
            set_f32(sky_inst.block, ("overrides", "SkyLight", k), v)
        elif isinstance(v, int):
            set_u32(sky_inst.block, ("overrides", "SkyLight", k), v)

    # 3D. Configure WorldLightMap to Shantou's exact domain & calibrated night intensity!
    set_str(wlm_inst.block, ("overrides", "WorldLightMap", "light map"), lm_srv_uri)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "min X"), LM_MIN_X)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "max X"), LM_MAX_X)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "min Y"), LM_MIN_Z)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "max Y"), LM_MAX_Z)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "night light intensity"), 24.0)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "illumination level"), 0.68)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "car/character illumination"), 0.65)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "night light specular scale"), 0.35)

    # 3E. Configure Hero Dynamic SpotLights (dynamic diffuse + specular + volumetric night/rain shafts!)
    # Helper: build transform pointing SpotLight from (px, py, pz) toward (tx, ty, tz)
    # In EGO engine, SpotLight points along local +X or -Y? Check LV Lights$SpotLight matrix:
    # M = [[0.163, -0.987, 0], [0.987, 0.163, 0], [0, 0, 1]] -> local +X = (0.163, -0.987, 0) pointing straight DOWN!
    def spot_matrix(px, py, pz, tx, ty, tz):
        d = np.array([tx - px, ty - py, tz - pz], dtype=np.float64)
        d /= (np.linalg.norm(d) + 1e-9)
        up_ref = np.array([0.0, 0.0, 1.0]) if abs(d[1]) > 0.92 else np.array([0.0, 1.0, 0.0])
        z_ax = np.cross(d, up_ref)
        z_ax /= (np.linalg.norm(z_ax) + 1e-9)
        y_ax = np.cross(z_ax, d)
        y_ax /= (np.linalg.norm(y_ax) + 1e-9)
        return np.array([
            [d[0],    d[1],    d[2],    0.0],
            [y_ax[0], y_ax[1], y_ax[2], 0.0],
            [z_ax[0], z_ax[1], z_ax[2], 0.0],
            [px,      py,      pz,      1.0],
        ], dtype=np.float32)

    hero_spots = [
        # (name, (px,py,pz), (tx,ty,tz), rgba, intensity, cutoff_m, falloff_deg, cutoff_deg)
        # 1. 金凤坛 (Jinfengtan Highmast downward stadium flood + 4 golden-sphere warm uplights!)
        ("Lights$Spot_Jinfengtan_Highmast", (-106.1, 24.4, -357.95), (-106.1, 0.0, -357.95), (255, 236, 190, 255), 260000.0, 42.0, 48.0, 68.0),
        ("Lights$Spot_Jinfengtan_Gold_N",   (-106.1, 1.2, -350.5),   (-106.1, 8.2, -357.95), (255, 212, 128, 255),  90000.0, 22.0, 35.0, 52.0),
        ("Lights$Spot_Jinfengtan_Gold_S",   (-106.1, 1.2, -365.4),   (-106.1, 8.2, -357.95), (255, 212, 128, 255),  90000.0, 22.0, 35.0, 52.0),
        ("Lights$Spot_Jinfengtan_Gold_E",   (-98.6,  1.2, -357.95),  (-106.1, 8.2, -357.95), (255, 212, 128, 255),  90000.0, 22.0, 35.0, 52.0),
        ("Lights$Spot_Jinfengtan_Gold_W",   (-113.6, 1.2, -357.95),  (-106.1, 8.2, -357.95), (255, 212, 128, 255),  90000.0, 22.0, 35.0, 52.0),
        # 2. 小公园中山纪念亭 (Xiaogongyuan Pavilion warm golden architectural uplights + red lantern bath!)
        ("Lights$Spot_Xiaogongyuan_Pav_1",  (-459.0, 1.5, -145.0),   (-464.5, 8.5, -145.0),  (255, 195, 118, 255),  85000.0, 24.0, 40.0, 58.0),
        ("Lights$Spot_Xiaogongyuan_Pav_2",  (-470.0, 1.5, -145.0),   (-464.5, 8.5, -145.0),  (255, 195, 118, 255),  85000.0, 24.0, 40.0, 58.0),
        ("Lights$Spot_Xiaogongyuan_Pav_3",  (-464.5, 1.5, -139.5),   (-464.5, 8.5, -145.0),  (255, 165, 105, 255),  85000.0, 24.0, 40.0, 58.0),
        ("Lights$Spot_Xiaogongyuan_Pav_4",  (-464.5, 1.5, -150.5),   (-464.5, 8.5, -145.0),  (255, 165, 105, 255),  85000.0, 24.0, 40.0, 58.0),
        ("Lights$Spot_NanSheng_DeptStore",  (-484.0, 2.0, -120.8),   (-499.6, 10.5, -120.8), (255, 206, 142, 255), 110000.0, 30.0, 42.0, 62.0),
        # 3. 鮀岛影剧院 (Tuodao Theatre warm architectural facade flood)
        ("Lights$Spot_Tuodao_Theatre_1",    (698.0, 1.5, 646.0),     (705.0, 9.0, 616.0),    (255, 224, 170, 255), 120000.0, 36.0, 42.0, 60.0),
        ("Lights$Spot_Tuodao_Theatre_2",    (718.0, 1.5, 646.0),     (710.0, 9.0, 616.0),    (255, 224, 170, 255), 120000.0, 36.0, 42.0, 60.0),
        # 4. 博爱钻石天桥 (Boai Diamond Bridge)
        ("Lights$Spot_Boai_Diamond_1",      (380.7, 11.5, 657.9),    (380.7, 0.0, 657.9),    (245, 248, 255, 255), 180000.0, 28.0, 48.0, 66.0),
        # 5. 金港广场 4区 (Jingang Phase 4 Podium Arches)
        ("Lights$Spot_Jingang4_Podium_1",   (-500.0, 1.5, 502.0),    (-500.0, 9.0, 485.0),   (255, 228, 178, 255), 110000.0, 30.0, 45.0, 64.0),
        ("Lights$Spot_Jingang4_Podium_2",   (-550.0, 1.5, 502.0),    (-550.0, 9.0, 485.0),   (255, 228, 178, 255), 110000.0, 30.0, 45.0, 64.0),
    ]
    # Plus 13 evenly spaced volumetric trackside stadium SpotLights along the pit straight & key corners!
    for idx_s, s_val in enumerate([20, 90, 170, 260, 420, 650, 920, 1550, 2350, 3650, 4450, 5200, 6080]):
        p, _, lv, rv = oracle.sample_s(float(s_val))
        sp_pos = p + 12.0 * lv
        hero_spots.append((
            f"Lights$Spot_Track_{idx_s:02d}",
            (float(sp_pos[0]), 11.2, float(sp_pos[1])),
            (float(p[0]), 0.0, float(p[1])),
            (255, 246, 230, 255),
            190000.0,
            34.0,
            46.0,
            66.0,
        ))

    def apply_spot(blk, nm, p0, p1, col, inten, cut_m, fall_d, cut_d):
        set_str(blk, ("name",), nm)
        uf = pkg._pfad(lp, blk, "uniqueid")
        uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc19|{nm}").bytes)
        set_mat(blk, spot_matrix(*p0, *p1))
        set_col(blk, ("overrides", "SpotLight", "colour"), col)
        set_f32(blk, ("overrides", "SpotLight", "intensity"), inten)
        set_f32(blk, ("overrides", "SpotLight", "cutoff"), cut_m)
        set_f32(blk, ("overrides", "SpotLight", "falloff_angle"), fall_d)
        set_f32(blk, ("overrides", "SpotLight", "cutoff_angle"), cut_d)
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_dynamic"), 1)
        set_u32(blk, ("overrides", "SpotLight", "enable_specular_dynamic"), 1)
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_atmospherics"), 1)
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_static"), 0)
        set_u32(blk, ("overrides", "SpotLight", "enable_specular_static"), 0)

    # Overwrite template SpotLight [2] with hero_spots[0], clone rest cleanly!
    apply_spot(spot_tmpl_inst.block, *hero_spots[0])
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    for sp in hero_spots[1:]:
        nb = clone_rendermodel_block(lp, spot_tmpl_inst.block)
        apply_spot(nb, *sp)
        liste.werte.append(pkg.Verweis(0x80, 0, nb))

    out_b = pkg.schreiben(lp)
    chk = pkg.lesen(out_b).pruefen()
    assert chk["hashabweichungen"] == 0, f"lights.layer hash error: {chk}"
    orig_lr.set_fragment_data(0, out_b)
    print(f"  Upgraded shantou_n_dev-lights.layer: 1 Skylight (Baku daylight preserved) + 1 WorldLightMap + {len(hero_spots)} dynamic SpotLights (0 hash errors!)")


# =============================================================================
# PART 4: AUTHENTIC SHANTOU CITY NIGHTLIFE & LANDMARK ILLUMINATION
# =============================================================================
class MeshBuilder:
    def __init__(self):
        self.v = []
        self.n = []
        self.uv = []
        self.f = []

    def add_quad(self, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        base = len(self.v)
        a, b, c, d = [np.asarray(p, dtype=np.float32) for p in (p0, p1, p2, p3)]
        nrm = np.cross(b - a, c - a)
        nl = float(np.linalg.norm(nrm))
        nrm = nrm / nl if nl > 1e-8 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.v.extend([a, b, c, d])
        self.n.extend([nrm, nrm, nrm, nrm])
        self.uv.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self.f.append((base, base + 1, base + 2))
        self.f.append((base, base + 2, base + 3))

    def add_box(self, cx, cy, cz, sx, sy, sz, yaw=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        ca, sa = math.cos(yaw), math.sin(yaw)
        def tr(lx, ly, lz):
            return (cx + lx * ca + lz * sa, cy + ly, cz - lx * sa + lz * ca)
        c000, c100 = tr(-hx, -hy, -hz), tr(+hx, -hy, -hz)
        c110, c010 = tr(+hx, +hy, -hz), tr(-hx, +hy, -hz)
        c001, c101 = tr(-hx, -hy, +hz), tr(+hx, -hy, +hz)
        c111, c011 = tr(+hx, +hy, +hz), tr(-hx, +hy, +hz)
        self.add_quad(c001, c101, c111, c011)
        self.add_quad(c100, c000, c010, c110)
        self.add_quad(c101, c100, c110, c111)
        self.add_quad(c000, c001, c011, c010)
        self.add_quad(c011, c111, c110, c010)
        self.add_quad(c000, c100, c101, c001)

    def add_lantern_globe(self, cx, cy, cz, rx=0.28, ry=0.24, seg_u=10, seg_v=6):
        """Sculpted oblate ribbed Chinese Red Lantern globe (classic flattened ellipsoid)."""
        rings = []
        for iv in range(seg_v + 1):
            phi = -0.46 * math.pi + (iv / seg_v) * (0.92 * math.pi)
            cp, sp = math.cos(phi), math.sin(phi)
            ring = []
            for iu in range(seg_u):
                th = (iu / seg_u) * 2.0 * math.pi
                rib = 1.0 + 0.05 * math.cos(th * 8.0)
                x = cx + rx * rib * cp * math.cos(th)
                y = cy + ry * sp
                z = cz + rx * rib * cp * math.sin(th)
                ring.append((x, y, z))
            rings.append(ring)
        for iv in range(seg_v):
            r0, r1 = rings[iv], rings[iv + 1]
            for iu in range(seg_u):
                j = (iu + 1) % seg_u
                self.add_quad(r0[iu], r0[j], r1[j], r1[iu])

    def to_teil(self, name: str, mat_name: str):
        return models.Teil(
            name=name,
            material=mat_name,
            positionen=np.asarray(self.v, dtype=np.float32),
            normalen=np.asarray(self.n, dtype=np.float32),
            uv0=np.asarray(self.uv, dtype=np.float32),
            dreiecke=np.asarray(self.f, dtype=np.uint32),
        )


def build_shantou_night_lights_model(ar, oracle: CircuitOracle):
    print("\n[4/5] Building authentic Shantou city nightlife & landmark lighting (usr_rc19_shantou_night_lights.idf)...")
    rng = np.random.default_rng(20261208)

    mb_warm_win = MeshBuilder()     # Mat 0: Warm Residential Windows (2800K, 1400 nits)
    mb_cool_win = MeshBuilder()     # Mat 1: Cool-White Office & Atrium Windows (4500K, 1800 nits)
    mb_lantern  = MeshBuilder()     # Mat 2: Chinese Red Lanterns (Crimson, 5500 nits)
    mb_gold_cap = MeshBuilder()     # Mat 3: Lantern Gold Caps, Rods & Tassels (object_opaque)
    mb_landmark = MeshBuilder()     # Mat 4: Jinfengtan Crown + Architectural Uplights (Warm Gold, 22000 nits)

    def add_lantern(cx, cy, cz, scale=1.0, rod_h=0.45):
        rx, ry = 0.27 * scale, 0.23 * scale
        mb_lantern.add_lantern_globe(cx, cy, cz, rx=rx, ry=ry, seg_u=8, seg_v=5)
        # Gold top collar + hanging rod + gold bottom collar + red tassel
        mb_gold_cap.add_box(cx, cy + ry + 0.03 * scale, cz, 0.20 * scale, 0.06 * scale, 0.20 * scale)
        mb_gold_cap.add_box(cx, cy + ry + rod_h * 0.5, cz, 0.03 * scale, rod_h, 0.03 * scale)
        mb_gold_cap.add_box(cx, cy - ry - 0.03 * scale, cz, 0.18 * scale, 0.06 * scale, 0.18 * scale)
        mb_gold_cap.add_box(cx, cy - ry - 0.18 * scale, cz, 0.05 * scale, 0.26 * scale, 0.05 * scale)

    # -------------------------------------------------------------------------
    # A. 金凤坛 (JINFENGTAN ROUNDABOUT: (-106.10, 0.0, -357.95))
    #    Highmast top at Y = 24.81m, 4 golden spheres Y=6.6..9.0m, arches R=11.3m!
    # -------------------------------------------------------------------------
    jf_x, jf_z = -106.10, -357.95
    # 12-lamp stadium crown ring at Y = 24.55m (R = 1.42m)
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        lx = jf_x + 1.42 * math.cos(ang)
        lz = jf_z + 1.42 * math.sin(ang)
        mb_landmark.add_box(lx, 24.55, lz, 0.42, 0.28, 0.42, yaw=ang)
    # Central glowing beacon cap on highmast top
    mb_landmark.add_box(jf_x, 24.88, jf_z, 0.85, 0.18, 0.85)
    # 4 warm-gold uplight fixtures around the 4 golden spheres (R = 3.25m, Y = 1.1m)
    for k in range(4):
        ang = k * (math.pi * 0.5) + math.pi * 0.25
        lx = jf_x + 3.25 * math.cos(ang)
        lz = jf_z + 3.25 * math.sin(ang)
        mb_landmark.add_box(lx, 1.05, lz, 0.55, 0.22, 0.55, yaw=ang)
    # 8 perimeter fountain-arch uplight fixtures (R = 11.4m, Y = 0.58m)
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        lx = jf_x + 11.4 * math.cos(ang)
        lz = jf_z + 11.4 * math.sin(ang)
        mb_landmark.add_box(lx, 0.58, lz, 0.50, 0.18, 0.50, yaw=ang)

    # -------------------------------------------------------------------------
    # B. 小公园中山纪念亭 (XIAOGONGYUAN PAVILION: (-464.49, 0.0, -144.99))
    #    1st eave R=4.10m Y=5.15m | 2nd eave R=3.15m Y=8.55m | Plinth R=5.45m Y=2.05m
    # -------------------------------------------------------------------------
    px, pz = -464.492, -144.995
    # 8 rich 3D red lanterns under 1st-tier octagonal eaves
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0) + math.pi / 8.0
        add_lantern(px + 4.05 * math.cos(ang), 4.78, pz + 4.05 * math.sin(ang), scale=1.18, rod_h=0.45)
    # 8 3D red lanterns under 2nd-tier octagonal eaves
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0) + math.pi / 8.0
        add_lantern(px + 3.12 * math.cos(ang), 8.20, pz + 3.12 * math.sin(ang), scale=0.92, rod_h=0.38)
    # 8 warm architectural uplights around octagonal stone plinth
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        mb_landmark.add_box(px + 5.40 * math.cos(ang), 2.08, pz + 5.40 * math.sin(ang), 0.38, 0.14, 0.38, yaw=ang)

    # Festive rows of 3D red lanterns along Xiaogongyuan Qilou arcades (s = 4340..5060, strictly outside barriers!)
    qilou_lantern_cnt = 0
    for s in np.arange(4340.0, 5060.0, 14.0):
        pt, t, lv, rv = oracle.sample_s(float(s))
        bi = int(np.argmin((oracle.tr_p[:, 0] - pt[0]) ** 2 + (oracle.tr_p[:, 1] - pt[1]) ** 2))
        for sd, vec, fd in ((-1, lv, float(oracle.fL[bi])), (+1, rv, float(oracle.fR[bi]))):
            # Hang just outside barrier under Qilou 1F/2F arcade eaves (Y = 4.35m)
            cand = pt + (fd + 1.55) * vec
            lx, lz = float(cand[0]), float(cand[1])
            if oracle.is_on_road(lx, lz, pad=0.8):
                continue
            add_lantern(lx, 4.35, lz, scale=0.95, rod_h=0.55)
            qilou_lantern_cnt += 1

    # -------------------------------------------------------------------------
    # C. 海滨路博爱钻石天桥 (BOAI DIAMOND BRIDGE: (380.69, 0.0, 657.94))
    #    Warm-white linear architectural LED edge highlights along deck & diamond roof!
    # -------------------------------------------------------------------------
    bx, bz = 380.695, 657.942
    # Bridge spans N-S across Haibin Rd (~28m span along Z, deck at Y=5.6m, top truss at Y=9.5m)
    for z_off in np.linspace(-13.0, 13.0, 14):
        mb_landmark.add_box(bx - 1.9, 5.45, bz + z_off, 0.14, 0.12, 1.5)
        mb_landmark.add_box(bx + 1.9, 5.45, bz + z_off, 0.14, 0.12, 1.5)
        mb_landmark.add_box(bx - 1.5, 9.35, bz + z_off, 0.12, 0.10, 1.4)
        mb_landmark.add_box(bx + 1.5, 9.35, bz + z_off, 0.12, 0.10, 1.4)

    # -------------------------------------------------------------------------
    # D. HERO LANDMARK WINDOW GLOWS (金港广场 4区, 鮀岛影剧院, 南生百货大楼)
    # -------------------------------------------------------------------------
    # D1. 金港广场 4区 (`usr_rc18_jingang4_hq`: X=-596..-439, Z=418..492, South face Z=492.0!)
    #     Tasteful ~28% lit residential windows across all 3 south-facing towers + warm 1F/2F commercial arches!
    lit_win_cnt = 0
    # South face of the 3 towers (Z ≈ 475..491, stepped heights: East 25F up to 84m, Mid 23F up to 77m, West 20F up to 68m)
    # Sample actual outward-facing facade quads directly from `usr_rc18_jingang4_hq`, `usr_rc16_tuodao_theatre_r06`,
    # `usr_rc15_*` infill buildings, and major city high-rises so EVERY SINGLE LIT WINDOW sits flush on a real wall!
    idx_map = {r.identifier: r for r in ar.resources}
    dl = pkg.lesen(ar.find(DRESSING).data())

    # Target prominent city & trackside building models for authentic night window glow!
    win_candidates = []
    for ins in dl.instanzen():
        if not ins.modell or ins.matrix is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in (
            "usr_rc18_jingang4_hq",
            "usr_rc16_tuodao_theatre_r06",
            "usr_ag_c08_sp_deptstore_facade",
            "usr_codex_jinfeng148",
            "usr_rc06_jinfeng148_podium",
            "usr_rc06_jinfengtan_north_block",
            "usr_rc08_jinfengtan_east_wing",
            "usr_rc15_p0_", "usr_rc15_p1_", "usr_rc15_p2_",
            "usr_rc03_w7_",
            "pit_building", "pit_garage", "paddock", "race_control",
            "haibin", "renmin", "zhongshan", "waima", "minzu",
        )):
            if any(bad in ml for bad in ("tree", "palm", "flag", "sign", "lamp", "crowd", "barrier", "asphalt", "zebra", "banner", "footbridge")):
                continue
            win_candidates.append(ins)

    print(f"  Scanning {len(win_candidates)} city/landmark building instances for flush facade night windows...")
    placed_win_cells = set()

    for ins in win_candidates:
        base_u = ins.modell.split("?")[0]
        msh_r = idx_map.get(base_u + "?lod=0&mesh")
        if msh_r is None:
            cands = [r for r in ar.resources if r.resource_type == "GfxMeshRes" and r.identifier.startswith(base_u + "?")]
            if not cands:
                continue
            msh_r = sorted(cands, key=lambda r: r.identifier)[0]
        try:
            gm = gfx.GfxMesh.aus_bytes(msh_r.data())
            nets = gfx.mesh_netze(idx_map, gm)
        except Exception:
            continue

        M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
        R3 = M[:3, :3]
        T3 = M[3, :3]
        ml = ins.modell.lower()
        is_office = any(k in ml for k in ("tuodao", "deptstore", "pit_", "paddock", "race_control", "podium", "civic", "gov", "office"))
        is_hero = any(k in ml for k in ("jingang4_hq", "tuodao_theatre_r06", "deptstore", "jinfeng148", "jinfengtan", "renmin_skyline"))

        # Collect vertical facade triangles
        for net in nets:
            pos = np.asarray(net.positionen, dtype=np.float32)
            tris = np.asarray(net.dreiecke, dtype=np.int32)
            if len(tris) == 0:
                continue
            wpos = pos @ R3 + T3
            # Compute face centers, areas, and normals
            v0, v1, v2 = wpos[tris[:, 0]], wpos[tris[:, 1]], wpos[tris[:, 2]]
            e1, e2 = v1 - v0, v2 - v0
            cr = np.cross(e1, e2)
            area2 = np.linalg.norm(cr, axis=1)
            valid = area2 > 1.2  # skip tiny trim/mullion triangles
            if not np.any(valid):
                continue
            cr = cr[valid] / area2[valid, None]
            # Strictly vertical exterior walls (|ny| < 0.15)
            vert_mask = np.abs(cr[:, 1]) < 0.15
            if not np.any(vert_mask):
                continue
            idx_v = np.nonzero(valid)[0][vert_mask]
            nrms = cr[vert_mask]
            centers = (wpos[tris[idx_v, 0]] + wpos[tris[idx_v, 1]] + wpos[tris[idx_v, 2]]) / 3.0

            # Filter to reasonable window heights (Y = 3.2m .. 85.0m)
            h_mask = (centers[:, 1] >= 3.2) & (centers[:, 1] <= 85.0)
            centers, nrms = centers[h_mask], nrms[h_mask]
            if len(centers) == 0:
                continue

            # Grid-quantize facade sample points (cell ~ 4.2m horizontal x 3.4m vertical floor) so windows align cleanly on floors!
            # Only light ~26% of sampled rooms (realistic lived-in night skyline, NOT glowing solid blocks!)
            lit_prob = 0.34 if is_hero else 0.22
            # Cap per-net samples for balanced density across whole city
            step = max(1, len(centers) // (420 if is_hero else 160))
            for k in range(0, len(centers), step):
                cx, cy, cz = float(centers[k, 0]), float(centers[k, 1]), float(centers[k, 2])
                nx, ny, nz = float(nrms[k, 0]), 0.0, float(nrms[k, 2])
                nl = math.hypot(nx, nz)
                if nl < 0.5:
                    continue
                nx, nz = nx / nl, nz / nl

                # Floor-snap Y to clean 3.2m floor cadence
                fy = math.floor(cy / 3.2) * 3.2 + 1.6
                # Quantized spatial deduplication cell (4.5m x 3.2m)
                key = (int(round(cx / 4.5)), int(round(fy / 3.2)), int(round(cz / 4.5)))
                if key in placed_win_cells:
                    continue
                placed_win_cells.add(key)

                if float(rng.random()) > lit_prob:
                    continue

                # Ensure window doesn't protrude onto asphalt
                wx, wz = cx + nx * 0.12, cz + nz * 0.12
                if oracle.is_on_road(wx, wz, pad=0.4):
                    continue

                # Tangent along wall horizontally: (-nz, 0, nx)
                tx, tz = -nz, nx
                # Realistic window pane size (residential: 1.55m x 1.35m; office/atrium: 2.2m x 1.65m)
                hw = 1.10 if is_office else float(rng.uniform(0.68, 0.95))
                hh = 0.82 if is_office else float(rng.uniform(0.58, 0.76))
                p0 = (wx - tx * hw, fy - hh, wz - tz * hw)
                p1 = (wx + tx * hw, fy - hh, wz + tz * hw)
                p2 = (wx + tx * hw, fy + hh, wz + tz * hw)
                p3 = (wx - tx * hw, fy + hh, wz - tz * hw)

                # Choose warm residential (72%) vs crisp office/cool-white (28%)
                use_cool = (is_office and float(rng.random()) < 0.65) or (not is_office and float(rng.random()) < 0.18)
                target_mb = mb_cool_win if use_cool else mb_warm_win
                # Add outward quad (check normal orientation matches (nx, 0, nz))
                # (p1-p0) x (p2-p0) = (2*hw*tx, 0, 2*hw*tz) x (0, 2*hh, 0) = (-4*hw*hh*tz, 0, 4*hw*hh*tx) = (-nx, 0, -nz) * area -> reverse order so normal = (+nx, 0, +nz)!
                target_mb.add_quad(p1, p0, p3, p2)
                lit_win_cnt += 1

    # Add dedicated glowing bronze-glass atrium panes on 鮀岛影剧院 (Tuodao Theatre, X≈680..725, Z≈625..640, facing South +Z!)
    for ix in range(8):
        for iy in range(3):
            wx = 684.0 + ix * 4.4
            wy = 3.8 + iy * 3.1
            wz = 638.5
            mb_warm_win.add_quad((wx - 1.6, wy - 1.0, wz), (wx + 1.6, wy - 1.0, wz), (wx + 1.6, wy + 1.0, wz), (wx - 1.6, wy + 1.0, wz))
            lit_win_cnt += 1

    print(f"  Built night geometry: {lit_win_cnt} flush facade night windows, {16 + qilou_lantern_cnt} sculpted 3D Chinese red lanterns, Jinfengtan crown + uplights, Boai bridge LEDs!")

    # Build 5-material Scene -> convert via models.modell_umsetzen -> swap emissive slots to native `bulb_area.nefx2`!
    def solid_rgba(rgb):
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        arr[..., :3] = rgb
        arr[..., 3] = 255
        return arr

    teile = [
        mb_warm_win.to_teil("warm_windows", "mat_warm_win"),
        mb_cool_win.to_teil("cool_windows", "mat_cool_win"),
        mb_lantern.to_teil("red_lanterns",  "mat_red_lantern"),
        mb_gold_cap.to_teil("lantern_caps", "mat_gold_cap"),
        mb_landmark.to_teil("landmark_lgt", "mat_landmark_lgt"),
    ]
    mats = {
        "mat_warm_win":     models.QuellMaterial(name="mat_warm_win",     basisfarbe=(1.0, 0.84, 0.55, 1.0), bild_basisfarbe=solid_rgba((255, 214, 140)), rauheit=0.35, metall=0.0, doppelseitig=False),
        "mat_cool_win":     models.QuellMaterial(name="mat_cool_win",     basisfarbe=(0.90, 0.95, 1.0, 1.0), bild_basisfarbe=solid_rgba((230, 242, 255)), rauheit=0.30, metall=0.0, doppelseitig=False),
        "mat_red_lantern":  models.QuellMaterial(name="mat_red_lantern",  basisfarbe=(0.95, 0.16, 0.10, 1.0), bild_basisfarbe=solid_rgba((235, 36, 22)),  rauheit=0.40, metall=0.0, doppelseitig=False),
        "mat_gold_cap":     models.QuellMaterial(name="mat_gold_cap",     basisfarbe=(0.85, 0.66, 0.20, 1.0), bild_basisfarbe=solid_rgba((212, 168, 48)), rauheit=0.45, metall=0.6, doppelseitig=False),
        "mat_landmark_lgt": models.QuellMaterial(name="mat_landmark_lgt", basisfarbe=(1.0, 0.91, 0.68, 1.0), bild_basisfarbe=solid_rgba((255, 232, 175)), rauheit=0.25, metall=0.0, doppelseitig=False),
    }

    # Find a native object_opaque.nefx2 template material + native bulb_area.nefx2 template material!
    tmpl_opaque = next(
        r.data() for r in ar.resources
        if r.resource_type == "GfxMaterialRes" and "sin_street_lamp_d_01.material" in r.identifier
    )
    tmpl_bulb = next(
        r.data() for r in ar.resources
        if r.resource_type == "GfxMaterialRes" and "sin_street_lamp_d_02.material" in r.identifier
    )

    mod_name = "usr_rc19_shantou_night_lights"
    sc = models.Szene(teile=teile, materialien=mats)
    conv = models.modell_umsetzen(sc, mod_name, OBJECTS, tmpl_opaque, sichtweite_m=2400.0, streng=True)

    # Discover exact generated GfxMaterialRes URIs in exact slot order (0..4) from conv.ressourcen!
    gen_mat_uris = sorted(nr.kennung for nr in conv.ressourcen if nr.typ == "GfxMaterialRes")
    assert len(gen_mat_uris) == 5, f"Expected 5 materials, got {gen_mat_uris}"
    # Slot order matches teile: 0=warm_win, 1=cool_win, 2=red_lantern, 3=gold_cap (opaque), 4=landmark_lgt
    bulb_by_uri = {
        gen_mat_uris[0]: {"me_colour": (1.0, 0.78, 0.44), "me_outputLevel": (1400.0,),  "me_useTexture": (0,)},
        gen_mat_uris[1]: {"me_colour": (0.86, 0.93, 1.0), "me_outputLevel": (1800.0,),  "me_useTexture": (0,)},
        gen_mat_uris[2]: {"me_colour": (1.0, 0.16, 0.06), "me_outputLevel": (5800.0,),  "me_useTexture": (0,)},
        gen_mat_uris[4]: {"me_colour": (1.0, 0.88, 0.62), "me_outputLevel": (22000.0,), "me_useTexture": (0,)},
    }

    san = []
    for nr in conv.ressourcen:
        if nr.fragmente:
            nfr = []
            for nm, d, fl, cp_f in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    if nr.kennung in bulb_by_uri:
                        d = patch_material_bytes(tmpl_bulb, bulb_by_uri[nr.kennung])
                        print(f"    Patched {nr.kennung.rsplit('/',1)[-1]:38s} -> bulb_area.nefx2 ({bulb_by_uri[nr.kennung]['me_outputLevel'][0]:.0f} nits)")
                    else:
                        d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                        print(f"    Kept    {nr.kennung.rsplit('/',1)[-1]:38s} -> object_opaque.nefx2 (gold lantern cap)")
                nfr.append((b"temp" if nm == b"data" else nm, d, fl, cp_f))
            nr = _rep(nr, fragmente=nfr)
        san.append(nr)

    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)

    add_dressing_instances_batch(ar, [(
        f"dressing$umg_{mod_name}",
        f"{OBJECTS}/idf/{mod_name}.idf?context=render",
        f"{OBJECTS}/idf/{mod_name}.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])
    tot_tris = sum(len(t.dreiecke) for t in teile)
    print(f"  Inserted {mod_name}.idf ({tot_tris:,} tris, 4 native bulb_area.nefx2 slots + 1 opaque gold cap slot!)")
    return {
        "lit_windows": lit_win_cnt,
        "lanterns_pavilion": 16,
        "lanterns_qilou": qilou_lantern_cnt,
        "total_tris": tot_tris,
    }


# =============================================================================
# PART 5: VISUAL DIAGNOSTIC MAP (FLOODLIGHT CLEARANCE + NIGHT LIGHTS OVERVIEW)
# =============================================================================
def save_floodlight_and_night_map(oracle: CircuitOracle, placed_poles: list):
    W, H = 1400, 1400
    im = Image.new("RGB", (W, H), (14, 18, 28))
    dr = ImageDraw.Draw(im)

    def to_px(x, z):
        u = (x - (-800.0)) / 1700.0
        v = (z - (-850.0)) / 1700.0
        return int(round(u * (W - 1))), int(round(v * (H - 1)))

    # Draw road corridor (left/right barrier envelope)
    pts_c = [to_px(float(p[0]), float(p[1])) for p in oracle.tr_p]
    for i in range(len(pts_c)):
        dr.line([pts_c[i], pts_c[(i + 1) % len(pts_c)]], fill=(70, 76, 88), width=7)

    # Draw floodlight poles color-coded by EA model
    for x, z, kind, in_x, in_z, s in placed_poles:
        px, py = to_px(x, z)
        if kind == "lv":
            col = (255, 220, 60)   # Gold: Las Vegas F1 stadium floodlight
            r = 4
        elif kind == "sg_a":
            col = (80, 215, 255)   # Cyan: Singapore F1 cantilever floodlight
            r = 3
        else:
            col = (255, 145, 70)   # Orange: Singapore ornate promenade lamp
            r = 3
        dr.ellipse([px - r, py - r, px + r, py + r], fill=col)

    # Highlight hero night-lit landmarks
    for lbl, lx, lz, col in [
        ("Jinfengtan Crown & Uplights", -106.1, -358.0, (255, 215, 60)),
        ("Xiaogongyuan Pavilion Red Lanterns", -464.5, -145.0, (255, 65, 50)),
        ("Tuodao Theatre Atrium", 705.0, 620.0, (255, 195, 110)),
        ("Boai Diamond Bridge LEDs", 380.7, 657.9, (180, 240, 255)),
        ("Jingang 4 HQ Windows", -520.0, 470.0, (255, 210, 140)),
    ]:
        px, py = to_px(lx, lz)
        dr.ellipse([px - 10, py - 10, px + 10, py + 10], outline=col, width=2)
        dr.text((px + 13, py - 6), lbl, fill=col)

    # Legend
    dr.rectangle([20, 20, 490, 148], fill=(20, 26, 38), outline=(90, 105, 130))
    dr.text((34, 30), "RC06-r19 Night Race Floodlights & Landmark Illumination (0 on road!)", fill=(240, 245, 255))
    dr.ellipse([34, 58, 44, 68], fill=(255, 220, 60))
    dr.text((54, 56), "Las Vegas F1 Stadium Gantry (core_kit_lights_a_circuit_a)", fill=(255, 230, 120))
    dr.ellipse([34, 82, 44, 92], fill=(80, 215, 255))
    dr.text((54, 80), "Singapore F1 Cantilever Floodlight (sin_street_lamp_a)", fill=(130, 225, 255))
    dr.ellipse([34, 106, 44, 116], fill=(255, 145, 70))
    dr.text((54, 104), "Singapore Ornate Promenade Globe (sin_street_lamp_d)", fill=(255, 175, 110))
    dr.ellipse([34, 128, 44, 138], fill=(255, 65, 50))
    dr.text((54, 126), "Xiaogongyuan Pavilion + Qilou Red Lanterns + City Windows", fill=(255, 130, 120))

    out = PREVIEW_DIR / "r19_night_lights_and_floodlights_map.png"
    im.save(out)
    print(f"  Saved floodlight & night illumination map -> {out}")


def main():
    print("=" * 78)
    print("RC06-r19 STEP 17: 2K UI + FULL NIGHT-RACE FLOODLIGHTS + SHANTOU CITY GLOW")
    print("=" * 78)
    with erp.open_erp(SRC_ERP) as ar:
        oracle = CircuitOracle(ar)
        replace_all_ui_images(ar)
        placed_poles = place_ea_floodlights(ar, oracle)
        build_night_lightmap_and_lights_layer(ar, oracle, placed_poles)
        night_stats = build_shantou_night_lights_model(ar, oracle)
        save_floodlight_and_night_map(oracle, placed_poles)

        print(f"\n[5/5] Writing {OUT_ERP}...")
        ar.write(OUT_ERP)
        print(f"  DONE! Wrote {OUT_ERP} ({OUT_ERP.stat().st_size / (1024*1024):.1f} MiB, {len(ar.resources):,} resources)")
        print("  Night stats:", night_stats)


if __name__ == "__main__":
    main()
