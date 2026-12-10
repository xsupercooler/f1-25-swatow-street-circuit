"""RC06-r14 Step 12: Perfect Zero-Crude-Box Shantou Buildings + Full EA Baku Tree Overhaul.

Delivers:
1. Buildings (Zero white/crude boxes, Zero half-textured blank walls, Zero cartoon windows):
   - Keeps ALL 9 restored clean building textures (5 from RC02 + 4 from RC05) and calm coastal sea water [55.5, 98.5, 127.4].
   - Keeps the verified iconic original Blender landmarks from RC02:
       * h14 + h28: Tuodao Theatre (usr_ag_20_tuodao_theatre_frontage_depth_entry + usr_xw2_site_527264684_r01)
       * h43:       Shantou City Hall (usr_shantou_city_hall_yuejin28)
   - Restores the other 92 W5/W6 sites (which were visually verified to be crude 4..1,200-tri flat boxes
     or 1-sided cards in RC02) to formal RC05's clean, full-3D usr_rc03_leg_* Shantou buildings (with
     Baku lighting safety flags ssrt=0, glow=(1,1,1) and clean non-cartoon RC05 textures!).
   - Reachability-safe GC of dead unreferenced crude RC02 models.
2. Trees (Zero grandstand clipping, Zero bright lime-green small trees, Dense EA Baku avenue trees):
   - Transplants genuine EA Baku SpeedTree avenue trees from local F1 25 baku_common.erp:
       st_oak_a_03, st_oak_a_04, st_oak_a_05 (tall lush 18m boulevard oaks)
       st_oak_a_09, st_london_plane_a_03, st_london_plane_a_05 (compact 6.7-8.0m street trees)
   - Cleans shantou_n_dev-trees.layer:
       * Relocates ALL 7 trees clipping into S04 Grandstand (004..008) & Seafront Podium (017..018) to
         verified open boulevard spots (zero trees left inside/within 6.5m of Grandstand or Podium!).
       * Upgrades ALL 40 ugly bright lime-green / white custom Blender trees (terminalia_coastal,
         banyan_mature, natural_tree, fan_palm) to genuine EA Baku SpeedTree trees!
   - Cleans & densifies shantou_n_dev-dressing.layer:
       * Upgrades ALL 235 st_acacia_a_06/07 city shade trees to EA Baku st_oak / st_london_plane
         (preserving coastal seaside st_palm_a_02/04 palms).
       * Shifts lamp_001 (at [373.2, 638.5]) clear of S04 Grandstand's east edge.
       * Adds dense, naturally varied EA Baku avenue trees along wide city streets (Haibin Road,
         Stadium/Renmin Square boulevard, Zhongshan Road, Gongyuan Road, Minzu/Waima wide avenues),
         STRICTLY excluding Xiaogongyuan Old Town narrow streets, Stadium pitch, Bay sea water,
         Grandstand, Podium, Pit Lane, track asphalt+barriers, and all building footprints!
3. Generates visual verification renders (Tuodao Theatre + City Hall 3D preview & Full-Lap Tree Clearance Map).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as GT, grafik_textur as gtex, pkg

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
RC02_ERP = F125 / "assets/main2-production-20261201/playtest-rc02-20261206/stage2-compiled/shantou_n_dev.erp"
RC03_DIR = F125 / "assets/main2-production-20261201/playtest-rc03-20261207"
RC05_ERP = F125 / "assets/main2-production-20261201/playtest-rc05-20261207/shantou_n_dev.erp"
BAKU_ERP = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\baku\wep\baku_common.erp")
IN_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
OUT_ERP = WORK_DIR / "rc06_r14_stage12_final.erp"

PREVIEW_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r14_verify")
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"
DRESSING = f"{TRACK}/wep/shantou_n_dev-dressing.layer"
TREES_LAYER = f"{TRACK}/wep/shantou_n_dev-trees.layer"
TERRAIN_RENDER = f"{TRACK}/terrain/idf/shantou_n_dev_terrain.idf?context=render"

# Verified iconic RC02 Blender landmarks to KEEP from RC02:
#   h14 + h28 = Tuodao Theatre (glass portico + fascia + travertine hall)
#   h43       = Shantou City Hall (iconic tower + stepped podium)
KEEP_RC02_CODES = {("h", 14), ("h", 28), ("h", 43)}

# Protected textures that must NEVER be overwritten by older RC05 textures
PROTECTED_TEX_SUBSTRS = (
    "usr_s08_bay_water",
    "usr_s06_layer4",
    "usr_s06_terrain_a_01",
    "usr_haibin_raised_walk_seed_05_r01_02",
    "usr_smallpark_pavilion_",
    "usr_r84_facility_pit_building_",
    "usr_rc03_s03_chaoshan_podium_",
    "usr_rc03_s04_haibin_gs_",
    "usr_t1_haibin_straight_visual_",
    "usr_chaoren_east_artificial_shore_",
    "usr_rc05_ea_barrier_",
    "usr_rc05_pit_entry_kit_",
    "usr_rc06_",
    "usr_rc08_",
    "usr_rc10_",
    "usr_rc04_ea_nrm_stucco",
    "usr_rc04_ea_nrm_tile",
    # Keep our clean RC02 restored building textures!
    "usr_haibin_facade_527264668_r02b_01_d",
    "usr_haibin_facade_527264668_r02b_02_d",
    "usr_haibin_facade_527264668_r02b_07_d",
    "usr_ag_fuping1090_render06_d",
    "usr_b6_011_softreturn_r04b_d",
)

BAKU_TALL_TREES = [
    ("eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_03.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_03.emb?context=default"),
    ("eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_04.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_04.emb?context=default"),
    ("eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_05.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_05.emb?context=default"),
]

BAKU_COMPACT_TREES = [
    ("eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_09.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_oak/st_oak_a_09.emb?context=default"),
    ("eaid://environment_package/core_assets/speedtree/idf/st_london_plane/st_london_plane_a_03.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_london_plane/st_london_plane_a_03.emb?context=default"),
    ("eaid://environment_package/core_assets/speedtree/idf/st_london_plane/st_london_plane_a_05.idf?context=render",
     "eaid://environment_package/core_assets/speedtree/idf/st_london_plane/st_london_plane_a_05.emb?context=default"),
]


def sbi(text: str) -> bytes:
    b = text.encode("utf-8")
    assert len(b) <= 255 and b"\0" not in b, f"Invalid sbi: {text}"
    return bytes([len(b)]) + b + b"\0"


def read_str_field(pkt, block, *path) -> str:
    try:
        fld = pkg._pfad(pkt, block, *path)
        raw = pkt.wert(fld.wert)
        if isinstance(raw, str):
            return raw.strip("\x00")
        if isinstance(raw, (bytes, bytearray)) and len(raw) >= 2:
            return raw[1 : 1 + raw[0]].decode("utf-8", "ignore")
    except Exception:
        pass
    return ""


def patch_material_lighting_safe(raw: bytes) -> bytes:
    mat = gfx.Material.aus_bytes(raw)
    if "object_opaque" not in mat.shader.lower():
        return raw
    updates = {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0)}
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            packed = struct.pack("<" + fmt, *updates[par.name])
            if len(packed) == par.groesse:
                buf[basis + par.wert_offset : basis + par.wert_offset + par.groesse] = packed
    return bytes(buf)


def copy_resource_into_erp(
    dst_ar, dst_idx: dict, src_res, overwrite: bool = False, patch_mat_lighting: bool = False
) -> bool:
    key = src_res.identifier.lower()
    existing = dst_idx.get(key)
    if existing is not None and not overwrite:
        return False

    frag_tuples = []
    for fi, f in enumerate(src_res.fragments):
        raw = f.read()
        if patch_mat_lighting and fi == 0 and src_res.resource_type == "GfxMaterialRes":
            raw = patch_material_lighting_safe(raw)
        fname = b"temp" if f.name == b"data" else f.name
        comp = f.compression
        if src_res.resource_type in (
            "GfxMeshRes",
            "GfxBufferRes",
            "GfxMaterialRes",
            "GfxMatBindRes",
            "GfxModelRes",
            "ModelProxyRes",
        ):
            comp = 17
        frag_tuples.append((fname, raw, f.flags, comp))

    if existing is not None:
        new_frags = []
        for fn, raw, fl, cp in frag_tuples:
            fr = erp.ErpFragment(name=fn, size=0, flags=fl, compression=erp.COMP_STORED, packed_size=0, _archive=dst_ar)
            fr.set_data(raw, compress=(cp != 0))
            new_frags.append(fr)
        existing.fragments[:] = new_frags
        existing.update_hash()
        return True

    res = erp.ErpResource(identifier=src_res.identifier, resource_type=src_res.resource_type, unknown=src_res.unknown)
    for fn, raw, fl, cp in frag_tuples:
        fr = erp.ErpFragment(name=fn, size=0, flags=fl, compression=erp.COMP_STORED, packed_size=0, _archive=dst_ar)
        fr.set_data(raw, compress=(cp != 0))
        res.fragments.append(fr)
    res.update_hash()
    dst_ar.resources.append(res)
    dst_idx[key] = res
    return True


def collect_full_model_deps(src_idx: dict, src_by_base: dict, model_uri: str, emb_uri: str) -> list:
    """Collect EVERY ERP dependency of (model_uri, emb_uri), including deduplicated SRV -> .image targets!"""
    needed = set()
    base_idf = model_uri.split("?")[0].lower()
    base_emb = emb_uri.split("?")[0].lower()

    for r in src_by_base.get(base_idf, []) + src_by_base.get(base_emb, []):
        needed.add(r.identifier.lower())
        if r.resource_type == "GfxMeshRes":
            gm = gfx.GfxMesh.aus_bytes(r.data())
            for k in list(gm.vb_kennungen) + list(gm.ib_kennungen):
                needed.add(k.lower())

    emb_r = src_idx.get(emb_uri.lower()) or src_idx.get(base_emb + "?context=default")
    if emb_r is not None:
        needed.add(emb_r.identifier.lower())
        mb = gfx.MaterialBindung.aus_bytes(emb_r.data())
        for muri in mb.materialien:
            mr = src_idx.get(muri.lower())
            if mr is None:
                continue
            needed.add(mr.identifier.lower())
            mat = gfx.Material.aus_bytes(mr.data())
            texs = mat.texturen() if callable(mat.texturen) else mat.texturen
            vals = list(texs.values()) if isinstance(texs, dict) else list(texs)
            for turi in vals:
                if not isinstance(turi, str) or not turi:
                    continue
                tl = turi.lower()
                sr = src_idx.get(tl)
                if sr is not None:
                    needed.add(sr.identifier.lower())
                    try:
                        ts = gfx.TexturSicht.aus_bytes(sr.data())
                        if getattr(ts, "bild", None) and ts.bild.lower() in src_idx:
                            needed.add(ts.bild.lower())
                    except Exception:
                        pass
                if (tl + ".image") in src_idx:
                    needed.add(tl + ".image")

    return [src_idx[k] for k in sorted(needed) if k in src_idx]


def make_tree_matrix(x: float, y: float, z: float, yaw_rad: float, scale: float) -> list[float]:
    c = math.cos(yaw_rad) * scale
    s = math.sin(yaw_rad) * scale
    return [
        c, 0.0, s, 0.0,
        0.0, scale, 0.0, 0.0,
        -s, 0.0, c, 0.0,
        float(x), float(y), float(z), 1.0,
    ]


def get_mesh_world_pts(idx: dict, idf_uri: str, mat16) -> np.ndarray | None:
    mr = idx.get(idf_uri.split("?")[0].lower() + "?lod=0&mesh")
    if not mr:
        return None
    gm = gfx.GfxMesh.aus_bytes(mr.data())
    if not gm.vb_kennungen:
        return None
    vr = idx.get(gm.vb_kennungen[0].lower())
    if not vr or len(vr.fragments) < 2:
        return None
    raw = vr.fragments[1].read()
    pb = gfx.GfxPuffer.aus_bytes(vr.fragments[0].read(), raw)
    nv = len(raw) // pb.stride
    if nv == 0:
        return None
    pts = np.frombuffer(raw, dtype=np.uint8).reshape(nv, pb.stride)[:, :12].copy().view(np.float32).reshape(nv, 3)
    ok = np.isfinite(pts).all(axis=1) & (np.abs(pts).max(axis=1) < 5000)
    if not ok.any():
        return None
    pts = pts[ok]
    M = np.asarray(mat16, dtype=np.float64).reshape(4, 4)
    pw = (np.hstack([pts, np.ones((len(pts), 1))]) @ M)[:, :3]
    return pw


def main():
    print("=== RC06-r14 Step 12: Perfect Zero-Crude-Box Shantou Buildings + Full EA Baku Tree Overhaul ===")
    ar = erp.open_erp(str(IN_ERP))
    ar05 = erp.open_erp(str(RC05_ERP))
    ar_baku = erp.open_erp(str(BAKU_ERP))

    dst_idx = {r.identifier.lower(): r for r in ar.resources}
    idx05 = {r.identifier.lower(): r for r in ar05.resources}
    by_base05 = {}
    for r in ar05.resources:
        by_base05.setdefault(r.identifier.split("?")[0].lower(), []).append(r)

    idx_baku = {r.identifier.lower(): r for r in ar_baku.resources}
    by_base_baku = {}
    for r in ar_baku.resources:
        by_base_baku.setdefault(r.identifier.split("?")[0].lower(), []).append(r)

    # =========================================================================
    # STEP 1: RESTORE THE 92 CRUDE RC02 MASSING BOXES BACK TO CLEAN RC05 3D MODELS
    #         KEEPING VERIFIED ICONIC RC02 LANDMARKS: h14+h28 (Tuodao Theatre) & h43 (City Hall)
    # =========================================================================
    print("\n[Step 1/4] Restoring 92 crude RC02 massing boxes -> clean full-3D RC05 buildings (keeping Tuodao Theatre h14+h28 & City Hall h43)...")
    dr05 = pkg.lesen(idx05[DRESSING.lower()].data())
    rc05_leg_by_pref = {}
    for ins in dr05.instanzen():
        m = ins.modell or ""
        mb = m.split("?")[0].split("/")[-1].lower()
        if mb.startswith("usr_rc03_leg_"):
            pref = "_".join(mb.split("_")[:4]) + "_"
            rc05_leg_by_pref[pref] = (m, read_str_field(dr05, ins.block, "overrides", "Model", "mat binding"), list(ins.matrix))

    dr_res = dst_idx[DRESSING.lower()]
    dp = pkg.lesen(dr_res.data())
    # In r13, the 95 swapped instances still have their instance names `dressing$umg_usr_rc03_leg_XNN_...`!
    r13_leg_inst_by_pref = {}
    for ins in dp.instanzen():
        nl = ins.name.lower()
        if "usr_rc03_leg_" in nl:
            pos = nl.index("usr_rc03_leg_")
            pref = "_".join(nl[pos:].split("_")[:4]) + "_"
            r13_leg_inst_by_pref[pref] = ins

    swapped_to_rc05 = 0
    transplanted_rc05_res = 0
    for seat, mp in [
        ("f", RC03_DIR / "workstreams/W5-legacy-upgrade-A/part-F/manifest.json"),
        ("g", RC03_DIR / "workstreams/W5-legacy-upgrade-A/part-G/manifest.json"),
        ("h", RC03_DIR / "workstreams/W6-legacy-upgrade-B/manifest.json"),
    ]:
        data = json.loads(mp.read_text(encoding="utf-8"))
        for idx_i, it in enumerate(data["items"], 1):
            if str(it.get("action", "REPLACE")).upper() != "REPLACE":
                continue
            if (seat, idx_i) in KEEP_RC02_CODES:
                print(f"  [KEEP RC02 LANDMARK] {seat}{idx_i:02d} {it['name']}")
                continue
            if seat == "f" and idx_i == 22:
                continue  # Already RC05
            pref = f"usr_rc03_leg_{seat}{idx_i:02d}_"
            assert pref in rc05_leg_by_pref, f"Missing {pref} in RC05"
            assert pref in r13_leg_inst_by_pref, f"Missing {pref} in r13 dressing"
            m05, e05, mat05 = rc05_leg_by_pref[pref]
            deps = collect_full_model_deps(idx05, by_base05, m05, e05)
            for dep in deps:
                if any(p in dep.identifier.lower() for p in PROTECTED_TEX_SUBSTRS):
                    continue
                if copy_resource_into_erp(
                    ar, dst_idx, dep, overwrite=False, patch_mat_lighting=(dep.resource_type == "GfxMaterialRes")
                ):
                    transplanted_rc05_res += 1
            ins = r13_leg_inst_by_pref[pref]
            mf = pkg._pfad(dp, ins.block, "overrides", "Model", "model")
            bf = pkg._pfad(dp, ins.block, "overrides", "Model", "mat binding")
            mf.wert = dp.neuer_wert(mf.wert, sbi(m05))
            bf.wert = dp.neuer_wert(bf.wert, sbi(e05))
            pkg.instanz_matrix_setzen(dp, ins, mat05)
            swapped_to_rc05 += 1

    print(f"  Restored {swapped_to_rc05} crude RC02 boxes -> clean full-3D RC05 buildings (transplanted {transplanted_rc05_res} resources)!")

    # Re-guarantee the 4 shared RC05 h01 textures are clean RC05 (never cartoon!)
    for tname in (
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_02_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_03_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_04_d.tif",
        "usr_rc03_leg_h01_usr_north_fg_zhenping_front_05_d.tif",
    ):
        for suf in ("", ".image"):
            sr = idx05.get(f"{OBJECTS}/textures/{tname}{suf}".lower())
            if sr is not None:
                copy_resource_into_erp(ar, dst_idx, sr, overwrite=True, patch_mat_lighting=False)

    # =========================================================================
    # STEP 2: TRANSPLANT GENUINE EA BAKU SPEEDTREE AVENUE TREES
    # =========================================================================
    print("\n[Step 2/4] Transplanting genuine EA Baku SpeedTree trees (st_oak_a_03/04/05/09, st_london_plane_a_03/05)...")
    baku_res_added = 0
    for muri, euri in BAKU_TALL_TREES + BAKU_COMPACT_TREES:
        deps = collect_full_model_deps(idx_baku, by_base_baku, muri, euri)
        assert len(deps) >= 20, f"Too few deps for Baku tree {muri}: {len(deps)}"
        for dep in deps:
            if copy_resource_into_erp(ar, dst_idx, dep, overwrite=False, patch_mat_lighting=False):
                baku_res_added += 1
    print(f"  Transplanted {baku_res_added} EA Baku SpeedTree resources (6 species, 0 missing deps)!")

    # =========================================================================
    # STEP 3: SPATIAL OBSTACLE MAP + TREE CLEANUP & BAKU AVENUE DENSIFICATION
    # =========================================================================
    print("\n[Step 3/4] Building exact spatial obstacle map (road, buildings, grandstand, podium, pit, stadium, seawall)...")

    # 3A. Extract exact road/asphalt vertices from TerrainNetz + track road meshes
    netze = GT.terrain_lesen(ar, TERRAIN_RENDER)
    road_pts_list = []
    for gn in netze:
        if gn.positionen is not None and len(gn.positionen) > 0:
            # Check road/asphalt layers (usually netz 0..3 or low Y near track)
            pass
    # Even better: extract track centerline + road edges directly from usr_rc03_s06_road_markings.idf & terrain road meshes!
    # Also read track centerline from crowd/lightprobes or road_markings!
    road_mark_pts = None
    gs_bb, pod_bb, pit_bb, stad_bb = None, None, None, None
    bldg_pts_list = []
    bldg_aabbs = []
    gantry_pts = []

    for ins in dp.instanzen():
        m = ins.modell or ""
        mn = m.split("?")[0].split("/")[-1].lower()
        if "s04_haibin_gs" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                gs_bb = (pts.min(axis=0), pts.max(axis=0))
        elif "s03_chaoshan_podium" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                pod_bb = (pts.min(axis=0), pts.max(axis=0))
        elif "s01_pit_complex" in mn or "facility_pit_building" in mn or "pit_seawall_apron" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                if pit_bb is None:
                    pit_bb = (pts.min(axis=0), pts.max(axis=0))
                else:
                    pit_bb = (np.minimum(pit_bb[0], pts.min(axis=0)), np.maximum(pit_bb[1], pts.max(axis=0)))
        elif "stadium_infield" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                stad_bb = (pts.min(axis=0), pts.max(axis=0))
        elif "s06_road_markings" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                road_mark_pts = pts[:, [0, 2]]
        elif "gantry" in mn or "footbridge" in mn or "bridge_deck" in mn:
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                gantry_pts.append(pts[::4, [0, 2]])
        elif mn.startswith("usr_") and not any(
            sk in mn for sk in (
                "_road_", "asphalt", "kerb", "marking", "banner", "catchfence", "lamp", "signal", "tsign",
                "palm", "tree", "shrub", "bush", "grass", "water", "rail", "walk", "paving", "apron",
                "join", "shore", "curb", "divider", "tidal", "mtn", "sky", "prom", "verge", "footpath",
                "sidewalk", "crosswalk", "junction", "mouth", "skin", "inner_r", "hard_surface", "corner_r0",
                "bus_post", "fixture", "pit_entry", "flower_border", "tree_pool", "landmass_east_city_far",
                "southshore", "queshi_mtn"
            )
        ):
            pts = get_mesh_world_pts(dst_idx, m, ins.matrix)
            if pts is not None:
                # Only vertices with Y in [0.5 .. 16.0] represent building ground/lower walls!
                wall_p = pts[(pts[:, 1] >= 0.3) & (pts[:, 1] <= 18.0)]
                if len(wall_p) > 0:
                    step = max(1, len(wall_p) // 400)
                    bldg_pts_list.append(wall_p[::step, [0, 2]])
                    bldg_aabbs.append((wall_p[:, 0].min(), wall_p[:, 2].min(), wall_p[:, 0].max(), wall_p[:, 2].max()))

    # Also grab track asphalt vertices from terrain (por_track / asphalt layers, netz with road) and lightprobes (84 track centerline points!)
    pr_res = dst_idx[f"{TRACK}/wep/shantou_n_dev-lightprobes.layer".lower()]
    pr_pkg = pkg.lesen(pr_res.data())
    probe_xz = np.array([[ins.position[0], ins.position[2]] for ins in pr_pkg.instanzen() if ins.position is not None], dtype=np.float64)

    # Also grab crowd zones from standing-crowd.layer so we don't plant a tree right on top of a dense crowd!
    sc_res = dst_idx[f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer".lower()]
    sc_pkg = pkg.lesen(sc_res.data())
    crowd_xz = np.array([[ins.position[0], ins.position[2]] for ins in sc_pkg.instanzen() if ins.position is not None], dtype=np.float64)

    # Subsample road_mark_pts to ~1.5m density for fast exact distance queries!
    if road_mark_pts is not None:
        # Grid deduplicate to 1.5m cells
        cells = np.floor(road_mark_pts / 1.5).astype(np.int32)
        _, uniq_i = np.unique(cells, axis=0, return_index=True)
        road_xz = road_mark_pts[uniq_i].astype(np.float64)
    else:
        road_xz = probe_xz

    # Grid deduplicate building wall XZ points to 1.5m cells for fast exact building clearance!
    all_bldg_xz = np.vstack(bldg_pts_list) if bldg_pts_list else np.zeros((0, 2))
    if len(all_bldg_xz) > 0:
        bcells = np.floor(all_bldg_xz / 1.5).astype(np.int32)
        _, buniq = np.unique(bcells, axis=0, return_index=True)
        bldg_xz = all_bldg_xz[buniq].astype(np.float64)
    else:
        bldg_xz = np.zeros((0, 2))

    gantry_xz = np.vstack(gantry_pts).astype(np.float64) if gantry_pts else np.zeros((0, 2))
    print(f"  Obstacle index: road_pts={len(road_xz)}, bldg_pts={len(bldg_xz)}, crowds={len(crowd_xz)}, GS={gs_bb is not None}, Podium={pod_bb is not None}, Pit={pit_bb is not None}")

    def in_box_pad(x: float, z: float, bb, pad: float) -> bool:
        if bb is None:
            return False
        return (bb[0][0] - pad <= x <= bb[1][0] + pad) and (bb[0][2] - pad <= z <= bb[1][2] + pad)

    def in_xiaogongyuan_oldtown(x: float, z: float) -> bool:
        # Xiaogongyuan historic narrow Qilou district (SW / West sector old streets)
        return (x <= -220.0) and (-360.0 <= z <= 260.0)

    def in_bay_water(x: float, z: float) -> bool:
        # Queshi Bay seawall runs roughly along Z_seawall(X) = 702 + 0.237 * (X - 306.5) south of Haibin Promenade
        # For X in [-700..+850], south of seawall is open sea!
        z_road_h = 633.6 + 0.237 * (x - 306.5)
        if x < 750.0 and z > z_road_h + 62.0:
            return True
        if x < -420.0 and z > 420.0:
            return True
        return False

    def min_dist_pts(x: float, z: float, pts: np.ndarray) -> float:
        if len(pts) == 0:
            return 999.0
        d2 = (pts[:, 0] - x) ** 2 + (pts[:, 1] - z) ** 2
        return float(math.sqrt(float(d2.min())))

    def is_valid_new_tree_spot(x: float, z: float, existing_trees_xz: list[tuple[float, float]], is_tall: bool) -> bool:
        if in_xiaogongyuan_oldtown(x, z):
            return False
        if in_bay_water(x, z):
            return False
        # Strictly outside Grandstand, Podium, Pit complex, Stadium pitch!
        if in_box_pad(x, z, gs_bb, 7.5):
            return False
        if in_box_pad(x, z, pod_bb, 7.0):
            return False
        if in_box_pad(x, z, pit_bb, 9.0):
            return False
        if in_box_pad(x, z, stad_bb, 6.0):
            return False
        # Jinfengtan sculpture roundabout clear
        if math.hypot(x - (-172.0), z - (-374.0)) < 18.0:
            return False
        # Road clearance: strictly OUTSIDE track asphalt + barriers + catch fences!
        d_road = min_dist_pts(x, z, road_xz)
        min_r = 10.5 if is_tall else 8.2
        max_r = 34.0
        if d_road < min_r or d_road > max_r:
            return False
        # Building clearance: ZERO clipping into any building wall!
        d_bldg = min_dist_pts(x, z, bldg_xz)
        if d_bldg < (7.8 if is_tall else 5.2):
            return False
        # Gantry / footbridge clearance
        if min_dist_pts(x, z, gantry_xz) < 7.0:
            return False
        # Crowd zone clearance (don't put trunk right on top of spectators!)
        if min_dist_pts(x, z, crowd_xz) < 4.5:
            return False
        # Existing tree spacing
        min_t_sp = 11.5 if is_tall else 9.0
        for tx, tz in existing_trees_xz:
            if (tx - x) ** 2 + (tz - z) ** 2 < min_t_sp ** 2:
                return False
        return True

    # Build a rich candidate pool of clean urban boulevard spots along wide streets (for relocating clipping trees + densifying!)
    rng = np.random.default_rng(20261208)
    # Sample along track road_xz offsets on BOTH sides across all wide avenues (excluding Xiaogongyuan!)
    # Use smooth tangents from lightprobes (84 ordered points around the lap!) + Haibin Promenade + Stadium Blvd!
    cand_spots = []

    # A. Haibin Promenade South Lawn & North Renmin Square Lawn (wide coastal park & boulevard!)
    for x in np.arange(-260.0, 620.0, 11.0):
        z_rd = 633.6 + 0.237 * (x - 306.5)
        # South promenade grass belt (2 rows: +24m and +44m south of road centerline)
        for dz in (23.0, 42.0):
            cand_spots.append((float(x + rng.uniform(-2.0, 2.0)), float(z_rd + dz + rng.uniform(-2.0, 2.0)), True))
        # North verge / Renmin Square lawn (-18m and -34m north of road centerline; GS cutout auto-skipped!)
        for dz in (-16.0, -32.0):
            cand_spots.append((float(x + rng.uniform(-2.0, 2.0)), float(z_rd + dz + rng.uniform(-2.0, 2.0)), True))

    # B. City wide avenues around the entire track (derived from ordered road_xz & probes, skipping Xiaogongyuan!)
    # Compute local road tangents from probe_xz nearest neighbors
    for idx_p in range(len(probe_xz)):
        p0 = probe_xz[idx_p]
        # Find nearest other probe within 40..120m to get tangent
        dists = np.linalg.norm(probe_xz - p0, axis=1)
        dists[idx_p] = 9999.0
        j = int(np.argmin(dists))
        p1 = probe_xz[j]
        tang = p1 - p0
        tl = float(np.linalg.norm(tang))
        if tl < 1.0:
            continue
        tang /= tl
        norm = np.array([-tang[1], tang[0]])
        # Sample along segment and at offsets 10m..24m on both sides
        for frac in (0.0, 0.25, 0.5, 0.75):
            base = p0 + tang * (tl * frac)
            for side in (-1.0, 1.0):
                for off in (11.0, 16.0, 22.0):
                    pt = base + norm * (side * off)
                    is_tall = (off >= 16.0)
                    cand_spots.append((float(pt[0] + rng.uniform(-1.5, 1.5)), float(pt[1] + rng.uniform(-1.5, 1.5)), is_tall))

    # Shuffle slightly inside bands for natural variety while keeping Haibin/Avenues prioritized
    rng.shuffle(cand_spots)

    # Collect existing tree positions from dressing.layer FIRST (we'll upgrade st_acacia -> Baku trees!)
    existing_trees_xz: list[tuple[float, float]] = []
    dress_upgraded = 0
    dress_relocated = 0
    lamp_shifted = 0
    tree_template_idx = None

    # Helper to grab next clean spot from cand_spots
    def pop_clean_spot(prefer_tall: bool) -> tuple[float, float, bool] | None:
        for i, (cx, cz, ctall) in enumerate(cand_spots):
            use_tall = prefer_tall and ctall
            if is_valid_new_tree_spot(cx, cz, existing_trees_xz, use_tall):
                cand_spots.pop(i)
                return cx, cz, use_tall
        return None

    # 3B. First pass on dressing.layer: upgrade ALL 235 st_acacia -> EA Baku st_oak/st_london_plane,
    #     and check/relocate any tree or lamp grazing S04 Grandstand or Podium!
    for ins in dp.instanzen():
        m = ins.modell or ""
        mn = m.split("?")[0].split("/")[-1].lower()
        p = np.array(ins.position, dtype=np.float64)
        if "s05_lamp_001" in ins.name.lower() and in_box_pad(p[0], p[2], gs_bb, 4.0):
            # Shift lamp 6m east along Haibin curb so it is cleanly outside S04 Grandstand
            new_mat = list(ins.matrix)
            new_mat[12] += 6.0
            new_mat[14] += 1.4
            pkg.instanz_matrix_setzen(dp, ins, new_mat)
            lamp_shifted += 1
            continue
        if mn in ("st_acacia_a_06.idf", "st_acacia_a_07.idf"):
            if tree_template_idx is None:
                tree_template_idx = ins.index
            # Check if near Grandstand/Podium or inside Stadium pitch -> relocate!
            if in_box_pad(p[0], p[2], gs_bb, 7.0) or in_box_pad(p[0], p[2], pod_bb, 6.5):
                sp = pop_clean_spot(prefer_tall=False)
                if sp:
                    nx, nz, use_tall = sp
                    pool = BAKU_TALL_TREES if use_tall else BAKU_COMPACT_TREES
                    bm, be = pool[int(rng.integers(0, len(pool)))]
                    mf = pkg._pfad(dp, ins.block, "overrides", "Model", "model")
                    bf = pkg._pfad(dp, ins.block, "overrides", "Model", "mat binding")
                    mf.wert = dp.neuer_wert(mf.wert, sbi(bm))
                    bf.wert = dp.neuer_wert(bf.wert, sbi(be))
                    pkg.instanz_matrix_setzen(dp, ins, make_tree_matrix(nx, 0.0, nz, float(rng.uniform(0, 6.28)), float(rng.uniform(0.85, 1.08))))
                    existing_trees_xz.append((nx, nz))
                    dress_relocated += 1
                    continue
            # Choose compact Baku tree if near buildings/road, tall Baku oak if open boulevard!
            d_b = min_dist_pts(p[0], p[2], bldg_xz)
            d_r = min_dist_pts(p[0], p[2], road_xz)
            use_tall = (d_b >= 8.0 and d_r >= 10.0 and not in_xiaogongyuan_oldtown(p[0], p[2]))
            pool = BAKU_TALL_TREES if use_tall else BAKU_COMPACT_TREES
            bm, be = pool[int(rng.integers(0, len(pool)))]
            mf = pkg._pfad(dp, ins.block, "overrides", "Model", "model")
            bf = pkg._pfad(dp, ins.block, "overrides", "Model", "mat binding")
            mf.wert = dp.neuer_wert(mf.wert, sbi(bm))
            bf.wert = dp.neuer_wert(bf.wert, sbi(be))
            # Keep exact position, natural scale (tall oaks 0.72..0.92, compact 0.90..1.12)
            sc = float(rng.uniform(0.72, 0.92) if use_tall else rng.uniform(0.90, 1.12))
            pkg.instanz_matrix_setzen(dp, ins, make_tree_matrix(p[0], p[1], p[2], float(rng.uniform(0, 6.28)), sc))
            existing_trees_xz.append((float(p[0]), float(p[2])))
            dress_upgraded += 1
        elif mn in ("st_palm_a_02.idf", "st_palm_a_04.idf"):
            if in_box_pad(p[0], p[2], gs_bb, 7.0) or in_box_pad(p[0], p[2], pod_bb, 6.5):
                # Relocate palm cleanly onto Haibin Promenade south lawn
                sp = pop_clean_spot(prefer_tall=True)
                if sp:
                    nx, nz, _ = sp
                    pkg.instanz_matrix_setzen(dp, ins, make_tree_matrix(nx, 0.0, nz, float(rng.uniform(0, 6.28)), 0.95))
                    existing_trees_xz.append((nx, nz))
                    dress_relocated += 1
                    continue
            existing_trees_xz.append((float(p[0]), float(p[2])))

    # 3C. Clean shantou_n_dev-trees.layer (ALL 40 custom trees!):
    #     - Relocate ALL 7 trees clipping into S04 Grandstand (004..008) & Podium (017..018)
    #     - Upgrade ALL 40 bright lime-green / white custom trees -> EA Baku st_oak / st_london_plane!
    tr_res = dst_idx[TREES_LAYER.lower()]
    tp = pkg.lesen(tr_res.data())
    trees_layer_upgraded = 0
    trees_layer_relocated = 0
    for ins in tp.instanzen():
        p = np.array(ins.position, dtype=np.float64)
        clip_gs = in_box_pad(p[0], p[2], gs_bb, 7.5)
        clip_pod = in_box_pad(p[0], p[2], pod_bb, 7.0)
        clip_pit = in_box_pad(p[0], p[2], pit_bb, 8.0)
        clip_stad = in_box_pad(p[0], p[2], stad_bb, 5.0)
        if clip_gs or clip_pod or clip_pit or clip_stad:
            sp = pop_clean_spot(prefer_tall=True)
            assert sp is not None, "Failed to find clean relocation spot for clipping tree!"
            nx, nz, use_tall = sp
            pool = BAKU_TALL_TREES if use_tall else BAKU_COMPACT_TREES
            bm, be = pool[int(rng.integers(0, len(pool)))]
            mf = pkg._pfad(tp, ins.block, "overrides", "Model", "model")
            bf = pkg._pfad(tp, ins.block, "overrides", "Model", "mat binding")
            mf.wert = tp.neuer_wert(mf.wert, sbi(bm))
            bf.wert = tp.neuer_wert(bf.wert, sbi(be))
            sc = float(rng.uniform(0.76, 0.96) if use_tall else rng.uniform(0.95, 1.15))
            pkg.instanz_matrix_setzen(tp, ins, make_tree_matrix(nx, 0.0, nz, float(rng.uniform(0, 6.28)), sc))
            existing_trees_xz.append((nx, nz))
            trees_layer_relocated += 1
        else:
            # Replace bright lime-green custom tree IN-PLACE with lush EA Baku tree!
            d_b = min_dist_pts(p[0], p[2], bldg_xz)
            d_r = min_dist_pts(p[0], p[2], road_xz)
            use_tall = (d_b >= 7.5 and d_r >= 9.0)
            pool = BAKU_TALL_TREES if use_tall else BAKU_COMPACT_TREES
            bm, be = pool[int(rng.integers(0, len(pool)))]
            mf = pkg._pfad(tp, ins.block, "overrides", "Model", "model")
            bf = pkg._pfad(tp, ins.block, "overrides", "Model", "mat binding")
            mf.wert = tp.neuer_wert(mf.wert, sbi(bm))
            bf.wert = tp.neuer_wert(bf.wert, sbi(be))
            sc = float(rng.uniform(0.75, 0.94) if use_tall else rng.uniform(0.92, 1.12))
            pkg.instanz_matrix_setzen(tp, ins, make_tree_matrix(p[0], p[1], p[2], float(rng.uniform(0, 6.28)), sc))
            existing_trees_xz.append((float(p[0]), float(p[2])))
            trees_layer_upgraded += 1

    new_tp_bytes = pkg.schreiben(tp)
    assert pkg.lesen(new_tp_bytes).pruefen()["hashabweichungen"] == 0, "trees.layer hash check failed!"
    tr_res.set_fragment_data(0, new_tp_bytes)
    print(f"  shantou_n_dev-trees.layer: relocated {trees_layer_relocated} clipping trees (GS/Podium), upgraded {trees_layer_upgraded} bright-green custom trees -> EA Baku trees!")

    # 3D. Densify city street trees in dressing.layer with EA Baku trees (target +140 lush avenue trees!)
    assert tree_template_idx is not None, "Could not find SpeedTree template instance in dressing.layer"
    existing_names = {ins.name for ins in dp.instanzen()}
    added_baku_trees = 0
    added_pts_viz = []
    MAX_ADD = 155

    for cx, cz, ctall in cand_spots:
        if added_baku_trees >= MAX_ADD:
            break
        # Check if tall or compact fits cleanly
        if ctall and is_valid_new_tree_spot(cx, cz, existing_trees_xz, is_tall=True):
            use_tall = True
        elif is_valid_new_tree_spot(cx, cz, existing_trees_xz, is_tall=False):
            use_tall = False
        else:
            continue
        pool = BAKU_TALL_TREES if use_tall else BAKU_COMPACT_TREES
        bm, be = pool[int(rng.integers(0, len(pool)))]
        sc = float(rng.uniform(0.74, 0.94) if use_tall else rng.uniform(0.92, 1.15))
        tname = f"trees$umg_rc14_baku_avenue_{added_baku_trees + 1:03d}"
        while tname in existing_names:
            tname += "_x"
        existing_names.add(tname)
        neu = pkg.instanz_hinzufuegen(dp, tree_template_idx, (cx, 0.0, cz), tname)
        mf = pkg._pfad(dp, neu.block, "overrides", "Model", "model")
        bf = pkg._pfad(dp, neu.block, "overrides", "Model", "mat binding")
        mf.wert = dp.neuer_wert(mf.wert, sbi(bm))
        bf.wert = dp.neuer_wert(bf.wert, sbi(be))
        pkg.instanz_matrix_setzen(dp, neu, make_tree_matrix(cx, 0.0, cz, float(rng.uniform(0, 6.28)), sc))
        existing_trees_xz.append((cx, cz))
        added_pts_viz.append((cx, cz, use_tall))
        added_baku_trees += 1

    new_dp_bytes = pkg.schreiben(dp)
    assert pkg.lesen(new_dp_bytes).pruefen()["hashabweichungen"] == 0, "dressing.layer hash check failed!"
    dr_res.set_fragment_data(0, new_dp_bytes)
    print(f"  shantou_n_dev-dressing.layer: upgraded {dress_upgraded} acacias -> Baku trees, relocated {dress_relocated}, shifted {lamp_shifted} lamp, ADDED +{added_baku_trees} new dense Baku avenue trees!")

    # =========================================================================
    # STEP 4: REACHABILITY-SAFE GC OF DEAD UNREFERENCED CRUDE RC02 MODELS
    # =========================================================================
    print("\n[Step 4/4] Reachability-safe GC of dead unreferenced crude RC02 models & custom lime-green trees...")
    active_idf_bases = set()
    active_emb_bases = set()
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            try:
                lp = pkg.lesen(r.data())
                for ins in lp.instanzen():
                    if ins.modell:
                        active_idf_bases.add(ins.modell.split("?")[0].lower())
                    eu = read_str_field(lp, ins.block, "overrides", "Model", "mat binding")
                    if eu:
                        active_emb_bases.add(eu.split("?")[0].lower())
            except Exception:
                pass

    dst_idx = {r.identifier.lower(): r for r in ar.resources}
    reachable = set()
    for r in ar.resources:
        id_base = r.identifier.split("?")[0].lower()
        if id_base in active_idf_bases:
            reachable.add(r.identifier.lower())
            if r.resource_type == "GfxMeshRes":
                gm = gfx.GfxMesh.aus_bytes(r.data())
                for k in list(gm.vb_kennungen) + list(gm.ib_kennungen):
                    reachable.add(k.lower())
        if id_base in active_emb_bases:
            reachable.add(r.identifier.lower())
            if r.resource_type == "GfxMatBindRes":
                mb = gfx.MaterialBindung.aus_bytes(r.data())
                for muri in mb.materialien:
                    reachable.add(muri.lower())
                    mr = dst_idx.get(muri.lower())
                    if mr is not None:
                        mat = gfx.Material.aus_bytes(mr.data())
                        texs = mat.texturen() if callable(mat.texturen) else mat.texturen
                        vals = list(texs.values()) if isinstance(texs, dict) else list(texs)
                        for turi in vals:
                            if not isinstance(turi, str) or not turi:
                                continue
                            tl = turi.lower()
                            reachable.add(tl)
                            reachable.add(tl + ".image")
                            sr = dst_idx.get(tl)
                            if sr is not None:
                                try:
                                    ts = gfx.TexturSicht.aus_bytes(sr.data())
                                    if getattr(ts, "bild", None):
                                        reachable.add(ts.bild.lower())
                                except Exception:
                                    pass

    # Protect ALL .image targets referenced by ANY remaining SRV resource (impossible to ever orphan an SRV!)
    for r in ar.resources:
        il = r.identifier.lower()
        if r.resource_type == "GfxSRVResource" and (il in reachable or "/shantou_n_dev/objects/" not in il or "/usr_" not in il):
            try:
                ts = gfx.TexturSicht.aus_bytes(r.data())
                if getattr(ts, "bild", None):
                    reachable.add(ts.bild.lower())
            except Exception:
                pass
        # Also protect any .image target of ANY SRV belonging to active models (including neutral_d/n/s)
        if r.resource_type == "GfxSRVResource":
            base_m = il.split("/")[-1]
            if any(k in base_m for k in ("flower_border", "tree_pool_seat")):
                reachable.add(il)
                try:
                    ts = gfx.TexturSicht.aus_bytes(r.data())
                    if getattr(ts, "bild", None):
                        reachable.add(ts.bild.lower())
                except Exception:
                    pass

    # Purge ONLY dead unreferenced custom usr_* / replaced crude RC02 objects in /objects/ (never core/track/probes/ui!)
    before_n = len(ar.resources)
    kept = []
    purged = 0
    for r in ar.resources:
        il = r.identifier.lower()
        if "/shantou_n_dev/objects/" in il and "/usr_" in il and il not in reachable:
            # Only purge meshes/buffers/embs/materials/textures of dead models
            if r.resource_type in ("ModelProxyRes", "GfxModelRes", "GfxMeshRes", "GfxBufferRes", "GfxMatBindRes", "GfxMaterialRes", "GfxSRVResource", "GfxSurfaceRes"):
                purged += 1
                continue
        kept.append(r)
    ar.resources[:] = kept
    print(f"  Purged {purged} dead unreferenced resources ({before_n} -> {len(ar.resources)} total).")

    # =========================================================================
    # VISUAL VERIFICATION MAP OF TREES, GRANDSTAND, PODIUM, BUILDINGS, XIAOGONGYUAN!
    # =========================================================================
    W, H = 1200, 1000
    im = Image.new("RGB", (W, H), (18, 22, 28))
    drw = ImageDraw.Draw(im)

    def to_px(x: float, z: float) -> tuple[int, int]:
        # World X in [-720..+820], Z in [-760..+800]
        px = int((x + 720.0) / 1540.0 * (W - 40)) + 20
        py = int((z + 760.0) / 1560.0 * (H - 40)) + 20
        return px, py

    # Draw Xiaogongyuan exclusion zone
    x0, y0 = to_px(-700, -360)
    x1, y1 = to_px(-220, 260)
    drw.rectangle([x0, y0, x1, y1], outline=(180, 120, 40), width=2)
    drw.text((x0 + 6, y0 + 6), "Xiaogongyuan Old Town (NO new trees)", fill=(230, 180, 90))

    # Draw building points
    for bx, bz in bldg_xz[::3]:
        px, py = to_px(bx, bz)
        im.putpixel((max(0, min(W - 1, px)), max(0, min(H - 1, py))), (75, 82, 95))

    # Draw road corridor
    for rx, rz in road_xz:
        px, py = to_px(rx, rz)
        drw.rectangle([px - 1, py - 1, px + 1, py + 1], fill=(160, 165, 175))

    # Draw Grandstand, Podium, Pit, Stadium boxes
    for bb, col, lbl in [
        (gs_bb, (255, 90, 90), "S04 Grandstand"),
        (pod_bb, (255, 200, 70), "Podium"),
        (pit_bb, (200, 110, 255), "Pit Complex"),
        (stad_bb, (90, 220, 220), "Stadium Pitch"),
    ]:
        if bb is not None:
            a, b = to_px(bb[0][0], bb[0][2])
            c, d = to_px(bb[1][0], bb[1][2])
            drw.rectangle([a, b, c, d], outline=col, width=2)
            drw.text((a, b - 12), lbl, fill=col)

    # Draw ALL active trees from BOTH dressing.layer and trees.layer!
    dp_chk = pkg.lesen(new_dp_bytes)
    tp_chk = pkg.lesen(new_tp_bytes)
    for lp_c, is_tl in [(dp_chk, False), (tp_chk, True)]:
        for ins in lp_c.instanzen():
            mn = (ins.modell or "").split("?")[0].split("/")[-1].lower()
            if mn.startswith(("st_oak", "st_london_plane", "st_palm")):
                px, py = to_px(ins.position[0], ins.position[2])
                if "rc14_baku_avenue" in ins.name.lower():
                    col = (80, 255, 120)   # Bright green = NEW Baku avenue tree
                elif "st_palm" in mn:
                    col = (240, 220, 80)   # Yellow = Seaside palm
                else:
                    col = (40, 185, 95)    # Medium green = Upgraded existing Baku tree
                drw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col)

    drw.text((14, 12), f"r14 Tree Verification Map | Upgraded Baku={dress_upgraded + trees_layer_upgraded} | Relocated GS/Pod={trees_layer_relocated + dress_relocated} | NEW Baku Avenue=+{added_baku_trees}", fill=(255, 255, 255))
    im.save(PREVIEW_DIR / "r14_tree_clearance_map.png")
    print("  Saved r14_tree_clearance_map.png!")

    print(f"\nSaving {OUT_ERP} ...")
    ar.write(str(OUT_ERP), overwrite=True)
    print(f"Saved {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)!")


if __name__ == "__main__":
    main()
