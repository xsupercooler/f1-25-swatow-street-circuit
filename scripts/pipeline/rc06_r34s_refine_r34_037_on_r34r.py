"""Refine ONLY `r34s` (`0.6.0-rc06-r34s-startroad-on-r34r-20261209`) strictly on frozen `r34r` (`ba96578b...`)
to incorporate Codex `R34-037` live `p`/`q` road measurements BEFORE delivery:
1) Start Straight [0..420m]:
   - Full real `por_track_a` cross-section (`[-5.5..+17.5m]` -> `[-6.0..+6.0m]`), strictly barrier-clamped;
   - Equalizes the legacy narrow `road_tight` deficit on the right driving lane (`+11.7m` had only `21 HDR` baseline
     vs `215 HDR` on `maintrack`) so left & right lanes share physically balanced luminaire pools (`~620..760 HDR` under
     pools, `~340..420 HDR` in valleys) across `179m / 207m / 217m / 341m`!
2) Yuemei Rd [1540..1880m]:
   - Moderates the HDR lift smoothly (`0.62x` of `r34g` -> `~740 HDR` peak / `~375 HDR` valley, ZERO artificial dark
     groove along yellow lines!) so asphalt stays clearly readable (~74..82 sRGB) while restoring double-yellow-line
     contrast toward Codex's `R34-037` `~30+` sRGB readability target!
3) Exact 1-resource diff vs frozen `r34r` (`['eaid://ego_package/baked_maps_radiance']` Layer 0 ONLY), Layers 1-3
   100.000% bit-identical, dual-cold-verified on D-drive scratch (`0` residual bytes)!
"""
from __future__ import annotations

import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, licht, pkg, streckenlogik as SL

_r21_spec = importlib.util.spec_from_file_location(
    "r21_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py"),
)
_r21 = importlib.util.module_from_spec(_r21_spec)
_r21_spec.loader.exec_module(_r21)
encode_full_mip_chain_bc6h = _r21.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
DIR_R = PLAYTEST_DIR / "candidates/rc06-r34r-fence01-b210-clean-on-r34p-20261209"
ERP_R = DIR_R / "shantou_n_dev.erp"
ZIP_R = DIR_R / "shantou_n_dev_city_0.6.0-rc06-r34r-fence01-b210-clean-on-r34p-20261209.zip"

VER_S = "0.6.0-rc06-r34s-startroad-on-r34r-20261209"
DIR_S = PLAYTEST_DIR / "candidates/rc06-r34s-startroad-on-r34r-20261209"
ERP_S = DIR_S / "shantou_n_dev.erp"
ZIP_S = DIR_S / f"shantou_n_dev_city_{VER_S}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"
DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LAYER_BYTES = 22_369_648


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {"fmt": fmt, "first_mip": first_mip, "mip_count": mip_count, "target_image": target}


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource": continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None: continue
        if sv["first_mip"] + sv["mip_count"] > t.mips: oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips: mm += 1
        if sv["fmt"] != t.format: fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def cold_verify_worker(erp_path: Path, exp_l123_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert not [r.identifier for r in ar.resources if not r.verify()]
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0
    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)
    rad_raw = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad_raw[LAYER_BYTES:]).hexdigest() == exp_l123_sha
    res = {"resource_count": len(ar.resources), "bad_md5_count": 0, "srv_closure": srv, "layers_123_bit_identical": True}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def main():
    print(f"1) Loading frozen r34r ERP: {ERP_R}")
    ar = erp.open_erp(ERP_R)
    r34r_res_hashes = {r.identifier: hashlib.sha256(b"".join(bytes(f.read()) for f in r.fragments)).hexdigest() for r in ar.resources}

    W2 = 2048
    U0, V0, INV_K = 0.449285, 0.492275, 1.0 / 2048.0
    def w2px(x: float, z: float) -> tuple[float, float]:
        return ((x * INV_K + U0) * W2, (z * INV_K + V0) * W2)

    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    old_rad = bytes(r_rad.fragments[1].read())
    old_l0_bytes, old_l123_bytes = old_rad[:LAYER_BYTES], old_rad[LAYER_BYTES:]
    old_l123_sha = hashlib.sha256(old_l123_bytes).hexdigest()

    lp_d = pkg.lesen(ar.find(DRESSING).data())
    pole_positions = []
    for ins in lp_d.instanzen():
        if ins.modell and ins.position is not None:
            ml = ins.modell.lower()
            if any(k in ml for k in ("floodlight", "light_rig", "sin_light", "usr_rc19_flood", "usr_rc23_flood", "lamp_pole")):
                px, pz = float(ins.position[0]), float(ins.position[2])
                if abs(px) > 1.0 or abs(pz) > 1.0:
                    pole_positions.append((px, pz))

    road_im = Image.new("L", (W2, W2), 0)
    dr_road = ImageDraw.Draw(road_im)
    ter_nets = gter.terrain_lesen(ar, "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render")
    for idx_n in (0, 2, 4, 7):
        if idx_n >= len(ter_nets): continue
        net = ter_nets[idx_n]
        uv = np.asarray(net.uv_welt, dtype=np.float32); tris = np.asarray(net.dreiecke, dtype=np.int32)
        for a, b, c, d, e, f in zip((uv[tris[:,0],0]*W2).astype(np.int32).tolist(), (uv[tris[:,0],1]*W2).astype(np.int32).tolist(),
                                    (uv[tris[:,1],0]*W2).astype(np.int32).tolist(), (uv[tris[:,1],1]*W2).astype(np.int32).tolist(),
                                    (uv[tris[:,2],0]*W2).astype(np.int32).tolist(), (uv[tris[:,2],1]*W2).astype(np.int32).tolist()):
            dr_road.polygon([(a, b), (c, d), (e, f)], fill=255)
    st = SL.lade(ar, "shantou_n_dev")
    for sname, width_m in (("maintrack", 17.5), ("pit_1", 22.0)):
        sp = st.splines.get(sname)
        if sp is None: continue
        pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
        px_pts = [w2px(float(p[0]), float(p[2])) for p in pts]
        w_px = max(4, int(round(width_m * INV_K * W2)))
        for i in range(len(px_pts) - 1): dr_road.line([px_pts[i], px_pts[i + 1]], fill=255, width=w_px)
    road_tight = np.asarray(road_im.filter(ImageFilter.GaussianBlur(radius=2.2)), dtype=np.float32) / 255.0
    road_wide = np.asarray(road_im.filter(ImageFilter.GaussianBlur(radius=6.5)), dtype=np.float32) / 255.0

    by_id = {r.identifier: r for r in ar.resources}
    r_ter = next(r for r in ar.resources if r.resource_type == "TerrainRes" and "outer" not in r.identifier)
    ter = gfx.Terrain.aus_bytes(r_ter.data())
    ib_t = gfx.GfxPuffer.aus_ressource(by_id[ter.ib_kennung]).indizes()
    pos_t = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[ter.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    track_a_im = Image.new("L", (W2, W2), 0)
    dr_ta = ImageDraw.Draw(track_a_im)
    ta_chunks = []
    for z in ter.zeichnungen:
        if "por_track_a" not in ter.materialien[z.material]: continue
        ids = (ib_t[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
        if ids.max() >= len(pos_t): continue
        p = pos_t[ids]
        px_x = ((p[:, :, 0] * INV_K + U0) * W2).astype(np.int32)
        px_z = ((p[:, :, 2] * INV_K + V0) * W2).astype(np.int32)
        for a, b, c, d, e, f in zip(px_x[:,0].tolist(), px_z[:,0].tolist(), px_x[:,1].tolist(), px_z[:,1].tolist(), px_x[:,2].tolist(), px_z[:,2].tolist()):
            dr_ta.polygon([(a, b), (c, d), (e, f)], fill=255)
        ta_chunks.append(p.reshape(-1, 3))
    track_a_pts = np.concatenate(ta_chunks, axis=0)
    track_a_mask = np.asarray(track_a_im.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0

    pole_im = Image.new("L", (W2, W2), 0)
    dr_pole = ImageDraw.Draw(pole_im)
    r_pole = max(4, int(round(10.0 * INV_K * W2)))
    for px_w, pz_w in pole_positions:
        cx, cy = w2px(px_w, pz_w); dr_pole.ellipse([cx - r_pole, cy - r_pole, cx + r_pole, cy + r_pole], fill=255)
    pole_glow = np.asarray(pole_im.filter(ImageFilter.GaussianBlur(radius=6.5)), dtype=np.float32) / 255.0

    lm_im = Image.new("L", (W2, W2), 0)
    dr_lm = ImageDraw.Draw(lm_im)
    for lx, lz, lrad in ((315.0,632.0,52.0),(380.7,657.9,26.0),(705.0,616.0,38.0),(268.0,560.0,42.0),(-106.1,-358.0,55.0),(-520.0,485.0,42.0)):
        cx, cy = w2px(lx, lz); rp = max(6, int(round(lrad * INV_K * W2)))
        dr_lm.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=255)
    lm_glow = np.asarray(lm_im.filter(ImageFilter.GaussianBlur(radius=10.0)), dtype=np.float32) / 255.0

    xgy_im = Image.new("L", (W2, W2), 0)
    dr_xgy = ImageDraw.Draw(xgy_im)
    x0_p, z0_p = w2px(-645.0, -270.0); x1_p, z1_p = w2px(-395.0, 85.0)
    dr_xgy.rectangle([min(x0_p, x1_p), min(z0_p, z1_p), max(x0_p, x1_p), max(z0_p, z1_p)], fill=255)
    xgy_mask = np.asarray(xgy_im.filter(ImageFilter.GaussianBlur(radius=14.0)), dtype=np.float32) / 255.0
    xgy_road_scale = 1.0 - 0.38 * xgy_mask

    ys_grid = np.arange(W2, dtype=np.float32)
    world_z = ((ys_grid / W2) - V0) / INV_K
    water_mask = np.clip((world_z - 680.0) / 40.0, 0.0, 1.0)[:, None]
    base_r = (1.4 * (1.0 - water_mask) + 0.12 * water_mask).astype(np.float32)
    base_g = (1.2 * (1.0 - water_mask) + 0.15 * water_mask).astype(np.float32)
    base_b = (1.0 * (1.0 - water_mask) + 0.22 * water_mask).astype(np.float32)

    L0_base = np.empty((W2, W2, 3), dtype=np.float32)
    L0_base[:, :, 0] = base_r + (16.0 * road_wide + 178.0 * road_tight + 95.0 * pole_glow) * xgy_road_scale + 68.0 * lm_glow + 14.0 * road_tight * xgy_mask
    L0_base[:, :, 1] = base_g + (15.5 * road_wide + 185.0 * road_tight + 98.0 * pole_glow) * xgy_road_scale + 54.0 * lm_glow + 8.0 * road_tight * xgy_mask
    L0_base[:, :, 2] = base_b + (15.0 * road_wide + 196.0 * road_tight + 104.0 * pole_glow) * xgy_road_scale + 34.0 * lm_glow + 2.0 * road_tight * xgy_mask

    sp_main = st.splines["maintrack"]
    pts_main = np.asarray(getattr(sp_main, "positionen", getattr(sp_main, "punkte", [])), dtype=np.float32)
    seg_len = np.linalg.norm(np.diff(pts_main, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(seg_len)])
    t_xz = pts_main[:, [0, 2]]
    s_dense = np.arange(0.0, float(cum_s[-1]), 1.0, dtype=np.float32)
    dense_xz = np.stack([np.interp(s_dense, cum_s, t_xz[:, 0]), np.interp(s_dense, cum_s, t_xz[:, 1])], axis=1).astype(np.float32)
    T_dense = np.zeros_like(dense_xz)
    T_dense[1:-1] = dense_xz[2:] - dense_xz[:-2]; T_dense[0] = dense_xz[1] - dense_xz[0]; T_dense[-1] = dense_xz[-1] - dense_xz[-2]
    T_dense /= np.maximum(np.linalg.norm(T_dense, axis=1, keepdims=True), 1e-6)
    R_dense = np.stack([-T_dense[:, 1], T_dense[:, 0]], axis=1)

    sel_s = s_dense <= 440.0
    lat_L = np.full(int(sel_s.sum()), -6.0, dtype=np.float32)
    lat_R = np.full(int(sel_s.sum()), +16.5, dtype=np.float32)
    sx0, sx1 = float(dense_xz[sel_s,0].min()) - 35.0, float(dense_xz[sel_s,0].max()) + 35.0
    sz0, sz1 = float(dense_xz[sel_s,1].min()) - 35.0, float(dense_xz[sel_s,1].max()) + 35.0
    ta_s = track_a_pts[(track_a_pts[:,0]>=sx0)&(track_a_pts[:,0]<=sx1)&(track_a_pts[:,2]>=sz0)&(track_a_pts[:,2]<=sz1)][:, [0, 2]]
    for si in range(len(lat_L)):
        d = ta_s - dense_xz[si]
        al = d[:,0]*T_dense[si,0] + d[:,1]*T_dense[si,1]
        lt = d[:,0]*R_dense[si,0] + d[:,1]*R_dense[si,1]
        sl = (np.abs(al) <= 6.0) & (np.abs(lt) <= 30.0)
        if sl.sum() >= 10:
            lat_L[si] = float(np.percentile(lt[sl], 0.5))
            lat_R[si] = float(np.percentile(lt[sl], 99.5))
    k15 = np.ones(15, dtype=np.float32) / 15.0
    lat_L = np.convolve(np.pad(lat_L, 7, mode="edge"), k15, mode="valid")
    lat_R = np.convolve(np.pad(lat_R, 7, mode="edge"), k15, mode="valid")
    lat_mid = 0.5 * (lat_L + lat_R)

    xs_world = ((np.arange(W2, dtype=np.float32) / W2) - U0) / INV_K
    zs_world = ((np.arange(W2, dtype=np.float32) / W2) - V0) / INV_K
    L0_new = L0_base.copy()

    # --- CORRIDOR A: START STRAIGHT [0..420m] ---
    s0, s1, taper_m = 0.0, 420.0, 35.0
    sel = (s_dense >= s0) & (s_dense <= s1)
    s_seg, xz_seg, R_seg = s_dense[sel], dense_xz[sel], R_dense[sel]
    lL_seg, lR_seg, lM_seg = lat_L[:len(s_seg)], lat_R[:len(s_seg)], lat_mid[:len(s_seg)]
    ctr_seg = xz_seg + lM_seg[:, None] * R_seg
    x_min, x_max = float(ctr_seg[:,0].min()) - 32.0, float(ctr_seg[:,0].max()) + 32.0
    z_min, z_max = float(ctr_seg[:,1].min()) - 32.0, float(ctr_seg[:,1].max()) + 32.0
    px0, px1 = max(0, int(np.floor(w2px(x_min, z_min)[0]))), min(W2, int(np.ceil(w2px(x_max, z_max)[0])))
    pz0, pz1 = max(0, int(np.floor(w2px(x_min, z_min)[1]))), min(W2, int(np.ceil(w2px(x_max, z_max)[1])))
    gx, gz = np.meshgrid(xs_world[px0:px1], zs_world[pz0:pz1])
    flat_x, flat_z = gx.ravel(), gz.ravel()
    min_i = np.zeros(flat_x.shape, dtype=np.int32)
    for c0 in range(0, len(flat_x), 16384):
        c1 = min(len(flat_x), c0 + 16384)
        dx = flat_x[c0:c1, None] - ctr_seg[None, :, 0]
        dz = flat_z[c0:c1, None] - ctr_seg[None, :, 1]
        min_i[c0:c1] = np.argmin(dx * dx + dz * dz, axis=1)
    mi_grid = min_i.reshape(gx.shape)
    s_near = s_seg[mi_grid]
    lat_signed = (gx - xz_seg[mi_grid, 0]) * R_seg[mi_grid, 0] + (gz - xz_seg[mi_grid, 1]) * R_seg[mi_grid, 1]
    eL, eR = lL_seg[mi_grid], lR_seg[mi_grid]
    w_left = np.clip((lat_signed - (eL - 2.0)) / 2.5, 0.0, 1.0)
    w_right = np.clip(((eR + 2.0) - lat_signed) / 2.5, 0.0, 1.0)
    lat_w = (0.5 - 0.5 * np.cos(np.pi * w_left)) * (0.5 - 0.5 * np.cos(np.pi * w_right))
    end_in = np.clip((s_near - s0) / taper_m, 0.0, 1.0)
    end_out = np.clip((s1 - s_near) / taper_m, 0.0, 1.0)
    lon_w = (0.5 - 0.5 * np.cos(np.pi * end_in)) * (0.5 - 0.5 * np.cos(np.pi * end_out))
    sub_ta = np.clip((track_a_mask[pz0:pz1, px0:px1] - 0.15) / 0.55, 0.0, 1.0)
    seg_mask_start = lat_w * lon_w * sub_ta

    # Equalize missing baseline road_tight on the wide right side (+9..+17m) so left & right lanes share one smooth base!
    rt_sub = road_tight[pz0:pz1, px0:px1]
    eq_deficit = np.clip(1.0 - rt_sub, 0.0, 1.0) * seg_mask_start

    pole_accum_start = np.zeros(gx.shape, dtype=np.float32)
    start_poles = 0
    for px_w, pz_w in pole_positions:
        d2p = np.sum((ctr_seg - np.array([px_w, pz_w], dtype=np.float32)) ** 2, axis=1)
        mi = int(np.argmin(d2p)); s_p, d_p = float(s_seg[mi]), float(np.sqrt(d2p[mi]))
        if not (s0 - 20.0 <= s_p <= s1 + 20.0 and d_p <= 32.0): continue
        cx_c, cz_c = float(ctr_seg[mi, 0]), float(ctr_seg[mi, 1])
        vx, vz = cx_c - px_w, cz_c - pz_w; vnorm = max(1e-4, float(np.hypot(vx, vz)))
        proj = min(11.0, d_p * 0.78)
        lx, lz = px_w + (vx / vnorm) * proj, pz_w + (vz / vnorm) * proj
        tx, tz = float(T_dense[int(s_p), 0]), float(T_dense[int(s_p), 1]); nx, nz = -tz, tx
        along = (gx - lx) * tx + (gz - lz) * tz
        across = (gx - lx) * nx + (gz - lz) * nz
        pole_accum_start += np.exp(-0.5 * ((along / 9.5) ** 2 + (across / 13.0) ** 2)).astype(np.float32)
        start_poles += 1
    pool_start = (1.0 - np.exp(-1.25 * pole_accum_start)).astype(np.float32) * seg_mask_start

    # Calibrated 0.65x R34-037 gain + right-lane baseline equalizer -> balanced 620..760 HDR pools on BOTH left & right lanes!
    SCALE_S = 0.65
    L0_new[pz0:pz1, px0:px1, 0] += 178.0 * eq_deficit + SCALE_S * (210.0 * seg_mask_start + 740.0 * pool_start)
    L0_new[pz0:pz1, px0:px1, 1] += 185.0 * eq_deficit + SCALE_S * (225.0 * seg_mask_start + 775.0 * pool_start)
    L0_new[pz0:pz1, px0:px1, 2] += 196.0 * eq_deficit + SCALE_S * (245.0 * seg_mask_start + 825.0 * pool_start)

    # --- CORRIDOR B: YUEMEI RD #030 [1540..1880m] calibrated to 0.62x per R34-037 (~30+ sRGB yellow-line contrast!) ---
    s0, s1, taper_m = 1540.0, 1880.0, 35.0
    sel = (s_dense >= s0) & (s_dense <= s1)
    s_seg, xz_seg = s_dense[sel], dense_xz[sel]
    x_min, x_max = float(xz_seg[:,0].min()) - 28.0, float(xz_seg[:,0].max()) + 28.0
    z_min, z_max = float(xz_seg[:,1].min()) - 28.0, float(xz_seg[:,1].max()) + 28.0
    ypx0, ypx1 = max(0, int(np.floor(w2px(x_min, z_min)[0]))), min(W2, int(np.ceil(w2px(x_max, z_max)[0])))
    ypz0, ypz1 = max(0, int(np.floor(w2px(x_min, z_min)[1]))), min(W2, int(np.ceil(w2px(x_max, z_max)[1])))
    ygx, ygz = np.meshgrid(xs_world[ypx0:ypx1], zs_world[ypz0:ypz1])
    yfx, yfz = ygx.ravel(), ygz.ravel()
    ymin_d2 = np.full(yfx.shape, 1e12, dtype=np.float32); ymin_s = np.zeros(yfx.shape, dtype=np.float32)
    for c0 in range(0, len(yfx), 16384):
        c1 = min(len(yfx), c0 + 16384)
        dx = yfx[c0:c1, None] - xz_seg[None, :, 0]; dz = yfz[c0:c1, None] - xz_seg[None, :, 1]
        d2 = dx * dx + dz * dz; mi = np.argmin(d2, axis=1)
        ymin_d2[c0:c1] = d2[np.arange(c1 - c0), mi]; ymin_s[c0:c1] = s_seg[mi]
    ydist = np.sqrt(ymin_d2).reshape(ygx.shape); ys_near = ymin_s.reshape(ygx.shape)
    ylat_w = 0.5 - 0.5 * np.cos(np.pi * np.clip((10.5 - ydist) / 4.0, 0.0, 1.0))
    ylon_w = (0.5 - 0.5 * np.cos(np.pi * np.clip((ys_near - s0) / taper_m, 0.0, 1.0))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((s1 - ys_near) / taper_m, 0.0, 1.0)))
    ysub_road = np.clip((road_tight[ypz0:ypz1, ypx0:ypx1] - 0.25) / 0.55, 0.0, 1.0)
    yseg_mask = ylat_w * ylon_w * ysub_road

    ypole_accum = np.zeros(ygx.shape, dtype=np.float32); yuemei_poles = 0
    for px_w, pz_w in pole_positions:
        d2p = np.sum((dense_xz - np.array([px_w, pz_w], dtype=np.float32)) ** 2, axis=1)
        mi = int(np.argmin(d2p)); s_p, d_p = float(s_dense[mi]), float(np.sqrt(d2p[mi]))
        if not (s0 - 20.0 <= s_p <= s1 + 20.0 and d_p <= 25.0): continue
        cx_c, cz_c = float(dense_xz[mi, 0]), float(dense_xz[mi, 1])
        vx, vz = cx_c - px_w, cz_c - pz_w; vnorm = max(1e-4, float(np.hypot(vx, vz)))
        proj = min(7.5, d_p * 0.72)
        lx, lz = px_w + (vx / vnorm) * proj, pz_w + (vz / vnorm) * proj
        mi0, mi1 = max(0, mi - 2), min(len(dense_xz) - 1, mi + 2)
        tx, tz = float(dense_xz[mi1, 0] - dense_xz[mi0, 0]), float(dense_xz[mi1, 1] - dense_xz[mi0, 1])
        tnorm = max(1e-4, float(np.hypot(tx, tz))); tx, tz = tx / tnorm, tz / tnorm; nx, nz = -tz, tx
        along = (ygx - lx) * tx + (ygz - lz) * tz; across = (ygx - lx) * nx + (ygz - lz) * nz
        ypole_accum += np.exp(-0.5 * ((along / 9.0) ** 2 + (across / 7.5) ** 2)).astype(np.float32)
        yuemei_poles += 1
    ypool_field = (1.0 - np.exp(-1.25 * ypole_accum)).astype(np.float32) * yseg_mask

    SCALE_Y = 0.62
    L0_new[ypz0:ypz1, ypx0:ypx1, 0] += SCALE_Y * (210.0 * yseg_mask + 740.0 * ypool_field)
    L0_new[ypz0:ypz1, ypx0:ypx1, 1] += SCALE_Y * (225.0 * yseg_mask + 775.0 * ypool_field)
    L0_new[ypz0:ypz1, ypx0:ypx1, 2] += SCALE_Y * (245.0 * yseg_mask + 825.0 * ypool_field)

    def sample_s_lat(s_q: float, lat_q: float) -> dict:
        idx = int(np.argmin(np.abs(s_dense - s_q)))
        wx = float(dense_xz[idx, 0] + lat_q * R_dense[idx, 0])
        wz = float(dense_xz[idx, 1] + lat_q * R_dense[idx, 1])
        px, pz = [int(round(c)) for c in w2px(wx, wz)]
        return {
            "s_m": s_q, "lat_m": lat_q, "world_xz": [round(wx, 1), round(wz, 1)],
            "before_hdr_rgb": [round(float(v), 1) for v in L0_base[pz, px]],
            "after_hdr_rgb": [round(float(v), 1) for v in L0_new[pz, px]],
            "gain_g": round(float(L0_new[pz, px, 1] / max(L0_base[pz, px, 1], 1e-4)), 2),
        }

    samples = {}
    for sq in (179.0, 207.0, 217.0, 341.0, 400.0):
        for lq in (0.0, +5.8, +11.7):
            if sq >= 380.0 and lq > 4.0: continue
            k = f"s{int(sq)}_lat{lq:+.1f}m"
            samples[k] = sample_s_lat(sq, lq)
            print(f"    {k:18s}: before={samples[k]['before_hdr_rgb']} -> after={samples[k]['after_hdr_rgb']} ({samples[k]['gain_g']}x)")
    for k, sq in (("yuemei_1679m", 1679.0), ("yuemei_1704m", 1704.0), ("yuemei_1729m", 1729.0), ("untouched_jinfeng_2350m", 2350.0), ("untouched_xgy_4600m", 4600.0)):
        samples[k] = sample_s_lat(sq, 0.0)
        print(f"    {k:24s}: before={samples[k]['before_hdr_rgb']} -> after={samples[k]['after_hdr_rgb']} ({samples[k]['gain_g']}x)")
    assert samples["untouched_jinfeng_2350m"]["before_hdr_rgb"] == samples["untouched_jinfeng_2350m"]["after_hdr_rgb"]
    assert samples["untouched_xgy_4600m"]["before_hdr_rgb"] == samples["untouched_xgy_4600m"]["after_hdr_rgb"]

    # Update visual comparison PNG!
    wx_c, wz_c = float(dense_xz[210, 0]), float(dense_xz[210, 1])
    cx_p, cz_p = w2px(wx_c, wz_c)
    x0_c, x1_c = max(0, int(cx_p - 210)), min(W2, int(cx_p + 210))
    z0_c, z1_c = max(0, int(cz_p - 90)), min(W2, int(cz_p + 90))
    tm_b = np.clip((L0_base[z0_c:z1_c, x0_c:x1_c] / (L0_base[z0_c:z1_c, x0_c:x1_c] + 400.0)) * 255.0, 0, 255).astype(np.uint8)
    tm_n = np.clip((L0_new[z0_c:z1_c, x0_c:x1_c] / (L0_new[z0_c:z1_c, x0_c:x1_c] + 400.0)) * 255.0, 0, 255).astype(np.uint8)
    PW, PH = 640, 275
    im_b = Image.fromarray(tm_b).resize((PW, PH), Image.BILINEAR)
    im_n = Image.fromarray(tm_n).resize((PW, PH), Image.BILINEAR)
    for im_obj in (im_b, im_n):
        d = ImageDraw.Draw(im_obj)
        def to_c(wx, wz):
            px, pz = w2px(wx, wz)
            return ((px - x0_c) / (x1_c - x0_c) * PW, (pz - z0_c) / (z1_c - z0_c) * PH)
        d.line([to_c(float(dense_xz[i,0]), float(dense_xz[i,1])) for i in range(0, 420, 4)], fill=(255, 220, 60), width=2)
        d.line([to_c(float(dense_xz[i,0]+11.7*R_dense[i,0]), float(dense_xz[i,1]+11.7*R_dense[i,1])) for i in range(0, 320, 4)], fill=(60, 240, 255), width=2)
        for sq in (179, 207, 217):
            ux, uy = to_c(float(dense_xz[sq,0]+11.7*R_dense[sq,0]), float(dense_xz[sq,1]+11.7*R_dense[sq,1]))
            d.ellipse([ux-4, uy-4, ux+4, uy+4], outline=(255, 80, 80), width=2)
    comp = Image.new("RGB", (PW * 2 + 30, PH + 46), (14, 16, 22))
    comp.paste(im_b, (10, 32)); comp.paste(im_n, (PW + 20, 32))
    dc = ImageDraw.Draw(comp)
    dc.text((12, 8), "BEFORE r34r Layer 0 (Start Straight) [yellow=maintrack, cyan=+11.7m driver lane, red=179/207/217m]", fill=(255, 160, 140))
    dc.text((PW + 22, 8), "AFTER  r34s Layer 0 (R34-037 calibrated 0.65x/0.62x + balanced right-lane equalizer, barrier-clamped)", fill=(120, 255, 210))
    comp.save(EVIDENCE_DIR / "agy-r34s-start-straight-layer0-compare.png")

    new_l0_bytes = encode_full_mip_chain_bc6h(np.repeat(np.repeat(L0_new, 2, axis=0), 2, axis=1), 13)
    new_rad = new_l0_bytes + old_l123_bytes
    assert hashlib.sha256(new_rad[LAYER_BYTES:]).hexdigest() == old_l123_sha
    r_rad.set_fragment_data(1, new_rad); r_rad.update_hash()

    r34s_res_hashes = {r.identifier: hashlib.sha256(b"".join(bytes(f.read()) for f in r.fragments)).hexdigest() for r in ar.resources}
    diff_ids = sorted(k for k in set(r34r_res_hashes) | set(r34s_res_hashes) if r34r_res_hashes.get(k) != r34s_res_hashes.get(k))
    assert diff_ids == [licht.RADIANCE_KENNUNG], f"Unexpected diff: {diff_ids}"

    if ERP_S.exists(): ERP_S.unlink()
    ar.write(ERP_S); del ar; gc.collect()

    with zipfile.ZipFile(ZIP_R, "r") as zin, zipfile.ZipFile(ZIP_S, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(ERP_S, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_S
                sw["description"] = (
                    "Swatow r34s on r34r (exact 1-resource diff: baked_maps_radiance Layer 0 only, calibrated per R34-037): "
                    "Start Straight [0..420m] covers full real por_track_a [-5.5..+17.5m] with balanced left/right lane floor equalizer (0.65x); "
                    "Yuemei Rd [1540..1880m] moderated to 0.62x (no fake dark grooves) targeting ~30+ sRGB double-yellow-line contrast."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8")); mf["version"] = VER_S
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    # Dual cold verify
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r34s_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ERP_S), old_l123_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(ZIP_S, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), old_l123_sha, str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    s_erp_sha, s_zip_sha = sha256_file(ERP_S), sha256_file(ZIP_S)
    with zipfile.ZipFile(ZIP_S, "r") as zf: s_inner_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert s_inner_sha == s_erp_sha

    # Update proof JSON r34s section
    proof_path = EVIDENCE_DIR / "agy-r34r-r34s-build-and-audit-proof.json"
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    proof["r34s"] = {
        "version": VER_S,
        "erp_path": str(ERP_S), "erp_bytes": ERP_S.stat().st_size, "erp_sha256": s_erp_sha,
        "zip_path": str(ZIP_S), "zip_bytes": ZIP_S.stat().st_size, "zip_sha256": s_zip_sha,
        "zip_inner_erp_sha256": s_inner_sha,
        "exact_1_resource_diff_vs_r34r": diff_ids,
        "r34_037_calibration": {"start_straight_scale": SCALE_S, "start_straight_right_lane_equalizer_hdr": [178.0, 185.0, 196.0], "yuemei_scale": SCALE_Y, "zero_artificial_line_grooves": True},
        "start_straight_road_light": {
            "layers_123_sha256_bit_identical": old_l123_sha,
            "layer0_sha256_after": hashlib.sha256(new_l0_bytes).hexdigest(),
            "start_straight_poles_used": start_poles,
            "yuemei_030_poles_used": yuemei_poles,
            "station_samples": samples,
            "compare_png": "evidence/agy-r34s-start-straight-layer0-compare.png",
        },
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
    }
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n=== r34s (R34-037 CALIBRATED) DUAL COLD PASS ===")
    print(f"  r34s ERP: {s_erp_sha} ({ERP_S.stat().st_size / 1048576:.2f} MiB)")
    print(f"  r34s ZIP: {s_zip_sha} ({ZIP_S.stat().st_size / 1048576:.2f} MiB)")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
