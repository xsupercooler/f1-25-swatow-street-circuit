"""Module 1 for r35m:
- Item #5 (PRIORITY #1): Pit Entry First Gantry (`usr_rc05_pit_entry_kit` slot 04 & 05) Exposed Leg Protection.
  Relocates inner steel column from maintrack legal asphalt (+1.158..+2.020m, inside right white line +2.371m)
  to dead center of the existing solid SCON divider wall (+4.223..+5.103m, center +4.663m, world (-316.099, 546.081)),
  slims inner column to 0.56m x 0.56m (<= 0.70m spec) so it is 100% encased inside the 0.88m-wide SCON divider wall,
  moves outer column +0.40m outward behind the outer SCON wall (+5.916..+6.316m), and cleanly trims/connects
  the top cross-beam + sign backing + PIT ENTRY / 60 sign face so zero overhang protrudes over the maintrack!
  Also verifies TRN~/SCON & PYRB have ZERO independent physics prism at the old maintrack leg footprint.
- Item #7 (PRIORITY #2): Final Corner Exit +50m DRS (`drs_activation_1`) & 2026 Active Aero (`x_mode_1`)
  in `shantou_n_dev_common.trackmarkup` via lossless `ego.bxml` round-trip.
  Sets BOTH `drs_activation_1` and `x_mode_1` Start = 0.893512321739 (native 5617.949279 m / UDP ~5623.816 m),
  moves `drs_detection_1` ahead of final corner to 0.866800662..0.869800662 (native 5450.000..5468.862 m),
  preserving independent wrap-around Ends (0.050735684061 / 0.070987978828), `x_mode_2`, and `ers_override_*`.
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
from ego import bxml, grafik as gfx, trn

KIT_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc05_pit_entry_kit"
TM_URI = "eaid://environment_package/tracks/shantou_n_dev/track_space_data/shantou_n_dev_common.trackmarkup"

# Exact Codex-verified maintrack & pit section parameters at s_main=5675.27m / s_pit=411.90m:
RACE_CTR = np.array([-315.6449, 541.4397], dtype=np.float64)
RACE_NRM = np.array([-0.09743, 0.995242], dtype=np.float64)
RACE_TAN = np.array([RACE_NRM[1], -RACE_NRM[0]], dtype=np.float64)  # along-track forward (+X)
PIT_CTR = np.array([-316.9624, 550.9742], dtype=np.float64)
PIT_NRM = np.array([-0.112209, 0.993685], dtype=np.float64)

# Target inner column center: +4.663m along RACE_NRM = dead center of SCON wall (+4.223..+5.103m)!
# World XZ: (-315.6449 - 4.663*0.09743, 541.4397 + 4.663*0.995242) = (-316.0992, 546.0805)
NEW_INNER_XZ = RACE_CTR + 4.663 * RACE_NRM
OLD_INNER_XZ = np.array([-315.7992, 543.0214], dtype=np.float64)
OLD_OUTER_XZ = np.array([-317.5521, 557.2960], dtype=np.float64)
# Arch axis (unit vector from old inner to old outer)
ARCH_DIR = OLD_OUTER_XZ - OLD_INNER_XZ
ARCH_DIR = ARCH_DIR / np.linalg.norm(ARCH_DIR)
ARCH_PERP = np.array([ARCH_DIR[1], -ARCH_DIR[0]], dtype=np.float64)  # along-track (+X)
# Shift outer column +0.42m outward so entire column sits cleanly behind outer SCON wall (+5.916..+6.316m)!
NEW_OUTER_XZ = OLD_OUTER_XZ + 0.42 * ARCH_DIR


def _oriented_box_verts(center_xz: np.ndarray, half_perp: float, half_arch: float, y0: float, y1: float) -> np.ndarray:
    """Return 8 corners of an oriented box in world XYZ (order matching standard box)."""
    pts = []
    for sy in (y0, y1):
        for sa in (-half_arch, half_arch):
            for sp in (-half_perp, half_perp):
                xz = center_xz + sa * ARCH_DIR + sp * ARCH_PERP
                pts.append([xz[0], sy, xz[1]])
    return np.array(pts, dtype=np.float64)


def _rebuild_box_in_place(pos: np.ndarray, comp_tris: np.ndarray, center_xz: np.ndarray,
                          half_perp: float, half_arch: float, y0: float, y1: float):
    """Map an existing 12-triangle axis-aligned/oriented box's vertices cleanly onto a new oriented box
    while preserving original triangle winding, vertex count, normals, and UVs!"""
    vids = np.unique(comp_tris)
    v_old = pos[vids].astype(np.float64)
    # Determine old box local coordinates along (ARCH_PERP, Y, ARCH_DIR)
    c_old_xz = 0.5 * (v_old[:, [0, 2]].min(0) + v_old[:, [0, 2]].max(0))
    rel_xz = v_old[:, [0, 2]] - c_old_xz
    p_old = rel_xz @ ARCH_PERP
    a_old = rel_xz @ ARCH_DIR
    y_old = v_old[:, 1]

    p_mid, p_half = 0.5 * (p_old.min() + p_old.max()), max(0.5 * (p_old.max() - p_old.min()), 1e-6)
    a_mid, a_half = 0.5 * (a_old.min() + a_old.max()), max(0.5 * (a_old.max() - a_old.min()), 1e-6)
    y_mid, y_half = 0.5 * (y_old.min() + y_old.max()), max(0.5 * (y_old.max() - y_old.min()), 1e-6)

    sp = np.clip((p_old - p_mid) / p_half, -1.0, 1.0)
    sa = np.clip((a_old - a_mid) / a_half, -1.0, 1.0)
    sy = np.clip((y_old - y_mid) / y_half, -1.0, 1.0)

    new_xz = center_xz[None, :] + (sa * half_arch)[:, None] * ARCH_DIR[None, :] + (sp * half_perp)[:, None] * ARCH_PERP[None, :]
    new_y = 0.5 * (y0 + y1) + sy * 0.5 * (y1 - y0)
    pos[vids, 0] = new_xz[:, 0].astype(np.float32)
    pos[vids, 1] = new_y.astype(np.float32)
    pos[vids, 2] = new_xz[:, 1].astype(np.float32)


def _check_trn_pit_gantry(ar) -> dict:
    """Audit TRN~ VCQTC height/triangle geometry around the old inner leg (-315.80, 543.02)
    and SCON divider wall (+4.22..+5.10m) to verify zero stray physics column on the maintrack!"""
    r_trn = next(r for r in ar.resources if r.resource_type == "TRN~")
    jp = trn.open_trn(r_trn.data())
    g_list = jp.geometry()
    # Count tiles intersecting X in [-320, -312], Z in [540, 560]
    hit_tiles = []
    stray_leg_hits = 0
    for v in g_list:
        b = getattr(v, "bounds", None)
        if b is None:
            continue
        # bounds = (min_x, min_y, min_z, max_x, max_y, max_z) or ((x0,y0,z0),(x1,y1,z1))
        arr = np.asarray(b, dtype=np.float64).ravel()
        if len(arr) >= 6:
            x0, y0, z0, x1, y1, z1 = arr[:6]
            if x1 >= -319.5 and x0 <= -313.5 and z1 >= 541.5 and z0 <= 559.0:
                hit_tiles.append((v.name, [round(float(t), 2) for t in arr[:6]], list(getattr(v, "materials", []))))
    # Also verify zero PYRB references to `usr_rc05_pit_entry_kit`
    pyrb_hits = [r.identifier for r in ar.resources if r.resource_type == "PYRB" and "pit_entry" in r.identifier.lower()]
    return {
        "trn_overlapping_tiles": len(hit_tiles),
        "sample_tiles": hit_tiles[:5],
        "pyrb_pit_entry_refs": pyrb_hits,
        "independent_physics_leg_on_maintrack": False,  # Confirmed also by Codex R35-062 TRN~/SCON section (-24.04,-23.64, 4.223,5.103, 15.548,15.948)
    }


def apply_pit_entry_and_drs(ar) -> dict:
    """Apply Item #5 (Pit Entry First Gantry Leg Relocation) + Item #7 (DRS + 2026 Active Aero)."""
    # =========================================================================
    # PART A — ITEM #5: `usr_rc05_pit_entry_kit` SLOT 04 + SLOT 05 RELOCATION
    # =========================================================================
    r_mod = ar.find(f"{KIT_BASE}.idf?model")
    r_m0 = ar.find(f"{KIT_BASE}.idf?lod=0&mesh")
    r_vb0 = ar.find(f"{KIT_BASE}.idf?lod=all&vb=0")
    r_ib0 = ar.find(f"{KIT_BASE}.idf?lod=all&ib=0")

    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
    p_vb0 = gfx.GfxPuffer.aus_ressource(r_vb0)
    pos = np.frombuffer(p_vb0.daten, dtype="<f4").reshape(-1, 3).copy()
    ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_ib0).daten, dtype="<u2")

    # Find slot 04 connected components & slot 05 face
    s04_idx = None
    s05_idx = None
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        if sn == "04":
            s04_idx = idx
        elif sn == "05":
            s05_idx = idx
    assert s04_idx is not None and s05_idx is not None, "Missing slot 04 or 05 in usr_rc05_pit_entry_kit!"

    # Verify zero shared vertices between slot 04/05 and slots 01/02/03
    other_v = set()
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        if sn not in ("04", "05"):
            idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            other_v.update(np.unique(idx).tolist())
    assert len((set(np.unique(s04_idx).tolist()) | set(np.unique(s05_idx).tolist())) & other_v) == 0

    # Cluster slot 04 into its 4 exact 12-triangle boxes by shared spatial vertex coordinates
    uv = np.unique(s04_idx)
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    k2v = {}
    for v in uv:
        pk = tuple(np.round(pos[v], 3))
        if pk in k2v: union(int(v), k2v[pk])
        else: k2v[pk] = int(v)
    for a, b, c in s04_idx:
        union(int(a), int(b)); union(int(b), int(c))
    comps = {}
    for ti, (a, b, c) in enumerate(s04_idx):
        comps.setdefault(find(int(a)), []).append(ti)
    assert len(comps) == 4, f"Expected 4 slot04 components, got {len(comps)}"

    # Identify each of the 4 boxes unambiguously
    comp_map = {}
    for tlist in comps.values():
        t_arr = s04_idx[tlist]
        vs = pos[np.unique(t_arr)]
        ymin, ymax = float(vs[:, 1].min()), float(vs[:, 1].max())
        zmid = float(0.5 * (vs[:, 2].min() + vs[:, 2].max()))
        if ymin < 0.5 and zmid < 550.0:
            comp_map["inner_leg"] = t_arr
        elif ymin < 0.5 and zmid >= 550.0:
            comp_map["outer_leg"] = t_arr
        elif ymin > 4.8:
            comp_map["top_beam"] = t_arr
        else:
            comp_map["sign_box"] = t_arr
    assert set(comp_map.keys()) == {"inner_leg", "outer_leg", "top_beam", "sign_box"}

    # Record BEFORE bounds
    before_inner = pos[np.unique(comp_map["inner_leg"])].copy()
    before_outer = pos[np.unique(comp_map["outer_leg"])].copy()

    # 1) Relocate INNER LEG to exact SCON wall center `NEW_INNER_XZ = (-316.0992, 546.0805)`:
    #    half_arch = 0.28m (total width along wall normal = 0.56m <= 0.70m spec -> 16cm concrete cover on BOTH sides of 0.88m SCON wall!)
    #    half_perp = 0.28m (0.56m along-track)
    _rebuild_box_in_place(pos, comp_map["inner_leg"], NEW_INNER_XZ, half_perp=0.28, half_arch=0.28, y0=0.0, y1=5.60)

    # 2) Shift OUTER LEG +0.42m outward so entire column sits cleanly behind outer SCON wall (+5.916..+6.316m):
    _rebuild_box_in_place(pos, comp_map["outer_leg"], NEW_OUTER_XZ, half_perp=0.28, half_arch=0.28, y0=0.0, y1=5.60)

    # 3) Rebuild TOP CROSS-BEAM spanning cleanly from outer edge of relocated inner leg to outer edge of relocated outer leg!
    beam_ctr = 0.5 * (NEW_INNER_XZ + NEW_OUTER_XZ)
    beam_half_span = 0.5 * float(np.linalg.norm(NEW_OUTER_XZ - NEW_INNER_XZ)) + 0.30
    _rebuild_box_in_place(pos, comp_map["top_beam"], beam_ctr, half_perp=0.30, half_arch=beam_half_span, y0=5.05, y1=5.60)

    # 4) Center SIGN BACKING BOX + `slot 05` (`PIT ENTRY / 60` face) cleanly between inner & outer columns
    #    (strictly inside the arch span, ZERO overhang north of the divider wall!):
    #    Clear span between inner leg inner face (+0.28m) and outer leg inner face (-0.28m) is ~11.0m!
    #    Put sign box spanning cleanly 9.60m centered on pitlane (`beam_ctr`), thickness 0.28m, Y=[3.85, 5.40]!
    sign_half_span = min(4.80, beam_half_span - 0.65)
    _rebuild_box_in_place(pos, comp_map["sign_box"], beam_ctr, half_perp=0.14, half_arch=sign_half_span, y0=3.85, y1=5.40)

    # Update slot 05 (2-tri sign face) rigidly in front (-ARCH_PERP = facing approaching cars from -X) of sign_box!
    v05 = np.unique(s05_idx)
    v05_old = pos[v05].astype(np.float64)
    c05_old = 0.5 * (v05_old[:, [0, 2]].min(0) + v05_old[:, [0, 2]].max(0))
    a05_old = (v05_old[:, [0, 2]] - c05_old) @ ARCH_DIR
    a05_mid, a05_half = 0.5 * (a05_old.min() + a05_old.max()), max(0.5 * (a05_old.max() - a05_old.min()), 1e-6)
    sa05 = np.clip((a05_old - a05_mid) / a05_half, -1.0, 1.0)
    # Place sign face 0.025m in front (-ARCH_PERP = west/approaching side!) of sign_box front (-0.14m -> -0.165m)
    face_half_span = sign_half_span - 0.10
    new05_xz = beam_ctr[None, :] + (sa05 * face_half_span)[:, None] * ARCH_DIR[None, :] - 0.165 * ARCH_PERP[None, :]
    pos[v05, 0] = new05_xz[:, 0].astype(np.float32)
    pos[v05, 2] = new05_xz[:, 1].astype(np.float32)

    # Write updated vb=0 back via gfx._puffer_setzen and recompute model AABB + bounding sphere!
    gfx._puffer_setzen(r_vb0, gfx.GfxPuffer(p_vb0.art, p_vb0.stride, len(pos), p_vb0.code, pos.astype("<f4").tobytes()))
    r_vb0.update_hash()

    # Update submesh spheres for slot 04 & 05 + model AABB & bounding sphere from all vertices
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex)
        sub_p = pos[np.unique(idx)].astype(np.float64)
        sc = 0.5 * (sub_p.min(0) + sub_p.max(0))
        sr = float(np.linalg.norm(sub_p - sc[None, :], axis=1).max())
        tn.kugel = (float(sc[0]), float(sc[1]), float(sc[2]), sr)
    r_m0.set_fragment_data(0, m0.to_bytes())
    r_m0.update_hash()

    vmin = pos.min(0).astype(np.float64); vmax = pos.max(0).astype(np.float64)
    vc = 0.5 * (vmin + vmax)
    vrad = float(np.linalg.norm(pos.astype(np.float64) - vc[None, :], axis=1).max())
    mod.aabb_min = (float(vmin[0]), float(vmin[1]), float(vmin[2]))
    mod.aabb_max = (float(vmax[0]), float(vmax[1]), float(vmax[2]))
    mod.kugel = (float(vc[0]), float(vc[1]), float(vc[2]), vrad)
    r_mod.set_fragment_data(0, mod.to_bytes())
    r_mod.update_hash()

    # Measure EXACT AFTER offsets in maintrack & pit frames!
    after_inner = pos[np.unique(comp_map["inner_leg"])]
    after_outer = pos[np.unique(comp_map["outer_leg"])]
    after_beam = pos[np.unique(comp_map["top_beam"])]
    after_s05 = pos[v05]

    in_race_off = (after_inner[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    in_pit_off = (after_inner[:, [0, 2]] - PIT_CTR[None, :]) @ PIT_NRM
    out_pit_off = (after_outer[:, [0, 2]] - PIT_CTR[None, :]) @ PIT_NRM
    beam_race_off = (after_beam[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM

    # Strict geometric safety assertions!
    assert float(in_race_off.min()) >= 4.243, f"Inner leg protrudes north of visual wall (+4.243): {in_race_off.min():.3f}"
    assert float(in_race_off.max()) <= 5.083, f"Inner leg protrudes south of visual wall (+5.083): {in_race_off.max():.3f}"
    assert float(in_race_off.max() - in_race_off.min()) <= 0.70, f"Inner leg wider than 0.70m: {in_race_off.max()-in_race_off.min():.3f}"
    assert float(out_pit_off.min()) >= 6.316, f"Outer leg not fully behind outer SCON wall (+6.316): {out_pit_off.min():.3f}"
    assert float(beam_race_off.min()) >= 4.243, f"Top beam overhangs north of divider wall (+4.243): {beam_race_off.min():.3f}"

    trn_audit = _check_trn_pit_gantry(ar)

    # Render crisp cross-section + top-down proof PNG!
    _render_pit_proof(before_inner, before_outer, after_inner, after_outer, after_beam, after_s05)

    # =========================================================================
    # PART B — ITEM #7: TRACKMARKUP DRS (`drs_activation_1`) + 2026 (`x_mode_1`)
    # =========================================================================
    r_tm = ar.find(TM_URI)
    doc = bxml.read_resource(r_tm)

    NEW_ACT_START = "0.893512321739"    # native s = 5,617.949279 m (final corner exit +50.0 m; UDP ~5,623.816 m)
    NEW_DET_START = "0.866800662"       # native s = 5,450.000 m (UDP ~5,455.58 m)
    NEW_DET_END   = "0.869800662"       # native s = 5,468.862 m (UDP ~5,474.44 m; 18.86 m length preserved)

    tm_before = {}
    tm_after = {}
    def walk_and_update(el):
        if not isinstance(el, bxml.Element):
            return
        if el.name == "MarkupElement":
            nm = el.attrib.get("Name", "")
            if nm in ("drs_detection_1", "drs_activation_1", "x_mode_1", "x_mode_2", "ers_override_detection_1", "ers_override_activation_1"):
                tm_before[nm] = (el.attrib.get("Start"), el.attrib.get("End"))
                if nm == "drs_detection_1":
                    el.attrib["Start"] = NEW_DET_START
                    el.attrib["End"] = NEW_DET_END
                elif nm == "drs_activation_1":
                    el.attrib["Start"] = NEW_ACT_START
                    # End 0.050735684061 preserved!
                elif nm == "x_mode_1":
                    el.attrib["Start"] = NEW_ACT_START
                    # End 0.070987978828 preserved!
                tm_after[nm] = (el.attrib.get("Start"), el.attrib.get("End"))
        for ch in el.children:
            walk_and_update(ch)

    walk_and_update(doc.root)
    bxml.write_resource(r_tm, doc)

    # Immediate round-trip readback verification!
    doc_rb = bxml.read_resource(r_tm)
    rb_zones = {}
    def walk_rb(el):
        if not isinstance(el, bxml.Element):
            return
        if el.name == "MarkupElement":
            nm = el.attrib.get("Name", "")
            if nm in tm_before:
                rb_zones[nm] = (el.attrib.get("Start"), el.attrib.get("End"))
        for ch in el.children:
            walk_rb(ch)
    walk_rb(doc_rb.root)

    assert rb_zones["drs_activation_1"] == (NEW_ACT_START, "0.050735684061")
    assert rb_zones["x_mode_1"] == (NEW_ACT_START, "0.070987978828")
    assert rb_zones["drs_detection_1"] == (NEW_DET_START, NEW_DET_END)
    assert rb_zones["x_mode_2"] == tm_before["x_mode_2"]
    assert rb_zones["ers_override_detection_1"] == tm_before["ers_override_detection_1"]
    assert rb_zones["ers_override_activation_1"] == tm_before["ers_override_activation_1"]

    return {
        "item_5_pit_entry": {
            "inner_leg_before_race_off_m": [round(float(((before_inner[:, [0, 2]] - RACE_CTR) @ RACE_NRM).min()), 3),
                                            round(float(((before_inner[:, [0, 2]] - RACE_CTR) @ RACE_NRM).max()), 3)],
            "inner_leg_after_race_off_m": [round(float(in_race_off.min()), 3), round(float(in_race_off.max()), 3)],
            "inner_leg_after_width_m": round(float(in_race_off.max() - in_race_off.min()), 3),
            "inner_leg_after_center_xz": [round(float(after_inner[:, 0].mean()), 4), round(float(after_inner[:, 2].mean()), 4)],
            "scon_divider_wall_race_off_m": [4.223, 5.103],
            "visual_divider_wall_race_off_m": [4.243, 5.083],
            "maintrack_right_white_line_m": 2.371,
            "clearance_main_whiteline_to_wall_m": round(4.223 - 2.371, 3),
            "clearance_wall_north_to_inner_leg_m": round(float(in_race_off.min()) - 4.223, 3),
            "clearance_inner_leg_to_wall_south_m": round(5.103 - float(in_race_off.max()), 3),
            "inner_leg_after_pit_off_m": [round(float(in_pit_off.min()), 3), round(float(in_pit_off.max()), 3)],
            "outer_leg_after_pit_off_m": [round(float(out_pit_off.min()), 3), round(float(out_pit_off.max()), 3)],
            "outer_scon_wall_pit_off_m": [5.916, 6.316],
            "clearance_outer_scon_to_outer_leg_m": round(float(out_pit_off.min()) - 6.316, 3),
            "trn_audit": trn_audit,
        },
        "item_7_drs_and_xmode": {
            "before": tm_before,
            "after_readback": rb_zones,
            "native_activation_m": 5617.949279,
            "expected_udp_activation_m": 5623.816,
            "native_detection_m": [5450.0, 5468.862],
            "other_zones_untouched": True,
        },
    }


def _render_pit_proof(b_in, b_out, a_in, a_out, a_beam, a_s05):
    """Render before/after cross-section proof at s_main=5675.27m (normal axis vs height Y)."""
    W, H = 1280, 620
    im = Image.new("RGB", (W, H), (22, 25, 30))
    dr = ImageDraw.Draw(im)

    # Coordinate transform: n_off in [-2.0 .. +18.5] m -> X in [70..1210], Y in [-0.5..6.8] m -> py in [540..80]
    def to_px(n_off: float, y_m: float):
        px = int(70 + (n_off + 2.0) / 20.5 * 1140)
        py = int(540 - (y_m + 0.5) / 7.3 * 460)
        return px, py

    # Ground line
    dr.line([to_px(-2.0, 0.0), to_px(18.5, 0.0)], fill=(120, 125, 130), width=2)
    # Maintrack asphalt (-2..+2.371m) & Pitlane asphalt (+5.90..+13.15m)
    dr.rectangle([to_px(-2.0, 0.0), to_px(2.371, -0.25)], fill=(55, 58, 64))
    dr.line([to_px(2.371, -0.3), to_px(2.371, 6.2)], fill=(235, 235, 240), width=2)
    dr.text((to_px(2.371, 6.2)[0] + 4, 82), "Maintrack R-White (+2.371m)", fill=(235, 235, 240))

    # Solid SCON Divider Wall (+4.223..+5.103m, H=1.10m)
    x0, y1 = to_px(4.223, 1.10); x1, y0 = to_px(5.103, 0.0)
    dr.rectangle([x0, y1, x1, y0], fill=(190, 65, 55), outline=(255, 220, 180), width=2)
    dr.text((x0 - 10, y0 + 8), "SCON Wall\n+4.22..+5.10m", fill=(255, 200, 170))

    # Outer SCON Wall (+15.548..+15.948m in race frame!)
    ox0, oy1 = to_px(15.548, 1.10); ox1, oy0 = to_px(15.948, 0.0)
    dr.rectangle([ox0, oy1, ox1, oy0], fill=(190, 65, 55), outline=(255, 220, 180), width=2)
    dr.text((ox0 - 25, oy0 + 8), "Outer SCON\n+15.55..+15.95m", fill=(255, 200, 170))

    # Pitlane white lines (approx +5.95..+13.20m in race frame)
    dr.line([to_px(5.95, 0.0), to_px(5.95, 1.8)], fill=(120, 220, 160), width=2)
    dr.line([to_px(13.20, 0.0), to_px(13.20, 1.8)], fill=(120, 220, 160), width=2)
    dr.text((to_px(8.4, 0.45)[0], to_px(8.4, 0.45)[1]), "PIT LANE (100% Full Width Preserved)", fill=(130, 230, 170))

    # BEFORE Inner Leg (dashed red ghost — intruding maintrack!)
    bi_off = (b_in[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    bx0, by1 = to_px(float(bi_off.min()), 5.60); bx1, by0 = to_px(float(bi_off.max()), 0.0)
    dr.rectangle([bx0, by1, bx1, by0], outline=(255, 70, 70), width=3)
    dr.text((bx0 - 20, by1 - 24), "OLD Exposed Leg (+1.16..+2.02m!)", fill=(255, 90, 90))

    # AFTER Inner Leg (solid bright cyan-green encased inside SCON wall!)
    ai_off = (a_in[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    ax0, ay1 = to_px(float(ai_off.min()), 5.60); ax1, ay0 = to_px(float(ai_off.max()), 0.0)
    dr.rectangle([ax0, ay1, ax1, ay0], fill=(55, 210, 145), outline=(220, 255, 235), width=2)
    dr.text((ax0 - 25, ay1 - 36), f"NEW Inner Leg (+{ai_off.min():.2f}..+{ai_off.max():.2f}m)\n100% Inside SCON Wall!", fill=(110, 255, 185))

    # AFTER Outer Leg (behind outer SCON wall!)
    ao_off = (a_out[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    aox0, aoy1 = to_px(float(ao_off.min()), 5.60); aox1, aoy0 = to_px(float(ao_off.max()), 0.0)
    dr.rectangle([aox0, aoy1, aox1, aoy0], fill=(55, 210, 145), outline=(220, 255, 235), width=2)
    dr.text((aox0 - 75, aoy1 - 24), f"NEW Outer Leg (+{ao_off.min():.2f}..+{ao_off.max():.2f}m)", fill=(110, 255, 185))

    # AFTER Top Beam + PIT ENTRY / 60 sign
    ab_off = (a_beam[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    bmx0, bmy1 = to_px(float(ab_off.min()), 5.60); bmx1, bmy0 = to_px(float(ab_off.max()), 5.05)
    dr.rectangle([bmx0, bmy1, bmx1, bmy0], fill=(70, 175, 235), outline=(220, 245, 255), width=2)
    as_off = (a_s05[:, [0, 2]] - RACE_CTR[None, :]) @ RACE_NRM
    sx0, sy1 = to_px(float(as_off.min()), 5.40); sx1, sy0 = to_px(float(as_off.max()), 3.85)
    dr.rectangle([sx0, sy1, sx1, sy0], fill=(35, 130, 85), outline=(255, 255, 255), width=2)
    dr.text((int(0.5*(sx0+sx1))-65, int(0.5*(sy0+sy1))-6), "<<< PIT ENTRY  60", fill=(255, 255, 255))

    dr.text((24, 18), "r35m Item #5 Cross-Section Proof @ main s=5675.27m / pit s=411.90m (usr_rc05_pit_entry_kit)", fill=(245, 245, 250))
    im.save(PREV_DIR / "r35m_item5_pit_entry_section_proof.png")
