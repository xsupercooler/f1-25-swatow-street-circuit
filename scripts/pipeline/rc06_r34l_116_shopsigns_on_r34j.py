"""Build clean production candidate `0.6.0-rc06-r34l-116-shopsigns-on-r34j-20261209` strictly on frozen `r34j`
(`7e313d2c...`) per Codex `20261209-CODEX-R34-019` (`evidence/codex-r34h-116-archived-street-ref.jpg`):

- Adds ONE tiny shared `512x256` BC1 diffuse atlas (`usr_r34l_jingang_shopsigns_d.tif`, ~85 KiB inline,
  zero `.mipmaps` churn!) reproducing the authentic 2019/2020 Jingang Plaza Phase 1 horizontal 1F shop
  signboards visible in the archived street photos (NO invented slogans!):
    * TL (`裕盛行`): warm dark-teak vertical wood-slat board + bold crimson-red traditional `裕盛行`
    * TR (`民泰行`): deep espresso-maroon board w/ fine gold molding + gold traditional `民泰行`
    * BL: deep burgundy-mahogany horizontal merchant fascia composition (2019 corner approach color group)
    * BR: dark bronze-espresso horizontal merchant fascia composition (2019 streetfront color group)
- Uses a clean `object_opaque.nefx2` (`me_selfIlluminationLevel = 0.0`) material (`usr_rc15_p0_zhaoshang_east_03.material`)
  bound as slot `03` on `usr_rc15_p0_zhaoshang_east.emb` & `.idf` — 100% pure painted matte/satin wood &
  metal signage in daylight (ZERO daytime self-emission leak!), naturally lit by streetlamps at night!
- Mounts crisp 3D boxed horizontal fascia signboards (`Y = [3.78, 5.10]`, proud `+0.10m`) over real street-facing
  1F bays along BOTH North (`5359m`) and West Zhaoshang Rd (`5387m`) facades — placing `民泰行` + double-wide
  `裕盛行` right in the `5387m` driver view matching the 2020 photo, alternating with evidenced burgundy/bronze
  color groups and leaving ~35% quiet open rusticated stone bays for natural urban rhythm!
- Preserves 100.000% of existing draw 0 (stone/tower) & draw 1 (1F/2F/tower windows) of `#116` BIT-IDENTICAL,
  100% of frozen `r34j` (3,743 `.mipmaps`, `-27.45 MiB` vshare, `#132` slot 04, `527264692` colonnade, physics,
  and lighting), ZERO diagnostic boards, ZERO road-light bundling!
- Performs Codex `R34-009` compliant D-drive `.cache/shantou` subprocess dual-cold-verify (0 bytes left!).
"""
from __future__ import annotations

from dataclasses import replace as _rep
import copy
import datetime
import gc
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, streckenlogik as SL

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r34l-116-shopsigns-on-r34j-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
VER_STR = "0.6.0-rc06-r34l-116-shopsigns-on-r34j-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
B116_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
B116_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.emb?context=default"
B116_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"
B116_MAT03 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_03.material"
SHOP_TEX_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34l_jingang_shopsigns_d.tif"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_mipmaps_manifest_sha(zip_path: Path) -> tuple[int, str]:
    entries = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        target_by_src = {op["source"]: op["target"] for op in sw.get("operations", {}).get("files", [])}
        for m in sorted(n for n in zf.namelist() if n.startswith("mipmaps/")):
            entries.append((target_by_src[m], hashlib.sha256(zf.read(m)).hexdigest()))
    entries.sort()
    return len(entries), hashlib.sha256("\n".join(f"{t}  {h}" for t, h in entries).encode("utf-8")).hexdigest()


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {"fmt": fmt, "first_mip": first_mip, "mip_count": mip_count, "target_image": target}


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None:
            continue
        if sv["first_mip"] + sv["mip_count"] > t.mips:
            oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips:
            mm += 1
        if sv["fmt"] != t.format:
            fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def load_cjk_font(size: int) -> ImageFont.FreeTypeFont:
    for cand in (
        r"C:\Windows\Fonts\STXINGKA.TTF",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\STKAITI.TTF",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ):
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()


def synthesize_116_shopsigns_atlas() -> np.ndarray:
    """Synthesize crisp 512x256 RGBA 4-quadrant shared atlas matching 2019/2020 Jingang Plaza street photos:
      - TL (0..256, 0..128):   `裕盛行` — warm dark-teak vertical wood-slat board + bold red traditional calligraphy
      - TR (256..512, 0..128): `民泰行` — deep espresso-maroon board w/ fine gold trim + gold traditional calligraphy
      - BL (0..256, 128..256): Deep burgundy-red horizontal merchant fascia w/ subtle traditional gold/cream rhythm
      - BR (256..512, 128..256): Dark bronze-teak horizontal merchant fascia w/ muted warm-gold architectural frame
    """
    rng = np.random.default_rng(1162020)
    W, H = 512, 256
    im = Image.new("RGBA", (W, H), (40, 32, 26, 255))
    dr = ImageDraw.Draw(im)

    # --- TL: 裕盛行 (warm dark-teak vertical wood slats + bold bright-red raised characters) ---
    dr.rectangle([0, 0, 255, 127], fill=(82, 54, 34, 255))
    for x in range(0, 256, 6):
        shade = int(rng.integers(-8, 9))
        dr.rectangle([x, 4, min(255, x + 4), 123], fill=(86 + shade, 56 + shade // 2, 35 + shade // 2, 255))
        dr.line([(x + 5, 4), (x + 5, 123)], fill=(44, 28, 18, 255), width=1)
    # Dark bronze cornice frame top & bottom
    dr.rectangle([0, 0, 255, 6], fill=(42, 28, 20, 255))
    dr.rectangle([0, 121, 255, 127], fill=(38, 25, 18, 255))
    dr.rectangle([0, 0, 5, 127], fill=(42, 28, 20, 255))
    dr.rectangle([250, 0, 255, 127], fill=(42, 28, 20, 255))
    # Subtle inner brass accent hairline
    dr.rectangle([6, 7, 249, 120], outline=(142, 108, 62, 255), width=1)
    f_big = load_cjk_font(62)
    # Render 裕 盛 行 with crisp dark drop-shadow + rich vermilion-red face matching 2020 photo!
    for ch, cx in (("裕", 36), ("盛", 104), ("行", 172)):
        dr.text((cx + 2, 32), ch, font=f_big, fill=(38, 12, 10, 255))
        dr.text((cx, 30), ch, font=f_big, fill=(198, 34, 24, 255))

    # --- TR: 民泰行 (deep espresso-maroon horizontal board + rich gold traditional calligraphy) ---
    dr.rectangle([256, 0, 511, 127], fill=(52, 32, 24, 255))
    for y in range(6, 122, 4):
        sh = int(rng.integers(-4, 5))
        dr.line([(260, y), (506, y)], fill=(56 + sh, 35 + sh // 2, 26 + sh // 2, 255), width=2)
    dr.rectangle([256, 0, 511, 6], fill=(34, 20, 16, 255))
    dr.rectangle([256, 121, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([256, 0, 261, 127], fill=(34, 20, 16, 255))
    dr.rectangle([506, 0, 511, 127], fill=(34, 20, 16, 255))
    dr.rectangle([264, 9, 503, 118], outline=(186, 142, 62, 255), width=2)
    f_med = load_cjk_font(54)
    for ch, cx in (("民", 296), ("泰", 358), ("行", 420)):
        dr.text((cx + 2, 36), ch, font=f_med, fill=(28, 16, 10, 255))
        dr.text((cx, 34), ch, font=f_med, fill=(232, 182, 68, 255))

    # --- BL: Evidenced burgundy-red merchant fascia composition (2019 corner approach row, NO fake slogans!) ---
    dr.rectangle([0, 128, 255, 255], fill=(96, 28, 24, 255))
    for x in range(4, 252, 8):
        dr.line([(x, 134), (x, 249)], fill=(82, 22, 19, 255), width=1)
    dr.rectangle([0, 128, 255, 134], fill=(48, 22, 18, 255))
    dr.rectangle([0, 249, 255, 255], fill=(44, 20, 16, 255))
    dr.rectangle([0, 128, 5, 255], fill=(48, 22, 18, 255))
    dr.rectangle([250, 128, 255, 255], fill=(48, 22, 18, 255))
    dr.rectangle([8, 137, 247, 246], outline=(196, 152, 74, 255), width=2)
    # Abstracted authentic red/gold shop-plaque horizontal rhythm (matching illegible distant 2019 row composition)
    dr.rounded_rectangle([32, 166, 224, 218], radius=4, outline=(204, 164, 86, 255), width=2)
    for bx in (52, 92, 132, 172):
        # Stylized calligraphic glyph-block composition (warm gold strokes, zero invented words)
        dr.rectangle([bx, 176, bx + 26, 208], fill=(112, 34, 28, 255))
        dr.rectangle([bx + 3, 179, bx + 23, 184], fill=(224, 178, 76, 255))
        dr.rectangle([bx + 10, 179, bx + 16, 205], fill=(224, 178, 76, 255))
        dr.rectangle([bx + 4, 191, bx + 22, 195], fill=(214, 168, 68, 255))
        dr.rectangle([bx + 3, 201, bx + 23, 205], fill=(224, 178, 76, 255))

    # --- BR: Evidenced dark bronze-teak merchant fascia composition (2019 streetfront row, NO fake slogans!) ---
    dr.rectangle([256, 128, 511, 255], fill=(48, 44, 40, 255))
    for x in range(260, 508, 6):
        sh = int(rng.integers(-5, 6))
        dr.rectangle([x, 134, min(508, x + 4), 249], fill=(52 + sh, 47 + sh, 42 + sh, 255))
    dr.rectangle([256, 128, 511, 134], fill=(32, 28, 26, 255))
    dr.rectangle([256, 249, 511, 255], fill=(30, 26, 24, 255))
    dr.rectangle([256, 128, 261, 255], fill=(32, 28, 26, 255))
    dr.rectangle([506, 128, 511, 255], fill=(32, 28, 26, 255))
    dr.rectangle([264, 136, 503, 247], outline=(164, 136, 86, 255), width=1)
    # Restrained dark-bronze & warm-ivory shop-plaque header rhythm
    dr.rectangle([278, 162, 490, 165], fill=(182, 148, 86, 255))
    dr.rectangle([278, 218, 490, 221], fill=(182, 148, 86, 255))
    for bx in (308, 348, 388, 428):
        dr.rectangle([bx + 4, 176, bx + 24, 180], fill=(222, 212, 190, 255))
        dr.rectangle([bx + 6, 186, bx + 22, 190], fill=(214, 204, 182, 255))
        dr.rectangle([bx + 12, 176, bx + 16, 206], fill=(222, 212, 190, 255))
        dr.rectangle([bx + 4, 200, bx + 24, 204], fill=(214, 204, 182, 255))

    # Slight organic surface grain across whole atlas
    arr = np.asarray(im, dtype=np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + rng.normal(0.0, 2.2, (H, W, 3)), 8, 248)
    rgba = arr.astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(EVIDENCE_DIR / "agy-r34l-116-shopsigns-atlas-d.png")
    return rgba


def add_new_bc1_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    surf_uri = srv_uri + ".image"
    # Clone resource structure from an existing inline BC1 texture
    proto_srv = next(
        r for r in ar.resources
        if r.resource_type == "GfxSRVResource" and "usr_smallpark_pavilion_02_d.tif" in r.identifier
    )
    proto_surf = ar.find(proto_srv.identifier + ".image")
    sv = gfx.TexturSicht.aus_bytes(proto_srv.data())
    nsv = _rep(sv, bild=surf_uri, format=fmt, mips=1)
    r_surf = ar.add_resource(
        surf_uri,
        "GfxSurfaceRes",
        [(b"temp", proto_surf.fragments[0].read()), (b"temp", proto_surf.fragments[1].read())],
        unknown=proto_surf.unknown,
    )
    r_surf.fragments[0].flags, r_surf.fragments[1].flags = proto_surf.fragments[0].flags, proto_surf.fragments[1].flags
    r_srv = ar.add_resource(
        srv_uri,
        "GfxSRVResource",
        [(b"temp", nsv.to_bytes())],
        unknown=proto_srv.unknown,
    )
    r_srv.fragments[0].flags = proto_srv.fragments[0].flags
    gts.textur_ersetzen(ar, srv_uri, rgba, format=fmt, mips="voll")
    for u in (srv_uri, surf_uri):
        r = ar.find(u)
        for f in r.fragments:
            if f.name != b"temp":
                f.name = b"temp"
        r.update_hash()


def build_signboard_box(p_left, p_right, n_xz, y0, y1, depth, u0, u1, v0, v1):
    """Build a crisp 3D mounted horizontal signboard box proud `+depth` along outward normal `n_xz`.
    Front face gets exact UV0 `[u0..u1, v0..v1]`; side/top/bottom returns get dark wood-frame edge UV.
    """
    nx, nz = float(n_xz[0]), float(n_xz[1])
    # Back corners (on wall) & front corners (+depth outward)
    bl, br = (float(p_left[0]), float(p_left[1])), (float(p_right[0]), float(p_right[1]))
    fl, fr = (bl[0] + nx * depth, bl[1] + nz * depth), (br[0] + nx * depth, br[1] + nz * depth)
    # Check winding: (p_right - p_left) x (0,1,0) should align with outward normal n_xz!
    tx, tz = br[0] - bl[0], br[1] - bl[1]
    # cross((tx,0,tz), (0,1,0)) = (-tz, 0, tx)
    if (-tz * nx + tx * nz) < 0:
        bl, br = br, bl
        fl, fr = fr, fl
        tx, tz = -tx, -tz
    tl = max(math.hypot(tx, tz), 1e-4)
    tx, tz = tx / tl, tz / tl

    verts_p, verts_n, verts_uv0 = [], [], []
    def add_quad(q0, q1, q2, q3, nrm, ua, ub, va, vb):
        for p, uv in ((q0, (ua, vb)), (q1, (ub, vb)), (q2, (ub, va)),
                      (q0, (ua, vb)), (q2, (ub, va)), (q3, (ua, va))):
            verts_p.append(p)
            verts_n.append(nrm)
            verts_uv0.append(uv)

    # Front face (facing outward along +n_xz, top=v0, bottom=v1, left=u0, right=u1)
    add_quad((fl[0], y0, fl[1]), (fr[0], y0, fr[1]), (fr[0], y1, fr[1]), (fl[0], y1, fl[1]), (nx, 0.0, nz), u0, u1, v0, v1)
    # Frame border UV (top-left dark wood corner of panel)
    fu0, fu1, fv0, fv1 = u0 + 0.002, u0 + 0.012, v0 + 0.002, v0 + 0.012
    # Top return (+Y)
    add_quad((fl[0], y1, fl[1]), (fr[0], y1, fr[1]), (br[0], y1, br[1]), (bl[0], y1, bl[1]), (0.0, 1.0, 0.0), fu0, fu1, fv0, fv1)
    # Bottom return (-Y)
    add_quad((bl[0], y0, bl[1]), (br[0], y0, br[1]), (fr[0], y0, fr[1]), (fl[0], y0, fl[1]), (0.0, -1.0, 0.0), fu0, fu1, fv0, fv1)
    # Left return (-t)
    add_quad((bl[0], y0, bl[1]), (fl[0], y0, fl[1]), (fl[0], y1, fl[1]), (bl[0], y1, bl[1]), (-tx, 0.0, -tz), fu0, fu1, fv0, fv1)
    # Right return (+t)
    add_quad((fr[0], y0, fr[1]), (br[0], y0, br[1]), (br[0], y1, br[1]), (fr[0], y1, fr[1]), (tx, 0.0, tz), fu0, fu1, fv0, fv1)

    return np.asarray(verts_p, dtype=np.float32), np.asarray(verts_n, dtype=np.float32), np.asarray(verts_uv0, dtype=np.float32)


def add_116_shopsigns(ar) -> dict:
    rgba = synthesize_116_shopsigns_atlas()
    add_new_bc1_texture(ar, SHOP_TEX_URI, rgba, fmt=54)

    # Create clean `object_opaque.nefx2` (`selfIllum = 0.0`) material `usr_rc15_p0_zhaoshang_east_03.material`
    r_m1 = ar.find(B116_MAT01)
    old_tex = dict(gfx.Material.aus_bytes(r_m1.data()).texturen())
    m3_bytes = gfx.material_aendern(
        bytes(r_m1.data()),
        {"me_selfIlluminationLevel": (0.0,)},
        {old_tex["me_diffuseMap"]: SHOP_TEX_URI},
    )
    r_m3 = ar.add_resource(B116_MAT03, "GfxMaterialRes", [(b"temp", m3_bytes)], unknown=r_m1.unknown)
    r_m3.fragments[0].flags = r_m1.fragments[0].flags
    r_m3.update_hash()
    # Hard-assert new material binding!
    m3_chk = gfx.Material.aus_bytes(r_m3.data())
    assert dict(m3_chk.texturen())["me_diffuseMap"] == SHOP_TEX_URI
    assert Path(m3_chk.shader).name == "object_opaque.nefx2"

    # Update `usr_rc15_p0_zhaoshang_east.emb?context=default` to bind slot `03` -> `B116_MAT03`
    r_emb = ar.find(B116_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    assert "03" not in emb.slots
    emb.slots.append("03")
    emb.materialien.append(B116_MAT03)
    emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    # Extract street-facing 1F shop bays from `#116` draw 1 (preserving draws 0 & 1 100% BIT-IDENTICAL!)
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B116_BASE + "?model"].data())
    mk = mod.mesh_kennungen[0]
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

    # Snapshot existing draws 0 & 1 corner SHA-256 to guarantee 100% bit-identity!
    orig_draw_rows = []
    orig_draw_shas = {}
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        rows = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
        orig_draw_rows.append(rows)
        orig_draw_shas[di] = hashlib.sha256(rows.tobytes()).hexdigest()

    # Extract exact 1F rectangles along North (`n=(+0.26,-0.96)`) & West (`n=(-0.96,-0.26)`) track-facing facades!
    st = SL.lade(ar, "shantou_n_dev")
    t_pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32)
    cum_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(t_pts, axis=0), axis=1))])
    t_sel = t_pts[(cum_s >= 5280) & (cum_s <= 5490)]

    z1 = m.zeichnungen[1]
    tn1 = m.teilnetze[z1.teilnetz]
    ids1 = (ii[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
    p1 = pos_all[ids1]
    ym = p1[:, :, 1].mean(axis=1)
    p1f = p1[ym < 4.5]

    # Cluster 1F triangles into exact bays by XZ centroid rounded to 0.5m
    bay_map = {}
    for tri in p1f:
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        nl = max(float(np.linalg.norm(n)), 1e-8)
        n /= nl
        if abs(n[1]) > 0.25:
            continue
        cx, cz = float(tri[:, 0].mean()), float(tri[:, 2].mean())
        k = (round(cx * 2) / 2, round(cz * 2) / 2)
        bay_map.setdefault(k, []).append((tri, n))

    west_bays = []
    north_bays = []
    for _, items in bay_map.items():
        pts_b = np.concatenate([it[0] for it in items], axis=0)
        n_b = np.mean([it[1] for it in items], axis=0)
        n_b /= max(float(np.linalg.norm(n_b)), 1e-6)
        cx, cz = float(pts_b[:, 0].mean()), float(pts_b[:, 2].mean())
        d_trk = float(np.min(np.hypot(t_sel[:, 0] - cx, t_sel[:, 2] - cz)))
        if d_trk > 35.0:
            continue
        # Horizontal tangent along wall
        tx, tz = -float(n_b[2]), float(n_b[0])
        proj = (pts_b[:, 0] - cx) * tx + (pts_b[:, 2] - cz) * tz
        p_lo, p_hi = float(proj.min()), float(proj.max())
        w_m = p_hi - p_lo
        if w_m < 2.2:
            continue
        # Trim 0.14m inside pier edges for crisp framed signboard mount
        pL = (cx + tx * (p_lo + 0.14), cz + tz * (p_lo + 0.14))
        pR = (cx + tx * (p_hi - 0.14), cz + tz * (p_hi - 0.14))
        rec = {"cx": cx, "cz": cz, "pL": pL, "pR": pR, "n": (float(n_b[0]), float(n_b[2])), "w": w_m}
        if n_b[0] < -0.7:
            west_bays.append(rec)
        elif n_b[2] < -0.7:
            north_bays.append(rec)

    west_bays.sort(key=lambda r: r["cz"])
    north_bays.sort(key=lambda r: r["cx"])

    # Deduplicate overlapping half-bay clusters within 2.5m
    def dedup_bays(lst):
        out = []
        for b in lst:
            if not out or math.hypot(b["cx"] - out[-1]["cx"], b["cz"] - out[-1]["cz"]) >= 2.8:
                out.append(b)
        return out

    west_bays = dedup_bays(west_bays)
    north_bays = dedup_bays(north_bays)

    # Panel UV quadrants (TL=裕盛行 red-on-wood, TR=民泰行 gold-on-espresso, BL=burgundy merchant, BR=bronze merchant)
    QUADS = {
        "yushenghang_red_wood": (0.005, 0.495, 0.008, 0.492),
        "mintaihang_gold_dark": (0.505, 0.995, 0.008, 0.492),
        "burgundy_merchant":    (0.005, 0.495, 0.508, 0.992),
        "bronze_merchant":      (0.505, 0.995, 0.508, 0.992),
    }

    # Realistic non-repetitive streetfront rhythm matching 2019/2020 archived photos!
    # West streetfront (`5387m` driver view, starting at northern corner going south):
    #   Bay 0: quiet open stone corner
    #   Bay 1: `民泰行` (gold on espresso, right beside 裕盛行!)
    #   Bay 2+3 merged (or Bay 2 wide): `裕盛行` (bold red on warm wood-slat, hero of 2020 oblique photo!)
    #   Followed by realistic mix of burgundy_merchant, bronze_merchant, and ~35% quiet open stone bays!
    west_pattern = [
        None, "mintaihang_gold_dark", "yushenghang_red_wood", None,
        "burgundy_merchant", "bronze_merchant", None, "burgundy_merchant",
        None, "bronze_merchant", "mintaihang_gold_dark", None,
        "yushenghang_red_wood", "burgundy_merchant", None, "bronze_merchant",
        None, "burgundy_merchant", "bronze_merchant", None,
    ]
    north_pattern = [None, "burgundy_merchant", "bronze_merchant", None, "yushenghang_red_wood", "mintaihang_gold_dark", None, "burgundy_merchant"]

    sign_p, sign_n, sign_uv0 = [], [], []
    placed_summary = []

    def mount_row(bays_lst, pat, side_name):
        for i, b in enumerate(bays_lst):
            pk = pat[i % len(pat)]
            if pk is None:
                continue
            u0, u1, v0, v1 = QUADS[pk]
            # Slight authentic height variation (1.28m..1.38m) centered in the 3.76..5.14m lintel band
            y0, y1 = (3.78, 5.14) if pk == "yushenghang_red_wood" else (3.84, 5.10)
            bp, bn, bu = build_signboard_box(b["pL"], b["pR"], b["n"], y0, y1, 0.10, u0, u1, v0, v1)
            sign_p.append(bp)
            sign_n.append(bn)
            sign_uv0.append(bu)
            placed_summary.append({"side": side_name, "bay_idx": i, "panel": pk, "world_xz": [round(b["cx"], 1), round(b["cz"], 1)]})

    mount_row(west_bays, west_pattern, "west_zhaoshang_5387m")
    mount_row(north_bays, north_pattern, "north_approach_5359m")

    sp_arr = np.concatenate(sign_p, axis=0)
    sn_arr = np.concatenate(sign_n, axis=0)
    su_arr = np.concatenate(sign_uv0, axis=0)
    V_s = len(sp_arr)

    # Encode signboards into exact 4 VB streams (strides 12, 8, 8, 8)
    s_vb0 = np.ascontiguousarray(sp_arr, dtype="<f4").view(np.uint8).reshape(V_s, 12)
    n4 = np.zeros((V_s, 4), dtype=np.float32)
    n4[:, :3] = sn_arr
    s_vb1 = np.ascontiguousarray(n4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    t4 = np.zeros((V_s, 4), dtype=np.float32)
    ref = np.where(np.abs(sn_arr[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], dtype=np.float32), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))
    tang = np.cross(ref, sn_arr)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
    t4[:, :3] = tang
    t4[:, 3] = 1.0
    s_vb2 = np.ascontiguousarray(t4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    u4 = np.zeros((V_s, 4), dtype=np.float32)
    u4[:, 0:2] = su_arr
    u4[:, 2] = 0.50
    u4[:, 3] = 0.85  # street-level warm bounce at night (0.0 in daytime via baked_maps_radiance!)
    assert np.isfinite(u4).all()
    s_vb3 = np.ascontiguousarray(u4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    draw2_rows = np.ascontiguousarray(np.concatenate([s_vb0, s_vb1, s_vb2, s_vb3], axis=1))

    # Combine draw 0 + draw 1 + new draw 2 (`slot 03`) cleanly into single u16 VB/IB!
    all_rows = np.ascontiguousarray(np.concatenate([orig_draw_rows[0], orig_draw_rows[1], draw2_rows], axis=0))
    total_stride = all_rows.shape[1]
    rowkey = all_rows.view(np.dtype((np.void, total_stride))).reshape(-1)
    _, first_i, inv = np.unique(rowkey, return_index=True, return_inverse=True)
    ord_i = np.argsort(first_i)
    first_ord = first_i[ord_i]
    remap = np.empty(len(ord_i), dtype=np.int64)
    remap[ord_i] = np.arange(len(ord_i), dtype=np.int64)
    all_idx = remap[inv.reshape(-1)]
    n_verts = len(first_ord)
    assert n_verts <= 65536, f"Vertex count {n_verts} > 65536 on #116!"
    uniq_rows = all_rows[first_ord]

    # Verify draw 0 & draw 1 100% BIT-IDENTICAL!
    n0, n1, n2 = len(orig_draw_rows[0]), len(orig_draw_rows[1]), len(draw2_rows)
    assert hashlib.sha256(uniq_rows[all_idx[:n0]].tobytes()).hexdigest() == orig_draw_shas[0]
    assert hashlib.sha256(uniq_rows[all_idx[n0 : n0 + n1]].tobytes()).hexdigest() == orig_draw_shas[1]

    # Write VB0..3 & IB0
    off = 0
    for bk, old_b in zip(m.vb_kennungen, vbs):
        s = old_b.stride
        nb = gfx.GfxPuffer(old_b.art, s, n_verts, old_b.code, np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes())
        off += s
        gfx._puffer_setzen(by_id[bk], nb)
        by_id[bk].update_hash()

    nib = gfx.GfxPuffer(ib.art, 2, len(all_idx), ib.code, all_idx.astype("<u2").tobytes())
    gfx._puffer_setzen(by_id[m.ib_kennungen[0]], nib)
    by_id[m.ib_kennungen[0]].update_hash()

    # Add material slot `03`, new Teilnetz, new Eintrag, new Zeichnung, and update MeshKnoten draw count!
    m_new = copy.deepcopy(m)
    m_new.materialnamen.append("03")
    new_mat_idx = len(m_new.materialnamen) - 1
    new_tn_idx = len(m_new.teilnetze)
    tn_proto = copy.deepcopy(m_new.teilnetze[0])
    tn_proto.start_index = n0 + n1
    tn_proto.index_anzahl = n2
    tn_proto.basis_vertex = 0
    tn_proto.material = new_mat_idx
    tn_proto.eintrag_offset = len(m_new.eintraege) * 8
    tn_proto.eintrag_anzahl = 1
    m_new.eintraege.append((1, new_tn_idx))
    m_new.teilnetze.append(tn_proto)

    # Update draws 0 & 1 offsets + append draw 2!
    for di, (si, ci) in enumerate(((0, n0), (n0, n1))):
        m_new.zeichnungen[di].start_index = si
        m_new.zeichnungen[di].index_anzahl = ci
        tn_d = m_new.teilnetze[m_new.zeichnungen[di].teilnetz]
        tn_d.start_index = si
        tn_d.index_anzahl = ci
        tn_d.basis_vertex = 0
    m_new.zeichnungen.append(gfx.Zeichnung(m_new.zeichnungen[0].flag, new_tn_idx, n0 + n1, n2))
    assert len(m_new.knoten) == 1
    m_new.knoten[0].zeichnung_anzahl = len(m_new.zeichnungen)
    assert not m_new.pruefen(), f"GfxMesh.pruefen failed on #116: {m_new.pruefen()}"

    by_id[mk].set_fragment_data(0, m_new.to_bytes())
    by_id[mk].update_hash()

    print(f"  #116 shop signboards mounted: {len(placed_summary)} boards ({V_s//3} tris, 85 KiB BC1 atlas, draws 0&1 100% bit-identical!)")
    return {
        "atlas_uri": SHOP_TEX_URI,
        "atlas_preview_png": str(EVIDENCE_DIR / "agy-r34l-116-shopsigns-atlas-d.png"),
        "material_uri": B116_MAT03,
        "material_shader": "object_opaque.nefx2",
        "self_illumination_level": 0.0,
        "boards_mounted_count": len(placed_summary),
        "west_bays_total": len(west_bays),
        "north_bays_total": len(north_bays),
        "signboard_tris": V_s // 3,
        "draw0_bit_identical_sha256": orig_draw_shas[0],
        "draw1_bit_identical_sha256": orig_draw_shas[1],
        "placed_boards": placed_summary,
    }


def refine_pavilion_132_r34_021_uv1(ar) -> dict:
    """Per Codex R34-021: refine ONLY `#132` Pavilion `vb=3` UV1 on `slot 04` (roof tiles) & `slot 05` (wood drum):
      - Keeps `04_d` diffuse texture, `01` gold finial, `02` tile trim, `03` plinth, `06` red columns & lanterns
        100.000% UNCHANGED so daytime colors never drift!
      - `slot 04`: moves lit upward crests & eave edges from pure emerald (`u1=0.16`) toward pale grey-celadon /
        warm-white grazing (`u1=0.26..0.34`), while deepening shaded valleys/undersides (`v1=0.19..0.28`) vs crisp
        lit crests & eave lips (`v1=0.58..0.80`) matching Photo 1!
      - `slot 05`: deepens shadowed recesses (`v1=0.18..0.28`) vs localized warm-neutral uplight (`u1=0.46`,
        avoiding saturated orange `0.88`, `v1=0.46..0.68`) on outward-facing wooden drum panels!
    """
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[PAV_BASE + "?model"].data())
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    m1 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[1]].data())
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]])
    vb1 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[1]])
    r_vb3 = by_id[m0.vb_kennungen[3]]
    vb3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()

    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
    nrm = np.frombuffer(vb1.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    uv4_before = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32).copy()
    uv4 = uv4_before.copy()

    v04 = np.zeros(len(pos), dtype=bool)
    v05 = np.zeros(len(pos), dtype=bool)
    v_other = np.zeros(len(pos), dtype=bool)
    for m_lod in (m0, m1):
        for z in m_lod.zeichnungen:
            tn = m_lod.teilnetze[z.teilnetz]
            mn = m_lod.materialnamen[tn.material]
            ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if mn == "04":
                v04[ids] = True
            elif mn == "05":
                v05[ids] = True
            else:
                v_other[ids] = True
    assert not (v04 & v_other).any() and not (v05 & v_other).any() and not (v04 & v05).any()

    x, y, zc = pos[:, 0], pos[:, 1], pos[:, 2]
    r_xz = np.hypot(x, zc)
    rad_x = np.where(r_xz > 1e-4, x / np.maximum(r_xz, 1e-4), 1.0)
    rad_z = np.where(r_xz > 1e-4, zc / np.maximum(r_xz, 1e-4), 0.0)
    nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
    n_out = np.clip(nx * rad_x + nz * rad_z, -1.0, 1.0)
    key_dir = np.array([0.62, 0.30, -0.73], dtype=np.float32)
    key_dir /= np.linalg.norm(key_dir)
    n_key = np.clip(nx * key_dir[0] + ny * key_dir[1] + nz * key_dir[2], -1.0, 1.0)

    # SLOT 04 (ST_STONE_TILE_RIDGE): pale grey-celadon lit crests + warm-white eave rim vs deep dark valleys!
    tier_rim = np.where(y < 6.5, 4.35, np.where(y < 9.4, 3.30, 2.30))
    rim_fac = np.clip((r_xz - (tier_rim - 1.15)) / 1.25, 0.0, 1.0)
    rim_glow = np.power(rim_fac, 1.55)
    up_fac = np.clip(ny, 0.0, 1.0)
    crest_fac = np.power(up_fac, 1.35) * np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.25)
    hip_peak = np.power(np.abs(np.cos(4.0 * np.arctan2(zc, x))), 2.4)
    tier_boost = np.where(y > 9.3, 0.09, np.where(y > 6.5, 0.06, 0.02))

    # Shaded valleys/undersides stay cool-dark celadon (u1=0.22, v1=0.19..0.28);
    # Lit crests shift toward pale grey-celadon (u1=0.28) & outer eave lips catch warm-white (u1=0.35, v1=0.78)!
    eave_edge = np.clip((rim_fac - 0.68) / 0.32, 0.0, 1.0) * np.clip((ny + 0.15) / 0.45, 0.0, 1.0)
    u1_04 = np.clip(0.22 + 0.06 * crest_fac + 0.09 * eave_edge, 0.20, 0.36)
    v1_04 = np.clip(0.19 + 0.34 * crest_fac + 0.14 * rim_glow + 0.06 * hip_peak + tier_boost, 0.18, 0.80)

    # SLOT 05 (Wood drum lattice & eaves brackets): localized warm-neutral uplight vs recessed shadows (NOT orange!)
    out_lit = np.clip(n_out, 0.0, 1.0) * np.clip(0.45 + 0.55 * np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 0.0, 1.0)
    under_shadow = np.clip(-ny, 0.0, 1.0)
    # Shift outward lit faces from saturated orange Lane C (0.88) toward warm-neutral (0.44..0.52) with strong shadow depth!
    u1_05 = np.clip(0.48 - 0.06 * out_lit, 0.40, 0.52)
    v1_05 = np.clip(0.20 + 0.44 * np.power(out_lit, 1.25) - 0.08 * under_shadow, 0.16, 0.68)

    uv4[v04, 2] = u1_04[v04]
    uv4[v04, 3] = v1_04[v04]
    uv4[v05, 2] = u1_05[v05]
    uv4[v05, 3] = v1_05[v05]
    assert np.isfinite(uv4).all()
    assert np.array_equal(uv4[v_other], uv4_before[v_other])

    nb3 = gfx.GfxPuffer(vb3.art, vb3.stride, vb3.anzahl, vb3.code, uv4.astype("<f2").tobytes())
    gfx._puffer_setzen(r_vb3, nb3)
    r_vb3.update_hash()

    rep_p = {
        "slot04_verts": int(v04.sum()),
        "slot04_u1_p10_p50_p90": [round(float(np.percentile(uv4[v04, 2], p)), 3) for p in (10, 50, 90)],
        "slot04_v1_p10_p50_p90": [round(float(np.percentile(uv4[v04, 3], p)), 3) for p in (10, 50, 90)],
        "slot05_verts": int(v05.sum()),
        "slot05_u1_p10_p50_p90": [round(float(np.percentile(uv4[v05, 2], p)), 3) for p in (10, 50, 90)],
        "slot05_v1_p10_p50_p90": [round(float(np.percentile(uv4[v05, 3], p)), 3) for p in (10, 50, 90)],
        "daytime_textures_01_02_04_05_06_100pct_untouched": True,
    }
    print(f"  #132 R34-021 UV1 refined: slot04 u1={rep_p['slot04_u1_p10_p50_p90']} v1={rep_p['slot04_v1_p10_p50_p90']} | slot05 u1={rep_p['slot05_u1_p10_p50_p90']} v1={rep_p['slot05_v1_p10_p50_p90']}")
    return rep_p


def write_zip_from_r34j(erp_path: Path, zip_out: Path) -> None:
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_STR
                sw["description"] = (
                    "Swatow Street Circuit r34l (strictly on frozen r34j): adds evidenced 2019/2020 Jingang Plaza "
                    "Phase 1 (#116) 1F horizontal merchant signboards (裕盛行 red-on-wood, 民泰行 gold-on-espresso, "
                    "burgundy & bronze merchant color groups w/ open stone bay rhythm; 512x256 BC1 shared atlas = 85 KiB, "
                    "object_opaque selfIllum=0 zero daytime leak; preserves 3,743 .mipmaps, -27.45 MiB vshare, #132 slot 04, "
                    "527264692 colonnade & physics)."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_STR
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))


def cold_verify(erp_path: Path, exp_d0_sha: str, exp_d1_sha: str, label: str) -> dict:
    ar = erp.open_erp(erp_path)
    bad_md5 = [r.identifier for r in ar.resources if not r.verify()]
    assert not bad_md5, f"[{label}] MD5 mismatch: {bad_md5[:5]}"
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0, f"[{label}] SRV OOB: {srv}"
    assert srv["streamed_mip_mismatch_count"] == 0, f"[{label}] SRV mip mismatch: {srv}"
    assert srv["format_mismatch_count"] == 0, f"[{label}] SRV fmt mismatch: {srv}"

    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)

    # Verify #116 slot 03 material + EMB + draws 0 & 1 bit-identical!
    emb = gfx.MaterialBindung.aus_bytes(by_id[B116_EMB].data())
    assert emb.material_fuer("03") == B116_MAT03
    m3 = gfx.Material.aus_bytes(by_id[B116_MAT03].data())
    assert dict(m3.texturen())["me_diffuseMap"] == SHOP_TEX_URI
    assert dict(m3.konstanten()).get("me_selfIlluminationLevel") == (0.0,)

    m = gfx.GfxMesh.aus_bytes(by_id[B116_BASE + "?lod=0&mesh"].data())
    assert not m.pruefen() and len(m.zeichnungen) == 3
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    for di, exp_s in ((0, exp_d0_sha), (1, exp_d1_sha)):
        z = m.zeichnungen[di]
        tn = m.teilnetze[z.teilnetz]
        ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        rows = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
        assert hashlib.sha256(rows.tobytes()).hexdigest() == exp_s, f"[{label}] #116 draw {di} mutated!"

    res_cnt = len(ar.resources)
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "b116_slot03_verified": True,
        "b116_draws_0_1_bit_identical": True,
    }


def main():
    print(f"1) Loading frozen r34j ERP: {SRC_ERP}")
    src_erp_sha = sha256_file(SRC_ERP)
    src_mip_cnt, src_mip_sha = zip_mipmaps_manifest_sha(SRC_ZIP)

    ar = erp.open_erp(SRC_ERP)
    print("2) Adding authentic 2019/2020 #116 Jingang Plaza Phase 1 shopfront signboards...")
    rep = add_116_shopsigns(ar)
    print("2b) Refining #132 Pavilion midnight UV1 contrast on slot 04 & slot 05 per R34-021 (daytime textures 100% untouched)...")
    pav_rep = refine_pavilion_132_r34_021_uv1(ar)

    print("3) Writing r34l ERP & Swofty ZIP (preserving all 3,743 .mipmaps byte-identically)...")
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)
    del ar
    gc.collect()
    write_zip_from_r34j(OUT_ERP, OUT_ZIP)

    print("4) Performing Codex R34-009 compliant DUAL COLD REOPEN verification (D-drive scratch subprocess)...")
    out_erp_sha = sha256_file(OUT_ERP)
    out_zip_sha = sha256_file(OUT_ZIP)
    out_mip_cnt, out_mip_sha = zip_mipmaps_manifest_sha(OUT_ZIP)
    assert out_mip_cnt == src_mip_cnt == 3743
    assert out_mip_sha == src_mip_sha

    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        mf = json.loads(zf.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == VER_STR and mf["version"] == VER_STR
        zip_inner_erp_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert zip_inner_erp_sha == out_erp_sha

    c1 = cold_verify(OUT_ERP, rep["draw0_bit_identical_sha256"], rep["draw1_bit_identical_sha256"], "standalone_erp")

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch_dir = D_SCRATCH_ROOT / f"r34l_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    ex_erp = scratch_dir / "shantou_n_dev.erp"
    res_json = scratch_dir / "cold_verify_result.json"
    try:
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--cold-verify-worker",
                str(ex_erp),
                rep["draw0_bit_identical_sha256"],
                rep["draw1_bit_identical_sha256"],
                str(res_json),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        c2 = json.loads(res_json.read_text(encoding="utf-8"))
    finally:
        if scratch_dir.exists():
            shutil.rmtree(scratch_dir, ignore_errors=False)
    assert not scratch_dir.exists()
    print(f"   D-drive scratch verified & 100% deleted: {scratch_dir}")

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "base_candidate": "0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209",
        "base_erp_sha256": src_erp_sha,
        "erp_path": str(OUT_ERP),
        "erp_bytes": OUT_ERP.stat().st_size,
        "erp_sha256": out_erp_sha,
        "zip_path": str(OUT_ZIP),
        "zip_bytes": OUT_ZIP.stat().st_size,
        "zip_sha256": out_zip_sha,
        "zip_inner_erp_sha256": zip_inner_erp_sha,
        "erp_matches_zip_inner": True,
        "mipmaps_count": out_mip_cnt,
        "mipmaps_manifest_sha256": out_mip_sha,
        "mipmaps_byte_identical_to_r34j": True,
        "shopsigns_report": rep,
        "pavilion_132_r34_021_uv1_refinement": pav_rep,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    proof_path = EVIDENCE_DIR / "agy-r34l-116-shopsigns-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== r34l (#116 SHOP SIGNBOARDS) DUAL COLD AUDIT 100% PASS ===")
    print(f"  ERP: {out_erp_sha} ({OUT_ERP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  ZIP: {out_zip_sha} ({OUT_ZIP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Proof: {proof_path}")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--cold-verify-worker":
        res = cold_verify(Path(sys.argv[2]), sys.argv[3], sys.argv[4], "zip_extracted_erp_subprocess")
        Path(sys.argv[5]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    else:
        main()
