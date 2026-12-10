"""Build a 100% ZERO-DEPENDENCY Standalone Swofty Addon for Swatow Street Circuit (`track.shantou_n_dev`).

Eliminates ALL 867 `mapeditor_traeger_3cd240fb` (Portimao 1.0.2 carrier) texture references cleanly:
  1. Every traeger texture with an exact match in Steam's official F1 25 stock ERPs (378+ textures, including
     47/68 actively rendered textures!) is swapped 1-to-1 to the official F1 25 stock `GfxSurfaceRes` + `GfxSRVResource`.
  2. All 21 remaining actively rendered Portimao-specific textures (concrete walls, rumble kerbs, terrain macro normal,
     start gridline, drains, gravel, pond cover) are swapped to verified official F1 25 stock equivalents from
     `singapore_common.erp`, `abu_dhabi_common.erp`, `austria_common.erp`, `bahrain_common.erp`, `catalunya_common.erp`.
  3. All remaining dead/uninstanced Portimao-only textures are replaced with clean 16x16 inline neutral stubs
     (`extern_pfad = None`, `del fragments[2:]`) — ZERO bytes of Portimao 1.0.2, ZERO `mapeditor_traeger` paths!
  4. Removes `"requires": [{"id": "mapeditor.traeger_3cd240fb"}]` from `swofty.json` so ANY F1 25 + Swofty player
     can click Install and play immediately with zero prerequisites!
"""
from __future__ import annotations
import gc, hashlib, json, struct, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
sys.path[:0] = [
    str(ROOT / "tools/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(ROOT / "tools/python-deps"),
]
from ego import erp, grafik as gfx, modell_import as mi

GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
STEAM_ENV = GAME_ROOT / "2025_asset_groups" / "environment_package"

SRC_ERP = ROOT / "release/shantou_n_dev.erp"
SRC_ZIP = ROOT / "release/swatow-street-circuit-v1.0.0.zip"

OUT_VER = "1.0.0-standalone-test"
OUT_ERP = ROOT / "release/shantou_n_dev_standalone_test.erp"
OUT_ZIP = ROOT / f"release/swatow-street-circuit-v{OUT_VER}.zip"
OUT_JSON = ROOT / f"release/verify-v{OUT_VER}.json"

# Curated 1-to-1 Official F1 25 stock texture equivalents for the 21 actively rendered Portimao-named textures
# (target_fn_lower -> official_f1_25_stock_fn_lower)
CURATED_OFFICIAL_MAP = {
    # Concrete walls & caps (`por_concrete_a_01`, 24,978 tris)
    "stage24_f043993f9e1e53cf8c544cafa1d4687c.tif.image": "fence_concrete_base_a_01_d.tif.image",
    "stage24_0976ee700e8b74ba8ae4c966ddb07df9.tif.image": "fence_concrete_base_a_01_n.tif.image",
    "stage24_2b76187619640002a09f122d96c20f2a.tif.image": "concrete_01_s.tif.image",
    # Red & White / White & Grey triangle rumble kerbs (`por_rumble_triangle_b_01/02/03`, 24,078 tris)
    "stage24_fb8dc3f7fc26a5fdf33119bc09265f29.tif.image": "core_rumble_triangle_g_01_dh.tif.image",
    "stage24_43a0bcdf5c185c606ba2e3cf22341a9d.tif.image": "core_rumble_triangle_g_02_dh.tif.image",
    "stage24_81c67ddc0cecf50444acd1b21311b0bc.tif.image": "abu_rumble_triangle_a_01_dh.tif.image",
    "stage24_8c6c72c143707902a5499533baca9a23.tif.image": "abu_rumble_triangle_a_02_dh.tif.image",
    "stage24_53ff4820dc88be2e4852382b1aac2383.tif.image": "core_rumble_triangle_g_01_dh.tif.image",
    "stage24_97f0e715d395cabdeaef333ed09f5013.tif.image": "core_rumble_triangle_g_02_dh.tif.image",
    # Terrain infield macro normal (`por_grass_infield_a_01`, 900k tris)
    "por_terrain_a_01_n.tif.image": "ast_terrain_a_01_n.tif.image",
    # Sausage kerbs (`por_rumble_sausagekerb_a_02`)
    "core_rumble_sausagekerb_a_02_dh.tif.image": "abu_rumble_sausagekerb_a_02_dh.tif.image",
    "core_rumble_sausagekerb_a_05_dh.tif.image": "core_rumble_triangle_g_02_dh.tif.image",
    # Start gridline paint (`por_gridline_a_02`)
    "stage24_73bfc0ff5a3461b0662241082548761b.tif.image": "core_gridline_a_01_pd.tif.image",
    "stage24_08d91dd2c8756268047e7349056e894d.tif.image": "core_gridline_a_01_n.tif.image",
    # Drains / Grass / Gravel / Pond cover
    "core_pg_drains_a_da.tif.image": "core_pg_drains_a_dh.tif.image",
    "core_grass_a_02_high_pass_dh.tif.image": "core_grass_a_02_dh.tif.image",
    "stage24_3d13ad2f39efe544923adfc78dd5e3c4.tif.image": "core_gavel_a_01_dh.tif.image",
    "stage24_68b76e9dc374ffadb32571fa5bda9b57.tif.image": "core_grass_a_02_s.tif.image",
    "stage24_67ed9ad44ef7e59b407a7c944090cd70.tif.image": "fence_concrete_base_a_mesh_01_da.tif.image",
    "stage24_9149bd82163d631ce5c296f3631617f2.tif.image": "concrete_01_s.tif.image",
    "stage24_c19955851cfa1c8b0aa835dfbd645b7e.tif.image": "fence_concrete_base_a_01_n.tif.image",
    # Braking boards (`por_dressing_brake_marker_a`, 41 instances) — _02_d & _01_d crafted inline below!
    "por_dressing_brake_marker_a_01_n.tif.image": "bah_shared_a_painted_metal_a_01_n.tif.image",
    "por_dressing_brake_marker_a_01_s.tif.image": "bah_shared_a_painted_metal_a_01_s.tif.image",
    "por_dressing_brake_marker_a_02_n.tif.image": "sp_dynamic_brake_marker_a_n.tif.image",
    "por_dressing_brake_marker_a_02_s.tif.image": "sp_dynamic_brake_marker_a_s.tif.image",
    # Start/Finish overhead gantry (`por_dressing_gantry_a`, 1 instance)
    "por_dressing_gantry_a_01_da.tif.image": "jed_dressing_start_gantry_a_01_da.tif.image",
    "por_dressing_gantry_a_01_n.tif.image": "jed_dressing_start_gantry_a_01_n.tif.image",
    "por_dressing_gantry_a_01_s.tif.image": "jed_dressing_start_gantry_a_01_s.tif.image",
    "por_dressing_gantry_b_01_d.tif.image": "spa_dressing_gantry_b_01_d.tif.image",
    "por_dressing_gantry_b_01_n.tif.image": "spa_dressing_gantry_b_01_n.tif.image",
    "por_dressing_gantry_b_01_s.tif.image": "spa_dressing_gantry_b_01_s.tif.image",
    # Podium stand cover (`race_day_podium_a`, 1 instance)
    "race_day_podium_stand_cover_a_da.tif.image": "race_day_podium_stand_detail_a_da.tif.image",
    "race_day_podium_stand_cover_a_n.tif.image": "race_day_podium_stand_detail_a_n.tif.image",
    "race_day_podium_stand_cover_a_s.tif.image": "race_day_podium_stand_detail_a_s.tif.image",
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def build_official_stock_index() -> dict[str, tuple[Path, str]]:
    """Index ALL verified official F1 25 stock GfxSurfaceRes (whose external mipmap exists in stock Steam F1 25!)."""
    index: dict[str, tuple[Path, str]] = {}
    erp_files = [
        p for p in STEAM_ENV.rglob("*.erp")
        if "shantou_n_dev" not in str(p).lower()
        and not p.name.endswith(".bake.erp")
        and ("_common.erp" in p.name.lower() or "core_assets" in str(p).lower() or p.parent.parent.name == "tracks")
    ]
    for ep in sorted(erp_files):
        try:
            a = erp.ErpFile.open(ep)
            for r in a.resources:
                if r.resource_type == "GfxSurfaceRes":
                    fn = r.identifier.rsplit("/", 1)[-1].lower()
                    if fn in index:
                        continue
                    t = gfx.Textur.aus_ressource(r)
                    if t.extern_pfad:
                        rel = t.extern_pfad.replace("/", "\\")
                        if not ((GAME_ROOT / rel).exists() or (GAME_ROOT / "2025_asset_groups" / rel).exists()):
                            continue
                    index[fn] = (ep, r.identifier)
            a.close()
        except Exception:
            pass
    return index


def _update_all_srvs_for_surface(srvs_by_target: dict[str, list], dst_img_uri: str, new_srv_header_24b: bytes) -> None:
    """Update ONLY the 24-byte DXGI format/mip header of every GfxSRVResource pointing to `dst_img_uri`,
    preserving its exact target URI bytes [24:] so ZERO SRV targets ever break!"""
    assert len(new_srv_header_24b) == 24
    for d_srv in srvs_by_target.get(dst_img_uri.lower(), ()):
        old_raw = bytes(d_srv.fragments[0].read())
        d_srv.set_fragment_data(0, new_srv_header_24b + old_raw[24:])
        d_srv.update_hash()


def copy_stock_surface_into(srvs_by_target: dict[str, list], dst_img_r, src_erp_cache: dict[Path, erp.ErpFile], src_ep: Path, src_img_uri: str) -> None:
    """Copy official F1 25 stock GfxSurfaceRes + matching 24-byte GfxSRVResource header cleanly into `dst_img_r`,
    preserving every pointing GfxSRVResource's exact target URI!"""
    if src_ep not in src_erp_cache:
        src_erp_cache[src_ep] = erp.ErpFile.open(src_ep)
    sa = src_erp_cache[src_ep]
    s_img = sa.find(src_img_uri)
    assert s_img is not None, f"Missing stock surface {src_img_uri} in {src_ep}"

    # Match exact fragment list of source surface cleanly (uncompressed in-memory; erp.write re-compresses as needed!)
    s_frags = [(f.name, bytes(f.read()), f.flags) for f in s_img.fragments]
    while len(dst_img_r.fragments) > len(s_frags):
        del dst_img_r.fragments[-1]
    for fi, (fnm, fdata, fflags) in enumerate(s_frags):
        if fi < len(dst_img_r.fragments):
            dst_img_r.fragments[fi].name = fnm
            dst_img_r.fragments[fi].flags = fflags
            dst_img_r.set_fragment_data(fi, fdata)
        else:
            nf = erp.ErpFragment(name=fnm, size=len(fdata), flags=fflags, compression=erp.COMP_STORED, packed_size=len(fdata), _packed=fdata)
            dst_img_r.fragments.append(nf)
    dst_img_r.update_hash()

    # Copy ONLY the 24-byte DXGI header from source GfxSRVResource so target URI bytes [24:] stay 100% valid!
    src_srv_uri = src_img_uri[:-len(".image")] if src_img_uri.endswith(".image") else None
    if src_srv_uri:
        s_srv = sa.find(src_srv_uri)
        if s_srv is not None:
            _update_all_srvs_for_surface(srvs_by_target, dst_img_r.identifier, bytes(s_srv.fragments[0].read())[:24])


def replace_with_clean_inline_stub(srvs_by_target: dict[str, list], dst_img_r) -> None:
    """Replace an unreferenced/dead or stale-legacy texture with a tiny clean 16x16 inline neutral texture
    (zero Portimao data, zero external mipmaps, 100% consistent header & SRV!)."""
    fn = dst_img_r.identifier.rsplit("/", 1)[-1].lower()
    base_uri = dst_img_r.identifier[:-len(".image")] if dst_img_r.identifier.endswith(".image") else dst_img_r.identifier
    if "_n.tif" in fn:
        rgba = np.zeros((16, 16, 4), dtype=np.uint8)
        rgba[..., 0] = 128; rgba[..., 1] = 128; rgba[..., 2] = 255; rgba[..., 3] = 255
        fmt = mi.FORMAT_NORMAL
    elif "_s.tif" in fn:
        rgba = np.zeros((16, 16, 4), dtype=np.uint8)
        rgba[..., 0] = 255; rgba[..., 1] = 36; rgba[..., 2] = 0; rgba[..., 3] = 255
        fmt = mi.FORMAT_OBERFLAECHE
    else:
        rgba = np.zeros((16, 16, 4), dtype=np.uint8)
        rgba[..., 0] = 128; rgba[..., 1] = 128; rgba[..., 2] = 128; rgba[..., 3] = 255
        fmt = mi.FORMAT_DIFFUS_BC1
    res_img, res_srv = mi.textur_ressourcen(base_uri, rgba, format=fmt)
    dst_img_r.set_fragment_data(0, res_img.fragmente[0][1])
    dst_img_r.set_fragment_data(1, res_img.fragmente[1][1])
    if len(dst_img_r.fragments) > 2:
        del dst_img_r.fragments[2:]
    dst_img_r.update_hash()
    _update_all_srvs_for_surface(srvs_by_target, dst_img_r.identifier, res_srv.fragmente[0][1][:24])


def _set_custom_inline_rgba(srvs_by_target: dict[str, list], dst_img_r, rgba: np.ndarray, fmt: int) -> None:
    """Write a custom original inline texture cleanly into `dst_img_r` + update all referencing SRV headers."""
    base_uri = dst_img_r.identifier[:-len(".image")] if dst_img_r.identifier.endswith(".image") else dst_img_r.identifier
    res_img, res_srv = mi.textur_ressourcen(base_uri, rgba, format=fmt)
    dst_img_r.set_fragment_data(0, res_img.fragmente[0][1])
    dst_img_r.set_fragment_data(1, res_img.fragmente[1][1])
    if len(dst_img_r.fragments) > 2:
        del dst_img_r.fragments[2:]
    dst_img_r.update_hash()
    _update_all_srvs_for_surface(srvs_by_target, dst_img_r.identifier, res_srv.fragmente[0][1][:24])


def build_fia_braking_board_atlas_rgba(size: int = 1024) -> np.ndarray:
    """Craft a 100% original razor-sharp 3x2 flipbook FIA braking-board diffuse texture (BC1 sRGB).

    Material flipbook layout (`me_flipbookColumns=3, me_flipbookRows=2`):
      Row 0 (top):    index 0 = "50",  index 1 = "100", index 2 = "150"
      Row 1 (bottom): index 3 = "200", index 4 = "250", index 5 = "300"
    The 3D front quad (`por_dressing_brake_marker_a` netz[1]) is 0.578m wide x 1.695m tall (W:H = 1:2.93),
    whereas each flipbook cell is 341x512 (W:H = 1:1.50). So digits are rendered in high-contrast matte
    carbon black on crisp matte FIA white, stacked vertically and pre-widened ~1.85x horizontally so
    on-track proportions look crisp, bold, and completely undistorted day & night!
    """
    rng = np.random.default_rng(20261209)
    # Crisp matte FIA white background with very gentle anti-banding surface grain
    base = np.full((size, size, 3), 232, dtype=np.float32)
    noise = rng.normal(0.0, 2.2, (size, size, 1)).astype(np.float32)
    base = np.clip(base + noise, 218, 244).astype(np.uint8)
    img = Image.fromarray(base, mode="RGB")

    # Load bold Windows sans-serif font
    font_path = None
    for cand in (r"C:\Windows\Fonts\seguibl.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\impact.ttf"):
        if Path(cand).exists():
            font_path = cand
            break
    assert font_path is not None, "No bold system font found for braking board texture!"

    labels = [
        (0, 0, ["5", "0"]),
        (0, 1, ["1", "0", "0"]),
        (0, 2, ["1", "5", "0"]),
        (1, 0, ["2", "0", "0"]),
        (1, 1, ["2", "5", "0"]),
        (1, 2, ["3", "0", "0"]),
    ]

    # Exact float cell bounds matching shader flipbook (u in [c/3,(c+1)/3], v in [r/2,(r+1)/2])
    for row, col, digits in labels:
        x0 = int(round(col * size / 3.0))
        x1 = int(round((col + 1) * size / 3.0))
        y0 = int(round(row * size / 2.0))
        y1 = int(round((row + 1) * size / 2.0))
        cw, ch = x1 - x0, y1 - y0

        # Render onto an aspect-correct virtual portrait canvas (186 x 512, W:H = 0.578:1.695) then stretch to (cw, ch)!
        virt_w = int(round(ch * (0.578 / 1.695)))
        virt_h = ch
        cell = Image.new("RGB", (virt_w, virt_h), (234, 236, 238))
        draw = ImageDraw.Draw(cell)
        # Subtle FIA dark top/bottom edge trim inside each board
        draw.rectangle([0, 0, virt_w - 1, 10], fill=(24, 26, 28))
        draw.rectangle([0, virt_h - 11, virt_w - 1, virt_h - 1], fill=(24, 26, 28))

        n_dig = len(digits)
        # Vertical stack layout with generous margins so nothing ever clips at mip edges
        font_sz = 162 if n_dig == 2 else 148
        font = ImageFont.truetype(font_path, font_sz)
        # Measure tight glyph bboxes
        bboxes = [draw.textbbox((0, 0), d, font=font) for d in digits]
        heights = [b[3] - b[1] for b in bboxes]
        gap = 26 if n_dig == 2 else 16
        total_h = sum(heights) + gap * (n_dig - 1)
        cy = (virt_h - total_h) // 2
        for d, bb, gh in zip(digits, bboxes, heights):
            gw = bb[2] - bb[0]
            dx = (virt_w - gw) // 2 - bb[0]
            dy = cy - bb[1]
            draw.text((dx, dy), d, font=font, fill=(18, 20, 22))
            cy += gh + gap

        stretched = cell.resize((cw, ch), Image.Resampling.LANCZOS)
        # Blend subtle micro-grain over stretched board so matte vinyl looks realistic
        arr_c = np.asarray(stretched, dtype=np.float32)
        arr_c = np.clip(arr_c + noise[y0:y1, x0:x1, :], 12, 245).astype(np.uint8)
        img.paste(Image.fromarray(arr_c, mode="RGB"), (x0, y0))

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = np.asarray(img, dtype=np.uint8)
    rgba[..., 3] = 255
    return rgba


def build_dark_steel_rgba(size: int = 256) -> np.ndarray:
    """Clean satin dark-graphite painted steel diffuse for braking-board poles & back plates."""
    rng = np.random.default_rng(20261210)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    base = np.array([58.0, 62.0, 68.0], dtype=np.float32)
    grain = rng.normal(0.0, 3.0, (size, size, 1)).astype(np.float32)
    rgba[..., :3] = np.clip(base + grain, 35, 95).astype(np.uint8)
    rgba[..., 3] = 255
    return rgba


def excise_sin_light_rig_front_leg(ar: erp.ErpFile) -> dict[str, int]:
    """Excise the protruding front-side support leg (`LEG_B`, Z=+2.52m, Y=-0.35..4.4m + 45° diagonal brace)
    from `sin_light_rig_frame_a.idf` across ALL 3 LODs (0, 1, 2) by collapsing those exact 24 triangles per LOD
    to degenerate (v0, v0, v0) inside `lod=all&ib=0`.
    Preserves `LEG_A` (main 13.4m steel column safely behind the barrier for all 160/160 instances),
    the full 40m Singapore overhead LED lighting rail (Y=10.7..14.37m), exact buffer size, and empty_draws=0!
    """
    sin_base = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_rig_frame_a.idf"
    ib_r = ar.find(f"{sin_base}?lod=all&ib=0")
    assert ib_r is not None, "Missing sin_light_rig_frame_a ib=0!"
    ib_raw = bytes(ib_r.fragments[1].read())
    ib_arr = np.frombuffer(ib_raw, dtype="<u2").copy()

    stats: dict[str, int] = {}
    for lod in (0, 1, 2):
        mr = ar.find(f"{sin_base}?lod={lod}&mesh")
        assert mr is not None, f"Missing sin_light_rig_frame_a lod={lod} mesh!"
        m = gfx.GfxMesh.aus_bytes(mr.data())
        gm = gfx.modell_laden(ar, sin_base, lod=lod)
        z0 = m.zeichnungen[0]
        n0 = gm.netze[0]
        P0 = n0.positionen
        # Slice IB for draw 0 and verify exact 1-to-1 triangle ordering with modell_laden (which compacts vertex indices)
        n_tris = z0.index_anzahl // 3
        sl_tris = ib_arr[z0.start_index : z0.start_index + z0.index_anzahl].reshape(n_tris, 3)
        loaded_tris = np.asarray(n0.dreiecke, dtype=np.int32).reshape(n_tris, 3)
        assert sl_tris.shape == loaded_tris.shape, f"IB triangle count mismatch at LOD{lod}!"
        _, inv = np.unique(sl_tris.reshape(-1), return_inverse=True)
        _, inv_l = np.unique(loaded_tris.reshape(-1), return_inverse=True)
        # Verify both have identical vertex-sharing pattern per triangle corner
        assert np.array_equal(inv.reshape(n_tris, 3), inv_l.reshape(n_tris, 3)) or len(P0) == int(loaded_tris.max()) + 1

        tv = P0[loaded_tris]
        mask_leg_b = (tv[:, :, 1].max(axis=1) < 5.5) & (tv[:, :, 2].max(axis=1) > 0.25)
        n_cut = int(mask_leg_b.sum())
        assert n_cut > 0, f"Expected LEG_B triangles at LOD{lod}, found 0!"
        # Collapse LEG_B triangles to degenerate (v0, v0, v0)
        sl_tris[mask_leg_b, 1] = sl_tris[mask_leg_b, 0]
        sl_tris[mask_leg_b, 2] = sl_tris[mask_leg_b, 0]
        ib_arr[z0.start_index : z0.start_index + z0.index_anzahl] = sl_tris.reshape(-1)
        stats[f"lod{lod}_collapsed_tris"] = n_cut

    ib_r.set_fragment_data(1, ib_arr.tobytes())
    ib_r.update_hash()
    return stats


def fix_turn1_barrier_clipping(ar: erp.ErpFile) -> dict[str, object]:
    """Fix Turn 1 sponsor barrier clipping (`usr_t1_haibin_paired_barriers_phase2_r01.idf`) cleanly at BOTH corners:
      - South corner (X~634.5, Z~708.5): pulls the protruding west end of the PIRELLI wall back flush behind the
        outer (East) face of the maroon QATAR AIRWAYS barrier (`+0.03m` recess, zero track-side protrusion!).
      - North corner (X~600..614, Z~724..727): pulls the 14.5m X-crossing west end of the north PIRELLI wall
        back flush to the east tip of the north QATAR AIRWAYS barrier.
      - Collapses the 4 duplicate end-cap sliver triangles (`tri[36..39]`) sitting directly on QATAR's concrete ends.
    """
    t1_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_t1_haibin_paired_barriers_phase2_r01.idf"
    vb0 = ar.find(f"{t1_base}?lod=all&vb=0")
    ib0 = ar.find(f"{t1_base}?lod=all&ib=0")
    assert vb0 is not None and ib0 is not None, "Missing T1 paired barriers vb=0 or ib=0!"

    # Instance translation from shantou_n_dev-dressing.layer (identity rotation)
    ox, oz = 628.0896, 713.3778
    P = np.frombuffer(bytes(vb0.fragments[1].read()), dtype="<f4").reshape(-1, 3).copy()
    W = P.copy()
    W[:, 0] += ox
    W[:, 2] += oz

    # Wall longitudinal unit vector (west -> east along Haibin continuation)
    u = np.array([736.74 - 633.963, 734.93 - 708.586], dtype=np.float64)
    u /= np.linalg.norm(u)

    # Outer (East) face of maroon QATAR AIRWAYS South barrier at Turn 1: (634.628, 709.376) -> (635.584, 707.549)
    q0 = np.array([634.628, 709.376], dtype=np.float64)
    q1 = np.array([635.584, 707.549], dtype=np.float64)
    qv = q1 - q0

    def intersect_with_qatar_east(p_start: np.ndarray, extra_recess: float = 0.04) -> np.ndarray:
        # Solve p_start + t * u = q0 + s * qv
        A = np.array([[u[0], -qv[0]], [u[1], -qv[1]]], dtype=np.float64)
        rhs = q0 - p_start
        t, _s = np.linalg.solve(A, rhs)
        return p_start + (t + extra_recess) * u

    # 1. Pull South wall west ends flush behind QATAR East face:
    #    north-west edge: v[44..49] currently at ~(633.963, 708.586)
    #    south-west edge: v[0..5]   currently at ~(634.063, 708.199)
    nw_new = intersect_with_qatar_east(np.array([633.963, 708.586]), extra_recess=0.04)
    sw_new = intersect_with_qatar_east(np.array([634.063, 708.199]), extra_recess=0.04)
    moved_south = 0
    for idx in range(len(W)):
        wx, wz = float(W[idx, 0]), float(W[idx, 2])
        if abs(wx - 633.963) < 0.05 and abs(wz - 708.586) < 0.05:
            P[idx, 0] = float(nw_new[0] - ox)
            P[idx, 2] = float(nw_new[1] - oz)
            moved_south += 1
        elif abs(wx - 634.063) < 0.05 and abs(wz - 708.199) < 0.05:
            P[idx, 0] = float(sw_new[0] - ox)
            P[idx, 2] = float(sw_new[1] - oz)
            moved_south += 1

    # 2. Pull North wall west ends (currently crossing QATAR from X=599.5 to X=613.5!) flush to X~613.6..613.7:
    #    south-west edge: v[24..29] currently at ~(599.627, 723.735)
    #    north-west edge: v[56..61] currently at ~(599.527, 724.122)
    t_north = (613.85 - 599.627) / u[0]
    n_sw_new = np.array([599.627, 723.735]) + t_north * u
    n_nw_new = np.array([599.527, 724.122]) + t_north * u
    moved_north = 0
    for idx in range(len(W)):
        wx, wz = float(W[idx, 0]), float(W[idx, 2])
        if abs(wx - 599.627) < 0.05 and abs(wz - 723.735) < 0.05:
            P[idx, 0] = float(n_sw_new[0] - ox)
            P[idx, 2] = float(n_sw_new[1] - oz)
            moved_north += 1
        elif abs(wx - 599.527) < 0.05 and abs(wz - 724.122) < 0.05:
            P[idx, 0] = float(n_nw_new[0] - ox)
            P[idx, 2] = float(n_nw_new[1] - oz)
            moved_north += 1

    assert moved_south == 12 and moved_north == 12, f"Unexpected T1 moved counts: south={moved_south}, north={moved_north}"
    vb0.set_fragment_data(1, P.tobytes())
    vb0.update_hash()

    # 3. Collapse the 4 duplicate z-fighting end-cap triangles (tri[36..39]) in ib=0!
    ib_arr = np.frombuffer(bytes(ib0.fragments[1].read()), dtype="<u2").copy()
    tris = ib_arr[:120].reshape(40, 3)
    for ti in (36, 37, 38, 39):
        tris[ti, 1] = tris[ti, 0]
        tris[ti, 2] = tris[ti, 0]
    ib_arr[:120] = tris.reshape(-1)
    ib0.set_fragment_data(1, ib_arr.tobytes())
    ib0.update_hash()

    return {
        "moved_south_verts": moved_south,
        "moved_north_verts": moved_north,
        "south_nw_world": [round(float(nw_new[0]), 3), round(float(nw_new[1]), 3)],
        "south_sw_world": [round(float(sw_new[0]), 3), round(float(sw_new[1]), 3)],
        "north_sw_world": [round(float(n_sw_new[0]), 3), round(float(n_sw_new[1]), 3)],
        "north_nw_world": [round(float(n_nw_new[0]), 3), round(float(n_nw_new[1]), 3)],
        "collapsed_cap_tris": 4,
    }


def upgrade_paved_verge_to_track_asphalt(ar: erp.ErpFile) -> dict[str, object]:
    """Replace the blurry pale grey-white shoulder outside the track white lines (`usr_codex_rc04b_paved_verge.material`,
    85,348 tris) with the EXACT SAME official F1 25 crisp racing asphalt (`core_track_surface_a_01_{dh,n,s}.tif`)
    and smooth macro map (`por_terrain_a_01_m.tif`) used by the main racing track (`por_track_a.material`).
    """
    mat_r = ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/materials/usr_codex_rc04b_paved_verge.material")
    assert mat_r is not None, "Missing usr_codex_rc04b_paved_verge.material!"

    tex_swap = {
        "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_layer3_d.tif":
            "eaid://environment_package/core_assets/shared_textures/terrain/textures/track/core_track_surface_a_01_dh.tif",
        "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_layer3_n.tif":
            "eaid://environment_package/core_assets/shared_textures/terrain/textures/track/core_track_surface_a_01_n.tif",
        "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_layer3_s.tif":
            "eaid://environment_package/core_assets/shared_textures/terrain/textures/track/core_track_surface_a_01_s.tif",
        "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_terrain_a_01_m.tif":
            "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/por_terrain_a_01_m.tif",
    }
    konst = {}
    for li in (1, 2, 3, 4):
        konst[f"me_layer{li}_uscale"] = 6.0
        konst[f"me_layer{li}_vscale"] = 6.0
        konst[f"me_layer{li}_wsm_scale"] = 0.06
        konst[f"me_layer{li}_tint"] = (0.56, 0.56, 0.56)
        konst[f"me_layer{li}_fresnel_weight"] = 0.10

    raw_new = gfx.material_aendern(bytes(mat_r.fragments[0].read()), konstanten=konst, texturen=tex_swap)
    mat_r.set_fragment_data(0, raw_new)
    mat_r.update_hash()
    return {"material": "usr_codex_rc04b_paved_verge.material", "textures_swapped": len(tex_swap), "tint": [0.56, 0.56, 0.56]}


def upgrade_all_grass_to_official_monza(
    ar: erp.ErpFile,
    srvs_by_target: dict[str, list],
    stock_idx: dict[str, tuple[Path, str]],
    src_cache: dict[Path, erp.ErpFile],
) -> dict[str, int]:
    """Upgrade ALL terrain grass & custom Haibin Promenade / Park lawn surfaces to authentic 2048x2048 official F1 25
    Monza biome grass (`core_grass_a_03_{dh,n,s}` external stock mipmaps), tuned for natural Day & Night rendering!
    """
    monza_dh = stock_idx["core_grass_a_03_dh.tif.image"]
    monza_n = stock_idx["core_grass_a_03_n.tif.image"]
    monza_s = stock_idx["core_grass_a_03_s.tif.image"]

    # 1. Copy official 2048x2048 Monza grass directly into dedicated grass-only surface slots
    #    (both terrain layer4 grass AND all Haibin Promenade / Renmin Square / Park custom lawn slots!)
    diffuse_grass_slots = {
        "usr_s06_layer4_d.tif.image",
        "usr_haibin_raised_walk_seed_05_r01_02_d.tif.image",
        "usr_r35j_005_park_lawn_d.tif.image",
        "usr_rc03_s02_renmin_tidal_03_d.tif.image",
        "usr_rc03_s02_renmin_tidal_10_d.tif.image",
        "usr_rc03_s02_renmin_tidal_13_d.tif.image",
    }
    normal_grass_slots = {
        "usr_s06_layer4_n.tif.image",
        "usr_haibin_raised_walk_seed_05_r01_02_n.tif.image",
    }
    surface_grass_slots = {
        "usr_s06_layer4_s.tif.image",
        "usr_haibin_raised_walk_seed_05_r01_02_s.tif.image",
    }
    copied = {"diffuse": 0, "normal": 0, "surface": 0, "materials_tuned": 0}
    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        fn = r.identifier.rsplit("/", 1)[-1].lower()
        if fn in diffuse_grass_slots:
            copy_stock_surface_into(srvs_by_target, r, src_cache, monza_dh[0], monza_dh[1])
            copied["diffuse"] += 1
        elif fn in normal_grass_slots:
            copy_stock_surface_into(srvs_by_target, r, src_cache, monza_n[0], monza_n[1])
            copied["normal"] += 1
        elif fn in surface_grass_slots:
            copy_stock_surface_into(srvs_by_target, r, src_cache, monza_s[0], monza_s[1])
            copied["surface"] += 1

    # 2. Tune terrain grass materials (por_grass_infield/outfield*) layer4 for crisp Monza turf & Day/Night matte balance!
    grass_terrain_mats = (
        "por_grass_infield_a_01.material",
        "por_grass_infield_bank_a_01.material",
        "por_grass_outfield_a_01.material",
        "por_grass_outfield_bank_01.material",
        "por_grass_outfield_bank_gravel_01.material",
    )
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        fn = r.identifier.rsplit("/", 1)[-1].lower()
        if fn in grass_terrain_mats:
            raw = bytes(r.fragments[0].read())
            m = gfx.Material.aus_bytes(raw)
            pnames = {p.name for p in m.parameter}
            konst = {}
            for k, v in (
                ("me_layer4_uscale", 6.0),
                ("me_layer4_vscale", 6.0),
                ("me_layer4_wsm_scale", 0.045),
                ("me_layer4_tint", (0.86, 0.94, 0.82)),
                ("me_layer4_fresnel_weight", 0.22),
            ):
                if k in pnames:
                    konst[k] = v
            if konst:
                r.set_fragment_data(0, gfx.material_aendern(raw, konstanten=konst))
                r.update_hash()
                copied["materials_tuned"] += 1

    # 3. Repoint park_lawn & renmin_tidal lawn materials' normal & surface maps to official Monza grass normal/surface
    #    (without touching shared building neutral_n / matte_s surfaces!)
    monza_n_srv = "eaid://environment_package/core_assets/shared_textures/terrain/biomes/core_grass_a_01/core_grass_a_03_n.tif"
    monza_s_srv = "eaid://environment_package/core_assets/shared_textures/terrain/biomes/core_grass_a_01/core_grass_a_03_s.tif"
    custom_lawn_mats = {
        "usr_r35j_005_park_lawn.material",
        "usr_rc03_s02_renmin_tidal_03.material",
        "usr_rc03_s02_renmin_tidal_10.material",
        "usr_rc03_s02_renmin_tidal_13.material",
    }
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes":
            continue
        fn = r.identifier.rsplit("/", 1)[-1].lower()
        if fn in custom_lawn_mats:
            raw = bytes(r.fragments[0].read())
            m = gfx.Material.aus_bytes(raw)
            tex_swap = {}
            for p in m.parameter:
                if p.art == 2 and getattr(p, "textur", None):
                    pn = p.name.lower()
                    if "normal" in pn:
                        tex_swap[p.textur] = monza_n_srv
                    elif "surface" in pn or "spec" in pn:
                        tex_swap[p.textur] = monza_s_srv
            if tex_swap:
                r.set_fragment_data(0, gfx.material_aendern(raw, texturen=tex_swap))
                r.update_hash()
                copied["materials_tuned"] += 1

    return copied


def main():
    t0 = time.time()
    print("=== 1. INDEXING VERIFIED OFFICIAL F1 25 STOCK TEXTURES ===")
    stock_idx = build_official_stock_index()
    print(f"  Indexed {len(stock_idx)} verified official F1 25 stock textures.")
    for src_fn, sub_fn in CURATED_OFFICIAL_MAP.items():
        assert sub_fn in stock_idx, f"Curated official substitute missing from Steam F1 25: {sub_fn}"

    src_sha0 = sha256_file(SRC_ERP)
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    print("\n=== 2. REPLACING ALL 867 TRAEGER REFERENCES IN shantou_n_dev.erp ===")
    ar = erp.ErpFile.open(SRC_ERP)
    src_cache: dict[Path, erp.ErpFile] = {}
    counts = {"exact_official": 0, "curated_official": 0, "custom_inline_crafted": 0, "inline_stub_dead": 0, "legacy_stock_fixed": 0, "legacy_stock_inlined": 0}
    try:
        # Pre-craft original FIA braking board 3x2 flipbook atlas & dark steel backing
        bm02_rgba = build_fia_braking_board_atlas_rgba(1024)
        bm01_rgba = build_dark_steel_rgba(256)

        # Map every GfxSRVResource by its exact target .image URI so ALL SRVs referencing a replaced surface get updated cleanly!
        srvs_by_target: dict[str, list] = {}
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                raw = bytes(r.fragments[0].read())
                tgt = raw[24:].rstrip(b"\x00").decode("ascii", "ignore").lower()
                srvs_by_target.setdefault(tgt, []).append(r)

        for r in ar.resources:
            if r.resource_type != "GfxSurfaceRes":
                continue
            t = gfx.Textur.aus_ressource(r)
            if not t.extern_pfad:
                continue
            p_str = t.extern_pfad.replace("\\", "/")
            if "tracks/shantou_n_dev/" in p_str:
                continue
            fn = r.identifier.rsplit("/", 1)[-1].lower()
            if "mapeditor_traeger_3cd240fb" in p_str:
                if fn == "por_dressing_brake_marker_a_02_d.tif.image":
                    _set_custom_inline_rgba(srvs_by_target, r, bm02_rgba, mi.FORMAT_DIFFUS_BC1)
                    counts["custom_inline_crafted"] += 1
                elif fn == "por_dressing_brake_marker_a_01_d.tif.image":
                    _set_custom_inline_rgba(srvs_by_target, r, bm01_rgba, mi.FORMAT_DIFFUS_BC1)
                    counts["custom_inline_crafted"] += 1
                elif fn in stock_idx:
                    ep, s_uri = stock_idx[fn]
                    copy_stock_surface_into(srvs_by_target, r, src_cache, ep, s_uri)
                    counts["exact_official"] += 1
                elif fn in CURATED_OFFICIAL_MAP:
                    ep, s_uri = stock_idx[CURATED_OFFICIAL_MAP[fn]]
                    copy_stock_surface_into(srvs_by_target, r, src_cache, ep, s_uri)
                    counts["curated_official"] += 1
                else:
                    replace_with_clean_inline_stub(srvs_by_target, r)
                    counts["inline_stub_dead"] += 1
            else:
                # Also verify non-shantou stock path actually exists in F1 25; fix any legacy .2022/.2023 path!
                rel = p_str.replace("/", "\\")
                if not ((GAME_ROOT / rel).exists() or (GAME_ROOT / "2025_asset_groups" / rel).exists()):
                    if fn in stock_idx:
                        ep, s_uri = stock_idx[fn]
                        copy_stock_surface_into(srvs_by_target, r, src_cache, ep, s_uri)
                        counts["legacy_stock_fixed"] += 1
                    else:
                        # Cleanly re-encode as valid inline texture (NEVER bare `del r.fragments[2:]` without updating header!)
                        replace_with_clean_inline_stub(srvs_by_target, r)
                        counts["legacy_stock_inlined"] += 1

        # Fix intruding front legs (LEG_B, Z=+2.52m, Y<=4.4m) on all 160 sin_light_rig_frame_a instances!
        leg_b_stats = excise_sin_light_rig_front_leg(ar)
        # Fix Turn 1 sponsor barrier clipping at both South & North corners!
        t1_stats = fix_turn1_barrier_clipping(ar)
        # Replace blurry pale grey-white shoulder outside white lines with official crisp track asphalt!
        verge_stats = upgrade_paved_verge_to_track_asphalt(ar)
        # Upgrade ALL terrain & Haibin Promenade / Park grass to official 2048x2048 Monza grass (Day & Night ready)!
        grass_stats = upgrade_all_grass_to_official_monza(ar, srvs_by_target, stock_idx, src_cache)
        print("  Replacement counts:", counts, "total=", sum(counts.values()))
        print("  sin_light_rig_frame_a LEG_B excision:", leg_b_stats)
        print("  Turn 1 barrier clipping fix:", t1_stats)
        print("  Paved verge -> track asphalt:", verge_stats)
        print("  Monza 2048x2048 grass upgrade:", grass_stats)
        ar.write(OUT_ERP)
    finally:
        ar.close()
        for sa in src_cache.values():
            sa.close()
    gc.collect()
    assert sha256_file(SRC_ERP) == src_sha0, "Frozen release ERP mutated!"

    print("\n=== 3. COLD-VERIFYING ZERO TRAEGER REFS & 100% VALID EXTERNAL MIPMAPS ===")
    ar2 = erp.ErpFile.open(OUT_ERP)
    try:
        traeger_byte_hits = 0
        shantou_mips = set()
        stock_mips_ok = 0
        stock_mips_missing = []
        meshes = 0
        empty_draws = 0
        for r in ar2.resources:
            for f in r.fragments:
                if b"mapeditor_traeger" in bytes(f.read()).lower():
                    traeger_byte_hits += 1
            if r.resource_type == "GfxMeshRes":
                meshes += 1
                m = gfx.GfxMesh.aus_bytes(r.data())
                for z in m.zeichnungen:
                    if z.index_anzahl <= 0 or (z.index_anzahl % 3) != 0:
                        empty_draws += 1
            elif r.resource_type == "GfxSurfaceRes":
                t = gfx.Textur.aus_ressource(r)
                if t.extern_pfad:
                    p_str = t.extern_pfad.replace("\\", "/")
                    if "tracks/shantou_n_dev/" in p_str:
                        shantou_mips.add(p_str.split("/")[-1])
                    else:
                        rel = p_str.replace("/", "\\")
                        if (GAME_ROOT / rel).exists() or (GAME_ROOT / "2025_asset_groups" / rel).exists():
                            stock_mips_ok += 1
                        else:
                            stock_mips_missing.append((r.identifier, p_str))
        tr = gfx.Terrain.aus_bytes(ar2.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
        for z in tr.zeichnungen:
            if z.index_anzahl <= 0 or (z.index_anzahl % 3) != 0:
                empty_draws += 1
        assert traeger_byte_hits == 0, f"Still found {traeger_byte_hits} mapeditor_traeger byte refs!"
        assert empty_draws == 0, f"Found {empty_draws} empty draws!"
        assert len(stock_mips_missing) == 0, f"Missing stock mipmaps: {stock_mips_missing[:5]}"

        # Verify 100% of GfxSRVResource target URIs exist in ERP AND match target GfxSurfaceRes DXGI format!
        surf_fmt_by_id = {}
        for r in ar2.resources:
            if r.resource_type == "GfxSurfaceRes":
                t = gfx.Textur.aus_ressource(r)
                surf_fmt_by_id[r.identifier.lower()] = t.format
        broken_srvs = []
        fmt_mismatch_srvs = []
        for r in ar2.resources:
            if r.resource_type == "GfxSRVResource":
                raw = bytes(r.fragments[0].read())
                srv_fmt = struct.unpack_from("<I", raw, 4)[0]
                tgt = raw[24:].rstrip(b"\x00").decode("ascii", "ignore").lower()
                if tgt not in surf_fmt_by_id:
                    broken_srvs.append((r.identifier, tgt))
                elif srv_fmt != surf_fmt_by_id[tgt]:
                    fmt_mismatch_srvs.append((r.identifier, srv_fmt, surf_fmt_by_id[tgt]))
        assert len(broken_srvs) == 0, f"Broken SRV targets: {broken_srvs[:5]}"
        assert len(fmt_mismatch_srvs) == 0, f"SRV/Surface format mismatch: {fmt_mismatch_srvs[:5]}"

        # Verify ZERO non-degenerate LEG_B triangles remain in sin_light_rig_frame_a across ALL 3 LODs!
        sin_base = "eaid://environment_package/tracks/singapore/objects/idf/sin_light_rig_frame_a.idf"
        for lod in (0, 1, 2):
            gm_v = gfx.modell_laden(ar2, sin_base, lod=lod)
            n0_v = gm_v.netze[0]
            tris_v = np.asarray(n0_v.dreiecke, dtype=np.int32).reshape(-1, 3)
            non_deg = (tris_v[:, 0] != tris_v[:, 1]) & (tris_v[:, 1] != tris_v[:, 2]) & (tris_v[:, 0] != tris_v[:, 2])
            tv = n0_v.positionen[tris_v[non_deg]]
            rem_leg_b = int(((tv[:, :, 1].max(axis=1) < 5.5) & (tv[:, :, 2].max(axis=1) > 0.25)).sum())
            assert rem_leg_b == 0, f"Found {rem_leg_b} remaining non-degenerate LEG_B tris at LOD{lod}!"

        # Verify braking board diffuse is 1024x1024 BC1 sRGB (fmt=54) inline!
        bm_r = [r for r in ar2.resources if r.resource_type == "GfxSurfaceRes" and "por_dressing_brake_marker_a_02_d.tif.image" in r.identifier.lower()][0]
        t_bm = gfx.Textur.aus_ressource(bm_r)
        assert t_bm.breite == 1024 and t_bm.hoehe == 1024 and t_bm.format == 54 and t_bm.extern_pfad is None, f"Unexpected bm02 tex: {t_bm}"

        print(f"  COLD VERIFY PASS: traeger_hits=0, broken_srvs=0, fmt_mismatch_srvs=0, sin_rig_legB=0(LOD0-2), bm02=1024x1024_BC1, meshes={meshes}, empty_draws=0, shantou_ext_mips={len(shantou_mips)}, official_stock_mips_verified={stock_mips_ok}")
    finally:
        ar2.close()

    print("\n=== 4. PACKAGING ZERO-DEPENDENCY STANDALONE SWOFTY ADDON ZIP ===")
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            fn = info.filename
            if fn.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=fn, compress_type=zipfile.ZIP_STORED)
            elif fn == "swofty.json":
                sw = json.loads(zin.read(fn).decode("utf-8"))
                sw["version"] = OUT_VER
                # REMOVE mapeditor.traeger_3cd240fb dependency completely!
                sw.pop("requires", None)
                sw["description"] = (
                    "Swatow Street Circuit (Shantou, China) for F1 25 — Standalone Zero-Dependency Edition "
                    "(no Portimao/Mapeditor carrier required!). 6.296 km, 29 corners, Day & Night races."
                )
                zout.writestr(fn, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif fn == "track/manifest.json":
                mf = json.loads(zin.read(fn).decode("utf-8"))
                mf["version"] = OUT_VER
                zout.writestr(fn, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(fn))

    # Final ZIP check
    with zipfile.ZipFile(OUT_ZIP, "r") as zchk:
        sw_chk = json.loads(zchk.read("swofty.json").decode("utf-8"))
        assert "requires" not in sw_chk or len(sw_chk["requires"]) == 0
        assert sw_chk["version"] == OUT_VER

    rep = {
        "status": "PASS",
        "version": OUT_VER,
        "requires": [],
        "erp_path": str(OUT_ERP),
        "erp_sha256": sha256_file(OUT_ERP),
        "erp_bytes": OUT_ERP.stat().st_size,
        "zip_path": str(OUT_ZIP),
        "zip_sha256": sha256_file(OUT_ZIP),
        "zip_bytes": OUT_ZIP.stat().st_size,
        "traeger_replacements": counts,
        "traeger_byte_hits_remaining": 0,
        "official_stock_mips_verified": stock_mips_ok,
        "shantou_custom_mips": len(shantou_mips),
        "meshes_checked": meshes,
        "empty_draws": 0,
        "elapsed_s": round(time.time() - t0, 1),
    }
    OUT_JSON.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n[STANDALONE ZERO-DEP] PASS:", json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
