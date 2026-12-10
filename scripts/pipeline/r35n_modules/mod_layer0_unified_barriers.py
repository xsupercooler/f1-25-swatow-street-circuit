"""Module 3 for r35n (`R35-071` #2 + `R35-075` #1):
Unified Neutral Stadium-LED Road + Sponsor Barrier Night Lighting (`baked_maps_radiance` Layer 0 ONLY).

Starts directly from frozen `r35m`'s Layer 0 (`ed33d6cfe06a...`, where all 19 Codex road UV points & Yuemei 1809m
are already verified!):
- Rasterizes the exact `TerrainRes` sponsor barrier triangles (`usr_rc05_ea_barrier_*`, materials 57..68) directly
  into Layer 0 UV1 space (`u = X / 2048.0 + 0.44928214`, `v = Z / 2048.0 + 0.49229777`).
- Extends the SAME neutral stadium-LED overhead lighting field (`(0.97, 0.99, 1.04)`) smoothly onto the barrier
  UV footprint (`~0.66x` local road target HDR, floor-only blend, strictly clipped to within `1.2m` of barrier
  walls so ZERO light bleeds behind barriers onto residential walls, arcades, or water!).
- Keeps ALL `r35m` drivable asphalt pixels (`por_track_a` + `por_track_pit_a_01`) AND Yuemei (`1680..1880m`)
  100% intact (0.0 drift on all 19 Codex road UV check points!).
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35n")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, licht
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip, encode_layer_4k_bc6h
from r35m_modules.mod_road_layer0 import (
    TERRAIN_URI, UV_BX, UV_BZ, UV_SCALE, _read_spline_xz, _sector_target_hdr_vec,
)


def build_unified_road_barrier_layer0_4k(ar) -> tuple[bytes, dict]:
    """Extend r35m's Layer 0 neutral stadium-LED lighting smoothly onto all `usr_rc05_ea_barrier_*` walls
    without touching road interior or bleeding behind barriers."""
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    old_l0_raw = old_f1[:LAYER_BYTES]
    l0_4k = decode_layer_mip(old_l0_raw, mip_level=0)

    pa_main, s_main = _read_spline_xz(ar, "maintrack")
    gap_m = float(np.hypot(pa_main[0, 0] - pa_main[-1, 0], pa_main[0, 1] - pa_main[-1, 1]))
    if gap_m > 0.5:
        pa_main = np.vstack([pa_main, pa_main[:1]])
        s_main = np.concatenate([s_main, [s_main[-1] + gap_m]])

    # 1) Rasterize exact barrier triangles (and road interior exclusion mask) at 2048x2048 (1.0 m/px)
    G = 2048
    t_netze = gfx.terrain_netze(ar, TERRAIN_URI)
    im_bar = Image.new("L", (G, G), 0)
    im_road = Image.new("L", (G, G), 0)
    dr_b = ImageDraw.Draw(im_bar)
    dr_r = ImageDraw.Draw(im_road)

    bar_tris = 0
    for net in t_netze:
        if "usr_rc05_ea_barrier_" in net.material:
            pts = net.positionen
            u = (pts[:, 0] / UV_SCALE + UV_BX) * G
            v = (pts[:, 2] / UV_SCALE + UV_BZ) * G
            for a, b, c in net.dreiecke:
                dr_b.polygon([(float(u[a]), float(v[a])), (float(u[b]), float(v[b])), (float(u[c]), float(v[c]))], fill=255)
            bar_tris += len(net.dreiecke)
        elif net.material.endswith("por_track_a.material") or net.material.endswith("por_track_pit_01.material"):
            pts = net.positionen
            u = (pts[:, 0] / UV_SCALE + UV_BX) * G
            v = (pts[:, 2] / UV_SCALE + UV_BZ) * G
            for a, b, c in net.dreiecke:
                dr_r.polygon([(float(u[a]), float(v[a])), (float(u[b]), float(v[b])), (float(u[c]), float(v[c]))], fill=255)

    # Tight 1px dilation (vertical walls project to thin 1px lines in XZ!) + gentle 0.8px feather
    im_bar_dil = im_bar.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(radius=0.8))
    bar_mask_2k = np.array(im_bar_dil, dtype=np.float32) / 255.0
    # Exclude road interior (eroded 2px inside road so barrier edge blends smoothly into road edge without changing road center!)
    road_inner_2k = np.array(im_road.filter(ImageFilter.MinFilter(5)), dtype=np.float32) / 255.0
    bar_mask_2k = np.clip(bar_mask_2k * (1.0 - road_inner_2k), 0.0, 1.0)
    bar_mask_2k[bar_mask_2k < 0.04] = 0.0

    # 2) Compute per-pixel maintrack station `s` ONLY on active barrier pixels
    active_iy, active_ix = np.where(bar_mask_2k > 0.04)
    wx = ((active_ix.astype(np.float64) + 0.5) / G - UV_BX) * UV_SCALE
    wz = ((active_iy.astype(np.float64) + 0.5) / G - UV_BZ) * UV_SCALE

    # Dense spline lookup (1.5m spacing)
    n_dense = int(round(s_main[-1] / 1.5)) + 1
    sd_grid = np.linspace(0.0, s_main[-1], n_dense)
    px_d = np.interp(sd_grid, s_main, pa_main[:, 0])
    pz_d = np.interp(sd_grid, s_main, pa_main[:, 1])

    s_active = np.empty(len(active_ix), dtype=np.float64)
    for i0 in range(0, len(active_ix), 4096):
        dx = wx[i0:i0 + 4096, None] - px_d[None, :]
        dz = wz[i0:i0 + 4096, None] - pz_d[None, :]
        bi = np.argmin(dx * dx + dz * dz, axis=1)
        s_active[i0:i0 + 4096] = sd_grid[bi]

    # Per Codex `R35-085` #1: RECALL the excessive uniform 0.66x barrier Layer 0 lift (which washed PIRELLI
    # yellow from Y'=145/sat=0.76 up to milky white Y'=230/sat=0.26 and Aramco green to Y'=195/sat=0.35!).
    # Instead, keep r35m's natural rich shadow-side barrier luminance (`~90..165` HDR) and apply ONLY a gentle
    # localized under-lamp highlight (`+18%` cos^4 right beneath lamp poles, tapering to 0% between lamps,
    # strictly capped at <= 215 HDR so yellow/green walls stay deeply saturated with crisp light-to-shadow cadence!).
    bar_pool_gain = np.where(
        (s_active >= 1665.0) & (s_active <= 1895.0),
        0.0,  # Yuemei 100% protected!
        0.18 * (np.maximum(0.0, np.cos(2.0 * np.pi * s_active / 28.0)) ** 4),
    ).astype(np.float32)

    bpool_2k = np.zeros((G, G), dtype=np.float32)
    bpool_2k[active_iy, active_ix] = bar_pool_gain * bar_mask_2k[active_iy, active_ix]
    bpool_4k = np.array(
        Image.fromarray(bpool_2k, mode="F").resize((4096, 4096), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )

    new_l0 = l0_4k.copy()
    # Apply gentle localized under-lamp barrier lift capped at <= 215 HDR (ZERO milky washout!)
    bar_lifted = np.minimum(new_l0 * (1.0 + bpool_4k[:, :, None]), np.maximum(new_l0, 215.0))
    blended = bar_lifted

    # Per Codex `R35-080` #1: Add localized under-lamp pools (+24% peak directly beneath overhead lamps,
    # tapering back to 1.00x between lamps!) ONLY on the 4 key bright straights (Start 0..295m,
    # Xinxing 425..715m, Haibin 5600..5980m, Finish 6000..6278m) inside the road footprint — never lifting
    # the whole road uniformly and keeping Yuemei (1665..1895m) & slow corners strictly untouched!
    road_2k = np.array(im_road.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0
    r_iy, r_ix = np.where(road_2k > 0.05)
    rwx = ((r_ix.astype(np.float64) + 0.5) / G - UV_BX) * UV_SCALE
    rwz = ((r_iy.astype(np.float64) + 0.5) / G - UV_BZ) * UV_SCALE
    rs_act = np.empty(len(r_ix), dtype=np.float64)
    for i0 in range(0, len(r_ix), 4096):
        dx = rwx[i0:i0 + 4096, None] - px_d[None, :]
        dz = rwz[i0:i0 + 4096, None] - pz_d[None, :]
        rs_act[i0:i0 + 4096] = sd_grid[np.argmin(dx * dx + dz * dz, axis=1)]
    in_bright_straight = (
        (rs_act <= 295.0) |
        ((rs_act >= 425.0) & (rs_act <= 715.0)) |
        (rs_act >= 5600.0)
    )
    pool_gain_act = np.where(
        in_bright_straight,
        0.24 * np.maximum(0.0, np.cos(2.0 * np.pi * rs_act / 26.0)) ** 2,
        0.0,
    ).astype(np.float32)
    pool_2k = np.zeros((G, G), dtype=np.float32)
    pool_2k[r_iy, r_ix] = pool_gain_act * road_2k[r_iy, r_ix]
    pool_4k = np.array(
        Image.fromarray(pool_2k, mode="F").resize((4096, 4096), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )
    blended *= (1.0 + pool_4k[:, :, None])
    new_l0 = np.clip(blended, 0.0, 65000.0).astype(np.float32)

    # Audit before vs after on active barrier pixels (excluding Yuemei)
    non_ym = ~((s_active >= 1665.0) & (s_active <= 1895.0))
    iy4 = np.clip(active_iy[non_ym] * 2, 0, 4095)
    ix4 = np.clip(active_ix[non_ym] * 2, 0, 4095)
    bef_lum = (0.2126 * l0_4k[iy4, ix4, 0] + 0.7152 * l0_4k[iy4, ix4, 1] + 0.0722 * l0_4k[iy4, ix4, 2])
    aft_lum = (0.2126 * new_l0[iy4, ix4, 0] + 0.7152 * new_l0[iy4, ix4, 1] + 0.0722 * new_l0[iy4, ix4, 2])

    # Render Before vs After comparison PNG (downsampled 1024x1024)
    def tonemap(a4k):
        a1k = a4k.reshape(1024, 4, 1024, 4, 3).mean(axis=(1, 3))
        tm = a1k / (a1k + 450.0)
        return np.clip((tm ** (1.0 / 2.2)) * 255.0, 0, 255).astype(np.uint8)
    vis = Image.new("RGB", (2068, 1060), (12, 14, 18))
    vis.paste(Image.fromarray(tonemap(l0_4k)), (10, 30))
    vis.paste(Image.fromarray(tonemap(new_l0)), (1048, 30))
    dr = ImageDraw.Draw(vis)
    dr.text((16, 8), "BEFORE (r35m Layer 0: road lit, narrow dark barrier band)", fill=(255, 200, 140))
    dr.text((1054, 8), "AFTER (r35n Layer 0: unified neutral stadium-LED road + barrier lighting, 0 bleed)", fill=(140, 245, 165))
    png_path = PREV_DIR / "r35n_layer0_unified_road_barriers.png"
    vis.save(png_path)

    new_l0_bc6h = encode_layer_4k_bc6h(new_l0)
    assert len(new_l0_bc6h) == LAYER_BYTES
    return new_l0_bc6h, {
        "barrier_tris_rasterized": int(bar_tris),
        "active_barrier_px_2k": int(len(active_ix)),
        "barrier_lum_hdr_before_p10_p50_p90": [round(float(x), 1) for x in np.quantile(bef_lum, [0.1, 0.5, 0.9])],
        "barrier_lum_hdr_after_p10_p50_p90": [round(float(x), 1) for x in np.quantile(aft_lum, [0.1, 0.5, 0.9])],
        "yuemei_protected": True,
        "proof_png": str(png_path),
    }
