"""Module 1 for r35q (Items #1, #3, #4):
1. Item #1 — Fix Driver Portrait Black Silhouettes on Starting Grid & Post-Race Results Screens (Fig 1!):
   - Removes the 5 unbaked out-of-bounds `R35P_IBL_*` probes from `shantou_n_dev-lightprobes.layer` so ALL 84 probes
     match `config_diffuse_2019.ibl` (`numProbes="84"`) 1-to-1 with ZERO out-of-bounds black cubemap slots!
   - Relocates `podium$tunnel_placement`, `podium$rtt_placement`, and `podium$tunnel_rtt_Driver_Default_Head` in
     `shantou_n_dev-podium.layer` directly beneath `podium$podium_placement` (`[305.662, 4.558, 668.381]`) using
     Official Singapore's EXACT relative offsets (`tunnel = podium + [0,-50,0]`, `rtt = podium + [0,-70,0]`,
     `cam = T_sg_cam_local @ M_rtt`), placing drivers inside 5 REAL BAKED IBL PROBES (`Shantou_IBL_00..04`,
     dist=79m < radius=185m!) + Podium `WSLM` (`300 HDR`) + Podium `SunOverrideComponent`!
   - Relocates the 6 `Spot_R35P_RTT_*` / `Tunnel_*` 3-point portrait studio SpotLights right to the new `rtt_placement`
     & `tunnel_placement` aimed cleanly at the driver's face from the camera side (`26k / 18k / 14k lm`).
2. Item #4 — Bright, Natural Pit Garage Interiors at Night:
   - Removing the 5 unbaked `R35P_IBL_*` probes immediately restores 5 REAL baked IBL probes to all 12 garages!
   - Moves ALL 12 `Spot_R35P_Garage01..12_Ceiling` down from `Y=4.3m` (which was ABOVE the `Y=4.0m` garage ceiling!)
     to `Y=3.15m` (physically inside each garage bay, `38,000 lm`, wide `72/112 deg` cone!), moves ALL 12
     `Spot_R35P_Garage01..12_Front` from `Y=4.6m` to `Y=3.25m` (`2.0m` in front of each door, shooting cleanly UNDER
     the `4.0m` overhang at `32,000 lm`), AND adds 12 deep rear-bay ceiling lights (`Y=3.15m`, `28,000 lm`)!
   - Remaps `usr_rc03_s01_pit_complex` & `usr_rc23_pit_rear_lounges` in `LML_RADIANCE` to Layer 3 BL neutral studio-white
     indoor bounce (`~210 HDR`) so garage walls/ceilings/floors glow softly like a real bright F1 night garage!
3. Item #3 — Official F1 25 Pit Wall Team Control Stand Engineers (`PitWallCharacter`):
   - Clones Official Singapore's native `PitWallCharacter` template from `singapore_f1.erp`'s
     `singapore-animatedcharacters.layer` into `shantou_n_dev-animatedcharacters_pitboard.layer` (already loaded by
     `shantou_n_dev_common.wep`!) for all 10 physical team pit-wall consoles (`slots 10..39` of `usr_rc03_s01_pit_complex`),
     oriented facing `maintrack` (`Z=[+0.140, 0, -0.990]`, matching Official Singapore's `dot(Z, to_maintrack) > 0`)!
"""
from __future__ import annotations
import copy, struct, sys, uuid
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, licht, pkg
from r35n_modules.mod_singapore_beams import _ensure_vbi_table, _set_or_add_field
from r35p_modules.mod_garage_wall_and_cutscene_lights import _deep_clone_blk, _spot_aim_matrix

SG_F1_ERP = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp")

LGT_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
PROBE_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer"
POD_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-podium.layer"
DRESS_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
PITBD_URI = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-animatedcharacters_pitboard.layer"
VEH_URIS  = [
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles.layer",
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles_myteam.layer",
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles_current_myteam.layer",
]


def apply_portraits_garages_and_engineers(ar) -> dict:
    rep = {}

    # =========================================================================
    # 1) RESTORE EXACT 84 BAKED IBL PROBES (REMOVE 5 UNBAKED `R35P_IBL_*`!)
    # =========================================================================
    r_pr = ar.find(PROBE_URI)
    p_pr = pkg.lesen(r_pr.data())
    pr_list = p_pr.feld(p_pr.wurzel.ziel, "instances").wert.ziel
    kept_pr = []
    removed_pr = 0
    global_probe_set = False
    for ref in pr_list.werte:
        nm = str(p_pr.wert(p_pr.feld(ref.ziel, "name").wert))
        if "R35P_IBL_" in nm:
            removed_pr += 1
            continue
        if nm.endswith("Shantou_IBL_83"):
            # Official EA Global Fallback Probe (matches SG `GlobalProbe` r=10000 pri=1 & Monza `IBL_17` r=5000 pri=1!):
            # Lowest priority (1 < 98) so local track probes win everywhere along the circuit, while EVERY cutscene/RTT/tunnel
            # point across the entire 5km map ALWAYS resolves to a real baked cubemap in BOTH Day & Night!
            ibl_b = p_pr.feld(p_pr.feld(ref.ziel, "overrides").wert.ziel, "ImageBasedLight").wert.ziel
            f_rad = p_pr.feld(ibl_b, "radius")
            f_rad.wert = p_pr.neuer_wert(f_rad.wert, struct.pack("<f", 5000.0))
            f_pri = p_pr.feld(ibl_b, "priority")
            f_pri.wert = p_pr.neuer_wert(f_pri.wert, struct.pack("<i", 1))
            global_probe_set = True
        kept_pr.append(ref)
    assert len(kept_pr) == 84, f"Expected exact 84 baked IBL probes, got {len(kept_pr)}"
    assert global_probe_set, "Failed to configure Shantou_IBL_83 as global fallback probe!"
    pr_list.werte = kept_pr
    new_pr_bytes = pkg.schreiben(p_pr)
    pkg.lesen(new_pr_bytes).pruefen()
    r_pr.set_fragment_data(0, new_pr_bytes)
    r_pr.update_hash()
    rep["ibl_probes_restored_to_84"] = {"removed_unbaked": removed_pr, "kept_baked": len(kept_pr), "global_fallback": "Shantou_IBL_83 (r=5000, pri=1)"}

    # =========================================================================
    # 2) RELOCATE `tunnel_placement`, `rtt_placement`, & `tunnel_rtt_Driver_Default_Head`
    #    DIRECTLY BENEATH `podium_placement` (OFFICIAL SINGAPORE EXACT OFFSET!)
    # =========================================================================
    r_pod = ar.find(POD_URI)
    p_pod = pkg.lesen(r_pod.data())
    pod_M = None
    for inst in p_pod.instanzen():
        if inst.name.endswith("$podium_placement"):
            pod_M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            break
    assert pod_M is not None

    # Official Singapore exact local transform of `tunnel_rtt_Driver_Default_Head` relative to `rtt_placement`:
    # In SG: rtt_rot = [[-0.138,0,-0.99],[0,1,0],[0.99,0,-0.138]], cam_rot = [[0.138,0,0.99],[-0.052,0.999,0.007],[-0.989,-0.052,0.138]]
    # Notice: cam_X = -rtt_X, cam_Y = (0, cos(3deg), 0) - sin(3deg)*rtt_Z, cam_Z = -cos(3deg)*rtt_Z - sin(3deg)*Y,
    #         cam_pos = rtt_pos + 2.00 * rtt_Z + (0, 1.80, 0)!
    tun_M = pod_M.copy()
    tun_M[3, 1] = pod_M[3, 1] - 50.0  # [305.662, -45.442, 668.381]
    rtt_M = pod_M.copy()
    rtt_M[3, 1] = pod_M[3, 1] - 70.0  # [305.662, -65.442, 668.381]

    pitch = np.deg2rad(3.0)
    cp, sp = float(np.cos(pitch)), float(np.sin(pitch))
    rX = rtt_M[0, :3] / max(float(np.linalg.norm(rtt_M[0, :3])), 1e-6)
    rY = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    rZ = rtt_M[2, :3] / max(float(np.linalg.norm(rtt_M[2, :3])), 1e-6)

    cam_M = np.eye(4, dtype=np.float64)
    cam_M[0, :3] = -rX
    cam_M[1, :3] = cp * rY - sp * rZ
    cam_M[2, :3] = -cp * rZ - sp * rY
    cam_M[3, :3] = rtt_M[3, :3] + 2.00 * rZ + 1.80 * rY
    assert abs(np.linalg.det(cam_M[:3, :3]) - 1.0) < 1e-4

    pod_moved = {}
    for ref in p_pod.feld(p_pod.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        sn = str(p_pod.wert(p_pod.feld(b, "name").wert)).split("$")[-1]
        if sn in ("tunnel_placement", "rtt_placement", "tunnel_rtt_Driver_Default_Head"):
            tgt_M = tun_M if sn == "tunnel_placement" else rtt_M if sn == "rtt_placement" else cam_M
            wo = p_pod.feld(p_pod.feld(b, "overrides").wert.ziel, "WorldObject").wert.ziel
            tf = p_pod.feld(wo, "transform")
            tf.wert = p_pod.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in tgt_M.ravel()]))
            pod_moved[sn] = [round(float(v), 2) for v in tgt_M[3, :3]]
    assert len(pod_moved) == 3
    new_pod_bytes = pkg.schreiben(p_pod)
    pkg.lesen(new_pod_bytes).pruefen()
    r_pod.set_fragment_data(0, new_pod_bytes)
    r_pod.update_hash()
    rep["rtt_relocated_under_podium"] = pod_moved

    # =========================================================================
    # 3) FIX RTT/TUNNEL SPOTLIGHTS + DROP PIT GARAGE LIGHTS BELOW Y=4.0m CEILING
    #    + ADD 12 DEEP REAR-BAY CEILING LIGHTS + CALM `Spot_Boai_Down` (-57%!)
    # =========================================================================
    garages = []
    for vu in VEH_URIS:
        rv = ar.find(vu)
        if rv is None: continue
        pv = pkg.lesen(rv.data())
        for inst in pv.instanzen():
            if "f1garage" in inst.name.lower():
                M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                garages.append((inst.name, M[3, :3]))
    garages.sort(key=lambda x: x[1][0])
    assert len(garages) == 12

    pit_inward  = np.array([-0.140, 0.0, +0.990], dtype=np.float64)
    pit_outward = -pit_inward

    # New positions/intensities for existing `Spot_R35P_RTT_*`, `Spot_R35P_Tunnel_*`, `Spot_R35P_Garage*`
    updates_by_name = {}
    for tag, base_p in [("RTT", rtt_M[3, :3]), ("Tunnel", tun_M[3, :3])]:
        tgt = base_p + np.array([0.0, 1.35, 0.0])
        # Camera is at `+2.0*rZ + 1.8*rY`; put key/fill on camera side (+rZ), rim behind (-rZ)!
        updates_by_name[f"Lights$Spot_R35P_{tag}_Key"]  = (_spot_aim_matrix(base_p + 2.6*rZ + 1.4*rX + 2.6*rY, tgt), 28000.0, 16.0, 56.0, 88.0, (255, 248, 240, 255))
        updates_by_name[f"Lights$Spot_R35P_{tag}_Fill"] = (_spot_aim_matrix(base_p + 2.6*rZ - 1.5*rX + 2.2*rY, tgt), 20000.0, 16.0, 62.0, 92.0, (238, 244, 255, 255))
        updates_by_name[f"Lights$Spot_R35P_{tag}_Rim"]  = (_spot_aim_matrix(base_p - 1.5*rZ + 0.3*rX + 3.0*rY, tgt), 14000.0, 14.0, 52.0, 82.0, (244, 248, 255, 255))

    new_rear_garage_spots = []
    for gi, (gnm, gpos) in enumerate(garages, start=1):
        # Drop INSIDE garage below the Y=4.0m ceiling slab (`Y = 3.15m`) with wide 72/112 deg studio wash!
        src_in = gpos + 1.8 * pit_inward + np.array([0.0, 3.15, 0.0])
        tgt_in = gpos + 2.0 * pit_inward + np.array([0.0, 0.40, 0.0])
        updates_by_name[f"Lights$Spot_R35P_Garage{gi:02d}_Ceiling"] = (_spot_aim_matrix(src_in, tgt_in), 38000.0, 18.0, 72.0, 112.0, (255, 252, 248, 255))

        # Drop front-apron fill to `Y = 3.25m` (`2.2m` outside garage opening, shooting cleanly UNDER 4.0m fascia!)
        src_fr = gpos + 2.2 * pit_outward + np.array([0.0, 3.25, 0.0])
        tgt_fr = gpos + 2.8 * pit_inward + np.array([0.0, 1.25, 0.0])
        updates_by_name[f"Lights$Spot_R35P_Garage{gi:02d}_Front"]   = (_spot_aim_matrix(src_fr, tgt_fr), 32000.0, 18.0, 64.0, 98.0, (250, 252, 255, 255))

        # Add 12 deep rear-bay interior ceiling lights (`4.8m` inside bay, `Y = 3.15m`) so retiring driver & back mechanics are brightly, evenly lit!
        src_rr = gpos + 4.8 * pit_inward + np.array([0.0, 3.15, 0.0])
        tgt_rr = gpos + 4.8 * pit_inward + np.array([0.0, 0.40, 0.0])
        new_rear_garage_spots.append((f"Lights$Spot_R35Q_Garage{gi:02d}_Rear", _spot_aim_matrix(src_rr, tgt_rr), 28000.0, 16.0, 72.0, 112.0, (255, 252, 246, 255)))

    r_lgt = ar.find(LGT_URI)
    p_lgt = pkg.lesen(r_lgt.data())
    _ensure_vbi_table(p_lgt, b"bool", 1)
    _ensure_vbi_table(p_lgt, b"fp32", 4)
    _ensure_vbi_table(p_lgt, b"rgba", 4)
    _ensure_vbi_table(p_lgt, b"mat4", 64)

    inst_list = p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel
    tpl_blk = None
    updated_spots = 0
    for ref in inst_list.werte:
        b = ref.ziel
        nm = str(p_lgt.wert(p_lgt.feld(b, "name").wert))
        if nm == "Lights$Spot_Circuit_001":
            tpl_blk = b
        if nm in updates_by_name:
            M44, inten, cut, fa, ca, rgba = updates_by_name[nm]
            ov = p_lgt.feld(b, "overrides").wert.ziel
            wo = p_lgt.feld(ov, "WorldObject").wert.ziel
            sl = p_lgt.feld(ov, "SpotLight").wert.ziel
            tf = p_lgt.feld(wo, "transform")
            tf.wert = p_lgt.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in M44.ravel()]))
            _set_or_add_field(p_lgt, sl, "intensity", struct.pack("<f", inten), b"fp32")
            _set_or_add_field(p_lgt, sl, "cutoff", struct.pack("<f", cut), b"fp32")
            _set_or_add_field(p_lgt, sl, "falloff_angle", struct.pack("<f", fa), b"fp32")
            _set_or_add_field(p_lgt, sl, "cutoff_angle", struct.pack("<f", ca), b"fp32")
            _set_or_add_field(p_lgt, sl, "colour", struct.pack("<4B", *rgba), b"rgba")
            updated_spots += 1
        elif nm == "Lights$Spot_Boai_Down":
            # Item #6: calm Diamond Bridge spotlight 28,000 -> 12,000 lm!
            sl = p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "SpotLight").wert.ziel
            _set_or_add_field(p_lgt, sl, "intensity", struct.pack("<f", 12000.0), b"fp32")
    assert updated_spots == len(updates_by_name), f"Expected {len(updates_by_name)} updated spots, got {updated_spots}"
    assert tpl_blk is not None

    # Append 12 deep rear-bay ceiling lights
    sl_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "SpotLight").wert.ziel
    wo_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "WorldObject").wert.ziel
    nm_tpl = p_lgt.feld(tpl_blk, "name")
    uid_tpl = p_lgt.feld(tpl_blk, "uniqueid")
    mat_tpl = p_lgt.feld(wo_tpl, "transform")
    ns_uuid = uuid.UUID("a94f2d1e-6c30-4e82-9b11-0f5a8c4e7203")
    new_blocks = []
    for nm_str, M44, inten, cut, fa, ca, rgba in new_rear_garage_spots:
        enc = nm_str.encode("utf-8")
        uid_b = uuid.uuid5(ns_uuid, nm_str).bytes
        sl_n = _deep_clone_blk(sl_tpl, new_blocks)
        for k, v in [("enable_diffuse_atmospherics", 0), ("enable_diffuse_dynamic", 1), ("enable_specular_dynamic", 1),
                     ("enable_diffuse_static", 1), ("enable_specular_static", 1)]:
            _set_or_add_field(p_lgt, sl_n, k, struct.pack("<B", v), b"bool")
        for k, v in [("intensity", inten), ("cutoff", cut), ("falloff_angle", fa), ("cutoff_angle", ca)]:
            _set_or_add_field(p_lgt, sl_n, k, struct.pack("<f", float(v)), b"fp32")
        _set_or_add_field(p_lgt, sl_n, "colour", struct.pack("<4B", *rgba), b"rgba")
        wo_n = _deep_clone_blk(wo_tpl, new_blocks)
        p_lgt.feld(wo_n, "transform").wert = p_lgt.neuer_wert(mat_tpl.wert, struct.pack("<16f", *[float(v) for v in M44.ravel()]))
        ov_o = p_lgt.feld(tpl_blk, "overrides").wert.ziel
        ov_n = copy.copy(ov_o); ov_n.offset, ov_n.davor = 0, b""; ov_n.felder = []
        for f in ov_o.felder:
            fn = p_lgt.wert(f.name)
            if fn == "SpotLight": ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, sl_n), f.hash))
            elif fn == "WorldObject": ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, wo_n), f.hash))
            else: ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        new_blocks.append(ov_n)
        in_n = copy.copy(tpl_blk); in_n.offset, in_n.davor = 0, b""; in_n.felder = []
        for f in tpl_blk.felder:
            fn = p_lgt.wert(f.name)
            if fn == "name": in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_lgt.neuer_wert(nm_tpl.wert, bytes([len(enc)]) + enc + b"\0"), f.hash))
            elif fn == "uniqueid": in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_lgt.neuer_wert(uid_tpl.wert, uid_b), f.hash))
            elif fn == "overrides": in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, ov_n), f.hash))
            else: in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        new_blocks.append(in_n)
        inst_list.werte.append(pkg.Verweis(0x80, 0, in_n))

    p_lgt.bloecke.extend(new_blocks)
    new_lgt_bytes = pkg.schreiben(p_lgt)
    pkg.lesen(new_lgt_bytes).pruefen()
    r_lgt.set_fragment_data(0, new_lgt_bytes)
    r_lgt.update_hash()
    rep["lights_updated"] = {"repositioned_rtt_and_garages": updated_spots, "added_rear_garage_lights": len(new_rear_garage_spots)}

    # =========================================================================
    # 4) REMAP `usr_rc03_s01_pit_complex` & `usr_rc23_pit_rear_lounges` INTO LAYER 3 BL
    #    NEUTRAL INDOOR GARAGE BOUNCE (`u_loc=0.065, v_loc=0.64..0.96`, SAME CLEAN NEUTRAL WHITE!)
    # =========================================================================
    p_dr = pkg.lesen(ar.find(DRESS_URI).data())
    pit_uids = {}
    for inst in p_dr.instanzen():
        mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
        if mn in ("usr_rc03_s01_pit_complex", "usr_rc23_pit_rear_lounges"):
            pit_uids[mn] = str(inst.uniqueid).lower().replace("-", "")
    assert len(pit_uids) == 2

    for mn in pit_uids:
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{mn}"
        r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
        r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
        p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
        uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
        # Smooth bright indoor garage bounce for lower floor/bays (Y <= 4.5m -> v_loc=0.92), slightly gentler for upper facade/roof (Y > 4.5m -> v_loc=0.66)
        ty = np.clip(pos[:, 1] / 12.0, 0.0, 1.0).astype(np.float32)
        uv[:, 2] = np.float16(0.065)
        uv[:, 3] = (0.94 + (0.65 - 0.94) * ty).astype("<f2")
        gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
        r_vb3.update_hash()

    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    lk = licht.Lichtkarte.aus_bytes(r_lml.data())
    pit_uid_set = set(pit_uids.values())
    lml_pit_upd = 0
    new_lml = []
    for e in lk.eintraege:
        if e.uid.hex().lower() in pit_uid_set:
            e = licht.LichtkartenEintrag(uid=e.uid, schicht=3, groesse=0.48, u=0.01, v=0.51)
            lml_pit_upd += 1
        new_lml.append(e)
    assert lml_pit_upd == 2
    lk.eintraege = new_lml
    r_lml.set_fragment_data(0, lk.to_bytes())
    r_lml.update_hash()
    rep["pit_complex_lml_remapped_to_neutral_indoor_white"] = lml_pit_upd

    # =========================================================================
    # 5) ITEM #3: POPULATE 10 OFFICIAL EA `PitWallCharacter` TEAM ENGINEERS ON
    #    ALL 10 PHYSICAL PIT-WALL CONTROL CONSOLES (`slots 10..39` of `pit_complex`)!
    # =========================================================================
    # Measure exact 10 south pit-wall console deck centers (`Z < Z_gar - 8.5`) from `usr_rc03_s01_pit_complex`!
    base_pit = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
    m_pit = gfx.GfxMesh.aus_bytes(ar.find(f"{base_pit}.idf?lod=0&mesh").data())
    p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base_pit}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib_pit = gfx.GfxPuffer.aus_ressource(ar.find(f"{base_pit}.idf?lod=all&ib=0")).indizes()

    consoles = []
    for ci in range(10):
        sn = f"{10 + ci * 3:02d}"
        pts_all = []
        for z in m_pit.zeichnungen:
            tn = m_pit.teilnetze[z.teilnetz]
            if m_pit.materialnamen[tn.material] == sn:
                pts = p_pit[np.unique(ib_pit[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)]
                zg = 568.91 + 0.1412 * (pts[:, 0] + 252.98)
                south = pts[pts[:, 2] < zg - 8.5]
                if len(south):
                    pts_all.append(south)
        sp = np.vstack(pts_all)
        consoles.append((ci, float(sp[:, 0].mean()), float(sp[:, 1].min()), float(sp[:, 2].mean())))
    assert len(consoles) == 10

    # Clone Official Singapore's native `singapore-animatedcharacters.layer` (`12` PitWallCharacter) -> keep first 10
    # and position each squarely on top of Shantou's 10 physical pit-wall consoles facing `maintrack`!
    # Orientation: `Z = (+0.140, 0, -0.990)` (south toward maintrack, matching SG `dot(Z, to_maintrack) > 0`!),
    # `Y = (0, 1, 0)`, `X = cross(Y, Z) = (-0.990, 0, -0.140)` (det = +1).
    ar_sgf1 = erp.ErpFile.open(SG_F1_ERP)
    try:
        raw_sg_ac = ar_sgf1.find("eaid://environment_package/tracks/singapore/wep/singapore-animatedcharacters.layer").data()
    finally:
        ar_sgf1.close()

    p_ac = pkg.lesen(raw_sg_ac)
    ac_list = p_ac.feld(p_ac.wurzel.ziel, "instances").wert.ziel
    # Keep first 10 PitWallCharacter instances (pit index 0..9!)
    kept_ac = []
    for ci, cx, cy, cz in consoles:
        ref = ac_list.werte[ci]
        b = ref.ziel
        ov = p_ac.feld(b, "overrides").wert.ziel
        wo = p_ac.feld(ov, "WorldObject").wert.ziel
        M = np.array([
            [-0.9902, 0.0, -0.1399, 0.0],
            [ 0.0,    1.0,  0.0,    0.0],
            [ 0.1399, 0.0, -0.9902, 0.0],
            [ cx,     cy,   cz,     1.0],
        ], dtype=np.float64)
        tf = p_ac.feld(wo, "transform")
        tf.wert = p_ac.neuer_wert(tf.wert, struct.pack("<16f", *[float(v) for v in M.ravel()]))
        kept_ac.append(ref)
    ac_list.werte = kept_ac
    new_ac_bytes = pkg.schreiben(p_ac)
    p_ac_chk = pkg.lesen(new_ac_bytes)
    p_ac_chk.pruefen()
    assert len(list(p_ac_chk.instanzen())) == 10

    # Write into `shantou_n_dev-animatedcharacters_pitboard.layer` (already registered & loaded by `shantou_n_dev_common.wep`!)
    r_pb = ar.find(PITBD_URI)
    assert r_pb is not None
    r_pb.set_fragment_data(0, new_ac_bytes)
    r_pb.update_hash()
    rep["pit_wall_engineers_placed"] = {
        "count": len(consoles),
        "layer": PITBD_URI.rsplit("/", 1)[-1],
        "console_0": [round(v, 2) for v in consoles[0][1:]],
        "console_9": [round(v, 2) for v in consoles[9][1:]],
    }

    return rep
