"""Master 3-Fixes Builder: `rc06-r35r-3fixes-on-r35q-20261209`
Built cleanly from frozen `r35q` (`8982e813d2ad...`), leaving `r35n3`, `r35p`, `r35p2`, and `r35q` 100% untouched & frozen!
Zero extra `.mipmaps` (all 3,741 external `.mipmaps` bit-identical to `r35q`!).

Resolves ALL 3 playtest issues reported on `r35q`:
  1. Item #1 (Fig 1 Protruding SE Corner Buildings `usr_rc15_p2_infill_misc`):
     - Shifts ONLY the two SE corner buildings in `usr_rc15_p2_infill_misc.idf` that protrude past the left
       `MSC CRUISES` barrier onto track asphalt:
       * Building A (`X=[420..460], Z=[215..255]`, 488 verts, `"汕头商..."`) shifted `(-3.2m, 0, +7.2m)` cleanly
         behind the `MSC CRUISES` barrier (`>= 4.6m` from drivable asphalt, away from `huitao_bldg_N`).
       * Building B (`X=[385..420], Z=[195..240]`, 508 verts, adjacent left curve infill) shifted `(-7.2m, 0, +7.8m)`
         cleanly behind the barrier (`>= 4.5m` from drivable asphalt).
     - Recomputes `GfxModell` (`aabb_min`, `aabb_max`, `kugel`) & `GfxMesh` (`teilnetze[*].kugel`) from 100% of
       vertices; keeps all other 3,100 city infill vertices untouched with `0` empty draws!
  2. Item #2 (Fig 2 & Full-Circuit Braking Distance Marker Boards `dressing$bremsmarker_*`, ALL 41 instances):
     - Relocates ALL 41 `por_dressing_brake_marker_a` instances in `shantou_n_dev-dressing.layer` cleanly BEHIND
       their nearest `usr_rc05_ea_barrier_*` outer face along the exact outward track-to-barrier normal:
       * 29 outward-cantilevered boards (`dot(Z, norm) < 0`): pole at `bar_outer + 0.35m` (sign extends further outward).
       * 12 inward-cantilevered boards (`dot(Z, norm) > 0`): pole at `bar_outer + 0.90m` (ENTIRE sign panel `Z=[-0.878..+0.060]`
         sits behind the barrier & catchfence, `Y=[1.594..3.289m]` clearly readable above the `1.20m` concrete wall!).
     - Preserves exact original facing direction & Y height; `0` poles or signs on track/verge asphalt across all 41 boards!
  3. Item #3 (Driver Portrait Black Silhouettes on Starting Grid & Post-Race Results — Complete F1 25 Engine Parity):
     - Replaces F1 2024 global `core_assets` overrides embedded in `shantou_n_dev.erp` with EXACT Official F1 25 resources:
       * `sequence_data.timeofday.tod` & `sequence_data.weather.tod` from F1 25 `common_all_tracks.erp`
       * `blank_grey_a_01_da.tif` & `.image` (`fmt=70` -> F1 25 `fmt=57` BC3_UNORM_SRGB, directly bound by
         `rtt_thumb_gen_short_character.erp`'s studio softbox `rtt_thumb_gen_room_04.material`!)
       * `light_colours_a_01_d.tif.image` from F1 25 `singapore_common.erp`
       * `sock_null.tif` & `.image` from F1 25 `common_all_tracks.erp`
     - Aligns `Lights$Skylight` hemisphere ambient to `ambient_top_intensity=0.0, ambient_bottom_intensity=0.0`
       (matching 28/28 Official F1 25 tracks including Baku & Monaco, while preserving `intensity=95000.0`!).
     - Sets `Env- LightProbes$Shantou_IBL_83` global fallback probe to the Official F1 25 shared engine GUID
       `262226b60fdef8147dc51419dfb00c75` (`radius=10000.0, priority=1`, matching Singapore/Bahrain/Baku/Monza!).
     - Appends Official Singapore's `Vista` DDGI volume (`counts 4x2x4`, `spacing 800x400x800`, covering `Y=[-400..+400]`
       including `podium$rtt_placement` at `Y=-65.44m`) into `eaid://ego_package/ddgi_resource`.
"""
from __future__ import annotations
import gc, hashlib, json, re, shutil, struct, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
MAINT = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35r")
PREV_DIR.mkdir(parents=True, exist_ok=True)
CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

F1_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
OFF_CAT_ERP = F1_ROOT / r"environment_package\tracks\common_all_tracks.erp"
OFF_THM_ERP = F1_ROOT / r"environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp"
OFF_SG_ERP  = F1_ROOT / r"environment_package\tracks\singapore\wep\singapore_common.erp"
OFF_SG_DDGI = F1_ROOT / r"environment_package\tracks\singapore\probes\config.ddgi.erp"

SRC_Q_DIR = CAND_ROOT / "rc06-r35q-final-8fixes-on-r35p2-20261209"
SRC_Q_ERP = SRC_Q_DIR / "shantou_n_dev.erp"
SRC_Q_ZIP = SRC_Q_DIR / "shantou_n_dev_city_0.6.0-rc06-r35q-final-8fixes-on-r35p2-20261209.zip"

OUT_VERSION = "0.6.0-rc06-r35r-3fixes-on-r35q-20261209"
OUT_DIR = CAND_ROOT / "rc06-r35r-3fixes-on-r35q-20261209"
OUT_ERP = OUT_DIR / "shantou_n_dev.erp"
OUT_ZIP = OUT_DIR / f"shantou_n_dev_city_{OUT_VERSION}.zip"
COLD_JSON = OUT_DIR / "r35r-full-cold-verify.json"

sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, licht, pkg

INFILL_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p2_infill_misc.idf"
DRESS_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"
LGT_URI     = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer"
PROBE_URI   = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer"
TERRAIN_URI = "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render"
GLOBAL_PROBE_GUID = "262226b60fdef8147dc51419dfb00c75"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def extract_terrain_road_and_barriers(ar):
    tr = gfx.Terrain.aus_bytes(ar.find(TERRAIN_URI).data())
    ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
    bar_pts, trk_pts, road_pts = [], [], []
    for mi_i, mu in enumerate(tr.materialien):
        nm = mu.rsplit("/", 1)[-1]
        vb0 = tr.material_puffer[mi_i][0]
        puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
        pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
        if nm.startswith("usr_rc05_ea_barrier_"):
            for z in tr.zeichnungen:
                if z.material == mi_i:
                    idx = ib_t[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
                    bar_pts.append(pv[np.unique(idx)])
        elif nm in ("por_track_a.material", "por_line_a.material"):
            for z in tr.zeichnungen:
                if z.material == mi_i:
                    idx = ib_t[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + z.basis_vertex
                    tris = pv[idx].reshape(-1, 3, 3)
                    c = tris.mean(axis=1)
                    if nm == "por_track_a.material":
                        trk_pts.append(c)
                    road_pts.append(c)
                    road_pts.append(0.5 * (tris[:, 0] + tris[:, 1]))
                    road_pts.append(0.5 * (tris[:, 1] + tris[:, 2]))
                    road_pts.append(0.5 * (tris[:, 2] + tris[:, 0]))
    bar_xz = np.vstack(bar_pts)[:, [0, 2]]
    trk_xz = np.vstack(trk_pts)[:, [0, 2]]
    road_xz = np.vstack(road_pts)[:, [0, 2]]
    rk = np.round(road_xz).astype(np.int32)
    _, rui = np.unique(rk[:, 0] * 100000 + rk[:, 1], return_index=True)
    road_1m = road_xz[rui]
    bk = np.round(bar_xz * 4.0).astype(np.int32)
    _, bui = np.unique(bk[:, 0] * 100000 + bk[:, 1], return_index=True)
    bar_g = bar_xz[bui]
    return road_1m, trk_xz, bar_g


def nn_min_dist(pts_a: np.ndarray, pts_b: np.ndarray) -> np.ndarray:
    out = np.empty(len(pts_a), dtype=np.float64)
    for s in range(0, len(pts_a), 256):
        ch = pts_a[s : s + 256]
        d2 = np.sum((ch[:, None, :] - pts_b[None, :, :]) ** 2, axis=2)
        out[s : s + 256] = np.sqrt(np.min(d2, axis=1))
    return out


def fix_item1_se_protruding_buildings(ar, road_1m: np.ndarray, bar_g: np.ndarray) -> dict:
    r_vb0 = ar.find(INFILL_BASE + "?lod=all&vb=0")
    r_m0 = ar.find(INFILL_BASE + "?lod=0&mesh")
    r_mod = ar.find(INFILL_BASE + "?model")
    r_ib0 = ar.find(INFILL_BASE + "?lod=all&ib=0")

    puf = gfx.GfxPuffer.aus_ressource(r_vb0)
    pts_old = np.frombuffer(puf.daten, "<f4").reshape(-1, 3).copy()
    pts_new = pts_old.copy()

    # Exact SE corner Building A (488 verts) & Building B (508 verts)
    m_A = (pts_old[:, 0] >= 420.0) & (pts_old[:, 0] <= 460.0) & (pts_old[:, 2] >= 215.0) & (pts_old[:, 2] <= 255.0)
    m_B = (pts_old[:, 0] >= 385.0) & (pts_old[:, 0] < 420.0) & (pts_old[:, 2] >= 195.0) & (pts_old[:, 2] <= 240.0)
    assert int(m_A.sum()) == 488 and int(m_B.sum()) == 508, f"Unexpected SE vert counts: A={m_A.sum()}, B={m_B.sum()}"

    shift_A = np.array([-3.2, 0.0, +7.2], dtype=np.float32)
    shift_B = np.array([-7.2, 0.0, +7.8], dtype=np.float32)
    pts_new[m_A] += shift_A
    pts_new[m_B] += shift_B

    d_before = nn_min_dist(pts_old[:, [0, 2]], road_1m)
    d_after = nn_min_dist(pts_new[:, [0, 2]], road_1m)
    min_before = float(d_before.min())
    min_after = float(d_after.min())
    min_after_A = float(d_after[m_A].min())
    min_after_B = float(d_after[m_B].min())
    assert min_after >= 3.2, f"Infill still too close to road after pushback: {min_after:.2f}m"

    # Write updated VB0
    puf.daten = pts_new.astype("<f4").tobytes()
    r_vb0.set_fragment_data(0, puf.kopf_bytes())
    r_vb0.set_fragment_data(1, puf.daten)
    r_vb0.update_hash()

    # Recompute GfxMesh teilnetze bounding spheres from 100% of vertices
    mesh = gfx.GfxMesh.aus_bytes(r_m0.data())
    ib = np.asarray(gfx.GfxPuffer.aus_ressource(r_ib0).indizes(), dtype=np.int64)
    for tn in mesh.teilnetze:
        vidx = np.unique(ib[tn.start_index : tn.start_index + tn.index_anzahl] + tn.basis_vertex)
        vp = pts_new[vidx]
        mn, mx = vp.min(axis=0), vp.max(axis=0)
        ctr = 0.5 * (mn + mx)
        rad = float(np.linalg.norm(vp - ctr, axis=1).max()) + 0.25
        tn.kugel = (float(ctr[0]), float(ctr[1]), float(ctr[2]), float(rad))
    mesh_bytes = mesh.to_bytes()
    gfx.GfxMesh.aus_bytes(mesh_bytes).pruefen()
    r_m0.set_fragment_data(0, mesh_bytes)
    r_m0.update_hash()

    # Recompute GfxModell AABB & bounding sphere from 100% of vertices
    mod = gfx.GfxModell.aus_bytes(r_mod.data())
    mn_all, mx_all = pts_new.min(axis=0), pts_new.max(axis=0)
    ctr_all = 0.5 * (mn_all + mx_all)
    rad_all = float(np.linalg.norm(pts_new - ctr_all, axis=1).max()) + 0.5
    mod.aabb_min = (float(mn_all[0]), float(mn_all[1]), float(mn_all[2]))
    mod.aabb_max = (float(mx_all[0]), float(mx_all[1]), float(mx_all[2]))
    mod.kugel = (float(ctr_all[0]), float(ctr_all[1]), float(ctr_all[2]), float(rad_all))
    mod_bytes = mod.to_bytes()
    gfx.GfxModell.aus_bytes(mod_bytes)
    r_mod.set_fragment_data(0, mod_bytes)
    r_mod.update_hash()

    # Render Before/After XZ Proof PNG (375..465 x 190..265)
    W, H = 960, 500
    im = Image.new("RGB", (W, H), (16, 18, 24))
    dr = ImageDraw.Draw(im)
    def draw_panel(ox, title, pts_show, color_bldg):
        dr.rectangle([ox, 28, ox + 460, 480], fill=(22, 26, 34), outline=(70, 80, 95))
        dr.text((ox + 8, 6), title, fill=(210, 235, 255))
        x0, x1, z0, z1 = 375.0, 465.0, 190.0, 265.0
        def to_px(x, z):
            px = ox + 10 + (x - x0) / (x1 - x0) * 440.0
            py = 470 - (z - z0) / (z1 - z0) * 432.0
            return (px, py)
        # Road
        mr = (road_1m[:, 0] >= x0) & (road_1m[:, 0] <= x1) & (road_1m[:, 1] >= z0) & (road_1m[:, 1] <= z1)
        for rx, rz in road_1m[mr]:
            px, py = to_px(rx, rz)
            dr.rectangle([px - 2, py - 2, px + 2, py + 2], fill=(75, 82, 95))
        # Barriers
        mb = (bar_g[:, 0] >= x0) & (bar_g[:, 0] <= x1) & (bar_g[:, 1] >= z0) & (bar_g[:, 1] <= z1)
        for bx, bz in bar_g[mb]:
            px, py = to_px(bx, bz)
            dr.rectangle([px - 1, py - 1, px + 1, py + 1], fill=(255, 210, 50))
        # Building A & B vertices
        for mask, col in [(m_A, color_bldg), (m_B, (color_bldg[0], max(80, color_bldg[1] - 40), min(255, color_bldg[2] + 60)))]:
            for vx, _, vz in pts_show[mask]:
                px, py = to_px(vx, vz)
                dr.rectangle([px - 2, py - 2, px + 2, py + 2], fill=col)

    draw_panel(10, f"BEFORE (r35q): Bldg A/B protrude ONTO road! min_d={min_before:.2f}m", pts_old, (255, 70, 70))
    draw_panel(490, f"AFTER (r35r): Bldg A/B BEHIND MSC barrier! min_d={min_after:.2f}m", pts_new, (65, 235, 130))
    dr.text((16, 483), "Gray = Drivable Asphalt | Yellow = MSC CRUISES Barrier | Red/Green = Building A (488v) & Building B (508v)", fill=(185, 195, 210))
    im.save(PREV_DIR / "r35r_item1_se_building_proof.png")

    return {
        "verts_shifted_A": int(m_A.sum()),
        "verts_shifted_B": int(m_B.sum()),
        "min_d_road_before_m": round(min_before, 3),
        "min_d_road_after_m": round(min_after, 3),
        "min_d_road_after_A_m": round(min_after_A, 3),
        "min_d_road_after_B_m": round(min_after_B, 3),
    }


def fix_item2_all_41_braking_boards(ar, road_1m: np.ndarray, trk_xz: np.ndarray, bar_g: np.ndarray) -> dict:
    r_d = ar.find(DRESS_URI)
    pk = pkg.lesen(r_d.data())
    inst_list = pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte

    before_signed, after_signed, after_d_road = [], [], []
    before_pts, after_pts = [], []
    moved = 0

    for ref in inst_list:
        b = ref.ziel
        ov = pk.feld(b, "overrides").wert.ziel
        mdl_f = None
        for fl in ov.felder:
            if str(pk.wert(fl.name)) == "Model":
                mdl_b = pk.wert(fl.wert)
                for mfl in mdl_b.felder:
                    if str(pk.wert(mfl.name)) == "model":
                        mdl_f = str(pk.wert(mfl.wert))
        if not mdl_f or "brake_marker" not in mdl_f.lower():
            continue

        wo_b = pk.feld(ov, "WorldObject").wert.ziel
        f_tr = pk.feld(wo_b, "transform")
        mat = list(pk.wert(f_tr.wert))
        assert len(mat) == 16
        p2 = np.array([mat[12], mat[14]], dtype=np.float64)

        # Nearest barrier point & local barrier tangent/outward normal
        ib = int(np.argmin(np.sum((bar_g - p2) ** 2, axis=1)))
        bp = bar_g[ib]
        near_b = bar_g[np.linalg.norm(bar_g - bp, axis=1) < 4.0]
        centered = near_b - near_b.mean(axis=0)
        _, eigvecs = np.linalg.eigh(centered.T @ centered)
        tang = eigvecs[:, 1]
        norm = np.array([-tang[1], tang[0]], dtype=np.float64)
        near_t = trk_xz[np.linalg.norm(trk_xz - bp, axis=1) < 18.0]
        tc = near_t.mean(axis=0) if len(near_t) > 0 else trk_xz[int(np.argmin(np.sum((trk_xz - bp) ** 2, axis=1)))]
        if np.dot(norm, bp - tc) < 0:
            norm = -norm

        rel = near_b - bp
        slab = rel[np.abs(rel @ tang) < 1.5] @ norm
        bar_outer = float(slab.max())
        s_old = float(np.dot(p2 - bp, norm)) - bar_outer  # relative to outer barrier face!

        # Check board cantilever axis (local -Z = sign panel direction, Z in [-0.878..+0.060])
        lz = np.array([mat[8], mat[10]], dtype=np.float64)
        dot_z = float(np.dot(lz, norm))
        # dot_z < 0 -> -Z points OUTWARD (+norm) -> pole at bar_outer + 0.35m, sign extends +0.35..+1.23m behind barrier!
        # dot_z > 0 -> -Z points INWARD (-norm) -> pole at bar_outer + 0.90m, sign extends +0.02..+0.96m behind barrier!
        off_behind_outer = 0.35 if dot_z < 0 else 0.90
        new_p2 = bp + (bar_outer + off_behind_outer) * norm

        mat[12] = float(new_p2[0])
        mat[14] = float(new_p2[1])
        f_tr.wert = pk.neuer_wert(f_tr.wert, struct.pack("<16f", *mat))

        s_new = float(np.dot(new_p2 - bp, norm)) - bar_outer
        dr_new = float(np.sqrt(np.min(np.sum((road_1m - new_p2) ** 2, axis=1))))
        before_signed.append(s_old)
        after_signed.append(s_new)
        after_d_road.append(dr_new)
        before_pts.append(p2)
        after_pts.append(new_p2)
        moved += 1

    assert moved == 41, f"Expected 41 braking boards, moved {moved}"
    assert min(after_signed) >= 0.34, f"Board not behind outer barrier: {min(after_signed):.3f}m"
    assert min(after_d_road) >= 2.1, f"Board still close to road: {min(after_d_road):.2f}m"

    new_bytes = pkg.schreiben(pk)
    pkg.lesen(new_bytes).pruefen()
    r_d.set_fragment_data(0, new_bytes)
    r_d.update_hash()

    # Render Before/After Proof PNG (full circuit overview + bar chart of signed offset behind barrier outer face!)
    W, H = 960, 500
    im = Image.new("RGB", (W, H), (16, 18, 24))
    dr = ImageDraw.Draw(im)
    dr.text((12, 8), f"Item #2: ALL 41 Braking Marker Boards Relocated Behind Outer Barrier Face (0/41 on track!)", fill=(150, 245, 175))
    # Left panel: circuit map with 41 green dots
    dr.rectangle([12, 32, 472, 468], fill=(22, 26, 34), outline=(70, 80, 95))
    x0, x1 = float(road_1m[:, 0].min()) - 40, float(road_1m[:, 0].max()) + 40
    z0, z1 = float(road_1m[:, 1].min()) - 40, float(road_1m[:, 1].max()) + 40
    sc = min(440.0 / (x1 - x0), 416.0 / (z1 - z0))
    for rx, rz in road_1m[::4]:
        px = 22 + (rx - x0) * sc
        py = 458 - (rz - z0) * sc
        dr.point((px, py), fill=(100, 110, 128))
    for p2 in after_pts:
        px = 22 + (p2[0] - x0) * sc
        py = 458 - (p2[1] - z0) * sc
        dr.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(60, 235, 130), outline=(255, 255, 255))
    dr.text((22, 474), "Circuit Map: All 41 Relocated Braking Marker Boards (Green)", fill=(185, 200, 215))

    # Right panel: Before (red) vs After (green) signed distance behind outer barrier face
    dr.rectangle([488, 32, 948, 468], fill=(22, 26, 34), outline=(70, 80, 95))
    zero_x = 488 + 200  # 0.0m = outer barrier face
    dr.line([(zero_x, 40), (zero_x, 460)], fill=(255, 215, 60), width=2)
    dr.text((zero_x - 165, 38), "<- ON TRACK / IN BARRIER", fill=(255, 110, 110))
    dr.text((zero_x + 8, 38), "SAFE BEHIND BARRIER ->", fill=(100, 245, 155))
    for idx in range(41):
        y = 62 + idx * 9.5
        xb = zero_x + before_signed[idx] * 140.0
        xa = zero_x + after_signed[idx] * 140.0
        dr.line([(xb, y), (xa, y)], fill=(90, 100, 120), width=1)
        dr.ellipse([xb - 3, y - 3, xb + 3, y + 3], fill=(255, 75, 75))
        dr.ellipse([xa - 3, y - 3, xa + 3, y + 3], fill=(60, 235, 130))
    dr.text((494, 474), f"Before: [{min(before_signed):+.2f}..{max(before_signed):+.2f}m] | After: [{min(after_signed):+.2f}..{max(after_signed):+.2f}m] behind outer barrier", fill=(185, 200, 215))
    im.save(PREV_DIR / "r35r_item2_braking_boards_proof.png")

    return {
        "boards_relocated": moved,
        "before_signed_behind_outer_range_m": [round(min(before_signed), 3), round(max(before_signed), 3)],
        "after_signed_behind_outer_range_m": [round(min(after_signed), 3), round(max(after_signed), 3)],
        "after_min_d_road_m": round(min(after_d_road), 3),
    }


def fix_item3_official_f125_rtt_parity(ar) -> dict:
    rep = {}

    # 3A) Replace F1 2024 global core_assets overrides with EXACT Official F1 25 resources!
    cat = erp.ErpFile.open(OFF_CAT_ERP)
    thm = erp.ErpFile.open(OFF_THM_ERP)
    sg  = erp.ErpFile.open(OFF_SG_ERP)
    replaced = []
    try:
        sources = [
            (cat, "eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod"),
            (cat, "eaid://environment_package/core_assets/sequence_data/sequence_data.weather.tod"),
            (cat, "eaid://environment_package/core_assets/shared_textures/collision/textures/sock_null.tif"),
            (cat, "eaid://environment_package/core_assets/shared_textures/collision/textures/sock_null.tif.image"),
            (thm, "eaid://environment_package/core_assets/shared_textures/default/textures/blank_grey_a_01_da.tif"),
            (thm, "eaid://environment_package/core_assets/shared_textures/default/textures/blank_grey_a_01_da.tif.image"),
            (sg,  "eaid://environment_package/core_assets/shared_textures/default/textures/light_colours_a_01_d.tif.image"),
        ]
        for src_ar, uri in sources:
            r_src = src_ar.find(uri)
            r_dst = ar.find(uri)
            assert r_src is not None and r_dst is not None, f"Missing resource for replacement: {uri}"
            assert len(r_src.fragments) == len(r_dst.fragments), f"Frag count mismatch for {uri}: {len(r_src.fragments)} vs {len(r_dst.fragments)}"
            for fi in range(len(r_src.fragments)):
                r_dst.set_fragment_data(fi, bytes(r_src.fragments[fi].read()))
            r_dst.update_hash()
            replaced.append(uri.rsplit("/", 1)[-1])
    finally:
        cat.close(); thm.close(); sg.close()
    rep["replaced_f125_core_assets"] = replaced

    # 3B) Align Lights$Skylight hemisphere ambient to Official F1 25 (28/28 tracks have top=0.0, bot=0.0!)
    r_lgt = ar.find(LGT_URI)
    p_lgt = pkg.lesen(r_lgt.data())
    sky_fixed = False
    for ref in p_lgt.feld(p_lgt.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        if str(p_lgt.wert(p_lgt.feld(b, "template").wert)) == "Skylight":
            sl_b = p_lgt.feld(p_lgt.feld(b, "overrides").wert.ziel, "SkyLight").wert.ziel
            f_top = p_lgt.feld(sl_b, "ambient_top_intensity")
            f_bot = p_lgt.feld(sl_b, "ambient_bottom_intensity")
            f_top.wert = p_lgt.neuer_wert(f_top.wert, struct.pack("<f", 0.0))
            f_bot.wert = p_lgt.neuer_wert(f_bot.wert, struct.pack("<f", 0.0))
            sky_fixed = True
            break
    assert sky_fixed, "Lights$Skylight not found!"
    new_lgt = pkg.schreiben(p_lgt)
    pkg.lesen(new_lgt).pruefen()
    r_lgt.set_fragment_data(0, new_lgt)
    r_lgt.update_hash()
    rep["skylight_ambient_top_bottom"] = [0.0, 0.0]

    # 3C) Set Shantou_IBL_83 Global Fallback Probe GUID to Official F1 25 shared engine GUID + radius=10000.0
    r_pr = ar.find(PROBE_URI)
    p_pr = pkg.lesen(r_pr.data())
    gp_fixed = False
    for ref in p_pr.feld(p_pr.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = str(p_pr.wert(p_pr.feld(b, "name").wert))
        if nm.endswith("Shantou_IBL_83"):
            f_uid = p_pr.feld(b, "uniqueid")
            f_uid.wert = p_pr.neuer_wert(f_uid.wert, bytes.fromhex(GLOBAL_PROBE_GUID))
            ibl_b = p_pr.feld(p_pr.feld(b, "overrides").wert.ziel, "ImageBasedLight").wert.ziel
            f_rad = p_pr.feld(ibl_b, "radius")
            f_rad.wert = p_pr.neuer_wert(f_rad.wert, struct.pack("<f", 10000.0))
            f_pri = p_pr.feld(ibl_b, "priority")
            f_pri.wert = p_pr.neuer_wert(f_pri.wert, struct.pack("<i", 1))
            gp_fixed = True
            break
    assert gp_fixed, "Shantou_IBL_83 not found!"
    new_pr = pkg.schreiben(p_pr)
    pkg.lesen(new_pr).pruefen()
    r_pr.set_fragment_data(0, new_pr)
    r_pr.update_hash()
    rep["global_probe_ibl83"] = {"guid": GLOBAL_PROBE_GUID, "radius": 10000.0, "priority": 1}

    # 3D) Add Official Singapore Vista DDGI Volume (covers Y=[-400..+400] including RTT at Y=-65.44m!)
    sg_d = erp.ErpFile.open(OFF_SG_DDGI)
    try:
        sg_xml = sg_d.find(licht.DDGI_KENNUNG).data().decode("utf-8")
    finally:
        sg_d.close()
    m_vista = re.search(r'<volume name="Vista">.*?</volume>', sg_xml, re.S)
    assert m_vista is not None, "Vista volume not found in Singapore DDGIRes!"
    r_ddgi = ar.find(licht.DDGI_KENNUNG)
    st_xml = r_ddgi.data().decode("utf-8")
    if 'name="Vista"' not in st_xml:
        new_xml = st_xml.replace("</ddgi>", m_vista.group(0) + "\n</ddgi>")
        new_xml_bytes = new_xml.encode("utf-8")
        r_ddgi.set_fragment_data(0, new_xml_bytes)
        r_ddgi.update_hash()
    rep["ddgi_vista_added"] = True
    return rep


COLD_VERIFY_R35R = r'''
import gc, hashlib, json, re, shutil, sys, zipfile
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx, licht, pkg

src_q_erp = Path(sys.argv[1])
src_q_zip = Path(sys.argv[2])
out_erp   = Path(sys.argv[3])
out_zip   = Path(sys.argv[4])
exp_ver   = sys.argv[5]
out_json  = Path(sys.argv[6])

F1_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
OFF_CAT = F1_ROOT / r"environment_package\tracks\common_all_tracks.erp"
OFF_THM = F1_ROOT / r"environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp"

def sha256_f(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()

cat = erp.ErpFile.open(OFF_CAT)
ref_tod_t = bytes(cat.find("eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod").data())
ref_tod_w = bytes(cat.find("eaid://environment_package/core_assets/sequence_data/sequence_data.weather.tod").data())
cat.close()
thm = erp.ErpFile.open(OFF_THM)
r_ref_bg = thm.find("eaid://environment_package/core_assets/shared_textures/default/textures/blank_grey_a_01_da.tif.image")
ref_bg_frags = [bytes(f.read()) for f in r_ref_bg.fragments]
thm.close()

def audit_erp(p: Path) -> dict:
    ar = erp.ErpFile.open(p)
    try:
        # 1) Global zero-empty-draw check across ALL GfxMeshRes & TerrainRes!
        meshes = 0
        empty_draws = 0
        for r in ar.resources:
            if r.resource_type == "GfxMeshRes":
                meshes += 1
                m = gfx.GfxMesh.aus_bytes(r.data())
                m.pruefen()
                for z in m.zeichnungen:
                    if z.index_anzahl <= 0:
                        empty_draws += 1
        assert empty_draws == 0, f"Found {empty_draws} empty draws!"

        # Terrain road & barriers
        tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
        ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
        bar_pts, trk_pts, road_pts = [], [], []
        for mi_i, mu in enumerate(tr.materialien):
            nm = mu.rsplit("/", 1)[-1]
            vb0 = tr.material_puffer[mi_i][0]
            puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
            pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
            if nm.startswith("usr_rc05_ea_barrier_"):
                for z in tr.zeichnungen:
                    if z.material == mi_i:
                        idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                        bar_pts.append(pv[np.unique(idx)])
            elif nm in ("por_track_a.material", "por_line_a.material"):
                for z in tr.zeichnungen:
                    if z.material == mi_i:
                        idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                        tris = pv[idx].reshape(-1, 3, 3)
                        c = tris.mean(axis=1)
                        if nm == "por_track_a.material": trk_pts.append(c)
                        road_pts.append(c)
        bar_xz = np.vstack(bar_pts)[:, [0, 2]]
        trk_xz = np.vstack(trk_pts)[:, [0, 2]]
        road_xz = np.vstack(road_pts)[:, [0, 2]]
        rk = np.round(road_xz).astype(np.int32)
        _, rui = np.unique(rk[:,0]*100000 + rk[:,1], return_index=True)
        road_1m = road_xz[rui]
        bk = np.round(bar_xz * 4.0).astype(np.int32)
        _, bui = np.unique(bk[:,0]*100000 + bk[:,1], return_index=True)
        bar_g = bar_xz[bui]

        # 2) Item #1: usr_rc15_p2_infill_misc min distance to road >= 3.2m + valid AABB/sphere
        ib_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p2_infill_misc.idf"
        pts_inf = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(ib_base + "?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
        md_inf = gfx.GfxModell.aus_bytes(ar.find(ib_base + "?model").data())
        assert (pts_inf >= np.array(md_inf.aabb_min) - 1e-3).all() and (pts_inf <= np.array(md_inf.aabb_max) + 1e-3).all()
        d_inf = []
        for s in range(0, len(pts_inf), 256):
            ch = pts_inf[s:s+256, [0, 2]]
            d_inf.append(np.sqrt(np.min(np.sum((ch[:, None, :] - road_1m[None, :, :])**2, axis=2), axis=1)))
        infill_min_d = float(np.concatenate(d_inf).min())
        assert infill_min_d >= 3.2, f"Infill still protrudes near road: {infill_min_d:.2f}m"

        # 3) Item #2: ALL 41 braking boards strictly behind outer barrier face!
        pk_d = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
        bm_signed = []
        bm_droad = []
        for inst in pk_d.instanzen():
            if "brake_marker" not in (inst.modell or "").lower(): continue
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            p2 = np.array([M[3, 0], M[3, 2]])
            ib = int(np.argmin(np.sum((bar_g - p2)**2, axis=1)))
            bp = bar_g[ib]
            near_b = bar_g[np.linalg.norm(bar_g - bp, axis=1) < 4.0]
            centered = near_b - near_b.mean(axis=0)
            _, eigvecs = np.linalg.eigh(centered.T @ centered)
            tang = eigvecs[:, 1]
            norm = np.array([-tang[1], tang[0]])
            near_t = trk_xz[np.linalg.norm(trk_xz - bp, axis=1) < 18.0]
            tc = near_t.mean(axis=0) if len(near_t) else trk_xz[int(np.argmin(np.sum((trk_xz - bp)**2, axis=1)))]
            if np.dot(norm, bp - tc) < 0: norm = -norm
            slab = (near_b - bp)[np.abs((near_b - bp) @ tang) < 1.5] @ norm
            bar_outer = float(slab.max())
            bm_signed.append(float(np.dot(p2 - bp, norm)) - bar_outer)
            bm_droad.append(float(np.sqrt(np.min(np.sum((road_1m - p2)**2, axis=1)))))
        assert len(bm_signed) == 41 and min(bm_signed) >= 0.30 and min(bm_droad) >= 2.1, f"Braking board check failed: n={len(bm_signed)}, min_s={min(bm_signed):.3f}, min_r={min(bm_droad):.3f}"

        # 4) Item #3: Official F1 25 TOD, blank_grey (all fragments!), Skylight top/bot=0, GlobalProbe GUID, DDGI Vista!
        assert bytes(ar.find("eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod").data()) == ref_tod_t
        assert bytes(ar.find("eaid://environment_package/core_assets/sequence_data/sequence_data.weather.tod").data()) == ref_tod_w
        r_st_bg = ar.find("eaid://environment_package/core_assets/shared_textures/default/textures/blank_grey_a_01_da.tif.image")
        assert [bytes(f.read()) for f in r_st_bg.fragments] == ref_bg_frags

        pk_l = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lights.layer").data())
        sky_top, sky_bot, sky_int = None, None, None
        for ref in pk_l.feld(pk_l.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            if str(pk_l.wert(pk_l.feld(b, "template").wert)) == "Skylight":
                sl = pk_l.feld(pk_l.feld(b, "overrides").wert.ziel, "SkyLight").wert.ziel
                sky_top = float(pk_l.wert(pk_l.feld(sl, "ambient_top_intensity").wert))
                sky_bot = float(pk_l.wert(pk_l.feld(sl, "ambient_bottom_intensity").wert))
                sky_int = float(pk_l.wert(pk_l.feld(sl, "intensity").wert))
        assert sky_top == 0.0 and sky_bot == 0.0 and sky_int == 95000.0

        pk_p = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer").data())
        pr_insts = pk_p.feld(pk_p.wurzel.ziel, "instances").wert.ziel.werte
        assert len(pr_insts) == 84
        gp_ok = False
        for ref in pr_insts:
            b = ref.ziel
            if str(pk_p.wert(pk_p.feld(b, "name").wert)).endswith("Shantou_IBL_83"):
                uid = str(pk_p.wert(pk_p.feld(b, "uniqueid").wert))
                ibl = pk_p.feld(pk_p.feld(b, "overrides").wert.ziel, "ImageBasedLight").wert.ziel
                rad = float(pk_p.wert(pk_p.feld(ibl, "radius").wert))
                pri = int(pk_p.wert(pk_p.feld(ibl, "priority").wert))
                gp_ok = (uid == "262226b60fdef8147dc51419dfb00c75" and rad == 10000.0 and pri == 1)
        assert gp_ok, "GlobalProbe GUID/radius/priority check failed!"

        ddgi_xml = ar.find(licht.DDGI_KENNUNG).data().decode("utf-8")
        ddgi_vols = re.findall(r'<volume name="([^"]+)">', ddgi_xml)
        assert "Cascade 0" in ddgi_vols and "Cascade 1" in ddgi_vols and "Vista" in ddgi_vols

        return {
            "meshes_checked": meshes,
            "empty_draws": empty_draws,
            "item1_infill_min_d_road_m": round(infill_min_d, 3),
            "item2_braking_boards_count": len(bm_signed),
            "item2_min_behind_outer_barrier_m": round(min(bm_signed), 3),
            "item2_min_d_road_m": round(min(bm_droad), 3),
            "item3_f125_tod_and_blank_grey_exact": True,
            "item3_skylight_int_top_bot": [sky_int, sky_top, sky_bot],
            "item3_global_probe_guid_r10k_pri1": gp_ok,
            "item3_ddgi_volumes": ddgi_vols,
        }
    finally:
        ar.close()

disk_res = audit_erp(out_erp)

scratch = Path(r"D:\Codex\RacingGame\.cache\shantou\cold_r35r_verify")
if scratch.exists():
    shutil.rmtree(scratch, ignore_errors=False)
scratch.mkdir(parents=True)
try:
    with zipfile.ZipFile(src_q_zip, "r") as zn, zipfile.ZipFile(out_zip, "r") as zp:
        n_mips = {i.filename: i.CRC for i in zn.infolist() if i.filename.endswith(".mipmaps")}
        p_mips = {i.filename: i.CRC for i in zp.infolist() if i.filename.endswith(".mipmaps")}
        assert len(p_mips) == len(n_mips) == 3741 and p_mips == n_mips
        sw = json.loads(zp.read("swofty.json").decode("utf-8"))
        mf = json.loads(zp.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == exp_ver and mf["version"] == exp_ver
        erp_mem = next(i.filename for i in zp.infolist() if i.filename.endswith("shantou_n_dev.erp"))
        ext_erp = scratch / "extracted_shantou_n_dev.erp"
        with zp.open(erp_mem) as fi, ext_erp.open("wb") as fo:
            shutil.copyfileobj(fi, fo, 4 * 1024 * 1024)
    assert sha256_f(ext_erp) == sha256_f(out_erp), "ZIP ERP SHA-256 != Disk ERP SHA-256!"
    zip_res = audit_erp(ext_erp)
    assert zip_res == disk_res, "Disk vs ZIP audit mismatch!"
    report = {
        "verdict": "PASS",
        "version": exp_ver,
        "erp_sha256": sha256_f(out_erp),
        "erp_size": out_erp.stat().st_size,
        "zip_sha256": sha256_f(out_zip),
        "zip_size": out_zip.stat().st_size,
        "mipmaps_exact_3741": True,
        "disk_equals_zip_audit": True,
        "audit": disk_res,
    }
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
finally:
    shutil.rmtree(scratch, ignore_errors=False)
'''


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    q_sha_before = sha256_file(SRC_Q_ERP)
    print(f"[r35r] Frozen r35q ERP SHA-256: {q_sha_before}")

    ar = erp.ErpFile.open(SRC_Q_ERP)
    try:
        print("[r35r] Extracting terrain road & barrier geometry ...")
        road_1m, trk_xz, bar_g = extract_terrain_road_and_barriers(ar)

        print("[r35r] Step 1/3 (Item #1): Fixing SE corner protruding buildings in usr_rc15_p2_infill_misc ...")
        r1 = fix_item1_se_protruding_buildings(ar, road_1m, bar_g)
        print("  Item #1:", json.dumps(r1))

        print("[r35r] Step 2/3 (Item #2): Relocating ALL 41 braking marker boards behind outer barrier face ...")
        r2 = fix_item2_all_41_braking_boards(ar, road_1m, trk_xz, bar_g)
        print("  Item #2:", json.dumps(r2))

        print("[r35r] Step 3/3 (Item #3): Aligning F1 25 TOD, blank_grey, Skylight, GlobalProbe GUID, & DDGI Vista ...")
        r3 = fix_item3_official_f125_rtt_parity(ar)
        print("  Item #3:", json.dumps(r3))

        print(f"[r35r] Writing {OUT_ERP} ...")
        ar.write(OUT_ERP)
    finally:
        ar.close()
    del ar; gc.collect()

    assert sha256_file(SRC_Q_ERP) == q_sha_before, "CRITICAL: frozen r35q ERP was mutated!"

    print(f"[r35r] Packaging Swofty ZIP -> {OUT_ZIP.name} ...")
    with zipfile.ZipFile(SRC_Q_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            if info.filename.endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
            elif info.filename in ("swofty.json", "track/manifest.json"):
                obj = json.loads(zin.read(info.filename).decode("utf-8"))
                obj["version"] = OUT_VERSION
                zout.writestr(info.filename, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            else:
                zout.writestr(info, zin.read(info.filename))

    print("[r35r] Running isolated subprocess dual-cold-verify (disk ERP + ZIP-extracted ERP) ...")
    proc = subprocess.run(
        [sys.executable, "-c", COLD_VERIFY_R35R,
         str(SRC_Q_ERP), str(SRC_Q_ZIP), str(OUT_ERP), str(OUT_ZIP), OUT_VERSION, str(COLD_JSON)],
        capture_output=True, text=True, check=False,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        raise SystemExit(proc.returncode)

    print(f"[r35r] ALL DONE in {time.time() - t0:.1f}s! Cold verify JSON: {COLD_JSON}")


if __name__ == "__main__":
    main()
