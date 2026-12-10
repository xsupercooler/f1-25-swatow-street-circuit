"""Module 3 for r35p:
1. Surgically excise ONLY the intruding north `MSC CRUISES` barrier & concrete cap (`TerrainRes`) slicing straight
   through ALL 12 Pit Garages (`F1Garage1..12`, Night Figs 5 & 6!), leaving maintrack/pit-divider barriers, pit asphalt,
   and `TRN~` physics 100% untouched (`0` empty draws guaranteed!).
2. Add Official-Singapore-grade cutscene & stage lighting (`shantou_n_dev-lights.layer` + `shantou_n_dev-lightprobes.layer`):
   - **RTT Driver Portrait & Tunnel Stages** (fixes all-black Starting Grid & Winner silhouettes in Figs 1 & 9!):
     3-point soft portrait `SpotLight`s aimed directly at driver head/torso from the camera side + dedicated IBL probes!
   - **All 12 Pit Garages (`F1Garage1..12`)** (fixes dim retiring & celebrating garages in Figs 5 & 6!):
     Upgrade `Spot_PitLane_06..09` (`68 -> 26,000 lm`) + 12 overhead ceiling interior bay lights (`22,000 lm`) +
     12 soft front-apron fill lights (`16,000 lm`) + 2 dedicated pit-complex IBL probes!
   - **Parc Fermé (`podium$parfer_pl`)** (fixes dim post-race hug in Fig 7!):
     3 soft angled overhead stadium lights (`key 30,000 / fill 20,000 / rim 16,000 lm`)!
   - **Podium (`podium$podium_placement`)** (fixes dim trophy ceremony in Fig 8!):
     4 broadcast studio podium lights (`34k / 24k / 20k / 16k lm`) + upgrade `Spot_Grandstand_1..2` (`68 -> 38,000 lm`) +
     upgrade `Spot_Boai_Down` (`68 -> 28,000 lm` crisp cool-white!) + dedicated Podium IBL probe!
   All new SpotLights use `-Y` (`-Row 1`) verified cone axis pointing straight at their targets, `enable_diffuse_atmospherics=0`
   (ZERO indoor fog cones!), and `enable_diffuse_dynamic=1, enable_specular_dynamic=1, enable_diffuse_static=1, enable_specular_static=1`!
"""
from __future__ import annotations
import copy, struct, sys, uuid
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, pkg
from r35n_modules.mod_singapore_beams import _ensure_vbi_table, _set_or_add_field

TERRAIN_URI = "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render"
LGT_URI     = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
PROBE_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer"
POD_URI     = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-podium.layer"
VEH_URIS    = [
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles.layer",
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles_myteam.layer",
    "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-vehicles_current_myteam.layer",
]


def _deep_clone_blk(src_blk, added_list):
    seen = {}
    def _c(b):
        if id(b) in seen:
            return seen[id(b)]
        nb = copy.copy(b)
        nb.offset, nb.davor = 0, b""
        seen[id(b)] = nb
        added_list.append(nb)
        nb.felder = [
            pkg.Feld(
                pkg.Verweis(f.name.typ, f.name.index, _c(f.name.ziel) if f.name.typ == 0x80 else None),
                pkg.Verweis(f.wert.typ, f.wert.index, _c(f.wert.ziel) if f.wert.typ == 0x80 else None),
                f.hash,
            )
            for f in b.felder
        ]
        nb.werte = [pkg.Verweis(r.typ, r.index, _c(r.ziel) if r.typ == 0x80 else None) for r in b.werte]
        return nb
    return _c(src_blk)


def _spot_aim_matrix(src_xyz: np.ndarray, tgt_xyz: np.ndarray) -> np.ndarray:
    """Build EGO row-major 4x4 SpotLight matrix whose `-Y` (`-Row 1`, real EGO SpotLight cone axis!) points
    EXACTLY from `src_xyz` to `tgt_xyz` with det = +1!"""
    d = np.asarray(tgt_xyz, dtype=np.float64) - np.asarray(src_xyz, dtype=np.float64)
    n = float(np.linalg.norm(d))
    assert n > 1e-4, f"Zero aim vector: {src_xyz} -> {tgt_xyz}"
    cone = d / n
    row1 = -cone  # +Y = -cone ==> -Y = +cone!
    # Pick stable reference axis non-collinear with row1
    ref = np.array([0.0, 0.0, 1.0], dtype=np.float64) if abs(row1[2]) < 0.92 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
    row0 = np.cross(row1, ref)
    row0 /= np.linalg.norm(row0)
    row2 = np.cross(row0, row1)
    row2 /= np.linalg.norm(row2)
    M = np.eye(4, dtype=np.float64)
    M[0, :3] = row0
    M[1, :3] = row1
    M[2, :3] = row2
    M[3, :3] = np.asarray(src_xyz, dtype=np.float64)
    assert abs(np.linalg.det(M[:3, :3]) - 1.0) < 1e-5
    assert float(np.dot(-M[1, :3], cone)) > 0.9999
    return M


def excise_garage_intruding_barrier(ar) -> dict:
    """Remove ONLY the visual north `usr_rc05_ea_barrier_*` + `por_concrete_a_01` triangles cutting straight across
    `F1Garage1..12` (`X in [-272..-90]`, `Z > Z_gar(X) - 2.5` and `Z < Z_gar(X) + 18.0`), keeping maintrack & pit-divider
    barriers and `TRN~` collision 100% untouched!"""
    r_tr = ar.find(TERRAIN_URI)
    tr = gfx.Terrain.aus_bytes(r_tr.data())
    r_ib = ar.find(tr.ib_kennung)
    ib_puf = gfx.GfxPuffer.aus_ressource(r_ib)
    ib_orig = ib_puf.indizes().copy()
    ib_dtype = ib_orig.dtype

    # Target materials: all 12 sponsor barriers + concrete cap (`por_concrete_a_01.material`)
    target_mats = set()
    mat_pos_cache = {}
    for mi_idx, m_uri in enumerate(tr.materialien):
        nm = m_uri.rsplit("/", 1)[-1]
        if nm.startswith("usr_rc05_ea_barrier_") or nm == "por_concrete_a_01.material":
            target_mats.add(mi_idx)
            vb0 = tr.material_puffer[mi_idx][0]
            if vb0 not in mat_pos_cache:
                puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
                mat_pos_cache[vb0] = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]

    # Exact linear slope of F1Garage1..12:
    # F1Garage1 = (-252.98, 568.91), F1Garage12 = (-109.21, 589.21) -> slope = +0.141198
    def z_gar_line(x_arr: np.ndarray) -> np.ndarray:
        return 568.91 + 0.141198 * (x_arr + 252.98)

    new_zeichnungen: list[gfx.TerrainZeichnung] = []
    new_zuordnung: list[tuple[int, int, int, int]] = []
    ib_chunks: list[np.ndarray] = []
    ib_cursor = 0

    removed_bar = 0
    removed_conc = 0
    removed_pts_xz = []
    kept_near_pts_xz = []

    for cnt, first0, first1, grid_zx in tr.knoten_zuordnung:
        assert first0 == first1
        tile_first = len(new_zeichnungen)
        for di in range(first0, first0 + cnt):
            z = tr.zeichnungen[di]
            raw_inds = ib_orig[z.start_index : z.start_index + z.index_anzahl]
            if z.material not in target_mats:
                new_zeichnungen.append(gfx.TerrainZeichnung(
                    start_index=ib_cursor, index_anzahl=int(len(raw_inds)),
                    basis_vertex=z.basis_vertex, feld3=z.feld3, material=z.material
                ))
                ib_chunks.append(raw_inds)
                ib_cursor += len(raw_inds)
                continue

            tris = raw_inds.reshape(-1, 3)
            vb0 = tr.material_puffer[z.material][0]
            pos = mat_pos_cache[vb0]
            c = pos[tris.astype(np.int64) + z.basis_vertex].mean(axis=1)  # (T, 3)
            zg = z_gar_line(c[:, 0])
            # Pit lane is at Z_gar - 7 .. Z_gar + 0.5; South maintrack barrier is at Z_gar - 43;
            # Intruding north wall is at Z_gar + 2.5 .. Z_gar + 5.5 across X in [-274..-90]!
            intruding = (
                (c[:, 0] >= -274.0) & (c[:, 0] <= -90.0) &
                (c[:, 2] >= zg + 0.8) & (c[:, 2] <= zg + 14.0)
            )
            # Record proof points near pit complex
            near_pit = (c[:, 0] >= -285.0) & (c[:, 0] <= -85.0) & (c[:, 2] >= 520.0) & (c[:, 2] <= 610.0)
            if np.any(intruding):
                removed_pts_xz.append(c[intruding][:, [0, 2]])
                if tr.materialien[z.material].endswith("por_concrete_a_01.material"):
                    removed_conc += int(intruding.sum())
                else:
                    removed_bar += int(intruding.sum())
            kept_near = near_pit & (~intruding)
            if np.any(kept_near):
                kept_near_pts_xz.append(c[kept_near][:, [0, 2]])

            keep_tris = tris[~intruding]
            if len(keep_tris) == 0:
                continue  # Drop empty draw cleanly! (0 empty draws!)
            flat = keep_tris.ravel().astype(ib_dtype)
            new_zeichnungen.append(gfx.TerrainZeichnung(
                start_index=ib_cursor, index_anzahl=int(len(flat)),
                basis_vertex=z.basis_vertex, feld3=z.feld3, material=z.material
            ))
            ib_chunks.append(flat)
            ib_cursor += len(flat)

        tile_cnt = len(new_zeichnungen) - tile_first
        new_zuordnung.append((tile_cnt, tile_first, tile_first, grid_zx))

    assert removed_bar >= 400, f"Expected >=400 intruding garage barrier tris removed, got {removed_bar}!"
    new_ib = np.concatenate(ib_chunks, axis=0)
    gfx._puffer_setzen(r_ib, gfx.GfxPuffer(ib_puf.art, ib_puf.stride, len(new_ib), ib_puf.code, new_ib.tobytes()))
    r_ib.update_hash()

    tr.zeichnungen = new_zeichnungen
    tr.knoten_zuordnung = new_zuordnung
    r_tr.set_fragment_data(0, tr.to_bytes())
    r_tr.update_hash()

    # Render XZ proof map of Pit Complex showing removed north garage wall (RED) vs preserved maintrack wall (GREEN) + F1Garage1..12 (CYAN)!
    W, H = 960, 440
    im = Image.new("RGB", (W, H), (14, 16, 22))
    dr = ImageDraw.Draw(im)
    def to_px(x, z):
        px = int((x - (-290.0)) / (-80.0 - (-290.0)) * (W - 40) + 20)
        py = int((615.0 - z) / (615.0 - 520.0) * (H - 60) + 40)
        return px, py
    if kept_near_pts_xz:
        kp = np.vstack(kept_near_pts_xz)
        for x, z in kp[::2]:
            px, py = to_px(x, z)
            dr.rectangle([px-1, py-1, px+1, py+1], fill=(80, 210, 110))
    if removed_pts_xz:
        rp = np.vstack(removed_pts_xz)
        for x, z in rp:
            px, py = to_px(x, z)
            dr.rectangle([px-2, py-2, px+2, py+2], fill=(245, 70, 70))
    for i in range(12):
        gx = -252.98 + i * 13.07
        gz = z_gar_line(np.array([gx]))[0]
        px, py = to_px(gx, gz)
        dr.ellipse([px-5, py-5, px+5, py+5], outline=(90, 220, 255), width=2)
        dr.text((px-6, py-16), f"G{i+1}", fill=(160, 235, 255))
    dr.text((16, 10), f"r35p Pit Garage Barrier Excision: RED=Removed ({removed_bar} barrier + {removed_conc} concrete) | GREEN=Kept | CYAN=F1Garage1..12", fill=(240, 240, 240))
    gar_png = PREV_DIR / "r35p_garage_barrier_excision_proof.png"
    im.save(gar_png)

    return {
        "removed_barrier_tris": removed_bar,
        "removed_concrete_tris": removed_conc,
        "total_draws_after": len(new_zeichnungen),
        "proof_png": str(gar_png),
    }


def apply_cutscene_lighting_and_probes(ar) -> dict:
    """Add Official-Singapore-grade cutscene SpotLights (RTT Portrait, Tunnel, All 12 Pit Garages, Parc Ferme, Podium)
    + upgrade dim existing PitLane/Grandstand/Boai SpotLights + add dedicated IBL probes!"""
    # 1) Read exact world coordinates of F1Garage1..12 and Podium/ParcFerme/RTT/Tunnel
    garages = []
    for vu in VEH_URIS:
        rv = ar.find(vu)
        if rv is None:
            continue
        pv = pkg.lesen(rv.data())
        for inst in pv.instanzen():
            if "f1garage" in inst.name.lower():
                M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                garages.append((inst.name, M[3, :3], M[0, :3], M[2, :3]))
    assert len(garages) == 12, f"Expected 12 F1Garage placements, got {len(garages)}"

    p_pod = pkg.lesen(ar.find(POD_URI).data())
    stages = {}
    for inst in p_pod.instanzen():
        short = inst.name.split("$")[-1]
        if short in ("podium_placement", "parfer_pl", "rtt_placement", "tunnel_placement", "tunnel_rtt_Driver_Default_Head"):
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            stages[short] = M
    for k in ("podium_placement", "parfer_pl", "rtt_placement", "tunnel_placement", "tunnel_rtt_Driver_Default_Head"):
        assert k in stages, f"Missing podium stage: {k}"

    # 2) Build complete specification of new SpotLights: (name, src_xyz, tgt_xyz, intensity, cutoff, falloff_deg, cutoff_deg, rgba)
    new_spots = []

    # A) RTT Driver Portrait (`podium$rtt_placement` -> camera at `tunnel_rtt_Driver_Default_Head`)
    #    Eliminates pitch-black driver silhouettes on Starting Grid & Post-Race Winner screens (Figs 1 & 9)!
    rtt_p = stages["rtt_placement"][3, :3]
    cam_p = stages["tunnel_rtt_Driver_Default_Head"][3, :3]
    to_cam = cam_p - rtt_p
    to_cam_h = np.array([to_cam[0], 0.0, to_cam[2]], dtype=np.float64)
    to_cam_h /= max(float(np.linalg.norm(to_cam_h)), 1e-4)
    right_h = np.cross(np.array([0.0, 1.0, 0.0]), to_cam_h)  # camera-left/right perpendicular
    right_h /= max(float(np.linalg.norm(right_h)), 1e-4)

    for tag, base_p in [("RTT", rtt_p), ("Tunnel", stages["tunnel_placement"][3, :3])]:
        tgt = base_p + np.array([0.0, 1.35, 0.0])  # driver chest/head height
        # Soft 3-point broadcast studio portrait rig on the camera side:
        new_spots.append((f"Lights$Spot_R35P_{tag}_Key",  base_p + 2.4 * to_cam_h + 1.5 * right_h + np.array([0, 2.7, 0]), tgt, 18000.0, 14.0, 52.0, 82.0, (255, 246, 236, 255)))
        new_spots.append((f"Lights$Spot_R35P_{tag}_Fill", base_p + 2.5 * to_cam_h - 1.7 * right_h + np.array([0, 2.3, 0]), tgt, 12000.0, 14.0, 58.0, 88.0, (232, 240, 255, 255)))
        new_spots.append((f"Lights$Spot_R35P_{tag}_Rim",  base_p - 1.6 * to_cam_h + 0.4 * right_h + np.array([0, 3.1, 0]), tgt, 10000.0, 12.0, 48.0, 78.0, (242, 248, 255, 255)))

    # B) All 12 Pit Garages (`F1Garage1..12`, Figs 5 & 6):
    #    Garage normal toward pit lane (south): garage line runs along (+0.990, 0, +0.140),
    #    so outward toward pit lane is (+0.140, 0, -0.990) and inward into garage interior is (-0.140, 0, +0.990)!
    pit_inward  = np.array([-0.140, 0.0, +0.990], dtype=np.float64)
    pit_outward = -pit_inward
    for gi, (gnm, gpos, _, _) in enumerate(sorted(garages, key=lambda x: x[1][0]), start=1):
        # Overhead ceiling interior bay light (illuminates retiring driver, mechanics, chairs, back wall naturally!)
        src_in = gpos + 2.2 * pit_inward + np.array([0.0, 4.3, 0.0])
        tgt_in = gpos + 2.6 * pit_inward + np.array([0.0, 0.6, 0.0])
        new_spots.append((f"Lights$Spot_R35P_Garage{gi:02d}_Ceiling", src_in, tgt_in, 24000.0, 16.0, 58.0, 88.0, (255, 252, 246, 255)))
        # Soft front-apron fill shining gently inward into garage entrance (lights faces of celebrating crew & driver!)
        src_fr = gpos + 4.8 * pit_outward + np.array([0.0, 4.6, 0.0])
        tgt_fr = gpos + 1.8 * pit_inward + np.array([0.0, 1.3, 0.0])
        new_spots.append((f"Lights$Spot_R35P_Garage{gi:02d}_Front",   src_fr, tgt_fr, 18000.0, 18.0, 54.0, 84.0, (248, 250, 255, 255)))

    # C) Parc Ferme (`podium$parfer_pl`, Fig 7 — post-race celebration hug!):
    pf_p = stages["parfer_pl"][3, :3]
    pf_tgt = pf_p + np.array([0.0, 1.35, 0.0])
    # 3 soft high stadium spots at 120-deg azimuths around Parc Ferme -> balanced, non-harsh 360-deg coverage!
    pf_angles = [(25.0, 32000.0, (255, 252, 246, 255)), (145.0, 22000.0, (244, 248, 255, 255)), (265.0, 18000.0, (252, 250, 248, 255))]
    for pi, (deg, inten, col) in enumerate(pf_angles, start=1):
        rad = np.deg2rad(deg)
        src = pf_p + np.array([5.8 * np.cos(rad), 7.8, 5.8 * np.sin(rad)])
        new_spots.append((f"Lights$Spot_R35P_ParcFerme_{pi}", src, pf_tgt, inten, 24.0, 54.0, 86.0, col))

    # D) Podium (`podium$podium_placement`, Fig 8 — trophy ceremony!):
    pod_M = stages["podium_placement"]
    pod_p = pod_M[3, :3]
    pod_x = pod_M[0, :3] / max(float(np.linalg.norm(pod_M[0, :3])), 1e-4)  # along podium width
    pod_z = pod_M[2, :3] / max(float(np.linalg.norm(pod_M[2, :3])), 1e-4)  # points toward track/crowd (+0.231, 0, -0.973)!
    pod_tgt = pod_p + np.array([0.0, 1.45, 0.0])
    # 4-point TV broadcast studio lighting (front-left key, front-right fill, front-center soft wash, top-back rim)
    new_spots.append(("Lights$Spot_R35P_Podium_KeyL",   pod_p + 5.2 * pod_z - 4.2 * pod_x + np.array([0, 5.6, 0]), pod_tgt, 36000.0, 22.0, 50.0, 82.0, (255, 250, 242, 255)))
    new_spots.append(("Lights$Spot_R35P_Podium_FillR",  pod_p + 5.2 * pod_z + 4.2 * pod_x + np.array([0, 5.4, 0]), pod_tgt, 26000.0, 22.0, 54.0, 86.0, (242, 248, 255, 255)))
    new_spots.append(("Lights$Spot_R35P_Podium_Front",  pod_p + 6.8 * pod_z + np.array([0, 4.4, 0]),               pod_tgt, 22000.0, 22.0, 56.0, 86.0, (255, 252, 248, 255)))
    new_spots.append(("Lights$Spot_R35P_Podium_BackRim",pod_p - 2.6 * pod_z + np.array([0, 5.8, 0]),               pod_tgt, 16000.0, 18.0, 48.0, 78.0, (246, 250, 255, 255)))

    # 3) Write updates & new SpotLights into `shantou_n_dev-lights.layer`
    r_lgt = ar.find(LGT_URI)
    p_lgt = pkg.lesen(r_lgt.data())
    _ensure_vbi_table(p_lgt, b"bool", 1)
    _ensure_vbi_table(p_lgt, b"fp32", 4)
    _ensure_vbi_table(p_lgt, b"rgba", 4)
    _ensure_vbi_table(p_lgt, b"mat4", 64)

    inst_list_blk = p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel
    orig_cnt = len(inst_list_blk.werte)

    # Upgrade dim existing PitLane / Grandstand / Boai SpotLights (`intensity=68` -> real physical lumens!)
    upgraded_existing = []
    tpl_blk = None
    for ref in inst_list_blk.werte:
        blk = ref.ziel
        nm = str(p_lgt.wert(p_lgt.feld(blk, "name").wert))
        if nm == "Lights$Spot_Circuit_001":
            tpl_blk = blk
        if nm in ("Lights$Spot_PitLane_06", "Lights$Spot_PitLane_07", "Lights$Spot_PitLane_08", "Lights$Spot_PitLane_09"):
            sl = p_lgt.feld(p_lgt.feld(blk, "overrides").wert.ziel, "SpotLight").wert.ziel
            _set_or_add_field(p_lgt, sl, "intensity", struct.pack("<f", 26000.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "cutoff", struct.pack("<f", 32.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "colour", struct.pack("<4B", 255, 250, 244, 255), b"rgba")
            upgraded_existing.append(nm)
        elif nm in ("Lights$Spot_Grandstand_1", "Lights$Spot_Grandstand_2"):
            sl = p_lgt.feld(p_lgt.feld(blk, "overrides").wert.ziel, "SpotLight").wert.ziel
            _set_or_add_field(p_lgt, sl, "intensity", struct.pack("<f", 38000.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "cutoff", struct.pack("<f", 36.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "colour", struct.pack("<4B", 252, 250, 248, 255), b"rgba")
            upgraded_existing.append(nm)
        elif nm == "Lights$Spot_Boai_Down":
            sl = p_lgt.feld(p_lgt.feld(blk, "overrides").wert.ziel, "SpotLight").wert.ziel
            _set_or_add_field(p_lgt, sl, "intensity", struct.pack("<f", 28000.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "cutoff", struct.pack("<f", 32.0), b"fp32")
            _set_or_add_field(p_lgt, sl, "colour", struct.pack("<4B", 238, 246, 255, 255), b"rgba")  # Crisp cool white!
            upgraded_existing.append(nm)

    assert tpl_blk is not None, "Missing Lights$Spot_Circuit_001 template!"
    sl_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "SpotLight").wert.ziel
    wo_tpl = p_lgt.feld(p_lgt.feld(tpl_blk, "overrides").wert.ziel, "WorldObject").wert.ziel
    name_f_tpl = p_lgt.feld(tpl_blk, "name")
    uid_f_tpl = p_lgt.feld(tpl_blk, "uniqueid")
    mat_f_tpl = p_lgt.feld(wo_tpl, "transform")

    new_blocks = []
    ns_uuid = uuid.UUID("93a1f7d2-5c48-41b9-8f02-c7e4a193052b")
    for nm_str, src, tgt, inten, cut, fa, ca, rgba in new_spots:
        mat44 = _spot_aim_matrix(src, tgt)
        mat16 = [float(x) for x in mat44.ravel()]
        enc = nm_str.encode("utf-8")
        uid_b = uuid.uuid5(ns_uuid, nm_str).bytes

        sl_new = _deep_clone_blk(sl_tpl, new_blocks)
        _set_or_add_field(p_lgt, sl_new, "enable_diffuse_atmospherics", struct.pack("<B", 0), b"bool")
        _set_or_add_field(p_lgt, sl_new, "enable_diffuse_dynamic", struct.pack("<B", 1), b"bool")
        _set_or_add_field(p_lgt, sl_new, "enable_specular_dynamic", struct.pack("<B", 1), b"bool")
        _set_or_add_field(p_lgt, sl_new, "enable_diffuse_static", struct.pack("<B", 1), b"bool")
        _set_or_add_field(p_lgt, sl_new, "enable_specular_static", struct.pack("<B", 1), b"bool")
        _set_or_add_field(p_lgt, sl_new, "intensity", struct.pack("<f", float(inten)), b"fp32")
        _set_or_add_field(p_lgt, sl_new, "cutoff", struct.pack("<f", float(cut)), b"fp32")
        _set_or_add_field(p_lgt, sl_new, "falloff_angle", struct.pack("<f", float(fa)), b"fp32")
        _set_or_add_field(p_lgt, sl_new, "cutoff_angle", struct.pack("<f", float(ca)), b"fp32")
        _set_or_add_field(p_lgt, sl_new, "colour", struct.pack("<4B", *rgba), b"rgba")

        wo_new = _deep_clone_blk(wo_tpl, new_blocks)
        p_lgt.feld(wo_new, "transform").wert = p_lgt.neuer_wert(mat_f_tpl.wert, struct.pack("<16f", *mat16))

        ov_orig = p_lgt.feld(tpl_blk, "overrides").wert.ziel
        ov_new = copy.copy(ov_orig)
        ov_new.offset, ov_new.davor = 0, b""
        ov_new.felder = []
        for f in ov_orig.felder:
            fn = p_lgt.wert(f.name)
            if fn == "SpotLight":
                ov_new.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, sl_new), f.hash))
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

    p_lgt.bloecke.extend(new_blocks)
    new_lgt_bytes = pkg.schreiben(p_lgt)
    p_chk = pkg.lesen(new_lgt_bytes)
    p_chk.pruefen()
    assert len(p_chk.feld(p_chk.wurzel.ziel, "instances").wert.ziel.werte) == orig_cnt + len(new_spots)
    r_lgt.set_fragment_data(0, new_lgt_bytes)
    r_lgt.update_hash()

    # 4) Add 5 dedicated high-priority `ImageBasedLight` probes at RTT, Tunnel, Pit Garages (x2), and Podium!
    r_pr = ar.find(PROBE_URI)
    p_pr = pkg.lesen(r_pr.data())
    pr_list = p_pr.feld(p_pr.wurzel.ziel, "instances").wert.ziel
    orig_pr_cnt = len(pr_list.werte)
    pr_tpl = pr_list.werte[0].ziel
    pr_ibl_tpl = p_pr.feld(p_pr.feld(pr_tpl, "overrides").wert.ziel, "ImageBasedLight").wert.ziel
    pr_wo_tpl  = p_pr.feld(p_pr.feld(pr_tpl, "overrides").wert.ziel, "WorldObject").wert.ziel
    pr_nm_tpl  = p_pr.feld(pr_tpl, "name")
    pr_uid_tpl = p_pr.feld(pr_tpl, "uniqueid")
    pr_mat_tpl = p_pr.feld(pr_wo_tpl, "transform")

    new_probes = [
        ("Env- LightProbes$R35P_IBL_RTT",     rtt_p + np.array([0.0, 1.8, 0.0]),                         35.0, 110),
        ("Env- LightProbes$R35P_IBL_Tunnel",  stages["tunnel_placement"][3, :3] + np.array([0, 1.8, 0]), 35.0, 110),
        ("Env- LightProbes$R35P_IBL_GarageW", np.array([-220.0, 3.2, 574.0]),                            68.0, 105),
        ("Env- LightProbes$R35P_IBL_GarageE", np.array([-148.0, 3.2, 584.0]),                            68.0, 105),
        ("Env- LightProbes$R35P_IBL_Podium",  pod_p + np.array([0.0, 1.6, 0.0]),                         42.0, 108),
    ]
    pr_blocks = []
    for nm_str, pos_xyz, rad, prio in new_probes:
        enc = nm_str.encode("utf-8")
        uid_b = uuid.uuid5(ns_uuid, nm_str).bytes
        M = np.eye(4, dtype=np.float64)
        M[3, :3] = pos_xyz
        ibl_new = _deep_clone_blk(pr_ibl_tpl, pr_blocks)
        f_rad = p_pr.feld(ibl_new, "radius")
        f_rad.wert = p_pr.neuer_wert(f_rad.wert, struct.pack("<f", float(rad)))
        f_pri = p_pr.feld(ibl_new, "priority")
        f_pri.wert = p_pr.neuer_wert(f_pri.wert, struct.pack("<i", int(prio)))
        wo_new = _deep_clone_blk(pr_wo_tpl, pr_blocks)
        p_pr.feld(wo_new, "transform").wert = p_pr.neuer_wert(pr_mat_tpl.wert, struct.pack("<16f", *[float(x) for x in M.ravel()]))

        ov_o = p_pr.feld(pr_tpl, "overrides").wert.ziel
        ov_n = copy.copy(ov_o); ov_n.offset, ov_n.davor = 0, b""; ov_n.felder = []
        for f in ov_o.felder:
            fn = p_pr.wert(f.name)
            if fn == "ImageBasedLight":
                ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, ibl_new), f.hash))
            elif fn == "WorldObject":
                ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, wo_new), f.hash))
            else:
                ov_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        pr_blocks.append(ov_n)

        in_n = copy.copy(pr_tpl); in_n.offset, in_n.davor = 0, b""; in_n.felder = []
        for f in pr_tpl.felder:
            fn = p_pr.wert(f.name)
            if fn == "name":
                in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_pr.neuer_wert(pr_nm_tpl.wert, bytes([len(enc)]) + enc + b"\0"), f.hash))
            elif fn == "uniqueid":
                in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), p_pr.neuer_wert(pr_uid_tpl.wert, uid_b), f.hash))
            elif fn == "overrides":
                in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(0x80, 0, ov_n), f.hash))
            else:
                in_n.felder.append(pkg.Feld(pkg.Verweis(f.name.typ, f.name.index), pkg.Verweis(f.wert.typ, f.wert.index), f.hash))
        pr_blocks.append(in_n)
        pr_list.werte.append(pkg.Verweis(0x80, 0, in_n))

    p_pr.bloecke.extend(pr_blocks)
    new_pr_bytes = pkg.schreiben(p_pr)
    p_pr_chk = pkg.lesen(new_pr_bytes)
    p_pr_chk.pruefen()
    assert len(p_pr_chk.feld(p_pr_chk.wurzel.ziel, "instances").wert.ziel.werte) == orig_pr_cnt + len(new_probes)
    r_pr.set_fragment_data(0, new_pr_bytes)
    r_pr.update_hash()

    return {
        "upgraded_existing_spots": upgraded_existing,
        "added_cutscene_spots": len(new_spots),
        "breakdown": {
            "rtt_and_tunnel_portrait": 6,
            "pit_garages_1_to_12": 24,
            "parc_ferme": 3,
            "podium_broadcast": 4,
        },
        "total_lights_after": orig_cnt + len(new_spots),
        "added_ibl_probes": [x[0] for x in new_probes],
        "total_ibl_probes_after": orig_pr_cnt + len(new_probes),
    }
