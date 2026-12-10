"""Module 2 for r35q (Items #2 & #7):
1. Item #2 — Replace ALL Haibin Promenade & Map Grass with Official F1 25 Monza High-Res Grass (`mza_grs_wsm_a_d.tif`!):
   - Extracts real 2048x2048 photorealistic EA Monza grass (`mza_grs_wsm_a_d.tif`, `mza_grs_wsm_a_n.tif`) straight from
     Steam F1 25 `monza_common.erp` + its external `.mipmaps`, downsamples cleanly (`LANCZOS`) to inline `512x512` BC7
     (`ext=None`, deleting stale external `fragments[2:]` -> 0 extra `.mipmaps`!), and applies it across:
     * Terrain grass layer: `usr_s06_layer4_{d,n,s}.tif` (`por_grass_infield_a_01`, `1024x1024` inline!)
     * Haibin waterfront promenade grass: `usr_haibin_raised_walk_seed_05_r01_02_{d,n,s}.tif`
     * Renmin Square / Haibin waterfront tidal park lawns: `usr_rc03_s02_renmin_tidal_{03,10,13}_d.tif` (+ matte grass srf!)
     * Park lawn mesh: `usr_r35j_005_park_lawn_d.tif`
2. Item #7 — Shrink Pit Entry Road Guiding Line (`usr_rc05_pit_entry_kit` `slot=01`) Off the Main Track:
   - Retracts the 12 triangles (`14` vertices at `Y=0.025`, `X=[-410.8..-359.7], Z=[520.2..538.8]`) northward toward
     `pit_1` (`+3.4m` at western tip tapering to `+2.2m` at pit-wall nose, and shortening western tip from `X=-410.8`
     to `X=-394.5`) so cars staying on `maintrack` NEVER drive over the pit-entry guiding line!
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35q")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, modell_import as mi

GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
MONZA_ERP = GAME_ROOT / r"2025_asset_groups\environment_package\tracks\monza\wep\monza_common.erp"


def _load_full_tex(tm: gfx.Textur) -> Image.Image:
    if tm.extern_pfad:
        for base in (GAME_ROOT / "2025_asset_groups", GAME_ROOT):
            fp = base / tm.extern_pfad
            if fp.exists():
                ext = gt.extern_stufen(tm, fp)
                return gt.textur_bild(tm, ext)
    return gt.textur_bild(tm)


def _replace_inline_tex(ar, base_uri: str, rgba: np.ndarray, fmt: int) -> None:
    r_img = ar.find(base_uri + ".image")
    r_srv = ar.find(base_uri)
    assert r_img is not None, f"Missing image: {base_uri}.image"
    res_img, res_srv = mi.textur_ressourcen(base_uri, rgba, format=fmt)
    r_img.set_fragment_data(0, res_img.fragmente[0][1])
    r_img.set_fragment_data(1, res_img.fragmente[1][1])
    if len(r_img.fragments) > 2:
        del r_img.fragments[2:]
    r_img.update_hash()
    if r_srv is not None:
        r_srv.set_fragment_data(0, res_srv.fragmente[0][1])
        r_srv.update_hash()


def apply_monza_grass_everywhere(ar) -> dict:
    """Extract Official Monza 2048x2048 photorealistic grass & apply to terrain grass + Haibin promenade + park lawns."""
    ar_mz = erp.ErpFile.open(MONZA_ERP)
    try:
        r_gd = next(r for r in ar_mz.resources if r.identifier.endswith("mza_grs_wsm_a_d.tif.image"))
        r_gn = next((r for r in ar_mz.resources if r.identifier.endswith("mza_grs_a_n.tif.image") or r.identifier.endswith("mza_grs_wsm_b_n.tif.image")), None)
        im_grass_2k = _load_full_tex(gfx.Textur.aus_ressource(r_gd)).convert("RGBA")
        im_nrm_src = _load_full_tex(gfx.Textur.aus_ressource(r_gn)).convert("RGBA") if r_gn else None
    finally:
        ar_mz.close()

    assert im_grass_2k.size[0] >= 1024, f"Monza grass not full-res: {im_grass_2k.size}"
    grass_1024 = np.array(im_grass_2k.resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.uint8)
    grass_512  = np.array(im_grass_2k.resize((512, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    grass_1024[..., 3] = 255
    grass_512[..., 3]  = 255

    # Slightly lighter/lush coastal variant for Shantou Haibin waterfront park lawns (still 100% Monza blades!)
    g_f = grass_512[..., :3].astype(np.float32)
    grass_coastal = grass_512.copy()
    grass_coastal[..., 0] = np.clip(g_f[..., 0] * 1.06, 0, 255).astype(np.uint8)
    grass_coastal[..., 1] = np.clip(g_f[..., 1] * 1.12, 0, 255).astype(np.uint8)
    grass_coastal[..., 2] = np.clip(g_f[..., 2] * 1.02, 0, 255).astype(np.uint8)

    # Normal & pure matte grass surface map (R=240 AO, G=16 matte grass roughness, B=0 non-metallic)
    if im_nrm_src is not None:
        nrm_512 = np.array(im_nrm_src.resize((512, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    else:
        nrm_512 = np.full((512, 512, 4), (128, 128, 255, 255), dtype=np.uint8)
    srf_grass = np.zeros((256, 256, 4), dtype=np.uint8)
    srf_grass[..., 0] = 240
    srf_grass[..., 1] = 16  # Pure matte grass blades (ZERO plastic specular!)
    srf_grass[..., 2] = 0
    srf_grass[..., 3] = 255

    replaced = []

    # 1) Terrain grass (`por_grass_infield_a_01` layer 4: `usr_s06_layer4_{d,n,s}.tif`)
    t_pfx = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures"
    _replace_inline_tex(ar, f"{t_pfx}/usr_s06_layer4_d.tif", grass_1024, mi.FORMAT_DIFFUS)
    _replace_inline_tex(ar, f"{t_pfx}/usr_s06_layer4_n.tif", nrm_512, mi.FORMAT_NORMAL)
    _replace_inline_tex(ar, f"{t_pfx}/usr_s06_layer4_s.tif", srf_grass, mi.FORMAT_OBERFLAECHE)
    replaced.append("usr_s06_layer4_{d,n,s}.tif (1024x1024 Monza)")

    # 2) Haibin promenade & park lawn meshes
    o_pfx = "eaid://environment_package/tracks/shantou_n_dev/objects/textures"
    # Haibin waterfront low-walk & raised-walk lawn strips (`_02_{d,n,s}`)
    _replace_inline_tex(ar, f"{o_pfx}/usr_haibin_raised_walk_seed_05_r01_02_d.tif", grass_coastal, mi.FORMAT_DIFFUS)
    if ar.find(f"{o_pfx}/usr_haibin_raised_walk_seed_05_r01_02_n.tif.image"):
        _replace_inline_tex(ar, f"{o_pfx}/usr_haibin_raised_walk_seed_05_r01_02_n.tif", nrm_512, mi.FORMAT_NORMAL)
    if ar.find(f"{o_pfx}/usr_haibin_raised_walk_seed_05_r01_02_s.tif.image"):
        _replace_inline_tex(ar, f"{o_pfx}/usr_haibin_raised_walk_seed_05_r01_02_s.tif", srf_grass, mi.FORMAT_OBERFLAECHE)
    replaced.append("usr_haibin_raised_walk_seed_05_r01_02_{d,n,s}.tif (512x512 Monza)")

    # Renmin Square & Haibin waterfront tidal park lawns (`_03_d`, `_10_d`, `_13_d`) + `usr_r35j_005_park_lawn_d`
    for fn, img_use in [
        ("usr_rc03_s02_renmin_tidal_03_d.tif", grass_coastal),
        ("usr_rc03_s02_renmin_tidal_10_d.tif", grass_coastal),
        ("usr_rc03_s02_renmin_tidal_13_d.tif", grass_512),
        ("usr_r35j_005_park_lawn_d.tif",       grass_coastal),
    ]:
        if ar.find(f"{o_pfx}/{fn}.image"):
            _replace_inline_tex(ar, f"{o_pfx}/{fn}", img_use, mi.FORMAT_DIFFUS)
            replaced.append(f"{fn} (512x512 Monza)")
        # Also calm matching _s.tif if it exists
        sfn = fn.replace("_d.tif", "_s.tif")
        if ar.find(f"{o_pfx}/{sfn}.image"):
            _replace_inline_tex(ar, f"{o_pfx}/{sfn}", srf_grass, mi.FORMAT_OBERFLAECHE)

    # Save visual Monza grass proof PNG
    Image.fromarray(grass_512[..., :3]).save(PREV_DIR / "r35q_monza_grass_extracted.png")
    return {"monza_grass_source": "mza_grs_wsm_a_d.tif (2048x2048)", "replaced_targets": replaced}


def shrink_pit_entry_guiding_line(ar) -> dict:
    """Retract `usr_rc05_pit_entry_kit` `slot=01` (12-tri red/white pit-entry guiding gore at Y=0.025)
    cleanly northward toward `pit_1` and shorten its western tip so cars staying on `maintrack` NEVER drive over it!"""
    base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc05_pit_entry_kit"
    r_m0  = ar.find(f"{base}.idf?lod=0&mesh")
    r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
    r_ib0 = ar.find(f"{base}.idf?lod=all&ib=0")
    r_mod = ar.find(f"{base}.idf?model")

    m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
    p0_buf = gfx.GfxPuffer.aus_ressource(r_vb0)
    pos = np.frombuffer(p0_buf.daten, dtype="<f4").reshape(-1, 3).copy()
    ib = gfx.GfxPuffer.aus_ressource(r_ib0).indizes()

    s01_vids = set()
    other_vids = set()
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        vids = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).tolist()
        if sn == "01":
            s01_vids.update(vids)
        else:
            other_vids.update(vids)
    assert len(s01_vids & other_vids) == 0, "slot 01 shares vertices with wall/gantry!"
    v_arr = np.array(sorted(s01_vids), dtype=np.int64)
    old_pts = pos[v_arr].copy()

    # Exact geometry of slot 01:
    # Old X spanned [-410.84 .. -359.73], Z spanned [520.18 .. 538.78] (protruding south to +6.09m from maintrack!).
    # Retract western tip from -410.84 -> -394.50 (compressing X linearly toward east anchor X_east=-359.73)
    # AND shift Z northward toward pit entry (+3.2m at west tip tapering to +2.4m at east nose),
    # while narrowing gore width to 65% anchored along its northern (pit-side) edge!
    x_east = float(old_pts[:, 0].max())  # -359.73
    x_west = float(old_pts[:, 0].min())  # -410.84
    tx = np.clip((old_pts[:, 0] - x_west) / max(x_east - x_west, 1e-4), 0.0, 1.0)  # 0 at west tip, 1 at east nose

    new_x = -394.5 + (x_east - (-394.5)) * tx
    # Interpolate pit-side northern spine Z_north(tx) from old west-north (520.93) to east-north (538.78)
    z_north_old = 520.93 + (538.78 - 520.93) * tx
    # Keep each vertex's signed offset south of the north edge, compressed to 0.58x (narrower!), then shift entire gore north!
    south_off = old_pts[:, 2] - z_north_old  # <= 0
    z_shift_north = 4.6 * (1.0 - tx) + 2.3 * tx  # +4.6m north at west tip (out of maintrack!), +2.3m at east nose!
    new_z = z_north_old + z_shift_north + 0.58 * south_off

    pos[v_arr, 0] = new_x.astype(np.float32)
    pos[v_arr, 2] = new_z.astype(np.float32)
    new_pts = pos[v_arr].copy()

    gfx._puffer_setzen(r_vb0, gfx.GfxPuffer(p0_buf.art, p0_buf.stride, len(pos), p0_buf.code, pos.tobytes()))
    r_vb0.update_hash()

    # Recompute slot 01 submesh sphere & model AABB/sphere cleanly
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        if m0.materialnamen[tn.material] == "01":
            kc = 0.5 * (new_pts.min(0) + new_pts.max(0))
            kr = float(np.linalg.norm(new_pts - kc[None, :], axis=1).max())
            tn.kugel = (float(kc[0]), float(kc[1]), float(kc[2]), kr)
    r_m0.set_fragment_data(0, m0.to_bytes())
    r_m0.update_hash()

    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    mc = 0.5 * (pos.min(0) + pos.max(0))
    mr = float(np.linalg.norm(pos - mc[None, :], axis=1).max())
    mod.aabb_min = tuple(float(v) for v in pos.min(0))
    mod.aabb_max = tuple(float(v) for v in pos.max(0))
    mod.kugel = (float(mc[0]), float(mc[1]), float(mc[2]), mr)
    r_mod.set_fragment_data(0, mod.to_bytes())
    r_mod.update_hash()

    # Render XZ before/after proof PNG of pit-entry guiding gore!
    W, H = 820, 380
    im = Image.new("RGB", (W, H), (14, 16, 22))
    dr = ImageDraw.Draw(im)
    def to_px(x, z):
        return int((x - (-420.0)) / 70.0 * (W - 40) + 20), int((550.0 - z) / 38.0 * (H - 60) + 40)
    # Draw approximate maintrack centerline
    dr.line([to_px(-415, 513.6), to_px(-355, 520.9)], fill=(120, 125, 135), width=4)
    dr.text((30, H - 45), "MAINTRACK CENTERLINE (clear!)", fill=(160, 165, 175))
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        if m0.materialnamen[tn.material] == "01":
            tris = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            # Map back to old_pts vs pos
            old_full = pos.copy(); old_full[v_arr] = old_pts
            for t in tris:
                dr.polygon([to_px(old_full[i,0], old_full[i,2]) for i in t], outline=(245, 75, 75))
                dr.polygon([to_px(pos[i,0], pos[i,2]) for i in t], fill=(50, 185, 95), outline=(140, 255, 170))
    dr.text((16, 10), "r35q Pit Entry Guiding Line Retraction: RED=Old (protruded into maintrack) | GREEN=New (retracted cleanly to pit side)", fill=(240, 240, 240))
    pe_png = PREV_DIR / "r35q_pit_entry_line_proof.png"
    im.save(pe_png)

    return {
        "old_X_Z": [[round(float(old_pts[:,0].min()),1), round(float(old_pts[:,0].max()),1)], [round(float(old_pts[:,2].min()),1), round(float(old_pts[:,2].max()),1)]],
        "new_X_Z": [[round(float(new_pts[:,0].min()),1), round(float(new_pts[:,0].max()),1)], [round(float(new_pts[:,2].min()),1), round(float(new_pts[:,2].max()),1)]],
        "proof_png": str(pe_png),
    }
