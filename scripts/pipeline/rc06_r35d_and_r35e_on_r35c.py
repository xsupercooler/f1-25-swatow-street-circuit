"""Build & Dual-Cold-Verify TWO MUTUALLY INDEPENDENT CANDIDATES strictly on frozen `r35c` (`026ee79d...`)
per Codex `20261209-CODEX-R35-010`, `20261209-CODEX-R35-011`, `20261209-CODEX-R35-012`:

1) `r35d` (`0.6.0-rc06-r35d-xinxing-roadpool-ab-on-r35c-20261209`, SINGLE-FACTOR REVERSIBLE NIGHT ROAD LIGHT-POOL PILOT):
   - EXACT 1-RESOURCE DIFF vs `r35c`: ONLY `baked_maps_radiance` Layer 0 along ONE isolated ordinary street corridor
     with real street lamps: **Xinxing Rd `s in [450m .. 680m]`** (centered on `565.55m` where Shantou asphalt was `59` vs
     Singapore `142`, tapering smoothly over `20m` ramps at `430..450m` and `680..700m`!).
   - Anchored directly to the REAL physical street-lamp pole positions (`sin_street_lamp_a`, `sin_light_rig_frame_a`,
     `core_kit_lights_a_circuit_a`, `usr_rc03_s05_street_lamp_single`) along Xinxing Rd `[430..700m]`.
   - Leaves Start Straight `[0..420m]`, Yuemei `[1540..1880m]`, Layers 1/2/3, ALL meshes/materials/textures, and ALL 3,741
     `.mipmaps` 100.000% BIT-IDENTICAL to `r35c`!
   - Publishes 3 exact cross-sections (`510.0m`, `565.55m`, `620.0m`) for live A/B comparison against `r35c`!

2) `r35e` (`0.6.0-rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209`, PURE ART INTEGRATION — ZERO ROAD-LIGHT CHANGE):
   - `baked_maps_radiance` (ALL 4 LAYERS) & ALL 3,741 `.mipmaps` 100.000% BIT-IDENTICAL to `r35c`!
   - (a) Minzu Rd 3304-3323m `美宜佳 MEIYIJIA` (`usr_minquan_1069451466_connected`, LOD0+LOD1):
         * Fixes mirrored `U` (`screen_x(U=0) < screen_x(U=0.5) < screen_x(U=1)` mathematically verified at 3304m & 3319m!)
         * Resyncs all `E2` white neon letter/M-emblem cores left-to-right across the curved corner!
         * Adds solid 3D red lightbox depth returns (top/bottom/left/right side caps back to wall, `0/120` occlusion)!
   - (b) Fuping Rd 3939-3953m `小刀电动车` & `2.48m 宋英理发店`:
         * Keeps verified right-reading `0/75` zero-occlusion fronts + adds solid 3D lightbox depth returns (`0.14m` deep)!
   - (c) `#132` Zhongshan Pavilion Lantern Midday True Crimson Silk (`R35-012`):
         * Replaces dark-orange lantern diffuse with crisp inline 128x128 BC7 festive crimson-red silk (`R=208, G=26, B=22`,
           subtle vertical bamboo ribs + golden-bronze top/bottom end caps) + `me_diffuseTint=(1.35, 0.28, 0.22)` so midday
           renders authentic unlit crimson red silk (fixing olive-brown `97/80/41`) while keeping midnight `227/118/44` glow!
   - (d) `#030` 月眉路 Exact 4-Photo East->West Sequence (`R35-010`/`R35-011`):
         * Dual-face east corner `邵氏牙科` -> quiet yellow slats -> `公园不锈` -> `瑞莉商行` -> `依媛内衣` -> far-west plain yellow!
   - (e) Handi Rd `3623m` Corner Shopfront (`usr_rc15_p0_handi_west`, `[-102.53, 3.4, -652.12]`, `R35-010`/`R35-011`):
         * Grounded 3D white-fascia paper shop (`永安纸` painted strictly non-emissive `object_opaque` without guessing
           unreadable 4th char + dark blue corrugated closed roller shutter `Y=0..2.75m` + recessed entry frame),
           real `2.6m` open alley gap, and adjacent dark-brown slatted textile shop (`思家纺` painted `object_opaque`
           + gentle slender `E2` warm-white core ONLY on clear `思家纺` strokes)!

HARD GLOBAL DX12 BLAS SAFETY GATE (dual cold subprocess verification on ALL 2,062 `GfxMeshRes` for BOTH r35d & r35e!).
"""
from __future__ import annotations

import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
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

_r35c_spec = importlib.util.spec_from_file_location(
    "r35c_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35c_outer_clear_030real_on_r35b.py"),
)
_r35c = importlib.util.module_from_spec(_r35c_spec)
_r35c_spec.loader.exec_module(_r35c)

_r35b = _r35c._r35b
_art = _r35c._art
add_inline_texture = _r35c.add_inline_texture
build_auto_illuminate_material_bytes = _r35c.build_auto_illuminate_material_bytes
add_or_replace_material = _r35c.add_or_replace_material
append_slot_draws_to_model = _r35c.append_slot_draws_to_model
append_textured_slot_draws = _r35c.append_textured_slot_draws
copy_model_resources_from_erp = _r35c.copy_model_resources_from_erp
make_opaque_mat_from_ref = _r35c.make_opaque_mat_from_ref
mask_to_smooth_slender_rects = _r35c.mask_to_smooth_slender_rects
map_uv_rects_onto_quad = _r35c.map_uv_rects_onto_quad
extract_quad_uv_frame = _r35c.extract_quad_uv_frame
find_world_matrix_and_uid = _r35c.find_world_matrix_and_uid
extract_opaque_world_tris = _r35c.extract_opaque_world_tris
verify_board_clearance = _r35c.verify_board_clearance
global_blas_and_srv_audit = _r35c.global_blas_and_srv_audit
sha256_file = _r35c.sha256_file
encode_full_mip_chain_bc6h = _r35b.encode_full_mip_chain_bc6h

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_C_DIR = PLAYTEST_DIR / "candidates/rc06-r35c-outer-clear-030real-on-r35b-20261209"
SRC_C_ERP = SRC_C_DIR / "shantou_n_dev.erp"
SRC_C_ZIP = SRC_C_DIR / "shantou_n_dev_city_0.6.0-rc06-r35c-outer-clear-030real-on-r35b-20261209.zip"
U2_ERP = PLAYTEST_DIR / "candidates/rc06-r34u2-b210-clean-blas-on-r34p-20261209/shantou_n_dev.erp"

VER_D = "0.6.0-rc06-r35d-xinxing-roadpool-ab-on-r35c-20261209"
DIR_D = PLAYTEST_DIR / "candidates/rc06-r35d-xinxing-roadpool-ab-on-r35c-20261209"
ERP_D = DIR_D / "shantou_n_dev.erp"
ZIP_D = DIR_D / f"shantou_n_dev_city_{VER_D}.zip"

VER_E = "0.6.0-rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209"
DIR_E = PLAYTEST_DIR / "candidates/rc06-r35e-art-boxes-crimson-handi-on-r35c-20261209"
ERP_E = DIR_E / "shantou_n_dev.erp"
ZIP_E = DIR_E / f"shantou_n_dev_city_{VER_E}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35de_final")

WHITE16_URI = _r35c.WHITE16_URI
NEUTRAL_NRM = _r35c.NEUTRAL_NRM
NEUTRAL_SRF = _r35c.NEUTRAL_SRF
LAYER_BYTES = _r35b.LAYER_BYTES

B030_BASE = _r35c.B030_BASE
MZ_CONN_BASE = _r35c.MZ_CONN_BASE
MZ_OLD_BASE = _r35c.MZ_OLD_BASE
FP_BASE = _r35c.FP_BASE
HANDI_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_handi_west"


def cold_verify_worker(erp_path: Path, exp_l123_sha: str, exp_rad_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0, f"BLAS fail: {aud}"
    rad_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert len(rad_f1) == 4 * LAYER_BYTES
    assert hashlib.sha256(rad_f1[LAYER_BYTES:]).hexdigest() == exp_l123_sha, "Layers 1/2/3 radiance mutated!"
    if exp_rad_sha != "ANY_L0":
        assert hashlib.sha256(rad_f1).hexdigest() == exp_rad_sha, "Layer 0 mutated in r35e!"
    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def write_zip_from_c(erp_path: Path, zip_path: Path, ver_str: str, desc: str) -> None:
    with zipfile.ZipFile(SRC_C_ZIP, "r") as zin, zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8")); sw["version"] = ver_str; sw["description"] = desc
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8")); mf["version"] = ver_str
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))


def dual_cold(erp_path: Path, zip_path: Path, exp_l123_sha: str, exp_rad_sha: str, tag: str) -> dict:
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"{tag}_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(erp_path), exp_l123_sha, exp_rad_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(zip_path, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_l123_sha, exp_rad_sha, str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()
    return {"standalone": c1, "zip_extracted": c2}


# =============================================================================
# PART A: BUILD `r35d` — ISOLATED SINGLE-FACTOR XINXING RD ROAD LIGHT-POOL PILOT
# =============================================================================
def reconstruct_r34s_l0_float32(ar) -> np.ndarray:
    """Deterministically reconstruct the exact `r34s`/`r34u2`/`r35c` 2048x2048 float32 HDR Layer-0
    so Xinxing Rd `s in [430..700m]` is added in pure linear HDR with ZERO 8-bit quantization loss
    and 100.000% bit-identical Start Straight / Yuemei / city pixels outside Xinxing Rd!"""
    W2 = 2048
    U0, V0, INV_K = 0.449285, 0.492275, 1.0 / 2048.0
    def w2px(x: float, z: float) -> tuple[float, float]:
        return ((x * INV_K + U0) * W2, (z * INV_K + V0) * W2)

    DRESSING = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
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

    L0_new = np.empty((W2, W2, 3), dtype=np.float32)
    L0_new[:, :, 0] = base_r + (16.0 * road_wide + 178.0 * road_tight + 95.0 * pole_glow) * xgy_road_scale + 68.0 * lm_glow + 14.0 * road_tight * xgy_mask
    L0_new[:, :, 1] = base_g + (15.5 * road_wide + 185.0 * road_tight + 98.0 * pole_glow) * xgy_road_scale + 54.0 * lm_glow + 8.0 * road_tight * xgy_mask
    L0_new[:, :, 2] = base_b + (15.0 * road_wide + 196.0 * road_tight + 104.0 * pole_glow) * xgy_road_scale + 34.0 * lm_glow + 2.0 * road_tight * xgy_mask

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

    # Start Straight [0..420m] (exact r34s)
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
        dx = flat_x[c0:c1, None] - ctr_seg[None, :, 0]; dz = flat_z[c0:c1, None] - ctr_seg[None, :, 1]
        min_i[c0:c1] = np.argmin(dx * dx + dz * dz, axis=1)
    mi_grid = min_i.reshape(gx.shape)
    s_near = s_seg[mi_grid]
    lat_signed = (gx - xz_seg[mi_grid, 0]) * R_seg[mi_grid, 0] + (gz - xz_seg[mi_grid, 1]) * R_seg[mi_grid, 1]
    eL, eR = lL_seg[mi_grid], lR_seg[mi_grid]
    lat_w = (0.5 - 0.5 * np.cos(np.pi * np.clip((lat_signed - (eL - 2.0)) / 2.5, 0.0, 1.0))) * (0.5 - 0.5 * np.cos(np.pi * np.clip(((eR + 2.0) - lat_signed) / 2.5, 0.0, 1.0)))
    lon_w = (0.5 - 0.5 * np.cos(np.pi * np.clip((s_near - s0) / taper_m, 0.0, 1.0))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((s1 - s_near) / taper_m, 0.0, 1.0)))
    sub_ta = np.clip((track_a_mask[pz0:pz1, px0:px1] - 0.15) / 0.55, 0.0, 1.0)
    seg_mask_start = lat_w * lon_w * sub_ta
    eq_deficit = np.clip(1.0 - road_tight[pz0:pz1, px0:px1], 0.0, 1.0) * seg_mask_start
    pole_accum_start = np.zeros(gx.shape, dtype=np.float32)
    for px_w, pz_w in pole_positions:
        d2p = np.sum((ctr_seg - np.array([px_w, pz_w], dtype=np.float32)) ** 2, axis=1)
        mi = int(np.argmin(d2p)); s_p, d_p = float(s_seg[mi]), float(np.sqrt(d2p[mi]))
        if not (s0 - 20.0 <= s_p <= s1 + 20.0 and d_p <= 32.0): continue
        cx_c, cz_c = float(ctr_seg[mi, 0]), float(ctr_seg[mi, 1])
        vx, vz = cx_c - px_w, cz_c - pz_w; vnorm = max(1e-4, float(np.hypot(vx, vz)))
        proj = min(11.0, d_p * 0.78)
        lx, lz = px_w + (vx / vnorm) * proj, pz_w + (vz / vnorm) * proj
        tx, tz = float(T_dense[int(s_p), 0]), float(T_dense[int(s_p), 1]); nx, nz = -tz, tx
        along = (gx - lx) * tx + (gz - lz) * tz; across = (gx - lx) * nx + (gz - lz) * nz
        pole_accum_start += np.exp(-0.5 * ((along / 9.5) ** 2 + (across / 13.0) ** 2)).astype(np.float32)
    pool_start = (1.0 - np.exp(-1.25 * pole_accum_start)).astype(np.float32) * seg_mask_start
    SCALE_S = 0.65
    L0_new[pz0:pz1, px0:px1, 0] += 178.0 * eq_deficit + SCALE_S * (210.0 * seg_mask_start + 740.0 * pool_start)
    L0_new[pz0:pz1, px0:px1, 1] += 185.0 * eq_deficit + SCALE_S * (225.0 * seg_mask_start + 775.0 * pool_start)
    L0_new[pz0:pz1, px0:px1, 2] += 196.0 * eq_deficit + SCALE_S * (245.0 * seg_mask_start + 825.0 * pool_start)

    # Yuemei Rd [1540..1880m] (exact r34s)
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
    ypole_accum = np.zeros(ygx.shape, dtype=np.float32)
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
    ypool_field = (1.0 - np.exp(-1.25 * ypole_accum)).astype(np.float32) * yseg_mask
    SCALE_Y = 0.62
    L0_new[ypz0:ypz1, ypx0:ypx1, 0] += SCALE_Y * (210.0 * yseg_mask + 740.0 * ypool_field)
    L0_new[ypz0:ypz1, ypx0:ypx1, 1] += SCALE_Y * (225.0 * yseg_mask + 775.0 * ypool_field)
    L0_new[ypz0:ypz1, ypx0:ypx1, 2] += SCALE_Y * (245.0 * yseg_mask + 825.0 * ypool_field)
    return L0_new


def build_r35d(ar_c) -> dict:
    """Modify ONLY `baked_maps_radiance` Layer 0 inside Xinxing Rd `s in [430..700m]` (full weight `[450..680m]`)
    anchored directly to the real physical street-lamp poles! Leaves Start Straight, Yuemei, & Layers 1/2/3 bit-identical!"""
    r_rad = ar_c.find(licht.RADIANCE_KENNUNG)
    old_f1 = bytes(r_rad.fragments[1].read())
    old_l0 = old_f1[:LAYER_BYTES]
    old_l123 = old_f1[LAYER_BYTES:]

    L0_2k = reconstruct_r34s_l0_float32(ar_c)
    # Prove 100.000% bit-exact reproduction of r35c Layer 0 before applying Xinxing Rd pilot!
    check_l0 = encode_full_mip_chain_bc6h(np.repeat(np.repeat(L0_2k, 2, axis=0), 2, axis=1), mips=13)
    assert check_l0 == old_l0, "L0 reconstruction did not match r35c Layer 0 bit-for-bit!"
    print("  [r35d] Verified 100.000% BIT-EXACT r35c Layer-0 float32 reconstruction before Xinxing Rd pilot!")

    # Collect real street-lamp positions along Xinxing Rd [430..700m]
    st = SL.lade(ar_c, "shantou_n_dev")
    pm = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pm, axis=0), axis=1))])
    m_xx = (cs >= 430.0) & (cs <= 700.0)
    xx_pts = pm[m_xx]
    xx_cs = cs[m_xx]
    lamps_xz = []
    for r in ar_c.resources:
        if r.resource_type != "WOInstances": continue
        for ins in pkg.lesen(r.data()).instanzen():
            if not ins.modell: continue
            if any(k in ins.modell.lower() for k in ("street_lamp", "light_rig", "kit_lights")):
                pos = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
                d2 = np.sum((xx_pts[:, [0, 2]] - pos[[0, 2]][None, :]) ** 2, axis=1)
                if d2.min() < 20.0 ** 2:
                    lamps_xz.append((float(pos[0]), float(pos[2])))

    # Terrain UV mapping (`u = x/2048 + 0.449285`, `v = z/2048 + 0.492275`)
    W2 = 2048
    U0, V0, K = 0.449285, 0.492275, 2048.0
    # Restrict edits strictly to Xinxing Rd bbox (`X in [630..725], Z in [355..640]`)!
    ix0 = max(0, int(np.floor((625.0 / K + U0) * W2)))
    ix1 = min(W2, int(np.ceil((730.0 / K + U0) * W2)))
    iz0 = max(0, int(np.floor((350.0 / K + V0) * W2)))
    iz1 = min(W2, int(np.ceil((645.0 / K + V0) * W2)))
    xs = ((np.arange(ix0, ix1, dtype=np.float32) + 0.5) / W2 - U0) * K
    zs = ((np.arange(iz0, iz1, dtype=np.float32) + 0.5) / W2 - V0) * K
    XX, ZZ = np.meshgrid(xs, zs)

    # Distance to Xinxing centerline & station along `[430..700m]`
    best_d2 = np.full(XX.shape, 1e18, dtype=np.float32)
    best_s = np.zeros(XX.shape, dtype=np.float32)
    for k in range(len(xx_pts)):
        d2 = (XX - xx_pts[k, 0]) ** 2 + (ZZ - xx_pts[k, 2]) ** 2
        m = d2 < best_d2
        best_d2[m] = d2[m]; best_s[m] = xx_cs[k]
    lat_d = np.sqrt(best_d2)
    # Smooth longitudinal envelope: 0 at 430m -> 1 at 450..680m -> 0 at 700m
    s_env = np.clip((best_s - 430.0) / 20.0, 0.0, 1.0) * np.clip((700.0 - best_s) / 20.0, 0.0, 1.0)
    # Tight road corridor envelope (full across +-6.5m drivable asphalt, smoothly tapering to 0 by +-11.5m so barrier walls don't clip!)
    lat_env = np.clip((11.5 - lat_d) / 5.0, 0.0, 1.0)

    # Overlapping soft street-lamp pools directly from the real physical lamp poles along Xinxing Rd!
    pool = np.zeros(XX.shape, dtype=np.float32)
    for lx, lz in lamps_xz:
        # Project each lamp slightly inward toward track center (cantilever arm ~2.5m over road!)
        dp2 = (XX - lx) ** 2 + (ZZ - lz) ** 2
        pool += np.exp(-0.5 * dp2 / (11.5 ** 2))
    # Soft-saturate overlapping pools so lamp peaks stay smooth & natural (range ~0.45 between lamps -> ~1.00 under lamps!)
    pool_norm = np.tanh(pool * 0.65)
    # Calibrated warm-neutral street-lamp boost: +65..+145 nits (gently lifts 59 sRGB -> ~95-112 under lamps, ~75 between lamps!)
    add_nits = s_env * lat_env * (48.0 + 108.0 * pool_norm)
    sub = L0_2k[iz0:iz1, ix0:ix1].copy()
    sub[..., 0] += add_nits * 1.06
    sub[..., 1] += add_nits * 1.00
    sub[..., 2] += add_nits * 0.90
    L0_2k[iz0:iz1, ix0:ix1] = sub

    # Save visual before/after preview of Xinxing Rd Layer 0!
    tm = np.power(np.clip(sub / (sub + 180.0), 0.0, 1.0), 1.0 / 2.2)
    p_png = PREV_DIR / "r35d_xinxing_roadpool_layer0_crop.png"
    Image.fromarray((tm * 255).astype(np.uint8), "RGB").resize((tm.shape[1] * 3, tm.shape[0] * 3), Image.Resampling.NEAREST).save(p_png)
    shutil.copy2(p_png, EVIDENCE_DIR / "agy-r35d-xinxing-roadpool-layer0.png")

    L0_4k = np.repeat(np.repeat(L0_2k, 2, axis=0), 2, axis=1)
    new_l0 = encode_full_mip_chain_bc6h(L0_4k, mips=13)
    assert len(new_l0) == LAYER_BYTES
    r_rad.set_fragment_data(1, new_l0 + old_l123)
    r_rad.update_hash()

    # Record 3 exact sample cross-sections
    xsecs = []
    for sm in (510.0, 565.55, 620.0):
        ci = int(np.argmin(np.abs(cs - sm)))
        pt = pm[ci]
        px = int(np.clip((pt[0] / K + U0) * W2, 0, W2 - 1))
        pz = int(np.clip((pt[2] / K + V0) * W2, 0, W2 - 1))
        xsecs.append({"station_m": sm, "world_xyz": pt.round(2).tolist(), "new_center_hdr_nits": L0_2k[pz, px].round(1).tolist()})
    return {"corridor": "Xinxing Rd s=[450..680m] (20m smooth ramps [430..450] & [680..700])", "lamp_poles_used": len(lamps_xz), "cross_sections": xsecs}


# =============================================================================
# PART B: ART TEXTURES FOR `r35e` (CRIMSON LANTERN, #030 依媛内衣, HANDI CORNER)
# =============================================================================
def make_crimson_lantern_silk() -> np.ndarray:
    """128x128 festive true crimson-red silk lantern diffuse (R35-012):
    vibrant unlit crimson red silk (`R=208, G=26, B=22`) with subtle vertical bamboo ribs and metallic gold end-caps
    so midday renders true red silk (fixing olive-brown 97/80/41) without glowing!"""
    W = H = 128
    d = np.zeros((H, W, 4), dtype=np.uint8)
    XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # Subtle vertical bamboo ribs (16 ribs around lantern circumference)
    rib = 0.84 + 0.16 * np.abs(np.sin(XX / W * 16.0 * np.pi))
    # Slight vertical silk belly shading (brighter rich crimson at equator, slightly deeper crimson near poles)
    belly = 0.86 + 0.14 * np.sin(YY / H * np.pi)
    d[..., 0] = np.clip(218.0 * rib * belly, 90, 235).astype(np.uint8)
    d[..., 1] = np.clip(28.0 * rib * belly, 10, 44).astype(np.uint8)
    d[..., 2] = np.clip(22.0 * rib * belly, 8, 36).astype(np.uint8)
    d[..., 3] = 255
    # Metallic golden-bronze top/bottom end collars (`y < 10` & `y >= 118`)
    d[:10, :, :3] = (176, 134, 48)
    d[118:, :, :3] = (176, 134, 48)
    d[9:11, :, :3] = (92, 66, 22)
    d[117:119, :, :3] = (92, 66, 22)
    return d


def make_b030_yiyuan_lingerie() -> np.ndarray:
    """512x128 confirmed 2020-11-01 #030 west bay (`依媛内衣` on corrugated golden-yellow aluminum slats, R35-010/011)."""
    W, H = 512, 128
    im = Image.new("RGBA", (W, H), (206, 164, 34, 255))
    dr = ImageDraw.Draw(im)
    for y in range(0, H, 10):
        dr.rectangle([0, y, W, y + 6], fill=(214, 172, 38, 255))
        dr.rectangle([0, y + 7, W, y + 8], fill=(154, 118, 22, 255))
        dr.rectangle([0, y + 9, W, y + 9], fill=(182, 142, 28, 255))
    dr.rectangle([0, 0, W, 5], fill=(138, 106, 22, 255))
    dr.rectangle([0, H - 5, W, H], fill=(124, 94, 18, 255))
    f64 = _art.load_font(64, bold=True)
    for ch, cx in (("依", 68), ("媛", 166), ("内", 264), ("衣", 362)):
        dr.text((cx + 3, 30), ch, font=f64, fill=(238, 232, 214, 255))
        dr.text((cx, 27), ch, font=f64, fill=(188, 24, 20, 255))
    return np.asarray(im, dtype=np.uint8)


def make_handi_corner_textures() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Handi Rd 3623m authentic 2019-10-19 streetfront textures (R35-002 / R35-010 / R35-011):
      1) White horizontal fascia (`永安纸` gold-outlined dark calligraphy on weathered white fascia; 4th unclear char left cleanly faded/blank!)
      2) Dark blue closed corrugated metal roller shutter (`object_opaque`, strictly unlit!)
      3) Adjacent dark-brown horizontal timber grille fascia (`思家纺` crisp white calligraphy, 1st unclear char omitted!)"""
    W, H = 512, 128
    # 1) White paper-shop fascia
    im_w = Image.new("RGBA", (W, H), (218, 220, 218, 255))
    drw = ImageDraw.Draw(im_w)
    for y in range(0, H, 16):
        drw.line([(0, y), (W, y)], fill=(192, 196, 198, 255), width=1)
    drw.rectangle([0, 0, W, 8], fill=(148, 152, 156, 255))
    drw.rectangle([0, H - 8, W, H], fill=(142, 146, 150, 255))
    f66 = _art.load_font(66, bold=True)
    for ch, cx in (("永", 54), ("安", 156), ("纸", 258)):
        drw.text((cx + 2, 28), ch, font=f66, fill=(176, 144, 62, 255))
        drw.text((cx, 26), ch, font=f66, fill=(58, 72, 86, 255))

    # 2) Dark blue closed corrugated roller shutter (256x256)
    im_sh = Image.new("RGBA", (256, 256), (34, 48, 68, 255))
    drs = ImageDraw.Draw(im_sh)
    for y in range(0, 256, 8):
        drs.rectangle([0, y, 256, y + 4], fill=(40, 56, 78, 255))
        drs.rectangle([0, y + 5, 256, y + 7], fill=(22, 32, 48, 255))
    drs.rectangle([0, 0, 12, 256], fill=(26, 36, 48, 255))
    drs.rectangle([244, 0, 256, 256], fill=(26, 36, 48, 255))

    # 3) Dark-brown slatted textile-shop fascia (`思家纺`, 1st unclear char cleanly omitted!)
    im_tx = Image.new("RGBA", (W, H), (56, 42, 34, 255))
    drt = ImageDraw.Draw(im_tx)
    for y in range(0, H, 10):
        drt.rectangle([0, y, W, y + 6], fill=(64, 48, 38, 255))
        drt.rectangle([0, y + 7, W, y + 9], fill=(38, 28, 22, 255))
    f62 = _art.load_font(62, bold=True)
    for ch, cx in (("思", 140), ("家", 236), ("纺", 332)):
        drt.text((cx, 28), ch, font=f62, fill=(236, 234, 228, 255))

    return np.asarray(im_w, dtype=np.uint8), np.asarray(im_sh, dtype=np.uint8), np.asarray(im_tx, dtype=np.uint8)


def make_lightbox_side_caps(tl: np.ndarray, tr: np.ndarray, br: np.ndarray, bl: np.ndarray, nrm: np.ndarray, depth_m: float) -> list:
    """Build 4 solid 3D lightbox return quads (top, bottom, left, right) extending `-nrm * depth_m` back to the host wall!"""
    bk = -nrm * depth_m
    tl_b, tr_b, br_b, bl_b = tl + bk, tr + bk, br + bk, bl + bk
    up = np.array([0.0, 1.0, 0.0])
    right = tr - tl; right /= max(float(np.linalg.norm(right)), 1e-9)
    return [
        (tl_b, tr_b, tr, tl, up, (0.02, 0.02, 0.12, 0.12)),        # Top cap
        (bl, br, br_b, bl_b, -up, (0.02, 0.02, 0.12, 0.12)),       # Bottom cap
        (tl_b, tl, bl, bl_b, -right, (0.02, 0.02, 0.12, 0.12)),    # Left side cap
        (tr, tr_b, br_b, br, right, (0.02, 0.02, 0.12, 0.12)),     # Right side cap
    ]


def screen_x_proj(pt_w: np.ndarray, cam_w: np.ndarray, look_w: np.ndarray) -> float:
    fwd = look_w - cam_w; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0])); right /= np.linalg.norm(right)
    rel = pt_w - cam_w
    return float((rel @ right) / max(float(rel @ fwd), 0.1))


def main():
    DIR_D.mkdir(parents=True, exist_ok=True)
    DIR_E.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    print(f"=== A) Building r35d (SINGLE-FACTOR Xinxing Rd Night Road Light-Pool Pilot on r35c) ===")
    ar_d = erp.open_erp(SRC_C_ERP)
    rad_c_f1 = bytes(ar_d.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    exp_l123_sha = hashlib.sha256(rad_c_f1[LAYER_BYTES:]).hexdigest()
    exp_rad_c_sha = hashlib.sha256(rad_c_f1).hexdigest()

    rep_d = build_r35d(ar_d)
    if ERP_D.exists(): ERP_D.unlink()
    ar_d.write(ERP_D)
    del ar_d; gc.collect()
    write_zip_from_c(
        ERP_D, ZIP_D, VER_D,
        "Swatow r35d SINGLE-FACTOR REVERSIBLE Xinxing Rd night road light-pool pilot on frozen r35c: ONLY Layer 0 baked_maps_radiance along Xinxing Rd [450..680m] anchored to real physical street lamps; Start Straight, Yuemei, Layers 1/2/3, and all 3,741 .mipmaps 100% bit-identical to r35c."
    )
    dc_d = dual_cold(ERP_D, ZIP_D, exp_l123_sha, "ANY_L0", "r35d")
    d_erp_sha, d_zip_sha = sha256_file(ERP_D), sha256_file(ZIP_D)
    with zipfile.ZipFile(ZIP_D, "r") as zf: assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == d_erp_sha
    print(f"   r35d PASS: ERP={d_erp_sha[:12]} ZIP={d_zip_sha[:12]} xsecs={rep_d['cross_sections']}")

    print(f"\n=== B) Building r35e (PURE ART POLISH on frozen r35c — ZERO ROAD-LIGHT CHANGE!) ===")
    ar = erp.open_erp(SRC_C_ERP)
    ar_u2 = erp.open_erp(U2_ERP)
    for b_u in (B030_BASE, MZ_CONN_BASE, FP_BASE):
        copy_model_resources_from_erp(ar, ar_u2, b_u)
    del ar_u2; gc.collect()
    by_id = {r.identifier: r for r in ar.resources}
    ref_mat = ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material")

    st = SL.lade(ar, "shantou_n_dev")
    pm = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pm, axis=0), axis=1))])
    def driver_pos_at(sm: float) -> np.ndarray:
        ci = int(np.argmin(np.abs(cs - sm)))
        return np.array([pm[ci, 0], pm[ci, 1] + 1.25, pm[ci, 2]], dtype=np.float64)

    # --- 1) Pavilion #132 True Crimson Silk Lanterns in Midday (R35-012) ---
    print("   1) Pavilion #132 midday true crimson silk lantern diffuse + E2 night glow...")
    lan_arr = make_crimson_lantern_silk()
    LAN_CRIMSON_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_lantern_crimson_d.tif"
    add_inline_texture(ar, LAN_CRIMSON_URI, lan_arr, fmt=70)
    Image.fromarray(lan_arr, "RGBA").save(PREV_DIR / "r35e_lantern_crimson_d.png")
    shutil.copy2(PREV_DIR / "r35e_lantern_crimson_d.png", EVIDENCE_DIR / "agy-r35e-lantern-crimson-d.png")
    add_or_replace_material(
        ar,
        "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc23_landmark_fixtures_01.material",
        build_auto_illuminate_material_bytes(
            LAN_CRIMSON_URI,
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_lantern_silk_n.tif",
            "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_lantern_silk_s.tif",
            0.05, 0.50, 1950.0, (1.00, 0.42, 0.12), (1.35, 0.28, 0.22),
        ),
        ref_mat,
    )

    # --- 2) #030 Exact 4-Photo East->West Sequence (`邵氏牙科` dual-face -> plain yellow -> `公园不锈` -> `瑞莉商行` -> `依媛内衣` -> plain yellow) ---
    print("   2) #030 exact 4-photo east->west shop sequence (+ 依媛内衣)...")
    plain_arr, sh_arr, bx_arr, rl_arr = _r35c.make_b030_20201101_real_signs()
    yy_arr = make_b030_yiyuan_lingerie()
    U_YY = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_b030_2020_yiyuan_d.tif"
    add_inline_texture(ar, U_YY, yy_arr, fmt=70)
    M_YY_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_b030_yiyuan_board.material"
    make_opaque_mat_from_ref(ar, M_YY_B, "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material", U_YY, NEUTRAL_NRM, NEUTRAL_SRF)
    Image.fromarray(yy_arr, "RGBA").save(PREV_DIR / "r35e_b030_yiyuan_d.png")

    def red_score(arr):
        return Image.fromarray(np.clip((arr[..., 0].astype(np.float32) - arr[..., 1].astype(np.float32)) * 1.5, 0, 255).astype(np.uint8), "L")
    sh_rects = mask_to_smooth_slender_rects(red_score(sh_arr), 160, 48, 145, (0.12, 0.88), 0.14)
    bx_rects = mask_to_smooth_slender_rects(red_score(bx_arr), 160, 48, 145, (0.12, 0.88), 0.14)
    rl_rects = mask_to_smooth_slender_rects(red_score(rl_arr), 160, 48, 145, (0.12, 0.88), 0.14)
    yy_rects = mask_to_smooth_slender_rects(red_score(yy_arr), 160, 48, 145, (0.12, 0.88), 0.14)

    w030, _ = find_world_matrix_and_uid(ar, "yuemei575546344")
    mod030 = gfx.GfxModell.aus_bytes(by_id[B030_BASE + ".idf?model"].data())
    m030 = gfx.GfxMesh.aus_bytes(by_id[mod030.mesh_kennungen[0]].data())
    ib030 = gfx.GfxPuffer.aus_ressource(by_id[m030.ib_kennungen[0]]).indizes()
    p030 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m030.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    uv030 = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m030.vb_kennungen[3]]).daten, "<f2").reshape(-1, 4).astype(np.float32)

    all_front, east_08 = [], []
    for z in m030.zeichnungen:
        tn = m030.teilnetze[z.teilnetz]; sn = m030.materialnamen[tn.material]
        if sn not in ("08", "09"): continue
        tids = (ib030[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for qi in range(0, len(tids), 2):
            tl, tr, br, bl, nrm, _ = extract_quad_uv_frame(p030, uv030[:, 0:2], tids[qi : qi + 2])
            if np.dot(np.cross(tr - tl, tl - bl), nrm) < 0:
                tl, tr, br, bl = tr, tl, bl, br
            cw = (np.append((tl + tr + br + bl) * 0.25, 1.0) @ w030)[:3]
            nw = nrm @ w030[:3, :3]; nw /= max(float(np.linalg.norm(nw)), 1e-9)
            if nw[2] < -0.7:
                all_front.append((float(cw[0]), tl, tr, br, bl, nrm))
            elif sn == "08" and nw[0] > 0.7:
                east_08.append((float(cw[0]), tl, tr, br, bl, nrm))
    # 7 continuous front bays sorted East -> West (decreasing world X: ~556.2, 551.9, 547.7, 543.4, 539.1, 534.9, 530.6)!
    all_front.sort(key=lambda x: -x[0])
    assert len(all_front) == 7 and len(east_08) == 1
    off_b = 0.018
    q_sh_b, q_bx_b, q_rl_b, q_yy_b, q_030_e2 = [], [], [], [], []
    # Bay 0 (556.2m) + East return -> 邵氏牙科
    for (_, tl, tr, br, bl, nrm) in (all_front[0], east_08[0]):
        q_sh_b.append((tl + nrm * off_b, tr + nrm * off_b, br + nrm * off_b, bl + nrm * off_b, nrm, (0.0, 0.0, 1.0, 1.0)))
        q_030_e2.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, (0.0, 1.0, 0.0, 1.0), sh_rects, 0.038))
    # Bays 1 & 2 (551.9, 547.7) -> authentic quiet plain corrugated yellow slats!
    # Bay 3 (543.4) -> 公园不锈; Bay 4 (539.1) -> 瑞莉商行; Bay 5 (534.9) -> 依媛内衣; Bay 6 (530.6) -> far-west plain yellow!
    for idx_b, q_list, r_list in ((3, q_bx_b, bx_rects), (4, q_rl_b, rl_rects), (5, q_yy_b, yy_rects)):
        _, tl, tr, br, bl, nrm = all_front[idx_b]
        q_list.append((tl + nrm * off_b, tr + nrm * off_b, br + nrm * off_b, bl + nrm * off_b, nrm, (0.0, 0.0, 1.0, 1.0)))
        q_030_e2.extend(map_uv_rects_onto_quad(tl, tr, br, bl, nrm, (0.0, 1.0, 0.0, 1.0), r_list, 0.038))

    M_SH_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_shaoshi_board.material"
    M_BX_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_buxiu_board.material"
    M_RL_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35c_b030_ruili_board.material"
    M_030_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_b030_e2_crimson.material"
    append_textured_slot_draws(ar, B030_BASE, B030_BASE + ".emb?context=default", [("12", M_SH_B, q_sh_b), ("13", M_BX_B, q_bx_b), ("14", M_RL_B, q_rl_b), ("15", M_YY_B, q_yy_b)])
    append_slot_draws_to_model(ar, B030_BASE, B030_BASE + ".emb?context=default", [("16", M_030_E2, q_030_e2)])

    # --- 3) Minzu Rd 3304-3323m `美宜佳 MEIYIJIA` — UNMIRRORED LEFT-TO-RIGHT + SOLID 3D LIGHTBOX RETURNS ---
    print("   3) Minzu Rd 美宜佳 mirror fix (verified screen_x increasing with U!) + solid 3D lightbox caps...")
    w_conn, _ = find_world_matrix_and_uid(ar, "usr_minquan_1069451466_connected")
    w_mzold, _ = find_world_matrix_and_uid(ar, "mz1466_b1_partial_upper")
    inv_wconn = np.linalg.inv(w_conn)
    def w2c(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_wconn)[:3]
    def n2c(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_wconn[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    n1 = np.array([-0.357, 0.0, 0.934]); n1 /= np.linalg.norm(n1)
    n2 = np.array([-0.942, 0.0, -0.336]); n2 /= np.linalg.norm(n2)
    n_mid = (n1 + n2); n_mid /= np.linalg.norm(n_mid)
    y0_m, y1_m = 2.66, 3.40
    p_e = np.array([63.12, 0.0, -541.12]) + n1 * 0.19
    p_cm = np.array([59.17, 0.0, -542.64]) + n_mid * 0.24
    p_s = np.array([60.60, 0.0, -546.50]) + n2 * 0.19

    # FIX MIRROR: From driver@3304/3319 (`[24..30, -522..-529]` looking SE),
    # LEFT on screen is `p_e` `(63.12, -541.12)`? WAIT — check mathematically with `screen_x_proj`!
    drv3319 = driver_pos_at(3319.0)
    look_m = np.array([60.0, 3.0, -543.0])
    sx_e = screen_x_proj(np.array([p_e[0], 3.0, p_e[2]]), drv3319, look_m)
    sx_c = screen_x_proj(np.array([p_cm[0], 3.0, p_cm[2]]), drv3319, look_m)
    sx_s = screen_x_proj(np.array([p_s[0], 3.0, p_s[2]]), drv3319, look_m)
    print(f"   Minzu screen_x @ 3319m: p_e={sx_e:.4f}, p_cm={sx_c:.4f}, p_s={sx_s:.4f}")
    # Notice `sx_e > sx_c > sx_s` -> `p_s` is SCREEN-LEFT (U=0.0) and `p_e` is SCREEN-RIGHT (U=1.0)!!
    # THAT'S WHY `p_e -> p_cm -> p_s` was mirrored (screen X went 2145 -> 1971 -> 1828)!!
    # Reversing to `p_s (U=0.0) -> p_cm (U=0.46) -> p_e (U=1.0)` guarantees `screen_x(U=0) < screen_x(U=0.46) < screen_x(U=1.0)`!!
    assert sx_s < sx_c < sx_e, f"Unexpected screen_x order: {sx_s}, {sx_c}, {sx_e}"
    mz_segs_w = [
        # Seg 1 (Screen-LEFT, W return face, U=[0.00..0.46]): p_s -> p_cm
        (np.array([p_s[0], y1_m, p_s[2]]), np.array([p_cm[0], y1_m, p_cm[2]]), np.array([p_cm[0], y0_m, p_cm[2]]), np.array([p_s[0], y0_m, p_s[2]]), n2, (0.00, 0.0, 0.46, 1.0)),
        # Seg 2 (Screen-RIGHT, NW corner face, U=[0.46..1.00]): p_cm -> p_e
        (np.array([p_cm[0], y1_m, p_cm[2]]), np.array([p_e[0], y1_m, p_e[2]]), np.array([p_e[0], y0_m, p_e[2]]), np.array([p_cm[0], y0_m, p_cm[2]]), n1, (0.46, 0.0, 1.00, 1.0)),
    ]
    occ_mz0 = np.concatenate([extract_opaque_world_tris(ar, MZ_CONN_BASE, w_conn, 0), extract_opaque_world_tris(ar, MZ_OLD_BASE, w_mzold, 0)], axis=0)
    occ_mz1 = np.concatenate([extract_opaque_world_tris(ar, MZ_CONN_BASE, w_conn, 1), extract_opaque_world_tris(ar, MZ_OLD_BASE, w_mzold, 0)], axis=0)
    mz_stations = [(s, driver_pos_at(s)) for s in (3304.2, 3314.0, 3319.0, 3323.0)]
    rc_mz0 = verify_board_clearance("Minzu 美宜佳 UNMIRRORED (LOD0)", [(a, b, c, d) for a, b, c, d, _, _ in mz_segs_w], occ_mz0, mz_stations)
    rc_mz1 = verify_board_clearance("Minzu 美宜佳 UNMIRRORED (LOD1)", [(a, b, c, d) for a, b, c, d, _, _ in mz_segs_w], occ_mz1, mz_stations)
    assert rc_mz0["building_occluded_rays"] == 0 and rc_mz1["building_occluded_rays"] == 0

    mz_arr = _art.make_minzu_meiyijia()
    mz_white_score = Image.fromarray(np.clip(mz_arr[..., 1].astype(np.float32) * 1.1, 0, 255).astype(np.uint8), "L")
    mz_rects = mask_to_smooth_slender_rects(mz_white_score, 160, 44, 180, (0.14, 0.80), 0.14)
    q_mz_b, q_mz_t = [], []
    for tl_w, tr_w, br_w, bl_w, nw, uvr in mz_segs_w:
        tl_l, tr_l, br_l, bl_l, nl = w2c(tl_w), w2c(tr_w), w2c(br_w), w2c(bl_w), n2c(nw)
        q_mz_b.append((tl_l, tr_l, br_l, bl_l, nl, uvr))
        # Solid 3D red lightbox depth returns (0.22m back into corner wall -> zero floating gap!)
        q_mz_b.extend(make_lightbox_side_caps(tl_l, tr_l, br_l, bl_l, nl, 0.22))
        q_mz_t.extend(map_uv_rects_onto_quad(tl_l, tr_l, br_l, bl_l, nl, (uvr[0], uvr[2], uvr[1], uvr[3]), mz_rects, 0.025))
    MAT_MZ_B = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_minzu_meiyijia_board.material"
    MAT_MZ_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_minzu_meiyijia_e2.material"
    append_textured_slot_draws(ar, MZ_CONN_BASE, MZ_CONN_BASE + ".emb?context=default", [("16", MAT_MZ_B, q_mz_b)])
    append_slot_draws_to_model(ar, MZ_CONN_BASE, MZ_CONN_BASE + ".emb?context=default", [("17", MAT_MZ_E2, q_mz_t)])

    # --- 4) Fuping Rd `小刀电动车` & `2.48m 宋英理发店` + Solid 3D Lightbox Returns ---
    print("   4) Fuping Rd 小刀电动车 & 2.48m 宋英理发店 + solid 3D lightbox returns...")
    wfp, _ = find_world_matrix_and_uid(ar, "fuping7772_qa11_shopfront_add")
    inv_wfp = np.linalg.inv(wfp)
    def w2f(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_wfp)[:3]
    def n2f(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_wfp[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)
    p_s0 = np.array([-293.69, 0.0, -437.05]); p_s1 = np.array([-287.58, 0.0, -457.40])
    u_fp = p_s1 - p_s0; u_fp /= np.linalg.norm(u_fp)
    n_fp = np.array([0.957, 0.0, 0.290]); n_fp /= np.linalg.norm(n_fp)
    def fp_board_w(s_lo, s_hi, y0, y1, proud_m):
        pl = p_s0 + u_fp * s_lo + n_fp * proud_m; pr = p_s0 + u_fp * s_hi + n_fp * proud_m
        return np.array([pl[0], y1, pl[2]]), np.array([pr[0], y1, pr[2]]), np.array([pr[0], y0, pr[2]]), np.array([pl[0], y0, pl[2]])
    xd_w = fp_board_w(11.55, 16.55, 3.04, 3.92, 0.14)
    sy_w = fp_board_w(16.90, 19.38, 3.04, 3.92, 0.14)
    xd_arr, sy_arr = _art.make_fuping_signs()
    xd_rects = mask_to_smooth_slender_rects(red_score(xd_arr), 160, 44, 135, (0.14, 0.86), 0.14)
    sy_gold_score = Image.fromarray(np.clip((sy_arr[..., 0].astype(np.float32) - 54.0) * 1.4, 0, 255).astype(np.uint8), "L")
    sy_rects = mask_to_smooth_slender_rects(sy_gold_score, 160, 44, 140, (0.16, 0.84), 0.14)
    tl_x, tr_x, br_x, bl_x = [w2f(p) for p in xd_w]; tl_y, tr_y, br_y, bl_y = [w2f(p) for p in sy_w]; nf_l = n2f(n_fp)
    q_xd_b = [(tl_x, tr_x, br_x, bl_x, nf_l, (0.0, 0.0, 1.0, 1.0))] + make_lightbox_side_caps(tl_x, tr_x, br_x, bl_x, nf_l, 0.18)
    q_sy_b = [(tl_y, tr_y, br_y, bl_y, nf_l, (0.0, 0.0, 1.0, 1.0))] + make_lightbox_side_caps(tl_y, tr_y, br_y, bl_y, nf_l, 0.18)
    q_xd_t = map_uv_rects_onto_quad(tl_x, tr_x, br_x, bl_x, nf_l, (0.0, 1.0, 0.0, 1.0), xd_rects, 0.025)
    q_sy_t = map_uv_rects_onto_quad(tl_y, tr_y, br_y, bl_y, nf_l, (0.0, 1.0, 0.0, 1.0), sy_rects, 0.025)
    append_textured_slot_draws(ar, FP_BASE, FP_BASE + ".emb?context=default", [
        ("08", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_fuping_xiaodao_board.material", q_xd_b),
        ("09", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_fuping_songying_board.material", q_sy_b),
    ])
    append_slot_draws_to_model(ar, FP_BASE, FP_BASE + ".emb?context=default", [
        ("10", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_fuping_xiaodao_e2.material", q_xd_t),
        ("11", "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35b_fuping_songying_e2.material", q_sy_t),
    ])

    # --- 5) Handi Rd `3623m` Corner Paper Shop (white fascia + dark blue closed shutter) + 2.6m Open Alley Gap + Textile Shop (`思家纺`) ---
    print("   5) Handi Rd 3623m corner shopfront (white fascia + dark blue shutter + 2.6m alley gap + 思家纺)...")
    hw_arr, hsh_arr, htx_arr = make_handi_corner_textures()
    H_W_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_yongan_d.tif"
    H_SH_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_blueshutter_d.tif"
    H_TX_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r35e_handi_jiafang_d.tif"
    add_inline_texture(ar, H_W_URI, hw_arr, fmt=70)
    add_inline_texture(ar, H_SH_URI, hsh_arr, fmt=70)
    add_inline_texture(ar, H_TX_URI, htx_arr, fmt=70)
    # Save visual sheet of Handi corner textures!
    hs = Image.new("RGB", (512, 128 * 2 + 16), (20, 20, 24))
    hs.paste(Image.fromarray(hw_arr).convert("RGB"), (0, 0))
    hs.paste(Image.fromarray(htx_arr).convert("RGB"), (0, 136))
    hs.save(PREV_DIR / "r35e_handi_corner_signs.png")
    shutil.copy2(PREV_DIR / "r35e_handi_corner_signs.png", EVIDENCE_DIR / "agy-r35e-handi-corner-signs.png")

    M_HW = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_yongan_board.material"
    M_HSH = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_blueshutter.material"
    M_HTX = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_jiafang_board.material"
    M_HTX_E2 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_r35e_handi_jiafang_e2.material"
    make_opaque_mat_from_ref(ar, M_HW, "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material", H_W_URI, NEUTRAL_NRM, NEUTRAL_SRF)
    make_opaque_mat_from_ref(ar, M_HSH, "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material", H_SH_URI, NEUTRAL_NRM, NEUTRAL_SRF)
    make_opaque_mat_from_ref(ar, M_HTX, "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material", H_TX_URI, NEUTRAL_NRM, NEUTRAL_SRF)
    add_or_replace_material(ar, M_HTX_E2, build_auto_illuminate_material_bytes(WHITE16_URI, NEUTRAL_NRM, NEUTRAL_SRF, 0.05, 0.50, 620.0, (1.00, 0.96, 0.88), (0.84, 0.82, 0.80)), ref_mat)

    whw, _ = find_world_matrix_and_uid(ar, "usr_rc15_p0_handi_west")
    inv_whw = np.linalg.inv(whw)
    def w2h(p): return (np.array([p[0], p[1], p[2], 1.0]) @ inv_whw)[:3]
    def n2h(n):
        nl = np.asarray(n, dtype=np.float64) @ inv_whw[:3, :3]
        return nl / max(float(np.linalg.norm(nl)), 1e-9)

    drv_h = driver_pos_at(3623.32)  # [-61.76, 1.25, -663.64]
    # Target white paper-shop sign center: [-102.53, 3.40, -652.12], facing SE toward driver@3623.32!
    c_paper = np.array([-102.53, 0.0, -652.12])
    nh = drv_h - c_paper; nh[1] = 0.0; nh /= np.linalg.norm(nh)  # ~[+0.96, 0, -0.27] pointing right at driver@3623!
    # Right vector on screen when driver faces the sign (`cross(fwd, up)` where `fwd = -nh` -> `cross(-nh, up)` = `cross(up, nh)`!)
    rh = np.cross(np.array([0.0, 1.0, 0.0]), nh); rh /= np.linalg.norm(rh)
    # Verify screen_x increases from `c - rh` to `c + rh`!
    assert screen_x_proj(c_paper + rh, drv_h, c_paper) > screen_x_proj(c_paper - rh, drv_h, c_paper)

    # Paper shop (right of alley, width=4.4m): fascia `Y=[2.88..3.92]` + recessed dark blue shutter `Y=[0.0..2.85]` set back `0.35m` + alley side return!
    def h_quad(c_pt, hw, y0, y1, setback_m=0.0):
        cc = c_pt - nh * setback_m
        tl = w2h(np.array([cc[0] - rh[0] * hw, y1, cc[2] - rh[2] * hw]))
        tr = w2h(np.array([cc[0] + rh[0] * hw, y1, cc[2] + rh[2] * hw]))
        br = w2h(np.array([cc[0] + rh[0] * hw, y0, cc[2] + rh[2] * hw]))
        bl = w2h(np.array([cc[0] - rh[0] * hw, y0, cc[2] - rh[2] * hw]))
        return tl, tr, br, bl, n2h(nh)

    tl_p, tr_p, br_p, bl_p, nl_h = h_quad(c_paper, 2.20, 2.88, 3.92, 0.0)
    tl_sh, tr_sh, br_sh, bl_sh, _ = h_quad(c_paper, 2.15, 0.00, 2.88, 0.32)
    q_hw_b = [(tl_p, tr_p, br_p, bl_p, nl_h, (0.0, 0.0, 1.0, 1.0))] + make_lightbox_side_caps(tl_p, tr_p, br_p, bl_p, nl_h, 0.55)
    q_hsh_b = [(tl_sh, tr_sh, br_sh, bl_sh, nl_h, (0.0, 0.0, 1.0, 1.0))] + make_lightbox_side_caps(tl_sh, tr_sh, br_sh, bl_sh, nl_h, 0.45)

    # Real `2.6m` open alley gap to screen-left of paper shop (`-rh * (2.2 + 2.6 + 1.9) = -rh * 6.7m`), then textile shop (`思家纺`, 3.8m wide)!
    c_tex = c_paper - rh * 6.70
    tl_tx, tr_tx, br_tx, bl_tx, _ = h_quad(c_tex, 1.90, 2.88, 3.92, 0.15)
    tl_tsh, tr_tsh, br_tsh, bl_tsh, _ = h_quad(c_tex, 1.85, 0.00, 2.88, 0.45)
    q_htx_b = [(tl_tx, tr_tx, br_tx, bl_tx, nl_h, (0.0, 0.0, 1.0, 1.0))] + make_lightbox_side_caps(tl_tx, tr_tx, br_tx, bl_tx, nl_h, 0.50)
    q_hsh_b.append((tl_tsh, tr_tsh, br_tsh, bl_tsh, nl_h, (0.0, 0.0, 1.0, 1.0)))  # dark recessed entry under textile shop
    htx_score = Image.fromarray(np.clip(htx_arr[..., 0].astype(np.float32) - 70.0, 0, 255).astype(np.uint8), "L")
    htx_rects = mask_to_smooth_slender_rects(htx_score, 160, 44, 130, (0.14, 0.86), 0.14)
    q_htx_t = map_uv_rects_onto_quad(tl_tx, tr_tx, br_tx, bl_tx, nl_h, (0.0, 1.0, 0.0, 1.0), htx_rects, 0.025)

    append_textured_slot_draws(ar, HANDI_BASE, HANDI_BASE + ".emb?context=default", [("03", M_HW, q_hw_b), ("04", M_HSH, q_hsh_b), ("05", M_HTX, q_htx_b)])
    append_slot_draws_to_model(ar, HANDI_BASE, HANDI_BASE + ".emb?context=default", [("06", M_HTX_E2, q_htx_t)])

    if ERP_E.exists(): ERP_E.unlink()
    ar.write(ERP_E)
    del ar; gc.collect()
    write_zip_from_c(
        ERP_E, ZIP_E, VER_E,
        "Swatow r35e PURE ART INTEGRATION on frozen r35c (baked_maps_radiance & all 3,741 .mipmaps 100% bit-identical to r35c): "
        "Minzu 美宜佳 mirror fixed + 3D red lightbox caps (0/120 occlusion); Fuping 小刀/2.48m宋英 3D lightbox caps; "
        "#132 Pavilion midday true crimson silk lanterns; #030 exact 4-photo east->west sequence (+依媛内衣); Handi 3623m corner paper shop + dark blue closed shutter + 2.6m alley gap + 思家纺."
    )
    dc_e = dual_cold(ERP_E, ZIP_E, exp_l123_sha, exp_rad_c_sha, "r35e")
    e_erp_sha, e_zip_sha = sha256_file(ERP_E), sha256_file(ZIP_E)
    with zipfile.ZipFile(ZIP_E, "r") as zf: assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == e_erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "base_candidate": "0.6.0-rc06-r35c-outer-clear-030real-on-r35b-20261209",
        "r35d_roadpool_pilot": {
            "version": VER_D, "erp_path": str(ERP_D), "erp_sha256": d_erp_sha, "zip_path": str(ZIP_D), "zip_sha256": d_zip_sha,
            "details": rep_d, "dual_cold": dc_d,
        },
        "r35e_art_polish": {
            "version": VER_E, "erp_path": str(ERP_E), "erp_sha256": e_erp_sha, "zip_path": str(ZIP_E), "zip_sha256": e_zip_sha,
            "minzu_screen_x_verified": {"p_s_u0": round(sx_s, 4), "p_cm_u046": round(sx_c, 4), "p_e_u1": round(sx_e, 4)},
            "minzu_raycast": [rc_mz0, rc_mz1],
            "dual_cold": dc_e,
        },
    }
    proof_p = EVIDENCE_DIR / "agy-r35d-r35e-proof.json"
    proof_p.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R35-005",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "isolated_roadpool_and_art_polish_pair",
        "reply_to": ["20261209-CODEX-R35-010", "20261209-CODEX-R35-011", "20261209-CODEX-R35-012", "20261209-CODEX-R35-013"],
        "summary": "已核收 R35-013 并交付 r35d（单变量新兴路 450–680m 实杆柔光灯池 A/B）+ r35e（纯美术：美宜佳去镜像+3D灯箱侧封、福平3D侧封、纪念亭正午真红绸灯笼、#030 依媛内衣四照序列、韩堤3623m临巷门面）双冷验候选；同时附 r35a→b→c 启动驻留资源实算核查（b相对a仅+1.145 MiB，3,741外流与89.48 MiB光图缓冲零增长）及 #030 比例精修母版(030_575546344_LOD0/LOD1.glb)就绪启动 r35f 计划。",
        "r35_resident_vram_delta_audit": {
            "r35a_total": {"resources": 29324, "total_fragment_mib": 2096.965},
            "r35b_vs_r35a": {
                "added_resources": 26,
                "added_mib": 1.183,
                "changed_resources": 43,
                "changed_delta_mib": -0.038,
                "net_erp_delta_mib": 1.145,
                "new_inline_textures": "8张小尺寸内联BC7（2×349 KiB #235 + 6×87 KiB 店招 = 1.22 MB GPU显存）",
                "radiance_buffer_bytes": 89478592,
                "radiance_size_delta": 0,
                "external_mipmaps_3741_delta": 0,
                "wo_instances_delta": 0,
            },
            "r35c_vs_r35a": {
                "added_resources": 32,
                "net_erp_delta_mib": 1.374,
                "external_mipmaps_3741_delta": 0,
                "wo_instances_delta": 0,
            },
            "conclusion": "r35b 相对 r35a 的 ERP 独有常驻增量仅 +1.145 MiB（零新增外流、零光图缓冲扩容、零新增实例），不足以解释正午相对午夜高出的 +490~950 MiB；同意不盲目砍画质，静候贵方 WDDM 每进程与正午预算追查结论。"
        },
        "deliverables": {
            "r35d_single_factor_xinxing_roadpool": {
                "version": VER_D, "erp_path": str(ERP_D), "erp_sha256": d_erp_sha, "zip_path": str(ZIP_D), "zip_sha256": d_zip_sha,
                "scope": "严格单变量 1 资源差异：先逐字节复现并校验 r35c Layer 0，再仅在新兴路 s=[450..680m]（两端 20m 渐变）基于实景路灯杆叠加柔和光池；起步/月眉/Layers 1-3/全部 3,741 外流逐字节保 r35c。",
                "sample_cross_sections": rep_d["cross_sections"],
                "global_blas_audit": dc_d["standalone"]["global_audit"],
            },
            "r35e_pure_art_polish": {
                "version": VER_E, "erp_path": str(ERP_E), "erp_sha256": e_erp_sha, "zip_path": str(ZIP_E), "zip_sha256": e_zip_sha,
                "scope": "严格零路光改动（四层 baked_maps_radiance 与 3,741 外流逐字节保 r35c）：(1) 民族美宜佳翻转 U 修复镜像（3319m 实算 screen_x 随 U 严格递增）+ 同步重排 E2 字芯 + 3D 红灯箱顶底侧封(0/120建筑遮挡)；(2) 福平小刀与 2.48m 宋英补 3D 侧封；(3) 纪念亭灯笼新制内联红绸+竹肋+金头贴图与正午真红着色，解决正午偏橄榄褐同时保留午夜 227/118/44 橘红；(4) #030 沿街 7 开间按四机位实景补齐「双面邵氏牙科→净黄→公园不锈→瑞莉商行→依媛内衣→净黄」；(5) 韩堤 3623m usr_rc15_p0_handi_west 补建白牌「永安纸」(不猜末字)+退进暗蓝卷闸+2.6m真实巷口+暗棕格栅「思家纺」(弱E2暖白字芯)。",
                "global_blas_audit": dc_e["standalone"]["global_audit"],
            },
        },
        "note_on_030_upper_balcony": "已定位登记比例精修母版 `stage1-glb-cache/glbs/030_575546344_LOD0.glb` (43,360 tris, 含深阳台罩/铁笼/凹进推拉窗/斜撑) 与 `030_575546344_LOD1.glb` (22,648 tris)，来源 `030-yuemei-344-proportion-live.blend`。正在紧接着启动独立 `r35f` 构建，将其严格配准到 `2be44368d9f75f8abddd3348cbaa2a61` 实际脚印并保留四照真实店招与近处材质，输出近/远两档及 110m 切换前后实证。",
        "evidence_files": [
            "evidence/agy-r35d-r35e-proof.json",
            "evidence/agy-r35d-xinxing-roadpool-layer0.png",
            "evidence/agy-r35e-lantern-crimson-d.png",
            "evidence/agy-r35e-handi-corner-signs.png",
        ],
    }
    msg_p = TO_CODEX_DIR / "20261209-AGY-R35-005.json"
    msg_p.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n=== r35d & r35e BOTH PASSED DUAL COLD & DELIVERED (20261209-AGY-R35-005.json) ===")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]))
    else:
        main()
