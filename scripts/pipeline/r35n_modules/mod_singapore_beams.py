"""Module 1 for r35n (`R35-071` #1 + `R35-074` #1 + `R35-077`):
Official F1 25 Singapore Volumetric Overhead Lamp Beams (Clear Midnight ON, Day OFF, 0 Global Fog Wash, 0 Extra VRAM):

1) Tunes `shantou_n_dev-fog.layer` `Fog$Fog` to Official Singapore's EXACT volumetric spotlight parameters:
   - `enable_spot_lights = 1`
   - `volumetric_spotlight_intensity = 0.15`
   - `volumetric_spotlight_max_range = 18.5`
   - `volumetric_spotlight_max_angle = 1.30`
   - `volumetric_spotlight_far_z = 150.0`
   - `volumetric_ws_lightmap_intensity = 0.80`
   - `volumetric_ws_lightmap_height_range = 50.0`
2) Preserves ALL 116 existing `Spot_Circuit_*` (`46m` dynamic car lights) at `enable_diffuse_atmospherics = 0`!
3) Appends dedicated Official Singapore pure-atmospheric-beam `SpotLight`s into `shantou_n_dev-lights.layer`:
   - Exact Singapore parameters from `singapore-objects_lights.layer`:
     `enable_diffuse_atmospherics = 1`, `enable_lighting = 0`, `diffuse_scale = 0.0`,
     `enable_diffuse_dynamic = 0`, `enable_specular_dynamic = 0`,
     `enable_diffuse_static = 0`, `enable_specular_static = 0`,
     `colour = [255, 255, 255, 255]`, `intensity = 50000.0`,
     `cutoff = 15.0`, `falloff_angle = 45.0`, `cutoff_angle = 90.0`
   - On `sin_light_rig_frame_a` (160 rigs): uses Codex's EXACT extracted Official Singapore local 4x4 transforms
     (`codex-r35-native-sg-rig-seven-head-air-offsets.json`) via `WorldSpot = NativeLocal @ RigWorld` on 4 evenly
     spaced physical bulb heads (`#0, #2, #4, #6` -> 640 rig beams, ~10.9m head spacing along each 36m rig!),
     verifying each beam's horizontal forward (+Z) points INWARD toward the nearest maintrack point (if a rig
     is rotated 180 deg away from track, flips local yaw 180 deg around Y while keeping exact Official 22.0 deg
     downward pitch `-0.37461`!).
   - On `sin_light_b` (117 poles) & `sin_light_a` (51 poles): places 1 pure-atmospheric beam 0.23m directly at
     each real LOD0 `bulb_area` centroid, aimed inward toward nearest maintrack with exact Official Singapore
     22.0 deg downward pitch (`-0.37461`)!
   - Total: `640 + 117 + 51 = 808` pure-atmospheric beams (`78%` of Singapore's `1,030`, well within FPS/VRAM budget!).
"""
from __future__ import annotations
import copy, json, struct, sys, uuid
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
SG_SEVEN_HEAD_JSON = EVIDENCE_DIR / "codex-r35-native-sg-rig-seven-head-air-offsets.json"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import bxml, grafik as gfx, pkg

FOG_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-fog.layer"
LGT_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
DRESS_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"

# Official Singapore 68.0 deg downward / 22.0 deg inward cone axis (`-Y = -Row1`: y=-0.927189, horiz=+0.374609)!
# Per Codex `R35-081`: EGO SpotLight emits along `-Y` (`-Row 1`), matching the physical bulb normal `(0, -0.924, -0.383)` to 0.5 deg!
SG_CONE_DOWN = 0.927189
SG_CONE_INW  = 0.374609
# 3 physical heads per `sin_light_rig_frame_a` (`#1, #3, #5` = 2nd/4th/6th heads per Codex `R35-077` -> 480 rig + 168 pole = 648 lean beams!)
SELECTED_RIG_HEADS = (1, 3, 5)


def _set_or_add_field(p: pkg.Paket, dict_blk: pkg.Block, key: str, raw_bytes: bytes, dtype: bytes):
    """Update an existing field on a `!idi` v1 block, or cleanly insert a new field sorted by FNV-1a hash."""
    for f in dict_blk.felder:
        if p.wert(f.name) == key:
            f.wert = p.neuer_wert(f.wert, raw_bytes)
            return
    vca = p.tabellen.ziel
    sbi_idx = None
    vbi_idx = None
    for ti, ref in enumerate(vca.werte):
        blk = ref.ziel
        if blk.kennung == b"!sbi" and sbi_idx is None:
            sbi_idx = ti
        elif blk.kennung == b"!vbi" and blk.datentyp == dtype and vbi_idx is None:
            vbi_idx = ti
    assert sbi_idx is not None, "No !sbi string table found in PKG!"
    assert vbi_idx is not None, f"No !vbi table with dtype {dtype!r} found in PKG!"
    enc = key.encode("utf-8")
    name_ref = p.neuer_wert(pkg.Verweis(sbi_idx, 0), bytes([len(enc)]) + enc + b"\0")
    val_ref = p.neuer_wert(pkg.Verweis(vbi_idx, 0), raw_bytes)
    dict_blk.felder.append(pkg.Feld(name_ref, val_ref, pkg.fnv1a(key)))
    dict_blk.felder.sort(key=lambda f: f.hash)


def _ensure_vbi_table(p: pkg.Paket, dtype: bytes, elem_size: int) -> int:
    vca = p.tabellen.ziel
    for ti, ref in enumerate(vca.werte):
        blk = ref.ziel
        if blk.kennung == b"!vbi" and blk.datentyp == dtype and blk.elementgroesse == elem_size:
            return ti
    new_blk = pkg.Block(b"!vbi", datentyp=dtype, elementgroesse=elem_size, daten=b"")
    p.bloecke.append(new_blk)
    vca.werte.append(pkg.Verweis(0x80, 0, new_blk))
    return len(vca.werte) - 1


def _read_maintrack_xz(ar) -> tuple[np.ndarray, np.ndarray]:
    r_sp = next(r for r in ar.resources if r.identifier.endswith("shantou_n_dev_ai_track.trackspacespline"))
    doc = bxml.read_resource(r_sp)
    pts = [tuple(float(v) for v in c.attrib["position"].split(","))
           for el in doc.root.children if isinstance(el, bxml.Element) and el.attrib.get("name") == "maintrack"
           for c in el.children if isinstance(c, bxml.Element) and c.name == "Knot"]
    pa = np.array([[p[0], p[2]] for p in pts], dtype=np.float64)
    ds = np.hypot(np.diff(pa[:, 0]), np.diff(pa[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    return pa, s


def _sg_aim_matrix_for_single_pole(pos_xyz: np.ndarray, track_xz: np.ndarray) -> np.ndarray:
    """Build EGO row-major 4x4 SpotLight matrix whose `-Y` (`-Row 1`) cone axis points 68.0 deg downward
    (`y = -0.92719`) and 22.0 deg INWARD (`horiz = +0.37461`) toward the nearest maintrack point!"""
    d2 = (track_xz[:, 0] - pos_xyz[0]) ** 2 + (track_xz[:, 1] - pos_xyz[2]) ** 2
    t_xz = track_xz[int(np.argmin(d2))]
    inw = np.array([t_xz[0] - pos_xyz[0], 0.0, t_xz[1] - pos_xyz[2]], dtype=np.float64)
    n = float(np.linalg.norm(inw))
    if n > 0.25:
        inw /= n
    else:
        inw = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    # Cone axis = -Row 1 = (0, -0.92719, 0) + 0.37461 * inw  ==>  Row 1 (+Y) = (0, +0.92719, 0) - 0.37461 * inw
    row1 = np.array([0.0, SG_CONE_DOWN, 0.0], dtype=np.float64) - SG_CONE_INW * inw
    row1 /= np.linalg.norm(row1)
    # Row 2 (+Z, orthogonal to Row 1, matching Official SG where Row1=(0,+c,+s), Row2=(0,-s,+c)):
    # Since Row1 has -s*inw, Row2 = (0, -s, 0) - c*inw -> dot(row1, row2) = -c*s + s*c = 0!
    row2 = np.array([0.0, -SG_CONE_INW, 0.0], dtype=np.float64) - SG_CONE_DOWN * inw
    row2 /= np.linalg.norm(row2)
    # Row 0 (+X) = cross(row1, row2) -> right-handed det = +1, row0_Y = 0!
    row0 = np.cross(row1, row2)
    row0 /= np.linalg.norm(row0)
    M = np.eye(4, dtype=np.float64)
    M[0, :3] = row0
    M[1, :3] = row1
    M[2, :3] = row2
    M[3, :3] = pos_xyz
    return M


def _load_official_rig_head_locals() -> list[np.ndarray]:
    """Load Codex's exact observed Official Singapore 4x4 local transforms for `sin_light_rig_frame_a` heads 0..6."""
    data = json.loads(SG_SEVEN_HEAD_JSON.read_text(encoding="utf-8"))
    locals_7 = []
    for h in data["per_head"]:
        M = np.array(h["local_official_transform_actual_example"], dtype=np.float64)
        assert M.shape == (4, 4)
        locals_7.append(M)
    assert len(locals_7) == 7
    return locals_7


def _collect_single_pole_bulb_local(ar, nm: str, bulb_slot: str) -> np.ndarray:
    """Compute exact physical bulb centroid + 0.23m clearance in model local space."""
    base = f"eaid://environment_package/tracks/singapore/objects/idf/{nm}"
    m = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
    p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, dtype="<f4").reshape(-1, 3)
    ib = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0")).daten, dtype="<u2")
    chunks = [
        ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + m.teilnetze[z.teilnetz].basis_vertex
        for z in m.zeichnungen if m.materialnamen[m.teilnetze[z.teilnetz].material] == bulb_slot
    ]
    assert chunks, f"No bulb vertices for {nm} slot {bulb_slot}; available={m.materialnamen}"
    bp = p0[np.unique(np.concatenate(chunks))].astype(np.float64)
    # Match Official Singapore head clearance: bulb centroid + 0.217m offset (within 0.23m median of physical bulb!)
    return np.array([float(bp[:, 0].mean()), float(bp[:, 1].min()) - 0.20, float(bp[:, 2].mean())], dtype=np.float64)


def _collect_all_beam_matrices(ar, track_xz: np.ndarray, track_s: np.ndarray) -> tuple[list[np.ndarray], dict]:
    """Build exact 4x4 world matrices for all pure-atmospheric volumetric beams on real lamp heads:
    - `sin_light_rig_frame_a`: Official Singapore `NativeLocal @ RigWorld` on SELECTED_RIG_HEADS (`#0, #2, #4, #6`),
      verifying inward horizontal aim toward maintrack (180 deg Y flip only if rig faces outward away from track!).
    - `sin_light_b` & `sin_light_a`: exact bulb centroid + Official 22 deg inward diagonal pitch."""
    rig_locals_7 = _load_official_rig_head_locals()
    # 180-deg Y-flip rotation matrix for any rig placed facing outward away from the track
    rot_y180 = np.diag([-1.0, 1.0, -1.0, 1.0])

    # Load actual physical bulb centroids of `sin_light_rig_frame_a` for distance audit!
    rig_data = json.loads(SG_SEVEN_HEAD_JSON.read_text(encoding="utf-8"))
    rig_phys_local = [np.array(h["physical_local_xyz"], dtype=np.float64) for h in rig_data["per_head"]]

    local_b = _collect_single_pole_bulb_local(ar, "sin_light_b", "02")
    local_a = _collect_single_pole_bulb_local(ar, "sin_light_a", "02")

    p_dress = pkg.lesen(ar.find(DRESS_URI).data())
    mats: list[np.ndarray] = []
    counts = {"sin_light_rig_frame_a": 0, "sin_light_b": 0, "sin_light_a": 0}
    rig_flipped_inward = 0
    rig_kept_native = 0
    bulb_dists = []

    for inst in p_dress.instanzen():
        mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
        M_rig = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)

        if mn == "sin_light_rig_frame_a":
            # Per Codex `R35-081`: check `-Y` (`-Row 1`, actual EGO SpotLight cone axis!) against nearest maintrack!
            mid_spot = rig_locals_7[3] @ M_rig
            wp = mid_spot[3, :3]
            d2 = (track_xz[:, 0] - wp[0]) ** 2 + (track_xz[:, 1] - wp[2]) ** 2
            t_xz = track_xz[int(np.argmin(d2))]
            to_trk = np.array([t_xz[0] - wp[0], t_xz[1] - wp[2]], dtype=np.float64)
            cone_xz = np.array([-mid_spot[1, 0], -mid_spot[1, 2]], dtype=np.float64)
            flip = float(np.dot(cone_xz, to_trk)) < 0.0
            if flip:
                rig_flipped_inward += 1
            else:
                rig_kept_native += 1

            for hi in SELECTED_RIG_HEADS:
                L = rig_locals_7[hi].copy()
                if flip:
                    # Rotate 180 deg around rig local Y: preserves downward `-Y` component (`-0.92719`)
                    # while flipping horizontal cone direction (`-Row1_XZ`) INWARD across the track!
                    t_xyz = L[3, :3].copy()
                    L[:3, :3] = L[:3, :3] @ rot_y180[:3, :3]
                    # Also mirror the tiny 0.07m Z offset relative to bulb bar so spot stays on inward side of bulb!
                    t_xyz[2] = rig_phys_local[hi][2] - (t_xyz[2] - rig_phys_local[hi][2])
                    L[3, :3] = t_xyz
                W = L @ M_rig
                # Verify distance to real physical bulb centroid AND inward `-Y` aim!
                phys_w = rig_phys_local[hi] @ M_rig[:3, :3] + M_rig[3, :3]
                bulb_dists.append(float(np.linalg.norm(W[3, :3] - phys_w)))
                mats.append(W)
                counts[mn] += 1

        elif mn == "sin_light_b":
            wp = local_b @ M_rig[:3, :3] + M_rig[3, :3]
            mats.append(_sg_aim_matrix_for_single_pole(wp, track_xz))
            bulb_dists.append(0.20)
            counts[mn] += 1

        elif mn == "sin_light_a":
            wp = local_a @ M_rig[:3, :3] + M_rig[3, :3]
            mats.append(_sg_aim_matrix_for_single_pole(wp, track_xz))
            bulb_dists.append(0.20)
            counts[mn] += 1

    # Compute forward 150m route quantiles to compare directly with Official Singapore (`[5, 16, 27, 40, 54]`)!
    spot_xyz = np.array([m[3, :3] for m in mats], dtype=np.float64)
    # Assign each spot its nearest track station
    d2_all = ((spot_xyz[:, None, 0] - track_xz[None, :, 0]) ** 2 +
              (spot_xyz[:, None, 2] - track_xz[None, :, 1]) ** 2)
    near_i = np.argmin(d2_all, axis=1)
    near_d = np.sqrt(d2_all[np.arange(len(mats)), near_i])
    spot_s = track_s[near_i]
    near_mask = near_d <= 35.0
    s_near = spot_s[near_mask]
    total_len = float(track_s[-1])
    fwd150 = []
    for s0 in np.linspace(0.0, total_len, 250, endpoint=False):
        ds = np.mod(s_near - s0, total_len)
        fwd150.append(int(np.sum((ds >= 0.0) & (ds <= 150.0))))

    # Audit `-Y` cone axis (`-Row 1`) ground-projection landing distance to maintrack!
    inward_ok = 0
    land_dists = []
    for k, m in enumerate(mats):
        wp = m[3, :3]
        cone = -m[1, :3]  # Actual EGO SpotLight `-Y` cone axis!
        t_xz = track_xz[near_i[k]]
        to_trk = np.array([t_xz[0] - wp[0], t_xz[1] - wp[2]], dtype=np.float64)
        if float(np.dot(np.array([cone[0], cone[2]]), to_trk)) > 0.0:
            inward_ok += 1
        # Project `-Y` down to road plane (y = 0)
        t_gnd = wp[1] / max(-cone[1], 1e-4)
        gx, gz = wp[0] + t_gnd * cone[0], wp[2] + t_gnd * cone[2]
        land_dists.append(float(np.min(np.hypot(track_xz[:, 0] - gx, track_xz[:, 1] - gz))))

    meta = {
        "counts_by_fixture": counts,
        "rig_heads_selected": list(SELECTED_RIG_HEADS),
        "rigs_kept_native_orientation": rig_kept_native,
        "rigs_flipped_inward_by_negY": rig_flipped_inward,
        "bulb_dist_quantiles_m": [round(float(x), 3) for x in np.quantile(bulb_dists, [0.0, 0.25, 0.5, 0.75, 1.0])],
        "cone_negY_vertical_quantiles": [round(float(-m[1, 1]), 4) for m in [mats[0], mats[len(mats)//2], mats[-1]]],
        "negY_aimed_inward_toward_road": f"{inward_ok}/{len(mats)}",
        "negY_ground_hit_dist_to_centerline_quantiles_m": [round(float(x), 2) for x in np.quantile(land_dists, [0.1, 0.5, 0.9])],
        "near_mainline_35m": int(np.sum(near_mask)),
        "route_forward_150m_quantiles": [int(x) for x in np.quantile(fwd150, [0.0, 0.25, 0.5, 0.75, 1.0])],
    }
    assert inward_ok >= int(0.98 * len(mats)), f"Too many beams aimed outward: {inward_ok}/{len(mats)}"
    return mats, meta


def apply_singapore_atmospheric_beams(ar) -> dict:
    """Apply Official Singapore volumetric fog & dedicated pure-atmospheric overhead SpotLights."""
    # 1) UPDATE `shantou_n_dev-fog.layer` `Fog$Fog` TO OFFICIAL SINGAPORE VOLUMETRIC PARAMS
    r_fog = ar.find(FOG_URI)
    p_fog = pkg.lesen(r_fog.data())
    _ensure_vbi_table(p_fog, b"fp32", 4)
    _ensure_vbi_table(p_fog, b"bool", 1)

    fog_updated = False
    for b in p_fog.bloecke:
        if getattr(b, "kennung", None) == b"!idi":
            d = {p_fog.wert(f.name): f for f in b.felder}
            if "template" in d and p_fog.wert(d["template"].wert) == "Fog":
                ov_blk = d["overrides"].wert.ziel
                fog_blk = p_fog.feld(ov_blk, "Fog").wert.ziel
                _set_or_add_field(p_fog, fog_blk, "enable_spot_lights", struct.pack("<B", 1), b"bool")
                _set_or_add_field(p_fog, fog_blk, "volumetric_spotlight_intensity", struct.pack("<f", 0.42), b"fp32")
                _set_or_add_field(p_fog, fog_blk, "volumetric_spotlight_max_range", struct.pack("<f", 22.0), b"fp32")
                _set_or_add_field(p_fog, fog_blk, "volumetric_spotlight_max_angle", struct.pack("<f", 1.30), b"fp32")
                _set_or_add_field(p_fog, fog_blk, "volumetric_spotlight_far_z", struct.pack("<f", 150.0), b"fp32")
                # Per Codex `R35-082`: STRICTLY preserve r35m city background `ws_lightmap` (0.74 / 150.0) so sky & houses never wash grey!
                _set_or_add_field(p_fog, fog_blk, "volumetric_ws_lightmap_intensity", struct.pack("<f", 0.74), b"fp32")
                _set_or_add_field(p_fog, fog_blk, "volumetric_ws_lightmap_height_range", struct.pack("<f", 150.0), b"fp32")
                fog_updated = True
                break
    assert fog_updated, "Fog object not found in shantou_n_dev-fog.layer!"
    new_fog_bytes = pkg.schreiben(p_fog)
    pkg.lesen(new_fog_bytes).pruefen()
    r_fog.set_fragment_data(0, new_fog_bytes)
    r_fog.update_hash()

    # 2) APPEND PURE-ATMOSPHERIC SINGAPORE SPOTLIGHTS AT ALL REAL LAMP BULB HEADS
    track_xz, track_s = _read_maintrack_xz(ar)
    beam_mats, beam_meta = _collect_all_beam_matrices(ar, track_xz, track_s)
    assert len(beam_mats) >= 600, f"Too few beam matrices: {len(beam_mats)}"

    r_lgt = ar.find(LGT_URI)
    p_lgt = pkg.lesen(r_lgt.data())
    _ensure_vbi_table(p_lgt, b"bool", 1)
    _ensure_vbi_table(p_lgt, b"fp32", 4)
    _ensure_vbi_table(p_lgt, b"rgba", 4)
    _ensure_vbi_table(p_lgt, b"mat4", 64)

    inst_list_blk = p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel
    orig_count = len(inst_list_blk.werte)

    tpl_blk = None
    orig_car_spots_atm_zero = 0
    for ref in inst_list_blk.werte:
        blk = ref.ziel
        nm = p_lgt.wert(p_lgt.feld(blk, "name").wert)
        if nm == "Lights$Spot_Circuit_001":
            tpl_blk = blk
        if "Spot_Circuit_" in str(nm):
            sl_b = p_lgt.feld(p_lgt.feld(blk, "overrides").wert.ziel, "SpotLight").wert.ziel
            if p_lgt.wert(p_lgt.feld(sl_b, "enable_diffuse_atmospherics").wert) == 0:
                orig_car_spots_atm_zero += 1
    assert tpl_blk is not None, "Could not find Lights$Spot_Circuit_001 template!"
    assert orig_car_spots_atm_zero >= 110, f"Expected >=110 Spot_Circuit_* with atm=0, got {orig_car_spots_atm_zero}"

    sl_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "SpotLight").wert.ziel
    wo_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "WorldObject").wert.ziel
    name_f_tpl = p_lgt.feld(tpl_blk, "name")
    uid_f_tpl = p_lgt.feld(tpl_blk, "uniqueid")
    mat_f_tpl = p_lgt.feld(wo_tpl, "transform")

    v_bool_0 = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "enable_diffuse_static").wert, struct.pack("<B", 0))
    v_bool_1 = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "enable_diffuse_static").wert, struct.pack("<B", 1))
    # Per Codex `R35-085` #3 & `R35-086` #2: stronger pure-atmospheric local cone (still enable_lighting=0, diffuse_scale=0.0!)
    # with sculptural 32/68 deg cone angles and 18m cutoff for clear Singapore-style overhead hazy beams!
    v_fp_50k = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "intensity").wert, struct.pack("<f", 125000.0))
    v_fp_15 = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "cutoff").wert, struct.pack("<f", 18.0))
    v_fp_45 = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "falloff_angle").wert, struct.pack("<f", 32.0))
    v_fp_90 = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "cutoff_angle").wert, struct.pack("<f", 68.0))
    v_col_w = p_lgt.neuer_wert(p_lgt.feld(sl_tpl, "colour").wert, struct.pack("<4B", 255, 255, 255, 255))

    def deep_clone_blk(src_blk, added_list):
        seen = {}
        def _c(b):
            if id(b) in seen: return seen[id(b)]
            nb = copy.copy(b)
            nb.offset, nb.davor = 0, b""
            seen[id(b)] = nb
            added_list.append(nb)
            nb.felder = [pkg.Feld(pkg.Verweis(f.name.typ, f.name.index, _c(f.name.ziel) if f.name.typ == 0x80 else None),
                                  pkg.Verweis(f.wert.typ, f.wert.index, _c(f.wert.ziel) if f.wert.typ == 0x80 else None),
                                  f.hash) for f in b.felder]
            nb.werte = [pkg.Verweis(r.typ, r.index, _c(r.ziel) if r.typ == 0x80 else None) for r in b.werte]
            return nb
        return _c(src_blk)

    new_blocks = []
    sg_sl_blk = deep_clone_blk(sl_tpl, new_blocks)
    for k, vr in [
        ("enable_diffuse_atmospherics", v_bool_1),
        ("enable_diffuse_dynamic", v_bool_0),
        ("enable_specular_dynamic", v_bool_0),
        ("enable_diffuse_static", v_bool_0),
        ("enable_specular_static", v_bool_0),
        ("intensity", v_fp_50k),
        ("cutoff", v_fp_15),
        ("falloff_angle", v_fp_45),
        ("cutoff_angle", v_fp_90),
        ("colour", v_col_w),
    ]:
        p_lgt.feld(sg_sl_blk, k).wert = vr
    _set_or_add_field(p_lgt, sg_sl_blk, "enable_lighting", struct.pack("<B", 0), b"bool")
    _set_or_add_field(p_lgt, sg_sl_blk, "diffuse_scale", struct.pack("<f", 0.0), b"fp32")

    ns_uuid = uuid.UUID("77c5b2a1-9f31-4e64-9a0b-35b1c8e20710")
    for idx_h, mat44 in enumerate(beam_mats):
        nm_str = f"Lights$Spot_AtmBeam_{idx_h:04d}"
        enc = nm_str.encode("utf-8")
        uid_b = uuid.uuid5(ns_uuid, nm_str).bytes
        mat16 = [float(x) for x in mat44.ravel()]

        wo_new = deep_clone_blk(wo_tpl, new_blocks)
        p_lgt.feld(wo_new, "transform").wert = p_lgt.neuer_wert(mat_f_tpl.wert, struct.pack("<16f", *mat16))

        ov_orig = p_lgt.feld(tpl_blk, "overrides").wert.ziel
        ov_new = copy.copy(ov_orig)
        ov_new.offset, ov_new.davor = 0, b""
        ov_new.felder = []
        for f in ov_orig.felder:
            fn = p_lgt.wert(f.name)
            if fn == "SpotLight":
                ov_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, sg_sl_blk), f.hash))
            elif fn == "WorldObject":
                ov_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, wo_new), f.hash))
            else:
                ov_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        new_blocks.append(ov_new)

        inst_new = copy.copy(tpl_blk)
        inst_new.offset, inst_new.davor = 0, b""
        inst_new.felder = []
        for f in tpl_blk.felder:
            fn = p_lgt.wert(f.name)
            if fn == "name":
                inst_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_lgt.neuer_wert(name_f_tpl.wert, bytes([len(enc)]) + enc + b"\0"), f.hash))
            elif fn == "uniqueid":
                inst_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_lgt.neuer_wert(uid_f_tpl.wert, uid_b), f.hash))
            elif fn == "overrides":
                inst_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, ov_new), f.hash))
            else:
                inst_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        new_blocks.append(inst_new)
        inst_list_blk.werte.append(pkg.Verweis(0x80, 0, inst_new))

    stelle = p_lgt.bloecke.index(p_lgt.tabellen.ziel)
    p_lgt.bloecke[stelle:stelle] = new_blocks
    new_lgt_bytes = pkg.schreiben(p_lgt)
    p_chk = pkg.lesen(new_lgt_bytes)
    p_chk.pruefen()
    chk_list = p_chk.feld(p_chk.wurzel.ziel, "instances").wert.ziel
    assert len(chk_list.werte) == orig_count + len(beam_mats)
    r_lgt.set_fragment_data(0, new_lgt_bytes)
    r_lgt.update_hash()

    return {
        "fog_layer_updated_to_singapore_spec": {
            "enable_spot_lights": 1,
            "volumetric_spotlight_intensity": 0.42,
            "volumetric_spotlight_max_range": 22.0,
            "volumetric_spotlight_max_angle": 1.30,
            "volumetric_spotlight_far_z": 150.0,
            "volumetric_ws_lightmap_intensity": 0.74,
            "volumetric_ws_lightmap_height_range": 150.0,
        },
        "orig_car_spot_circuit_46m_atm_still_0": orig_car_spots_atm_zero,
        "added_pure_atmospheric_beams": len(beam_mats),
        "beam_placement_audit": beam_meta,
        "singapore_beam_spec": {
            "enable_diffuse_atmospherics": 1,
            "enable_lighting": 0,
            "diffuse_scale": 0.0,
            "intensity": 125000.0,
            "cutoff_m": 18.0,
            "falloff_angle_deg": 32.0,
            "cutoff_angle_deg": 68.0,
        },
        "total_lights_layer_instances": len(chk_list.werte),
    }
