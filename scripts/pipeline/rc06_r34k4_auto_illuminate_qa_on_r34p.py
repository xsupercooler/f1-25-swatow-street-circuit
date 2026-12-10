"""Build DIAGNOSTIC-ONLY QA candidate `0.6.0-rc06-r34k4-auto-illuminate-qa-on-r34p-20261209`
(STRICTLY FOR SAME-FRAME DAY-OFF / NIGHT-ON PROOF — NEVER MERGE INTO PRODUCTION!)
strictly on frozen `r34p` (`d8e09692...`) per Codex `R34-034`:

Upgrades `r34k3` per Codex `R34-034` so Codex can run a SINGLE definitive midday+midnight QA pass
(skipping `r34k3`!):
- Boards 0 & 1 (increasing world X): `[A | B | E1 | D  | E2 | E0]`
- Boards 2 & 3 (increasing world X): `[A | B | E1 | E+ | E2 | E0]`

Every strip:
- `A`  (slot 08, `lightmap_object_opaque_windows`, `selfIllum=1400`, UV1=UV0): legacy positive ruler
- `B`  (slot 12, `lightmap_object_opaque_windows`, `selfIllum=0.0`,  UV1=UV0): legacy zero-emissive ruler
- `E1` (slot 13, `object_auto_illuminate.nefx2`, `min=10.0, max=500.0, cb[24]=260.0` + slot 15 cyan backing): lux-scale gate
- `E2` (slot 14, `object_auto_illuminate.nefx2`, `min=0.05, max=0.50,  cb[24]=260.0` + slot 15 cyan backing): normalized/low-scale gate
- `D`  (slot 15, `object_opaque.nefx2`, `selfIllum=0.0`): opaque zero-emissive control (Boards 0 & 1) + cyan backing on all E* strips
- `E0` (slot 16, `object_auto_illuminate.nefx2`, `min=10.0, max=500.0, cb[24]=0.0`   + slot 15 cyan backing):
       EXACT same-shader zero-emissive baseline (identical to E1 in every byte except cb[24]=0.0!)
- `E+` (slot 17, `object_auto_illuminate.nefx2`, `min=1e9,  max=2e9,   cb[24]=260.0` + slot 15 cyan backing):
       EXACT same-shader always-on positive control (`nightFactor == 1.0` at ALL sunLum values!) on Boards 2 & 3

`baked_maps_radiance` is 100.000% UNTOUCHED (bit-identical to `r34p`)!
All 3,741 `.mipmaps` 100% preserved! Dual-cold-verified on D-drive scratch (`0` residual bytes)!
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
import datetime
import gc
import hashlib
import math
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, licht, pkg

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209.zip"

VER_STR = "0.6.0-rc06-r34k4-auto-illuminate-qa-on-r34p-20261209"
CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r34k4-auto-illuminate-qa-on-r34p-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

B030_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf"
B030_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.emb?context=default"
B030_MAT08 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"
B030_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material"
B030_MAT12 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_off0.material"
B030_MAT13 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_auto_e1.material"
B030_MAT14 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_auto_e2.material"
B030_MAT15 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_opaque_d.material"
B030_MAT16 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_auto_e0.material"
B030_MAT17 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k4_qa_030_auto_ep.material"
QA_TEX_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k4_qa_stroke_d.tif"
QA_TEX_LM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k4_qa_stroke_lm.tif"
AUTO_SHADER = "eaid://shader_package/object_auto_illuminate/object_auto_illuminate.nefx2"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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
        if r.resource_type != "GfxSRVResource": continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None: continue
        if sv["first_mip"] + sv["mip_count"] > t.mips: oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips: mm += 1
        if sv["fmt"] != t.format: fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def build_auto_illuminate_material_bytes(
    diffuse_uri: str,
    normal_uri: str,
    surface_uri: str,
    min_sun_lum: float,
    max_sun_lum: float,
    emissive_nits: float,
    emissive_rgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
    diffuse_tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bytes:
    """Build 100% valid EA F1 25 GfxMaterialRes binary for `object_auto_illuminate.nefx2`
    matching exact DXIL-verified 56-byte `PerMaterial` GPU layout."""
    shader_b = AUTO_SHADER.encode("utf-8") + b"\0"

    werte = bytearray(56)
    struct.pack_into("<3f", werte, 0, *diffuse_tint)
    struct.pack_into("<f", werte, 12, float(min_sun_lum))
    struct.pack_into("<2f", werte, 16, 0.0, 0.0)
    struct.pack_into("<f", werte, 24, float(emissive_nits))
    struct.pack_into("<3f", werte, 28, *emissive_rgb)
    struct.pack_into("<f", werte, 40, float(max_sun_lum))
    struct.pack_into("<3I", werte, 44, 0, 0, 0)

    tex_pool = bytearray()
    tex_offs = {}
    for k, u in (("d", diffuse_uri), ("n", normal_uri), ("s", surface_uri)):
        tex_offs[k] = (len(tex_pool), len(u.encode("utf-8")) + 1)
        tex_pool += u.encode("utf-8") + b"\0"
    heap_pool = bytes(tex_pool)
    cb_pool = b"PerMaterial\0"

    specs = [
        ("me_autoIlluminateMaxThreshold", 1, 3,       1, 4,              0, 40, 40, 0),
        ("me_autoIlluminateMinThreshold", 1, 3,       1, 4,              0, 12, 12, 0),
        ("me_diffuseMapHeapIndex",        1, 6,       3, 4,              0, 44, 44, tex_offs["d"][0]),
        ("me_diffuseTint",                1, 0x30003, 1, 12,             0,  0,  0, 0),
        ("me_glowColour",                 1, 0x30003, 1, 12,             0, 28, 28, 0),
        ("me_normalMapHeapIndex",         1, 6,       3, 4,              0, 48, 48, tex_offs["n"][0]),
        ("me_selfIlluminationLevel",      1, 3,       1, 4,              0, 24, 24, 0),
        ("me_surfaceMapHeapIndex",        1, 6,       3, 4,              0, 52, 52, tex_offs["s"][0]),
        ("me_diffuseMap",                 2, 2,       1, tex_offs["d"][1], -1, 0, tex_offs["d"][0], 0),
        ("me_normalMap",                  2, 2,       1, tex_offs["n"][1], -1, 0, tex_offs["n"][0], 0),
        ("me_surfaceMap",                 2, 2,       1, tex_offs["s"][1], -1, 0, tex_offs["s"][0], 0),
    ]

    nam_pool = bytearray()
    param_recs = []
    for (nm, art, typ, kl, gr, sl, cbo, wo, ho) in specs:
        no = len(nam_pool)
        nam_pool += nm.encode("utf-8") + b"\0"
        param_recs.append(gfx.MATERIAL_PARAM.pack(no, art, typ, kl, gr, sl, cbo, wo, ho))

    n = len(specs)
    n_cb = 1
    wg = len(werte)
    cb_pair = struct.pack("<2I", 0, 56)
    o_sh = wg + 8 * n_cb
    o_nam = o_sh + len(shader_b)
    o_tex = o_nam + len(nam_pool)
    o_heap = o_tex + len(tex_pool)
    o_cb = o_heap + len(heap_pool)

    out = bytearray(gfx.MATERIAL_KOPF.pack(n, n_cb, wg, o_sh, o_nam, o_tex, o_heap, o_cb))
    for rec in param_recs:
        out += rec
    out += werte + cb_pair + shader_b + nam_pool + tex_pool + heap_pool + cb_pool
    raw = bytes(out)
    chk = gfx.Material.aus_bytes(raw)
    assert chk.shader == AUTO_SHADER
    assert chk.puffer == [("PerMaterial", 56)]
    assert dict(chk.texturen()) == {"me_diffuseMap": diffuse_uri, "me_normalMap": normal_uri, "me_surfaceMap": surface_uri}
    assert math.isclose(dict(chk.konstanten())["me_autoIlluminateMinThreshold"][0], float(min_sun_lum), rel_tol=1e-5, abs_tol=1e-6)
    assert math.isclose(dict(chk.konstanten())["me_autoIlluminateMaxThreshold"][0], float(max_sun_lum), rel_tol=1e-5, abs_tol=1e-6)
    assert math.isclose(dict(chk.konstanten())["me_selfIlluminationLevel"][0], float(emissive_nits), rel_tol=1e-5, abs_tol=1e-6)
    return raw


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
            if f.name != b"temp": f.name = b"temp"
        r.update_hash()


def find_b030_world_matrix(ar) -> np.ndarray:
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        try: lp = pkg.lesen(r.data())
        except Exception: continue
        for inst in lp.instanzen():
            if inst.modell and "usr_codex_b3_yuemei575546344_five_visible_r02" in inst.modell:
                return np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    raise RuntimeError("Missing #030 world matrix")


def dump_mat(raw: bytes, uri: str, slot: str) -> dict:
    m = gfx.Material.aus_bytes(raw)
    return {
        "slot": slot, "uri": uri, "shader": m.shader, "puffer": m.puffer,
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "constants": {k: list(v) for k, v in sorted(dict(m.konstanten()).items())},
        "srvs": {k: v for k, v in sorted(dict(m.texturen()).items())},
    }


def install_r34k4_on_030(ar) -> dict:
    W, H = 256, 128
    d_arr = np.full((H, W, 4), (26, 56, 58, 255), dtype=np.uint8)
    lm_arr = np.full((H, W, 4), (0, 0, 0, 255), dtype=np.uint8)
    d_arr[20:108, 76:180] = (238, 240, 236, 255)
    d_arr[44:84, 108:148] = (26, 56, 58, 255)
    lm_arr[20:108, 76:180] = (255, 255, 255, 255)
    lm_arr[44:84, 108:148] = (0, 0, 0, 255)
    add_new_bc1_texture(ar, QA_TEX_D, d_arr, fmt=54)
    add_new_bc1_texture(ar, QA_TEX_LM, lm_arr, fmt=54)

    r_m08 = ar.find(B030_MAT08)
    old08_tex = dict(gfx.Material.aus_bytes(r_m08.data()).texturen())
    nrm_uri, srf_uri = old08_tex["me_normalMap"], old08_tex["me_surfaceMap"]

    # A (slot 08): lightmap_object_opaque_windows, selfIllum=1400, UV1=UV0
    m08_bytes = gfx.material_aendern(bytes(r_m08.data()), {"me_selfIlluminationLevel": (1400.0,), "me_diffuseTint": (1.0, 1.0, 1.0)}, {old08_tex["me_diffuseMap"]: QA_TEX_D, old08_tex["me_lightMap"]: QA_TEX_LM})
    r_m08.set_fragment_data(0, m08_bytes); r_m08.update_hash()

    # B (slot 12): lightmap_object_opaque_windows, selfIllum=0.0, UV1=UV0
    m12_bytes = gfx.material_aendern(m08_bytes, {"me_selfIlluminationLevel": (0.0,), "me_diffuseTint": (1.0, 1.0, 1.0)}, {})
    r_m12 = ar.add_resource(B030_MAT12, "GfxMaterialRes", [(b"temp", m12_bytes)], unknown=r_m08.unknown)
    r_m12.fragments[0].flags = r_m08.fragments[0].flags; r_m12.update_hash()

    # E1 (slot 13): object_auto_illuminate.nefx2 — LUX scale [10.0, 500.0], cb[24]=260.0
    m13_bytes = build_auto_illuminate_material_bytes(QA_TEX_D, nrm_uri, srf_uri, 10.0, 500.0, 260.0)
    r_m13 = ar.add_resource(B030_MAT13, "GfxMaterialRes", [(b"temp", m13_bytes)], unknown=r_m08.unknown)
    r_m13.fragments[0].flags = r_m08.fragments[0].flags; r_m13.update_hash()

    # E2 (slot 14): object_auto_illuminate.nefx2 — LOW/NORM scale [0.05, 0.50], cb[24]=260.0
    m14_bytes = build_auto_illuminate_material_bytes(QA_TEX_D, nrm_uri, srf_uri, 0.05, 0.50, 260.0)
    r_m14 = ar.add_resource(B030_MAT14, "GfxMaterialRes", [(b"temp", m14_bytes)], unknown=r_m08.unknown)
    r_m14.fragments[0].flags = r_m08.fragments[0].flags; r_m14.update_hash()

    # D / cyan backing (slot 15): object_opaque.nefx2, selfIllum=0.0
    r_m01 = ar.find(B030_MAT01)
    old01_tex = dict(gfx.Material.aus_bytes(r_m01.data()).texturen())
    m15_bytes = gfx.material_aendern(
        bytes(r_m01.data()),
        {"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowColour": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,), "me_translucency": (0.0,)},
        {old01_tex["me_diffuseMap"]: QA_TEX_D, old01_tex["me_normalMap"]: nrm_uri, old01_tex["me_surfaceMap"]: srf_uri},
    )
    r_m15 = ar.add_resource(B030_MAT15, "GfxMaterialRes", [(b"temp", m15_bytes)], unknown=r_m01.unknown)
    r_m15.fragments[0].flags = r_m01.fragments[0].flags; r_m15.update_hash()

    # E0 (slot 16): EXACT same-shader ZERO-emissive baseline (identical to E1 except cb[24]=0.0!)
    m16_bytes = build_auto_illuminate_material_bytes(QA_TEX_D, nrm_uri, srf_uri, 10.0, 500.0, 0.0)
    assert len(m16_bytes) == len(m13_bytes)
    diff_offs = [i for i, (a, b) in enumerate(zip(m13_bytes, m16_bytes)) if a != b]
    assert len(diff_offs) <= 4, f"E0 should differ from E1 ONLY in 4-byte float cb[24], got diffs at {diff_offs}"
    r_m16 = ar.add_resource(B030_MAT16, "GfxMaterialRes", [(b"temp", m16_bytes)], unknown=r_m08.unknown)
    r_m16.fragments[0].flags = r_m08.fragments[0].flags; r_m16.update_hash()

    # E+ (slot 17): EXACT same-shader ALWAYS-ON positive control [min=1e9, max=2e9, cb[24]=260.0]
    m17_bytes = build_auto_illuminate_material_bytes(QA_TEX_D, nrm_uri, srf_uri, 1e9, 2e9, 260.0)
    assert len(m17_bytes) == len(m13_bytes)
    r_m17 = ar.add_resource(B030_MAT17, "GfxMaterialRes", [(b"temp", m17_bytes)], unknown=r_m08.unknown)
    r_m17.fragments[0].flags = r_m08.fragments[0].flags; r_m17.update_hash()

    # Bind slots 12..17 in #030 EMB
    r_emb = ar.find(B030_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    NEW_SLOTS = (("12", B030_MAT12), ("13", B030_MAT13), ("14", B030_MAT14), ("15", B030_MAT15), ("16", B030_MAT16), ("17", B030_MAT17))
    for sl_n, mu in NEW_SLOTS:
        emb.slots.append(sl_n); emb.materialien.append(mu); emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes()); r_emb.update_hash()

    world_mat = find_b030_world_matrix(ar)
    rot3 = world_mat[:3, :3]
    def to_w(p): return [round(float(x), 6) for x in (np.array([p[0], p[1], p[2], 1.0]) @ world_mat)[:3]]
    def to_wn(n):
        nw = np.array(n, dtype=np.float64) @ rot3
        nw /= max(float(np.linalg.norm(nw)), 1e-9)
        return [round(float(x), 6) for x in nw]

    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B030_BASE + "?model"].data())
    meshes = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod.mesh_kennungen]
    m0 = meshes[0]
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

    z7 = m0.zeichnungen[7]; tn7 = m0.teilnetze[z7.teilnetz]
    ids7 = (ii[z7.start_index : z7.start_index + z7.index_anzahl].astype(np.int64) + tn7.basis_vertex).reshape(-1, 3)
    quads_front, side_tris_ids = [], []
    for qi in range(0, len(ids7), 2):
        pts_q = pos_all[ids7[qi : qi + 2]].reshape(-1, 3)
        n = np.cross(pos_all[ids7[qi, 1]] - pos_all[ids7[qi, 0]], pos_all[ids7[qi, 2]] - pos_all[ids7[qi, 0]])
        n /= max(float(np.linalg.norm(n)), 1e-8)
        if n[2] < -0.7:
            uniq_p = np.unique(np.round(pts_q, 4), axis=0)
            y_lo, y_hi = float(uniq_p[:, 1].min()), float(uniq_p[:, 1].max())
            low = sorted([p for p in uniq_p if abs(p[1] - y_lo) < 0.05], key=lambda v: v[0])
            hi = sorted([p for p in uniq_p if abs(p[1] - y_hi) < 0.05], key=lambda v: v[0])
            quads_front.append((low[0], low[-1], hi[-1], hi[0], n))
        else:
            side_tris_ids.append(ids7[qi : qi + 2].reshape(-1))
    assert len(quads_front) == 4
    quads_front.sort(key=lambda q: to_w((q[0] + q[1] + q[2] + q[3]) * 0.25)[0])

    ORDERS_BY_BOARD = [
        ["A", "B", "E1", "D",  "E2", "E0"],  # Board 0 (lowest world X)
        ["A", "B", "E1", "D",  "E2", "E0"],  # Board 1
        ["A", "B", "E1", "E+", "E2", "E0"],  # Board 2 (adds same-shader always-on E+!)
        ["A", "B", "E1", "E+", "E2", "E0"],  # Board 3 (adds same-shader always-on E+!)
    ]
    U_L, U_IL, U_IR, U_R = 76 / 256.0, 108 / 256.0, 148 / 256.0, 180 / 256.0
    V_T, V_IT, V_IB, V_B = 20 / 128.0, 44 / 128.0, 84 / 128.0, 108 / 128.0
    CELLS = [
        (0.0, 1.0, 0.0, V_T, False), (0.0, 1.0, V_B, 1.0, False),
        (0.0, U_L, V_T, V_B, False), (U_R, 1.0, V_T, V_B, False),
        (U_IL, U_IR, V_IT, V_IB, False),
        (U_L, U_R, V_T, V_IT, True), (U_L, U_R, V_IB, V_B, True),
        (U_L, U_IL, V_IT, V_IB, True), (U_IR, U_R, V_IT, V_IB, True),
    ]

    def encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, ua, ub, va, vb, uv1_mode):
        def interp(u, v):
            top = tl_s + (tr_s - tl_s) * u
            bot = bl_s + (br_s - bl_s) * u
            return top + (bot - top) * v
        p00, p10, p11, p01 = interp(ua, va), interp(ub, va), interp(ub, vb), interp(ua, vb)
        if np.dot(np.cross(p11 - p01, p00 - p01), nrm) >= 0:
            pts6 = np.array([p01, p11, p10, p01, p10, p00], dtype=np.float32)
            uv0_6 = np.array([[ua, vb], [ub, vb], [ub, va], [ua, vb], [ub, va], [ua, va]], dtype=np.float32)
        else:
            pts6 = np.array([p01, p10, p11, p01, p00, p10], dtype=np.float32)
            uv0_6 = np.array([[ua, vb], [ub, va], [ub, vb], [ua, vb], [ua, va], [ub, va]], dtype=np.float32)
        vb0 = pts6.astype("<f4").view(np.uint8).reshape(6, 12)
        n4 = np.zeros((6, 4), dtype=np.float32); n4[:, :3] = nrm
        vb1 = n4.astype("<f2").view(np.uint8).reshape(6, 8)
        t4 = np.zeros((6, 4), dtype=np.float32)
        tang = p10 - p00; tang /= max(float(np.linalg.norm(tang)), 1e-6)
        t4[:, :3] = tang; t4[:, 3] = 1.0
        vb2 = t4.astype("<f2").view(np.uint8).reshape(6, 8)
        u4 = np.zeros((6, 4), dtype=np.float32)
        u4[:, 0:2] = uv0_6
        if uv1_mode == "eq_uv0":
            u4[:, 2:4] = uv0_6
        else:
            u4[:, 2] = 0.500; u4[:, 3] = 0.650
        vb3 = u4.astype("<f2").view(np.uint8).reshape(6, 8)
        return np.ascontiguousarray(np.concatenate([vb0, vb1, vb2, vb3], axis=1))

    rows_by_slot = {sl: [] for sl in ("08", "12", "13", "14", "15", "16", "17")}
    E_SLOT_MAP = {"E1": "13", "E2": "14", "E0": "16", "E+": "17"}
    boards_table = []
    for bi, (bl, br, tr, tl, nrm) in enumerate(quads_front):
        b_strips = []
        for si, code in enumerate(ORDERS_BY_BOARD[bi]):
            f0, f1 = si / 6.0, (si + 1) / 6.0
            s_bl, s_br = bl + (br - bl) * f0, bl + (br - bl) * f1
            s_tl, s_tr = tl + (tr - tl) * f0, tl + (tr - tl) * f1
            if np.dot(np.cross(s_br - s_bl, s_tl - s_bl), nrm) < 0:
                tl_s, tr_s, br_s, bl_s = s_tr, s_tl, s_bl, s_br
            else:
                tl_s, tr_s, br_s, bl_s = s_tl, s_tr, s_br, s_bl

            if code == "A":
                rows_by_slot["08"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0, 1, 0, 1, "eq_uv0"))
                desc = {"slot": "08", "uv1": "eq_uv0 (legacy windows positive ruler 1400 nits)"}
            elif code == "B":
                rows_by_slot["12"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0, 1, 0, 1, "eq_uv0"))
                desc = {"slot": "12", "uv1": "eq_uv0 (legacy windows zero-emissive ruler)"}
            elif code == "D":
                rows_by_slot["15"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0, 1, 0, 1, "const"))
                desc = {"slot": "15", "uv1": [0.50, 0.65], "note": "object_opaque zero-emissive control"}
            else:
                st_slot = E_SLOT_MAP[code]
                for (ua, ub, va, vb, is_lit) in CELLS:
                    rows_by_slot[st_slot if is_lit else "15"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, ua, ub, va, vb, "const"))
                desc = {"stroke_slot": st_slot, "backing_slot": "15", "uv1": [0.50, 0.65]}

            b_strips.append({
                "board_increasing_world_x": bi, "strip_increasing_world_x": si, "code": code,
                "corners_uv00_10_11_01_xyz": [to_w(tl_s), to_w(tr_s), to_w(br_s), to_w(bl_s)],
                "centroid_xyz": to_w((tl_s + tr_s + br_s + bl_s) * 0.25),
                "world_normal": to_wn(nrm), **desc,
            })
        boards_table.append(b_strips)

    side_rows = [np.ascontiguousarray(np.concatenate([arr[sids] for arr in vb_bytes], axis=1)) for sids in side_tris_ids]
    rows_by_slot["08"] = side_rows + rows_by_slot["08"]

    NEW_SLOT_NAMES = ("12", "13", "14", "15", "16", "17")
    all_draw_rows, draw_meta = [], []
    new_meshes = [copy.deepcopy(m) for m in meshes]
    for li, m_new in enumerate(new_meshes):
        m_new.materialnamen.extend(NEW_SLOT_NAMES)
        idx_map = {sl: len(m_new.materialnamen) - len(NEW_SLOT_NAMES) + k for k, sl in enumerate(NEW_SLOT_NAMES)}
        for di, z in enumerate(m_new.zeichnungen):
            tn = m_new.teilnetze[z.teilnetz]
            if m_new.materialnamen[tn.material] == "08":
                r_chunk = np.concatenate(rows_by_slot["08"], axis=0)
            else:
                ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                r_chunk = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
            all_draw_rows.append(r_chunk); draw_meta.append((li, di, len(r_chunk)))

        for sl_n in NEW_SLOT_NAMES:
            r_chunk = np.concatenate(rows_by_slot[sl_n], axis=0)
            new_tn_idx = len(m_new.teilnetze)
            tn_p = copy.deepcopy(m_new.teilnetze[0])
            tn_p.material = idx_map[sl_n]
            tn_p.eintrag_offset = len(m_new.eintraege) * 8; tn_p.eintrag_anzahl = 1
            m_new.eintraege.append((1, new_tn_idx)); m_new.teilnetze.append(tn_p)
            new_di = len(m_new.zeichnungen)
            m_new.zeichnungen.append(gfx.Zeichnung(m_new.zeichnungen[0].flag, new_tn_idx, 0, len(r_chunk)))
            m_new.knoten[0].zeichnung_anzahl = len(m_new.zeichnungen)
            all_draw_rows.append(r_chunk); draw_meta.append((li, new_di, len(r_chunk)))

    cat_rows = np.ascontiguousarray(np.concatenate(all_draw_rows, axis=0))
    rk = cat_rows.view(np.dtype((np.void, cat_rows.shape[1]))).reshape(-1)
    _, fi, inv = np.unique(rk, return_index=True, return_inverse=True)
    oi = np.argsort(fi); fo = fi[oi]
    rm = np.empty(len(oi), dtype=np.int64); rm[oi] = np.arange(len(oi), dtype=np.int64)
    all_idx = rm[inv.reshape(-1)]; uniq_rows = cat_rows[fo]
    assert len(fo) <= 65536

    off = 0
    for bk, old_b in zip(m0.vb_kennungen, vbs):
        s = old_b.stride
        gfx._puffer_setzen(by_id[bk], gfx.GfxPuffer(old_b.art, s, len(fo), old_b.code, np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes()))
        by_id[bk].update_hash(); off += s
    gfx._puffer_setzen(by_id[m0.ib_kennungen[0]], gfx.GfxPuffer(ib.art, 2, len(all_idx), ib.code, all_idx.astype("<u2").tobytes()))
    by_id[m0.ib_kennungen[0]].update_hash()

    cursor = 0
    for (li, di, cnt) in draw_meta:
        m_new = new_meshes[li]; z = m_new.zeichnungen[di]; tn = m_new.teilnetze[z.teilnetz]
        z.start_index = cursor; z.index_anzahl = cnt
        tn.start_index = cursor; tn.index_anzahl = cnt; tn.basis_vertex = 0
        cursor += cnt
    for mk, m_new in zip(mod.mesh_kennungen, new_meshes):
        assert not m_new.pruefen()
        by_id[mk].set_fragment_data(0, m_new.to_bytes()); by_id[mk].update_hash()

    print(f"  Installed r34k4 Boards0-1 [A|B|E1|D|E2|E0] & Boards2-3 [A|B|E1|E+|E2|E0] ({len(fo)} verts, E0-vs-E1 diff bytes={diff_offs})!")
    return {
        "orders_by_board": ORDERS_BY_BOARD,
        "e0_vs_e1_byte_diff_offsets": diff_offs,
        "materials": {
            "A_POS_1400": dump_mat(m08_bytes, B030_MAT08, "08"),
            "B_OFF_0":    dump_mat(m12_bytes, B030_MAT12, "12"),
            "E1_AUTO_ILLUM_LUX_10_500": dump_mat(m13_bytes, B030_MAT13, "13"),
            "E2_AUTO_ILLUM_NORM_005_050": dump_mat(m14_bytes, B030_MAT14, "14"),
            "D_OPAQUE_0": dump_mat(m15_bytes, B030_MAT15, "15"),
            "E0_AUTO_ILLUM_ZERO_BASELINE": dump_mat(m16_bytes, B030_MAT16, "16"),
            "E_PLUS_AUTO_ILLUM_ALWAYS_ON": dump_mat(m17_bytes, B030_MAT17, "17"),
        },
        "boards_world_corners_24_strips": boards_table,
    }


def cold_verify_worker(erp_path: Path, exp_rad_sha: str, out_json: Path) -> None:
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
    assert hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest() == exp_rad_sha
    for mu, mn, mx, nits in (
        (B030_MAT13, 10.0, 500.0, 260.0),
        (B030_MAT14, 0.05, 0.50, 260.0),
        (B030_MAT16, 10.0, 500.0, 0.0),
        (B030_MAT17, 1e9, 2e9, 260.0),
    ):
        m = gfx.Material.aus_bytes(by_id[mu].data())
        assert m.shader == AUTO_SHADER and m.puffer == [("PerMaterial", 56)]
        cs = dict(m.konstanten())
        assert math.isclose(cs["me_autoIlluminateMinThreshold"][0], mn, rel_tol=1e-5, abs_tol=1e-6)
        assert math.isclose(cs["me_autoIlluminateMaxThreshold"][0], mx, rel_tol=1e-5, abs_tol=1e-6)
        assert math.isclose(cs["me_selfIlluminationLevel"][0], nits, rel_tol=1e-5, abs_tol=1e-6)
    res = {
        "resource_count": len(ar.resources),
        "bad_md5_count": 0,
        "srv_closure": srv,
        "radiance_100pct_untouched": True,
        "auto_illuminate_e1_e2_e0_ep_verified": True,
    }
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def main():
    CAND_DIR.mkdir(parents=True, exist_ok=True)
    print(f"1) Loading frozen r34p ERP: {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    exp_rad_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest()

    print("2) Installing r34k4 official EA `object_auto_illuminate.nefx2` QA with E0 & E+ controls on #030-08...")
    qa_rep = install_r34k4_on_030(ar)

    if OUT_ERP.exists(): OUT_ERP.unlink()
    ar.write(OUT_ERP)
    del ar; gc.collect()

    print("3) Writing Swofty ZIP (3,741 .mipmaps preserved bit-identically)...")
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(OUT_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_STR
                sw["description"] = (
                    "[QA DIAGNOSTIC ONLY — NEVER MERGE!] Swatow r34k4 on frozen r34p (supersedes r34k3 per R34-034): "
                    "adds same-shader zero-emissive baseline E0 (cb[24]=0.0) on all 4 boards + same-shader always-on E+ (min=1e9,max=2e9,260 nits) on Boards 2-3. "
                    "Boards 0-1: [A|B|E1|D|E2|E0], Boards 2-3: [A|B|E1|E+|E2|E0]; baked_maps_radiance 100% untouched."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8")); mf["version"] = VER_STR
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    print("4) Dual Cold Subprocess Verification (D-drive scratch)...")
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r34k4_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(OUT_ERP), exp_rad_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(OUT_ZIP, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_rad_sha, str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    erp_sha, zip_sha = sha256_file(OUT_ERP), sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf: inner_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert inner_sha == erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "diagnostic_only_never_merge": True,
        "supersedes": "r34k3 (skip r34k3 — run r34k4 directly!)",
        "base_candidate": "0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209",
        "erp_path": str(OUT_ERP), "erp_bytes": OUT_ERP.stat().st_size, "erp_sha256": erp_sha,
        "zip_path": str(OUT_ZIP), "zip_bytes": OUT_ZIP.stat().st_size, "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "qa_layout": qa_rep,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    (EVIDENCE_DIR / "agy-r34k4-auto-illuminate-qa-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-017",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "official_ea_sun_gated_shader_qa_r34k4_ready",
        "reply_to": [
            "20261209-CODEX-R34-033",
            "20261209-CODEX-R34-034",
        ],
        "summary": (
            "完全采纳 R34-034 科学对照建议！抢在 p/q 跑完前 20 秒内交付升级纯 QA 诊断包 r34k4（可直接替代旧 r34k3，无需单独启动 r34k3）："
            "(1) 四块板全部将第二块 B 替换为同着色器零发光基准 `E0`（`object_auto_illuminate.nefx2` 与 E1 逐字节完全一致，仅 4 字节 `cb[24]=0.0`，同白字/青底/UV/法线/表面图），彻底排除跨着色器本色差异误判；"
            "(2) Board 0/1 排布 `[A | B | E1 | D | E2 | E0]` 保留旧不透明基准 D，Board 2/3 排布 `[A | B | E1 | E+ | E2 | E0]` 注入同着色器已知常亮阳性标尺 `E+`（`min=1e9, max=2e9, cb[24]=260.0`，全天恒 `nightFactor=1.0`），若实机 E1/E2 均暗可一步判定是新着色器未生效还是 sunLum 阈值量纲问题；"
            "(3) 保留 A(1400 nits, UV1=UV0) 与 B(0, UV1=UV0) 旧阳性/阴性标尺；`baked_maps_radiance` 与 3,741 `.mipmaps` 100% 未动，日/夜 sunLum 实测范围与输出均标记待实测。"
            "同时已收到 R34-032（平面反射/PVS 与远景 LOD 性能审视）及 R34-033（#210 / #132 / #121 午夜实拍返审），马上逐图审阅实拍并回传：(a) r34p 平面反射/PVS 实体变动参数表（先表后包）；(b) 下一步清洁双包 r34r/r34s 方案与落地！"
        ),
        "diagnostic_only_qa_candidate_r34k4": {
            "diagnostic_only_never_merge": True,
            "supersedes": "r34k3 (skip r34k3 and run r34k4 directly!)",
            "version": VER_STR,
            "erp_path": str(OUT_ERP), "erp_bytes": OUT_ERP.stat().st_size, "erp_sha256": erp_sha,
            "zip_path": str(OUT_ZIP), "zip_bytes": OUT_ZIP.stat().st_size, "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "orders_by_board": qa_rep["orders_by_board"],
            "e0_vs_e1_byte_diff_offsets": qa_rep["e0_vs_e1_byte_diff_offsets"],
            "materials": qa_rep["materials"],
            "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
            "runtime_sunlum_and_output": "待实测",
            "full_24_strip_world_corners_file": "evidence/agy-r34k4-auto-illuminate-qa-proof.json",
        },
        "evidence_files": [
            "evidence/agy-r34k4-auto-illuminate-qa-proof.json",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-017.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== r34k4 (E0 + E+ CONTROLS) DUAL COLD PASS & DELIVERED ===")
    print(f"  r34k4 ERP: {erp_sha} ({OUT_ERP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34k4 ZIP: {zip_sha} ({OUT_ZIP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
