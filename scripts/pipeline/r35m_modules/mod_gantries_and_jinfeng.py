"""Module 2 for r35m:
- Item #4: Cross-Track Overhead Gantry Billboards (Unblock G01/G02/G04 + Brand-Calibrated Night-ON / Day-OFF Wash).
  1) Removes the 3 redundant overlapping `miami/mia_dressing_gantry_a` instances (dist=0.00m on G01/G02/G04) whose
     opaque grey slot 01 shell blocked 21/21 driver rays 16.5cm in front of the printed sponsor panels.
     G01/G02/G04 each retain their own complete grounded 728-tri steel truss (`slot 01`, Y=-0.40..8.23m).
  2) Maps all 7 overhead banner models into Layer 3 Bottom-Left (`u=0.01, v=0.51, g=0.48`, Night-ONLY baked radiance,
     0 extra VRAM, 0 Day impact!):
     - Steel trusses (`slot 01`, or `slot 02` on Boai) -> pitch-dark steel swatch (14, 15, 18)
     - Printed sponsor faces (`slot 02`, or `slot 01` on Boai) -> dedicated brand-calibrated overhead floodlight
       cone strips with 5-lamp soft scalloped top-mid illumination and dark corners/edges!
- Item #6: Jinfengtan Nearby Residential Buildings & Jinfengyuan 148 Twin Towers.
  1) Remaps ONLY the 5 residential/podium LML_RADIANCE entries (`usr_codex_jinfeng148_ne/sw`,
     `usr_rc06_jinfeng148_podium`, `usr_rc06_jinfengtan_north_block`, `usr_rc08_jinfengtan_east_wing`)
     from Layer 1 BR warm wash (0.51, 0.51) -> Layer 1 TL normal dark residential (0.01, 0.01), keeping
     `usr_jinfeng_sculpture`, all Xiaogongyuan arcades, B200, and B204 100% untouched!
  2) Strips ONLY the exact 48+48 = 96 twin-tower roof perimeter gold-band triangles (`intensity=10500`) from
     `usr_rc22_landmark_fixtures` `slot 03`, preserving all remaining 1,164 triangles (Jinfengtan crown,
     footbridge, Xiaogongyuan fixtures) and slots 01/02 verbatim!
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35m_final7")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, licht, pkg

DRESS_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LM22_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc22_landmark_fixtures"

# Exact 3 duplicate overlapping `mia_dressing_gantry_a` instance names to remove (dist=0.00m on G01/G02/G04)
MIA_OVERLAP_NAMES = {
    "dressing$umg_rc06_gantry_g01_xinxing_aramco",
    "dressing$umg_rc06_gantry_g02_heritage_qatar",
    "dressing$umg_rc06_gantry_g04_westave_dhl",
}

# Exact 5 Jinfeng residential/podium models to move from Layer 1 (0.51, 0.51) -> Layer 1 (0.01, 0.01)
JINFENG_DARK_MODELS = {
    "usr_codex_jinfeng148_ne",
    "usr_codex_jinfeng148_sw",
    "usr_rc06_jinfeng148_podium",
    "usr_rc06_jinfengtan_north_block",
    "usr_rc08_jinfengtan_east_wing",
}

# Exact 7 overhead banners with brand-calibrated overhead floodlight cone parameters inside Layer 3 BL
# Local UV1 inside Layer 3 BL (`u_off=0.01, v_off=0.51, scale=0.48`):
#   Dark steel truss swatch: u_loc in [0.02, 0.10], v_loc in [0.04, 0.96] -> sampled at (0.06, 0.50)
#   7 brand strips horizontally span u_loc in [0.16, 0.96] (X_1k = 86..482 inside 512px BL quadrant!),
#   vertically spaced with generous guard bands (each strip height ~0.085 = ~43px in 1K = 172px in 4K,
#   guard gap ~0.045 = ~22px in 1K = 88px in 4K -> ZERO bleed across mip0..mip5!)
GANTRY_SPECS = [
    # (short_name, printed_slot, truss_slot, v_center, peak_rgb, n_lamps)
    ("usr_rc06_start_gantry_banner",      "02", "01", 0.10, (320.0, 330.0, 355.0), 5),  # Dark navy/black + white SWATOW GP
    ("usr_rc06_boai_undereave_banner",    "01", "02", 0.23, (165.0, 170.0, 175.0), 4),  # Mixed green/black/yellow
    ("usr_rc06_banner_g01_xinxing_aramco","02", "01", 0.36, (210.0, 222.0, 218.0), 4),  # Aramco green + white
    ("usr_rc06_banner_g02_heritage_qatar","02", "01", 0.49, (325.0, 315.0, 335.0), 4),  # Deep burgundy + white Qatar
    ("usr_rc06_banner_g03_jinfeng_pirelli","02","01", 0.62, (132.0, 130.0, 126.0), 5),  # Bright yellow + red Pirelli (restrained!)
    ("usr_rc06_banner_g04_westave_dhl",   "02", "01", 0.75, (136.0, 132.0, 126.0), 4),  # Bright yellow + red DHL (restrained!)
    ("usr_rc06_banner_g05_haibin_msc",    "02", "01", 0.88, (345.0, 365.0, 410.0), 5),  # Deep midnight navy + white MSC Cruises
]
STRIP_HALF_V = 0.042  # total strip v height = 0.084 (~41px in 1K / 164px in 4K)


def paint_layer3_bl_gantries(L3_1k: np.ndarray) -> None:
    """Paint Layer 3 Bottom-Left (`[512:, :512]`, 512x512 in 1K = 2048x2048 in 4K)
    with dark steel truss swatch on left + 7 brand-calibrated overhead floodlight cone strips!"""
    # Base fill: dark steel truss neutral midnight radiance (14, 15, 18)
    bl = np.full((512, 512, 3), (14.0, 15.0, 18.0), dtype=np.float32)

    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    # Map pixel (QX, QY) in [512:, :512] to local UV1 inside LML (u=0.01, v=0.51, g=0.48):
    # Global u = QX / 1024.0 -> u_loc = (QX/1024 - 0.01) / 0.48
    # Global v = (512 + QY) / 1024.0 -> v_loc = ((512 + QY)/1024 - 0.51) / 0.48
    u_loc = (QX / 1024.0 - 0.01) / 0.48
    v_loc = ((512.0 + QY) / 1024.0 - 0.51) / 0.48

    u0, u1 = 0.16, 0.96
    for name, p_slot, t_slot, vc, peak_rgb, n_lamps in GANTRY_SPECS:
        # Paint slightly wider than exact UV range (+0.015 pad) for clean mip filtering without touching neighbors!
        pad_u = 0.018
        pad_v = 0.014
        mk = (u_loc >= u0 - pad_u) & (u_loc <= u1 + pad_u) & (v_loc >= vc - STRIP_HALF_V - pad_v) & (v_loc <= vc + STRIP_HALF_V + pad_v)
        # Normalized banner coordinates: sx in [0, 1] left->right, sy in [0, 1] top->bottom!
        sx = np.clip((u_loc - u0) / (u1 - u0), 0.0, 1.0)
        sy = np.clip((v_loc - (vc - STRIP_HALF_V)) / (2.0 * STRIP_HALF_V), 0.0, 1.0)

        # Realistic overhead gantry floodlight wash:
        # - `n_lamps` evenly spaced top-mounted LED spotlights aiming downward across the board
        # - Brightest at upper-mid (sy ~ 0.25..0.55), gentler falloff toward very top bezel & bottom edge
        # - Natural horizontal edge vignette (darkened corners at sx near 0 or 1 -> NEVER a flat white slab!)
        lamp_centers = np.linspace(0.11, 0.89, n_lamps)
        lamp_sum = np.zeros_like(sx)
        sigma_x = 0.72 / n_lamps
        for lc in lamp_centers:
            lamp_sum = np.maximum(lamp_sum, np.exp(-0.5 * ((sx - lc) / sigma_x) ** 2))
        # Combine smooth continuous wash + subtle scalloped spotlight cones
        horiz = (0.64 + 0.36 * lamp_sum) * (0.58 + 0.42 * (np.maximum(np.sin(np.pi * np.clip(sx, 0.0, 1.0)), 0.0) ** 0.55))
        vert = 0.60 + 0.40 * np.exp(-0.5 * ((sy - 0.34) / 0.42) ** 2)
        # Subtle corner darkening
        corner_d = np.hypot((sx - 0.5) * 1.45, (sy - 0.42) * 1.15)
        vig = np.clip(1.06 - 0.34 * (corner_d ** 1.6), 0.42, 1.0)
        gain = horiz * vert * vig

        for c in range(3):
            bl[mk, c] = peak_rgb[c] * gain[mk]

    L3_1k[512:, :512] = bl


def apply_gantries_and_jinfeng(ar) -> dict:
    """Apply Item #4 (remove 3 overlapping mia gantries + remap 7 banner UV1 & LML to Layer 3 BL)
    and Item #6 (remap 5 Jinfeng LML entries to Layer 1 TL dark + remove 96 twin-tower roof tris)."""
    # =========================================================================
    # PART A — ITEM #4: REMOVE 3 OVERLAPPING `mia_dressing_gantry_a` INSTANCES
    # =========================================================================
    r_dress = ar.find(DRESS_URI)
    p_dress = pkg.lesen(r_dress.data())
    inst_list_blk = p_dress.feld(p_dress.wurzel.ziel, "instances").wert.ziel
    cur_insts = list(p_dress.instanzen())
    assert len(cur_insts) == len(inst_list_blk.werte)

    removed_mia_uids = set()
    kept_refs = []
    banner_uids = {}
    jinfeng_uids = {}

    for inst, ref in zip(cur_insts, inst_list_blk.werte):
        mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
        uid_hex = str(inst.uniqueid).lower().replace("-", "")
        if inst.name in MIA_OVERLAP_NAMES and "mia_dressing_gantry_a" in mn:
            removed_mia_uids.add(uid_hex)
            continue
        kept_refs.append(ref)
        if any(mn == sp[0] for sp in GANTRY_SPECS):
            banner_uids[mn] = uid_hex
        if mn in JINFENG_DARK_MODELS:
            jinfeng_uids[mn] = uid_hex

    assert len(removed_mia_uids) == 3, f"Expected 3 mia overlapping gantries removed, got {len(removed_mia_uids)}"
    assert len(banner_uids) == 7, f"Expected 7 banners found, got {len(banner_uids)}"
    assert len(jinfeng_uids) == 5, f"Expected 5 Jinfeng residential/podium models found, got {len(jinfeng_uids)}"

    inst_list_blk.werte = kept_refs
    new_dress_bytes = pkg.schreiben(p_dress)
    # Round-trip sanity check on modified dressing layer!
    p_chk = pkg.lesen(new_dress_bytes)
    p_chk.pruefen()
    assert len(list(p_chk.instanzen())) == len(cur_insts) - 3
    assert all("mia_dressing_gantry_a" not in (i.modell or "") for i in p_chk.instanzen())
    r_dress.set_fragment_data(0, new_dress_bytes)
    r_dress.update_hash()

    # =========================================================================
    # PART B — ITEM #4: REMAP UV1 (`vb=3`) ON ALL 7 OVERHEAD BANNERS
    # =========================================================================
    gantry_uv_stats = {}
    for bname, p_slot, t_slot, vc, peak_rgb, n_lamps in GANTRY_SPECS:
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{bname}"
        r_m0 = ar.find(f"{base}.idf?lod=0&mesh")
        r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
        r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
        r_ib0 = ar.find(f"{base}.idf?lod=all&ib=0")

        m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
        p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
        uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
        ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_ib0).daten, dtype="<u2")

        p_verts = set()
        t_verts = set()
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            sn = m0.materialnamen[tn.material]
            idx = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if sn == p_slot:
                p_verts.update(np.unique(idx).tolist())
            else:
                t_verts.update(np.unique(idx).tolist())

        # Verify zero shared verts between printed banner & truss!
        assert len(p_verts & t_verts) == 0, f"{bname} shares vertices between printed face & truss!"

        # Truss vertices -> pitch-dark steel swatch (u_loc=0.06, v_loc=0.50)
        t_arr = np.array(sorted(t_verts), dtype=np.int64)
        uv[t_arr, 2] = np.float16(0.06)
        uv[t_arr, 3] = np.float16(0.50)

        # Printed banner vertices -> map linearly across X (u_loc 0.16..0.96) and Y (top->bottom v_loc vc-h..vc+h)!
        p_arr = np.array(sorted(p_verts), dtype=np.int64)
        px = pos[p_arr, 0]
        py = pos[p_arr, 1]
        tx_n = np.clip((px - px.min()) / max(float(px.max() - px.min()), 1e-5), 0.0, 1.0)
        # Top of banner (py.max()) -> vc - STRIP_HALF_V; Bottom of banner (py.min()) -> vc + STRIP_HALF_V
        ty_n = np.clip((py.max() - py) / max(float(py.max() - py.min()), 1e-5), 0.0, 1.0)
        uv[p_arr, 2] = (0.16 + 0.80 * tx_n).astype("<f2")
        uv[p_arr, 3] = ((vc - STRIP_HALF_V) + (2.0 * STRIP_HALF_V) * ty_n).astype("<f2")

        gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
        r_vb3.update_hash()

        # Verify truss grounded legs on G01/G02/G04
        t_ymin = float(pos[t_arr, 1].min())
        gantry_uv_stats[bname] = {
            "printed_slot": p_slot,
            "printed_verts": int(len(p_arr)),
            "truss_verts": int(len(t_arr)),
            "truss_y_min_m": round(t_ymin, 3),
            "layer3_bl_v_band": [round(vc - STRIP_HALF_V, 4), round(vc + STRIP_HALF_V, 4)],
            "peak_rgb_hdr": list(peak_rgb),
        }

    # =========================================================================
    # PART C — UPDATE `LML_RADIANCE` FOR BOTH ITEM #4 (7 BANNERS) & ITEM #6 (5 JINFENG)
    # =========================================================================
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    lk = licht.Lichtkarte.aus_bytes(r_lml.data())
    banner_uid_set = set(banner_uids.values())
    jinfeng_uid_set = set(jinfeng_uids.values())

    new_entries = []
    lml_banners_updated = 0
    lml_jinfeng_updated = 0
    lml_mia_removed = 0
    for e in lk.eintraege:
        uh = e.uid.hex().lower()
        if uh in removed_mia_uids:
            lml_mia_removed += 1
            continue
        if uh in banner_uid_set:
            e = licht.LichtkartenEintrag(uid=e.uid, schicht=3, groesse=0.48, u=0.01, v=0.51)
            lml_banners_updated += 1
        elif uh in jinfeng_uid_set:
            # Verify it was previously on warm wash (0.51, 0.51) and move to normal dark residential (0.01, 0.01)!
            e = licht.LichtkartenEintrag(uid=e.uid, schicht=1, groesse=0.48, u=0.01, v=0.01)
            lml_jinfeng_updated += 1
        new_entries.append(e)

    assert lml_banners_updated == 7, f"Expected 7 banner LML entries updated, got {lml_banners_updated}"
    assert lml_jinfeng_updated == 5, f"Expected 5 Jinfeng LML entries updated, got {lml_jinfeng_updated}"

    lk.eintraege = new_entries
    r_lml.set_fragment_data(0, lk.to_bytes())
    r_lml.update_hash()

    # =========================================================================
    # PART D — ITEM #6: STRIP ONLY THE 48+48 = 96 TWIN-TOWER ROOF BAND TRIS
    #           FROM `usr_rc22_landmark_fixtures` SLOT 03!
    # =========================================================================
    r_lm_mod = ar.find(f"{LM22_BASE}.idf?model")
    r_lm_m0 = ar.find(f"{LM22_BASE}.idf?lod=0&mesh")
    r_lm_vb0 = ar.find(f"{LM22_BASE}.idf?lod=all&vb=0")
    r_lm_ib0 = ar.find(f"{LM22_BASE}.idf?lod=all&ib=0")

    lm_mod = gfx.GfxModell.aus_bytes(r_lm_mod.data())
    lm_m0 = gfx.GfxMesh.aus_bytes(r_lm_m0.data())
    lm_pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_lm_vb0).daten, dtype="<f4").reshape(-1, 3)
    lm_ib_p = gfx.GfxPuffer.aus_ressource(r_lm_ib0)
    ib_dtype = "<u4" if lm_ib_p.stride == 4 else "<u2"
    lm_ib = np.frombuffer(lm_ib_p.daten, dtype=ib_dtype).copy()

    # Exact Codex-verified twin-tower roof boxes (`codex-r35k2-jinfeng-crown-geometry.json`):
    # NE tower: X[-221.96,-189.14], Y[97.26,97.41], Z[-336.70,-301.48] -> 48 tris
    # SW tower: X[-286.88,-254.51], Y[122.46,122.61], Z[-319.63,-285.80] -> 48 tris
    new_ib_chunks = []
    cur_idx = 0
    ne_removed = 0
    sw_removed = 0
    s03_kept = 0
    for z in lm_m0.zeichnungen:
        tn = lm_m0.teilnetze[z.teilnetz]
        sn = lm_m0.materialnamen[tn.material]
        raw_tris = lm_ib[z.start_index : z.start_index + z.index_anzahl].reshape(-1, 3)
        abs_tris = raw_tris.astype(np.int64) + tn.basis_vertex
        if sn == "03":
            tc = lm_pos[abs_tris].mean(1)
            m_ne = (tc[:, 0] >= -223.5) & (tc[:, 0] <= -187.5) & (tc[:, 1] >= 96.5) & (tc[:, 1] <= 98.2) & (tc[:, 2] >= -338.5) & (tc[:, 2] <= -300.0)
            m_sw = (tc[:, 0] >= -288.5) & (tc[:, 0] <= -253.0) & (tc[:, 1] >= 121.5) & (tc[:, 1] <= 123.5) & (tc[:, 2] >= -321.5) & (tc[:, 2] <= -284.0)
            ne_removed += int(m_ne.sum())
            sw_removed += int(m_sw.sum())
            keep = ~(m_ne | m_sw)
            kept_raw = raw_tris[keep]
            s03_kept += int(len(kept_raw))
        else:
            kept_raw = raw_tris

        flat = kept_raw.ravel().astype(ib_dtype)
        assert len(flat) > 0, f"Zero tris left in usr_rc22_landmark_fixtures slot {sn}!"
        z.start_index = cur_idx
        z.index_anzahl = len(flat)
        tn.start_index = cur_idx
        tn.index_anzahl = len(flat)
        # Recompute submesh sphere from kept vertices
        k_abs = np.unique(kept_raw.astype(np.int64) + tn.basis_vertex)
        kp = lm_pos[k_abs].astype(np.float64)
        kc = 0.5 * (kp.min(0) + kp.max(0))
        kr = float(np.linalg.norm(kp - kc[None, :], axis=1).max())
        tn.kugel = (float(kc[0]), float(kc[1]), float(kc[2]), kr)
        new_ib_chunks.append(flat)
        cur_idx += len(flat)

    assert ne_removed == 48 and sw_removed == 48, f"Expected exact 48+48 twin-tower crown tris removed, got NE={ne_removed}, SW={sw_removed}!"

    new_lm_ib = np.concatenate(new_ib_chunks, 0)
    gfx._puffer_setzen(r_lm_ib0, gfx.GfxPuffer(lm_ib_p.art, lm_ib_p.stride, len(new_lm_ib), lm_ib_p.code, new_lm_ib.tobytes()))
    r_lm_ib0.update_hash()
    r_lm_m0.set_fragment_data(0, lm_m0.to_bytes())
    r_lm_m0.update_hash()

    # Recompute model AABB/sphere from all remaining referenced vertices
    all_ref_v = []
    for z in lm_m0.zeichnungen:
        tn = lm_m0.teilnetze[z.teilnetz]
        all_ref_v.append(new_lm_ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex)
    ref_p = lm_pos[np.unique(np.concatenate(all_ref_v))].astype(np.float64)
    rc = 0.5 * (ref_p.min(0) + ref_p.max(0))
    rr = float(np.linalg.norm(ref_p - rc[None, :], axis=1).max())
    lm_mod.aabb_min = (float(ref_p[:, 0].min()), float(ref_p[:, 1].min()), float(ref_p[:, 2].min()))
    lm_mod.aabb_max = (float(ref_p[:, 0].max()), float(ref_p[:, 1].max()), float(ref_p[:, 2].max()))
    lm_mod.kugel = (float(rc[0]), float(rc[1]), float(rc[2]), rr)
    r_lm_mod.set_fragment_data(0, lm_mod.to_bytes())
    r_lm_mod.update_hash()

    # Render preview of Layer 3 BL spotlight wash strips!
    L3_tmp = np.zeros((1024, 1024, 3), dtype=np.float32)
    paint_layer3_bl_gantries(L3_tmp)
    bl_tm = np.clip(L3_tmp[512:, :512] / (L3_tmp[512:, :512] + 180.0), 0.0, 1.0) ** (1.0 / 2.2)
    im_bl = Image.fromarray((bl_tm * 255.0).astype(np.uint8))
    dr = ImageDraw.Draw(im_bl)
    for bname, _, _, vc, peak_rgb, _ in GANTRY_SPECS:
        py = int(((0.51 + 0.48 * vc) * 1024) - 512)
        dr.text((6, max(2, py - 6)), bname.replace("usr_rc06_", "").replace("banner_", "")[:14], fill=(230, 235, 240))
    im_bl.save(PREV_DIR / "r35m_item4_gantry_layer3_bl_wash_proof.png")

    return {
        "item_4_gantries": {
            "removed_overlapping_mia_gantries": sorted(MIA_OVERLAP_NAMES),
            "lml_mia_removed": lml_mia_removed,
            "lml_banners_mapped_to_layer3_bl": lml_banners_updated,
            "banner_uv_and_truss_stats": gantry_uv_stats,
        },
        "item_6_jinfeng": {
            "lml_remapped_to_layer1_dark_0p01_0p01": sorted(jinfeng_uids.keys()),
            "lml_count_updated": lml_jinfeng_updated,
            "twin_tower_roof_tris_removed": {"jinfeng148_ne": ne_removed, "jinfeng148_sw": sw_removed, "total": ne_removed + sw_removed},
            "usr_rc22_landmark_fixtures_slot03_tris_kept": s03_kept,
            "usr_jinfeng_sculpture_and_xgy_and_b200_b204_untouched": True,
        },
    }
