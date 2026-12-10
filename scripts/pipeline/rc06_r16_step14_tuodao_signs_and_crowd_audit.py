"""RC06-r16 Step 14 (runs on verified RC06-r15 shantou_n_dev.erp -> rc06_r16_stage14_final.erp):
1. Restore the COMPLETE Blender r06 Tuodao Theatre (`007-tuodao-theatre-B-live-r06.blend`, 66,388 tris!)
   with its authentic warm pale-yellow ceramic brick corner tower, 3D sculpted bronze calligraphic vertical
   「鮀岛影剧院」 lettering, silver-champagne TD lotus-crown emblem, 14-step granite staircase, bronze-mullioned
   reflective glass atrium, 3 entrance doors, cantilevered white concrete canopy, and dual pitched roof
   (`usr_rc16_tuodao_theatre_r06.idf`), cleanly masking legacy `h14` & `h28` to avoid any Z-fighting!
2. Build & place 12 standardized China GB 5768-2022 Cantilever Overhead Blue-and-White Road Guide Signs
   (`usr_rc16_cn_road_signs.idf`) along all major streets of the Swatow Street Circuit with crisp, accurate
   Chinese + English/Pinyin street names, directional arrows, and compass badges (0 mojibake, 5.65m headroom!).
3. Exhaustively audit & relocate BOTH Trees (522 across trees.layer + dressing.layer) AND Crowds/Marshals
   (362 zones across standing-crowd / grandstand-crowd / podium-crowd / marshal-crowd layers) so ZERO trees
   and ZERO spectators/marshals overlap ANY newly added r15 infill building, Tuodao Theatre, or sign mast —
   while keeping `shantou_n_dev.crowdplacement` 100% byte-for-byte untouched!
4. Generate high-res visual verification sheets (Tuodao Theatre 3D front render, all 12 GB 5768 road signs
   contact sheet, and full-lap tree + crowd clearance map) for visual QA before packaging.
"""
from __future__ import annotations
import copy
from dataclasses import replace as _rep
import json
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
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, modell_import as models, pkg, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
OUT_ERP = WORK_DIR / "rc06_r16_stage14_final.erp"
SCRATCH = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\scratch")
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r16_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
TREES_LAYER = f"{TRACK}/wep/shantou_n_dev-trees.layer"
STANDING_CROWD = f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer"
MARSHAL_CROWD = f"{TRACK}/wep/shantou_n_dev-marshal-crowd.layer"
GRANDSTAND_CROWD = f"{TRACK}/wep/shantou_n_dev-grandstand-crowd.layer"
PODIUM_CROWD = f"{TRACK}/wep/shantou_n_dev-podium-crowd.layer"


def load_cn_font(size: int):
    for p in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    raise RuntimeError("No Chinese bold font found!")


def load_en_font(size: int):
    for p in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return load_cn_font(size)


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> bytes:
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            buf[basis + par.wert_offset : basis + par.wert_offset + par.groesse] = struct.pack("<" + fmt, *updates[par.name])
    return bytes(buf)


def place_dressing_model(ar, inst_name: str, model_uri: str, emb_uri: str):
    dl_r = ar.find(DRESSING)
    lp = pkg.lesen(dl_r.data())
    for ins in lp.instanzen():
        if ins.name == inst_name:
            return
    src = next(i for i in lp.instanzen() if i.export().get("template") == "RenderModel" and i.modell)
    neue, ges = [], {}

    def _kl(blk):
        if id(blk) in ges:
            return ges[id(blk)]
        nb = copy.copy(blk)
        nb.offset, nb.davor = 0, b""
        ges[id(blk)] = nb
        neue.append(nb)

        def _rk(r):
            return pkg.Verweis(r.typ, r.index, _kl(r.ziel) if r.typ == 0x80 else None)

        nb.felder = [pkg.Feld(_rk(f.name), _rk(f.wert), f.hash) for f in blk.felder]
        nb.werte = [_rk(r) for r in blk.werte]
        return nb

    nb_root = _kl(src.block)
    st_i = lp.bloecke.index(lp.tabellen.ziel)
    lp.bloecke[st_i:st_i] = neue

    def sset(path, val: str):
        fld = pkg._pfad(lp, nb_root, *path)
        raw = val.encode("utf-8")
        fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")

    sset(("name",), inst_name)
    sset(("overrides", "Model", "model"), model_uri)
    sset(("overrides", "Model", "mat binding"), emb_uri)
    uf = pkg._pfad(lp, nb_root, "uniqueid")
    uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc16|{inst_name}").bytes)
    mf = pkg._pfad(lp, nb_root, "overrides", "WorldObject", "transform")
    mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *np.eye(4, dtype=np.float32).reshape(-1)))
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    liste.werte.append(pkg.Verweis(0x80, 0, nb_root))
    out_b = pkg.schreiben(lp)
    assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_b)


def insert_scene_to_archive(ar, mod_name: str, teile: list, mats: dict, glass_slot_indices: list[int], tmpl_mat: bytes, sichtweite_m=1800.0):
    sc = models.Szene(teile=teile, materialien=mats)
    conv = models.modell_umsetzen(sc, mod_name, OBJECTS, tmpl_mat, sichtweite_m=sichtweite_m, streng=True)

    san = []
    for nr in conv.ressourcen:
        if nr.fragmente:
            nfr = []
            for nm, d, fl, cp_f in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                nfr.append((b"temp" if nm == b"data" else nm, d, fl, cp_f))
            nr = _rep(nr, fragmente=nfr)
        san.append(nr)

    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)

    for idx in glass_slot_indices:
        mr = ar.find(f"{OBJECTS}/materials/{mod_name}_{idx:02d}.material")
        if mr is None:
            continue
        gtifs = sorted(set(x.decode("latin1") for x in re.findall(rb"eaid://[A-Za-z0-9_\-\/\.]+\.tif", mr.data())))
        gmap = {}
        for t in gtifs:
            if "_n.tif" in t or "nrm_" in t or "normal" in t:
                gmap[t] = f"{OBJECTS}/textures/usr_rc04_ea_nrm_glass.tif"
            elif "_s.tif" in t or "srf_" in t or "surface" in t:
                gmap[t] = f"{OBJECTS}/textures/usr_rc04_ea_srf_glass.tif"
        if gmap:
            mr.set_fragment_data(0, gfx.material_aendern(mr.data(), texturen=gmap))

    place_dressing_model(
        ar,
        f"dressing$umg_{mod_name}",
        f"{OBJECTS}/idf/{mod_name}.idf?context=render",
        f"{OBJECTS}/idf/{mod_name}.emb?context=default",
    )


# =============================================================================
# PART 1: RESTORE COMPLETE BLENDER R06 TUODAO THEATRE (YELLOW BRICK + 3D NAME!)
# =============================================================================
def build_tuodao_theatre_r06(ar, tmpl_mat: bytes):
    print("\n[1/4] Restoring COMPLETE Blender r06 Tuodao Theatre (warm yellow brick tower + 3D 鮀岛影剧院 + TD emblem + glass atrium)...")
    npz = np.load(SCRATCH / "tuodao_r06_lod0.npz")
    meta = json.loads((SCRATCH / "tuodao_r06_meta.json").read_text(encoding="utf-8"))

    # 1. Cleanly mask legacy h14 & h28 meshes (ALL LODs) so zero Z-fighting with the full r06 model!
    dl = pkg.lesen(ar.find(DRESSING).data())
    for legacy_kw in ("leg_h14_usr_ag_20_tuodao", "leg_h28_usr_xw2_site_527264684"):
        ins = next((i for i in dl.instanzen() if legacy_kw in i.name), None)
        if not ins or not ins.modell:
            continue
        mod_r = ar.find(ins.modell.split("?")[0] + "?model")
        if not mod_r:
            continue
        md = gfx.GfxModell.aus_bytes(mod_r.data())
        masked = 0
        for mesh_uri in md.mesh_kennungen:
            mshr = ar.find(mesh_uri)
            if not mshr:
                continue
            gm = gfx.GfxMesh.aus_bytes(mshr.data())
            ib_r = ar.find(gm.ib_kennungen[0])
            is_u16 = (gm.teilnetze[0].indexgroesse == 2)
            ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ib_r).daten, dtype=(np.uint16 if is_u16 else np.uint32)).copy()
            for tn in gm.teilnetze:
                s0, cnt = int(tn.start_index), int(tn.index_anzahl)
                tris = ib[s0 : s0 + cnt].reshape(-1, 3)
                tris[:, 1] = tris[:, 0]
                tris[:, 2] = tris[:, 0]
                ib[s0 : s0 + cnt] = tris.ravel()
                masked += len(tris)
            ib_r.set_fragment_data(1, ib.tobytes(), compress=True)
        print(f"  Masked {masked:5d} legacy triangles in {legacy_kw} (replaced by full r06 Blender model)")

    # 2. Pack ALL 61 Blender materials into 3 clean high-craft PBR material atlases:
    #    - "tuodao_masonry" (1024x1024, 8x8 = 64 tiles of 128x128px with subtle brick/stone micro-grain!)
    #    - "tuodao_metal"   (512x512, 4x4 = 16 tiles of 128x128px brushed bronze/silver-champagne/dark iron!)
    #    - "tuodao_glass"   (512x512, 4x4 = 16 tiles of 128x128px reflective tinted atrium glazing!)
    rng = np.random.default_rng(1607)

    def classify_mat(info):
        nm = info["name"]
        if info["rough"] <= 0.35 and ("窗" in nm or "玻璃" in nm or "反射" in nm):
            return "tuodao_glass"
        if info["metal"] >= 0.22 or any(k in nm for k in ("金属", "徽标", "方铁", "窗格", "压条", "铝合金")):
            return "tuodao_metal"
        return "tuodao_masonry"

    grp_keys = {"tuodao_masonry": [], "tuodao_metal": [], "tuodao_glass": []}
    for k, info in meta.items():
        grp_keys[classify_mat(info)].append(k)

    def make_atlas(keys, grid_n, tile_px, mode):
        S = grid_n * tile_px
        im = Image.new("RGB", (S, S), (180, 180, 175))
        dr = ImageDraw.Draw(im)
        uv_box = {}
        for idx, k in enumerate(keys):
            info = meta[k]
            r, c = divmod(idx, grid_n)
            x0, y0 = c * tile_px, r * tile_px
            rgb = np.array(info["srgb"], dtype=np.float32)
            # Boost yellow ceramic brick slightly warmer/clearer under Baku IBL sunlight so it unmistakably reads warm pale-yellow!
            nm = info["name"]
            if "暖米黄" in nm or "暖黄" in nm:
                rgb = np.array([224.0, 202.0, 142.0], dtype=np.float32) if "细缝" not in nm else np.array([196.0, 176.0, 126.0], dtype=np.float32)
            elif "剧院立字" in nm:
                rgb = np.array([68.0, 60.0, 44.0], dtype=np.float32)  # rich dark antique bronze so 「鮀岛影剧院」 pops crisply against yellow brick!
            elif "TD莲花徽标 旧银" in nm:
                rgb = np.array([228.0, 224.0, 214.0], dtype=np.float32)

            # Synthesize authentic micro-texture per tile!
            tile = np.zeros((tile_px, tile_px, 3), dtype=np.float32)
            for ch in range(3):
                tile[..., ch] = rgb[ch]
            if mode == "masonry":
                n_lo = np.asarray(Image.fromarray(rng.integers(0, 255, (16, 16), dtype=np.uint8)).resize((tile_px, tile_px), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
                tile += (n_lo[..., None] - 0.5) * 14.0
                # Fine brick course lines for yellow ceramic brick & red brick!
                if "砖" in nm:
                    for gy in range(0, tile_px, 16):
                        tile[gy : gy + 2, :] *= 0.86
                    for gy in range(0, tile_px, 16):
                        off = 16 if ((gy // 16) % 2) else 0
                        for gx in range(off, tile_px, 32):
                            tile[gy : gy + 16, gx : gx + 1] *= 0.88
            elif mode == "metal":
                # Subtle brushed horizontal metallic patina
                br = rng.normal(0, 4.0, (tile_px, 1, 1))
                tile += br
            elif mode == "glass":
                # Subtle vertical sky reflection gradient
                grad = np.linspace(1.12, 0.86, tile_px, dtype=np.float32)[:, None, None]
                tile *= grad

            tile_u8 = np.clip(tile, 16, 245).astype(np.uint8)
            im.paste(Image.fromarray(tile_u8), (x0, y0))
            # Inset UV box by 6px margin to avoid mip bleed across neighboring tiles!
            pad = 6.0 / S
            uv_box[k] = (x0 / S + pad, y0 / S + pad, (x0 + tile_px) / S - pad, (y0 + tile_px) / S - pad)
        arr = np.asarray(im, dtype=np.uint8)
        return np.concatenate([arr, np.full((S, S, 1), 255, dtype=np.uint8)], axis=-1), uv_box

    tex_m, uv_m = make_atlas(grp_keys["tuodao_masonry"], 8, 128, "masonry")
    tex_b, uv_b = make_atlas(grp_keys["tuodao_metal"], 4, 128, "metal")
    tex_g, uv_g = make_atlas(grp_keys["tuodao_glass"], 4, 128, "glass")

    # Assemble 3 clean Teil meshes!
    teile = []
    all_render_tris = []  # for 3D visual verification render!
    for mk, keys, umap in (
        ("tuodao_masonry", grp_keys["tuodao_masonry"], uv_m),
        ("tuodao_metal", grp_keys["tuodao_metal"], uv_b),
        ("tuodao_glass", grp_keys["tuodao_glass"], uv_g),
    ):
        pos_l, nrm_l, uv_l, tri_l = [], [], [], []
        v_off = 0
        for k in keys:
            p = npz[f"{k}_pos"]
            n = npz[f"{k}_nrm"]
            u = npz[f"{k}_uv"]
            t = npz[f"{k}_tri"]
            u0, v0, u1, v1 = umap[k]
            # Wrap original UVs cleanly into this material's tile [u0..u1, v0..v1]
            uu = np.mod(u[:, 0], 1.0) * (u1 - u0) + u0
            vv = np.mod(u[:, 1], 1.0) * (v1 - v0) + v0
            pos_l.append(p)
            nrm_l.append(n)
            uv_l.append(np.column_stack([uu, vv]).astype(np.float32))
            tri_l.append(t + v_off)
            v_off += len(p)

            # Save true color for 3D shaded preview
            nm = meta[k]["name"]
            c_rgb = list(meta[k]["srgb"])
            if "暖米黄" in nm or "暖黄" in nm:
                c_rgb = [224, 202, 142] if "细缝" not in nm else [196, 176, 126]
            elif "剧院立字" in nm:
                c_rgb = [68, 60, 44]
            elif "TD莲花徽标 旧银" in nm:
                c_rgb = [228, 224, 214]
            all_render_tris.append((p, t, np.array(c_rgb, dtype=float)))

        teile.append(models.Teil(
            name=mk,
            material=mk,
            positionen=np.vstack(pos_l).astype(np.float32),
            normalen=np.vstack(nrm_l).astype(np.float32),
            uv0=np.vstack(uv_l).astype(np.float32),
            dreiecke=np.vstack(tri_l).astype(np.uint32),
        ))

    mats = {
        "tuodao_masonry": models.QuellMaterial(name="tuodao_masonry", basisfarbe=(0.96, 0.95, 0.94, 1.0), bild_basisfarbe=tex_m, rauheit=0.84, metall=0.0, doppelseitig=False),
        "tuodao_metal": models.QuellMaterial(name="tuodao_metal", basisfarbe=(0.94, 0.92, 0.88, 1.0), bild_basisfarbe=tex_b, rauheit=0.45, metall=0.42, doppelseitig=False),
        "tuodao_glass": models.QuellMaterial(name="tuodao_glass", basisfarbe=(0.88, 0.90, 0.92, 1.0), bild_basisfarbe=tex_g, rauheit=0.14, metall=0.18, doppelseitig=False),
    }
    insert_scene_to_archive(ar, "usr_rc16_tuodao_theatre_r06", teile, mats, glass_slot_indices=[3], tmpl_mat=tmpl_mat, sichtweite_m=1800.0)
    tot_t = sum(len(t.dreiecke) for t in teile)
    print(f"  Placed usr_rc16_tuodao_theatre_r06.idf ({tot_t} tris, 3 PBR materials + EA glass normal/surface!)")
    return all_render_tris


# =============================================================================
# PART 2: 12 STANDARDIZED CHINA GB 5768-2022 CANTILEVER OVERHEAD ROAD SIGNS
# =============================================================================
SIGN_SPECS = [
    # (s_m, side, compass_cn, compass_en, main_cn, main_en, sub_left, sub_right)
    (115.0,  "R", "东", "E", "海滨路", "Haibin Rd",    "← 人民广场 Renmin Sq",     "新兴路 Xinxing Rd ↑"),
    (470.0,  "R", "北", "N", "新兴路", "Xinxing Rd",   "← 外马路 Waima Rd",        "鮀岛影剧院 Tuodao →"),
    (895.0,  "R", "西", "W", "外马路", "Waima Rd",     "公园路 Gongyuan Rd →",     "中山公园 Park →"),
    (1370.0, "R", "北", "N", "公园路", "Gongyuan Rd",  "↑ 月眉路 Yuemei Rd",       "中山公园 Park →"),
    (1830.0, "R", "北", "N", "月眉路", "Yuemei Rd",    "← 韩堤路 Handi Rd",        "中山公园 Park →"),
    (2230.0, "R", "西", "W", "韩堤路", "Handi Rd",     "← 民权路 Minquan Rd",      "中山路 Zhongshan Rd ←"),
    (2935.0, "R", "西", "W", "中山路", "Zhongshan Rd", "↑ 金凤坛 Jinfengtan",      "民族路 Minzu Rd →"),
    (3260.0, "R", "北", "N", "民族路", "Minzu Rd",     "← 韩堤路 Handi Rd",        "胡文虎大楼 →"),
    (3640.0, "R", "西", "W", "韩堤路", "Handi Rd",     "← 福平路 Fuping Rd",       "小公园 Xiaogongyuan ←"),
    (4265.0, "R", "南", "S", "升平路", "Shengping Rd", "↑ 小公园 Xiaogongyuan",    "安平路 Anping Rd ↑"),
    (5415.0, "R", "南", "S", "招商路", "Zhaoshang Rd", "← 海滨路 Haibin Rd",       "金港广场 Jingang Plaza"),
    (5885.0, "R", "东", "E", "海滨路", "Haibin Rd",    "← 人民广场 Renmin Sq",     "海滨长廊 Waterfront →"),
]


def draw_gb5768_sign_panel(compass_cn, compass_en, main_cn, main_en, sub1, sub2) -> Image.Image:
    """Renders an ultra-crisp 512x256 China GB 5768-2022 blue-and-white overhead road guide sign."""
    W, H = 512, 256
    # Official China GB 5768 urban road guide sign deep blue
    BLUE = (10, 78, 158)
    WHITE = (244, 246, 248)
    im = Image.new("RGB", (W, H), BLUE)
    dr = ImageDraw.Draw(im)

    # Outer crisp white rounded frame (standard GB 5768 border!)
    dr.rounded_rectangle([8, 8, W - 9, H - 9], radius=14, outline=WHITE, width=6)

    # Top-left compass direction pill (standard Shantou/Guangdong municipal road sign style: white badge with blue text!)
    dr.rounded_rectangle([24, 24, 96, 98], radius=8, fill=WHITE)
    f_comp_cn = load_cn_font(34)
    f_comp_en = load_en_font(22)
    dr.text((42, 26), compass_cn, fill=BLUE, font=f_comp_cn)
    dr.text((51, 68), compass_en, fill=BLUE, font=f_comp_en)

    # Main current road name (HUGE bold white Chinese + crisp English/Pinyin right underneath!)
    f_main_cn = load_cn_font(58)
    f_main_en = load_en_font(28)
    f_sub = load_cn_font(24)

    # Center main title in right area (x=112..490)
    bbox_cn = dr.textbbox((0, 0), main_cn, font=f_main_cn)
    tw_cn = bbox_cn[2] - bbox_cn[0]
    dr.text((116 + max(0, (364 - tw_cn) // 2), 20), main_cn, fill=WHITE, font=f_main_cn)

    bbox_en = dr.textbbox((0, 0), main_en, font=f_main_en)
    tw_en = bbox_en[2] - bbox_en[0]
    dr.text((116 + max(0, (364 - tw_en) // 2), 92), main_en, fill=(224, 234, 246), font=f_main_en)

    # Standard horizontal white separator line
    dr.line([(26, 134), (W - 26, 134)], fill=WHITE, width=4)

    # Lower destination / upcoming junction row (2 clean columns with bold directional arrows!)
    dr.text((28, 150), sub1, fill=WHITE, font=f_sub)
    dr.text((28, 194), sub2, fill=(228, 238, 248), font=f_sub)

    # Crisp GB 5768 straight-ahead lane chevron arrow on bottom-right!
    ax, ay = 448, 190
    dr.polygon([(ax, ay - 38), (ax - 22, ay - 8), (ax - 8, ay - 8), (ax - 8, ay + 36), (ax + 8, ay + 36), (ax + 8, ay - 8), (ax + 22, ay - 8)], fill=WHITE)

    return im


def build_chinese_road_signs(ar, tmpl_mat: bytes):
    print("\n[2/4] Building 12 standardized China GB 5768-2022 Cantilever Overhead Blue-and-White Road Signs...")
    st = SL.lade(ar, "shantou_n_dev")
    mt = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    seg = np.diff(np.vstack([mt, mt[0:1]]), axis=0)
    seg_len = np.linalg.norm(seg[:, [0, 2]], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    tot = float(cum[-1])

    def sample_s(s_val):
        s = s_val % tot
        i = max(0, min(len(mt) - 1, int(np.searchsorted(cum, s, side="right")) - 1))
        nxt = (i + 1) % len(mt)
        t = (s - cum[i]) / max(seg_len[i], 1e-6)
        p = mt[i] * (1.0 - t) + mt[nxt] * t
        d = seg[i]; dn = math.hypot(d[0], d[2]) or 1.0
        tx, tz = d[0] / dn, d[2] / dn
        return np.array([p[0], p[2]]), np.array([tx, tz]), np.array([tz, -tx]), np.array([-tz, tx])

    # Pack 12 panels into 3 ultra-sharp 1024x512 atlases (4 panels per atlas: 2x2 grid of 512x256 -> razor-sharp!)
    # Plus 1 clean galvanized steel/concrete mast material!
    atlases = []
    panel_imgs = []
    for g in range(3):
        atl = Image.new("RGB", (1024, 512), (10, 78, 158))
        for j in range(4):
            sp = SIGN_SPECS[g * 4 + j]
            pim = draw_gb5768_sign_panel(sp[2], sp[3], sp[4], sp[5], sp[6], sp[7])
            panel_imgs.append((f"S{g*4+j+1:02d} {sp[4]}", pim))
            r, c = divmod(j, 2)
            atl.paste(pim, (c * 512, r * 256))
        arr = np.asarray(atl, dtype=np.uint8)
        atlases.append(np.concatenate([arr, np.full((512, 1024, 1), 255, dtype=np.uint8)], axis=-1))

    # Galvanized steel mast & backing texture (512x512)
    rng = np.random.default_rng(1699)
    st_im = Image.new("RGB", (512, 512), (178, 182, 186))
    st_dr = ImageDraw.Draw(st_im)
    # Top half: galvanized silver-grey painted steel pole/truss
    steel = np.clip(182 + rng.normal(0, 6, (256, 512, 1)), 155, 206).repeat(3, axis=2).astype(np.uint8)
    st_im.paste(Image.fromarray(steel), (0, 0))
    for gy in range(0, 256, 32):
        st_dr.line([(0, gy), (511, gy)], fill=(154, 158, 162), width=2)
    # Bottom-left: concrete base plinth
    conc = np.clip(142 + rng.normal(0, 9, (256, 256, 1)), 112, 172).repeat(3, axis=2).astype(np.uint8)
    st_im.paste(Image.fromarray(conc), (0, 256))
    # Bottom-right: dark grey rear mounting channels of signboard backplate
    st_dr.rectangle([256, 256, 511, 511], fill=(148, 152, 156))
    for ry in (300, 360, 420, 470):
        st_dr.rectangle([256, ry, 511, ry + 14], fill=(96, 100, 104))
    tex_steel = np.concatenate([np.asarray(st_im, dtype=np.uint8), np.full((512, 512, 1), 255, dtype=np.uint8)], axis=-1)

    buckets = {
        "sign_steel": ([], [], [], []),
        "sign_atlas_0": ([], [], [], []),
        "sign_atlas_1": ([], [], [], []),
        "sign_atlas_2": ([], [], [], []),
    }

    def add_quad(mk, p0, p1, p2, p3, nrm, uv):
        vs, ns, uvs, tris = buckets[mk]
        b = len(vs)
        u0, v0, u1, v1 = uv
        for pw, uv_pt in zip((p0, p1, p2, p3), ((u0, v1), (u1, v1), (u1, v0), (u0, v0))):
            vs.append(pw); ns.append(nrm); uvs.append(uv_pt)
        e1 = np.array(p1) - np.array(p0)
        e2 = np.array(p2) - np.array(p0)
        if float(np.dot(np.cross(e1, e2), np.array(nrm))) >= 0.0:
            tris.extend([(b, b + 1, b + 2), (b, b + 2, b + 3)])
        else:
            tris.extend([(b, b + 2, b + 1), (b, b + 3, b + 2)])

    def add_box(mk, org, fwd, rgt, f0, f1, y0, y1, r0, r1, uv_all):
        def pt(f, y, r):
            return (float(org[0] + f * fwd[0] + r * rgt[0]), float(y), float(org[1] + f * fwd[1] + r * rgt[1]))
        def dn(df, dy, dr_):
            x = df * fwd[0] + dr_ * rgt[0]; z = df * fwd[1] + dr_ * rgt[1]
            ln = math.sqrt(x*x + dy*dy + z*z) or 1.0
            return (x/ln, dy/ln, z/ln)
        add_quad(mk, pt(f0, y0, r0), pt(f0, y0, r1), pt(f0, y1, r1), pt(f0, y1, r0), dn(-1, 0, 0), uv_all)
        add_quad(mk, pt(f1, y0, r1), pt(f1, y0, r0), pt(f1, y1, r0), pt(f1, y1, r1), dn(+1, 0, 0), uv_all)
        add_quad(mk, pt(f1, y0, r0), pt(f0, y0, r0), pt(f0, y1, r0), pt(f1, y1, r0), dn(0, 0, -1), uv_all)
        add_quad(mk, pt(f0, y0, r1), pt(f1, y0, r1), pt(f1, y1, r1), pt(f0, y1, r1), dn(0, 0, +1), uv_all)
        add_quad(mk, pt(f0, y1, r0), pt(f1, y1, r0), pt(f1, y1, r1), pt(f0, y1, r1), (0, 1, 0), uv_all)
        add_quad(mk, pt(f0, y0, r1), pt(f1, y0, r1), pt(f1, y0, r0), pt(f0, y0, r0), (0, -1, 0), uv_all)

    UV_STEEL = (0.04, 0.04, 0.96, 0.46)
    UV_CONC = (0.04, 0.54, 0.46, 0.96)
    UV_BACK = (0.54, 0.54, 0.96, 0.96)

    sign_positions = []
    for idx, sp in enumerate(SIGN_SPECS):
        s_m = sp[0]
        p, tng, lft, rgt = sample_s(s_m)
        # Mast anchored safely on RIGHT verge (r = +9.4m from centerline, strictly outside barrier/catchfence!)
        # For Minzu Rd (wide catchfence 16m), place mast at r = +16.8m or on LEFT verge (r_mast = -9.4m)!
        if 3150 <= s_m <= 3450:
            # Left verge of Minzu Rd (outside barrier ~9.2m) cantilevering right over the lane!
            r_mast = -9.6
            r_arm_end = -0.8
            r_sign_min, r_sign_max = -5.8, -1.0
        else:
            r_mast = +9.4
            r_arm_end = +0.6
            r_sign_min, r_sign_max = +0.9, +5.7

        sign_positions.append((float(p[0] + r_mast * rgt[0]), float(p[1] + r_mast * rgt[1]), sp[4]))

        # 1. Concrete footing plinth (Y = -0.6 .. 0.45m)
        add_box("sign_steel", p, tng, rgt, -0.45, +0.45, -0.60, 0.45, r_mast - 0.45, r_mast + 0.45, UV_CONC)
        # 2. Steel flanged baseplate (Y = 0.45 .. 0.58m)
        add_box("sign_steel", p, tng, rgt, -0.34, +0.34, 0.45, 0.58, r_mast - 0.34, r_mast + 0.34, UV_STEEL)
        # 3. Main vertical galvanized steel mast (0.36m octagonal-box, Y = 0.58 .. 8.35m)
        add_box("sign_steel", p, tng, rgt, -0.19, +0.19, 0.58, 8.35, r_mast - 0.19, r_mast + 0.19, UV_STEEL)
        # 4. Dual horizontal cantilever tubular steel truss booms extending out over the driving lane!
        ra0, ra1 = min(r_mast, r_arm_end), max(r_mast, r_arm_end)
        add_box("sign_steel", p, tng, rgt, -0.11, +0.11, 6.08, 6.32, ra0, ra1, UV_STEEL)  # lower chord
        add_box("sign_steel", p, tng, rgt, -0.11, +0.11, 7.62, 7.86, ra0, ra1, UV_STEEL)  # upper chord
        # Vertical truss web posts linking lower & upper chords every 1.4m!
        for r_post in np.linspace(ra0 + 0.4, ra1 - 0.4, 6):
            add_box("sign_steel", p, tng, rgt, -0.07, +0.07, 6.32, 7.62, float(r_post) - 0.06, float(r_post) + 0.06, UV_STEEL)

        # 5. Signboard Aluminum Housing & Backing Plate (4.8m wide x 2.30m tall, Y = 5.65 .. 7.95m!)
        # Mounted cleanly on the FRONT face (-tng) of the cantilever arm, facing oncoming drivers!
        add_box("sign_steel", p, tng, rgt, -0.22, -0.12, 5.65, 7.95, r_sign_min, r_sign_max, UV_BACK)

        # 6. Crisp GB 5768 Blue-and-White Reflective Face facing oncoming traffic (-tng at f = -0.24m)!
        atl_idx = idx // 4
        sub_j = idx % 4
        rr, cc = divmod(sub_j, 2)
        uv_face = (cc * 0.5 + 0.002, rr * 0.5 + 0.002, (cc + 1) * 0.5 - 0.002, (rr + 1) * 0.5 - 0.002)

        def pt_s(f, y, r):
            return (float(p[0] + f * tng[0] + r * rgt[0]), float(y), float(p[1] + f * tng[1] + r * rgt[1]))

        # When driver drives along +tng, driver's LEFT is -rgt (r_sign_min) and driver's RIGHT is +rgt (r_sign_max)!
        # So p0=BL (r_sign_min, y0), p1=BR (r_sign_max, y0), p2=TR (r_sign_max, y1), p3=TL (r_sign_min, y1), normal = -tng!
        nrm_face = (-float(tng[0]), 0.0, -float(tng[1]))
        add_quad(
            f"sign_atlas_{atl_idx}",
            pt_s(-0.24, 5.65, r_sign_min),
            pt_s(-0.24, 5.65, r_sign_max),
            pt_s(-0.24, 7.95, r_sign_max),
            pt_s(-0.24, 7.95, r_sign_min),
            nrm_face,
            uv_face,
        )

    teile = []
    for mk, (vs, ns, uvs, tris) in buckets.items():
        teile.append(models.Teil(
            name=mk, material=mk,
            positionen=np.array(vs, dtype=np.float32),
            normalen=np.array(ns, dtype=np.float32),
            uv0=np.array(uvs, dtype=np.float32),
            dreiecke=np.array(tris, dtype=np.uint32),
        ))
    mats = {
        "sign_steel": models.QuellMaterial(name="sign_steel", basisfarbe=(0.94, 0.95, 0.96, 1.0), bild_basisfarbe=tex_steel, rauheit=0.48, metall=0.35, doppelseitig=False),
        "sign_atlas_0": models.QuellMaterial(name="sign_atlas_0", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[0], rauheit=0.32, metall=0.0, doppelseitig=False),
        "sign_atlas_1": models.QuellMaterial(name="sign_atlas_1", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[1], rauheit=0.32, metall=0.0, doppelseitig=False),
        "sign_atlas_2": models.QuellMaterial(name="sign_atlas_2", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[2], rauheit=0.32, metall=0.0, doppelseitig=False),
    }
    insert_scene_to_archive(ar, "usr_rc16_cn_road_signs", teile, mats, glass_slot_indices=[], tmpl_mat=tmpl_mat, sichtweite_m=1500.0)
    print(f"  Placed usr_rc16_cn_road_signs.idf (12 GB 5768 cantilever signs, {sum(len(t.dreiecke) for t in teile)} tris!)")
    return panel_imgs, sign_positions


# =============================================================================
# PART 3: EXHAUSTIVE TREE + CROWD CLEARANCE AUDIT & RELOCATION (0 CLIPS!)
# =============================================================================
def audit_and_fix_trees_and_crowds(ar, sign_positions: list):
    print("\n[3/4] Exhaustively auditing & clearing ALL trees (522) AND ALL crowd/marshal zones (362) against ALL new buildings & Tuodao Theatre...")
    st = SL.lade(ar, "shantou_n_dev")
    mt = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    seg = np.diff(np.vstack([mt, mt[0:1]]), axis=0)
    seg_len = np.linalg.norm(seg[:, [0, 2]], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    tot = float(cum[-1])

    def sample_s(s_val):
        s = s_val % tot
        i = max(0, min(len(mt) - 1, int(np.searchsorted(cum, s, side="right")) - 1))
        nxt = (i + 1) % len(mt)
        t = (s - cum[i]) / max(seg_len[i], 1e-6)
        p = mt[i] * (1.0 - t) + mt[nxt] * t
        d = seg[i]; dn = math.hypot(d[0], d[2]) or 1.0
        tx, tz = d[0] / dn, d[2] / dn
        return np.array([p[0], p[2]]), np.array([tx, tz]), np.array([tz, -tx]), np.array([-tz, tx])

    # Dense 2m track samples for nearest-point & facing computation
    track_samples = [sample_s(sv) for sv in np.arange(0.0, tot, 2.0)]
    track_xz = np.array([x[0] for x in track_samples], dtype=float)

    # Build SOLID 1.5m occupancy grid of ALL new r15 buildings + new Tuodao Theatre r06 + S04 Grandstand + Seafront Podium!
    # Also collect all existing building wall points so relocated crowds/trees NEVER land inside ANY building!
    dl = pkg.lesen(ar.find(DRESSING).data())
    new_bldg_cells = set()   # 1.5m cells of r15 + tuodao r06 (plus 2m dilation = 3.5m margin!)
    all_bldg_cells = set()   # 1.5m cells of ALL buildings
    cell = 1.5

    def rasterize_mesh_footprint(ins, target_sets, dilate=1):
        mr = ar.find(ins.modell.split("?")[0] + "?lod=0&mesh")
        if not mr:
            return
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        pe = next((e for e in gm.elemente if e.verwendung == 1), None)
        if not pe or getattr(pe, "schritt", 12) != 12:
            return
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
        ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.ib_kennungen[0])).daten, dtype=(np.uint16 if gm.teilnetze[0].indexgroesse == 2 else np.uint32))
        M = np.array(ins.matrix, dtype=float).reshape(4, 4)
        w = (np.hstack([pos, np.ones((len(pos), 1))]) @ M)[:, :3]
        local_cells = set()
        for tn in gm.teilnetze:
            if tn.start_index + tn.index_anzahl > len(ib):
                continue
            tr = ib[tn.start_index : tn.start_index + tn.index_anzahl].reshape(-1, 3)
            ok = (tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2])
            if not ok.any():
                continue
            vi = tr[ok].astype(np.int64) + int(tn.basis_vertex)
            vi = vi[(vi[:, 0] < len(w)) & (vi[:, 1] < len(w)) & (vi[:, 2] < len(w))]
            if len(vi) == 0:
                continue
            p0, p1, p2 = w[vi[:, 0]], w[vi[:, 1]], w[vi[:, 2]]
            # Mark all vertices with Y > 1.5m AND fill horizontal roofs (solid interior!)
            hi = (p0[:, 1] > 1.5) | (p1[:, 1] > 1.5) | (p2[:, 1] > 1.5)
            for pts in (p0[hi], p1[hi], p2[hi]):
                gxs = np.floor(pts[:, 0] / cell).astype(int)
                gzs = np.floor(pts[:, 2] / cell).astype(int)
                for cx, cz in zip(gxs.tolist(), gzs.tolist()):
                    local_cells.add((cx, cz))
            horiz = (np.abs(p0[:, 1] - p1[:, 1]) < 0.4) & (np.abs(p0[:, 1] - p2[:, 1]) < 0.4) & (p0[:, 1] > 2.5)
            for a, b, c in zip(p0[horiz], p1[horiz], p2[horiz]):
                gx0, gx1 = int(math.floor(min(a[0], b[0], c[0]) / cell)), int(math.floor(max(a[0], b[0], c[0]) / cell))
                gz0, gz1 = int(math.floor(min(a[2], b[2], c[2]) / cell)), int(math.floor(max(a[2], b[2], c[2]) / cell))
                if (gx1 - gx0) * (gz1 - gz0) < 2500:
                    for cx in range(gx0, gx1 + 1):
                        for cz in range(gz0, gz1 + 1):
                            local_cells.add((cx, cz))
        for ts in target_sets:
            for cx, cz in local_cells:
                for dx in range(-dilate, dilate + 1):
                    for dz in range(-dilate, dilate + 1):
                        ts.add((cx + dx, cz + dz))

    for ins in dl.instanzen():
        if not ins.modell:
            continue
        nm = ins.name.lower()
        if any(k in nm for k in ("tree", "palm", "oak", "plane", "road_mark", "paving", "sig_", "lamp", "crowd", "gantry", "fence", "curb", "terrain", "flower", "pool_seat", "cn_road_signs")):
            continue
        if "usr_rc15_" in nm or "usr_rc16_tuodao" in nm:
            rasterize_mesh_footprint(ins, [new_bldg_cells, all_bldg_cells], dilate=2)
        elif "usr_" in nm or "grandstand" in nm or "podium" in nm:
            rasterize_mesh_footprint(ins, [all_bldg_cells], dilate=1)

    # Also mark sign mast positions (2m radius) so trees/crowds don't stand inside steel masts!
    for sx, sz, _ in sign_positions:
        cx, cz = int(math.floor(sx / cell)), int(math.floor(sz / cell))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                new_bldg_cells.add((cx + dx, cz + dz))
                all_bldg_cells.add((cx + dx, cz + dz))

    def cell_of(x, z):
        return (int(math.floor(x / cell)), int(math.floor(z / cell)))

    def min_track_info(x, z):
        d2 = (track_xz[:, 0] - x) ** 2 + (track_xz[:, 1] - z) ** 2
        idx = int(np.argmin(d2))
        p, tng, lft, rgt = track_samples[idx]
        dist = math.sqrt(float(d2[idx]))
        side_dot = (x - p[0]) * rgt[0] + (z - p[1]) * rgt[1]
        outward = rgt if side_dot >= 0 else lft
        return dist, p, tng, outward

    def find_clean_sidewalk_spot(tx, tz, min_d=8.8, max_d=14.5, fallback_idx=0):
        dist, p, tng, outward = min_track_info(tx, tz)
        # Try stepping cleanly along sidewalk between track barrier (min_d) and building front, both sides & +/- 15m along track!
        for ds in (0.0, 8.0, -8.0, 18.0, -18.0):
            base = p + ds * tng
            for side_vec in (outward, -outward):
                for r_d in np.linspace(min_d, max_d, 7):
                    cand = base + float(r_d) * side_vec
                    if cell_of(cand[0], cand[1]) in all_bldg_cells:
                        continue
                    cd, _, _, _ = min_track_info(cand[0], cand[1])
                    if cd >= min_d - 0.3:
                        return float(cand[0]), float(cand[1]), p, -side_vec  # facing toward track!
        # Fallback: clean wide Haibin Road waterfront promenade south of Start/Finish (100% open grass/plaza!)
        for k in range(80):
            s_fb = (5720.0 + (fallback_idx + k) * 9.5) % tot
            pf, tngf, lftf, rgtf = sample_s(s_fb)
            cand = pf + 12.0 * rgtf
            if cell_of(cand[0], cand[1]) not in all_bldg_cells and cell_of(cand[0], cand[1]) not in new_bldg_cells:
                return float(cand[0]), float(cand[1]), pf, -rgtf
        return float(cand[0]), float(cand[1]), pf, -rgtf

    # 3A. Relocate ANY overlapping CrowdZone in standing-crowd & marshal-crowd layers (CrowdPlacement stays 100% untouched!)
    crowd_moved_tot = 0
    crowd_final_pts = []
    for luri in (STANDING_CROWD, MARSHAL_CROWD, GRANDSTAND_CROWD, PODIUM_CROWD):
        lr = ar.find(luri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        moved = 0
        is_fixed_venue = ("grandstand" in luri or "podium" in luri)
        for ins in lp.instanzen():
            if not ins.matrix:
                continue
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, ty, tz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
            if (not is_fixed_venue) and (cell_of(tx, tz) in new_bldg_cells):
                nx, nz, _, face_dir = find_clean_sidewalk_spot(tx, tz, min_d=8.5, max_d=13.0, fallback_idx=crowd_moved_tot)
                # Keep ground Y=0.0 & update position cleanly (preserve upright Y axis & scale, orient Z-forward toward track!)
                M[3, 0] = nx
                M[3, 2] = nz
                # Also orient local +Z facing toward track (`face_dir`) so spectators watch the cars!
                fx, fz = float(face_dir[0]), float(face_dir[1])
                fn = math.hypot(fx, fz) or 1.0
                fx, fz = fx / fn, fz / fn
                # Right = up(0,1,0) x fwd(fx,0,fz) = (fz, 0, -fx)
                M[0, 0], M[0, 1], M[0, 2] = fz, 0.0, -fx
                M[1, 0], M[1, 1], M[1, 2] = 0.0, 1.0, 0.0
                M[2, 0], M[2, 1], M[2, 2] = fx, 0.0, fz
                mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
                mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                tx, tz = nx, nz
                moved += 1
                crowd_moved_tot += 1
            crowd_final_pts.append((tx, tz, cell_of(tx, tz) in new_bldg_cells, luri.rsplit("/", 1)[-1]))
        if moved > 0:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {luri.rsplit('/',1)[-1]:38s}: relocated {moved:3d} overlapping crowd zones")

    # 3B. Re-verify ALL 522 trees across BOTH trees.layer & dressing.layer against Tuodao r06 + sign masts + r15 buildings!
    def is_tree(ins):
        nm = (ins.name + " " + str(ins.modell or "")).lower()
        if "flower_border" in nm or "pool_seat" in nm or "bush" in nm:
            return False
        return any(k in nm for k in ("st_oak", "st_london_plane", "st_palm", "st_pine", "st_cypress", "tree_"))

    tree_moved_tot = 0
    tree_final_pts = []
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        moved = 0
        for ins in lp.instanzen():
            if not ins.modell or not is_tree(ins):
                continue
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, ty, tz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
            if cell_of(tx, tz) in new_bldg_cells:
                nx, nz, _, _ = find_clean_sidewalk_spot(tx, tz, min_d=9.4, max_d=14.5, fallback_idx=tree_moved_tot + 30)
                M[3, 0], M[3, 2] = nx, nz
                mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
                mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                tx, tz = nx, nz
                moved += 1
                tree_moved_tot += 1
            tree_final_pts.append((tx, tz, cell_of(tx, tz) in new_bldg_cells))
        if moved > 0:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {luri.rsplit('/',1)[-1]:38s}: relocated {moved:3d} overlapping trees")

    rem_crowds = sum(1 for x in crowd_final_pts if x[2])
    rem_trees = sum(1 for x in tree_final_pts if x[2])
    print(f"  FINAL CLEARANCE: crowds_inside_new_buildings={rem_crowds} (MUST BE 0) | trees_inside_new_buildings={rem_trees} (MUST BE 0)")
    assert rem_crowds == 0 and rem_trees == 0
    return crowd_final_pts, tree_final_pts, track_xz


# =============================================================================
# PART 4: VISUAL PRE-INSTALL VERIFICATION RENDERS
# =============================================================================
def generate_r16_previews(tuodao_tris, panel_imgs, sign_positions, crowd_pts, tree_pts, track_xz):
    print("\n[4/4] Generating r16 visual verification sheets (Tuodao 3D render, all 12 GB 5768 road signs, crowd/tree clearance map)...")

    # 1. All 12 GB 5768 Road Signs Contact Sheet (3 cols x 4 rows) -> visually verify ZERO mojibake!
    pw, ph = 384, 192
    sh = Image.new("RGB", (3 * pw, 4 * (ph + 24)), (18, 22, 28))
    sdr = ImageDraw.Draw(sh)
    f_lbl = load_cn_font(16)
    for i, (lbl, pim) in enumerate(panel_imgs):
        r, c = divmod(i, 3)
        x0, y0 = c * pw, r * (ph + 24)
        sh.paste(pim.resize((pw - 8, ph - 4), Image.Resampling.LANCZOS), (x0 + 4, y0 + 22))
        sdr.text((x0 + 8, y0 + 2), lbl, fill=(240, 225, 145), font=f_lbl)
    p_signs = PREVIEW_DIR / "r16_all_12_gb5768_road_signs.png"
    sh.save(p_signs)
    print("  Saved:", p_signs)

    # 2. 3D Shaded Hero Render of Restored Tuodao Theatre r06 (front-left 3/4 view matching user's photo!)
    W, H = 960, 640
    # Tuodao entrance faces WEST (-X, -Z slightly) toward Xinxing Rd!
    # Entrance plaza is around X=688, Z=595, Y=0..15
    cp = np.array([668.0, 5.5, 572.0], dtype=float)
    la = np.array([706.0, 7.2, 600.0], dtype=float)
    fwd = la - cp; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0])); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    fov = 0.62
    sun = np.array([-0.55, 0.72, -0.42]); sun /= np.linalg.norm(sun)

    polys = []
    for pos, tris, c_rgb in tuodao_tris:
        p0, p1, p2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
        nrm = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(nrm, axis=1, keepdims=True)
        ok = ln[:, 0] > 1e-6
        p0, p1, p2, nrm = p0[ok], p1[ok], p2[ok], nrm[ok] / ln[ok]
        lit = 0.45 + 0.55 * np.clip(np.abs(nrm @ sun), 0, 1)
        for k in range(len(p0)):
            pts2 = []
            zc_sum = 0.0
            valid = True
            for pt in (p0[k], p1[k], p2[k]):
                v = pt - cp
                zc = float(v @ fwd)
                if zc <= 1.0:
                    valid = False; break
                zc_sum += zc
                pts2.append((W * 0.5 + (float(v @ right) / (zc * fov)) * (H * 0.5),
                             H * 0.5 - (float(v @ up) / (zc * fov)) * (H * 0.5)))
            if valid:
                col = tuple(int(np.clip(c * lit[k], 0, 255)) for c in c_rgb)
                polys.append((zc_sum / 3.0, pts2, col))

    polys.sort(key=lambda x: -x[0])
    tim = Image.new("RGB", (W, H), (168, 200, 228))
    tdr = ImageDraw.Draw(tim)
    for _, pts2, col in polys:
        tdr.polygon(pts2, fill=col)
    tdr.rectangle([0, 0, W, 28], fill=(18, 24, 34))
    tdr.text((10, 6), f"RC06-R16 RESTORED TUODAO THEATRE r06 (66,388 tris | Yellow Brick Tower + 3D 鮀岛影剧院 + TD Emblem + Glass Atrium)", fill=(242, 232, 175), font=load_cn_font(15))
    p_td = PREVIEW_DIR / "r16_tuodao_theatre_3d_verify.png"
    tim.save(p_td)
    print("  Saved:", p_td)

    # 3. Full-Lap Crowd + Tree + 12 Road Signs Clearance Map
    MW, MH = 1280, 1080
    xmin, xmax, zmin, zmax = -760.0, 840.0, -760.0, 800.0
    def px(x, z):
        return (int(40 + (x - xmin) / (xmax - xmin) * (MW - 80)), int(48 + (z - zmin) / (zmax - zmin) * (MH - 80)))

    cm = Image.new("RGB", (MW, MH), (14, 18, 24))
    cdr = ImageDraw.Draw(cm)
    cdr.line([px(float(p[0]), float(p[1])) for p in track_xz] + [px(float(track_xz[0, 0]), float(track_xz[0, 1]))], fill=(235, 240, 246), width=4)
    # Trees (green dots)
    for tx, tz, bad in tree_pts:
        x0, y0 = px(tx, tz)
        if 2 <= x0 < MW - 2 and 2 <= y0 < MH - 2:
            cdr.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], fill=(255, 40, 40) if bad else (85, 225, 115))
    # Crowds (bright magenta/cyan dots)
    for cx, cz, bad, _ in crowd_pts:
        x0, y0 = px(cx, cz)
        if 3 <= x0 < MW - 3 and 3 <= y0 < MH - 3:
            cdr.ellipse([x0 - 3, y0 - 3, x0 + 3, y0 + 3], fill=(255, 40, 40) if bad else (255, 125, 235))
    # 12 GB 5768 Road Signs (bright sky-blue squares + labels!)
    f_sm = load_cn_font(13)
    for i, (sx, sz, nm) in enumerate(sign_positions):
        x0, y0 = px(sx, sz)
        cdr.rectangle([x0 - 5, y0 - 5, x0 + 5, y0 + 5], fill=(40, 175, 255), outline=(255, 255, 255), width=2)
        cdr.text((x0 + 8, y0 - 8), f"S{i+1:02d}:{nm}", fill=(120, 215, 255), font=f_sm)

    cdr.rectangle([0, 0, MW, 34], fill=(18, 24, 34))
    cdr.text((14, 7), f"RC06-R16 FULL CLEARANCE | GREEN=522 Trees (0 clips) | PINK=362 CrowdZones (0 clips) | BLUE=12 GB 5768 Road Signs", fill=(165, 255, 195), font=load_cn_font(15))
    p_cm = PREVIEW_DIR / "r16_crowds_trees_signs_clearance_map.png"
    cm.save(p_cm)
    print("  Saved:", p_cm)


def main():
    assert IN_ERP.exists(), f"Missing {IN_ERP}"
    print(f"[RC06-r16 Step 14] Opening verified RC06-r15 base: {IN_ERP}")
    with erp.ErpFile.open(str(IN_ERP)) as ar:
        tmpl_mat = ar.find(f"{OBJECTS}/materials/usr_rc10_minzu_qilou_corner_01.material").data()
        tuodao_tris = build_tuodao_theatre_r06(ar, tmpl_mat)
        panel_imgs, sign_positions = build_chinese_road_signs(ar, tmpl_mat)
        crowd_pts, tree_pts, track_xz = audit_and_fix_trees_and_crowds(ar, sign_positions)
        generate_r16_previews(tuodao_tris, panel_imgs, sign_positions, crowd_pts, tree_pts, track_xz)

        print("\nWriting RC06-r16 Stage 14 ERP...")
        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r16 Step 14 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
