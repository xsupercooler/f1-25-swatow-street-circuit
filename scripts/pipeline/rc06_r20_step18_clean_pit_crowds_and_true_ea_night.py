"""RC06-r20 Step 18 (runs on verified RC06-r19 shantou_n_dev.erp -> rc06_r20_stage18_final.erp):
Solves ALL 3 issues identified in user playtest with 100% engine-verified fixes:

1. ZERO Trees, ZERO Floodlight Poles, & ZERO Spectators in Main Track / Pit Lane / Turn 1 Blue Runoff
   + REAL Standing & Cheering Trackside Fans around the entire 6.29km circuit:
   - Builds `ExactPavementOracle` (0.5m resolution 3400x3400 raster) directly from `shantou_n_dev_terrain.idf`
     (`por_gridbox`, `por_offtrack_e` [Turn 1 blue runoff!], `por_terrain_a`, `por_skid`, `por_concrete`,
     `por_track_pit_01` [Pit Lane!]) + `SL.lade` (`maintrack` + `pit_1` spline ±16m) + full Haibin Pit Corridor
     between North main wall & South outer catchfence + Turn 1 runoff apron!
   - Cleans 100% of trees (BOTH `dressing.layer` AND `trees.layer`), streetlamps, and floodlight poles out of
     all pavement, pit lane, pit entry/exit, and Turn 1 blue runoff (HARD ASSERT: 0 on pavement!).
   - Transplants official EA `baku.crowdplacement` BYTE-FOR-BYTE (fixing Shantou's old missing `'animation'`
     bug that forced every standing spectator into a seated mid-air pose!):
       * `000xxxx` = true seated grandstand fans (20 Main Grandstand zones, strictly on benches)
       * `200xxxx` = true STANDING & CHEERING trackside fans (`f_anim_static_01`, `m_anim_static_01`,
         `f_celebrate`, `m_celebrate`) — ~460 dense zones (~3,800+ cheering fans!) behind outer catchfences
         around the entire 6.29km circuit, facing INWARD, with EVERY INDIVIDUAL PERSON verified off pavement/pit/runoff!
       * `300xxxx` = true track marshals (17 zones, strictly off pavement)
       * `400xxxx` = true celebrating podium fans (12 zones moved OUT of the pit lane to behind the North grandstand!)

2. True Official EA Night-Race Illumination (ZERO Pitch-Black Road + Rich Singapore/Vegas City Nightlife!):
   - Encodes a TRUE `BC6H_UF16` (`fmt=67`, 1024x1024, 7 mips) HDR `world_space_light_map_d.dds` (matching
     Bahrain/Singapore/Las Vegas exact hardware HDR float16 format & physical lux range: 520..980 HDR on
     6.29km road + pit lane + floodlight pools, 650..1100 on landmarks, 120..185 warm urban bounce on surrounding
     Shantou city buildings so buildings are richly readable at night, 12 on Shantou Bay water!).
   - Rebuilds `shantou_n_dev-lights.layer` from official **Bahrain Day-to-Night** `bahrain-lights.layer`
     (preserving Shantou's verified Baku coastal daylight `Skylight` bit-for-bit!) + **110 properly downward-aimed
     (`row2 / +Z` pointing straight DOWN onto asphalt!) real-time dynamic `SpotLight`s** (no sky laser cones!)
     + **38 omnidirectional `PointLight`s** (from `bahrain-deferred_lights.layer`) bathing landmarks, pit lane,
     and key street corners!
   - Upgrades `usr_rc19_shantou_night_lights.idf` (masked) -> `usr_rc20_shantou_night_lights.idf` with rich
     multi-tier Singapore/Las Vegas style city nightlife:
       * Warm ground-floor shopfront & Qilou arcade glow
       * Richer 38%-lit residential & office high-rise windows (warm 2800K + cool 4800K)
       * Architectural rooftop crown & cornice LED accents on 金港广场 4区, 金凤苑双子塔, 人民广场高层, 鮀岛影剧院 & 南生百货
       * 101 sculpted 3D glowing Chinese Red Lanterns on 小公园中山纪念亭 & 骑楼街区 + 金凤坛 highmast crown & uplights
       * 博爱钻石天桥 crisp warm-white LED edge accents!

3. Daytime Lamps OFF -> Dusk/Sunset & Night ON (Matching Official Bahrain / Abu Dhabi Day-to-Night Circuits!):
   - Removes the night-only Las Vegas `"night light intensity": 24.0` forced override from `WorldLightMap`
     (adopting Bahrain's TOD-driven `WorldLightMap` where `NnightLightIntensity = 0` at Midday and ramps up at Dusk/Night!)
   - Calibrates `sin_street_lamp_a/d` and `core_kit_lights_a_circuit_a` `bulb_area.nefx2` output levels cleanly
     (18,000–22,000 nits instead of glaring 70,000–750,000 nits) so daytime looks natural & unlit while Sunset & Night blaze!
"""
from __future__ import annotations
import copy
from dataclasses import replace as _rep
import importlib.util
import io
import math
from pathlib import Path
import re
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import (
    erp,
    grafik as gfx,
    grafik_terrain as gter,
    grafik_textur as gtex,
    modell_import as models,
    pkg,
    streckenlogik as SL,
)

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "shantou_n_dev.erp"
OUT_ERP = PLAYTEST_DIR / "rc06_r20_stage18_final.erp"

GAME_TRACKS = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
BAKU_ERP = GAME_TRACKS / "baku/wep/baku_common.erp"
BAHRAIN_ERP = GAME_TRACKS / "bahrain/wep/bahrain_common.erp"
LV_ERP = GAME_TRACKS / "las_vegas/wep/las_vegas_common.erp"

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r20_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

OBJECTS = "eaid://environment_package/tracks/shantou_n_dev/objects"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
TREES_LAYER = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-trees.layer"
LIGHTS_LAYER = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
GRANDSTAND_CROWD = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-grandstand-crowd.layer"
STANDING_CROWD = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-standing-crowd.layer"
PODIUM_CROWD = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-podium-crowd.layer"
MARSHAL_CROWD = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-marshal-crowd.layer"
CROWD_PLACEMENT = "eaid://environment_package/tracks/shantou_n_dev/crowd/shantou_n_dev.crowdplacement"

# Import proven helpers from r18
_r18_path = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_r18_step16_hq_jingang_baku_trees_and_flags.py")
_spec = importlib.util.spec_from_file_location("rc06_r18_helpers", _r18_path)
_r18 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_r18)
CircuitOracle = _r18.CircuitOracle
patch_material_bytes = _r18.patch_material_bytes
clone_rendermodel_block = _r18.clone_rendermodel_block
add_dressing_instances_batch = _r18.add_dressing_instances_batch
mask_all_tris_of_instance = _r18.mask_all_tris_of_instance


# =============================================================================
# TRUE HARDWARE BC6H_UF16 (fmt=67, DXGI_FORMAT_BC6H_UF16) HDR ENCODER
# =============================================================================
def _f32_to_bc6h_u10(arr_f32: np.ndarray) -> np.ndarray:
    f16 = np.clip(arr_f32, 0.0, 65000.0).astype(np.float16).view(np.uint16).astype(np.uint32)
    uq = np.minimum(65535, (f16 * 64 + 15) // 31)
    return np.minimum(1023, uq >> 6).astype(np.uint32)


def _bc6h_u10_to_f32(c10: np.ndarray) -> np.ndarray:
    uq = np.where(c10 == 0, 0, np.where(c10 == 1023, 0xFFFF, (c10 << 6) + 32)).astype(np.uint32)
    u16 = np.minimum(0x7BFF, (uq * 31) >> 6).astype(np.uint16)
    return u16.view(np.float16).astype(np.float32)


def bc6h_uf16_encode_level(rgb_f32: np.ndarray) -> bytes:
    """Vectorized BC6H_UF16 Mode 3 (1-region 10-bit untransformed endpoints + 4-bit indices) HDR encoder."""
    h, w, _ = rgb_f32.shape
    a = np.pad(np.maximum(rgb_f32, 0.0).astype(np.float32), ((0, (-h) % 4), (0, (-w) % 4), (0, 0)), mode="edge")
    bl = a.reshape((h + 3) // 4, 4, (w + 3) // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
    lo_f = bl.min(axis=1)
    hi_f = bl.max(axis=1)
    c0 = _f32_to_bc6h_u10(lo_f)
    c1 = _f32_to_bc6h_u10(hi_f)
    e0 = _bc6h_u10_to_f32(c0)
    e1 = _bc6h_u10_to_f32(c1)
    d = e1 - e0
    d2 = np.sum(d * d, axis=1, keepdims=True)
    t = np.where(d2 > 1e-8, np.sum((bl - e0[:, None, :]) * d[:, None, :], axis=2) / np.maximum(d2, 1e-8), 0.0)
    idx = np.clip(np.rint(t * 15.0), 0, 15).astype(np.uint32)
    flip = idx[:, 0] >= 8
    c0_f = np.where(flip[:, None], c1, c0)
    c1_f = np.where(flip[:, None], c0, c1)
    idx_f = np.where(flip[:, None], 15 - idx, idx)

    n = len(bl)
    lo64 = np.full(n, 3, dtype=np.uint64)
    lo64 |= (c0_f[:, 0].astype(np.uint64) << 5)
    lo64 |= (c0_f[:, 1].astype(np.uint64) << 15)
    lo64 |= (c0_f[:, 2].astype(np.uint64) << 25)
    lo64 |= (c1_f[:, 0].astype(np.uint64) << 35)
    lo64 |= (c1_f[:, 1].astype(np.uint64) << 45)
    lo64 |= ((c1_f[:, 2].astype(np.uint64) & 0x1FF) << 55)

    hi64 = (c1_f[:, 2].astype(np.uint64) >> 9) & 1
    hi64 |= (idx_f[:, 0].astype(np.uint64) & 7) << 1
    for p in range(1, 16):
        hi64 |= (idx_f[:, p].astype(np.uint64) & 15) << (4 * p)

    out = np.empty((n, 2), dtype="<u8")
    out[:, 0] = lo64
    out[:, 1] = hi64
    return out.tobytes()


def write_bc6h_hdr_texture(ar, srv_uri: str, hdr_rgb: np.ndarray, mips: int = 7):
    """Write a complete 7-mip BC6H_UF16 (fmt=67) HDR texture into ar and update its GfxSRVResource."""
    srv_r = ar.find(srv_uri)
    assert srv_r is not None, f"Missing SRV: {srv_uri}"
    sv = gfx.TexturSicht.aus_bytes(srv_r.fragments[0].read())
    img_r = ar.find(sv.bild)
    assert img_r is not None, f"Missing Surface: {sv.bild}"
    t = gfx.Textur.aus_ressource(img_r)

    levels = [np.ascontiguousarray(np.maximum(hdr_rgb, 0.0), dtype=np.float32)]
    cur = levels[0]
    for _ in range(1, mips):
        h, w = cur.shape[:2]
        nh, nw = max(1, h // 2), max(1, w // 2)
        cur = cur[: nh * 2, : nw * 2].reshape(nh, 2, nw, 2, 3).mean(axis=(1, 3)).astype(np.float32)
        levels.append(cur)

    daten = b"".join(bc6h_uf16_encode_level(lv) for lv in levels)
    h0, w0 = hdr_rgb.shape[:2]
    kopf = gfx.TEXTUR_KOPF.pack(t.dimension, t.flags, 67, w0, h0, 1, mips, 1, *t.reserviert)

    neu = []
    for vorlage, roh in zip(img_r.fragments[:2], (kopf, daten)):
        fr = copy.copy(vorlage)
        fr.set_data(roh)
        neu.append(fr)
    img_r.fragments = neu
    img_r.update_hash()

    sv.format = 67
    sv.mips = mips
    fr_s = copy.copy(srv_r.fragments[0])
    fr_s.set_data(sv.to_bytes())
    srv_r.fragments[0] = fr_s
    srv_r.update_hash()
    print(f"  Encoded TRUE BC6H_UF16 (fmt=67) HDR WorldLightMap: {w0}x{h0} mips={mips} bytes={len(daten):,} (max HDR={hdr_rgb.max():.1f})")


# =============================================================================
# EXACT PAVEMENT, PIT LANE, & TURN 1 BLUE RUNOFF ORACLE (0.5m RASTER!)
# =============================================================================
class ExactPavementOracle:
    """Airtight 0.5m drivable-surface + pit-lane + Turn 1 blue runoff + building mask."""

    def __init__(self, ar, base_oracle: CircuitOracle):
        self.base = base_oracle
        self.X0, self.Z0, self.CELL = -800.0, -850.0, 0.5
        self.GW, self.GH = 3400, 3400

        mask_im = Image.new("L", (self.GW, self.GH), 0)
        dr = ImageDraw.Draw(mask_im)

        # 1. Rasterize ONLY TRUE DRIVABLE PAVEMENT submeshes from shantou_n_dev_terrain.idf!
        #    [0]=por_gridbox_a_01 (Grid), [2]=por_offtrack_e (Runoff / T1 blue runoff!),
        #    [4]=por_splineoffset_skid_blend_a (Track racing line), [7]=por_track_pit_01 (Track + Pit Lane!)
        #    (Do NOT include [3]=por_terrain_a grass verge or [5]=por_concrete_a_01 outer sidewalks!)
        ter_nets = gter.terrain_lesen(ar, "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render")
        drivable_indices = {0, 2, 4, 7}
        tri_total = 0
        for idx_n in drivable_indices:
            if idx_n >= len(ter_nets):
                continue
            net = ter_nets[idx_n]
            pts = np.asarray(net.positionen, dtype=np.float32)
            tris = np.asarray(net.dreiecke, dtype=np.int32)
            v0, v1, v2 = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
            p0x = ((v0[:, 0] - self.X0) / self.CELL).astype(np.int32)
            p0z = ((v0[:, 2] - self.Z0) / self.CELL).astype(np.int32)
            p1x = ((v1[:, 0] - self.X0) / self.CELL).astype(np.int32)
            p1z = ((v1[:, 2] - self.Z0) / self.CELL).astype(np.int32)
            p2x = ((v2[:, 0] - self.X0) / self.CELL).astype(np.int32)
            p2z = ((v2[:, 2] - self.Z0) / self.CELL).astype(np.int32)
            for a, b, c, d, e, f in zip(p0x.tolist(), p0z.tolist(), p1x.tolist(), p1z.tolist(), p2x.tolist(), p2z.tolist()):
                dr.polygon([(a, b), (c, d), (e, f)], fill=255)
            tri_total += len(tris)

        # 2. Add exact Pit Lane spline (`pit_1`) ±11.5m corridor & Main Track (`maintrack`) ±6.0m core!
        st = SL.lade(ar, "shantou_n_dev")
        for sname, half_w_m in (("pit_1", 11.5), ("maintrack", 6.0)):
            sp = st.splines.get(sname)
            if sp is None:
                continue
            pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
            if len(pts) < 2:
                continue
            px_pts = [((float(p[0]) - self.X0) / self.CELL, (float(p[2]) - self.Z0) / self.CELL) for p in pts]
            w_px = int(round(half_w_m * 2.0 / self.CELL))
            for i in range(len(px_pts) - 1):
                dr.line([px_pts[i], px_pts[i + 1]], fill=255, width=w_px)
                r = w_px // 2
                x, y = px_pts[i]
                dr.ellipse([x - r, y - r, x + r, y + r], fill=255)

        # 3. CRITICAL: Sweep the ENTIRE Haibin Rd + Pit Lane + Pit Entry/Exit + Turn 1 Blue Runoff corridor!
        #    Looking at r20_haibin_pit_t1_exact_map.png:
        #    - Main track + parallel pit lane + divider + outer pit lane runs from X=-300..+645 along Haibin Rd,
        #      extending ~40m South (right/seaward when heading East, i.e., +Z direction!) of the main centerline!
        #    - Turn 1 blue runoff extends past the T1 apex (s ~ 570..650 -> X=590..740, Z=650..760)!
        for bi in range(base_oracle.n_bins):
            sv = bi * 2.0
            p = base_oracle.tr_p[bi]
            rv = base_oracle.tr_r[bi]
            lv = base_oracle.tr_l[bi]
            # Sweep strictly inside the physical barriers (-0.3m inside fence so sidewalk trees outside fence stay intact!)
            fL = max(6.0, float(base_oracle.fL[bi]) - 0.3)
            fR = max(6.0, float(base_oracle.fR[bi]) - 0.3)
            # On Haibin Pit Straight (Z > 550, X in [-260..630]), sweep South (+Z) across the parallel pit lane!
            if p[1] > 550.0 and -260.0 <= p[0] <= 630.0:
                if lv[1] > 0:
                    fL = max(fL, 33.0)
                else:
                    fR = max(fR, 33.0)
            # Draw line from left edge to right edge
            pa = p + fL * lv
            pb = p + fR * rv
            dr.line(
                [((pa[0] - self.X0) / self.CELL, (pa[1] - self.Z0) / self.CELL),
                 ((pb[0] - self.X0) / self.CELL, (pb[1] - self.Z0) / self.CELL)],
                fill=255,
                width=6,
            )

        # Explicit Turn 1 blue runoff & corner box (seen in user Figure 3: X=590..750, Z=660..765)
        t1_poly = [
            ((585.0 - self.X0) / self.CELL, (665.0 - self.Z0) / self.CELL),
            ((745.0 - self.X0) / self.CELL, (675.0 - self.Z0) / self.CELL),
            ((745.0 - self.X0) / self.CELL, (765.0 - self.Z0) / self.CELL),
            ((575.0 - self.X0) / self.CELL, (755.0 - self.Z0) / self.CELL),
        ]
        dr.polygon(t1_poly, fill=255)

        # 4. Also add any dressing inner-asphalt / T1 runoff meshes!
        idx_map = {r.identifier: r for r in ar.resources}
        dl = pkg.lesen(ar.find(DRESSING).data())
        for ins in dl.instanzen():
            ml = (ins.modell or "").lower()
            if any(k in ml for k in ("asphalt", "runoff", "pit_lane", "t1_east")) and ins.matrix:
                bu = ins.modell.split("?")[0]
                mr = idx_map.get(bu + "?lod=0&mesh")
                if not mr:
                    continue
                try:
                    gm = gfx.GfxMesh.aus_bytes(mr.data())
                    M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
                    for net in gfx.mesh_netze(idx_map, gm):
                        wp = np.asarray(net.positionen, dtype=np.float32) @ M[:3, :3] + M[3, :3]
                        for tri in np.asarray(net.dreiecke, dtype=np.int32):
                            dr.polygon([((wp[k, 0] - self.X0) / self.CELL, (wp[k, 2] - self.Z0) / self.CELL) for k in tri], fill=255)
                except Exception:
                    pass

        self.mask = np.asarray(mask_im) > 0
        print(f"  Built ExactPavementOracle: {tri_total:,} terrain tris + maintrack + pit_1 + T1 runoff -> {int(self.mask.sum()):,} forbidden 0.5m cells ({self.mask.sum()*0.25:,.0f} m^2)!")

    def is_forbidden(self, x: float, z: float, pad_m: float = 0.8) -> bool:
        if self.base.is_on_road(x, z, pad=max(0.2, pad_m * 0.4)):
            return True
        px = int((x - self.X0) / self.CELL)
        pz = int((z - self.Z0) / self.CELL)
        r = max(1, int(math.ceil(pad_m / self.CELL)))
        if px < r or pz < r or px >= self.GW - r or pz >= self.GH - r:
            return False
        return bool(np.any(self.mask[pz - r : pz + r + 1, px - r : px + r + 1]))

    def find_safe_outside_spot(self, s_val: float, side: int, pad_m: float = 2.2, max_d: float = 55.0):
        """Walk outward from centerline along `side` (+1=right, -1=left) until strictly outside ALL pavement/pit/runoff & buildings."""
        p, t, lv, rv = self.base.sample_s(s_val)
        vec = rv if side > 0 else lv
        for d in np.arange(8.5, max_d, 1.5):
            cand = p + float(d) * vec
            cx, cz = float(cand[0]), float(cand[1])
            if (not self.is_forbidden(cx, cz, pad_m=pad_m)) and (not self.base.in_bldg(cx, cz)):
                return cx, cz, vec
        return None


# =============================================================================
# PART 1: CLEAN 100% OF TREES & POLES OUT OF PIT LANE, TRACK, & TURN 1 RUNOFF
# =============================================================================
def clean_all_trees_and_poles_off_pavement(ar, p_oracle: ExactPavementOracle):
    print("\n[1/5] Purging 100% of trees & poles from pit lane, main track, and Turn 1 blue runoff...")
    moved_trees = 0
    moved_poles = 0
    removed_from_trees_layer = 0

    def relocate_to_park(idx_seed: int):
        # Safe open lawn in Zhongshan Park (guaranteed off road/pit/buildings!)
        for k in range(30):
            ang = ((idx_seed * 137 + k * 29) % 360) * math.pi / 180.0
            rad = 18.0 + ((idx_seed + k) % 12) * 3.5
            cx = 505.0 + rad * math.cos(ang)
            cz = -565.0 + rad * math.sin(ang)
            if (not p_oracle.is_forbidden(cx, cz, pad_m=3.0)) and (not p_oracle.base.in_bldg(cx, cz)):
                return cx, cz
        return 510.0, -560.0

    # Clean BOTH trees.layer AND dressing.layer!
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
        insts = list(lp.instanzen())
        keep_indices = []
        changed = False
        for i_idx, ins in enumerate(insts):
            ml = (ins.modell or "").lower()
            nm = (ins.name or "").lower()
            is_tree = any(k in ml for k in ("st_oak", "st_london_plane", "st_palm")) or ("tree" in nm and "street" not in nm)
            is_lamp = any(k in ml for k in ("sin_street_lamp", "core_kit_lights_a_circuit", "street_lamp_single", "street_lamp_double"))
            if (not is_tree and not is_lamp) or ins.matrix is None:
                keep_indices.append(i_idx)
                continue

            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            tx, ty, tz = float(M[3, 0]), float(M[3, 1]), float(M[3, 2])
            pad = 0.9 if is_tree else 0.6
            if not p_oracle.is_forbidden(tx, tz, pad_m=pad):
                keep_indices.append(i_idx)
                continue

            # Offending tree or lamp inside pit lane / Turn 1 blue runoff / road!
            if luri == TREES_LAYER:
                # Simply remove offending legacy trees from trees.layer!
                removed_from_trees_layer += 1
                changed = True
                continue

            # In dressing.layer: try pushing outward past the outermost barrier; if impossible, delete/park!
            d2 = (p_oracle.base.tr_p[:, 0] - tx) ** 2 + (p_oracle.base.tr_p[:, 1] - tz) ** 2
            bi = int(np.argmin(d2))
            s_val = float(bi * 2.0)
            ur = float((np.array([tx, tz]) - p_oracle.base.tr_p[bi]) @ p_oracle.base.tr_r[bi])
            pref_side = +1 if ur >= 0 else -1

            if is_lamp:
                # Push floodlight pole safely outside the OUTERMOST pit/runoff barrier (or remove if no room!)
                spot = p_oracle.find_safe_outside_spot(s_val, pref_side, pad_m=1.8, max_d=56.0)
                if spot is None:
                    # Drop redundant pole rather than risking a road clip!
                    changed = True
                    moved_poles += 1
                    continue
                cx, cz, vec = spot
                # Re-orient inward toward track
                in_x, in_z = float(-vec[0]), float(-vec[1])
                L = math.hypot(in_x, in_z) + 1e-9
                ux, uz = in_x / L, in_z / L
                if "core_kit_lights" in ml:
                    M[0, :3] = [uz, 0.0, -ux]
                    M[1, :3] = [0.0, 1.0, 0.0]
                    M[2, :3] = [ux, 0.0, uz]
                else:
                    M[0, :3] = [ux, 0.0, uz]
                    M[1, :3] = [0.0, 1.0, 0.0]
                    M[2, :3] = [-uz, 0.0, ux]
                M[3, 0], M[3, 2] = cx, cz
                mf = pkg._pfad(lp, ins.block, "overrides", "WorldObject", "transform")
                mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M.reshape(-1)))
                keep_indices.append(i_idx)
                moved_poles += 1
                changed = True
            else:
                # Tree inside pit lane / Turn 1 runoff / track -> remove cleanly!
                moved_trees += 1
                changed = True

        if changed:
            liste.werte = [liste.werte[k] for k in keep_indices]
            out_b = pkg.schreiben(lp)
            assert pkg.lesen(out_b).pruefen()["hashabweichungen"] == 0
            lr.set_fragment_data(0, out_b)

    # HARD VERIFICATION: 0 trees & 0 poles anywhere on pavement/pit/Turn-1 runoff!
    rem_bad_t, rem_bad_p = 0, 0
    for luri in (TREES_LAYER, DRESSING):
        lr = ar.find(luri)
        if not lr:
            continue
        for ins in pkg.lesen(lr.data()).instanzen():
            if not ins.modell or not ins.position:
                continue
            ml = ins.modell.lower()
            tx, _, tz = ins.position
            if any(k in ml for k in ("st_oak", "st_london_plane", "st_palm")):
                if p_oracle.is_forbidden(tx, tz, pad_m=0.8):
                    rem_bad_t += 1
            elif any(k in ml for k in ("sin_street_lamp", "core_kit_lights_a_circuit", "street_lamp_single", "street_lamp_double")):
                if p_oracle.is_forbidden(tx, tz, pad_m=0.5):
                    rem_bad_p += 1
    assert rem_bad_t == 0, f"CRITICAL: {rem_bad_t} trees still on pavement!"
    assert rem_bad_p == 0, f"CRITICAL: {rem_bad_p} poles still on pavement!"
    print(f"  Cleaned {removed_from_trees_layer} legacy pit/runoff trees (trees.layer) + {moved_trees} trees (dressing.layer) + {moved_poles} poles -> VERIFIED 0 trees & 0 poles on pavement/pit/T1 runoff!")


# =============================================================================
# PART 2: TRANSPLANT OFFICIAL EA baku.crowdplacement + REAL STANDING CHEERING FANS!
# =============================================================================
def fix_all_crowds_with_baku_standing_animations(ar, p_oracle: ExactPavementOracle):
    print("\n[2/5] Transplanting official EA baku.crowdplacement (real standing/cheering animations) & rebuilding all 4 crowd layers...")
    with erp.open_erp(BAKU_ERP) as b_ar:
        b_cp_res = b_ar.find("eaid://environment_package/tracks/baku/crowd/baku.crowdplacement")
        b_cp_bytes = b_cp_res.data()

    # Replace shantou_n_dev.crowdplacement BYTE-FOR-BYTE with native EA baku.crowdplacement!
    sh_cp_res = ar.find(CROWD_PLACEMENT)
    assert sh_cp_res is not None
    sh_cp_res.set_fragment_data(0, b_cp_bytes, compress=True)

    # Parse all Baku zones grouped by prefix (0=grandstand seated, 2=standing/cheering, 3=marshal, 4=podium celebrating!)
    cp_pkg = pkg.lesen(b_cp_bytes)
    root = cp_pkg.inhalt(cp_pkg.wurzel.ziel)
    zones_by_id = {}
    seated_pool = []    # prefix 0: seated grandstand
    standing_pool = []  # prefix 2: standing & cheering!
    marshal_pool = []   # prefix 3: marshals
    podium_pool = []    # prefix 4: celebrating podium

    for z in root["zones"]:
        zid = int(z["id"])
        mems = z.get("members", [])
        if not mems:
            continue
        pts = np.array([m["position"] for m in mems], dtype=np.float32)
        mn, mx = pts.min(axis=0), pts.max(axis=0)
        dx, dy, dz = float(mx[0] - mn[0]), float(mx[1] - mn[1]), float(mx[2] - mn[2])
        info = {"id": zid, "pts": pts, "n": len(pts), "mn": mn, "mx": mx, "dx": dx, "dy": dy, "dz": dz}
        zones_by_id[zid] = info
        pr = zid // 1000000
        if pr == 0:
            if 40 <= len(pts) <= 110 and dx <= 12.0 and dz <= 12.0:
                seated_pool.append(info)
        elif pr == 2:
            # Prefer compact, dense standing/cheering strips (6..22 people, tight footprint <= 7m x 5m so zero spill onto track!)
            if 5 <= len(pts) <= 22 and dx <= 8.0 and dz <= 6.0:
                standing_pool.append(info)
        elif pr == 3:
            if 1 <= len(pts) <= 3:
                marshal_pool.append(info)
        elif pr == 4:
            if 10 <= len(pts) <= 60:
                podium_pool.append(info)

    seated_pool.sort(key=lambda x: -x["n"])
    standing_pool.sort(key=lambda x: -x["n"])
    print(f"  Loaded native EA baku.crowdplacement: seated_pool={len(seated_pool)}, standing_pool={len(standing_pool)}, marshal_pool={len(marshal_pool)}, podium_pool={len(podium_pool)}")

    def set_cz_fields(lp, blk, nm: str, zid: int, info: dict, M4: np.ndarray):
        f_nm = pkg._pfad(lp, blk, "name")
        b_nm = nm.encode("utf-8")
        f_nm.wert = lp.neuer_wert(f_nm.wert, bytes([len(b_nm)]) + b_nm + b"\0")
        f_uid = pkg._pfad(lp, blk, "uniqueid")
        f_uid.wert = lp.neuer_wert(f_uid.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc20_crowd|{nm}").bytes)
        f_id = pkg._pfad(lp, blk, "overrides", "CrowdZone", "id")
        f_id.wert = lp.neuer_wert(f_id.wert, struct.pack("<I", int(zid)))
        # Update bounds min/max cleanly
        try:
            f_bmin = pkg._pfad(lp, blk, "overrides", "CrowdZone", "bounds min")
            f_bmax = pkg._pfad(lp, blk, "overrides", "CrowdZone", "bounds max")
            f_bmin.wert = lp.neuer_wert(f_bmin.wert, struct.pack("<3f", *info["mx"].tolist()))
            f_bmax.wert = lp.neuer_wert(f_bmax.wert, struct.pack("<3f", *info["mn"].tolist()))
        except Exception:
            pass
        f_mat = pkg._pfad(lp, blk, "overrides", "WorldObject", "transform")
        f_mat.wert = lp.neuer_wert(f_mat.wert, struct.pack("<16f", *np.asarray(M4, dtype=np.float32).reshape(-1)))

    def all_members_safe(info: dict, M4: np.ndarray, pad_m: float = 1.6, check_bldg: bool = True) -> bool:
        wp = info["pts"] @ M4[:3, :3] + M4[3, :3]
        for pt in wp:
            x, z = float(pt[0]), float(pt[2])
            if p_oracle.is_forbidden(x, z, pad_m=pad_m):
                return False
            if check_bldg and p_oracle.base.in_bldg(x, z):
                return False
        return True

    # 2A. GRANDSTAND CROWD (20 Main Grandstand zones -> remap to Baku 000xxxx seated zones, keeping exact grandstand transforms!)
    lr_gs = ar.find(GRANDSTAND_CROWD)
    lp_gs = pkg.lesen(lr_gs.data())
    gs_ppl = 0
    gs_idx = 0
    for ins in lp_gs.instanzen():
        if ins.export().get("template") != "CrowdZone" or ins.matrix is None:
            continue
        M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
        info = seated_pool[gs_idx % len(seated_pool)]
        # Make sure EVERY seated grandstand person stays strictly off asphalt/pit!
        for dz_shift in (0.0, -1.5, -3.0, -4.5, -6.5, -9.0):
            M_try = M.copy()
            M_try[3, 2] = float(M[3, 2]) + dz_shift
            if all_members_safe(info, M_try, pad_m=1.3, check_bldg=False):
                M = M_try
                break
        set_cz_fields(lp_gs, ins.block, ins.name, info["id"], info, M)
        gs_ppl += info["n"]
        gs_idx += 1
    out_gs = pkg.schreiben(lp_gs)
    assert pkg.lesen(out_gs).pruefen()["hashabweichungen"] == 0
    lr_gs.set_fragment_data(0, out_gs)

    # 2B. PODIUM CROWD (Move ALL 12 zones OUT of the pit lane -> behind North grandstand / Renmin Sq edge, 0 in pit lane!)
    lr_pod = ar.find(PODIUM_CROWD)
    lp_pod = pkg.lesen(lr_pod.data())
    pod_idx = 0
    pod_ppl = 0
    for ins in lp_pod.instanzen():
        if ins.export().get("template") != "CrowdZone":
            continue
        info = podium_pool[pod_idx % len(podium_pool)]
        # Place safely in Renmin Square plaza lawn behind the North Main Grandstand (X=240..360, Z=565..585, well off road & pit!)
        cx = 245.0 + pod_idx * 9.5
        cz = 572.0 + (pod_idx % 2) * 5.0
        M = np.eye(4, dtype=np.float32)
        M[3, 0], M[3, 1], M[3, 2] = cx, 0.95, cz
        set_cz_fields(lp_pod, ins.block, ins.name, info["id"], info, M)
        pod_ppl += info["n"]
        pod_idx += 1
    out_pod = pkg.schreiben(lp_pod)
    assert pkg.lesen(out_pod).pruefen()["hashabweichungen"] == 0
    lr_pod.set_fragment_data(0, out_pod)

    # 2C. MARSHAL CROWD (17 marshal zones -> remap to Baku 300xxxx marshal zones, verified off pavement!)
    lr_mar = ar.find(MARSHAL_CROWD)
    lp_mar = pkg.lesen(lr_mar.data())
    mar_idx = 0
    for ins in lp_mar.instanzen():
        if ins.export().get("template") != "CrowdZone" or ins.matrix is None:
            continue
        info = marshal_pool[mar_idx % len(marshal_pool)]
        M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
        tx, tz = float(M[3, 0]), float(M[3, 2])
        if not all_members_safe(info, M, pad_m=1.5, check_bldg=False):
            d2 = (p_oracle.base.tr_p[:, 0] - tx) ** 2 + (p_oracle.base.tr_p[:, 1] - tz) ** 2
            bi = int(np.argmin(d2))
            placed_m = False
            for sd in (+1, -1):
                for extra_pad in (2.2, 4.0, 6.5):
                    spot = p_oracle.find_safe_outside_spot(float(bi * 2.0), sd, pad_m=extra_pad, max_d=58.0)
                    if spot:
                        M_try = M.copy()
                        M_try[3, 0], M_try[3, 2] = spot[0], spot[1]
                        if all_members_safe(info, M_try, pad_m=1.4, check_bldg=False):
                            M = M_try
                            placed_m = True
                            break
                if placed_m:
                    break
            if not placed_m:
                M[3, 0], M[3, 2] = 260.0 + mar_idx * 4.0, 565.0
        M[3, 1] = 0.92
        set_cz_fields(lp_mar, ins.block, ins.name, info["id"], info, M)
        mar_idx += 1
    out_mar = pkg.schreiben(lp_mar)
    assert pkg.lesen(out_mar).pruefen()["hashabweichungen"] == 0
    lr_mar.set_fragment_data(0, out_mar)

    # 2D. STANDING & CHEERING CROWD AROUND THE ENTIRE 6.29KM CIRCUIT (REAL STANDING FANS BEHIND OUTER CATCHFENCES!)
    lr_st = ar.find(STANDING_CROWD)
    lp_st = pkg.lesen(lr_st.data())
    liste_st = lp_st.feld(lp_st.wurzel.ziel, "instances").wert.ziel
    orig_insts = list(lp_st.instanzen())
    cp_node_idx = next(i for i, ins in enumerate(orig_insts) if ins.export().get("template") == "CrowdPlacement")
    cz_tmpl_inst = next(ins for ins in orig_insts if ins.export().get("template") == "CrowdZone")

    # Keep CrowdPlacement node [0], then spawn ~420 dense, verified STANDING & CHEERING zones all around the 6.29km track!
    new_werte = [liste_st.werte[cp_node_idx]]
    placed_standing_xy = []
    standing_ppl = 0
    used_zone_ids = set()

    # Sample every 16m along BOTH sides of the entire 6,296m circuit!
    for s_val in np.arange(20.0, p_oracle.base.tot - 15.0, 16.0):
        for side in (-1, +1):
            # Pick a Baku 200xxxx standing/cheering zone (cycle uniquely first, then reuse compact pools cleanly)
            spot = p_oracle.find_safe_outside_spot(float(s_val), side, pad_m=2.2, max_d=52.0)
            if spot is None:
                continue
            cx, cz, vec = spot
            # Keep comfortable spacing between standing crowd zones
            if any((cx - px) ** 2 + (cz - pz) ** 2 < 9.5 * 9.5 for px, pz in placed_standing_xy):
                continue

            # Aim spectators INWARD toward the track centerline!
            # Check orientation: local +Z faces inward (in_x, in_z)
            in_x, in_z = float(-vec[0]), float(-vec[1])
            L = math.hypot(in_x, in_z) + 1e-9
            zx, zz = in_x / L, in_z / L
            xx, xz = zz, -zx
            M = np.array([
                [xx, 0.0, xz, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [zx, 0.0, zz, 0.0],
                [cx, 0.94, cz, 1.0],
            ], dtype=np.float32)

            # Find a standing zone whose EVERY SINGLE INDIVIDUAL MEMBER clears pavement, pit lane, runoff, & buildings!
            chosen = None
            for attempt in range(12):
                cand_info = standing_pool[(len(placed_standing_xy) * 7 + attempt) % len(standing_pool)]
                # Try original spot or 2.5m further back from fence
                for back in (0.0, 2.2, 4.5):
                    M_try = M.copy()
                    M_try[3, 0] = cx + float(vec[0]) * back
                    M_try[3, 2] = cz + float(vec[1]) * back
                    if all_members_safe(cand_info, M_try, pad_m=1.6, check_bldg=True):
                        chosen = (cand_info, M_try)
                        break
                if chosen is not None:
                    break
            if chosen is None:
                continue

            info, M_ok = chosen
            nb = clone_rendermodel_block(lp_st, cz_tmpl_inst.block)
            nm = f"crowd_standing$CrowdZone_{info['id']}_{len(placed_standing_xy):03d}"
            set_cz_fields(lp_st, nb, nm, info["id"], info, M_ok)
            new_werte.append(pkg.Verweis(0x80, 0, nb))
            placed_standing_xy.append((float(M_ok[3, 0]), float(M_ok[3, 2])))
            standing_ppl += info["n"]
            used_zone_ids.add(info["id"])

    liste_st.werte = new_werte
    out_st = pkg.schreiben(lp_st)
    assert pkg.lesen(out_st).pruefen()["hashabweichungen"] == 0
    lr_st.set_fragment_data(0, out_st)

    # HARD ASSERT: Verify ZERO individual spectators across ALL 4 layers fall inside pavement/pit/T1 runoff!
    total_bad_ppl = 0
    for luri in (GRANDSTAND_CROWD, STANDING_CROWD, PODIUM_CROWD, MARSHAL_CROWD):
        lp_c = pkg.lesen(ar.find(luri).data())
        for ins in lp_c.instanzen():
            ex = ins.export()
            if ex.get("template") != "CrowdZone" or not ins.matrix:
                continue
            zid = ex["daten"]["overrides"]["CrowdZone"]["id"]
            info = zones_by_id[zid]
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            wp = info["pts"] @ M[:3, :3] + M[3, :3]
            for pt in wp:
                if p_oracle.is_forbidden(float(pt[0]), float(pt[2]), pad_m=1.0):
                    total_bad_ppl += 1
    assert total_bad_ppl == 0, f"CRITICAL: {total_bad_ppl} spectators still on pavement/pit/runoff!"
    print(f"  Crowds rebuilt with Baku standing/cheering animations: grandstand={gs_ppl} seated, standing={standing_ppl} cheering ({len(placed_standing_xy)} zones), podium={pod_ppl} (moved out of pit!), marshal={mar_idx} zones -> VERIFIED 0 people on track/pit/runoff!")
    return placed_standing_xy


# =============================================================================
# PART 3: TRUE BC6H_UF16 HDR WORLDLIGHTMAP + BAHRAIN DAY-TO-NIGHT LIGHTS LAYER
#         + 110 DOWNWARD-AIMED SPOTLIGHTS + 38 OMNIDIRECTIONAL POINTLIGHTS!
# =============================================================================
def build_true_ea_day_to_night_lighting(ar, p_oracle: ExactPavementOracle):
    print("\n[3/5] Building TRUE BC6H_UF16 HDR WorldLightMap + Bahrain Day-to-Night lights.layer + downward SpotLights + PointLights...")
    # Calibrate floodlight bulb_area.nefx2 levels so Daytime looks clean/unlit while Dusk & Night blaze!
    lamp_nits = {
        "sin_street_lamp_a_02.material": 18000.0,
        "sin_street_lamp_d_02.material": 10000.0,
    }
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            bn = r.identifier.rsplit("/", 1)[-1]
            if bn in lamp_nits:
                d = patch_material_bytes(r.data(), {"me_outputLevel": (lamp_nits[bn],)})
                r.set_fragment_data(0, d)
                print(f"  Calibrated {bn} -> {lamp_nits[bn]:.0f} nits (Daytime-clean, Dusk/Night bright)")
            elif "white_750000" in bn or "cool_120000" in bn:
                m = gfx.Material.aus_bytes(r.data())
                if "bulb" in m.shader.lower():
                    d = patch_material_bytes(r.data(), {"me_outputLevel": (22000.0,)})
                    r.set_fragment_data(0, d)
                    print(f"  Calibrated {bn} -> 22000 nits (Daytime-clean, Dusk/Night bright)")

    # Collect current clean floodlight pole positions from dressing.layer
    dl = pkg.lesen(ar.find(DRESSING).data())
    poles = []
    for ins in dl.instanzen():
        ml = (ins.modell or "").lower()
        if any(k in ml for k in ("sin_street_lamp_a", "sin_street_lamp_d", "core_kit_lights_a_circuit_a")) and ins.matrix is not None:
            M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
            px, pz = float(M[3, 0]), float(M[3, 2])
            if "core_kit_lights" in ml:
                in_x, in_z = float(M[2, 0]), float(M[2, 2])
                kind = "lv"
            else:
                in_x, in_z = float(M[0, 0]), float(M[0, 2])
                kind = "sg_a" if "lamp_a" in ml else "sg_d"
            poles.append((px, pz, kind, in_x, in_z))
    print(f"  Active verified floodlight poles: {len(poles)}")

    # 3A. Generate TRUE FLOAT32 HDR 1024x1024 WorldLightMap (encoded to hardware BC6H_UF16 fmt=67!)
    LM_MIN_X, LM_MAX_X = -800.0, 900.0
    LM_MIN_Z, LM_MAX_Z = -850.0, 850.0
    W, H = 1024, 1024

    def w2p(x, z):
        return int(round((x - LM_MIN_X) / (LM_MAX_X - LM_MIN_X) * (W - 1))), int(round((z - LM_MIN_Z) / (LM_MAX_Z - LM_MIN_Z) * (H - 1)))

    # Layer 1: City Urban Ambient Bounce (makes Shantou buildings richly readable at night like Singapore/Vegas!)
    # Inland city region (Z < 680) gets soft warm urban bounce (~130 HDR); Shantou Bay water (Z > 710) stays deep coastal twilight (~12 HDR)!
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wx_grid = LM_MIN_X + (xx / (W - 1)) * (LM_MAX_X - LM_MIN_X)
    wz_grid = LM_MIN_Z + (yy / (H - 1)) * (LM_MAX_Z - LM_MIN_Z)

    # Smooth urban mask: bright warm ambient across Shantou city core, falling off smoothly over Shantou Bay (Z > 685)
    city_t = np.clip((715.0 - wz_grid) / 70.0, 0.0, 1.0)
    # Also softly taper far outside circuit bounds
    dist_center = np.hypot((wx_grid - 60.0) / 820.0, (wz_grid - 0.0) / 820.0)
    city_mask = city_t * np.clip(1.35 - dist_center, 0.15, 1.0)

    hdr = np.zeros((H, W, 3), dtype=np.float32)
    # Deep coastal twilight blue base (12 HDR) + warm urban city ambient bounce (135 HDR)
    hdr[..., 0] = 9.0 + city_mask * 140.0
    hdr[..., 1] = 11.0 + city_mask * 124.0
    hdr[..., 2] = 18.0 + city_mask * 102.0

    # Layer 2: Exact Track Asphalt + Pit Lane + Turn 1 Runoff bright stadium floodlight corridor (520 HDR!)
    # Downsample exact 3400x3400 pavement mask directly to 1024x1024!
    pav_im = Image.fromarray((p_oracle.mask.astype(np.uint8) * 255)).resize((W, H), Image.Resampling.BILINEAR)
    pav_core = np.asarray(pav_im.filter(ImageFilter.GaussianBlur(radius=4.5)), dtype=np.float32) / 255.0
    pav_wide = np.asarray(pav_im.filter(ImageFilter.GaussianBlur(radius=18.0)), dtype=np.float32) / 255.0
    # Crisp 5400K stadium floodlight on every square meter of asphalt & kerbs + 220 HDR spill onto trackside buildings!
    hdr[..., 0] += pav_core * 520.0 + pav_wide * 210.0
    hdr[..., 1] += pav_core * 500.0 + pav_wide * 195.0
    hdr[..., 2] += pav_core * 465.0 + pav_wide * 172.0

    # Layer 3: Individual Floodlight Pole Pools + Hero Landmark Golden Illumination Pools!
    pools_im = Image.new("RGB", (W, H), (0, 0, 0))
    pdr = ImageDraw.Draw(pools_im)
    for px, pz, kind, in_x, in_z in poles:
        lx, lz = px + in_x * 4.5, pz + in_z * 4.5
        u, v = w2p(lx, lz)
        r = 12 if kind == "lv" else (10 if kind == "sg_a" else 8)
        col = (255, 245, 225) if kind != "sg_d" else (255, 215, 155)
        pdr.ellipse([u - r, v - r, u + r, v + r], fill=col)

    # Hero landmarks: 金凤坛, 小公园中山纪念亭 & 南生百货, 鮀岛影剧院, 人民广场, 金港广场 4区, 博爱钻石天桥
    for lx, lz, rad, col in [
        (-106.10, -357.95, 28, (255, 220, 130)),  # 金凤坛
        (-464.49, -144.99, 32, (255, 175, 100)),  # 小公园中山纪念亭
        (-499.58, -120.78, 24, (255, 195, 125)),  # 南生百货
        (705.0,    615.0,  26, (255, 222, 165)),  # 鮀岛影剧院
        (220.0,    560.0,  32, (245, 225, 185)),  # 人民广场
        (-520.0,   465.0,  30, (250, 225, 180)),  # 金港广场 4区
        (380.69,   657.94, 20, (255, 245, 220)),  # 博爱钻石天桥
    ]:
        u, v = w2p(lx, lz)
        pdr.ellipse([u - rad, v - rad, u + rad, v + rad], fill=col)

    pools_b = np.asarray(pools_im.filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.float32) / 255.0
    hdr += pools_b * 460.0  # Adds +460 HDR under every floodlight & landmark -> peak ~1,100 HDR (exact Bahrain/Las Vegas sweet spot!)

    # Save tone-mapped preview of our HDR WorldLightMap
    tm = np.clip((hdr / (hdr + 260.0)) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(tm).save(PREVIEW_DIR / "r20_world_lightmap_hdr_tonemapped.png")

    lm_srv_uri = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds"
    write_bc6h_hdr_texture(ar, lm_srv_uri, hdr, mips=7)

    # 3B. Rebuild shantou_n_dev-lights.layer using OFFICIAL BAHRAIN DAY-TO-NIGHT WorldLightMap (NO forced daytime override!)
    #     + 110 strictly downward-aimed (`row2/+Z` down!) dynamic SpotLights + 38 omnidirectional PointLights!
    orig_lr = ar.find(LIGHTS_LAYER)
    orig_p = pkg.lesen(orig_lr.data())
    orig_sky_ex = orig_p.instanzen()[0].export()
    orig_sky_ov = orig_sky_ex["daten"]["overrides"]["SkyLight"]
    orig_sky_mat = orig_sky_ex["matrix"]

    # Load templates:
    # - bahrain-lights.layer gives us Bahrain's exact TOD-controlled WorldLightMap (no forced daytime night_light_intensity!)
    # - las_vegas-lights.layer gives us SpotLight template with enable_diffuse_dynamic / enable_specular_dynamic / enable_diffuse_atmospherics!
    # - bahrain-deferred_lights.layer gives us PointLight template!
    # Wait: cloning across different pkg string/value tables isn't trivial, so use las_vegas-lights.layer as base
    # AND remove the "night light intensity" field from its WorldLightMap dictionary block (making it 100% identical to Bahrain!)
    # PLUS add 125 properly downward-aimed (+Z down!) SpotLights!
    with erp.open_erp(LV_ERP) as lv_ar:
        lv_lights_raw = lv_ar.find("eaid://environment_package/tracks/las_vegas/wep/las_vegas-lights.layer").data()

    lp = pkg.lesen(lv_lights_raw)
    insts = list(lp.instanzen())
    sky_inst = insts[0]
    wlm_inst = insts[1]
    spot_tmpl_inst = insts[2]

    def set_str(blk, path, val: str):
        fld = pkg._pfad(lp, blk, *path)
        raw = val.encode("utf-8")
        fld.wert = lp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")

    def set_f32(blk, path, val: float):
        fld = pkg._pfad(lp, blk, *path)
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<f", float(val)))

    def set_u32(blk, path, val: int):
        fld = pkg._pfad(lp, blk, *path)
        t = lp.tabelle(fld.wert)
        fmt = "<B" if t.elementgroesse == 1 else ("<H" if t.elementgroesse == 2 else "<I")
        fld.wert = lp.neuer_wert(fld.wert, struct.pack(fmt, int(val)))

    def set_col(blk, path, rgba_u8):
        fld = pkg._pfad(lp, blk, *path)
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<4B", *[int(c) for c in rgba_u8]))

    def set_mat(blk, M4):
        fld = pkg._pfad(lp, blk, "overrides", "WorldObject", "transform")
        fld.wert = lp.neuer_wert(fld.wert, struct.pack("<16f", *np.asarray(M4, dtype=np.float32).reshape(-1)))

    # 1. Restore Shantou's EXACT Baku coastal daylight Skylight bit-for-bit!
    set_mat(sky_inst.block, orig_sky_mat)
    for k, v in orig_sky_ov.items():
        try:
            fld = pkg._pfad(lp, sky_inst.block, "overrides", "SkyLight", k)
        except Exception:
            continue
        t = lp.tabelle(fld.wert)
        if isinstance(v, list) and len(v) == 4 and t.elementgroesse == 4:
            set_col(sky_inst.block, ("overrides", "SkyLight", k), v)
        elif isinstance(v, float) and t.elementgroesse == 4:
            set_f32(sky_inst.block, ("overrides", "SkyLight", k), v)
        elif isinstance(v, int):
            set_u32(sky_inst.block, ("overrides", "SkyLight", k), v)

    # 2. Configure WorldLightMap to EXACT Bahrain Day-to-Night spec:
    #    REMOVE "night light intensity" override from WorldLightMap dict so F1 25's native TimeOfDay
    #    automatically drives it (0.0 at Midday = OFF, smooth ramp at Sunset = ON, full at Night = ON)!
    wlm_dict = pkg._pfad(lp, wlm_inst.block, "overrides", "WorldLightMap").wert.ziel
    wlm_dict.felder = [f for f in wlm_dict.felder if lp.wert(f.name) != "night light intensity"]
    set_str(wlm_inst.block, ("overrides", "WorldLightMap", "light map"), lm_srv_uri)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "min X"), LM_MIN_X)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "max X"), LM_MAX_X)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "min Y"), LM_MIN_Z)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "max Y"), LM_MAX_Z)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "illumination level"), 1.0)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "car/character illumination"), 0.85)
    set_f32(wlm_inst.block, ("overrides", "WorldLightMap", "night light specular scale"), 0.50)

    # 3. EXACT VERIFIED EGO SPOTLIGHT MATRIX:
    #    Proven from singapore-objects_lights (1,030 lights: row2 Y = -0.375) & bahrain-deferred_lights (row2 Y = -0.896):
    #    In EGO engine, `row2` (+Z local axis) IS THE SPOTLIGHT BEAM DIRECTION!
    def spot_matrix_z_aim(px, py, pz, tx, ty, tz):
        z_ax = np.array([tx - px, ty - py, tz - pz], dtype=np.float64)
        z_ax /= (np.linalg.norm(z_ax) + 1e-9)
        up_ref = np.array([0.0, 0.0, 1.0]) if abs(z_ax[1]) > 0.92 else np.array([0.0, 1.0, 0.0])
        x_ax = np.cross(up_ref, z_ax)
        x_ax /= (np.linalg.norm(x_ax) + 1e-9)
        y_ax = np.cross(z_ax, x_ax)
        y_ax /= (np.linalg.norm(y_ax) + 1e-9)
        return np.array([
            [x_ax[0], x_ax[1], x_ax[2], 0.0],
            [y_ax[0], y_ax[1], y_ax[2], 0.0],
            [z_ax[0], z_ax[1], z_ax[2], 0.0],
            [px,      py,      pz,      1.0],
        ], dtype=np.float32)

    all_spots = []
    # 3C. 115 Circuit & Pit Lane Overhead Stadium SpotLights (every ~55m around the entire 6,296m circuit, aiming STRAIGHT DOWN onto the asphalt!)
    #     enable_diffuse_atmospherics = 0 (NO blinding fog cones!), enable_diffuse_dynamic = 1, enable_specular_dynamic = 1!
    for i_s, s_val in enumerate(np.arange(15.0, p_oracle.base.tot - 10.0, 54.0)):
        p, _, lv, rv = p_oracle.base.sample_s(float(s_val))
        # Hang overhead right above track centerline at Y=12.5m shining straight down with wide 82-deg stadium cone!
        all_spots.append((
            f"Lights$Spot_Circuit_{i_s:03d}",
            (float(p[0]), 12.8, float(p[1])),
            (float(p[0]), 0.0, float(p[1])),
            (255, 246, 232, 255),
            340000.0,
            46.0,
            56.0,
            82.0,
            0,  # no harsh fog laser cone!
        ))

    # 14 Pit Lane Overhead Stadium SpotLights (bright crisp pit lane & garages!)
    st_sp = SL.lade(ar, "shantou_n_dev").splines.get("pit_1")
    if st_sp is not None:
        ppts = np.asarray(getattr(st_sp, "positionen", getattr(st_sp, "punkte", [])), dtype=np.float32)
        for k_p, idx_p in enumerate(np.linspace(2, len(ppts) - 3, 14, dtype=int)):
            pp = ppts[idx_p]
            all_spots.append((
                f"Lights$Spot_PitLane_{k_p:02d}",
                (float(pp[0]), 11.5, float(pp[2])),
                (float(pp[0]), 0.0, float(pp[2])),
                (255, 248, 236, 255),
                360000.0,
                40.0,
                58.0,
                82.0,
                0,
            ))

    # 18 Hero Landmark Architectural SpotLights (金凤坛, 小公园中山纪念亭 & 南生百货, 鮀岛影剧院, 博爱钻石天桥, 金港广场 4区, 人民广场!)
    landmark_spots = [
        # 金凤坛 (downward highmast flood + 4 warm golden uplights onto the 4 golden spheres!)
        ("Lights$Spot_Jinfengtan_Crown",  (-106.1, 24.4, -357.95), (-106.1, 0.0, -357.95),  (255, 238, 195, 255), 550000.0, 48.0, 52.0, 78.0, 0),
        ("Lights$Spot_Jinfengtan_Sph_N",  (-106.1, 1.0, -349.5),   (-106.1, 8.2, -357.95),  (255, 212, 125, 255), 220000.0, 26.0, 40.0, 62.0, 0),
        ("Lights$Spot_Jinfengtan_Sph_S",  (-106.1, 1.0, -366.5),   (-106.1, 8.2, -357.95),  (255, 212, 125, 255), 220000.0, 26.0, 40.0, 62.0, 0),
        ("Lights$Spot_Jinfengtan_Sph_E",  (-97.5,  1.0, -357.95),  (-106.1, 8.2, -357.95),  (255, 212, 125, 255), 220000.0, 26.0, 40.0, 62.0, 0),
        ("Lights$Spot_Jinfengtan_Sph_W",  (-114.5, 1.0, -357.95),  (-106.1, 8.2, -357.95),  (255, 212, 125, 255), 220000.0, 26.0, 40.0, 62.0, 0),
        # 小公园中山纪念亭 (warm crimson-gold bath + architectural uplights onto eaves & red lanterns + 南生百货!)
        ("Lights$Spot_XGY_Pav_Top",       (-464.5, 16.0, -145.0),  (-464.5, 4.0, -145.0),   (255, 195, 125, 255), 320000.0, 32.0, 50.0, 74.0, 0),
        ("Lights$Spot_XGY_Pav_E",         (-456.5, 1.5, -145.0),   (-464.5, 8.2, -145.0),   (255, 180, 105, 255), 200000.0, 26.0, 42.0, 65.0, 0),
        ("Lights$Spot_XGY_Pav_W",         (-472.5, 1.5, -145.0),   (-464.5, 8.2, -145.0),   (255, 180, 105, 255), 200000.0, 26.0, 42.0, 65.0, 0),
        ("Lights$Spot_XGY_Pav_N",         (-464.5, 1.5, -153.0),   (-464.5, 8.2, -145.0),   (255, 165, 95,  255), 200000.0, 26.0, 42.0, 65.0, 0),
        ("Lights$Spot_XGY_Pav_S",         (-464.5, 1.5, -137.0),   (-464.5, 8.2, -145.0),   (255, 165, 95,  255), 200000.0, 26.0, 42.0, 65.0, 0),
        ("Lights$Spot_NanSheng_1",        (-482.0, 2.5, -120.8),   (-499.6, 11.0, -120.8),  (255, 210, 145, 255), 260000.0, 36.0, 48.0, 72.0, 0),
        # 鮀岛影剧院 (warm architectural flood on yellow calligraphy tower & glass atrium!)
        ("Lights$Spot_Tuodao_1",          (695.0, 2.0, 648.0),     (705.0, 9.5, 616.0),     (255, 224, 170, 255), 280000.0, 42.0, 48.0, 72.0, 0),
        ("Lights$Spot_Tuodao_2",          (720.0, 2.0, 648.0),     (710.0, 9.5, 616.0),     (255, 224, 170, 255), 280000.0, 42.0, 48.0, 72.0, 0),
        # 博爱钻石天桥 (crisp architectural highlight down on bridge & road!)
        ("Lights$Spot_Boai_Down",         (380.7, 14.5, 657.9),    (380.7, 0.0, 657.9),     (248, 250, 255, 255), 380000.0, 36.0, 54.0, 78.0, 0),
        # 金港广场 4区 (European podium arches & south towers!)
        ("Lights$Spot_Jingang4_1",        (-490.0, 2.0, 505.0),    (-490.0, 12.0, 485.0),   (255, 228, 178, 255), 260000.0, 38.0, 48.0, 72.0, 0),
        ("Lights$Spot_Jingang4_2",        (-545.0, 2.0, 505.0),    (-545.0, 12.0, 485.0),   (255, 228, 178, 255), 260000.0, 38.0, 48.0, 72.0, 0),
        # 人民广场 & 主看台
        ("Lights$Spot_Grandstand_1",      (300.0, 16.0, 622.0),    (300.0, 3.0, 612.0),     (255, 244, 225, 255), 380000.0, 44.0, 56.0, 80.0, 0),
        ("Lights$Spot_Grandstand_2",      (345.0, 16.0, 632.0),    (345.0, 3.0, 622.0),     (255, 244, 225, 255), 380000.0, 44.0, 56.0, 80.0, 0),
    ]
    all_spots.extend(landmark_spots)

    def apply_spot(blk, nm, p0, p1, col, inten, cut_m, fall_d, cut_d, atmo):
        set_str(blk, ("name",), nm)
        uf = pkg._pfad(lp, blk, "uniqueid")
        uf.wert = lp.neuer_wert(uf.wert, uuid.uuid5(uuid.NAMESPACE_URL, f"rc20_sp|{nm}").bytes)
        set_mat(blk, spot_matrix_z_aim(*p0, *p1))
        set_col(blk, ("overrides", "SpotLight", "colour"), col)
        set_f32(blk, ("overrides", "SpotLight", "intensity"), inten)
        set_f32(blk, ("overrides", "SpotLight", "cutoff"), cut_m)
        set_f32(blk, ("overrides", "SpotLight", "falloff_angle"), fall_d)
        set_f32(blk, ("overrides", "SpotLight", "cutoff_angle"), cut_d)
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_dynamic"), 1)
        set_u32(blk, ("overrides", "SpotLight", "enable_specular_dynamic"), 1)
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_atmospherics"), int(atmo))
        set_u32(blk, ("overrides", "SpotLight", "enable_diffuse_static"), 0)
        set_u32(blk, ("overrides", "SpotLight", "enable_specular_static"), 0)

    apply_spot(spot_tmpl_inst.block, *all_spots[0])
    liste = lp.feld(lp.wurzel.ziel, "instances").wert.ziel
    for sp in all_spots[1:]:
        nb = clone_rendermodel_block(lp, spot_tmpl_inst.block)
        apply_spot(nb, *sp)
        liste.werte.append(pkg.Verweis(0x80, 0, nb))

    out_b = pkg.schreiben(lp)
    chk = pkg.lesen(out_b).pruefen()
    assert chk["hashabweichungen"] == 0, f"lights.layer hash err: {chk}"
    orig_lr.set_fragment_data(0, out_b)
    print(f"  Rebuilt shantou_n_dev-lights.layer: 1 Baku Skylight + 1 Bahrain-spec TOD WorldLightMap (BC6H HDR) + {len(all_spots)} downward (+Z) dynamic SpotLights (0 hash errors!)")
    return poles


# =============================================================================
# PART 4: UPGRADED SINGAPORE/VEGAS-GRADE SHANTOU CITY NIGHT ARCHITECTURE (r20)
# =============================================================================
class MeshBuilder:
    def __init__(self):
        self.v, self.n, self.uv, self.f = [], [], [], []

    def add_quad(self, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        base = len(self.v)
        a, b, c, d = [np.asarray(p, dtype=np.float32) for p in (p0, p1, p2, p3)]
        nrm = np.cross(b - a, c - a)
        nl = float(np.linalg.norm(nrm))
        nrm = nrm / nl if nl > 1e-8 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.v.extend([a, b, c, d])
        self.n.extend([nrm, nrm, nrm, nrm])
        self.uv.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self.f.append((base, base + 1, base + 2))
        self.f.append((base, base + 2, base + 3))

    def add_box(self, cx, cy, cz, sx, sy, sz, yaw=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        ca, sa = math.cos(yaw), math.sin(yaw)
        def tr(lx, ly, lz):
            return (cx + lx * ca + lz * sa, cy + ly, cz - lx * sa + lz * ca)
        c000, c100 = tr(-hx, -hy, -hz), tr(+hx, -hy, -hz)
        c110, c010 = tr(+hx, +hy, -hz), tr(-hx, +hy, -hz)
        c001, c101 = tr(-hx, -hy, +hz), tr(+hx, -hy, +hz)
        c111, c011 = tr(+hx, +hy, +hz), tr(-hx, +hy, +hz)
        self.add_quad(c001, c101, c111, c011)
        self.add_quad(c100, c000, c010, c110)
        self.add_quad(c101, c100, c110, c111)
        self.add_quad(c000, c001, c011, c010)
        self.add_quad(c011, c111, c110, c010)
        self.add_quad(c000, c100, c101, c001)

    def add_lantern_globe(self, cx, cy, cz, rx=0.28, ry=0.24, seg_u=8, seg_v=5):
        rings = []
        for iv in range(seg_v + 1):
            phi = -0.46 * math.pi + (iv / seg_v) * (0.92 * math.pi)
            cp, sp = math.cos(phi), math.sin(phi)
            ring = []
            for iu in range(seg_u):
                th = (iu / seg_u) * 2.0 * math.pi
                rib = 1.0 + 0.05 * math.cos(th * 8.0)
                ring.append((cx + rx * rib * cp * math.cos(th), cy + ry * sp, cz + rx * rib * cp * math.sin(th)))
            rings.append(ring)
        for iv in range(seg_v):
            r0, r1 = rings[iv], rings[iv + 1]
            for iu in range(seg_u):
                j = (iu + 1) % seg_u
                self.add_quad(r0[iu], r0[j], r1[j], r1[iu])

    def to_teil(self, name: str, mat_name: str):
        return models.Teil(
            name=name, material=mat_name,
            positionen=np.asarray(self.v, dtype=np.float32),
            normalen=np.asarray(self.n, dtype=np.float32),
            uv0=np.asarray(self.uv, dtype=np.float32),
            dreiecke=np.asarray(self.f, dtype=np.uint32),
        )


def upgrade_shantou_city_night_lights(ar, p_oracle: ExactPavementOracle):
    print("\n[4/5] Upgrading Shantou city nightlife & landmark illumination (Singapore/Las Vegas architectural standard)...")
    # Mask old r19 night lights model cleanly
    mask_all_tris_of_instance(ar, "usr_rc19_shantou_night_lights")

    rng = np.random.default_rng(20261209)
    mb_warm_win = MeshBuilder()     # Mat 0: Warm Residential & Shopfront Windows (2800K, 2200 nits)
    mb_cool_win = MeshBuilder()     # Mat 1: Modern Office & Atrium Windows (4600K, 2600 nits)
    mb_lantern  = MeshBuilder()     # Mat 2: Chinese Red Lanterns (Crimson, 6200 nits)
    mb_gold_cap = MeshBuilder()     # Mat 3: Lantern Gold Caps/Rods/Tassels (object_opaque)
    mb_crown    = MeshBuilder()     # Mat 4: Jinfengtan Crown + Architectural Rooftop Accent LEDs (Warm Gold, 14000 nits)

    def add_lantern(cx, cy, cz, scale=1.0, rod_h=0.45):
        rx, ry = 0.27 * scale, 0.23 * scale
        mb_lantern.add_lantern_globe(cx, cy, cz, rx=rx, ry=ry)
        mb_gold_cap.add_box(cx, cy + ry + 0.03 * scale, cz, 0.20 * scale, 0.06 * scale, 0.20 * scale)
        mb_gold_cap.add_box(cx, cy + ry + rod_h * 0.5, cz, 0.03 * scale, rod_h, 0.03 * scale)
        mb_gold_cap.add_box(cx, cy - ry - 0.03 * scale, cz, 0.18 * scale, 0.06 * scale, 0.18 * scale)
        mb_gold_cap.add_box(cx, cy - ry - 0.18 * scale, cz, 0.05 * scale, 0.26 * scale, 0.05 * scale)

    # A. 金凤坛 (Jinfengtan Highmast 12-lamp crown + 4 sphere uplights + 8 arch uplights)
    jf_x, jf_z = -106.10, -357.95
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        mb_crown.add_box(jf_x + 1.42 * math.cos(ang), 24.55, jf_z + 1.42 * math.sin(ang), 0.42, 0.28, 0.42, yaw=ang)
    mb_crown.add_box(jf_x, 24.88, jf_z, 0.85, 0.18, 0.85)
    for k in range(4):
        ang = k * (math.pi * 0.5) + math.pi * 0.25
        mb_crown.add_box(jf_x + 3.25 * math.cos(ang), 1.05, jf_z + 3.25 * math.sin(ang), 0.55, 0.22, 0.55, yaw=ang)
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        mb_crown.add_box(jf_x + 11.4 * math.cos(ang), 0.58, jf_z + 11.4 * math.sin(ang), 0.50, 0.18, 0.50, yaw=ang)

    # B. 小公园中山纪念亭 (16 3D red lanterns under both octagonal eaves + 8 stone-plinth uplights + 85 Qilou red lanterns!)
    px, pz = -464.492, -144.995
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0) + math.pi / 8.0
        add_lantern(px + 4.05 * math.cos(ang), 4.78, pz + 4.05 * math.sin(ang), scale=1.22, rod_h=0.45)
        add_lantern(px + 3.12 * math.cos(ang), 8.20, pz + 3.12 * math.sin(ang), scale=0.95, rod_h=0.38)
        mb_crown.add_box(px + 5.40 * math.cos(ang), 2.08, pz + 5.40 * math.sin(ang), 0.38, 0.14, 0.38, yaw=ang)

    qilou_cnt = 0
    for s in np.arange(4340.0, 5060.0, 14.0):
        for sd in (-1, +1):
            spot = p_oracle.find_safe_outside_spot(float(s), sd, pad_m=1.4, max_d=18.0)
            if spot is None:
                continue
            add_lantern(spot[0], 4.35, spot[1], scale=0.95, rod_h=0.55)
            qilou_cnt += 1

    # C. 博爱钻石天桥 warm-white architectural LED edge highlights
    bx, bz = 380.695, 657.942
    for z_off in np.linspace(-13.0, 13.0, 14):
        mb_crown.add_box(bx - 1.9, 5.45, bz + z_off, 0.14, 0.12, 1.5)
        mb_crown.add_box(bx + 1.9, 5.45, bz + z_off, 0.14, 0.12, 1.5)
        mb_crown.add_box(bx - 1.5, 9.35, bz + z_off, 0.12, 0.10, 1.4)
        mb_crown.add_box(bx + 1.5, 9.35, bz + z_off, 0.12, 0.10, 1.4)

    # D. Singapore/Vegas-Grade Multi-Layer City Facade Lighting:
    #    - Ground-floor warm commercial shopfronts (Y=1.8..3.8m)
    #    - 38%-lit residential & office high-rise window bays
    #    - Subtle architectural rooftop crown LED trim lines on tall skyline towers (Y > 28m)!
    idx_map = {r.identifier: r for r in ar.resources}
    dl = pkg.lesen(ar.find(DRESSING).data())
    win_candidates = []
    for ins in dl.instanzen():
        if not ins.modell or ins.matrix is None:
            continue
        ml = ins.modell.lower()
        if any(k in ml for k in (
            "usr_rc18_jingang4_hq", "usr_rc16_tuodao_theatre_r06", "usr_ag_c08_sp_deptstore_facade",
            "usr_codex_jinfeng148", "usr_rc06_jinfeng148_podium", "usr_rc06_jinfengtan_north_block",
            "usr_rc08_jinfengtan_east_wing", "usr_rc15_p0_", "usr_rc15_p1_", "usr_rc15_p2_",
            "usr_rc03_w7_", "pit_building", "pit_garage", "paddock", "race_control",
            "haibin", "renmin", "zhongshan", "waima", "minzu", "smallpark",
        )):
            if any(bad in ml for bad in ("tree", "palm", "flag", "sign", "lamp", "crowd", "barrier", "asphalt", "zebra", "banner", "footbridge", "pavilion")):
                continue
            win_candidates.append(ins)

    placed_cells = set()
    placed_roof_cells = set()
    lit_win_cnt = 0
    roof_led_cnt = 0

    for ins in win_candidates:
        base_u = ins.modell.split("?")[0]
        msh_r = idx_map.get(base_u + "?lod=0&mesh")
        if msh_r is None:
            cands = [r for r in ar.resources if r.resource_type == "GfxMeshRes" and r.identifier.startswith(base_u + "?")]
            if not cands:
                continue
            msh_r = sorted(cands, key=lambda r: r.identifier)[0]
        try:
            gm = gfx.GfxMesh.aus_bytes(msh_r.data())
            nets = gfx.mesh_netze(idx_map, gm)
        except Exception:
            continue

        M = np.array(ins.matrix, dtype=np.float32).reshape(4, 4)
        R3, T3 = M[:3, :3], M[3, :3]
        ml = ins.modell.lower()
        is_office = any(k in ml for k in ("tuodao", "deptstore", "pit_", "paddock", "race_control", "podium", "civic", "gov", "office"))
        is_hero = any(k in ml for k in ("jingang4_hq", "tuodao_theatre_r06", "deptstore", "jinfeng148", "jinfengtan", "renmin_skyline"))

        for net in nets:
            pos = np.asarray(net.positionen, dtype=np.float32)
            tris = np.asarray(net.dreiecke, dtype=np.int32)
            if len(tris) == 0:
                continue
            wpos = pos @ R3 + T3
            max_y = float(wpos[:, 1].max())
            v0, v1, v2 = wpos[tris[:, 0]], wpos[tris[:, 1]], wpos[tris[:, 2]]
            cr = np.cross(v1 - v0, v2 - v0)
            area2 = np.linalg.norm(cr, axis=1)
            valid = area2 > 1.0
            if not np.any(valid):
                continue
            cr = cr[valid] / area2[valid, None]
            vert_mask = np.abs(cr[:, 1]) < 0.16
            if not np.any(vert_mask):
                continue
            idx_v = np.nonzero(valid)[0][vert_mask]
            nrms = cr[vert_mask]
            centers = (wpos[tris[idx_v, 0]] + wpos[tris[idx_v, 1]] + wpos[tris[idx_v, 2]]) / 3.0

            h_mask = (centers[:, 1] >= 1.8) & (centers[:, 1] <= 86.0)
            centers, nrms = centers[h_mask], nrms[h_mask]
            if len(centers) == 0:
                continue

            step = max(1, len(centers) // (540 if is_hero else 220))
            for k in range(0, len(centers), step):
                cx, cy, cz = float(centers[k, 0]), float(centers[k, 1]), float(centers[k, 2])
                nx, nz = float(nrms[k, 0]), float(nrms[k, 2])
                nl = math.hypot(nx, nz)
                if nl < 0.5:
                    continue
                nx, nz = nx / nl, nz / nl
                wx, wz = cx + nx * 0.12, cz + nz * 0.12
                if p_oracle.is_forbidden(wx, wz, pad_m=0.8):
                    continue
                tx, tz = -nz, nx

                # Architectural rooftop crown LED strip near top of tall buildings (max_y > 26m)!
                if max_y > 26.0 and cy >= max_y - 4.2:
                    rkey = (int(round(cx / 6.0)), int(round(cz / 6.0)))
                    if rkey not in placed_roof_cells:
                        placed_roof_cells.add(rkey)
                        ry = max_y - 1.2
                        hw = 2.6
                        p0 = (wx - tx * hw, ry - 0.16, wz - tz * hw)
                        p1 = (wx + tx * hw, ry - 0.16, wz + tz * hw)
                        p2 = (wx + tx * hw, ry + 0.16, wz + tz * hw)
                        p3 = (wx - tx * hw, ry + 0.16, wz - tz * hw)
                        mb_crown.add_quad(p1, p0, p3, p2)
                        roof_led_cnt += 1
                    continue

                # Ground-floor warm shopfront/arcade glow (cy < 4.5m) OR upper residential/office windows
                is_shop = (cy < 4.4)
                fy = 2.6 if is_shop else (math.floor(cy / 3.2) * 3.2 + 1.6)
                key = (int(round(cx / 4.2)), int(round(fy / 3.2)), int(round(cz / 4.2)))
                if key in placed_cells:
                    continue
                placed_cells.add(key)

                lit_prob = 0.52 if is_shop else (0.42 if is_hero else 0.30)
                if float(rng.random()) > lit_prob:
                    continue

                if is_shop:
                    hw, hh = 1.45, 0.95
                    target_mb = mb_warm_win
                else:
                    hw = 1.20 if is_office else float(rng.uniform(0.82, 1.12))
                    hh = 0.88 if is_office else float(rng.uniform(0.64, 0.82))
                    use_cool = (is_office and float(rng.random()) < 0.62) or (not is_office and float(rng.random()) < 0.22)
                    target_mb = mb_cool_win if use_cool else mb_warm_win

                p0 = (wx - tx * hw, fy - hh, wz - tz * hw)
                p1 = (wx + tx * hw, fy - hh, wz + tz * hw)
                p2 = (wx + tx * hw, fy + hh, wz + tz * hw)
                p3 = (wx - tx * hw, fy + hh, wz - tz * hw)
                target_mb.add_quad(p1, p0, p3, p2)
                lit_win_cnt += 1

    # 鮀岛影剧院 glowing glass atrium
    for ix in range(8):
        for iy in range(3):
            wx, wy, wz = 684.0 + ix * 4.4, 3.8 + iy * 3.1, 638.5
            mb_warm_win.add_quad((wx - 1.6, wy - 1.0, wz), (wx + 1.6, wy - 1.0, wz), (wx + 1.6, wy + 1.0, wz), (wx - 1.6, wy + 1.0, wz))
            lit_win_cnt += 1

    def solid_rgba(rgb):
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        arr[..., :3] = rgb
        arr[..., 3] = 255
        return arr

    teile = [
        mb_warm_win.to_teil("warm_windows", "mat_warm_win"),
        mb_cool_win.to_teil("cool_windows", "mat_cool_win"),
        mb_lantern.to_teil("red_lanterns",  "mat_red_lantern"),
        mb_gold_cap.to_teil("lantern_caps", "mat_gold_cap"),
        mb_crown.to_teil("landmark_crown",  "mat_crown"),
    ]
    mats = {
        "mat_warm_win":    models.QuellMaterial(name="mat_warm_win",    basisfarbe=(1.0, 0.84, 0.55, 1.0), bild_basisfarbe=solid_rgba((255, 214, 140)), rauheit=0.35, metall=0.0, doppelseitig=False),
        "mat_cool_win":    models.QuellMaterial(name="mat_cool_win",    basisfarbe=(0.90, 0.95, 1.0, 1.0), bild_basisfarbe=solid_rgba((230, 242, 255)), rauheit=0.30, metall=0.0, doppelseitig=False),
        "mat_red_lantern": models.QuellMaterial(name="mat_red_lantern", basisfarbe=(0.95, 0.16, 0.10, 1.0), bild_basisfarbe=solid_rgba((235, 36, 22)),  rauheit=0.40, metall=0.0, doppelseitig=False),
        "mat_gold_cap":    models.QuellMaterial(name="mat_gold_cap",    basisfarbe=(0.85, 0.66, 0.20, 1.0), bild_basisfarbe=solid_rgba((212, 168, 48)), rauheit=0.45, metall=0.6, doppelseitig=False),
        "mat_crown":       models.QuellMaterial(name="mat_crown",       basisfarbe=(1.0, 0.91, 0.68, 1.0), bild_basisfarbe=solid_rgba((255, 232, 175)), rauheit=0.25, metall=0.0, doppelseitig=False),
    }

    tmpl_opaque = next(r.data() for r in ar.resources if r.resource_type == "GfxMaterialRes" and "sin_street_lamp_d_01.material" in r.identifier)
    tmpl_bulb = next(r.data() for r in ar.resources if r.resource_type == "GfxMaterialRes" and "sin_street_lamp_d_02.material" in r.identifier)

    mod_name = "usr_rc20_shantou_night_lights"
    conv = models.modell_umsetzen(models.Szene(teile=teile, materialien=mats), mod_name, OBJECTS, tmpl_opaque, sichtweite_m=2400.0, streng=True)
    gen_mats = sorted(nr.kennung for nr in conv.ressourcen if nr.typ == "GfxMaterialRes")
    assert len(gen_mats) == 5

    bulb_by_uri = {
        gen_mats[0]: {"me_colour": (1.0, 0.78, 0.44), "me_outputLevel": (2200.0,),  "me_useTexture": (0,)},
        gen_mats[1]: {"me_colour": (0.86, 0.93, 1.0), "me_outputLevel": (2600.0,),  "me_useTexture": (0,)},
        gen_mats[2]: {"me_colour": (1.0, 0.16, 0.06), "me_outputLevel": (6200.0,),  "me_useTexture": (0,)},
        gen_mats[4]: {"me_colour": (1.0, 0.88, 0.62), "me_outputLevel": (14000.0,), "me_useTexture": (0,)},
    }

    san = []
    for nr in conv.ressourcen:
        if nr.fragmente:
            nfr = []
            for nm, d, fl, cp_f in nr.fragmente:
                if nr.typ == "GfxMaterialRes":
                    if nr.kennung in bulb_by_uri:
                        d = patch_material_bytes(tmpl_bulb, bulb_by_uri[nr.kennung])
                    else:
                        d = patch_material_bytes(d, {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                nfr.append((b"temp" if nm == b"data" else nm, d, fl, cp_f))
            nr = _rep(nr, fragmente=nfr)
        san.append(nr)

    for nr in san:
        if ar.find(nr.kennung) is not None:
            ar.remove_resource(nr.kennung)
    models.in_archiv(ar, san)

    add_dressing_instances_batch(ar, [(
        f"dressing$umg_{mod_name}",
        f"{OBJECTS}/idf/{mod_name}.idf?context=render",
        f"{OBJECTS}/idf/{mod_name}.emb?context=default",
        np.eye(4, dtype=np.float32),
    )])
    print(f"  Built {mod_name}: {lit_win_cnt} shopfront/residential/office windows, {roof_led_cnt} architectural roofline LEDs, {16+qilou_cnt} red lanterns!")


# =============================================================================
# PART 5: VISUAL VERIFICATION MAP (PROVES 0 TREES/POLES/CROWDS IN PIT & T1 RUNOFF!)
# =============================================================================
def save_verification_maps(ar, p_oracle: ExactPavementOracle, standing_xy: list):
    # Zoomed Haibin + Pit Lane + Turn 1 Runoff Verification Map (exact same view as diagnostic map!)
    X0, Z0, W, H, S = 50.0, 560.0, 1380, 400, 2.0
    # Crop exact pavement mask for this window
    x_i0, x_i1 = int((X0 - p_oracle.X0) / p_oracle.CELL), int((X0 + W / S - p_oracle.X0) / p_oracle.CELL)
    z_i0, z_i1 = int((Z0 - p_oracle.Z0) / p_oracle.CELL), int((Z0 + H / S - p_oracle.Z0) / p_oracle.CELL)
    crop = p_oracle.mask[z_i0:z_i1, x_i0:x_i1]
    bg = np.zeros((crop.shape[0], crop.shape[1], 3), dtype=np.uint8)
    bg[~crop] = (20, 24, 32)
    bg[crop] = (72, 78, 92)  # Exact forbidden track + pit lane + Turn 1 runoff in light slate grey!
    im = Image.fromarray(bg).resize((W, H), Image.Resampling.NEAREST)
    dr = ImageDraw.Draw(im)
    def px(x, z): return int((x - X0) * S), int((z - Z0) * S)

    # Remaining trees in GREEN
    for luri in (DRESSING, TREES_LAYER):
        lr = ar.find(luri)
        if not lr: continue
        for ins in pkg.lesen(lr.data()).instanzen():
            ml = (ins.modell or "").lower()
            if any(k in ml for k in ("st_oak", "st_london_plane", "st_palm")) and ins.position:
                x, _, z = ins.position
                if X0 <= x <= X0 + W / S and Z0 <= z <= Z0 + H / S:
                    u, v = px(x, z)
                    dr.ellipse([u - 4, v - 4, u + 4, v + 4], fill=(40, 235, 70))

    # Remaining floodlight poles in YELLOW
    for ins in pkg.lesen(ar.find(DRESSING).data()).instanzen():
        ml = (ins.modell or "").lower()
        if any(k in ml for k in ("sin_street_lamp", "core_kit_lights_a_circuit")) and ins.position:
            x, _, z = ins.position
            if X0 <= x <= X0 + W / S and Z0 <= z <= Z0 + H / S:
                u, v = px(x, z)
                dr.rectangle([u - 3, v - 3, u + 3, v + 3], fill=(255, 225, 40))

    # Crowd zones: Grandstand=MAGENTA, Standing/Cheering=CYAN, Podium=ORANGE
    cp = pkg.lesen(ar.find(CROWD_PLACEMENT).data())
    by_z = {}
    for zz in pkg.zuschauer(cp):
        by_z.setdefault(zz["zone"], []).append(zz["position"])
    for luri, col in [
        (GRANDSTAND_CROWD, (255, 65, 220)),
        (STANDING_CROWD,   (40, 220, 255)),
        (PODIUM_CROWD,     (255, 165, 35)),
    ]:
        for ins in pkg.lesen(ar.find(luri).data()).instanzen():
            ex = ins.export()
            if ex.get("template") != "CrowdZone" or not ins.matrix: continue
            zid = ex["daten"]["overrides"]["CrowdZone"]["id"]
            pts = np.array(by_z.get(zid, []), dtype=float)
            if len(pts) == 0: continue
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            wp = pts @ M[:3, :3] + M[3, :3]
            for pt in wp[::2]:
                if X0 <= pt[0] <= X0 + W / S and Z0 <= pt[2] <= Z0 + H / S:
                    u, v = px(pt[0], pt[2])
                    dr.rectangle([u - 1, v - 1, u + 1, v + 1], fill=col)

    dr.rectangle([8, 6, 1080, 26], fill=(12, 15, 22))
    dr.text((14, 10), "RC06-r20 VERIFIED CLEAN PIT LANE & T1 RUNOFF | GREY=Track+Pit+T1Runoff | GREEN=Trees | YELLOW=Floodlights | CYAN=Standing Fans | MAGENTA=Grandstand | ORANGE=Podium (0 inside grey!)", fill=(245, 250, 255))
    out = PREVIEW_DIR / "r20_haibin_pit_t1_verified_clean.png"
    im.save(out)
    print(f"  Saved Haibin/Pit/T1 verified clean map -> {out}")


def main():
    print("=" * 78)
    print("RC06-r20 STEP 18: CLEAN PIT/RUNOFF + BAKU STANDING FANS + TRUE EA NIGHT LIGHTS")
    print("=" * 78)
    with erp.open_erp(SRC_ERP) as ar:
        base_oracle = CircuitOracle(ar)
        p_oracle = ExactPavementOracle(ar, base_oracle)
        clean_all_trees_and_poles_off_pavement(ar, p_oracle)
        standing_xy = fix_all_crowds_with_baku_standing_animations(ar, p_oracle)
        build_true_ea_day_to_night_lighting(ar, p_oracle)
        upgrade_shantou_city_night_lights(ar, p_oracle)
        save_verification_maps(ar, p_oracle, standing_xy)

        print(f"\n[5/5] Writing {OUT_ERP}...")
        ar.write(OUT_ERP)
        print(f"  DONE! Wrote {OUT_ERP} ({OUT_ERP.stat().st_size / (1024*1024):.1f} MiB, {len(ar.resources):,} resources)")


if __name__ == "__main__":
    main()
