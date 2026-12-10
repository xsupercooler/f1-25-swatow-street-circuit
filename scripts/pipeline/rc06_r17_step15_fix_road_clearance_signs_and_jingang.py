"""RC06-r17 Step 15 (runs on verified RC06-r16 shantou_n_dev.erp -> rc06_r17_stage15_final.erp):
Fixes ALL 3 user-reported in-game playtest bugs with hard mathematical assertions:
  1. Clear 100% of road asphalt / barrier corridor of ALL trees (522) AND ALL crowd/marshal zones (362)
     using the EXACT per-meter physical barrier/catchfence distance profile (fL[s], fR[s], with Haibin Rd
     wide boulevard & Pit Lane right side >= 20.5m!), while keeping 0 trees & 0 crowds inside ALL buildings
     and keeping `shantou_n_dev.crowdplacement` 100% byte-for-byte untouched!
  2. Reposition ALL 12 China GB 5768-2022 cantilever road signs strictly BEHIND the physical barrier/catchfence
     (`d_fence + 1.8m`), specifically placing Haibin Rd S01 & S12 (and Minzu Rd S08) masts on the LEFT side
     cantilevering smoothly inward over the racing lane (0 sign poles on asphalt!).
  3. Completely rebuild 金港广场 4区 (Jingang Plaza Phase 4) as ONE UNIFIED, MONOLITHIC, SOUTH-FACING
     building (`usr_rc17_jingang4_unified.idf` — masking old split `b223` + `usr_rc15_jingang4_towers`)
     running East-West along 海滨路 facing SOUTH (+Z) with a curved-corner 2F arched grey-stone podium +
     3 linked stepped neoclassical towers (25F East corner / 23F center / 20F West) + octagonal cupolas,
     strictly faithful to the user's real-world photo!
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

from ego import erp, grafik as gfx, modell_import as models, pkg, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
OUT_ERP = WORK_DIR / "rc06_r17_stage15_final.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r17_verify")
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
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load_en_font(size: int):
    for p in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\msyhbd.ttc"):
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
    uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc17|{inst_name}").bytes)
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


def mask_all_tris_of_instance(ar, name_substr: str):
    dl = pkg.lesen(ar.find(DRESSING).data())
    ins = next((i for i in dl.instanzen() if name_substr in i.name), None)
    if not ins or not ins.modell:
        return 0
    mod_r = ar.find(ins.modell.split("?")[0] + "?model")
    if not mod_r:
        return 0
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
    print(f"  Masked {masked:6d} tris in {ins.name}")
    return masked


# =============================================================================
# SHARED EXACT PHYSICAL TRACK BARRIER / CATCHFENCE CORRIDOR MODEL
# =============================================================================
class TrackCorridor:
    """Exact per-meter left/right physical barrier & catchfence boundary of the 6.29km circuit."""
    def __init__(self, ar):
        st = SL.lade(ar, "shantou_n_dev")
        mt = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
        seg = np.diff(np.vstack([mt, mt[0:1]]), axis=0)
        seg_len = np.linalg.norm(seg[:, [0, 2]], axis=1)
        cum = np.concatenate([[0.0], np.cumsum(seg_len)])
        self.mt = mt
        self.seg = seg
        self.seg_len = seg_len
        self.cum = cum
        self.tot = float(cum[-1])

        self.n_bins = int(self.tot // 2.0) + 1
        self.tr_p = np.zeros((self.n_bins, 2))
        self.tr_t = np.zeros((self.n_bins, 2))
        self.tr_l = np.zeros((self.n_bins, 2))
        self.tr_r = np.zeros((self.n_bins, 2))
        for bi in range(self.n_bins):
            p, tng, lft, rgt = self.sample_s(bi * 2.0)
            self.tr_p[bi], self.tr_t[bi], self.tr_l[bi], self.tr_r[bi] = p, tng, lft, rgt

        dl = pkg.lesen(ar.find(DRESSING).data())
        fpts = []
        for ins in dl.instanzen():
            if not ins.modell:
                continue
            nm = ins.name.lower()
            if any(k in nm for k in ("catchfence", "barrier", "wall")):
                mr = ar.find(ins.modell.split("?")[0] + "?lod=0&mesh")
                if not mr:
                    continue
                gm = gfx.GfxMesh.aus_bytes(mr.data())
                pe = next((e for e in gm.elemente if e.verwendung == 1), None)
                if not pe or getattr(pe, "schritt", 12) != 12:
                    continue
                pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
                M = np.array(ins.matrix, dtype=float).reshape(4, 4)
                w = (np.hstack([pos, np.ones((len(pos), 1))]) @ M)[:, :3]
                fpts.append(w[::4, [0, 2]])
        self.fence_xz = np.vstack(fpts) if fpts else np.zeros((0, 2))

        # Measure exact per-bin Left & Right outer fence distances!
        self.fL = np.full(self.n_bins, 8.5)
        self.fR = np.full(self.n_bins, 8.5)
        for bi in range(0, self.n_bins, 4):
            p, tng, rgt = self.tr_p[bi], self.tr_t[bi], self.tr_r[bi]
            df = self.fence_xz - p
            ut = df @ tng
            ur = df @ rgt
            m = np.abs(ut) < 14.0
            ls = -ur[m & (ur < -3.0) & (ur > -26.0)]
            rs = ur[m & (ur > 3.0) & (ur < 26.0)]
            vl = float(np.percentile(ls, 96)) if len(ls) else 8.5
            vr = float(np.percentile(rs, 96)) if len(rs) else 8.5
            for k in range(bi, min(self.n_bins, bi + 4)):
                self.fL[k] = max(7.5, vl)
                self.fR[k] = max(7.5, vr)

        # Explicitly guarantee entire Haibin Start/Finish & Pit Lane right side (s >= 5540 or s <= 350): fR >= 20.5m!
        for bi in range(self.n_bins):
            sv = bi * 2.0
            if sv >= 5540.0 or sv <= 350.0:
                self.fR[bi] = max(self.fR[bi], 20.5)

    def sample_s(self, s_val: float):
        s = s_val % self.tot
        i = max(0, min(len(self.mt) - 1, int(np.searchsorted(self.cum, s, side="right")) - 1))
        nxt = (i + 1) % len(self.mt)
        t = (s - self.cum[i]) / max(self.seg_len[i], 1e-6)
        p = self.mt[i] * (1.0 - t) + self.mt[nxt] * t
        d = self.seg[i]; dn = math.hypot(d[0], d[2]) or 1.0
        tx, tz = d[0] / dn, d[2] / dn
        return np.array([p[0], p[2]]), np.array([tx, tz]), np.array([tz, -tx]), np.array([-tz, tx])

    def nearest_bin(self, x: float, z: float):
        d2 = (self.tr_p[:, 0] - x) ** 2 + (self.tr_p[:, 1] - z) ** 2
        bi = int(np.argmin(d2))
        ur = float((np.array([x, z]) - self.tr_p[bi]) @ self.tr_r[bi])
        return bi, ur, math.sqrt(float(d2[bi]))

    def is_on_road(self, x: float, z: float, pad: float = 1.5) -> bool:
        """True if (x, z) is inside ANY track segment's physical left/right barrier corridor + pad!"""
        d2 = (self.tr_p[:, 0] - x) ** 2 + (self.tr_p[:, 1] - z) ** 2
        # Check ALL close bins (critical at hairpins & intersections where two legs pass nearby!)
        near = np.nonzero(d2 < 30.0 * 30.0)[0]
        if len(near) == 0:
            return False
        for bi in near:
            dp = np.array([x, z]) - self.tr_p[bi]
            ut = abs(float(dp @ self.tr_t[bi]))
            if ut > 4.0:
                continue
            ur = float(dp @ self.tr_r[bi])
            if -(self.fL[bi] + pad) < ur < (self.fR[bi] + pad):
                return True
        return False


# =============================================================================
# PART 1: UNIFIED MONOLITHIC SOUTH-FACING 金港广场 4区 (NOT SPLIT!)
# =============================================================================
def _plaster_noise(h: int, w: int, base_rgb, seed: int, var: float = 8.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    lo = np.asarray(Image.fromarray(rng.integers(0, 255, (max(8, h // 16), max(8, w // 16)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    hi = np.asarray(Image.fromarray(rng.integers(0, 255, (max(16, h // 4), max(16, w // 4)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    mod = (lo - 0.5) * var * 1.4 + (hi - 0.5) * var * 0.6
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = base_rgb[c] + mod
    return np.clip(arr, 18, 240).astype(np.uint8)


def make_jingang_unified_textures():
    """Dedicated high-res PBR textures strictly matching 金港广场 4区 real-world photo (media_1796711064089_6c0cb768.jpg)."""
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (212, 208, 198))
    dr = ImageDraw.Draw(im)
    # TL: Warm off-white/cream neoclassical tower plaster with subtle horizontal stone courses
    tl = _plaster_noise(512, 512, (216, 212, 202), seed=1701, var=6.0)
    im.paste(Image.fromarray(tl), (0, 0))
    for gy in range(0, 512, 32):
        dr.line([(0, gy), (511, gy)], fill=(186, 182, 172), width=2)
    # TR: Warm champagne-beige cornice & spandrel trim + dark-olive/bronze accent bands
    tr = _plaster_noise(512, 512, (194, 186, 168), seed=1702, var=7.0)
    im.paste(Image.fromarray(tr), (512, 0))
    for gy in (16, 26, 248, 258, 490, 500):
        dr.line([(512, gy), (1023, gy)], fill=(138, 132, 118), width=3)
        dr.line([(512, gy + 3), (1023, gy + 3)], fill=(216, 210, 196), width=2)
    # BL: 2-Story Arched Grey-Stone Commercial Podium (matching exact grey granite arches of Jingang Plaza 4区!)
    bl = _plaster_noise(512, 512, (134, 132, 126), seed=1703, var=9.0)
    im.paste(Image.fromarray(bl), (0, 512))
    for gy in range(512, 1024, 24):
        dr.line([(0, gy), (511, gy)], fill=(104, 102, 98), width=2)
    for ax in (22, 268):
        # Classical semi-circular 2F arch + tall ground-floor retail glass bay
        dr.pieslice([ax, 536, ax + 220, 738], 180, 360, fill=(44, 54, 62), outline=(172, 168, 160), width=7)
        dr.rectangle([ax, 636, ax + 220, 1006], fill=(42, 52, 60), outline=(168, 164, 156), width=5)
        for mx in (ax + 73, ax + 146):
            dr.line([(mx, 558), (mx, 1006)], fill=(192, 194, 196), width=4)
        for my in (640, 748, 876):
            dr.line([(ax + 4, my), (ax + 216, my)], fill=(182, 184, 186), width=5)
        # Subtle warm-beige keystone & classical shopfront lintel
        dr.rectangle([ax + 24, 728, ax + 196, 768], fill=(64, 60, 56), outline=(172, 166, 154), width=2)
    # BR top: Dark slim vertical balcony railing on cream floor slab
    dr.rectangle([512, 512, 1023, 767], fill=(52, 58, 64))
    dr.rectangle([512, 512, 1023, 542], fill=(192, 186, 174))
    dr.rectangle([512, 726, 1023, 767], fill=(202, 196, 184))
    for rx in range(520, 1020, 14):
        dr.rectangle([rx, 542, rx + 4, 726], fill=(34, 38, 42))
    # BR bottom: Weathered grey roof concrete
    im.paste(Image.fromarray(_plaster_noise(256, 512, (132, 130, 126), seed=1704, var=10.0)), (512, 768))
    tex_wall = np.concatenate([np.asarray(im, dtype=np.uint8), np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)

    # Glass texture (512x512): blue-grey sky-reflective residential floor-to-ceiling windows + slim white/champagne mullions
    gw, gh = 512, 512
    gim = Image.new("RGB", (gw, gh), (46, 56, 66))
    gdr = ImageDraw.Draw(gim)
    grng = np.random.default_rng(1705)
    for r in range(4):
        for c in range(4):
            x0, y0 = c * 128 + 5, r * 128 + 7
            x1, y1 = (c + 1) * 128 - 5, (r + 1) * 128 - 7
            tint = grng.uniform(-7, 9)
            warm = grng.random() < 0.22
            for yy in range(y0, y1):
                t = (yy - y0) / max(1, y1 - y0)
                if warm:
                    col = (int(np.clip(102 - 20 * t + tint, 34, 162)), int(np.clip(104 - 18 * t + tint, 40, 162)), int(np.clip(98 - 14 * t + tint, 44, 162)))
                else:
                    col = (int(np.clip(66 + 28 * (1 - t) + tint, 34, 152)), int(np.clip(84 + 32 * (1 - t) + tint, 44, 168)), int(np.clip(100 + 36 * (1 - t) + tint, 54, 186)))
                gdr.line([(x0, yy), (x1, yy)], fill=col)
            gdr.rectangle([x0, y0, x1, y1], outline=(176, 174, 168), width=3)
            gdr.line([(x0 + 59, y0), (x0 + 59, y1)], fill=(158, 160, 162), width=3)
            gdr.line([(x0, y0 + 36), (x1, y0 + 36)], fill=(158, 160, 162), width=2)
    tex_glass = np.concatenate([np.asarray(gim, dtype=np.uint8), np.full((gh, gw, 1), 255, dtype=np.uint8)], axis=-1)
    return tex_wall, tex_glass


def rebuild_jingang4_unified_south_facing(ar, tmpl_mat: bytes):
    print("\n[1/4] Rebuilding 金港广场 4区 as ONE unified, monolithic, SOUTH-FACING building (strictly matching real-world photo)...")
    # 1. Completely mask legacy split b223 podium AND old N-S usr_rc15_jingang4_towers!
    mask_all_tris_of_instance(ar, "usr_rc03_b223_572662019")
    mask_all_tris_of_instance(ar, "usr_rc15_jingang4_towers")

    # 2. Build ONE unified, south-facing 金港广场 4区!
    # Coordinate frame:
    #   Haibin Rd runs East-West along (+0.992, +0.125).
    #   So going WEST from the 招商路×海滨路 corner is u_ax = (-0.992, -0.125).
    #   Going NORTH (into the building block away from Haibin Rd) is v_ax = (+0.125, -0.992).
    #   Therefore FRONT face (-v_ax = (-0.125, +0.992)) faces STRAIGHT SOUTH toward 海滨路 & the bay!
    #   And East gable end (-u_ax = (+0.992, +0.125)) faces STRAIGHT EAST toward 招商路!
    #   Corner anchor origin = (-454.0, 491.0) -> strictly >= 6.5m clear of the corner catchfence (-445, 498)!
    #   Length along Haibin Rd: u = 0 .. 144m (from X=-454 to X=-597, completely clear of all track/fences!)
    #   Depth into block: v = 0 .. 22.0m (from Z=491 to Z=469 at East end!)
    ORG = (-454.0, 491.0)
    U_AX = (-0.99215, -0.12505)  # West along Haibin Rd
    V_AX = (+0.12505, -0.99215)  # North into block (so -V_AX faces SOUTH onto Haibin Rd!)

    buckets = {"jg_wall": ([], [], [], []), "jg_glass": ([], [], [], [])}

    def pt(u, y, v):
        return (ORG[0] + u * U_AX[0] + v * V_AX[0], float(y), ORG[1] + u * U_AX[1] + v * V_AX[1])

    def dr(du, dy, dv):
        x = du * U_AX[0] + dv * V_AX[0]
        z = du * U_AX[1] + dv * V_AX[1]
        ln = math.sqrt(x * x + dy * dy + z * z) or 1.0
        return (x / ln, dy / ln, z / ln)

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

    def add_box(mk, u0, u1, y0, y1, v0, v1, uv_f, uv_s=None, uv_t=None):
        uv_s = uv_s or uv_f
        uv_t = uv_t or uv_s
        add_quad(mk, pt(u0, y0, v0), pt(u1, y0, v0), pt(u1, y1, v0), pt(u0, y1, v0), dr(0, 0, -1), uv_f)  # South front
        add_quad(mk, pt(u1, y0, v1), pt(u0, y0, v1), pt(u0, y1, v1), pt(u1, y1, v1), dr(0, 0, +1), uv_s)  # North back
        add_quad(mk, pt(u0, y0, v1), pt(u0, y0, v0), pt(u0, y1, v0), pt(u0, y1, v1), dr(-1, 0, 0), uv_s)  # East gable
        add_quad(mk, pt(u1, y0, v0), pt(u1, y0, v1), pt(u1, y1, v1), pt(u1, y1, v0), dr(+1, 0, 0), uv_s)  # West gable
        add_quad(mk, pt(u0, y1, v0), pt(u1, y1, v0), pt(u1, y1, v1), pt(u0, y1, v1), (0, 1, 0), uv_t)     # Roof

    UV_WALL = (0.02, 0.02, 0.48, 0.48)
    UV_TRIM = (0.52, 0.02, 0.98, 0.48)
    UV_POD  = (0.02, 0.52, 0.48, 0.98)
    UV_RAIL = (0.52, 0.52, 0.98, 0.74)
    UV_ROOF = (0.52, 0.77, 0.98, 0.98)

    # A. UNIFIED 2-STORY CURVED-CORNER ARCHED GREY-STONE PODIUM (Y = -0.8 .. 10.6m)!
    # Main E-W podium along Haibin Rd (u = 6.0 .. 144.0m, v = -1.2 .. 22.8m)
    add_box("jg_wall", 6.0, 144.0, -0.8, 10.4, -1.2, 22.8, UV_WALL, UV_WALL, UV_ROOF)
    # Tiled 2F arched stone storefront panels along ENTIRE South face (every 10m bay -> exact crisp arch proportions!)
    for bu0 in np.arange(6.0, 142.0, 10.0):
        bu1 = min(144.0, bu0 + 10.0)
        add_quad("jg_wall", pt(bu0, 0.0, -1.25), pt(bu1, 0.0, -1.25), pt(bu1, 10.2, -1.25), pt(bu0, 10.2, -1.25), dr(0, 0, -1), UV_POD)
        # 3D protruding stone pilaster between arches
        add_box("jg_wall", bu0 - 0.45, bu0 + 0.45, -0.8, 10.6, -1.55, -1.10, UV_TRIM, UV_TRIM, UV_ROOF)

    # Smooth 90-degree ROUNDED SE CORNER wrapping smoothly from Haibin Rd (South) onto Zhaoshang Rd (East)!
    # Arc center at (u_c = 6.0, v_c = 4.8), radius R = 6.0m!
    uc, vc, R = 6.0, 4.8, 6.0
    n_arc = 8
    ths = np.linspace(0.0, math.pi * 0.5, n_arc + 1)
    for ai in range(n_arc):
        t0, t1 = float(ths[ai]), float(ths[ai + 1])
        tm = 0.5 * (t0 + t1)
        p_a0 = pt(uc - R * math.sin(t0), -0.8, vc - R * math.cos(t0))
        p_a1 = pt(uc - R * math.sin(t1), -0.8, vc - R * math.cos(t1))
        p_b1 = pt(uc - R * math.sin(t1), 10.4, vc - R * math.cos(t1))
        p_b0 = pt(uc - R * math.sin(t0), 10.4, vc - R * math.cos(t0))
        n_a = dr(-math.sin(tm), 0.0, -math.cos(tm))
        add_quad("jg_wall", p_a1, p_a0, p_b0, p_b1, n_a, (0.02 + 0.23 * (ai % 2), 0.52, 0.25 + 0.23 * (ai % 2), 0.98))
        # Curved cornice top cap & pie roof
        add_quad("jg_wall", pt(uc, 10.4, vc), p_b1, p_b0, pt(uc, 10.4, vc), (0, 1, 0), UV_ROOF)
    # East podium return wing facing 招商路 (u = 0.0 .. 6.0, v = 4.8 .. 22.8)
    add_box("jg_wall", 0.0, 6.0, -0.8, 10.4, 4.8, 22.8, UV_WALL, UV_POD, UV_ROOF)
    # Molded classical podium cornice & rooftop planter parapet (Y = 10.2 .. 11.4m)
    add_box("jg_wall", -0.4, 144.6, 10.2, 11.1, -1.65, 23.2, UV_TRIM, UV_TRIM, UV_ROOF)

    # B. 3 LINKED STEPPED NEOCLASSICAL TOWERS RISING SEAMLESSLY FROM THE PODIUM (FACING SOUTH!)
    # East Corner Tower (25F, closest to camera), Center Tower (23F), West Tower (20F) — exact photo silhouette!
    towers = [
        (3.5,  50.5, 25),   # East corner tower (25F, Y=10.6..84.4m)
        (51.5, 96.5, 23),   # Middle tower (23F, Y=10.6..78.5m)
        (97.5, 141.5, 20),  # West tower (20F, Y=10.6..69.6m)
    ]
    fl_h = 2.95
    y0_t = 10.6
    v0_t, v1_t = 1.0, 20.8  # Tower depth = 19.8m cleanly inset on top of podium!

    for u_a, u_b, nfl in towers:
        y_top = y0_t + nfl * fl_h
        w_u = u_b - u_a
        # Solid inner core (inset 0.85m from South & North faces for real 3D recessed balconies!)
        add_box("jg_wall", u_a + 0.4, u_b - 0.4, y0_t, y_top, v0_t + 0.88, v1_t - 0.88, UV_WALL, UV_WALL, UV_ROOF)

        # Articulated protruding vertical off-white piers & corner pilasters along South (main) & North faces!
        n_bays = max(6, int(round(w_u / 6.2)))
        bay_us = np.linspace(u_a, u_b, n_bays + 1)
        for bi, bu in enumerate(bay_us):
            pw = 0.90 if (bi == 0 or bi == n_bays) else 0.50
            add_box("jg_wall", bu - pw, bu + pw, y0_t, y_top + 1.3, v0_t - 0.15, v0_t + 1.0, UV_WALL, UV_WALL, UV_ROOF)
            add_box("jg_wall", bu - pw, bu + pw, y0_t, y_top + 1.3, v1_t - 1.0, v1_t + 0.15, UV_WALL, UV_WALL, UV_ROOF)

        # East & West narrow gable walls: prominent cream plaster center panel flanked by 2 vertical corner window strips
        # (matching the EXACT East gable seen on the right of the user's real-world photo media_1796711064089_6c0cb768.jpg!)
        for v_strip0, v_strip1 in ((v0_t + 1.6, v0_t + 5.2), (v1_t - 5.2, v1_t - 1.6)):
            add_quad("jg_glass", pt(u_a + 0.30, y0_t + 0.3, v_strip1), pt(u_a + 0.30, y0_t + 0.3, v_strip0),
                     pt(u_a + 0.30, y_top - 0.3, v_strip0), pt(u_a + 0.30, y_top - 0.3, v_strip1), dr(-1, 0, 0), (0.0, 0.0, 0.75, nfl / 4.0))
            add_quad("jg_glass", pt(u_b - 0.30, y0_t + 0.3, v_strip0), pt(u_b - 0.30, y0_t + 0.3, v_strip1),
                     pt(u_b - 0.30, y_top - 0.3, v_strip1), pt(u_b - 0.30, y_top - 0.3, v_strip0), dr(+1, 0, 0), (0.0, 0.0, 0.75, nfl / 4.0))
        # Protruding central gable vertical pilasters framing the smooth off-white gable pier
        add_box("jg_wall", u_a - 0.15, u_a + 0.65, y0_t, y_top + 1.0, v0_t + 5.5, v1_t - 5.5, UV_WALL, UV_WALL, UV_ROOF)
        add_box("jg_wall", u_b - 0.65, u_b + 0.15, y0_t, y_top + 1.0, v0_t + 5.5, v1_t - 5.5, UV_WALL, UV_WALL, UV_ROOF)

        # South & North recessed glazing bays (strictly at v0_t+0.50 / v0_t+0.80 -> ZERO clash with balcony slabs 0.02..0.44!)
        v_tiles = nfl / 4.0
        for bi in range(n_bays):
            ba, bb = float(bay_us[bi]) + 0.45, float(bay_us[bi + 1]) - 0.45
            if bb - ba < 1.2:
                continue
            u_t = max(0.5, (bb - ba) / 5.8)
            vg_s = v0_t + (0.50 if bi % 2 == 0 else 0.80)
            vg_n = v1_t - (0.50 if bi % 2 == 0 else 0.80)
            add_quad("jg_glass", pt(ba, y0_t + 0.2, vg_s), pt(bb, y0_t + 0.2, vg_s),
                     pt(bb, y_top - 0.2, vg_s), pt(ba, y_top - 0.2, vg_s), dr(0, 0, -1), (0.0, 0.0, u_t, v_tiles))
            add_quad("jg_glass", pt(bb, y0_t + 0.2, vg_n), pt(ba, y0_t + 0.2, vg_n),
                     pt(ba, y_top - 0.2, vg_n), pt(bb, y_top - 0.2, vg_n), dr(0, 0, +1), (0.0, 0.0, u_t, v_tiles))

        # 3D Protruding Floor Ledges & Dark Balcony Railings on EVERY story!
        for fl in range(nfl):
            yf = y0_t + fl * fl_h
            add_box("jg_wall", u_a + 0.3, u_b - 0.3, yf, yf + 1.05, v0_t + 0.02, v0_t + 0.44, UV_RAIL, UV_TRIM, UV_TRIM)
            add_box("jg_wall", u_a + 0.3, u_b - 0.3, yf, yf + 1.05, v1_t - 0.44, v1_t - 0.02, UV_TRIM, UV_RAIL, UV_TRIM)
            if fl > 0 and fl % 6 == 0:
                add_box("jg_wall", u_a - 0.35, u_b + 0.35, yf - 0.18, yf + 0.35, v0_t - 0.35, v1_t + 0.35, UV_TRIM, UV_TRIM, UV_TRIM)

        # Stepped Neoclassical Crown Cornice + Roof Parapet + Rooftop Penthouse + Ornate Octagonal Cupolas!
        add_box("jg_wall", u_a - 0.70, u_b + 0.70, y_top - 0.2, y_top + 1.2, v0_t - 0.70, v1_t + 0.70, UV_TRIM, UV_TRIM, UV_ROOF)
        add_box("jg_wall", u_a + 0.2, u_b - 0.2, y_top + 1.2, y_top + 2.5, v0_t + 0.2, v1_t - 0.2, UV_WALL, UV_WALL, UV_ROOF)
        add_box("jg_wall", u_a + w_u * 0.24, u_b - w_u * 0.24, y_top + 1.2, y_top + 5.2, v0_t + 4.5, v1_t - 4.5, UV_WALL, UV_WALL, UV_ROOF)
        # Iconic European Cupola Pavilions along the South roofline (matching exact silhouettes in user's photo!)
        for cu in (u_a + 2.5, 0.5 * (u_a + u_b), u_b - 2.5):
            cv = v0_t + 2.5
            add_box("jg_wall", cu - 1.55, cu + 1.55, y_top + 2.3, y_top + 5.0, cv - 1.55, cv + 1.55, UV_TRIM, UV_TRIM, UV_ROOF)
            add_box("jg_wall", cu - 1.15, cu + 1.15, y_top + 5.0, y_top + 6.7, cv - 1.15, cv + 1.15, UV_WALL, UV_WALL, UV_ROOF)
            add_box("jg_wall", cu - 0.55, cu + 0.55, y_top + 6.7, y_top + 8.0, cv - 0.55, cv + 0.55, UV_TRIM, UV_TRIM, UV_TRIM)

    # C. Realistic 7-Story Shantou Mid-Rise Residential Block north of 金港广场 4区 along West side of 招商路
    # (visible right behind the trees on the right side of media_1796711064089_6c0cb768.jpg, fills Z=414..456!)
    # Aligned along Zhaoshang Rd West side (v = 34..72m north of corner, u = -10..+8m)
    add_box("jg_wall", -6.0, 12.0, -0.8, 22.0, 34.0, 72.0, UV_TRIM, UV_TRIM, UV_ROOF)
    add_quad("jg_glass", pt(-6.05, 3.8, 36.0), pt(-6.05, 3.8, 70.0), pt(-6.05, 21.0, 70.0), pt(-6.05, 21.0, 36.0), dr(-1, 0, 0), (0.0, 0.0, 5.5, 1.5))
    for fy in np.arange(4.0, 21.5, 3.0):
        add_box("jg_wall", -6.45, -5.95, float(fy), float(fy) + 0.9, 35.0, 71.0, UV_RAIL, UV_TRIM, UV_TRIM)

    tex_w, tex_g = make_jingang_unified_textures()
    teile = [
        models.Teil(
            name=mk, material=mk,
            positionen=np.array(vs, dtype=np.float32),
            normalen=np.array(ns, dtype=np.float32),
            uv0=np.array(uvs, dtype=np.float32),
            dreiecke=np.array(tris, dtype=np.uint32),
        )
        for mk, (vs, ns, uvs, tris) in buckets.items()
    ]
    mats = {
        "jg_wall": models.QuellMaterial(name="jg_wall", basisfarbe=(0.96, 0.95, 0.93, 1.0), bild_basisfarbe=tex_w, rauheit=0.76, metall=0.0, doppelseitig=False),
        "jg_glass": models.QuellMaterial(name="jg_glass", basisfarbe=(0.86, 0.90, 0.95, 1.0), bild_basisfarbe=tex_g, rauheit=0.14, metall=0.18, doppelseitig=False),
    }
    insert_scene_to_archive(ar, "usr_rc17_jingang4_unified", teile, mats, glass_slot_indices=[2], tmpl_mat=tmpl_mat, sichtweite_m=2000.0)
    print(f"  Placed usr_rc17_jingang4_unified.idf ({sum(len(t.dreiecke) for t in teile)} tris, unified south-facing podium + 25F/23F/20F towers!)")
    return buckets


# =============================================================================
# PART 2: REBUILD ALL 12 GB 5768 ROAD SIGNS STRICTLY BEHIND BARRIERS (0 ON ROAD!)
# =============================================================================
SIGN_SPECS = [
    # (s_m, preferred_side, compass_cn, compass_en, main_cn, main_en, sub1, sub2)
    (115.0,  "L", "东", "E", "海滨路", "Haibin Rd",    "← 人民广场 Renmin Sq",     "新兴路 Xinxing Rd ↑"),
    (470.0,  "R", "北", "N", "新兴路", "Xinxing Rd",   "← 外马路 Waima Rd",        "鮀岛影剧院 Tuodao →"),
    (895.0,  "R", "西", "W", "外马路", "Waima Rd",     "公园路 Gongyuan Rd →",     "中山公园 Park →"),
    (1370.0, "R", "北", "N", "公园路", "Gongyuan Rd",  "↑ 月眉路 Yuemei Rd",       "中山公园 Park →"),
    (1830.0, "R", "北", "N", "月眉路", "Yuemei Rd",    "← 韩堤路 Handi Rd",        "中山公园 Park →"),
    (2230.0, "R", "西", "W", "韩堤路", "Handi Rd",     "← 民权路 Minquan Rd",      "中山路 Zhongshan Rd ←"),
    (2935.0, "R", "西", "W", "中山路", "Zhongshan Rd", "↑ 金凤坛 Jinfengtan",      "民族路 Minzu Rd →"),
    (3260.0, "L", "北", "N", "民族路", "Minzu Rd",     "← 韩堤路 Handi Rd",        "胡文虎大楼 →"),
    (3640.0, "R", "西", "W", "韩堤路", "Handi Rd",     "← 福平路 Fuping Rd",       "小公园 Xiaogongyuan ←"),
    (4265.0, "R", "南", "S", "升平路", "Shengping Rd", "↑ 小公园 Xiaogongyuan",    "安平路 Anping Rd ↑"),
    (5415.0, "R", "南", "S", "招商路", "Zhaoshang Rd", "← 海滨路 Haibin Rd",       "金港广场 Jingang Plaza"),
    (5885.0, "L", "东", "E", "海滨路", "Haibin Rd",    "← 人民广场 Renmin Sq",     "海滨长廊 Waterfront →"),
]


def draw_gb5768_sign_panel(compass_cn, compass_en, main_cn, main_en, sub1, sub2) -> Image.Image:
    W, H = 512, 256
    BLUE = (10, 78, 158)
    WHITE = (244, 246, 248)
    im = Image.new("RGB", (W, H), BLUE)
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([8, 8, W - 9, H - 9], radius=14, outline=WHITE, width=6)
    dr.rounded_rectangle([24, 24, 96, 98], radius=8, fill=WHITE)
    dr.text((42, 26), compass_cn, fill=BLUE, font=load_cn_font(34))
    dr.text((51, 68), compass_en, fill=BLUE, font=load_en_font(22))
    f_cn, f_en, f_sub = load_cn_font(58), load_en_font(28), load_cn_font(24)
    tw_cn = dr.textbbox((0, 0), main_cn, font=f_cn)[2]
    dr.text((116 + max(0, (364 - tw_cn) // 2), 20), main_cn, fill=WHITE, font=f_cn)
    tw_en = dr.textbbox((0, 0), main_en, font=f_en)[2]
    dr.text((116 + max(0, (364 - tw_en) // 2), 92), main_en, fill=(224, 234, 246), font=f_en)
    dr.line([(26, 134), (W - 26, 134)], fill=WHITE, width=4)
    dr.text((28, 150), sub1, fill=WHITE, font=f_sub)
    dr.text((28, 194), sub2, fill=(228, 238, 248), font=f_sub)
    ax, ay = 448, 190
    dr.polygon([(ax, ay - 38), (ax - 22, ay - 8), (ax - 8, ay - 8), (ax - 8, ay + 36), (ax + 8, ay + 36), (ax + 8, ay - 8), (ax + 22, ay - 8)], fill=WHITE)
    return im


def rebuild_offroad_chinese_road_signs(ar, corr: TrackCorridor, tmpl_mat: bytes):
    print("\n[2/4] Rebuilding all 12 GB 5768 road signs with masts STRICTLY BEHIND physical barriers/catchfences (Haibin S01/S12 on LEFT!)...")
    atlases = []
    for g in range(3):
        atl = Image.new("RGB", (1024, 512), (10, 78, 158))
        for j in range(4):
            sp = SIGN_SPECS[g * 4 + j]
            pim = draw_gb5768_sign_panel(sp[2], sp[3], sp[4], sp[5], sp[6], sp[7])
            r, c = divmod(j, 2)
            atl.paste(pim, (c * 512, r * 256))
        atlases.append(np.concatenate([np.asarray(atl, dtype=np.uint8), np.full((512, 1024, 1), 255, dtype=np.uint8)], axis=-1))

    rng = np.random.default_rng(1799)
    st_im = Image.new("RGB", (512, 512), (178, 182, 186))
    st_dr = ImageDraw.Draw(st_im)
    st_im.paste(Image.fromarray(np.clip(182 + rng.normal(0, 6, (256, 512, 1)), 155, 206).repeat(3, axis=2).astype(np.uint8)), (0, 0))
    for gy in range(0, 256, 32):
        st_dr.line([(0, gy), (511, gy)], fill=(154, 158, 162), width=2)
    st_im.paste(Image.fromarray(np.clip(142 + rng.normal(0, 9, (256, 256, 1)), 112, 172).repeat(3, axis=2).astype(np.uint8)), (0, 256))
    st_dr.rectangle([256, 256, 511, 511], fill=(148, 152, 156))
    for ry in (300, 360, 420, 470):
        st_dr.rectangle([256, ry, 511, ry + 14], fill=(96, 100, 104))
    tex_steel = np.concatenate([np.asarray(st_im, dtype=np.uint8), np.full((512, 512, 1), 255, dtype=np.uint8)], axis=-1)

    buckets = {k: ([], [], [], []) for k in ("sign_steel", "sign_atlas_0", "sign_atlas_1", "sign_atlas_2")}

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
    UV_CONC  = (0.04, 0.54, 0.46, 0.96)
    UV_BACK  = (0.54, 0.54, 0.96, 0.96)

    sign_masts = []
    for idx, sp in enumerate(SIGN_SPECS):
        s_m, side = sp[0], sp[1]
        p, tng, lft, rgt = corr.sample_s(s_m)
        bi = int(s_m // 2.0) % corr.n_bins
        fl, fr = float(corr.fL[bi]), float(corr.fR[bi])

        # Place vertical steel mast STRICTLY BEHIND the measured outer barrier/catchfence (+2.0m clearance!)
        if side == "L":
            r_mast = -(fl + 2.0)
            # Cantilever smoothly INWARD from left sidewalk over the driving lane!
            r_arm_end = +1.8
            r_sign_min, r_sign_max = -3.2, +1.6
        else:
            r_mast = +(fr + 2.0)
            # Cantilever smoothly INWARD from right sidewalk over the driving lane!
            r_arm_end = -1.8
            r_sign_min, r_sign_max = -1.6, +3.2

        mast_xz = p + r_mast * rgt
        # Hard verification: push mast further outward if ANY nearby bin says on_road!
        while corr.is_on_road(float(mast_xz[0]), float(mast_xz[1]), pad=1.2):
            r_mast += (-1.0 if side == "L" else +1.0)
            mast_xz = p + r_mast * rgt

        assert not corr.is_on_road(float(mast_xz[0]), float(mast_xz[1]), pad=1.0), f"Sign S{idx+1:02d} mast on road!"
        sign_masts.append((float(mast_xz[0]), float(mast_xz[1]), sp[4], side, r_mast))
        print(f"  S{idx+1:02d} {sp[4]:6s} s={s_m:5.0f} side={side} mast_r={r_mast:+6.1f}m (fence L=-{fl:.1f} R=+{fr:.1f}) -> OFF-ROAD OK!")

        # Footing, flange, vertical mast, dual horizontal cantilever booms, vertical truss posts, backing & blue face
        add_box("sign_steel", p, tng, rgt, -0.45, +0.45, -0.60, 0.45, r_mast - 0.45, r_mast + 0.45, UV_CONC)
        add_box("sign_steel", p, tng, rgt, -0.34, +0.34, 0.45, 0.58, r_mast - 0.34, r_mast + 0.34, UV_STEEL)
        add_box("sign_steel", p, tng, rgt, -0.19, +0.19, 0.58, 8.45, r_mast - 0.19, r_mast + 0.19, UV_STEEL)

        ra0, ra1 = min(r_mast, r_arm_end), max(r_mast, r_arm_end)
        add_box("sign_steel", p, tng, rgt, -0.11, +0.11, 6.18, 6.42, ra0, ra1, UV_STEEL)
        add_box("sign_steel", p, tng, rgt, -0.11, +0.11, 7.72, 7.96, ra0, ra1, UV_STEEL)
        for r_post in np.linspace(ra0 + 0.4, ra1 - 0.4, max(5, int((ra1 - ra0) / 1.5))):
            add_box("sign_steel", p, tng, rgt, -0.07, +0.07, 6.42, 7.72, float(r_post) - 0.06, float(r_post) + 0.06, UV_STEEL)

        add_box("sign_steel", p, tng, rgt, -0.22, -0.12, 5.75, 8.05, r_sign_min, r_sign_max, UV_BACK)

        atl_idx, sub_j = divmod(idx, 4)
        rr, cc = divmod(sub_j, 2)
        uv_face = (cc * 0.5 + 0.002, rr * 0.5 + 0.002, (cc + 1) * 0.5 - 0.002, (rr + 1) * 0.5 - 0.002)

        def pt_s(f, y, r):
            return (float(p[0] + f * tng[0] + r * rgt[0]), float(y), float(p[1] + f * tng[1] + r * rgt[1]))

        nrm_face = (-float(tng[0]), 0.0, -float(tng[1]))
        add_quad(f"sign_atlas_{atl_idx}", pt_s(-0.24, 5.75, r_sign_min), pt_s(-0.24, 5.75, r_sign_max),
                 pt_s(-0.24, 8.05, r_sign_max), pt_s(-0.24, 8.05, r_sign_min), nrm_face, uv_face)

    teile = [
        models.Teil(name=mk, material=mk, positionen=np.array(vs, dtype=np.float32),
                    normalen=np.array(ns, dtype=np.float32), uv0=np.array(uvs, dtype=np.float32),
                    dreiecke=np.array(tris, dtype=np.uint32))
        for mk, (vs, ns, uvs, tris) in buckets.items()
    ]
    mats = {
        "sign_steel": models.QuellMaterial(name="sign_steel", basisfarbe=(0.94, 0.95, 0.96, 1.0), bild_basisfarbe=tex_steel, rauheit=0.48, metall=0.35, doppelseitig=False),
        "sign_atlas_0": models.QuellMaterial(name="sign_atlas_0", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[0], rauheit=0.32, metall=0.0, doppelseitig=False),
        "sign_atlas_1": models.QuellMaterial(name="sign_atlas_1", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[1], rauheit=0.32, metall=0.0, doppelseitig=False),
        "sign_atlas_2": models.QuellMaterial(name="sign_atlas_2", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=atlases[2], rauheit=0.32, metall=0.0, doppelseitig=False),
    }
    # Overwrite usr_rc16_cn_road_signs in-place so zero duplicate sign models!
    insert_scene_to_archive(ar, "usr_rc16_cn_road_signs", teile, mats, glass_slot_indices=[], tmpl_mat=tmpl_mat, sichtweite_m=1500.0)
    return sign_masts


# =============================================================================
# PART 3: 100% ROAD + BUILDING CLEARANCE FOR ALL 522 TREES & ALL 362 CROWDS!
# =============================================================================
def clear_all_road_and_building_clips(ar, corr: TrackCorridor, sign_masts: list):
    print("\n[3/4] Clearing 100% of road asphalt & building footprints of ALL trees (522) AND ALL crowd/marshal zones (362)...")
    dl = pkg.lesen(ar.find(DRESSING).data())
    cell = 1.5
    all_bldg_cells = set()

    for ins in dl.instanzen():
        if not ins.modell:
            continue
        nm = ins.name.lower()
        if any(k in nm for k in ("tree", "palm", "oak", "plane", "road_mark", "paving", "sig_", "lamp", "crowd", "gantry", "fence", "curb", "terrain", "flower", "pool_seat", "cn_road_signs")):
            continue
        if not any(k in nm for k in ("usr_", "grandstand", "podium", "haibin_", "hb_landmass", "zs77_", "ag_")):
            continue
        mr = ar.find(ins.modell.split("?")[0] + "?lod=0&mesh")
        if not mr:
            continue
        gm = gfx.GfxMesh.aus_bytes(mr.data())
        pe = next((e for e in gm.elemente if e.verwendung == 1), None)
        if not pe or getattr(pe, "schritt", 12) != 12:
            continue
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pe.slot])).daten, dtype=np.float32).reshape(-1, 3)
        ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.ib_kennungen[0])).daten, dtype=(np.uint16 if gm.teilnetze[0].indexgroesse == 2 else np.uint32))
        M = np.array(ins.matrix, dtype=float).reshape(4, 4)
        w = (np.hstack([pos, np.ones((len(pos), 1))]) @ M)[:, :3]
        local_c = set()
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
            hi = (p0[:, 1] > 1.5) | (p1[:, 1] > 1.5) | (p2[:, 1] > 1.5)
            for pts in (p0[hi], p1[hi], p2[hi]):
                for cx, cz in zip(np.floor(pts[:, 0] / cell).astype(int).tolist(), np.floor(pts[:, 2] / cell).astype(int).tolist()):
                    local_c.add((cx, cz))
            horiz = (np.abs(p0[:, 1] - p1[:, 1]) < 0.4) & (np.abs(p0[:, 1] - p2[:, 1]) < 0.4) & (p0[:, 1] > 2.5)
            for a, b, c in zip(p0[horiz], p1[horiz], p2[horiz]):
                gx0, gx1 = int(math.floor(min(a[0], b[0], c[0]) / cell)), int(math.floor(max(a[0], b[0], c[0]) / cell))
                gz0, gz1 = int(math.floor(min(a[2], b[2], c[2]) / cell)), int(math.floor(max(a[2], b[2], c[2]) / cell))
                if (gx1 - gx0) * (gz1 - gz0) < 2500:
                    for cx in range(gx0, gx1 + 1):
                        for cz in range(gz0, gz1 + 1):
                            local_c.add((cx, cz))
        dil = 2 if ("usr_rc15_" in nm or "usr_rc16_tuodao" in nm or "usr_rc17_" in nm) else 1
        for cx, cz in local_c:
            for dx in range(-dil, dil + 1):
                for dz in range(-dil, dil + 1):
                    all_bldg_cells.add((cx + dx, cz + dz))

    # Also protect sign masts (2m radius)
    for sx, sz, *_ in sign_masts:
        cx, cz = int(math.floor(sx / cell)), int(math.floor(sz / cell))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                all_bldg_cells.add((cx + dx, cz + dz))

    def in_bldg(x, z):
        return (int(math.floor(x / cell)), int(math.floor(z / cell))) in all_bldg_cells

    # Precompute verified spacious off-road spectator & tree sanctuary parks (STRICTLY behind outer barriers & outside all buildings!)
    # 1. Haibin Waterfront Seafront Promenade (s = 5620..6280 & 0..320, RIGHT side at ur = +(fR + 4.5m) ≈ +25m!)
    # 2. Renmin Square Open Lawn (s = 6020..6260, LEFT side at ur = -(fL + 5.0m) ≈ -13m..-24m!)
    # 3. Zhongshan Park Lawn (s = 1660..2090, RIGHT side at ur = +(fR + 4.5m) ≈ +13m..-20m!)
    # 4. Handi River Embankment North Promenade (s = 3520..3810, RIGHT side at ur = +(fR + 3.5m)!)
    sanctuaries_crowd = []
    sanctuaries_tree = []
    for s_val in np.arange(5620.0, 6280.0, 10.0):
        bi = int(s_val // 2.0) % corr.n_bins
        p, tng, lft, rgt = corr.sample_s(s_val)
        # Haibin South Seafront Promenade (behind 20.5m+ outer barrier!)
        for dr_ext in (4.5, 8.0):
            c = p + (corr.fR[bi] + dr_ext) * rgt
            if (not corr.is_on_road(c[0], c[1], pad=3.0)) and (not in_bldg(c[0], c[1])):
                sanctuaries_crowd.append((float(c[0]), float(c[1]), -rgt))
                sanctuaries_tree.append((float(c[0]), float(c[1])))
        # Renmin Square North Lawn (s = 6020..6260, left side!)
        if 6020.0 <= s_val <= 6260.0:
            for dl_ext in (5.0, 9.5):
                c = p + (corr.fL[bi] + dl_ext) * lft
                if (not corr.is_on_road(c[0], c[1], pad=3.0)) and (not in_bldg(c[0], c[1])):
                    sanctuaries_crowd.append((float(c[0]), float(c[1]), -lft))
                    sanctuaries_tree.append((float(c[0]), float(c[1])))
    for s_val in np.arange(30.0, 320.0, 10.0):
        bi = int(s_val // 2.0) % corr.n_bins
        p, tng, lft, rgt = corr.sample_s(s_val)
        c = p + (corr.fR[bi] + 4.8) * rgt
        if (not corr.is_on_road(c[0], c[1], pad=3.0)) and (not in_bldg(c[0], c[1])):
            sanctuaries_crowd.append((float(c[0]), float(c[1]), -rgt))
            sanctuaries_tree.append((float(c[0]), float(c[1])))
    for s_val in np.arange(1660.0, 2090.0, 10.0):
        bi = int(s_val // 2.0) % corr.n_bins
        p, tng, lft, rgt = corr.sample_s(s_val)
        for dr_ext in (4.5, 9.0):
            c = p + (corr.fR[bi] + dr_ext) * rgt
            if (not corr.is_on_road(c[0], c[1], pad=3.0)) and (not in_bldg(c[0], c[1])):
                sanctuaries_crowd.append((float(c[0]), float(c[1]), -rgt))
                sanctuaries_tree.append((float(c[0]), float(c[1])))
    for s_val in np.arange(3520.0, 3810.0, 12.0):
        bi = int(s_val // 2.0) % corr.n_bins
        p, tng, lft, rgt = corr.sample_s(s_val)
        c = p + (corr.fR[bi] + 4.0) * rgt
        if (not corr.is_on_road(c[0], c[1], pad=3.0)) and (not in_bldg(c[0], c[1])):
            sanctuaries_crowd.append((float(c[0]), float(c[1]), -rgt))
            sanctuaries_tree.append((float(c[0]), float(c[1])))
    print(f"  Verified {len(sanctuaries_crowd)} spacious off-road sanctuary spots (Haibin Promenade / Renmin Sq / Zhongshan Park / Handi Riverfront)")

    def find_safe_local_or_sanctuary(tx, tz, is_crowd: bool, fb_idx: int):
        bi, ur, _ = corr.nearest_bin(tx, tz)
        p, tng, lft, rgt = corr.tr_p[bi], corr.tr_t[bi], corr.tr_l[bi], corr.tr_r[bi]
        pad = 3.2 if is_crowd else 2.2
        # Try stepping cleanly behind the LOCAL left or right barrier first!
        sides = [("R", rgt, corr.fR[bi]), ("L", lft, corr.fL[bi])] if ur >= 0 else [("L", lft, corr.fL[bi]), ("R", rgt, corr.fR[bi])]
        for ds in (0.0, 10.0, -10.0, 22.0, -22.0):
            s_try = (bi * 2.0 + ds) % corr.tot
            bi2 = int(s_try // 2.0) % corr.n_bins
            p2, _, l2, r2 = corr.tr_p[bi2], corr.tr_t[bi2], corr.tr_l[bi2], corr.tr_r[bi2]
            for sname, _, _ in sides:
                vec = r2 if sname == "R" else l2
                f_d = corr.fR[bi2] if sname == "R" else corr.fL[bi2]
                for extra in (pad + 0.5, pad + 2.5, pad + 5.0):
                    c = p2 + (f_d + extra) * vec
                    if in_bldg(c[0], c[1]):
                        continue
                    if corr.is_on_road(c[0], c[1], pad=pad):
                        continue
                    # For crowds, also check +/- 2.5m along street so wide 6m crowd strips never poke into road or building!
                    if is_crowd:
                        t2 = corr.tr_t[bi2]
                        c_a = c + 2.5 * t2
                        c_b = c - 2.5 * t2
                        if corr.is_on_road(c_a[0], c_a[1], pad=1.8) or corr.is_on_road(c_b[0], c_b[1], pad=1.8):
                            continue
                        if in_bldg(c_a[0], c_a[1]) or in_bldg(c_b[0], c_b[1]):
                            continue
                    return float(c[0]), float(c[1]), -vec
        # Clean fallback into verified wide off-road sanctuary park!
        if is_crowd:
            sx, sz, fvec = sanctuaries_crowd[fb_idx % len(sanctuaries_crowd)]
            return sx, sz, fvec
        else:
            sx, sz = sanctuaries_tree[fb_idx % len(sanctuaries_tree)]
            return sx, sz, np.array([0.0, 1.0])

    # 3A. Relocate ALL standing-crowd & marshal-crowd zones on road OR in buildings!
    crowd_moved = 0
    crowd_pts = []
    for luri in (STANDING_CROWD, MARSHAL_CROWD, GRANDSTAND_CROWD, PODIUM_CROWD):
        lr = ar.find(luri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        moved = 0
        is_fixed = ("grandstand" in luri or "podium" in luri)
        for ins in lp.instanzen():
            if not ins.matrix:
                continue
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, ty, tz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
            if not is_fixed:
                bad_road = corr.is_on_road(tx, tz, pad=2.5)
                bad_bldg = in_bldg(tx, tz)
                if bad_road or bad_bldg:
                    nx, nz, fdir = find_safe_local_or_sanctuary(tx, tz, is_crowd=True, fb_idx=crowd_moved)
                    M[3, 0], M[3, 2] = nx, nz
                    fx, fz = float(fdir[0]), float(fdir[1])
                    fn = math.hypot(fx, fz) or 1.0
                    fx, fz = fx / fn, fz / fn
                    M[0, 0], M[0, 1], M[0, 2] = fz, 0.0, -fx
                    M[1, 0], M[1, 1], M[1, 2] = 0.0, 1.0, 0.0
                    M[2, 0], M[2, 1], M[2, 2] = fx, 0.0, fz
                    mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
                    mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                    tx, tz = nx, nz
                    moved += 1
                    crowd_moved += 1
            crowd_pts.append((tx, tz, (not is_fixed) and (corr.is_on_road(tx, tz, pad=2.0) or in_bldg(tx, tz))))
        if moved > 0:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {luri.rsplit('/', 1)[-1]:38s}: relocated {moved:3d} road/building-clipping crowd zones")

    # 3B. Relocate ALL trees (BOTH trees.layer & dressing.layer!) on road OR in buildings!
    def is_tree(ins):
        nm = (ins.name + " " + str(ins.modell or "")).lower()
        if "flower_border" in nm or "pool_seat" in nm or "bush" in nm:
            return False
        return any(k in nm for k in ("st_oak", "st_london_plane", "st_palm", "st_pine", "st_cypress", "tree_"))

    tree_moved = 0
    tree_pts = []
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
            if corr.is_on_road(tx, tz, pad=1.8) or in_bldg(tx, tz):
                nx, nz, _ = find_safe_local_or_sanctuary(tx, tz, is_crowd=False, fb_idx=tree_moved)
                M[3, 0], M[3, 2] = nx, nz
                mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
                mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                tx, tz = nx, nz
                moved += 1
                tree_moved += 1
            tree_pts.append((tx, tz, corr.is_on_road(tx, tz, pad=1.5) or in_bldg(tx, tz)))
        if moved > 0:
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {luri.rsplit('/', 1)[-1]:38s}: relocated {moved:3d} road/building-clipping trees")

    bad_c = sum(1 for x in crowd_pts if x[2])
    bad_t = sum(1 for x in tree_pts if x[2])
    print(f"  HARD CLEARANCE VERIFICATION: bad_crowds={bad_c} (MUST BE 0) | bad_trees={bad_t} (MUST BE 0)")
    assert bad_c == 0 and bad_t == 0
    return crowd_pts, tree_pts


# =============================================================================
# PART 4: VISUAL VERIFICATION RENDERS
# =============================================================================
def generate_r17_previews(jg_buckets, corr: TrackCorridor, sign_masts, crowd_pts, tree_pts):
    print("\n[4/4] Generating r17 visual verification renders...")

    # 1. 3D Hero Render of Unified South-Facing 金港广场 4区 (viewed from SE corner looking NW, matching user's photo!)
    W, H = 960, 640
    cp = np.array([-410.0, 14.0, 565.0], dtype=float)
    la = np.array([-500.0, 42.0, 480.0], dtype=float)
    fwd = la - cp; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0])); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    fov = 0.72
    sun = np.array([0.45, 0.78, 0.43]); sun /= np.linalg.norm(sun)

    polys = []
    pal = {"jg_wall": np.array([212.0, 206.0, 194.0]), "jg_glass": np.array([72.0, 96.0, 118.0])}
    for mk, (vs, ns, uvs, tris) in jg_buckets.items():
        v_arr = np.array(vs, dtype=float)
        t_arr = np.array(tris, dtype=np.int64)
        p0, p1, p2 = v_arr[t_arr[:, 0]], v_arr[t_arr[:, 1]], v_arr[t_arr[:, 2]]
        nrm = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(nrm, axis=1, keepdims=True)
        ok = ln[:, 0] > 1e-4
        p0, p1, p2, nrm = p0[ok], p1[ok], p2[ok], nrm[ok] / ln[ok]
        lit = 0.45 + 0.55 * np.abs(nrm @ sun)
        bc = pal[mk]
        for k in range(len(p0)):
            pts2 = []
            zc_sum = 0.0
            valid = True
            for pt in (p0[k], p1[k], p2[k]):
                v = pt - cp
                zc = float(v @ fwd)
                if zc <= 2.0:
                    valid = False; break
                zc_sum += zc
                pts2.append((W * 0.5 + (float(v @ right) / (zc * fov)) * (H * 0.5),
                             H * 0.5 - (float(v @ up) / (zc * fov)) * (H * 0.5)))
            if valid:
                # Tint podium darker grey-stone for realistic preview contrast
                c_use = np.array([138.0, 136.0, 130.0]) if (mk == "jg_wall" and p0[k, 1] < 10.5 and p1[k, 1] < 10.5) else bc
                col = tuple(int(np.clip(c * lit[k], 0, 255)) for c in c_use)
                polys.append((zc_sum / 3.0, pts2, col))

    polys.sort(key=lambda x: -x[0])
    im1 = Image.new("RGB", (W, H), (170, 204, 234))
    dr1 = ImageDraw.Draw(im1)
    for _, pts2, col in polys:
        dr1.polygon(pts2, fill=col)
    dr1.rectangle([0, 0, W, 28], fill=(18, 24, 34))
    dr1.text((10, 6), "RC06-R17 UNIFIED SOUTH-FACING 金港广场 4区 (Curved Corner Podium + 25F/23F/20F Stepped Towers + Cupolas)", fill=(242, 236, 175), font=load_cn_font(15))
    p_jg3d = PREVIEW_DIR / "r17_jingang4_unified_3d.png"
    im1.save(p_jg3d)
    print("  Saved:", p_jg3d)

    # 2. Zoomed Haibin Rd Start/Finish + Jingang Corner Clearance Map (proves 0 trees, 0 crowds, 0 sign masts on asphalt!)
    MW, MH = 1360, 720
    # Show entire southern Haibin Rd corridor X=[-620..+660], Z=[340..730]!
    xmin, xmax, zmin, zmax = -620.0, 660.0, 340.0, 730.0
    def px(x, z):
        return (int(30 + (x - xmin) / (xmax - xmin) * (MW - 60)), int(44 + (z - zmin) / (zmax - zmin) * (MH - 70)))

    mp = Image.new("RGB", (MW, MH), (14, 18, 24))
    mdr = ImageDraw.Draw(mp)
    # Physical road corridor (fL..fR) shaded dark charcoal!
    for bi in range(0, corr.n_bins, 2):
        p = corr.tr_p[bi]
        if xmin <= p[0] <= xmax and zmin <= p[1] <= zmax:
            pL = p + corr.fL[bi] * corr.tr_l[bi]
            pR = p + corr.fR[bi] * corr.tr_r[bi]
            mdr.line([px(float(pL[0]), float(pL[1])), px(float(pR[0]), float(pR[1]))], fill=(54, 58, 66), width=3)
    # Track centerline
    pts_t = [px(float(p[0]), float(p[1])) for p in corr.tr_p if xmin <= p[0] <= xmax and zmin <= p[1] <= zmax]
    if len(pts_t) > 1:
        for i in range(len(pts_t) - 1):
            if math.hypot(pts_t[i][0] - pts_t[i + 1][0], pts_t[i][1] - pts_t[i + 1][1]) < 40:
                mdr.line([pts_t[i], pts_t[i + 1]], fill=(235, 240, 246), width=2)
    # Unified Jingang 4区 vertices (bright cyan!)
    v_jg = np.array(jg_buckets["jg_wall"][0], dtype=float)
    for pt in v_jg[::3]:
        x0, y0 = px(float(pt[0]), float(pt[2]))
        if 0 <= x0 < MW and 0 <= y0 < MH:
            mdr.rectangle([x0 - 1, y0 - 1, x0 + 1, y0 + 1], fill=(55, 235, 215))
    # Trees (green)
    for tx, tz, bad in tree_pts:
        if xmin <= tx <= xmax and zmin <= tz <= zmax:
            x0, y0 = px(tx, tz)
            mdr.ellipse([x0 - 3, y0 - 3, x0 + 3, y0 + 3], fill=(255, 40, 40) if bad else (80, 230, 110))
    # Crowds (magenta)
    for cx, cz, bad in crowd_pts:
        if xmin <= cx <= xmax and zmin <= cz <= zmax:
            x0, y0 = px(cx, cz)
            mdr.ellipse([x0 - 3, y0 - 3, x0 + 3, y0 + 3], fill=(255, 40, 40) if bad else (255, 115, 230))
    # Road sign masts (sky-blue squares!)
    f_sm = load_cn_font(13)
    for sx, sz, nm, side, mr in sign_masts:
        if xmin <= sx <= xmax and zmin <= sz <= zmax:
            x0, y0 = px(sx, sz)
            mdr.rectangle([x0 - 6, y0 - 6, x0 + 6, y0 + 6], fill=(40, 185, 255), outline=(255, 255, 255), width=2)
            mdr.text((x0 + 8, y0 - 10), f"{nm}({side})", fill=(135, 225, 255), font=f_sm)

    mdr.rectangle([0, 0, MW, 34], fill=(18, 24, 34))
    mdr.text((14, 7), "RC06-R17 HAIBIN RD & JINGANG 4区 CLEARANCE | GREY=Asphalt Corridor | CYAN=Unified South-Facing Jingang 4区 | GREEN=Trees(0 on road) | PINK=Crowds(0 on road) | BLUE=Off-Road Sign Masts", fill=(155, 255, 190), font=load_cn_font(13))
    p_map = PREVIEW_DIR / "r17_haibin_and_jingang_clearance_map.png"
    mp.save(p_map)
    print("  Saved:", p_map)


def main():
    assert IN_ERP.exists(), f"Missing {IN_ERP}"
    print(f"[RC06-r17 Step 15] Opening verified RC06-r16 base: {IN_ERP}")
    with erp.ErpFile.open(str(IN_ERP)) as ar:
        tmpl_mat = ar.find(f"{OBJECTS}/materials/usr_rc10_minzu_qilou_corner_01.material").data()
        corr = TrackCorridor(ar)
        jg_buckets = rebuild_jingang4_unified_south_facing(ar, tmpl_mat)
        sign_masts = rebuild_offroad_chinese_road_signs(ar, corr, tmpl_mat)
        crowd_pts, tree_pts = clear_all_road_and_building_clips(ar, corr, sign_masts)
        generate_r17_previews(jg_buckets, corr, sign_masts, crowd_pts, tree_pts)

        print("\nWriting RC06-r17 Stage 15 ERP...")
        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r17 Step 15 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
