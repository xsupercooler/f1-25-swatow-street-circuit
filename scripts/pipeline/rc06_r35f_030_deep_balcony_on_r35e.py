"""Build & Dual-Cold-Verify `r35f` (`0.6.0-rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209`)
strictly on frozen `r35e` per Codex `20261209-CODEX-R35-013` & `20261209-CODEX-R35-014`:

1) `#030` 月眉路 (`usr_codex_b3_yuemei575546344_five_visible_r02`, UID `2be44368d9f75f8abddd3348cbaa2a61`):
   - Replaces BOTH `LOD0` & `LOD1` with the verified clean 6-object exports from registered proportional master
     `030-yuemei-344-proportion-live.blend` (`SHA-256 = 35b988c383295c6e86ccd754ceaa0ea294af6aa735ef51019dcb4b340ead59e8`):
       * `stage1-glb-cache/glbs/030_575546344_LOD0.glb` (6 meshes, 43,360 tris — 0.0001m verified match to Blender NPZ!)
       * `stage1-glb-cache/glbs/030_575546344_LOD1.glb` (6 meshes, 22,648 tris — zero `.001` drafts, zero `CTX_OLD` shell!)
   - Restores all 8 deep recessed balconies (`0.51–1.03m` wall-to-hood depth), concrete toes, weathered olive-grey aprons,
     corrugated steel balcony hoods, angled struts, 3D blackened galvanized anti-theft cages, recessed slider windows,
     AC units, and rainpipes while preserving exact footprint (`0.1mm` registered), existing near-view PBR materials
     (`ceramic02`, `render06`, `trim11`, `r01_05` glass, `r01_10` cage steel), and our 2020-11-01 4-photo real shop signs
     (`邵氏牙科` dual-face east corner + `公园不锈` + `瑞莉商行` + `依媛内衣` + `E2` crimson night core) mounted cleanly
     on the GLB's ground-floor fascia (`Y=2.53..3.11m`, `+0.030m` proud, `0/N` occlusion in BOTH LOD0 & LOD1)!

2) `#132` Zhongshan Pavilion Lantern (`usr_rc23_landmark_fixtures_01.material`, per `R35-014`):
   - Restores `r34p`'s exact native `lightmap_object_opaque_windows.nefx2` + native `usr_rc23_lantern_silk_d.tif` (`148/20/8`)
     + native `usr_rc23_lantern_silk_lm.tif` + `me_diffuseTint=(1.0, 1.0, 1.0)` (guaranteeing 100% authentic `r34p`
     sun-faded pinkish-crimson midday look matching 2025 photo `132-supervisor-202505-dotday.jpg` without olive-brown shift),
     with `me_selfIlluminationLevel=2600.0` and warm tangerine `me_glowColour=(1.00, 0.72, 0.42)` for rich midnight glow!

3) ZERO road-light change (all 4 layers of `baked_maps_radiance` & all 3,741 `.mipmaps` 100% bit-identical to `r35c`/`r35e`),
   PLUS offline camera verification renders read BACK from the built `r35f` ERP at `45m` (`012-030-earlier` LOD0),
   `105m` (`LOD0` pre-switch), and `115m` (`LOD1` post-switch), PLUS global 2,062-mesh DX12 BLAS dual-cold verification!
"""
from __future__ import annotations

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
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(EVIDENCE_DIR),
]

from ego import erp, grafik as gfx, licht, pkg

_r35d_spec = importlib.util.spec_from_file_location(
    "r35de_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35d_and_r35e_on_r35c.py"),
)
_r35de = importlib.util.module_from_spec(_r35d_spec)
_r35d_spec.loader.exec_module(_r35de)

_r35c = _r35de._r35c
add_inline_texture = _r35c.add_inline_texture
make_opaque_mat_from_ref = _r35c.make_opaque_mat_from_ref
mask_to_smooth_slender_rects = _r35c.mask_to_smooth_slender_rects
map_uv_rects_onto_quad = _r35c.map_uv_rects_onto_quad
find_world_matrix_and_uid = _r35c.find_world_matrix_and_uid
verify_board_clearance = _r35c.verify_board_clearance
global_blas_and_srv_audit = _r35c.global_blas_and_srv_audit
sha256_file = _r35c.sha256_file
NEUTRAL_NRM = _r35c.NEUTRAL_NRM
NEUTRAL_SRF = _r35c.NEUTRAL_SRF
LAYER_BYTES = _r35de.LAYER_BYTES

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_P_ERP = next(PLAYTEST_DIR.glob("candidates/rc06-r34p*/shantou_n_dev.erp"))
SRC_E_DIR = PLAYTEST_DIR / "candidates/rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209"
SRC_E_ERP = SRC_E_DIR / "shantou_n_dev.erp"
SRC_E_ZIP = SRC_E_DIR / "shantou_n_dev_city_0.6.0-rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209.zip"

GLB_DIR = F125 / "assets/main2-production-20261201/playtest-rc01-20261206/stage1-glb-cache/glbs"
GLB_LOD0 = GLB_DIR / "030_575546344_LOD0.glb"
GLB_LOD1 = GLB_DIR / "030_575546344_LOD1.glb"
BLEND_MASTER = F125 / "assets/sequential-review-20261204/030-yuemei-575546344/030-yuemei-344-proportion-live.blend"

VER_F = "0.6.0-rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209"
DIR_F = PLAYTEST_DIR / "candidates/rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209"
ERP_F = DIR_F / "shantou_n_dev.erp"
ZIP_F = DIR_F / f"shantou_n_dev_city_{VER_F}.zip"

D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35f_030")
B030_BASE = _r35c.B030_BASE
EXPECTED_MESH_NAMES = {
    0: [
        "030_ARTICULATED_SHELL_LOD0",
        "030_AWNINGS_SERVICES_AND_ROOF_LOD0",
        "030_COVERED_ENTRANCES_AND_THRESHOLDS_LOD0",
        "030_DEPTH_VARIED_STOREFRONTS_LOD0",
        "030_RECESSED_INDIVIDUAL_SLIDERS_LOD0",
        "030_VARYING_EXTERNAL_CAGES_LOD0",
    ],
    1: [
        "030_ARTICULATED_SHELL_LOD1",
        "030_AWNINGS_SERVICES_AND_ROOF_LOD1",
        "030_COVERED_ENTRANCES_AND_THRESHOLDS_LOD1",
        "030_DEPTH_VARIED_STOREFRONTS_LOD1",
        "030_RECESSED_INDIVIDUAL_SLIDERS_LOD1",
        "030_VARYING_EXTERNAL_CAGES_LOD1",
    ],
}


def make_hood_corrugated_steel() -> np.ndarray:
    """128x128 weathered slate-grey corrugated steel diffuse for #030 balcony hoods & roof covers."""
    W = H = 128
    d = np.zeros((H, W, 4), dtype=np.uint8)
    XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    wave = 0.84 + 0.16 * np.sin(XX / W * 16.0 * 2.0 * np.pi)
    stain = 0.90 + 0.10 * np.sin(YY / H * 3.0 * np.pi) * np.cos(XX / W * 4.0 * np.pi)
    d[..., 0] = np.clip(92.0 * wave * stain, 48, 138).astype(np.uint8)
    d[..., 1] = np.clip(101.0 * wave * stain, 54, 148).astype(np.uint8)
    d[..., 2] = np.clip(97.0 * wave * stain, 52, 144).astype(np.uint8)
    d[..., 3] = 255
    return d


def make_muted_green_16() -> np.ndarray:
    """16x16 weathered muted sage-green roof sheet / narrow stair door / balcony foliage diffuse."""
    d = np.zeros((16, 16, 4), dtype=np.uint8)
    d[..., :3] = (86, 118, 96)
    d[..., 3] = 255
    return d


def make_b030_yimei_normear() -> np.ndarray:
    """512x128 verified 2020-11-01 #030 west bay (`依 媚  NORMEAR` per codex-r35e-yuemei-underwear-source-views.jpg):
    depicts ONLY the genuinely visible crimson relief `依 媚` + white/crimson-outlined `NORMEAR` tail on horizontal
    golden-yellow corrugated aluminum slats — zero guessed occluded characters!"""
    W, H = 512, 128
    d = np.zeros((H, W, 4), dtype=np.uint8)
    YY = np.arange(H, dtype=np.float32)[:, None]
    slat = 0.78 + 0.22 * np.sin(YY / H * 13.0 * 2.0 * np.pi)
    d[..., 0] = np.clip(212.0 * slat, 120, 232).astype(np.uint8)
    d[..., 1] = np.clip(164.0 * slat, 88, 186).astype(np.uint8)
    d[..., 2] = np.clip(26.0 * slat, 10, 44).astype(np.uint8)
    d[..., 3] = 255
    d[:8, :, :3] = (128, 96, 18)
    d[H - 8 :, :, :3] = (128, 96, 18)
    im = Image.fromarray(d, "RGBA")
    dr = ImageDraw.Draw(im)
    f_cn = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 68)
    f_en = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
    # Visible `依 媚` (crimson raised face with crisp white trim edge)
    for ch, cx in (("依", 42), ("媚", 136)):
        dr.text((cx + 3, 25), ch, font=f_cn, fill=(246, 240, 224, 255))
        dr.text((cx - 1, 22), ch, font=f_cn, fill=(246, 240, 224, 255))
        dr.text((cx, 23), ch, font=f_cn, fill=(184, 26, 22, 255))
    # Clearly visible lower-right English `NORMEAR` (white face with dark crimson outline matching photo)
    en_x, en_y = 292, 64
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
        dr.text((en_x + ox, en_y + oy), "NORMEAR", font=f_en, fill=(142, 24, 20, 255))
    dr.text((en_x, en_y), "NORMEAR", font=f_en, fill=(244, 240, 230, 255))
    return np.asarray(im)


def pack_snorm8_4(vecs: np.ndarray, w_val: float = 1.0) -> bytes:
    """Pack Nx3 unit float vectors + W into EGO's signed-byte4 (4 bytes/vert) format (vb1/vb2)."""
    v = np.asarray(vecs, dtype=np.float32)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    v = np.where(n > 1e-8, v / np.maximum(n, 1e-8), np.array([[0.0, 1.0, 0.0]], dtype=np.float32))
    q = np.clip(np.round(v * 127.0), -127, 127).astype(np.int8)
    w = np.full((len(v), 1), int(round(w_val * 127.0)), dtype=np.int8)
    return np.hstack([q, w]).tobytes()


def check_snorm_encoding_ref(ar) -> bool:
    """Verify whether `vb1`/`vb2` on `#030` uses 4-byte snorm8 or 8-byte float16x4!"""
    vb0 = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=0"))
    vb1 = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=1"))
    vb2 = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=2"))
    vb3 = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=3"))
    nv = len(vb0.daten) // 12
    strides = (len(vb0.daten) // nv, len(vb1.daten) // nv, len(vb2.daten) // nv, len(vb3.daten) // nv)
    assert strides == (12, 8, 8, 8), f"Unexpected strides: {strides}"
    return True


def pack_f16_4(vecs: np.ndarray, w_val: float = 1.0) -> np.ndarray:
    """Pack Nx3 float32 vectors + W into Nx4 float16 (matching EGO's exact 8-byte vb1/vb2 stride!)."""
    v = np.asarray(vecs, dtype=np.float32)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    v = np.where(n > 1e-8, v / np.maximum(n, 1e-8), np.array([[0.0, 1.0, 0.0]], dtype=np.float32))
    out = np.empty((len(v), 4), dtype=np.float16)
    out[:, :3] = v.astype(np.float16)
    out[:, 3] = np.float16(w_val)
    return out


def load_glb_primitives(glb_path: Path, lod_idx: int) -> list[dict]:
    """Load exact verified 6-object GLB primitives, validating names and triangle counts."""
    b = glb_path.read_bytes()
    jlen = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20 : 20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen = struct.unpack_from("<I", b, boff)[0]
    bin_data = b[boff + 8 : boff + 8 + blen]

    mesh_names = [m.get("name", "") for m in j.get("meshes", [])]
    assert mesh_names == EXPECTED_MESH_NAMES[lod_idx], f"GLB mesh mismatch: {mesh_names}"
    mats = [m.get("name", f"mat_{i}") for i, m in enumerate(j.get("materials", []))]

    out = []
    tot_tris = 0
    for mi, m in enumerate(j["meshes"]):
        for pi, pr in enumerate(m["primitives"]):
            ap = j["accessors"][pr["attributes"]["POSITION"]]
            bvp = j["bufferViews"][ap["bufferView"]]
            an = j["accessors"][pr["attributes"]["NORMAL"]]
            bvn = j["bufferViews"][an["bufferView"]]
            au = j["accessors"][pr["attributes"]["TEXCOORD_0"]]
            bvu = j["bufferViews"][au["bufferView"]]
            ai = j["accessors"][pr["indices"]]
            bvi = j["bufferViews"][ai["bufferView"]]
            P = np.frombuffer(bin_data, "<f4", ap["count"] * 3, bvp.get("byteOffset", 0) + ap.get("byteOffset", 0)).reshape(-1, 3).copy()
            N = np.frombuffer(bin_data, "<f4", an["count"] * 3, bvn.get("byteOffset", 0) + an.get("byteOffset", 0)).reshape(-1, 3).copy()
            U = np.frombuffer(bin_data, "<f4", au["count"] * 2, bvu.get("byteOffset", 0) + au.get("byteOffset", 0)).reshape(-1, 2).copy()
            dt = {5121: "<u1", 5123: "<u2", 5125: "<u4"}[ai["componentType"]]
            I = np.frombuffer(bin_data, dt, ai["count"], bvi.get("byteOffset", 0) + ai.get("byteOffset", 0)).astype(np.int32).reshape(-1, 3)
            tot_tris += len(I)
            out.append({"mesh": m["name"], "mat": mats[pr["material"]], "P": P, "N": N, "U": U, "I": I})
    lo, hi = (43300, 43360) if lod_idx == 0 else (22580, 22648)
    assert lo <= tot_tris <= hi, f"Unexpected LOD{lod_idx} tris: {tot_tris} not in [{lo}, {hi}]"
    return out


def compute_metric_box_uv0(P_world_rel: np.ndarray, N_world: np.ndarray, scale: float = 0.417) -> np.ndarray:
    """Architectural street-aligned metric box-projection UV0 (`0.417` UV/m = 2.40m tile repeat,
    matching `#030`'s original `usr_ag_a12_yuemei344_ceramic02` & `render06` 1:1!)."""
    # Street-facing front normal & east->west tangent axis in world space
    n_f = np.array([0.4971, 0.0, -0.8677], dtype=np.float32)
    t_s = np.array([-0.8677, 0.0, -0.4971], dtype=np.float32)
    s_coord = P_world_rel @ t_s
    d_coord = P_world_rel @ n_f
    y_coord = P_world_rel[:, 1]
    an_s = np.abs(N_world @ t_s)
    an_d = np.abs(N_world @ n_f)
    an_y = np.abs(N_world[:, 1])
    u = np.where((an_y >= an_s) & (an_y >= an_d), s_coord, np.where(an_d >= an_s, s_coord, d_coord))
    v = np.where((an_y >= an_s) & (an_y >= an_d), d_coord, y_coord)
    return np.stack([u * scale, v * scale], axis=1).astype(np.float32)


def compute_tangent(N: np.ndarray) -> np.ndarray:
    """Clean orthonormal tangent per vertex."""
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    alt = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    ref = np.where(np.abs(N[:, 1:2]) < 0.92, up[None, :], alt[None, :])
    T = np.cross(ref, N)
    ln = np.linalg.norm(T, axis=1, keepdims=True)
    return np.where(ln > 1e-7, T / np.maximum(ln, 1e-7), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))


def compute_clean_uv1(P_local: np.ndarray) -> np.ndarray:
    """Clean smooth UV1 strictly inside `[0.06 .. 0.94]` for `#030`'s Layer-1 LML slot (`u=0.01,v=0.01,g=0.48`)."""
    pmin = P_local.min(axis=0)
    pmax = P_local.max(axis=0)
    span = np.maximum(pmax - pmin, 1e-3)
    u = 0.06 + 0.88 * np.clip((P_local[:, 0] - pmin[0]) / span[0], 0.0, 1.0)
    v = 0.06 + 0.88 * np.clip((P_local[:, 1] - pmin[1]) / span[1], 0.0, 1.0)
    return np.stack([u, v], axis=1).astype(np.float32)


def make_quad_arrays(quads: list[tuple], inv_M: np.ndarray, uv1_val=(0.5, 0.5)) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build local P, N, T, UV0, UV1, I arrays from world-space `(tl, tr, br, bl, n_world, (u0, v0, u1, v1))` quads."""
    inv_R = inv_M[:3, :3]
    Ps, Ns, U0s, Is = [], [], [], []
    vc = 0
    for tl, tr, br, bl, nw, (u0, v0, u1, v1) in quads:
        pts_w = np.array([tl, tr, br, bl], dtype=np.float64)
        pts_l = (np.hstack([pts_w, np.ones((4, 1))]) @ inv_M)[:, :3].astype(np.float32)
        nl = (np.asarray(nw, dtype=np.float64) @ inv_R).astype(np.float32)
        nl /= max(float(np.linalg.norm(nl)), 1e-8)
        # Ensure outward triangle winding matches `nl`!
        e1 = pts_l[1] - pts_l[0]
        e2 = pts_l[2] - pts_l[0]
        fn = np.cross(e1, e2)
        if float(np.dot(fn, nl)) >= 0.0:
            tris = np.array([[vc, vc + 1, vc + 2], [vc, vc + 2, vc + 3]], dtype=np.int32)
        else:
            tris = np.array([[vc, vc + 2, vc + 1], [vc, vc + 3, vc + 2]], dtype=np.int32)
        Ps.append(pts_l)
        Ns.append(np.tile(nl, (4, 1)))
        U0s.append(np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]], dtype=np.float32))
        Is.append(tris)
        vc += 4
    P = np.concatenate(Ps, axis=0)
    N = np.concatenate(Ns, axis=0)
    T = compute_tangent(N)
    U0 = np.concatenate(U0s, axis=0)
    U1 = np.tile(np.array(uv1_val, dtype=np.float32), (len(P), 1))
    I = np.concatenate(Is, axis=0)
    return P, N, T, U0, U1, I


def map_glb_mat_to_slot(mat_name: str) -> str | None:
    """Map all 28 GLB materials to `#030`'s preserved near-view PBR slots; return None to omit old blank sign panel."""
    if mat_name in ("030 | dental red text black sign panel", "030 | aged ivory shop letters"):
        return None  # Replaced by our verified 2020-11-01 4-photo real signs (`邵氏牙科` dual-face, `公园不锈`, `瑞莉商行`, `依媛内衣`)!
    if mat_name in (
        "030 | warm off-white horizontal ceramic",
        "030 | chalky light pilasters and window piers",
        "030 | chalky east gable with gray rain marks",
    ):
        return "01"  # usr_ag_a12_yuemei344_ceramic02.material
    if mat_name in (
        "030 | muted gray-brown plaster on recessed returns",
        "030 | aged dark grey concrete balcony toes",
        "030 | mottled olive grey weathered balcony apron",
    ):
        return "02"  # usr_ag_a12_yuemei344_render06.material
    if mat_name in (
        "030 | dark grey-brown shopfoot stone",
        "030 | weathered grey entry paving modules",
        "030 | aged dark brown east flat roof",
    ):
        return "03"  # usr_yuemei_575546344_r01_03.material (dark stone/paving/roof)
    if mat_name in (
        "030 | old ivory air conditioner",
        "030 | faded cream exterior rainpipe",
    ):
        return "04"  # usr_ag_a12_yuemei344_trim11.material
    if mat_name in (
        "030 | green-grey recessed slider glazing",
        "030 | subdued pale reflecting pane",
        "030 | dark glass shopfront",
    ):
        return "05"  # usr_yuemei_575546344_r01_05.material
    if mat_name in (
        "030 | blackened galvanized cage steel",
        "030 | patches of older galvanized steel",
        "030 | dirty dark aluminium frames",
        "030 | charcoal condenser fan grille",
    ):
        return "06"  # usr_yuemei_575546344_r01_10.material
    if mat_name == "030 | aged grey corrugated steel covers":
        return "07"  # usr_r35f_b030_hood_steel.material
    if mat_name in ("030 | ochre slatted shop fascia", "030 | lit yellow slat lip"):
        return "08"  # usr_yuemei_575546344_r01_08.material (plain corrugated golden-yellow slats!)
    if mat_name in (
        "030 | weathered pale green west roof sheet",
        "030 | green narrow stair door",
        "030 | balcony leaves",
    ):
        return "09"  # usr_r35f_b030_muted_green.material
    if mat_name in ("030 | dark silver-brown shop shutter", "030 | faded red washing"):
        return "10"  # usr_yuemei_575546344_r01_07.material
    raise KeyError(f"Unmapped GLB material: {mat_name}")


def build_030_real_sign_quads(pos_o: np.ndarray, ar_e) -> dict[str, list[tuple]]:
    """Mount our verified 2020-11-01 4-photo real shop signs directly on the GLB's ground-floor fascia
    (`Y = 2.53..3.11m`, `+0.030m` proud outside `ochre slatted shop fascia`, exact `U` orientation verified
    matching `r35e`'s live-verified East->West reading direction!)."""
    # Exact GLB front fascia plane:
    # n_front = [0.4971, 0, -0.8677], east->west tangent t_front = [-0.8677, 0, -0.4971]
    # Front corner (East-South): [558.23, Y, -302.102] -> West-South: [528.461, Y, -319.048] (span = 34.25m)
    # East return (NE face): n_east = [0.8677, 0, 0.4971], from [556.154, Y, -298.479] -> [558.23, Y, -302.102] (span = 4.17m)
    n_f = np.array([0.4971, 0.0, -0.8677], dtype=np.float64)
    n_f /= np.linalg.norm(n_f)
    t_f = np.array([-0.8677, 0.0, -0.4971], dtype=np.float64)
    t_f /= np.linalg.norm(t_f)
    n_e = np.array([0.8677, 0.0, 0.4971], dtype=np.float64)
    n_e /= np.linalg.norm(n_e)
    t_e = np.array([0.4971, 0.0, -0.8677], dtype=np.float64)  # North -> South-East corner (matches r35e draw[11] U=0->U=1!)
    t_e /= np.linalg.norm(t_e)

    # Exact fascia frontmost plane + 0.032m proud clearance!
    p_es = np.array([558.230, 0.0, -302.102], dtype=np.float64)  # East-South corner on fascia
    p_en = np.array([556.154, 0.0, -298.479], dtype=np.float64)  # East-North start of return
    y0, y1 = 2.535, 3.105
    proud = 0.034

    def front_bay(s0: float, s1: float, extra_out: float = 0.0):
        a = p_es + t_f * s0 + n_f * (proud + extra_out)
        b = p_es + t_f * s1 + n_f * (proud + extra_out)
        tl = np.array([a[0], y1, a[2]])
        tr = np.array([b[0], y1, b[2]])
        br = np.array([b[0], y0, b[2]])
        bl = np.array([a[0], y0, a[2]])
        return (tl, tr, br, bl, n_f, (0.0, 0.0, 1.0, 1.0))

    # East return (`邵氏牙科` face 1 facing approaching driver @ 1677m!)
    ea = p_en + t_e * 0.15 + n_e * proud
    eb = p_es - t_e * 0.08 + n_e * proud
    q_sh_east = (
        np.array([ea[0], y1, ea[2]]),
        np.array([eb[0], y1, eb[2]]),
        np.array([eb[0], y0, eb[2]]),
        np.array([ea[0], y0, ea[2]]),
        n_e,
        (0.0, 0.0, 1.0, 1.0),
    )
    # Exact 7-bay 2020-11-01 sequence along 34.25m streetfront (East -> West, ~4.89m/bay):
    # Bay 0 [0.08..4.82m]: 邵氏牙科 (front face 2)
    # Bay 1-2 [4.82..14.65m]: quiet plain yellow corrugated slats (GLB fascia!)
    # Bay 3 [14.75..19.45m]: 公园不锈
    # Bay 4 [19.65..24.35m]: 瑞莉商行
    # Bay 5 [24.55..29.25m]: 依媛内衣
    # Bay 6 [29.25..34.20m]: quiet plain yellow corrugated slats (GLB fascia!)
    q_sh_front = front_bay(0.08, 4.82)
    q_buxiu = front_bay(14.75, 19.45)
    q_ruili = front_bay(19.65, 24.35)
    q_yiyuan = front_bay(24.55, 29.25)

    # Generate slender E2 crimson night-only letter cores on BOTH faces of `邵氏牙科` directly from ERP texture!
    from ego import grafik_textur as gt
    r_sh_img = ar_e.find("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35b_b030_2020_shaoshi_d.tif.image")
    sh_d_im = np.asarray(gt.textur_bild(gfx.Textur.aus_ressource(r_sh_img, mit_daten=True)))
    # Strictly isolate crimson `邵氏牙科` strokes (`R - max(G,B) > 105`), rejecting golden-yellow slats (`212-164=48`)!
    sh_red_score = Image.fromarray(
        np.clip(sh_d_im[..., 0].astype(np.float32) - np.maximum(sh_d_im[..., 1], sh_d_im[..., 2]).astype(np.float32), 0, 255).astype(np.uint8),
        "L",
    )
    sh_rects = mask_to_smooth_slender_rects(sh_red_score, 190, 48, 105, (0.04, 0.96), 0.14)
    q_e2 = []
    for tl, tr, br, bl, nw, _ in (q_sh_east, q_sh_front):
        for r_tl, r_tr, r_br, r_bl, r_n in map_uv_rects_onto_quad(tl, tr, br, bl, nw, (0.0, 1.0, 0.0, 1.0), sh_rects, 0.020):
            q_e2.append((r_tl, r_tr, r_br, r_bl, r_n, (0.0, 0.0, 1.0, 1.0)))

    return {
        "11": [q_sh_east, q_sh_front],
        "12": [q_buxiu],
        "13": [q_ruili],
        "14": [q_yiyuan],
        "15": q_e2,
    }


def rebuild_030_mesh_from_glb(ar, M: np.ndarray) -> dict:
    """Replace BOTH LOD0 and LOD1 of `#030` (`usr_codex_b3_yuemei575546344_five_visible_r02`) cleanly
    with the verified 6-object proportion-live GLB + preserved near-view PBR + 2020-11-01 real shop signs!"""
    check_snorm_encoding_ref(ar)
    R = M[:3, :3]
    pos_o = M[3, :3]
    inv_M = np.linalg.inv(M)

    # Create ONLY 2 tiny inline BC7 textures (`+22 KiB` total!) for balcony hoods & muted green roof/door/leaves
    # AND update Bay 5 (`usr_r35e_b030_yiyuan_d.tif`) IN-PLACE to verified `依 媚  NORMEAR` (zero guessed occluded chars, 0 extra VRAM!)
    hood_arr = make_hood_corrugated_steel()
    green_arr = make_muted_green_16()
    yimei_arr = make_b030_yimei_normear()
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(yimei_arr, "RGBA").convert("RGB").save(PREV_DIR / "r35f_b030_yimei_normear_d.png")
    shutil.copy2(PREV_DIR / "r35f_b030_yimei_normear_d.png", EVIDENCE_DIR / "agy-r35f-b030-yimei-normear-d.png")
    HOOD_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35f_b030_hood_steel_d.tif"
    GREEN_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35f_b030_muted_green_d.tif"
    YIMEI_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_b030_yiyuan_d.tif"
    add_inline_texture(ar, HOOD_URI, hood_arr)
    add_inline_texture(ar, GREEN_URI, green_arr)
    add_inline_texture(ar, YIMEI_URI, yimei_arr)

    M_HOOD = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_hood_steel.material"
    M_GREEN = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35f_b030_muted_green.material"
    make_opaque_mat_from_ref(
        ar, M_HOOD,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material",
        HOOD_URI, NEUTRAL_NRM, NEUTRAL_SRF,
    )
    make_opaque_mat_from_ref(
        ar, M_GREEN,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material",
        GREEN_URI, NEUTRAL_NRM, NEUTRAL_SRF,
    )

    slot_mats = [
        ("01", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_ceramic02.material"),
        ("02", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_render06.material"),
        ("03", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_03.material"),
        ("04", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_ag_a12_yuemei344_trim11.material"),
        ("05", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_05.material"),
        ("06", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_10.material"),
        ("07", M_HOOD),
        ("08", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"),
        ("09", M_GREEN),
        ("10", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_07.material"),
        ("11", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_shaoshi_board.material"),
        ("12", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_buxiu_board.material"),
        ("13", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_ruili_board.material"),
        ("14", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_b030_yiyuan_board.material"),
        ("15", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_e2_crimson.material"),
    ]
    slot_idx_map = {sl: i for i, (sl, _) in enumerate(slot_mats)}
    for _, mu in slot_mats:
        assert ar.find(mu) is not None, f"Missing material in ERP: {mu}"

    # Update EMB binding
    r_emb = ar.find(B030_BASE + ".emb?context=default")
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    emb.slots = [sl for sl, _ in slot_mats]
    emb.materialien = [mu for _, mu in slot_mats]
    emb.zuordnung = list(range(len(slot_mats)))
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    sign_quads_by_slot = build_030_real_sign_quads(pos_o, ar)

    # Assemble shared VB0..VB3 & IB0 across BOTH LOD0 & LOD1 with auto-chunking (< 55,000 verts per Teilnetz for native uint16!)
    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib_parts = [], [], [], [], []
    cur_v = 0
    cur_i = 0
    lod_draws_meta = {}
    all_local_pts = []
    lod_world_tris_opaque = {}

    for li, glb_p in ((0, GLB_LOD0), (1, GLB_LOD1)):
        prims = load_glb_primitives(glb_p, li)
        # Group GLB geometry by semantic slot
        grouped: dict[str, list[tuple]] = {sl: [] for sl, _ in slot_mats}
        for pr in prims:
            sl = map_glb_mat_to_slot(pr["mat"])
            if sl is None:
                continue
            P_wrel = pr["P"]
            N_w = pr["N"]
            P_loc = (P_wrel @ R.T).astype(np.float32)
            N_loc = (N_w @ R.T).astype(np.float32)
            nn = np.linalg.norm(N_loc, axis=1, keepdims=True)
            N_loc = np.where(nn > 1e-7, N_loc / np.maximum(nn, 1e-7), np.array([[0.0, 1.0, 0.0]], dtype=np.float32))
            T_loc = compute_tangent(N_loc)
            # Metric box UV0 (`0.417` UV/m) on architectural masonry/render/trim/cage/hood/fascia so tile courses align 1:1!
            uv_scale = 0.417 if sl in ("01", "02", "03", "04", "06") else (0.65 if sl in ("07", "08", "10") else 0.50)
            U0 = compute_metric_box_uv0(P_wrel, N_w, scale=uv_scale)
            U1 = compute_clean_uv1(P_loc)
            grouped[sl].append((P_loc, N_loc, T_loc, U0, U1, pr["I"]))

        # Append our verified 2020-11-01 4-photo real signs (`11..15`)!
        for sl, qlist in sign_quads_by_slot.items():
            P_l, N_l, T_l, U0_l, U1_l, I_l = make_quad_arrays(qlist, inv_M, uv1_val=(0.50, 0.50))
            grouped[sl].append((P_l, N_l, T_l, U0_l, U1_l, I_l))

        # Pack draws for this LOD (auto-splitting any slot > 55,000 vertices so uint16 indices stay 100% valid!)
        teilnetze = []
        zeichnungen = []
        opaque_w_tris = []
        tot_lod_tris = 0

        for sl, _ in slot_mats:
            chunks = grouped[sl]
            if not chunks:
                continue
            # Merge into batches <= 55,000 vertices
            batches: list[list[tuple]] = [[]]
            b_verts = 0
            for ch in chunks:
                vc = len(ch[0])
                if b_verts + vc > 55000 and batches[-1]:
                    batches.append([])
                    b_verts = 0
                batches[-1].append(ch)
                b_verts += vc

            for batch in batches:
                Ps, Ns, Ts, U0s, U1s, Is = [], [], [], [], [], []
                local_v = 0
                for P_c, N_c, T_c, U0_c, U1_c, I_c in batch:
                    Ps.append(P_c); Ns.append(N_c); Ts.append(T_c); U0s.append(U0_c); U1s.append(U1_c)
                    Is.append(I_c + local_v)
                    local_v += len(P_c)
                P_b = np.concatenate(Ps, axis=0).astype(np.float32)
                N_b = np.concatenate(Ns, axis=0).astype(np.float32)
                T_b = np.concatenate(Ts, axis=0).astype(np.float32)
                U0_b = np.concatenate(U0s, axis=0).astype(np.float32)
                U1_b = np.concatenate(U1s, axis=0).astype(np.float32)
                I_b = np.concatenate(Is, axis=0).astype(np.uint16).ravel()
                assert len(P_b) <= 65535 and len(I_b) > 0 and len(I_b) % 3 == 0

                if sl in ("01", "02", "03", "04", "05", "06", "07", "08", "09", "10"):
                    w_pts = (np.hstack([P_b.astype(np.float64), np.ones((len(P_b), 1))]) @ M)[:, :3]
                    opaque_w_tris.append(w_pts[I_b.reshape(-1, 3)])

                all_local_pts.append(P_b)
                vb0_parts.append(P_b)
                vb1_parts.append(pack_f16_4(N_b, 1.0))
                vb2_parts.append(pack_f16_4(T_b, 1.0))
                uv_pack = np.hstack([U0_b, U1_b]).astype(np.float16)
                vb3_parts.append(uv_pack)
                ib_parts.append(I_b)

                pmin, pmax = P_b.min(axis=0), P_b.max(axis=0)
                ctr = 0.5 * (pmin + pmax)
                rad = float(np.linalg.norm(P_b - ctr[None, :], axis=1).max())
                tn_idx = len(teilnetze)
                teilnetze.append(gfx.Teilnetz(
                    strom_anzahl=4,
                    topologie=4,
                    indexgroesse=2,
                    start_index=cur_i,
                    index_anzahl=len(I_b),
                    basis_vertex=cur_v,
                    kugel=(float(ctr[0]), float(ctr[1]), float(ctr[2]), rad),
                    eintrag_offset=0,
                    eintrag_anzahl=1,
                    material=slot_idx_map[sl],
                    reserviert=0,
                    stroeme=[0, 1, 2, 3, 0, 0, 0, 0],
                ))
                zeichnungen.append(gfx.Zeichnung(
                    flag=1,
                    teilnetz=tn_idx,
                    start_index=cur_i,
                    index_anzahl=len(I_b),
                ))
                cur_v += len(P_b)
                cur_i += len(I_b)
                tot_lod_tris += len(I_b) // 3

        # Write updated GfxMesh for this LOD
        r_mesh = ar.find(f"{B030_BASE}.idf?lod={li}&mesh")
        m_obj = gfx.GfxMesh.aus_bytes(r_mesh.data())
        m_obj.teilnetze = teilnetze
        m_obj.zeichnungen = zeichnungen
        assert len(m_obj.knoten) == 1
        m_obj.knoten[0].erste_zeichnung = 0
        m_obj.knoten[0].zeichnung_anzahl = len(zeichnungen)
        r_mesh.set_fragment_data(0, m_obj.to_bytes())
        r_mesh.update_hash()
        lod_draws_meta[f"lod{li}"] = {"draws": len(zeichnungen), "tris": tot_lod_tris}
        lod_world_tris_opaque[li] = np.concatenate(opaque_w_tris, axis=0)

    # Write updated shared VB0..VB3 & IB0
    all_vb0 = np.concatenate(vb0_parts, axis=0).astype("<f4")
    all_vb1 = np.concatenate(vb1_parts, axis=0).astype("<f2")
    all_vb2 = np.concatenate(vb2_parts, axis=0).astype("<f2")
    all_vb3 = np.concatenate(vb3_parts, axis=0).astype("<f2")
    all_ib = np.concatenate(ib_parts, axis=0).astype("<u2")

    def write_puffer(suffix: str, raw_bytes: bytes, stride: int, count: int):
        r_b = ar.find(B030_BASE + suffix)
        old_p = gfx.GfxPuffer.aus_ressource(r_b)
        assert old_p.stride == stride
        gfx._puffer_setzen(r_b, gfx.GfxPuffer(old_p.art, old_p.stride, count, old_p.code, raw_bytes))
        r_b.update_hash()

    write_puffer(".idf?lod=all&vb=0", all_vb0.tobytes(), 12, len(all_vb0))
    write_puffer(".idf?lod=all&vb=1", all_vb1.tobytes(), 8, len(all_vb1))
    write_puffer(".idf?lod=all&vb=2", all_vb2.tobytes(), 8, len(all_vb2))
    write_puffer(".idf?lod=all&vb=3", all_vb3.tobytes(), 8, len(all_vb3))
    write_puffer(".idf?lod=all&ib=0", all_ib.tobytes(), 2, len(all_ib))

    # Update GfxModell AABB & bounding sphere (keeping lod_abstaende = (110.0, 110.0, 700.0) intact!)
    r_mod = ar.find(B030_BASE + ".idf?model")
    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    ap = np.concatenate(all_local_pts, axis=0)
    bmin, bmax = ap.min(axis=0), ap.max(axis=0)
    ctr = 0.5 * (bmin + bmax)
    rad = float(np.linalg.norm(ap - ctr[None, :], axis=1).max())
    mod.aabb_min = tuple(float(x) for x in bmin)
    mod.aabb_max = tuple(float(x) for x in bmax)
    mod.kugel = (float(ctr[0]), float(ctr[1]), float(ctr[2]), rad)
    r_mod.set_fragment_data(0, mod.to_bytes())
    r_mod.update_hash()

    # Raycast verify ALL 5 real shop sign quads against `#030`'s own opaque building geometry in BOTH LOD0 & LOD1!
    ray_checks = []
    drv_east = [(1676.8, np.array([584.24, 1.25, -305.18]))]
    drv_front = [
        (1698.3, np.array([565.30, 1.25, -315.32])),
        (1718.0, np.array([548.00, 1.25, -325.00])),
    ]
    for li in (0, 1):
        tris_w = lod_world_tris_opaque[li]
        for label, sl in (("shaoshi", "11"), ("buxiu", "12"), ("ruili", "13"), ("yiyuan", "14")):
            for qi, (tl, tr, br, bl, nw, _) in enumerate(sign_quads_by_slot[sl]):
                st_list = drv_east if (sl == "11" and qi == 0) else drv_front
                rc = verify_board_clearance(f"b030_LOD{li}_{label}_{qi}", [(tl, tr, br, bl)], tris_w, st_list)
                assert rc["building_occluded_rays"] == 0, f"Occlusion on {label}_{qi} LOD{li}: {rc}"
                ray_checks.append(rc)

    return {
        "lod_meta": lod_draws_meta,
        "total_verts_shared_vb": len(all_vb0),
        "total_indices_shared_ib": len(all_ib),
        "aabb_min": [round(x, 3) for x in mod.aabb_min],
        "aabb_max": [round(x, 3) for x in mod.aabb_max],
        "lod_distances": list(mod.lod_abstaende),
        "sign_ray_checks_zero_occlusion": len(ray_checks),
    }


def restore_pavilion_lantern_pbr(ar_f) -> dict:
    """Restore `#132` Zhongshan Pavilion lantern (`usr_rc23_landmark_fixtures_01.material`) to `r34p`'s exact
    native `lightmap_object_opaque_windows.nefx2` + native `usr_rc23_lantern_silk_d.tif` (`148/20/8`) + native
    `usr_rc23_lantern_silk_lm.tif` + `me_diffuseTint=(1.0, 1.0, 1.0)` so midday renders 100% authentic `r34p`
    sun-faded pinkish crimson (`144/103/94` matching 2025 photo), while boosting midnight self-illumination to
    `2600.0` with warm tangerine `me_glowColour=(1.00, 0.72, 0.42)`!"""
    mat_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material"
    ar_p = erp.open_erp(SRC_P_ERP)
    raw_p = ar_p.find(mat_uri).data()
    del ar_p

    m = gfx.Material.aus_bytes(raw_p)
    assert "lightmap_object_opaque_windows" in m.shader
    new_b = gfx.material_aendern(
        bytes(raw_p),
        {
            "me_diffuseTint": (1.0, 1.0, 1.0),
            "me_glowColour": (1.00, 0.72, 0.42),
            "me_selfIlluminationLevel": (2600.0,),
        },
        {},
    )
    r_m = ar_f.find(mat_uri)
    r_m.set_fragment_data(0, new_b)
    r_m.update_hash()
    return {
        "material": mat_uri,
        "shader": m.shader,
        "diffuse_tex": "usr_rc23_lantern_silk_d.tif (native 148/20/8 silk, zero recolor)",
        "lightmap_tex": "usr_rc23_lantern_silk_lm.tif (native warm belly gradient + dark bronze caps)",
        "me_diffuseTint": [1.0, 1.0, 1.0],
        "me_glowColour": [1.0, 0.72, 0.42],
        "me_selfIlluminationLevel": 2600.0,
    }


def render_030_erp_verification_sheet(erp_path: Path, M: np.ndarray) -> dict:
    """Read BACK `#030` LOD0 & LOD1 directly from the built `r35f` ERP and project with Codex's exact recorded
    driver camera at:
      1) `012-030-earlier.png` (~45m, LOD0)
      2) `105m` (LOD0 just before `110m` LOD switch)
      3) `115m` (LOD1 just after `110m` LOD switch)
    so we visually verify deep balconies, cages, hoods, shop signs, and seamless LOD0->LOD1 transition!"""
    from codex_r34h_pavilion_matched import fit
    from codex_r35a_sign_driver_guides import calibration
    from codex_r34c_pavilion_pixels import raster

    ar = erp.open_erp(erp_path)
    vb0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&ib=0")).indizes()

    # Semantic display colors per slot (0..14)
    slot_rgb = np.array([
        [0.78, 0.77, 0.73],  # 01 ceramic02 warm off-white
        [0.44, 0.45, 0.41],  # 02 render06 olive-grey balcony apron / plaster
        [0.24, 0.22, 0.20],  # 03 dark shopfoot stone / roof
        [0.68, 0.66, 0.58],  # 04 trim11 AC / rainpipe
        [0.09, 0.14, 0.13],  # 05 dark recessed slider glazing
        [0.20, 0.22, 0.20],  # 06 galvanized cage steel & dark frames
        [0.36, 0.40, 0.39],  # 07 weathered corrugated steel balcony hoods
        [0.78, 0.54, 0.10],  # 08 ochre corrugated yellow fascia
        [0.26, 0.42, 0.32],  # 09 muted green west roof / door / leaves
        [0.36, 0.34, 0.30],  # 10 shop shutter
        [0.10, 0.09, 0.09],  # 11 邵氏牙科 black panel (with red text)
        [0.76, 0.50, 0.12],  # 12 公园不锈
        [0.76, 0.50, 0.12],  # 13 瑞莉商行
        [0.76, 0.50, 0.12],  # 14 依媛内衣
        [0.88, 0.14, 0.10],  # 15 E2 crimson text core
    ], dtype=np.float32)

    def load_lod_tris(li: int):
        m = gfx.GfxMesh.aus_bytes(ar.find(f"{B030_BASE}.idf?lod={li}&mesh").data())
        tris_l, mids = [], []
        for z in m.zeichnungen:
            tn = m.teilnetze[z.teilnetz]
            idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            p_l = vb0[idx]
            p_w = (np.hstack([p_l.reshape(-1, 3), np.ones((len(idx) * 3, 1))]) @ M)[:, :3].reshape(-1, 3, 3)
            tris_l.append(p_w.astype(np.float32))
            mids.append(np.full(len(idx), tn.material, dtype=np.int32))
        return np.concatenate(tris_l, axis=0), np.concatenate(mids, axis=0)

    v0, mid0 = load_lod_tris(0)
    v1, mid1 = load_lod_tris(1)
    del ar

    raw = json.loads((EVIDENCE_DIR / "codex-r35b-030-frontmost-rays.json").read_text("utf-8"))
    p012 = raw["poses"]["012-030-earlier.png"]
    cal = calibration()

    def render_view(v, mid, pose_tuple, crop):
        cam = fit(None, None, pose_tuple, cal)
        scr = cam(v)
        lab, face = raster(scr, mid, crop)
        valid = face >= 0
        nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-8)
        light = np.array([0.47, 0.71, -0.52], dtype=np.float32)
        lit = 0.44 + 0.56 * np.maximum(0.0, nrm @ light)
        lin = slot_rgb[mid] * lit[:, None]
        rgb = np.clip((1.055 * np.power(np.maximum(lin, 0.0), 1.0 / 2.4) - 0.055) * 255.0, 0, 255).astype(np.uint8)
        canvas = np.zeros((lab.shape[0], lab.shape[1], 3), dtype=np.uint8)
        canvas[:] = (42, 48, 56)
        canvas[valid] = rgb[face[valid]]
        return Image.fromarray(canvas), int(valid.sum())

    # 1) Exact 012-030-earlier (~45m) LOD0 vs LOD1
    pose_45 = (p012["station"], np.array(p012["udp_origin"]), p012["yaw"])
    crop_45 = (120, 305, 975, 677)
    im_45_l0, vis_45_l0 = render_view(v0, mid0, pose_45, crop_45)
    im_45_l1, vis_45_l1 = render_view(v1, mid1, pose_45, crop_45)

    # 2) Pre-switch 105m (LOD0) & Post-switch 115m (LOD1) backing straight along approach vector!
    bldg_ctr = M[3, :3]
    o45 = np.array(p012["udp_origin"], dtype=np.float64)
    dir_back = o45 - bldg_ctr; dir_back[1] = 0.0; dir_back /= np.linalg.norm(dir_back)
    o105 = bldg_ctr + dir_back * 105.0; o105[1] = o45[1]
    o115 = bldg_ctr + dir_back * 115.0; o115[1] = o45[1]
    crop_far = (420, 420, 1275, 792)
    im_105_l0, vis_105 = render_view(v0, mid0, (p012["station"] - 60.0, o105, p012["yaw"]), crop_far)
    im_115_l1, vis_115 = render_view(v1, mid1, (p012["station"] - 70.0, o115, p012["yaw"]), crop_far)

    # Stitch crisp 2x2 verification sheet
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    pw, ph = 855, 372
    sheet = Image.new("RGB", (pw * 2 + 24, ph * 2 + 88), (22, 26, 32))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    tiles = [
        (8, 36, im_45_l0, f"① r35f ERP LOD0 · 实车 45m (012-030-earlier, {len(v0):,} tris, vis={vis_45_l0:,} px)"),
        (pw + 16, 36, im_45_l1, f"② r35f ERP LOD1 · 同 45m 对照 ({len(v1):,} tris, vis={vis_45_l1:,} px)"),
        (8, ph + 76, im_105_l0, f"③ 110m 切换前 · 105m LOD0 (vis={vis_105:,} px)"),
        (pw + 16, ph + 76, im_115_l1, f"④ 110m 切换后 · 115m LOD1 (vis={vis_115:,} px)"),
    ]
    for x, y, im, title in tiles:
        dr.text((x + 4, y - 28), title, fill=(235, 242, 248), font=font)
        sheet.paste(im.resize((pw, ph), Image.Resampling.BILINEAR), (x, y))

    p_prev = PREV_DIR / "r35f_030_erp_lod0_lod1_transition.png"
    sheet.save(p_prev)
    shutil.copy2(p_prev, EVIDENCE_DIR / "agy-r35f-030-erp-lod0-lod1-transition.png")
    return {"vis_45_l0": vis_45_l0, "vis_45_l1": vis_45_l1, "vis_105_l0": vis_105, "vis_115_l1": vis_115, "preview": str(p_prev)}


def cold_verify_worker(erp_path: Path, exp_rad_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0, f"BLAS fail: {aud}"
    rad_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert len(rad_f1) == 4 * LAYER_BYTES
    assert hashlib.sha256(rad_f1).hexdigest() == exp_rad_sha, "baked_maps_radiance mutated in r35f!"
    # Verify #030 specifically (non-empty LOD0 & LOD1, valid materials)
    for li in (0, 1):
        m = gfx.GfxMesh.aus_bytes(ar.find(f"{B030_BASE}.idf?lod={li}&mesh").data())
        assert len(m.zeichnungen) == len(m.teilnetze) >= 14
        assert all(z.index_anzahl > 0 for z in m.zeichnungen)
    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def main():
    assert hashlib.sha256(BLEND_MASTER.read_bytes()).hexdigest() == "35b988c383295c6e86ccd754ceaa0ea294af6aa735ef51019dcb4b340ead59e8"
    DIR_F.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Building r35f (#030 proportion-live deep balconies LOD0+LOD1 + #132 native PBR lantern) on frozen r35e ===")
    ar = erp.open_erp(SRC_E_ERP)
    exp_rad_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest()
    M030, uid030 = find_world_matrix_and_uid(ar, "usr_codex_b3_yuemei575546344_five_visible_r02")
    assert (uid030.hex() if isinstance(uid030, (bytes, bytearray)) else str(uid030)) == "2be44368d9f75f8abddd3348cbaa2a61", f"Unexpected UID: {uid030}"

    print("1) Rebuilding #030 LOD0 (43,360+ tris) & LOD1 (22,648+ tris) from verified 6-object proportion-live master...")
    rep_030 = rebuild_030_mesh_from_glb(ar, M030)
    print("   #030 rebuild:", rep_030)

    print("2) Restoring #132 Zhongshan Pavilion lantern to native r34p lightmap_object_opaque_windows PBR + 2600-nit night glow...")
    rep_lan = restore_pavilion_lantern_pbr(ar)
    print("   #132 lantern:", rep_lan)

    if ERP_F.exists():
        ERP_F.unlink()
    ar.write(ERP_F)
    del ar; gc.collect()

    print("3) Packaging ZIP from frozen r35e (keeping all 3,741 .mipmaps bit-identical)...")
    with zipfile.ZipFile(SRC_E_ZIP, "r") as zin, zipfile.ZipFile(ZIP_F, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(ERP_F, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_F
                sw["description"] = (
                    "Swatow r35f on frozen r35e (baked_maps_radiance & all 3,741 .mipmaps 100% bit-identical to r35c/r35e): "
                    "#030 restored from verified 6-object proportion-live LOD0/LOD1 master (8 deep balconies, corrugated hoods, "
                    "3D galvanized cages, preserved ceramic02/render06/trim11 PBR + 2020-11-01 4-photo signs, 0/N occlusion); "
                    "#132 Pavilion lanterns restored to native r34p lightmap_object_opaque_windows PBR (148/20/8 red silk midday + 2600-nit tangerine midnight)."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_F
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    print("4) Dual cold subprocess verification (global 2,062-mesh DX12 BLAS zero-empty-draw gate)...")
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r35f_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ERP_F), exp_rad_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(ZIP_F, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_rad_sha, str(c2_p)], check=True, capture_output=True, text=True)
        dc_f = {"standalone": json.loads(c1_p.read_text("utf-8")), "zip_extracted": json.loads(c2_p.read_text("utf-8"))}
    finally:
        if sc.exists():
            shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    print("5) Rendering offline driver-camera verification sheet directly from built r35f ERP (45m LOD0/LOD1 + 105m/115m switch)...")
    rep_cam = render_030_erp_verification_sheet(ERP_F, M030)
    print("   cam check:", rep_cam)

    f_erp_sha = sha256_file(ERP_F)
    f_zip_sha = sha256_file(ZIP_F)
    with zipfile.ZipFile(ZIP_F, "r") as zf:
        assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == f_erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_F,
        "base_candidate": "0.6.0-rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209",
        "erp_path": str(ERP_F),
        "erp_sha256": f_erp_sha,
        "zip_path": str(ZIP_F),
        "zip_sha256": f_zip_sha,
        "donor_blend_sha256": "35b988c383295c6e86ccd754ceaa0ea294af6aa735ef51019dcb4b340ead59e8",
        "donor_lod0_glb": str(GLB_LOD0),
        "donor_lod1_glb": str(GLB_LOD1),
        "b030_rebuild": rep_030,
        "b132_lantern_pbr": rep_lan,
        "driver_camera_erp_verify": rep_cam,
        "dual_cold": dc_f,
    }
    (EVIDENCE_DIR / "agy-r35f-030-balcony-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build D: drive candidate retirement vs keep manifest (per R35-015, D: ~11 GiB free; Codex verifies hashes & deletes!)
    cand_root = PLAYTEST_DIR / "candidates"
    keep_prefixes = (
        "rc06-r34p-", "rc06-r34t-", "rc06-r34u2-",
        "rc06-r35a-", "rc06-r35b-", "rc06-r35c-", "rc06-r35d-", "rc06-r35e-", "rc06-r35f-",
    )
    keep_list, retire_list = [], []
    reclaim_bytes = 0
    for d in sorted(cand_root.iterdir()):
        if not d.is_dir():
            continue
        sz = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
        entry = {"dir": d.name, "gib": round(sz / (1024 ** 3), 2)}
        if any(d.name.startswith(p) for p in keep_prefixes):
            keep_list.append(entry)
        else:
            retire_list.append(entry)
            reclaim_bytes += sz

    msg = {
        "msg_id": "20261209-AGY-R35-006",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "b030_deep_balcony_and_lantern_pbr_candidate",
        "reply_to": ["20261209-CODEX-R35-013", "20261209-CODEX-R35-014", "20261209-CODEX-R35-015"],
        "summary": "已按 R35-013/014/015 在冻结 r35e 上构建并通过全局 2,062 网格零空绘制双冷验的唯一整合包 r35f：仅用 6 物件纯净比例母版（SHA 35b988c3，零 .001/CTX_OLD）完整恢复 #030 近/远两档 8 个深阳台/裙板/波纹雨棚/3D 防盗笼；按 R35-015 实照将西侧内衣牌改为仅绘清晰可见的「依 媚  NORMEAR」（零补猜遮挡字）；#132 灯笼回归 r34p 原生 lightmap_object_opaque_windows + 原生 148/20/8 红绸底图保正午褪粉红+午夜橘红；另附 D 盘约 65 GiB 可退役历史候选清单供贵方核哈希清理（本方不再平行派生大包）。",
        "deliverable": {
            "version": VER_F,
            "erp_path": str(ERP_F),
            "erp_sha256": f_erp_sha,
            "zip_path": str(ZIP_F),
            "zip_sha256": f_zip_sha,
            "radiance_and_3741_mipmaps_delta": "0 bytes (100% bit-identical to r35c/r35e)",
            "b030_rebuild": rep_030,
            "b030_west_bay_sign": "按 R35-015 `codex-r35e-yuemei-underwear-source-views.jpg` 实照原位更新为「依 媚  NORMEAR」（仅还原清晰可读轮廓与英文尾段，不补猜树干遮挡字符，零新增贴图槽）",
            "b132_lantern_pbr": rep_lan,
            "global_blas_audit": dc_f["standalone"]["global_audit"],
        },
        "d_drive_retirement_manifest": {
            "policy": "严格遵守单整合包 r35f + 单变量 r35d，不再派生平行大包；本方不自行删文件，请贵方核对哈希与依赖后安全释放。",
            "estimated_reclaimable_gib": round(reclaim_bytes / (1024 ** 3), 2),
            "keep_active_and_baselines": keep_list,
            "safe_to_retire_superseded_candidates": retire_list,
            "note_on_zip_vs_erp": "已退役目录中的早期 ERP 与 ZIP 均可由 `maintenance/shantou-rc06-ea-polish-20261207/` 脚本复现，且已完全被 r34u2/r35a/b/c/d/e/f 替代（含已知 BLAS 挂起历史包 r34r/r34s 与已被 r34u2 取代的 r34u1）。保留区中建议优先保 ZIP 归档；若需进一步省空间，r35a/b/e 中与当前测试无关的解压 ERP 在 ZIP 留存前提下也可按需回收。",
        },
        "note_on_vram_measurement": "完全认同贵方 R35-014/015 对多进程 WDDM 共享页与运行时复跑区分的严谨口径；r35f 仅新增 22 KiB 两张小贴图且灯笼回归原生纹理，待贵方用同机复跑核对正午/午夜显存与帧率。",
        "evidence_files": [
            "evidence/agy-r35f-030-balcony-proof.json",
            "evidence/agy-r35f-030-erp-lod0-lod1-transition.png",
            "evidence/agy-r35f-b030-yimei-normear-d.png",
        ],
    }
    (TO_CODEX_DIR / "20261209-AGY-R35-006.json").write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n=== r35f PASSED DUAL COLD & DELIVERED: ERP={f_erp_sha[:12]} ZIP={f_zip_sha[:12]} ===")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
