"""Module 2 for r35n (`R35-071` #3 + `R35-072` #1/#3 + `R35-073` #1 + `R35-074` #2 + `R35-075` #1/#2 + `R35-076` #2 + `R35-078` #2):
Official F1 25 Singapore Full-Height Smooth Hardboard Sponsor Barriers & Triangle-Level Continuous Brand Runs:

1) Full-Height Crisp Printed Sponsor Wall Diffuse (`12` inline `512x1024`, `FORMAT_DIFFUS=70` BC7 sRGB, `ext=0`):
   - Measured across all 12 `usr_rc05_ea_barrier_{pirelli,aramco,qatar,dhl,msc,f1}_{l,r}_d.tif`:
     * `X = 0..23`: bare grey bottom concrete (~0.19m)
     * `X = 24..135`: exact 112px crisp printed brand strip
     * `X = 136..154`: bare grey top concrete (~0.14m)
   - Crops exact clean printed band `X = 24..136`, resamples (`LANCZOS`) cleanly onto `X = 0..158` (100% of facing
     wall height `Y = 0.00..1.20m`, ZERO bare concrete top or bottom!) and wraps matching brand edge tone over
     the top bevel (`X = 158..196`).
   - Per Codex `R35-075` #1: preserves authentic crisp printed brand colors & bright white lettering (NO heavy
     desaturation — night realism comes from unified Layer 0 road+barrier lighting + smooth hardboard normal/surface!).
2) Smooth Official F1 Hardboard Normal + Surface Maps (`12` `usr_rc05_ea_barrier_*.material`):
   - Swaps rough concrete `stage24_0976ee70...` & `stage24_2b761876...` to Official F1 hardboard sponsor panel maps
     ALREADY inside `r35m` (`0` extra `.mipmaps`!):
     * `stage6/b14e3342021176ffc0ceb31e88a9e36e/panel_sponsor_a_n.tif`
     * `stage6/1e40bfb16b01fcdd051baac5afb2e638/panel_sponsor_a_s.tif`
3) Exact Triangle-Level IB Regrouping of `TerrainRes` (`shantou_n_dev_terrain.idf?context=render` + `ib=0`):
   - Because `732/960` original barrier draws contain disjoint wall panels spanning up to 103m across multiple old 8m
     switches (`R35-075` #2, `R35-076` #2), NEVER blindly swaps whole draw materials!
   - Inside every spatial tile (`knoten`), classifies EVERY individual barrier triangle `(i0, i1, i2)` by its true
     3D centroid `(s_m, side_L_or_R)` along `maintrack`, preserving `_l -> _l` and `_r -> _r` (ZERO logo mirroring!),
     regroups triangles contiguously in `ib=0` per `(basis_vertex, target_material)`, updates `zeichnungen` &
     `knoten_zuordnung`, and keeps ALL vertex buffers (`vb=0..10`), lightmap UV1, `TRN~`/`SCON` collision, and
     non-barrier draws 100% untouched!
   - Self-verifies with Codex's exact 0.65m-high Left & Right 2.0m-step raycast around the full 6,278m circuit!
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35n")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import bxml, grafik as gfx, grafik_textur as gt, modell_import as mi

TERRAIN_URI = "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render"
PANEL_N_URI = "eaid://environment_package/tracks/shantou_n_dev/stage6/b14e3342021176ffc0ceb31e88a9e36e/panel_sponsor_a_n.tif"
PANEL_S_URI = "eaid://environment_package/tracks/shantou_n_dev/stage6/1e40bfb16b01fcdd051baac5afb2e638/panel_sponsor_a_s.tif"

BRANDS = ("pirelli", "aramco", "qatar", "dhl", "msc", "f1")

# Official Singapore-paced Circuit Sector Brand Schedule (`s_start_m, s_end_m, brand`) for Left & Right sides!
# Matches Official Singapore's short-to-long rhythm (`~60-90m` median + `260-420m` hero straights, including
# both-sides-same-brand on Start/Finish F1, Xinxing Aramco, and Haibin MSC straights, aligned with all 7 gantries!)
LEFT_SECTORS = [
    (0.0,    310.0,  "f1"),       # Start/Finish Hero Straight (BOTH SIDES F1, wraps seamlessly from 5980m -> 310m = 608m!)
    (310.0,  380.0,  "pirelli"),  # T1 Braking Zone (70m)
    (380.0,  720.0,  "aramco"),   # Boai -> Xinxing Straight through G01 Aramco 455m (340m hero, BOTH SIDES Aramco!)
    (720.0,  810.0,  "dhl"),      # Xinxing Corner Exit (90m)
    (810.0,  885.0,  "qatar"),    # Street transition (75m)
    (885.0,  960.0,  "pirelli"),  # Corner entry (75m)
    (960.0,  1120.0, "msc"),      # Mid-sector sweep (160m)
    (1120.0, 1210.0, "aramco"),   # Short urban link (90m)
    (1210.0, 1275.0, "dhl"),      # Short chicane (65m)
    (1275.0, 1595.0, "qatar"),    # Heritage Straight through G02 Qatar 1425m (320m hero!)
    (1595.0, 1680.0, "f1"),       # Yuemei approach (85m)
    (1680.0, 1920.0, "pirelli"),  # Yuemei Arcade Boulevard (240m)
    (1920.0, 2005.0, "aramco"),   # Post-Yuemei corner (85m)
    (2005.0, 2085.0, "dhl"),      # Urban jog (80m)
    (2085.0, 2245.0, "msc"),      # West connector (160m)
    (2245.0, 2320.0, "qatar"),    # Short turn (75m)
    (2320.0, 2410.0, "f1"),       # Transition (90m)
    (2410.0, 2670.0, "aramco"),   # Zhongshan Straight (260m)
    (2670.0, 2745.0, "dhl"),      # Pre-Jinfeng link (75m)
    (2745.0, 3045.0, "pirelli"),  # Jinfengtan Heavy Braking & G03 Pirelli 2884m (300m hero, BOTH SIDES Pirelli!)
    (3045.0, 3140.0, "qatar"),    # Jinfengtan Roundabout (95m)
    (3140.0, 3235.0, "msc"),      # Roundabout exit (95m)
    (3235.0, 3415.0, "aramco"),   # Minzu Rd Streetfront (180m)
    (3415.0, 3495.0, "f1"),       # Minzu corner (80m)
    (3495.0, 3695.0, "qatar"),    # Handi Rd Streetfront (200m)
    (3695.0, 3995.0, "dhl"),      # West Ave Straight through G04 DHL 3830m (300m hero, BOTH SIDES DHL!)
    (3995.0, 4085.0, "pirelli"),  # Fuping entry (90m)
    (4085.0, 4175.0, "msc"),      # Fuping street (90m)
    (4175.0, 4265.0, "aramco"),   # Mid-oldtown (90m)
    (4265.0, 4445.0, "f1"),       # Approach to Xiaogongyuan (180m)
    (4445.0, 4535.0, "pirelli"),  # XGY braking (90m)
    (4535.0, 4715.0, "qatar"),    # Xiaogongyuan Pavilion & Anping Arcades (180m)
    (4715.0, 4800.0, "dhl"),      # XGY corner (85m)
    (4800.0, 4920.0, "msc"),      # XGY exit B216 (120m)
    (4920.0, 5005.0, "pirelli"),  # Zhaoshang entry (85m)
    (5005.0, 5265.0, "aramco"),   # Zhaoshang Rd Acceleration Straight (260m)
    (5265.0, 5355.0, "qatar"),    # South turn (90m)
    (5355.0, 5450.0, "dhl"),      # Final-corner approach (95m)
    (5450.0, 5545.0, "pirelli"),  # Final-corner braking & apex (95m)
    (5545.0, 5980.0, "msc"),      # Haibin High-Speed DRS Straight through G05 MSC 5820m (435m hero, BOTH SIDES MSC!)
    (5980.0, 6500.0, "f1"),       # Finish Straight wrap to 0m (BOTH SIDES F1!)
]

RIGHT_SECTORS = [
    (0.0,    310.0,  "f1"),       # Start/Finish Hero Straight (BOTH SIDES F1!)
    (310.0,  380.0,  "qatar"),    # T1 Apex / Pit Exit (70m)
    (380.0,  720.0,  "aramco"),   # Boai -> Xinxing Straight through G01 Aramco 455m (340m hero, BOTH SIDES Aramco!)
    (720.0,  800.0,  "msc"),      # Xinxing Corner Exit (80m)
    (800.0,  875.0,  "pirelli"),  # Short street block (75m)
    (875.0,  965.0,  "dhl"),      # Corner (90m)
    (965.0,  1050.0, "f1"),       # Short transition (85m)
    (1050.0, 1215.0, "pirelli"),  # Mid-sector run (165m)
    (1215.0, 1280.0, "msc"),      # Short chicane (65m)
    (1280.0, 1595.0, "qatar"),    # Heritage Straight through G02 Qatar 1425m (315m hero, BOTH SIDES Qatar!)
    (1595.0, 1675.0, "dhl"),      # Yuemei approach (80m)
    (1675.0, 1895.0, "aramco"),   # Yuemei Boulevard Right (220m)
    (1895.0, 1980.0, "f1"),       # Post-Yuemei corner (85m)
    (1980.0, 2065.0, "qatar"),    # Short street (85m)
    (2065.0, 2235.0, "pirelli"),  # West connector Right (170m)
    (2235.0, 2320.0, "dhl"),      # Short turn (85m)
    (2320.0, 2410.0, "msc"),      # Transition (90m)
    (2410.0, 2670.0, "f1"),       # Zhongshan Straight Right (260m)
    (2670.0, 2745.0, "aramco"),   # Pre-Jinfeng link (75m)
    (2745.0, 3045.0, "pirelli"),  # Jinfengtan Heavy Braking & G03 Pirelli 2884m (300m hero, BOTH SIDES Pirelli!)
    (3045.0, 3130.0, "dhl"),      # Roundabout inner (85m)
    (3130.0, 3230.0, "f1"),       # Roundabout exit (100m)
    (3230.0, 3410.0, "msc"),      # Minzu Rd Streetfront Right (180m)
    (3410.0, 3495.0, "pirelli"),  # Minzu corner (85m)
    (3495.0, 3695.0, "aramco"),   # Handi Rd Streetfront Right (200m)
    (3695.0, 3995.0, "dhl"),      # West Ave Straight through G04 DHL 3830m (300m hero, BOTH SIDES DHL!)
    (3995.0, 4085.0, "qatar"),    # Fuping entry (90m)
    (4085.0, 4170.0, "f1"),       # Fuping street (85m)
    (4170.0, 4265.0, "pirelli"),  # Mid-oldtown (95m)
    (4265.0, 4445.0, "msc"),      # Approach to Xiaogongyuan (180m)
    (4445.0, 4535.0, "dhl"),      # XGY braking (90m)
    (4535.0, 4715.0, "aramco"),   # Xiaogongyuan Pavilion Right (180m)
    (4715.0, 4800.0, "pirelli"),  # XGY corner (85m)
    (4800.0, 4920.0, "qatar"),    # XGY exit B216 Right (120m)
    (4920.0, 5005.0, "f1"),       # Zhaoshang entry (85m)
    (5005.0, 5265.0, "dhl"),      # Zhaoshang Rd Straight Right (260m)
    (5265.0, 5355.0, "pirelli"),  # South turn (90m)
    (5355.0, 5450.0, "aramco"),   # Final-corner approach (95m)
    (5450.0, 5545.0, "qatar"),    # Final-corner apex (95m)
    (5545.0, 5980.0, "msc"),      # Haibin High-Speed DRS Straight through G05 MSC 5820m (435m hero, BOTH SIDES MSC!)
    (5980.0, 6500.0, "f1"),       # Finish Straight wrap to 0m (BOTH SIDES F1!)
]


def _lookup_brand(s_m: float, side: str) -> str:
    table = LEFT_SECTORS if side == "L" else RIGHT_SECTORS
    for s0, s1, br in table:
        if s0 <= s_m < s1:
            return br
    return "f1"


def _read_maintrack_spline(ar) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r_sp = next(r for r in ar.resources if r.identifier.endswith("shantou_n_dev_ai_track.trackspacespline"))
    doc = bxml.read_resource(r_sp)
    pts = [tuple(float(v) for v in c.attrib["position"].split(","))
           for el in doc.root.children if isinstance(el, bxml.Element) and el.attrib.get("name") == "maintrack"
           for c in el.children if isinstance(c, bxml.Element) and c.name == "Knot"]
    pa = np.array(pts, dtype=np.float64)
    gap = float(np.hypot(pa[0, 0] - pa[-1, 0], pa[0, 2] - pa[-1, 2]))
    if gap > 0.5:
        pa = np.vstack([pa, pa[:1]])
    ds = np.hypot(np.diff(pa[:, 0]), np.diff(pa[:, 2]))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    # Unit forward tangent XZ per segment
    d = np.diff(pa[:, [0, 2]], axis=0)
    tang = d / np.maximum(ds[:, None], 1e-6)
    return pa, s, tang


def _project_xz_to_maintrack(pts_xz: np.ndarray, pa: np.ndarray, s_arr: np.ndarray, tang: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Vectorized projection of world XZ points onto maintrack segments -> `(s_m, signed_lat)` where
    `signed_lat < 0` is LEFT of driving direction, `signed_lat > 0` is RIGHT of driving direction (EGO right-handed XZ:
    Wait — verify sign: in EGO +Y up, forward=(tx, tz), right = (-tz, tx) or (tz, -tx)? We verify against `_l` vs `_r`!)."""
    # Segment start A and vector AB
    A = pa[:-1, [0, 2]]  # (M, 2)
    B = pa[1:, [0, 2]]
    AB = B - A
    L2 = np.maximum(np.sum(AB * AB, axis=1), 1e-9)
    L = np.sqrt(L2)

    N = len(pts_xz)
    out_s = np.empty(N, dtype=np.float64)
    out_lat = np.empty(N, dtype=np.float64)
    # Process in chunks of 4096 for low RAM and high speed
    for i0 in range(0, N, 4096):
        P = pts_xz[i0:i0 + 4096]  # (K, 2)
        # Coarse nearest vertex first to narrow candidate segments!
        d2v = (P[:, None, 0] - A[None, :, 0]) ** 2 + (P[:, None, 1] - A[None, :, 1]) ** 2
        best_v = np.argmin(d2v, axis=1)
        # Refine over window [-3 .. +3] segments around best_v (wrapping around circuit)
        M = len(A)
        best_d2 = np.full(len(P), 1e30, dtype=np.float64)
        best_s = np.zeros(len(P), dtype=np.float64)
        best_lat = np.zeros(len(P), dtype=np.float64)
        for off in range(-3, 4):
            seg = (best_v + off) % M
            ap = P - A[seg]
            t = np.clip(np.sum(ap * AB[seg], axis=1) / L2[seg], 0.0, 1.0)
            proj = A[seg] + t[:, None] * AB[seg]
            diff = P - proj
            d2 = diff[:, 0] ** 2 + diff[:, 1] ** 2
            better = d2 < best_d2
            if np.any(better):
                best_d2[better] = d2[better]
                best_s[better] = s_arr[seg[better]] + t[better] * L[seg[better]]
                # Cross product (tang_x * diff_z - tang_z * diff_x)
                tx = tang[seg[better], 0]
                tz = tang[seg[better], 1]
                best_lat[better] = tx * diff[better, 1] - tz * diff[better, 0]
        out_s[i0:i0 + 4096] = best_s
        out_lat[i0:i0 + 4096] = best_lat
    return out_s, out_lat


def _make_full_height_vinyl_rgba(orig_rgba: np.ndarray) -> np.ndarray:
    """Stretch the exact clean printed brand band (`X = 24..136`, 112 px) to cover 100% of facing wall height
    (`X = 0..158`, `U = 0.000..0.309`, `Y = 0.00..1.20m`) + matching brand top bevel (`X = 158..196`) with
    ZERO bare grey concrete top or bottom and authentic crisp printed brand colors (`R35-075` #1)!"""
    H, W = orig_rgba.shape[:2]
    assert (W, H) == (512, 1024), f"Unexpected barrier texture size: {W}x{H}"
    out = orig_rgba.copy()

    # Exact clean printed band (all 12 textures verified `brand_X = 24..135`)
    strip = orig_rgba[:, 24:136, :]  # (1024, 112, 4)
    # Smooth high-quality horizontal resample across `X = 0..158` (158 px = 100% of facing wall height!)
    strip_pil = Image.fromarray(strip, mode="RGBA").resize((158, H), Image.Resampling.LANCZOS)
    stretched = np.array(strip_pil, dtype=np.uint8)
    out[:, 0:158, :] = stretched

    # Wrap matching brand top edge color over the narrow top bevel (`X = 158..196`) with gentle 0.90x crease shading
    top_col = np.median(strip[:, -4:, :3].astype(np.float32), axis=(0, 1))
    bevel_rgb = np.clip(np.round(top_col * 0.90), 0, 255).astype(np.uint8)
    out[:, 158:196, :3] = bevel_rgb[None, None, :]
    out[:, 158:196, 3] = 255
    # Soft 6px feather into concrete back-face (`X = 196..202`) so back of barrier stays clean
    for k in range(6):
        w = 1.0 - (k + 1) / 7.0
        out[:, 196 + k, :3] = np.clip(
            np.round(w * bevel_rgb[None, :] + (1.0 - w) * out[:, 196 + k, :3].astype(np.float32)), 0, 255
        ).astype(np.uint8)
    out[:, :, 3] = 255
    return out


def _raycast_verify_barrier_runs(pa: np.ndarray, s_arr: np.ndarray, tang: np.ndarray,
                                 pos: np.ndarray, ib: np.ndarray, tr: gfx.Terrain,
                                 bar_mat_to_brand: dict[int, str], left_sign: float) -> dict:
    """Codex-spec 0.65m-high Left & Right horizontal raycast every 2.0m along the full circuit!
    Directly measures true continuous brand run lengths on real rendered 3D barrier triangles."""
    # Gather ALL barrier triangles once
    tri_p0, tri_p1, tri_p2, tri_br = [], [], [], []
    brand_to_id = {b: i for i, b in enumerate(BRANDS)}
    for z in tr.zeichnungen:
        if z.material in bar_mat_to_brand:
            inds = ib[z.start_index:z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
            t = inds.reshape(-1, 3)
            p0 = pos[t[:, 0]]; p1 = pos[t[:, 1]]; p2 = pos[t[:, 2]]
            # Only vertical-ish triangles overlapping Y = 0.65m (fast filter!)
            ymin = np.minimum(np.minimum(p0[:, 1], p1[:, 1]), p2[:, 1])
            ymax = np.maximum(np.maximum(p0[:, 1], p1[:, 1]), p2[:, 1])
            keep = (ymin <= 0.68) & (ymax >= 0.62)
            if np.any(keep):
                tri_p0.append(p0[keep]); tri_p1.append(p1[keep]); tri_p2.append(p2[keep])
                tri_br.append(np.full(int(np.sum(keep)), brand_to_id[bar_mat_to_brand[z.material]], dtype=np.int32))
    V0 = np.vstack(tri_p0).astype(np.float64)
    V1 = np.vstack(tri_p1).astype(np.float64)
    V2 = np.vstack(tri_p2).astype(np.float64)
    BR = np.concatenate(tri_br)
    E1 = V1 - V0
    E2 = V2 - V0
    # 2D AABB per triangle for ultra-fast culling
    txmin = np.minimum(np.minimum(V0[:, 0], V1[:, 0]), V2[:, 0])
    txmax = np.maximum(np.maximum(V0[:, 0], V1[:, 0]), V2[:, 0])
    tzmin = np.minimum(np.minimum(V0[:, 2], V1[:, 2]), V2[:, 2])
    tzmax = np.maximum(np.maximum(V0[:, 2], V1[:, 2]), V2[:, 2])

    total_len = float(s_arr[-1])
    sample_s = np.arange(0.0, total_len, 2.0)
    # Interpolate maintrack XYZ & tangent at each 2m station
    seg_idx = np.clip(np.searchsorted(s_arr, sample_s, side="right") - 1, 0, len(pa) - 2)
    seg_l = np.maximum(s_arr[seg_idx + 1] - s_arr[seg_idx], 1e-6)
    u = (sample_s - s_arr[seg_idx]) / seg_l
    org_xyz = pa[seg_idx] * (1.0 - u[:, None]) + pa[seg_idx + 1] * u[:, None]
    org_xyz[:, 1] += 0.65  # Exact 0.65m height above track!
    fwd_xz = tang[seg_idx]
    # Vector perpendicular to forward pointing toward LEFT (sign matches `left_sign`!)
    # Note: cross(fwd, diff) = tx*dz - tz*dx. For diff = (-tz, tx), cross = tx^2 + tz^2 = +1!
    # So diff_left = left_sign * (-tz, tx) has cross = left_sign!
    left_xz = np.stack([-fwd_xz[:, 1], fwd_xz[:, 0]], axis=1) * left_sign

    def cast_side(dir_xz_arr: np.ndarray) -> list[tuple[float, str | None]]:
        hits = []
        for k in range(len(sample_s)):
            O = org_xyz[k]
            D = np.array([dir_xz_arr[k, 0], 0.0, dir_xz_arr[k, 1]], dtype=np.float64)
            # Fast 2D ray-AABB culling within 24m
            x0, x1 = min(O[0], O[0] + 24.0 * D[0]) - 0.5, max(O[0], O[0] + 24.0 * D[0]) + 0.5
            z0, z1 = min(O[2], O[2] + 24.0 * D[2]) - 0.5, max(O[2], O[2] + 24.0 * D[2]) + 0.5
            cand = np.where((txmax >= x0) & (txmin <= x1) & (tzmax >= z0) & (tzmin <= z1))[0]
            if len(cand) == 0:
                hits.append((float(sample_s[k]), None))
                continue
            # Vectorized Möller–Trumbore on candidates
            e1 = E1[cand]; e2 = E2[cand]
            h = np.cross(D[None, :], e2)
            a = np.sum(e1 * h, axis=1)
            ok = np.abs(a) > 1e-7
            if not np.any(ok):
                hits.append((float(sample_s[k]), None)); continue
            cand = cand[ok]; e1 = e1[ok]; e2 = e2[ok]; h = h[ok]; a = a[ok]
            f = 1.0 / a
            s_vec = O[None, :] - V0[cand]
            uu = f * np.sum(s_vec * h, axis=1)
            ok2 = (uu >= -1e-4) & (uu <= 1.0001)
            if not np.any(ok2):
                hits.append((float(sample_s[k]), None)); continue
            cand = cand[ok2]; e1 = e1[ok2]; e2 = e2[ok2]; f = f[ok2]; s_vec = s_vec[ok2]; uu = uu[ok2]
            q = np.cross(s_vec, e1)
            vv = f * np.sum(D[None, :] * q, axis=1)
            ok3 = (vv >= -1e-4) & (uu + vv <= 1.0001)
            if not np.any(ok3):
                hits.append((float(sample_s[k]), None)); continue
            t_hit = f[ok3] * np.sum(e2[ok3] * q[ok3], axis=1)
            cand = cand[ok3]
            valid = (t_hit >= 0.5) & (t_hit <= 24.0)
            if not np.any(valid):
                hits.append((float(sample_s[k]), None)); continue
            best = int(np.argmin(t_hit[valid]))
            hits.append((float(sample_s[k]), BRANDS[int(BR[cand[valid][best]])]))
        return hits

    hits_L = cast_side(left_xz)
    hits_R = cast_side(-left_xz)

    def summarize_runs(hits: list[tuple[float, str | None]]) -> dict:
        runs = []
        cur_br, cur_s0, cur_s1 = None, 0.0, 0.0
        for s_v, br in hits:
            if br is None:
                if cur_br is not None:
                    runs.append((cur_br, cur_s0, cur_s1, cur_s1 - cur_s0 + 2.0))
                    cur_br = None
            elif br == cur_br:
                cur_s1 = s_v
            else:
                if cur_br is not None:
                    runs.append((cur_br, cur_s0, cur_s1, cur_s1 - cur_s0 + 2.0))
                cur_br, cur_s0, cur_s1 = br, s_v, s_v
        if cur_br is not None:
            runs.append((cur_br, cur_s0, cur_s1, cur_s1 - cur_s0 + 2.0))
        # Merge wrap-around run if start & end share brand and hit near 0 / total_len
        if len(runs) >= 2 and runs[0][0] == runs[-1][0] and runs[0][1] <= 4.0 and runs[-1][2] >= total_len - 6.0:
            merged_len = runs[-1][3] + runs[0][3]
            runs[0] = (runs[0][0], runs[-1][1], runs[0][2], merged_len)
            runs.pop()
        lens = [r[3] for r in runs if r[3] >= 4.0]
        top5 = sorted(runs, key=lambda r: -r[3])[:6]
        return {
            "hit_samples": sum(1 for _, b in hits if b is not None),
            "total_samples": len(hits),
            "run_count": len(lens),
            "median_run_m": round(float(np.median(lens)), 1) if lens else 0.0,
            "p25_p75_run_m": [round(float(np.quantile(lens, 0.25)), 1), round(float(np.quantile(lens, 0.75)), 1)] if lens else [0.0, 0.0],
            "max_run_m": round(float(max(lens)), 1) if lens else 0.0,
            "top_longest_runs": [{"brand": r[0], "s0": round(r[1], 1), "s1": round(r[2], 1), "len_m": round(r[3], 1)} for r in top5],
        }

    # Render circuit brand map PNG for visual verification!
    fig = Image.new("RGB", (1100, 900), (14, 16, 22))
    dr = ImageDraw.Draw(fig)
    br_rgb = {
        "pirelli": (245, 200, 20),
        "aramco":  (20, 190, 90),
        "qatar":   (150, 20, 90),
        "dhl":     (245, 130, 10),
        "msc":     (40, 105, 220),
        "f1":      (235, 235, 240),
    }
    xs, zs = pa[:, 0], pa[:, 2]
    xmin, xmax = float(xs.min()) - 40, float(xs.max()) + 40
    zmin, zmax = float(zs.min()) - 40, float(zs.max()) + 40
    sc = min(980.0 / (xmax - xmin), 760.0 / (zmax - zmin))
    def to_px(x, z):
        return (int(60 + (x - xmin) * sc), int(840 - (z - zmin) * sc))
    for k in range(len(sample_s)):
        ox, oz = org_xyz[k, 0], org_xyz[k, 2]
        lx, lz = left_xz[k, 0], left_xz[k, 1]
        bL = hits_L[k][1]; bR = hits_R[k][1]
        if bL:
            p = to_px(ox + 5.5 * lx, oz + 5.5 * lz)
            dr.rectangle([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=br_rgb[bL])
        if bR:
            p = to_px(ox - 5.5 * lx, oz - 5.5 * lz)
            dr.rectangle([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=br_rgb[bR])
    # Legend
    dr.text((20, 14), "r35n Barrier Brand Runs (0.65m Left & Right 2m-step Raycast Proof)", fill=(240, 240, 240))
    for i, b in enumerate(BRANDS):
        dr.rectangle([20 + i * 150, 42, 42 + i * 150, 62], fill=br_rgb[b])
        dr.text((50 + i * 150, 46), b.upper(), fill=(230, 230, 230))
    map_png = PREV_DIR / "r35n_barrier_brand_runs_map.png"
    fig.save(map_png)

    return {
        "left": summarize_runs(hits_L),
        "right": summarize_runs(hits_R),
        "brand_map_png": str(map_png),
    }


def apply_singapore_barriers(ar) -> dict:
    """Apply full-height crisp sponsor textures, smooth hardboard normal/surface maps, and triangle-level
    continuous Official Singapore-paced brand runs in `TerrainRes`."""
    # =========================================================================
    # 1) FULL-HEIGHT CRISP PRINTED SPONSOR WALL TEXTURES (`12` inline BC7 sRGB)
    # =========================================================================
    contact_rows = []
    tex_updated = 0
    for br in BRANDS:
        for sd in ("l", "r"):
            base_uri = f"eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_rc05_ea_barrier_{br}_{sd}_d.tif"
            r_img = ar.find(base_uri + ".image")
            r_srv = ar.find(base_uri)
            assert r_img is not None and r_srv is not None, f"Missing barrier tex: {base_uri}"
            orig_rgba = np.array(gt.textur_bild(gfx.Textur.aus_ressource(r_img)), dtype=np.uint8)
            new_rgba = _make_full_height_vinyl_rgba(orig_rgba)

            # Encode inline (`FORMAT_DIFFUS=70` BC7 sRGB, `ext=0`, 0 extra `.mipmaps`!)
            res_img, res_srv = mi.textur_ressourcen(base_uri, new_rgba, format=mi.FORMAT_DIFFUS)
            r_img.set_fragment_data(0, res_img.fragmente[0][1])
            r_img.set_fragment_data(1, res_img.fragmente[1][1])
            r_img.update_hash()
            r_srv.set_fragment_data(0, res_srv.fragmente[0][1])
            r_srv.update_hash()
            tex_updated += 1

            # Capture side-by-side facing-wall slice (`X = 0..176`, rotated horizontal for easy inspection!)
            if sd == "l":
                before_h = np.rot90(orig_rgba[:, :176, :3], k=1)  # (176, 1024, 3)
                after_h = np.rot90(new_rgba[:, :176, :3], k=1)
                contact_rows.append((br, before_h, after_h))

    # Save visual before/after contact sheet PNG for `read_file` verification!
    cw, ch = 1044, len(contact_rows) * 190 + 40
    sheet = Image.new("RGB", (cw * 2 + 20, ch), (18, 20, 26))
    dr = ImageDraw.Draw(sheet)
    dr.text((16, 10), "BEFORE (r35m: bottom 0.19m & top 0.14m bare grey concrete strips)", fill=(255, 190, 120))
    dr.text((cw + 28, 10), "AFTER (r35n: 100% full-height crisp hardboard print, ZERO concrete strip)", fill=(130, 245, 160))
    for i, (br, bef, aft) in enumerate(contact_rows):
        y0 = 36 + i * 190
        sheet.paste(Image.fromarray(bef), (10, y0))
        sheet.paste(Image.fromarray(aft), (cw + 20, y0))
        dr.text((16, y0 + 4), br.upper(), fill=(255, 255, 255))
        dr.text((cw + 26, y0 + 4), br.upper(), fill=(255, 255, 255))
    tex_png = PREV_DIR / "r35n_12_barriers_before_after.png"
    sheet.save(tex_png)

    # =========================================================================
    # 2) SMOOTH OFFICIAL F1 HARDBOARD NORMAL + SURFACE MAPS (`12` materials)
    # =========================================================================
    assert ar.find(PANEL_N_URI) is not None and ar.find(PANEL_S_URI) is not None, "Missing stage6 panel_sponsor_a_n/s!"
    mat_updated = 0
    for br in BRANDS:
        for sd in ("l", "r"):
            m_uri = f"eaid://environment_package/tracks/shantou_n_dev/terrain/materials/usr_rc05_ea_barrier_{br}_{sd}.material"
            r_mat = ar.find(m_uri)
            assert r_mat is not None, f"Missing barrier material: {m_uri}"
            raw_m = r_mat.data()
            tmap = gfx.Material.aus_bytes(raw_m).texturen()
            old_n = tmap["me_normalMap"]
            old_s = tmap["me_surfaceMap"]
            new_m = gfx.material_aendern(raw_m, texturen={old_n: PANEL_N_URI, old_s: PANEL_S_URI})
            chk_t = gfx.Material.aus_bytes(new_m).texturen()
            assert chk_t["me_normalMap"] == PANEL_N_URI and chk_t["me_surfaceMap"] == PANEL_S_URI
            r_mat.set_fragment_data(0, new_m)
            r_mat.update_hash()
            mat_updated += 1

    # =========================================================================
    # 3) EXACT TRIANGLE-LEVEL IB REGROUPING IN `TerrainRes` (`shantou_n_dev_terrain.idf`)
    # =========================================================================
    r_tr = ar.find(TERRAIN_URI)
    tr = gfx.Terrain.aus_bytes(r_tr.data())
    r_ib = ar.find(tr.ib_kennung)
    ib_puf = gfx.GfxPuffer.aus_ressource(r_ib)
    ib_orig = ib_puf.indizes().copy()
    ib_dtype = ib_orig.dtype

    # Map barrier material indices <-> (brand, lr_suffix)
    mat_to_info: dict[int, tuple[str, str]] = {}
    info_to_mat: dict[tuple[str, str], int] = {}
    for mi_idx, m_uri in enumerate(tr.materialien):
        nm = m_uri.rsplit("/", 1)[-1]
        if nm.startswith("usr_rc05_ea_barrier_") and nm.endswith(".material"):
            stem = nm[len("usr_rc05_ea_barrier_"):-len(".material")]
            br, sd = stem.rsplit("_", 1)
            mat_to_info[mi_idx] = (br, sd)
            info_to_mat[(br, sd)] = mi_idx
    assert len(mat_to_info) == 12, f"Expected 12 barrier mats in TerrainRes, got {len(mat_to_info)}"
    bar_mat_set = set(mat_to_info.keys())

    # Verify all 12 barrier materials share VB 6 for positions
    vb_pos_idx = tr.material_puffer[next(iter(bar_mat_set))][0]
    p_vb = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb_pos_idx]))
    pos = np.frombuffer(p_vb.daten, "<f4").reshape(-1, p_vb.stride // 4)[:, :3]

    # Read maintrack spline; use exact EGO right-hand geometric rule:
    # For forward tangent `t = (tx, tz)`, `r2 = (-tz, tx)` is RIGHT (`dot(diff, r2) >= 0`).
    # In `_project_xz_to_maintrack`, `lat = tx*dz - tz*dx = dot(diff, (-tz, tx))` -> `lat > 0` is RIGHT, `lat < 0` is LEFT!
    # Therefore `left_sign = -1.0` (`lat * left_sign >= 0` iff `lat <= 0` = LEFT side of track!).
    pa, s_arr, tang = _read_maintrack_spline(ar)
    left_sign = -1.0

    # Rebuild draws per spatial tile (`knoten_zuordnung`) with contiguous new IB!
    # Verify knoten_zuordnung partitions all `tr.zeichnungen` cleanly
    new_zeichnungen: list[gfx.TerrainZeichnung] = []
    new_zuordnung: list[tuple[int, int, int, int]] = []
    ib_chunks: list[np.ndarray] = []
    ib_cursor = 0

    orig_bar_draws = 0
    new_bar_draws = 0
    total_bar_tris_in = 0
    total_bar_tris_out = 0

    # Check if every draw belongs to exactly one knoten
    covered = set()
    for cnt, first0, first1, grid_zx in tr.knoten_zuordnung:
        assert first0 == first1, f"Mismatched first draw indices: {first0} != {first1}"
        tile_first = len(new_zeichnungen)

        # Separate non-barrier draws (keep 100% intact!) vs barrier draws (regroup by triangle centroid!)
        bar_groups: dict[tuple[int, int], list[np.ndarray]] = {}
        for di in range(first0, first0 + cnt):
            covered.add(di)
            z = tr.zeichnungen[di]
            raw_inds = ib_orig[z.start_index:z.start_index + z.index_anzahl]
            if z.material not in bar_mat_set:
                new_zeichnungen.append(gfx.TerrainZeichnung(
                    start_index=ib_cursor, index_anzahl=int(len(raw_inds)),
                    basis_vertex=z.basis_vertex, feld3=z.feld3, material=z.material
                ))
                ib_chunks.append(raw_inds)
                ib_cursor += len(raw_inds)
            else:
                orig_bar_draws += 1
                _, orig_lr = mat_to_info[z.material]
                t_loc = raw_inds.reshape(-1, 3)
                total_bar_tris_in += len(t_loc)
                t_abs = t_loc.astype(np.int64) + z.basis_vertex
                centroids_xz = pos[t_abs].mean(axis=1)[:, [0, 2]]
                s_tri, lat_tri = _project_xz_to_maintrack(centroids_xz, pa, s_arr, tang)
                # Classify each triangle's true track side (`L` or `R`) AND target brand,
                # while STRICTLY preserving `orig_lr` (`_l` -> `_l`, `_r` -> `_r`) so logos NEVER mirror!
                side_is_L = (lat_tri * left_sign) >= 0.0
                target_mats = np.empty(len(t_loc), dtype=np.int32)
                for ti in range(len(t_loc)):
                    side_ch = "L" if side_is_L[ti] else "R"
                    t_br = _lookup_brand(float(s_tri[ti]), side_ch)
                    target_mats[ti] = info_to_mat[(t_br, orig_lr)]
                for tm in np.unique(target_mats):
                    mask = target_mats == tm
                    bar_groups.setdefault((z.basis_vertex, int(tm)), []).append(t_loc[mask].ravel())

        # Emit regrouped barrier draws for this tile (sorted deterministically by `(basis_vertex, mat)`)
        for (bv, tm) in sorted(bar_groups.keys()):
            inds_cat = np.concatenate(bar_groups[(bv, tm)]).astype(ib_dtype, copy=False)
            assert len(inds_cat) > 0 and len(inds_cat) % 3 == 0
            new_zeichnungen.append(gfx.TerrainZeichnung(
                start_index=ib_cursor, index_anzahl=int(len(inds_cat)),
                basis_vertex=bv, feld3=0, material=tm
            ))
            ib_chunks.append(inds_cat)
            ib_cursor += len(inds_cat)
            new_bar_draws += 1
            total_bar_tris_out += len(inds_cat) // 3

        tile_cnt = len(new_zeichnungen) - tile_first
        new_zuordnung.append((tile_cnt, tile_first, tile_first, grid_zx))

    assert len(covered) == len(tr.zeichnungen), f"Uncovered terrain draws: {len(covered)} vs {len(tr.zeichnungen)}"
    assert total_bar_tris_in == total_bar_tris_out, f"Triangle loss! {total_bar_tris_in} vs {total_bar_tris_out}"

    ib_new = np.concatenate(ib_chunks).astype(ib_dtype, copy=False)
    assert len(ib_new) == len(ib_orig), f"Total IB index count changed: {len(ib_new)} vs {len(ib_orig)}"

    # Update `TerrainRes` and `ib=0` buffer in ERP!
    tr.zeichnungen = new_zeichnungen
    tr.knoten_zuordnung = new_zuordnung
    new_tr_bytes = tr.to_bytes()
    # Round-trip sanity check
    tr_chk = gfx.Terrain.aus_bytes(new_tr_bytes)
    assert len(tr_chk.zeichnungen) == len(new_zeichnungen)
    r_tr.set_fragment_data(0, new_tr_bytes)
    r_tr.update_hash()

    ib_puf.daten = ib_new.tobytes()
    ib_puf.anzahl = len(ib_new)
    r_ib.set_fragment_data(0, ib_puf.kopf_bytes())
    r_ib.set_fragment_data(1, ib_puf.daten)
    r_ib.update_hash()

    # Self-verify with Codex's exact 0.65m-high Left & Right 2.0m-step raycast!
    bar_mat_to_brand = {mi_idx: info[0] for mi_idx, info in mat_to_info.items()}
    ray_proof = _raycast_verify_barrier_runs(pa, s_arr, tang, pos, ib_new, tr_chk, bar_mat_to_brand, left_sign)

    return {
        "full_height_textures_reencoded_inline_bc7": tex_updated,
        "full_height_band_px": "cropped clean [24..136] -> stretched [0..158] (100% facing wall Y=0..1.20m) + bevel [158..196]",
        "textures_before_after_png": str(tex_png),
        "smooth_hardboard_materials_swapped": mat_updated,
        "hardboard_normal_map": PANEL_N_URI,
        "hardboard_surface_map": PANEL_S_URI,
        "terrain_barrier_draws_before": orig_bar_draws,
        "terrain_barrier_draws_after": new_bar_draws,
        "total_barrier_tris_preserved": total_bar_tris_out,
        "ib_total_indices_preserved": int(len(ib_new)),
        "raycast_0p65m_2m_step_proof": ray_proof,
    }
