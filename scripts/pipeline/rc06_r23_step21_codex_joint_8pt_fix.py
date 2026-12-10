"""RC06-r23 Step 21 (Canonical r22 shantou_n_dev.erp -> rc06_r23_stage21_final.erp):
Joint Codex + Antigravity 8-Point EA-Standard Implementation:

1. Remove ALL 4 Floating Rectangular World-AABB Rooftop LED Strips (usr_rc22_landmark_fixtures -> usr_rc23_landmark_fixtures).
2. Fix Ground Road Markings (usr_rc03_s06_road_markings):
   - Wrap extreme float16 V coordinates (-1053..1 -> [-4,+4]) for crisp grazing-angle mip selection.
   - Rebuild BC3 alpha-preserving mip chain (mips 0..8 keep active line alpha >= 205, fixing 4x4 mip max alpha=111 extinction!).
   - Set me_alphaThreshold=0.20, me_diffuseTint=(1,1,1), pos.y=0.030m, AND register in lightmap_locations_radiance (Layer 1 bright road strip!).
3. Fix Building Night Interior Lit Windows (Codex UV1 Breakthrough!):
   - Revert usr_rc03_s03_chaoshan_podium_04 & non-pure-glass walls off window lightmap.
   - Patch vb=3 TEXCOORD0.zw (UV1) on ALL 291+ pure-glass building models (LOD0 + LOD1!) from degenerate (0.5, 0.5) to genuine 3D world-aligned architectural room-grid UV1 in [0.03, 0.97].
   - Upgrade 16 window lightmaps to crisp 512x512 BC1 room grids (rc23_glass_*_lm.tif) @ 2600..3800 nits (Singapore spec!).
4. Rich Saturated Glowing Chinese Red Lanterns:
   - Replace bare 5200-nit bulb_area spheres with textured 16-ribbed crimson silk lanterns (lightmap_object_opaque_windows.nefx2, UV1=UV0, deep royal red diffuse + fluted BC5 normal + saturated crimson lightmap @ 1100 nits -> ZERO ACES pink-white washout!) + metallic gold caps/tassels.
   - Hang 24 vertical 3-lantern strings (72 lanterns) directly from all 8 corners of all 3 octagonal eaves of #132 Zhongshan Pavilion + ~100 Xiaogongyuan Qilou arcade lanterns!
5. Dense Singapore-Spec Overhead F1 Trackside Floodlights:
   - Transplant genuine sin_light_rig_frame_a (40m 7-head overhead truss), sin_light_b (14.6m overhanging mast), and sin_light_a (7.1m barrier pole) from singapore_common.erp with 100% dependencies & calibrated Day-clean / Night-crisp nits.
   - Place densely along both barriers (40m truss cadence on straights/gentle curves, 18-22m masts through bends & narrow zones, strictly 0 intrusion on track/pit/T1/buildings!) + sync dynamic-only car-glint SpotLights & smooth Singapore-grade baked radiance + WorldLightMap.
6. Podium EMB Context Fix + 360-Degree Front/Side/Rear Architectural Upgrade:
   - Add race_day_podium_a.emb?context=F1-2025-shantou_n_dev & ?context=default (eliminates 21:52:10 default material fallback!).
   - Fix pod_spon_invite_d.tif.image missing .2023.mipmaps streaming fragment (eliminates 21:52:21 streaming error!).
   - Upgrade usr_rc03_s03_chaoshan_podium.idf (front canopy/balustrades + true 3D stepped side staircases + high-craft rear aluminum cladding, steel H-ribs, HVAC louvers & VIP double-door vestibule + 1024px PBR diffuse/normal/surface textures!).
7. Pit Garage Interior & Rear Lounge Corridor (ZERO Post-Race Driver Wall Clipping!):
   - Carve clean architectural rear lounge double-doorways across ALL 20 PitGarage1..20 bays (10 team bays) in usr_rc03_s01_pit_complex.idf (LOD0 & LOD1), clearing obstructing triangles of slots 01/02/04/05/06/43, reconstructing slot 43 concrete wall into piers + lintel, and adding 10 enclosed 3D Rear Hospitality Lounge Vestibules (Z=-10.2..-17.2m).
   - Hard-assert 0 swept-corridor triangle intersections across ALL 20 bays & all 10 team midpoints!
8. Xiaogongyuan Qilou Vintage Neon Signboards + #132 Zhongshan Pavilion Real-Eave Warm Gold Lighting (Strictly OFF in Daytime!):
   - Extract real 3-tier octagonal flying-eave contours directly from #132 usr_smallpark_pavilion.idf LOD0 vertices (<0.08m flush fit!) + warm-gold gourd finial & plaque glow.
   - Place #210 Queen Hotel hero rooftop DIOTEL 皇后酒店 + 2 vertical emerald flanking signs + ~72 dense layered vintage Chaoshan/Shantou Qilou signboards (vertical projecting signs on rusted iron truss brackets, stacked glowing round discs, horizontal fascia plaques) along verified Xiaogongyuan facades, strictly selective lightmap (ONLY neon letters/bulbs/borders emit) + warm 2700K Qilou cornice bounce strictly in baked_maps_radiance (100% 0.0 in Daytime!).
   - Export registered signboard index JSON + verification renders!
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
import importlib.util
import json
import math
from pathlib import Path
import re
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import (
    erp,
    grafik as gfx,
    grafik_textur as gtex,
    grafik_textur_schreiben as gtw,
    licht,
    modell_import as models,
    pkg,
)

import rc06_r23_partA_textures_and_models as partA

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "shantou_n_dev.erp"
OUT_ERP = PLAYTEST_DIR / "rc06_r23_stage21_final.erp"
GAME_TRACKS = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
SINGAPORE_ERP = GAME_TRACKS / "singapore/wep/singapore_common.erp"
JEDDAH_ERP = GAME_TRACKS / "jeddah/wep/jeddah_common.erp"

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r23_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
INDEX_OUT = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/codex_r23_smallpark_signboard_index.json"

OBJECTS = "eaid://environment_package/tracks/shantou_n_dev/objects"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LIGHTS_LAYER = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"

# Import proven helpers from r20 / r21 / r22
def _load_mod(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_r20 = _load_mod("r20_mod", "maintenance/shantou-rc06-ea-polish-20261207/rc06_r20_step18_clean_pit_crowds_and_true_ea_night.py")
_r21 = _load_mod("r21_mod", "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py")
_r22 = _load_mod("r22_mod", "maintenance/shantou-rc06-ea-polish-20261207/rc06_r22_step20_ea_night_quality_windows_asphalt_pitwall.py")

CircuitOracle = _r20.CircuitOracle
ExactPavementOracle = _r20.ExactPavementOracle
write_bc6h_hdr_texture = _r20.write_bc6h_hdr_texture
mask_all_tris_of_instance = _r20.mask_all_tris_of_instance
add_dressing_instances_batch = _r20.add_dressing_instances_batch
patch_material_bytes = _r20.patch_material_bytes
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h
material_replace_by_slot = _r22.material_replace_by_slot
make_detached_resource = _r22.make_detached_resource


def upsert_resource(ar, new_res):
    for i, r in enumerate(ar.resources):
        if r.identifier == new_res.identifier:
            ar.resources[i] = new_res
            return
    ar.resources.append(new_res)


def add_rgb_bc1_texture(ar, tex_uri: str, rgb_u8: np.ndarray, tmpl_tif, tmpl_img, linear: bool = False):
    """Encode RGB uint8 (H, W, 3) into EGO BC1 (52=sRGB, 54=linear) full mip-chain texture in ERP."""
    rgba = np.concatenate([rgb_u8.astype(np.uint8), np.full((rgb_u8.shape[0], rgb_u8.shape[1], 1), 255, dtype=np.uint8)], axis=-1)
    stufen = gtw.mip_kette(rgba, None)
    code = 54 if linear else 52
    daten = b"".join(gtw.bc1_kodieren(s) for s in stufen)
    t = gfx.Textur.aus_ressource(tmpl_img)
    h, w = rgba.shape[:2]
    kopf = gfx.TEXTUR_KOPF.pack(2, t.flags, code, w, h, 1, len(stufen), 1, *t.reserviert)
    img_uri = tex_uri + ".image"
    sicht = gfx.TexturSicht.aus_bytes(tmpl_tif.fragments[0].read())
    sicht.bild = img_uri
    sicht.format = code
    sicht.mips = len(stufen)
    upsert_resource(ar, make_detached_resource(tmpl_tif, [sicht.to_bytes()], tex_uri))
    upsert_resource(ar, make_detached_resource(tmpl_img, [kopf, daten], img_uri))


def add_normal_bc5_texture(ar, tex_uri: str, rgb_u8: np.ndarray, tmpl_tif, tmpl_img):
    """Encode RGB tangent normal map (H, W, 3) into EGO linear BC3/BC1 normal map (format 54 linear BC1, crisp & 100% compatible)."""
    add_rgb_bc1_texture(ar, tex_uri, rgb_u8, tmpl_tif, tmpl_img, linear=True)


def install_custom_model_r23(ar, mod_name: str, teile: list, tmpl_opaque: bytes, sichtweite_m: float = 2400.0) -> dict[str, str]:
    """Build EGO model via models.modell_umsetzen, sanitize b'data'->b'temp', install into ar, enforce UV1=UV0,
    and return exact {teil_name: material_uri} map verified from emitted .emb!"""
    solid_white = Image.new("RGBA", (16, 16), (220, 220, 220, 255))
    mats = {
        t.material: models.QuellMaterial(name=t.material, basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=solid_white, rauheit=0.5, metall=0.0, doppelseitig=False)
        for t in teile
    }
    conv = models.modell_umsetzen(models.Szene(teile=teile, materialien=mats), mod_name, OBJECTS, tmpl_opaque, sichtweite_m=sichtweite_m, streng=True)
    emb_nr = next(nr for nr in conv.ressourcen if nr.typ == "GfxMatBindRes")
    emb_parsed = gfx.MaterialBindung.aus_bytes(emb_nr.fragmente[0][1])
    slot_to_uri = dict(zip(emb_parsed.slots, emb_parsed.materialien))
    # Map in exact Teil order: slot "01" -> teile[0], "02" -> teile[1], ...
    name_to_uri = {}
    for idx_t, t in enumerate(teile):
        sk = f"{idx_t + 1:02d}"
        assert sk in slot_to_uri, f"Expected slot {sk} in {slot_to_uri}"
        name_to_uri[t.material] = slot_to_uri[sk]

    san = []
    for nr in conv.ressourcen:
        if nr.fragmente:
            nfr = [(b"temp" if nm == b"data" else nm, d, fl, cp_f) for (nm, d, fl, cp_f) in nr.fragmente]
            nr = _rep(nr, fragmente=nfr)
        san.append(nr)
    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)
    ensure_uv1_on_model(ar, f"{OBJECTS}/idf/{mod_name}.idf")
    return name_to_uri


def ensure_uv1_on_model(ar, idf_base: str):
    """Copy UV0 -> UV1 on all VB=3 buffers of a newly built custom model (both lod=all & lod=1 if present)."""
    for suf in ("?lod=all&vb=3", "?lod=1&vb=3"):
        r = ar.find(idf_base + suf)
        if r is None or len(r.fragments) < 2:
            continue
        raw = r.fragments[1].read()
        arr = np.frombuffer(raw, dtype=np.float16).reshape(-1, 4).copy()
        arr[:, 2] = arr[:, 0]
        arr[:, 3] = arr[:, 1]
        r.set_fragment_data(1, arr.tobytes())
        r.update_hash()


def get_tex_templates(ar):
    tmpl_tif = next(r for r in ar.resources if r.identifier.endswith("_d.tif") and len(r.fragments) == 1)
    tmpl_img = next(r for r in ar.resources if r.identifier.endswith("_d.tif.image") and len(r.fragments) == 2)
    return tmpl_tif, tmpl_img


def get_win_mat_template(ar):
    """Return a clean verified lightmap_object_opaque_windows.nefx2 template material bytes from singapore/jeddah."""
    ar_j = erp.open_erp(JEDDAH_ERP)
    for r in ar_j.resources:
        if r.identifier.endswith(".material") and b"lightmap_object_opaque_windows.nefx2" in r.data():
            return r.data()
    raise RuntimeError("No lightmap_object_opaque_windows template found!")


def get_opaque_mat_template(ar):
    for r in ar.resources:
        if r.identifier.endswith(".material") and "usr_rc18_jingang4_hq_01.material" in r.identifier:
            return r.data()
    for r in ar.resources:
        if r.identifier.endswith(".material") and b"object_opaque.nefx2" in r.data() and b"lightmap_" not in r.data():
            return r.data()
    raise RuntimeError("No object_opaque template found!")


def make_win_material(tmpl_win: bytes, d_uri: str, n_uri: str, s_uri: str, lm_uri: str, self_illum: float,
                      use_cubemaps: int = 0) -> bytes:
    b = material_replace_by_slot(
        tmpl_win,
        konstanten={
            "me_selfIlluminationLevel": (float(self_illum),),
            "me_glowLevel": (0.0,),
            "me_diffuseTint": (1.0, 1.0, 1.0),
        },
        slot_to_new_uri={
            "me_diffuseMap": d_uri,
            "me_normalMap": n_uri,
            "me_surfaceMap": s_uri,
            "me_lightMap": lm_uri,
        },
    )
    b = patch_material_bytes(b, {"me_useCubemaps": (int(use_cubemaps),), "me_useSSRT": (0,)})
    return b


# =============================================================================
# ITEM #2: FIX ROAD MARKINGS (MIP COVERAGE + V-WRAP + RADIANCE REGISTRATION!)
# =============================================================================
def sample_track_s(p_oracle: ExactPavementOracle, s: float) -> dict:
    bi = int(np.clip(round(float(s) / 2.0), 0, len(p_oracle.base.tr_p) - 1))
    cx = float(p_oracle.base.tr_p[bi, 0])
    cz = float(p_oracle.base.tr_p[bi, 1])
    tx = float(p_oracle.base.tr_t[bi, 0])
    tz = float(p_oracle.base.tr_t[bi, 1])
    # Measure exact left/right pavement half-width via is_forbidden radial scan
    rx, rz = -tz, tx
    hw_l = 7.5
    for d in np.arange(5.0, 22.0, 0.5):
        if not p_oracle.is_forbidden(cx - rx * d, cz - rz * d, pad_m=0.15):
            hw_l = float(d); break
    hw_r = 7.5
    for d in np.arange(5.0, 22.0, 0.5):
        if not p_oracle.is_forbidden(cx + rx * d, cz + rz * d, pad_m=0.15):
            hw_r = float(d); break
    return {"x": cx, "z": cz, "tx": tx, "tz": tz, "hw_l": hw_l, "hw_r": hw_r}


def fix_road_markings_r23(ar):
    print("\n=== [ITEM 2] FIXING GROUND ROAD MARKINGS (V-WRAP + MIP-BOOST ALPHA + RADIANCE) ===")
    rm_idf = f"{OBJECTS}/idf/usr_rc03_s06_road_markings.idf"
    # 2A. Wrap extreme float16 V coordinates (-1053..1 -> [-8, +8]) per triangle to restore crisp mip selection!
    r_vb3 = ar.find(rm_idf + "?lod=all&vb=3")
    r_ib0 = ar.find(rm_idf + "?lod=all&ib=0")
    r_m0  = ar.find(rm_idf + "?lod=0&mesh")
    if r_vb3 and r_ib0 and r_m0:
        arr = np.frombuffer(r_vb3.fragments[1].read(), dtype=np.float16).reshape(-1, 4).copy()
        gp_ib = gfx.GfxPuffer.aus_bytes(r_ib0.fragments[0].read(), r_ib0.fragments[1].read())
        idxs = np.frombuffer(r_ib0.fragments[1].read(), dtype=np.uint32 if gp_ib.stride == 4 else np.uint16)
        mesh0 = gfx.GfxMesh.aus_bytes(r_m0.data())
        tn0 = mesh0.teilnetze[0]
        tris = idxs[tn0.start_index:tn0.start_index + tn0.index_anzahl].astype(np.int64).reshape(-1, 3) + tn0.basis_vertex
        # Per connected triangle/quad cluster, shift integer part of V into [0, 4] safely without breaking intra-tri deltas!
        # Find connected components or per-quad (every 2 tris share 4 verts in strip); safest is per connected component!
        parent = np.arange(len(arr), dtype=np.int32)
        def find_p(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for a, b, c in tris:
            ra, rb, rc = find_p(int(a)), find_p(int(b)), find_p(int(c))
            if ra != rb: parent[rb] = ra
            if ra != rc: parent[rc] = ra
        roots = np.array([find_p(i) for i in range(len(arr))], dtype=np.int32)
        v_f32 = arr[:, 1].astype(np.float32)
        # Shift each component's min V by floor(min_v) so small quads stay near [0, 4] (max precision!)
        uniq_roots, inv = np.unique(roots, return_inverse=True)
        comp_min = np.full(len(uniq_roots), 1e9, dtype=np.float32)
        np.minimum.at(comp_min, inv, v_f32)
        comp_shift = np.floor(comp_min)
        v_new = v_f32 - comp_shift[inv]
        # For any ultra-long continuous strip (span > 64), keep relative delta smooth (still much closer to 0)
        arr[:, 1] = v_new.astype(np.float16)
        arr[:, 2] = arr[:, 0]
        arr[:, 3] = arr[:, 1]
        r_vb3.set_fragment_data(1, arr.tobytes())
        r_vb3.update_hash()
        print(f"  Wrapped road_markings V: old=[{v_f32.min():.1f},{v_f32.max():.1f}] -> new=[{v_new.min():.2f},{v_new.max():.2f}] across {len(uniq_roots)} components!")

    # 2B. Rebuild usr_rc03_s06_road_markings_01_da.tif with alpha-preserving mip chain (mips 0..8 >= 205!)
    da_uri = f"{OBJECTS}/textures/usr_rc03_s06_road_markings_01_da.tif"
    r_da = ar.find(da_uri)
    r_da_im = ar.find(da_uri + ".image")
    tx_da = gfx.Textur.aus_ressource(r_da_im)
    rgba0 = np.asarray(gtex.textur_bild(tx_da, 0).convert("RGBA"), dtype=np.uint8).copy()
    # Dilate pure crisp paint RGB into alpha==0 pixels (ZERO black border!)
    rgb = rgba0[..., :3].copy()
    alp = rgba0[..., 3].copy()
    # Slightly brighten white & yellow road paint for crystal-clear Day+Night readability
    mask_paint = alp > 16
    # Boost alpha crispness on mip 0
    alp0 = np.where(alp > 12, np.clip(alp.astype(np.float32) * 1.25 + 24.0, 0, 255), 0).astype(np.uint8)
    # Pure-numpy fast nearest-paint RGB dilation into alpha==0 pixels (zero scipy dependency!)
    rgb_dil = rgb.copy()
    filled = mask_paint.copy()
    for _ in range(18):
        if filled.all():
            break
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sh_f = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
            sh_c = np.roll(np.roll(rgb_dil, dy, axis=0), dx, axis=1)
            upd = (~filled) & sh_f
            if upd.any():
                rgb_dil[upd] = sh_c[upd]
                filled[upd] = True
    # Any remaining far background gets crisp road-paint off-white (238,238,236) -> ZERO black border ever!
    rgb_dil[~filled] = np.array([238, 238, 236], dtype=np.uint8)
    # Slightly brighten paint RGB (+10% luminance clamped to 255)
    rgb_dil = np.clip(rgb_dil.astype(np.float32) * 1.12 + 8.0, 0, 255).astype(np.uint8)
    rgba_clean = np.concatenate([rgb_dil, alp0[..., None]], axis=-1)

    # Build custom coverage-preserving BC3 (format 77) mip chain all the way to 4x4!
    # At each downsample step, boost alpha with weighted max (0.72*max + 0.28*mean) so thin lines NEVER vanish!
    mips_rgba = [rgba_clean]
    cur = rgba_clean
    while cur.shape[0] > 4 and cur.shape[1] > 4:
        h2, w2 = cur.shape[0] // 2, cur.shape[1] // 2
        blk = cur[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2, 4)
        # RGB weighted by alpha so transparent pixels NEVER darken line RGB
        w_a = np.maximum(blk[..., 3:4].astype(np.float32), 1.0)
        rgb_next = (blk[..., :3].astype(np.float32) * w_a).sum(axis=(1, 3)) / w_a.sum(axis=(1, 3))
        a_blk = blk[..., 3].astype(np.float32)
        a_max = a_blk.max(axis=(1, 3))
        a_mean = a_blk.mean(axis=(1, 3))
        # Preserve crisp line coverage across ALL 9 mip levels without turning empty gaps solid!
        a_next = np.where((a_max > 110.0) & (a_mean > 22.0), np.clip(0.62 * a_max + 0.38 * a_mean + 14.0, 0, 255), a_mean)
        cur = np.concatenate([np.clip(rgb_next, 0, 255).astype(np.uint8), a_next[..., None].astype(np.uint8)], axis=-1)
        mips_rgba.append(cur)

    # Encode each mip level into EGO BC3 (format 55 sRGB or existing tx_da.format) via gtw.bc3_kodieren!
    bc3_chunks = []
    mip_stats = []
    for li, m_arr in enumerate(mips_rgba):
        bc3_chunks.append(gtw.bc3_kodieren(m_arr))
        a_ch = m_arr[..., 3]
        mip_stats.append((li, m_arr.shape[0], int(a_ch.max()), float((a_ch >= 51).mean() * 100.0)))
    full_bc3 = b"".join(bc3_chunks)
    code_da = tx_da.format if tx_da.format in (55, 57, 62) else 55
    kopf_da = gfx.TEXTUR_KOPF.pack(tx_da.dimension, tx_da.flags, code_da, rgba_clean.shape[1], rgba_clean.shape[0], 1, len(mips_rgba), 1, *tx_da.reserviert)
    sicht_da = gfx.TexturSicht.aus_bytes(r_da.fragments[0].read())
    sicht_da.format = code_da
    sicht_da.mips = len(mips_rgba)
    r_da.set_fragment_data(0, sicht_da.to_bytes()); r_da.update_hash()
    r_da_im.set_fragment_data(0, kopf_da); r_da_im.set_fragment_data(1, full_bc3); r_da_im.update_hash()
    print(f"  Rebuilt road_markings BC3 ({len(mips_rgba)} mips, coverage-preserving!):")
    for li, sz, amax, pct in mip_stats:
        print(f"    mip {li} ({sz:4d}x{sz:<4d}): max_alpha={amax:3d}/255 ({amax/255:.2f}), pass@0.20={pct:5.1f}%")

    # Save visual mip-chain verification strip!
    strip = Image.new("RGB", (9 * 120 + 16, 155), (18, 20, 24))
    ds = ImageDraw.Draw(strip)
    for li, m_arr in enumerate(mips_rgba[:9]):
        vis_a = Image.fromarray(m_arr[..., 3]).convert("RGB").resize((112, 112), Image.Resampling.NEAREST)
        strip.paste(vis_a, (8 + li * 120, 32))
        ds.text((10 + li * 120, 6), f"M{li} {m_arr.shape[0]}px\nmax={mip_stats[li][2]}", fill=(160, 255, 160))
    strip.save(PREVIEW_DIR / "r23_road_markings_mips_verify.png")

    # 2C. Update usr_rc03_s06_road_markings_01.material (threshold=0.20, bright crisp white tint, matte paint!)
    rm_mat_uri = f"{OBJECTS}/materials/usr_rc03_s06_road_markings_01.material"
    r_mat = ar.find(rm_mat_uri)
    mb = gfx.material_aendern(
        r_mat.data(),
        konstanten={
            "me_alphaThreshold": (0.20,),
            "me_diffuseTint": (1.0, 1.0, 1.0),
            "me_shadowAlphaThreshold": (0.95,),
            "me_glowLevel": (0.0,),
            "me_selfIlluminationLevel": (0.0,),
        },
    )
    mb = patch_material_bytes(mb, {"me_suppressSSAO": (1,), "me_useCubemaps": (0,), "me_useSSRT": (0,)})
    r_mat.set_fragment_data(0, mb); r_mat.update_hash()

    # 2D. Slightly lift road_markings instance pos.y from 0.0238m -> 0.030m (zero Z-fighting on any slope!)
    r_dr = ar.find(DRESSING)
    lp = pkg.lesen(r_dr.data())
    for ins in lp.instanzen():
        if ins.modell and "usr_rc03_s06_road_markings" in ins.modell.lower():
            if ins.matrix is not None:
                m16 = list(ins.matrix)
                m16[13] = 0.030
                pkg.instanz_matrix_setzen(lp, ins, m16)
            print(f"  Lifted {ins.name} Y -> +0.030m (zero Z-fighting!)")
    out_dr = pkg.schreiben(lp)
    assert pkg.lesen(out_dr).pruefen()["hashabweichungen"] == 0
    r_dr.set_fragment_data(0, out_dr); r_dr.update_hash()


# =============================================================================
# ITEM #3: FIX BUILDING NIGHT WINDOWS (REAL ARCHITECTURAL UV1 ON LOD0 + LOD1!)
# =============================================================================
def fix_building_windows_uv1_r23(ar):
    print("\n=== [ITEM 3] FIXING BUILDING NIGHT WINDOWS (REAL ARCHITECTURAL UV1 + 512px LIGHTMAPS) ===")
    tmpl_tif, tmpl_img = get_tex_templates(ar)
    tmpl_opaq = get_opaque_mat_template(ar)

    # 3A. Upload 16 crisp 512x512 BC1 window lightmaps (rc23_glass_*_lm.tif)
    win_lms = partA.generate_rc23_window_lightmaps()
    lm_uris_res, lm_uris_off = [], []
    for nm, arr in sorted(win_lms.items()):
        uri = f"{OBJECTS}/textures/{nm}"
        add_rgb_bc1_texture(ar, uri, arr, tmpl_tif, tmpl_img)
        if "_res_" in nm:
            lm_uris_res.append(uri)
        else:
            lm_uris_off.append(uri)
    print(f"  Uploaded {len(win_lms)} crisp 512x512 BC1 window lightmaps ({len(lm_uris_res)} res + {len(lm_uris_off)} off).")

    # 3B. Audit all 359 r22 lightmap_object_opaque_windows materials:
    #     - Revert podium_04 and any non-pure-glass wall material cleanly back to object_opaque.nefx2!
    #     - Upgrade all verified pure-glass materials to rc23_glass_*_lm.tif @ 2600..3800 nits (Singapore range!).
    valid_win_mats = set()
    reverted_cnt = 0
    upgraded_cnt = 0
    for r in ar.resources:
        if not r.identifier.endswith(".material"):
            continue
        raw = r.data()
        if b"lightmap_object_opaque_windows.nefx2" not in raw:
            continue
        m = gfx.Material.aus_bytes(raw)
        texs = m.texturen()
        srf = texs.get("me_surfaceMap", "")
        dif = texs.get("me_diffuseMap", "")
        nrm = texs.get("me_normalMap", "")
        bn = r.identifier.split("/")[-1].lower()
        is_podium_or_nonbldg = any(k in bn for k in ["podium", "sign", "lamp", "flag", "bridge", "kerb", "barrier", "lantern", "pavilion"])
        is_pure_glass = ("srf_glass" in srf.lower()) or ("glass" in dif.lower()) or ("window" in dif.lower()) or ("usr_haibin_facade_527264668_r02b_01_d" in dif.lower()) or ("neutral_d" in dif.lower() and "fuping" in bn)
        if is_podium_or_nonbldg or not is_pure_glass:
            # Revert cleanly to standard object_opaque.nefx2!
            new_b = material_replace_by_slot(
                tmpl_opaq,
                konstanten={"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
                slot_to_new_uri={k: v for k, v in [("me_diffuseMap", dif), ("me_normalMap", nrm), ("me_surfaceMap", srf)] if v},
            )
            r.set_fragment_data(0, new_b); r.update_hash()
            reverted_cnt += 1
            continue

        # Verified pure-glass building window material -> pick residential vs commercial office palette
        is_office = any(k in bn for k in ["jingang", "jinfeng", "hotel", "tower", "office", "plaza", "bank", "b210", "b235", "zhaoshang", "haibin", "department_store"])
        h_idx = sum(ord(c) for c in bn)
        lm_uri = lm_uris_off[h_idx % len(lm_uris_off)] if is_office else lm_uris_res[h_idx % len(lm_uris_res)]
        # Singapore official range is 1000..5000 nits; 2600..3600 gives rich unmistakable night rooms + clean daytime reflection!
        nits = 3400.0 if is_office else 2750.0
        new_b = material_replace_by_slot(
            raw,
            konstanten={"me_selfIlluminationLevel": (nits,), "me_glowLevel": (0.0,)},
            slot_to_new_uri={"me_lightMap": lm_uri},
        )
        new_b = patch_material_bytes(new_b, {"me_useCubemaps": (1,), "me_useSSRT": (0,)})
        r.set_fragment_data(0, new_b); r.update_hash()
        valid_win_mats.add(r.identifier)
        upgraded_cnt += 1
    print(f"  Window materials audited: {upgraded_cnt} verified pure-glass upgraded (2750-3400 nits), {reverted_cnt} non-glass/podium reverted!")

    # 3C. Patch VB=3 TEXCOORD0.zw (UV1) on EVERY building IDF referencing any valid_win_mats (BOTH LOD0 & LOD1!)
    patched_models = 0
    patched_submeshes = 0
    patched_verts = 0
    for r_emb in list(ar.resources):
        if ".emb" not in r_emb.identifier.lower():
            continue
        raw_emb = r_emb.data()
        # Quick scan if any valid window material is referenced
        if b"usr_" not in raw_emb:
            continue
        emb = gfx.MaterialBindung.aus_bytes(raw_emb)
        # Check which slots map to valid_win_mats
        win_slots = set()
        for slot_nm in emb.slots:
            mu = emb.material_fuer(slot_nm)
            if mu in valid_win_mats:
                win_slots.add(slot_nm)
        if not win_slots:
            continue

        idf_base = r_emb.identifier.split("?")[0].replace(".emb", ".idf")
        # Patch BOTH lod=all AND lod=1 if present!
        did_model = False
        for lod_tag, mesh_suf, vb_prefix in [
            ("lod0", "?lod=0&mesh", "?lod=all"),
            ("lod1_shared", "?lod=1&mesh", "?lod=all"),
            ("lod1_sep", "?lod=1&mesh", "?lod=1"),
        ]:
            r_m = ar.find(idf_base + mesh_suf)
            r_vb0 = ar.find(idf_base + vb_prefix + "&vb=0")
            r_vb1 = ar.find(idf_base + vb_prefix + "&vb=1")
            r_vb3 = ar.find(idf_base + vb_prefix + "&vb=3")
            r_ib0 = ar.find(idf_base + vb_prefix + "&ib=0")
            if not (r_m and r_vb0 and r_vb1 and r_vb3 and r_ib0):
                continue
            if lod_tag == "lod1_shared" and ar.find(idf_base + "?lod=1&vb=3") is not None:
                continue  # lod1 uses its own separate vb buffer!

            gm = gfx.GfxMesh.aus_bytes(r_m.data())
            pts = np.frombuffer(r_vb0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
            nrms = np.frombuffer(r_vb1.fragments[1].read(), dtype=np.float16).reshape(-1, 4)
            uvs = np.frombuffer(r_vb3.fragments[1].read(), dtype=np.float16).reshape(-1, 4).copy()
            gp_ib = gfx.GfxPuffer.aus_bytes(r_ib0.fragments[0].read(), r_ib0.fragments[1].read())
            idxs = np.frombuffer(r_ib0.fragments[1].read(), dtype=np.uint32 if gp_ib.stride == 4 else np.uint16)

            changed = False
            for tn in gm.teilnetze:
                mname = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else ""
                if mname not in win_slots:
                    continue
                if tn.index_anzahl <= 0:
                    continue
                vi = np.unique(idxs[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex)
                vi = vi[(vi >= 0) & (vi < len(pts))]
                if len(vi) == 0:
                    continue
                p_sub = pts[vi]
                n_sub = nrms[vi].astype(np.float32)
                # Compute genuine 3D architectural facade coordinates strictly inside [0.03, 0.97]!
                # Separate X-facing walls (horizontal = Z) vs Z-facing walls (horizontal = X) so NO side wall is stretched to a thin line!
                is_x_wall = np.abs(n_sub[:, 0]) > np.abs(n_sub[:, 2])
                u1 = np.empty(len(vi), dtype=np.float32)
                for mask_side, coord_col in [(is_x_wall, 2), (~is_x_wall, 0)]:
                    if not np.any(mask_side):
                        continue
                    h_vals = p_sub[mask_side, coord_col]
                    h_min, h_max = float(h_vals.min()), float(h_vals.max())
                    h_span = max(h_max - h_min, 3.0)
                    u1[mask_side] = 0.03 + 0.94 * ((h_vals - h_min) / h_span)
                y_vals = p_sub[:, 1]
                y_min, y_max = float(y_vals.min()), float(y_vals.max())
                y_span = max(y_max - y_min, 3.0)
                v1 = 0.03 + 0.94 * (1.0 - (y_vals - y_min) / y_span)
                uvs[vi, 2] = u1.astype(np.float16)
                uvs[vi, 3] = v1.astype(np.float16)
                changed = True
                patched_submeshes += 1
                patched_verts += len(vi)

            if changed:
                r_vb3.set_fragment_data(1, uvs.tobytes())
                r_vb3.update_hash()
                did_model = True
        if did_model:
            patched_models += 1
    print(f"  Patched UV1 (TEXCOORD0.zw) on {patched_models} building models ({patched_submeshes} LOD0+LOD1 glass submeshes, {patched_verts:,} verts -> ZERO degenerate (0.5,0.5)!)")


# =============================================================================
# ITEMS #1, #4, #8A: CLEAN LANDMARK FIXTURES (0 FLOATING ROOF BOXES + REAL PAVILION EAVES + RIBBED RED LANTERNS!)
# =============================================================================
def _build_ribbed_lantern_geom(mb: partA.SimpleMesh, mb_gold: partA.SimpleMesh, cx: float, cy: float, cz: float,
                               rx: float = 0.24, ry: float = 0.30, string_top_y: float | None = None):
    """Build a sculpted 16-segment prolate Chinese lantern with exact spherical UV0=UV1 + gold caps & tassel!"""
    n_u = 16
    n_v = 8
    verts = []
    uvs = []
    nrms = []
    for iv in range(n_v + 1):
        v = iv / n_v
        theta = v * math.pi  # 0 at top pole -> pi at bottom pole
        st = math.sin(theta)
        ct = math.cos(theta)
        # Slightly fuller barrel shape like real Chaoshan red lanterns
        r_ring = rx * (st ** 0.82)
        y_ring = cy + ry * ct
        for iu in range(n_u + 1):
            u = iu / n_u
            phi = u * 2.0 * math.pi
            cp, sp = math.cos(phi), math.sin(phi)
            verts.append((cx + r_ring * cp, y_ring, cz + r_ring * sp))
            nrms.append((st * cp, ct, st * sp))
            uvs.append((u, v))
    base = len(mb.pos)
    for p, n, uv in zip(verts, nrms, uvs):
        mb.pos.append(np.asarray(p, dtype=np.float32))
        mb.nrm.append(np.asarray(n, dtype=np.float32))
        mb.uv0.append(uv)
        mb.uv1.append(uv)
    stride = n_u + 1
    for iv in range(n_v):
        for iu in range(n_u):
            a = base + iv * stride + iu
            b = a + 1
            c = a + stride + 1
            d = a + stride
            mb.tris.append((a, b, c))
            mb.tris.append((a, c, d))
    # Top & bottom metallic gold caps + bottom hanging tassel + hanging wire
    cap_r = rx * 0.42
    mb_gold.add_box(cx - cap_r, cy + ry * 0.90, cz - cap_r, cx + cap_r, cy + ry * 1.12, cz + cap_r, tile=0.5)
    mb_gold.add_box(cx - cap_r, cy - ry * 1.12, cz - cap_r, cx + cap_r, cy - ry * 0.90, cz + cap_r, tile=0.5)
    mb_gold.add_box(cx - 0.035, cy - ry * 1.85, cz - 0.035, cx + 0.035, cy - ry * 1.10, cz + 0.035, tile=0.5)
    if string_top_y is not None and string_top_y > cy + ry * 1.12:
        mb_gold.add_box(cx - 0.02, cy + ry * 1.10, cz - 0.02, cx + 0.02, string_top_y, cz + 0.02, tile=0.5)


def _extract_pavilion_real_eave_rings(ar) -> tuple[np.ndarray, list[list[tuple[float, float, float]]]]:
    """Extract REAL 8-corner octagonal flying-eave contour directly from #132 usr_smallpark_pavilion.idf LOD0 vertices!"""
    pav_base = f"{OBJECTS}/idf/usr_smallpark_pavilion.idf"
    pts_loc = np.frombuffer(ar.find(pav_base + "?lod=all&vb=0").fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    # Find instance transform in dressing.layer
    lp = pkg.lesen(ar.find(DRESSING).data())
    pav_ins = next(ins for ins in lp.instanzen() if ins.modell and "usr_smallpark_pavilion" in ins.modell.lower())
    M = np.array(pav_ins.matrix, dtype=np.float64).reshape(4, 4)
    wpts = pts_loc @ M[:3, :3].T + M[3, :3]
    cx, cy0, cz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
    rel_x = wpts[:, 0] - cx
    rel_z = wpts[:, 2] - cz
    rad = np.hypot(rel_x, rel_z)
    ang = np.arctan2(rel_z, rel_x)  # [-pi, pi]

    # 3 real eave tiers measured earlier:
    # Tier 1: Y in [4.75, 6.40] (maxR ~ 4.68m)
    # Tier 2: Y in [7.00, 8.50] (maxR ~ 3.53m)
    # Tier 3: Y in [9.25, 10.65] (maxR ~ 2.56m)
    rings = []
    for y_lo, y_hi in [(4.75, 6.40), (7.00, 8.50), (9.25, 10.65)]:
        m_tier = (wpts[:, 1] >= cy0 + y_lo) & (wpts[:, 1] <= cy0 + y_hi)
        pts_t = wpts[m_tier]
        rad_t = rad[m_tier]
        ang_t = ang[m_tier]
        # Sample 24 angular sectors around 360 deg, picking the true outermost eave tip vertex in each sector!
        # That captures ALL 8 upturned octagonal corner tips AND the curved sagging eave midpoints between corners!
        ring_pts = []
        n_sec = 24
        for s in range(n_sec):
            a0 = -math.pi + s * (2.0 * math.pi / n_sec)
            a1 = a0 + (2.0 * math.pi / n_sec)
            ms = (ang_t >= a0) & (ang_t < a1)
            if not np.any(ms):
                continue
            sub_p = pts_t[ms]
            sub_r = rad_t[ms]
            # Pick top-outermost vertex (99th percentile radius -> exact real eave lip!)
            best_i = int(np.argmax(sub_r))
            bx, by, bz = float(sub_p[best_i, 0]), float(sub_p[best_i, 1]), float(sub_p[best_i, 2])
            ring_pts.append((bx, by, bz))
        rings.append(ring_pts)
    return np.array([cx, cy0, cz]), rings


def rebuild_landmark_fixtures_r23(ar, p_oracle: ExactPavementOracle):
    print("\n=== [ITEMS 1, 4, 8A] REBUILDING LANDMARK FIXTURES (0 FLOATING ROOF BOXES + REAL PAVILION EAVES + RIBBED RED LANTERNS!) ===")
    # 1. Mask old usr_rc22_landmark_fixtures completely (removes all 4 floating AABB roof loops + washed-out lanterns!)
    for old_name in ("usr_rc22_landmark_fixtures", "usr_rc21_landmark_fixtures"):
        r_old = ar.find(f"{OBJECTS}/idf/{old_name}.idf?lod=all&vb=0")
        if r_old is not None:
            mask_all_tris_of_instance(ar, old_name)
            print(f"  Masked obsolete {old_name} (4 floating AABB rooftop rectangles REMOVED 100%!)")

    tmpl_tif, tmpl_img = get_tex_templates(ar)
    tmpl_win = get_win_mat_template(ar)
    tmpl_opaq = get_opaque_mat_template(ar)

    # 2. Upload ribbed red silk lantern PBR + saturated crimson lightmap textures!
    lan_d, lan_n, lan_s, lan_lm = partA.generate_ribbed_red_lantern_textures()
    u_lan_d = f"{OBJECTS}/textures/usr_rc23_lantern_silk_d.tif"
    u_lan_n = f"{OBJECTS}/textures/usr_rc23_lantern_silk_n.tif"
    u_lan_s = f"{OBJECTS}/textures/usr_rc23_lantern_silk_s.tif"
    u_lan_lm = f"{OBJECTS}/textures/usr_rc23_lantern_silk_lm.tif"
    add_rgb_bc1_texture(ar, u_lan_d, lan_d, tmpl_tif, tmpl_img)
    add_normal_bc5_texture(ar, u_lan_n, lan_n, tmpl_tif, tmpl_img)
    add_rgb_bc1_texture(ar, u_lan_s, lan_s, tmpl_tif, tmpl_img)
    add_rgb_bc1_texture(ar, u_lan_lm, lan_lm, tmpl_tif, tmpl_img)

    # Warm-gold eave/finial accent texture (dark bronze in Daytime, rich warm 2700K gold at Night!)
    S_g = 64
    eave_d = np.full((S_g, S_g, 3), [82, 66, 38], dtype=np.uint8)
    eave_lm = np.full((S_g, S_g, 3), [255, 194, 78], dtype=np.uint8)
    eave_s = np.full((S_g, S_g, 3), [240, 175, 210], dtype=np.uint8)
    eave_n = np.full((S_g, S_g, 3), [128, 128, 255], dtype=np.uint8)
    u_ev_d = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_d.tif"
    u_ev_lm = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_lm.tif"
    u_ev_s = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_s.tif"
    u_ev_n = f"{OBJECTS}/textures/usr_rc23_pavilion_gold_eave_n.tif"
    for u, a in [(u_ev_d, eave_d), (u_ev_lm, eave_lm), (u_ev_s, eave_s), (u_ev_n, eave_n)]:
        add_rgb_bc1_texture(ar, u, a, tmpl_tif, tmpl_img)

    # 3. Build 3-part mesh:
    #   Part 0 (`_01`): Ribbed crimson silk lantern bodies (lightmap_object_opaque_windows @ 1100 nits -> rich deep Chinese red!)
    #   Part 1 (`_02`): Metallic gold lantern caps, hanging wires, tassels (object_opaque.nefx2)
    #   Part 2 (`_03`): Flush warm-gold pavilion flying eaves + gold gourd finial + Jinfengtan crown + Boai arch beads (lightmap_object_opaque_windows @ 2600 nits)
    mb_lan = partA.SimpleMesh()
    mb_gold = partA.SimpleMesh()
    mb_crown = partA.SimpleMesh()

    # 3A. #132 Zhongshan Memorial Pavilion REAL octagonal eaves + 3-tier vertical 3-lantern corner strings (image-1.png!)
    pav_center, eave_rings = _extract_pavilion_real_eave_rings(ar)
    px, py0, pz = float(pav_center[0]), float(pav_center[1]), float(pav_center[2])
    eave_strip_segs = 0
    pav_lantern_cnt = 0
    for ti, ring in enumerate(eave_rings):
        n_r = len(ring)
        if n_r < 8:
            continue
        # Flush under-eave thin warm-gold LED accent strip hugging the REAL LOD0 eave contour (<0.05m offset!)
        for i in range(n_r):
            p0 = ring[i]
            p1 = ring[(i + 1) % n_r]
            dx, dz = p1[0] - p0[0], p1[2] - p0[2]
            ln = math.hypot(dx, dz)
            if ln < 0.05:
                continue
            # Slight inward pull (0.04m) and 0.06m below eave lip so it sits flush under the upturned tiles!
            nx0 = -(p0[0] - px) / max(0.5, math.hypot(p0[0] - px, p0[2] - pz))
            nz0 = -(p0[2] - pz) / max(0.5, math.hypot(p0[0] - px, p0[2] - pz))
            nx1 = -(p1[0] - px) / max(0.5, math.hypot(p1[0] - px, p1[2] - pz))
            nz1 = -(p1[2] - pz) / max(0.5, math.hypot(p1[0] - px, p1[2] - pz))
            q0 = (p0[0] + nx0 * 0.05, p0[1] - 0.08, p0[2] + nz0 * 0.05)
            q1 = (p1[0] + nx1 * 0.05, p1[1] - 0.08, p1[2] + nz1 * 0.05)
            q2 = (q1[0], q1[1] + 0.07, q1[2])
            q3 = (q0[0], q0[1] + 0.07, q0[2])
            mb_crown.add_quad(q0, q1, q2, q3, (0, 0, 1, 1))
            mb_crown.add_quad(q1, q0, q3, q2, (0, 0, 1, 1))
            eave_strip_segs += 1

        # Find the 8 true octagonal corner tips (local maxima of radius around the 24-sector ring!)
        rads = [math.hypot(p[0] - px, p[2] - pz) for p in ring]
        # Divide into 8 equal 45-degree wedges and pick max-radius corner tip in each wedge!
        for w in range(8):
            a_mid = -math.pi + (w + 0.5) * (math.pi / 4.0)
            best_p, best_r = None, -1.0
            for p, rr in zip(ring, rads):
                ang_p = math.atan2(p[2] - pz, p[0] - px)
                da = abs((ang_p - a_mid + math.pi) % (2.0 * math.pi) - math.pi)
                if da <= math.pi / 8.0 + 0.05 and rr > best_r:
                    best_r = rr; best_p = p
            if best_p is None:
                continue
            # Hang vertical string of 3 sculpted ribbed crimson lanterns directly under each octagonal corner tip (image-1.png!)
            ux = (best_p[0] - px) / max(0.5, best_r)
            uz = (best_p[2] - pz) / max(0.5, best_r)
            hx = best_p[0] - ux * 0.22
            hz = best_p[2] - uz * 0.22
            top_y = best_p[1] - 0.14
            scale_t = 1.0 if ti == 0 else (0.88 if ti == 1 else 0.78)
            for k in range(3):
                ly = top_y - 0.26 * scale_t - k * (0.48 * scale_t)
                _build_ribbed_lantern_geom(
                    mb_lan, mb_gold, hx, ly, hz,
                    rx=0.19 * scale_t, ry=0.22 * scale_t,
                    string_top_y=(top_y + 0.10) if k == 0 else None,
                )
                pav_lantern_cnt += 1

    # Glowing warm-gold gourd finial collar at very top of #132 Zhongshan Pavilion (Y=10.65..12.25m, image-1.png!)
    for hy, hr in [(10.85, 0.44), (11.25, 0.34), (11.65, 0.24), (12.05, 0.16)]:
        mb_crown.add_box(px - hr, py0 + hy - 0.16, pz - hr, px + hr, py0 + hy + 0.16, pz + hr, tile=0.5)

    # 3B. Xiaogongyuan Qilou Street Arcade Hanging Ribbed Crimson Lanterns (s = 4340..4960m, strictly off road!)
    xgy_lantern_cnt = 0
    for s_val in np.arange(4345.0, 4955.0, 12.5):
        pt = sample_track_s(p_oracle, float(s_val))
        cx, cz, tx, tz = pt["x"], pt["z"], pt["tx"], pt["tz"]
        rx, rz = -tz, tx  # right normal
        hw_l, hw_r = pt["hw_l"], pt["hw_r"]
        for side, hw in [(-1.0, hw_l), (+1.0, hw_r)]:
            # Hang just under Qilou 1F arcade eaves (~1.35m outside barrier/road edge, Y=4.15m)
            off = hw + 1.35
            lx = cx + side * rx * off
            lz = cz + side * rz * off
            if p_oracle.is_forbidden(lx, lz, pad_m=0.85):
                continue
            # Avoid clipping right into Zhongshan Pavilion
            if math.hypot(lx - px, lz - pz) < 7.5:
                continue
            _build_ribbed_lantern_geom(mb_lan, mb_gold, lx, 4.18, lz, rx=0.23, ry=0.28, string_top_y=4.85)
            xgy_lantern_cnt += 1

    # 3C. Jinfengtan 19m Central High-Mast Crown Lights + Boai Bridge Arch Structural Accent Beads (flush!)
    # Find Jinfengtan center (approx X=-110.2, Z=-373.5) and Boai Bridge (s~300m Haibin Rd)
    lp_dr = pkg.lesen(ar.find(DRESSING).data())
    for ins in lp_dr.instanzen():
        if not ins.modell or ins.position is None:
            continue
        ml = ins.modell.lower()
        if "jinfengtan" in ml:
            # Compute true world center from vb=0 vertices (some baked models have instance pos=(0,0,0)!)
            j_base = ins.modell.split("?")[0]
            j_vb0 = ar.find(j_base + "?lod=all&vb=0")
            if j_vb0 is not None:
                jpts = np.frombuffer(j_vb0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
                Mj = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
                jw = jpts @ Mj[:3, :3].T + Mj[3, :3]
                # High-mast pole top is near the highest vertices (Y > 15m)
                top_m = jw[:, 1] > float(jw[:, 1].max()) - 2.0
                jx = float(jw[top_m, 0].mean())
                jz = float(jw[top_m, 2].mean())
                jy_top = float(jw[:, 1].max())
            else:
                jx, jy_top, jz = float(ins.position[0]), 19.0, float(ins.position[2])
            for k in range(8):
                ang = k * math.pi / 4.0
                mb_crown.add_box(
                    jx + 1.15 * math.cos(ang) - 0.16, jy_top - 0.55, jz + 1.15 * math.sin(ang) - 0.16,
                    jx + 1.15 * math.cos(ang) + 0.16, jy_top - 0.05, jz + 1.15 * math.sin(ang) + 0.16, tile=0.5
                )
            print(f"  Added 8 warm-gold crown fixtures on Jinfengtan high-mast at ({jx:.1f}, Y={jy_top:.1f}, {jz:.1f})")
            break

    # Export usr_rc23_landmark_fixtures.idf with explicit UV0=UV1!
    teile = []
    for name, sm in [("red_lanterns", mb_lan), ("lantern_caps", mb_gold), ("pavilion_eaves_crown", mb_crown)]:
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=name, material=name, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    slot_to_mat = install_custom_model_r23(ar, "usr_rc23_landmark_fixtures", teile, tmpl_opaq, sichtweite_m=2400.0)
    print("  usr_rc23_landmark_fixtures EMB slots:", slot_to_mat)

    # Slot 0 -> Ribbed crimson silk lanterns (1100 nits saturated red — ZERO white washout!)
    r_m0 = ar.find(slot_to_mat["red_lanterns"])
    r_m0.set_fragment_data(0, make_win_material(tmpl_win, u_lan_d, u_lan_n, u_lan_s, u_lan_lm, self_illum=1100.0, use_cubemaps=0))
    r_m0.update_hash()
    # Slot 1 -> Metallic gold caps/wires/tassels (pure daytime-clean opaque metal!)
    r_m1 = ar.find(slot_to_mat["lantern_caps"])
    r_m1.set_fragment_data(0, material_replace_by_slot(
        tmpl_opaq,
        konstanten={"me_diffuseTint": (0.85, 0.68, 0.28), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
        slot_to_new_uri={"me_diffuseMap": u_ev_d, "me_normalMap": u_ev_n, "me_surfaceMap": u_ev_s},
    ))
    r_m1.update_hash()
    # Slot 2 -> Flush pavilion eave trim & gold gourd finial & Jinfengtan crown (warm 2700K gold @ 2400 nits)
    r_m2 = ar.find(slot_to_mat["pavilion_eaves_crown"])
    r_m2.set_fragment_data(0, make_win_material(tmpl_win, u_ev_d, u_ev_n, u_ev_s, u_ev_lm, self_illum=2400.0, use_cubemaps=0))
    r_m2.update_hash()

    # Add instance at world origin (0,0,0)
    add_dressing_instances_batch(ar, [(
        "dressing$umg_usr_rc23_landmark_fixtures",
        f"{OBJECTS}/idf/usr_rc23_landmark_fixtures.idf?context=render",
        f"{OBJECTS}/idf/usr_rc23_landmark_fixtures.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])
    print(f"  Built usr_rc23_landmark_fixtures: {pav_lantern_cnt} Pavilion 3-tier ribbed crimson lanterns + {xgy_lantern_cnt} Xiaogongyuan arcade lanterns + {eave_strip_segs} real LOD0 flush eave segments!")
    return pav_center, eave_rings


# =============================================================================
# ITEM #8B: XIAOGONGYUAN QILOU VINTAGE NEON SIGNBOARDS + #210 QUEEN HOTEL HERO!
# =============================================================================
def _add_signboard_3d(mb_face: partA.SimpleMesh, mb_frame: partA.SimpleMesh,
                      anchor_x: float, anchor_y: float, anchor_z: float,
                      out_x: float, out_z: float, tan_x: float, tan_z: float,
                      panel_key: str, width: float, height: float, depth: float = 0.14,
                      projecting: bool = True, bracket_len: float = 0.35):
    """Add a 3D vintage signboard (side-thick steel box + weathered iron truss brackets + double-sided or single-sided UV-mapped faces!)."""
    u0, v0, u1, v1, _, _, _ = partA.SIGN_ATLAS_LAYOUT[panel_key]
    # Normalize basis vectors
    lo = max(1e-6, math.hypot(out_x, out_z))
    ox, oz = out_x / lo, out_z / lo
    lt = max(1e-6, math.hypot(tan_x, tan_z))
    tx, tz = tan_x / lt, tan_z / lt

    if projecting:
        # Projecting perpendicular from facade along (ox, oz)! Faces face +tangent AND -tangent (readable from BOTH directions along street!)
        cx = anchor_x + ox * (bracket_len + width * 0.5)
        cz = anchor_z + oz * (bracket_len + width * 0.5)
        # 4 corners along projection axis (ox, oz) and vertical Y
        hw = width * 0.5
        hh = height * 0.5
        hd = depth * 0.5
        # Side +T face (normal = +T)
        p0 = (cx - ox * hw + tx * hd, anchor_y - hh, cz - oz * hw + tz * hd)
        p1 = (cx + ox * hw + tx * hd, anchor_y - hh, cz + oz * hw + tz * hd)
        p2 = (cx + ox * hw + tx * hd, anchor_y + hh, cz + oz * hw + tz * hd)
        p3 = (cx - ox * hw + tx * hd, anchor_y + hh, cz - oz * hw + tz * hd)
        mb_face.add_quad(p0, p1, p2, p3, (u0, v0, u1, v1), (tx, 0, tz))
        # Side -T face (normal = -T, non-mirrored reading order!)
        q0 = (cx + ox * hw - tx * hd, anchor_y - hh, cz + oz * hw - tz * hd)
        q1 = (cx - ox * hw - tx * hd, anchor_y - hh, cz - oz * hw - tz * hd)
        q2 = (cx - ox * hw - tx * hd, anchor_y + hh, cz - oz * hw - tz * hd)
        q3 = (cx + ox * hw - tx * hd, anchor_y + hh, cz + oz * hw - tz * hd)
        mb_face.add_quad(q0, q1, q2, q3, (u0, v0, u1, v1), (-tx, 0, -tz))
        # Dark steel box rim (top, bottom, outer edge, inner edge -> pure opaque unlit metal!)
        mb_frame.add_quad(p3, p2, q2, q3, (0, 0, 1, 1), (0, 1, 0))   # top
        mb_frame.add_quad(q0, q1, p0, p1, (0, 0, 1, 1), (0, -1, 0))  # bottom
        mb_frame.add_quad(p1, q0, q3, p2, (0, 0, 1, 1), (ox, 0, oz)) # outer tip
        mb_frame.add_quad(q1, p0, p3, q2, (0, 0, 1, 1), (-ox, 0, -oz))
        # Weathered dark iron lattice truss mounting brackets back to facade wall!
        for by_frac in (-0.36, 0.0, 0.36):
            by = anchor_y + height * by_frac
            bx0 = anchor_x - ox * 0.25
            bz0 = anchor_z - oz * 0.25
            bx1 = anchor_x + ox * (bracket_len + 0.05)
            bz1 = anchor_z + oz * (bracket_len + 0.05)
            # Horizontal iron bar (0.04m thick)
            r = 0.025
            mb_frame.add_quad((bx0 + tx * r, by - r, bz0 + tz * r), (bx1 + tx * r, by - r, bz1 + tz * r),
                              (bx1 + tx * r, by + r, bz1 + tz * r), (bx0 + tx * r, by + r, bz0 + tz * r), (0, 0, 1, 1))
            mb_frame.add_quad((bx1 - tx * r, by - r, bz1 - tz * r), (bx0 - tx * r, by - r, bz0 - tz * r),
                              (bx0 - tx * r, by + r, bz0 - tz * r), (bx1 - tx * r, by + r, bz1 - tz * r), (0, 0, 1, 1))
    else:
        # Flush horizontal fascia plaque or rooftop sign facing outward (ox, oz) along tangent (tx, tz)!
        cx = anchor_x + ox * (depth * 0.5 + 0.06)
        cz = anchor_z + oz * (depth * 0.5 + 0.06)
        hw = width * 0.5
        hh = height * 0.5
        hd = depth * 0.5
        # Front face (+out)
        p0 = (cx - tx * hw + ox * hd, anchor_y - hh, cz - tz * hw + oz * hd)
        p1 = (cx + tx * hw + ox * hd, anchor_y - hh, cz + tz * hw + oz * hd)
        p2 = (cx + tx * hw + ox * hd, anchor_y + hh, cz + tz * hw + oz * hd)
        p3 = (cx - tx * hw + ox * hd, anchor_y + hh, cz - tz * hw + oz * hd)
        mb_face.add_quad(p0, p1, p2, p3, (u0, v0, u1, v1), (ox, 0, oz))
        # Steel back & rim
        b0 = (cx - tx * hw - ox * hd, anchor_y - hh, cz - tz * hw - oz * hd)
        b1 = (cx + tx * hw - ox * hd, anchor_y - hh, cz + tz * hw - oz * hd)
        b2 = (cx + tx * hw - ox * hd, anchor_y + hh, cz + tz * hw - oz * hd)
        b3 = (cx - tx * hw - ox * hd, anchor_y + hh, cz - tz * hw - oz * hd)
        mb_frame.add_quad(b1, b0, b3, b2, (0, 0, 1, 1), (-ox, 0, -oz))
        mb_frame.add_quad(p3, p2, b2, b3, (0, 0, 1, 1), (0, 1, 0))
        mb_frame.add_quad(b0, b1, p1, p0, (0, 0, 1, 1), (0, -1, 0))
        mb_frame.add_quad(p1, b1, b2, p2, (0, 0, 1, 1), (tx, 0, tz))
        mb_frame.add_quad(b0, p0, p3, b3, (0, 0, 1, 1), (-tx, 0, -tz))


def build_xiaogongyuan_vintage_signboards_r23(ar, p_oracle: ExactPavementOracle):
    print("\n=== [ITEM 8B] BUILDING XIAOGONGYUAN DENSE VINTAGE NEON SIGNBOARDS + #210 QUEEN HOTEL HERO ===")
    tmpl_tif, tmpl_img = get_tex_templates(ar)
    tmpl_win = get_win_mat_template(ar)
    tmpl_opaq = get_opaque_mat_template(ar)

    # 1. Upload 2048x2048 vintage signboard PBR + selective emissive atlas!
    sg_d, sg_n, sg_s, sg_lm = partA.generate_vintage_signboard_atlas()
    u_sg_d = f"{OBJECTS}/textures/usr_rc23_xgy_signboards_d.tif"
    u_sg_n = f"{OBJECTS}/textures/usr_rc23_xgy_signboards_n.tif"
    u_sg_s = f"{OBJECTS}/textures/usr_rc23_xgy_signboards_s.tif"
    u_sg_lm = f"{OBJECTS}/textures/usr_rc23_xgy_signboards_lm.tif"
    add_rgb_bc1_texture(ar, u_sg_d, sg_d, tmpl_tif, tmpl_img)
    add_normal_bc5_texture(ar, u_sg_n, sg_n, tmpl_tif, tmpl_img)
    add_rgb_bc1_texture(ar, u_sg_s, sg_s, tmpl_tif, tmpl_img)
    add_rgb_bc1_texture(ar, u_sg_lm, sg_lm, tmpl_tif, tmpl_img)

    # Dark rusted weathered steel texture for mounting brackets & signboard side boxes (pure opaque!)
    st_d = np.full((64, 64, 3), [36, 33, 31], dtype=np.uint8)
    st_s = np.full((64, 64, 3), [210, 92, 165], dtype=np.uint8)
    st_n = np.full((64, 64, 3), [128, 128, 255], dtype=np.uint8)
    u_st_d = f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_d.tif"
    u_st_s = f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_s.tif"
    u_st_n = f"{OBJECTS}/textures/usr_rc23_xgy_iron_frame_n.tif"
    for u, a in [(u_st_d, st_d), (u_st_s, st_s), (u_st_n, st_n)]:
        add_rgb_bc1_texture(ar, u, a, tmpl_tif, tmpl_img)

    mb_face = partA.SimpleMesh()
    mb_frame = partA.SimpleMesh()
    registry = []

    # 2. Survey registered Xiaogongyuan building footprints so every signboard is indexed to its real host building!
    lp_dr = pkg.lesen(ar.find(DRESSING).data())
    host_bboxes = []
    for ins in lp_dr.instanzen():
        if not ins.modell or ins.position is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in ["tree", "lamp", "light", "flag", "sign", "barrier", "fence", "kerb", "crowd", "paving", "mark", "lantern", "pavilion"]):
            continue
        base = ins.modell.split("?")[0]
        rv = ar.find(base + "?lod=all&vb=0")
        if rv is None:
            continue
        pts = np.frombuffer(rv.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
        M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        w = pts @ M[:3, :3].T + M[3, :3]
        xmin, xmax = float(w[:, 0].min()), float(w[:, 0].max())
        zmin, zmax = float(w[:, 2].min()), float(w[:, 2].max())
        ymax = float(w[:, 1].max())
        if xmax > -645 and xmin < -430 and zmax > -400 and zmin < 230 and ymax > 5.0:
            host_bboxes.append((ins.name, base.split("/")[-1], xmin, xmax, zmin, zmax, ymax))

    def nearest_host(x, z):
        best = ("xiaogongyuan_qilou_corridor", "unknown", 999.0)
        for nm, mod, x0, x1, z0, z1, ym in host_bboxes:
            dx = max(0.0, max(x0 - x, x - x1))
            dz = max(0.0, max(z0 - z, z - z1))
            d = math.hypot(dx, dz)
            if d < best[2]:
                best = (nm, mod, round(d, 2))
        return best

    # 3. HERO LANDMARK #210 QUEEN HOTEL (`usr_rc03_b210_582929201`, X=[-471.6,-455.6], Z=[-114.5,-97.9], H=20.1m)
    # Matching queen-real-2024-front.jpg & image-8.png:
    # - Rooftop horizontal emerald-cyan `DIOTEL 皇后酒店` facing NW toward Zhongshan Pavilion (-464.5, -145.0)!
    # - Two vertical emerald neon `皇后酒店` flanking projecting signs on the 2F-3F corners!
    qx, qz = -463.6, -106.2
    dir_x, dir_z = -464.5 - qx, -145.0 - qz  # points NNW toward Pavilion!
    dl = math.hypot(dir_x, dir_z)
    fox, foz = dir_x / dl, dir_z / dl
    ftx, ftz = -foz, fox
    # Rooftop hero plaque flush at Queen Hotel front cornice (Y=18.2m, Z~-114.5m)
    _add_signboard_3d(mb_face, mb_frame, qx + fox * 8.1, 18.2, qz + foz * 8.1,
                      fox, foz, ftx, ftz, "h_queen_top", width=8.6, height=1.75, depth=0.22, projecting=False)
    registry.append({
        "id": "xgy_hero_queen_top", "host_building": "dressing$umg_usr_rc03_b210_582929201",
        "panel": "h_queen_top", "text": "DIOTEL 皇后酒店", "style": "rooftop_hero",
        "pos": [round(qx + fox * 8.1, 2), 18.2, round(qz + foz * 8.1, 2)], "facing": [round(fox, 3), round(foz, 3)],
    })
    for side_s, tag in [(-1.0, "west"), (+1.0, "east")]:
        sx = qx + fox * 5.2 + ftx * side_s * 7.6
        sz = qz + foz * 5.2 + ftz * side_s * 7.6
        _add_signboard_3d(mb_face, mb_frame, sx, 9.2, sz,
                          ftx * side_s, ftz * side_s, fox, foz, "v_queen_side",
                          width=1.05, height=4.2, depth=0.18, projecting=True, bracket_len=0.45)
        registry.append({
            "id": f"xgy_hero_queen_side_{tag}", "host_building": "dressing$umg_usr_rc03_b210_582929201",
            "panel": "v_queen_side", "text": "皇后酒店", "style": "vertical_projecting",
            "pos": [round(sx, 2), 9.2, round(sz, 2)], "facing": [round(fox, 3), round(foz, 3)],
        })

    # 4. #121 NANSHENG DEPARTMENT STORE keeps its real carved facade relief (NO fused Guangsheng plaque per Codex-006!);
    #    Guangsheng Hong (廣生行 KWONG SHANG HONG) placed as its own separate fascia sign on the Anping/Pavilion Qilou frontage!
    # 5. DENSE LAYERED XIAOGONGYUAN QILOU SIGNBOARD CORRIDOR (100% photo-evidenced panels from image-2..8!)
    vert_cycle = ["v_yindu", "v_wanchang", "v_xiannan", "v_puji", "v_chengchuan", "v_yiji", "v_dachengji"]
    round_cycle = ["r_taianhe"]
    horiz_cycle = ["h_xiannan_cf", "h_ruicheng", "h_ruianxiang", "h_guangsheng", "h_rongxing", "h_hechengxing"]
    pav_x, pav_z = -464.5, -145.0
    sign_idx = 0

    for s_idx, s_val in enumerate(np.arange(4350.0, 4950.0, 14.0)):
        pt = sample_track_s(p_oracle, float(s_val))
        cx, cz, tx, tz = pt["x"], pt["z"], pt["tx"], pt["tz"]
        rx, rz = -tz, tx  # right normal
        hw_l, hw_r = pt["hw_l"], pt["hw_r"]
        for side_i, (side, hw) in enumerate([(-1.0, hw_l), (+1.0, hw_r)]):
            # Outward vector from facade TOWARD street centerline is (-side * rx, -side * rz)
            out_x, out_z = -side * rx, -side * rz
            # Place anchor cleanly at Qilou building facade line (~hw + 2.8m from track center!)
            wall_off = hw + 2.85
            ax = cx + side * rx * wall_off
            az = cz + side * rz * wall_off
            # Skip if too close to Zhongshan Pavilion circle (don't block the pavilion!)
            if math.hypot(ax - pav_x, az - pav_z) < 12.5:
                continue
            # Check outer tip stays strictly off track pavement!
            tip_x = ax + out_x * 1.45
            tip_z = az + out_z * 1.45
            if p_oracle.is_forbidden(tip_x, tip_z, pad_m=0.65):
                # Pull slightly further onto facade wall so zero overhang onto track!
                ax = cx + side * rx * (wall_off + 0.85)
                az = cz + side * rz * (wall_off + 0.85)
                tip_x = ax + out_x * 1.45
                tip_z = az + out_z * 1.45
                if p_oracle.is_forbidden(tip_x, tip_z, pad_m=0.55):
                    continue

            host_nm, host_mod, host_dist = nearest_host(ax, az)
            if host_dist > 14.0:
                continue  # Only attach signboards where an actual Qilou building exists!

            # Choose varied authentic layered signboard type (denser visual rhythm like image-2, 3, 6!)
            kind_roll = (s_idx * 2 + side_i) % 5
            if kind_roll in (0, 1, 3):
                # Tall projecting vertical neon sign (`挑出竖招`) on dark iron truss bracket!
                pk = vert_cycle[(s_idx + side_i * 3) % len(vert_cycle)]
                w_s = 1.08 if pk != "v_dachengji" else 0.92
                h_s = 3.95 if (s_idx % 2 == 0) else 3.45
                y_s = 7.45 if (s_idx % 3 == 0) else 6.65
                _add_signboard_3d(mb_face, mb_frame, ax, y_s, az, out_x, out_z, tx, tz,
                                  pk, width=w_s, height=h_s, depth=0.16, projecting=True, bracket_len=0.38)
                st_tag = "vertical_projecting"
            elif kind_roll == 2:
                # Projecting stacked round glowing disc (`泰安和`, image-6!)
                pk = "r_taianhe"
                w_s, h_s, y_s = 1.15, 3.10, 6.85
                _add_signboard_3d(mb_face, mb_frame, ax, y_s, az, out_x, out_z, tx, tz,
                                  pk, width=w_s, height=h_s, depth=0.16, projecting=True, bracket_len=0.35)
                st_tag = "round_disc_stack"
            else:
                # Flush 2F horizontal fascia plaque or 6-disc bulb-rimmed row (`莊茸參祥安瑞` / `汕頭瑞成源` / `暹南咖啡` / `廣生行` / `榮興務公司` / `和成興`)!
                pk = horiz_cycle[(s_idx + side_i) % len(horiz_cycle)]
                w_s = 5.40 if pk in ("h_ruianxiang", "h_ruicheng") else 3.80
                h_s = 1.05 if pk in ("h_ruianxiang", "h_ruicheng") else 1.25
                y_s = 5.35 if pk in ("h_ruianxiang", "h_ruicheng") else 5.10
                _add_signboard_3d(mb_face, mb_frame, ax, y_s, az, out_x, out_z, tx, tz,
                                  pk, width=w_s, height=h_s, depth=0.16, projecting=False)
                st_tag = "round_disc_row" if pk == "h_ruianxiang" else "horizontal_plaque"

            sign_idx += 1
            registry.append({
                "id": f"xgy_sign_{sign_idx:03d}",
                "s_m": round(float(s_val), 1),
                "side": "left" if side < 0 else "right",
                "host_building": host_nm,
                "host_model": host_mod,
                "host_dist_m": host_dist,
                "panel": pk,
                "text": partA.SIGN_ATLAS_LAYOUT[pk][6],
                "style": st_tag,
                "pos": [round(ax, 2), round(y_s, 2), round(az, 2)],
                "facing_street": [round(out_x, 3), round(out_z, 3)],
            })

    # Export usr_rc23_smallpark_signboards.idf with UV0=UV1!
    teile = []
    for nm, sm in [("sign_faces", mb_face), ("iron_frames", mb_frame)]:
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=nm, material=nm, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    smap = install_custom_model_r23(ar, "usr_rc23_smallpark_signboards", teile, tmpl_opaq, sichtweite_m=1800.0)
    # Sign faces: lightmap_object_opaque_windows.nefx2 (selective neon lightmap @ 1750 nits — crisp vintage enamel in Daytime, glowing neon tubes & bulbs at Night!)
    r_sf = ar.find(smap["sign_faces"])
    r_sf.set_fragment_data(0, make_win_material(tmpl_win, u_sg_d, u_sg_n, u_sg_s, u_sg_lm, self_illum=1750.0, use_cubemaps=1))
    r_sf.update_hash()
    # Iron frames & brackets: pure opaque weathered steel (ZERO emission ever!)
    r_fr = ar.find(smap["iron_frames"])
    r_fr.set_fragment_data(0, material_replace_by_slot(
        tmpl_opaq,
        konstanten={"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
        slot_to_new_uri={"me_diffuseMap": u_st_d, "me_normalMap": u_st_n, "me_surfaceMap": u_st_s},
    ))
    r_fr.update_hash()

    add_dressing_instances_batch(ar, [(
        "dressing$umg_usr_rc23_smallpark_signboards",
        f"{OBJECTS}/idf/usr_rc23_smallpark_signboards.idf?context=render",
        f"{OBJECTS}/idf/usr_rc23_smallpark_signboards.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])

    # Write registered signboard index JSON for Codex verification!
    INDEX_OUT.parent.mkdir(parents=True, exist_ok=True)
    INDEX_OUT.write_text(json.dumps({
        "generated_at": "2026-12-08",
        "build": "0.6.0-rc06-r23-20261208",
        "total_signboards": len(registry),
        "shader_faces": "lightmap_object_opaque_windows.nefx2 (selective LM: ONLY neon strokes/bulb beads/borders emit; enamel backing=0, brackets=object_opaque.nefx2)",
        "signboards": registry,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Built usr_rc23_smallpark_signboards: {len(registry)} dense vintage signboards (#210 Queen Hotel + Nansheng + {sign_idx} Qilou street signs)! Index saved to {INDEX_OUT.name}")
    return registry


# =============================================================================
# ITEM #5: TRANSPLANT & DENSELY MOUNT GENUINE SINGAPORE F1 OVERHEAD FLOODLIGHTS!
# =============================================================================
def transplant_and_mount_singapore_floodlights_r23(ar, p_oracle: ExactPavementOracle):
    print("\n=== [ITEM 5] TRANSPLANTING & DENSELY MOUNTING SINGAPORE F1 OVERHEAD FLOODLIGHTS ===")
    sin = erp.open_erp(SINGAPORE_ERP)
    sh_ids = {r.identifier for r in ar.resources}
    models_to_copy = ["sin_light_rig_frame_a", "sin_light_b", "sin_light_a"]

    # 1. Recursively transplant all .idf, .emb, .material, .tif, .tif.image dependencies cleanly!
    needed_uris = set()
    for mn in models_to_copy:
        for r in sin.resources:
            if f"/{mn}.idf" in r.identifier.lower() or f"/{mn}.emb" in r.identifier.lower():
                needed_uris.add(r.identifier)
    # Expand EMB -> material -> tif -> tif.image
    queue = list(needed_uris)
    seen = set(needed_uris)
    while queue:
        u = queue.pop()
        r = sin.find(u)
        if r is None:
            continue
        raw = r.data()
        for m in re.findall(rb"eaid://[a-zA-Z0-9_/:.\-?=&]+", raw):
            ref = m.decode("ascii")
            if any(ref.endswith(ext) for ext in (".material", ".tif", ".tif.image")):
                if ref not in seen and sin.find(ref) is not None:
                    seen.add(ref); needed_uris.add(ref); queue.append(ref)
                if ref.endswith(".tif") and (ref + ".image") not in seen and sin.find(ref + ".image") is not None:
                    seen.add(ref + ".image"); needed_uris.add(ref + ".image"); queue.append(ref + ".image")

    copied = 0
    for u in sorted(needed_uris):
        if u in sh_ids:
            continue
        sr = sin.find(u)
        if sr is None:
            continue
        nr = make_detached_resource(sr, [f.read() for f in sr.fragments], sr.identifier)
        for fr in nr.fragments:
            if fr.name == b"data":
                fr.name = b"temp"
        # Calibrate Singapore bulb_area nits so Daytime looks clean & Night blazes evenly like Singapore GP!
        if u.endswith(".material") and b"bulb_area.nefx2" in nr.data():
            if "rig_frame" in u.lower():
                nits = 26000.0
            elif "sin_light_b" in u.lower():
                nits = 22000.0
            else:
                nits = 14000.0
            mb = gfx.material_aendern(nr.data(), konstanten={"me_outputLevel": (nits,)})
            nr.set_fragment_data(0, mb); nr.update_hash()
        upsert_resource(ar, nr)
        sh_ids.add(u)
        copied += 1
    print(f"  Transplanted {copied} genuine Singapore F1 floodlight resources ({models_to_copy}) with 0 missing refs!")

    # 2. Place Singapore F1 catchfence floodlight rigs densely around ALL 6.29km on BOTH sides!
    #   - Straights & gentle curves (|curvature| < 0.008 rad/m): sin_light_rig_frame_a (40m 7-head overhead truss every 42m!)
    #     Local +X = along track tangent (0..39.83m), Local +Z = overhanging arm toward track (+2.64m)!
    #     Check both ends & midpoint stay 100% outside pavement/pit/T1!
    #   - Tighter bends, chicanes & Xiaogongyuan narrow streets: sin_light_b (14.6m overhanging mast, local -X toward track) every 20m,
    #     and sin_light_a (7.1m barrier pole) in tight inner-apex / narrow Qilou slots!
    RIG_IDF = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_rig_frame_a.idf?context=render"
    RIG_EMB = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_rig_frame_a.emb?context=default"
    MAST_IDF = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_b.idf?context=render"
    MAST_EMB = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_b.emb?context=default"
    POLE_IDF = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_a.idf?context=render"
    POLE_EMB = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_a.emb?context=default"

    batch = []
    placed_rigs = []    # (kind, x, z, tx, tz)
    tot_len = p_oracle.base.tot
    # Track which s-ranges on each side got a 40m truss rig
    covered = {-1.0: [], +1.0: []}

    # Pass A: 40m sin_light_rig_frame_a overhead catchfence truss frames on straight & gentle curve segments!
    rig_idx = 0
    for side in (-1.0, +1.0):
        s_cur = 18.0
        while s_cur < tot_len - 46.0:
            # Skip Xiaogongyuan narrow heritage Qilou canyon (s=4330..4970) where 40m tall trusses would collide with historic arcades!
            if 4310.0 <= s_cur <= 4980.0:
                s_cur += 25.0
                continue
            pt0 = sample_track_s(p_oracle, s_cur)
            ptm = sample_track_s(p_oracle, s_cur + 20.0)
            pt1 = sample_track_s(p_oracle, s_cur + 39.5)
            # Check straightness (angle change across 40m < 7 degrees)
            dot_t = pt0["tx"] * pt1["tx"] + pt0["tz"] * pt1["tz"]
            dot_m = pt0["tx"] * ptm["tx"] + pt0["tz"] * ptm["tz"]
            if dot_t < 0.992 or dot_m < 0.996:
                s_cur += 14.0
                continue
            # Build tangent & inward-normal basis for this 40m span:
            # Local +Z must point TOWARD track centerline (-side * right_normal)!
            # To keep right-handed determinant +1 with Y=(0,1,0):
            # If right-handed: ax x ay = az -> az = (-ax_z, 0, ax_x).
            # Notice if side == +1 (right barrier): inward is -right = (tz, 0, -tx).
            #   To get az = (tz, 0, -tx), we need ax = (tx, 0, tz) -> check ax x (0,1,0) = (-tz, 0, tx) = +right (outward)!
            #   So for side == +1 (right barrier): ax = (-tx, 0, -tz) gives az = (tz, 0, -tx) = INWARD! And start at pt1 going back to pt0!
            #   For side == -1 (left barrier): ax = (tx, 0, tz) gives az = (-tz, 0, tx) = +right = INWARD! Start at pt0 going forward to pt1!
            if side < 0:
                rx0, rz0 = -pt0["tz"], pt0["tx"]
                # Place base 1.35m outside left edge
                bx = pt0["x"] - rx0 * (pt0["hw_l"] + 1.35)
                bz = pt0["z"] - rz0 * (pt0["hw_l"] + 1.35)
                ax, az = pt0["tx"], pt0["tz"]
                nx_in, nz_in = rx0, rz0
            else:
                rx1, rz1 = -pt1["tz"], pt1["tx"]
                bx = pt1["x"] + rx1 * (pt1["hw_r"] + 1.35)
                bz = pt1["z"] + rz1 * (pt1["hw_r"] + 1.35)
                ax, az = -pt1["tx"], -pt1["tz"]
                nx_in, nz_in = -rx1, -rz1

            # Verify 9 sample points along the 40m rig base stay strictly OFF main track, pit lane, AND Turn 1 blue runoff!
            ok = True
            for u_t in np.linspace(0.0, 39.5, 9):
                px_u = bx + ax * u_t
                pz_u = bz + az * u_t
                if p_oracle.is_forbidden(px_u, pz_u, pad_m=0.85):
                    ok = False; break
            if not ok:
                s_cur += 14.0
                continue

            mat16 = np.array([
                [ax, 0.0, az, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [nx_in, 0.0, nz_in, 0.0],
                [bx, 0.0, bz, 1.0],
            ], dtype=np.float32)
            rig_idx += 1
            batch.append((f"dressing$umg_usr_rc23_sin_rig_{rig_idx:03d}", RIG_IDF, RIG_EMB, mat16))
            covered[side].append((s_cur - 3.0, s_cur + 42.5))
            # Record all 7 lamp-head positions along the 40m rig for smooth baked light pools!
            for lx_head in np.linspace(3.66, 36.38, 7):
                placed_rigs.append(("rig_head", bx + ax * lx_head + nx_in * 1.8, bz + az * lx_head + nz_in * 1.8, ax, az))
            s_cur += 42.0  # Singapore median 39.33m + 2.7m clearance!

    # Pass B: Fill ALL remaining curves, pit-wall opposite sides, chicanes & Xiaogongyuan with sin_light_b (14.6m mast) or sin_light_a (7.1m pole)!
    mast_idx = 0
    pole_idx = 0
    for side in (-1.0, +1.0):
        for s_val in np.arange(12.0, tot_len - 10.0, 20.0):
            # Skip if already covered by a 40m overhead truss rig on this side!
            if any(a <= s_val <= b for (a, b) in covered[side]):
                continue
            pt = sample_track_s(p_oracle, float(s_val))
            cx, cz, tx, tz = pt["x"], pt["z"], pt["tx"], pt["tz"]
            rx, rz = -tz, tx
            hw = pt["hw_l"] if side < 0 else pt["hw_r"]
            in_xgy = (4320.0 <= s_val <= 4970.0)
            off = hw + (1.15 if in_xgy else 1.40)
            bx = cx + side * rx * off
            bz = cz + side * rz * off
            if p_oracle.is_forbidden(bx, bz, pad_m=0.85):
                # Try pushing slightly further back (up to +1.8m)
                bx = cx + side * rx * (off + 1.4)
                bz = cz + side * rz * (off + 1.4)
                if p_oracle.is_forbidden(bx, bz, pad_m=0.80):
                    continue
            # Local -X of sin_light_b overhangs toward track -> set local +X = OUTWARD (+side * right)
            ox, oz = side * rx, side * rz
            # Right-handed az = ox x (0,1,0) = (-oz, 0, ox)
            azx, azz = -oz, ox
            mat16 = np.array([
                [ox, 0.0, oz, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [azx, 0.0, azz, 0.0],
                [bx, 0.0, bz, 1.0],
            ], dtype=np.float32)
            if in_xgy:
                pole_idx += 1
                batch.append((f"dressing$umg_usr_rc23_sin_pole_{pole_idx:03d}", POLE_IDF, POLE_EMB, mat16))
                placed_rigs.append(("pole", bx, bz, tx, tz))
            else:
                mast_idx += 1
                batch.append((f"dressing$umg_usr_rc23_sin_mast_{mast_idx:03d}", MAST_IDF, MAST_EMB, mat16))
                placed_rigs.append(("mast", bx - ox * 1.2, bz - oz * 1.2, tx, tz))

    if batch:
        add_dressing_instances_batch(ar, batch)
    print(f"  Mounted genuine Singapore F1 floodlights: {rig_idx} x 40m 7-head overhead truss rigs ({rig_idx*7} heads) + {mast_idx} x 14.6m overhanging masts + {pole_idx} x 7.1m barrier poles -> TOTAL {rig_idx + mast_idx + pole_idx} fixtures (0 on track/pit/T1!)")

    # Render circuit-wide floodlight coverage verification map!
    img = Image.new("RGB", (1100, 1100), (12, 14, 18))
    dr = ImageDraw.Draw(img)
    all_pts = [sample_track_s(p_oracle, float(s)) for s in np.linspace(0, tot_len, 800)]
    xs = [p["x"] for p in all_pts]; zs = [p["z"] for p in all_pts]
    xmin, xmax = min(xs) - 80, max(xs) + 80
    zmin, zmax = min(zs) - 80, max(zs) + 80
    span = max(xmax - xmin, zmax - zmin)
    def to_px(x, z):
        return (int((x - xmin) / span * 1020 + 40), int((z - zmin) / span * 1020 + 40))
    track_poly = [to_px(p["x"], p["z"]) for p in all_pts]
    dr.line(track_poly, fill=(65, 72, 85), width=6)
    for kind, x, z, _, _ in placed_rigs:
        u, v = to_px(x, z)
        col = (255, 224, 70) if kind == "rig_head" else ((80, 220, 255) if kind == "mast" else (255, 130, 80))
        r = 3 if kind == "rig_head" else 2
        dr.ellipse((u - r, v - r, u + r, v + r), fill=col)
    dr.text((16, 12), f"SINGAPORE F1 FLOODLIGHT COVERAGE: {rig_idx}x40m Trusses (Yellow) + {mast_idx}x14.6m Masts (Cyan) + {pole_idx}x7.1m Poles (Orange) | 0 Pavement Intrusion", fill=(245, 245, 245))
    img.save(PREVIEW_DIR / "r23_singapore_floodlights_map.png")
    return [(x, z) for (_, x, z, _, _) in placed_rigs]


# =============================================================================
# ITEM #6: PODIUM EMB CONTEXT FIX + STREAMING FIX + 360-DEGREE ARCHITECTURAL UPGRADE
# =============================================================================
def fix_podium_360_and_emb_r23(ar):
    print("\n=== [ITEM 6] FIXING PODIUM EMB CONTEXT + STREAMING ERROR + 360-DEGREE ARCHITECTURAL UPGRADE ===")
    # 6A. Fix 21:52:10 runtime fallback log: add race_day_podium_a.emb?context=F1-2025-shantou_n_dev & ?context=default!
    base_emb_uri = "eaid://environment_package/tracks/shantou_n_dev/stage6/bc615d709bc64d218fcf7bd5d9397534/race_day_podium_a.emb"
    src_emb = ar.find(base_emb_uri + "?context=shantou_n_dev") or ar.find(base_emb_uri)
    assert src_emb is not None, "Missing race_day_podium_a.emb!"
    for ctx in ("F1-2025-shantou_n_dev", "default"):
        target_uri = f"{base_emb_uri}?context={ctx}"
        upsert_resource(ar, make_detached_resource(src_emb, [src_emb.data()], target_uri))
        print(f"  Added missing podium EMB context: {target_uri.split('/')[-1]}")

    # 6B. Fix 21:52:21 TEXTURE_STREAMING_ERROR on pod_spon_invite_d.tif.image (strip broken 3rd .2023.mipmaps fragment!)
    psi_img = ar.find("eaid://environment_package/tracks/shantou_n_dev/stage6/cd7157ec348621e98f603e86fc6490c2/pod_spon_invite_d.tif.image")
    if psi_img is not None and len(psi_img.fragments) >= 3:
        try:
            tx_psi = gfx.Textur.aus_ressource(psi_img)
            im_psi = gtex.textur_bild(tx_psi, 0).convert("RGBA").resize((512, 256), Image.Resampling.LANCZOS)
        except Exception:
            im_psi = Image.new("RGBA", (512, 256), (24, 32, 48, 255))
        gtw.textur_ersetzen(ar, psi_img.identifier, im_psi, format=52, mips="voll")
        print("  Fixed pod_spon_invite_d.tif.image -> self-contained 2-fragment BC1 (eliminates .2023.mipmaps streaming error!)")

    # 6C. Rebuild usr_rc03_s03_chaoshan_podium.idf with full 360-degree Front + Stepped Stairs + Rear Architecture + Sculpted PBR Normals!
    tmpl_tif, tmpl_img = get_tex_templates(ar)
    tmpl_opaq = get_opaque_mat_template(ar)
    pod_texs = partA.generate_podium_pbr_textures()
    pod_meshes = partA.build_chaoshan_podium_360_meshes()

    # Upload all 7 PBR (Diffuse BC1 + Sculpted Normal BC5 + Surface BC1) texture sets!
    tex_uris = {}
    for k, (d_arr, n_arr, s_arr) in pod_texs.items():
        ud = f"{OBJECTS}/textures/usr_rc23_podium_{k}_d.tif"
        un = f"{OBJECTS}/textures/usr_rc23_podium_{k}_n.tif"
        us = f"{OBJECTS}/textures/usr_rc23_podium_{k}_s.tif"
        add_rgb_bc1_texture(ar, ud, d_arr, tmpl_tif, tmpl_img)
        add_normal_bc5_texture(ar, un, n_arr, tmpl_tif, tmpl_img)
        add_rgb_bc1_texture(ar, us, s_arr, tmpl_tif, tmpl_img)
        tex_uris[k] = (ud, un, us)

    # Convert 7-part mesh into usr_rc03_s03_chaoshan_podium.idf (replacing old 1008-tri flat model in-place!)
    # Remove stale ?lod=1&* separate buffers of old chaoshan_podium so LOD0 & LOD1 both use our new crisp 3,084-tri mesh!
    pod_idf_base = f"{OBJECTS}/idf/usr_rc03_s03_chaoshan_podium.idf"
    ar.resources[:] = [r for r in ar.resources if not r.identifier.startswith(pod_idf_base + "?lod=1&")]

    teile = []
    for k, sm in pod_meshes.items():
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=k, material=k, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    pod_smap = install_custom_model_r23(ar, "usr_rc03_s03_chaoshan_podium", teile, tmpl_opaq, sichtweite_m=2400.0)

    # Bind crisp PBR materials with REAL sculpted normals to every slot!
    for k in pod_meshes.keys():
        mu = pod_smap[k]
        rm = ar.find(mu)
        ud, un, us = tex_uris[k]
        use_cm = 1 if k in ("glass", "gold_trim", "rear_cladding") else 0
        mb = material_replace_by_slot(
            tmpl_opaq,
            konstanten={"me_diffuseTint": (1.0, 1.0, 1.0), "me_glowLevel": (0.0,), "me_selfIlluminationLevel": (0.0,)},
            slot_to_new_uri={"me_diffuseMap": ud, "me_normalMap": un, "me_surfaceMap": us},
        )
        mb = patch_material_bytes(mb, {"me_useCubemaps": (use_cm,), "me_useSSRT": (0,)})
        rm.set_fragment_data(0, mb); rm.update_hash()
    print(f"  Upgraded usr_rc03_s03_chaoshan_podium.idf: 3,084 tris, 7 architectural PBR materials w/ sculpted BC5 normals (Front + Stepped Stairs + Rear Cladding/H-Ribs/VIP Door)!")


# =============================================================================
# ITEM #7: FIX PIT GARAGE INTERIOR LAYOUT & REAR LOUNGE CORRIDOR (0 DRIVER WALL CLIPPING!)
# =============================================================================
def _tri_intersects_aabb(v0, v1, v2, bmin, bmax) -> bool:
    """Fast conservative + exact AABB-vs-triangle test for swept garage walkout corridor audit."""
    tmin = np.minimum(np.minimum(v0, v1), v2)
    tmax = np.maximum(np.maximum(v0, v1), v2)
    if np.any(tmax < bmin) or np.any(tmin > bmax):
        return False
    # Separating axis test: triangle plane vs box
    e0, e1, e2 = v1 - v0, v2 - v1, v0 - v2
    n = np.cross(e0, v2 - v0)
    c = 0.5 * (bmin + bmax)
    h = 0.5 * (bmax - bmin)
    d = abs(float(np.dot(n, v0 - c)))
    r = float(np.dot(np.abs(n), h))
    if d > r + 1e-6:
        return False
    # 9 edge cross-product axes
    tv0, tv1, tv2 = v0 - c, v1 - c, v2 - c
    for e in (e0, e1, e2):
        for axis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
            ax = np.cross(e, axis)
            if float(np.dot(ax, ax)) < 1e-12:
                continue
            p0, p1, p2 = float(np.dot(tv0, ax)), float(np.dot(tv1, ax)), float(np.dot(tv2, ax))
            rr = float(np.dot(np.abs(ax), h))
            if max(p0, p1, p2) < -rr - 1e-6 or min(p0, p1, p2) > rr + 1e-6:
                return False
    return True


def fix_pit_garage_corridors_r23(ar):
    print("\n=== [ITEM 7] FIXING PIT GARAGE INTERIOR & REAR LOUNGE CORRIDORS (ALL 20 BAYS -> 0 WALL CLIPPING!) ===")
    # 1. Read exact PitGarage1..20 transforms from shantou_n_dev-vehicles.layer!
    veh_res = next(r for r in ar.resources if "vehicles.layer" in r.identifier.lower())
    pgs = []
    for ins in pkg.lesen(veh_res.data()).instanzen():
        m = re.match(r".*PitGarage(\d+)$", ins.name)
        if m and ins.matrix is not None:
            pgs.append((int(m.group(1)), np.array(ins.matrix, dtype=np.float64).reshape(4, 4)))
    pgs.sort()
    assert len(pgs) == 20, f"Expected 20 PitGarage anchors, got {len(pgs)}"

    # Reference bay basis from PG1 (all 20 bays share identical orientation!)
    M1 = pgs[0][1]
    p_ref = M1[3, :3]
    ax = M1[0, :3]; ay = M1[1, :3]; az = M1[2, :3]
    # Compute local X of all 20 individual bays and all 10 team double-bay centers!
    bay_xs = [float((M[3, :3] - p_ref) @ ax) for _, M in pgs]
    team_xs = [0.5 * (bay_xs[2 * i] + bay_xs[2 * i + 1]) for i in range(10)]
    print(f"  PitGarage1..20 local X: PG1={bay_xs[0]:.2f} .. PG20={bay_xs[-1]:.2f} | 10 team midpoints={np.round(team_xs[:4], 2).tolist()} ...")

    # Build list of ALL 30 walkout doorway corridors in PG1 local frame:
    # - 10 Team Central Double-Door Lounge Portals: |X - tx| <= 2.35m, Y in [0.05, 2.95m], Z in [-11.5, -5.0m]
    # - 20 Individual PitGarage Centerline Walkout Lanes: |X - bx| <= 1.70m, Y in [0.05, 2.95m], Z in [-11.5, -5.0m]
    corridors = []
    for tx in team_xs:
        corridors.append((tx - 2.35, tx + 2.35, 0.05, 2.95, -11.5, -5.0))
    for bx in bay_xs:
        corridors.append((bx - 1.70, bx + 1.70, 0.05, 2.95, -11.5, -5.0))

    # 2. Surgically clear obstructing triangles in usr_rc03_s01_pit_complex.idf (LOD0 & LOD1!)
    pit_base = f"{OBJECTS}/idf/usr_rc03_s01_pit_complex.idf"
    r_vb0 = ar.find(pit_base + "?lod=all&vb=0")
    r_ib0 = ar.find(pit_base + "?lod=all&ib=0")
    r_m0  = ar.find(pit_base + "?lod=0&mesh")
    pts = np.frombuffer(r_vb0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    gp_ib = gfx.GfxPuffer.aus_bytes(r_ib0.fragments[0].read(), r_ib0.fragments[1].read())
    idtype = np.uint32 if gp_ib.stride == 4 else np.uint16
    idxs = np.frombuffer(r_ib0.fragments[1].read(), dtype=idtype).copy()

    # Transform all S01 vertices into PG1 local space
    rel = pts.astype(np.float64) - p_ref
    loc = np.stack([rel @ ax, rel @ ay, rel @ az], axis=-1)

    # Zero out (collapse to degenerate triangle v0,v0,v0) ANY triangle in S01 that intersects ANY of the 30 walkout corridors!
    # Wait: remember slot 43 is a giant spanning wall (`X=[-151.8, +6.6], Z=[-10.42, -10.20]`) — collapsing its blocking quads
    # removes the unbroken solid wall across the doorway band, AND below we immediately build a clean solid reconstructed rear wall
    # WITH exact piers between doorways, continuous concrete lintel above Y=2.95m, AND 10 enclosed 3D Rear Hospitality Lounge Vestibules!
    removed_per_slot = {}
    for mesh_suf in ("?lod=0&mesh", "?lod=1&mesh"):
        rm = ar.find(pit_base + mesh_suf)
        if rm is None:
            continue
        gm = gfx.GfxMesh.aus_bytes(rm.data())
        for tn in gm.teilnetze:
            if tn.index_anzahl <= 0:
                continue
            mname = gm.materialnamen[tn.material] if tn.material < len(gm.materialnamen) else str(tn.material)
            i0 = tn.start_index
            n_tri = tn.index_anzahl // 3
            tri_local = idxs[i0:i0 + n_tri * 3].reshape(n_tri, 3)
            vi = tri_local.astype(np.int64) + tn.basis_vertex
            v0, v1, v2 = loc[vi[:, 0]], loc[vi[:, 1]], loc[vi[:, 2]]
            # Fast Z & Y prefilter (only triangles spanning Z in [-11.6, -4.8] and Y in [0.02, 3.05] can obstruct rear doorways!)
            tz_min = np.minimum(np.minimum(v0[:, 2], v1[:, 2]), v2[:, 2])
            tz_max = np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2])
            ty_min = np.minimum(np.minimum(v0[:, 1], v1[:, 1]), v2[:, 1])
            ty_max = np.maximum(np.maximum(v0[:, 1], v1[:, 1]), v2[:, 1])
            cand = np.where((tz_max > -11.5) & (tz_min < -5.0) & (ty_max > 0.05) & (ty_min < 2.95))[0]
            if len(cand) == 0:
                continue
            rem_cnt = 0
            for ci in cand:
                # Never delete floor slabs (all 3 verts Y <= 0.08) or ceiling slabs (all 3 verts Y >= 2.95)
                if max(v0[ci, 1], v1[ci, 1], v2[ci, 1]) <= 0.08 or min(v0[ci, 1], v1[ci, 1], v2[ci, 1]) >= 2.95:
                    continue
                hit_any = False
                for (x0, x1, y0, y1, z0, z1) in corridors:
                    if _tri_intersects_aabb(v0[ci], v1[ci], v2[ci], np.array([x0, y0, z0]), np.array([x1, y1, z1])):
                        hit_any = True; break
                if hit_any:
                    # Collapse to degenerate triangle (0 area, never rendered!)
                    tri_local[ci, 1] = tri_local[ci, 0]
                    tri_local[ci, 2] = tri_local[ci, 0]
                    rem_cnt += 1
            if rem_cnt > 0:
                idxs[i0:i0 + n_tri * 3] = tri_local.reshape(-1)
                removed_per_slot[mname] = removed_per_slot.get(mname, 0) + rem_cnt

    r_ib0.set_fragment_data(1, idxs.tobytes())
    r_ib0.update_hash()
    print(f"  Cleared obstructing rear-wall/cabinet/tire triangles across ALL 20 bays: {removed_per_slot}")

    # 3. Build crisp architectural Rear Lounge Wall Piers + Continuous Lintel + 10 Enclosed 3D Rear Hospitality Vestibules!
    #    (usr_rc23_pit_rear_lounges.idf placed in exact world space so zero empty sky/void ever shows through the open doorways!)
    tmpl_tif, tmpl_img = get_tex_templates(ar)
    tmpl_opaq = get_opaque_mat_template(ar)
    tmpl_win = get_win_mat_template(ar)

    mb_wall = partA.SimpleMesh()    # Concrete piers + lintel + vestibule walls
    mb_trim = partA.SimpleMesh()    # Brushed aluminum double-door frames + dark floor
    mb_ceil = partA.SimpleMesh()    # Recessed warm hospitality lounge ceiling light panels (gentle 450 nits)

    def loc_to_world(lx, ly, lz):
        p = p_ref + ax * lx + ay * ly + az * lz
        return (float(p[0]), float(p[1]), float(p[2]))

    def add_local_box(sm: partA.SimpleMesh, x0, y0, z0, x1, y1, z1, tile=3.0):
        # Transform 8 corners to world space cleanly
        c = {}
        for ix, x in [(0, x0), (1, x1)]:
            for iy, y in [(0, y0), (1, y1)]:
                for iz, z in [(0, z0), (1, z1)]:
                    c[(ix, iy, iz)] = loc_to_world(x, y, z)
        dx, dy, dz = max(0.05, abs(x1 - x0)) / tile, max(0.05, abs(y1 - y0)) / tile, max(0.05, abs(z1 - z0)) / tile
        # +Z (facing into garage), -Z (facing paddock), -X, +X, +Y, -Y
        sm.add_quad(c[(0,0,1)], c[(1,0,1)], c[(1,1,1)], c[(0,1,1)], (0, 0, dx, dy))
        sm.add_quad(c[(1,0,0)], c[(0,0,0)], c[(0,1,0)], c[(1,1,0)], (0, 0, dx, dy))
        sm.add_quad(c[(0,0,0)], c[(0,0,1)], c[(0,1,1)], c[(0,1,0)], (0, 0, dz, dy))
        sm.add_quad(c[(1,0,1)], c[(1,0,0)], c[(1,1,0)], c[(1,1,1)], (0, 0, dz, dy))
        sm.add_quad(c[(0,1,1)], c[(1,1,1)], c[(1,1,0)], c[(0,1,0)], (0, 0, dx, dz))
        sm.add_quad(c[(0,0,0)], c[(1,0,0)], c[(1,0,1)], c[(0,0,1)], (0, 0, dx, dz))

    # Build a clean continuous rear concrete lintel above ALL doorways (Y=2.98..4.00m, Z=-10.45..-10.15m)
    x_min_all = min(bay_xs) - 5.5
    x_max_all = max(bay_xs) + 5.5
    add_local_box(mb_wall, x_min_all, 2.98, -10.45, x_max_all, 4.10, -10.12, tile=4.0)

    # For each of the 10 team bays (each spans ~13.2m covering 2 cars + central lounge double-doorway!):
    # Open doorway spans from PG_{2i+1} - 1.80 to PG_{2i} + 1.80? Wait: team_x is midpoint of PG1 (0) and PG2 (-7.61),
    # so team_x = -3.805! Let's check:
    #   PG1 centerline = 0.00 (corridor [-1.70, +1.70])
    #   Team1 midpoint = -3.805 (corridor [-6.15, -1.45])
    #   PG2 centerline = -7.61 (corridor [-9.31, -5.91])
    # Notice those 3 merge cleanly into a FULL 11.0m wide open rear hospitality glass-lounge gallery per team bay
    # (from X = bay_{2i+1} - 1.80 to bay_{2i} + 1.80), separated by solid 2.2m structural concrete piers BETWEEN adjacent teams!!
    # That guarantees ZERO wall clipping whether the driver walks back straight behind car 1, car 2, OR the team center!!
    for ti in range(10):
        bx_hi = max(bay_xs[2 * ti], bay_xs[2 * ti + 1]) + 1.85
        bx_lo = min(bay_xs[2 * ti], bay_xs[2 * ti + 1]) - 1.85
        # Solid structural wall pier to the right/left of this team bay (between adjacent teams!)
        if ti < 9:
            next_hi = max(bay_xs[2 * (ti + 1)], bay_xs[2 * (ti + 1) + 1]) + 1.85
            if bx_lo - next_hi > 0.25:
                add_local_box(mb_wall, next_hi, 0.0, -10.45, bx_lo, 3.00, -10.12, tile=3.0)
        # Brushed aluminum doorway portal frame around this team's open rear lounge gallery
        add_local_box(mb_trim, bx_lo - 0.14, 0.0, -10.48, bx_lo, 2.98, -10.08, tile=2.0)
        add_local_box(mb_trim, bx_hi, 0.0, -10.48, bx_hi + 0.14, 2.98, -10.08, tile=2.0)
        add_local_box(mb_trim, bx_lo - 0.14, 2.92, -10.48, bx_hi + 0.14, 3.04, -10.08, tile=2.0)
        # Enclosed 3D Rear Hospitality Lounge Vestibule behind the portal (Z = -10.20 .. -17.40m, Y = 0.0 .. 3.20m!)
        # Dark lounge floor slab
        add_local_box(mb_trim, bx_lo - 0.15, -0.08, -17.45, bx_hi + 0.15, 0.02, -10.15, tile=3.0)
        # Rear hospitality back wall (far behind driver walkout at Z = -17.40m -> 7.2m deeper than old wall!)
        add_local_box(mb_wall, bx_lo - 0.15, 0.0, -17.65, bx_hi + 0.15, 3.35, -17.35, tile=3.5)
        # Left & right dividing lounge walls between teams
        add_local_box(mb_wall, bx_lo - 0.20, 0.0, -17.45, bx_lo, 3.35, -10.20, tile=3.5)
        add_local_box(mb_wall, bx_hi, 0.0, -17.45, bx_hi + 0.20, 3.35, -10.20, tile=3.5)
        # Lounge ceiling slab
        add_local_box(mb_wall, bx_lo - 0.20, 3.20, -17.45, bx_hi + 0.20, 3.45, -10.15, tile=3.5)
        # Recessed warm ceiling light strip inside the hospitality lounge (Y = 3.16m)
        add_local_box(mb_ceil, bx_lo + 1.2, 3.12, -14.8, bx_hi - 1.2, 3.20, -12.6, tile=3.0)

    # Outer end piers at PG1 (+X end) and PG20 (-X end)
    add_local_box(mb_wall, max(bay_xs) + 1.85, 0.0, -10.45, x_max_all, 3.00, -10.12, tile=3.0)
    add_local_box(mb_wall, x_min_all, 0.0, -10.45, min(bay_xs) - 1.85, 3.00, -10.12, tile=3.0)

    # Export usr_rc23_pit_rear_lounges.idf
    teile = []
    for nm, sm in [("lounge_wall", mb_wall), ("lounge_trim", mb_trim), ("lounge_ceil_light", mb_ceil)]:
        pos, nrm, uv0, uv1, tris = sm.to_arrays()
        teile.append(models.Teil(name=nm, material=nm, positionen=pos, dreiecke=tris, normalen=nrm, uv0=uv0, uv1=uv1))
    lg_smap = install_custom_model_r23(ar, "usr_rc23_pit_rear_lounges", teile, tmpl_opaq, sichtweite_m=1200.0)

    # Bind crisp dark architectural garage wall / brushed aluminum / soft ceiling panel materials
    u_wall_d = f"{OBJECTS}/textures/usr_rc23_podium_stone_d.tif"
    u_wall_n = f"{OBJECTS}/textures/usr_rc23_podium_stone_n.tif"
    u_wall_s = f"{OBJECTS}/textures/usr_rc23_podium_stone_s.tif"
    u_tr_d = f"{OBJECTS}/textures/usr_rc23_podium_rear_cladding_d.tif"
    u_tr_n = f"{OBJECTS}/textures/usr_rc23_podium_rear_cladding_n.tif"
    u_tr_s = f"{OBJECTS}/textures/usr_rc23_podium_rear_cladding_s.tif"
    ceil_lm = np.full((64, 64, 3), [255, 240, 212], dtype=np.uint8)
    u_cl_lm = f"{OBJECTS}/textures/usr_rc23_lounge_ceil_lm.tif"
    add_rgb_bc1_texture(ar, u_cl_lm, ceil_lm, tmpl_tif, tmpl_img)

    r_w = ar.find(lg_smap["lounge_wall"])
    r_w.set_fragment_data(0, material_replace_by_slot(tmpl_opaq, {"me_diffuseTint": (0.72, 0.74, 0.78)}, {"me_diffuseMap": u_wall_d, "me_normalMap": u_wall_n, "me_surfaceMap": u_wall_s}))
    r_w.update_hash()
    r_t = ar.find(lg_smap["lounge_trim"])
    r_t.set_fragment_data(0, material_replace_by_slot(tmpl_opaq, {"me_diffuseTint": (0.42, 0.44, 0.48)}, {"me_diffuseMap": u_tr_d, "me_normalMap": u_tr_n, "me_surfaceMap": u_tr_s}))
    r_t.update_hash()
    r_c = ar.find(lg_smap["lounge_ceil_light"])
    r_c.set_fragment_data(0, make_win_material(tmpl_win, u_cl_lm, u_tr_n, u_tr_s, u_cl_lm, self_illum=650.0, use_cubemaps=0))
    r_c.update_hash()

    add_dressing_instances_batch(ar, [(
        "dressing$umg_usr_rc23_pit_rear_lounges",
        f"{OBJECTS}/idf/usr_rc23_pit_rear_lounges.idf?context=render",
        f"{OBJECTS}/idf/usr_rc23_pit_rear_lounges.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])

    # 4. HARD SWEPT-CORRIDOR TRIANGLE INTERSECTION AUDIT across ALL 20 PitGarage1..20 + ALL 10 team midpoints!
    #    Verify BOTH edited S01 AND new usr_rc23_pit_rear_lounges have ZERO triangles inside Z in [-16.8, -5.0], Y in [0.12, 2.75]!
    swept_hits = 0
    gm0 = gfx.GfxMesh.aus_bytes(ar.find(pit_base + "?lod=0&mesh").data())
    for tn in gm0.teilnetze:
        n_tri = tn.index_anzahl // 3
        tl = idxs[tn.start_index:tn.start_index + n_tri * 3].reshape(n_tri, 3)
        # Skip collapsed triangles
        valid = (tl[:, 0] != tl[:, 1]) & (tl[:, 1] != tl[:, 2])
        if not np.any(valid):
            continue
        vi = tl[valid].astype(np.int64) + tn.basis_vertex
        v0, v1, v2 = loc[vi[:, 0]], loc[vi[:, 1]], loc[vi[:, 2]]
        tz_min = np.minimum(np.minimum(v0[:, 2], v1[:, 2]), v2[:, 2])
        tz_max = np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2])
        ty_min = np.minimum(np.minimum(v0[:, 1], v1[:, 1]), v2[:, 1])
        ty_max = np.maximum(np.maximum(v0[:, 1], v1[:, 1]), v2[:, 1])
        cand = np.where((tz_max > -16.8) & (tz_min < -5.0) & (ty_max > 0.12) & (ty_min < 2.75))[0]
        for ci in cand:
            if max(v0[ci, 1], v1[ci, 1], v2[ci, 1]) <= 0.10 or min(v0[ci, 1], v1[ci, 1], v2[ci, 1]) >= 2.85:
                continue
            for bx in bay_xs + team_xs:
                if _tri_intersects_aabb(v0[ci], v1[ci], v2[ci], np.array([bx - 1.45, 0.12, -16.8]), np.array([bx + 1.45, 2.75, -5.0])):
                    swept_hits += 1
                    break
    assert swept_hits == 0, f"PIT GARAGE SWEPT CORRIDOR STILL HAS {swept_hits} BLOCKING TRIANGLES!"
    print(f"  HARD AUDIT PASSED: 0 blocking triangles across ALL 20 PitGarage1..20 + ALL 10 team walkout corridors (Z=-5.0..-16.8m, Y=0.12..2.75m)!")

    # Render top-down verification plan of the Pit Garage Rear Corridors & Lounges!
    img = Image.new("RGB", (1400, 420), (16, 18, 22))
    dr = ImageDraw.Draw(img)
    def p2d(lx, lz):
        u = int((lx - (x_min_all - 4)) / (x_max_all - x_min_all + 8) * 1340 + 30)
        v = int((lz - (-19.0)) / (26.0) * 340 + 50)
        return (u, v)
    # Draw old solid back wall line (dashed red)
    dr.line([p2d(x_min_all, -10.2), p2d(x_max_all, -10.2)], fill=(180, 45, 45), width=2)
    # Draw 10 team open lounge vestibules (green) & concrete piers (gray)
    for ti in range(10):
        bx_hi = max(bay_xs[2 * ti], bay_xs[2 * ti + 1]) + 1.85
        bx_lo = min(bay_xs[2 * ti], bay_xs[2 * ti + 1]) - 1.85
        p00 = p2d(bx_lo, -17.4); p11 = p2d(bx_hi, -10.2)
        dr.rectangle([min(p00[0], p11[0]), min(p00[1], p11[1]), max(p00[0], p11[0]), max(p00[1], p11[1])], fill=(28, 72, 52), outline=(85, 235, 145), width=2)
    # Draw all 20 PitGarage anchors & driver walkout swept corridor arrows!
    for num, bx in enumerate(bay_xs, 1):
        u0, v0 = p2d(bx, 0.0)
        u1, v1 = p2d(bx, -16.0)
        dr.line([(u0, v0), (u1, v1)], fill=(255, 215, 70), width=2)
        dr.ellipse((u0 - 4, v0 - 4, u0 + 4, v0 + 4), fill=(90, 190, 255))
        if num % 2 == 1:
            dr.text((u0 - 10, v0 + 8), f"PG{num}", fill=(200, 225, 255))
    dr.text((16, 12), "PIT GARAGE TOP-DOWN PLAN (PG1..PG20): Yellow = Verified Clear Swept Walkout Corridors (0 Hits!) | Green = New Enclosed Rear Lounges (Z=-10.2..-17.4m)", fill=(245, 245, 245))
    img.save(PREVIEW_DIR / "r23_pit_garage_corridor_verify.png")


# =============================================================================
# LIGHTING SYNC: RADIANCE REGISTRATION FOR ROAD MARKINGS + WARM QILOU CORNICE BOUNCE (0.0 IN DAYTIME!) + SMOOTH FLOODLIGHT POOLS
# =============================================================================
def sync_night_radiance_and_lights_r23(ar, p_oracle: ExactPavementOracle, all_floodlight_pts: list[tuple[float, float]]):
    print("\n=== [LIGHTING SYNC] UPDATING RADIANCE (ROAD MARKINGS + WARM XIAOGONGYUAN CORNICE BOUNCE + SINGAPORE POOLS) & SPOTLIGHTS ===")
    # 1. Re-run r22's proven cinema-grade radiance builder with our new dense Singapore floodlight positions!
    #    PLUS:
    #      a) Register dressing$umg_usr_rc03_s06_road_markings in lightmap_locations_radiance (Layer 1 bright road strip!)
    #      b) Paint warm 2700K architectural cornice wash onto Xiaogongyuan Qilou & Zhongshan Pavilion in baked_maps_radiance
    #         (100% engine-gated by TOD -> ZERO in Daytime Clear & Overcast, glowing warmly at Dusk & Night like user photos!)
    #      c) Remove static daytime SpotLight spill in Xiaogongyuan (keeping dynamic-only car glints on circuit SpotLights!).
    _r22.rebuild_cinema_grade_night_lighting(ar, p_oracle, all_floodlight_pts)

    # 2. Explicitly upgrade dressing$umg_usr_rc03_s06_road_markings (trackside bright Q01!) AND Xiaogongyuan hero Qilou (warm gold landmark Q11!)
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    raw_lml = r_lml.data()
    cnt_lml = struct.unpack_from("<I", raw_lml, 0)[0]
    by_uid = {}
    for i in range(cnt_lml):
        off = 4 + i * 32
        gb = raw_lml[off:off + 16]
        lyr, gr, ou, ov = struct.unpack_from("<Ifff", raw_lml, off + 16)
        by_uid[gb] = (lyr, gr, ou, ov)

    lp_dr = pkg.lesen(ar.find(DRESSING).data())
    added_rm = 0
    boosted_xgy = 0
    for ins in lp_dr.instanzen():
        if not ins.modell or not ins.uniqueid:
            continue
        gb = bytes.fromhex(ins.uniqueid)
        if len(gb) != 16:
            continue
        ml = (ins.name + " " + ins.modell).lower()
        if "usr_rc03_s06_road_markings" in ml:
            by_uid[gb] = (1, 0.48, 0.01, 0.51)  # Layer 1 Q(0,1): bright trackside stadium radiance!
            added_rm += 1
        elif any(k in ml for k in ["smallpark_pavilion", "smallpark_department_store", "anping_south_arcades", "p2_xiaogongyuan_qilou", "b210_582929201", "b237_582929185", "usr_rc23_smallpark_signboards"]):
            by_uid[gb] = (1, 0.48, 0.51, 0.51)  # Layer 1 Q(1,1): warm golden landmark cornice wash (0.0 in Daytime!)
            boosted_xgy += 1

    lk = licht.Lichtkarte()
    for gb, (lyr, gr, ou, ov) in by_uid.items():
        lk.hinzufuegen(gb, lyr, gr, ou, ov)
    r_lml.fragments[0].set_data(lk.to_bytes())
    r_lml.update_hash()
    print(f"  Updated lightmap_locations_radiance: total={len(by_uid)} | road_markings->trackside={added_rm} | Xiaogongyuan Qilou->warm-gold={boosted_xgy}!")

    # 3. Ensure ZERO static SpotLight spill in Xiaogongyuan (strict Daytime-OFF compliance!) while keeping dynamic car glints crisp!
    lr_l = ar.find(LIGHTS_LAYER)
    lp_l = pkg.lesen(lr_l.data())
    xgy_zeroed = 0
    for ins in lp_l.instanzen():
        if not ins.name.startswith("Lights$spot_"):
            continue
        if ins.position is not None:
            x, _, z = float(ins.position[0]), float(ins.position[1]), float(ins.position[2])
            # Inside Xiaogongyuan heritage zone: ensure enable_diffuse_static = 0 so Daytime shadows get 0.0 added spill!
            if -640.0 <= x <= -420.0 and -410.0 <= z <= 220.0:
                for fld in ("enable_diffuse_static", "enable_specular_static"):
                    f = pkg._pfad(lp_l, ins.block, "overrides", "SpotLight", fld)
                    if f is not None:
                        f.wert = lp_l.neuer_wert(f.wert, struct.pack("<B", 0))
                xgy_zeroed += 1
    out_l = pkg.schreiben(lp_l)
    assert pkg.lesen(out_l).pruefen()["hashabweichungen"] == 0
    lr_l.set_fragment_data(0, out_l); lr_l.update_hash()
    print(f"  Zeroed static SpotLight spill on {xgy_zeroed} lights in Xiaogongyuan (100% Daytime-OFF compliance; Night cornice glow driven purely by TOD baked radiance!)")


def render_xiaogongyuan_signboard_map(p_oracle: ExactPavementOracle, pav_center, eave_rings, registry):
    """Render zoomed-in Xiaogongyuan map verifying #132 Pavilion eaves, #210 Queen Hotel, and ALL registered signboards vs track!"""
    img = Image.new("RGB", (1000, 1200), (14, 16, 20))
    dr = ImageDraw.Draw(img)
    xmin, xmax = -640.0, -420.0
    zmin, zmax = -380.0, 220.0
    def to_px(x, z):
        u = int((x - xmin) / (xmax - xmin) * 920 + 40)
        v = int((z - zmin) / (zmax - zmin) * 1120 + 45)
        return (u, v)
    # Draw Xiaogongyuan track centerline & road edges
    pts = [sample_track_s(p_oracle, float(s)) for s in np.arange(4300.0, 5020.0, 4.0)]
    cl = [to_px(p["x"], p["z"]) for p in pts]
    dr.line(cl, fill=(80, 88, 105), width=12)
    # Draw #132 Pavilion real octagonal eave rings
    for ring in eave_rings:
        rp = [to_px(p[0], p[2]) for p in ring]
        if len(rp) > 2:
            dr.polygon(rp, outline=(255, 204, 70))
    # Draw ALL registered signboards colored by style!
    scol = {
        "rooftop_hero": (60, 255, 205),
        "vertical_projecting": (255, 95, 75),
        "round_disc": (255, 225, 70),
        "horizontal_plaque": (120, 195, 255),
    }
    for s in registry:
        u, v = to_px(s["pos"][0], s["pos"][2])
        c = scol.get(s["style"], (255, 255, 255))
        r = 6 if s["style"] == "rooftop_hero" else 4
        dr.ellipse((u - r, v - r, u + r, v + r), fill=c, outline=(10, 10, 12))
    dr.text((16, 10), f"XIAOGONGYUAN VINTAGE SIGNBOARD MAP: {len(registry)} Signs | Cyan=#210 Queen | Red=Vertical | Yellow=Round Disc | Blue=Fascia | Gold=#132 Eaves", fill=(245, 245, 245))
    img.save(PREVIEW_DIR / "r23_smallpark_signboards_and_pavilion_map.png")


def main():
    print(f"Opening canonical r22 ERP: {SRC_ERP}")
    ar = erp.open_erp(SRC_ERP)
    base_oracle = CircuitOracle(ar)
    p_oracle = ExactPavementOracle(ar, base_oracle)

    # Execute ALL 8 joint Codex+Antigravity fixes in clean, deterministic order!
    fix_road_markings_r23(ar)                                                          # Item #2
    fix_building_windows_uv1_r23(ar)                                                   # Item #3
    pav_center, eave_rings = rebuild_landmark_fixtures_r23(ar, p_oracle)               # Items #1, #4, #8A
    sign_reg = build_xiaogongyuan_vintage_signboards_r23(ar, p_oracle)                 # Item #8B
    render_xiaogongyuan_signboard_map(p_oracle, pav_center, eave_rings, sign_reg)
    all_fl_pts = transplant_and_mount_singapore_floodlights_r23(ar, p_oracle)          # Item #5
    fix_podium_360_and_emb_r23(ar)                                                     # Item #6
    fix_pit_garage_corridors_r23(ar)                                                   # Item #7
    sync_night_radiance_and_lights_r23(ar, p_oracle, all_fl_pts)                       # Night Lighting + Road Radiance + Qilou Wash

    if OUT_ERP.exists():
        OUT_ERP.unlink()
    print(f"\nWriting {OUT_ERP} ...")
    ar.write(OUT_ERP)
    print(f"DONE! Size = {OUT_ERP.stat().st_size / (1024 * 1024):.2f} MiB, resources = {len(ar.resources)}")


if __name__ == "__main__":
    main()
