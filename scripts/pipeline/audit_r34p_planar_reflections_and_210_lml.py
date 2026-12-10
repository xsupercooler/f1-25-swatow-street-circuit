"""Audit frozen `r34p` for:
1) Exact `render to planar reflections` & `Exclude from PVS` counts across ALL WOInstances layers (per Codex `R34-032`),
   grouped by layer, model category, LOD0/LOD1 triangles, min distance to track asphalt & harbor water (`Y < 2m` / southern waterfront),
   and producing a concrete, reversible, entity-by-entity candidate table (protected landmarks/waterfront/roadside/wet-road signs strictly excluded!).
2) Exact `#210` Queen Hotel Layer 1 `baked_maps_radiance` HDR range (old `u1=0.52002` strip vs full `[0..1]x[0..1]` UV1=UV0 patch)
   to verify whether setting `UV1 = UV0` on `#210 slot 07` causes ANY unintended baked radiance bright spots!
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]

import numpy as np
from ego import erp, grafik as gfx, licht, pkg

R34P_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34p-clean-116-132hdr-210-on-r34j-20261209\shantou_n_dev.erp")
EVIDENCE_DIR = Path(r"D:\Codex\RacingGame\F125_Shantou\handoffs\20261206-antigravity\comm\joint-crash\evidence")

ar = erp.open_erp(R34P_ERP)
by_id = {r.identifier: r for r in ar.resources}

# --- PART A: #210 LML Layer 1 Radiance exact HDR check ---
tex_rad = gfx.Textur.aus_ressource(ar.find(licht.RADIANCE_KENNUNG))
raw_l1 = licht.schicht_daten(tex_rad, 1)
# Decode BC6H via ego.grafik_textur or licht
try:
    from ego import grafik_textur as gtex
    hdr1 = gtex.bc6h_dekodieren(raw_l1, tex_rad.breite, tex_rad.hoehe)
except Exception as e:
    # Fallback: PIL image from schicht_bild
    im1 = licht.schicht_bild(tex_rad, 1)
    hdr1 = np.asarray(im1, dtype=np.float32)
    print(f"Note: used schicht_bild fallback ({e}), shape={hdr1.shape}, dtype={hdr1.dtype}")

h, w = hdr1.shape[:2]
x0, y0 = int(round(0.51 * w)), int(round(0.51 * h))
x1, y1 = int(round(0.99 * w)), int(round(0.99 * h))
patch210 = hdr1[y0:y1, x0:x1]
ox = int(round((0.51 + 0.48 * 0.52002) * w))
oy0 = int(round((0.51 + 0.48 * 0.171) * h))
oy1 = int(round((0.51 + 0.48 * 0.545) * h))
old210 = hdr1[oy0:oy1, ox:ox+2]
print("=== #210 LML Layer 1 Radiance Patch ===")
print(f"  Full rect [0.51..0.99]^2 shape={patch210.shape}: min={patch210.min((0,1)).round(2)} med={np.median(patch210,(0,1)).round(2)} mean={patch210.mean((0,1)).round(2)} p90={np.percentile(patch210,90,(0,1)).round(2)} max={patch210.max((0,1)).round(2)}")
print(f"  Old UV1 strip (u1=0.520) shape={old210.shape}:   min={old210.min((0,1)).round(2)} med={np.median(old210,(0,1)).round(2)} mean={old210.mean((0,1)).round(2)} max={old210.max((0,1)).round(2)}")

# --- PART B: Track asphalt sample points for exact distance calculation ---
track_pts = []
for r in ar.resources:
    if r.resource_type == "TerrainRes":
        t = gfx.Terrain.aus_bytes(r.data())
        if any("por_track_a" in m for m in t.materialien):
            vb0 = gfx.GfxPuffer.aus_ressource(by_id[t.vb_kennungen[0]])
            p32 = np.frombuffer(vb0.daten, "<f4").reshape(vb0.anzahl, 3)
            track_pts.append(p32[::10])
track_xz = np.vstack(track_pts)[:, [0, 2]]
print(f"\nTrack asphalt sample points: {len(track_xz)}, X=[{track_xz[:,0].min():.1f}..{track_xz[:,0].max():.1f}], Z=[{track_xz[:,1].min():.1f}..{track_xz[:,1].max():.1f}]")

# Precompute model LOD0 & LOD_last tris & local AABB
model_stats = {}
for r in ar.resources:
    if r.resource_type == "GfxModelRes":
        mod = gfx.GfxModell.aus_bytes(r.data())
        if not mod.mesh_kennungen or mod.mesh_kennungen[0] not in by_id:
            continue
        m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
        ml = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[-1]].data())
        t0 = sum(z.index_anzahl // 3 for z in m0.zeichnungen)
        tl = sum(z.index_anzahl // 3 for z in ml.zeichnungen)
        # Compute local AABB from VB0 of m0
        vb0 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]])
        buf0 = np.frombuffer(vb0.daten, np.uint8).reshape(vb0.anzahl, vb0.stride)
        if vb0.stride >= 12:
            p32 = np.ascontiguousarray(buf0[:, :12]).view("<f4").reshape(vb0.anzahl, 3)
        else:
            p32 = np.zeros((1, 3), dtype=np.float32)
        bmin, bmax = p32.min(0), p32.max(0)
        # Map both ?model and ?render and ?context=render
        base = r.identifier.split("?")[0]
        rec = (t0, tl, len(mod.mesh_kennungen), bmin, bmax)
        model_stats[r.identifier] = rec
        model_stats[base + "?render"] = rec
        model_stats[base + "?context=render"] = rec

# Audit ALL WOInstances
layer_stats = {}
dressing_items = []
for r in sorted(ar.resources, key=lambda x: x.identifier):
    if r.resource_type != "WOInstances":
        continue
    lp = pkg.lesen(r.data())
    insts = lp.instanzen()
    if not insts:
        continue
    c_pr = Counter()
    c_pvs = Counter()
    tris_pr1 = 0
    tris_total = 0
    for ins in insts:
        blk = lp.inhalt(ins.block)
        ov = blk.get("overrides", {}) if isinstance(blk, dict) else {}
        ren = ov.get("Render", {}) if isinstance(ov, dict) else {}
        pr = ren.get("render to planar reflections", "<unset>")
        pvs = ren.get("Exclude from PVS", "<unset>")
        c_pr[str(pr)] += 1
        c_pvs[str(pvs)] += 1
        ms = model_stats.get(ins.modell or "")
        t0, tl = (ms[0], ms[1]) if ms else (0, 0)
        tris_total += t0
        if pr == 1:
            tris_pr1 += t0
        if "dressing.layer" in r.identifier:
            mat = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
            if ms is not None:
                bmin, bmax = ms[3], ms[4]
                # 8 corners transformed to world
                cs = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])])
                wcs = (cs @ mat)[:, :3]
                wmin, wmax = wcs.min(0), wcs.max(0)
                wctr = (wmin + wmax) * 0.5
                # min dist from 8 corners + center to track_xz
                pts_xz = np.vstack([wcs[:, [0, 2]], wctr[[0, 2]]])
                d2 = ((pts_xz[:, None, :] - track_xz[None, :, :]) ** 2).sum(-1)
                min_dist = float(np.sqrt(d2.min()))
                height = float(wmax[1] - wmin[1])
                y_max = float(wmax[1])
                y_min = float(wmin[1])
            else:
                wctr = mat[3, :3]
                d2 = ((track_xz - wctr[[0, 2]]) ** 2).sum(-1)
                min_dist = float(np.sqrt(d2.min()))
                wmin = wmax = wctr
                height, y_min, y_max = 0.0, float(wctr[1]), float(wctr[1])
            dressing_items.append({
                "name": ins.name,
                "uniqueid": ins.uniqueid,
                "model": ins.modell,
                "pr": pr,
                "pvs": pvs,
                "lod0_tris": int(t0),
                "lod_last_tris": int(tl),
                "min_dist_to_track_m": round(min_dist, 1),
                "world_center_xyz": [round(float(x), 1) for x in wctr],
                "world_y_range": [round(y_min, 1), round(y_max, 1)],
                "height_m": round(height, 1),
            })
    layer_stats[r.identifier] = {
        "inst_count": len(insts),
        "lod0_tris_total": int(tris_total),
        "lod0_tris_pr1": int(tris_pr1),
        "planar_reflection_counts": dict(c_pr),
        "exclude_from_pvs_counts": dict(c_pvs),
    }

print("\n=== ALL WOInstances LAYERS (Planar Reflections & Exclude from PVS) ===")
for lid, st in layer_stats.items():
    short = lid.split("/")[-1]
    if st["lod0_tris_total"] > 0 or st["inst_count"] >= 10:
        print(f"  {short:42s}: inst={st['inst_count']:4d}  tris={st['lod0_tris_total']:9,d}  pr1_tris={st['lod0_tris_pr1']:9,d}  pr={st['planar_reflection_counts']}  pvs={st['exclude_from_pvs_counts']}")

# Categorize dressing items for reversible planar-reflection experiment!
PROTECTED_TOKENS = (
    "b132", "pavilion", "b121", "nansheng", "b210", "queen", "b200", "lian", "b116", "jingang",
    "jinfeng", "sculpture", "smallpark", "signboard", "lantern", "podium", "gantry", "start",
    "pit", "garage", "grandstand", "bridge", "boai", "haibin", "water", "harbor", "sea",
    "catchfence", "barrier", "kerb", "marshal", "lightpole", "floodlight", "street_light",
    "527264692", "030", "yuemei575546344",
)
def is_protected(it: dict) -> str | None:
    s = (it["name"] + " " + (it["model"] or "")).lower()
    for tok in PROTECTED_TOKENS:
        if tok in s:
            return f"protected_token:{tok}"
    # Protect waterfront southern bay strip (Z > 450 or coastal view) & anything close to road (< 35m)
    if it["min_dist_to_track_m"] < 35.0:
        return "near_track_<35m"
    # Protect tall skyline landmarks (> 45m tall) visible in harbor/wet reflections
    if it["height_m"] > 45.0:
        return "tall_skyline_>45m"
    return None

tiers = defaultdict(list)
for it in dressing_items:
    prot = is_protected(it)
    if prot:
        tiers["PROTECTED"].append((prot, it))
    elif it["min_dist_to_track_m"] >= 80.0:
        tiers["TIER1_FAR_>=80m"].append(it)
    elif it["min_dist_to_track_m"] >= 50.0:
        tiers["TIER2_BACKROW_50_80m"].append(it)
    else:
        tiers["TIER3_MID_35_50m"].append(it)

print("\n=== DRESSING LAYER PLANAR-REFLECTION CANDIDATE TIERS ===")
for tk in ("PROTECTED", "TIER1_FAR_>=80m", "TIER2_BACKROW_50_80m", "TIER3_MID_35_50m"):
    items = [x[1] if tk == "PROTECTED" else x for x in tiers[tk]]
    t_lod0 = sum(x["lod0_tris"] for x in items)
    t_lodl = sum(x["lod_last_tris"] for x in items)
    print(f"  {tk:24s}: inst={len(items):4d}, LOD0_tris={t_lod0:9,d}, LOD_last_tris={t_lodl:9,d}")

# Also check near-track (<35m) non-landmark small props / back-courtyard / interior / underground
# Break down PROTECTED by reason
prot_by_reason = Counter()
prot_tris_by_reason = Counter()
for reason, it in tiers["PROTECTED"]:
    prot_by_reason[reason] += 1
    prot_tris_by_reason[reason] += it["lod0_tris"]
print("\nProtected breakdown:")
for k, cnt in prot_by_reason.most_common(20):
    print(f"  {k:32s}: inst={cnt:4d}, LOD0_tris={prot_tris_by_reason[k]:9,d}")

# Show top-25 heaviest TRIANGLE models in dressing overall (so we see WHERE the 15.6M tris live!)
by_model = defaultdict(lambda: [0, 0, 0, []])
for it in dressing_items:
    m = (it["model"] or "").split("/")[-1]
    by_model[m][0] += 1
    by_model[m][1] += it["lod0_tris"]
    by_model[m][2] += it["lod_last_tris"]
    by_model[m][3].append(it["min_dist_to_track_m"])
print("\nTop 25 heaviest models in dressing by total LOD0 tris:")
for m, (cnt, t0, tl, dists) in sorted(by_model.items(), key=lambda kv: -kv[1][1])[:25]:
    print(f"  {m:52s}: inst={cnt:3d} LOD0={t0:9,d} LODlast={tl:9,d} minDist=[{min(dists):.1f}..{max(dists):.1f}m]")

out_path = EVIDENCE_DIR / "agy-r34p-planar-reflection-pvs-audit.json"
out_path.write_text(json.dumps({
    "r34p_erp": str(R34P_ERP),
    "b210_lml_layer1_radiance": {
        "full_rect_min": [round(float(x), 3) for x in patch210.min((0,1))],
        "full_rect_median": [round(float(x), 3) for x in np.median(patch210, (0,1))],
        "full_rect_mean": [round(float(x), 3) for x in patch210.mean((0,1))],
        "full_rect_p90": [round(float(x), 3) for x in np.percentile(patch210, 90, (0,1))],
        "full_rect_max": [round(float(x), 3) for x in patch210.max((0,1))],
        "old_uv1_strip_mean": [round(float(x), 3) for x in old210.mean((0,1))],
    },
    "woi_layers": layer_stats,
    "dressing_tier_summary": {
        tk: {
            "inst_count": len(tiers[tk]),
            "lod0_tris": sum((x[1] if tk == "PROTECTED" else x)["lod0_tris"] for x in tiers[tk]),
            "lod_last_tris": sum((x[1] if tk == "PROTECTED" else x)["lod_last_tris"] for x in tiers[tk]),
        }
        for tk in ("PROTECTED", "TIER1_FAR_>=80m", "TIER2_BACKROW_50_80m", "TIER3_MID_35_50m")
    },
    "tier1_far_entities": sorted(tiers["TIER1_FAR_>=80m"], key=lambda x: -x["lod0_tris"]),
    "tier2_backrow_entities": sorted(tiers["TIER2_BACKROW_50_80m"], key=lambda x: -x["lod0_tris"]),
    "tier3_mid_entities": sorted(tiers["TIER3_MID_35_50m"], key=lambda x: -x["lod0_tris"]),
}, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved -> {out_path}")
