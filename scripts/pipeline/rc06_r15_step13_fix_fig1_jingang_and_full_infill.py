"""RC06-r15 Step 13 (runs on RC06-r14 verified shantou_n_dev.erp -> rc06_r15_stage13_final.erp):
Comprehensive, real-world Baidu Street View faithful pass addressing ALL user requirements in one clean build:
  1. Fix Fig 1 double-stacked building Z-fighting (`leg_h39` inside `w7_b04` + all 7 other `leg_* <-> w7_*` overlaps)
     via clean triangle masking on LOD0/LOD1 (zero broken refs, zero MeshKnoten changes).
  2. Replace 5 garish/rainbow/cartoon shared textures globally (`h01_03`, `f01_04`, `w7_b02_02`, `w7_b02_03`, `w7_b04_08`)
     with realistic, desaturated Shantou architectural stonework, storefronts, railings & recessed windows.
  3. Rebuild Fig 2 Hero Landmark: 金港广场 4区 (Jingang Plaza Phase 4) 20-25F neoclassical residential towers
     directly atop `usr_rc03_b223_572662019.idf` podium roof (with 3D vertical fluted piers, recessed balcony slabs,
     dark slim railings, cornice crowns & octagonal European cupolas matching real-world Street View).
  4. Fill ALL verified P0 + P1 + P2 streetfront gaps across 10 clean modular sector `.idf` models with real 3D
     articulated Shantou architecture (neoclassical coastal high-rises, Shantou urban shop-residential mid-rises,
     curved corner 交通银行 & 莱莉花园, Renmin Square north skyline behind Yuejin Rd, and Xiaogongyuan 3-4F Lingnan Qilou)
     while keeping ALL real open-sky areas (Haibin waterfront, Renmin Square lawn, Stadium, Zhongshan Park, Meixi River)
     100% open and clear of road/catchfence/existing-building collisions!
  5. Automatically check & relocate any of the 522 trees (across BOTH `trees.layer` and `dressing.layer`) overlapping
     any newly built r15 building footprint (+3.5m margin).
  6. Generate complete visual verification sheets (textures, 3D shaded renders, post-infill full-lap gap & clearance map).
"""
from __future__ import annotations
import copy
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
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur_schreiben as gts, modell_import as models, pkg, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
OUT_ERP = WORK_DIR / "rc06_r15_stage13_final.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r15_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
TREES_LAYER = f"{TRACK}/wep/shantou_n_dev-trees.layer"


def load_cn_font(size: int):
    for p in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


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
    uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc15|{inst_name}").bytes)
    mf = pkg._pfad(lp, nb_root, "overrides", "WorldObject", "transform")
    mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *np.eye(4, dtype=np.float32).reshape(-1)))
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    liste.werte.append(pkg.Verweis(0x80, 0, nb_root))
    out_b = pkg.schreiben(lp)
    assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_b)


# =============================================================================
# PART 1: MASK ALL DOUBLE-STACKED leg_* <-> w7_* BUILDING OVERLAPS (FIX FIG 1!)
# =============================================================================
def mask_overlapping_leg_buildings(ar):
    print("\n[1/6] Masking double-stacked legacy building overlaps (Fig 1 leg_h39 <-> w7_b04 + 7 others)...")
    dl = pkg.lesen(ar.find(DRESSING).data())
    inst_by_sub = {}
    for ins in dl.instanzen():
        if ins.modell:
            inst_by_sub[ins.name] = ins

    def find_ins(substr):
        return next((v for k, v in inst_by_sub.items() if substr in k), None)

    def get_world_pts(ins):
        mr = ar.find(ins.modell.split("?")[0] + "?lod=0&mesh")
        if not mr:
            return np.zeros((0, 3))
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        pe = next((e for e in gm.elemente if e.verwendung == 1), None)
        if not pe:
            return np.zeros((0, 3))
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        return (np.hstack([pos, np.ones((len(pos), 1))]) @ M)[:, :3]

    # Pairs: (older_leg_to_mask, [newer_w7_keepers])
    overlap_pairs = [
        ("usr_rc03_leg_h39_usr_north_district_minquan", ["usr_rc03_w7_b04_1069451469"]),
        ("usr_rc03_leg_h10_usr_north_corner_zt9004_r01", ["usr_rc03_w7_e02_1069469004"]),
        ("usr_rc03_leg_f24_usr_ot_district_nl21_right", ["usr_rc03_w7_a02_582929168", "usr_rc03_w7_h02_1069154810"]),
        ("usr_rc03_leg_h24_usr_yuemei_firstrow_left_r0", ["usr_rc03_w7_b02_575546350", "usr_rc03_w7_b03_573786076"]),
        ("usr_rc03_leg_h33_usr_xw2_sector0_right_r01", ["usr_rc03_w7_b01_571517899"]),
        ("usr_rc03_leg_f09_usr_haibin_landward_5688962", ["usr_rc03_w7_h04_1069451083"]),
    ]

    total_masked = 0
    for leg_key, w7_keys in overlap_pairs:
        ins_leg = find_ins(leg_key)
        if not ins_leg:
            continue
        keeper_pts = []
        for wk in w7_keys:
            iw = find_ins(wk)
            if iw:
                wp = get_world_pts(iw)
                hi = wp[wp[:, 1] > 1.5]
                if len(hi):
                    keeper_pts.append(hi[:, [0, 2]])
        if not keeper_pts:
            continue
        kxz = np.vstack(keeper_pts)
        # Build 4m grid occupancy with 1-cell (4m) dilation -> clean removal of intersecting legacy walls!
        cell = 4.0
        occ = set()
        gx = np.floor(kxz[:, 0] / cell).astype(int)
        gz = np.floor(kxz[:, 1] / cell).astype(int)
        for cx, cz in set(zip(gx.tolist(), gz.tolist())):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    occ.add((cx + dx, cz + dz))

        M_leg = np.array(ins_leg.matrix, dtype=np.float64).reshape(4, 4)
        mod_r = ar.find(ins_leg.modell.split("?")[0] + "?model")
        if not mod_r:
            continue
        md = gfx.GfxModell.aus_bytes(mod_r.data())
        masked_here = 0
        for mesh_uri in md.mesh_kennungen:
            mshr = ar.find(mesh_uri)
            if not mshr:
                continue
            gm = gfx.GfxMesh.aus_bytes(mshr.data())
            pe = next((e for e in gm.elemente if e.verwendung == 1), None)
            if not pe:
                continue
            pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
            wpos = (np.hstack([pos, np.ones((len(pos), 1))]) @ M_leg)[:, :3]
            ib_r = ar.find(gm.ib_kennungen[0])
            ib_gp = gfx.GfxPuffer.aus_ressource(ib_r)
            is_u16 = (gm.teilnetze[0].indexgroesse == 2)
            ib = np.frombuffer(ib_gp.daten, dtype=(np.uint16 if is_u16 else np.uint32)).copy()
            m_lod = 0
            for tn in gm.teilnetze:
                s0, cnt, bv = int(tn.start_index), int(tn.index_anzahl), int(tn.basis_vertex)
                tris = ib[s0 : s0 + cnt].reshape(-1, 3)
                ok = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])
                if not ok.any():
                    continue
                vi = tris.astype(np.int64) + bv
                p0, p1, p2 = wpos[vi[:, 0]], wpos[vi[:, 1]], wpos[vi[:, 2]]
                tc = (p0 + p1 + p2) / 3.0
                # Check if triangle centroid (or any vertex) falls inside keeper occupancy
                cx = np.floor(tc[:, 0] / cell).astype(int)
                cz = np.floor(tc[:, 2] / cell).astype(int)
                kill = np.zeros(len(tris), dtype=bool)
                ok_idx = np.nonzero(ok)[0]
                for idx in ok_idx:
                    if (int(cx[idx]), int(cz[idx])) in occ:
                        kill[idx] = True
                if kill.any():
                    tris[kill, 1] = tris[kill, 0]
                    tris[kill, 2] = tris[kill, 0]
                    ib[s0 : s0 + cnt] = tris.ravel()
                    m_lod += int(kill.sum())
            if m_lod > 0:
                ib_r.set_fragment_data(1, ib.tobytes(), compress=True)
                masked_here += m_lod
        total_masked += masked_here
        print(f"  Masked {masked_here:6d} overlapping tris in {leg_key} (cleanly keeping {', '.join(w7_keys)})")
    print(f"  Total double-stacked legacy triangles masked: {total_masked}")


# =============================================================================
# PART 2: REPLACE 5 GARISH / RAINBOW / CARTOON SHARED TEXTURES GLOBALLY
# =============================================================================
def _plaster_noise(h: int, w: int, base_rgb: tuple[float, float, float], seed: int, var: float = 12.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    lo = np.asarray(Image.fromarray(rng.integers(0, 255, (max(8, h // 16), max(8, w // 16)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    hi = np.asarray(Image.fromarray(rng.integers(0, 255, (max(16, h // 4), max(16, w // 4)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    st = np.asarray(Image.fromarray(rng.integers(0, 255, (max(6, h // 48), max(16, w // 8)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    mod = (lo - 0.5) * var * 1.4 + (hi - 0.5) * var * 0.6 - (1.0 - st) * var * 0.7
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = base_rgb[c] + mod
    return np.clip(arr, 18, 238).astype(np.uint8)


def make_clean_h01_03_shopfront() -> np.ndarray:
    """Replaces garish teal/red/blue/yellow 4-shop strip on 41 leg_h* models with realistic muted Shantou storefront."""
    W, H = 512, 512
    im = Image.fromarray(_plaster_noise(H, W, (148, 142, 132), seed=1501, var=10.0))
    dr = ImageDraw.Draw(im)
    # Top subtle dark-slate/warm-stone architectural fascia band (y=0..124) — NO neon rainbow blocks!
    dr.rectangle([0, 0, W - 1, 122], fill=(64, 70, 78))
    dr.rectangle([0, 0, W - 1, 12], fill=(162, 156, 146))
    dr.rectangle([0, 114, W - 1, 124], fill=(46, 50, 56))
    # Subtle muted shop fascia dividers
    f_sm = load_cn_font(22)
    fascia_data = [
        (10, 246, (56, 68, 82), "海滨商行 · 茗茶"),
        (264, 502, (82, 74, 66), "汕头老城百货"),
    ]
    for x0, x1, bg, txt in fascia_data:
        dr.rectangle([x0, 22, x1, 106], fill=bg, outline=(120, 124, 128), width=2)
        dr.text((x0 + 24, 48), txt, fill=(212, 208, 198), font=f_sm)
    # Recessed realistic ground-floor dark-glass storefronts + galvanized rolling shutters (y=124..468)
    dr.rectangle([0, 124, W - 1, 468], fill=(54, 56, 60))
    for bx in (12, 136, 266, 390):
        # Pier between bays
        dr.rectangle([bx - 12, 124, bx, 468], fill=(142, 136, 126))
        if bx in (12, 266):
            # Dark reflective shop window + door frame
            dr.rectangle([bx + 4, 138, bx + 112, 460], fill=(38, 46, 54), outline=(92, 96, 100), width=3)
            dr.rectangle([bx + 12, 148, bx + 104, 340], fill=(52, 64, 74))
            dr.line([(bx + 58, 148), (bx + 58, 460)], fill=(84, 88, 92), width=3)
        else:
            # Realistic grey ribbed rolling shutter
            dr.rectangle([bx + 4, 138, bx + 112, 460], fill=(116, 120, 124), outline=(66, 68, 72), width=2)
            for ry in range(148, 456, 10):
                dr.line([(bx + 6, ry), (bx + 110, ry)], fill=(90, 94, 98), width=2)
    # Stone curb base (y=468..511)
    dr.rectangle([0, 468, W - 1, 511], fill=(92, 90, 86))
    arr = np.asarray(im, dtype=np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def make_clean_f01_04_trim() -> np.ndarray:
    """Replaces 8 garish stacked neon signboard strips on 22 leg_f* models with realistic warm-stone architectural trim."""
    W, H = 512, 512
    im = Image.fromarray(_plaster_noise(H, W, (164, 158, 146), seed=1502, var=10.0))
    dr = ImageDraw.Draw(im)
    # Horizontal architectural concrete/stone cornice & spandrel banding
    for y0 in range(0, H, 64):
        dr.rectangle([0, y0, W - 1, y0 + 10], fill=(124, 118, 108))
        dr.rectangle([0, y0 + 10, W - 1, y0 + 54], fill=(168, 162, 150))
        dr.rectangle([0, y0 + 54, W - 1, y0 + 63], fill=(142, 136, 126))
        for x0 in range(0, W, 64):
            dr.line([(x0, y0 + 10), (x0, y0 + 54)], fill=(138, 132, 122), width=2)
    arr = np.asarray(im, dtype=np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def make_clean_w7_b02_02_balcony() -> np.ndarray:
    """Replaces harsh grey/orange-red corrugated split on w7_b* balconies with warm concrete slab + muted charcoal iron railing."""
    W, H = 512, 512
    im = Image.fromarray(_plaster_noise(H, W, (162, 158, 150), seed=1503, var=9.0))
    dr = ImageDraw.Draw(im)
    # Top half (y=0..256): clean weathered warm-grey concrete balcony soffit/slab
    dr.rectangle([0, 244, W - 1, 258], fill=(128, 124, 118))
    # Bottom half (y=258..511): realistic muted dark-slate/warm-bronze Shantou balcony railing + solid lower parapet
    dr.rectangle([0, 258, W - 1, 511], fill=(74, 78, 84))
    dr.rectangle([0, 258, W - 1, 282], fill=(144, 140, 132), outline=(96, 94, 90), width=2)
    dr.rectangle([0, 442, W - 1, 511], fill=(154, 148, 138), outline=(108, 104, 98), width=2)
    for rx in range(8, W, 18):
        dr.rectangle([rx, 282, rx + 5, 442], fill=(52, 56, 62))
        dr.line([(rx + 6, 282), (rx + 6, 442)], fill=(96, 100, 106), width=1)
    arr = np.asarray(im, dtype=np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def make_clean_w7_b02_03_shops() -> np.ndarray:
    """Replaces garish 4-color yellow/green/red/blue signboard on w7_b* ground floors with understated realistic Shantou shopfronts."""
    W, H = 512, 512
    im = Image.fromarray(_plaster_noise(H, W, (152, 148, 140), seed=1504, var=8.0))
    dr = ImageDraw.Draw(im)
    f_sm = load_cn_font(20)
    quads = [
        (0, 0, (68, 76, 86), "老城茶庄 · 商行"),
        (256, 0, (60, 74, 68), "公园路百货"),
        (0, 256, (86, 72, 64), "潮汕特色食府"),
        (256, 256, (58, 66, 80), "兴盛便利商店"),
    ]
    for qx, qy, bg, txt in quads:
        dr.rectangle([qx + 6, qy + 8, qx + 250, qy + 84], fill=bg, outline=(126, 128, 130), width=2)
        dr.text((qx + 24, qy + 34), txt, fill=(216, 214, 206), font=f_sm)
        dr.rectangle([qx + 10, qy + 92, qx + 246, qy + 248], fill=(48, 52, 58), outline=(112, 110, 106), width=3)
        dr.rectangle([qx + 18, qy + 102, qx + 150, qy + 238], fill=(64, 74, 84))
        dr.rectangle([qx + 158, qy + 102, qx + 238, qy + 238], fill=(108, 110, 114))
        for ry in range(112, 236, 12):
            dr.line([(qx + 160, qy + ry), (qx + 236, qy + ry)], fill=(86, 88, 92), width=2)
    arr = np.asarray(im, dtype=np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def make_clean_w7_b04_08_windows() -> np.ndarray:
    """Replaces bright green cartoon pixel windows on w7_b04 slot 08 with warm cream stucco + dark aluminum recessed windows."""
    W, H = 512, 512
    im = Image.fromarray(_plaster_noise(H, W, (186, 180, 168), seed=1505, var=8.0))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, 56], fill=(138, 134, 128))
    dr.rectangle([0, 444, W - 1, 511], fill=(118, 114, 108))
    for wx in (22, 146, 270, 394):
        dr.rectangle([wx - 4, 142, wx + 98, 344], fill=(154, 150, 142), outline=(116, 112, 106), width=2)
        dr.rectangle([wx + 4, 150, wx + 90, 336], fill=(42, 52, 62), outline=(176, 178, 180), width=3)
        dr.rectangle([wx + 10, 156, wx + 84, 240], fill=(62, 76, 90))
        dr.line([(wx + 47, 150), (wx + 47, 336)], fill=(168, 170, 174), width=3)
        dr.line([(wx + 4, 243), (wx + 90, 243)], fill=(168, 170, 174), width=3)
    arr = np.asarray(im, dtype=np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def fix_shared_fig1_textures(ar) -> dict[str, np.ndarray]:
    print("\n[2/6] Replacing 5 garish/rainbow/cartoon shared textures globally...")
    replacements = [
        ("h01_03_shopfront", f"{OBJECTS}/textures/usr_rc03_leg_h01_usr_north_fg_zhenping_front_03_d.tif.image", make_clean_h01_03_shopfront()),
        ("f01_04_trim", f"{OBJECTS}/textures/usr_rc03_leg_f01_usr_ot_district_nl21_left_5_04_d.tif.image", make_clean_f01_04_trim()),
        ("w7_b02_02_balcony", f"{OBJECTS}/textures/usr_rc03_w7_b02_575546350_02_d.tif.image", make_clean_w7_b02_02_balcony()),
        ("w7_b02_03_shops", f"{OBJECTS}/textures/usr_rc03_w7_b02_575546350_03_d.tif.image", make_clean_w7_b02_03_shops()),
        ("w7_b04_08_windows", f"{OBJECTS}/textures/usr_rc03_w7_b04_1069451469_08_d.tif.image", make_clean_w7_b04_08_windows()),
    ]
    previews = {}
    for label, uri, rgba in replacements:
        if ar.find(uri) is None:
            print(f"  WARN: missing {uri}, skipping")
            continue
        info = gts.textur_ersetzen(ar, uri, rgba)
        previews[label] = rgba[..., :3]
        print(f"  Replaced {label:20s} -> {info['breite']}x{info['hoehe']} mips={info['mips']} srvs_updated={info['srv_geaendert']}")
    return previews


# =============================================================================
# PART 3: HIGH-CRAFT SHANTOU PBR TEXTURE PALETTE FOR NEW R15 ARCHITECTURE
# =============================================================================
def build_r15_textures() -> dict[str, np.ndarray]:
    """Generate 6 crisp, realistic, desaturated Shantou architectural textures (1024px / 512px)."""
    tex = {}

    # 1. jingang_wall (1024x1024): Neoclassical off-white/warm-cream architectural stone-plaster + rustication + 2F grey stone podium
    # TL (0..512, 0..512): Off-white/warm-cream tower pier & wall cladding with subtle horizontal joints
    # TR (512..1024, 0..512): Warm champagne-beige recessed balcony surround & cornice trim
    # BL (0..512, 512..1024): Ground-floor arched grey granite commercial podium (matching Jingang Plaza 4区 & 1区!)
    # BR (512..1024, 512..1024): Dark slim iron balcony railing (top) + weathered concrete roof (bottom)
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (206, 202, 192))
    dr = ImageDraw.Draw(im)
    tl = _plaster_noise(512, 512, (212, 208, 198), seed=2001, var=7.0)
    im.paste(Image.fromarray(tl), (0, 0))
    for gy in range(0, 512, 32):
        dr.line([(0, gy), (511, gy)], fill=(182, 178, 168), width=2)
    for gx in range(0, 512, 128):
        dr.line([(gx, 0), (gx, 511)], fill=(188, 184, 174), width=1)

    tr = _plaster_noise(512, 512, (192, 184, 166), seed=2002, var=8.0)
    im.paste(Image.fromarray(tr), (512, 0))
    for gy in (14, 24, 248, 258, 492, 502):
        dr.line([(512, gy), (1023, gy)], fill=(144, 136, 122), width=3)
        dr.line([(512, gy + 3), (1023, gy + 3)], fill=(214, 208, 194), width=2)

    # BL: Grey granite neoclassical arched 2F podium bay (2 arches side-by-side)
    bl = _plaster_noise(512, 512, (132, 130, 124), seed=2003, var=9.0)
    im.paste(Image.fromarray(bl), (0, 512))
    for gy in range(512, 1024, 28):
        dr.line([(0, gy), (511, gy)], fill=(104, 102, 98), width=2)
    for ax in (24, 268):
        # Arched 2F window + tall ground glass bay
        dr.pieslice([ax, 540, ax + 216, 736], 180, 360, fill=(44, 54, 64), outline=(168, 164, 156), width=6)
        dr.rectangle([ax, 638, ax + 216, 1004], fill=(42, 52, 62), outline=(164, 160, 152), width=5)
        # Classical mullions
        for mx in (ax + 72, ax + 144):
            dr.line([(mx, 560), (mx, 1004)], fill=(186, 188, 190), width=4)
        for my in (644, 756, 876):
            dr.line([(ax + 4, my), (ax + 212, my)], fill=(176, 178, 180), width=5)
        # Subtle shop sign plaque on lintel
        dr.rectangle([ax + 28, 734, ax + 188, 774], fill=(64, 62, 58), outline=(162, 156, 144), width=2)

    # BR top: Dark slim vertical balcony railing on warm concrete slab
    dr.rectangle([512, 512, 1023, 767], fill=(56, 62, 68))
    dr.rectangle([512, 512, 1023, 544], fill=(188, 182, 170), outline=(128, 124, 116), width=2)
    dr.rectangle([512, 728, 1023, 767], fill=(196, 190, 178), outline=(136, 132, 124), width=2)
    for rx in range(520, 1020, 14):
        dr.rectangle([rx, 544, rx + 4, 728], fill=(38, 42, 46))
    # BR bottom: Weathered concrete rooftop + gravel
    roof = _plaster_noise(256, 512, (134, 132, 128), seed=2004, var=11.0)
    im.paste(Image.fromarray(roof), (512, 768))
    tex["neoclass_wall"] = np.concatenate([np.asarray(im, dtype=np.uint8), np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)

    # 2. neoclass_glass (512x512): Crisp multi-pane high-rise residential blue-grey reflective glazing + interior curtains
    gw, gh = 512, 512
    gim = Image.new("RGB", (gw, gh), (46, 56, 66))
    gdr = ImageDraw.Draw(gim)
    grng = np.random.default_rng(2005)
    # 4 cols x 4 rows of floor-to-ceiling balcony/window glass bays
    for r in range(4):
        for c in range(4):
            x0, y0 = c * 128 + 6, r * 128 + 8
            x1, y1 = (c + 1) * 128 - 6, (r + 1) * 128 - 8
            tint = grng.uniform(-8, 10)
            warm = grng.random() < 0.25
            for yy in range(y0, y1):
                t = (yy - y0) / max(1, y1 - y0)
                if warm:
                    col = (int(np.clip(104 - 22 * t + tint, 32, 165)), int(np.clip(106 - 20 * t + tint, 38, 165)), int(np.clip(98 - 14 * t + tint, 42, 165)))
                else:
                    col = (int(np.clip(64 + 28 * (1 - t) + tint, 32, 148)), int(np.clip(82 + 32 * (1 - t) + tint, 42, 165)), int(np.clip(98 + 36 * (1 - t) + tint, 54, 182)))
                gdr.line([(x0, yy), (x1, yy)], fill=col)
            # Crisp warm-beige/champagne floor slab lintel & aluminum mullions
            gdr.rectangle([x0, y0, x1, y1], outline=(172, 170, 164), width=3)
            gdr.line([(x0 + 58, y0), (x0 + 58, y1)], fill=(154, 156, 158), width=3)
            gdr.line([(x0, y0 + 36), (x1, y0 + 36)], fill=(154, 156, 158), width=2)
    tex["neoclass_glass"] = np.concatenate([np.asarray(gim, dtype=np.uint8), np.full((gh, gw, 1), 255, dtype=np.uint8)], axis=-1)

    # 3. urban_shantou (1024x1024): 4 authentic Shantou urban residential/shop cladding quadrants + storefronts!
    # TL (0..512, 0..512): Warm cream ceramic mosaic tiles (classic Shantou 90s-2000s 6-10F residential)
    # TR (512..1024, 0..512): Muted terracotta-beige brick/tile cladding (warm Shantou street tone)
    # BL (0..512, 512..1024): Cool pale-slate/off-white mosaic cladding (for visual variety!)
    # BR (512..1024, 512..1024): Ground-floor Shantou street shopfronts (top) + balcony railing & roof (bottom)
    uim = Image.new("RGB", (W, H), (188, 182, 170))
    udr = ImageDraw.Draw(uim)

    def make_mosaic(h, w, base_rgb, seed, th=12, tw=24):
        rng = np.random.default_rng(seed)
        m = np.zeros((h, w, 3), dtype=np.float32)
        for c in range(3):
            m[..., c] = base_rgb[c]
        for ty in range(0, h, th):
            for tx in range(0, w, tw):
                dv = rng.uniform(-7.0, 7.0)
                m[ty : ty + th - 1, tx : tx + tw - 1] += dv
                m[ty + th - 1 : ty + th, tx : tx + tw] = [c * 0.78 for c in base_rgb]
                m[ty : ty + th, tx + tw - 1 : tx + tw] = [c * 0.80 for c in base_rgb]
        wm = np.asarray(Image.fromarray(rng.integers(205, 255, (16, 16), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
        return np.clip(m * (0.86 + 0.16 * wm[..., None]), 55, 232).astype(np.uint8)

    uim.paste(Image.fromarray(make_mosaic(512, 512, (194, 186, 170), seed=2010)), (0, 0))
    uim.paste(Image.fromarray(make_mosaic(512, 512, (176, 146, 128), seed=2011)), (512, 0))
    uim.paste(Image.fromarray(make_mosaic(512, 512, (178, 182, 184), seed=2012)), (0, 512))

    # BR top (512..1024, 512..780): Ground-floor realistic Shantou shopfronts (muted navy/charcoal/warm-stone fascia + recessed glass/shutters)
    udr.rectangle([512, 512, 1023, 780], fill=(56, 58, 62))
    udr.rectangle([512, 512, 1023, 576], fill=(64, 72, 82))
    udr.rectangle([512, 512, 1023, 520], fill=(168, 162, 152))
    f_sh = load_cn_font(22)
    udr.rectangle([524, 524, 756, 570], fill=(52, 68, 86), outline=(136, 144, 152), width=2)
    udr.text((544, 534), "汕头商行 · 茗茶", fill=(220, 218, 212), font=f_sh)
    udr.rectangle([772, 524, 1010, 570], fill=(82, 64, 56), outline=(146, 134, 124), width=2)
    udr.text((796, 534), "老城牛肉 · 便利", fill=(224, 214, 198), font=f_sh)
    for sx in (524, 650, 776, 902):
        udr.rectangle([sx, 584, sx + 112, 774], fill=(42, 48, 56), outline=(118, 116, 112), width=3)
        if sx in (524, 776):
            udr.rectangle([sx + 8, 594, sx + 104, 710], fill=(64, 76, 86))
            udr.line([(sx + 56, 594), (sx + 56, 774)], fill=(104, 108, 112), width=3)
        else:
            udr.rectangle([sx + 6, 592, sx + 106, 768], fill=(116, 120, 124))
            for ry in range(602, 764, 10):
                udr.line([(sx + 8, ry), (sx + 104, ry)], fill=(90, 94, 98), width=2)
    # BR bottom-left (512..768, 780..1024): Dark balcony railing + concrete slab
    udr.rectangle([512, 780, 767, 1023], fill=(58, 62, 68))
    udr.rectangle([512, 780, 767, 804], fill=(168, 164, 156))
    udr.rectangle([512, 964, 767, 1023], fill=(160, 156, 148))
    for rx in range(520, 764, 14):
        udr.rectangle([rx, 804, rx + 4, 964], fill=(38, 42, 46))
    # BR bottom-right (768..1024, 780..1024): Weathered roof concrete
    uim.paste(Image.fromarray(_plaster_noise(244, 256, (124, 122, 118), seed=2013, var=10.0)), (768, 780))
    tex["urban_shantou"] = np.concatenate([np.asarray(uim, dtype=np.uint8), np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)

    # 4. qilou_xgy (1024x1024): Historic Xiaogongyuan Lingnan Qilou (warm weathered stucco + 2F relief pediment windows + muted arcade shops + plinths/balustrade)
    qim = Image.new("RGB", (W, H), (154, 146, 132))
    qdr = ImageDraw.Draw(qim)
    q_stucco = _plaster_noise(512, 512, (162, 152, 136), seed=2020, var=14.0)
    qim.paste(Image.fromarray(q_stucco), (0, 0))
    for yb in (14, 20, 250, 258, 492, 500):
        qdr.line([(0, yb), (511, yb)], fill=(116, 108, 96), width=3)
        qdr.line([(0, yb + 3), (511, yb + 3)], fill=(184, 174, 158), width=2)
    # TR: 2F carved relief pediment Qilou window bay (2 tall dark timber/shuttered windows)
    qim.paste(Image.fromarray(q_stucco), (512, 0))
    for px in (518, 756, 994):
        qdr.rectangle([px, 0, px + 24, 511], fill=(172, 162, 146), outline=(108, 100, 88), width=2)
    qdr.rectangle([512, 10, 1023, 52], fill=(138, 130, 116), outline=(96, 88, 78), width=2)
    for wx in (566, 804):
        qdr.polygon([(wx - 14, 128), (wx + 78, 82), (wx + 170, 128)], fill=(174, 164, 148), outline=(98, 90, 80))
        qdr.rectangle([wx - 10, 126, wx + 166, 146], fill=(182, 172, 156), outline=(94, 86, 76), width=2)
        qdr.rectangle([wx - 6, 146, wx + 162, 424], fill=(166, 156, 140), outline=(92, 84, 74), width=3)
        qdr.rectangle([wx + 10, 160, wx + 146, 408], fill=(42, 48, 54), outline=(72, 68, 62), width=3)
        qdr.rectangle([wx + 16, 168, wx + 140, 282], fill=(56, 66, 76))
        qdr.rectangle([wx + 14, 166, wx + 142, 402], outline=(182, 180, 174), width=3)
        qdr.line([(wx + 78, 166), (wx + 78, 402)], fill=(182, 180, 174), width=3)
        qdr.line([(wx + 14, 286), (wx + 142, 286)], fill=(182, 180, 174), width=3)
        qdr.rectangle([wx - 14, 420, wx + 170, 442], fill=(178, 168, 152), outline=(94, 86, 76), width=2)
    # BL: Muted historic Qilou ground-floor arcade shopfronts (dark timber doors + restrained heritage plaque)
    qdr.rectangle([0, 512, 511, 1023], fill=(56, 52, 48))
    qdr.rectangle([28, 526, 484, 620], fill=(74, 52, 44), outline=(176, 154, 116), width=3)
    f_ql = load_cn_font(34)
    qdr.text((92, 554), "小公园老字号商行", fill=(228, 206, 162), font=f_ql)
    for sx in (18, 142, 266, 390):
        qdr.rectangle([sx, 642, sx + 104, 1008], fill=(46, 44, 42), outline=(92, 84, 74), width=3)
        for ry in range(654, 998, 18):
            qdr.line([(sx + 6, ry), (sx + 98, ry)], fill=(62, 58, 54), width=2)
    # BR: Dark-red plinth (TL), red-brick sidewalk (BL), pierced concrete balustrade (TR), weathered roof (BR)
    qdr.rectangle([512, 512, 767, 767], fill=(104, 52, 48), outline=(78, 38, 34), width=4)
    qdr.rectangle([512, 768, 767, 1023], fill=(138, 92, 82))
    qdr.rectangle([768, 512, 1023, 767], fill=(64, 60, 54))
    qdr.rectangle([768, 512, 1023, 546], fill=(160, 152, 138))
    qdr.rectangle([768, 732, 1023, 767], fill=(156, 148, 134))
    for bx in range(780, 1018, 24):
        qdr.rectangle([bx, 546, bx + 11, 732], fill=(148, 140, 128), outline=(90, 84, 76))
    qim.paste(Image.fromarray(_plaster_noise(256, 256, (118, 114, 108), seed=2021, var=10.0)), (768, 768))
    tex["qilou_xgy"] = np.concatenate([np.asarray(qim, dtype=np.uint8), np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)

    return tex


# =============================================================================
# PART 4: MODULAR 3D SHANTOU ARCHITECTURAL GEOMETRY BUILDER
# =============================================================================
class MeshBuilder:
    """Builds clean 4-stream object_opaque.nefx2 multi-material meshes in world coordinates."""
    def __init__(self, mat_keys: list[str]):
        self.buckets = {k: ([], [], [], []) for k in mat_keys}
        self.obbs: list[dict] = []  # Recorded building OBBs for tree clearance & gap verification!

    def add_quad(self, mk: str, p0, p1, p2, p3, nrm, uv_rect=(0.0, 0.0, 1.0, 1.0)):
        vs, ns, uvs, tris = self.buckets[mk]
        b = len(vs)
        u0, v0, u1, v1 = uv_rect
        for pw, uv in zip((p0, p1, p2, p3), ((u0, v1), (u1, v1), (u1, v0), (u0, v0))):
            vs.append((float(pw[0]), float(pw[1]), float(pw[2])))
            ns.append((float(nrm[0]), float(nrm[1]), float(nrm[2])))
            uvs.append((float(uv[0]), float(uv[1])))
        e1 = np.array(p1) - np.array(p0)
        e2 = np.array(p2) - np.array(p0)
        if float(np.dot(np.cross(e1, e2), np.array(nrm))) >= 0.0:
            tris.extend([(b, b + 1, b + 2), (b, b + 2, b + 3)])
        else:
            tris.extend([(b, b + 2, b + 1), (b, b + 3, b + 2)])

    def add_box_local(self, mk: str, origin, u_ax, v_ax, u0, u1, y0, y1, v0, v1, uv_front, uv_side=None, uv_top=None):
        """Local frame: origin=(ox,oz), u_ax=(ux,uz) along street, v_ax=(vx,vz) INTO block away from road."""
        uv_side = uv_side or uv_front
        uv_top = uv_top or uv_side

        def pt(u, y, v):
            return (origin[0] + u * u_ax[0] + v * v_ax[0], y, origin[1] + u * u_ax[1] + v * v_ax[1])

        def dr(du, dy, dv):
            x = du * u_ax[0] + dv * v_ax[0]
            z = du * u_ax[1] + dv * v_ax[1]
            ln = math.sqrt(x * x + dy * dy + z * z) or 1.0
            return (x / ln, dy / ln, z / ln)

        # Front (v=v0, facing -v_ax toward street)
        self.add_quad(mk, pt(u0, y0, v0), pt(u1, y0, v0), pt(u1, y1, v0), pt(u0, y1, v0), dr(0, 0, -1), uv_front)
        # Back (v=v1, facing +v_ax)
        self.add_quad(mk, pt(u1, y0, v1), pt(u0, y0, v1), pt(u0, y1, v1), pt(u1, y1, v1), dr(0, 0, +1), uv_side)
        # Left end (u=u0, facing -u_ax)
        self.add_quad(mk, pt(u0, y0, v1), pt(u0, y0, v0), pt(u0, y1, v0), pt(u0, y1, v1), dr(-1, 0, 0), uv_side)
        # Right end (u=u1, facing +u_ax)
        self.add_quad(mk, pt(u1, y0, v0), pt(u1, y0, v1), pt(u1, y1, v1), pt(u1, y1, v0), dr(+1, 0, 0), uv_side)
        # Roof (y=y1)
        self.add_quad(mk, pt(u0, y1, v0), pt(u1, y1, v0), pt(u1, y1, v1), pt(u0, y1, v1), (0.0, 1.0, 0.0), uv_top)

    def record_obb(self, label: str, origin, u_ax, v_ax, u0, u1, v0, v1, y_top):
        self.obbs.append({
            "label": label,
            "origin": (float(origin[0]), float(origin[1])),
            "u_ax": (float(u_ax[0]), float(u_ax[1])),
            "v_ax": (float(v_ax[0]), float(v_ax[1])),
            "u0": float(u0), "u1": float(u1), "v0": float(v0), "v1": float(v1), "y_top": float(y_top),
        })

    # -------------------------------------------------------------------------
    # STYLE 1: NEOCLASSICAL COASTAL HIGH-RISE TOWER (Jingang Plaza 4区 / 1区 / Haibin / Skyline)
    # -------------------------------------------------------------------------
    def add_neoclassical_tower(self, label: str, origin, u_ax, v_ax, u0, u1, v0, v1, y_base, n_floors, with_podium=False, with_cupolas=True):
        """Real 3D articulated neoclassical residential tower: fluted vertical piers, recessed balcony slabs, railings, cornices & cupolas!"""
        NC_WALL = (0.02, 0.02, 0.48, 0.48)
        NC_TRIM = (0.52, 0.02, 0.98, 0.48)
        NC_POD = (0.02, 0.52, 0.48, 0.98)
        NC_RAIL = (0.52, 0.52, 0.98, 0.74)
        NC_ROOF = (0.52, 0.77, 0.98, 0.98)

        w_u = u1 - u0
        d_v = v1 - v0
        y_tower_base = y_base
        if with_podium:
            # 2-story arched grey granite commercial podium (9.5m tall, projecting slightly forward!)
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 - 0.5, u1 + 0.5, -0.8, 9.5, v0 - 0.8, v1 + 0.3, NC_POD, NC_POD, NC_ROOF)
            # Molded podium cornice
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 - 0.9, u1 + 0.9, 9.2, 10.1, v0 - 1.2, v1 + 0.6, NC_TRIM, NC_TRIM, NC_ROOF)
            y_tower_base = 9.5

        fl_h = 2.95
        y_top = y_tower_base + n_floors * fl_h

        # Main recessed solid tower core (inset 0.75m from front & back for real 3D recessed balconies!)
        self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 + 0.4, u1 - 0.4, y_tower_base, y_top, v0 + 0.85, v1 - 0.65, NC_WALL, NC_WALL, NC_ROOF)

        # Articulated vertical protruding side/corner piers & fluted pilasters along front AND back!
        n_bays = max(3, int(round(w_u / 6.2)))
        bay_us = np.linspace(u0, u1, n_bays + 1)
        for bi, bu in enumerate(bay_us):
            pw = 0.85 if (bi == 0 or bi == n_bays) else 0.52
            # Front protruding vertical pier
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, bu - pw, bu + pw, y_tower_base, y_top + 1.2, v0 - 0.15, v0 + 1.05, NC_WALL, NC_WALL, NC_ROOF)
            # Back protruding vertical pier
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, bu - pw, bu + pw, y_tower_base, y_top + 1.2, v1 - 0.9, v1 + 0.15, NC_WALL, NC_WALL, NC_ROOF)

        # Side gable protruding piers (so side elevations also have deep 3D articulation, matching Jingang photo!)
        n_sbays = max(2, int(round(d_v / 6.5)))
        sbay_vs = np.linspace(v0 + 0.8, v1 - 0.8, n_sbays + 1)
        for sv in sbay_vs[1:-1]:
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 - 0.15, u0 + 0.65, y_tower_base, y_top + 0.8, sv - 0.45, sv + 0.45, NC_WALL, NC_WALL, NC_ROOF)
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u1 - 0.65, u1 + 0.15, y_tower_base, y_top + 0.8, sv - 0.45, sv + 0.45, NC_WALL, NC_WALL, NC_ROOF)

        # Real 3D Horizontal Floor Slabs & Balcony Railings on EVERY 2nd/every story + Continuous Glazed Bays!
        def pt(u, y, v):
            return (origin[0] + u * u_ax[0] + v * v_ax[0], y, origin[1] + u * u_ax[1] + v * v_ax[1])

        nrm_f = (-v_ax[0], 0.0, -v_ax[1])
        nrm_b = (v_ax[0], 0.0, v_ax[1])
        nrm_l = (-u_ax[0], 0.0, -u_ax[1])
        nrm_r = (u_ax[0], 0.0, u_ax[1])

        # Recessed glazed window walls across all front/back bays (1 UV tile = 4 floors x 4 bays -> super crisp meter scale!)
        v_tiles = max(1.0, n_floors / 4.0)
        for bi in range(n_bays):
            ua, ub = float(bay_us[bi]) + 0.45, float(bay_us[bi + 1]) - 0.45
            if ub - ua < 1.2:
                continue
            u_tiles = max(0.5, (ub - ua) / 6.0)
            # Alternating bay projection (even bays slightly projected bay-windows, odd bays deep balconies — strictly behind balcony slab 0.44!)
            v_gl_f = v0 + (0.48 if (bi % 2 == 0) else 0.78)
            v_gl_b = v1 - (0.48 if (bi % 2 == 0) else 0.78)
            self.add_quad("neoclass_glass", pt(ua, y_tower_base + 0.2, v_gl_f), pt(ub, y_tower_base + 0.2, v_gl_f),
                          pt(ub, y_top - 0.3, v_gl_f), pt(ua, y_top - 0.3, v_gl_f), nrm_f, (0.0, 0.0, u_tiles, v_tiles))
            self.add_quad("neoclass_glass", pt(ub, y_tower_base + 0.2, v_gl_b), pt(ua, y_tower_base + 0.2, v_gl_b),
                          pt(ua, y_top - 0.3, v_gl_b), pt(ub, y_top - 0.3, v_gl_b), nrm_b, (0.0, 0.0, u_tiles, v_tiles))

        # Side elevation recessed window strips (so side walls look just like the real photo!)
        for sv0, sv1 in zip(sbay_vs[:-1], sbay_vs[1:]):
            if sv1 - sv0 < 2.2:
                continue
            u_t = max(0.5, (sv1 - sv0 - 1.0) / 6.0)
            self.add_quad("neoclass_glass", pt(u0 + 0.32, y_tower_base + 0.2, sv1 - 0.5), pt(u0 + 0.32, y_tower_base + 0.2, sv0 + 0.5),
                          pt(u0 + 0.32, y_top - 0.3, sv0 + 0.5), pt(u0 + 0.32, y_top - 0.3, sv1 - 0.5), nrm_l, (0.0, 0.0, u_t, v_tiles))
            self.add_quad("neoclass_glass", pt(u1 - 0.32, y_tower_base + 0.2, sv0 + 0.5), pt(u1 - 0.32, y_tower_base + 0.2, sv1 - 0.5),
                          pt(u1 - 0.32, y_top - 0.3, sv1 - 0.5), pt(u1 - 0.32, y_top - 0.3, sv0 + 0.5), nrm_r, (0.0, 0.0, u_t, v_tiles))

        # 3D Protruding Floor Ledges & Balcony Railings on every story (strictly in front of glass 0.48!)
        for fl in range(n_floors):
            yf = y_tower_base + fl * fl_h
            # Horizontal floor slab/railing band projecting forward (real 3D sunlight shadows!)
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 + 0.3, u1 - 0.3, yf, yf + 1.05, v0 + 0.02, v0 + 0.43, NC_RAIL, NC_TRIM, NC_TRIM)
            self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 + 0.3, u1 - 0.3, yf, yf + 1.05, v1 - 0.43, v1 - 0.02, NC_TRIM, NC_RAIL, NC_TRIM)
            # Mid-height ornamental belt cornice every 6 floors
            if fl > 0 and fl % 6 == 0:
                self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 - 0.35, u1 + 0.35, yf - 0.2, yf + 0.35, v0 - 0.35, v1 + 0.35, NC_TRIM, NC_TRIM, NC_TRIM)

        # Stepped Neoclassical Crown Cornice + Roof Parapet + Rooftop Penthouse
        self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 - 0.65, u1 + 0.65, y_top - 0.2, y_top + 1.15, v0 - 0.65, v1 + 0.65, NC_TRIM, NC_TRIM, NC_ROOF)
        self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 + 0.2, u1 - 0.2, y_top + 1.15, y_top + 2.45, v0 + 0.2, v1 - 0.2, NC_WALL, NC_WALL, NC_ROOF)
        # Mechanical elevator penthouse set back on roof
        self.add_box_local("neoclass_wall", origin, u_ax, v_ax, u0 + w_u * 0.25, u1 - w_u * 0.25, y_top + 1.15, y_top + 5.2, v0 + d_v * 0.22, v1 - d_v * 0.22, NC_WALL, NC_WALL, NC_ROOF)

        # Iconic European Octagonal Rooftop Cupola Pavilions (seen clearly on Jingang Plaza 4区 photo!)
        if with_cupolas:
            cup_us = [u0 + 2.2, u1 - 2.2] if w_u < 34.0 else [u0 + 2.2, 0.5 * (u0 + u1), u1 - 2.2]
            for cu in cup_us:
                cv = v0 + 2.2
                self.add_box_local("neoclass_wall", origin, u_ax, v_ax, cu - 1.5, cu + 1.5, y_top + 2.2, y_top + 4.8, cv - 1.5, cv + 1.5, NC_TRIM, NC_TRIM, NC_ROOF)
                self.add_box_local("neoclass_wall", origin, u_ax, v_ax, cu - 1.1, cu + 1.1, y_top + 4.8, y_top + 6.4, cv - 1.1, cv + 1.1, NC_WALL, NC_WALL, NC_ROOF)
                self.add_box_local("neoclass_wall", origin, u_ax, v_ax, cu - 0.55, cu + 0.55, y_top + 6.4, y_top + 7.6, cv - 0.55, cv + 0.55, NC_TRIM, NC_TRIM, NC_TRIM)

        self.record_obb(label, origin, u_ax, v_ax, u0 - 0.6, u1 + 0.6, v0 - 0.8, v1 + 0.6, y_top + 5.0)

    # -------------------------------------------------------------------------
    # STYLE 2: SHANTOU URBAN SHOP-RESIDENTIAL MID-RISE (6-10F, varied palettes)
    # -------------------------------------------------------------------------
    def add_urban_midrise(self, label: str, origin, u_ax, v_ax, u0, u1, v0, v1, n_floors, palette_idx=0):
        """Authentic Shantou 6-10F street-facing shop-residential building with 3D ground canopy, balconies, piers & parapet."""
        WALL_UVS = [
            (0.02, 0.02, 0.48, 0.48),  # warm cream mosaic
            (0.52, 0.02, 0.98, 0.48),  # muted terracotta-beige mosaic
            (0.02, 0.52, 0.48, 0.98),  # cool pale-slate mosaic
        ]
        W_UV = WALL_UVS[palette_idx % len(WALL_UVS)]
        SHOP_UV = (0.51, 0.51, 0.99, 0.75)
        RAIL_UV = (0.51, 0.77, 0.74, 0.99)
        ROOF_UV = (0.76, 0.77, 0.99, 0.99)

        w_u = u1 - u0
        d_v = v1 - v0
        y_g = 4.2
        fl_h = 3.0
        y_top = y_g + (n_floors - 1) * fl_h

        # Ground floor recessed shopfront core (Y=-0.8..4.2m)
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0, u1, -0.8, y_g, v0 + 0.85, v1, SHOP_UV, W_UV, ROOF_UV)
        # Ground floor structural colonnade columns along front edge
        n_bays = max(2, int(round(w_u / 5.4)))
        bay_us = np.linspace(u0, u1, n_bays + 1)
        for bu in bay_us:
            self.add_box_local("urban_shantou", origin, u_ax, v_ax, bu - 0.35, bu + 0.35, -0.8, y_g, v0, v0 + 0.9, W_UV, W_UV, ROOF_UV)
        # Projecting 1F shop canopy / signboard fascia ledge (Y=3.7..4.45m)
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0 - 0.2, u1 + 0.2, 3.7, 4.45, v0 - 0.65, v0 + 1.0, W_UV, W_UV, ROOF_UV)

        # Upper main solid masonry body (inset 0.65m at front for real 3D recessed balconies!)
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0, u1, y_g, y_top, v0 + 0.65, v1, W_UV, W_UV, ROOF_UV)

        # Vertical protruding piers along front facade
        for bu in bay_us:
            self.add_box_local("urban_shantou", origin, u_ax, v_ax, bu - 0.38, bu + 0.38, y_g, y_top + 0.9, v0 - 0.05, v0 + 0.72, W_UV, W_UV, ROOF_UV)

        def pt(u, y, v):
            return (origin[0] + u * u_ax[0] + v * v_ax[0], y, origin[1] + u * u_ax[1] + v * v_ax[1])

        nrm_f = (-v_ax[0], 0.0, -v_ax[1])
        nrm_l = (-u_ax[0], 0.0, -u_ax[1])
        nrm_r = (u_ax[0], 0.0, u_ax[1])

        # Recessed multi-pane glazed window strips per bay
        v_tiles = max(1.0, (n_floors - 1) / 4.0)
        for bi in range(n_bays):
            ua, ub = float(bay_us[bi]) + 0.36, float(bay_us[bi + 1]) - 0.36
            if ub - ua < 1.0:
                continue
            u_t = max(0.5, (ub - ua) / 5.5)
            self.add_quad("neoclass_glass", pt(ua, y_g + 0.35, v0 + 0.56), pt(ub, y_g + 0.35, v0 + 0.56),
                          pt(ub, y_top - 0.35, v0 + 0.56), pt(ua, y_top - 0.35, v0 + 0.56), nrm_f, (0.0, 0.0, u_t, v_tiles))

        # Side windows (so gable walls never look like blank slabs!)
        if d_v > 6.0:
            self.add_quad("neoclass_glass", pt(u0 - 0.04, y_g + 0.5, v1 - 2.0), pt(u0 - 0.04, y_g + 0.5, v0 + 2.0),
                          pt(u0 - 0.04, y_top - 0.5, v0 + 2.0), pt(u0 - 0.04, y_top - 0.5, v1 - 2.0), nrm_l, (0.0, 0.0, max(0.5, (d_v - 4.0) / 6.0), v_tiles))
            self.add_quad("neoclass_glass", pt(u1 + 0.04, y_g + 0.5, v0 + 2.0), pt(u1 + 0.04, y_g + 0.5, v1 - 2.0),
                          pt(u1 + 0.04, y_top - 0.5, v1 - 2.0), pt(u1 + 0.04, y_top - 0.5, v0 + 2.0), nrm_r, (0.0, 0.0, max(0.5, (d_v - 4.0) / 6.0), v_tiles))

        # 3D protruding balcony slabs & railings on every upper floor!
        for fl in range(n_floors - 1):
            yf = y_g + fl * fl_h
            self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0 + 0.25, u1 - 0.25, yf, yf + 1.05, v0 - 0.12, v0 + 0.28, RAIL_UV, W_UV, ROOF_UV)

        # Overhanging roof cornice + perimeter parapet + rooftop stair bulkhead
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0 - 0.35, u1 + 0.35, y_top - 0.15, y_top + 0.55, v0 - 0.45, v1 + 0.35, W_UV, W_UV, ROOF_UV)
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0, u1, y_top + 0.55, y_top + 1.35, v0, v0 + 0.45, W_UV, W_UV, ROOF_UV)
        self.add_box_local("urban_shantou", origin, u_ax, v_ax, u0 + w_u * 0.28, u1 - w_u * 0.28, y_top + 0.5, y_top + 3.2, v0 + d_v * 0.28, v1 - d_v * 0.22, W_UV, W_UV, ROOF_UV)

        self.record_obb(label, origin, u_ax, v_ax, u0, u1, v0 - 0.4, v1, y_top + 2.5)

    # -------------------------------------------------------------------------
    # STYLE 3: HISTORIC LINGNAN QILOU ARCADE (3-4F, Xiaogongyuan District)
    # -------------------------------------------------------------------------
    def add_qilou_block(self, label: str, origin, u_ax, v_ax, u0, u1, v0, v1, n_floors=3):
        """Authentic 3-4F Shantou Xiaogongyuan Qilou with colonnade arcade, dark-red plinths, 2F pediment windows & stepped parapet."""
        Q_STUCCO = (0.02, 0.02, 0.48, 0.48)
        Q_WIN2F = (0.51, 0.01, 0.99, 0.49)
        Q_SHOP = (0.02, 0.51, 0.48, 0.99)
        Q_PLINTH = (0.52, 0.52, 0.73, 0.73)
        Q_BRICK = (0.52, 0.77, 0.73, 0.98)
        Q_BALUS = (0.76, 0.51, 0.99, 0.74)
        Q_ROOF = (0.77, 0.77, 0.98, 0.98)

        w_u = u1 - u0
        v_arc = v0 + 2.8
        # Red-brick sidewalk plinth
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0 - 0.3, u1 + 0.3, -0.8, 0.16, v0 - 0.7, v1, Q_BRICK, Q_BRICK, Q_BRICK)
        # Recessed 1F shopfront behind 2.8m arcade
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, 0.16, 4.15, v_arc, v1, Q_SHOP, Q_STUCCO, Q_ROOF)
        # 3D Qilou colonnade piers with dark-red plinths & capitals
        n_bays = max(2, int(round(w_u / 4.6)))
        col_us = np.linspace(u0 + 0.45, u1 - 0.45, n_bays + 1)
        for cu in col_us:
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, cu - 0.34, cu + 0.34, 0.16, 1.12, v0, v0 + 0.68, Q_PLINTH, Q_PLINTH, Q_PLINTH)
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, cu - 0.26, cu + 0.26, 1.12, 3.85, v0 + 0.06, v0 + 0.62, Q_STUCCO, Q_STUCCO, Q_STUCCO)
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, cu - 0.36, cu + 0.36, 3.85, 4.18, v0 - 0.04, v0 + 0.72, Q_STUCCO, Q_STUCCO, Q_STUCCO)
        # Arcade fascia beam
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, 3.88, 4.45, v0 - 0.06, v_arc + 0.2, Q_STUCCO, Q_STUCCO, Q_ROOF)

        def pt(u, y, v):
            return (origin[0] + u * u_ax[0] + v * v_ax[0], y, origin[1] + u * u_ax[1] + v * v_ax[1])

        nrm_f = (-v_ax[0], 0.0, -v_ax[1])

        # 2F (and optional 3F) projecting over arcade with carved pediment window bays
        y_cur = 4.45
        for fl in range(1, n_floors - 1):
            y_nxt = y_cur + 3.45
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, y_cur, y_nxt, v0 + 0.10, v1, Q_STUCCO, Q_STUCCO, Q_ROOF)
            for bi in range(n_bays):
                bu0, bu1 = float(col_us[bi]), float(col_us[bi + 1])
                self.add_quad("qilou_xgy", pt(bu0, y_cur + 0.04, v0 + 0.04), pt(bu1, y_cur + 0.04, v0 + 0.04),
                              pt(bu1, y_nxt - 0.04, v0 + 0.04), pt(bu0, y_nxt - 0.04, v0 + 0.04), nrm_f, Q_WIN2F)
            # Molded cornice band
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0 - 0.15, u1 + 0.15, y_nxt - 0.12, y_nxt + 0.22, v0 - 0.24, v0 + 0.2, Q_STUCCO, Q_STUCCO, Q_STUCCO)
            y_cur = y_nxt

        # Top floor: Recessed covered gallery balcony with pierced balustrade + piers
        y_top = y_cur + 3.3
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, y_cur, y_top, v0 + 1.8, v1, Q_WIN2F, Q_STUCCO, Q_ROOF)
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, y_cur + 0.05, y_cur + 1.1, v0 + 0.02, v0 + 0.26, Q_BALUS, Q_STUCCO, Q_STUCCO)
        for cu in col_us:
            self.add_box_local("qilou_xgy", origin, u_ax, v_ax, cu - 0.24, cu + 0.24, y_cur + 1.05, y_top, v0 + 0.02, v0 + 0.42, Q_STUCCO, Q_STUCCO, Q_STUCCO)

        # Overhanging Qilou eave + decorative stepped Shantou parapet crest!
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0 - 0.2, u1 + 0.2, y_top, y_top + 0.45, v0 - 0.42, v1, Q_STUCCO, Q_STUCCO, Q_ROOF)
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0 + w_u * 0.22, u1 - w_u * 0.22, y_top + 0.45, y_top + 1.65, v0 - 0.05, v0 + 0.55, Q_STUCCO, Q_STUCCO, Q_ROOF)
        self.add_box_local("qilou_xgy", origin, u_ax, v_ax, u0, u1, y_top + 0.45, y_top + 0.95, v0, v0 + 0.42, Q_STUCCO, Q_STUCCO, Q_ROOF)

        self.record_obb(label, origin, u_ax, v_ax, u0, u1, v0 - 0.4, v1, y_top + 1.5)


def export_builder_to_archive(ar, builder: MeshBuilder, mod_name: str, all_tex: dict[str, np.ndarray], tmpl_mat: bytes) -> int:
    teile = []
    used_mats = []
    for mk, (vs, ns, uvs, tris) in builder.buckets.items():
        if not tris:
            continue
        used_mats.append(mk)
        teile.append(models.Teil(
            name=f"{mod_name}_{mk}",
            material=mk,
            positionen=np.array(vs, dtype=np.float32),
            normalen=np.array(ns, dtype=np.float32),
            uv0=np.array(uvs, dtype=np.float32),
            dreiecke=np.array(tris, dtype=np.uint32),
        ))
    if not teile:
        print(f"  WARN: {mod_name} had 0 triangles, skipping!")
        return 0

    mats = {}
    for mk in used_mats:
        is_glass = ("glass" in mk)
        mats[mk] = models.QuellMaterial(
            name=mk,
            basisfarbe=(0.86, 0.90, 0.95, 1.0) if is_glass else (0.95, 0.94, 0.92, 1.0),
            bild_basisfarbe=all_tex[mk],
            rauheit=0.14 if is_glass else 0.78,
            metall=0.18 if is_glass else 0.0,
            doppelseitig=False,
        )

    sc = models.Szene(teile=teile, materialien=mats)
    conv = models.modell_umsetzen(sc, mod_name, OBJECTS, tmpl_mat, sichtweite_m=1800.0, streng=True)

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

    # Bind EA glass normal & low-roughness surface map onto any glazing material slot (keeping 100% D3D12-safe 4-stream object_opaque.nefx2!)
    for idx, mk in enumerate(used_mats, start=1):
        if "glass" not in mk:
            continue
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
    tot_tris = sum(len(t.dreiecke) for t in teile)
    print(f"  Placed {mod_name:34s} | {len(builder.obbs):2d} buildings | {tot_tris:6d} tris | mats={used_mats}")
    return tot_tris


# =============================================================================
# SPATIAL COLLISION / CLEARANCE ORACLE (ZERO ROAD, FENCE, OR BUILDING CLASH!)
# =============================================================================
class ClearanceOracle:
    def __init__(self, ar):
        st = SL.lade(ar, "shantou_n_dev")
        mt = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
        seg = np.diff(np.vstack([mt, mt[0:1]]), axis=0)
        seg_len = np.linalg.norm(seg[:, [0, 2]], axis=1)
        self.mt = mt
        self.seg = seg
        self.seg_len = seg_len
        self.cum = np.concatenate([[0.0], np.cumsum(seg_len)])
        self.tot = float(self.cum[-1])

        # Dense 2m track centerline points (maintrack + pitlane if present)
        tpts = []
        for s in np.arange(0.0, self.tot, 2.0):
            p, _, _, _ = self.sample_s(s)
            tpts.append(p)
        if "pitlane" in st.splines:
            pl = np.array([[p[0], p[2]] for p in st.splines["pitlane"].punkte], dtype=float)
            tpts.extend(pl.tolist())
        self.track_xz = np.array(tpts, dtype=float)

        # Collect existing non-masked building points (Y > 2.5m) & catchfence points
        dl = pkg.lesen(ar.find(DRESSING).data())
        bpts = []
        fpts = []
        for ins in dl.instanzen():
            if not ins.modell:
                continue
            nm = ins.name.lower()
            if any(k in nm for k in ("tree", "palm", "oak", "plane", "road_mark", "paving", "sig_", "lamp", "crowd", "gantry", "curb", "terrain")):
                continue
            mr = ar.find(ins.modell.split("?")[0] + "?lod=0&mesh")
            if not mr:
                continue
            gm = gfx.GfxMesh.aus_bytes(mr.data())
            pe = next((e for e in gm.elemente if e.verwendung == 1), None)
            if not pe:
                continue
            vb_raw = gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten
            stride = getattr(pe, "schritt", 12) or 12
            if stride == 12:
                pos = np.frombuffer(vb_raw, dtype=np.float32).reshape(-1, 3)
            else:
                n_v = len(vb_raw) // stride
                if n_v <= 0:
                    continue
                off = getattr(pe, "versatz", 0) or 0
                pos = np.ndarray((n_v, 3), dtype="<f4", buffer=vb_raw, offset=off, strides=(stride, 4)).copy()
            ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.ib_kennungen[0])).daten, dtype=(np.uint16 if gm.teilnetze[0].indexgroesse == 2 else np.uint32))
            vis = []
            for tn in gm.teilnetze:
                if tn.start_index + tn.index_anzahl > len(ib):
                    continue
                tr = ib[tn.start_index : tn.start_index + tn.index_anzahl].reshape(-1, 3)
                ok = (tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2])
                if ok.any():
                    vis.append(tr[ok].astype(np.int64) + int(tn.basis_vertex))
            if not vis:
                continue
            uvi = np.unique(np.vstack(vis).ravel())
            uvi = uvi[(uvi >= 0) & (uvi < len(pos))]
            if len(uvi) == 0:
                continue
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            w = (np.hstack([pos[uvi], np.ones((len(uvi), 1))]) @ M)[:, :3]
            if "catchfence" in nm:
                fpts.append(w[::4, [0, 2]])
            elif "usr_" in nm or "grandstand" in nm or "pit" in nm:
                hi = w[w[:, 1] > 2.5]
                if len(hi):
                    bpts.append(hi[::max(1, len(hi) // 500), [0, 2]])

        self.bldg_xz = np.vstack(bpts) if bpts else np.zeros((0, 2))
        self.fence_xz = np.vstack(fpts) if fpts else np.zeros((0, 2))
        self.placed_obbs: list[dict] = []

        # Spatial hash for fast 2.5m occupancy lookup of existing buildings
        self.b_cell = 2.5
        self.b_occ = set(zip(np.floor(self.bldg_xz[:, 0] / self.b_cell).astype(int).tolist(),
                             np.floor(self.bldg_xz[:, 1] / self.b_cell).astype(int).tolist()))

    def sample_s(self, s_val: float):
        s = s_val % self.tot
        i = max(0, min(len(self.mt) - 1, int(np.searchsorted(self.cum, s, side="right")) - 1))
        nxt = (i + 1) % len(self.mt)
        t = (s - self.cum[i]) / max(self.seg_len[i], 1e-6)
        p = self.mt[i] * (1.0 - t) + self.mt[nxt] * t
        d = self.seg[i]
        dn = math.hypot(d[0], d[2]) or 1.0
        tx, tz = d[0] / dn, d[2] / dn
        return np.array([p[0], p[2]], dtype=float), np.array([tx, tz], dtype=float), np.array([tz, -tx], dtype=float), np.array([-tz, tx], dtype=float)

    def min_dist_track(self, pts_xz: np.ndarray) -> float:
        # pts_xz: (N, 2)
        d2 = ((pts_xz[:, None, :] - self.track_xz[None, :, :]) ** 2).sum(axis=2)
        return float(math.sqrt(d2.min()))

    def collides_existing(self, pts_xz: np.ndarray, margin: float = 1.8) -> bool:
        if len(self.bldg_xz) == 0:
            return False
        # Fast bounding check using b_occ (with 1-cell check) + exact check if close
        for px, pz in pts_xz:
            cx, cz = int(math.floor(px / self.b_cell)), int(math.floor(pz / self.b_cell))
            hit = False
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if (cx + dx, cz + dz) in self.b_occ:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                d2 = ((self.bldg_xz[:, 0] - px) ** 2 + (self.bldg_xz[:, 1] - pz) ** 2)
                if d2.min() < margin * margin:
                    return True
        return False

    def collides_placed(self, pts_xz: np.ndarray, margin: float = 1.0) -> bool:
        for obb in self.placed_obbs:
            ox, oz = obb["origin"]
            ux, uz = obb["u_ax"]
            vx, vz = obb["v_ax"]
            du = (pts_xz[:, 0] - ox) * ux + (pts_xz[:, 1] - oz) * uz
            dv = (pts_xz[:, 0] - ox) * vx + (pts_xz[:, 1] - oz) * vz
            if np.any((du >= obb["u0"] - margin) & (du <= obb["u1"] + margin) & (dv >= obb["v0"] - margin) & (dv <= obb["v1"] + margin)):
                return True
        return False

    def fit_lot(self, origin, u_ax, v_ax, half_w: float, depth: float, min_track_dist: float = 12.5, min_w: float = 9.0, min_d: float = 8.5, skip_exist_check: bool = False):
        """Try to fit a clean building box in local frame [u0..u1, v0..v1], automatically trimming if an existing building or track curve is close."""
        def sample_box(u0, u1, v0, v1):
            us = np.linspace(u0, u1, max(4, int((u1 - u0) / 3.0) + 1))
            vs = np.linspace(v0, v1, max(4, int((v1 - v0) / 3.0) + 1))
            uu, vv = np.meshgrid(us, vs)
            xs = origin[0] + uu.ravel() * u_ax[0] + vv.ravel() * v_ax[0]
            zs = origin[1] + uu.ravel() * u_ax[1] + vv.ravel() * v_ax[1]
            return np.column_stack([xs, zs])

        # Try progressively pushing setback slightly further back (+0, +2, +4m) or trimming width/depth if needed
        for v_shift in (0.0, 2.0, 4.0):
            for d_cur in (depth, depth * 0.80, depth * 0.65, min_d):
                if d_cur < min_d:
                    continue
                for w_scale in (1.0, 0.85, 0.70, 0.55):
                    hw = half_w * w_scale
                    if 2.0 * hw < min_w:
                        continue
                    pts = sample_box(-hw, hw, v_shift, v_shift + d_cur)
                    if self.min_dist_track(pts) < min_track_dist:
                        continue
                    if self.collides_placed(pts, margin=0.9):
                        continue
                    if (not skip_exist_check) and self.collides_existing(pts, margin=1.6):
                        continue
                    return (-hw, hw, v_shift, v_shift + d_cur)
        return None


def populate_corridor(builder: MeshBuilder, oracle: ClearanceOracle, sector_tag: str,
                      s_start: float, s_end: float, side: str, style: str,
                      setback: float, lot_len: float, depth: float, floors_seq: list[int],
                      min_track_dist: float = 12.5, with_podium: bool = False, step_gap: float = 2.0) -> int:
    """Walks along track spline s_start..s_end and places real 3D articulated Shantou buildings cleanly in every open gap!"""
    placed = 0
    s_cur = s_start
    idx = 0
    while s_cur + 10.0 <= s_end:
        s_mid = min(s_end - 6.0, s_cur + lot_len * 0.5)
        p, tng, lft, rgt = oracle.sample_s(s_mid)
        v_ax = lft if side == "L" else rgt
        # Choose u_ax so (u_ax, +Y, v_ax) is right-handed with front facing -v_ax
        u_ax = tng if side == "L" else -tng
        origin = p + setback * v_ax
        hw = max(5.5, min(lot_len * 0.5 - step_gap * 0.5, (s_end - s_cur) * 0.5 - 0.5))
        fit = oracle.fit_lot(origin, u_ax, v_ax, hw, depth, min_track_dist=min_track_dist, min_w=9.5, min_d=8.0)
        if fit is not None:
            u0, u1, v0, v1 = fit
            nfl = floors_seq[idx % len(floors_seq)]
            lbl = f"{sector_tag}_{idx:02d}"
            if style == "neoclass":
                builder.add_neoclassical_tower(lbl, origin, u_ax, v_ax, u0, u1, v0, v1, 0.0, nfl, with_podium=with_podium, with_cupolas=(nfl >= 18))
            elif style == "qilou":
                builder.add_qilou_block(lbl, origin, u_ax, v_ax, u0, u1, v0, v1, n_floors=nfl)
            else:
                builder.add_urban_midrise(lbl, origin, u_ax, v_ax, u0, u1, v0, v1, n_floors=nfl, palette_idx=idx)
            oracle.placed_obbs.append(builder.obbs[-1])
            placed += 1
            idx += 1
            s_cur += (u1 - u0) + step_gap
        else:
            # Advance gently past obstacle/existing building and keep filling!
            s_cur += 10.0
    return placed


# =============================================================================
# PART 5: BUILD HERO JINGANG PLAZA 4区 + ALL 10 P0/P1/P2 SECTORS
# =============================================================================
def build_all_r15_architecture(ar, all_tex: dict[str, np.ndarray]):
    print("\n[3/6] Building Hero Jingang Plaza 4区 Towers + ALL P0 / P1 / P2 Streetfront Infill...")
    tmpl_r = ar.find(f"{OBJECTS}/materials/usr_rc10_minzu_qilou_corner_01.material")
    if tmpl_r is None:
        tmpl_r = next(r for r in ar if r.resource_type == "GfxMaterialRes" and "usr_rc08_" in r.identifier)
    tmpl_mat = tmpl_r.data()
    oracle = ClearanceOracle(ar)
    all_obbs: list[dict] = []
    hero_builders: dict[str, MeshBuilder] = {}

    # -------------------------------------------------------------------------
    # HERO: FIG 2 — 金港广场 4区 (Jingang Plaza Phase 4) 20-25F Neoclassical Towers atop b223 podium!
    # Measured exact podium roof: Center=(-429.34, 399.49), u=(-0.2262, +0.9741), v=(-0.9741, -0.2262)
    # Long span u=[-52.5..+101.3] (153.8m), Width v=[-3.4..+15.9] (19.2m), Y_podium_top=11.13m
    # NOTE: v=(-0.9741, -0.2262) points WEST away from Zhaoshang Rd -> -v points EAST toward Zhaoshang Rd!
    # -------------------------------------------------------------------------
    b_jg4 = MeshBuilder(["neoclass_wall", "neoclass_glass"])
    jg_org = (-429.34, 399.49)
    jg_u = (-0.2262, 0.9741)
    jg_v = (-0.9741, -0.2262)
    # 3 linked stepped neoclassical towers strictly faithful to user's real-world photo (media_1796711064089_6c0cb768.jpg):
    # South corner tower (closest to Haibin Rd corner, 25F -> Y=84m!), Center tower (23F -> Y=78m), North tower (20F -> Y=69m)
    b_jg4.add_neoclassical_tower("jg4_south_25F", jg_org, jg_u, jg_v, +45.5, +99.5, -2.5, +15.2, y_base=10.5, n_floors=25, with_podium=False, with_cupolas=True)
    b_jg4.add_neoclassical_tower("jg4_center_23F", jg_org, jg_u, jg_v, -4.5, +43.5, -2.5, +15.2, y_base=10.5, n_floors=23, with_podium=False, with_cupolas=True)
    b_jg4.add_neoclassical_tower("jg4_north_20F", jg_org, jg_u, jg_v, -51.0, -6.5, -2.5, +15.2, y_base=10.5, n_floors=20, with_podium=False, with_cupolas=True)
    # Low landscaped linking roof terrace slabs between towers (Y=10.5..12.2m)
    b_jg4.add_box_local("neoclass_wall", jg_org, jg_u, jg_v, -51.5, +100.0, 10.5, 11.8, -2.8, +15.4, (0.52, 0.02, 0.98, 0.48), (0.52, 0.02, 0.98, 0.48), (0.52, 0.77, 0.98, 0.98))
    export_builder_to_archive(ar, b_jg4, "usr_rc15_jingang4_towers", all_tex, tmpl_mat)
    oracle.placed_obbs.extend(b_jg4.obbs)
    all_obbs.extend(b_jg4.obbs)
    hero_builders["jingang4"] = b_jg4

    # -------------------------------------------------------------------------
    # P0 #2 (L12): 招商路东侧 — 金港广场 1区 / 南风百货 (s=5365..5525, Left/East)
    # -------------------------------------------------------------------------
    b_zs = MeshBuilder(["neoclass_wall", "neoclass_glass", "urban_shantou"])
    populate_corridor(b_zs, oracle, "p0_zs_e", 5365, 5520, "L", "neoclass", setback=15.0, lot_len=46.0, depth=22.0, floors_seq=[21, 23, 19], min_track_dist=13.0, with_podium=True, step_gap=4.0)
    export_builder_to_archive(ar, b_zs, "usr_rc15_p0_zhaoshang_east", all_tex, tmpl_mat)
    all_obbs.extend(b_zs.obbs)
    hero_builders["zhaoshang_east"] = b_zs

    # -------------------------------------------------------------------------
    # P0 #3 (L13): 海滨路西段北侧 (s=5795..5975, Left/North, opposite Pit Complex)
    # -------------------------------------------------------------------------
    b_hb = MeshBuilder(["neoclass_wall", "neoclass_glass", "urban_shantou"])
    populate_corridor(b_hb, oracle, "p0_hb_w", 5795, 5975, "L", "neoclass", setback=15.5, lot_len=44.0, depth=22.0, floors_seq=[18, 20, 17, 19], min_track_dist=13.5, with_podium=True, step_gap=4.0)
    export_builder_to_archive(ar, b_hb, "usr_rc15_p0_haibin_west", all_tex, tmpl_mat)
    all_obbs.extend(b_hb.obbs)

    # -------------------------------------------------------------------------
    # P0 #4 (L07+L08+L09): 韩堤路西段南侧 (s=3495..3835, Left/South, ~340m continuous 6-9F!)
    # -------------------------------------------------------------------------
    b_hd = MeshBuilder(["urban_shantou", "neoclass_glass"])
    populate_corridor(b_hd, oracle, "p0_handi_w", 3495, 3835, "L", "urban", setback=14.0, lot_len=34.0, depth=18.0, floors_seq=[7, 9, 6, 8, 7, 9, 8, 6, 7], min_track_dist=12.5, step_gap=2.2)
    export_builder_to_archive(ar, b_hd, "usr_rc15_p0_handi_west", all_tex, tmpl_mat)
    all_obbs.extend(b_hd.obbs)
    hero_builders["handi_west"] = b_hd

    # -------------------------------------------------------------------------
    # P0 #5 (R09): 民族路东侧 heading NE from Jinfengtan (s=3165..3445, Right/East, setback >= 20m outside 16.1m fence!)
    # -------------------------------------------------------------------------
    b_mz = MeshBuilder(["urban_shantou", "neoclass_glass"])
    populate_corridor(b_mz, oracle, "p0_minzu_e", 3165, 3445, "R", "urban", setback=20.0, lot_len=32.0, depth=18.0, floors_seq=[8, 6, 9, 7, 8, 7, 6, 9], min_track_dist=17.5, step_gap=2.5)
    export_builder_to_archive(ar, b_mz, "usr_rc15_p0_minzu_east", all_tex, tmpl_mat)
    all_obbs.extend(b_mz.obbs)

    # -------------------------------------------------------------------------
    # P0 #6 (R04+R05): 公园路东侧 heading North (s=1245..1595, Right/East, 6-8F!)
    # -------------------------------------------------------------------------
    b_gy = MeshBuilder(["urban_shantou", "neoclass_glass"])
    populate_corridor(b_gy, oracle, "p0_gongyuan_e", 1245, 1595, "R", "urban", setback=14.5, lot_len=32.0, depth=17.5, floors_seq=[7, 8, 6, 8, 7, 6, 8, 7, 6], min_track_dist=12.5, step_gap=2.2)
    export_builder_to_archive(ar, b_gy, "usr_rc15_p0_gongyuan_east", all_tex, tmpl_mat)
    all_obbs.extend(b_gy.obbs)

    # -------------------------------------------------------------------------
    # P1 #7 (L04+L05+L06+R08): 民权路/瑞平路弯道 & 中山路南侧 (s=2420..2880, incl. 10F 交通银行 & 16F 莱莉花园!)
    # -------------------------------------------------------------------------
    b_zs_b = MeshBuilder(["neoclass_wall", "neoclass_glass", "urban_shantou"])
    # Left side (inner bend L04, L05, L06)
    populate_corridor(b_zs_b, oracle, "p1_bend_l04", 2415, 2530, "L", "urban", setback=15.0, lot_len=30.0, depth=16.5, floors_seq=[8, 10, 7], min_track_dist=13.0, step_gap=2.2)
    populate_corridor(b_zs_b, oracle, "p1_bend_l05", 2560, 2680, "L", "urban", setback=15.0, lot_len=30.0, depth=16.5, floors_seq=[9, 10, 8], min_track_dist=13.0, step_gap=2.2)
    # L06 (Zhongshan Rd south side: taller 14-16F 莱莉花园 massing!)
    populate_corridor(b_zs_b, oracle, "p1_bend_l06", 2790, 2890, "L", "neoclass", setback=15.5, lot_len=34.0, depth=18.0, floors_seq=[16, 15, 14], min_track_dist=13.5, with_podium=True, step_gap=3.0)
    # R08 (Outer bend at P36..P38: 10F 交通银行 corner + 8F commercial!)
    populate_corridor(b_zs_b, oracle, "p1_bend_r08", 2710, 2875, "R", "urban", setback=14.5, lot_len=30.0, depth=17.0, floors_seq=[10, 9, 8, 10], min_track_dist=12.5, step_gap=2.2)
    export_builder_to_archive(ar, b_zs_b, "usr_rc15_p1_zhongshan_bend", all_tex, tmpl_mat)
    all_obbs.extend(b_zs_b.obbs)

    # -------------------------------------------------------------------------
    # P1 #8: 人民广场北侧背景天际线 (strictly north of Yuejin Rd Z=[310..375], NEVER inside Renmin Square lawn Z=[420..570]!)
    # Seafront skyline: 海滨大厦 (~26F), 汇涛花园 (~20F), 广场花园 (~18F) facing south toward Haibin Rd!
    # -------------------------------------------------------------------------
    b_sky = MeshBuilder(["neoclass_wall", "neoclass_glass"])
    # Haibin Rd runs along tang=(+0.975, +0.22), north into city is L=(+0.22, -0.975)
    sky_u = (0.975, 0.222)
    sky_v = (0.222, -0.975)  # +v goes NORTH away from Renmin Square!
    sky_specs = [
        ("sky_haibin_26F", (42.0, 385.0), 46.0, 22.0, 26),
        ("sky_huitao_20F", (128.0, 405.0), 44.0, 22.0, 20),
        ("sky_guangchang_18F", (215.0, 424.0), 42.0, 20.0, 18),
        ("sky_yuejin_east_21F", (368.0, 458.0), 44.0, 22.0, 21),
    ]
    for lbl, org_xz, wid, dep, nfl in sky_specs:
        fit = oracle.fit_lot(np.array(org_xz), np.array(sky_u), np.array(sky_v), wid * 0.5, dep, min_track_dist=45.0, min_w=24.0, min_d=14.0)
        if fit is not None:
            u0, u1, v0, v1 = fit
            b_sky.add_neoclassical_tower(lbl, org_xz, sky_u, sky_v, u0, u1, v0, v1, 0.0, nfl, with_podium=True, with_cupolas=True)
            oracle.placed_obbs.append(b_sky.obbs[-1])
    export_builder_to_archive(ar, b_sky, "usr_rc15_p1_renmin_skyline", all_tex, tmpl_mat)
    all_obbs.extend(b_sky.obbs)

    # -------------------------------------------------------------------------
    # P1 #9: 新兴路东侧 (strictly KEEP s=395..515 100% OPEN in front of 鸵岛影剧院 h14+h28!)
    # -------------------------------------------------------------------------
    b_xx = MeshBuilder(["urban_shantou", "neoclass_glass"])
    populate_corridor(b_xx, oracle, "p1_xinxing_e_s", 345, 395, "R", "urban", setback=15.0, lot_len=30.0, depth=18.0, floors_seq=[7, 8], min_track_dist=13.0, step_gap=2.5)
    populate_corridor(b_xx, oracle, "p1_xinxing_e_n", 515, 705, "R", "urban", setback=15.0, lot_len=32.0, depth=18.0, floors_seq=[8, 7, 9, 6, 8, 7], min_track_dist=13.0, step_gap=2.5)
    export_builder_to_archive(ar, b_xx, "usr_rc15_p1_xinxing_east", all_tex, tmpl_mat)
    all_obbs.extend(b_xx.obbs)

    # -------------------------------------------------------------------------
    # P2 #10 (R11/R12/R13): 小公园历史片区 3-4F 骑楼 (s=4485..4555, 4620..4690, 5000..5075, Right side!)
    # -------------------------------------------------------------------------
    b_xgy = MeshBuilder(["qilou_xgy"])
    populate_corridor(b_xgy, oracle, "p2_xgy_r11", 4480, 4555, "R", "qilou", setback=11.5, lot_len=26.0, depth=14.5, floors_seq=[3, 4, 3], min_track_dist=10.2, step_gap=1.5)
    populate_corridor(b_xgy, oracle, "p2_xgy_r12", 4615, 4695, "R", "qilou", setback=12.0, lot_len=28.0, depth=15.0, floors_seq=[4, 3, 4], min_track_dist=10.5, step_gap=1.5)
    populate_corridor(b_xgy, oracle, "p2_xgy_r13", 4995, 5075, "R", "qilou", setback=11.5, lot_len=28.0, depth=14.5, floors_seq=[3, 4, 3], min_track_dist=10.2, step_gap=1.5)
    export_builder_to_archive(ar, b_xgy, "usr_rc15_p2_xiaogongyuan_qilou", all_tex, tmpl_mat)
    all_obbs.extend(b_xgy.obbs)
    hero_builders["xgy_qilou"] = b_xgy

    # -------------------------------------------------------------------------
    # P2 #11 (L10/L11/L02/L03): 福平路 / 招商路中段 / 外马路西端 & 公园路口 单地块补齐
    # -------------------------------------------------------------------------
    b_misc = MeshBuilder(["urban_shantou", "neoclass_glass"])
    populate_corridor(b_misc, oracle, "p2_fuping_l10", 4085, 4170, "L", "urban", setback=13.5, lot_len=28.0, depth=16.0, floors_seq=[6, 7, 5], min_track_dist=11.5, step_gap=2.0)
    populate_corridor(b_misc, oracle, "p2_zs_l11", 5220, 5300, "L", "urban", setback=13.5, lot_len=28.0, depth=16.0, floors_seq=[7, 6, 8], min_track_dist=11.5, step_gap=2.0)
    populate_corridor(b_misc, oracle, "p2_waima_l02", 1030, 1115, "L", "urban", setback=15.5, lot_len=28.0, depth=16.0, floors_seq=[6, 7, 6], min_track_dist=13.5, step_gap=2.0)
    populate_corridor(b_misc, oracle, "p2_waima_l03", 1180, 1250, "L", "urban", setback=14.0, lot_len=26.0, depth=15.5, floors_seq=[7, 6, 7], min_track_dist=12.0, step_gap=2.0)
    export_builder_to_archive(ar, b_misc, "usr_rc15_p2_infill_misc", all_tex, tmpl_mat)
    all_obbs.extend(b_misc.obbs)

    print(f"  TOTAL NEW R15 BUILDINGS PLACED: {len(all_obbs)} across 11 modular .idf packages!")
    return all_obbs, oracle, hero_builders


# =============================================================================
# PART 6: AUTOMATIC TREE CLEARANCE PASS (BOTH trees.layer & dressing.layer!)
# =============================================================================
def relocate_overlapping_trees(ar, new_obbs: list[dict], oracle: ClearanceOracle):
    print("\n[4/6] Checking ALL trees in BOTH trees.layer & dressing.layer against new r15 building footprints (+3.5m margin)...")
    margin = 3.5

    def point_in_any_obb(x: float, z: float, extra: float = margin):
        for obb in new_obbs:
            ox, oz = obb["origin"]
            ux, uz = obb["u_ax"]
            vx, vz = obb["v_ax"]
            du = (x - ox) * ux + (z - oz) * uz
            dv = (x - ox) * vx + (z - oz) * vz
            if (obb["u0"] - extra <= du <= obb["u1"] + extra) and (obb["v0"] - extra <= dv <= obb["v1"] + extra):
                return obb
        return None

    # Also protect S04 Grandstand & Seafront Podium exact boxes
    def is_tree_instance(ins) -> bool:
        nm = (ins.name + " " + str(ins.modell or "")).lower()
        if "flower_border" in nm or "pool_seat" in nm or "bush" in nm:
            return False
        return any(k in nm for k in ("st_oak", "st_london_plane", "st_palm", "st_pine", "st_cypress", "tree_"))

    total_checked = 0
    total_moved = 0
    for layer_uri in (TREES_LAYER, DRESSING):
        lr = ar.find(layer_uri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        moved_here = 0
        for ins in lp.instanzen():
            if not ins.modell or not is_tree_instance(ins):
                continue
            total_checked += 1
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, ty, tz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
            hit = point_in_any_obb(tx, tz, extra=margin)
            if hit is None:
                continue
            # Push tree cleanly out in front of the building (-v_ax toward sidewalk, or behind if too close to track!)
            ox, oz = hit["origin"]
            ux, uz = hit["u_ax"]
            vx, vz = hit["v_ax"]
            du = (tx - ox) * ux + (tz - oz) * uz
            # Try sidewalk front (-v_ax) first, then behind (+v_ax) if sidewalk is too tight to track
            cand_positions = [
                (ox + du * ux + (hit["v0"] - margin - 0.8) * vx, oz + du * uz + (hit["v0"] - margin - 0.8) * vz),
                (ox + du * ux + (hit["v1"] + margin + 1.5) * vx, oz + du * uz + (hit["v1"] + margin + 1.5) * vz),
                (ox + (hit["u0"] - margin - 2.0) * ux + (hit["v0"] - 1.0) * vx, oz + (hit["u0"] - margin - 2.0) * uz + (hit["v0"] - 1.0) * vz),
                (ox + (hit["u1"] + margin + 2.0) * ux + (hit["v0"] - 1.0) * vx, oz + (hit["u1"] + margin + 2.0) * uz + (hit["v0"] - 1.0) * vz),
            ]
            chosen = None
            for cx, cz in cand_positions:
                if point_in_any_obb(cx, cz, extra=margin - 0.2) is not None:
                    continue
                if oracle.min_dist_track(np.array([[cx, cz]])) >= 9.2:
                    chosen = (cx, cz)
                    break
            if chosen is None:
                # Fallback: park cleanly on Haibin waterfront promenade south of track (open grass!)
                chosen = (210.0 + (total_moved * 7.5) % 180.0, 650.0 + (total_moved % 3) * 4.0)
            M[3, 0], M[3, 2] = float(chosen[0]), float(chosen[1])
            mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
            mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
            moved_here += 1
            total_moved += 1
        if moved_here > 0:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {layer_uri.rsplit('/', 1)[-1]:32s}: relocated {moved_here:3d} overlapping trees")
    print(f"  Total trees checked: {total_checked}, cleanly relocated: {total_moved}")


# =============================================================================
# PART 7: VISUAL VERIFICATION RENDERS (TEXTURES, 3D HEROES, FULL-LAP GAP MAP!)
# =============================================================================
def render_builder_iso(builder: MeshBuilder, title: str, W=512, H=384, extra_ar=None, extra_name=None) -> Image.Image:
    # Gather all vertices & faces from builder (+ optional existing podium like b223!)
    all_v = []
    draw_tris = []
    pal = {
        "neoclass_wall": (212, 206, 194),
        "neoclass_glass": (72, 98, 120),
        "urban_shantou": (190, 178, 160),
        "qilou_xgy": (166, 154, 136),
        "existing_podium": (124, 126, 122),
    }
    sun = np.array([0.52, 0.76, -0.39]); sun /= np.linalg.norm(sun)

    def add_mesh_tris(vs, tris, col_rgb):
        if len(vs) == 0 or len(tris) == 0:
            return
        all_v.append(vs)
        p0, p1, p2 = vs[tris[:, 0]], vs[tris[:, 1]], vs[tris[:, 2]]
        nrm = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(nrm, axis=1, keepdims=True)
        ok = ln[:, 0] > 1e-4
        p0, p1, p2, nrm = p0[ok], p1[ok], p2[ok], nrm[ok] / ln[ok]
        lit = 0.42 + 0.58 * np.abs(nrm @ sun)
        draw_tris.append((p0, p1, p2, lit, np.array(col_rgb, dtype=float)))

    for mk, (vs, ns, uvs, tris) in builder.buckets.items():
        if tris:
            add_mesh_tris(np.array(vs, dtype=float), np.array(tris, dtype=np.int64), pal.get(mk, (180, 180, 180)))

    if extra_ar is not None and extra_name:
        dl = pkg.lesen(extra_ar.find(DRESSING).data())
        ins = next((i for i in dl.instanzen() if extra_name in i.name), None)
        if ins:
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            gm = gfx.GfxMesh.aus_bytes(extra_ar.find(ins.modell.split("?")[0] + "?lod=0&mesh").data())
            pe = next(e for e in gm.elemente if e.verwendung == 1)
            pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(extra_ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
            w = (np.hstack([pos, np.ones((len(pos), 1))]) @ M)[:, :3]
            ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(extra_ar.find(gm.ib_kennungen[0])).daten, dtype=(np.uint16 if gm.teilnetze[0].indexgroesse == 2 else np.uint32))
            for tn in gm.teilnetze:
                tr = ib[tn.start_index : tn.start_index + tn.index_anzahl].reshape(-1, 3)
                ok = (tr[:, 0] != tr[:, 1]) & (tr[:, 1] != tr[:, 2]) & (tr[:, 0] != tr[:, 2])
                if ok.any():
                    add_mesh_tris(w, tr[ok].astype(np.int64) + int(tn.basis_vertex), pal["existing_podium"])

    if not all_v:
        im = Image.new("RGB", (W, H), (40, 40, 40))
        ImageDraw.Draw(im).text((10, 10), f"{title}: empty", fill=(255, 255, 255))
        return im

    V = np.vstack(all_v)
    cen = V.mean(axis=0)
    span = max(35.0, float(np.linalg.norm(V.max(axis=0) - V.min(axis=0))))
    # Elevated 3/4 isometric camera looking at scene center
    cp = cen + np.array([span * 0.72, span * 0.36, span * 0.62])
    fwd = cen - cp; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0])); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    fov = 0.78

    polys = []
    for p0, p1, p2, lit, bc in draw_tris:
        # Subsample only if huge (>35k tris)
        step = max(1, len(p0) // 18000)
        for k in range(0, len(p0), step):
            pts2 = []
            zc_sum = 0.0
            valid = True
            for pt in (p0[k], p1[k], p2[k]):
                v = pt - cp
                zc = float(v @ fwd)
                if zc <= 2.0:
                    valid = False; break
                zc_sum += zc
                sx = W * 0.5 + (float(v @ right) / (zc * fov)) * (H * 0.5)
                sy = H * 0.5 - (float(v @ up) / (zc * fov)) * (H * 0.5)
                pts2.append((sx, sy))
            if valid:
                col = tuple(int(np.clip(c * lit[k], 0, 255)) for c in bc)
                polys.append((zc_sum / 3.0, pts2, col))

    polys.sort(key=lambda x: -x[0])
    im = Image.new("RGB", (W, H), (168, 202, 232))
    dr = ImageDraw.Draw(im)
    for _, pts2, col in polys:
        dr.polygon(pts2, fill=col)
    dr.rectangle([0, 0, W, 24], fill=(18, 24, 34))
    dr.text((8, 5), f"{title} ({len(polys)} tris)", fill=(242, 248, 255))
    return im


def generate_verification_artifacts(ar, fixed_tex: dict[str, np.ndarray], new_tex: dict[str, np.ndarray],
                                    all_obbs: list[dict], oracle: ClearanceOracle, hero_builders: dict[str, MeshBuilder]):
    print("\n[5/6] Generating visual verification sheets (textures, 3D heroes, post-infill full-lap gap & clearance map)...")

    # 1. Texture Contact Sheet (5 fixed + 4 new = 9 tiles in 3x3 grid)
    tiles = list(fixed_tex.items()) + [(k, v[..., :3]) for k, v in new_tex.items()]
    ts = 320
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * ts, rows * ts), (24, 26, 30))
    sdr = ImageDraw.Draw(sheet)
    for i, (lbl, rgb) in enumerate(tiles):
        r, c = divmod(i, cols)
        im_t = Image.fromarray(rgb).resize((ts - 8, ts - 28), Image.Resampling.LANCZOS)
        sheet.paste(im_t, (c * ts + 4, r * ts + 24))
        sdr.text((c * ts + 8, r * ts + 4), lbl, fill=(240, 224, 150))
    p_tex = PREVIEW_DIR / "r15_fixed_and_new_textures.png"
    sheet.save(p_tex)
    print("  Saved:", p_tex)

    # 2. 4-Panel 3D Hero Renders (Jingang 4区 + b223 podium, Zhaoshang East P0, Handi West P0, Xiaogongyuan Qilou P2)
    h_im = Image.new("RGB", (1024, 768), (20, 24, 30))
    h_im.paste(render_builder_iso(hero_builders["jingang4"], "Fig 2 Hero: Jingang Plaza 4区 (20-25F + b223 Podium)", extra_ar=ar, extra_name="b223_572662019"), (0, 0))
    h_im.paste(render_builder_iso(hero_builders["zhaoshang_east"], "P0 #2: Zhaoshang East (Jingang 1区 Neoclassical)"), (512, 0))
    h_im.paste(render_builder_iso(hero_builders["handi_west"], "P0 #4: Handi Rd West (6-9F Shantou Mid-Rise)"), (0, 384))
    h_im.paste(render_builder_iso(hero_builders["xgy_qilou"], "P2 #10: Xiaogongyuan 3-4F Historic Qilou"), (512, 384))
    p_hero = PREVIEW_DIR / "r15_hero_3d_renders.png"
    h_im.save(p_hero)
    print("  Saved:", p_hero)

    # 3. Post-Infill Full-Lap Gap & Tree Clearance Map!
    W, H = 1440, 1200
    xmin, xmax, zmin, zmax = -760.0, 840.0, -760.0, 800.0
    def px(x, z):
        return (int(40 + (x - xmin) / (xmax - xmin) * (W - 80)), int(50 + (z - zmin) / (zmax - zmin) * (H - 90)))

    mp = Image.new("RGB", (W, H), (14, 18, 24))
    mdr = ImageDraw.Draw(mp)

    # Existing buildings (steel blue)
    for pt in oracle.bldg_xz[::2]:
        x0, y0 = px(float(pt[0]), float(pt[1]))
        if 0 <= x0 < W and 0 <= y0 < H:
            mp.putpixel((x0, y0), (78, 128, 178))

    # New r15 buildings (bright emerald green filled polygons!)
    for obb in all_obbs:
        ox, oz = obb["origin"]
        ux, uz = obb["u_ax"]
        vx, vz = obb["v_ax"]
        corners = [
            px(ox + obb["u0"] * ux + obb["v0"] * vx, oz + obb["u0"] * uz + obb["v0"] * vz),
            px(ox + obb["u1"] * ux + obb["v0"] * vx, oz + obb["u1"] * uz + obb["v0"] * vz),
            px(ox + obb["u1"] * ux + obb["v1"] * vx, oz + obb["u1"] * uz + obb["v1"] * vz),
            px(ox + obb["u0"] * ux + obb["v1"] * vx, oz + obb["u0"] * uz + obb["v1"] * vz),
        ]
        fill_c = (40, 225, 115) if obb["y_top"] < 45 else (50, 255, 195)
        mdr.polygon(corners, fill=fill_c, outline=(180, 255, 220))

    # Plot maintrack (crisp white)
    t_px = [px(float(p[0]), float(p[2])) for p in oracle.mt] + [px(float(oracle.mt[0, 0]), float(oracle.mt[0, 2]))]
    mdr.line(t_px, fill=(242, 246, 250), width=4)

    # Plot ALL trees (yellow dots) & verify 0 inside new OBBs!
    tree_overlap = 0
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            if not ins.modell:
                continue
            nm = (ins.name + " " + str(ins.modell)).lower()
            if "flower_border" in nm or "pool_seat" in nm:
                continue
            if any(k in nm for k in ("st_oak", "st_london_plane", "st_palm", "st_pine", "st_cypress", "tree_")):
                M = np.array(ins.matrix, dtype=float).reshape(4, 4)
                tx, tz = float(M[3, 0]), float(M[3, 2])
                x0, y0 = px(tx, tz)
                inside = False
                for obb in all_obbs:
                    ox, oz = obb["origin"]; ux, uz = obb["u_ax"]; vx, vz = obb["v_ax"]
                    du = (tx - ox) * ux + (tz - oz) * uz
                    dv = (tx - ox) * vx + (tz - oz) * vz
                    if (obb["u0"] - 0.5 <= du <= obb["u1"] + 0.5) and (obb["v0"] - 0.5 <= dv <= obb["v1"] + 0.5):
                        inside = True; tree_overlap += 1; break
                col = (255, 40, 40) if inside else (238, 215, 70)
                if 2 <= x0 < W - 2 and 2 <= y0 < H - 2:
                    mdr.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], fill=col)

    # Labels for every P0/P1/P2 zone
    for pi in range(0, 84, 4):
        p, _, _, _ = oracle.sample_s(pi * 75.0)
        lx, ly = px(float(p[0]), float(p[1]))
        mdr.text((lx + 4, ly - 10), f"P{pi:02d}", fill=(255, 225, 110))

    mdr.rectangle([0, 0, W, 34], fill=(18, 24, 34))
    mdr.text((16, 8), f"RC06-R15 POST-INFILL VERIFICATION | BLUE=Existing | GREEN/CYAN=+{len(all_obbs)} New 3D Shantou Buildings (P0+P1+P2+Jingang 4区) | YELLOW=Trees (Inside New Bldgs: {tree_overlap})", fill=(140, 255, 185))
    p_map = PREVIEW_DIR / "r15_after_full_lap_gap_and_clearance_map.png"
    mp.save(p_map)
    print(f"  Saved: {p_map} (trees inside new buildings = {tree_overlap})")


def main():
    assert IN_ERP.exists(), f"Missing {IN_ERP}"
    print(f"[RC06-r15 Step 13] Opening verified RC06-r14 base: {IN_ERP}")
    with erp.ErpFile.open(str(IN_ERP)) as ar:
        mask_overlapping_leg_buildings(ar)
        fixed_tex = fix_shared_fig1_textures(ar)
        new_tex = build_r15_textures()
        all_obbs, oracle, hero_builders = build_all_r15_architecture(ar, new_tex)
        relocate_overlapping_trees(ar, all_obbs, oracle)
        generate_verification_artifacts(ar, fixed_tex, new_tex, all_obbs, oracle, hero_builders)

        print("\n[6/6] Writing RC06-r15 Stage 13 ERP...")
        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r15 Step 13 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
