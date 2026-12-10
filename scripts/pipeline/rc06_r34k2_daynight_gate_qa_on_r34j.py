"""Build corrected DIAGNOSTIC-ONLY QA candidate `0.6.0-rc06-r34k2-daynight-gate-qa-on-r34j-20261209`
(STRICTLY FOR SAME-FRAME DAY/NIGHT GATE PROOF — NEVER MERGE INTO PRODUCTION!)
strictly on frozen `r34j` (`7e313d2c...`) per Codex `20261209-CODEX-R34-023` & `R34-024`:

Fixes ALL issues flagged in R34-023 & R34-024:
1. Restores the 2 shared `core_assets/street_furniture/lightpole_lrg_01_{n,s}` images & SRVs byte-for-byte
   from frozen `r34i` (`227f842f...`) and drops their 2 `.mipmaps` mappings from the ZIP (`3,743 -> 3,741`).
2. Fixes `slot 13` (`object_opaque.nefx2`) `me_diffuseTint` from inherited `(0.16, 0.24, 0.22)` to EXACT
   `(1.0, 1.0, 1.0)` matching `A` (`slot 08`) and `B` (`slot 12`), sharing identical `me_diffuseMap`,
   `me_normalMap`, `me_surfaceMap`, and all matching material constants (full side-by-side table disclosed!).
3. Aligns the white `口` stroke on `usr_r34k_qa_stroke_{d,lm}.tif` (`256x128` BC1) to EXACT `4x4` BC1 block
   boundaries (`x in [76..180), y in [20..108)`, inner hole `x in [108..148), y in [44..84)`) for zero BC1
   block bleed!
4. Installs 6 interleaved strips per quad (`4 boards x 6 strips = 24 strips`) across BOTH LOD0 & LOD1 in
   order `[A | B | C1 | D | C0 | B]`:
   - `A`  (slot 08, `lightmap_object_opaque_windows`, `selfIllum=1400`, `uv1=(0.50,0.65)`): lit stroke control
   - `B`  (slot 12, `lightmap_object_opaque_windows`, `selfIllum=0.0`,  `uv1=(0.50,0.65)`): dark control
   - `C1` (slot 13, `object_opaque`, `selfIllum=0.0`, `diffuseTint=(1,1,1)`): EXACT coplanar non-overlapping
     9-quad partition where ONLY the 4 white `口` stroke bars use `UV1=(0.975, 0.960)` (`1400 HDR` Layer 1
     hardware TOD gate) while the 4 outer cyan borders & 1 center cyan hole keep `UV1=(0.500, 0.650)` matching B/D!
   - `D`  (slot 13, `object_opaque`, `selfIllum=0.0`, `diffuseTint=(1,1,1)`): same-shader dark control at
     `UV1=(0.500, 0.650)` (exact same shader, paint, normal, surface, roughness as C1/C0!)
   - `C0` (slot 13, `object_opaque`, `selfIllum=0.0`, `diffuseTint=(1,1,1)`): full-strip `UV1=(0.975, 0.960)`
     upper reference!
5. Computes ALL 4 boards x 6 strips exact world corners (`corners_uv00_10_11_01_xyz`, `centroid`, `normal`, `uv1`)
   using the ACTUAL `#030` `WOInstances` 4x4 matrix (including the ~19.45 deg rotation!).
6. Dual-cold-verifies via D-drive `.cache/shantou` child subprocess (0 residual bytes!) and sends
   `20261209-AGY-R34-013.json` superseding `r34k` AND proactively warning Codex NOT to deploy `r34l` (clean
   `r34m` fixing `r34l` + `#210` R34-022 follows immediately!).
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

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, licht, pkg

_r21_spec = importlib.util.spec_from_file_location(
    "r21_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py"),
)
_r21 = importlib.util.module_from_spec(_r21_spec)
_r21_spec.loader.exec_module(_r21)
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
R34I_ERP = PLAYTEST_DIR / "candidates/rc06-r34i-lossless-26m-vshare-on-r34h-20261209/shantou_n_dev.erp"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r34k2-daynight-gate-qa-on-r34j-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
VER_STR = "0.6.0-rc06-r34k2-daynight-gate-qa-on-r34j-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

B030_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf"
B030_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.emb?context=default"
B030_MAT08 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"
B030_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material"
B030_MAT12 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k2_qa_030_off0.material"
B030_MAT13 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r34k2_qa_030_opaque.material"
QA_TEX_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k2_qa_stroke_d.tif"
QA_TEX_LM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34k2_qa_stroke_lm.tif"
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


def restore_lightpole_lrg_01_from_r34i(ar) -> dict:
    """Restore core_assets/street_furniture/lightpole_lrg_01_{n,s} SRVs & images byte-for-byte from frozen r34i."""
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
            assert r_dst is not None, f"Missing target resource {r_i.identifier}"
            # Inline r34i surface has 2 fragments vs streamed r34j 3 fragments — restore exact fragment list!
            r_dst.fragments = r_dst.fragments[: len(r_i.fragments)]
            for fi, src_f in enumerate(r_i.fragments):
                r_dst.fragments[fi].name = src_f.name
                r_dst.fragments[fi].flags = src_f.flags
                r_dst.set_fragment_data(fi, src_f.read())
            r_dst.unknown = r_i.unknown
            r_dst.update_hash()
            restored.append({
                "identifier": r_i.identifier,
                "resource_type": r_i.resource_type,
                "restored_sha256": hashlib.sha256(r_dst.data()).hexdigest(),
                "orig_r34i_sha256": hashlib.sha256(r_i.data()).hexdigest(),
            })
            assert restored[-1]["restored_sha256"] == restored[-1]["orig_r34i_sha256"]
    del ar_i
    gc.collect()
    assert len(restored) == 4, f"Expected 4 restored resources (2 SRVs + 2 images), got {len(restored)}"
    print(f"  Restored 4 lightpole_lrg_01_{{n,s}} resources byte-identically from r34i!")
    return {"restored_count": len(restored), "resources": restored, "dropped_mipmaps_files": sorted(DROP_MIPMAPS_SRCS)}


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
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_rad = bytes(r_rad.fragments[1].read())
    assert len(old_rad) == 4 * LAYER_BYTES
    old_l0 = old_rad[:LAYER_BYTES]
    old_l23 = old_rad[2 * LAYER_BYTES :]

    L1 = np.empty((4096, 4096, 3), dtype=np.float32)
    v_lin = np.linspace(0.0, 1.0, 2048, dtype=np.float32)[:, None, None]
    L1[0:2048, 0:2048] = np.array([1.2, 1.1, 1.3], dtype=np.float32) + (np.array([62.0, 42.0, 20.0], dtype=np.float32) - np.array([1.2, 1.1, 1.3], dtype=np.float32)) * (v_lin ** 1.65)
    L1[0:2048, 2048:4096] = np.array([0.8, 0.9, 1.2], dtype=np.float32) + (np.array([34.0, 26.0, 17.0], dtype=np.float32) - np.array([0.8, 0.9, 1.2], dtype=np.float32)) * (v_lin ** 2.0)
    L1[2048:4096, 0:2048] = np.array([44.0, 46.0, 50.0], dtype=np.float32) + (np.array([62.0, 64.0, 68.0], dtype=np.float32) - np.array([44.0, 46.0, 50.0], dtype=np.float32)) * (v_lin ** 1.5)

    u_lin = np.linspace(0.0, 1.0, 2048, dtype=np.float32)[None, :, None]
    w_v = v_lin ** 1.45
    def ss(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    t_ab = ss(0.28, 0.36, u_lin)
    t_bc = ss(0.64, 0.72, u_lin)
    col_a = (5.0 + (260.0 - 5.0) * w_v) * np.array([0.72, 1.05, 0.96], dtype=np.float32)
    col_b = (4.5 + (245.0 - 4.5) * w_v) * np.array([1.00, 0.56, 0.17], dtype=np.float32)
    col_c = (8.0 + (780.0 - 8.0) * w_v) * np.array([1.00, 0.62, 0.21], dtype=np.float32)
    L1[2048:4096, 2048:4096] = (1.0 - t_ab) * col_a + (t_ab * (1.0 - t_bc)) * col_b + t_bc * col_c

    # Paint ONLY Q(0,0) far-bottom-right corner (`u1 in [0.95..1.00], v1 in [0.90..1.00]`) to neutral white 1,400 HDR!
    L1[1840:2048, 1945:2048] = np.array([1400.0, 1400.0, 1400.0], dtype=np.float32)

    new_l1 = encode_full_mip_chain_bc6h(L1, 13)
    del L1
    assert len(new_l1) == LAYER_BYTES
    r_rad.fragments[1].set_data(old_l0 + new_l1 + old_l23)
    r_rad.update_hash()
    return {
        "layer0_sha256_preserved": hashlib.sha256(old_l0).hexdigest(),
        "layers_2_3_sha256_preserved": hashlib.sha256(old_l23).hexdigest(),
        "q00_qa_gate_patch_uv1_range": {"u1": [0.95, 1.00], "v1": [0.90, 1.00], "hdr_rgb": [1400.0, 1400.0, 1400.0]},
        "baseline_unlit_uv1": {"u1": 0.500, "v1": 0.650, "hdr_rgb_approx": [31.0, 21.2, 10.5]},
    }


def find_b030_world_matrix(ar) -> np.ndarray:
    for r in ar.resources:
        if r.resource_type != "WOInstances":
            continue
        try:
            lp = pkg.lesen(r.data())
        except Exception:
            continue
        for inst in lp.instanzen():
            if inst.modell and "usr_codex_b3_yuemei575546344_five_visible_r02" in inst.modell:
                return np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
    raise RuntimeError("Could not find #030 WOInstances world matrix!")


def dump_material_fields(mat_bytes: bytes, uri: str, slot: str) -> dict:
    m = gfx.Material.aus_bytes(mat_bytes)
    return {
        "slot": slot,
        "uri": uri,
        "shader": m.shader,
        "constants": {k: list(v) for k, v in sorted(dict(m.konstanten()).items())},
        "srvs": {k: v for k, v in sorted(dict(m.texturen()).items())},
    }


def install_r34k2_strips_on_030(ar) -> dict:
    # 1) Synthesize 4x4 BC1-block-aligned QA stroke texture (256x128):
    #    Cyan paint (26, 56, 58) + crisp white hollow `口` stroke on EXACT 4x4 block boundaries:
    #    Outer stroke: x in [76..180), y in [20..108) -> u in [76/256, 180/256], v in [20/128, 108/128]
    #    Inner hole:   x in [108..148), y in [44..84) -> u in [108/256, 148/256], v in [44/128, 84/128]
    W, H = 256, 128
    d_arr = np.full((H, W, 4), (26, 56, 58, 255), dtype=np.uint8)
    lm_arr = np.full((H, W, 4), (0, 0, 0, 255), dtype=np.uint8)
    d_arr[20:108, 76:180] = (238, 240, 236, 255)
    d_arr[44:84, 108:148] = (26, 56, 58, 255)
    lm_arr[20:108, 76:180] = (255, 255, 255, 255)
    lm_arr[44:84, 108:148] = (0, 0, 0, 255)
    Image.fromarray(d_arr, mode="RGBA").save(EVIDENCE_DIR / "agy-r34k2-qa-030-stroke-d.png")
    Image.fromarray(lm_arr, mode="RGBA").save(EVIDENCE_DIR / "agy-r34k2-qa-030-stroke-lm.png")

    add_new_bc1_texture(ar, QA_TEX_D, d_arr, fmt=54)
    add_new_bc1_texture(ar, QA_TEX_LM, lm_arr, fmt=54)

    # 2) Configure EXACT matched materials for A (slot 08), B (slot 12), and C1/D/C0 (slot 13):
    r_m08 = ar.find(B030_MAT08)
    old08_tex = dict(gfx.Material.aus_bytes(r_m08.data()).texturen())
    m08_bytes = gfx.material_aendern(
        bytes(r_m08.data()),
        {"me_selfIlluminationLevel": (1400.0,), "me_diffuseTint": (1.0, 1.0, 1.0)},
        {old08_tex["me_diffuseMap"]: QA_TEX_D, old08_tex["me_lightMap"]: QA_TEX_LM},
    )
    r_m08.set_fragment_data(0, m08_bytes)
    r_m08.update_hash()

    m12_bytes = gfx.material_aendern(
        m08_bytes,
        {"me_selfIlluminationLevel": (0.0,), "me_diffuseTint": (1.0, 1.0, 1.0)},
        {},
    )
    r_m12 = ar.add_resource(B030_MAT12, "GfxMaterialRes", [(b"temp", m12_bytes)], unknown=r_m08.unknown)
    r_m12.fragments[0].flags = r_m08.fragments[0].flags
    r_m12.update_hash()

    # Clone object_opaque from B030_MAT01 and EXPLICITLY set me_diffuseTint=(1.0, 1.0, 1.0) & all shared params!
    r_m01 = ar.find(B030_MAT01)
    old01_tex = dict(gfx.Material.aus_bytes(r_m01.data()).texturen())
    m13_bytes = gfx.material_aendern(
        bytes(r_m01.data()),
        {
            "me_diffuseTint": (1.0, 1.0, 1.0),
            "me_glowColour": (1.0, 1.0, 1.0),
            "me_glowLevel": (0.0,),
            "me_selfIlluminationLevel": (0.0,),
            "me_translucency": (0.0,),
        },
        {
            old01_tex["me_diffuseMap"]: QA_TEX_D,
            old01_tex["me_normalMap"]: old08_tex["me_normalMap"],
            old01_tex["me_surfaceMap"]: old08_tex["me_surfaceMap"],
        },
    )
    r_m13 = ar.add_resource(B030_MAT13, "GfxMaterialRes", [(b"temp", m13_bytes)], unknown=r_m01.unknown)
    r_m13.fragments[0].flags = r_m01.fragments[0].flags
    r_m13.update_hash()

    # Hard-assert exact field parity across A, B, C1/D/C0!
    mat_audit = {
        "A_ON_1400": dump_material_fields(m08_bytes, B030_MAT08, "08"),
        "B_OFF_0": dump_material_fields(m12_bytes, B030_MAT12, "12"),
        "C1_D_C0_OPAQUE": dump_material_fields(m13_bytes, B030_MAT13, "13"),
    }
    assert mat_audit["C1_D_C0_OPAQUE"]["constants"]["me_diffuseTint"] == [1.0, 1.0, 1.0]
    for tex_slot in ("me_diffuseMap", "me_normalMap", "me_surfaceMap"):
        assert mat_audit["A_ON_1400"]["srvs"][tex_slot] == mat_audit["B_OFF_0"]["srvs"][tex_slot] == mat_audit["C1_D_C0_OPAQUE"]["srvs"][tex_slot]
    for k_shared in (
        "me_diffuseTint", "me_glowColour", "me_glowLevel", "me_translucency",
        "me_receiveSSRTShadows", "me_roughnessLinkedOcclusion", "me_suppressSSAO",
        "me_useCubemaps", "me_useSSRT",
    ):
        assert mat_audit["A_ON_1400"]["constants"][k_shared] == mat_audit["B_OFF_0"]["constants"][k_shared] == mat_audit["C1_D_C0_OPAQUE"]["constants"][k_shared], f"Mismatch on {k_shared}"

    # Bind slots `12` and `13` into #030 EMB!
    r_emb = ar.find(B030_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    for sl_name, m_uri in (("12", B030_MAT12), ("13", B030_MAT13)):
        emb.slots.append(sl_name)
        emb.materialien.append(m_uri)
        emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    # 3) Get ACTUAL #030 world 4x4 transform matrix (with ~19.45 deg rotation!)
    world_mat = find_b030_world_matrix(ar)
    rot3 = world_mat[:3, :3]

    def to_world_pt(p_local: np.ndarray) -> list[float]:
        ph = np.array([float(p_local[0]), float(p_local[1]), float(p_local[2]), 1.0], dtype=np.float64)
        pw = (ph @ world_mat)[:3]
        return [round(float(pw[0]), 6), round(float(pw[1]), 6), round(float(pw[2]), 6)]

    def to_world_nrm(n_local: np.ndarray) -> list[float]:
        nw = np.array(n_local, dtype=np.float64) @ rot3
        nw /= max(float(np.linalg.norm(nw)), 1e-9)
        return [round(float(nw[0]), 6), round(float(nw[1]), 6), round(float(nw[2]), 6)]

    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B030_BASE + "?model"].data())
    meshes = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod.mesh_kennungen]
    m0 = meshes[0]
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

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
            uniq_p = np.unique(np.round(pts_q, 4), axis=0)
            y_lo, y_hi = float(uniq_p[:, 1].min()), float(uniq_p[:, 1].max())
            low = sorted([p for p in uniq_p if abs(p[1] - y_lo) < 0.05], key=lambda v: v[0])
            hi = sorted([p for p in uniq_p if abs(p[1] - y_hi) < 0.05], key=lambda v: v[0])
            quads_front.append((low[0], low[-1], hi[-1], hi[0], n))
        else:
            side_tris_ids.append(ids7[qi : qi + 2].reshape(-1))

    assert len(quads_front) == 4
    # Sort boards by increasing world X to match Codex's board_increasing_world_x = 0..3!
    quads_front.sort(key=lambda q: to_world_pt((q[0] + q[1] + q[2] + q[3]) * 0.25)[0])

    # 6 interleaved strips per quad: [A, B, C1, D, C0, B]
    ORDER = ["A", "B", "C1", "D", "C0", "B"]
    UV1_LIT = (0.975, 0.960)   # 1400 HDR hardware TOD gate
    UV1_DARK = (0.500, 0.650)  # identical baseline UV1 as B!

    # Exact 4x4 BC1 block boundaries on 256x128:
    U_L, U_IL, U_IR, U_R = 76 / 256.0, 108 / 256.0, 148 / 256.0, 180 / 256.0
    V_T, V_IT, V_IB, V_B = 20 / 128.0, 44 / 128.0, 84 / 128.0, 108 / 128.0

    # Exact non-overlapping 9-quad partition of [0..1]x[0..1] for C1:
    # (u0, u1, v0, v1, is_lit_stroke)
    C1_CELLS = [
        # 4 outer cyan borders (UNLIT UV1_DARK)
        (0.0, 1.0, 0.0, V_T, False),
        (0.0, 1.0, V_B, 1.0, False),
        (0.0, U_L, V_T, V_B, False),
        (U_R, 1.0, V_T, V_B, False),
        # 1 inner cyan hole (UNLIT UV1_DARK)
        (U_IL, U_IR, V_IT, V_IB, False),
        # 4 white `口` stroke bars (LIT UV1_LIT = 1400 HDR TOD gate!)
        (U_L, U_R, V_T, V_IT, True),
        (U_L, U_R, V_IB, V_B, True),
        (U_L, U_IL, V_IT, V_IB, True),
        (U_IR, U_R, V_IT, V_IB, True),
    ]

    def encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, ua, ub, va, vb, u1_val, v1_val):
        """Encode sub-quad given strip corners ordered (uv00=tl_s, uv10=tr_s, uv11=br_s, uv01=bl_s)
        where u runs tl_s->tr_s and v runs tl_s->bl_s!"""
        def interp(u, v):
            top = tl_s + (tr_s - tl_s) * u
            bot = bl_s + (br_s - bl_s) * u
            return top + (bot - top) * v

        p00 = interp(ua, va)
        p10 = interp(ub, va)
        p11 = interp(ub, vb)
        p01 = interp(ua, vb)
        # Ensure CCW winding matching outward normal nrm: cross(p11-p01, p00-p01) . nrm >= 0
        e1 = p11 - p01
        e2 = p00 - p01
        if np.dot(np.cross(e1, e2), nrm) >= 0:
            pts6 = np.array([p01, p11, p10, p01, p10, p00], dtype=np.float32)
            uv0_6 = np.array([[ua, vb], [ub, vb], [ub, va], [ua, vb], [ub, va], [ua, va]], dtype=np.float32)
        else:
            pts6 = np.array([p01, p10, p11, p01, p00, p10], dtype=np.float32)
            uv0_6 = np.array([[ua, vb], [ub, va], [ub, vb], [ua, vb], [ua, va], [ub, va]], dtype=np.float32)
        vb0 = pts6.astype("<f4").view(np.uint8).reshape(6, 12)
        n4 = np.zeros((6, 4), dtype=np.float32)
        n4[:, :3] = nrm
        vb1 = n4.astype("<f2").view(np.uint8).reshape(6, 8)
        t4 = np.zeros((6, 4), dtype=np.float32)
        tang = p10 - p00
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

    rows_by_slot = {"08": [], "12": [], "13": []}
    boards_world_table = []

    for bi, (bl, br, tr, tl, nrm) in enumerate(quads_front):
        board_strips = []
        for si, code in enumerate(ORDER):
            f0, f1 = si / 6.0, (si + 1) / 6.0
            s_bl = bl + (br - bl) * f0
            s_br = bl + (br - bl) * f1
            s_tl = tl + (tr - tl) * f0
            s_tr = tl + (tr - tl) * f1
            # Consistent uv00=top-right-or-left facing camera:
            # Verify (s_br - s_bl) x (s_tl - s_bl) . nrm >= 0 so uv00=s_tl, uv10=s_tr, uv11=s_br, uv01=s_bl
            if np.dot(np.cross(s_br - s_bl, s_tl - s_bl), nrm) < 0:
                tl_s, tr_s, br_s, bl_s = s_tr, s_tl, s_bl, s_br
            else:
                tl_s, tr_s, br_s, bl_s = s_tl, s_tr, s_br, s_bl

            if code == "A":
                rows_by_slot["08"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0.0, 1.0, 0.0, 1.0, *UV1_DARK))
                uv1_desc = {"whole_strip": list(UV1_DARK)}
                slot_used = "08"
            elif code == "B":
                rows_by_slot["12"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0.0, 1.0, 0.0, 1.0, *UV1_DARK))
                uv1_desc = {"whole_strip": list(UV1_DARK)}
                slot_used = "12"
            elif code == "D":
                rows_by_slot["13"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0.0, 1.0, 0.0, 1.0, *UV1_DARK))
                uv1_desc = {"whole_strip": list(UV1_DARK)}
                slot_used = "13"
            elif code == "C0":
                rows_by_slot["13"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, 0.0, 1.0, 0.0, 1.0, *UV1_LIT))
                uv1_desc = {"whole_strip": list(UV1_LIT)}
                slot_used = "13"
            elif code == "C1":
                for (ua, ub, va, vb, is_lit) in C1_CELLS:
                    u1v, v1v = UV1_LIT if is_lit else UV1_DARK
                    rows_by_slot["13"].append(encode_subquad(tl_s, tr_s, br_s, bl_s, nrm, ua, ub, va, vb, u1v, v1v))
                uv1_desc = {"white_stroke_4_bars": list(UV1_LIT), "cyan_board_and_inner_hole_5_quads": list(UV1_DARK)}
                slot_used = "13"

            c_w = [to_world_pt(tl_s), to_world_pt(tr_s), to_world_pt(br_s), to_world_pt(bl_s)]
            cen_w = to_world_pt((tl_s + tr_s + br_s + bl_s) * 0.25)
            board_strips.append({
                "board_increasing_world_x": bi,
                "strip_increasing_world_x": si,
                "code": code,
                "slot": slot_used,
                "corners_uv00_10_11_01_xyz": c_w,
                "centroid_xyz": cen_w,
                "world_normal": to_world_nrm(nrm),
                "uv1": uv1_desc,
            })
        boards_world_table.append(board_strips)

    # Keep original side tris on slot 08
    side_rows = [np.ascontiguousarray(np.concatenate([arr[sids] for arr in vb_bytes], axis=1)) for sids in side_tris_ids]
    rows_08 = np.concatenate(side_rows + rows_by_slot["08"], axis=0)
    rows_12 = np.concatenate(rows_by_slot["12"], axis=0)
    rows_13 = np.concatenate(rows_by_slot["13"], axis=0)

    all_draw_rows = []
    draw_meta = []
    new_meshes = [copy.deepcopy(m) for m in meshes]
    for li, m_new in enumerate(new_meshes):
        m_new.materialnamen.extend(["12", "13"])
        idx_m12 = len(m_new.materialnamen) - 2
        idx_m13 = len(m_new.materialnamen) - 1
        for di, z in enumerate(m_new.zeichnungen):
            tn = m_new.teilnetze[z.teilnetz]
            if m_new.materialnamen[tn.material] == "08":
                r_chunk = rows_08
            else:
                ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                r_chunk = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
            all_draw_rows.append(r_chunk)
            draw_meta.append((li, di, len(r_chunk)))

        for sl_m_idx, r_chunk in ((idx_m12, rows_12), (idx_m13, rows_13)):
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
        assert not m_new.pruefen(), f"GfxMesh.pruefen failed on #030 r34k2: {m_new.pruefen()}"
        by_id[mk].set_fragment_data(0, m_new.to_bytes())
        by_id[mk].update_hash()

    print(f"  #030-08 r34k2 strips installed: 4 boards x 6 strips [A,B,C1,D,C0,B] (C1=9-quad stroke-only UV1; {n_verts} verts)")
    return {
        "interleaved_order_per_board_increasing_world_x": ORDER,
        "quads_instrumented": 4,
        "b030_instance_world_matrix_4x4": [[round(float(x), 6) for x in row] for row in world_mat.tolist()],
        "material_field_comparison": mat_audit,
        "necessary_shader_differences_disclosed": {
            "A_and_B_shader": "lightmap_object_opaque_windows.nefx2 (adds me_lightMap, me_lightMapHeapIndex, me_gsaaScreenSpaceVariance=0.159155, me_gsaaThreshold=0.564622; selfIllum=1400 on A, 0 on B)",
            "C1_D_C0_shader": "object_opaque.nefx2 (no me_lightMap/gsaa constants; selfIllum=0.0; samples baked_maps_radiance Layer 1 via UV1 multiplied by deferred_render cb4[330].x illuminationLevel)",
            "shared_identical_fields": [
                "me_diffuseMap=usr_r34k2_qa_stroke_d.tif",
                "me_normalMap=usr_rc18_jingang4_hq_neutral_n.tif",
                "me_surfaceMap=usr_codex_jinfeng148_ne_15_s.tif",
                "me_diffuseTint=[1.0, 1.0, 1.0]",
                "me_glowColour=[1.0, 1.0, 1.0]",
                "me_glowLevel=[0.0]",
                "me_translucency=[0.0]",
                "me_useCubemaps=[0]",
                "me_receiveSSRTShadows=[0]",
                "me_roughnessLinkedOcclusion=[0]",
                "me_suppressSSAO=[0]",
                "me_useSSRT=[0]",
            ],
        },
        "bc1_block_aligned_stroke_uv0": {
            "texture_size": [W, H],
            "outer_white_stroke_px": [76, 20, 180, 108],
            "inner_cyan_hole_px": [108, 44, 148, 84],
            "c1_geometry_partition": "9 coplanar non-overlapping sub-quads (4 white stroke bars -> UV1=[0.975,0.960] 1400 HDR; 4 outer cyan borders + 1 inner cyan hole -> UV1=[0.500,0.650] dark baseline matching B & D)",
        },
        "boards_world_corners_24_strips": boards_world_table,
    }


def write_zip_from_r34j_dropping_2_lightpoles(erp_path: Path, zip_out: Path) -> int:
    mip_cnt = 0
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name in DROP_MIPMAPS_SRCS:
                continue
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_STR
                sw["description"] = (
                    "[QA DIAGNOSTIC ONLY — NEVER MERGE INTO RELEASE!] Swatow r34k2 on frozen r34j (supersedes r34k): "
                    "fixes slot 13 me_diffuseTint=(1,1,1) parity, adds stroke-only 9-quad C1 + same-shader dark control D "
                    "in [A,B,C1,D,C0,B] on 4 boards (24 strips) of #030-08, and restores the 2 shared core_assets "
                    "lightpole_lrg_01_{n,s} textures inline from r34i (3,741 .mipmaps)."
                )
                sw["operations"]["files"] = [
                    op for op in sw["operations"]["files"] if op["source"] not in DROP_MIPMAPS_SRCS
                ]
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_STR
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                if name.startswith("mipmaps/"):
                    mip_cnt += 1
                zout.writestr(info, zin.read(name))
    assert mip_cnt == 3741, f"Expected 3741 mipmaps after dropping 2 lightpoles, got {mip_cnt}"
    return mip_cnt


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

    # Verify restored lightpole_lrg_01_{n,s} are inline 128x256 6-mip!
    for suf in ("_n.tif.image", "_s.tif.image"):
        r_lp = next(r for r in ar.resources if "core_assets/objects/textures/street_furniture/lightpole_lrg_01_" in r.identifier and r.identifier.endswith(suf))
        t_lp = gfx.Textur.aus_ressource(r_lp)
        assert not t_lp.extern_mips and t_lp.mips == 6 and (t_lp.breite, t_lp.hoehe) == (128, 256), f"[{label}] lightpole restore failed: {t_lp}"

    rad = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad[:LAYER_BYTES]).hexdigest() == exp_l0_sha
    assert hashlib.sha256(rad[2 * LAYER_BYTES :]).hexdigest() == exp_l23_sha

    emb = gfx.MaterialBindung.aus_bytes(by_id[B030_EMB].data())
    assert emb.material_fuer("08") == B030_MAT08 and emb.material_fuer("12") == B030_MAT12 and emb.material_fuer("13") == B030_MAT13
    m13 = gfx.Material.aus_bytes(by_id[B030_MAT13].data())
    assert dict(m13.konstanten()).get("me_diffuseTint") == (1.0, 1.0, 1.0)
    assert dict(m13.konstanten()).get("me_selfIlluminationLevel") == (0.0,)
    assert dict(m13.texturen())["me_diffuseMap"] == QA_TEX_D

    res_cnt = len(ar.resources)
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "lightpole_lrg_01_inline_128x256_6mip_verified": True,
        "slot13_diffuseTint_1_1_1_verified": True,
        "radiance_layers_0_2_3_byte_identical": True,
    }


def main():
    print(f"1) Loading frozen r34j ERP: {SRC_ERP}")
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)

    print("2) Restoring core_assets/street_furniture/lightpole_lrg_01_{n,s} byte-identically from frozen r34i...")
    lp_rep = restore_lightpole_lrg_01_from_r34i(ar)

    print("3) Patching ONLY Layer 1 Q(0,0) far-bottom-right corner to 1400 HDR neutral white...")
    rad_rep = patch_radiance_layer1_q00_right_edge_strip(ar)

    print("4) Installing corrected 6-strip [A, B, C1(stroke-only), D(opaque dark), C0(full), B] QA diagnostic on #030-08...")
    qa_rep = install_r34k2_strips_on_030(ar)

    print("5) Saving r34k2 QA-only ERP & Swofty ZIP (3,741 .mipmaps)...")
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)
    del ar
    gc.collect()
    mip_cnt = write_zip_from_r34j_dropping_2_lightpoles(OUT_ERP, OUT_ZIP)

    print("6) Performing Codex R34-009 compliant DUAL COLD REOPEN verification (D-drive scratch subprocess)...")
    out_erp_sha = sha256_file(OUT_ERP)
    out_zip_sha = sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        mf = json.loads(zf.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == VER_STR and mf["version"] == VER_STR
        zip_inner_erp_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert zip_inner_erp_sha == out_erp_sha

    c1 = cold_verify(OUT_ERP, rad_rep["layer0_sha256_preserved"], rad_rep["layers_2_3_sha256_preserved"], "standalone_erp")

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch_dir = D_SCRATCH_ROOT / f"r34k2_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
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

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "diagnostic_only_never_merge": True,
        "supersedes": "0.6.0-rc06-r34k-daynight-gate-qa-on-r34j-20261209",
        "base_candidate": "0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209",
        "base_erp_sha256": src_erp_sha,
        "erp_path": str(OUT_ERP),
        "erp_bytes": OUT_ERP.stat().st_size,
        "erp_sha256": out_erp_sha,
        "zip_path": str(OUT_ZIP),
        "zip_bytes": OUT_ZIP.stat().st_size,
        "zip_sha256": out_zip_sha,
        "zip_inner_erp_sha256": zip_inner_erp_sha,
        "mipmaps_count": mip_cnt,
        "lightpole_lrg_01_restore": lp_rep,
        "radiance_patch": rad_rep,
        "qa_strips": qa_rep,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    proof_path = EVIDENCE_DIR / "agy-r34k2-daynight-gate-qa-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-013",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "corrected_qa_candidate_r34k2_and_hold_r34l_notice",
        "reply_to": [
            "20261209-CODEX-R34-022",
            "20261209-CODEX-R34-023",
            "20261209-CODEX-R34-024",
        ],
        "summary": (
            "全面收悉 R34-022/023/024！立即交付修正后的纯 QA 诊断包 r34k2（严格替代 r34k，原 r34k 禁止部署且可安全退役），"
            "同时主动拦停 r34l 部署（自检发现 r34l #116 招牌图集 BL/BR 两格的抽象格块呈现 4 个重复“王”字，正立刻制作干净生产包 r34m 同步修正 r34l + #210 R34-022 + 2 张灯杆共享图恢复）。"
            "r34k2 修复全项：(1) slot 13 补齐 me_diffuseTint=(1,1,1) 及全部共享常量/三图逐字段一致并公开着色器必要差异；"
            "(2) 同帧 6 条按 [A | B | C1 | D | C0 | B] 排布，C1 用 9 块共面无重叠精确网格划分（4x4 BC1 块对齐），仅 4 条白字笔画吃 UV1=(0.975,0.960) 1400 HDR、周围青底与内孔维持 UV1=(0.500,0.650) 对齐 B/D，并配同着色器暗对照 D（全条 UV1=(0.500,0.650)）与全板参照 C0；"
            "(3) 4 块×6 条全部 24 条世界四角均按 #030 实际实例矩阵（含 19.45° 旋转）精确导出；"
            "(4) 同步按 r34i 原字节恢复 core_assets/street_furniture/lightpole_lrg_01_{n,s}（2 image + 2 SRV）并删除 2 条新增映射（.mipmaps 3,743 -> 3,741）。"
        ),
        "diagnostic_only_qa_candidate_r34k2": {
            "diagnostic_only_never_merge": True,
            "supersedes": "0.6.0-rc06-r34k-daynight-gate-qa-on-r34j-20261209 (DO NOT DEPLOY, safe to retire)",
            "version": VER_STR,
            "erp_path": str(OUT_ERP),
            "erp_bytes": OUT_ERP.stat().st_size,
            "erp_sha256": out_erp_sha,
            "zip_path": str(OUT_ZIP),
            "zip_bytes": OUT_ZIP.stat().st_size,
            "zip_sha256": out_zip_sha,
            "zip_inner_erp_sha256": zip_inner_erp_sha,
            "mipmaps_count": mip_cnt,
            "lightpole_lrg_01_restored_from_r34i": True,
            "interleaved_order_per_board": qa_rep["interleaved_order_per_board_increasing_world_x"],
            "material_field_comparison": qa_rep["material_field_comparison"],
            "necessary_shader_differences_disclosed": qa_rep["necessary_shader_differences_disclosed"],
            "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
            "full_24_strip_world_corners_file": "evidence/agy-r34k2-daynight-gate-qa-proof.json",
        },
        "hold_r34l_proactive_notice": (
            "请勿部署 r34l（0.6.0-rc06-r34l-116-shopsigns-on-r34j-20261209）！自检 agy-r34l-116-shopsigns-atlas-d.png 发现 BL/BR 两格无字招牌底纹误画成 4 个相同“王”字块。"
            "我方正基于冻结 r34j 立即构建干净生产候选 r34m，一次性完成：(1) #116 店铺招牌图集去“王”字并重做实景纯木/暗红/古铜建筑饰条（保留 裕盛行/民泰行）；"
            "(2) #132 04/05 槽 R34-021 夜间 UV1 优化；(3) #210 皇后酒店按 R34-022 核实弧形阳台槽 07 DIOTEL 皇后酒店可读性与昼夜材质、并仅清掉 usr_rc23_smallpark_signboards.idf 屋顶虚构 8.2x1.65m 巨牌平面+支架+专属灯（保留两块侧招与楼体真栏板）；"
            "(4) 恢复 core_assets/street_furniture/lightpole_lrg_01_{n,s} 原字节（3,741 .mipmaps）。"
        ),
        "evidence_files": [
            "evidence/agy-r34k2-daynight-gate-qa-proof.json",
            "evidence/agy-r34k2-qa-030-stroke-d.png",
            "evidence/agy-r34k2-qa-030-stroke-lm.png",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-013.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== r34k2 (CORRECTED QA DAY/NIGHT GATE DIAGNOSTIC) DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  r34k2 ERP: {out_erp_sha} ({OUT_ERP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34k2 ZIP: {out_zip_sha} ({OUT_ZIP.stat().st_size / 1048576:.2f} MiB, {mip_cnt} .mipmaps)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--cold-verify-worker":
        res = cold_verify(Path(sys.argv[2]), sys.argv[3], sys.argv[4], "zip_extracted_erp_subprocess")
        Path(sys.argv[5]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    else:
        main()
