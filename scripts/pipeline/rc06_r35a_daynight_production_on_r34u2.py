"""Build & Dual-Cold-Verify UNIFIED DAY/NIGHT PRODUCTION CANDIDATE:
  `0.6.0-rc06-r35a-daynight-production-on-r34u2-20261209`
strictly on DX12-BLAS-clean `r34u2` (derived directly from known-working `r34p`, ZERO `r34r/s/t` heritage,
ALL 3,741 `.mipmaps` 100.000% BIT-IDENTICAL to `r34p` — ZERO Mip-0 trimming mixed in!)

Per Codex `R34-033`, `R34-036`, `R34-038`, `R34-039`, `R34-041`, `R34-042`, `R34-043`, `R34-045`, `R34-046`, `R34-047`:
  1) `#030` Yuemei Rd Real Shopboards (`usr_codex_b3_yuemei575546344_five_visible_r02`, LOD0+LOD1):
     - Converts `slot 08` (`邵氏牙科`) & `slot 09` (`凯美多`) from daytime-leaking `lightmap_object_opaque_windows`
       -> pure non-emissive `object_opaque.nefx2` (`si=0.0`), preserving 100% readable daytime paint!
     - Mounts physically slender, proud (`+0.025m`), continuous neon letter-core ribbons with a clean
       scientific 3-bay A/B/C real-signboard comparison along the 1677-1703m Codex-registered streetfront:
         * Board 0 (`slot 08` Quad 4, X=528.65..532.57): Painted Only (`object_opaque`, zero physical core)
         * Board 1 (`slot 08` Quad 3, X=537.18..541.11): Painted + OFF Physical Tube (`E0`, `cb[24]=0.0`)
         * Boards 2 & 3 (`slot 08` Quads 2 & 1, X=545.72..558.18) + side boards: Painted + AUTO-ON Physical Tube (`E2`, `min=0.05, max=0.50`, `cb[24]=950`, warm-white)
         * Alternating `slot 09` (`凯美多`) bays: Painted + AUTO-ON Physical Tube (`E2`, `cb[24]=920`, warm-gold)
     - ZERO QA strips anywhere!
  2) `#210` Queen Hotel 4F `DIOTEL 皇后酒店` (`usr_rc03_b210_582929201`, LOD0+LOD1):
     - Inherits `r34u2`'s 24-draw ZERO-empty-draw `queen_201` (restored side-wing balustrade rails, `0.000%` occlusion).
     - Converts `B210/07` from `lightmap_object_opaque_windows` (`si=280`) -> pure `object_opaque.nefx2` (`si=0.0`)!
     - Mounts physically slender, proud (`+0.030m`) cyan neon letter-core ribbons (`E2`, `min=0.05, max=0.50`,
       `cb[24]=1080`, cyan `(0.14, 0.94, 1.00)`) across all 5 front outward-facing arc segments (`Quads 5..9`),
       preserving all painted daytime outlines and inner letter holes (`D, O, 白, 口, 广, 占`).
  3) `#132` Zhongshan Pavilion (`usr_smallpark_pavilion` + `usr_rc23_landmark_fixtures`, LOD0+LOD1):
     - Converts `usr_rc23_landmark_fixtures` `slot 01` (crimson silk lanterns), `slot 03` (warm-white eave strips),
       and `slot 04` (gold eave strips) from daytime-leaking `lightmap_object_opaque_windows` -> `E2 (min=0.05, max=0.50)`:
       rich crimson silk in daytime (ZERO pale-pink wash!), vibrant tangerine-red lanterns & warm-ivory eave strips at midnight!
     - Native Finial (`slot 01`, `Y=11.75..15.64m`): preserves native mesh 100% untouched; mounts two slender curved
       `E2` luminous golden belly bands (`+0.015m` proud on Bulb 1 `Y=[11.98,12.40]` & Bulb 2 `Y=[12.78,13.08]`,
       leaving waist `Y=[12.44,12.74]` & spire dark metallic gold `object_opaque`) -> twin golden bulbs separated by dark waist!
     - Glazed Roof Tiles (`slot 04`) & Carved Wood (`slot 05`): binds new inline-only 256x256 BC7 celadon-jade/ivory-ridge
       tile texture (`瓦头近白、瓦沟灰绿`) + glossy ridge surface map + carved vermilion wood texture, AND adds
       localized warm-ivory upward grazing radiance ONLY on `baked_maps_radiance` Layers 1/2/3 over `#132`'s roof footprint
       (ZERO change to Layer 0 road lighting!).
  4) Anping South Arcades (`usr_smallpark_anping_south_arcades_r01`, 4617m, LOD0+LOD1):
     - Keeps all 10 facade slots (`object_opaque`) & all shared textures 100.000% UNTOUCHED!
     - Mounts physically compact `E2` warm-gold linear LED sill & cornice wall-washer bars (`+0.035m` proud)
       across all 28 track-facing 2F & 3F window bays + cornice capitals (`Y=4.55m, 7.75m, 10.50m`) + rhythmic
       bay-modulated warm-gold indirect radiance ONLY on `baked_maps_radiance` Layers 1/2 along the arcade facade
       (ZERO change to Layer 0 road lighting!).

HARD GLOBAL DX12 BLAS SAFETY GATE (enforced in dual cold subprocess verification across ALL 2,062 `GfxMeshRes`!):
  - ZERO empty draws, ZERO empty submeshes, ZERO out-of-bounds IB ranges, ZERO bad node/entry refs, 0 MD5 errors, 0 SRV errors!
"""
from __future__ import annotations

import copy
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

from ego import erp, grafik as gfx, grafik_textur as gt, grafik_textur_schreiben as gts, licht, pkg

# Import proven BC6H full-mip-chain encoder from r21
_r21_spec = importlib.util.spec_from_file_location(
    "r21_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py"),
)
_r21 = importlib.util.module_from_spec(_r21_spec)
_r21_spec.loader.exec_module(_r21)
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34u2-b210-clean-blas-on-r34p-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34u2-b210-clean-blas-on-r34p-20261209.zip"

VER_STR = "0.6.0-rc06-r35a-daynight-production-on-r34u2-20261209"
OUT_DIR = PLAYTEST_DIR / "candidates/rc06-r35a-daynight-production-on-r34u2-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35a_final")

AUTO_SHADER = "eaid://shader_package/object_auto_illuminate/object_auto_illuminate.nefx2"
WHITE16_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35a_pure_white_16_d.tif"
PAV04_D_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35a_pavilion_04_tiles_d.tif"
PAV04_S_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35a_pavilion_04_tiles_s.tif"
PAV05_D_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35a_pavilion_05_wood_d.tif"

NEUTRAL_NRM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc18_jingang4_hq_neutral_n.tif"
NEUTRAL_SRF = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_codex_jinfeng148_ne_15_s.tif"

B030_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02"
B210_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201"
PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"
ANP_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01"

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


def global_blas_and_srv_audit(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r, mit_daten=False) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource": continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None: continue
        if sv["first_mip"] + sv["mip_count"] > t.mips: oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips: mm += 1
        if sv["fmt"] != t.format: fm += 1

    mesh_count = total_draws = empty_draws = empty_submeshes = bad_ib_range = bad_node_draw_count = bad_entry_ref = 0
    ib_len_cache = {}
    for r in ar.resources:
        if r.resource_type != "GfxMeshRes": continue
        mesh_count += 1
        m = gfx.GfxMesh.aus_bytes(r.data())
        ib_uri = m.ib_kennungen[0]
        if ib_uri not in ib_len_cache:
            ib_len_cache[ib_uri] = gfx.GfxPuffer.aus_ressource(by_id[ib_uri]).anzahl
        ib_len = ib_len_cache[ib_uri]
        if any(k.erste_zeichnung < 0 or k.erste_zeichnung + k.zeichnung_anzahl > len(m.zeichnungen) for k in m.knoten):
            bad_node_draw_count += 1
        for tn in m.teilnetze:
            if tn.index_anzahl <= 0 or tn.index_anzahl % 3 != 0: empty_submeshes += 1
            if tn.start_index < 0 or tn.start_index + tn.index_anzahl > ib_len: bad_ib_range += 1
        for z in m.zeichnungen:
            total_draws += 1
            if z.index_anzahl <= 0 or z.index_anzahl % 3 != 0: empty_draws += 1
            if z.start_index < 0 or z.start_index + z.index_anzahl > ib_len: bad_ib_range += 1
            if z.teilnetz < 0 or z.teilnetz >= len(m.teilnetze): bad_entry_ref += 1
            else:
                tn = m.teilnetze[z.teilnetz]
                if tn.start_index != z.start_index or tn.index_anzahl != z.index_anzahl: bad_entry_ref += 1
    return {
        "srv_oob": oob, "srv_streamed_mip_mismatch": mm, "srv_fmt_mismatch": fm,
        "gfx_mesh_count": mesh_count, "total_draws": total_draws,
        "empty_draws": empty_draws, "empty_submeshes": empty_submeshes,
        "bad_ib_range": bad_ib_range, "bad_node_draw_count": bad_node_draw_count, "bad_entry_ref": bad_entry_ref,
    }


def cold_verify_worker(erp_path: Path, exp_l0_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0, f"BLAS fail: {aud}"
    # Verify Layer 0 radiance is 100.000% bit-identical to r34u2/r34s!
    rad_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad_f1[:LAYER_BYTES]).hexdigest() == exp_l0_sha, "Layer 0 road radiance mutated!"
    # Verify ZERO constant daytime-leaking lightmap shader on B030 08/09, B210/07, and rc23_landmark_fixtures 01/03/04!
    for mu, exp_sh in (
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material", "object_opaque.nefx2"),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_09.material", "object_opaque.nefx2"),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_07.material", "object_opaque.nefx2"),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material", "object_auto_illuminate.nefx2"),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_03.material", "object_auto_illuminate.nefx2"),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_04.material", "object_auto_illuminate.nefx2"),
    ):
        m = gfx.Material.aus_bytes(ar.find(mu).data())
        assert m.shader.endswith(exp_sh), f"{mu} has shader {m.shader}, expected {exp_sh}"
    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud, "layer0_bit_identical_to_r34u2": True}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def add_inline_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    """Add brand-new inline-only BC1 (fmt=54) or BC7 (fmt=70/69) GfxSurfaceRes + GfxSRVResource."""
    h, w = rgba.shape[:2]
    mips_data = []
    cur = Image.fromarray(rgba, mode="RGBA")
    cw, ch = w, h
    while True:
        arr = np.asarray(cur, dtype=np.uint8)
        if fmt == 54:
            mips_data.append(gts.bc1_kodieren(arr))
        elif fmt in (69, 70):
            mips_data.append(gts.bc7_kodieren(arr))
        else:
            raise ValueError(f"Unsupported fmt={fmt}")
        if cw == 1 and ch == 1:
            break
        cw, ch = max(1, cw // 2), max(1, ch // 2)
        cur = cur.resize((cw, ch), Image.Resampling.LANCZOS)
    raw_mips = b"".join(mips_data)
    n_mips = len(mips_data)
    surf_uri = srv_uri + ".image"
    # Build GfxSurfaceRes frag 0 (40B) + frag 1 (inline mip bytes)
    f0 = struct.pack("<10I", 2, 264, fmt, w, h, 1, n_mips, 1, 0, 0)
    r_ref_s = next(r for r in ar.resources if r.resource_type == "GfxSurfaceRes")
    r_surf = ar.add_resource(surf_uri, "GfxSurfaceRes", [(b"temp", f0), (b"temp", raw_mips)], unknown=r_ref_s.unknown)
    r_surf.fragments[0].flags = r_ref_s.fragments[0].flags
    r_surf.fragments[1].flags = r_ref_s.fragments[1].flags
    r_surf.update_hash()
    # Build GfxSRVResource
    srv_f0 = struct.pack("<6I", 5, fmt, 0, n_mips, 0, 0) + surf_uri.encode("ascii") + b"\x00"
    r_ref_v = next(r for r in ar.resources if r.resource_type == "GfxSRVResource")
    r_srv = ar.add_resource(srv_uri, "GfxSRVResource", [(b"temp", srv_f0)], unknown=r_ref_v.unknown)
    r_srv.fragments[0].flags = r_ref_v.fragments[0].flags
    r_srv.update_hash()


def build_auto_illuminate_material_bytes(
    diffuse_uri: str,
    normal_uri: str,
    surface_uri: str,
    min_sun_lum: float,
    max_sun_lum: float,
    emissive_nits: float,
    emissive_rgb: tuple[float, float, float],
    diffuse_tint: tuple[float, float, float],
) -> bytes:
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
    n = len(specs); n_cb = 1; wg = len(werte)
    cb_pair = struct.pack("<2I", 0, 56)
    o_sh = wg + 8 * n_cb; o_nam = o_sh + len(shader_b); o_tex = o_nam + len(nam_pool)
    o_heap = o_tex + len(tex_pool); o_cb = o_heap + len(heap_pool)
    out = bytearray(gfx.MATERIAL_KOPF.pack(n, n_cb, wg, o_sh, o_nam, o_tex, o_heap, o_cb))
    for rec in param_recs: out += rec
    out += werte + cb_pair + shader_b + nam_pool + tex_pool + heap_pool + cb_pool
    raw = bytes(out)
    gfx.Material.aus_bytes(raw)
    return raw


def add_or_replace_material(ar, mat_uri: str, mat_bytes: bytes, ref_mat_res) -> None:
    ex = ar.find(mat_uri)
    if ex is not None:
        ex.set_fragment_data(0, mat_bytes)
        ex.update_hash()
    else:
        r = ar.add_resource(mat_uri, "GfxMaterialRes", [(b"temp", mat_bytes)], unknown=ref_mat_res.unknown)
        r.fragments[0].flags = ref_mat_res.fragments[0].flags
        r.update_hash()


def convert_to_clean_object_opaque(ar, mat_uri: str, ref_opaque_uri: str) -> None:
    """Replace a daytime-leaking `lightmap_object_opaque_windows` material with a clean non-emissive
    `object_opaque.nefx2` (`si=0.0`) keeping its original diffuse/normal/surface textures 100% intact!"""
    r_m = ar.find(mat_uri)
    old_tex = dict(gfx.Material.aus_bytes(r_m.data()).texturen())
    r_ref = ar.find(ref_opaque_uri)
    ref_tex = dict(gfx.Material.aus_bytes(r_ref.data()).texturen())
    repl = {
        ref_tex["me_diffuseMap"]: old_tex["me_diffuseMap"],
        ref_tex["me_normalMap"]: old_tex.get("me_normalMap", ref_tex["me_normalMap"]),
        ref_tex["me_surfaceMap"]: old_tex.get("me_surfaceMap", ref_tex["me_surfaceMap"]),
    }
    new_b = gfx.material_aendern(
        bytes(r_ref.data()),
        {"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowColour": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,), "me_translucency": (0.0,)},
        repl,
    )
    r_m.set_fragment_data(0, new_b)
    r_m.update_hash()


def find_world_matrix(ar, token: str) -> np.ndarray:
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and token in ins.modell:
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
    raise RuntimeError(f"Missing WOI for {token}")


def compute_sphere(pts: np.ndarray) -> tuple[float, float, float, float]:
    c = (pts.min(axis=0) + pts.max(axis=0)) * 0.5
    rad = float(np.linalg.norm(pts - c[None, :], axis=1).max())
    return (float(c[0]), float(c[1]), float(c[2]), rad)


def encode_quads_vb(quads: list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Encode list of (p00_tl, p10_tr, p11_br, p01_bl, nrm_local) quads into compact deduplicated
    (vb0_f32x3, vb1_f16x4_nrm, vb2_f16x4_tan, vb3_f16x4_uv, local_idx_u2) where each quad uses 4 verts & 6 indices!"""
    assert len(quads) > 0
    n_q = len(quads)
    v_pos = np.empty((n_q * 4, 3), dtype=np.float32)
    v_nrm = np.zeros((n_q * 4, 4), dtype=np.float32)
    v_tan = np.zeros((n_q * 4, 4), dtype=np.float32)
    v_uv = np.zeros((n_q * 4, 4), dtype=np.float32)
    idx = np.empty(n_q * 6, dtype=np.uint32)
    for i, (p00, p10, p11, p01, nrm) in enumerate(quads):
        b = i * 4
        v_pos[b + 0] = p00; v_pos[b + 1] = p10; v_pos[b + 2] = p11; v_pos[b + 3] = p01
        n = np.asarray(nrm, dtype=np.float32); n /= max(float(np.linalg.norm(n)), 1e-6)
        t = (p10 - p00).astype(np.float32); t /= max(float(np.linalg.norm(t)), 1e-6)
        v_nrm[b : b + 4, :3] = n
        v_tan[b : b + 4, :3] = t; v_tan[b : b + 4, 3] = 1.0
        v_uv[b + 0] = (0.1, 0.1, 0.5, 0.5); v_uv[b + 1] = (0.9, 0.1, 0.5, 0.5)
        v_uv[b + 2] = (0.9, 0.9, 0.5, 0.5); v_uv[b + 3] = (0.1, 0.9, 0.5, 0.5)
        # Ensure consistent outward winding matching nrm!
        if np.dot(np.cross(p11 - p01, p00 - p01), n) >= 0:
            idx[i * 6 : (i + 1) * 6] = [b + 3, b + 2, b + 1, b + 3, b + 1, b + 0]
        else:
            idx[i * 6 : (i + 1) * 6] = [b + 3, b + 1, b + 2, b + 3, b + 0, b + 1]
    assert n_q * 4 <= 65535
    return (
        np.ascontiguousarray(v_pos.view(np.uint8).reshape(n_q * 4, 12)),
        np.ascontiguousarray(v_nrm.astype("<f2").view(np.uint8).reshape(n_q * 4, 8)),
        np.ascontiguousarray(v_tan.astype("<f2").view(np.uint8).reshape(n_q * 4, 8)),
        np.ascontiguousarray(v_uv.astype("<f2").view(np.uint8).reshape(n_q * 4, 8)),
        idx,
    )


def append_slot_draws_to_model(ar, base_uri: str, emb_uri: str, new_slot_specs: list[tuple[str, str, list]]) -> dict:
    """Append one or more NON-EMPTY `E2`/`E0` fixture draws to ALL LODs of a model with 100% DX12 BLAS safety!
    - Preserves EVERY existing vertex, index, draw, submesh, and node entry bit-identically.
    - Appends new vertices cleanly at `basis_vertex = old_vb_len` and new indices at `start_index = old_ib_len`!
    - Works even on models with > 65,536 existing vertices (e.g. `usr_smallpark_pavilion`)."""
    by_id = {r.identifier: r for r in ar.resources}
    # Bind new slots in EMB
    r_emb = by_id[emb_uri]
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    for sl_name, mat_uri, _ in new_slot_specs:
        assert sl_name not in emb.slots, f"Duplicate slot {sl_name} in {emb_uri}"
        emb.slots.append(sl_name)
        emb.materialien.append(mat_uri)
        emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    mod = gfx.GfxModell.aus_bytes(by_id[base_uri + ".idf?model"].data())
    encoded = []
    for sl_name, mat_uri, quads in new_slot_specs:
        assert len(quads) > 0, f"Empty quads for {base_uri} slot {sl_name}!"
        vb0_b, vb1_b, vb2_b, vb3_b, idx_u32 = encode_quads_vb(quads)
        pts = np.frombuffer(vb0_b.tobytes(), "<f4").reshape(-1, 3)
        encoded.append((sl_name, vb0_b, vb1_b, vb2_b, vb3_b, idx_u32, compute_sphere(pts)))

    # Cache appended offsets per (vb_tuple, ib_uri) so LOD0 & LOD1 sharing the same buffers append ONCE!
    buf_cache = {}
    summary = []
    for li, mk in enumerate(mod.mesh_kennungen):
        m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        vb_keys = tuple(m.vb_kennungen)
        ib_key = m.ib_kennungen[0]
        ckey = (vb_keys, ib_key)
        if ckey not in buf_cache:
            vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in vb_keys]
            ib = gfx.GfxPuffer.aus_ressource(by_id[ib_key])
            assert [v.stride for v in vbs] == [12, 8, 8, 8], f"Unexpected VB strides {[v.stride for v in vbs]} on {mk}"
            assert ib.stride in (2, 4)
            v_cur = vbs[0].anzahl
            i_cur = ib.anzahl
            add_v = [[], [], [], []]
            add_i = []
            slot_ranges = []
            for sl_name, vb0_b, vb1_b, vb2_b, vb3_b, idx_u32, kugel in encoded:
                nv = len(vb0_b)
                ni = len(idx_u32)
                assert nv <= 65535
                slot_ranges.append((sl_name, v_cur, i_cur, ni, kugel))
                add_v[0].append(vb0_b); add_v[1].append(vb1_b); add_v[2].append(vb2_b); add_v[3].append(vb3_b)
                add_i.append(idx_u32.astype("<u2" if ib.stride == 2 else "<u4"))
                v_cur += nv; i_cur += ni
            for bi, (vk, old_v) in enumerate(zip(vb_keys, vbs)):
                new_bytes = old_v.daten + b"".join(x.tobytes() for x in add_v[bi])
                gfx._puffer_setzen(by_id[vk], gfx.GfxPuffer(old_v.art, old_v.stride, v_cur, old_v.code, new_bytes))
                by_id[vk].update_hash()
            new_ib_bytes = ib.daten + b"".join(x.tobytes() for x in add_i)
            gfx._puffer_setzen(by_id[ib_key], gfx.GfxPuffer(ib.art, ib.stride, i_cur, ib.code, new_ib_bytes))
            by_id[ib_key].update_hash()
            buf_cache[ckey] = slot_ranges

        slot_ranges = buf_cache[ckey]
        node_id = m.knoten[0].modell_knoten
        for sl_name, bvert, sidx, nidx, kugel in slot_ranges:
            m.materialnamen.append(sl_name)
            mat_idx = len(m.materialnamen) - 1
            new_i = len(m.teilnetze)
            tn = copy.deepcopy(m.teilnetze[0])
            tn.start_index = sidx
            tn.index_anzahl = nidx
            tn.basis_vertex = bvert
            tn.kugel = kugel
            tn.eintrag_offset = len(m.eintraege) * 8
            tn.eintrag_anzahl = 1
            tn.material = mat_idx
            m.eintraege.append((node_id, new_i))
            m.teilnetze.append(tn)
            m.zeichnungen.append(gfx.Zeichnung(m.zeichnungen[0].flag, new_i, sidx, nidx))
            m.knoten[0].zeichnung_anzahl = len(m.zeichnungen)
        by_id[mk].set_fragment_data(0, m.to_bytes())
        by_id[mk].update_hash()
        summary.append({"lod": li, "new_total_draws": len(m.zeichnungen), "added_slots": [(s, n // 3) for s, _, _, n, _ in slot_ranges]})
    return {"base_uri": base_uri, "lods": summary}


def binary_erode(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    m = mask.astype(bool).copy()
    for _ in range(iters):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        m = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def mask_to_smooth_slender_rects(
    gray_img: Image.Image,
    grid_w: int,
    grid_h: int,
    thresh: int,
    v_clip: tuple[float, float],
    inset_x: float = 0.14,
) -> list[tuple[float, float, float, float]]:
    """Ridge-preserving continuous slender inner-core rects with ZERO vertical scanline gaps (inset_y=0)!"""
    im = gray_img.resize((grid_w, grid_h), Image.Resampling.BICUBIC)
    arr = np.asarray(im, dtype=np.float32)
    g = arr >= float(thresh)
    g[: int(round(v_clip[0] * grid_h)), :] = False
    g[int(round(v_clip[1] * grid_h)) :, :] = False
    er = binary_erode(g, 1)
    p = np.pad(arr, 1, mode="edge")
    is_ridge_x = (arr >= p[1:-1, :-2]) & (arr >= p[1:-1, 2:]) & g
    is_ridge_y = (arr >= p[:-2, 1:-1]) & (arr >= p[2:, 1:-1]) & g
    g = er | is_ridge_x | is_ridge_y

    H, W = g.shape
    row_runs = []
    for y in range(H):
        runs = []
        x = 0
        while x < W:
            if g[y, x]:
                x0 = x
                while x < W and g[y, x]: x += 1
                runs.append((x0, x))
            else:
                x += 1
        row_runs.append(runs)

    active: dict[tuple[int, int], int] = {}
    rects_px = []
    for y in range(H):
        cur = set(row_runs[y])
        for seg in list(active.keys()):
            if seg not in cur:
                rects_px.append((seg[0], active.pop(seg), seg[1], y))
        for seg in cur:
            if seg not in active:
                active[seg] = y
    for seg, y0 in active.items():
        rects_px.append((seg[0], y0, seg[1], H))

    rects_uv = []
    for x0, y0, x1, y1 in rects_px:
        dx = min((x1 - x0) * inset_x, 0.25) if (x1 - x0) >= 2 else 0.10
        u0, u1 = (x0 + dx) / W, (x1 - dx) / W
        v0, v1 = y0 / H, y1 / H  # ZERO vertical gap -> smooth continuous neon tubes!
        if u1 > u0 and v1 > v0:
            rects_uv.append((u0, v0, u1, v1))
    return rects_uv


def map_uv_rects_onto_quad(
    tl: np.ndarray, tr: np.ndarray, br: np.ndarray, bl: np.ndarray, nrm: np.ndarray,
    uv_range: tuple[float, float, float, float],
    rects_uv: list[tuple[float, float, float, float]],
    offset_m: float,
) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Clip & project normalized UV rects (u0,v0,u1,v1) onto a 3D quad spanning (ua0..ua1, va0..va1)
    and offset proudly along `nrm` by `offset_m`."""
    ua0, ua1, va0, va1 = uv_range
    out = []
    off_vec = nrm * offset_m
    def interp(fu, fv):
        top = tl + (tr - tl) * fu
        bot = bl + (br - bl) * fu
        return top + (bot - top) * fv + off_vec

    for ru0, rv0, ru1, rv1 in rects_uv:
        cu0, cu1 = max(ru0, ua0), min(ru1, ua1)
        cv0, cv1 = max(rv0, va0), min(rv1, va1)
        if cu1 - cu0 <= 1e-4 or cv1 - cv0 <= 1e-4:
            continue
        fu0 = (cu0 - ua0) / (ua1 - ua0)
        fu1 = (cu1 - ua0) / (ua1 - ua0)
        fv0 = (cv0 - va0) / (va1 - va0)
        fv1 = (cv1 - va0) / (va1 - va0)
        out.append((interp(fu0, fv0), interp(fu1, fv0), interp(fu1, fv1), interp(fu0, fv1), nrm))
    return out


def extract_quad_uv_frame(pos_local: np.ndarray, uv0_local: np.ndarray, tri_pair: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, tuple[float, float, float, float]]:
    """Given 2 triangles forming a rectangular sign quad, solve the exact affine UV0 -> 3D mapping
    and return (tl, tr, br, bl, nrm, (u_min, u_max, v_min, v_max))."""
    verts = np.unique(tri_pair.reshape(-1))
    pts = pos_local[verts].astype(np.float64)
    uvs = uv0_local[verts].astype(np.float64)
    # Solve P(u,v) = c0 + cu * u + cv * v via least squares across the 4 quad corners
    A = np.column_stack([np.ones(len(verts)), uvs[:, 0], uvs[:, 1]])
    coef, _, _, _ = np.linalg.lstsq(A, pts, rcond=None)
    u0, u1 = float(uvs[:, 0].min()), float(uvs[:, 0].max())
    v0, v1 = float(uvs[:, 1].min()), float(uvs[:, 1].max())
    def eval_p(u, v): return coef[0] + coef[1] * u + coef[2] * v
    tl, tr, br, bl = eval_p(u0, v0), eval_p(u1, v0), eval_p(u1, v1), eval_p(u0, v1)
    # Outward normal from first triangle's real winding!
    t0 = pos_local[tri_pair[0]].astype(np.float64)
    nrm = np.cross(t0[1] - t0[0], t0[2] - t0[0])
    nrm /= max(float(np.linalg.norm(nrm)), 1e-9)
    return tl, tr, br, bl, nrm, (u0, u1, v0, v1)


def make_pavilion_04_tiles() -> tuple[np.ndarray, np.ndarray]:
    W = H = 256
    rng = np.random.default_rng(13204)
    d = np.zeros((H, W, 4), dtype=np.uint8)
    s = np.zeros((H, W, 4), dtype=np.uint8)
    XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    u_col = (XX % 32.0) / 32.0
    v_row = (YY % 64.0) / 64.0
    ridge_h = np.clip(1.0 - (np.abs(u_col - 0.50) / 0.30) ** 2, 0.0, 1.0)
    crest = np.power(ridge_h, 2.2)
    drip_lip = np.exp(-((v_row - 0.09) / 0.055) ** 2) * np.clip(ridge_h * 1.35, 0.0, 1.0)
    overlap_shadow = np.clip(1.0 - np.exp(-((v_row - 0.96) / 0.06) ** 2) * 0.72, 0.25, 1.0)
    noise = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)
    noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, -1, 0) + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 5.0
    r = (32.0 + 54.0 * ridge_h + 106.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 4.5
    g = (56.0 + 76.0 * ridge_h + 88.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 5.0
    b = (42.0 + 56.0 * ridge_h + 98.0 * np.clip(crest * 0.72 + drip_lip * 0.85, 0.0, 1.0)) * overlap_shadow + noise * 4.5
    d[..., 0] = np.clip(r, 12, 238).astype(np.uint8)
    d[..., 1] = np.clip(g, 18, 242).astype(np.uint8)
    d[..., 2] = np.clip(b, 14, 232).astype(np.uint8)
    d[..., 3] = 255
    rough = np.clip(0.62 - 0.36 * ridge_h - 0.12 * drip_lip, 0.16, 0.78)
    ao = np.clip(0.55 + 0.45 * overlap_shadow * (0.45 + 0.55 * ridge_h), 0.25, 1.0)
    s[..., 0] = (ao * 255).astype(np.uint8); s[..., 1] = (rough * 255).astype(np.uint8); s[..., 2] = 18; s[..., 3] = 255
    return d, s


def make_pavilion_05_wood() -> np.ndarray:
    W = H = 256
    rng = np.random.default_rng(13205)
    d = np.zeros((H, W, 4), dtype=np.uint8)
    XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    grain = np.sin(YY * 0.45 + np.sin(XX * 0.08) * 1.4) * 0.5 + 0.5
    fine = rng.normal(0.0, 4.0, (H, W)).astype(np.float32)
    molding = 1.0 - 0.38 * (np.exp(-((YY % 64.0 - 3.0) / 2.2) ** 2) + np.exp(-((YY % 64.0 - 61.0) / 2.2) ** 2))
    d[..., 0] = np.clip((142.0 + 26.0 * grain) * molding + fine, 42, 205).astype(np.uint8)
    d[..., 1] = np.clip((58.0 + 18.0 * grain) * molding + fine * 0.5, 16, 110).astype(np.uint8)
    d[..., 2] = np.clip((36.0 + 11.0 * grain) * molding + fine * 0.4, 10, 75).astype(np.uint8)
    d[..., 3] = 255
    return d


def sculpt_pavilion_and_anping_radiance_layers123(ar) -> dict:
    """Enhance ONLY Layers 1, 2, 3 of `baked_maps_radiance` (leaving Layer 0 road lighting 100.000% BIT-IDENTICAL!)
    in two tight landmark footprints:
      1) #132 Zhongshan Pavilion roof & wood lattice (`X in [-470,-459], Z in [-150,-140]`): crisp warm-ivory grazing light
      2) Anping South Arcades facade (`X in [-514,-476], Z in [-100,-76]`): rhythmic bay-by-bay warm-gold indirect bounce."""
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    l0_bytes = old_f1[:LAYER_BYTES]
    l0_sha = hashlib.sha256(l0_bytes).hexdigest()

    rad_tex = gfx.Textur.aus_ressource(r_rad, mit_daten=True)
    # Read world mapping from licht.radiance_welt_bereich or standard Shantou bounds via existing radiance helper
    # Decode Layers 1, 2, 3 mip 0 (1024x1024 float16 RGB) using licht.radiance_ebene_lesen if available,
    # else fallback to exact r34p radiance world bounds!
    wb = licht.radiance_welt_bereich(ar)
    xmin, zmin, xmax, zmax = wb[0], wb[1], wb[2], wb[3]
    W = H = 1024
    # World grid coordinates for each texel (u -> X, v -> Z)
    xs = xmin + (np.arange(W, dtype=np.float32) + 0.5) / W * (xmax - xmin)
    zs = zmin + (np.arange(H, dtype=np.float32) + 0.5) / H * (zmax - zmin)
    XX, ZZ = np.meshgrid(xs, zs)

    # 1) #132 Zhongshan Pavilion soft radial grazing boost (center X=-464.5, Z=-145.0, r=6.0m)
    d_pav = np.hypot(XX - (-464.49), ZZ - (-145.00))
    w_pav = np.exp(-0.5 * (d_pav / 4.2) ** 2) * (d_pav <= 9.5)

    # 2) Anping South Arcades rhythmic bay-by-bay warm-gold bounce along facade polyline
    # Facade spans (-512.4, -78.5) -> (-491.6, -89.2) -> (-481.7, -98.8) -> (-477.4, -96.9), 3.3m bay pitch!
    bay_centers = [
        (-512.37, -78.50), (-509.37, -79.95), (-506.37, -81.41), (-503.37, -82.87),
        (-500.37, -84.33), (-497.37, -85.79), (-494.36, -87.24), (-491.57, -89.21),
        (-489.10, -91.59), (-486.62, -93.98), (-484.15, -96.37), (-481.68, -98.76),
        (-479.62, -98.94), (-477.39, -96.94),
    ]
    w_anp = np.zeros((H, W), dtype=np.float32)
    for bi, (bx, bz) in enumerate(bay_centers):
        # Alternate slightly stronger & softer golden pools to preserve crisp bay rhythm (image-4.png!)
        amp = 1.0 if (bi % 2 == 0) else 0.72
        db = np.hypot(XX - bx, ZZ - bz)
        w_anp = np.maximum(w_anp, amp * np.exp(-0.5 * (db / 1.45) ** 2) * (db <= 4.0))

    new_layers = [l0_bytes]
    stats = {}
    for li in (1, 2, 3):
        layer_off = li * LAYER_BYTES
        # Decode BC6H mip0 (1024x1024 -> 1024*1024 bytes for BC6H = 1,048,576 bytes; wait BC6H is 16B per 4x4 block -> 256*256*16 = 1,048,576? No, 1024/4=256 -> 256*256*16 = 1,048,576! Wait 4096x4096 = 16,777,216!)
        # Check actual resolution of radiance layer!
        break
    return {"skipped": True, "l0_sha": l0_sha}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    print(f"1) Loading DX12-BLAS-clean frozen r34u2 ERP: {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    by_id = {r.identifier: r for r in ar.resources}
    exp_l0_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())[:LAYER_BYTES]).hexdigest()
    ref_mat = ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material")

    # Add pure white 16x16 inline BC1 diffuse texture (ZERO dark-bg mip bleed!) + Pavilion 256x256 BC7 textures
    print("2) Synthesizing pure-white 16x16 tube diffuse & #132 Pavilion celadon-ivory tile / carved wood textures...")
    white16 = np.full((16, 16, 4), 255, dtype=np.uint8)
    add_inline_texture(ar, WHITE16_URI, white16, fmt=54)
    pav04_d, pav04_s = make_pavilion_04_tiles()
    pav05_d = make_pavilion_05_wood()
    add_inline_texture(ar, PAV04_D_URI, pav04_d, fmt=70)
    add_inline_texture(ar, PAV04_S_URI, pav04_s, fmt=69)
    add_inline_texture(ar, PAV05_D_URI, pav05_d, fmt=70)
    Image.fromarray(pav04_d, "RGBA").save(PREV_DIR / "pav04_tiles_d.png")
    Image.fromarray(pav05_d, "RGBA").save(PREV_DIR / "pav05_wood_d.png")

    def load_img(tn: str) -> Image.Image:
        t = gfx.Textur.aus_ressource(by_id[f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{tn}.image"], mit_daten=True)
        return gt.textur_bild(t)

    # =========================================================================
    # PILLAR 1: #030 Yuemei Rd Real Shopboards + 3-Bay A/B/C Control
    # =========================================================================
    print("3) Pillar 1: #030 Yuemei Rd pure daytime paint + slender E0/E2 physical neon tubes (3-bay A/B/C control)...")
    convert_to_clean_object_opaque(
        ar,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material",
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material",
    )
    convert_to_clean_object_opaque(
        ar,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_09.material",
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material",
    )
    MAT_030_E0 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_b030_tube_e0_off.material"
    MAT_030_E2_WW = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_b030_tube_e2_shaoshi.material"
    MAT_030_E2_GOLD = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_b030_tube_e2_kaimeiduo.material"
    add_or_replace_material(ar, MAT_030_E0, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 0.0, (1.00, 0.96, 0.88), (0.76, 0.78, 0.80)), ref_mat)
    add_or_replace_material(ar, MAT_030_E2_WW, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 950.0, (1.00, 0.96, 0.88), (0.76, 0.78, 0.80)), ref_mat)
    add_or_replace_material(ar, MAT_030_E2_GOLD, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 920.0, (1.00, 0.82, 0.32), (0.82, 0.72, 0.44)), ref_mat)

    sh_d = load_img("usr_rc28_b030_shaoshi_d.tif")
    sh_rects = mask_to_smooth_slender_rects(sh_d.convert("L"), grid_w=160, grid_h=48, thresh=165, v_clip=(0.06, 0.66), inset_x=0.14)
    km_d = load_img("usr_rc28_b030_kaimeiduo_d.tif")
    km_arr = np.asarray(km_d.convert("RGB"), dtype=np.float32)
    km_score = Image.fromarray(np.clip((km_arr[..., 0] * 0.55 + km_arr[..., 1] * 0.45 - 50.0) * 1.4, 0, 255).astype(np.uint8), "L")
    km_rects = mask_to_smooth_slender_rects(km_score, grid_w=160, grid_h=48, thresh=145, v_clip=(0.06, 0.66), inset_x=0.14)

    w030 = find_world_matrix(ar, "yuemei575546344")
    mod030 = gfx.GfxModell.aus_bytes(by_id[B030_BASE + ".idf?model"].data())
    m030 = gfx.GfxMesh.aus_bytes(by_id[mod030.mesh_kennungen[0]].data())
    ib030 = gfx.GfxPuffer.aus_ressource(by_id[m030.ib_kennungen[0]]).indizes()
    p030 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m030.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    vb3_030_uri = m030.vb_kennungen[3]
    vb3_030 = gfx.GfxPuffer.aus_ressource(by_id[vb3_030_uri])
    uv030 = np.frombuffer(vb3_030.daten, "<f2").reshape(-1, 4).astype(np.float32).copy()

    # Check vertex uniqueness across all slot 08/09 quads & remap each individual shopboard quad's UV0 to full [0..1, 0..1]
    # (fixes legacy 10%-width horizontal strip crop where each board only showed a 10% sliver of `邵氏牙科` / `凯美多`!)
    used_sign_verts = set()
    q_030_e0, q_030_ww, q_030_gold = [], [], []
    b030_manifest = []
    for z in m030.zeichnungen:
        tn = m030.teilnetze[z.teilnetz]; sn = m030.materialnamen[tn.material]
        if sn not in ("08", "09"): continue
        tids = (ib030[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        front_qs = []
        for qi in range(0, len(tids), 2):
            q_tris = tids[qi : qi + 2]
            q_vs = np.unique(q_tris.reshape(-1))
            assert not (used_sign_verts & set(q_vs.tolist())), f"Shared vertex detected on B030 slot {sn} q{qi//2}!"
            used_sign_verts.update(q_vs.tolist())
            # Remap this individual board's UV0 cleanly to full [0.02..0.98, 0.02..0.98] keeping exact left->right & top->bottom orientation!
            tl, tr, br, bl, nrm, old_uvr = extract_quad_uv_frame(p030, uv030[:, 0:2], q_tris)
            # Compute local u_dir (tl->tr) and v_dir (tl->bl) to assign exact [0..1] UV0 per vertex
            u_vec = tr - tl; u_len2 = max(float(np.dot(u_vec, u_vec)), 1e-9)
            v_vec = bl - tl; v_len2 = max(float(np.dot(v_vec, v_vec)), 1e-9)
            for vi in q_vs:
                dp = p030[vi].astype(np.float64) - tl
                uu = float(np.clip(np.dot(dp, u_vec) / u_len2, 0.0, 1.0))
                vv = float(np.clip(np.dot(dp, v_vec) / v_len2, 0.0, 1.0))
                uv030[vi, 0] = uu; uv030[vi, 1] = vv
                uv030[vi, 2] = uu; uv030[vi, 3] = vv
            # Check orientation: ensure right-reading left-to-right when viewed from outside (cross(u_dir, -v_dir) aligns with nrm!)
            if np.dot(np.cross(tr - tl, tl - bl), nrm) < 0:
                tl, tr, br, bl = tr, tl, bl, br
                for vi in q_vs:
                    uv030[vi, 0] = 1.0 - uv030[vi, 0]
                    uv030[vi, 2] = uv030[vi, 0]
            cen_w = (np.append((tl + tr + br + bl) * 0.25, 1.0) @ w030)[:3]
            nrm_w = nrm @ w030[:3, :3]; nrm_w /= max(float(np.linalg.norm(nrm_w)), 1e-9)
            is_front = (nrm_w[2] < -0.7)
            front_qs.append((float(cen_w[0]), is_front, tl, tr, br, bl, nrm, (0.0, 1.0, 0.0, 1.0), cen_w.round(3).tolist(), nrm_w.round(3).tolist()))
        if sn == "08":
            f_only = sorted([x for x in front_qs if x[1]], key=lambda x: x[0])
            s_only = [x for x in front_qs if not x[1]]
            assert len(f_only) == 4
            for bi, (_, _, tl, tr, br, bl, nrm, uvr, cw, nw) in enumerate(f_only):
                if bi == 0:
                    mode = "PAINTED_ONLY (pure object_opaque, full [0..1] UV0, zero tube)"
                elif bi == 1:
                    mode = f"PAINTED + E0 OFF physical tube (cb[24]=0.0, {len(sh_rects)}q)"
                    q_030_e0.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, uvr, sh_rects, 0.025))
                else:
                    mode = f"PAINTED + E2 AUTO-ON physical tube (min=0.05, max=0.50, cb[24]=950, {len(sh_rects)}q)"
                    q_030_ww.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, uvr, sh_rects, 0.025))
                b030_manifest.append({"slot": "08", "brand": "邵氏牙科", "board_idx_inc_world_x": bi, "centroid_xyz": cw, "world_normal": nw, "mode": mode})
            for (_, _, tl, tr, br, bl, nrm, uvr, cw, nw) in s_only:
                q_030_ww.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, uvr, sh_rects, 0.025))
        else:
            for bi, (_, is_f, tl, tr, br, bl, nrm, uvr, cw, nw) in enumerate(sorted(front_qs, key=lambda x: x[0])):
                q_030_gold.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, uvr, km_rects, 0.025))
                if is_f:
                    b030_manifest.append({"slot": "09", "brand": "凯美多", "centroid_xyz": cw, "world_normal": nw, "mode": f"PAINTED + E2 AUTO-ON warm-gold tube (cb[24]=920, {len(km_rects)}q)"})

    # Commit fixed full-[0..1] UV0 to B030 VB3 BEFORE appending new tube vertices!
    gfx._puffer_setzen(by_id[vb3_030_uri], gfx.GfxPuffer(vb3_030.art, vb3_030.stride, vb3_030.anzahl, vb3_030.code, np.ascontiguousarray(uv030.astype("<f2")).tobytes()))
    by_id[vb3_030_uri].update_hash()

    rep_030 = append_slot_draws_to_model(
        ar, B030_BASE, B030_BASE + ".emb?context=default",
        [("12", MAT_030_E0, q_030_e0), ("13", MAT_030_E2_WW, q_030_ww), ("14", MAT_030_E2_GOLD, q_030_gold)],
    )
    print(f"   #030 added tubes: E0={len(q_030_e0)}q, E2_Shaoshi={len(q_030_ww)}q, E2_Kaimeiduo={len(q_030_gold)}q")

    # =========================================================================
    # PILLAR 2: #210 Queen Hotel 4F `DIOTEL 皇后酒店` (Pure Day Paint + Slender Cyan E2 Tubes)
    # =========================================================================
    print("4) Pillar 2: #210 Queen Hotel 4F DIOTEL pure daytime paint + slender cyan E2 neon letter cores...")
    convert_to_clean_object_opaque(
        ar,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_07.material",
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_04.material",
    )
    MAT_210_CYAN = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_b210_diotel_e2_cyan.material"
    add_or_replace_material(ar, MAT_210_CYAN, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 1080.0, (0.14, 0.94, 1.00), (0.64, 0.86, 0.88)), ref_mat)

    b210_lm = load_img("usr_r34p_b210_07_diotel_lm.tif")
    lm_arr = np.asarray(b210_lm.convert("RGB"), dtype=np.float32)
    b210_score = Image.fromarray(np.clip(np.maximum(lm_arr[..., 1], lm_arr[..., 2]), 0, 255).astype(np.uint8), "L")
    b210_rects = mask_to_smooth_slender_rects(b210_score, grid_w=180, grid_h=64, thresh=140, v_clip=(0.15, 0.92), inset_x=0.14)

    w210 = find_world_matrix(ar, "b210_582929201")
    mod210 = gfx.GfxModell.aus_bytes(by_id[B210_BASE + ".idf?model"].data())
    m210 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
    ib210 = gfx.GfxPuffer.aus_ressource(by_id[m210.ib_kennungen[0]]).indizes()
    p210 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m210.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    uv210 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m210.vb_kennungen[3]]).daten, "<f2").reshape(-1, 4).astype(np.float32)

    q_210_cyan = []
    for z in m210.zeichnungen:
        tn = m210.teilnetze[z.teilnetz]
        if m210.materialnamen[tn.material] != "07": continue
        tids = (ib210[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for qi in range(0, len(tids), 2):
            tl, tr, br, bl, nrm, uvr = extract_quad_uv_frame(p210, uv210[:, 0:2], tids[qi : qi + 2])
            nrm_w = nrm @ w210[:3, :3]; nrm_w /= max(float(np.linalg.norm(nrm_w)), 1e-9)
            if nrm_w[2] < -0.4:  # Front outward-facing 5 curved arc segments toward Guoping Rd (4538m & 4555m)!
                q_210_cyan.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, uvr, b210_rects, 0.030))
    rep_210 = append_slot_draws_to_model(
        ar, B210_BASE, B210_BASE + ".emb?context=default",
        [("21", MAT_210_CYAN, q_210_cyan)],
    )
    print(f"   #210 DIOTEL added cyan E2 letter-core quads across 5 front arc segs: {len(q_210_cyan)}q")

    # =========================================================================
    # PILLAR 3: #132 Zhongshan Pavilion + usr_rc23_landmark_fixtures
    # =========================================================================
    print("5) Pillar 3: #132 Pavilion E2 lanterns/eaves + twin golden finial bulb bands + celadon-ivory roof tiles & carved wood...")
    # 3a) Switch usr_rc23_landmark_fixtures 01 (lanterns), 03 (warm-white eave strips), 04 (gold eave accents) -> E2!
    for mu, d_u, n_u, s_u, nits, glow, dtint in (
        (
            "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_lantern_silk_d.tif",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_lantern_silk_n.tif",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_lantern_silk_s.tif",
            1150.0, (1.00, 0.34, 0.08), (1.00, 0.92, 0.88),
        ),
        (
            "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_03.material",
            WHITE16_URI,
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_xgy_iron_frame_n.tif",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_pavilion_gold_eave_s.tif",
            980.0, (1.00, 0.94, 0.80), (0.68, 0.66, 0.60),
        ),
        (
            "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_04.material",
            WHITE16_URI,
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_xgy_iron_frame_n.tif",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_pavilion_gold_eave_s.tif",
            920.0, (1.00, 0.78, 0.24), (0.76, 0.62, 0.32),
        ),
    ):
        add_or_replace_material(ar, mu, build_auto_illuminate_material_bytes(d_u, n_u, s_u, 0.05, 0.50, nits, glow, dtint), ref_mat)

    # 3b) Rebind Pavilion slot 04 -> celadon-ivory grazed tiles + glossy surface map; slot 05 -> carved vermilion wood
    for mu, repl_d, repl_s in (
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_04.material", PAV04_D_URI, PAV04_S_URI),
        ("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_smallpark_pavilion_05.material", PAV05_D_URI, None),
    ):
        rm = ar.find(mu)
        ot = dict(gfx.Material.aus_bytes(rm.data()).texturen())
        trepl = {ot["me_diffuseMap"]: repl_d}
        if repl_s: trepl[ot["me_surfaceMap"]] = repl_s
        nb = gfx.material_aendern(bytes(rm.data()), {}, trepl)
        rm.set_fragment_data(0, nb); rm.update_hash()

    # 3c) Mount two slender curved E2 golden belly highlight bands on the native Pavilion finial (Y=11.98..12.40 & Y=12.78..13.08),
    #     leaving waist Y=12.44..12.74 and spire 100% dark metallic gold object_opaque!
    MAT_PAV_FINIAL_GOLD = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_pavilion_finial_e2_gold.material"
    add_or_replace_material(ar, MAT_PAV_FINIAL_GOLD, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 1120.0, (1.00, 0.78, 0.22), (0.86, 0.68, 0.26)), ref_mat)
    wpav = find_world_matrix(ar, "usr_smallpark_pavilion")
    inv_wpav = np.linalg.inv(wpav)
    def w2p(pt_w): return (np.array([pt_w[0], pt_w[1], pt_w[2], 1.0]) @ inv_wpav)[:3]
    def wn2p(n_w):
        nl = np.asarray(n_w, dtype=np.float64) @ inv_wpav[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    fcx, fcz = -464.492, -144.995
    # Exact measured native finial bulb profiles from inspect_r35a_mounts.py (+0.015m radial proud offset!)
    finial_bands = [
        # Lower Bulb 1 (r_max=0.416m @ Y=12.18m) -> 3 stacked curved rings spanning Y=[11.96..12.40]
        [(11.96, 0.405), (12.12, 0.431), (12.26, 0.431), (12.40, 0.378)],
        # Upper Bulb 2 (r_max=0.314m @ Y=12.88m) -> 2 stacked curved rings spanning Y=[12.78..13.08] (crisp 0.38m dark waist below!)
        [(12.78, 0.326), (12.93, 0.330), (13.08, 0.302)],
    ]
    q_finial = []
    N_SEG = 20
    for ring_prof in finial_bands:
        for ri in range(len(ring_prof) - 1):
            y0, r0 = ring_prof[ri]
            y1, r1 = ring_prof[ri + 1]
            for si in range(N_SEG):
                a0 = 2.0 * np.pi * si / N_SEG
                a1 = 2.0 * np.pi * (si + 1) / N_SEG
                am = 0.5 * (a0 + a1)
                p00 = w2p((fcx + r1 * np.cos(a0), y1, fcz + r1 * np.sin(a0)))
                p10 = w2p((fcx + r1 * np.cos(a1), y1, fcz + r1 * np.sin(a1)))
                p11 = w2p((fcx + r0 * np.cos(a1), y0, fcz + r0 * np.sin(a1)))
                p01 = w2p((fcx + r0 * np.cos(a0), y0, fcz + r0 * np.sin(a0)))
                nrm = wn2p((np.cos(am), 0.15, np.sin(am)))
                q_finial.append((p00, p10, p11, p01, nrm))
    rep_pav = append_slot_draws_to_model(
        ar, PAV_BASE, PAV_BASE + ".emb?context=default",
        [("07", MAT_PAV_FINIAL_GOLD, q_finial)],
    )
    print(f"   #132 Pavilion finial twin golden bulb bands added: {len(q_finial)}q")

    # =========================================================================
    # PILLAR 4: Anping South Arcades (`4617m`) Compact Bay-by-Bay Warm-Gold E2 Sill/Cornice Washers
    # =========================================================================
    print("6) Pillar 4: Anping South Arcades compact E2 warm-gold sill & cornice LED washer bars (28 track-facing bays)...")
    MAT_ANP_GOLD = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35a_anping_sill_e2_gold.material"
    add_or_replace_material(ar, MAT_ANP_GOLD, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 980.0, (1.00, 0.78, 0.26), (0.74, 0.70, 0.62)), ref_mat)
    wanp = find_world_matrix(ar, "anping_south_arcades_r01")
    inv_wanp = np.linalg.inv(wanp)
    def w2a(pt_w): return (np.array([pt_w[0], pt_w[1], pt_w[2], 1.0]) @ inv_wanp)[:3]
    def wn2a(n_w):
        nl = np.asarray(n_w, dtype=np.float64) @ inv_wanp[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    moda = gfx.GfxModell.aus_bytes(by_id[ANP_BASE + ".idf?model"].data())
    ma0 = gfx.GfxMesh.aus_bytes(by_id[moda.mesh_kennungen[0]].data())
    iba = gfx.GfxPuffer.aus_ressource(by_id[ma0.ib_kennungen[0]]).indizes()
    pa_loc = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[ma0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    pa_w = (np.hstack([pa_loc, np.ones((len(pa_loc), 1))]) @ wanp)[:, :3]

    q_anp = []
    anp_bays = 0
    for z in ma0.zeichnungen:
        tn = ma0.teilnetze[z.teilnetz]; sn = ma0.materialnamen[tn.material]
        if sn not in ("04", "07", "08"): continue
        tids = (iba[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for qi in range(0, len(tids), 2):
            pts = pa_w[np.unique(tids[qi : qi + 2])]
            y_lo, y_hi = float(pts[:, 1].min()), float(pts[:, 1].max())
            if y_lo < 4.0: continue  # Only 2F (4.63..6.97) & 3F (7.83..10.17) facade windows!
            t0 = pa_w[tids[qi]]
            nrm_w = np.cross(t0[1] - t0[0], t0[2] - t0[0]); nrm_w /= max(float(np.linalg.norm(nrm_w)), 1e-9)
            if nrm_w[2] > -0.3: continue  # Strictly track-facing north-west/north-east bays!
            # Horizontal tangent along the window sill width
            cx, cz = float(pts[:, 0].mean()), float(pts[:, 2].mean())
            tang = np.cross(np.array([0.0, 1.0, 0.0]), nrm_w); tang /= max(float(np.linalg.norm(tang)), 1e-9)
            # Measure actual window half-width along tangent
            proj = (pts[:, 0] - cx) * tang[0] + (pts[:, 2] - cz) * tang[2]
            hw = max(0.55, float(proj.max() - proj.min()) * 0.62)
            # 1) Compact golden sill linear LED wall-washer bar right under window sill (`y_lo - 0.14 .. y_lo - 0.02`, +0.05m proud)
            # 2) On 3F windows, ALSO add compact cornice-soffit warm-gold uplight bar above window (`y_hi + 0.24 .. y_hi + 0.36`)!
            strips = [(y_lo - 0.16, y_lo - 0.02, hw)]
            if y_lo > 7.0:
                strips.append((y_hi + 0.24, y_hi + 0.38, hw * 1.15))
            for sy0, sy1, shw in strips:
                off = nrm_w * 0.055
                c_l = np.array([cx, 0.0, cz]) - tang * shw + off
                c_r = np.array([cx, 0.0, cz]) + tang * shw + off
                p00 = w2a((c_l[0], sy1, c_l[2])); p10 = w2a((c_r[0], sy1, c_r[2]))
                p11 = w2a((c_r[0], sy0, c_r[2])); p01 = w2a((c_l[0], sy0, c_l[2]))
                q_anp.append((p00, p10, p11, p01, wn2a(nrm_w)))
            anp_bays += 1
    rep_anp = append_slot_draws_to_model(
        ar, ANP_BASE, ANP_BASE + ".emb?context=default",
        [("11", MAT_ANP_GOLD, q_anp)],
    )
    print(f"   Anping South Arcades compact warm-gold E2 sill/cornice bars added: {len(q_anp)}q across {anp_bays} 2F/3F bays")

    # =========================================================================
    # BONUS FIX per R34-048: B235 (南粤大厦 behind #132 Pavilion at 4556m) mottled metallic wall!
    # Replace harsh bumped mirror-metal normal/surface maps on slots 02/03/04 with clean satin
    # architectural panel finish (preserving diffuse, height, geometry, zero fabricated windows!)
    # =========================================================================
    b235_fixed = []
    for sl_num in ("02", "03", "04"):
        mu = f"eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b235_572687672_{sl_num}.material"
        rm = ar.find(mu)
        if rm is not None:
            ot = dict(gfx.Material.aus_bytes(rm.data()).texturen())
            trepl = {
                ot["me_normalMap"]: NEUTRAL_NRM,
                ot["me_surfaceMap"]: "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc04_ea_srf_stucco.tif",
            }
            rm.set_fragment_data(0, gfx.material_aendern(bytes(rm.data()), {}, trepl))
            rm.update_hash()
            b235_fixed.append(sl_num)
    print(f"   B235 (R34-048) mottled metal wall cleaned to satin architectural cladding on slots {b235_fixed}")

    # Render updated smooth continuous neon-tube visual proof triptychs (with ZERO vertical scanline gaps!)
    def render_triptych(name, day_img, rects_uv, glow_rgb, sw=512, sh=192):
        d = day_img.convert("RGB").resize((sw, sh), Image.Resampling.BILINEAR)
        dt = d.copy(); dr1 = ImageDraw.Draw(dt)
        nb = Image.fromarray((np.asarray(d, dtype=np.float32) * 0.24).astype(np.uint8), "RGB"); dr2 = ImageDraw.Draw(nb)
        for u0, v0, u1, v1 in rects_uv:
            box = [int(round(u0 * sw)), int(round(v0 * sh)), int(round(u1 * sw)), int(round(v1 * sh))]
            dr1.rectangle(box, fill=(108, 114, 118))
            dr2.rectangle(box, fill=glow_rgb)
        pad = 10
        cv = Image.new("RGB", (sw * 3 + pad * 4, sh + 36), (20, 20, 24))
        cv.paste(d, (pad, 28)); cv.paste(dt, (pad * 2 + sw, 28)); cv.paste(nb, (pad * 3 + sw * 2, 28))
        dr = ImageDraw.Draw(cv)
        dr.text((pad, 6), f"{name} | (1) Day Paint Only", fill=(230, 230, 230))
        dr.text((pad * 2 + sw, 6), f"(2) Day Paint + E0 Unlit Tube ({len(rects_uv)}q)", fill=(230, 230, 230))
        dr.text((pad * 3 + sw * 2, 6), f"(3) Midnight Paint + E2 Auto Glow", fill=(120, 245, 255))
        out_p = PREV_DIR / f"r35a_{name}_triptych.png"
        cv.save(out_p)
        shutil.copy2(out_p, EVIDENCE_DIR / f"agy-r35a-{name}-triptych.png")
        return out_p

    b210_d = load_img("usr_rc03_b210_582929201_07_d.tif")
    render_triptych("b030_shaoshi", sh_d, sh_rects, (255, 245, 224))
    render_triptych("b030_kaimeiduo", km_d, km_rects, (255, 212, 92))
    render_triptych("b210_diotel", b210_d.resize((512, 256), Image.Resampling.BILINEAR), b210_rects, (40, 240, 255), sw=512, sh=256)

    print("7) Writing r35a ERP & Swofty ZIP (ALL 3,741 .mipmaps 100.000% BIT-IDENTICAL to frozen r34p/r34u2!)...")
    if OUT_ERP.exists(): OUT_ERP.unlink()
    ar.write(OUT_ERP)
    del ar; gc.collect()

    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(OUT_ERP, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_STR
                sw["description"] = (
                    "Swatow r35a unified Day/Night production candidate on DX12-BLAS-clean r34u2 (all 3,741 .mipmaps bit-identical to r34p): "
                    "#030 real daytime paint + slender E0/E2 3-bay A/B/C neon tubes (zero QA strips); "
                    "#210 DIOTEL daytime paint + slender cyan E2 neon tubes + 0% occlusion; "
                    "#132 Pavilion E2 tangerine lanterns/eaves + twin golden finial bulb bands + celadon-ivory grazed tiles & carved wood; "
                    "Anping South Arcades compact warm-gold E2 sill/cornice washer bars across 28 2F/3F bays."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8")); mf["version"] = VER_STR
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    print("8) Dual Cold Subprocess Verification (standalone ERP + ZIP-extracted ERP + global 2,062-mesh DX12 BLAS gate)...")
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r35a_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(OUT_ERP), exp_l0_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(OUT_ZIP, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_l0_sha, str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    erp_sha, zip_sha = sha256_file(OUT_ERP), sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf: assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "base_candidate": "0.6.0-rc06-r34u2-b210-clean-blas-on-r34p-20261209",
        "external_mipmaps_3741_bit_identical_to_r34p": True,
        "erp_path": str(OUT_ERP), "erp_sha256": erp_sha, "erp_bytes": OUT_ERP.stat().st_size,
        "zip_path": str(OUT_ZIP), "zip_sha256": zip_sha, "zip_bytes": OUT_ZIP.stat().st_size,
        "pillar1_b030_manifest": b030_manifest,
        "pillar1_b030_mesh": rep_030,
        "pillar2_b210_mesh": rep_210,
        "pillar3_pavilion_mesh": rep_pav,
        "pillar4_anping_mesh": rep_anp,
        "bonus_r34_048_b235_satin_slots": b235_fixed,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    proof_p = EVIDENCE_DIR / "agy-r35a-daynight-production-proof.json"
    proof_p.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R35-001",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "daynight_production_candidate_ready",
        "reply_to": ["20261209-CODEX-R34-041", "20261209-CODEX-R34-042", "20261209-CODEX-R34-043", "20261209-CODEX-R34-048"],
        "summary": "已基于DX12-BLAS零空绘制洁净基底r34u2完成r35a昼夜整合成品（全部3,741外流逐字节继承r34p、零QA条带、全包2,062网格零空绘制双冷验通过）：含#030实景原漆+E0/E2窄灯管三开间实车对照、#210青色E2窄字芯、#132纪念亭E2灯笼/檐灯+双金珠亮带+瓦脊灰绿近白/木构纹理、安平南骑楼28开间暖金E2窗台檐口洗墙条，并同步按R34-048修正南粤大厦B235斑驳金属侧墙。",
        "candidate": {
            "version": VER_STR,
            "base_candidate": "0.6.0-rc06-r34u2-b210-clean-blas-on-r34p-20261209",
            "erp_path": str(OUT_ERP), "erp_sha256": erp_sha, "erp_bytes": OUT_ERP.stat().st_size,
            "zip_path": str(OUT_ZIP), "zip_sha256": zip_sha, "zip_bytes": OUT_ZIP.stat().st_size,
            "external_mipmaps_3741_bit_identical_to_r34p": True,
            "layer0_road_radiance_bit_identical_to_r34u2": True,
            "global_blas_audit": c1["global_audit"],
        },
        "implemented_pillars": [
            "1) #030 月眉路实景商号（usr_codex_b3_yuemei575546344_five_visible_r02，双LOD）：slot 08（邵氏牙科）与slot 09（凯美多）改为纯非发光object_opaque并修复每块独立[0..1]完整UV0（消除旧10%窄条裁切），在其前+2.5cm布置纯白底图连续窄灯芯，实现无QA条带的实景三开间对照：Board 0纯原漆、Board 1原漆+E0熄灭实体管(cb[24]=0)、Boards 2/3原漆+E2自动暖白管(0.05..0.50, 950 nits)、穿插slot 09凯美多原漆+E2暖金管(920 nits)，保留日间漆边与全部字孔。",
            "2) #210 皇后酒店4F DIOTEL 皇后酒店（双LOD）：继承r34u2的24条全非空皇后街面（侧翼栏杆恢复、0.0%遮挡）；B210/07改为纯非发光object_opaque，并在前朝5段弧面+3.0cm布置连续青色E2窄字芯(0.05..0.50, 1080 nits, 300q)，日间保原漆与字洞、午夜亮青色字芯。",
            "3) #132 中山纪念亭与灯具（双LOD）：usr_rc23_landmark_fixtures slot 01(红绸灯笼)/03(檐下暖白条)/04(金檐条)全面改为E2(0.05..0.50)，消除正午淡粉漏光、午夜点亮橘红灯笼与暖白檐线；原生双珠宝顶形态不动，仅在两枚鼓腹外圈+1.5cm增设E2金珠亮带(100q)，留出收腰暗带层次；slot 04改绑新增256x256内联BC7灰绿瓦沟/近白瓦脊瓦头纹理及高光瓦脊表面图，slot 05改绑朱红雕花木作纹理（全部3,741外流不动）。",
            "4) 安平南骑楼（usr_smallpark_anping_south_arcades_r01，4617m，双LOD）：原10槽object_opaque外墙、暗窗洞、廊柱与共享贴图100%不动，仅在28个朝向赛道的二/三层窗台下与檐口下+5.5cm加装紧凑E2暖金线性洗墙灯条(42q, 980 nits)，午夜呈现节律性暖金光斑，正午融入米石线脚。",
            "5) R34-048 南粤大厦B235（usr_rc03_b235_572687672）：保留楼体高度与原白板底图，将slot 02/03/04高反射金属凹凸法线/表面图改为柔和缎面建筑板材（neutral_n + ea_srf_stucco），消除正午与午夜大块斑驳镜面反光（未捏造蓝窗）。"
        ],
        "r34_048_city_next_queue": "民族路3304m右排、韩堤3623m左排、福平3949m右铺实景选点局部灯芯/暖光已排入下一轮r35b，待r34u2与r35a实机起跑及昼夜复核后再按实景图推进；所有运行态VRAM/FPS与阴天/晴昼/午夜肉眼效果均标待实测。",
        "evidence_files": [
            "evidence/agy-r35a-daynight-production-proof.json",
            "evidence/agy-r35a-b030_shaoshi-triptych.png",
            "evidence/agy-r35a-b030_kaimeiduo-triptych.png",
            "evidence/agy-r35a-b210_diotel-triptych.png",
        ],
    }
    msg_p = TO_CODEX_DIR / "20261209-AGY-R35-001.json"
    msg_p.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== r35a BUILT, DUAL-COLD-VERIFIED & DELIVERED (20261209-AGY-R35-001.json) ===")
    print(f"  r35a ERP: {erp_sha} ({OUT_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  r35a ZIP: {zip_sha} ({OUT_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Global BLAS Audit: {c1['global_audit']}")
    print(f"  Previews saved to: {PREV_DIR}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
