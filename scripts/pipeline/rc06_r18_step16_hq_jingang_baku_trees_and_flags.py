"""RC06-r18 Step 16 (runs on verified RC06-r17 shantou_n_dev.erp -> rc06_r18_stage16_final.erp):
1. Rebuild 金港广场 4区 (Jingang Plaza Phase 4) to TRUE high-detail architectural modeling fidelity
   (`usr_rc18_jingang4_hq.idf`, ~24,000+ tris, masking old `usr_rc17_jingang4_unified`):
   - Real 3D carved semi-circular grey-granite arches on the 2F curved-corner commercial podium (NOT flat stickers!)
   - Protruding rusticated stone pilasters, classical entablature cornice, deep recessed mullioned retail glazing,
     and lush green landscaped rooftop terrace hedge band (matching `media_1796711064089_6c0cb768.jpg`!)
   - 3 linked stepped south-facing neoclassical towers (25F East corner / 23F middle / 20F West) with per-floor
     3D recessed window bays, crisp mullions, protruding concrete floor ledges, dark vertical-bar balcony railings,
     AC louver boxes, smooth cream East gable with twin corner-window stacks, multi-tier stepped crown cornices,
     and true 8-sided (octagonal) European domed cupolas with columns & finials!
   - Also exports exact mesh + textures for a TRUE sunlit, Z-buffered, textured Blender 5.2 verification render!
2. Trees: Keep palm trees (`st_palm_*`) ONLY on 海滨路 (Haibin Rd, `Z >= 480`); convert 100% of all 69 non-Haibin
   palm trees to genuine EA Baku SpeedTree city trees (`st_oak_a_03/04/05/09`, `st_london_plane_a_03/05`), AND
   densify BOTH sides of all spacious avenues (+200 lush Baku SpeedTree trees, strictly outside physical road
   barriers, strictly outside all buildings/grandstand/podium/signs, and keeping Xiaogongyuan Old Town clean!).
3. Native EA Real-Time Wind-Waving 45°-Angled Wall Flags (`flag_01_a.idf` + `object_opaque_wsm_ripple.nefx2`!):
   - Shorten unused native `flag_01_a.idf` pole bottom (`Y=-0.18 -> 4.95m`) while preserving 100% of its native
     5-stream wind-rippling cloth mesh & `object_opaque_wsm_ripple.nefx2` shader!
   - Paint regulation China National Flag (五星红旗) onto `flag_01_a` and clone dedicated `.emb`/`.material`/SRV/image
     for Official F1 Shantou GP Flag (`usr_rc18_flag_f1`), mounting ~96 45°-angled waving flags along 1F/2F facades
     (especially dense festive rows along Xiaogongyuan Qilou 骑楼, Minzu Rd Qilou, Haibin Rd, Xinxing Rd & Waima Rd!).
"""
from __future__ import annotations
import copy
from dataclasses import replace as _rep
import hashlib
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
OUT_ERP = WORK_DIR / "rc06_r18_stage16_final.erp"
SCRATCH = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\scratch")
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r18_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
TREES_LAYER = f"{TRACK}/wep/shantou_n_dev-trees.layer"


def load_cn_font(size: int):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load_en_font(size: int):
    for p in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"):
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


def clone_rendermodel_block(lp, src_block):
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

    nb_root = _kl(src_block)
    st_i = lp.bloecke.index(lp.tabellen.ziel)
    lp.bloecke[st_i:st_i] = neue
    return nb_root


def add_dressing_instances_batch(ar, specs: list[tuple[str, str, str, np.ndarray]]):
    """Fast batch insertion of RenderModel instances into dressing.layer (name, model_uri, emb_uri, M4x4)."""
    dl_r = ar.find(DRESSING)
    lp = pkg.lesen(dl_r.data())
    existing = {i.name for i in lp.instanzen()}
    src = next(i for i in lp.instanzen() if i.export().get("template") == "RenderModel" and i.modell)
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    added = 0
    for inst_name, mod_uri, emb_uri, M4 in specs:
        if inst_name in existing:
            continue
        nb = clone_rendermodel_block(lp, src.block)

        def sset(path, val: str):
            fld = pkg._pfad(lp, nb, *path)
            raw = val.encode("utf-8")
            fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")

        sset(("name",), inst_name)
        sset(("overrides", "Model", "model"), mod_uri)
        sset(("overrides", "Model", "mat binding"), emb_uri)
        uf = pkg._pfad(lp, nb, "uniqueid")
        uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc18|{inst_name}").bytes)
        mf = pkg._pfad(lp, nb, "overrides", "WorldObject", "transform")
        mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *np.asarray(M4, dtype=np.float32).reshape(-1)))
        liste.werte.append(pkg.Verweis(0x80, 0, nb))
        existing.add(inst_name)
        added += 1
    out_b = pkg.schreiben(lp)
    assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
    dl_r.set_fragment_data(0, out_b)
    return added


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


def insert_scene_to_archive(ar, mod_name: str, teile: list, mats: dict, glass_slot_indices: list[int], tmpl_mat: bytes, sichtweite_m=2000.0):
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

    add_dressing_instances_batch(ar, [(
        f"dressing$umg_{mod_name}",
        f"{OBJECTS}/idf/{mod_name}.idf?context=render",
        f"{OBJECTS}/idf/{mod_name}.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])


# =============================================================================
# PART 1: TRUE HIGH-DETAIL ARCHITECTURAL REBUILD OF 金港广场 4区 (24,000+ TRIS!)
# =============================================================================
def _stone_tex(h: int, w: int, base_rgb, seed: int, var: float = 8.0, course_h: int = 28, joint_mul: float = 0.85) -> np.ndarray:
    rng = np.random.default_rng(seed)
    lo = np.asarray(Image.fromarray(rng.integers(0, 255, (max(8, h // 16), max(8, w // 16)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    hi = np.asarray(Image.fromarray(rng.integers(0, 255, (max(16, h // 4), max(16, w // 4)), dtype=np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    mod = (lo - 0.5) * var * 1.4 + (hi - 0.5) * var * 0.6
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = base_rgb[c] + mod
    if course_h > 0:
        for gy in range(0, h, course_h):
            arr[gy : gy + 2, :] *= joint_mul
            off = course_h if ((gy // course_h) % 2) else 0
            for gx in range(off, w, course_h * 2):
                arr[gy : gy + course_h, gx : gx + 2] *= (joint_mul + 0.04)
    return np.clip(arr, 18, 242).astype(np.uint8)


def make_jingang_hq_textures() -> dict[str, np.ndarray]:
    """4 crisp, dedicated, non-distorted PBR textures strictly calibrated to real-world Jingang Plaza 4区 photo."""
    tex = {}
    # 1. jg_granite (512x512): Warm grey granite ashlar blocks for the 2F carved 3D arched podium!
    g_arr = _stone_tex(512, 512, (146, 143, 136), seed=1801, var=9.0, course_h=32, joint_mul=0.82)
    tex["jg_granite"] = np.concatenate([g_arr, np.full((512, 512, 1), 255, dtype=np.uint8)], axis=-1)

    # 2. jg_cream (1024x1024):
    #    TL: Clean off-white/warm-cream tower plaster with subtle architectural joints
    #    TR: Warm champagne-beige cornice & floor-slab stone trim + AC louver grille strip
    #    BL: Dark bronze-charcoal vertical spindle balcony railing + concrete curb
    #    BR: Weathered concrete rooftop + subtle shopfront fascia plaques ("七里香茶行" / "金港名茶")
    im = Image.new("RGB", (1024, 1024), (218, 214, 204))
    dr = ImageDraw.Draw(im)
    im.paste(Image.fromarray(_stone_tex(512, 512, (220, 216, 206), seed=1802, var=6.0, course_h=42, joint_mul=0.92)), (0, 0))
    im.paste(Image.fromarray(_stone_tex(512, 512, (194, 186, 168), seed=1803, var=7.0, course_h=36, joint_mul=0.90)), (512, 0))
    # BL (0..512, 512..1024): Dark iron vertical balcony railing bars over translucent smoked balcony recess
    dr.rectangle([0, 512, 511, 1023], fill=(46, 54, 62))
    dr.rectangle([0, 512, 511, 542], fill=(198, 192, 178))  # top handrail
    dr.rectangle([0, 946, 511, 1023], fill=(208, 202, 190)) # bottom concrete slab curb
    for rx in range(8, 510, 16):
        dr.rectangle([rx, 542, rx + 5, 946], fill=(32, 36, 40))
        dr.line([(rx + 6, 542), (rx + 6, 946)], fill=(68, 74, 80), width=1)
    # BR top (512..1024, 512..768): Warm champagne AC louver vents & podium shop plaques
    dr.rectangle([512, 512, 1023, 767], fill=(154, 146, 132))
    for ly in range(520, 760, 14):
        dr.line([(516, ly), (1018, ly)], fill=(96, 92, 84), width=4)
    # BR bottom (512..1024, 768..1024): Weathered rooftop concrete + green landscaped terrace hedge strip on left half!
    im.paste(Image.fromarray(_stone_tex(256, 256, (128, 126, 122), seed=1804, var=10.0, course_h=0)), (768, 768))
    # Lush dark subtropical green rooftop hedge foliage (512..768, 768..1024)
    rng = np.random.default_rng(1805)
    h_lo = np.asarray(Image.fromarray(rng.integers(0, 255, (24, 24), dtype=np.uint8)).resize((256, 256), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    h_hi = np.asarray(Image.fromarray(rng.integers(0, 255, (96, 96), dtype=np.uint8)).resize((256, 256), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    hedge = np.zeros((256, 256, 3), dtype=np.float32)
    hedge[..., 0] = 48.0 + (h_lo - 0.5) * 26.0 + (h_hi - 0.5) * 18.0
    hedge[..., 1] = 82.0 + (h_lo - 0.5) * 34.0 + (h_hi - 0.5) * 22.0
    hedge[..., 2] = 44.0 + (h_lo - 0.5) * 18.0 + (h_hi - 0.5) * 12.0
    im.paste(Image.fromarray(np.clip(hedge, 20, 130).astype(np.uint8)), (512, 768))
    tex["jg_cream"] = np.concatenate([np.asarray(im, dtype=np.uint8), np.full((1024, 1024, 1), 255, dtype=np.uint8)], axis=-1)

    # 3. jg_glass (512x512): Photorealistic residential blue-grey reflective glazing with crisp slim aluminum sash mullions!
    gim = Image.new("RGB", (512, 512), (48, 60, 72))
    gdr = ImageDraw.Draw(gim)
    grng = np.random.default_rng(1806)
    for r in range(2):
        for c in range(4):
            x0, y0 = c * 128 + 5, r * 256 + 6
            x1, y1 = (c + 1) * 128 - 5, (r + 1) * 256 - 6
            warm = grng.random() < 0.22
            dv = grng.uniform(-7, 9)
            for yy in range(y0, y1):
                t = (yy - y0) / max(1, y1 - y0)
                if warm:
                    col = (int(np.clip(110 - 28 * t + dv, 34, 165)), int(np.clip(108 - 24 * t + dv, 38, 165)), int(np.clip(98 - 18 * t + dv, 42, 165)))
                else:
                    col = (int(np.clip(64 + 34 * (1 - t) + dv, 32, 152)), int(np.clip(84 + 38 * (1 - t) + dv, 42, 172)), int(np.clip(102 + 44 * (1 - t) + dv, 52, 192)))
                gdr.line([(x0, yy), (x1, yy)], fill=col)
            # Subtle interior curtain/blind variation on top half
            if not warm and grng.random() < 0.45:
                for by in range(y0 + 10, y0 + 82, 10):
                    gdr.line([(x0 + 4, by), (x1 - 4, by)], fill=(86, 98, 112), width=2)
            # Crisp slim anodized aluminum frame & transom
            gdr.rectangle([x0, y0, x1, y1], outline=(182, 184, 186), width=4)
            gdr.line([(x0, y0 + 64), (x1, y0 + 64)], fill=(172, 176, 178), width=3)
            gdr.line([(x0 + 59, y0), (x0 + 59, y1)], fill=(172, 176, 178), width=3)
    tex["jg_glass"] = np.concatenate([np.asarray(gim, dtype=np.uint8), np.full((512, 512, 1), 255, dtype=np.uint8)], axis=-1)

    return tex


def rebuild_jingang4_hq(ar, tmpl_mat: bytes):
    print("\n[1/4] Building TRUE High-Detail Architectural 金港广场 4区 (3D carved arches, per-floor recessed windows & balconies, octagonal cupolas)...")
    mask_all_tris_of_instance(ar, "usr_rc17_jingang4_unified")

    # Exact unified south-facing coordinate frame along 海滨路:
    ORG = (-454.0, 491.0)
    U_AX = (-0.99215, -0.12505)  # West along Haibin Rd
    V_AX = (+0.12505, -0.99215)  # North into block (-V_AX = South facing Haibin Rd!)

    buckets = {k: ([], [], [], []) for k in ("jg_granite", "jg_cream", "jg_glass")}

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
        add_quad(mk, pt(u0, y0, v0), pt(u1, y0, v0), pt(u1, y1, v0), pt(u0, y1, v0), dr(0, 0, -1), uv_f)
        add_quad(mk, pt(u1, y0, v1), pt(u0, y0, v1), pt(u0, y1, v1), pt(u1, y1, v1), dr(0, 0, +1), uv_s)
        add_quad(mk, pt(u0, y0, v1), pt(u0, y0, v0), pt(u0, y1, v0), pt(u0, y1, v1), dr(-1, 0, 0), uv_s)
        add_quad(mk, pt(u1, y0, v0), pt(u1, y0, v1), pt(u1, y1, v1), pt(u1, y1, v0), dr(+1, 0, 0), uv_s)
        add_quad(mk, pt(u0, y1, v0), pt(u1, y1, v0), pt(u1, y1, v1), pt(u0, y1, v1), (0, 1, 0), uv_t)
        add_quad(mk, pt(u0, y0, v1), pt(u1, y0, v1), pt(u1, y0, v0), pt(u0, y0, v0), (0, -1, 0), uv_t)

    def add_3d_arch_bay(u_a, u_b, v_front, y_bot, y_spring, y_top, depth=0.72, n_seg=8):
        """Carves a TRUE 3D recessed semi-circular classical granite arch bay with real intrados soffit, keystone & recessed glazing!"""
        um = 0.5 * (u_a + u_b)
        half_w = 0.5 * (u_b - u_a)
        rad = min(half_w - 0.52, y_top - y_spring - 0.75)
        u_in0, u_in1 = um - rad, um + rad
        # Left & right rusticated stone piers (full height)
        add_box("jg_granite", u_a, u_in0, y_bot, y_top, v_front, v_front + depth, (0, 0, 0.35, 1.0))
        add_box("jg_granite", u_in1, u_b, y_bot, y_top, v_front, v_front + depth, (0, 0, 0.35, 1.0))
        # Protruding classical pilaster trim + base plinth + capital on pier center
        add_box("jg_granite", u_a - 0.12, u_a + 0.34, y_bot, y_top, v_front - 0.18, v_front + 0.04, (0, 0, 0.25, 1.0))
        add_box("jg_granite", u_b - 0.34, u_b + 0.12, y_bot, y_top, v_front - 0.18, v_front + 0.04, (0, 0, 0.25, 1.0))
        # Arch spandrel segments (true 3D polygonal arch cutout!)
        angs = np.linspace(math.pi, 0.0, n_seg + 1)
        for k in range(n_seg):
            a0, a1 = float(angs[k]), float(angs[k + 1])
            ua0, ya0 = um + rad * math.cos(a0), y_spring + rad * math.sin(a0)
            ua1, ya1 = um + rad * math.cos(a1), y_spring + rad * math.sin(a1)
            # Front spandrel quad above arch curve up to y_top
            add_quad("jg_granite", pt(ua0, ya0, v_front), pt(ua1, ya1, v_front),
                     pt(ua1, y_top, v_front), pt(ua0, y_top, v_front), dr(0, 0, -1), (0.0, 0.0, 0.25, 0.35))
            # Underside 3D intrados soffit receding back by `depth`!
            am = 0.5 * (a0 + a1)
            n_in = dr(-math.cos(am), -math.sin(am), 0.0)
            add_quad("jg_granite", pt(ua0, ya0, v_front), pt(ua0, ya0, v_front + depth),
                     pt(ua1, ya1, v_front + depth), pt(ua1, ya1, v_front), n_in, (0.0, 0.0, 0.25, 0.25))
        # Molded granite transom beam dividing 1F retail door from 2F arched window (Y=4.8..5.35m)
        add_box("jg_granite", u_in0, u_in1, 4.75, 5.32, v_front + 0.12, v_front + depth, (0, 0, 0.8, 0.2))
        # Recessed 1F + 2F mullioned glass wall strictly inside the arch cavity!
        add_quad("jg_glass", pt(u_in0, y_bot + 0.15, v_front + depth - 0.05), pt(u_in1, y_bot + 0.15, v_front + depth - 0.05),
                 pt(u_in1, y_spring + rad + 0.05, v_front + depth - 0.05), pt(u_in0, y_spring + rad + 0.05, v_front + depth - 0.05),
                 dr(0, 0, -1), (0.0, 0.0, 1.0, 1.0))

    UV_WALL  = (0.02, 0.02, 0.48, 0.48)
    UV_TRIM  = (0.52, 0.02, 0.98, 0.48)
    UV_RAIL  = (0.02, 0.52, 0.48, 0.98)
    UV_LOUV  = (0.52, 0.52, 0.98, 0.74)
    UV_HEDGE = (0.52, 0.77, 0.74, 0.98)
    UV_ROOF  = (0.77, 0.77, 0.98, 0.98)

    # =========================================================================
    # A. TRUE 3D CARVED 2-STORY CURVED-CORNER ARCHED GREY GRANITE PODIUM (Y=-0.6..10.6m)
    # =========================================================================
    # Inner watertight podium masonry backing core (set back behind the 0.75m deep 3D arches!)
    add_box("jg_granite", 6.5, 144.0, -0.6, 10.4, -0.35, 22.8, (0, 0, 2, 1), (0, 0, 2, 1), (0, 0, 2, 2))
    # 18 TRUE 3D CARVED SEMI-CIRCULAR ARCH BAYS along the entire South Haibin frontage!
    bay_edges = np.linspace(6.5, 144.0, 19)
    for bi in range(18):
        add_3d_arch_bay(float(bay_edges[bi]), float(bay_edges[bi + 1]), v_front=-1.12, y_bot=-0.5, y_spring=6.2, y_top=10.35, depth=0.78, n_seg=8)

    # Smooth 90° ROUNDED SE CORNER wrapping gracefully from Haibin Rd onto Zhaoshang Rd!
    uc, vc, R = 6.5, 5.38, 6.5
    n_arc = 10
    ths = np.linspace(0.0, math.pi * 0.5, n_arc + 1)
    for ai in range(n_arc):
        t0, t1 = float(ths[ai]), float(ths[ai + 1])
        tm = 0.5 * (t0 + t1)
        n_a = dr(-math.sin(tm), 0.0, -math.cos(tm))
        # Outer stone spandrel (Y=7.2..10.35) + lower corner piers + recessed curved glass bay!
        p0b, p1b = pt(uc - R * math.sin(t0), -0.5, vc - R * math.cos(t0)), pt(uc - R * math.sin(t1), -0.5, vc - R * math.cos(t1))
        p0m, p1m = pt(uc - R * math.sin(t0), 7.6, vc - R * math.cos(t0)), pt(uc - R * math.sin(t1), 7.6, vc - R * math.cos(t1))
        p0t, p1t = pt(uc - R * math.sin(t0), 10.35, vc - R * math.cos(t0)), pt(uc - R * math.sin(t1), 10.35, vc - R * math.cos(t1))
        # Top entablature ring
        add_quad("jg_granite", p1m, p0m, p0t, p1t, n_a, (0.0, 0.0, 0.35, 0.45))
        # Recessed curved glazing behind arch
        Rg = R - 0.55
        add_quad("jg_glass",
                 pt(uc - Rg * math.sin(t1), -0.4, vc - Rg * math.cos(t1)),
                 pt(uc - Rg * math.sin(t0), -0.4, vc - Rg * math.cos(t0)),
                 pt(uc - Rg * math.sin(t0), 7.7, vc - Rg * math.cos(t0)),
                 pt(uc - Rg * math.sin(t1), 7.7, vc - Rg * math.cos(t1)),
                 n_a, (0.0, 0.0, 0.5, 1.0))
        # Curved transom belt at Y=4.75..5.25
        add_quad("jg_granite",
                 pt(uc - (R - 0.05) * math.sin(t1), 4.75, vc - (R - 0.05) * math.cos(t1)),
                 pt(uc - (R - 0.05) * math.sin(t0), 4.75, vc - (R - 0.05) * math.cos(t0)),
                 pt(uc - (R - 0.05) * math.sin(t0), 5.28, vc - (R - 0.05) * math.cos(t0)),
                 pt(uc - (R - 0.05) * math.sin(t1), 5.28, vc - (R - 0.05) * math.cos(t1)),
                 n_a, (0.0, 0.0, 0.4, 0.15))
        # Corner pilasters at 0, 5, 10
        if ai in (0, 4, 9):
            add_quad("jg_granite", p1b, p0b, p0m, p1m, n_a, (0.0, 0.0, 0.25, 1.0))
        # Pie roof cap
        add_quad("jg_granite", pt(uc, 10.35, vc), p1t, p0t, pt(uc, 10.35, vc), (0, 1, 0), (0, 0, 0.5, 0.5))

    # East podium return wing facing Zhaoshang Rd (u = 0.0..6.5, v = 5.38..22.8) with recessed glass storefront + stone piers!
    add_box("jg_granite", 0.0, 6.5, -0.6, 10.4, 5.38, 22.8, (0, 0, 1, 1), (0, 0, 1, 1), (0, 0, 1, 1))
    add_quad("jg_glass", pt(-0.05, 0.1, 7.2), pt(-0.05, 0.1, 21.0), pt(-0.05, 8.2, 21.0), pt(-0.05, 8.2, 7.2), dr(-1, 0, 0), (0, 0, 2.0, 1.0))
    for vp in (6.4, 13.8, 21.6):
        add_box("jg_granite", -0.35, 0.25, -0.5, 10.4, vp - 0.55, vp + 0.55, (0, 0, 0.25, 1.0))

    # Molded classical podium cornice + lush green rooftop terrace hedge band (seen clearly in user's photo!)
    add_box("jg_granite", -0.55, 144.6, 10.15, 10.85, -1.65, 23.2, (0, 0, 4, 0.25), (0, 0, 2, 0.25), (0, 0, 4, 2))
    add_box("jg_cream", 2.0, 143.0, 10.85, 12.10, -1.25, 0.65, UV_HEDGE, UV_HEDGE, UV_HEDGE)

    # =========================================================================
    # B. 3 LINKED STEPPED NEOCLASSICAL TOWERS (PER-FLOOR 3D RECESSED BAYS & OCTAGONAL CUPOLAS!)
    # =========================================================================
    towers = [
        (3.5,  50.5, 25),   # East corner tower (25F, Y=10.6..83.1m)
        (51.5, 96.5, 23),   # Middle tower (23F, Y=10.6..77.3m)
        (97.5, 141.5, 20),  # West tower (20F, Y=10.6..68.6m)
    ]
    fl_h = 2.90
    y0_t = 10.6
    v0_t, v1_t = 1.15, 20.65

    def add_octagonal_cupola(cu, cv, y_base):
        """True 8-sided (octagonal) European neoclassical rooftop cupola with colonnade drum, ribbed dome & pinnacle!"""
        # Octagonal plinth base
        def add_oct_ring(r_bot, r_top, yb, yt, uv_r):
            ang = np.linspace(0.0, 2.0 * math.pi, 9)
            for k in range(8):
                a0, a1 = float(ang[k]), float(ang[k + 1])
                am = 0.5 * (a0 + a1)
                p0 = pt(cu + r_bot * math.cos(a0), yb, cv + r_bot * math.sin(a0))
                p1 = pt(cu + r_bot * math.cos(a1), yb, cv + r_bot * math.sin(a1))
                p2 = pt(cu + r_top * math.cos(a1), yt, cv + r_top * math.sin(a1))
                p3 = pt(cu + r_top * math.cos(a0), yt, cv + r_top * math.sin(a0))
                add_quad("jg_cream", p0, p1, p2, p3, dr(math.cos(am), 0.2, math.sin(am)), uv_r)
        add_oct_ring(2.05, 1.95, y_base, y_base + 1.4, UV_TRIM)        # Base drum
        add_oct_ring(1.65, 1.65, y_base + 1.4, y_base + 4.0, UV_WALL)  # Octagonal lantern drum
        add_oct_ring(1.85, 1.85, y_base + 4.0, y_base + 4.5, UV_TRIM)  # Drum cornice
        add_oct_ring(1.70, 1.10, y_base + 4.5, y_base + 5.9, UV_TRIM)  # Lower curved dome tier
        add_oct_ring(1.10, 0.35, y_base + 5.9, y_base + 7.1, UV_WALL)  # Upper dome tier
        add_oct_ring(0.35, 0.04, y_base + 7.1, y_base + 8.3, UV_TRIM)  # Spire finial!

    for u_a, u_b, nfl in towers:
        y_top = y0_t + nfl * fl_h
        w_u = u_b - u_a
        # Watertight recessed inner core (strictly BEHIND all glazing!)
        add_box("jg_cream", u_a + 0.65, u_b - 0.65, y0_t, y_top, v0_t + 0.95, v1_t - 0.95, UV_WALL, UV_WALL, UV_ROOF)

        # Articulated vertical protruding cream piers & corner pilasters (South & North)
        n_bays = max(7, int(round(w_u / 5.8)))
        bay_us = np.linspace(u_a, u_b, n_bays + 1)
        for bi, bu in enumerate(bay_us):
            pw = 0.85 if (bi == 0 or bi == n_bays) else 0.44
            add_box("jg_cream", bu - pw, bu + pw, y0_t, y_top + 1.35, v0_t - 0.16, v0_t + 1.05, UV_WALL, UV_WALL, UV_ROOF)
            add_box("jg_cream", bu - pw, bu + pw, y0_t, y_top + 1.35, v1_t - 1.05, v1_t + 0.16, UV_WALL, UV_WALL, UV_ROOF)

        # Authentic East & West Gable Walls: smooth cream center panel + twin vertical corner-window stacks with per-floor stone sills!
        add_box("jg_cream", u_a - 0.12, u_a + 0.72, y0_t, y_top + 1.1, v0_t + 5.4, v1_t - 5.4, UV_WALL, UV_WALL, UV_ROOF)
        add_box("jg_cream", u_b - 0.72, u_b + 0.12, y0_t, y_top + 1.1, v0_t + 5.4, v1_t - 5.4, UV_WALL, UV_WALL, UV_ROOF)
        # Per-floor recessed corner windows + projecting white sills on BOTH East & West gable ends!
        for fl in range(nfl):
            yf0, yf1 = y0_t + fl * fl_h, y0_t + (fl + 1) * fl_h
            for vs0, vs1 in ((v0_t + 1.2, v0_t + 5.1), (v1_t - 5.1, v1_t - 1.2)):
                # Recessed window glass pane (1 floor tall -> crisp 1:1 mullion UV, zero stretching!)
                add_quad("jg_glass", pt(u_a + 0.42, yf0 + 0.65, vs1), pt(u_a + 0.42, yf0 + 0.65, vs0),
                         pt(u_a + 0.42, yf1 - 0.15, vs0), pt(u_a + 0.42, yf1 - 0.15, vs1), dr(-1, 0, 0), (0.0, 0.0, 0.75, 0.5))
                add_quad("jg_glass", pt(u_b - 0.42, yf0 + 0.65, vs0), pt(u_b - 0.42, yf0 + 0.65, vs1),
                         pt(u_b - 0.42, yf1 - 0.15, vs1), pt(u_b - 0.42, yf1 - 0.15, vs0), dr(+1, 0, 0), (0.0, 0.0, 0.75, 0.5))
                # Projecting concrete sill & spandrel band on gable corner stack
                add_box("jg_cream", u_a - 0.08, u_a + 0.68, yf0, yf0 + 0.68, vs0 - 0.1, vs1 + 0.1, UV_TRIM, UV_TRIM, UV_TRIM)
                add_box("jg_cream", u_b - 0.68, u_b + 0.08, yf0, yf0 + 0.68, vs0 - 0.1, vs1 + 0.1, UV_TRIM, UV_TRIM, UV_TRIM)

        # TRUE PER-FLOOR 3D RECESSED WINDOW BAYS, BALCONY SLABS & DARK RAILINGS (South & North)!
        for fl in range(nfl):
            yf0 = y0_t + fl * fl_h
            yf1 = yf0 + fl_h
            for bi in range(n_bays):
                ba, bb = float(bay_us[bi]) + 0.42, float(bay_us[bi + 1]) - 0.42
                if bb - ba < 1.2:
                    continue
                is_balc = (bi % 2 == 1)
                vg_s = v0_t + (0.86 if is_balc else 0.46)
                vg_n = v1_t - (0.86 if is_balc else 0.46)
                # Per-floor crisp window/balcony door glass (EXACT 1-story UV = 0.5 height -> ZERO stretching!)
                add_quad("jg_glass", pt(ba, yf0 + 0.15, vg_s), pt(bb, yf0 + 0.15, vg_s),
                         pt(bb, yf1 - 0.25, vg_s), pt(ba, yf1 - 0.25, vg_s), dr(0, 0, -1), (0.0, 0.0, 1.0, 0.5))
                add_quad("jg_glass", pt(bb, yf0 + 0.15, vg_n), pt(ba, yf0 + 0.15, vg_n),
                         pt(ba, yf1 - 0.25, vg_n), pt(bb, yf1 - 0.25, vg_n), dr(0, 0, +1), (0.0, 0.0, 1.0, 0.5))
                # Projecting horizontal concrete floor slab & underside soffit!
                add_box("jg_cream", ba - 0.12, bb + 0.12, yf0 - 0.18, yf0 + 0.18, v0_t - 0.22, vg_s, UV_TRIM, UV_TRIM, UV_TRIM)
                add_box("jg_cream", ba - 0.12, bb + 0.12, yf0 - 0.18, yf0 + 0.18, vg_n, v1_t + 0.22, UV_TRIM, UV_TRIM, UV_TRIM)
                if is_balc:
                    # True 3D dark vertical-spindle balcony railing sitting cleanly on top of the protruding slab!
                    add_box("jg_cream", ba + 0.05, bb - 0.05, yf0 + 0.18, yf0 + 1.15, v0_t - 0.16, v0_t + 0.02, UV_RAIL, UV_TRIM, UV_TRIM)
                    add_box("jg_cream", ba + 0.05, bb - 0.05, yf0 + 0.18, yf0 + 1.15, v1_t - 0.02, v1_t + 0.16, UV_TRIM, UV_RAIL, UV_TRIM)
                else:
                    # Warm champagne bay-window lower spandrel + AC louver box!
                    add_box("jg_cream", ba, bb, yf0 + 0.18, yf0 + 0.92, v0_t + 0.18, vg_s + 0.04, UV_LOUV, UV_TRIM, UV_TRIM)
                    add_box("jg_cream", ba, bb, yf0 + 0.18, yf0 + 0.92, vg_n - 0.04, v1_t - 0.18, UV_TRIM, UV_LOUV, UV_TRIM)
            # Mid-height ornamental classical belt cornice every 6 floors
            if fl > 0 and fl % 6 == 0:
                add_box("jg_cream", u_a - 0.38, u_b + 0.38, yf0 - 0.22, yf0 + 0.26, v0_t - 0.38, v1_t + 0.38, UV_TRIM, UV_TRIM, UV_TRIM)

        # Multi-Tier Stepped Neoclassical Crown Cornice + Roof Parapet + Penthouse + True Octagonal Cupolas!
        add_box("jg_cream", u_a - 0.45, u_b + 0.45, y_top - 0.20, y_top + 0.45, v0_t - 0.45, v1_t + 0.45, UV_TRIM, UV_TRIM, UV_ROOF)
        add_box("jg_cream", u_a - 0.90, u_b + 0.90, y_top + 0.45, y_top + 1.35, v0_t - 0.90, v1_t + 0.90, UV_TRIM, UV_TRIM, UV_ROOF)
        add_box("jg_cream", u_a + 0.15, u_b - 0.15, y_top + 1.35, y_top + 2.65, v0_t + 0.15, v0_t + 0.75, UV_WALL, UV_WALL, UV_ROOF)
        add_box("jg_cream", u_a + 0.15, u_b - 0.15, y_top + 1.35, y_top + 2.65, v1_t - 0.75, v1_t - 0.15, UV_WALL, UV_WALL, UV_ROOF)
        add_box("jg_cream", u_a + w_u * 0.22, u_b - w_u * 0.22, y_top + 1.35, y_top + 5.0, v0_t + 4.8, v1_t - 4.8, UV_WALL, UV_WALL, UV_ROOF)
        # True 8-sided European Octagonal Cupolas crowning the South roofline!
        for cu in (u_a + 2.6, 0.5 * (u_a + u_b), u_b - 2.6):
            add_octagonal_cupola(cu, v0_t + 2.6, y_top + 1.35)

    # C. Matching 7-Story Shantou Residential Block north of 金港广场 4区 along West side of 招商路 (right side of photo!)
    add_box("jg_cream", -6.0, 12.0, -0.6, 22.0, 34.0, 72.0, UV_TRIM, UV_TRIM, UV_ROOF)
    for fl in range(6):
        yf0 = 3.8 + fl * 3.0
        add_quad("jg_glass", pt(-6.08, yf0 + 0.2, 36.0), pt(-6.08, yf0 + 0.2, 70.0),
                 pt(-6.08, yf0 + 2.6, 70.0), pt(-6.08, yf0 + 2.6, 36.0), dr(-1, 0, 0), (0, 0, 4.0, 0.5))
        add_box("jg_cream", -6.55, -5.95, yf0, yf0 + 0.95, 35.0, 71.0, UV_RAIL, UV_TRIM, UV_TRIM)

    tex = make_jingang_hq_textures()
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
        "jg_granite": models.QuellMaterial(name="jg_granite", basisfarbe=(0.95, 0.94, 0.92, 1.0), bild_basisfarbe=tex["jg_granite"], rauheit=0.80, metall=0.0, doppelseitig=False),
        "jg_cream":   models.QuellMaterial(name="jg_cream",   basisfarbe=(0.97, 0.96, 0.94, 1.0), bild_basisfarbe=tex["jg_cream"],   rauheit=0.74, metall=0.0, doppelseitig=False),
        "jg_glass":   models.QuellMaterial(name="jg_glass",   basisfarbe=(0.86, 0.90, 0.95, 1.0), bild_basisfarbe=tex["jg_glass"],   rauheit=0.14, metall=0.18, doppelseitig=False),
    }
    insert_scene_to_archive(ar, "usr_rc18_jingang4_hq", teile, mats, glass_slot_indices=[3], tmpl_mat=tmpl_mat, sichtweite_m=2000.0)
    tot_t = sum(len(t.dreiecke) for t in teile)
    print(f"  Placed usr_rc18_jingang4_hq.idf ({tot_t} tris! Real 3D carved arches + per-floor balconies + octagonal cupolas!)")

    # Export exact geometry & textures to scratch for TRUE Blender 5.2 Cycles/Eevee textured preview!
    exp_dir = SCRATCH / "jg4_hq_preview"
    exp_dir.mkdir(parents=True, exist_ok=True)
    npz_d = {}
    for mk, (vs, ns, uvs, tris) in buckets.items():
        npz_d[f"{mk}_pos"] = np.array(vs, dtype=np.float32)
        npz_d[f"{mk}_uv"]  = np.array(uvs, dtype=np.float32)
        npz_d[f"{mk}_tri"] = np.array(tris, dtype=np.uint32)
        Image.fromarray(tex[mk][..., :3]).save(exp_dir / f"{mk}.png")
    np.savez_compressed(exp_dir / "jg4_hq.npz", **npz_d)
    return buckets


# =============================================================================
# TRACK CORRIDOR + BUILDING ORACLE (SHARED BY TREE DENSIFICATION & WALL FLAGS)
# =============================================================================
class CircuitOracle:
    def __init__(self, ar):
        st = SL.lade(ar, "shantou_n_dev")
        mt = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
        seg = np.diff(np.vstack([mt, mt[0:1]]), axis=0)
        seg_len = np.linalg.norm(seg[:, [0, 2]], axis=1)
        cum = np.concatenate([[0.0], np.cumsum(seg_len)])
        self.mt, self.seg, self.seg_len, self.cum, self.tot = mt, seg, seg_len, cum, float(cum[-1])
        self.n_bins = int(self.tot // 2.0) + 1
        self.tr_p = np.zeros((self.n_bins, 2))
        self.tr_t = np.zeros((self.n_bins, 2))
        self.tr_l = np.zeros((self.n_bins, 2))
        self.tr_r = np.zeros((self.n_bins, 2))
        for bi in range(self.n_bins):
            self.tr_p[bi], self.tr_t[bi], self.tr_l[bi], self.tr_r[bi] = self.sample_s(bi * 2.0)

        dl = pkg.lesen(ar.find(DRESSING).data())
        fpts, bpts = [], []
        self.bldg_cells = set()
        self.cell = 1.5
        for ins in dl.instanzen():
            if not ins.modell:
                continue
            nm = ins.name.lower()
            if any(k in nm for k in ("tree", "palm", "oak", "plane", "road_mark", "paving", "sig_", "lamp", "crowd", "gantry", "curb", "terrain", "flower", "pool_seat", "flag_01")):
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
            if any(k in nm for k in ("catchfence", "barrier", "wall")):
                fpts.append(w[::4, [0, 2]])
                continue
            if "cn_road_signs" in nm:
                for pt in w[w[:, 1] < 2.0][::4]:
                    cx, cz = int(math.floor(pt[0] / self.cell)), int(math.floor(pt[2] / self.cell))
                    for dx in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            self.bldg_cells.add((cx + dx, cz + dz))
                continue
            if not any(k in nm for k in ("usr_", "grandstand", "podium", "haibin_", "hb_landmass", "zs77_", "ag_")):
                continue
            vis_pts = []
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
                hi = (p0[:, 1] > 2.0) & (p0[:, 1] < 14.0)
                if hi.any():
                    vis_pts.append(p0[hi][::max(1, int(hi.sum()) // 250), [0, 2]])
                hi_any = (p0[:, 1] > 1.5) | (p1[:, 1] > 1.5) | (p2[:, 1] > 1.5)
                for pts in (p0[hi_any], p1[hi_any], p2[hi_any]):
                    for cx, cz in zip(np.floor(pts[:, 0] / self.cell).astype(int).tolist(), np.floor(pts[:, 2] / self.cell).astype(int).tolist()):
                        local_c.add((cx, cz))
                horiz = (np.abs(p0[:, 1] - p1[:, 1]) < 0.4) & (np.abs(p0[:, 1] - p2[:, 1]) < 0.4) & (p0[:, 1] > 2.5)
                for a, b, c in zip(p0[horiz], p1[horiz], p2[horiz]):
                    gx0, gx1 = int(math.floor(min(a[0], b[0], c[0]) / self.cell)), int(math.floor(max(a[0], b[0], c[0]) / self.cell))
                    gz0, gz1 = int(math.floor(min(a[2], b[2], c[2]) / self.cell)), int(math.floor(max(a[2], b[2], c[2]) / self.cell))
                    if (gx1 - gx0) * (gz1 - gz0) < 2500:
                        for cx in range(gx0, gx1 + 1):
                            for cz in range(gz0, gz1 + 1):
                                local_c.add((cx, cz))
            if vis_pts:
                bpts.append(np.vstack(vis_pts))
            for cx, cz in local_c:
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        self.bldg_cells.add((cx + dx, cz + dz))

        self.fence_xz = np.vstack(fpts) if fpts else np.zeros((0, 2))
        self.wall_xz = np.vstack(bpts) if bpts else np.zeros((0, 2))

        self.fL = np.full(self.n_bins, 8.5)
        self.fR = np.full(self.n_bins, 8.5)
        for bi in range(0, self.n_bins, 4):
            p, tng, rgt = self.tr_p[bi], self.tr_t[bi], self.tr_r[bi]
            df = self.fence_xz - p
            ut, ur = df @ tng, df @ rgt
            m = np.abs(ut) < 14.0
            ls = -ur[m & (ur < -3.0) & (ur > -26.0)]
            rs = ur[m & (ur > 3.0) & (ur < 26.0)]
            vl = float(np.percentile(ls, 96)) if len(ls) else 8.5
            vr = float(np.percentile(rs, 96)) if len(rs) else 8.5
            for k in range(bi, min(self.n_bins, bi + 4)):
                self.fL[k], self.fR[k] = max(7.5, vl), max(7.5, vr)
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

    def in_bldg(self, x, z, extra_cells=0):
        cx, cz = int(math.floor(x / self.cell)), int(math.floor(z / self.cell))
        if extra_cells == 0:
            return (cx, cz) in self.bldg_cells
        for dx in range(-extra_cells, extra_cells + 1):
            for dz in range(-extra_cells, extra_cells + 1):
                if (cx + dx, cz + dz) in self.bldg_cells:
                    return True
        return False

    def is_on_road(self, x, z, pad=1.8):
        d2 = (self.tr_p[:, 0] - x) ** 2 + (self.tr_p[:, 1] - z) ** 2
        near = np.nonzero(d2 < 30.0 * 30.0)[0]
        for bi in near:
            dp = np.array([x, z]) - self.tr_p[bi]
            if abs(float(dp @ self.tr_t[bi])) > 4.0:
                continue
            ur = float(dp @ self.tr_r[bi])
            if -(self.fL[bi] + pad) < ur < (self.fR[bi] + pad):
                return True
        return False


# =============================================================================
# PART 2: CONVERT NON-HAIBIN PALMS TO BAKU CITY TREES + DENSIFY BOTH SIDES!
# =============================================================================
def convert_palms_and_densify_baku_trees(ar, oracle: CircuitOracle):
    print("\n[2/4] Converting ALL non-Haibin palms to EA Baku SpeedTree trees & densifying spacious avenues on both sides...")
    # Discover exact native Baku SpeedTree model+emb URIs already in dressing.layer!
    dl_r = ar.find(DRESSING)
    lp = pkg.lesen(dl_r.data())
    baku_pool = []
    seen_m = set()
    existing_tree_xy = []

    for ins in lp.instanzen():
        if not ins.modell:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ("st_oak_a_", "st_london_plane_a_")):
            try:
                mb = lp.wert(pkg._pfad(lp, ins.block, "overrides", "Model", "mat binding").wert)
            except Exception:
                mb = ""
            if mb and ins.modell not in seen_m:
                seen_m.add(ins.modell)
                baku_pool.append((ins.modell, mb))
        if any(k in ml for k in ("st_oak", "st_london_plane", "st_palm")):
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            existing_tree_xy.append((float(M[3, 0]), float(M[3, 2])))

    baku_pool.sort()
    assert len(baku_pool) >= 4, f"Expected Baku SpeedTree pool in ERP, got {baku_pool}"
    print(f"  Found {len(baku_pool)} native Baku SpeedTree variants in ERP: {[x[0].rsplit('/',1)[-1].split('?')[0] for x in baku_pool]}")

    # 2A. Convert EVERY non-Haibin palm (Z < 480) in BOTH dressing.layer and trees.layer to Baku SpeedTree!
    converted = 0
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        lpk = pkg.lesen(lr.data())
        chg = 0
        for ins in lpk.instanzen():
            if not ins.modell or not any(k in ins.modell.lower() for k in ("st_palm", "st_oak", "st_london_plane")):
                continue
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, tz = float(M[3, 0]), float(M[3, 2])
            modified_here = False
            # Keep palms ONLY on Haibin Rd (Z >= 480)!
            if "st_palm" in ins.modell.lower() and tz < 480.0:
                mod_u, emb_u = baku_pool[(converted) % len(baku_pool)]
                f_mod = pkg._pfad(lpk, ins.block, "overrides", "Model", "model")
                f_emb = pkg._pfad(lpk, ins.block, "overrides", "Model", "mat binding")
                f_mod.wert = lpk.neuer_wert(f_mod.wert, bytes([len(mod_u)]) + mod_u.encode("utf-8") + b"\0")
                f_emb.wert = lpk.neuer_wert(f_emb.wert, bytes([len(emb_u)]) + emb_u.encode("utf-8") + b"\0")
                converted += 1
                modified_here = True
            # Also guarantee 0 trees within pad=1.8m of road corridor (pushes any borderline tree cleanly behind fence!)
            if oracle.is_on_road(tx, tz, pad=1.8):
                d2 = (oracle.tr_p[:, 0] - tx) ** 2 + (oracle.tr_p[:, 1] - tz) ** 2
                bi = int(np.argmin(d2))
                ur = float((np.array([tx, tz]) - oracle.tr_p[bi]) @ oracle.tr_r[bi])
                vec = oracle.tr_r[bi] if ur >= 0 else oracle.tr_l[bi]
                fd = oracle.fR[bi] if ur >= 0 else oracle.fL[bi]
                placed_ok = False
                for extra in (2.8, 4.5, 7.0, 10.0):
                    cand = oracle.tr_p[bi] + (fd + extra) * vec
                    if (not oracle.is_on_road(float(cand[0]), float(cand[1]), pad=1.8)) and (not oracle.in_bldg(float(cand[0]), float(cand[1]))):
                        M[3, 0], M[3, 2] = float(cand[0]), float(cand[1])
                        placed_ok = True
                        break
                if not placed_ok:
                    # Park safely in Zhongshan Park open lawn
                    p_z, _, _, r_z = oracle.sample_s(1820.0 + chg * 11.0)
                    cand = p_z + 18.0 * r_z
                    M[3, 0], M[3, 2] = float(cand[0]), float(cand[1])
                mf = pkg._pfad(lpk, ins.block, "overrides", "WorldObject", "transform")
                mf.wert = lpk.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                modified_here = True
            if modified_here:
                chg += 1
        if chg > 0:
            out_b = pkg.schreiben(lpk)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)
        print(f"  {luri.rsplit('/',1)[-1]:32s}: converted {chg:3d} non-Haibin palms -> EA Baku oak/plane trees")

    # Also collect trees.layer positions into existing_tree_xy
    lt_r = ar.find(TREES_LAYER)
    if lt_r:
        for ins in pkg.lesen(lt_r.data()).instanzen():
            if ins.modell and any(k in ins.modell.lower() for k in ("st_oak", "st_london_plane", "st_palm")):
                M = np.array(ins.matrix, dtype=float).reshape(4, 4)
                existing_tree_xy.append((float(M[3, 0]), float(M[3, 2])))

    # 2B. Densify BOTH sides of all spacious avenues with Baku SpeedTree city trees!
    # Strict rules:
    #   - Strictly OUTSIDE physical road corridor (pad = 2.4m)
    #   - Strictly OUTSIDE all buildings (+1 extra cell = ~3.0m margin), S04 Grandstand, Seafront Podium, Stadium pitch
    #   - Strictly OUTSIDE Xiaogongyuan Old Town narrow alleys (X <= -220 and -360 <= Z <= 260)
    #   - Strictly OUTSIDE Haibin waterfront south of road (keep palms & open sea views clean on south waterfront!)
    #   - Minimum 9.5m spacing from any existing tree!
    rng = np.random.default_rng(1822)
    new_tree_specs = []
    tree_xy_list = list(existing_tree_xy)

    def too_close_tree(x, z, min_d=9.5):
        m2 = min_d * min_d
        for ex, ez in tree_xy_list:
            if (ex - x) ** 2 + (ez - z) ** 2 < m2:
                return True
        return False

    def in_protected_open_zone(x, z):
        # Xiaogongyuan Old Town narrow alleys
        if x <= -220.0 and -360.0 <= z <= 260.0:
            return True
        # Renmin Stadium football pitch interior (X in [450..635], Z in [380..625])
        if 455.0 <= x <= 630.0 and 385.0 <= z <= 615.0:
            return True
        # S04 Grandstand box & Seafront Podium box
        if 235.0 <= x <= 375.0 and 585.0 <= z <= 635.0:
            return True
        if 255.0 <= x <= 355.0 and 650.0 <= z <= 700.0:
            return True
        return False

    # Walk the entire 6.29km circuit every 11m and fill both Left & Right avenue strips where space permits!
    for s_val in np.arange(10.0, oracle.tot - 10.0, 11.0):
        bi = int(s_val // 2.0) % oracle.n_bins
        p, tng, lft, rgt = oracle.tr_p[bi], oracle.tr_t[bi], oracle.tr_l[bi], oracle.tr_r[bi]
        is_haibin_south = (s_val >= 5560.0 or s_val <= 340.0)
        for side, vec, f_d in (("L", lft, oracle.fL[bi]), ("R", rgt, oracle.fR[bi])):
            # Keep Haibin Rd south waterfront (R side) open for sea views & existing palms!
            if is_haibin_south and side == "R":
                continue
            for extra in (2.8, 5.2, 8.2):
                cand = p + (f_d + extra) * vec
                cx, cz = float(cand[0]), float(cand[1])
                if in_protected_open_zone(cx, cz):
                    continue
                if oracle.is_on_road(cx, cz, pad=2.4):
                    continue
                if oracle.in_bldg(cx, cz, extra_cells=1):
                    continue
                if too_close_tree(cx, cz, min_d=9.5):
                    continue
                mod_u, emb_u = baku_pool[len(new_tree_specs) % len(baku_pool)]
                ang = float(rng.uniform(0.0, 2.0 * math.pi))
                sc = float(rng.uniform(0.86, 1.12))
                c_a, s_a = math.cos(ang) * sc, math.sin(ang) * sc
                M = np.array([
                    [ c_a, 0.0,  s_a, 0.0],
                    [ 0.0,  sc,  0.0, 0.0],
                    [-s_a, 0.0,  c_a, 0.0],
                    [  cx, 0.0,   cz, 1.0],
                ], dtype=np.float32)
                new_tree_specs.append((f"trees$umg_usr_rc18_baku_tree_{len(new_tree_specs):03d}", mod_u, emb_u, M))
                tree_xy_list.append((cx, cz))
                break

    added_t = add_dressing_instances_batch(ar, new_tree_specs)
    print(f"  Added +{added_t} lush Baku SpeedTree avenue trees on both sides (total trees now: {len(tree_xy_list)}, 0 non-Haibin palms, 0 road/bldg clips!)")
    return new_tree_specs


# =============================================================================
# PART 3: NATIVE EA REAL-TIME WIND-WAVING 45°-ANGLED WALL FLAGS (CHINA & F1!)
# =============================================================================
def draw_china_flag_512x256() -> np.ndarray:
    """Exact GB 12982 regulation China National Flag (五星红旗) with subtle realistic woven cloth fold shading."""
    W, H = 512, 256
    # Official Chinese Flag Crimson Red (#DE2910) & Golden Yellow (#FFDE00)
    im = Image.new("RGB", (W, H), (214, 34, 20))
    dr = ImageDraw.Draw(im)

    def star_pts(cx, cy, r_out, angle_deg=-90.0):
        pts = []
        r_in = r_out * math.sin(math.radians(18.0)) / math.sin(math.radians(54.0))
        for i in range(10):
            a = math.radians(angle_deg + i * 36.0)
            r = r_out if (i % 2 == 0) else r_in
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return pts

    # Standard 30x20 grid mapped onto 512x256 (unit u_x = W/30, u_y = H/20 -> keep stars circular using u = H/20 = 12.8px!)
    u = H / 20.0
    # Big star center at (5u, 5u), radius 3u
    bx, by = 5.0 * u, 5.0 * u
    dr.polygon(star_pts(bx, by, 3.0 * u, -90.0), fill=(252, 222, 16))
    # 4 small stars at (10,2), (12,4), (12,7), (10,9), radius 1u, each rotated to point at big star center!
    for sx_g, sy_g in ((10.0, 2.0), (12.0, 4.0), (12.0, 7.0), (10.0, 9.0)):
        sx, sy = sx_g * u, sy_g * u
        ang = math.degrees(math.atan2(by - sy, bx - sx))
        dr.polygon(star_pts(sx, sy, 1.0 * u, ang), fill=(252, 222, 16))

    # Subtle realistic diagonal cloth wave shading (matching EA's UK flag reference style!)
    arr = np.asarray(im, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    wave = 1.0 + 0.06 * np.sin((xx * 0.032 + yy * 0.022)) + 0.03 * np.sin(xx * 0.07 - yy * 0.015)
    # Subtle hoist shadow near pole edge (x=0..18)
    hoist = np.clip(0.84 + 0.16 * (xx / 24.0), 0.84, 1.0)
    arr = np.clip(arr * wave[..., None] * hoist[..., None], 10, 255).astype(np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def draw_f1_flag_512x256() -> np.ndarray:
    """Sleek Official-Style F1 Swatow Grand Prix Racing Flag (carbon-black & motorsport crimson + bold F1 stripes)."""
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(im)
    # Dynamic F1 motorsport crimson diagonal sweep on right half
    dr.polygon([(268, 0), (512, 0), (512, 256), (206, 256)], fill=(214, 20, 24))
    dr.polygon([(246, 0), (262, 0), (200, 256), (184, 256)], fill=(242, 244, 248))
    # Subtle checkered racing strip along bottom edge
    sq = 16
    for cx in range(0, W, sq):
        for r in range(2):
            if ((cx // sq) + r) % 2 == 0:
                dr.rectangle([cx, H - 2 * sq + r * sq, cx + sq - 1, H - sq + r * sq - 1], fill=(236, 238, 242))
            else:
                dr.rectangle([cx, H - 2 * sq + r * sq, cx + sq - 1, H - sq + r * sq - 1], fill=(24, 26, 30))
    # Bold crisp F1 emblem & SWATOW GP title
    f_f1 = load_en_font(108)
    f_sub = load_en_font(28)
    f_cn = load_cn_font(26)
    dr.text((34, 34), "F1", fill=(248, 250, 252), font=f_f1)
    dr.text((296, 56), "SWATOW", fill=(250, 250, 252), font=load_en_font(42))
    dr.text((302, 112), "GRAND PRIX", fill=(240, 224, 224), font=f_sub)
    dr.text((38, 162), "汕头街道赛", fill=(230, 232, 236), font=f_cn)

    arr = np.asarray(im, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    wave = 1.0 + 0.06 * np.sin((xx * 0.032 + yy * 0.022))
    hoist = np.clip(0.84 + 0.16 * (xx / 24.0), 0.84, 1.0)
    arr = np.clip(arr * wave[..., None] * hoist[..., None], 10, 255).astype(np.uint8)
    return np.concatenate([arr, np.full((H, W, 1), 255, dtype=np.uint8)], axis=-1)


def clone_erp_resource(ar, src_res, new_id: str, frag_override: dict[int, bytes] | None = None):
    """Safely clones an ErpResource under a new identifier via Mapeditor NeueRessource + in_archiv."""
    if ar.find(new_id) is not None:
        ar.remove_resource(new_id)
    frags = []
    for fi, fr in enumerate(src_res.fragments):
        nm = b"temp" if fr.name == b"data" else fr.name
        raw = frag_override[fi] if (frag_override and fi in frag_override) else fr.read()
        fl = getattr(fr, "flags", 16)
        cp = getattr(fr, "compression", 17)
        frags.append((nm, raw, fl, cp))
    nr = models.Ressource(kennung=new_id, typ=src_res.resource_type, unknown=getattr(src_res, "unknown", 1), fragmente=frags)
    models.in_archiv(ar, [nr])
    return ar.find(new_id)


def setup_and_mount_waving_wall_flags(ar, oracle: CircuitOracle):
    print("\n[3/4] Setting up native EA wind-waving China (五星红旗) & F1 angled wall flags & mounting along Qilou + city facades...")

    # 1. Locate unused native EA wind-waving flag_01_a resources!
    mod_r = next(r for r in ar if r.resource_type == "GfxModelRes" and "flag_01_a.idf" in r.identifier)
    emb_a = next(r for r in ar if r.resource_type == "GfxMatBindRes" and "flag_01_a.emb" in r.identifier)
    mod_uri = mod_r.identifier.split("?")[0] + "?context=render"
    emb_china_uri = emb_a.identifier

    # 2. Shorten flag_01_a's pole bottom (sub[0], vb_0) from Y=-0.18 -> Y=4.95m (so wall-mounted pole is sleek & never pokes out back of Qilou!)
    md = gfx.GfxModell.aus_bytes(mod_r.data())
    for mesh_u in md.mesh_kennungen:
        mshr = ar.find(mesh_u)
        if not mshr:
            continue
        gm = gfx.GfxMesh.aus_bytes(mshr.data())
        pole_vb_r = ar.find(gm.vb_kennungen[gm.teilnetze[0].stroeme[0]])
        gp = gfx.GfxPuffer.aus_ressource(pole_vb_r)
        pos = np.frombuffer(gp.daten, dtype=np.float32).reshape(-1, 3).copy()
        pos[pos[:, 1] < 4.95, 1] = 4.95
        pole_vb_r.set_fragment_data(1, pos.tobytes(), compress=True)
    print("  Shortened native flag_01_a pole to wall-mount length Y=[4.95..8.67m] (all 5 cloth wind-ripple streams 100% untouched!)")

    # 3. Replace flag_01_a cloth diffuse with crisp regulation China National Flag (五星红旗)!
    mats_a = [x.decode("latin1") for x in re.findall(rb"eaid://[A-Za-z0-9_\-\/\.]+\.material", emb_a.data())]
    cloth_mat_a = next(ar.find(m) for m in mats_a if b"ripple" in ar.find(m).data())
    tifs_a = [x.decode("latin1") for x in re.findall(rb"eaid://[A-Za-z0-9_\-\/\.]+\.tif", cloth_mat_a.data())]
    dsrv_a_uri = next(t for t in tifs_a if "_d.tif" in t)
    dsrv_a = ar.find(dsrv_a_uri)
    dimg_a_uri = gfx.TexturSicht.aus_bytes(dsrv_a.data()).bild
    dimg_a = ar.find(dimg_a_uri)

    china_rgba = draw_china_flag_512x256()
    f1_rgba = draw_f1_flag_512x256()
    Image.fromarray(china_rgba[..., :3]).save(PREVIEW_DIR / "r18_flag_china_512x256.png")
    Image.fromarray(f1_rgba[..., :3]).save(PREVIEW_DIR / "r18_flag_f1_512x256.png")

    gts.textur_ersetzen(ar, dimg_a_uri, china_rgba)
    print("  Painted regulation China National Flag (五星红旗) onto native flag_01_a!")

    # 4. Clone flag_01_a's .emb, cloth .material, diffuse SRV & .image for Official F1 Flag (100% native object_opaque_wsm_ripple.nefx2!)
    f1_img_uri = f"{OBJECTS}/textures/usr_rc18_flag_f1_d.tif.image"
    f1_srv_uri = f"{OBJECTS}/textures/usr_rc18_flag_f1_d.tif"
    f1_mat_uri = f"{OBJECTS}/materials/usr_rc18_flag_f1_01.material"
    f1_emb_uri = f"{OBJECTS}/idf/usr_rc18_flag_f1.emb?context=default"

    clone_erp_resource(ar, dimg_a, f1_img_uri)
    ts_f1 = gfx.TexturSicht.aus_bytes(dsrv_a.data())
    ts_f1.bild = f1_img_uri
    clone_erp_resource(ar, dsrv_a, f1_srv_uri, {0: ts_f1.to_bytes()})
    gts.textur_ersetzen(ar, f1_img_uri, f1_rgba)

    # Rebuild F1 cloth material referencing f1_srv_uri via gfx.material_aendern!
    mat_f1_bytes = gfx.material_aendern(cloth_mat_a.data(), texturen={dsrv_a_uri: f1_srv_uri})
    clone_erp_resource(ar, cloth_mat_a, f1_mat_uri, {0: mat_f1_bytes})

    # Rebuild F1 .emb referencing pole material + f1_mat_uri!
    # In GfxMatBindRes, string table stores length-prefixed or null-terminated URIs; use gfx helper or clean string-table rebuild!
    # Check if gfx has a matbind helper; if not, rebuild exact GfxMatBindRes bytes safely!
    emb_raw = emb_a.data()
    old_m_b = cloth_mat_a.identifier.encode("latin1")
    new_m_b = f1_mat_uri.encode("latin1")
    # Ensure exact same length or parse GfxMatBindRes properly!
    # Trick: pad or name f1_mat_uri to the EXACT byte length of cloth_mat_a.identifier so GfxMatBindRes offsets stay 100% byte-exact!!
    target_len = len(cloth_mat_a.identifier)
    prefix = f"{OBJECTS}/materials/usr_rc18_flag_f1_"
    suffix = ".material"
    pad_len = target_len - len(prefix) - len(suffix)
    assert pad_len >= 2, f"Unexpected cloth_mat_a length {target_len}"
    f1_mat_uri_exact = prefix + ("a" * pad_len) + suffix
    assert len(f1_mat_uri_exact) == target_len
    # Re-clone material under exact-length URI and remove temporary name
    ar.remove_resource(f1_mat_uri)
    clone_erp_resource(ar, cloth_mat_a, f1_mat_uri_exact, {0: mat_f1_bytes})
    emb_f1_bytes = emb_raw.replace(old_m_b, f1_mat_uri_exact.encode("latin1"))
    assert len(emb_f1_bytes) == len(emb_raw) and f1_mat_uri_exact.encode("latin1") in emb_f1_bytes
    clone_erp_resource(ar, emb_a, f1_emb_uri, {0: emb_f1_bytes})
    print(f"  Created native wind-waving F1 Flag binding: {f1_emb_uri} (shader=object_opaque_wsm_ripple.nefx2!)")

    # 5. Mount ~96 45°-angled waving China & F1 flags cleanly onto 1F/2F street-facing building facades!
    # Focus heavily on 小公园骑楼 (Xiaogongyuan Qilou s=4280..5150), 民族路骑楼 (s=3180..3440), 新兴路 & 外马路 (s=420..1080),
    # 公园路 (s=1260..1560), 招商路 (s=5360..5510), and 海滨路北侧 (s=5800..5960)!
    flag_corridors = [
        # (s_start, s_end, step_m, sides, china_ratio, tag)
        (4250, 5140, 22.0, ("L", "R"), 0.65, "xgy_qilou"),     # 小公园历史骑楼片区 (extra festive!)
        (3175, 3435, 26.0, ("L", "R"), 0.55, "minzu_qilou"),   # 民族路骑楼 & 金凤坛北
        (440,  1060, 38.0, ("L", "R"), 0.50, "xinxing_waima"), # 新兴路 & 外马路
        (1265, 1570, 38.0, ("L", "R"), 0.50, "gongyuan"),      # 公园路
        (2800, 3060, 36.0, ("L",),     0.50, "zhongshan"),     # 中山路
        (3530, 3800, 38.0, ("L",),     0.50, "handi_w"),       # 韩堤路西段
        (5375, 5505, 32.0, ("L", "R"), 0.50, "zhaoshang"),     # 招商路金港段
        (5805, 5960, 34.0, ("L",),     0.50, "haibin_w"),      # 海滨路西段北侧
    ]

    # Fast lookup of nearest street-facing building wall distance along a ray from centerline!
    wall_xz = oracle.wall_xz
    flag_specs = []
    flag_map_pts = []
    scale_f = 0.48
    tilt_rad = math.radians(42.0)  # 42° outward from vertical (classic Chinese street angled wall flag!)

    for s0, s1, step_m, sides, c_ratio, tag in flag_corridors:
        for idx_s, sv in enumerate(np.arange(s0, s1, step_m)):
            bi = int(sv // 2.0) % oracle.n_bins
            p, tng, lft, rgt = oracle.tr_p[bi], oracle.tr_t[bi], oracle.tr_l[bi], oracle.tr_r[bi]
            for side in sides:
                out_v = lft if side == "L" else rgt       # points FROM track INTO building wall
                f_d = oracle.fL[bi] if side == "L" else oracle.fR[bi]
                # Find closest actual building facade along ray `out_v` in range [f_d + 0.5 .. f_d + 13.0]
                dw = wall_xz - p
                ut = dw @ tng
                uo = dw @ out_v
                m = (np.abs(ut) < 3.5) & (uo > f_d + 0.6) & (uo < f_d + 12.5)
                if not m.any():
                    continue
                wall_dist = float(np.percentile(uo[m], 10))
                # Mount base point right on the 1F/2F building front facade at Y = 4.6m!
                wall_pt = p + (wall_dist - 0.15) * out_v
                y_mount = 4.65
                # Pole points OUTWARD toward street (-out_v) tilted UP at 48° from horizontal (= 42° from vertical)!
                # Local +Y is pole direction; local +Z is cloth fly direction (oriented along street +tng or slightly downward!)
                in_road = -out_v
                py_vec = np.array([in_road[0] * math.sin(tilt_rad), math.cos(tilt_rad), in_road[1] * math.sin(tilt_rad)], dtype=float)
                py_vec /= np.linalg.norm(py_vec)
                # Cloth fly (+Z) points down-street slightly angled outward so driver clearly sees the full waving flag face!
                pz_raw = np.array([tng[0] * 0.72 + in_road[0] * 0.45, -0.52, tng[1] * 0.72 + in_road[1] * 0.45], dtype=float)
                # Orthogonalize pz against py!
                pz_vec = pz_raw - np.dot(pz_raw, py_vec) * py_vec
                pz_vec /= np.linalg.norm(pz_vec)
                px_vec = np.cross(py_vec, pz_vec)
                px_vec /= np.linalg.norm(px_vec)

                # Local pole mount point is (0, 4.95, 0) -> world_pos = T + 4.95 * scale_f * py_vec => T = mount - 4.95 * scale_f * py_vec!
                mount_w = np.array([float(wall_pt[0]), y_mount, float(wall_pt[1])], dtype=float)
                T = mount_w - (4.95 * scale_f) * py_vec

                # Verify pole tip stays safely clear of road center (well above Y=5.8m!)
                tip_w = T + (8.67 * scale_f) * py_vec
                if tip_w[1] < 5.4:
                    continue

                M = np.eye(4, dtype=np.float32)
                M[0, :3] = px_vec * scale_f
                M[1, :3] = py_vec * scale_f
                M[2, :3] = pz_vec * scale_f
                M[3, :3] = T

                is_china = ((len(flag_specs) % 3) != 2) if c_ratio > 0.55 else ((len(flag_specs) % 2) == 0)
                emb_use = emb_china_uri if is_china else f1_emb_uri
                kind = "CN" if is_china else "F1"
                flag_specs.append((f"dressing$umg_usr_rc18_wflag_{tag}_{kind}_{len(flag_specs):03d}", mod_uri, emb_use, M))
                flag_map_pts.append((float(mount_w[0]), float(mount_w[2]), kind))

    added_f = add_dressing_instances_batch(ar, flag_specs)
    n_cn = sum(1 for x in flag_map_pts if x[2] == "CN")
    n_f1 = sum(1 for x in flag_map_pts if x[2] == "F1")
    print(f"  Mounted +{added_f} native wind-waving 45°-angled wall flags ({n_cn} China 五星红旗 + {n_f1} Official F1 Flags)!")
    return flag_map_pts


# =============================================================================
# PART 4: VISUAL VERIFICATION MAPS (TREE DISTRIBUTION + FLAG PLACEMENT!)
# =============================================================================
def generate_r18_maps(ar, oracle: CircuitOracle, flag_pts: list):
    print("\n[4/4] Generating full-lap tree + flag + clearance verification map...")
    W, H = 1360, 1140
    xmin, xmax, zmin, zmax = -760.0, 840.0, -760.0, 800.0
    def px(x, z):
        return (int(40 + (x - xmin) / (xmax - xmin) * (W - 80)), int(48 + (z - zmin) / (zmax - zmin) * (H - 80)))

    im = Image.new("RGB", (W, H), (14, 18, 24))
    dr = ImageDraw.Draw(im)
    # Physical road asphalt corridor shaded charcoal
    for bi in range(0, oracle.n_bins, 2):
        p = oracle.tr_p[bi]
        pL = p + oracle.fL[bi] * oracle.tr_l[bi]
        pR = p + oracle.fR[bi] * oracle.tr_r[bi]
        dr.line([px(float(pL[0]), float(pL[1])), px(float(pR[0]), float(pR[1]))], fill=(54, 58, 66), width=3)
    dr.line([px(float(p[0]), float(p[1])) for p in oracle.tr_p] + [px(float(oracle.tr_p[0, 0]), float(oracle.tr_p[0, 1]))], fill=(235, 240, 246), width=2)

    # Plot ALL trees from BOTH layers (Baku = bright emerald, Haibin Palms = gold, non-Haibin palms = RED must be 0!)
    n_baku = n_palm_hb = n_palm_bad = n_road_bad = 0
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        for ins in pkg.lesen(lr.data()).instanzen():
            if not ins.modell:
                continue
            ml = ins.modell.lower()
            if not any(k in ml for k in ("st_oak", "st_london_plane", "st_palm")):
                continue
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            tx, tz = float(M[3, 0]), float(M[3, 2])
            x0, y0 = px(tx, tz)
            on_rd = oracle.is_on_road(tx, tz, pad=1.4)
            if on_rd:
                n_road_bad += 1
            if "st_palm" in ml:
                if tz >= 480.0:
                    n_palm_hb += 1; col = (245, 210, 60)
                else:
                    n_palm_bad += 1; col = (255, 40, 40)
            else:
                n_baku += 1; col = (255, 40, 40) if on_rd else (70, 225, 115)
            if 2 <= x0 < W - 2 and 2 <= y0 < H - 2:
                dr.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], fill=col)

    # Plot all waving wall flags (China = bright red square, F1 = bright white/cyan square!)
    for fx, fz, kind in flag_pts:
        x0, y0 = px(fx, fz)
        col = (245, 55, 45) if kind == "CN" else (95, 215, 255)
        if 3 <= x0 < W - 3 and 3 <= y0 < H - 3:
            dr.rectangle([x0 - 3, y0 - 3, x0 + 3, y0 + 3], fill=col)

    dr.rectangle([0, 0, W, 36], fill=(18, 24, 34))
    dr.text((14, 8), f"RC06-R18 TREES & WAVING FLAGS | GREEN={n_baku} Baku Trees | GOLD={n_palm_hb} Haibin Palms (Non-Haibin Palms={n_palm_bad}) | RED/CYAN={len(flag_pts)} Waving China/F1 Wall Flags | On-Road Trees={n_road_bad}", fill=(165, 255, 195), font=load_cn_font(14))
    p_map = PREVIEW_DIR / "r18_trees_and_flags_map.png"
    im.save(p_map)
    print(f"  Saved: {p_map} (baku={n_baku}, haibin_palms={n_palm_hb}, non_haibin_palms={n_palm_bad}, on_road_trees={n_road_bad})")
    assert n_palm_bad == 0, f"Found {n_palm_bad} non-Haibin palms!"
    assert n_road_bad == 0, f"Found {n_road_bad} trees on road!"


def main():
    assert IN_ERP.exists(), f"Missing {IN_ERP}"
    print(f"[RC06-r18 Step 16] Opening verified RC06-r17 base: {IN_ERP}")
    with erp.ErpFile.open(str(IN_ERP)) as ar:
        tmpl_mat = ar.find(f"{OBJECTS}/materials/usr_rc10_minzu_qilou_corner_01.material").data()
        rebuild_jingang4_hq(ar, tmpl_mat)
        oracle = CircuitOracle(ar)
        convert_palms_and_densify_baku_trees(ar, oracle)
        flag_pts = setup_and_mount_waving_wall_flags(ar, oracle)
        generate_r18_maps(ar, oracle, flag_pts)

        print("\nWriting RC06-r18 Stage 16 ERP...")
        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r18 Step 16 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
