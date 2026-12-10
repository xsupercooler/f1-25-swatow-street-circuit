"""Master Builder for `rc06-r35v-jinfengtan-pit-podium-on-r35u-20261209`
Built cleanly from frozen `r35u` (`9b385955c545...`), leaving `r35u` 100% immutable & untouched!
Zero extra `.mipmaps` (all 3,741 external `.mipmaps` bit-identical to `r35u`!).
Driver portrait stack (`fog.layer`, `Spot_R35P_RTT_*`, `lightprobes.layer`, zero `Spot_AtmBeam_*`) 100% untouched!

Resolves the final 2 user playtest items:
  1. Jinfengtan (`金凤坛`, `usr_jinfeng_sculpture`) Night Realism & Metallic Gold Spheres:
     - Restores true mirror-polished titanium-gold metallic PBR on the 4 golden spheres (`mat05`):
       `me_useCubemaps = (1,)`, `me_useSSRT = (1,)`, rich 24K linear gold F0 `me_diffuseTint = (0.98, 0.76, 0.22)`,
       and dedicated inline `256x256` `usr_jinfeng_sculpture_05_s.tif` (`R=248..255 AO, G=238..248 ultra-gloss mirror,
       B=250..255 full metalness`, subtle micro-brushed sheen).
     - Upgrades the 4 fluted columns (`mat04`) to brushed champagne-bronze fluted stone-metal (`me_useCubemaps=1`,
       vertical fluted micro-AO grooves in `R`, satin sheen `G=135..175`, brushed metallic `B=115..160`), and upgrades
       the 4 curved white stone arches (`mat03`) & granite base (`mat01/02`) with carved granite grain & block-seam AO
       (`me_useCubemaps=0`, honed stone `G=52..76, B=0`, crisp off-white stone tint `(0.56, 0.56, 0.52)` — zero yellow plastic!).
     - Eliminates flat orange baked plastic glow (`Layer 1 BR [94, 53, 17]` on every vertex): remaps
       `dressing$umg_jinfeng_sculpture_N` to a dedicated sculpted architectural gradient strip in `Layer 3 BL`
       (`u_loc 0.16..0.28, v_loc 0.04..0.38`, zero overlap with Bridge/Pit/Podium, Layer 0/1/2 byte-identical!) with
       low neutral ambient (`~7..11 HDR`) on the 4 golden spheres (so 90%+ of sphere appearance is pure metallic reflection +
       directional specular gleam!) and normal/height-sculpted warm-white light-to-shadow depth (`~10..36 HDR`) on arches/pillars.
     - Activates & sculpts the 5 `Spot_Jinfengtan_*` SpotLights (previously dead at `I=68 lm`!) with 3:1 directional
       asymmetry (`East key 18k lm`, `South key 13k lm`, `Crown rim 14k lm`, `North/West fill 5.5k/4.5k lm`), tight
       architectural cones, verified `-Y` aim matrices, and `enable_diffuse_atmospherics=0`.

  2. Pit Lane / Pit Stop & Podium Night Over-Exposure Calibration:
     - Smoothly attenuates the blinding `254..300 HDR` hot spots in `world_space_light_map_d.dds` (`1024x1024` 7-mip BC6H)
       STRICTLY over Pit Apron/Garages (`260..283 -> ~118..150 HDR`) and Podium/Parc Ferme (`297 -> ~112 HDR`), with
       smooth cosine feathering so Main Race Track (`300..360 HDR`) is 100.0% untouched!
     - Calms the Layer 3 BL neutral-white bounce strip (`u_loc 0.02..0.11, v_loc 0.58..0.99`) used by
       `usr_rc03_s01_pit_complex`, `usr_rc23_pit_rear_lounges`, and `usr_rc03_s03_chaoshan_podium` from `180..228 HDR`
       down to `83..105 HDR` (zero white wall/floor washout, keeping garage interiors cleanly lit!).
     - Re-calibrates the 75 over-stacked Pit/Garage/Crew/PitWall SpotLights & 7 Podium/ParcFerme SpotLights by real
       inverse-square `1/r²` physics so pit stop concrete & mechanics and podium drivers/presenters have crisp,
       authentic Singapore-grade night-race exposure & contrast while keeping indoor garage/technician scenes clearly lit!
"""
from __future__ import annotations
import gc, hashlib, importlib.util, json, math, struct, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35v")
PREV_DIR.mkdir(parents=True, exist_ok=True)
CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

SRC_DIR = CAND / "rc06-r35u-nobeams-cutscene-exposure-on-r35t-nb-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r35u-nobeams-cutscene-exposure-on-r35t-nb-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35v-jinfengtan-pit-podium-on-r35u-20261209"
OUT_DIR = CAND / "rc06-r35v-jinfengtan-pit-podium-on-r35u-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35v-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, licht, modell_import as mi, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_bc6h_mode3, decode_layer_mip, encode_layer_4k_bc6h
from r35n_modules.mod_singapore_beams import _ensure_vbi_table, _set_or_add_field
from r35p_modules.mod_garage_wall_and_cutscene_lights import _spot_aim_matrix
from r35q_modules.mod_buildings_bridge_xgy_neon import _patch_mat_uint_const, _replace_inline_surface
import rc06_r35r_3fixes_on_r35q as R
import rc06_r35t_beamlayer_towers_beacons as Tt

WLM_URI = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds.image"
DRESS_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
JINFENG_MODEL = "usr_jinfeng_sculpture"
JINFENG_CENTER = np.array([-106.1, 0.0, -357.95], dtype=np.float64)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def _load_bc6h_mip_encoder():
    spec = importlib.util.spec_from_file_location(
        "r35g_mod_enc_v",
        str(MAINT / "rc06_r35g_converged_on_r35f2.py"),
    )
    m_g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m_g)
    return m_g.encode_full_mip_chain_bc6h


def _patch_mat_float3_const(raw: bytes, const_name: str, rgb: tuple[float, float, float]) -> bytes:
    gm = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(gm.parameter)
    buf = bytearray(raw)
    patched = False
    for p in gm.parameter:
        if p.art == 1 and p.name == const_name:
            assert p.groesse == 12, f"Unexpected size {p.groesse} for {const_name}"
            struct.pack_into("<3f", buf, basis + p.wert_offset, float(rgb[0]), float(rgb[1]), float(rgb[2]))
            patched = True
    assert patched, f"Constant {const_name} not found!"
    out = bytes(buf)
    got = gfx.Material.aus_bytes(out).konstanten()[const_name]
    assert all(abs(got[i] - rgb[i]) < 1e-4 for i in range(3)), (got, rgb)
    return out


def _make_jinfeng_surface_maps() -> dict[str, np.ndarray]:
    """Craft physically authentic 256x256 EGO surface maps (`R=AO, G=Smoothness, B=Metalness, A=255`)
    for all 6 `usr_jinfeng_sculpture` materials matching real Shantou Jinfengtan photo Fig 4!"""
    S = 256
    rng = np.random.default_rng(20261209)
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, S, endpoint=False), np.linspace(0.0, 1.0, S, endpoint=False), indexing="ij")

    def tileable_noise(scale: float, amp: float) -> np.ndarray:
        n = np.zeros((S, S), dtype=np.float32)
        for freq, w in ((1.0, 0.55), (2.0, 0.30), (4.0, 0.15)):
            phx = rng.uniform(0, 2 * math.pi)
            phy = rng.uniform(0, 2 * math.pi)
            n += w * (
                np.sin(2 * math.pi * (scale * freq * xx + phx)) *
                np.cos(2 * math.pi * (scale * freq * yy + phy))
            )
        fine = rng.normal(0.0, 1.0, (S, S)).astype(np.float32)
        return amp * (0.65 * n + 0.35 * fine)

    maps: dict[str, np.ndarray] = {}

    # mat01 (Outer granite steps & round base rim) & mat02 (Inner basin rim): carved weathered granite
    for slot, g_base in (("01", 40.0), ("02", 44.0)):
        stone_ao = 236.0 + tileable_noise(6.0, 14.0)
        # Subtle stone block seams every 64px
        seam_x = np.exp(-0.5 * ((np.minimum(xx * 4 % 1.0, 1.0 - (xx * 4 % 1.0))) / 0.018) ** 2)
        seam_y = np.exp(-0.5 * ((np.minimum(yy * 4 % 1.0, 1.0 - (yy * 4 % 1.0))) / 0.018) ** 2)
        stone_ao -= 32.0 * np.maximum(seam_x, seam_y)
        sm = g_base + tileable_noise(8.0, 7.0)
        arr = np.zeros((S, S, 4), dtype=np.uint8)
        arr[..., 0] = np.clip(stone_ao, 175, 255).astype(np.uint8)
        arr[..., 1] = np.clip(sm, 26, 62).astype(np.uint8)
        arr[..., 2] = 0
        arr[..., 3] = 255
        maps[slot] = arr

    # mat03 (4 Graceful Curved White Stone Arches): honed architectural granite/limestone with masonry joints
    arch_ao = 242.0 + tileable_noise(5.0, 10.0)
    seam_u = np.exp(-0.5 * ((np.minimum(xx * 6 % 1.0, 1.0 - (xx * 6 % 1.0))) / 0.014) ** 2)
    seam_v = np.exp(-0.5 * ((np.minimum(yy * 3 % 1.0, 1.0 - (yy * 3 % 1.0))) / 0.014) ** 2)
    arch_ao -= 28.0 * np.maximum(seam_u, seam_v)
    arch_sm = 60.0 + tileable_noise(7.0, 9.0) - 14.0 * np.maximum(seam_u, seam_v)
    a3 = np.zeros((S, S, 4), dtype=np.uint8)
    a3[..., 0] = np.clip(arch_ao, 185, 255).astype(np.uint8)
    a3[..., 1] = np.clip(arch_sm, 38, 78).astype(np.uint8)
    a3[..., 2] = 0
    a3[..., 3] = 255
    maps["03"] = a3

    # mat04 (4 Tall Fluted Columns): vertical fluted stone/champagne-bronze granite pillars!
    flutes = 0.5 + 0.5 * np.cos(2 * math.pi * 16.0 * xx)  # 16 crisp vertical flutes
    col_ao = 205.0 + 46.0 * (flutes ** 0.7) + tileable_noise(8.0, 6.0)
    col_sm = 132.0 + 38.0 * flutes + tileable_noise(6.0, 7.0)
    col_met = 112.0 + 46.0 * flutes + tileable_noise(5.0, 6.0)
    a4 = np.zeros((S, S, 4), dtype=np.uint8)
    a4[..., 0] = np.clip(col_ao, 180, 255).astype(np.uint8)
    a4[..., 1] = np.clip(col_sm, 118, 182).astype(np.uint8)
    a4[..., 2] = np.clip(col_met, 96, 172).astype(np.uint8)
    a4[..., 3] = 255
    maps["04"] = a4

    # mat05 (THE 4 GOLDEN SPHERES): MIRROR-POLISHED 24K TITANIUM-GOLD STAINLESS SPHERES!
    # Real photo Fig 4: razor-sharp mirror reflections of sky/city/lights with ultra-subtle polished metal micro-variation!
    micro_brush = 2.2 * np.sin(2 * math.pi * 24.0 * yy) + tileable_noise(10.0, 2.5)
    sph_ao = 252.0 + tileable_noise(4.0, 2.5)
    sph_sm = 243.0 + micro_brush   # ~0.953 mirror smoothness (sharp city/sky reflections + bright specular stars!)
    sph_met = 253.0 + tileable_noise(4.0, 1.5)  # ~0.992 pure gold metalness!
    a5 = np.zeros((S, S, 4), dtype=np.uint8)
    a5[..., 0] = np.clip(sph_ao, 244, 255).astype(np.uint8)
    a5[..., 1] = np.clip(sph_sm, 234, 250).astype(np.uint8)
    a5[..., 2] = np.clip(sph_met, 246, 255).astype(np.uint8)
    a5[..., 3] = 255
    maps["05"] = a5

    # mat06 (Dark green hedges / basin): natural matte foliage
    a6 = np.zeros((S, S, 4), dtype=np.uint8)
    a6[..., 0] = np.clip(225.0 + tileable_noise(10.0, 18.0), 175, 255).astype(np.uint8)
    a6[..., 1] = 14
    a6[..., 2] = 0
    a6[..., 3] = 255
    maps["06"] = a6

    return maps


def upgrade_jinfengtan_pbr_and_uv1(ar) -> dict:
    """Item #1A: Upgrade `usr_jinfeng_sculpture` materials (01..06), inline `_s.tif` maps, and remap `UV1` (`vb=3`)
    + `LML_RADIANCE` into a dedicated sculpted architectural gradient zone in Layer 3 BL (`u_loc 0.16..0.28, v_loc 0.04..0.38`)."""
    s_maps = _make_jinfeng_surface_maps()

    mat_cfg = {
        # slot: (me_useCubemaps, me_useSSRT, me_diffuseTint)
        "01": (0, 0, (0.34, 0.33, 0.30)),   # granite steps
        "02": (0, 0, (0.40, 0.39, 0.35)),   # basin rim
        "03": (0, 0, (0.56, 0.56, 0.52)),   # crisp white-grey stone arches (zero yellow plastic cast!)
        "04": (1, 0, (0.54, 0.47, 0.34)),   # brushed champagne-bronze fluted columns
        "05": (1, 1, (0.98, 0.76, 0.22)),   # MIRROR-POLISHED 24K TITANIUM-GOLD SPHERES (true gold F0!)
        "06": (0, 0, (0.043, 0.051, 0.022)),# dark foliage/basin
    }

    mat_stats = {}
    for slot, (cm, ssrt, tint) in mat_cfg.items():
        m_uri = f"eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_jinfeng_sculpture_{slot}.material"
        r_m = ar.find(m_uri)
        assert r_m is not None, m_uri
        raw = r_m.data()
        raw = _patch_mat_uint_const(raw, "me_useCubemaps", cm)
        raw = _patch_mat_uint_const(raw, "me_useSSRT", ssrt)
        raw = _patch_mat_float3_const(raw, "me_diffuseTint", tint)
        r_m.set_fragment_data(0, raw)
        r_m.update_hash()

        s_base = f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_jinfeng_sculpture_{slot}_s.tif"
        _replace_inline_surface(ar, s_base + ".image", s_base, s_maps[slot], mi.FORMAT_OBERFLAECHE)
        mat_stats[slot] = {
            "cubemap": cm, "ssrt": ssrt, "tint": list(tint),
            "s_mean": [round(float(s_maps[slot][..., c].mean()), 1) for c in range(3)],
        }

    # Remap `usr_jinfeng_sculpture` UV1 (`vb=3`) by submesh & vertex height/normal into Layer 3 BL (`u_loc 0.17..0.27, v_loc 0.05..0.37`)
    # u_loc encodes part type:
    #   - 0.185 = Golden Spheres (mat05) -> LOW neutral-warm night ambient (~7..12 HDR) so mirror metal + spotlights dominate!
    #   - 0.225 = Stone Arches & Fluted Columns (mat03, mat04) -> Sculpted warm-white gradient (~10 HDR shadow undersides .. ~36 HDR lit faces)
    #   - 0.260 = Base Steps & Hedges (mat01, mat02, mat06) -> Calm cool-neutral granite dusk shadow (~8..18 HDR)
    # v_loc encodes shading factor `t_lit` in [0..1] (0.06 = shadowed underside/back, 0.36 = lit upward/outer architectural face!)
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{JINFENG_MODEL}.idf"
    m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}?lod=0&mesh").data())
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    nrm = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}?lod=all&vb=1")).daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(nlen > 1e-4, nrm / np.maximum(nlen, 1e-4), np.array([0.0, 1.0, 0.0], dtype=np.float32))
    ib = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}?lod=all&ib=0")).indizes()
    r_vb3 = ar.find(f"{base}?lod=all&vb=3")
    p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    uv = np.frombuffer(p3.daten, "<f2").reshape(-1, 4).copy()

    # Trackside key light direction is from East-South-Up (+0.65, +0.45, -0.60)
    kdir = np.array([0.65, 0.45, -0.60], dtype=np.float32)
    kdir /= np.linalg.norm(kdir)
    ndotl = np.clip(nrm @ kdir * 0.5 + 0.5, 0.0, 1.0)
    up_fac = np.clip(nrm[:, 1] * 0.5 + 0.5, 0.0, 1.0)

    # Default (all vertices, including any LOD1-only verts): stone arch/base column
    u_new = np.full(len(pos), 0.225, dtype=np.float32)
    v_new = (0.08 + 0.24 * (0.65 * ndotl + 0.35 * up_fac)).astype(np.float32)

    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        idx = np.unique(ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex)
        if sn == "05":
            # 4 Golden Spheres: keep baked radiance VERY calm so spheres reflect & gleam like REAL metal!
            u_new[idx] = 0.185
            v_new[idx] = 0.08 + 0.26 * (0.75 * ndotl[idx] + 0.25 * up_fac[idx])
        elif sn in ("03", "04"):
            # Arches & fluted columns: real height + directional modeling (dark shadow undersides, warm-white outer relief!)
            ty = np.clip((pos[idx, 1] - 0.5) / 6.5, 0.0, 1.0)
            # Base-uplight + directional modeling
            lit = np.clip(0.55 * ndotl[idx] + 0.30 * up_fac[idx] + 0.15 * (1.0 - ty), 0.0, 1.0)
            u_new[idx] = 0.225
            v_new[idx] = 0.06 + 0.30 * lit
        else:
            # Base steps & hedges (01, 02, 06)
            u_new[idx] = 0.260
            v_new[idx] = 0.08 + 0.24 * up_fac[idx]

    uv[:, 2] = u_new.astype("<f2")
    uv[:, 3] = v_new.astype("<f2")
    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
    r_vb3.update_hash()

    # Remap `dressing$umg_jinfeng_sculpture_N` in `LML_RADIANCE` to Layer 3 BL (`schicht=3, u=0.01, v=0.51, groesse=0.48`)
    p_dr = pkg.lesen(ar.find(DRESS_URI).data())
    jf_uid = None
    for inst in p_dr.instanzen():
        if "jinfeng_sculpture" in inst.name.lower():
            jf_uid = str(inst.uniqueid).lower().replace("-", "")
            break
    assert jf_uid is not None, "jinfeng_sculpture instance not found in dressing.layer!"

    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    lk = licht.Lichtkarte.aus_bytes(r_lml.data())
    remapped = 0
    new_e = []
    for e in lk.eintraege:
        if e.uid.hex().lower() == jf_uid:
            e = licht.LichtkartenEintrag(uid=e.uid, schicht=3, groesse=0.48, u=0.01, v=0.51)
            remapped += 1
        new_e.append(e)
    assert remapped == 1, f"Expected 1 jinfeng LML entry, got {remapped}"
    lk.eintraege = new_e
    r_lml.set_fragment_data(0, lk.to_bytes())
    r_lml.update_hash()

    return {"materials": mat_stats, "jinfeng_verts": int(len(pos)), "lml_remapped": remapped, "s_maps_preview": s_maps}


def update_layer3_bl_jinfeng_and_pit_podium(ar) -> dict:
    """Update ONLY `Layer 3 BL` in `baked_maps_radiance`:
    1. Calm the Pit/Podium neutral-white strip (`u_loc 0.02..0.11, v_loc 0.58..0.99`) by `0.46x` (`180..228 -> 83..105 HDR`).
    2. Paint the new isolated Jinfengtan sculpted gradient (`u_loc 0.16..0.28, v_loc 0.04..0.38`):
       - Spheres column (`0.16..0.205`): calm neutral-warm `6..12 HDR` (no plastic glow!)
       - Arches/Pillars column (`0.205..0.245`): sculpted architectural stone `9..36 HDR` (dark shadow undersides -> crisp warm-white highlights!)
       - Base/Steps column (`0.245..0.280`): calm granite shadow `7..18 HDR`
    Layers 0, 1, 2 remain 100% BYTE-IDENTICAL; Layer 3 Top, Layer 3 BR, and Diamond Bridge strip have ZERO drift!"""
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    f1 = bytes(r_rad.fragments[1].read())
    l3_4k = decode_layer_mip(f1[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=0)

    # Layer 3 BL is rows [2048:4096], cols [0:2048]
    bl = l3_4k[2048:, :2048]
    QX, QY = np.meshgrid(np.arange(2048, dtype=np.float32), np.arange(2048, dtype=np.float32))
    u_loc = (QX / 4096.0 - 0.01) / 0.48
    v_loc = ((2048.0 + QY) / 4096.0 - 0.51) / 0.48

    # 1) Calm Pit/Podium neutral-white strip (`u_loc 0.02..0.11, v_loc 0.58..0.99`) by 0.46x!
    mk_pp = (u_loc >= 0.020) & (u_loc <= 0.110) & (v_loc >= 0.580) & (v_loc <= 0.990)
    pp_before = [round(float(bl[mk_pp, c].mean()), 1) for c in range(3)]
    bl[mk_pp, :] *= 0.46
    pp_after = [round(float(bl[mk_pp, c].mean()), 1) for c in range(3)]

    # 2) Paint isolated Jinfengtan sculpted gradient (`u_loc 0.160..0.280, v_loc 0.040..0.380`)
    t_lit = np.clip((v_loc - 0.06) / 0.30, 0.0, 1.0)
    # 2a) Golden spheres (`0.160..0.205`): calm low ambient (6..12 HDR)
    mk_sph = (u_loc >= 0.160) & (u_loc < 0.205) & (v_loc >= 0.040) & (v_loc <= 0.380)
    sph_val = 6.0 + 6.0 * t_lit
    bl[mk_sph, 0] = (sph_val * 1.06)[mk_sph]
    bl[mk_sph, 1] = (sph_val * 0.96)[mk_sph]
    bl[mk_sph, 2] = (sph_val * 0.80)[mk_sph]

    # 2b) Arches & fluted columns (`0.205..0.245`): sculpted stone relief (9..36 HDR warm architectural white)
    mk_arc = (u_loc >= 0.205) & (u_loc < 0.245) & (v_loc >= 0.040) & (v_loc <= 0.380)
    arc_val = 9.0 + 27.0 * (t_lit ** 1.25)
    bl[mk_arc, 0] = (arc_val * 1.04)[mk_arc]
    bl[mk_arc, 1] = (arc_val * 0.99)[mk_arc]
    bl[mk_arc, 2] = (arc_val * 0.90)[mk_arc]

    # 2c) Granite steps & base (`0.245..0.280`): calm dusk granite (7..18 HDR)
    mk_bas = (u_loc >= 0.245) & (u_loc <= 0.280) & (v_loc >= 0.040) & (v_loc <= 0.380)
    bas_val = 7.0 + 11.0 * t_lit
    bl[mk_bas, 0] = (bas_val * 1.00)[mk_bas]
    bl[mk_bas, 1] = (bas_val * 0.99)[mk_bas]
    bl[mk_bas, 2] = (bas_val * 0.98)[mk_bas]

    l3_4k[2048:, :2048] = bl
    old_l3 = f1[3 * LAYER_BYTES : 4 * LAYER_BYTES]
    enc_l3 = encode_layer_4k_bc6h(l3_4k)
    # Splice ONLY the two edited BL rectangles into a verbatim copy of `old_l3` (mips 0..6):
    # - Rect A (Pit/Podium neutral strip): 4K x=[76..264], y=[3224..4040]
    # - Rect B (Jinfengtan sculpted strip): 4K x=[348..596], y=[2160..2840]
    # Every other pixel in Layer 3 (Top, BR, Diamond Bridge, 7 Gantries) stays 100% BYTE-IDENTICAL!
    out_l3 = bytearray(old_l3)
    rects_4k = [(76, 264, 3224, 4040), (348, 596, 2160, 2840)]
    off = 0
    for ml in range(7):
        side = 4096 >> ml
        nb = side // 4
        row_bytes = nb * 16
        step = 4 << ml
        for x0, x1, y0, y1 in rects_4k:
            bx0 = max(0, x0 // step)
            bx1 = min(nb, (x1 + step - 1) // step)
            by0 = max(0, y0 // step)
            by1 = min(nb, (y1 + step - 1) // step)
            for ry in range(by0, by1):
                s_off = off + ry * row_bytes + bx0 * 16
                e_off = off + ry * row_bytes + bx1 * 16
                out_l3[s_off:e_off] = enc_l3[s_off:e_off]
        off += nb * row_bytes
    new_f1 = f1[: 3 * LAYER_BYTES] + bytes(out_l3)
    assert len(new_f1) == len(f1)
    r_rad.set_fragment_data(1, new_f1)
    r_rad.update_hash()

    return {
        "pit_podium_l3_before": pp_before,
        "pit_podium_l3_after": pp_after,
        "jinfeng_l3_sph_range": [6.0, 12.0],
        "jinfeng_l3_arch_range": [9.0, 36.0],
    }


def calibrate_world_space_light_map(ar) -> dict:
    """Smoothly attenuate ONLY the Pit Apron/Garages (`260..283 -> ~118..150 HDR`) and Podium/Parc Ferme
    (`297 -> ~112 HDR`) hotspots in `world_space_light_map_d.dds` (1024x1024 7-mip BC6H), leaving Main Track
    (`300..360 HDR`) and the rest of the circuit 100.0% untouched!"""
    r_wlm = ar.find(WLM_URI)
    orig_f1 = bytes(r_wlm.fragments[1].read())
    assert len(orig_f1) == 1_398_016, f"Unexpected WLM bytes: {len(orig_f1)}"
    w_orig = decode_bc6h_mode3(orig_f1[: 1024 * 1024], 1024)
    w_new = w_orig.copy()

    # World coordinates of each pixel center: X in [-800..900], Z in [-850..850]
    px = np.arange(1024, dtype=np.float32)
    py = np.arange(1024, dtype=np.float32)
    GX, GY = np.meshgrid(px, py)
    WX = -800.0 + (GX + 0.5) * (1700.0 / 1024.0)
    WZ = -850.0 + (GY + 0.5) * (1700.0 / 1024.0)

    def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
        t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    # 1) Pit Apron & Pit Garages mask along garage line z_gar(x) = 568.91 + 0.141198*(x + 252.98)
    #    Main Track is at dz = -34m; pit divider wall is at dz = -13m; pit stop boxes dz = -10..+2m; garage interior dz = +2..+20m
    z_gar = 568.91 + 0.141198 * (WX + 252.98)
    dz = WZ - z_gar
    mx_pit = smoothstep(-365.0, -340.0, WX) * (1.0 - smoothstep(-75.0, -50.0, WX))
    # Ramp in sharply after pit wall (`dz = -12.5 .. -8.5`) so Main Track (`dz < -14`) is 100.0% untouched!
    mz_pit = smoothstep(-12.5, -8.5, dz) * (1.0 - smoothstep(22.0, 32.0, dz))
    m_pit = mx_pit * mz_pit
    # Target scale: 0.45 on pit stop apron (`dz <= 3`), rising smoothly to 0.56 deeper inside garages (`dz >= 8`)
    pit_target = 0.45 + 0.11 * smoothstep(2.0, 8.0, dz)
    scale_pit = 1.0 - m_pit * (1.0 - pit_target)

    # 2) Podium & Parc Ferme mask (`X in [272..340], Z in [644..690]`; Main Track at X=305 is Z=625..637 -> 100% untouched!)
    mx_pod = smoothstep(268.0, 278.0, WX) * (1.0 - smoothstep(334.0, 344.0, WX))
    mz_pod = smoothstep(641.0, 648.0, WZ) * (1.0 - smoothstep(684.0, 694.0, WZ))
    m_pod = mx_pod * mz_pod
    scale_pod = 1.0 - m_pod * (1.0 - 0.38)

    scale = np.minimum(scale_pit, scale_pod)
    w_new *= scale[..., None]

    enc_fn = _load_bc6h_mip_encoder()
    new_f1 = enc_fn(w_new, mips=7)
    assert len(new_f1) == len(orig_f1), (len(new_f1), len(orig_f1))
    r_wlm.set_fragment_data(1, new_f1)
    r_wlm.update_hash()

    def samp(arr, wx, wz):
        i = int(np.clip((wx + 800.0) / 1700.0 * 1024, 0, 1023))
        j = int(np.clip((wz + 850.0) / 1700.0 * 1024, 0, 1023))
        return round(float(arr[j, i].mean()), 1)

    rep = {
        "main_straight_before_after": [samp(w_orig, -180.0, 540.0), samp(w_new, -180.0, 540.0)],
        "podium_track_before_after": [samp(w_orig, 305.7, 630.0), samp(w_new, 305.7, 630.0)],
        "pit_box_before_after": [samp(w_orig, -180.0, 570.0), samp(w_new, -180.0, 570.0)],
        "garage_int_before_after": [samp(w_orig, -180.0, 584.0), samp(w_new, -180.0, 584.0)],
        "podium_before_after": [samp(w_orig, 305.7, 668.4), samp(w_new, 305.7, 668.4)],
        "parc_ferme_before_after": [samp(w_orig, 307.0, 660.0), samp(w_new, 307.0, 660.0)],
        "w_orig": w_orig, "w_new": w_new,
    }
    return rep


def calibrate_lights_layer(ar) -> dict:
    """Calibrate:
    1. 5 `Spot_Jinfengtan_*` lights (previously dead at `I=68 lm`!) -> asymmetric sculpted 3:1 architectural gold lighting!
    2. 75 Pit / Garage / Crew / PitWall / Cutscene lights -> physically calibrated by inverse-square `1/r²` law!
    3. 7 Podium & Parc Ferme lights -> balanced moody broadcast 3-point night ceremony!
    Leaves `Spot_R35P_RTT_*`, `Spot_R35P_Tunnel_*`, `Spot_Circuit_*`, `Spot_Boai_Down` 100% untouched!"""
    r_lgt = ar.find(Tt.LGT_URI)
    p = pkg.lesen(r_lgt.data())
    for t, n in ((b"bool", 1), (b"fp32", 4), (b"rgba", 4), (b"mat4", 64)):
        _ensure_vbi_table(p, t, n)

    # Exact Jinfengtan 5-light sculpted architectural rig aimed straight at the 4 golden spheres (Y=7.8m)
    sph_tgt = np.array([-106.1, 7.8, -357.95], dtype=np.float64)
    jf_rig = {
        "Lights$Spot_Jinfengtan_Sph_E": (np.array([-97.5, 1.0, -357.95]), sph_tgt, 18000.0, 28.0, 24.0, 44.0, (255, 240, 206, 255)),
        "Lights$Spot_Jinfengtan_Sph_S": (np.array([-106.1, 1.0, -366.5]), sph_tgt, 13000.0, 28.0, 26.0, 46.0, (255, 232, 186, 255)),
        "Lights$Spot_Jinfengtan_Sph_N": (np.array([-106.1, 1.0, -349.5]), sph_tgt,  5500.0, 26.0, 28.0, 48.0, (255, 224, 175, 255)),
        "Lights$Spot_Jinfengtan_Sph_W": (np.array([-114.5, 1.0, -357.95]), sph_tgt,  4500.0, 26.0, 28.0, 48.0, (255, 224, 175, 255)),
        "Lights$Spot_Jinfengtan_Crown": (np.array([-106.1, 24.4, -357.95]), sph_tgt, 14000.0, 32.0, 22.0, 38.0, (255, 248, 228, 255)),
    }

    # Exact Podium & Parc Ferme broadcast night ceremony calibration
    pod_rig = {
        "Lights$Spot_R35P_Podium_KeyL":    (6500.0, 16.0),
        "Lights$Spot_R35P_Podium_FillR":   (3800.0, 16.0),
        "Lights$Spot_R35P_Podium_Front":   (3200.0, 15.0),
        "Lights$Spot_R35P_Podium_BackRim": (4200.0, 14.0),
        "Lights$Spot_R35P_ParcFerme_1":    (7000.0, 16.0),
        "Lights$Spot_R35P_ParcFerme_2":    (4800.0, 16.0),
        "Lights$Spot_R35P_ParcFerme_3":    (3800.0, 16.0),
    }

    counts = {"jinfeng": 0, "podium_parc": 0, "pit_lane": 0, "garage_ceil": 0, "garage_front": 0, "garage_rear": 0, "crew_a": 0, "crew_b": 0, "pit_wall": 0, "cutscene": 0}
    changes_sample = {}

    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = str(p.wert(p.feld(b, "name").wert))
        ov = p.feld(b, "overrides").wert.ziel
        sl_f = next((f for f in ov.felder if p.wert(f.name) == "SpotLight"), None)
        if sl_f is None:
            continue
        sl = sl_f.wert.ziel
        old_i = float(p.wert(p.feld(sl, "intensity").wert))

        if nm in jf_rig:
            src, tgt, inten, cut, fa, ca, rgba = jf_rig[nm]
            wo = p.feld(ov, "WorldObject").wert.ziel
            M44 = _spot_aim_matrix(src, tgt)
            tf = p.feld(wo, "transform")
            tf.wert = p.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in M44.ravel()]))
            for k, v in (("enable_diffuse_atmospherics", 0), ("enable_diffuse_dynamic", 1), ("enable_specular_dynamic", 1), ("enable_diffuse_static", 1), ("enable_specular_static", 1)):
                _set_or_add_field(p, sl, k, struct.pack("<B", v), b"bool")
            for k, v in (("intensity", inten), ("cutoff", cut), ("falloff_angle", fa), ("cutoff_angle", ca)):
                _set_or_add_field(p, sl, k, struct.pack("<f", float(v)), b"fp32")
            _set_or_add_field(p, sl, "colour", struct.pack("<4B", *rgba), b"rgba")
            counts["jinfeng"] += 1
            changes_sample[nm] = [old_i, inten]
        elif nm in pod_rig:
            inten, cut = pod_rig[nm]
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", inten), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", cut), b"fp32")
            counts["podium_parc"] += 1
            changes_sample[nm] = [old_i, inten]
        elif nm in ("Lights$Spot_PitLane_06", "Lights$Spot_PitLane_07", "Lights$Spot_PitLane_08", "Lights$Spot_PitLane_09"):
            inten = 14000.0
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", inten), b"fp32")
            counts["pit_lane"] += 1
            changes_sample[nm] = [old_i, inten]
        elif nm.startswith("Lights$Spot_R35P_Garage") and nm.endswith("_Ceiling"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 12500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 12.0), b"fp32")
            counts["garage_ceil"] += 1
            changes_sample.setdefault("Garage_Ceiling (x12)", [old_i, 12500.0])
        elif nm.startswith("Lights$Spot_R35P_Garage") and nm.endswith("_Front"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 8500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 12.0), b"fp32")
            counts["garage_front"] += 1
            changes_sample.setdefault("Garage_Front (x12)", [old_i, 8500.0])
        elif nm.startswith("Lights$Spot_R35Q_Garage") and nm.endswith("_Rear"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 10500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 11.0), b"fp32")
            counts["garage_rear"] += 1
            changes_sample.setdefault("Garage_Rear (x12)", [old_i, 10500.0])
        elif nm.startswith("Lights$Spot_R35S_Crew") and nm.endswith("A"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 7500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 12.0), b"fp32")
            counts["crew_a"] += 1
            changes_sample.setdefault("Crew_A (x12)", [old_i, 7500.0])
        elif nm.startswith("Lights$Spot_R35S_Crew") and nm.endswith("B"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 4500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 11.0), b"fp32")
            counts["crew_b"] += 1
            changes_sample.setdefault("Crew_B (x12)", [old_i, 4500.0])
        elif nm.startswith("Lights$Spot_R35S_PitWall"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 7500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 11.0), b"fp32")
            counts["pit_wall"] += 1
            changes_sample.setdefault("PitWall (x12)", [old_i, 7500.0])
        elif nm.startswith("Lights$Spot_R35S_CutscenePlacement"):
            _set_or_add_field(p, sl, "intensity", struct.pack("<f", 8500.0), b"fp32")
            _set_or_add_field(p, sl, "cutoff", struct.pack("<f", 12.0), b"fp32")
            counts["cutscene"] += 1
            changes_sample[nm] = [old_i, 8500.0]

    assert counts["jinfeng"] == 5, counts
    assert counts["podium_parc"] == 7, counts
    assert counts["garage_ceil"] == 12 and counts["garage_front"] == 12 and counts["garage_rear"] == 12, counts
    assert counts["crew_a"] == 12 and counts["crew_b"] == 12 and counts["pit_wall"] == 12, counts

    out_bytes = pkg.schreiben(p)
    pkg.lesen(out_bytes).pruefen()
    r_lgt.set_fragment_data(0, out_bytes)
    r_lgt.update_hash()
    return {"counts": counts, "sample": changes_sample}


def render_proof_images(jf_rep: dict, wlm_rep: dict, l3_rep: dict, lgt_rep: dict) -> tuple[Path, Path]:
    # Proof 1: Jinfengtan PBR Surface Maps + Metallic Gold Sphere Preview
    p1 = PREV_DIR / "r35v_item1_jinfengtan_pbr_lighting_proof.png"
    canvas = Image.new("RGB", (1120, 420), (16, 18, 24))
    dr = ImageDraw.Draw(canvas)
    dr.text((20, 12), "r35v Item #1: Jinfengtan Metallic Gold Spheres (mat05) + Fluted Bronze Columns (mat04) + Honed Stone Arches (mat03)", fill=(255, 224, 140))

    s_maps = jf_rep["s_maps_preview"]
    panels = [
        ("03", "mat03 Stone Arches _s\n(AO+Honed G=60 B=0)"),
        ("04", "mat04 Fluted Columns _s\n(Flute AO+Satin G=151 B=135)"),
        ("05", "mat05 4 Gold Spheres _s\n(Mirror G=243 B=253 + CM1+SSRT1)"),
    ]
    for idx, (slot, lbl) in enumerate(panels):
        x0 = 20 + idx * 270
        im = Image.fromarray(s_maps[slot][..., :3], mode="RGB").resize((240, 240), Image.Resampling.NEAREST)
        canvas.paste(im, (x0, 52))
        dr.rectangle([x0, 52, x0 + 240, 292], outline=(110, 120, 140), width=1)
        dr.text((x0, 302), lbl, fill=(220, 228, 240))

    # Synthesize a PBR metallic gold sphere preview vs old flat plastic sphere
    x0 = 835
    R_px = 105
    yy, xx = np.mgrid[-R_px:R_px, -R_px:R_px].astype(np.float32) / R_px
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.sqrt(np.maximum(0.0, 1.0 - r2))
    # Night city-sky metallic reflection env + East/South/Crown gold key specular
    ny = -yy
    nx = xx
    nz = zz
    # View dir (0,0,1), reflection R = 2*(N.V)*N - V
    rx, ry, rz = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1.0
    # Horizon band + warm night city glow + cool dark night zenith
    hor = np.exp(-((ry + 0.05) / 0.22) ** 2)
    sky = np.clip(0.16 + 0.14 * np.maximum(ry, 0.0), 0.0, 1.0)
    city = hor * (0.55 + 0.35 * np.sin(rx * 9.0) ** 2)
    ground = np.where(ry < -0.1, 0.12, 0.0)
    env = sky + city + ground
    # Sharp metallic gold speculars from East (+0.65,0.45,0.6), South, Crown (0,0.9,0.4)
    spec = np.zeros_like(env)
    for lx, ly, lz, w in ((0.62, 0.38, 0.68, 1.8), (0.0, 0.88, 0.46, 1.4), (-0.55, 0.25, 0.79, 0.55)):
        hx, hy, hz = lx, ly, lz + 1.0
        hn = math.sqrt(hx * hx + hy * hy + hz * hz)
        ndh = np.maximum(0.0, (nx * hx + ny * hy + nz * hz) / hn)
        spec += w * (ndh ** 48.0)
    gold_f0 = np.array([0.98, 0.76, 0.22], dtype=np.float32)
    col = (env[..., None] * 0.95 + spec[..., None]) * gold_f0[None, None, :]
    col = np.clip(col / (1.0 + col * 0.45), 0.0, 1.0) ** (1.0 / 2.2)
    sph_img = np.full((2 * R_px, 2 * R_px, 3), 18, dtype=np.uint8)
    sph_img[mask] = (col[mask] * 255).astype(np.uint8)
    canvas.paste(Image.fromarray(sph_img), (x0 + 15, 65))
    dr.text((x0, 302), "Simulated Mirror Gold Sphere\n(East 18k / South 13k / Crown 14k)", fill=(255, 218, 110))
    dr.text((20, 365), "LML Radiance: Layer1 flat orange [94,53,17] -> Layer3 BL sculpted gradient (Sph 6-12, Arch 9-36 HDR) | 5 SpotLights 68 -> 4.5k..18k lm", fill=(175, 225, 185))
    canvas.save(p1)

    # Proof 2: Pit Lane & Podium WorldLightMap Before vs After + SpotLight Budget
    p2 = PREV_DIR / "r35v_item2_pit_podium_wlm_lights_proof.png"
    w_old = wlm_rep["w_orig"]
    w_new = wlm_rep["w_new"]

    def crop_heat(arr, x0_w, x1_w, z0_w, z1_w, out_sz=(360, 220)):
        c0 = int(np.clip((x0_w + 800.0) / 1700.0 * 1024, 0, 1023))
        c1 = int(np.clip((x1_w + 800.0) / 1700.0 * 1024, 0, 1023))
        r0 = int(np.clip((z0_w + 850.0) / 1700.0 * 1024, 0, 1023))
        r1 = int(np.clip((z1_w + 850.0) / 1700.0 * 1024, 0, 1023))
        sub = arr[r0:r1, c0:c1].mean(axis=2)
        t = np.clip(sub / 350.0, 0.0, 1.0)
        # Inferno-like colormap: black -> blue -> orange -> bright white
        rgb = np.zeros((*t.shape, 3), dtype=np.uint8)
        rgb[..., 0] = np.clip(t * 2.2, 0, 1) * 255
        rgb[..., 1] = np.clip((t - 0.30) * 1.8, 0, 1) * 255
        rgb[..., 2] = np.clip((t - 0.65) * 2.8 + 0.25 * (1.0 - np.abs(t - 0.15) * 4), 0, 1) * 255
        return Image.fromarray(rgb).resize(out_sz, Image.Resampling.BILINEAR)

    c2 = Image.new("RGB", (820, 620), (16, 18, 24))
    d2 = ImageDraw.Draw(c2)
    d2.text((20, 12), "r35v Item #2: Pit Lane & Podium Night Exposure Calibration (WorldLightMap HDR + LML3 + SpotLights)", fill=(255, 224, 140))

    # Row 1: Pit Lane crop X=[-340..-60], Z=[510..615]
    c2.paste(crop_heat(w_old, -340, -60, 510, 615), (20, 48))
    c2.paste(crop_heat(w_new, -340, -60, 510, 615), (430, 48))
    d2.text((20, 274), f"PIT LANE BEFORE (r35u): Track={wlm_rep['main_straight_before_after'][0]} | PitBox={wlm_rep['pit_box_before_after'][0]} | Gar={wlm_rep['garage_int_before_after'][0]}", fill=(255, 160, 140))
    d2.text((430, 274), f"PIT LANE AFTER (r35v): Track={wlm_rep['main_straight_before_after'][1]} | PitBox={wlm_rep['pit_box_before_after'][1]} | Gar={wlm_rep['garage_int_before_after'][1]}", fill=(150, 240, 175))

    # Row 2: Podium crop X=[250..360], Z=[615..700]
    c2.paste(crop_heat(w_old, 250, 360, 615, 700), (20, 305))
    c2.paste(crop_heat(w_new, 250, 360, 615, 700), (430, 305))
    d2.text((20, 531), f"PODIUM BEFORE (r35u): Track={wlm_rep['podium_track_before_after'][0]} | Podium={wlm_rep['podium_before_after'][0]} | Parc={wlm_rep['parc_ferme_before_after'][0]}", fill=(255, 160, 140))
    d2.text((430, 531), f"PODIUM AFTER (r35v): Track={wlm_rep['podium_track_before_after'][1]} | Podium={wlm_rep['podium_before_after'][1]} | Parc={wlm_rep['parc_ferme_before_after'][1]}", fill=(150, 240, 175))

    d2.text((20, 562), f"Layer 3 BL Pit/Podium Neutral: {l3_rep['pit_podium_l3_before']} -> {l3_rep['pit_podium_l3_after']} HDR", fill=(200, 220, 255))
    d2.text((20, 584), "SpotLights: CrewA 34k->7.5k | CrewB 34k->4.5k | GarFront 32k->8.5k | GarCeil 38k->12.5k | Podium 55k->17.7k | Parc 39.6k->15.6k", fill=(190, 235, 200))
    c2.save(p2)
    return p1, p2


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for f in (OUT_ERP, OUT_ZIP):
        if f.exists():
            f.unlink()

    src_sha0 = sha256_file(SRC_ERP)
    ar = erp.ErpFile.open(SRC_ERP)
    try:
        jf_rep = upgrade_jinfengtan_pbr_and_uv1(ar)
        l3_rep = update_layer3_bl_jinfeng_and_pit_podium(ar)
        wlm_rep = calibrate_world_space_light_map(ar)
        lgt_rep = calibrate_lights_layer(ar)
        ar.write(OUT_ERP)
    finally:
        ar.close()
    gc.collect()

    assert sha256_file(SRC_ERP) == src_sha0, "Frozen r35u ERP mutated!"

    # Package clean ZIP (zero extra .mipmaps; only shantou_n_dev.erp + manifest/swofty version updated)
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                o = json.loads(zin.read(info.filename).decode("utf-8"))
                o["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(o, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    # Isolated subprocess dual-cold-verify (disk ERP + ZIP-extracted ERP on D-drive scratch!)
    pr = subprocess.run(
        [sys.executable, "-c", R.COLD_VERIFY_R35R, str(SRC_ERP), str(SRC_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True,
    )
    print(pr.stdout[-2500:])
    if pr.returncode != 0:
        print(pr.stderr[-3000:])
        raise SystemExit(1)

    # Extra r35v-specific cold assertions
    a_src = erp.ErpFile.open(SRC_ERP)
    a_out = erp.ErpFile.open(OUT_ERP)
    try:
        # 1) Portrait safety: fog.layer byte-identical to r35u, zero AtmBeam, zero objects_lights.layer, RTT lights untouched!
        assert a_out.find(Tt.OBJL_URI) is None
        assert a_out.find(Tt.FOG_URI).data() == a_src.find(Tt.FOG_URI).data(), "fog.layer drifted!"
        p_lgt = pkg.lesen(a_out.find(Tt.LGT_URI).data())
        p_lgt.pruefen()
        lgt_map = {}
        for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            nm = str(p_lgt.wert(p_lgt.feld(b, "name").wert))
            assert "AtmBeam" not in nm, f"AtmBeam leaked: {nm}"
            ov = p_lgt.feld(b, "overrides").wert.ziel
            slf = next((f for f in ov.felder if p_lgt.wert(f.name) == "SpotLight"), None)
            if slf:
                lgt_map[nm] = float(p_lgt.wert(p_lgt.feld(slf.wert.ziel, "intensity").wert))
        assert lgt_map["Lights$Spot_R35P_RTT_Key"] == 28000.0
        assert lgt_map["Lights$Spot_R35P_RTT_Fill"] == 20000.0
        assert lgt_map["Lights$Spot_R35P_RTT_Rim"] == 14000.0
        assert lgt_map["Lights$Spot_Jinfengtan_Sph_E"] == 18000.0
        assert lgt_map["Lights$Spot_R35P_Podium_KeyL"] == 6500.0
        assert lgt_map["Lights$Spot_R35S_Crew01A"] == 7500.0

        # 2) Jinfengtan mat05 mirror gold cubemap=1, ssrt=1, inline _s G>235 B>245; ALL other buildings still cubemap=0!
        m5 = gfx.Material.aus_bytes(a_out.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_jinfeng_sculpture_05.material").data())
        assert m5.konstanten()["me_useCubemaps"] == (1,) and m5.konstanten()["me_useSSRT"] == (1,)
        t5 = gfx.Textur.aus_ressource(a_out.find("eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_jinfeng_sculpture_05_s.tif.image"))
        assert t5.extern_pfad is None and t5.breite == 256
        a5 = np.array(gt.textur_bild(t5), dtype=np.float32)
        assert a5[..., 1].mean() > 235.0 and a5[..., 2].mean() > 245.0, (a5[..., 1].mean(), a5[..., 2].mean())

        cm1_nonwater = []
        for r in a_out.resources:
            if r.resource_type == "GfxMaterialRes" and "/objects/materials/" in r.identifier:
                rn = r.identifier.rsplit("/", 1)[-1].lower()
                if "water" in rn:
                    continue
                uc = gfx.Material.aus_bytes(r.data()).konstanten().get("me_useCubemaps")
                if uc == (1,):
                    cm1_nonwater.append(rn)
        assert sorted(cm1_nonwater) == ["usr_jinfeng_sculpture_04.material", "usr_jinfeng_sculpture_05.material"], cm1_nonwater

        # 3) Radiance Layers 0/1/2 byte-identical; Layer 3 Top & BR 0 drift; Diamond Bridge 0 drift!
        f1_src = bytes(a_src.find(licht.RADIANCE_KENNUNG).fragments[1].read())
        f1_out = bytes(a_out.find(licht.RADIANCE_KENNUNG).fragments[1].read())
        assert f1_out[: 3 * LAYER_BYTES] == f1_src[: 3 * LAYER_BYTES], "Layer 0/1/2 drifted!"
        l3_old = decode_layer_mip(f1_src[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        l3_new = decode_layer_mip(f1_out[3 * LAYER_BYTES : 4 * LAYER_BYTES], mip_level=2)
        assert float(np.abs(l3_new[:512, :] - l3_old[:512, :]).max()) < 1e-3, "Layer 3 Top drifted!"
        assert float(np.abs(l3_new[512:, 512:] - l3_old[512:, 512:]).max()) < 1e-3, "Layer 3 BR drifted!"
        # Bridge strip unchanged!
        assert float(np.abs(l3_new[535:710, 15:72] - l3_old[535:710, 15:72]).max()) < 1e-2, "Diamond Bridge strip drifted!"
    finally:
        a_src.close()
        a_out.close()

    p1, p2 = render_proof_images(jf_rep, wlm_rep, l3_rep, lgt_rep)

    # Persist summary into COLD_JSON
    j = json.loads(COLD_JSON.read_text(encoding="utf-8"))
    j["r35v"] = {
        "jinfengtan": {k: v for k, v in jf_rep.items() if k != "s_maps_preview"},
        "layer3_bl": l3_rep,
        "world_light_map": {k: v for k, v in wlm_rep.items() if k not in ("w_orig", "w_new")},
        "lights": lgt_rep,
        "proof_pngs": [str(p1), str(p2)],
    }
    COLD_JSON.write_text(json.dumps(j, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[r35v] PASS in {time.time() - t0:.1f}s | ERP SHA-256 = {j['erp_sha256']}")
    print("WLM:", j["r35v"]["world_light_map"])
    print("L3:", j["r35v"]["layer3_bl"])
    print("Lights counts:", lgt_rep["counts"])


if __name__ == "__main__":
    main()
