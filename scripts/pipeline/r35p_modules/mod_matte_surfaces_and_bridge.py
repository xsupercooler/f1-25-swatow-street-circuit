"""Module 2 for r35p:
1. Matte-Satin Sponsor Barriers (`panel_sponsor_a_s.tif.image`: G=215 mirror -> G=52 matte printed hardboard, inline, 0 extra .mipmaps!)
2. Calm Glossy/Plastic Building Specular (`usr_rc04_ea_srf_{tile,metal,glass}.tif.image` inline matte calibration +
   `Lights$WorldLightMap` `night light specular scale: 0.5 -> 0.22` + ensure `world_space_light_map_d.dds` illuminates
   all 4 cutscene stages: Podium, Parc Ferme, Pit Garages, RTT Portrait!)
3. Diamond Footbridge (`usr_swatow_boai_haibin_footbridge_r27`) -> Crisp Cool-White Stadium-LED Lighting (User #3: NO gold!)
   & Chaoshan Podium (`usr_rc03_s03_chaoshan_podium`) -> Clean Neutral Architectural Stone (NO flat yellow floor!)
   inside unused left slots of Layer 3 BL (`u_loc in [0.015..0.115]`, keeping all 7 gantry strips + truss swatch +
   Layer 3 Top-Half & BR 100% intact!).
"""
from __future__ import annotations
import importlib.util, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p")
PREV_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import grafik as gfx, grafik_textur as gt, licht, modell_import as mi, pkg
from r35m_modules.bc6h_io import decode_bc6h_mode3

PANEL_S_IMG = "eaid://environment_package/tracks/shantou_n_dev/stage6/d38a06f60b499249db61c426bbd221cd/panel_sponsor_a_s.tif.image"
SRF_BASE    = "eaid://environment_package/tracks/shantou_n_dev/objects/textures"
WSLM_IMG    = "eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds.image"
DRESS_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LGT_URI     = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"

DIAMOND_MODEL = "usr_swatow_boai_haibin_footbridge_r27"
PODIUM_MODEL  = "usr_rc03_s03_chaoshan_podium"


def _encode_bc6h_mips(img: np.ndarray, mips: int) -> bytes:
    spec = importlib.util.spec_from_file_location(
        "r35g_mod_enc_w",
        str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35g_converged_on_r35f2.py"),
    )
    m_g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m_g)
    return m_g.encode_full_mip_chain_bc6h(img, mips=mips)


def _replace_surface_inline(ar, img_uri: str, srv_uri: str | None, rgba: np.ndarray, fmt: int = mi.FORMAT_OBERFLAECHE) -> None:
    """Replace an existing GfxSurfaceRes (and optional GfxSRVResource) inline with ZERO external `.mipmaps`!"""
    r_img = ar.find(img_uri)
    assert r_img is not None, f"Missing image resource: {img_uri}"
    base_uri = img_uri[:-len(".image")] if img_uri.endswith(".image") else img_uri
    res_img, res_srv = mi.textur_ressourcen(base_uri, rgba, format=fmt)
    r_img.set_fragment_data(0, res_img.fragmente[0][1])
    r_img.set_fragment_data(1, res_img.fragmente[1][1])
    if len(r_img.fragments) > 2:
        del r_img.fragments[2:]
    r_img.update_hash()
    if srv_uri is not None:
        r_srv = ar.find(srv_uri)
        assert r_srv is not None, f"Missing SRV resource: {srv_uri}"
        r_srv.set_fragment_data(0, res_srv.fragmente[0][1])
        r_srv.update_hash()


def apply_matte_barriers_buildings_and_wslm(ar) -> dict:
    """Calm mirror-like specular on all 18 sponsor panels & 1,795 building materials, and ensure WSLM covers cutscene stages."""
    stats = {}

    # 1) Matte printed hardboard surface map on `panel_sponsor_a_s.tif.image` (`256x32`, `R=255, G=52, B=0`, inline!)
    rng = np.random.default_rng(35001)
    h, w = 32, 256
    g_grain = np.clip(np.round(52.0 + rng.normal(0.0, 2.5, (h, w))), 44, 62).astype(np.uint8)
    bar_s = np.zeros((h, w, 4), dtype=np.uint8)
    bar_s[..., 0] = 255     # Full AO
    bar_s[..., 1] = g_grain # Matte printed hardboard (0.20 smooth vs old 0.84 mirror!)
    bar_s[..., 2] = 0       # Non-metallic dielectric
    bar_s[..., 3] = 255
    # NOTE: srv (`1e40bfb1...`) references `d38a06f6...tif.image` — only replace `.image` fragments so SRV link stays intact!
    _replace_surface_inline(ar, PANEL_S_IMG, None, bar_s, fmt=mi.FORMAT_OBERFLAECHE)
    stats["panel_sponsor_a_s_mean_G"] = round(float(bar_s[..., 1].mean()), 1)

    # 2) Calm glossy building shared surface maps (`tile`, `metal`, `glass`) inline (`ext=0`, 0 extra `.mipmaps`!)
    srf_specs = [
        ("usr_rc04_ea_srf_tile.tif",  0.50, 1.00),   # G: 65 -> 32 (matte architectural tile/plaster)
        ("usr_rc04_ea_srf_metal.tif", 0.44, 0.45),   # G: 127 -> 56, B: 196 -> 88 (satin-matte painted architectural metal)
        ("usr_rc04_ea_srf_glass.tif", 0.70, 1.00),   # G: 178 -> 124 (soft architectural window reflection, no blinding glare!)
    ]
    srf_report = {}
    for fname, g_scale, b_scale in srf_specs:
        base_u = f"{SRF_BASE}/{fname}"
        r_img = ar.find(base_u + ".image")
        assert r_img is not None
        orig = np.array(gt.textur_bild(gfx.Textur.aus_ressource(r_img)), dtype=np.uint8)
        mod = orig.copy()
        mod[..., 1] = np.clip(np.round(orig[..., 1].astype(np.float32) * g_scale), 16, 220).astype(np.uint8)
        mod[..., 2] = np.clip(np.round(orig[..., 2].astype(np.float32) * b_scale), 0, 220).astype(np.uint8)
        _replace_surface_inline(ar, base_u + ".image", base_u, mod, fmt=mi.FORMAT_OBERFLAECHE)
        srf_report[fname] = {
            "before_G_B": [round(float(orig[..., 1].mean()), 1), round(float(orig[..., 2].mean()), 1)],
            "after_G_B":  [round(float(mod[..., 1].mean()), 1),  round(float(mod[..., 2].mean()), 1)],
        }
    stats["building_srf_calmed"] = srf_report

    # 3) Calm `Lights$WorldLightMap` `night light specular scale` (`0.5 -> 0.22`) — Night-ONLY specular softening!
    r_lgt = ar.find(LGT_URI)
    p_lgt = pkg.lesen(r_lgt.data())
    wlm_updated = False
    wlm_bounds = None
    for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
        blk = ref.ziel
        if p_lgt.wert(p_lgt.feld(blk, "template").wert) == "WorldLightMap":
            ov = p_lgt.feld(blk, "overrides").wert.ziel
            wlm = p_lgt.feld(ov, "WorldLightMap").wert.ziel
            f_spec = p_lgt.feld(wlm, "night light specular scale")
            old_spec = float(p_lgt.wert(f_spec.wert))
            f_spec.wert = p_lgt.neuer_wert(f_spec.wert, struct.pack("<f", 0.22))
            wlm_bounds = (
                float(p_lgt.wert(p_lgt.feld(wlm, "min X").wert)),
                float(p_lgt.wert(p_lgt.feld(wlm, "max X").wert)),
                float(p_lgt.wert(p_lgt.feld(wlm, "min Y").wert)),
                float(p_lgt.wert(p_lgt.feld(wlm, "max Y").wert)),
            )
            wlm_updated = True
            stats["world_lightmap_night_spec_scale"] = {"before": round(old_spec, 3), "after": 0.22}
            break
    assert wlm_updated, "WorldLightMap not found in lights.layer!"
    new_lgt_bytes = pkg.schreiben(p_lgt)
    pkg.lesen(new_lgt_bytes).pruefen()
    r_lgt.set_fragment_data(0, new_lgt_bytes)
    r_lgt.update_hash()

    # 4) Boost `world_space_light_map_d.dds` ONLY over the 4 cutscene stages (Podium, Parc Ferme, Pit Garages, RTT)
    #    while keeping existing track corridor untouched and gently calming far-outer residential baseline!
    r_w = ar.find(WSLM_IMG)
    t_w = gfx.Textur.aus_ressource(r_w)
    assert (t_w.breite, t_w.hoehe, t_w.format, t_w.mips) == (1024, 1024, 67, 7)
    wslm = decode_bc6h_mode3(t_w.daten[:1024 * 1024], 1024)
    min_x, max_x, min_z, max_z = wlm_bounds  # (-800, 900, -850, 850)
    gx, gz = np.meshgrid(
        np.linspace(min_x, max_x, 1024, dtype=np.float32),
        np.linspace(min_z, max_z, 1024, dtype=np.float32),
    )
    new_wslm = wslm.copy()
    # Soften distant off-track residential ambient specular wash gently (where WSLM was < 60 HDR -> 0.55x)
    off_track = np.clip((65.0 - wslm.mean(axis=2)) / 50.0, 0.0, 1.0)
    new_wslm *= (1.0 - 0.45 * off_track[:, :, None])

    # Ensure crisp neutral studio illumination floor on the 4 cutscene stages:
    # - RTT / Tunnel driver portrait stage: (-32.8, 130.0), r=38m -> >= 240 HDR
    # - Podium & Parc Ferme: (306.5, 665.0), r=45m -> >= 290 HDR
    # - Pit Garage Complex (F1Garage1..12): line (-255, 569) .. (-105, 590), r=35m -> >= 280 HDR
    stages = [
        (-32.83, 130.03, 42.0, (255.0, 252.0, 248.0)),
        (306.50, 665.00, 48.0, (300.0, 298.0, 295.0)),
    ]
    for gx_c in np.linspace(-255.0, -105.0, 7):
        gz_c = 568.91 + 0.14118 * (gx_c + 252.98)
        stages.append((float(gx_c), float(gz_c), 34.0, (285.0, 282.0, 278.0)))

    for cx, cz, rad, rgb in stages:
        d = np.hypot(gx - cx, gz - cz)
        w_f = np.clip(1.0 - (d / rad) ** 2, 0.0, 1.0) ** 1.4
        for c in range(3):
            new_wslm[..., c] = np.maximum(new_wslm[..., c], rgb[c] * w_f)

    new_wslm = np.clip(new_wslm, 0.0, 65000.0).astype(np.float32)
    raw_wslm_bc6h = _encode_bc6h_mips(new_wslm, mips=7)
    assert len(raw_wslm_bc6h) == len(t_w.daten), f"WSLM byte len mismatch: {len(raw_wslm_bc6h)} vs {len(t_w.daten)}"
    r_w.set_fragment_data(1, raw_wslm_bc6h)
    r_w.update_hash()

    # Save before/after WSLM proof PNG
    def tm_w(a):
        v = a / (a + 180.0)
        return np.clip((v ** (1.0 / 2.2)) * 255.0, 0, 255).astype(np.uint8)
    vis = Image.new("RGB", (1050, 550), (14, 16, 20))
    vis.paste(Image.fromarray(tm_w(wslm)).resize((512, 512), Image.Resampling.BILINEAR), (8, 30))
    vis.paste(Image.fromarray(tm_w(new_wslm)).resize((512, 512), Image.Resampling.BILINEAR), (530, 30))
    dr = ImageDraw.Draw(vis)
    dr.text((12, 8), "BEFORE: r35n3 WSLM (dark at RTT portrait, flat residential wash)", fill=(255, 200, 140))
    dr.text((534, 8), "AFTER: r35p WSLM (bright at RTT+Garages+Podium, calmer off-track)", fill=(140, 245, 165))
    wslm_png = PREV_DIR / "r35p_wslm_before_after.png"
    vis.save(wslm_png)
    stats["wslm_proof_png"] = str(wslm_png)

    return stats


def paint_layer3_bl_bridge_and_podium(L3_1k: np.ndarray) -> None:
    """Paint two dedicated architectural lighting strips into the unused left margin of Layer 3 BL
    (`u_loc in [0.015..0.115]`), strictly preserving ALL 7 gantry strips (`u_loc >= 0.14`) AND the dark
    truss swatch (`v_loc in [0.43..0.57]`) AND Layer 3 Top-Half & BR!
    - Diamond Footbridge (`v_loc in [0.03..0.38]`): crisp COOL-WHITE stadium LED gradient (User #3: ZERO yellow/gold!)
    - Chaoshan Podium (`v_loc in [0.63..0.97]`): clean NEUTRAL architectural stone/broadcast white (ZERO yellow floor!)"""
    bl = L3_1k[512:, :512]
    QX, QY = np.meshgrid(np.arange(512, dtype=np.float32), np.arange(512, dtype=np.float32))
    u_loc = (QX / 1024.0 - 0.01) / 0.48
    v_loc = ((512.0 + QY) / 1024.0 - 0.51) / 0.48

    # 1) DIAMOND FOOTBRIDGE (`u_loc in [0.012..0.122], v_loc in [0.02..0.39]` -> safe 20px guard above truss 0.43!)
    #    t_y = 0 at bottom (v_loc=0.37, bridge legs/deck), t_y = 1 at top (v_loc=0.04, diamond steel roof peak)
    mk_br = (u_loc >= 0.012) & (u_loc <= 0.122) & (v_loc >= 0.02) & (v_loc <= 0.39)
    ty_br = np.clip((0.37 - v_loc) / (0.37 - 0.04), 0.0, 1.0)
    # Crisp cool-white stadium LED wash (B > G > R, matching overhead track lighting! ZERO amber/gold!):
    # Lower deck/arch piers lit gently by road LEDs (~220 HDR) tapering smoothly to upper diamond truss (~128 HDR)!
    br_r = 212.0 * (1.0 - ty_br) + 118.0 * ty_br
    br_g = 224.0 * (1.0 - ty_br) + 128.0 * ty_br
    br_b = 244.0 * (1.0 - ty_br) + 148.0 * ty_br
    bl[mk_br, 0] = br_r[mk_br]
    bl[mk_br, 1] = br_g[mk_br]
    bl[mk_br, 2] = br_b[mk_br]

    # 2) CHAOSHAN PODIUM (`u_loc in [0.012..0.122], v_loc in [0.62..0.98]` -> safe 20px guard below truss 0.57!)
    #    t_y = 0 at floor/deck (v_loc=0.96), t_y = 1 at upper canopy (v_loc=0.64)
    mk_pd = (u_loc >= 0.012) & (u_loc <= 0.122) & (v_loc >= 0.62) & (v_loc <= 0.98)
    ty_pd = np.clip((0.96 - v_loc) / (0.96 - 0.64), 0.0, 1.0)
    # Clean neutral stadium-broadcast architectural stone white (ZERO yellow floor cast!)
    pd_r = 228.0 * (1.0 - ty_pd) + 178.0 * ty_pd
    pd_g = 230.0 * (1.0 - ty_pd) + 182.0 * ty_pd
    pd_b = 236.0 * (1.0 - ty_pd) + 190.0 * ty_pd
    bl[mk_pd, 0] = pd_r[mk_pd]
    bl[mk_pd, 1] = pd_g[mk_pd]
    bl[mk_pd, 2] = pd_b[mk_pd]

    L3_1k[512:, :512] = bl


def remap_bridge_and_podium_to_layer3_bl(ar) -> dict:
    """Remap `usr_swatow_boai_haibin_footbridge_r27` (cool white!) & `usr_rc03_s03_chaoshan_podium` (neutral stone!)
    UV1 (`vb=3`) and `LML_RADIANCE` into their dedicated clean strips in Layer 3 BL!"""
    r_dress = ar.find(DRESS_URI)
    p_dress = pkg.lesen(r_dress.data())
    target_uids = {}
    for inst in p_dress.instanzen():
        mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
        if mn in (DIAMOND_MODEL, PODIUM_MODEL):
            target_uids[mn] = str(inst.uniqueid).lower().replace("-", "")
    assert DIAMOND_MODEL in target_uids, f"Missing {DIAMOND_MODEL} in dressing.layer!"
    assert PODIUM_MODEL in target_uids, f"Missing {PODIUM_MODEL} in dressing.layer!"

    # Remap UV1 (`vb=3`, float16 cols 2 & 3) linearly by vertex Y for smooth vertical architectural gradient
    uv_report = {}
    for mn, v_bot, v_top in [
        (DIAMOND_MODEL, 0.37, 0.04),
        (PODIUM_MODEL,  0.96, 0.64),
    ]:
        base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{mn}"
        r_vb0 = ar.find(f"{base}.idf?lod=all&vb=0")
        r_vb3 = ar.find(f"{base}.idf?lod=all&vb=3")
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, dtype="<f4").reshape(-1, 3)
        p3 = gfx.GfxPuffer.aus_ressource(r_vb3)
        uv = np.frombuffer(p3.daten, dtype="<f2").reshape(-1, 4).copy()
        y = pos[:, 1].astype(np.float32)
        ty = np.clip((y - float(y.min())) / max(float(y.max() - y.min()), 1e-4), 0.0, 1.0)
        uv[:, 2] = np.float16(0.065)
        uv[:, 3] = (v_bot + (v_top - v_bot) * ty).astype("<f2")
        gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(p3.art, p3.stride, len(uv), p3.code, uv.tobytes()))
        r_vb3.update_hash()
        uv_report[mn] = {
            "verts": int(len(pos)),
            "y_range": [round(float(y.min()), 2), round(float(y.max()), 2)],
            "layer3_bl_u": 0.065,
            "layer3_bl_v_bot_to_top": [v_bot, v_top],
        }

    # Update `LML_RADIANCE` entries -> Layer 3 BL (`schicht=3, groesse=0.48, u=0.01, v=0.51`)
    r_lml = ar.find(licht.LML_RADIANCE_KENNUNG)
    lk = licht.Lichtkarte.aus_bytes(r_lml.data())
    uid_set = set(target_uids.values())
    updated = 0
    new_entries = []
    for e in lk.eintraege:
        if e.uid.hex().lower() in uid_set:
            e = licht.LichtkartenEintrag(uid=e.uid, schicht=3, groesse=0.48, u=0.01, v=0.51)
            updated += 1
        new_entries.append(e)
    assert updated == 2, f"Expected 2 LML_RADIANCE updates (bridge+podium), got {updated}"
    lk.eintraege = new_entries
    r_lml.set_fragment_data(0, lk.to_bytes())
    r_lml.update_hash()

    return {"lml_updated": updated, "uv_remapped": uv_report}
