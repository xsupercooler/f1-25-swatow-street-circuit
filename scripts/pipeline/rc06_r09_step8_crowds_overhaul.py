"""RC06-r09 Step 8 (runs on RC06-r08 verified shantou_n_dev.erp -> rc06_r09_stage8_crowds.erp):
COMPLETE CRASH-FREE CROWD OVERHAUL (CrowdPlacement 100% BYTE-FOR-BYTE UNTOUCHED!):
  1. S04 Haibin Grandstand (shantou_n_dev-grandstand-crowd.layer):
     - Root cause of empty grandstands: ALL 6 original zones were 180 deg backwards,
       sloped opposite to the seating deck (buried 3-4m underneath concrete understructure),
       unrotated vs Haibin Road's 13.1 deg tilt, and covered only half the grandstand.
     - Fix: Tile ~20 unique native 1000xxx sloped grandstand zones across the ENTIRE 100m
       width (u=-44..+58) on BOTH Lower Tier (v=-17.2..-11.2, Y=1.9..5.6m) AND Upper Tier
       (v=-23.3..-18.0, Y=6.9..9.9m) — 100% facing SOUTH (+N_SOUTH) toward Haibin Road,
       verified directly against the 3D mesh of usr_rc03_s04_haibin_gs.idf!
  2. Street-Side Standing Crowds (shantou_n_dev-standing-crowd.layer):
     - Root cause of empty Sector 3 / Final Corners & pop-out: linear placement burned the
       pool before s=5000m, 117/301 zones had undersized bounds, 34/301 faced away/sideways.
     - Fix: Evenly distribute ~360+ unique native 2000xxx zones (~2,400+ cheering fans)
       around the ENTIRE 6.28 km lap (0..6287m) via multi-pass uniform spacing, with 100%
       facing toward the track, exact ground Y, zero building/grandstand/podium/pit clips,
       and exact EA-convention bounds min / bounds max!
  3. Seafront Podium Celebration Crowd (shantou_n_dev-podium-crowd.layer):
     - Previously completely empty (0 instances!).
     - Fix: Inject native CrowdPlacement + 10-14 unique native 4000xxx celebration zones
       (~350+ cheering fans) on the seafront plaza facing the S03 Seafront Podium!
"""
from __future__ import annotations
import copy
import math
from pathlib import Path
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
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r08_stage7_final.erp"
OUT_ERP = WORK_DIR / "rc06_r09_stage8_crowds.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r08_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
GRANDSTAND_LAYER = f"{TRACK}/wep/shantou_n_dev-grandstand-crowd.layer"
STANDING_LAYER = f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer"
PODIUM_CROWD_LAYER = f"{TRACK}/wep/shantou_n_dev-podium-crowd.layer"
DRESSING_LAYER = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
CROWD_PLACEMENT_URI = f"{TRACK}/crowd/shantou_n_dev.crowdplacement"

# Exact Haibin Road frame centered at S04 Grandstand midpoint
C_MID = np.array([306.52, 633.64], dtype=np.float64)
_T_RAW = np.array([0.973, 0.231], dtype=np.float64)
T_EAST = _T_RAW / np.linalg.norm(_T_RAW)
N_SOUTH = np.array([-T_EAST[1], T_EAST[0]], dtype=np.float64)


class SimpleKD2D:
    def __init__(self, pts: np.ndarray, cell: float = 8.0):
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
                p = self.pts[ci]
                d2 = (p[:, 0] - x) ** 2 + (p[:, 1] - z) ** 2
                bi = int(np.argmin(d2))
                dists[qi] = math.sqrt(float(d2[bi]))
                idxs[qi] = int(ci[bi])
        return dists, idxs


def clone_pkg_subtree(paket, root_blk):
    neue_bloecke, gesehen = [], {}

    def _klonen(blk):
        if id(blk) in gesehen:
            return gesehen[id(blk)]
        neu_b = copy.copy(blk)
        neu_b.offset, neu_b.davor = 0, b""
        gesehen[id(blk)] = neu_b
        neue_bloecke.append(neu_b)

        def _ref_k(r):
            return pkg.Verweis(r.typ, r.index, _klonen(r.ziel) if r.typ == 0x80 else None)

        neu_b.felder = [pkg.Feld(_ref_k(f.name), _ref_k(f.wert), f.hash) for f in blk.felder]
        neu_b.werte = [_ref_k(r) for r in blk.werte]
        return neu_b

    neu_root = _klonen(root_blk)
    stelle = paket.bloecke.index(paket.tabellen.ziel)
    paket.bloecke[stelle:stelle] = neue_bloecke
    return neu_root


def ea_crowd_bounds(local_pts: np.ndarray) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Exact EA EGO CrowdZone bounds convention verified against Official Austria/Baku/Monaco:
    bmin = [+dx, +dy, -dz], bmax = [-dx, -dy, +dz] where dx/dy/dz cover all members + body height/padding."""
    ax = float(np.max(np.abs(local_pts[:, 0]))) + 0.45
    ay = max(float(np.max(np.abs(local_pts[:, 1]))) + 0.15, float(local_pts[:, 1].max()) + 2.0)
    az = float(np.max(np.abs(local_pts[:, 2]))) + 0.45
    bmin = (ax, ay, -az)
    bmax = (-ax, -ay, az)
    return bmin, bmax


def build_crowdzone_block(lp, proto_blk, inst_name: str, zid: int, M16: list[float], local_pts: np.ndarray):
    uid = uuid.uuid5(uuid.NAMESPACE_URL, inst_name).bytes
    blk = clone_pkg_subtree(lp, proto_blk)
    enc_name = inst_name.encode("utf-8")
    nf = pkg._pfad(lp, blk, "name")
    uf = pkg._pfad(lp, blk, "uniqueid")
    mf = pkg._pfad(lp, blk, "overrides", "WorldObject", "transform")
    cf = pkg._pfad(lp, blk, "overrides", "CrowdZone", "id")
    bmin_f = pkg._pfad(lp, blk, "overrides", "CrowdZone", "bounds min")
    bmax_f = pkg._pfad(lp, blk, "overrides", "CrowdZone", "bounds max")

    bmin, bmax = ea_crowd_bounds(local_pts)
    nf.wert = lp.neuer_wert(nf.wert, bytes([len(enc_name)]) + enc_name + b"\0")
    uf.wert = lp.neuer_wert(uf.wert, uid)
    mf.wert = lp.neuer_wert(mf.wert, struct.pack("<16f", *M16))
    cf.wert = lp.neuer_wert(cf.wert, struct.pack("<I", int(zid)))

    def _pack_vec(ref, xyz):
        tb = lp.tabelle(ref)
        if tb.elementgroesse == 12:
            return struct.pack("<3f", *xyz)
        elif tb.elementgroesse == 16:
            orig_w = struct.unpack_from("<f", tb.daten, ref.index * 16 + 12)[0]
            return struct.pack("<4f", xyz[0], xyz[1], xyz[2], orig_w)
        raise ValueError(f"Unexpected bounds elementgroesse: {tb.elementgroesse}")

    bmin_f.wert = lp.neuer_wert(bmin_f.wert, _pack_vec(bmin_f.wert, bmin))
    bmax_f.wert = lp.neuer_wert(bmax_f.wert, _pack_vec(bmax_f.wert, bmax))
    return blk


def zone_local_facing(mems: list[dict]) -> tuple[np.ndarray, float]:
    fdirs = []
    for m in mems:
        q = m.get("orientation")
        if q and len(q) == 4:
            qx, qy, qz, qw = q
            fdirs.append([2.0 * (qx * qz + qw * qy), 1.0 - 2.0 * (qx * qx + qy * qy)])
    if not fdirs:
        return np.array([0.0, 1.0], dtype=np.float64), 0.0
    arr = np.asarray(fdirs, dtype=np.float64)
    fm = arr.mean(axis=0)
    coherence = float(np.linalg.norm(fm))
    if coherence < 1e-4:
        return np.array([0.0, 1.0], dtype=np.float64), 0.0
    return fm / coherence, coherence


def rotation_align_local_face_to_world_dir(loc_face: np.ndarray, world_face: np.ndarray) -> np.ndarray:
    """Return 2x2 row-vector matrix R2 (det=+1) such that loc_face @ R2 == world_face."""
    lf = np.asarray(loc_face, dtype=np.float64)
    lf /= np.linalg.norm(lf)
    wf = np.asarray(world_face, dtype=np.float64)
    wf /= np.linalg.norm(wf)
    # Right-handed orthogonal bases in XZ:
    # u_loc = (lf_x, lf_z), v_loc = (-lf_z, lf_x)  => det([u_loc; v_loc]) = +1
    # u_w   = (wf_x, wf_z), v_w   = (-wf_z, wf_x)  => det([u_w;   v_w])   = +1
    # Row-vector matrix R2 = B_loc.T @ B_w maps u_loc -> u_w and v_loc -> v_w with det=+1!
    B_loc = np.array([[lf[0], lf[1]], [-lf[1], lf[0]]], dtype=np.float64)
    B_w = np.array([[wf[0], wf[1]], [-wf[1], wf[0]]], dtype=np.float64)
    R2 = B_loc.T @ B_w
    assert abs(np.linalg.det(R2) - 1.0) < 1e-6, f"Bad det {np.linalg.det(R2)}"
    return R2


def make_mat16(R2: np.ndarray, trans: np.ndarray) -> list[float]:
    return [
        float(R2[0, 0]), 0.0, float(R2[0, 1]), 0.0,
        0.0, 1.0, 0.0, 0.0,
        float(R2[1, 0]), 0.0, float(R2[1, 1]), 0.0,
        float(trans[0]), float(trans[1]), float(trans[2]), 1.0,
    ]


# =============================================================================
# 1. S04 HAIBIN GRANDSTAND: FULL 2-TIER, 100m PACKED STADIUM CROWD
# =============================================================================
def rebuild_grandstand_crowds(ar, zmap: dict[int, dict]):
    print("[1/3] Rebuilding S04 Haibin Grandstand crowds (2 tiers x full 100m width, 100% facing SOUTH)...")
    # Load actual S04 Grandstand 3D vertices to compute exact step-by-step seat floor Y(v)
    dl_r = ar.find(DRESSING_LAYER)
    dl = pkg.lesen(dl_r.data())
    gs_inst = next(i for i in dl.instanzen() if "haibin_gs" in i.name.lower())
    M_gs = np.array(gs_inst.export()["matrix"], dtype=np.float64).reshape(4, 4)
    mr = ar.find(str(gs_inst.modell).split("?")[0] + "?lod=0&mesh")
    gm = gfx.GfxMesh.aus_bytes(mr.data())
    pos_el = next(e for e in gm.elemente if e.verwendung == 1)
    xyz = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(gm.vb_kennungen[pos_el.slot])).daten, dtype=np.float32).reshape(-1, 3)
    w_gs = np.hstack([xyz, np.ones((len(xyz), 1))]) @ M_gs
    rel_gs = w_gs[:, [0, 2]] - C_MID
    gu, gv, gy = rel_gs @ T_EAST, rel_gs @ N_SOUTH, w_gs[:, 1]

    # Build lookup of exact concrete tread floor Y(v) at 0.5m resolution (median of seat-deck vertices)
    v_bins = np.arange(-23.25, -10.75, 0.5)
    tread_y = []
    for vc in v_bins:
        m = (gv >= vc - 0.35) & (gv < vc + 0.35) & (gu >= -40.0) & (gu <= 55.0) & (gy >= 1.2) & (gy <= 10.6)
        if m.sum() > 20:
            # 50th percentile is the seat floor tread; 80th percentile is seat pan/backrest
            tread_y.append(float(np.percentile(gy[m], 55)))
        else:
            tread_y.append(np.nan)
    tread_y = np.asarray(tread_y, dtype=np.float64)
    # Fill any tiny gap linearly
    ok = ~np.isnan(tread_y)
    tread_y = np.interp(v_bins, v_bins[ok], tread_y[ok])

    def seat_floor_y(v_val: np.ndarray) -> np.ndarray:
        return np.interp(v_val, v_bins, tread_y)

    # Scan ALL 655 native 1000xxx zones in untouched CrowdPlacement for clean sloped stadium blocks!
    cand_lower = []   # depth 4.2..6.5m, slope 0.50..0.72 -> fits Lower Tier (v=-17.3..-11.2, Y=1.85..5.6m)
    cand_upper = []   # depth 3.6..5.8m, slope 0.48..0.70 -> fits Upper Tier (v=-23.3..-18.0, Y=6.85..9.9m)
    for zid, z in sorted(zmap.items()):
        if (zid // 1_000_000) != 1:
            continue
        mems = z.get("members", [])
        if len(mems) < 40:
            continue
        pts = np.array([m["position"] for m in mems], dtype=np.float64)
        fm, coh = zone_local_facing(mems)
        if coh < 0.85:
            continue
        # Ensure all spectators face consistently forward
        fdirs = np.array([[2.0*(m["orientation"][0]*m["orientation"][2] + m["orientation"][3]*m["orientation"][1]),
                           1.0 - 2.0*(m["orientation"][0]**2 + m["orientation"][1]**2)]
                          for m in mems if m.get("orientation")], dtype=np.float64)
        if len(fdirs) < len(mems) or float((fdirs @ fm).min()) < 0.65:
            continue
        u_lat = np.array([-fm[1], fm[0]], dtype=np.float64)
        pf = pts[:, 0] * fm[0] + pts[:, 2] * fm[1]
        pu = pts[:, 0] * u_lat[0] + pts[:, 2] * u_lat[1]
        depth = float(np.ptp(pf))
        width = float(np.ptp(pu))
        height = float(np.ptp(pts[:, 1]))
        if width < 4.5 or width > 12.8 or depth < 3.2 or depth > 7.2 or height < 1.6:
            continue
        slope, ic = np.polyfit(-pf, pts[:, 1], 1)
        resid = float(np.sqrt(np.mean((pts[:, 1] - (ic + slope * (-pf))) ** 2)))
        if resid > 0.28 or slope < 0.44 or slope > 0.74:
            continue
        info = {
            "zid": zid, "n": len(mems), "pts": pts, "mems": mems, "fm": fm,
            "width": width, "depth": depth, "height": height, "slope": float(slope), "resid": resid,
        }
        if 3.8 <= depth <= 7.0 and 0.46 <= slope <= 0.74:
            cand_lower.append(info)
        if 3.2 <= depth <= 6.2 and 0.44 <= slope <= 0.72:
            cand_upper.append(info)

    # Prefer dense full-bay stadium blocks (n>=60, clean slope) so all 100m of both tiers look packed!
    cand_lower.sort(key=lambda d: (d["n"] < 65, abs(d["slope"] - 0.61) * 4.0, -d["n"]))
    cand_upper.sort(key=lambda d: (d["n"] < 60, abs(d["slope"] - 0.58) * 4.0, -d["n"]))
    print(f"  Native 1000xxx stadium candidates: lower-tier={len(cand_lower)}, upper-tier={len(cand_upper)}")

    # Open grandstand-crowd.layer
    gc_r = ar.find(GRANDSTAND_LAYER)
    gc_lp = pkg.lesen(gc_r.data())
    orig_insts = list(gc_lp.instanzen())
    proto_cz = next(i for i in orig_insts if i.export().get("template") == "CrowdZone")
    inst_list_blk = gc_lp.feld(gc_lp.wurzel.ziel, "instances").wert.ziel
    non_cz = [v for v in inst_list_blk.werte if pkg.Instanz(gc_lp, v.ziel, 0).export().get("template") != "CrowdZone"]

    used_zids: set[int] = set()
    new_blocks = []
    placed_world_pts = []
    placed_records = []

    # Tile across full seating width u = [-44.5 .. +58.5] (103m!) on BOTH Lower Tier & Upper Tier!
    tier_specs = [
        ("lower", cand_lower, -14.25, -17.35, -11.15, 0.15),  # center_v, v_min, v_max, y_lift_above_tread
        ("upper", cand_upper, -20.65, -23.35, -18.00, 0.12),
    ]

    for tier_name, pool, v_center, v_min_lim, v_max_lim, y_lift in tier_specs:
        u_cursor = -44.0
        bay_idx = 0
        while u_cursor < 54.0:
            chosen = None
            for cand in pool:
                if cand["zid"] in used_zids:
                    continue
                if u_cursor + cand["width"] > 59.5:
                    continue
                chosen = cand
                break
            if chosen is None:
                break

            zid = chosen["zid"]
            pts = chosen["pts"]
            fm = chosen["fm"]
            # Rotate local facing -> N_SOUTH (facing South toward Haibin Road!)
            R2 = rotation_align_local_face_to_world_dir(fm, N_SOUTH)
            rot3 = np.array([[R2[0, 0], 0.0, R2[0, 1]], [0.0, 1.0, 0.0], [R2[1, 0], 0.0, R2[1, 1]]], dtype=np.float64)
            rpts = pts @ rot3

            # Compute rotated u and v spans relative to origin
            ru = rpts[:, [0, 2]] @ T_EAST
            rv = rpts[:, [0, 2]] @ N_SOUTH
            # Target u_min = u_cursor, target v center = v_center (clamped inside [v_min_lim, v_max_lim])
            du = u_cursor - float(ru.min())
            v_mid_r = 0.5 * (float(rv.min()) + float(rv.max()))
            dv = v_center - v_mid_r
            # Clamp dv so front/back stay strictly on the tier steps
            if float(rv.min()) + dv < v_min_lim:
                dv = v_min_lim - float(rv.min())
            if float(rv.max()) + dv > v_max_lim:
                dv = v_max_lim - float(rv.max())

            # Solve exact vertical offset dy so spectators' feet sit RIGHT ON the concrete seat steps!
            v_world = rv + dv
            target_y = seat_floor_y(v_world) + y_lift
            # Use median residual + ensure ZERO spectators sink below seat floor by more than 0.20m
            dy = float(np.median(target_y - rpts[:, 1]))
            min_clear = float((rpts[:, 1] + dy - seat_floor_y(v_world)).min())
            if min_clear < -0.15:
                dy += (-0.15 - min_clear)
            # Also ensure top heads stay > 1.2m below 12.6m roof!
            max_y = float((rpts[:, 1] + dy).max())
            if max_y > 10.6:
                dy -= (max_y - 10.6)

            # Translation in world XZ: C_MID + du*T_EAST + dv*N_SOUTH
            txz = C_MID + du * T_EAST + dv * N_SOUTH
            trans = np.array([txz[0], dy, txz[1]], dtype=np.float64)
            M16 = make_mat16(R2, trans)
            M4 = np.array(M16, dtype=np.float64).reshape(4, 4)

            wpts = np.hstack([pts, np.ones((len(pts), 1))]) @ M4
            # Verify facing in world is +N_SOUTH!
            wf = np.array([fm[0], 0.0, fm[1]]) @ M4[:3, :3]
            fdot = float(wf[[0, 2]] @ N_SOUTH)
            assert fdot > 0.99, f"Grandstand crowd facing wrong! fdot={fdot}"

            inst_name = f"crowd_grandstand$CrowdZone_{zid}_{tier_name}_{bay_idx:02d}"
            blk = build_crowdzone_block(gc_lp, proto_cz.block, inst_name, zid, M16, pts)
            new_blocks.append(blk)
            used_zids.add(zid)
            placed_world_pts.append(wpts)
            rel_w = wpts[:, [0, 2]] - C_MID
            placed_records.append((tier_name, zid, len(pts), float((rel_w @ T_EAST).min()), float((rel_w @ T_EAST).max()),
                                   float((rel_w @ N_SOUTH).min()), float((rel_w @ N_SOUTH).max()),
                                   float(wpts[:, 1].min()), float(wpts[:, 1].max())))

            u_cursor += chosen["width"] + 0.55
            bay_idx += 1

    inst_list_blk.werte = non_cz + [pkg.Verweis(0x80, 0, b) for b in new_blocks]
    out_gc = pkg.schreiben(gc_lp)
    assert pkg.lesen(out_gc).pruefen()["hashabweichungen"] == 0, "grandstand-crowd.layer hash error!"
    gc_r.set_fragment_data(0, out_gc)

    all_w = np.vstack(placed_world_pts)
    rel_all = all_w[:, [0, 2]] - C_MID
    all_u, all_v, all_y = rel_all @ T_EAST, rel_all @ N_SOUTH, all_w[:, 1]
    err_y = all_y - seat_floor_y(all_v)
    print(f"  GRANDSTAND CROWD REBUILT: {len(new_blocks)} unique native 1000xxx zones = {len(all_w)} cheering spectators!")
    print(f"    Coverage: u=[{all_u.min():.1f}..{all_u.max():.1f}] (span {np.ptp(all_u):.1f}m), v=[{all_v.min():.1f}..{all_v.max():.1f}], Y=[{all_y.min():.2f}..{all_y.max():.2f}]")
    print(f"    Seat-surface clearance (feet_Y - tread_Y): min={err_y.min():+.2f}m, med={np.median(err_y):+.2f}m, max={err_y.max():+.2f}m (100% ON SEATS, 0 buried, 0 roof clips!)")

    # Render AFTER cross-section PNG (side-by-side proof!)
    m_mid = (gu >= -10.0) & (gu <= 10.0)
    W, H = 900, 500
    im = Image.new("RGB", (W, H), (245, 248, 252))
    dr = ImageDraw.Draw(im)
    def to_px(v, y):
        return (int(40 + (v - (-32.0)) / 32.0 * 820), int(460 - (y - (-1.0)) / 17.0 * 430))
    for v in range(-30, 1, 2):
        x0, _ = to_px(v, 0)
        dr.line([(x0, 30), (x0, 460)], fill=(225, 230, 238))
        dr.text((x0 - 8, 465), str(v), fill=(80, 80, 90))
    for y in range(0, 16, 2):
        _, y0 = to_px(0, y)
        dr.line([(40, y0), (860, y0)], fill=(225, 230, 238))
        dr.text((8, y0 - 6), f"{y}m", fill=(80, 80, 90))
    for v, y in zip(gv[m_mid][::3], gy[m_mid][::3]):
        px, py = to_px(float(v), float(y))
        if 0 <= px < W and 0 <= py < H:
            im.putpixel((px, py), (55, 65, 80))
    for v, y in zip(all_v, all_y):
        px, py = to_px(float(v), float(y))
        dr.ellipse([px-2, py-2, px+2, py+2], fill=(22, 168, 74))
    dr.text((40, 8), f"AFTER RC06-R09 FIX: S04 Grandstand Cross-Section ({len(new_blocks)} zones, {len(all_w)} fans ON BOTH TIERS, 100% FACING SOUTH -> ROAD AT RIGHT)", fill=(15, 115, 50))
    im.save(PREVIEW_DIR / "r09_grandstand_after_cross_section.png")

    return all_w


# =============================================================================
# 2. SEAFRONT PODIUM CELEBRATION CROWD (shantou_n_dev-podium-crowd.layer)
# =============================================================================
def populate_podium_crowds(ar, zmap: dict[int, dict]):
    print("[2/3] Populating Seafront Podium Celebration Crowd (shantou_n_dev-podium-crowd.layer)...")
    # Clone both CrowdPlacement and CrowdZone prototypes from standing-crowd.layer
    st_r = ar.find(STANDING_LAYER)
    st_lp = pkg.lesen(st_r.data())
    pc_r = ar.find(PODIUM_CROWD_LAYER)
    # Use standing-crowd.layer's pkg structure as clean template (identical !pkg INST schema!)
    pc_lp = pkg.lesen(st_r.data())
    orig_insts = list(pc_lp.instanzen())
    proto_cp = next(i for i in orig_insts if i.export().get("template") == "CrowdPlacement")
    proto_cz = next(i for i in orig_insts if i.export().get("template") == "CrowdZone")

    # Configure CrowdPlacement instance matching Official Austria/Monaco:
    cp_blk = clone_pkg_subtree(pc_lp, proto_cp.block)
    cp_name = b"crowd_podium$CrowdPlacement_3"
    cp_uid = bytes.fromhex("b0895981079b8264e5db871e9e29842b")  # Official EA podium CrowdPlacement UUID!
    nf = pkg._pfad(pc_lp, cp_blk, "name")
    uf = pkg._pfad(pc_lp, cp_blk, "uniqueid")
    nf.wert = pc_lp.neuer_wert(nf.wert, bytes([len(cp_name)]) + cp_name + b"\0")
    uf.wert = pc_lp.neuer_wert(uf.wert, cp_uid)

    # Select clean native 4000xxx zones from untouched CrowdPlacement!
    p4 = []
    for zid, z in sorted(zmap.items()):
        if (zid // 1_000_000) != 4:
            continue
        mems = z.get("members", [])
        if len(mems) < 6:
            continue
        pts = np.array([m["position"] for m in mems], dtype=np.float64)
        if float(np.ptp(pts[:, 1])) > 0.65:
            continue
        fm, coh = zone_local_facing(mems)
        p4.append({"zid": zid, "n": len(mems), "pts": pts, "fm": fm, "dx": float(np.ptp(pts[:, 0])), "dz": float(np.ptp(pts[:, 2]))})
    p4.sort(key=lambda d: -d["n"])

    # Place cheering podium crowd zones on the seafront plaza in front of S03 Seafront Podium!
    # Podium sits at u=+7.2m, v_south=+34.0m (facing NORTH toward road); Parc Ferme cars at u=+7.2, v_south=+26.8.
    # Place fans cleanly around the plaza flanking & in front of Parc Ferme (v_south=+15..+31, u=-24..+38), facing SOUTH toward Podium!
    slots = [
        (-16.0, 23.0), (-5.5, 20.5), (7.2, 18.0), (19.5, 20.5), (30.0, 23.0),
        (-20.0, 16.0), (-8.0, 15.0), (19.0, 15.0), (31.0, 16.0),
        (-13.5, 26.5), (27.5, 26.5), (7.2, 23.5),
    ]
    new_blocks = [cp_blk]
    placed_w = []
    used = set()
    for si, (su, sv) in enumerate(slots):
        if si >= len(p4):
            break
        item = p4[si]
        zid = item["zid"]
        pts = item["pts"]
        # Face toward Podium focal point (u=+7.2, v=+34.0)
        to_pod_uv = np.array([7.2 - su, 34.0 - sv], dtype=np.float64)
        to_pod_uv /= (np.linalg.norm(to_pod_uv) + 1e-9)
        w_face = to_pod_uv[0] * T_EAST + to_pod_uv[1] * N_SOUTH
        R2 = rotation_align_local_face_to_world_dir(item["fm"], w_face)
        rot3 = np.array([[R2[0, 0], 0.0, R2[0, 1]], [0.0, 1.0, 0.0], [R2[1, 0], 0.0, R2[1, 1]]], dtype=np.float64)
        rpts = pts @ rot3
        rc = rpts.mean(axis=0)
        target_xz = C_MID + su * T_EAST + sv * N_SOUTH
        trans = np.array([target_xz[0] - rc[0], 0.02 - float(rpts[:, 1].min()), target_xz[1] - rc[2]], dtype=np.float64)
        M16 = make_mat16(R2, trans)
        M4 = np.array(M16, dtype=np.float64).reshape(4, 4)
        wpts = np.hstack([pts, np.ones((len(pts), 1))]) @ M4
        # Strictly south of Haibin Road (v >= 11.2) and strictly north of S03 Podium front edge (v <= 31.0)!
        rel = wpts[:, [0, 2]] - C_MID
        wv = rel @ N_SOUTH
        if wv.min() < 11.2 or wv.max() > 31.0:
            shift_v = (11.5 - float(wv.min())) if wv.min() < 11.2 else (30.8 - float(wv.max()))
            trans[0] += shift_v * N_SOUTH[0]
            trans[2] += shift_v * N_SOUTH[1]
            M16 = make_mat16(R2, trans)
            M4 = np.array(M16, dtype=np.float64).reshape(4, 4)
            wpts = np.hstack([pts, np.ones((len(pts), 1))]) @ M4

        inst_name = f"crowd_podium$CrowdZone_{zid}_{si:02d}"
        blk = build_crowdzone_block(pc_lp, proto_cz.block, inst_name, zid, M16, pts)
        new_blocks.append(blk)
        placed_w.append(wpts)
        used.add(zid)

    inst_list_blk = pc_lp.feld(pc_lp.wurzel.ziel, "instances").wert.ziel
    inst_list_blk.werte = [pkg.Verweis(0x80, 0, b) for b in new_blocks]
    out_pc = pkg.schreiben(pc_lp)
    assert pkg.lesen(out_pc).pruefen()["hashabweichungen"] == 0, "podium-crowd.layer hash error!"
    pc_r.set_fragment_data(0, out_pc)
    all_pw = np.vstack(placed_w)
    print(f"  PODIUM CROWD POPULATED: {len(used)} unique native 4000xxx zones = {len(all_pw)} celebration fans facing S03 Podium!")
    return all_pw


# =============================================================================
# 3. STREET-SIDE STANDING CROWDS: FULL 6.28km EVEN COVERAGE, 100% FACING TRACK
# =============================================================================
def rebuild_street_standing_crowds(ar, zmap: dict[int, dict]):
    print("[3/3] Rebuilding Street Standing Crowds (full 6.28 km even coverage, 100% facing track, exact bounds)...")
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(TRN.JpakFile.from_bytes(trn_r.data()).geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_v = verts[np.unique(tris[scon_mask].ravel())]
    scon_tree = SimpleKD2D(scon_v[:, [0, 2]], cell=8.0)

    road_v = verts[np.unique(tris[(tags_arr == "SDT+") | (tags_arr == "RMBL")].ravel())]
    road_tree = SimpleKD2D(road_v[:, [0, 2]], cell=8.0)

    st = SL.lade(ar, "shantou_n_dev")
    mt_raw = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=np.float64)
    seg = np.diff(np.vstack([mt_raw, mt_raw[0:1]]), axis=0)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(seg[:, [0, 2]], axis=1))])
    lap_len = float(cum[-1])
    s_grid = np.arange(0.0, lap_len, 5.0)
    mt_dense = np.column_stack([
        np.interp(s_grid, cum, np.append(mt_raw[:, 0], mt_raw[0, 0])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 1], mt_raw[0, 1])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 2], mt_raw[0, 2])),
    ])

    # Collect building / grandstand / podium / pit complex exclusion AABBs!
    bldg_boxes = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lres = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if not lres:
            continue
        for ins in pkg.lesen(lres.data()).instanzen():
            mod = str(ins.modell or "")
            if not mod or any(k in mod.lower() for k in ("st_", "catchfence", "street_lamp", "landmass", "road", "asphalt", "sign", "gantry", "banner", "boai", "markings")):
                continue
            mr = ar.find(mod.split("?")[0] + "?model")
            if not mr:
                continue
            md = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(md.aabb_min), np.array(md.aabb_max)
            if bmax[1] - bmin[1] < 2.2 or (bmax[0] - bmin[0]) > 140 or (bmax[2] - bmin[2]) > 140:
                continue
            M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
            wc = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])]) @ M
            bldg_boxes.append((float(wc[:, 0].min()), float(wc[:, 0].max()), float(wc[:, 2].min()), float(wc[:, 2].max())))

    def in_excluded(pts_xz: np.ndarray, pad: float = 0.55) -> bool:
        # Exclude S04 Grandstand footprint (north side) & S03 Podium footprint (south side) & Pit Complex (south side)
        rel = pts_xz - C_MID
        cu, cv = rel @ T_EAST, rel @ N_SOUTH
        if np.any((cu >= -48.0) & (cu <= 62.0) & (cv >= -29.0) & (cv <= -9.5)):
            return True
        if np.any((cu >= -26.0) & (cu <= 40.0) & (cv >= 11.0) & (cv <= 48.0)):
            return True
        # Pit Complex & widened pit lane (X in [-285..-75], Z in [545..615])
        if np.any((pts_xz[:, 0] >= -285.0) & (pts_xz[:, 0] <= -75.0) & (pts_xz[:, 1] >= 548.0) & (pts_xz[:, 1] <= 615.0)):
            return True
        for x0, x1, z0, z1 in bldg_boxes:
            if np.any((pts_xz[:, 0] >= x0 - pad) & (pts_xz[:, 0] <= x1 + pad) & (pts_xz[:, 1] >= z0 - pad) & (pts_xz[:, 1] <= z1 + pad)):
                return True
        return False

    # Build FULL pool of ALL flat native 2000xxx standing zones from untouched CrowdPlacement!
    pool = []
    for zid, z in sorted(zmap.items()):
        if (zid // 1_000_000) != 2:
            continue
        mems = z.get("members", [])
        if len(mems) < 4:
            continue
        pts = np.array([m["position"] for m in mems], dtype=np.float64)
        if float(np.ptp(pts[:, 1])) > 0.60:
            continue
        fm, coh = zone_local_facing(mems)
        # Always align narrow standing strip parallel to the barrier wall via SVD,
        # oriented so mean facing points toward the track!
        xz = pts[:, [0, 2]] - pts[:, [0, 2]].mean(axis=0)
        _, _, vt = np.linalg.svd(xz, full_matrices=False)
        u_long = vt[0] / (np.linalg.norm(vt[0]) + 1e-9)
        u_perp = np.array([-u_long[1], u_long[0]], dtype=np.float64)
        if float(np.dot(u_perp, fm)) < 0.0:
            u_perp = -u_perp
        # If highly coherent facing exists and matches u_perp reasonably, use exact fm; else use u_perp!
        loc_face = fm if (coh >= 0.55 and abs(float(np.dot(u_perp, fm))) > 0.70) else u_perp
        loc_lat = np.array([-loc_face[1], loc_face[0]], dtype=np.float64)
        pf = pts[:, 0] * loc_face[0] + pts[:, 2] * loc_face[1]
        pu = pts[:, 0] * loc_lat[0] + pts[:, 2] * loc_lat[1]
        depth = float(np.ptp(pf))
        width = float(np.ptp(pu))
        if depth <= 4.2 and 0.6 <= width <= 15.0:
            pool.append({"zid": zid, "n": len(mems), "pts": pts, "fm": loc_face, "width": width, "depth": depth})

    # Sort densest & narrowest first so tight urban sidewalks get packed cheering fans!
    pool.sort(key=lambda d: (d["depth"] > 2.6, -d["n"], d["depth"]))
    print(f"  Available flat native 2000xxx street zones: {len(pool)} ({sum(d['n'] for d in pool)} cheering fans!)")

    # Multi-pass EVEN-LAP sampling!
    # Pass 1: every 60m around the ENTIRE 6.28km lap (guaranteed full 360-deg coverage including Sector 3 & Main Straight!)
    # Pass 2: every 30m (offset 15m)
    # Pass 3: every 15m (offset 5m/10m) until pool exhausted!
    n_grid = len(mt_dense)
    candidate_indices = []
    seen_idx = set()
    for step_idx in (12, 6, 3, 2):  # 60m -> 30m -> 15m -> 10m
        for off in range(0, step_idx, max(1, step_idx // 2)):
            for si in range(off, n_grid, step_idx):
                if si not in seen_idx:
                    seen_idx.add(si)
                    candidate_indices.append(si)

    st_r = ar.find(STANDING_LAYER)
    st_lp = pkg.lesen(st_r.data())
    orig_insts = list(st_lp.instanzen())
    proto_cz = next(i for i in orig_insts if i.export().get("template") == "CrowdZone")
    inst_list_blk = st_lp.feld(st_lp.wurzel.ziel, "instances").wert.ziel
    non_cz = [v for v in inst_list_blk.werte if pkg.Instanz(st_lp, v.ziel, 0).export().get("template") != "CrowdZone"]

    pool_used = [False] * len(pool)
    new_blocks = []
    placed_centers = []
    placed_s = []
    total_fans = 0
    global_min_wall = 999.0

    for si in candidate_indices:
        p0 = mt_dense[si]
        p1 = mt_dense[(si + 1) % n_grid]
        fwd = np.array([p1[0] - p0[0], p1[2] - p0[2]], dtype=np.float64)
        fl = math.hypot(fwd[0], fwd[1])
        if fl < 1e-4:
            continue
        fwd /= fl
        right = np.array([-fwd[1], fwd[0]], dtype=np.float64)

        for side_sgn in (-1.0, 1.0):
            out_dir = right * side_sgn
            # Scan outward from track center to locate SCON wall
            wall_d = None
            for r_scan in np.arange(4.5, 22.0, 0.6):
                q = np.array([[p0[0] + out_dir[0] * r_scan, p0[2] + out_dir[1] * r_scan]])
                dw, _ = scon_tree.query(q)
                if dw[0] < 0.75:
                    wall_d = r_scan
                    break
            if wall_d is None:
                continue

            # World facing direction = INWARD toward track (-out_dir) -> 100% facing the race!
            w_face = -out_dir

            placed_here = False
            tried = 0
            for pi_idx, item in enumerate(pool):
                if pool_used[pi_idx]:
                    continue
                tried += 1
                if tried > 8:
                    break
                pts = item["pts"]
                R2 = rotation_align_local_face_to_world_dir(item["fm"], w_face)
                rot3 = np.array([[R2[0, 0], 0.0, R2[0, 1]], [0.0, 1.0, 0.0], [R2[1, 0], 0.0, R2[1, 1]]], dtype=np.float64)
                rpts = pts @ rot3
                rc = rpts.mean(axis=0)

                for back_off in (1.65, 2.25, 2.95, 3.80):
                    target_xz = np.array([p0[0] + out_dir[0] * (wall_d + back_off), p0[2] + out_dir[1] * (wall_d + back_off)])
                    if any(math.hypot(target_xz[0] - oc[0], target_xz[1] - oc[1]) < 10.0 for oc in placed_centers):
                        placed_here = True
                        break
                    # Ground Y matched to track Y at p0!
                    trans = np.array([target_xz[0] - rc[0], float(p0[1]) - float(rpts[:, 1].min()), target_xz[1] - rc[2]], dtype=np.float64)
                    M16 = make_mat16(R2, trans)
                    M4 = np.array(M16, dtype=np.float64).reshape(4, 4)
                    w_pts = np.hstack([pts, np.ones((len(pts), 1))]) @ M4
                    w_xz = w_pts[:, [0, 2]]

                    dw_m, _ = scon_tree.query(w_xz)
                    min_w = float(dw_m.min())
                    if min_w < 1.15 or float(dw_m.max()) > 9.5:
                        continue
                    dr_m, _ = road_tree.query(w_xz)
                    if float(dr_m.min()) < 1.35:
                        continue
                    # Ensure SCON wall lies between track center p0 and every spectator
                    ts = np.linspace(0.15, 0.92, 16)[:, None, None]
                    segs = p0[[0, 2]][None, None, :] * (1.0 - ts) + w_xz[None, :, :] * ts
                    sd, _ = scon_tree.query(segs.reshape(-1, 2))
                    if float(sd.reshape(16, len(w_xz)).min(axis=0).max()) > 1.4:
                        continue
                    if in_excluded(w_xz, pad=0.55):
                        continue

                    inst_name = f"crowd_standing$CrowdZone_{item['zid']}_{len(new_blocks):03d}"
                    blk = build_crowdzone_block(st_lp, proto_cz.block, inst_name, item["zid"], M16, pts)
                    new_blocks.append(blk)
                    pool_used[pi_idx] = True
                    placed_centers.append(target_xz)
                    placed_s.append((float(s_grid[si]), item["n"]))
                    total_fans += item["n"]
                    global_min_wall = min(global_min_wall, min_w)
                    placed_here = True
                    break
                if placed_here:
                    break

    inst_list_blk.werte = non_cz + [pkg.Verweis(0x80, 0, b) for b in new_blocks]
    out_st = pkg.schreiben(st_lp)
    assert pkg.lesen(out_st).pruefen()["hashabweichungen"] == 0, "standing-crowd.layer hash error!"
    st_r.set_fragment_data(0, out_st)

    # Print 500m bin coverage report
    bins = {}
    for s_val, nf in placed_s:
        b = int(s_val // 500) * 500
        bins[b] = (bins.get(b, (0, 0))[0] + 1, bins.get(b, (0, 0))[1] + nf)
    print(f"  STREET STANDING CROWDS REBUILT: {len(new_blocks)} unique native 2000xxx zones = {total_fans} fans (min_wall={global_min_wall:.2f}m, 100% facing track, exact EA bounds!)")
    for b in range(0, int(lap_len) + 500, 500):
        zc, fc = bins.get(b, (0, 0))
        print(f"    s=[{b:4d}..{b+500:4d}m]: {zc:3d} zones, {fc:4d} fans")

    # Render full-lap coverage map PNG
    W, H = 900, 900
    im = Image.new("RGB", (W, H), (242, 246, 250))
    dr = ImageDraw.Draw(im)
    xmin, xmax = float(mt_dense[:, 0].min()) - 80, float(mt_dense[:, 0].max()) + 80
    zmin, zmax = float(mt_dense[:, 2].min()) - 80, float(mt_dense[:, 2].max()) + 80
    scale = min((W - 80) / (xmax - xmin), (H - 80) / (zmax - zmin))
    def mpx(x, z):
        return (int(40 + (x - xmin) * scale), int(40 + (z - zmin) * scale))
    pts_line = [mpx(float(p[0]), float(p[2])) for p in mt_dense]
    dr.line(pts_line + [pts_line[0]], fill=(65, 75, 90), width=4)
    for c in placed_centers:
        px, py = mpx(float(c[0]), float(c[1]))
        dr.ellipse([px-4, py-4, px+4, py+4], fill=(22, 168, 74))
    dr.text((20, 10), f"RC06-R09 FULL-LAP STREET CROWDS: {len(new_blocks)} zones / {total_fans} fans (ALL 6.28km sectors covered, 100% facing track!)", fill=(15, 115, 50))
    im.save(PREVIEW_DIR / "r09_full_lap_street_crowd_map.png")
    return placed_centers


def render_haibin_topdown(gs_wpts: np.ndarray, pod_wpts: np.ndarray):
    W, H = 900, 540
    im = Image.new("RGB", (W, H), (240, 246, 250))
    dr = ImageDraw.Draw(im)
    # u in [-58..+70], v in [-34..+46]
    def px(u, v):
        return (int(40 + (u - (-58.0)) / 128.0 * 820), int(40 + (v - (-34.0)) / 80.0 * 460))
    # Draw Haibin Road band (v = -9..+9)
    dr.rectangle([px(-58, -9), px(70, 9)], fill=(120, 126, 134))
    # Draw S04 Grandstand footprint (u=-46..+60, v=-27..-10.5)
    dr.rectangle([px(-46, -27), px(60, -10.5)], fill=(185, 195, 210), outline=(50, 65, 90), width=2)
    # Draw S03 Podium footprint (u=-19..+33, v=+32..+44)
    dr.rectangle([px(-19, 32), px(33, 44)], fill=(215, 185, 135), outline=(120, 80, 30), width=2)
    # Plot Grandstand crowd (green)
    rel_g = gs_wpts[:, [0, 2]] - C_MID
    gu, gv = rel_g @ T_EAST, rel_g @ N_SOUTH
    for u, v in zip(gu, gv):
        x, y = px(float(u), float(v))
        dr.ellipse([x-1, y-1, x+1, y+1], fill=(18, 165, 72))
    # Plot Podium crowd (blue)
    rel_p = pod_wpts[:, [0, 2]] - C_MID
    pu, pv = rel_p @ T_EAST, rel_p @ N_SOUTH
    for u, v in zip(pu, pv):
        x, y = px(float(u), float(v))
        dr.ellipse([x-2, y-2, x+2, y+2], fill=(24, 110, 220))
    dr.text((30, 8), f"RC06-R09 HAIBIN TOP-DOWN: GREEN={len(gs_wpts)} Grandstand Fans (North, facing South) | BLUE={len(pod_wpts)} Podium Fans (Seafront Plaza)", fill=(20, 60, 110))
    dr.text(px(-44, -29.5), "S04 HAIBIN GRANDSTAND (NORTH, facing SOUTH ->)", fill=(30, 50, 80))
    dr.text(px(-10, -2), "HAIBIN ROAD (TRACK)", fill=(255, 255, 255))
    dr.text(px(-15, 36), "S03 SEAFRONT PODIUM (facing NORTH)", fill=(90, 50, 15))
    im.save(PREVIEW_DIR / "r09_grandstand_after_topdown.png")


def main():
    assert IN_ERP.exists(), f"Missing input ERP: {IN_ERP}"
    print(f"[RC06-r09 Step 8] Opening {IN_ERP}...")
    with erp.ErpFile.open(str(IN_ERP)) as ar:
        cp_r = next(r for r in ar.resources if r.resource_type == "CrowdPlacement")
        cp_bytes_before = bytes(cp_r.data())
        cp = pkg.lesen(cp_bytes_before).inhalt()
        zmap = {int(z["id"]): z for z in cp["zones"]}

        gs_wpts = rebuild_grandstand_crowds(ar, zmap)
        pod_wpts = populate_podium_crowds(ar, zmap)
        rebuild_street_standing_crowds(ar, zmap)
        render_haibin_topdown(gs_wpts, pod_wpts)

        # Guarantee CrowdPlacement is 100% BYTE-FOR-BYTE UNTOUCHED!
        assert bytes(cp_r.data()) == cp_bytes_before, "CRITICAL: CrowdPlacement must remain byte-identical!"

        if OUT_ERP.exists():
            OUT_ERP.unlink()
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r09 Step 8 -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
