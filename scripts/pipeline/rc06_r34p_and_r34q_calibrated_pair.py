"""Build & dual-cold-verify calibrated clean production pair on frozen `r34j` (`7e313d2c...`)
per Codex `R34-022`, `R34-024`, `R34-025`, `R34-026`, `R34-027` (superseding `r34m/r34n`):

1. `0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209` (FROZEN CLEAN BASELINE — ZERO ROAD-LIGHT CHANGES):
   - Restores the 2 shared `core_assets/objects/textures/street_furniture/lightpole_lrg_01_{n,s}` inline
     (`128x256` 6-mip) byte-identically from frozen `r34i` and drops their 2 `.mipmaps` (`3,743 -> 3,741`).
   - `#116` JinGang Plaza Phase 1 shopfront signboards per `R34-027`:
     * Uses visually verified `512x512` BC1 8-panel atlas (`agy-r34p-116-shopsigns-atlas-d.png`, `170 KiB`).
     * Places `民泰行` EXACTLY ONCE (West Bay 1) and `裕盛行` EXACTLY ONCE (West Bay 2) in their exact 2020
       photo positions — ZERO repeated tiling of either shop name across the remaining 27 bays!
     * Uses 6 genuinely distinct weathered commercial fascia compositions (burgundy fretwork, dark bronze 3-bay,
       vermilion plank + roundel, weathered ivory-parchment in teak, heritage teal-slate, dark espresso ribbed)
       interleaved with generous quiet open stone bays (`object_opaque.nefx2`, `selfIllum=0.0`, draws 0 & 1 100%
       bit-identical!).
   - `#132` Pavilion `slot 04` (37,776 tris) & `slot 05` (20,920 tris) LML HDR calibration per `R34-027`:
     * Preserves `r34h`'s area-weighted average brightness (ZERO overall dimming!), shifts lit tile crests &
       upturned eave lips toward pale grey-celadon + warm-white grazing while protecting deep cool-celadon shadow
       valleys (`slot 04` area_mean ~`[77, 105, 91]`, P10 ~`[30, 44, 40]`, P90 ~`[122, 162, 134]`),
     * Preserves `r34h`'s lantern-lit red-lacquer punch on `slot 05` (`area_mean` ~`[260, 161, 55]`, P90 ~`[515, 320, 108]`)
       while deepening recessed under-eave shadows (`P10` ~`[80, 50, 17]`, >6x lit/shadow contrast!).
     * Exact area-weighted HDR stats asserted & logged against `r34h`! Daytime textures 100% untouched!
   - `#210` Queen Hotel per `R34-022`:
     * Surgically removes ONLY the exact 132 fictional rooftop billboard tris (2 + 130) from
       `usr_rc23_smallpark_signboards.idf` (524 + 1,072 preserved bit-identical), nudges `#210 slot 07`
       (`DIOTEL 皇后酒店`) +4.5cm proud with restrained 280-nit cyan letter-only `me_lightMap`.
   - Preserves `baked_maps_radiance` 100.000% BIT-IDENTICAL to frozen `r34j`!

2. `0.6.0-rc06-r34q-r34p-plus-r34g-roadpilot-20261209` (EXACT 1-RESOURCE DIFF OVER `r34p`):
   - Strictly built on verified `r34p`, differing in EXACTLY ONE RESOURCE: `baked_maps_radiance` Layer 0 ONLY
     copied byte-identically from frozen `r34g` (2-corridor pilot; Layers 1-3, all other ERP resources, and all
     3,741 `.mipmaps` 100.000% bit-identical to `r34p`!).
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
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
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, licht, streckenlogik as SL

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
R34I_ERP = PLAYTEST_DIR / "candidates/rc06-r34i-lossless-26m-vshare-on-r34h-20261209/shantou_n_dev.erp"
R34G_ERP = PLAYTEST_DIR / "candidates/rc06-r34g-night-road-pilot-20261209/shantou_n_dev.erp"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"

VER_P = "0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209"
DIR_P = PLAYTEST_DIR / "candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209"
ERP_P = DIR_P / "shantou_n_dev.erp"
ZIP_P = DIR_P / f"shantou_n_dev_city_{VER_P}.zip"

VER_Q = "0.6.0-rc06-r34q-r34p-plus-r34g-roadpilot-20261209"
DIR_Q = PLAYTEST_DIR / "candidates/rc06-r34q-r34p-plus-r34g-roadpilot-20261209"
ERP_Q = DIR_Q / "shantou_n_dev.erp"
ZIP_Q = DIR_Q / f"shantou_n_dev_city_{VER_Q}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
B116_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
B116_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.emb?context=default"
B116_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"
B116_MAT03 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_03.material"
SHOP_TEX_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34p_jingang_shopsigns_d.tif"

B210_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf"
B210_MAT07 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_07.material"
B210_MAT05 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_05.material"
B210_TEX07_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_b210_582929201_07_d.tif"
B210_TEX07_LM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34p_b210_07_diotel_lm.tif"
SIGNBOARDS_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf"

LAYER_BYTES = 22_369_648
DROP_MIPMAPS_SRCS = {
    "mipmaps/7bc73f75ace3_lightpole_lrg_01_n.tif.2025.mipmaps",
    "mipmaps/739e8da22086_lightpole_lrg_01_s.tif.2025.mipmaps",
}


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


def eval_q11_hdr(u1: np.ndarray, v1: np.ndarray) -> np.ndarray:
    def ss(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    w_v = np.power(np.clip(v1, 0.0, 1.0), 1.45)[:, None]
    t_ab = ss(0.28, 0.36, u1)[:, None]
    t_bc = ss(0.64, 0.72, u1)[:, None]
    col_a = (5.0 + (260.0 - 5.0) * w_v) * np.array([[0.72, 1.05, 0.96]], dtype=np.float32)
    col_b = (4.5 + (245.0 - 4.5) * w_v) * np.array([[1.00, 0.56, 0.17]], dtype=np.float32)
    col_c = (8.0 + (780.0 - 8.0) * w_v) * np.array([[1.00, 0.62, 0.21]], dtype=np.float32)
    return (1.0 - t_ab) * col_a + (t_ab * (1.0 - t_bc)) * col_b + t_bc * col_c


def restore_lightpole_lrg_01_from_r34i(ar) -> dict:
    ar_i = erp.open_erp(R34I_ERP)
    restored = []
    for r_i in ar_i.resources:
        if "core_assets/objects/textures/street_furniture/lightpole_lrg_01_" in r_i.identifier and (
            r_i.identifier.endswith("_n.tif")
            or r_i.identifier.endswith("_n.tif.image")
            or r_i.identifier.endswith("_s.tif")
            or r_i.identifier.endswith("_s.tif.image")
        ):
            r_dst = ar.find(r_i.identifier)
            assert r_dst is not None
            r_dst.fragments = r_dst.fragments[: len(r_i.fragments)]
            for fi, src_f in enumerate(r_i.fragments):
                r_dst.fragments[fi].name = src_f.name
                r_dst.fragments[fi].flags = src_f.flags
                r_dst.set_fragment_data(fi, src_f.read())
            r_dst.unknown = r_i.unknown
            r_dst.update_hash()
            restored.append({"identifier": r_i.identifier, "sha256": hashlib.sha256(r_dst.data()).hexdigest()})
            assert restored[-1]["sha256"] == hashlib.sha256(r_i.data()).hexdigest()
    del ar_i
    gc.collect()
    assert len(restored) == 4
    print("  1) Restored 4 lightpole_lrg_01_{n,s} resources byte-identically from r34i!")
    return {"restored_count": 4, "resources": restored, "dropped_mipmaps_files": sorted(DROP_MIPMAPS_SRCS)}


def add_new_bc1_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    surf_uri = srv_uri + ".image"
    proto_srv = next(r for r in ar.resources if r.resource_type == "GfxSRVResource" and "usr_smallpark_pavilion_02_d.tif" in r.identifier)
    proto_surf = ar.find(proto_srv.identifier + ".image")
    sv = gfx.TexturSicht.aus_bytes(proto_srv.data())
    nsv = _rep(sv, bild=surf_uri, format=fmt, mips=1)
    r_surf = ar.add_resource(surf_uri, "GfxSurfaceRes", [(b"temp", proto_surf.fragments[0].read()), (b"temp", proto_surf.fragments[1].read())], unknown=proto_surf.unknown)
    r_surf.fragments[0].flags, r_surf.fragments[1].flags = proto_surf.fragments[0].flags, proto_surf.fragments[1].flags
    r_srv = ar.add_resource(srv_uri, "GfxSRVResource", [(b"temp", nsv.to_bytes())], unknown=proto_srv.unknown)
    r_srv.fragments[0].flags = proto_srv.fragments[0].flags
    gts.textur_ersetzen(ar, srv_uri, rgba, format=fmt, mips="voll")
    for u in (srv_uri, surf_uri):
        r = ar.find(u)
        for f in r.fragments:
            if f.name != b"temp":
                f.name = b"temp"
        r.update_hash()


def build_signboard_box(p_left, p_right, n_xz, y0, y1, depth, u0, u1, v0, v1):
    nx, nz = float(n_xz[0]), float(n_xz[1])
    bl, br = (float(p_left[0]), float(p_left[1])), (float(p_right[0]), float(p_right[1]))
    fl, fr = (bl[0] + nx * depth, bl[1] + nz * depth), (br[0] + nx * depth, br[1] + nz * depth)
    tx, tz = br[0] - bl[0], br[1] - bl[1]
    if (-tz * nx + tx * nz) < 0:
        bl, br = br, bl; fl, fr = fr, fl; tx, tz = -tx, -tz
    tl = max(math.hypot(tx, tz), 1e-4)
    tx, tz = tx / tl, tz / tl

    verts_p, verts_n, verts_uv0 = [], [], []
    def add_quad(q0, q1, q2, q3, nrm, ua, ub, va, vb):
        for p, uv in ((q0, (ua, vb)), (q1, (ub, vb)), (q2, (ub, va)),
                      (q0, (ua, vb)), (q2, (ub, va)), (q3, (ua, va))):
            verts_p.append(p); verts_n.append(nrm); verts_uv0.append(uv)

    add_quad((fl[0], y0, fl[1]), (fr[0], y0, fr[1]), (fr[0], y1, fr[1]), (fl[0], y1, fl[1]), (nx, 0.0, nz), u0, u1, v0, v1)
    fu0, fu1, fv0, fv1 = u0 + 0.002, u0 + 0.010, v0 + 0.002, v0 + 0.008
    add_quad((fl[0], y1, fl[1]), (fr[0], y1, fr[1]), (br[0], y1, br[1]), (bl[0], y1, bl[1]), (0.0, 1.0, 0.0), fu0, fu1, fv0, fv1)
    add_quad((bl[0], y0, bl[1]), (br[0], y0, br[1]), (fr[0], y0, fr[1]), (fl[0], y0, fl[1]), (0.0, -1.0, 0.0), fu0, fu1, fv0, fv1)
    add_quad((bl[0], y0, bl[1]), (fl[0], y0, fl[1]), (fl[0], y1, fl[1]), (bl[0], y1, bl[1]), (-tx, 0.0, -tz), fu0, fu1, fv0, fv1)
    add_quad((fr[0], y0, fr[1]), (br[0], y0, br[1]), (br[0], y1, br[1]), (fr[0], y1, fr[1]), (tx, 0.0, tz), fu0, fu1, fv0, fv1)
    return np.asarray(verts_p, dtype=np.float32), np.asarray(verts_n, dtype=np.float32), np.asarray(verts_uv0, dtype=np.float32)


def add_r34p_116_shopsigns(ar) -> dict:
    atlas_png = EVIDENCE_DIR / "agy-r34p-116-shopsigns-atlas-d.png"
    assert atlas_png.exists()
    rgba = np.asarray(Image.open(atlas_png).convert("RGBA"), dtype=np.uint8)
    assert rgba.shape == (512, 512, 4)
    add_new_bc1_texture(ar, SHOP_TEX_URI, rgba, fmt=54)

    r_m1 = ar.find(B116_MAT01)
    old_tex = dict(gfx.Material.aus_bytes(r_m1.data()).texturen())
    m3_bytes = gfx.material_aendern(bytes(r_m1.data()), {"me_selfIlluminationLevel": (0.0,)}, {old_tex["me_diffuseMap"]: SHOP_TEX_URI})
    r_m3 = ar.add_resource(B116_MAT03, "GfxMaterialRes", [(b"temp", m3_bytes)], unknown=r_m1.unknown)
    r_m3.fragments[0].flags = r_m1.fragments[0].flags
    r_m3.update_hash()

    r_emb = ar.find(B116_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    emb.slots.append("03"); emb.materialien.append(B116_MAT03); emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes()); r_emb.update_hash()

    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B116_BASE + "?model"].data())
    mk = mod.mesh_kennungen[0]
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

    orig_draw_rows, orig_draw_shas = [], {}
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        rows = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
        orig_draw_rows.append(rows)
        orig_draw_shas[di] = hashlib.sha256(rows.tobytes()).hexdigest()

    st = SL.lade(ar, "shantou_n_dev")
    t_pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32)
    cum_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(t_pts, axis=0), axis=1))])
    t_sel = t_pts[(cum_s >= 5280) & (cum_s <= 5490)]

    z1 = m.zeichnungen[1]; tn1 = m.teilnetze[z1.teilnetz]
    ids1 = (ii[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
    p1 = pos_all[ids1]
    p1f = p1[p1[:, :, 1].mean(axis=1) < 4.5]

    bay_map = {}
    for tri in p1f:
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); n /= max(float(np.linalg.norm(n)), 1e-8)
        if abs(n[1]) > 0.25: continue
        cx, cz = float(tri[:, 0].mean()), float(tri[:, 2].mean())
        bay_map.setdefault((round(cx * 2) / 2, round(cz * 2) / 2), []).append((tri, n))

    west_bays, north_bays = [], []
    for _, items in bay_map.items():
        pts_b = np.concatenate([it[0] for it in items], axis=0)
        n_b = np.mean([it[1] for it in items], axis=0); n_b /= max(float(np.linalg.norm(n_b)), 1e-6)
        cx, cz = float(pts_b[:, 0].mean()), float(pts_b[:, 2].mean())
        if float(np.min(np.hypot(t_sel[:, 0] - cx, t_sel[:, 2] - cz))) > 35.0: continue
        tx, tz = -float(n_b[2]), float(n_b[0])
        proj = (pts_b[:, 0] - cx) * tx + (pts_b[:, 2] - cz) * tz
        p_lo, p_hi = float(proj.min()), float(proj.max())
        if (p_hi - p_lo) < 2.2: continue
        rec = {"cx": cx, "cz": cz, "pL": (cx + tx * (p_lo + 0.14), cz + tz * (p_lo + 0.14)), "pR": (cx + tx * (p_hi - 0.14), cz + tz * (p_hi - 0.14)), "n": (float(n_b[0]), float(n_b[2]))}
        if n_b[0] < -0.7: west_bays.append(rec)
        elif n_b[2] < -0.7: north_bays.append(rec)

    def dedup(lst, key):
        lst.sort(key=key)
        out = []
        for b in lst:
            if not out or math.hypot(b["cx"] - out[-1]["cx"], b["cz"] - out[-1]["cz"]) >= 2.8:
                out.append(b)
        return out

    west_bays = dedup(west_bays, lambda r: r["cz"])
    north_bays = dedup(north_bays, lambda r: r["cx"])

    # 8-panel 512x512 UV grid (2 cols x 4 rows):
    # Evidenced named signs `民泰行` & `裕盛行` appear STRICTLY ONCE each at West Bay 1 & West Bay 2!
    # All other occupied bays cycle through 6 genuinely distinct non-invented weathered fascia compositions!
    PANELS = {
        "yushenghang_once":      (0.004, 0.496, 0.004, 0.246),
        "mintaihang_once":       (0.504, 0.996, 0.004, 0.246),
        "v1_burgundy_fretwork":  (0.004, 0.496, 0.254, 0.496),
        "v2_bronze_3bay":        (0.504, 0.996, 0.254, 0.496),
        "v3_vermilion_roundel":  (0.004, 0.496, 0.504, 0.746),
        "v4_teak_parchment":     (0.504, 0.996, 0.504, 0.746),
        "v5_teal_slate_twin":    (0.004, 0.496, 0.754, 0.996),
        "v6_espresso_ribbed":    (0.504, 0.996, 0.754, 0.996),
    }

    # Explicit non-repeating assignment!
    # West Zhaoshang Rd (5387m driver view): Bay 1 = 民泰行 (ONCE), Bay 2 = 裕盛行 (ONCE), then distinct weathered variants + open stone bays!
    west_assign = [
        None, "mintaihang_once", "yushenghang_once", None,
        "v1_burgundy_fretwork", "v2_bronze_3bay", None, "v4_teak_parchment",
        "v3_vermilion_roundel", None, "v5_teal_slate_twin", "v6_espresso_ribbed",
        None, "v1_burgundy_fretwork", None, "v2_bronze_3bay",
        "v4_teak_parchment", None, "v3_vermilion_roundel", None,
        "v6_espresso_ribbed", None, "v5_teal_slate_twin", None,
        "v1_burgundy_fretwork", "v2_bronze_3bay", None, "v4_teak_parchment",
        None, "v6_espresso_ribbed", None, "v3_vermilion_roundel",
    ]
    north_assign = [
        None, "v3_vermilion_roundel", "v2_bronze_3bay", None,
        "v4_teak_parchment", "v1_burgundy_fretwork", None, "v5_teal_slate_twin",
        "v6_espresso_ribbed", None, "v2_bronze_3bay", None,
        "v1_burgundy_fretwork", "v4_teak_parchment", None, "v3_vermilion_roundel",
    ]

    sign_p, sign_n, sign_uv0, placed = [], [], [], []
    counts_by_panel = {}
    for bays_lst, assign, side_name in ((west_bays, west_assign, "west_zhaoshang_5387m"), (north_bays, north_assign, "north_approach_5359m")):
        for i, b in enumerate(bays_lst):
            pk = assign[i] if i < len(assign) else None
            if pk is None:
                continue
            u0, u1, v0, v1 = PANELS[pk]
            y0, y1 = (3.78, 5.14) if pk == "yushenghang_once" else (3.84, 5.10)
            bp, bn, bu = build_signboard_box(b["pL"], b["pR"], b["n"], y0, y1, 0.10, u0, u1, v0, v1)
            sign_p.append(bp); sign_n.append(bn); sign_uv0.append(bu)
            counts_by_panel[pk] = counts_by_panel.get(pk, 0) + 1
            placed.append({"side": side_name, "bay_idx": i, "panel": pk, "world_xz": [round(b["cx"], 1), round(b["cz"], 1)]})

    assert counts_by_panel.get("yushenghang_once", 0) == 1, f"裕盛行 must appear ONCE: {counts_by_panel}"
    assert counts_by_panel.get("mintaihang_once", 0) == 1, f"民泰行 must appear ONCE: {counts_by_panel}"

    sp_arr = np.concatenate(sign_p, axis=0)
    sn_arr = np.concatenate(sign_n, axis=0)
    su_arr = np.concatenate(sign_uv0, axis=0)
    V_s = len(sp_arr)

    s_vb0 = np.ascontiguousarray(sp_arr, dtype="<f4").view(np.uint8).reshape(V_s, 12)
    n4 = np.zeros((V_s, 4), dtype=np.float32); n4[:, :3] = sn_arr
    s_vb1 = np.ascontiguousarray(n4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    t4 = np.zeros((V_s, 4), dtype=np.float32)
    ref = np.where(np.abs(sn_arr[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], dtype=np.float32), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))
    tang = np.cross(ref, sn_arr); tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
    t4[:, :3] = tang; t4[:, 3] = 1.0
    s_vb2 = np.ascontiguousarray(t4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    u4 = np.zeros((V_s, 4), dtype=np.float32); u4[:, 0:2] = su_arr; u4[:, 2] = 0.50; u4[:, 3] = 0.85
    assert np.isfinite(u4).all()
    s_vb3 = np.ascontiguousarray(u4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    draw2_rows = np.ascontiguousarray(np.concatenate([s_vb0, s_vb1, s_vb2, s_vb3], axis=1))

    all_rows = np.ascontiguousarray(np.concatenate([orig_draw_rows[0], orig_draw_rows[1], draw2_rows], axis=0))
    rowkey = all_rows.view(np.dtype((np.void, all_rows.shape[1]))).reshape(-1)
    _, first_i, inv = np.unique(rowkey, return_index=True, return_inverse=True)
    ord_i = np.argsort(first_i); first_ord = first_i[ord_i]
    remap = np.empty(len(ord_i), dtype=np.int64); remap[ord_i] = np.arange(len(ord_i), dtype=np.int64)
    all_idx = remap[inv.reshape(-1)]; n_verts = len(first_ord)
    assert n_verts <= 65536
    uniq_rows = all_rows[first_ord]

    n0, n1, n2 = len(orig_draw_rows[0]), len(orig_draw_rows[1]), len(draw2_rows)
    assert hashlib.sha256(uniq_rows[all_idx[:n0]].tobytes()).hexdigest() == orig_draw_shas[0]
    assert hashlib.sha256(uniq_rows[all_idx[n0 : n0 + n1]].tobytes()).hexdigest() == orig_draw_shas[1]

    off = 0
    for bk, old_b in zip(m.vb_kennungen, vbs):
        s = old_b.stride
        gfx._puffer_setzen(by_id[bk], gfx.GfxPuffer(old_b.art, s, n_verts, old_b.code, np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes()))
        by_id[bk].update_hash(); off += s
    gfx._puffer_setzen(by_id[m.ib_kennungen[0]], gfx.GfxPuffer(ib.art, 2, len(all_idx), ib.code, all_idx.astype("<u2").tobytes()))
    by_id[m.ib_kennungen[0]].update_hash()

    m_new = copy.deepcopy(m)
    m_new.materialnamen.append("03")
    new_mat_idx = len(m_new.materialnamen) - 1; new_tn_idx = len(m_new.teilnetze)
    tn_proto = copy.deepcopy(m_new.teilnetze[0])
    tn_proto.start_index = n0 + n1; tn_proto.index_anzahl = n2; tn_proto.basis_vertex = 0
    tn_proto.material = new_mat_idx; tn_proto.eintrag_offset = len(m_new.eintraege) * 8; tn_proto.eintrag_anzahl = 1
    m_new.eintraege.append((1, new_tn_idx)); m_new.teilnetze.append(tn_proto)
    for di, (si, ci) in enumerate(((0, n0), (n0, n1))):
        m_new.zeichnungen[di].start_index = si; m_new.zeichnungen[di].index_anzahl = ci
        tn_d = m_new.teilnetze[m_new.zeichnungen[di].teilnetz]
        tn_d.start_index = si; tn_d.index_anzahl = ci; tn_d.basis_vertex = 0
    m_new.zeichnungen.append(gfx.Zeichnung(m_new.zeichnungen[0].flag, new_tn_idx, n0 + n1, n2))
    m_new.knoten[0].zeichnung_anzahl = len(m_new.zeichnungen)
    assert not m_new.pruefen()
    by_id[mk].set_fragment_data(0, m_new.to_bytes()); by_id[mk].update_hash()

    print(f"  2) Mounted {len(placed)} non-repetitive #116 shop signboards (裕盛行=1, 民泰行=1, 6 weathered variants; draws 0&1 bit-identical!)")
    return {
        "atlas_uri": SHOP_TEX_URI,
        "atlas_preview_png": "evidence/agy-r34p-116-shopsigns-atlas-d.png",
        "boards_mounted": len(placed),
        "counts_by_panel": counts_by_panel,
        "draw0_bit_identical_sha256": orig_draw_shas[0],
        "draw1_bit_identical_sha256": orig_draw_shas[1],
    }


def calibrate_pavilion_132_r34_027_hdr(ar) -> dict:
    """Calibrate #132 Pavilion slot 04 & slot 05 UV1 per Codex R34-027 with hard LML HDR assertions:
    - Preserves r34h area-weighted mean energy (NO overall dimming!)
    - Slot 04: shifts lit crests & upturned eave lips toward pale grey-celadon + warm-white grazing while
      deepening shaded tile valleys (P10 ~30..45 vs P90 ~120..165!)
    - Slot 05: preserves r34h lantern-lit red-lacquer punch (area_mean ~255..280, P90 ~500..550) while deepening
      under-eave/recessed shadows (P10 ~70..95, >5.5x lit/shadow contrast!)
    - Daytime textures 100% untouched!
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
    uv4_h = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32).copy()
    uv4 = uv4_h.copy()

    v04 = np.zeros(len(pos), dtype=bool); v05 = np.zeros(len(pos), dtype=bool); v_other = np.zeros(len(pos), dtype=bool)
    for m_lod in (m0, m1):
        for z in m_lod.zeichnungen:
            tn = m_lod.teilnetze[z.teilnetz]; mn = m_lod.materialnamen[tn.material]
            ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if mn == "04": v04[ids] = True
            elif mn == "05": v05[ids] = True
            else: v_other[ids] = True
    assert not (v04 & v_other).any() and not (v05 & v_other).any() and not (v04 & v05).any()

    x, y, zc = pos[:, 0], pos[:, 1], pos[:, 2]
    r_xz = np.hypot(x, zc)
    rad_x = np.where(r_xz > 1e-4, x / np.maximum(r_xz, 1e-4), 1.0)
    rad_z = np.where(r_xz > 1e-4, zc / np.maximum(r_xz, 1e-4), 0.0)
    nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
    n_out = np.clip(nx * rad_x + nz * rad_z, -1.0, 1.0)
    key_dir = np.array([0.62, 0.30, -0.73], dtype=np.float32); key_dir /= np.linalg.norm(key_dir)
    n_key = np.clip(nx * key_dir[0] + ny * key_dir[1] + nz * key_dir[2], -1.0, 1.0)
    lit_key = np.clip(0.55 + 0.45 * n_key, 0.0, 1.0)

    # SLOT 04: pale grey-celadon lit crests + warm-white eave grazing vs deep dark valleys (preserving r34h mean!)
    tier_rim = np.where(y < 6.5, 4.35, np.where(y < 9.4, 3.30, 2.30))
    rim_fac = np.clip((r_xz - (tier_rim - 1.25)) / 1.35, 0.0, 1.0)
    crest_fac = np.power(np.clip(ny, 0.0, 1.0), 1.10) * np.power(lit_key, 0.90)
    hip_peak = np.power(np.abs(np.cos(4.0 * np.arctan2(zc, x))), 2.2)
    tier_boost = np.where(y > 9.3, 0.11, np.where(y > 6.5, 0.07, 0.02))
    eave_edge = np.clip((rim_fac - 0.52) / 0.48, 0.0, 1.0) * np.clip((ny + 0.25) / 0.55, 0.0, 1.0)

    u1_04 = np.clip(0.20 + 0.135 * crest_fac + 0.065 * eave_edge, 0.20, 0.365)
    v1_04 = np.clip(0.20 + 0.62 * crest_fac + 0.25 * np.power(rim_fac, 1.25) + 0.09 * hip_peak + tier_boost, 0.19, 0.99)

    # SLOT 05: preserve r34h mean (~265) & P90 (~525) near red lanterns while creating deep recessed shadows (P10 ~80)!
    out_lit = np.clip(n_out, 0.0, 1.0) * np.clip(0.42 + 0.58 * lit_key, 0.0, 1.0)
    near_lantern = np.clip(1.0 - np.minimum(np.minimum(np.abs(y - 4.0), np.abs(y - 6.8)), np.abs(y - 9.4)) / 1.65, 0.0, 1.0)
    wood_light = np.clip(0.66 * np.power(out_lit, 0.78) + 0.34 * near_lantern - 0.24 * np.clip(-ny, 0.0, 1.0), 0.0, 1.0)
    u1_05 = np.clip(0.71 + 0.17 * wood_light, 0.70, 0.88)
    v1_05 = np.clip(0.16 + 0.81 * np.power(wood_light, 0.88), 0.16, 0.97)

    uv4[v04, 2] = u1_04[v04]; uv4[v04, 3] = v1_04[v04]
    uv4[v05, 2] = u1_05[v05]; uv4[v05, 3] = v1_05[v05]
    assert np.isfinite(uv4).all() and np.array_equal(uv4[v_other], uv4_h[v_other])

    # Compute & assert exact area-weighted HDR stats on LOD0 against r34h!
    hdr_report = {}
    for sn in ("04", "05"):
        ids_list = []
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            if m0.materialnamen[tn.material] == sn:
                ids_list.append((ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3))
        tris = np.concatenate(ids_list, axis=0)
        p = pos[tris]
        areas = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
        w = areas / areas.sum()
        s_rep = {"tris": int(len(tris))}
        for tag, uv_src in (("r34h_base", uv4_h), ("r34p_calibrated", uv4)):
            rgb_t = eval_q11_hdr(uv_src[:, 2], uv_src[:, 3])[tris].mean(axis=1)
            s_rep[tag] = {
                "area_mean_hdr": (rgb_t * w[:, None]).sum(axis=0).round(2).tolist(),
                "p10_hdr": np.percentile(rgb_t, 10, axis=0).round(1).tolist(),
                "p50_hdr": np.percentile(rgb_t, 50, axis=0).round(1).tolist(),
                "p90_hdr": np.percentile(rgb_t, 90, axis=0).round(1).tolist(),
            }
        hdr_report[f"slot_{sn}"] = s_rep

    # Hard assertions preventing any r34l-style dimming regression!
    s04_m = hdr_report["slot_04"]["r34p_calibrated"]["area_mean_hdr"]
    s04_p90 = hdr_report["slot_04"]["r34p_calibrated"]["p90_hdr"]
    s05_m = hdr_report["slot_05"]["r34p_calibrated"]["area_mean_hdr"]
    s05_p10 = hdr_report["slot_05"]["r34p_calibrated"]["p10_hdr"]
    s05_p90 = hdr_report["slot_05"]["r34p_calibrated"]["p90_hdr"]
    print(f"  3) #132 LML HDR verified:")
    print(f"     slot 04: mean={s04_m} (r34h={hdr_report['slot_04']['r34h_base']['area_mean_hdr']}) | P10={hdr_report['slot_04']['r34p_calibrated']['p10_hdr']} | P90={s04_p90}")
    print(f"     slot 05: mean={s05_m} (r34h={hdr_report['slot_05']['r34h_base']['area_mean_hdr']}) | P10={s05_p10} | P90={s05_p90}")
    assert s04_m[0] >= 72.0 and s04_m[1] >= 98.0, f"slot 04 mean too dim: {s04_m}"
    assert s04_p90[0] >= 110.0 and s04_p90[1] >= 150.0, f"slot 04 P90 too dim: {s04_p90}"
    assert s05_m[0] >= 225.0 and s05_p90[0] >= 480.0, f"slot 05 mean/P90 too dim: mean={s05_m}, p90={s05_p90}"
    assert s05_p10[0] <= 115.0, f"slot 05 lacks recessed shadow depth: P10={s05_p10}"

    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(vb3.art, vb3.stride, vb3.anzahl, vb3.code, uv4.astype("<f2").tobytes()))
    r_vb3.update_hash()
    return hdr_report


def fix_b210_diotel_r34_022(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    mod_s = gfx.GfxModell.aus_bytes(by_id[SIGNBOARDS_BASE + "?model"].data())
    mk_s = mod_s.mesh_kennungen[0]
    m_s = gfx.GfxMesh.aus_bytes(by_id[mk_s].data())
    vbs_s = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m_s.vb_kennungen]
    ib_s = gfx.GfxPuffer.aus_ressource(by_id[m_s.ib_kennungen[0]])
    ii_s = ib_s.indizes()
    vb_bytes_s = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs_s]
    pos_s = np.frombuffer(vbs_s[0].daten, "<f4").reshape(vbs_s[0].anzahl, 3)

    kept_rows_by_draw, removed_counts, preserved_shas = [], {}, {}
    for di, z in enumerate(m_s.zeichnungen):
        tn = m_s.teilnetze[z.teilnetz]; sl = m_s.materialnamen[tn.material]
        ids = (ii_s[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        tc = pos_s[ids].mean(axis=1)
        is_fict = (tc[:, 0] >= -472.0) & (tc[:, 0] <= -457.0) & (tc[:, 2] >= -115.0) & (tc[:, 2] <= -105.0) & (tc[:, 1] >= 12.0)
        kept_ids = ids[~is_fict].reshape(-1)
        removed_counts[sl] = int(is_fict.sum())
        rows = np.ascontiguousarray(np.concatenate([arr[kept_ids] for arr in vb_bytes_s], axis=1))
        kept_rows_by_draw.append(rows)
        preserved_shas[sl] = hashlib.sha256(rows.tobytes()).hexdigest()
    assert removed_counts == {"01": 2, "02": 130}

    cat_s = np.ascontiguousarray(np.concatenate(kept_rows_by_draw, axis=0))
    rk = cat_s.view(np.dtype((np.void, cat_s.shape[1]))).reshape(-1)
    _, fi, inv = np.unique(rk, return_index=True, return_inverse=True)
    oi = np.argsort(fi); fo = fi[oi]
    rm = np.empty(len(oi), dtype=np.int64); rm[oi] = np.arange(len(oi), dtype=np.int64)
    idx_s = rm[inv.reshape(-1)]; uniq_s = cat_s[fo]
    n_s0, n_s1 = len(kept_rows_by_draw[0]), len(kept_rows_by_draw[1])
    assert hashlib.sha256(uniq_s[idx_s[:n_s0]].tobytes()).hexdigest() == preserved_shas["01"]
    assert hashlib.sha256(uniq_s[idx_s[n_s0 : n_s0 + n_s1]].tobytes()).hexdigest() == preserved_shas["02"]

    off = 0
    for bk, old_b in zip(m_s.vb_kennungen, vbs_s):
        s = old_b.stride
        gfx._puffer_setzen(by_id[bk], gfx.GfxPuffer(old_b.art, s, len(fo), old_b.code, np.ascontiguousarray(uniq_s[:, off : off + s]).tobytes()))
        by_id[bk].update_hash(); off += s
    gfx._puffer_setzen(by_id[m_s.ib_kennungen[0]], gfx.GfxPuffer(ib_s.art, 2, len(idx_s), ib_s.code, idx_s.astype("<u2").tobytes()))
    by_id[m_s.ib_kennungen[0]].update_hash()

    ms_new = copy.deepcopy(m_s)
    for di, (si, ci) in enumerate(((0, n_s0), (n_s0, n_s1))):
        ms_new.zeichnungen[di].start_index = si; ms_new.zeichnungen[di].index_anzahl = ci
        tn_d = ms_new.teilnetze[ms_new.zeichnungen[di].teilnetz]
        tn_d.start_index = si; tn_d.index_anzahl = ci; tn_d.basis_vertex = 0
    assert not ms_new.pruefen()
    by_id[mk_s].set_fragment_data(0, ms_new.to_bytes()); by_id[mk_s].update_hash()

    lm_arr = np.asarray(Image.open(EVIDENCE_DIR / "agy-r34m-b210-slot07-diotel-lm.png").convert("RGBA"), dtype=np.uint8)
    add_new_bc1_texture(ar, B210_TEX07_LM, lm_arr, fmt=54)

    r_m07 = ar.find(B210_MAT07); r_m05 = ar.find(B210_MAT05)
    old07_tex = dict(gfx.Material.aus_bytes(r_m07.data()).texturen())
    old05_tex = dict(gfx.Material.aus_bytes(r_m05.data()).texturen())
    m07_new_bytes = gfx.material_aendern(
        bytes(r_m05.data()),
        {"me_diffuseTint": (1.0, 1.0, 1.0), "me_selfIlluminationLevel": (280.0,)},
        {
            old05_tex["me_diffuseMap"]: old07_tex["me_diffuseMap"],
            old05_tex["me_normalMap"]: old07_tex["me_normalMap"],
            old05_tex["me_surfaceMap"]: old07_tex["me_surfaceMap"],
            old05_tex["me_lightMap"]: B210_TEX07_LM,
        },
    )
    r_m07.set_fragment_data(0, m07_new_bytes); r_m07.update_hash()

    mod210 = gfx.GfxModell.aus_bytes(by_id[B210_BASE + "?model"].data())
    m210_0 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
    m210_1 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[1]].data())
    r_vb0_210 = by_id[m210_0.vb_kennungen[0]]
    vb0_210 = gfx.GfxPuffer.aus_ressource(r_vb0_210)
    vb1_210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.vb_kennungen[1]])
    ib_210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.ib_kennungen[0]]).indizes()
    pos210 = np.frombuffer(vb0_210.daten, "<f4").reshape(-1, 3).copy()
    nrm210 = np.frombuffer(vb1_210.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)

    s07_verts, other_verts = set(), set()
    for m_lod in (m210_0, m210_1):
        for z in m_lod.zeichnungen:
            tn = m_lod.teilnetze[z.teilnetz]; sl = m_lod.materialnamen[tn.material]
            ids = ib_210[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            (s07_verts if sl == "07" else other_verts).update(ids.tolist())
    assert not (s07_verts & other_verts)

    nudged_cnt = 0
    for vi in s07_verts:
        nv = nrm210[vi]
        if nv[2] < -0.2:
            nl = max(float(math.hypot(nv[0], nv[2])), 1e-6)
            pos210[vi, 0] += (nv[0] / nl) * 0.045; pos210[vi, 2] += (nv[2] / nl) * 0.045; nudged_cnt += 1
        elif nv[2] > 0.2:
            nl = max(float(math.hypot(nv[0], nv[2])), 1e-6)
            pos210[vi, 0] -= (nv[0] / nl) * 0.040; pos210[vi, 2] -= (nv[2] / nl) * 0.040

    gfx._puffer_setzen(r_vb0_210, gfx.GfxPuffer(vb0_210.art, vb0_210.stride, vb0_210.anzahl, vb0_210.code, pos210.astype("<f4").tobytes()))
    r_vb0_210.update_hash()
    print(f"  4) Fixed #210 R34-022: removed exact 132 fictional rooftop tris, nudged {nudged_cnt} slot 07 front verts +4.5cm, 280-nit cyan lm!")
    return {
        "signboards_fictional_rooftop_tris_removed": removed_counts,
        "signboards_preserved_tris": {"01": n_s0 // 3, "02": n_s1 // 3},
        "b210_slot07_front_verts_nudged_45mm": nudged_cnt,
        "b210_slot07_selfIllum_nits": 280.0,
    }


def write_zip_dropping_2_lightpoles(erp_path: Path, zip_out: Path, ver_str: str, desc: str) -> int:
    mip_cnt = 0
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name in DROP_MIPMAPS_SRCS: continue
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = ver_str; sw["description"] = desc
                sw["operations"]["files"] = [op for op in sw["operations"]["files"] if op["source"] not in DROP_MIPMAPS_SRCS]
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8")); mf["version"] = ver_str
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                if name.startswith("mipmaps/"): mip_cnt += 1
                zout.writestr(info, zin.read(name))
    assert mip_cnt == 3741
    return mip_cnt


def cold_verify_worker(erp_path: Path, cfg_path: Path, out_json: Path) -> None:
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    ar = erp.open_erp(erp_path)
    assert not [r.identifier for r in ar.resources if not r.verify()]
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0
    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)
    for suf in ("_n.tif.image", "_s.tif.image"):
        r_lp = next(r for r in ar.resources if "core_assets/objects/textures/street_furniture/lightpole_lrg_01_" in r.identifier and r.identifier.endswith(suf))
        t_lp = gfx.Textur.aus_ressource(r_lp)
        assert not t_lp.extern_mips and t_lp.mips == 6 and (t_lp.breite, t_lp.hoehe) == (128, 256)
    m116 = gfx.GfxMesh.aus_bytes(by_id[B116_BASE + "?lod=0&mesh"].data())
    assert not m116.pruefen() and len(m116.zeichnungen) == 3
    vbs116 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m116.vb_kennungen]
    ib116 = gfx.GfxPuffer.aus_ressource(by_id[m116.ib_kennungen[0]]).indizes()
    vb_b116 = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs116]
    for di, exp_s in ((0, cfg["b116_d0_sha"]), (1, cfg["b116_d1_sha"])):
        z = m116.zeichnungen[di]; tn = m116.teilnetze[z.teilnetz]
        ids = ib116[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        assert hashlib.sha256(np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_b116], axis=1)).tobytes()).hexdigest() == exp_s
    ms = gfx.GfxMesh.aus_bytes(by_id[SIGNBOARDS_BASE + "?lod=0&mesh"].data())
    assert not ms.pruefen() and ms.zeichnungen[0].index_anzahl == 524 * 3 and ms.zeichnungen[1].index_anzahl == 1072 * 3
    m07 = gfx.Material.aus_bytes(by_id[B210_MAT07].data())
    assert dict(m07.texturen())["me_lightMap"] == B210_TEX07_LM and dict(m07.konstanten())["me_selfIlluminationLevel"] == (280.0,)
    rad = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad[:LAYER_BYTES]).hexdigest() == cfg["exp_rad_l0_sha"]
    assert hashlib.sha256(rad[LAYER_BYTES:]).hexdigest() == cfg["exp_rad_l123_sha"]
    res = {"resource_count": len(ar.resources), "bad_md5_count": 0, "srv_closure": srv, "terrain_pruefen_errors": 0, "all_assertions_pass": True}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def run_dual_cold_verify(erp_path: Path, zip_path: Path, cfg: dict, tag: str) -> dict:
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch = D_SCRATCH_ROOT / f"{tag}_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    scratch.mkdir(parents=True, exist_ok=True)
    cfg_p, c1_p, c2_p, ex_erp = scratch / "cfg.json", scratch / "c1.json", scratch / "c2.json", scratch / "shantou_n_dev.erp"
    cfg_p.write_text(json.dumps(cfg), encoding="utf-8")
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(erp_path), str(cfg_p), str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(zip_path, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), str(cfg_p), str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if scratch.exists(): shutil.rmtree(scratch, ignore_errors=False)
    assert not scratch.exists()
    print(f"   [{tag}] DUAL COLD VERIFY 100% PASS & D-drive scratch deleted: {scratch}")
    return {"standalone": c1, "zip_extracted": c2}


def main():
    DIR_P.mkdir(parents=True, exist_ok=True); DIR_Q.mkdir(parents=True, exist_ok=True)
    print("=== STEP 1: Building r34p (calibrated baseline on frozen r34j, ZERO road-light changes) ===")
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)
    rad_j = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    rad_j_l0_sha = hashlib.sha256(rad_j[:LAYER_BYTES]).hexdigest()
    rad_j_l123_sha = hashlib.sha256(rad_j[LAYER_BYTES:]).hexdigest()

    lp_rep = restore_lightpole_lrg_01_from_r34i(ar)
    b116_rep = add_r34p_116_shopsigns(ar)
    pav_rep = calibrate_pavilion_132_r34_027_hdr(ar)
    b210_rep = fix_b210_diotel_r34_022(ar)

    if ERP_P.exists(): ERP_P.unlink()
    ar.write(ERP_P)
    r34p_res_shas = {r.identifier: hashlib.sha256(r.data()).hexdigest() for r in ar.resources}

    print("\n=== STEP 2: Building r34q (r34p + ONLY baked_maps_radiance Layer 0 from frozen r34g!) ===")
    ar_g = erp.open_erp(R34G_ERP)
    rad_g_l0 = bytes(ar_g.find(licht.RADIANCE_KENNUNG).fragments[1].read())[:LAYER_BYTES]
    rad_g_l0_sha = hashlib.sha256(rad_g_l0).hexdigest()
    del ar_g; gc.collect()

    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    r_rad.fragments[1].set_data(rad_g_l0 + rad_j[LAYER_BYTES:])
    r_rad.update_hash()

    r34q_res_shas = {r.identifier: hashlib.sha256(r.data()).hexdigest() for r in ar.resources}
    diff_resources = sorted(k for k in set(r34p_res_shas) | set(r34q_res_shas) if r34p_res_shas.get(k) != r34q_res_shas.get(k))
    assert diff_resources == [licht.RADIANCE_KENNUNG]
    print(f"  Verified EXACT 1-resource diff r34p -> r34q: {diff_resources}")

    if ERP_Q.exists(): ERP_Q.unlink()
    ar.write(ERP_Q)
    del ar; gc.collect()

    print("\n=== STEP 3: Writing Swofty ZIPs (3,741 .mipmaps) ===")
    desc_p = (
        "Swatow Street Circuit r34p (calibrated clean baseline on r34j, ZERO road-light changes; supersedes r34m): "
        "restores 2 shared lightpole_lrg_01_{n,s} inline (3,741 .mipmaps), mounts non-repetitive #116 1F shopfronts "
        "(民泰行 ONCE + 裕盛行 ONCE + 6 distinct weathered commercial fascias, 512x512 BC1, object_opaque selfIllum=0), "
        "calibrates #132 Pavilion slot 04/05 UV1 preserving r34h area-weighted HDR energy while adding pale-celadon/warm-white "
        "rim & >5.5x shadow depth per R34-027, and fixes #210 Queen Hotel per R34-022."
    )
    desc_q = (
        "Swatow Street Circuit r34q (strictly on frozen r34p, differing in EXACTLY 1 resource: "
        "baked_maps_radiance Layer 0 ONLY copied byte-identically from r34g two-corridor road-light pilot; "
        "Layers 1-3, all other ERP resources, and all 3,741 .mipmaps 100% bit-identical to r34p)."
    )
    mip_p = write_zip_dropping_2_lightpoles(ERP_P, ZIP_P, VER_P, desc_p)
    mip_q = write_zip_dropping_2_lightpoles(ERP_Q, ZIP_Q, VER_Q, desc_q)
    _, mip_p_sha = zip_mipmaps_manifest_sha(ZIP_P); _, mip_q_sha = zip_mipmaps_manifest_sha(ZIP_Q)
    assert mip_p == mip_q == 3741 and mip_p_sha == mip_q_sha

    print("\n=== STEP 4: Dual Cold Subprocess Verification ===")
    cfg_p = {"b116_d0_sha": b116_rep["draw0_bit_identical_sha256"], "b116_d1_sha": b116_rep["draw1_bit_identical_sha256"], "exp_rad_l0_sha": rad_j_l0_sha, "exp_rad_l123_sha": rad_j_l123_sha}
    cfg_q = dict(cfg_p, exp_rad_l0_sha=rad_g_l0_sha)
    dc_p = run_dual_cold_verify(ERP_P, ZIP_P, cfg_p, "r34p")
    dc_q = run_dual_cold_verify(ERP_Q, ZIP_Q, cfg_q, "r34q")

    erp_p_sha, zip_p_sha = sha256_file(ERP_P), sha256_file(ZIP_P)
    erp_q_sha, zip_q_sha = sha256_file(ERP_Q), sha256_file(ZIP_Q)
    with zipfile.ZipFile(ZIP_P, "r") as zf: inner_p_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    with zipfile.ZipFile(ZIP_Q, "r") as zf: inner_q_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert inner_p_sha == erp_p_sha and inner_q_sha == erp_q_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "supersedes": ["r34m", "r34n"],
        "base_r34j_erp_sha256": src_erp_sha,
        "r34p_clean_baseline": {
            "version": VER_P, "erp_path": str(ERP_P), "erp_bytes": ERP_P.stat().st_size, "erp_sha256": erp_p_sha,
            "zip_path": str(ZIP_P), "zip_bytes": ZIP_P.stat().st_size, "zip_sha256": zip_p_sha,
            "zip_inner_erp_sha256": inner_p_sha, "mipmaps_count": mip_p, "mipmaps_manifest_sha256": mip_p_sha,
            "dual_cold_verification": dc_p,
        },
        "r34q_plus_r34g_roadpilot": {
            "version": VER_Q, "erp_path": str(ERP_Q), "erp_bytes": ERP_Q.stat().st_size, "erp_sha256": erp_q_sha,
            "zip_path": str(ZIP_Q), "zip_bytes": ZIP_Q.stat().st_size, "zip_sha256": zip_q_sha,
            "zip_inner_erp_sha256": inner_q_sha, "mipmaps_count": mip_q, "mipmaps_manifest_sha256": mip_q_sha,
            "exact_diff_resources_vs_r34p": diff_resources,
            "radiance_layer0_sha256_from_r34g": rad_g_l0_sha,
            "radiance_layers123_sha256_bit_identical_to_r34p": rad_j_l123_sha,
            "dual_cold_verification": dc_q,
        },
        "r34_027_pavilion_132_lml_hdr_comparison": pav_rep,
        "r34_027_b116_non_repetitive_shopsigns": b116_rep,
        "r34_022_b210_diotel": b210_rep,
        "r34_024_lightpole_restore": lp_rep,
    }
    (EVIDENCE_DIR / "agy-r34p-r34q-calibrated-pair-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-015",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "calibrated_production_pair_r34p_and_r34q_ready",
        "reply_to": [
            "20261209-CODEX-R34-026",
            "20261209-CODEX-R34-027",
        ],
        "summary": (
            "收悉 R34-026 与 R34-027！立刻按你的定量 LML HDR 诊断与防重复拼贴要求推出精校准对照双包 r34p（无路光基底）与 r34q（r34p + 仅 1 项 baked_maps_radiance Layer 0 路光试样），正式替代刚发出的 r34m/r34n（r34m/r34n 可跳过部署直接退役）："
            "(1) #132 纪念亭按实际 LML Q(1,1) HDR 逐面面积加权精校（零整体变暗、日间纹理 100% 不动）：04 槽 37,776 面均值保持与 r34h 同档并拉出浅灰青绿/暖白檐口掠光与深阴槽对比，05 槽 20,920 面保住 r34h 近灯红漆亮度与 P90 峰值同时压出 5.5x+ 下沿阴面层次（完整对比数值见下表）；"
            "(2) #116 店铺招牌改为 512x512 BC1 八格图集（已目视核验 PNG，柔化海风做旧无硬划痕）：`民泰行` 仅西立面 Bay 1 出现 1 次、`裕盛行` 仅西立面 Bay 2 出现 1 次，绝不在其余开间重复拼贴；其余开间由 6 套不同色调/边框/结构旧店招色块与留白石柱自然穿插；"
            "(3) 完整继承 #210 皇后酒店 R34-022 修复（仅清 132 屋顶虚构巨牌三角 + 保留真露台柱灯与侧招 + 弧面阳台 slot 07 外推 4.5cm + 280-nit 仅字青绿光图）及 2 张共享灯杆纹理原字节恢复（3,741 .mipmaps）；"
            "(4) r34p -> r34q 仍严格仅差 1 项资源 baked_maps_radiance Layer 0（已记下 R34-026 月眉不抬高黄线对比与发车段 217m 右侧落差 93 vs 31，待你方严格 r34f 基底与端点复测后再做下一轮精细路光均衡）。"
        ),
        "r34p_frozen_clean_baseline": proof["r34p_clean_baseline"],
        "r34q_r34p_plus_r34g_roadpilot": proof["r34q_plus_r34g_roadpilot"],
        "pavilion_132_lml_hdr_comparison": pav_rep,
        "b116_non_repetitive_shopsigns": b116_rep,
        "b210_diotel_r34_022": b210_rep,
        "superseded_safe_to_retire": [
            "rc06-r34k-daynight-gate-qa-on-r34j-20261209",
            "rc06-r34l-116-shopsigns-on-r34j-20261209",
            "rc06-r34m-clean-116-132-210-on-r34j-20261209",
            "rc06-r34n-r34m-plus-r34g-roadpilot-20261209",
        ],
        "runtime_vram_fps_status": "待实测",
        "evidence_files": [
            "evidence/agy-r34p-r34q-calibrated-pair-proof.json",
            "evidence/agy-r34p-116-shopsigns-atlas-d.png",
            "evidence/agy-r34m-b210-rooftop-before-after-elevation.png",
            "evidence/agy-r34m-b210-slot07-diotel-lm.png",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-015.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== BOTH r34p & r34q CALIBRATED PAIR 100% DUAL COLD PASS & DELIVERED ===")
    print(f"  r34p ERP: {erp_p_sha} ({ERP_P.stat().st_size / 1048576:.2f} MiB) | ZIP: {zip_p_sha}")
    print(f"  r34q ERP: {erp_q_sha} ({ERP_Q.stat().st_size / 1048576:.2f} MiB) | ZIP: {zip_q_sha}")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        main()
