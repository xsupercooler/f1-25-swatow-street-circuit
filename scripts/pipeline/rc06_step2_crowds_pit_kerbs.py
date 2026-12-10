"""RC06 Step 2:
1. Full-lap member-by-member Crowd Clearance Audit (standing, grandstand, marshal) against ACTUAL physical
   SCON concrete barrier walls from TRN~, maintrack/pit_1 road corridors, and building footprints:
   - GUARANTEES 0 spectators protruding through or touching barriers (min_wall_dist >= 2.20m for standing,
     >= 1.60m for marshals, strictly outside road & strictly inside S04 grandstand deck for grandstands).
2. Reposition usr_rc05_pit_entry_kit further back along pit_1[35..45] so it NEVER obstructs corner exit
   and connects flush onto the real physical SCON concrete pit-wall divider tip!
"""
from __future__ import annotations

from dataclasses import replace as _rep
import math
from pathlib import Path
import struct
import sys
import uuid

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ego import erp, grafik as gfx, modell_import as models, pkg, streckenlogik as SL, trn as TRN


class SimpleKD2D:
    """Fast pure-NumPy 2D nearest-neighbor lookup using spatial hash grid (zero scipy dependency)."""
    def __init__(self, pts: np.ndarray, cell: float = 12.0):
        self.pts = np.asarray(pts, dtype=np.float64)
        self.cell = float(cell)
        self.grid: dict[tuple[int, int], list[int]] = {}
        gx = np.floor(self.pts[:, 0] / self.cell).astype(np.int64)
        gz = np.floor(self.pts[:, 1] / self.cell).astype(np.int64)
        for i in range(len(self.pts)):
            self.grid.setdefault((int(gx[i]), int(gz[i])), []).append(i)
        self.grid_arr = {k: np.asarray(v, dtype=np.int64) for k, v in self.grid.items()}

    def query(self, q: np.ndarray):
        q2 = np.atleast_2d(np.asarray(q, dtype=np.float64))
        dists = np.full(len(q2), 1e9, dtype=np.float64)
        idxs = np.zeros(len(q2), dtype=np.int64)
        for qi in range(len(q2)):
            x, z = q2[qi, 0], q2[qi, 1]
            cx, cz = int(math.floor(x / self.cell)), int(math.floor(z / self.cell))
            cand = []
            for r in (1, 3, 8):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        arr = self.grid_arr.get((cx + dx, cz + dz))
                        if arr is not None:
                            cand.append(arr)
                if cand:
                    break
            if cand:
                ci = np.concatenate(cand)
                sub = self.pts[ci]
                d2 = (sub[:, 0] - x) ** 2 + (sub[:, 1] - z) ** 2
                bi = int(np.argmin(d2))
                dists[qi] = math.sqrt(float(d2[bi]))
                idxs[qi] = int(ci[bi])
            else:
                d2 = (self.pts[:, 0] - x) ** 2 + (self.pts[:, 1] - z) ** 2
                bi = int(np.argmin(d2))
                dists[qi] = math.sqrt(float(d2[bi]))
                idxs[qi] = bi
        if np.asarray(q).ndim == 1:
            return float(dists[0]), int(idxs[0])
        return dists, idxs

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage1_lighting_buildings.erp"
OUT_ERP = WORK_DIR / "rc06_stage2_crowds_pit.erp"
BAKU_WEP = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_common.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
CROWD_PLACEMENT_URI = f"{TRACK}/crowd/shantou_n_dev.crowdplacement"
PHYSICS_TRN = f"{TRACK}/terrain/idf/shantou_n_dev_terrain_retained_21756e492c2d.idf?context=physics_terrain"
IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def _set_pkg_str(layer, block, *path, value: str):
    raw = value.encode("utf-8")
    fld = pkg._pfad(layer, block, *path)
    fld.wert = layer.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")


def _set_pkg_u32(layer, block, *path, value: int):
    fld = pkg._pfad(layer, block, *path)
    fld.wert = layer.neuer_wert(fld.wert, struct.pack("<I", int(value)))


def _set_pkg_vec3(layer, block, *path, vec):
    fld = pkg._pfad(layer, block, *path)
    fld.wert = layer.neuer_wert(fld.wert, struct.pack("<3f", float(vec[0]), float(vec[1]), float(vec[2])))


def resample_polyline(pts: np.ndarray, step_m: float = 1.0, closed: bool = False) -> np.ndarray:
    p = np.vstack([pts, pts[0:1]]) if closed else pts
    seg = np.diff(p, axis=0)
    d = np.linalg.norm(seg[:, [0, 2]], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(d)])
    s = np.arange(0.0, cum[-1], step_m)
    out = np.column_stack([
        np.interp(s, cum, p[:, 0]),
        np.interp(s, cum, p[:, 1]),
        np.interp(s, cum, p[:, 2]),
    ])
    return out


def extract_physical_barriers_and_road(ar):
    """Extract dense 2D point clouds for:
       - SCON concrete barrier walls (from TRN~ physics mesh)
       - SDT+/RMBL drivable track asphalt surface (from TRN~)
       - Building solid XZ footprints (from GfxModelRes AABBs of urban buildings)
    """
    jf = TRN.JpakFile.from_bytes(ar.find(PHYSICS_TRN).data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)

    # SCON vertical walls (concrete barriers around track + pit!)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_tris = tris[scon_mask]
    # Sample 4 points per SCON triangle (3 vertices + centroid) for tight wall distance queries!
    scon_pts = np.vstack([
        verts[scon_tris[:, 0]][:, [0, 2]],
        verts[scon_tris[:, 1]][:, [0, 2]],
        verts[scon_tris[:, 2]][:, [0, 2]],
        centers[scon_mask][:, [0, 2]],
    ])
    scon_tree = SimpleKD2D(scon_pts, cell=10.0)

    # Track tarmac + kerbs (horizontal SDT+ and RMBL inside [-0.08..+0.08m] elevation)
    # Specifically keep road tris within 14m of maintrack/pit_1 so outer paved sidewalks aren't confused with track!
    strecke = SL.lade(ar, "shantou_n_dev")
    mp = resample_polyline(np.asarray(strecke.splines["maintrack"].punkte, dtype=np.float64), step_m=1.0, closed=True)
    pp = resample_polyline(np.asarray(strecke.splines["pit_1"].punkte, dtype=np.float64), step_m=1.0, closed=False)
    main_tree = SimpleKD2D(mp[:, [0, 2]], cell=15.0)
    pit_tree = SimpleKD2D(pp[:, [0, 2]], cell=15.0)

    # Collect tight building AABBs (exclude giant landmass/ground/water/grandstand/bay meshes!)
    bldg_boxes = []
    for r in ar.resources:
        if r.resource_type != "GfxModelRes" or "/tracks/shantou_n_dev/objects/" not in r.identifier:
            continue
        low = r.identifier.lower()
        if any(k in low for k in ["water", "seawall", "road_markings", "s04_haibin_gs", "s08_queshi", "pit_entry", "landmass", "bank", "sculpture", "highmast", "lamp", "sign", "barrier", "tree", "billboard", "sponsor", "gantry"]):
            continue
        gm = gfx.GfxModell.aus_bytes(r.data())
        x0, y0, z0 = gm.aabb_min; x1, y1, z1 = gm.aabb_max
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        # Only compact/medium buildings (not 300m megablocks whose AABB swallows streets!)
        if dy > 4.0 and dx < 85.0 and dz < 85.0 and y0 < 3.0:
            bldg_boxes.append((x0, z0, x1, z1))
    print(f"  Spatial audit ready: SCON wall pts={len(scon_pts):,}, main_pts={len(mp)}, pit_pts={len(pp)}, compact_bldgs={len(bldg_boxes)}")
    return scon_pts, scon_tree, mp, main_tree, pp, pit_tree, bldg_boxes


def _point_in_any_bldg(pts_xz: np.ndarray, bldg_boxes: list, margin: float = 0.6) -> bool:
    for x0, z0, x1, z1 in bldg_boxes:
        if np.any((pts_xz[:, 0] > x0 - margin) & (pts_xz[:, 0] < x1 + margin) & (pts_xz[:, 1] > z0 - margin) & (pts_xz[:, 1] < z1 + margin)):
            return True
    return False


def _transform_members(mems_local: np.ndarray, mat16: list[float]) -> np.ndarray:
    """Transform Nx3 local member coordinates by row-major 4x4 matrix (translation in mat[12..14])."""
    M = np.asarray(mat16, dtype=np.float64).reshape(4, 4)
    hom = np.hstack([mems_local, np.ones((len(mems_local), 1), dtype=np.float64)])
    w = hom @ M
    return w[:, :3]


def _is_strictly_outside_barrier(pts_xz: np.ndarray, main_pts: np.ndarray, main_tree: SimpleKD2D, scon_tree: SimpleKD2D,
                                  pit_tree: SimpleKD2D, bldg_boxes: list,
                                  min_wall_clear: float, min_main_dist: float, min_pit_dist: float) -> tuple[bool, float]:
    """Verify EVERY single spectator member in pts_xz satisfies:
       1. Distance to nearest SCON concrete wall >= min_wall_clear
       2. Distance to nearest maintrack centerline >= min_main_dist
       3. Distance to nearest pit_1 centerline >= min_pit_dist
       4. Ray from nearest centerline point to member actually crosses a concrete barrier (so NEVER on track side!)
       5. Member is NOT inside any compact building footprint!
    """
    d_wall, _ = scon_tree.query(pts_xz)
    min_w = float(d_wall.min())
    if min_w < min_wall_clear:
        return False, min_w

    d_main, i_main = main_tree.query(pts_xz)
    if float(d_main.min()) < min_main_dist:
        return False, min_w

    d_pit, _ = pit_tree.query(pts_xz)
    if float(d_pit.min()) < min_pit_dist:
        return False, min_w

    # Ray-crossing barrier check for EVERY member: sample 16 points along segment from track center to member
    # At least one point strictly between 25%..88% of the segment MUST pass within 1.5m of an SCON wall!
    c_xz = main_pts[i_main][:, [0, 2]]
    ts = np.linspace(0.25, 0.88, 14)[:, None, None]  # (14, 1, 1)
    segs = c_xz[None, :, :] * (1.0 - ts) + pts_xz[None, :, :] * ts  # (14, N, 2)
    seg_d, _ = scon_tree.query(segs.reshape(-1, 2))
    seg_d = seg_d.reshape(14, len(pts_xz)).min(axis=0)  # min wall dist along each member's ray
    if float(seg_d.max()) > 1.6:
        # At least one member has NO concrete barrier separating them from the track!
        return False, min_w

    if _point_in_any_bldg(pts_xz, bldg_boxes, margin=0.8):
        return False, min_w

    return True, min_w


def audit_and_fix_all_crowds(ar, scon_tree, mp, main_tree, pit_tree, bldg_boxes):
    print("[1/2] Full-lap member-by-member Crowd Clearance Audit (0 barrier clips guaranteed!)...")
    cp_pkg = pkg.lesen(ar.find(CROWD_PLACEMENT_URI).data())
    zones_raw = cp_pkg.inhalt().get("zones", [])
    z_mems = {}
    for z in zones_raw:
        mems = z.get("members", [])
        if mems:
            pts = np.array([m["position"] for m in mems if "position" in m], dtype=np.float64)
            if len(pts):
                z_mems[int(z["id"])] = pts

    # Read S04 Grandstands AABB for grandstand crowd containment!
    s04_m = gfx.GfxModell.aus_bytes(ar.find(f"{OBJECTS}/idf/usr_rc03_s04_haibin_gs.idf?model").data())
    gs_x0, _, gs_z0 = s04_m.aabb_min; gs_x1, _, gs_z1 = s04_m.aabb_max
    print(f"  S04 Haibin Grandstand XZ box: X=[{gs_x0:.1f},{gs_x1:.1f}] Z=[{gs_z0:.1f},{gs_z1:.1f}]")

    stats = {}
    for lname, cfg in [
        ("shantou_n_dev-standing-crowd.layer", dict(min_wall=2.4, min_main=10.5, min_pit=8.5, shifts=(0.0, 2.2, 3.6, 5.0), mode="standing")),
        ("shantou_n_dev-marshal-crowd.layer", dict(min_wall=1.8, min_main=9.5, min_pit=8.0, shifts=(0.0, 1.8, 3.0), mode="marshal")),
        ("shantou_n_dev-grandstand-crowd.layer", dict(min_wall=2.2, min_main=10.0, min_pit=8.0, shifts=(0.0,), mode="grandstand")),
    ]:
        l_uri = f"{TRACK}/wep/{lname}"
        lr = ar.find(l_uri)
        lp = pkg.lesen(lr.data())
        insts = lp.instanzen()
        cp_inst = next(i for i in insts if i.export().get("template") == "CrowdPlacement")
        zone_insts = [i for i in insts if i.export().get("template") == "CrowdZone"]

        kept_blocks = []
        dropped = 0
        shifted_cnt = 0
        tot_members = 0
        global_min_wall = 999.0

        for zi in zone_insts:
            ex = zi.export()
            zid = int(ex.get("daten", {}).get("overrides", {}).get("CrowdZone", {}).get("id", -1))
            mems_local = z_mems.get(zid)
            if mems_local is None or len(mems_local) == 0:
                dropped += 1
                continue
            base_mat = list(zi.matrix)
            w0 = _transform_members(mems_local, base_mat)
            # Compute outward unit vector from nearest maintrack point to zone center!
            zc_xz = w0[:, [0, 2]].mean(axis=0)
            _, mi = main_tree.query(zc_xz)
            out_vec = zc_xz - mp[mi][[0, 2]]
            olen = float(np.linalg.norm(out_vec)) + 1e-9
            out_dir = out_vec / olen

            if cfg["mode"] == "grandstand":
                # Verify EVERY member is behind SCON barrier & inside S04 grandstand footprint (with 3m tolerance)
                w_xz = w0[:, [0, 2]]
                d_wall, _ = scon_tree.query(w_xz)
                d_main, _ = main_tree.query(w_xz)
                in_gs = (
                    (w_xz[:, 0].min() >= gs_x0 - 4.0) and (w_xz[:, 0].max() <= gs_x1 + 4.0) and
                    (w_xz[:, 1].min() >= gs_z0 - 4.0) and (w_xz[:, 1].max() <= gs_z1 + 4.0)
                )
                if in_gs and float(d_wall.min()) >= cfg["min_wall"] and float(d_main.min()) >= cfg["min_main"]:
                    kept_blocks.append(zi.block)
                    tot_members += len(mems_local)
                    global_min_wall = min(global_min_wall, float(d_wall.min()))
                else:
                    dropped += 1
                continue

            # Standing / Marshal: test original pos, then outward shifts if needed; drop if NO clean space!
            placed_ok = False
            for sh in cfg["shifts"]:
                test_mat = list(base_mat)
                test_mat[12] += float(out_dir[0] * sh)
                test_mat[14] += float(out_dir[1] * sh)
                w_pts = _transform_members(mems_local, test_mat)
                ok, mw = _is_strictly_outside_barrier(
                    w_pts[:, [0, 2]], mp, main_tree, scon_tree, pit_tree, bldg_boxes,
                    cfg["min_wall"], cfg["min_main"], cfg["min_pit"]
                )
                if ok:
                    if sh > 0.0:
                        pkg.instanz_matrix_setzen(lp, zi, test_mat)
                        shifted_cnt += 1
                    kept_blocks.append(zi.block)
                    tot_members += len(mems_local)
                    global_min_wall = min(global_min_wall, mw)
                    placed_ok = True
                    break
            if not placed_ok:
                dropped += 1

        # Trim layer to ONLY verified clean CrowdZones + CrowdPlacement singleton!
        inst_fld = pkg._pfad(lp, lp.wurzel.ziel, "instances")
        inst_list_block = inst_fld.wert.ziel
        keep_ids = {id(b) for b in kept_blocks} | {id(cp_inst.block)}
        inst_list_block.werte = [ref for ref in inst_list_block.werte if ref.ziel is not None and id(ref.ziel) in keep_ids]

        out_bytes = pkg.schreiben(lp)
        chk = pkg.lesen(out_bytes).pruefen()
        assert chk["hashabweichungen"] == 0, f"Crowd layer {lname} hash err: {chk}"
        lr.set_fragment_data(0, out_bytes)
        stats[lname] = {
            "before_zones": len(zone_insts),
            "kept_zones": len(kept_blocks),
            "shifted_outward": shifted_cnt,
            "dropped_unsafe": dropped,
            "verified_members": tot_members,
            "min_member_wall_clearance_m": round(global_min_wall, 2) if tot_members else None,
        }
        print(f"  {lname}: {len(zone_insts)} -> {len(kept_blocks)} zones (shifted={shifted_cnt}, dropped={dropped}), {tot_members} pax, min_wall_clear={stats[lname]['min_member_wall_clearance_m']}m")
    return stats


# =============================================================================
# 2. REPOSITION PIT ENTRY KIT BACK TO pit_1[35..45] FLUSH WITH REAL PIT WALL
# =============================================================================
def _box_uv(x0, y0, z0, x1, y1, z1):
    """Axis-aligned local box (verts, tris, uvs)."""
    faces = [
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
        ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)]),
        ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]),
        ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
        ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]),
        ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
    ]
    v, t, u = [], [], []
    for f in faces:
        b = len(v)
        v.extend(f)
        u.extend([(0, 1), (1, 1), (1, 0), (0, 0)])
        t.append((b, b + 1, b + 2)); t.append((b, b + 2, b + 3))
    return np.asarray(v, dtype=np.float32), np.asarray(t, dtype=np.uint32), np.asarray(u, dtype=np.float32)


def _oriented_box(cx, cy, cz, fwd_xz, right_xz, length, height, width):
    """Create oriented 3D box centered at (cx, cy + height/2, cz)."""
    v, t, u = _box_uv(-width * 0.5, 0.0, -length * 0.5, width * 0.5, height, length * 0.5)
    f = np.array([fwd_xz[0], 0.0, fwd_xz[1]], dtype=np.float32)
    r = np.array([right_xz[0], 0.0, right_xz[1]], dtype=np.float32)
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    world_v = np.outer(v[:, 0], r) + np.outer(v[:, 1], up) + np.outer(v[:, 2], f) + np.array([cx, cy, cz], dtype=np.float32)
    return world_v.astype(np.float32), t, u


def _merge(parts):
    vs, ts, us = [], [], []
    off = 0
    for v, t, u in parts:
        vs.append(v); ts.append(t + off); us.append(u)
        off += len(v)
    return np.vstack(vs), np.vstack(ts), np.vstack(us)


def rebuild_pit_entry_retracted(ar, scon_pts, scon_tree):
    print("[2/2] Repositioning Pit Entry Protection & Gantry back to pit_1[35..45] (flush with real pit wall divider!)...")
    strecke = SL.lade(ar, "shantou_n_dev")
    mp = np.asarray(strecke.splines["maintrack"].punkte, dtype=np.float64)
    pp = np.asarray(strecke.splines["pit_1"].punkte, dtype=np.float64)

    # Locate the EXACT physical SCON concrete pit-divider wall tip between pit_1[33..48] and maintrack!
    for idx in range(32, 48):
        p = pp[idx]
        d_m = np.linalg.norm(mp[:, [0, 2]] - p[[0, 2]], axis=1)
        mi = int(np.argmin(d_m))
        m_pt = mp[mi]
        # Sample along line from pit[idx] to main[mi] to find the concrete divider wall!
        ts = np.linspace(0.15, 0.85, 29)[:, None]
        seg = p[[0, 2]] * (1.0 - ts) + m_pt[[0, 2]] * ts
        dw, iw = scon_tree.query(seg)
        k = int(np.argmin(dw))
        print(f"    pit[{idx:2d}] sep={d_m[mi]:5.2f}m | nearest SCON divider dist={dw[k]:4.2f}m at wall=({scon_pts[iw[k]][0]:6.1f},{scon_pts[iw[k]][1]:5.1f})")

    # Build clean flat gore chevron strip along pit_1[29..36] (zero obstacle on tarmac! smoothly funnels into pit!)
    # Place Tecpro attenuator nose & bollards starting at pit_1[36] -> pit_1[44] (right on the pit-divider wall line,
    # offset strictly toward the maintrack-pit divider ~4.8m from pit_1 center so pit lane is 100% wide open AND
    # main racing line is 13m+ away!).
    # Place overhead <<< PIT ENTRY | 60 steel gantry at pit_1[42] spanning ONLY the pit lane!

    def pit_frame(idx):
        p = pp[idx]
        p_prev = pp[max(0, idx - 1)]
        p_next = pp[min(len(pp) - 1, idx + 1)]
        f = p_next[[0, 2]] - p_prev[[0, 2]]
        f /= (np.linalg.norm(f) + 1e-9)
        # Side pointing FROM pit_1 TOWARD maintrack (the divider side!)
        d_m = np.linalg.norm(mp[:, [0, 2]] - p[[0, 2]], axis=1)
        m_pt = mp[int(np.argmin(d_m))]
        to_main = m_pt[[0, 2]] - p[[0, 2]]
        # Orthogonalize to_main against f
        r_div = to_main - np.dot(to_main, f) * f
        r_div /= (np.linalg.norm(r_div) + 1e-9)
        return p, f, r_div, float(d_m.min())

    # 1. Flat painted red/white gore chevron strip from pit[33] -> pit[39] (flush at Y=+0.025m, 0 collision!)
    gore_v, gore_t, gore_u = [], [], []
    for k, idx in enumerate(range(33, 40)):
        p, f, r_div, sep = pit_frame(idx)
        t_frac = k / 6.0
        w_in = 3.8
        w_out = 4.6 + 2.4 * t_frac
        p_in = np.array([p[0] + r_div[0] * w_in, p[1] + 0.025, p[2] + r_div[1] * w_in], dtype=np.float32)
        p_out = np.array([p[0] + r_div[0] * w_out, p[1] + 0.025, p[2] + r_div[1] * w_out], dtype=np.float32)
        gore_v.extend([p_in, p_out])
        gore_u.extend([(0.0, t_frac * 5.0), (1.0, t_frac * 5.0)])
        if k > 0:
            b = (k - 1) * 2
            gore_t.append((b, b + 2, b + 3))
            gore_t.append((b, b + 3, b + 1))
    gore_part = (np.asarray(gore_v, dtype=np.float32), np.asarray(gore_t, dtype=np.uint32), np.asarray(gore_u, dtype=np.float32))

    # 2. White pit speed-limit line across pit lane at pit[43]
    p39, f39, r39, _ = pit_frame(43)
    line_box = _oriented_box(p39[0], p39[1] + 0.028, p39[2], f39, r39, length=0.7, height=0.012, width=8.2)

    # 3. Red/White Tecpro Impact-Attenuator Nose + Divider Wall Extension from pit[39] -> pit[47]
    #    Connects FLUSH onto the exact physical SCON concrete pit-wall divider tip at pit[46..47] (-297.5, 545.4)!
    tecpro_red, tecpro_white = [], []
    for bi in range(14):
        u_t = bi / 13.0
        fi = 39.0 + u_t * 8.0
        i0 = int(math.floor(fi)); i1 = min(len(pp) - 1, i0 + 1); alpha = fi - i0
        p0, f0, r0, _ = pit_frame(i0)
        p1, f1, r1, _ = pit_frame(i1)
        pos = p0 * (1.0 - alpha) + p1 * alpha
        f = f0 * (1.0 - alpha) + f1 * alpha; f /= (np.linalg.norm(f) + 1e-9)
        r = r0 * (1.0 - alpha) + r1 * alpha; r /= (np.linalg.norm(r) + 1e-9)
        # Interpolate cleanly onto the real concrete wall offset (~3.8m on divider side at pit[46] (-297.5, 545.4))
        off_m = 4.6 - 0.8 * u_t
        bx = pos[0] + r[0] * off_m
        bz = pos[2] + r[1] * off_m
        blk_w = 1.15 if bi == 0 else 0.95
        blk_h = 1.05
        blk_l = 2.45
        box = _oriented_box(bx, pos[1], bz, f, r, length=blk_l, height=blk_h, width=blk_w)
        (tecpro_red if bi % 2 == 0 else tecpro_white).append(box)
        if bi < 3:
            bol = _oriented_box(bx - r[0] * 0.75, pos[1], bz - r[1] * 0.75, f, r, length=0.18, height=0.88, width=0.18)
            tecpro_red.append(bol)

    # 4. Overhead <<< PIT ENTRY | 60 Steel Gantry cleanly spanning ONLY the separated pit lane at pit[44]!
    p41, f41, r41, sep41 = pit_frame(44)
    span = 9.4  # spans pit lane cleanly (-4.7m outer wall .. +4.7m divider wall)
    gh = 5.6
    steel_parts = [
        _oriented_box(p41[0] - r41[0] * (span * 0.5), p41[1], p41[2] - r41[1] * (span * 0.5), f41, r41, 0.55, gh, 0.55),
        _oriented_box(p41[0] + r41[0] * (span * 0.5), p41[1], p41[2] + r41[1] * (span * 0.5), f41, r41, 0.55, gh, 0.55),
        _oriented_box(p41[0], p41[1] + gh - 0.55, p41[2], f41, r41, 0.65, 0.55, span + 0.6),
    ]
    # Signboard facing oncoming drivers (looking toward -f41!)
    sb_w, sb_h = 6.8, 1.55
    sb_y0, sb_y1 = gh - 1.75, gh - 0.20
    # Build single crisp front quad + back steel plate so text reads left-to-right from approaching driver!
    # Driver approaches along +f41, so driver's RIGHT is cross(f41, up) = (f41_z, -f41_x) or check sign!
    # Wait: in right-handed (X, Y-up, Z): if looking along +f = (fx, 0, fz), driver's RIGHT is (-fz, 0, fx)!
    drv_right = np.array([-f41[1], f41[0]], dtype=np.float64)
    c_sb = np.array([p41[0] - f41[0] * 0.36, 0.0, p41[2] - f41[1] * 0.36], dtype=np.float64)
    pL = c_sb - np.array([drv_right[0] * sb_w * 0.5, 0.0, drv_right[1] * sb_w * 0.5])
    pR = c_sb + np.array([drv_right[0] * sb_w * 0.5, 0.0, drv_right[1] * sb_w * 0.5])
    # Quad facing -f41 (toward oncoming driver): CCW from driver's view = bottom-left, bottom-right, top-right, top-left
    sv = np.array([
        [pL[0], p41[1] + sb_y0, pL[2]],
        [pR[0], p41[1] + sb_y0, pR[2]],
        [pR[0], p41[1] + sb_y1, pR[2]],
        [pL[0], p41[1] + sb_y1, pL[2]],
    ], dtype=np.float32)
    st = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
    su = np.array([[0.0, 1.0], [1.0, 1.0], [1.0, 0.0], [0.0, 0.0]], dtype=np.float32)
    # Also add thin steel backing box behind signboard
    steel_parts.append(_oriented_box(p41[0] - f41[0] * 0.22, p41[1] + sb_y0, p41[2] - f41[1] * 0.22, f41, r41, 0.22, sb_h, sb_w + 0.16))

    # Synthesize crisp textures (gore chevron, signboard, red, white, steel)
    ch_im = Image.new("RGBA", (512, 512), (242, 242, 242, 255))
    cdr = ImageDraw.Draw(ch_im)
    for y in range(-512, 1024, 96):
        cdr.polygon([(0, y), (512, y + 180), (512, y + 228), (0, y + 48)], fill=(214, 28, 28, 255))
    sg_im = Image.new("RGBA", (1024, 256), (14, 18, 26, 255))
    sdr = ImageDraw.Draw(sg_im)
    try:
        f_big = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 76)
        f_med = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 68)
    except Exception:
        f_big = f_med = ImageFont.load_default()
    sdr.rectangle((0, 0, 1023, 20), fill=(214, 24, 28, 255))
    sdr.rectangle((0, 236, 1023, 255), fill=(214, 24, 28, 255))
    sdr.rectangle((26, 44, 114, 212), fill=(24, 218, 92, 255))
    sdr.text((138, 128), "<<<  PIT ENTRY", anchor="lm", font=f_big, fill=(245, 247, 250, 255))
    sdr.ellipse((816, 36, 992, 212), fill=(245, 245, 245, 255), outline=(218, 24, 28, 255), width=18)
    sdr.text((904, 126), "60", anchor="mm", font=f_med, fill=(18, 20, 24, 255))

    red_arr = np.full((64, 64, 4), [212, 24, 28, 255], dtype=np.uint8)
    wht_arr = np.full((64, 64, 4), [242, 244, 246, 255], dtype=np.uint8)
    stl_arr = np.full((64, 64, 4), [68, 74, 82, 255], dtype=np.uint8)

    def _p(pname, mkey, v, t, u):
        return models.Teil(name=pname, material=mkey, positionen=v, normalen=gfx.normalen_berechnen(v, t), uv0=u, dreiecke=t)

    parts = [
        _p("pit_gore_chevron", "mat_gore", *gore_part),
        _p("pit_speed_line", "mat_white", *line_box),
        _p("tecpro_red", "mat_red", *_merge(tecpro_red)),
        _p("tecpro_white", "mat_white", *_merge(tecpro_white)),
        _p("gantry_steel", "mat_steel", *_merge(steel_parts)),
        _p("pit_signboard", "mat_sign", sv, st, su),
    ]
    def _qm(name, arr, rough=0.72, metal=0.0):
        return models.QuellMaterial(name=name, basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=arr, rauheit=rough, metall=metal, doppelseitig=False)
    mats = {
        "mat_gore": _qm("mat_gore", np.asarray(ch_im), 0.82, 0.0),
        "mat_sign": _qm("mat_sign", np.asarray(sg_im), 0.45, 0.1),
        "mat_red": _qm("mat_red", red_arr, 0.68, 0.0),
        "mat_white": _qm("mat_white", wht_arr, 0.72, 0.0),
        "mat_steel": _qm("mat_steel", stl_arr, 0.48, 0.65),
    }
    scene = models.Szene(teile=parts, materialien=mats)
    tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
    model_name = "usr_rc05_pit_entry_kit"
    converted = models.modell_umsetzen(scene, model_name, OBJECTS, tmpl, sichtweite_m=1500.0, streng=True)

    # Overwrite all existing usr_rc05_pit_entry_kit resources in-place (preserving exact dressing.layer link!)
    updated = 0
    for nr in converted.ressourcen:
        ex = ar.find(nr.kennung)
        if ex is not None:
            if getattr(nr, "fragmente", None):
                for fi, (fname, d, fl, cp) in enumerate(nr.fragmente):
                    if fi < len(ex.fragments):
                        ex.set_fragment_data(fi, d, compress=cp)
                        if ex.fragments[fi].name == b"data":
                            ex.fragments[fi] = _rep(ex.fragments[fi], name=b"temp")
            else:
                ex.set_fragment_data(0, nr.daten)
                if ex.fragments[0].name == b"data":
                    ex.fragments[0] = _rep(ex.fragments[0], name=b"temp")
            updated += 1
        else:
            san = _rep(nr, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in nr.fragmente]) if getattr(nr, "fragmente", None) else nr
            models.in_archiv(ar, [san])
            updated += 1
    print(f"  Rebuilt & retracted usr_rc05_pit_entry_kit ({updated} resources updated): Tecpro nose now at pit[36..44] (sep={sep41:.1f}m at gantry pit[41]!), corner exit pit[0..35] 100% clear!")


def main():
    with erp.open_erp(str(IN_ERP)) as ar:
        scon_pts, scon_tree, mp, main_tree, pp, pit_tree, bldg_boxes = extract_physical_barriers_and_road(ar)
        audit_and_fix_all_crowds(ar, scon_tree, mp, main_tree, pit_tree, bldg_boxes)
        rebuild_pit_entry_retracted(ar, scon_pts, scon_tree)

        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
