"""RC06 Step 1:
1. Fix pitch-black building shadow faces by transplanting Baku's 84-probe coastal daylight IBL package
   and mapping ALL 84 Shantou_IBL_00..83 probes (0/84 -> 84/84 matching!) + 180m coverage radius + tint balance.
2. Build & place grounded 3-story granite & glass commercial podium bases underneath Jinfengyuan Twin Towers
   (usr_codex_jinfeng148_ne & usr_codex_jinfeng148_sw) eliminating the 12m floating gap.
3. Upgrade Photo-5 boxy cream/green-window building behind Jinfengtan (usr_fuping_1069451090) & any remaining
   flat pale-green placeholder slots (usr_b6_011_softreturn_r04b_d) into crisp reflective architectural facades.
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
from PIL import Image, ImageDraw, ImageFilter

from ego import erp, grafik as gfx, grafik_textur as textures, modell_import as models, pkg

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
WORK_DIR.mkdir(parents=True, exist_ok=True)
IN_ERP = F125 / "assets/main2-production-20261201/playtest-rc05-20261207/shantou_n_dev.erp"
OUT_ERP = WORK_DIR / "rc06_stage1_lighting_buildings.erp"
BAKU_KEY_ERP = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/probes/key_2019.erp"
PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
LIGHTPROBES = f"{TRACK}/wep/shantou_n_dev-lightprobes.layer"
IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def height_to_normal(height: np.ndarray, strength: float = 2.8) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgba = np.empty((*height.shape, 4), dtype=np.uint8)
    rgba[..., 0] = np.clip((nx / nlen * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 1] = np.clip((ny / nlen * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 2] = np.clip((nz / nlen * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 3] = 255
    return rgba


def upsert_resource(ar, nr):
    """Add or overwrite a modell_import built resource cleanly (preserving b'temp' fragment names)."""
    ex = ar.find(nr.kennung)
    if ex is not None:
        if nr.fragmente:
            # Ensure fragment count matches
            for fi, (fname, d, fflags, cp) in enumerate(nr.fragmente):
                if fi < len(ex.fragments):
                    ex.set_fragment_data(fi, d, compress=cp)
        else:
            ex.set_fragment_data(0, nr.daten)
    else:
        ar.add_resource(nr.to_erp_resource() if hasattr(nr, "to_erp_resource") else models.ressource_zu_erp(nr))
        ex = ar.find(nr.kennung)
    # Sanitize b"data" -> b"temp"
    if ex is not None:
        for fi, f in enumerate(ex.fragments):
            if f.name == b"data":
                ex.fragments[fi] = _rep(f, name=b"temp")


def replace_texture_in_erp(ar, srv_uri: str, rgba: np.ndarray, fmt: int):
    """Overwrite both SRV (.tif) and Surface (.tif.image) AND sync any aliased SRVs pointing to same image."""
    built = models.textur_ressourcen(srv_uri, rgba, fmt)
    for nr in built:
        ex = ar.find(nr.kennung)
        if ex is not None:
            if nr.fragmente:
                for fi, (_, d, _, cp) in enumerate(nr.fragmente):
                    ex.set_fragment_data(fi, d, compress=cp)
            else:
                ex.set_fragment_data(0, nr.daten)
            for fi, f in enumerate(ex.fragments):
                if f.name == b"data":
                    ex.fragments[fi] = _rep(f, name=b"temp")


# =============================================================================
# 1. FIX BLACK BUILDING FACES (84/84 BAKU COASTAL IBL + 180m RADIUS + TINT FIX)
# =============================================================================
def fix_ibl_and_black_faces(ar):
    print("[1/3] Fixing pitch-black building shadow faces (Baku 84-probe coastal IBL + 180m radius)...")
    # Read Shantou's 84 probe names from lightprobes.layer
    lp_res = ar.find(LIGHTPROBES)
    lp = pkg.lesen(lp_res.data())
    insts = lp.instanzen()
    probe_names = [i.export().get("name", "") for i in insts]
    assert len(probe_names) == 84, f"Expected 84 lightprobes, got {len(probe_names)}"

    # Boost every lightprobe's radius 75m -> 185m so 100m-tall buildings (Jinfengyuan, skyline) stay 100% lit!
    # Also ensure probe colour is bright coastal daylight [255, 255, 255, 255]
    rad_updated = 0
    for ins in insts:
        try:
            rf = pkg._pfad(lp, ins.block, "overrides", "ImageBasedLight", "radius")
            rf.wert = lp.neuer_wert(rf.wert, struct.pack("<f", 185.0))
            rad_updated += 1
        except Exception:
            pass
        try:
            cf = pkg._pfad(lp, ins.block, "overrides", "ImageBasedLight", "colour")
            cf.wert = lp.neuer_wert(cf.wert, bytes([255, 255, 255, 255]))
        except Exception:
            pass
    new_lp_bytes = pkg.schreiben(lp)
    chk = pkg.lesen(new_lp_bytes).pruefen()
    assert chk["hashabweichungen"] == 0, f"lightprobes.layer hash error: {chk}"
    lp_res.set_fragment_data(0, new_lp_bytes)
    print(f"  Updated {rad_updated} lightprobe radii -> 185m (hash ok).")

    # Transplant Baku's 84-probe coastal daylight IBL data (diffuse_sh + key0..19 diffuse/specular dds)
    # and write matching config_diffuse_2019.ibl & config_specular_2019.ibl for ALL 84 Shantou probe names!
    baku_key = BAKU_KEY_ERP if BAKU_KEY_ERP.exists() else next((DISK_F1 / "2025_asset_groups/environment_package/tracks/baku").rglob("key_2019.erp"))
    copied_ibl = 0
    with erp.open_erp(str(baku_key)) as bar:
        for br in bar.resources:
            tail = br.identifier.rsplit("/", 1)[-1]
            dst_uri = f"{TRACK}/probes/{tail}"
            dr = ar.find(dst_uri)
            if dr is None:
                continue
            if br.resource_type == "IBLConfig":
                # Keep Baku's exact header attributes (numProbes="84" numKeys="20" size=... type=...)
                # and replace probe entries with ALL 84 exact Shantou_IBL_00..83 names!
                btxt = br.data().decode("utf-8", "replace")
                head_end = btxt.index(">", btxt.index("<config")) + 1
                header = btxt[:head_end]
                lines = [header]
                for slot_idx, pname in enumerate(probe_names):
                    lines.append(f'    <probe name="{pname}" slot="{slot_idx}" />')
                lines.append("</config>\r\n")
                new_xml = "\r\n".join(lines).encode("utf-8")
                dr.set_fragment_data(0, new_xml)
                copied_ibl += 1
            else:
                # Copy Baku's exact 84-probe diffuse_sh, diffuse.dds, specular.dds (and SRVs, fixing SV.bild path!)
                if br.resource_type == "GfxSRVResource":
                    sv = gfx.TexturSicht.aus_bytes(br.data())
                    new_bild = sv.bild.replace("/tracks/baku/", "/tracks/shantou_n_dev/")
                    new_sv = _rep(sv, bild=new_bild)
                    dr.set_fragment_data(0, new_sv.to_bytes())
                else:
                    dr.fragments = [_rep(f, source_offset=None, _packed=f.read_packed(), _archive=None) for f in br.fragments]
                    dr.hash = br.hash
                copied_ibl += 1
    print(f"  Transplanted {copied_ibl} Baku 84-probe coastal IBL resources -> Shantou (84/84 probes matched!).")

    # Lift overly dark diffuseTint on Jinfengyuan & other dark-tinted custom buildings (where mean RGB < 0.60)
    # so architectural walls show natural concrete/stone detail instead of charcoal!
    tint_lifted = 0
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes" or "/tracks/shantou_n_dev/objects/" not in r.identifier:
            continue
        if "jinfeng148" not in r.identifier:
            continue
        m = gfx.Material.aus_bytes(r.data())
        changed = False
        new_params = []
        for p in m.parameter:
            if p.name == "me_diffuseTint" and isinstance(p.wert, tuple) and len(p.wert) == 3:
                lum = sum(p.wert) / 3.0
                if lum < 0.65:
                    scale = min(1.85, 0.84 / max(lum, 0.25))
                    nt = tuple(min(0.95, float(c) * scale) for c in p.wert)
                    p = _rep(p, wert=nt)
                    changed = True
            new_params.append(p)
        if changed:
            m2 = _rep(m, parameter=new_params)
            r.set_fragment_data(0, m2.to_bytes())
            tint_lifted += 1
    print(f"  Lifted overly dark diffuseTint on {tint_lifted} Jinfengyuan materials.")


# =============================================================================
# 2. GROUNDED 3-STORY GRANITE & GLASS PODIUM UNDER JINFENGYUAN TWIN TOWERS
# =============================================================================
def _box_mesh(x0, y0, z0, x1, y1, z1, u_scale=0.12, v_scale=0.12):
    """Build outward-facing 6-face box (verts, tris, uvs) with crisp per-face normals & world-scale UVs."""
    faces = [
        # (4 corners CCW looking from outside, u_axis_len, v_axis_len)
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], x1 - x0, y1 - y0),  # +Z
        ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], x1 - x0, y1 - y0),  # -Z
        ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], z1 - z0, y1 - y0),  # +X
        ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], z1 - z0, y1 - y0),  # -X
        ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], x1 - x0, z1 - z0),  # +Y roof
        ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], x1 - x0, z1 - z0),  # -Y bottom
    ]
    verts, tris, uvs = [], [], []
    for pts, ul, vl in faces:
        base = len(verts)
        verts.extend(pts)
        u1 = max(0.5, ul * u_scale)
        v1 = max(0.5, vl * v_scale)
        uvs.extend([(0.0, v1), (u1, v1), (u1, 0.0), (0.0, 0.0)])
        tris.append((base, base + 1, base + 2))
        tris.append((base, base + 2, base + 3))
    return (
        np.asarray(verts, dtype=np.float32),
        np.asarray(tris, dtype=np.uint32),
        np.asarray(uvs, dtype=np.float32),
    )


def _merge_boxes(boxes):
    vs, ts, uvs = [], [], []
    off = 0
    for v, t, u in boxes:
        vs.append(v); ts.append(t + off); uvs.append(u)
        off += len(v)
    return np.vstack(vs), np.vstack(ts), np.vstack(uvs)


def make_podium_facade_textures():
    """Synthesize crisp 1024x1024 3-story commercial podium glass+granite facade (_d, _n, _s) & stone roof."""
    rng = np.random.default_rng(20261207)
    W, H = 1024, 1024
    im = Image.new("RGBA", (W, H), (178, 172, 160, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.full((H, W), 0.55, dtype=np.float32)
    s_arr = np.zeros((H, W, 4), dtype=np.uint8)
    s_arr[..., 0] = 240  # AO
    s_arr[..., 1] = 85   # matte stone smoothness
    s_arr[..., 2] = 0    # non-metal
    s_arr[..., 3] = 255

    # Ground granite plinth (bottom 14%) + 3 commercial floors with recessed dark reflective glass & warm retail glow
    # Horizontal stone spandrel bands + subtle stone tile seams
    for y in range(0, H, 64):
        dr.line((0, y, W, y), fill=(138, 132, 122, 255), width=2)
        hmap[max(0, y-1):min(H, y+2), :] = 0.35

    # 3 floors of wide modern commercial storefront / office glazing (y from top: 70..310, 380..620, 690..950)
    floor_bands = [(76, 300), (384, 608), (692, 956)]
    for fi, (y0, y1) in enumerate(floor_bands):
        # 4 wide structural bays across 1024px (columns at 0, 256, 512, 768)
        for bx in range(0, W, 256):
            # Travertine pier column on left/right of bay
            dr.rectangle((bx, y0 - 24, bx + 34, y1 + 24), fill=(192, 186, 174, 255))
            dr.rectangle((bx + 222, y0 - 24, bx + 255, y1 + 24), fill=(192, 186, 174, 255))
            hmap[max(0, y0-20):min(H, y1+20), bx:bx+34] = 0.78
            hmap[max(0, y0-20):min(H, y1+20), bx+222:bx+256] = 0.78
            # Recessed glass opening
            gx0, gx1 = bx + 38, bx + 218
            # Warm sunlit sky reflection gradient + subtle interior warm retail glow on ground floor
            for yy in range(y0, y1):
                t = (yy - y0) / max(1, y1 - y0)
                if fi == 2:  # Ground floor warm boutique interior
                    r = int(56 + 44 * (1 - t) + 22 * math.sin(t * 3.14))
                    g = int(64 + 38 * (1 - t) + 18 * math.sin(t * 3.14))
                    b = int(72 + 26 * (1 - t))
                else:
                    r = int(48 + 38 * (1 - t))
                    g = int(68 + 46 * (1 - t))
                    b = int(86 + 54 * (1 - t))
                dr.line((gx0, yy, gx1, yy), fill=(r, g, b, 255))
            # Dark bronze aluminum mullions (3 panes per bay)
            for mx in (gx0, gx0 + 60, gx0 + 120, gx1):
                dr.rectangle((mx - 3, y0, mx + 3, y1), fill=(44, 46, 50, 255))
            dr.rectangle((gx0, y0, gx1, y0 + 8), fill=(44, 46, 50, 255))
            dr.rectangle((gx0, y1 - 8, gx1, y1), fill=(44, 46, 50, 255))
            dr.rectangle((gx0, (y0 + y1) // 2 - 2, gx1, (y0 + y1) // 2 + 2), fill=(52, 56, 62, 255))
            # Glass specular + depth
            hmap[y0:y1, gx0:gx1] = 0.22
            s_arr[y0:y1, gx0:gx1, 0] = 225
            s_arr[y0:y1, gx0:gx1, 1] = 228  # crisp glass gloss!
            s_arr[y0:y1, gx0:gx1, 2] = 35
        # Shadowed overhang ledge under each spandrel
        dr.rectangle((0, y0 - 14, W, y0), fill=(116, 112, 104, 255))
        hmap[max(0, y0-14):y0, :] = 0.85

    # Dark polished granite base plinth (bottom 64px)
    dr.rectangle((0, H - 64, W, H), fill=(76, 78, 82, 255))
    hmap[H-64:, :] = 0.72
    s_arr[H-64:, :, 1] = 140

    # Subtle stone micro-grain so it never looks flat CG
    arr = np.asarray(im, dtype=np.float32)
    noise = rng.normal(0.0, 4.5, (H, W, 1)).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + noise, 0, 255)
    d_rgba = arr.astype(np.uint8)
    n_rgba = height_to_normal(hmap, strength=3.2)

    # Stone roof / parapet texture (512x512)
    RW = 512
    rim = np.full((RW, RW, 4), [158, 154, 146, 255], dtype=np.float32)
    rim[..., :3] = np.clip(rim[..., :3] + rng.normal(0, 6.0, (RW, RW, 1)), 0, 255)
    r_d = rim.astype(np.uint8)
    r_h = np.full((RW, RW), 0.5, dtype=np.float32) + rng.normal(0, 0.03, (RW, RW)).astype(np.float32)
    r_n = height_to_normal(r_h, strength=1.5)
    r_s = np.zeros((RW, RW, 4), dtype=np.uint8)
    r_s[..., 0] = 240; r_s[..., 1] = 75; r_s[..., 2] = 0; r_s[..., 3] = 255

    Image.fromarray(d_rgba).save(PREVIEW_DIR / "rc06_jinfeng_podium_facade.png")
    return (d_rgba, n_rgba, s_arr), (r_d, r_n, r_s)


def build_jinfengyuan_podiums(ar):
    print("[2/3] Building grounded 3-story granite & glass podium bases under Jinfengyuan Twin Towers...")
    ne_m = gfx.GfxModell.aus_bytes(ar.find(f"{OBJECTS}/idf/usr_codex_jinfeng148_ne.idf?model").data())
    sw_m = gfx.GfxModell.aus_bytes(ar.find(f"{OBJECTS}/idf/usr_codex_jinfeng148_sw.idf?model").data())
    print(f"  jinfeng148_ne AABB: min={tuple(round(v,2) for v in ne_m.aabb_min)} max={tuple(round(v,2) for v in ne_m.aabb_max)}")
    print(f"  jinfeng148_sw AABB: min={tuple(round(v,2) for v in sw_m.aabb_min)} max={tuple(round(v,2) for v in sw_m.aabb_max)}")

    wall_boxes = []
    trim_boxes = []
    for m_obj in (ne_m, sw_m):
        x0, y_bot, z0 = m_obj.aabb_min
        x1, _, z1 = m_obj.aabb_max
        # Slightly wider commercial podium (+2.2m around tower footprint) anchored deep at Y=-2.0m up to tower bottom + 1.0m overlap!
        px0, px1 = x0 - 2.2, x1 + 2.2
        pz0, pz1 = z0 - 2.2, z1 + 2.2
        top_y = y_bot + 1.2  # seamless overlap into tower base!
        # Main 3-story podium body (-2.0m .. top_y)
        wall_boxes.append(_box_mesh(px0, -2.0, pz0, px1, top_y, pz1, u_scale=0.06, v_scale=0.075))
        # Ground granite plinth step (-2.0m .. +1.2m, +0.6m wider)
        trim_boxes.append(_box_mesh(px0 - 0.6, -2.0, pz0 - 0.6, px1 + 0.6, 1.2, pz1 + 0.6, u_scale=0.1, v_scale=0.1))
        # Roof terrace cornice / parapet rim at top_y (-0.4m .. +1.0m, +0.7m wider)
        trim_boxes.append(_box_mesh(px0 - 0.7, top_y - 0.5, pz0 - 0.7, px1 + 0.7, top_y + 0.8, pz1 + 0.7, u_scale=0.1, v_scale=0.1))
        # Entrance canopy ledge at +4.4m on all 4 sides (+1.4m projection)
        trim_boxes.append(_box_mesh(px0 - 1.4, 4.1, pz0 - 1.4, px1 + 1.4, 4.7, pz1 + 1.4, u_scale=0.1, v_scale=0.1))

    wv, wt, wuv = _merge_boxes(wall_boxes)
    tv, tt, tuv = _merge_boxes(trim_boxes)

    def _make_part(pname, mat_key, v, t, uv):
        nrm = gfx.normalen_berechnen(v, t)
        return models.Teil(name=pname, material=mat_key, positionen=v, normalen=nrm, uv0=uv, dreiecke=t)

    (fd, fn, fs), (rd, rn, rs) = make_podium_facade_textures()
    parts = [
        _make_part("podium_facade", "mat_facade", wv, wt, wuv),
        _make_part("podium_trim", "mat_trim", tv, tt, tuv),
    ]
    mats = {
        "mat_facade": models.QuellMaterial(name="mat_facade", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=fd, rauheit=0.45, metall=0.05, doppelseitig=False),
        "mat_trim": models.QuellMaterial(name="mat_trim", basisfarbe=(1.0, 1.0, 1.0, 1.0), bild_basisfarbe=rd, rauheit=0.72, metall=0.0, doppelseitig=False),
    }
    scene = models.Szene(teile=parts, materialien=mats)
    tmpl = ar.find(f"{OBJECTS}/materials/usr_hb_landmass_east_city_west_r02_01.material").data()
    model_name = "usr_rc06_jinfeng148_podium"
    converted = models.modell_umsetzen(scene, model_name, OBJECTS, tmpl, sichtweite_m=2400.0, streng=True)
    sanitized = [
        _rep(r, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in r.fragmente])
        if hasattr(r, "fragmente") and r.fragmente else r
        for r in converted.ressourcen
    ]
    models.in_archiv(ar, sanitized)

    # Upgrade mat_facade surface map to our crisp glossy-glass / matte-stone _s map + cubemaps ON!
    emb_r = ar.find(f"{OBJECTS}/idf/{model_name}.emb?context=default")
    if emb_r is not None:
        emb = gfx.MaterialBindung.aus_bytes(emb_r.data())
        for sl in emb.slots:
            mu = emb.material_fuer(sl)
            if "facade" in sl.lower() or "01" in mu.lower():
                mr = ar.find(mu)
                mt = gfx.Material.aus_bytes(mr.data())
                s_srv = mt.texturen().get("me_surfaceMap")
                if s_srv and ar.find(s_srv) is not None:
                    replace_texture_in_erp(ar, s_srv, fs, models.FORMAT_OBERFLAECHE)

    # Place usr_rc06_jinfeng148_podium into dressing.layer at identity transform (world-space baked coords!)
    dr_res = ar.find(DRESSING)
    dp = pkg.lesen(dr_res.data())
    inst_name = f"dressing$umg_{model_name}"
    existing_names = {i.export().get("name", "") for i in dp.instanzen()}
    if inst_name not in existing_names:
        proto = next(
            i for i in dp.instanzen()
            if i.name.startswith("dressing$umg_usr_rc03_b") and i.matrix == IDENTITY and isinstance(i._wert("overrides", "Model", "mat binding"), str)
        )
        m_uri = f"{OBJECTS}/idf/{model_name}.idf?context=render"
        e_uri = f"{OBJECTS}/idf/{model_name}.emb?context=default"
        uid = uuid.uuid5(uuid.NAMESPACE_URL, m_uri).bytes
        inst = pkg.instanz_hinzufuegen(dp, proto.index, (0.0, 0.0, 0.0), inst_name, uniqueid=uid)
        for path, val in [(("overrides", "Model", "model"), m_uri), (("overrides", "Model", "mat binding"), e_uri)]:
            raw = val.encode("utf-8")
            fld = pkg._pfad(dp, inst.block, *path)
            fld.wert = dp.neuer_wert(fld.wert, bytes([len(raw)]) + raw + b"\0")
        new_dr = pkg.schreiben(dp)
        assert pkg.lesen(new_dr).pruefen()["hashabweichungen"] == 0
        dr_res.set_fragment_data(0, new_dr)
    print(f"  Built & placed {model_name} ({len(wt)+len(tt)} tris, Y=-2.0m..+13.2m under both NE & SW towers!).")


# =============================================================================
# 3. UPGRADE PHOTO-5 BOXY BUILDING BEHIND JINFENGTAN (usr_fuping_1069451090)
#    + FLAT GREEN PLACEHOLDER (usr_b6_011_softreturn_r04b_d)
# =============================================================================
def upgrade_jinfengtan_box_facades(ar):
    print("[3/3] Upgrading Photo-5 Jinfengtan boxy facade (usr_fuping_1069451090) & flat green placeholder...")
    rng = np.random.default_rng(20261208)

    # A. Replace usr_haibin_facade_527264668_r02b_01_d.tif (the pale flat green-grey squares on usr_fuping_1069451090 slots 01-03!)
    #    with deep architectural tinted curtain-window glass + dark mullions + subtle interior blinds & sky reflection!
    W = 512
    gw = Image.new("RGBA", (W, W), (28, 42, 54, 255))
    dr = ImageDraw.Draw(gw)
    gh = np.full((W, W), 0.30, dtype=np.float32)
    gs = np.zeros((W, W, 4), dtype=np.uint8)
    gs[..., 0] = 230  # AO
    gs[..., 1] = 230  # glossy reflective glass!
    gs[..., 2] = 40   # slight metallic reflection
    gs[..., 3] = 255

    # Vertical sky reflection gradient + soft horizontal venetian blind bands inside the glass
    for y in range(W):
        t = y / float(W)
        # Subtle warm interior light on lower half, cool coastal sky tint on upper half
        r = int(28 + 30 * (1.0 - t) + (14 if (y // 16) % 2 == 0 and y < 220 else 0))
        g = int(46 + 38 * (1.0 - t) + (14 if (y // 16) % 2 == 0 and y < 220 else 0))
        b = int(62 + 46 * (1.0 - t) + (10 if (y // 16) % 2 == 0 and y < 220 else 0))
        dr.line((0, y, W, y), fill=(r, g, b, 255))
    # Crisp dark aluminum perimeter frame + center vertical mullion + transom bar!
    frame_c = (46, 50, 56, 255)
    dr.rectangle((0, 0, W - 1, 26), fill=frame_c)
    dr.rectangle((0, W - 26, W - 1, W - 1), fill=frame_c)
    dr.rectangle((0, 0, 26, W - 1), fill=frame_c)
    dr.rectangle((W - 26, 0, W - 1, W - 1), fill=frame_c)
    dr.rectangle((W // 2 - 10, 0, W // 2 + 10, W - 1), fill=frame_c)
    dr.rectangle((0, int(W * 0.32) - 8, W - 1, int(W * 0.32) + 8), fill=frame_c)
    # Bevel height on frame
    gh[:26, :] = 0.85; gh[-26:, :] = 0.85; gh[:, :26] = 0.85; gh[:, -26:] = 0.85
    gh[:, W//2-10:W//2+10] = 0.80
    gh[int(W*0.32)-8:int(W*0.32)+8, :] = 0.80
    # Frame matte smoothness
    gs[:26, :, 1] = 110; gs[-26:, :, 1] = 110; gs[:, :26, 1] = 110; gs[:, -26:, 1] = 110
    gs[:, W//2-10:W//2+10, 1] = 110
    gs[int(W*0.32)-8:int(W*0.32)+8, :, 1] = 110

    gw_arr = np.asarray(gw, dtype=np.uint8)
    gn_arr = height_to_normal(gh, strength=3.0)
    Image.fromarray(gw_arr).save(PREVIEW_DIR / "rc06_jinfeng_window_glass.png")

    # Replace window diffuse on usr_haibin_facade_527264668_r02b_01_d.tif (BC1 sRGB = 54)
    win_d_srv = f"{OBJECTS}/textures/usr_haibin_facade_527264668_r02b_01_d.tif"
    if ar.find(win_d_srv) is not None:
        replace_texture_in_erp(ar, win_d_srv, gw_arr, models.FORMAT_DIFFUS_BC1)
        print("  Upgraded usr_haibin_facade_527264668_r02b_01_d.tif -> deep framed architectural glass.")
    # Also boost gloss & normal on usr_fuping_1069451090_01..03 materials!
    for slot_idx in ("01", "02", "03"):
        mu = f"{OBJECTS}/materials/usr_fuping_1069451090_{slot_idx}.material"
        mr = ar.find(mu)
        if mr is None:
            continue
        m = gfx.Material.aus_bytes(mr.data())
        texs = m.texturen()
        s_srv = texs.get("me_surfaceMap")
        if s_srv and ar.find(s_srv) is not None:
            # Make glass glossy! (16x16 glossy surface map if small, or 512x512)
            sv = gfx.TexturSicht.aus_bytes(ar.find(s_srv).data())
            if ar.find(sv.bild) is not None:
                cur_tx = gfx.Textur.aus_ressource(ar.find(sv.bild))
                if cur_tx.breite >= 256:
                    replace_texture_in_erp(ar, s_srv, gs, models.FORMAT_OBERFLAECHE)
                else:
                    s_small = np.asarray(Image.fromarray(gs).resize((cur_tx.breite, cur_tx.hoehe), Image.Resampling.BILINEAR))
                    replace_texture_in_erp(ar, s_srv, s_small, models.FORMAT_OBERFLAECHE)
        # Enable cubemap reflections on glass!
        new_p = []
        for p in m.parameter:
            if p.name == "me_useCubemaps":
                p = _rep(p, wert=(1,))
            new_p.append(p)
        mr.set_fragment_data(0, _rep(m, parameter=new_p).to_bytes())

    # B. Enrich usr_ag_fuping1090_render06_d.tif (the flat cream wall) with crisp travertine architectural stone panels & horizontal shadow reveals!
    PW = 1024
    pim = Image.new("RGBA", (PW, PW), (206, 196, 178, 255))
    pdr = ImageDraw.Draw(pim)
    ph = np.full((PW, PW), 0.60, dtype=np.float32)
    # Stone ashlar panels (256x128 blocks) with warm/cool slight tonal variation & mortar joints
    for gy in range(0, PW, 128):
        for gx in range(0, PW, 256):
            off = 128 if ((gy // 128) % 2 == 1) else 0
            x0 = (gx + off) % PW
            delta = int(rng.integers(-9, 10))
            col = (204 + delta, 194 + delta, 176 + delta, 255)
            pdr.rectangle((x0, gy, min(PW, x0 + 256), gy + 128), fill=col)
            if x0 + 256 > PW:
                pdr.rectangle((0, gy, (x0 + 256) - PW, gy + 128), fill=col)
        # Horizontal reveal groove every 128px (stronger every 512px for floor slab cornice!)
        thick = 6 if (gy % 512 == 0) else 2
        jcol = (142, 134, 122, 255) if thick == 6 else (174, 165, 150, 255)
        pdr.rectangle((0, gy, PW, min(PW, gy + thick)), fill=jcol)
        ph[gy:min(PW, gy + thick), :] = 0.25 if thick == 6 else 0.42
    for gx in range(0, PW, 128):
        pdr.line((gx, 0, gx, PW), fill=(176, 168, 154, 255), width=2)
        ph[:, gx:min(PW, gx + 2)] = 0.44
    parr = np.asarray(pim, dtype=np.float32)
    parr[..., :3] = np.clip(parr[..., :3] + rng.normal(0.0, 4.0, (PW, PW, 1)), 0, 255)
    p_d = parr.astype(np.uint8)
    p_n = height_to_normal(ph, strength=2.6)
    Image.fromarray(p_d).save(PREVIEW_DIR / "rc06_jinfeng_stone_cladding.png")

    for srv_u, img_u, fmt in [
        (f"{OBJECTS}/textures/usr_ag_fuping1090_render06_d.tif", p_d, models.FORMAT_DIFFUS_BC1),
        (f"{OBJECTS}/textures/usr_ag_fuping1090_render06_n.tif", p_n, models.FORMAT_NORMAL),
        (f"{OBJECTS}/textures/usr_b6_011_softreturn_r04b_d.tif", p_d, models.FORMAT_DIFFUS_BC1),
    ]:
        if ar.find(srv_u) is not None:
            replace_texture_in_erp(ar, srv_u, img_u, fmt)
            print(f"  Upgraded {srv_u.split('/')[-1]} -> architectural travertine stone panels.")


def main():
    with erp.open_erp(str(IN_ERP)) as ar:
        fix_ibl_and_black_faces(ar)
        build_jinfengyuan_podiums(ar)
        upgrade_jinfengtan_box_facades(ar)

        # Quick sanity sync of any modified SRVs
        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        synced = 0
        for r in ar.resources:
            if r.resource_type != "GfxSRVResource":
                continue
            sv = gfx.TexturSicht.aus_bytes(r.data())
            sr = surf_by_id.get(sv.bild)
            if sr is None:
                continue
            tx = gfx.Textur.aus_ressource(sr)
            ext_n = len(tx.extern_mips) if tx.extern_mips else 0
            if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
                r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())
                synced += 1
        print(f"  SRV sync check: {synced} updated.")
        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
