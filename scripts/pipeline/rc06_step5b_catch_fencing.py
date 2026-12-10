"""RC06-r02 Step 5B:
Add continuous FIA Grade 1 debris/catch fencing mounted flush atop ALL concrete track barriers
(SCON walls, Y = 1.200m) around the entire 6.28 km Shantou circuit!
  - Extracts exact track-facing SCON concrete wall top edges from TRN~ (deduplicating back faces)
  - Skips the S01 Pit Complex wall/garage apron (which already has S01's built-in pit-wall fence)
  - Chains into ordered polylines and generates authentic FIA street-circuit catch fencing:
      * Galvanized steel H-posts every 4.0m (Y = 1.15..3.25m) + 30-deg trackward angled top overhang (Y = 3.25..3.72m, +0.48m inward)
      * Continuous top rail, mid tension bar & base rail
      * Double-sided alpha-tested wire mesh panels bound DIRECTLY to EA's NATIVE
        core_barr_fence_bend_a_01.material (object_fence_alpha.nefx2) + core_barr_fence_bend_a_03.material (steel)!
  - Batched into 24 spatial sector chunks (usr_rc06_fia_catchfence_00..23) -> 24 draw calls, 0.0 MiB extra texture VRAM!
  - Visibility distance capped cleanly at 480m for zero FPS regression.
"""
from __future__ import annotations
from dataclasses import replace as _rep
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

from ego import erp, grafik as gfx, modell_import as models, pkg, streckenlogik as SL, trn as TRN

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_r08_stage2b.erp"
OUT_ERP = WORK_DIR / "rc06_stage5b_catchfence.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
PHYSICS_TRN = f"{TRACK}/physics/shantou_n_dev.trn"

# Native EA genuine diamond chain-link wire mesh (fence_wire_chain_02_da.tif with 616 KB carrier mipmaps!)
NATIVE_WIRE_MAT = f"{TRACK}/stage8/459f038c1d3f4f165ad51a7bd6b25a5d/fence_wire_main_a_04.material"
NATIVE_POST_MAT = f"{TRACK}/stage8/1c43452d200af6d28384587a41e215b5/core_barr_fence_bend_a_03.material"
IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


class SimpleKD2D:
    def __init__(self, pts: np.ndarray, cell: float = 10.0):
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


def resample_polyline(pts: np.ndarray, step_m: float = 2.0, closed: bool = False) -> np.ndarray:
    p = np.vstack([pts, pts[0:1]]) if closed else pts
    seg = np.diff(p, axis=0)
    d = np.linalg.norm(seg[:, [0, 2]], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(d)])
    s = np.arange(0.0, cum[-1], step_m)
    return np.column_stack([
        np.interp(s, cum, p[:, 0]),
        np.interp(s, cum, p[:, 1]),
        np.interp(s, cum, p[:, 2]),
    ])


def extract_track_facing_scon_edges(ar):
    """Extract clean, deduplicated, track-facing SCON barrier top edges (Y ~ 1.20m) + their lap station s."""
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)

    st = SL.lade(ar, "shantou_n_dev")
    mt_raw = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    mt_dense = resample_polyline(mt_raw, step_m=2.0, closed=True)
    mt_seg = np.diff(np.vstack([mt_dense, mt_dense[0:1]]), axis=0)
    mt_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(mt_seg[:, [0, 2]], axis=1))[:-1]])
    kd_mt = SimpleKD2D(mt_dense[:, [0, 2]], cell=12.0)

    pit_dense = None
    kd_pit = None
    if "pit_1" in st.splines:
        pit_raw = np.array([[p[0], p[1], p[2]] for p in st.splines["pit_1"].punkte], dtype=float)
        pit_dense = resample_polyline(pit_raw, step_m=2.0, closed=False)
        kd_pit = SimpleKD2D(pit_dense[:, [0, 2]], cell=12.0)

    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_tris = tris[scon_mask]

    # Collect raw top edges (both endpoints Y in [1.05, 1.35]) with horizontal normal
    raw_edges = []
    for tri in scon_tris:
        pts3 = verts[tri]
        n3 = np.cross(pts3[1] - pts3[0], pts3[2] - pts3[0])
        n2 = np.array([n3[0], n3[2]], dtype=float)
        nl = math.hypot(n2[0], n2[1])
        if nl < 1e-6:
            continue
        n2 /= nl
        for a, b in ((0, 1), (1, 2), (2, 0)):
            pa, pb = pts3[a], pts3[b]
            if 1.05 <= pa[1] <= 1.35 and 1.05 <= pb[1] <= 1.35:
                elen = math.hypot(pb[0] - pa[0], pb[2] - pa[2])
                if 0.35 <= elen <= 20.0:
                    raw_edges.append((pa.astype(float), pb.astype(float), n2, elen))

    # Filter to track-facing edges only & exclude S01 Pit Complex built-in pit-wall fence zone
    mids_xz = np.array([[0.5 * (e[0][0] + e[1][0]), 0.5 * (e[0][2] + e[1][2])] for e in raw_edges])
    d_mt, idx_mt = kd_mt.query(mids_xz)
    if kd_pit is not None:
        d_pit, idx_pit = kd_pit.query(mids_xz)
    else:
        d_pit = np.full(len(raw_edges), 1e9)
        idx_pit = np.zeros(len(raw_edges), dtype=int)

    kept = []
    # Deduplication spatial hash (0.65m cells)
    seen_cells: dict[tuple[int, int], list[tuple[np.ndarray, np.ndarray]]] = {}
    for i, (pa, pb, n2, elen) in enumerate(raw_edges):
        mx, mz = mids_xz[i]
        # Skip S01 Pit Complex pit-wall & full widened garage hall (RC06-r08: PitWall lv=-10.4m, RearWall lv=+16.6m!)
        _pit_dx, _pit_dz = mx - (-255.82), mz - 561.77
        _pit_lu = _pit_dx * 0.99018 + _pit_dz * 0.13979
        _pit_lv = _pit_dx * (-0.13979) + _pit_dz * 0.99018
        if -16.0 <= _pit_lu <= 170.0 and -11.5 <= _pit_lv <= 18.5:
            continue
        # Nearest road centerline (maintrack or pit_1)
        if d_pit[i] < d_mt[i]:
            ref_pt = pit_dense[idx_pit[i], [0, 2]]
            d_road = d_pit[i]
        else:
            ref_pt = mt_dense[idx_mt[i], [0, 2]]
            d_road = d_mt[i]
        # Skip far off-track concrete walls (> 32m from road centerline)
        if d_road > 32.0:
            continue
        to_road = ref_pt - mids_xz[i]
        tl = math.hypot(to_road[0], to_road[1])
        if tl < 0.5:
            continue
        to_road /= tl
        # Keep ONLY the track-facing face of the concrete wall (eliminates back-face duplicates!)
        if float(np.dot(n2, to_road)) < 0.25:
            continue
        # Deduplicate overlapping edges within 0.65m
        gx, gz = int(math.floor(mx / 0.65)), int(math.floor(mz / 0.65))
        dup = False
        for ddx in (-1, 0, 1):
            for ddz in (-1, 0, 1):
                for om, on in seen_cells.get((gx + ddx, gz + ddz), ()):
                    if math.hypot(mx - om[0], mz - om[1]) < 0.55 and float(np.dot(n2, on)) > 0.5:
                        dup = True
                        break
                if dup:
                    break
            if dup:
                break
        if dup:
            continue
        seen_cells.setdefault((gx, gz), []).append((mids_xz[i], n2))

        # Orient pa -> pb consistently so that right-hand / normal points toward track!
        t2 = np.array([pb[0] - pa[0], pb[2] - pa[2]], dtype=float)
        t2 /= (math.hypot(t2[0], t2[1]) + 1e-9)
        # Ensure (t x up) aligns with n2
        # In Y-up right-handed coords: (tx, 0, tz) x (0, 1, 0) = (-tz, 0, tx)
        if (-t2[1] * n2[0] + t2[0] * n2[1]) < 0.0:
            pa, pb = pb, pa
        s_val = float(mt_s[idx_mt[i]])
        kept.append((pa, pb, n2, elen, s_val))

    print(f"  Track-facing SCON top edges kept: {len(kept)} (total length = {sum(e[3] for e in kept):.1f} m)")
    return kept, mt_dense, float(mt_s[-1])


def chain_edges(edges):
    """Chain contiguous directed barrier edges (pa->pb) into ordered polylines for evenly-spaced 4m H-posts."""
    # Spatial lookup on start point pa (0.25m tolerance)
    cell = 0.35
    start_map: dict[tuple[int, int], list[int]] = {}
    for i, (pa, pb, n2, elen, s_val) in enumerate(edges):
        k = (int(round(pa[0] / cell)), int(round(pa[2] / cell)))
        start_map.setdefault(k, []).append(i)

    used = [False] * len(edges)
    chains = []

    def find_next(pt, prev_n2):
        cx, cz = int(round(pt[0] / cell)), int(round(pt[2] / cell))
        best_i = -1
        best_d = 0.45
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for j in start_map.get((cx + dx, cz + dz), ()):
                    if used[j]:
                        continue
                    pa_j, _, n2_j, _, _ = edges[j]
                    d = math.hypot(pa_j[0] - pt[0], pa_j[2] - pt[2])
                    if d < best_d and float(np.dot(prev_n2, n2_j)) > 0.35:
                        best_d = d
                        best_i = j
        return best_i

    # Also build reverse map on end point pb to grow backward too
    end_map: dict[tuple[int, int], list[int]] = {}
    for i, (pa, pb, n2, elen, s_val) in enumerate(edges):
        k = (int(round(pb[0] / cell)), int(round(pb[2] / cell)))
        end_map.setdefault(k, []).append(i)

    def find_prev(pt, next_n2):
        cx, cz = int(round(pt[0] / cell)), int(round(pt[2] / cell))
        best_i = -1
        best_d = 0.45
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for j in end_map.get((cx + dx, cz + dz), ()):
                    if used[j]:
                        continue
                    _, pb_j, n2_j, _, _ = edges[j]
                    d = math.hypot(pb_j[0] - pt[0], pb_j[2] - pt[2])
                    if d < best_d and float(np.dot(next_n2, n2_j)) > 0.35:
                        best_d = d
                        best_i = j
        return best_i

    for i in range(len(edges)):
        if used[i]:
            continue
        used[i] = True
        seq = [i]
        # Grow forward
        while True:
            _, pb, n2, _, _ = edges[seq[-1]]
            nxt = find_next(pb, n2)
            if nxt < 0:
                break
            used[nxt] = True
            seq.append(nxt)
        # Grow backward
        while True:
            pa, _, n2, _, _ = edges[seq[0]]
            prv = find_prev(pa, n2)
            if prv < 0:
                break
            used[prv] = True
            seq.insert(0, prv)
        chains.append([edges[k] for k in seq])

    total_len = sum(sum(e[3] for e in ch) for ch in chains)
    print(f"  Chained into {len(chains)} continuous barrier polylines (total length = {total_len:.1f} m)")
    return chains


class FenceBatch:
    def __init__(self):
        self.wire_p, self.wire_n, self.wire_u, self.wire_i = [], [], [], []
        self.wire_v = 0
        self.post_p, self.post_n, self.post_u, self.post_i = [], [], [], []
        self.post_v = 0

    def add_quad(self, is_wire: bool, p0, p1, p2, p3, u0=0.0, v0=0.0, u1=1.0, v1=1.0, double_sided=False):
        pts = np.array([p0, p1, p2, p3], dtype=np.float32)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        nl = float(np.linalg.norm(n))
        if nl < 1e-8:
            return
        n = (n / nl).astype(np.float32)
        nrms = np.tile(n, (4, 1))
        uvs = np.array([[u0, v1], [u1, v1], [u1, v0], [u0, v0]], dtype=np.float32)
        if is_wire:
            idx = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32) + self.wire_v
            self.wire_p.append(pts); self.wire_n.append(nrms); self.wire_u.append(uvs); self.wire_i.append(idx)
            self.wire_v += 4
            if double_sided:
                idx2 = np.array([[0, 2, 1], [0, 3, 2]], dtype=np.uint32) + self.wire_v
                self.wire_p.append(pts); self.wire_n.append(-nrms); self.wire_u.append(uvs); self.wire_i.append(idx2)
                self.wire_v += 4
        else:
            idx = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32) + self.post_v
            self.post_p.append(pts); self.post_n.append(nrms); self.post_u.append(uvs); self.post_i.append(idx)
            self.post_v += 4

    def add_beam(self, p0: np.ndarray, p1: np.ndarray, half_w: float, half_h: float, n_in: np.ndarray):
        """Lightweight 4-sided rectangular steel beam/post between 3D points p0 and p1."""
        d = p1 - p0
        dl = float(np.linalg.norm(d))
        if dl < 1e-4:
            return
        d_u = d / dl
        # Build orthonormal frame (side_a, side_b) perpendicular to d_u
        ref = np.array([n_in[0], 0.0, n_in[1]], dtype=float)
        if abs(float(np.dot(d_u, ref))) > 0.9:
            ref = np.array([0.0, 1.0, 0.0], dtype=float)
        s_a = np.cross(d_u, ref)
        s_a /= (np.linalg.norm(s_a) + 1e-9)
        s_b = np.cross(s_a, d_u)
        s_b /= (np.linalg.norm(s_b) + 1e-9)
        a = s_a * half_w
        b = s_b * half_h
        c0 = [p0 - a - b, p0 + a - b, p0 + a + b, p0 - a + b]
        c1 = [p1 - a - b, p1 + a - b, p1 + a + b, p1 - a + b]
        for k in range(4):
            kn = (k + 1) % 4
            self.add_quad(False, c0[k], c0[kn], c1[kn], c1[k], 0.0, 0.0, 0.25, dl * 0.5)

    def add_fence_segment(self, pa: np.ndarray, pb: np.ndarray, n2: np.ndarray, u_start: float, place_post_start: bool, place_post_end: bool):
        """Add one catch-fence segment atop concrete wall from pa to pb.
        Wall top is Y ~ 1.20m; fence rises vertically to Y = 3.25m then angles +0.46m trackward to Y = 3.72m!
        """
        seg_len = math.hypot(pb[0] - pa[0], pb[2] - pa[2])
        if seg_len < 0.25:
            return
        # Slight back-set (+0.08m away from track so posts sit solidly on the 0.4m concrete wall crest, never overhanging road!)
        base_off = np.array([-n2[0] * 0.08, 0.0, -n2[1] * 0.08], dtype=float)
        in_over = np.array([n2[0] * 0.46, 0.0, n2[1] * 0.46], dtype=float)

        y_base = 1.18
        y_mid = 3.25
        y_top = 3.72

        a0 = np.array([pa[0], y_base, pa[2]]) + base_off
        b0 = np.array([pb[0], y_base, pb[2]]) + base_off
        a1 = np.array([pa[0], y_mid, pa[2]]) + base_off
        b1 = np.array([pb[0], y_mid, pb[2]]) + base_off
        a2 = np.array([pa[0], y_top, pa[2]]) + base_off + in_over
        b2 = np.array([pb[0], y_top, pb[2]]) + base_off + in_over

        # Genuine EA diamond chain-link wire mesh (fence_wire_chain_02_da.tif: 2x2 diamond cells per tile!)
        # 0.18m per UV tile -> authentic 9cm FIA Grade 1 diamond wire-mesh cells (ZERO horizontal cables/plastic bands!)
        u0 = u_start / 0.18
        u1 = (u_start + seg_len) / 0.18
        self.add_quad(True, a0, b0, b1, a1, u0, 0.0, u1, 11.5, double_sided=True)
        self.add_quad(True, a1, b1, b2, a2, u0, 0.0, u1, 3.7, double_sided=True)

        # Horizontal top steel rail & bend tension rail (slim 0.04m galvanized steel)
        self.add_beam(a2, b2, 0.038, 0.038, n2)
        self.add_beam(a1, b1, 0.032, 0.032, n2)
        self.add_beam(a0 + np.array([0, 0.05, 0]), b0 + np.array([0, 0.05, 0]), 0.035, 0.030, n2)

        # Galvanized steel H-posts (vertical + angled overhang arm)
        if place_post_start:
            self.add_beam(a0 - np.array([0, 0.06, 0]), a1, 0.055, 0.055, n2)
            self.add_beam(a1, a2, 0.048, 0.048, n2)
        if place_post_end:
            self.add_beam(b0 - np.array([0, 0.06, 0]), b1, 0.055, 0.055, n2)
            self.add_beam(b1, b2, 0.048, 0.048, n2)


def add_dressing_instance(dp, proto_index: int, name: str, model_uri: str, emb_uri: str, pos=(0.0, 0.0, 0.0), matrix=None):
    """Add an instance to dressing.layer using pkg.instanz_hinzufuegen cleanly."""
    uid = uuid.uuid5(uuid.NAMESPACE_URL, f"{name}|{model_uri}").bytes
    inst = pkg.instanz_hinzufuegen(dp, proto_index, pos, name, uniqueid=uid)
    for path, val in [(("overrides", "Model", "model"), model_uri), (("overrides", "Model", "mat binding"), emb_uri)]:
        raw = val.encode("utf-8")
        fld = pkg._pfad(dp, inst.block, *path)
        fld.wert = dp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
    if matrix is not None:
        tr_fld = pkg._pfad(dp, inst.block, "overrides", "WorldObject", "transform")
        tr_fld.wert = dp.neuer_wert(tr_fld.wert, struct.pack("<16f", *[float(x) for x in matrix]))
    return inst


def render_fence_map(chains, mt_dense: np.ndarray, out_png: Path):
    W, H = 1100, 1100
    img = Image.new("RGB", (W, H), (16, 20, 26))
    dr = ImageDraw.Draw(img)
    all_x = mt_dense[:, 0]
    all_z = mt_dense[:, 2]
    xmin, xmax = float(all_x.min()) - 60, float(all_x.max()) + 60
    zmin, zmax = float(all_z.min()) - 60, float(all_z.max()) + 60
    sc = min((W - 80) / (xmax - xmin), (H - 80) / (zmax - zmin))
    def to_px(x, z):
        return (40 + (x - xmin) * sc, H - 40 - (z - zmin) * sc)
    # Draw track centerline
    pts_px = [to_px(p[0], p[2]) for p in mt_dense]
    dr.line(pts_px + [pts_px[0]], fill=(70, 82, 98), width=4)
    # Draw every catch-fence polyline in bright cyan
    for ch in chains:
        c_pts = [to_px(ch[0][0][0], ch[0][0][2])] + [to_px(e[1][0], e[1][2]) for e in ch]
        dr.line(c_pts, fill=(45, 225, 210), width=2)
    img.save(out_png)


def main():
    print("[Step 5B] Building Full-Circuit FIA Grade 1 Catch Fencing (Native EA object_fence_alpha.nefx2)...")
    with erp.open_erp(str(IN_ERP)) as ar:
        assert ar.find(NATIVE_WIRE_MAT) is not None, f"Missing native wire mat: {NATIVE_WIRE_MAT}"
        assert ar.find(NATIVE_POST_MAT) is not None, f"Missing native post mat: {NATIVE_POST_MAT}"

        edges, mt_dense, lap_len = extract_track_facing_scon_edges(ar)
        chains = chain_edges(edges)
        render_fence_map(chains, mt_dense, PREVIEW_DIR / "rc06_r02_catchfence_map.png")
        print(f"  Saved full-circuit fence coverage map -> {PREVIEW_DIR / 'rc06_r02_catchfence_map.png'}")

        # Bin chains into 24 spatial sectors along maintrack s
        N_SECTORS = 24
        batches = [FenceBatch() for _ in range(N_SECTORS)]
        post_spacing = 4.0
        total_posts = 0
        total_bays = 0

        for ch in chains:
            cum_u = 0.0
            dist_since_post = 999.0  # Always place starting post
            for ei, (pa, pb, n2, elen, s_val) in enumerate(ch):
                sec_i = min(N_SECTORS - 1, max(0, int((s_val / max(1.0, lap_len)) * N_SECTORS)))
                b = batches[sec_i]
                # Subdivide long edges (> 5.0m) so H-posts stay evenly spaced ~4.0m
                n_sub = max(1, int(round(elen / post_spacing))) if elen > 5.2 else 1
                for si in range(n_sub):
                    t0, t1 = si / n_sub, (si + 1) / n_sub
                    sp0 = pa * (1.0 - t0) + pb * t0
                    sp1 = pa * (1.0 - t1) + pb * t1
                    slen = elen / n_sub
                    p_start = (dist_since_post >= post_spacing - 0.35)
                    if p_start:
                        dist_since_post = 0.0
                        total_posts += 1
                    dist_since_post += slen
                    p_end = (ei == len(ch) - 1 and si == n_sub - 1 and dist_since_post >= 1.2)
                    if p_end:
                        total_posts += 1
                    b.add_fence_segment(sp0, sp1, n2, cum_u, p_start, p_end)
                    cum_u += slen
                    total_bays += 1

        print(f"  Generated {total_bays} fence bays & {total_posts} galvanized steel H-posts across {N_SECTORS} spatial sectors.")

        # Dummy 16x16 material placeholder for modell_umsetzen (immediately rebound to native EA materials & discarded!)
        tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
        dummy_mats = {
            "wire": models.QuellMaterial(name="wire", basisfarbe=(0.6, 0.6, 0.6, 1.0), rauheit=0.5, metall=0.5, doppelseitig=True),
            "post": models.QuellMaterial(name="post", basisfarbe=(0.45, 0.48, 0.50, 1.0), rauheit=0.45, metall=0.75, doppelseitig=False),
        }

        # Open dressing.layer and locate a clean identity RenderModel prototype
        dr_r = ar.find(DRESSING)
        dr_lp = pkg.lesen(dr_r.data())
        existing_names = {i.name for i in dr_lp.instanzen()}
        proto = next(
            i for i in dr_lp.instanzen()
            if i.name.startswith("dressing$umg_usr_rc03_b") and i.matrix == IDENTITY and isinstance(i._wert("overrides", "Model", "mat binding"), str)
        )

        total_tris = 0
        placed_chunks = 0
        for si, b in enumerate(batches):
            if b.wire_v == 0 and b.post_v == 0:
                continue
            parts = []
            if b.wire_v > 0:
                parts.append(models.Teil(
                    name="fence_wire",
                    material="wire",
                    positionen=np.vstack(b.wire_p).astype(np.float32),
                    normalen=np.vstack(b.wire_n).astype(np.float32),
                    uv0=np.vstack(b.wire_u).astype(np.float32),
                    dreiecke=np.vstack(b.wire_i).astype(np.uint32),
                ))
            if b.post_v > 0:
                parts.append(models.Teil(
                    name="fence_post",
                    material="post",
                    positionen=np.vstack(b.post_p).astype(np.float32),
                    normalen=np.vstack(b.post_n).astype(np.float32),
                    uv0=np.vstack(b.post_u).astype(np.float32),
                    dreiecke=np.vstack(b.post_i).astype(np.uint32),
                ))
            total_tris += sum(len(p.dreiecke) for p in parts)
            mname = f"usr_rc06_fia_catchfence_{si:02d}"
            scene = models.Szene(teile=parts, materialien={p.material: dummy_mats[p.material] for p in parts})
            conv = models.modell_umsetzen(scene, mname, OBJECTS, tmpl, sichtweite_m=480.0, streng=True)

            # Filter out dummy material/texture resources (0.0 MiB extra VRAM!)
            keep_res = []
            for r in conv.ressourcen:
                if r.typ in ("GfxMaterialRes", "GfxSRVResource", "GfxSurfaceRes"):
                    continue
                if hasattr(r, "fragmente") and r.fragmente:
                    r = _rep(r, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in r.fragmente])
                keep_res.append(r)

            for nr in keep_res:
                if ar.find(nr.kennung) is not None:
                    ar.remove_resource(nr.kennung)
            models.in_archiv(ar, keep_res)

            # Rebind .emb directly to NATIVE EA catch-fence materials (object_fence_alpha.nefx2 + steel)!
            emb_uri = f"{OBJECTS}/idf/{mname}.emb?context=default"
            emb_r = ar.find(emb_uri)
            emb = gfx.MaterialBindung.aus_bytes(emb_r.data())
            new_mats = []
            for mi, mu in enumerate(emb.materialien):
                sl_for_mi = [sl for sl, idx in zip(emb.slots, emb.zuordnung) if idx == mi]
                sl_str = " ".join(sl_for_mi).lower()
                if "wire" in sl_str or "wire" in mu.lower() or "01" in mu.lower():
                    new_mats.append(NATIVE_WIRE_MAT)
                else:
                    new_mats.append(NATIVE_POST_MAT)
            new_emb = _rep(emb, materialien=tuple(new_mats) if isinstance(emb.materialien, tuple) else new_mats)
            emb_r.set_fragment_data(0, new_emb.to_bytes())

            inst_name = f"dressing$umg_{mname}"
            if inst_name not in existing_names:
                add_dressing_instance(
                    dr_lp,
                    proto.index,
                    inst_name,
                    f"{OBJECTS}/idf/{mname}.idf?context=render",
                    emb_uri,
                )
            placed_chunks += 1

        new_dr = pkg.schreiben(dr_lp)
        chk = pkg.lesen(new_dr).pruefen()
        assert chk["hashabweichungen"] == 0, f"dressing.layer hash error: {chk}"
        dr_r.set_fragment_data(0, new_dr)
        print(f"  Placed {placed_chunks} catch-fence chunks ({total_tris:,} tris total, 0.0 MiB extra texture VRAM, dressing.layer hash ok).")

        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE Step 5B -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
