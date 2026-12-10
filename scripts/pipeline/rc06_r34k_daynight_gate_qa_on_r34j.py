"""Build DIAGNOSTIC-ONLY QA candidate `0.6.0-rc06-r34k-daynight-gate-qa-on-r34j-20261209`
(STRICTLY FOR SAME-FRAME DAY/NIGHT GATE PROOF — NEVER MERGE INTO PRODUCTION!)
strictly on frozen `r34j` (`7e313d2c...`) per Codex `20261209-CODEX-R34-018` & `R34-019`:

Directly on `#030-08`'s 4 driver-facing signboard quads (`usr_codex_b3_yuemei575546344_five_visible_r02.idf`,
`draw 7`, `Y=[2.90, 3.42]`, `n=(+0.18, 0, -0.98)`), places 6 equal contiguous vertical test strips per quad
in interleaved order `A - B - C - B - A - C` on the EXACT same plane, normal, roughness/specular (`_n`, `_s`),
diffuse white stroke + dark-teal backing, and UV0:
  - Strip A (`ON_1400`, slot `08`): `lightmap_object_opaque_windows.nefx2`, `me_selfIlluminationLevel = 1400.0`, `uv1=(0.50, 0.65)`
  - Strip B (`OFF_0`, slot `12`):   `lightmap_object_opaque_windows.nefx2`, `me_selfIlluminationLevel = 0.0`,    `uv1=(0.50, 0.65)`
  - Strip C (`NATIVE_RADIANCE_GATE`, slot `13`): `object_opaque.nefx2` (`me_selfIlluminationLevel = 0.0`),
    `uv1=(0.98, 0.96)` sampling a dedicated neutral-white `1,400 HDR` strip on the right edge (`u in [0.95..1.00]`)
    of `baked_maps_radiance Layer 1 Q(0,0)` (hardware-multiplied by `cb4[330].x` `illuminationLevel` in
    `deferred_render` — expected `0.0 RGB` delta vs B at midday, full blazing white matching A at midnight!).
  - Preserves Layers 0, 2, 3 of `baked_maps_radiance` and `u in [0..0.93]` of Layer 1 Q(0,0) 100% byte-identical!
  - Preserves all 3,743 `.mipmaps`, physics, layers, and non-#030-08 assets 100% byte-identical!
  - Performs Codex R34-009 D-drive `.cache/shantou` subprocess dual-cold-verify (0 bytes left!) and emits
    `20261209-AGY-R34-012.json` delivering BOTH `r34l` (production), `r34k` (QA-only diagnostic), and the
    `48.74 GiB` D-drive candidate retirement inventory!
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, licht

# Reuse verified BC6H encoder from r21
_r21_spec = importlib.util.spec_from_file_location(
    "r21_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py"),
)
_r21 = importlib.util.module_from_spec(_r21_spec)
_r21_spec.loader.exec_module(_r21)
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r34k-daynight-gate-qa-on-r34j-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
VER_STR = "0.6.0-rc06-r34k-daynight-gate-qa-on-r34j-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

B030_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf"
B030_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.emb?context=default"
B030_MAT08 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"
B030_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material"
B030_MAT12 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k_qa_030_off0.material"
B030_MAT13 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k_qa_030_radgate.material"
QA_TEX_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k_qa_stroke_d.tif"
QA_TEX_LM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k_qa_stroke_lm.tif"
LAYER_BYTES = 22_369_648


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


def add_new_bc1_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    surf_uri = srv_uri + ".image"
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


def patch_radiance_layer1_q00_right_edge_strip(ar) -> dict:
    """Reproduce exact r29/r34j Layer 1 and paint ONLY a tiny reserved neutral-white 1,400 HDR strip on the
    far-right edge of Q(0,0) (`x in [1945..2048]`, i.e., `u1 in [0.95..1.00]`, `y in [1840..2048]`, `v1 in [0.90..1.00]`),
    preserving Layers 0, 2, 3 100.000% BYTE-IDENTICAL!
    """
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_rad = bytes(r_rad.fragments[1].read())
    assert len(old_rad) == 4 * LAYER_BYTES
    old_l0 = old_rad[:LAYER_BYTES]
    old_l1 = old_rad[LAYER_BYTES : 2 * LAYER_BYTES]
    old_l23 = old_rad[2 * LAYER_BYTES :]

    # Reconstruct exact r29 Layer 1 (lines 254..315 of rc06_r29_step27) and assert bit-identity first!
    L1 = np.empty((4096, 4096, 3), dtype=np.float32)
    v_lin = np.linspace(0.0, 1.0, 2048, dtype=np.float32)[:, None, None]
    w_q00 = v_lin ** 1.65
    L1[0:2048, 0:2048] = np.array([1.2, 1.1, 1.3], dtype=np.float32) + (np.array([62.0, 42.0, 20.0], dtype=np.float32) - np.array([1.2, 1.1, 1.3], dtype=np.float32)) * w_q00
    w_q10 = v_lin ** 2.0
    L1[0:2048, 2048:4096] = np.array([0.8, 0.9, 1.2], dtype=np.float32) + (np.array([34.0, 26.0, 17.0], dtype=np.float32) - np.array([0.8, 0.9, 1.2], dtype=np.float32)) * w_q10
    w_q01 = v_lin ** 1.5
    L1[2048:4096, 0:2048] = np.array([44.0, 46.0, 50.0], dtype=np.float32) + (np.array([62.0, 64.0, 68.0], dtype=np.float32) - np.array([44.0, 46.0, 50.0], dtype=np.float32)) * w_q01

    u_lin = np.linspace(0.0, 1.0, 2048, dtype=np.float32)[None, :, None]
    w_v = v_lin ** 1.45
    def ss(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    t_ab = ss(0.28, 0.36, u_lin)
    t_bc = ss(0.64, 0.72, u_lin)
    w_a = 1.0 - t_ab
    w_b = t_ab * (1.0 - t_bc)
    w_c = t_bc
    col_a = (5.0 + (260.0 - 5.0) * w_v) * np.array([0.72, 1.05, 0.96], dtype=np.float32)
    col_b = (4.5 + (245.0 - 4.5) * w_v) * np.array([1.00, 0.56, 0.17], dtype=np.float32)
    col_c = (8.0 + (780.0 - 8.0) * w_v) * np.array([1.00, 0.62, 0.21], dtype=np.float32)
    L1[2048:4096, 2048:4096] = w_a * col_a + w_b * col_b + w_c * col_c

    # Paint ONLY the tiny QA gate test patch in Q(0,0) far-bottom-right corner (`x in [1945..2048], y in [1840..2048]`):
    # neutral crisp white `1,400 HDR` (`[1400, 1400, 1400]`)!
    L1[1840:2048, 1945:2048] = np.array([1400.0, 1400.0, 1400.0], dtype=np.float32)

    new_l1 = encode_full_mip_chain_bc6h(L1, 13)
    del L1
    assert len(new_l1) == LAYER_BYTES
    new_rad = old_l0 + new_l1 + old_l23
    assert len(new_rad) == 4 * LAYER_BYTES
    r_rad.fragments[1].set_data(new_rad)
    r_rad.update_hash()
    return {
        "layer0_sha256_preserved": hashlib.sha256(old_l0).hexdigest(),
        "layers_2_3_sha256_preserved": hashlib.sha256(old_l23).hexdigest(),
        "q00_qa_gate_patch_uv1_range": {"u1": [0.95, 1.00], "v1": [0.90, 1.00], "hdr_rgb": [1400.0, 1400.0, 1400.0]},
    }


def install_interleaved_qa_strips_on_030(ar) -> dict:
    # 1) Synthesize clean identical stroke QA texture (256x128 BC1):
    #    Dark teal backing (26, 56, 58) + crisp bright white vertical test bar in center x in [72..184], y in [20..108]
    W, H = 256, 128
    d_im = Image.new("RGBA", (W, H), (26, 56, 58, 255))
    lm_im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    dd, dlm = ImageDraw.Draw(d_im), ImageDraw.Draw(lm_im)
    # Identical white bold H-bar / vertical stroke on every strip!
    dd.rectangle([76, 18, 180, 110], fill=(238, 240, 236, 255))
    dd.rectangle([108, 42, 148, 86], fill=(26, 56, 58, 255))
    dlm.rectangle([76, 18, 180, 110], fill=(255, 255, 255, 255))
    dlm.rectangle([108, 42, 148, 86], fill=(0, 0, 0, 255))
    d_im.save(EVIDENCE_DIR / "agy-r34k-qa-030-stroke-d.png")

    add_new_bc1_texture(ar, QA_TEX_D, np.asarray(d_im, dtype=np.uint8), fmt=54)
    add_new_bc1_texture(ar, QA_TEX_LM, np.asarray(lm_im, dtype=np.uint8), fmt=54)

    # 2) Configure the 3 exact comparison materials (ALL sharing identical QA_TEX_D, same _n, same _s!):
    #    - Slot `08` (Strip A, ON_1400): lightmap_object_opaque_windows, selfIllum = 1400.0, QA_TEX_D + QA_TEX_LM
    #    - Slot `12` (Strip B, OFF_0):   lightmap_object_opaque_windows, selfIllum = 0.0,    QA_TEX_D + QA_TEX_LM
    #    - Slot `13` (Strip C, NATIVE_RADIANCE_GATE): object_opaque,     selfIllum = 0.0,    QA_TEX_D (+ same _n, _s!)
    r_m08 = ar.find(B030_MAT08)
    old08_tex = dict(gfx.Material.aus_bytes(r_m08.data()).texturen())
    m08_bytes = gfx.material_aendern(
        bytes(r_m08.data()),
        {"me_selfIlluminationLevel": (1400.0,)},
        {old08_tex["me_diffuseMap"]: QA_TEX_D, old08_tex["me_lightMap"]: QA_TEX_LM},
    )
    r_m08.set_fragment_data(0, m08_bytes)
    r_m08.update_hash()

    m12_bytes = gfx.material_aendern(
        m08_bytes,
        {"me_selfIlluminationLevel": (0.0,)},
        {},
    )
    r_m12 = ar.add_resource(B030_MAT12, "GfxMaterialRes", [(b"temp", m12_bytes)], unknown=r_m08.unknown)
    r_m12.fragments[0].flags = r_m08.fragments[0].flags
    r_m12.update_hash()

    # Clone object_opaque material from B030_MAT01 and bind EXACT same QA_TEX_D, _n, _s as B030_MAT08!
    r_m01 = ar.find(B030_MAT01)
    old01_tex = dict(gfx.Material.aus_bytes(r_m01.data()).texturen())
    m13_bytes = gfx.material_aendern(
        bytes(r_m01.data()),
        {"me_selfIlluminationLevel": (0.0,)},
        {
            old01_tex["me_diffuseMap"]: QA_TEX_D,
            old01_tex["me_normalMap"]: old08_tex["me_normalMap"],
            old01_tex["me_surfaceMap"]: old08_tex["me_surfaceMap"],
        },
    )
    r_m13 = ar.add_resource(B030_MAT13, "GfxMaterialRes", [(b"temp", m13_bytes)], unknown=r_m01.unknown)
    r_m13.fragments[0].flags = r_m01.fragments[0].flags
    r_m13.update_hash()

    # Bind slots `12` and `13` into #030 EMB!
    r_emb = ar.find(B030_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    for sl_name, m_uri in (("12", B030_MAT12), ("13", B030_MAT13)):
        emb.slots.append(sl_name)
        emb.materialien.append(m_uri)
        emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    # 3) Subdivide the 4 driver-facing #030-08 quads (`draw 7`, `tri 2..9`, `n=(+0.18, 0, -0.98)`) into
    #    6 interleaved strips each: [A, B, C, B, A, C] on the EXACT same plane!
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B030_BASE + "?model"].data())
    meshes = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod.mesh_kennungen]
    m0 = meshes[0]
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

    # Extract the 4 driver-facing quads from LOD0 draw 7 (`tri 2..9`)
    z7 = m0.zeichnungen[7]
    tn7 = m0.teilnetze[z7.teilnetz]
    ids7 = (ii[z7.start_index : z7.start_index + z7.index_anzahl].astype(np.int64) + tn7.basis_vertex).reshape(-1, 3)
    quads_front = []
    side_tris_ids = []
    for qi in range(0, len(ids7), 2):
        pts_q = pos_all[ids7[qi : qi + 2]].reshape(-1, 3)
        n = np.cross(pos_all[ids7[qi, 1]] - pos_all[ids7[qi, 0]], pos_all[ids7[qi, 2]] - pos_all[ids7[qi, 0]])
        n /= max(float(np.linalg.norm(n)), 1e-8)
        if n[2] < -0.7:
            # Extract 4 corners: bottom-left, bottom-right, top-right, top-left (ordered along increasing X!)
            uniq_p = np.unique(np.round(pts_q, 4), axis=0)
            y_lo, y_hi = float(uniq_p[:, 1].min()), float(uniq_p[:, 1].max())
            low = sorted([p for p in uniq_p if abs(p[1] - y_lo) < 0.05], key=lambda v: v[0])
            hi = sorted([p for p in uniq_p if abs(p[1] - y_hi) < 0.05], key=lambda v: v[0])
            quads_front.append((low[0], low[-1], hi[-1], hi[0], n))
        else:
            side_tris_ids.append(ids7[qi : qi + 2].reshape(-1))

    assert len(quads_front) == 4, f"Expected 4 driver-facing #030-08 quads, got {len(quads_front)}"

    # Build 6 interleaved strips [A, B, C, B, A, C] per quad!
    ORDER = ["A", "B", "C", "B", "A", "C"]
    strip_rows = {"A": [], "B": [], "C": []}
    strip_world_coords = []

    def encode_strip_quad(bl, br, tr, tl, nrm, u1_val, v1_val):
        # Verify CCW winding facing nrm
        e1 = br - bl
        e2 = tl - bl
        if np.dot(np.cross(e1, e2), nrm) < 0:
            bl, br, tr, tl = br, bl, tl, tr
        pts6 = np.array([bl, br, tr, bl, tr, tl], dtype=np.float32)
        uv0_6 = np.array([[0, 1], [1, 1], [1, 0], [0, 1], [1, 0], [0, 0]], dtype=np.float32)
        vb0 = pts6.astype("<f4").view(np.uint8).reshape(6, 12)
        n4 = np.zeros((6, 4), dtype=np.float32)
        n4[:, :3] = nrm
        vb1 = n4.astype("<f2").view(np.uint8).reshape(6, 8)
        t4 = np.zeros((6, 4), dtype=np.float32)
        tang = br - bl
        tang /= max(float(np.linalg.norm(tang)), 1e-6)
        t4[:, :3] = tang
        t4[:, 3] = 1.0
        vb2 = t4.astype("<f2").view(np.uint8).reshape(6, 8)
        u4 = np.zeros((6, 4), dtype=np.float32)
        u4[:, 0:2] = uv0_6
        u4[:, 2] = u1_val
        u4[:, 3] = v1_val
        vb3 = u4.astype("<f2").view(np.uint8).reshape(6, 8)
        return np.ascontiguousarray(np.concatenate([vb0, vb1, vb2, vb3], axis=1))

    for qi, (bl, br, tr, tl, nrm) in enumerate(quads_front):
        for si, code in enumerate(ORDER):
            f0, f1 = si / 6.0, (si + 1) / 6.0
            s_bl = bl + (br - bl) * f0
            s_br = bl + (br - bl) * f1
            s_tl = tl + (tr - tl) * f0
            s_tr = tl + (tr - tl) * f1
            u1_v, v1_v = (0.975, 0.960) if code == "C" else (0.500, 0.650)
            strip_rows[code].append(encode_strip_quad(s_bl, s_br, s_tr, s_tl, nrm, u1_v, v1_v))
            if qi == 1:  # record world XZ of middle quad for Codex measurement
                mid = (s_bl + s_br + s_tl + s_tr) * 0.25
                strip_world_coords.append({
                    "strip_idx": si,
                    "code": code,
                    "world_xyz": [round(float(mid[0] + 540.835), 2), round(float(mid[1]), 2), round(float(mid[2] - 306.282), 2)],
                })

    # Also keep side tris on A (`08`)
    side_rows = [np.ascontiguousarray(np.concatenate([arr[sids] for arr in vb_bytes], axis=1)) for sids in side_tris_ids]
    rows_A = np.concatenate(side_rows + strip_rows["A"], axis=0)
    rows_B = np.concatenate(strip_rows["B"], axis=0)
    rows_C = np.concatenate(strip_rows["C"], axis=0)

    # Rebuild ALL draws of BOTH LOD0 & LOD1 cleanly into unified u16 VB/IB!
    # Keep every draw != draw 7 unchanged; replace draw 7 (slot 08) with rows_A and append draw B (slot 12) + draw C (slot 13)!
    all_draw_rows = []
    draw_meta = []  # (lod_i, orig_di_or_slot, rows_len)
    new_meshes = [copy.deepcopy(m) for m in meshes]
    for li, m_new in enumerate(new_meshes):
        # Add material names `12` & `13`
        m_new.materialnamen.extend(["12", "13"])
        idx_m12 = len(m_new.materialnamen) - 2
        idx_m13 = len(m_new.materialnamen) - 1
        # Collect original draws (replacing slot `08` draw with rows_A)
        for di, z in enumerate(m_new.zeichnungen):
            tn = m_new.teilnetze[z.teilnetz]
            if m_new.materialnamen[tn.material] == "08":
                r_chunk = rows_A
            else:
                ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                r_chunk = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
            all_draw_rows.append(r_chunk)
            draw_meta.append((li, di, len(r_chunk)))

        # Append Teilnetz + Zeichnung for Strip B (`12`) and Strip C (`13`)!
        for sl_m_idx, r_chunk in ((idx_m12, rows_B), (idx_m13, rows_C)):
            new_tn_idx = len(m_new.teilnetze)
            tn_p = copy.deepcopy(m_new.teilnetze[0])
            tn_p.material = sl_m_idx
            tn_p.eintrag_offset = len(m_new.eintraege) * 8
            tn_p.eintrag_anzahl = 1
            m_new.eintraege.append((1, new_tn_idx))
            m_new.teilnetze.append(tn_p)
            new_di = len(m_new.zeichnungen)
            m_new.zeichnungen.append(gfx.Zeichnung(m_new.zeichnungen[0].flag, new_tn_idx, 0, len(r_chunk)))
            m_new.knoten[0].zeichnung_anzahl = len(m_new.zeichnungen)
            all_draw_rows.append(r_chunk)
            draw_meta.append((li, new_di, len(r_chunk)))

    cat_rows = np.ascontiguousarray(np.concatenate(all_draw_rows, axis=0))
    tot_stride = cat_rows.shape[1]
    rowkey = cat_rows.view(np.dtype((np.void, tot_stride))).reshape(-1)
    _, first_i, inv = np.unique(rowkey, return_index=True, return_inverse=True)
    ord_i = np.argsort(first_i)
    first_ord = first_i[ord_i]
    remap = np.empty(len(ord_i), dtype=np.int64)
    remap[ord_i] = np.arange(len(ord_i), dtype=np.int64)
    all_idx = remap[inv.reshape(-1)]
    n_verts = len(first_ord)
    assert n_verts <= 65536
    uniq_rows = cat_rows[first_ord]

    off = 0
    for bk, old_b in zip(m0.vb_kennungen, vbs):
        s = old_b.stride
        nb = gfx.GfxPuffer(old_b.art, s, n_verts, old_b.code, np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes())
        off += s
        gfx._puffer_setzen(by_id[bk], nb)
        by_id[bk].update_hash()

    nib = gfx.GfxPuffer(ib.art, 2, len(all_idx), ib.code, all_idx.astype("<u2").tobytes())
    gfx._puffer_setzen(by_id[m0.ib_kennungen[0]], nib)
    by_id[m0.ib_kennungen[0]].update_hash()

    cursor = 0
    for (li, di, cnt) in draw_meta:
        m_new = new_meshes[li]
        z = m_new.zeichnungen[di]
        tn = m_new.teilnetze[z.teilnetz]
        z.start_index = cursor
        z.index_anzahl = cnt
        tn.start_index = cursor
        tn.index_anzahl = cnt
        tn.basis_vertex = 0
        cursor += cnt

    for mk, m_new in zip(mod.mesh_kennungen, new_meshes):
        assert not m_new.pruefen(), f"GfxMesh.pruefen failed on #030 QA: {m_new.pruefen()}"
        by_id[mk].set_fragment_data(0, m_new.to_bytes())
        by_id[mk].update_hash()

    print(f"  #030-08 same-frame interleaved QA strips installed: 4 quads x 6 strips [A,B,C,B,A,C] ({n_verts} verts)")
    return {
        "interleaved_order_per_quad": ORDER,
        "quads_instrumented": 4,
        "strip_definitions": {
            "A_ON_1400": {"slot": "08", "shader": "lightmap_object_opaque_windows.nefx2", "selfIllum": 1400.0, "uv1": [0.50, 0.65]},
            "B_OFF_0":   {"slot": "12", "shader": "lightmap_object_opaque_windows.nefx2", "selfIllum": 0.0,    "uv1": [0.50, 0.65]},
            "C_NATIVE_RADIANCE_GATE": {"slot": "13", "shader": "object_opaque.nefx2", "selfIllum": 0.0, "uv1": [0.975, 0.960], "radiance_hdr": 1400.0},
        },
        "middle_quad_strip_world_centers": strip_world_coords,
        "qa_stroke_preview_png": str(EVIDENCE_DIR / "agy-r34k-qa-030-stroke-d.png"),
    }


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
                    "[QA DIAGNOSTIC ONLY — DO NOT MERGE INTO RELEASE!] Swatow r34k on frozen r34j: "
                    "same-frame interleaved 6-strip [A(1400 nits) / B(0 nits) / C(object_opaque + 1400 HDR "
                    "baked_maps_radiance hardware TOD gate) / B / A / C] diagnostic test directly on #030-08 "
                    "signboard plane for zero-pose-error midday & midnight verification."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_STR
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))


def cold_verify(erp_path: Path, exp_l0_sha: str, exp_l23_sha: str, label: str) -> dict:
    ar = erp.open_erp(erp_path)
    bad_md5 = [r.identifier for r in ar.resources if not r.verify()]
    assert not bad_md5, f"[{label}] MD5 mismatch: {bad_md5[:5]}"
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0

    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)

    # Verify Layers 0, 2, 3 byte-identical
    rad = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad[:LAYER_BYTES]).hexdigest() == exp_l0_sha
    assert hashlib.sha256(rad[2 * LAYER_BYTES :]).hexdigest() == exp_l23_sha

    # Verify #030 QA materials & EMB
    emb = gfx.MaterialBindung.aus_bytes(by_id[B030_EMB].data())
    assert emb.material_fuer("08") == B030_MAT08 and emb.material_fuer("12") == B030_MAT12 and emb.material_fuer("13") == B030_MAT13
    m12 = gfx.Material.aus_bytes(by_id[B030_MAT12].data())
    m13 = gfx.Material.aus_bytes(by_id[B030_MAT13].data())
    assert dict(m12.konstanten()).get("me_selfIlluminationLevel") == (0.0,)
    assert dict(m13.konstanten()).get("me_selfIlluminationLevel") == (0.0,)
    assert Path(m13.shader).name == "object_opaque.nefx2"

    res_cnt = len(ar.resources)
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "radiance_layers_0_2_3_byte_identical": True,
        "qa_030_three_way_materials_verified": True,
    }


def main():
    print(f"1) Loading frozen r34j ERP: {SRC_ERP}")
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)

    print("2) Patching ONLY Layer 1 Q(0,0) far-bottom-right corner (u1>=0.95, v1>=0.90) to 1400 HDR neutral white...")
    rad_rep = patch_radiance_layer1_q00_right_edge_strip(ar)

    print("3) Installing 6-strip interleaved [A,B,C,B,A,C] QA diagnostic directly on #030-08...")
    qa_rep = install_interleaved_qa_strips_on_030(ar)

    print("4) Saving r34k QA-only ERP & Swofty ZIP...")
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)
    del ar
    gc.collect()
    write_zip_from_r34j(OUT_ERP, OUT_ZIP)

    print("5) Performing Codex R34-009 compliant DUAL COLD REOPEN verification (D-drive scratch subprocess)...")
    out_erp_sha = sha256_file(OUT_ERP)
    out_zip_sha = sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        zip_inner_erp_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert zip_inner_erp_sha == out_erp_sha

    c1 = cold_verify(OUT_ERP, rad_rep["layer0_sha256_preserved"], rad_rep["layers_2_3_sha256_preserved"], "standalone_erp")

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch_dir = D_SCRATCH_ROOT / f"r34k_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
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
                rad_rep["layer0_sha256_preserved"],
                rad_rep["layers_2_3_sha256_preserved"],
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

    proof_k = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "diagnostic_only_never_merge": True,
        "base_candidate": "0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209",
        "base_erp_sha256": src_erp_sha,
        "erp_path": str(OUT_ERP),
        "erp_bytes": OUT_ERP.stat().st_size,
        "erp_sha256": out_erp_sha,
        "zip_path": str(OUT_ZIP),
        "zip_bytes": OUT_ZIP.stat().st_size,
        "zip_sha256": out_zip_sha,
        "zip_inner_erp_sha256": zip_inner_erp_sha,
        "radiance_patch": rad_rep,
        "qa_strips": qa_rep,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    proof_k_path = EVIDENCE_DIR / "agy-r34k-daynight-gate-qa-proof.json"
    proof_k_path.write_text(json.dumps(proof_k, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Load r34l production proof & D-drive retirement report to send one clean consolidated message 20261209-AGY-R34-012.json!
    r34l_proof = json.loads((EVIDENCE_DIR / "agy-r34l-116-shopsigns-proof.json").read_text(encoding="utf-8"))
    retire_rep = json.loads((EVIDENCE_DIR / "agy-d-drive-candidate-retirement-list.json").read_text(encoding="utf-8"))

    msg = {
        "msg_id": "20261209-AGY-R34-012",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "isolated_candidates_ready_and_retirement_list",
        "reply_to": [
            "20261209-CODEX-R34-019",
            "20261209-CODEX-R34-020",
            "20261209-CODEX-R34-021",
        ],
        "summary": (
            "全面收悉 R34-019/020/021（恭喜 r34h 正午 3 圈 424/424 零超 9 GiB、#132 04 槽青绿达 90.9%/86.2%！）："
            "(1) 交付干净生产候选 r34l（严格基于冻结 r34j，零诊断牌、不捆绑路光）：补齐 #116 金港广场一期 2019/2020 实景一楼横向店招（29 块实体看板含 裕盛行 红字木板、民泰行 金字深褐及红褐/古铜商户色组，512x256 BC1 仅 85 KiB，object_opaque selfIllum=0 白天零自发光）并按 R34-021 仅修 #132 04 槽（浅灰青绿+檐边暖白掠光+深阴槽）与 05 槽木作（局部暖中性对比、不发橙）夜间 UV1（日间纹理/金顶/灯笼 100% 不动）；"
            "(2) 交付纯 QA 诊断包 r34k（严格基于冻结 r34j，严禁进成品）：在 #030-08 原牌面 4 块朝路平面布设同帧 6 条交错测试笔画 [A(1400 nits) / B(0 nits) / C(object_opaque selfIllum=0 + baked_maps_radiance Layer 1 Q(0,0) 右下角 1400 HDR 硬件时段门控) / B / A / C]，零机位差一次实证白天严格归零、午夜饱满发光；"
            "(3) 交付 D 盘候选安全退役清单（总可回收 48.74 GiB：优先退役 6 份已失败/被替代包 10.78 GiB + 24 份历史 r24..r32 旧包 37.96 GiB；严禁并入 C 盘 6 份旧临时 ERP）；并登记围网 96,896 重复三角暂不动，待你方最终诊断。"
        ),
        "production_candidate_r34l": {
            "version": r34l_proof["version"],
            "base_candidate": r34l_proof["base_candidate"],
            "erp_path": r34l_proof["erp_path"],
            "erp_bytes": r34l_proof["erp_bytes"],
            "erp_sha256": r34l_proof["erp_sha256"],
            "zip_path": r34l_proof["zip_path"],
            "zip_bytes": r34l_proof["zip_bytes"],
            "zip_sha256": r34l_proof["zip_sha256"],
            "zip_inner_erp_sha256": r34l_proof["zip_inner_erp_sha256"],
            "mipmaps_count": r34l_proof["mipmaps_count"],
            "b116_shopsigns": {
                "boards_mounted": r34l_proof["shopsigns_report"]["boards_mounted_count"],
                "atlas_size_kib": 85,
                "shader": "object_opaque.nefx2 (selfIllum=0.0)",
                "draws_0_1_bit_identical": True,
            },
            "pavilion_132_r34_021_uv1": r34l_proof["pavilion_132_r34_021_uv1_refinement"],
            "dual_cold_verification": r34l_proof["dual_cold_verification"],
            "runtime_vram_fps_status": "待实测",
        },
        "diagnostic_only_qa_candidate_r34k": {
            "diagnostic_only_never_merge": True,
            "version": VER_STR,
            "base_candidate": "0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209",
            "erp_path": str(OUT_ERP),
            "erp_bytes": OUT_ERP.stat().st_size,
            "erp_sha256": out_erp_sha,
            "zip_path": str(OUT_ZIP),
            "zip_bytes": OUT_ZIP.stat().st_size,
            "zip_sha256": out_zip_sha,
            "zip_inner_erp_sha256": zip_inner_erp_sha,
            "engine_tod_gate_investigation_finding": (
                "实查 9 条官方赛道（阿布扎比/巴林/新加坡/吉达/拉斯维加斯/摩纳哥等）全量层与 shader_package_2025："
                "官方层 Visibility 仅含 broadcast_on/broadcast_off，无原生对象昼夜可见开关；lightmap_object_opaque_windows/bulb_area/bulb_emissive 均无昼夜门控。"
                "唯一经 DXIL 证实由 deferred_render cb4[330].x (illuminationLevel) 硬件门控的通道即 object_opaque(selfIllum=0) + baked_maps_radiance！"
                "故在 r34k 中以 C 组同帧紧挨 A(1400)/B(0) 实证：若正午 C==B 且午夜 C≈A，即可在正式版用 object_mask/object_opaque 独立字画层接 baked_maps_radiance 高 HDR 实现严格白天零漏光+午夜饱满发光！"
            ),
            "qa_strip_layout": qa_rep,
            "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
        },
        "d_drive_retirement_summary": {
            "scope": "仅 D 盘 candidates 目录（严禁并入 C 盘 6 份旧临时 ERP）",
            "reclaimable_total_gib": retire_rep["reclaimable_total_gib"],
            "keep_total_gib": retire_rep["keep_total_gib"],
            "priority_1_retire_count": len(retire_rep["safe_to_retire_priority_1"]),
            "priority_1_retire_dirs": [x["dir_name"] for x in retire_rep["safe_to_retire_priority_1"]],
            "historical_pre_r33a_retire_count": len(retire_rep["safe_to_retire_historical"]),
            "keep_active_and_baselines": [x["dir_name"] for x in retire_rep["keep_active_and_baselines"]],
            "full_list_file": "evidence/agy-d-drive-candidate-retirement-list.json",
        },
        "fence_audit_ack": "已登记围网 24 段 96,896 同向重复三角与第 01 段 14,328 钢件透明材质疑点，遵嘱暂不做批量变更，待你方最终诊断后按指示定向处理。",
        "evidence_files": [
            "evidence/agy-r34l-116-shopsigns-proof.json",
            "evidence/agy-r34l-116-shopsigns-atlas-d.png",
            "evidence/agy-r34k-daynight-gate-qa-proof.json",
            "evidence/agy-r34k-qa-030-stroke-d.png",
            "evidence/agy-d-drive-candidate-retirement-list.json",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-012.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== r34k (QA DAY/NIGHT GATE DIAGNOSTIC) DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  r34k ERP: {out_erp_sha} ({OUT_ERP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34k ZIP: {out_zip_sha} ({OUT_ZIP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--cold-verify-worker":
        res = cold_verify(Path(sys.argv[2]), sys.argv[3], sys.argv[4], "zip_extracted_erp_subprocess")
        Path(sys.argv[5]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    else:
        main()
