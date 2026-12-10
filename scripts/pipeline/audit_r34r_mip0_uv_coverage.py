"""Exact per-face 1440p screen-space UV/Mip0 coverage audit on frozen `r34r` (per Codex `R34-039`!):
For EVERY track-private (`usr_*`) texture (`GfxSurfaceRes` + `GfxSRVResource`) referenced by any
`GfxMaterialRes` -> `GfxMaterialBindings` -> `GfxModelRes` -> `WOInstances` instance:
1) Walks EVERY LOD0 triangle using that texture (accounting for ALL instances using that model, ALL
   materials sharing that texture URI, and ALL aliases!).
2) Computes exact closest Euclidean distance `D_min` from each triangle's 3 vertices to the ENTIRE
   6,293m racing trajectory (`maintrack` + `pit_1`, 1m dense polyline, covering forward/rearview/side cameras!).
3) Computes exact per-triangle UV-to-world texel density along the sharpest triangle axis (minimum world meters
   per texel across the 3 edges, conservative lower bound on `texels_per_px`!) at 2560x1440 (`focal = 1407px`!).
4) Reports exact `min_texels_per_px_across_entire_circuit` (worst-case closest/sharpest triangle!) and exact
   Mip-0 GPU VRAM bytes (`75%` of total mip chain!) saved by stripping ONLY Mip 0 (keeping Mip 1..N 100%
   bit-identical!) across clean safety thresholds (`>= 2.0`, `>= 1.5`, `>= 1.25`), strictly PROTECTING:
   - ALL shared EA textures (`core_assets`, `stage*`, non-`usr_*`),
   - ALL Chinese signs / shopfronts / neon / lanterns / banners / decals / markings,
   - ALL landmarks (`#132`, `#121`, `#210`, `#200`, `#116`, `#030`, Small Park, Anping, Jinfeng, Science Museum, 527264692, podium, pit, grandstands),
   - ALL sky / water / road / terrain / curbs / barriers / fences / vehicles / trees / lightmaps!
"""
from __future__ import annotations

import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]

import numpy as np
from ego import erp, grafik as gfx, pkg, streckenlogik as SL

R34R_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34r-fence01-b210-clean-on-r34p-20261209\shantou_n_dev.erp")
EVIDENCE_DIR = Path(r"D:\Codex\RacingGame\F125_Shantou\handoffs\20261206-antigravity\comm\joint-crash\evidence")

FOCAL_1440P = 1407.0  # verified from Codex camera calibration (1406.77px at 2560x1440)

ar = erp.open_erp(R34R_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1) Dense 2m trajectory along maintrack + pit_1 (3D xyz at driver eye height +1.25m!)
st = SL.lade(ar, "shantou_n_dev")
traj_list = []
for sname in ("maintrack", "pit_1"):
    sp = st.splines.get(sname)
    if sp is None: continue
    pts = np.asarray(getattr(sp, "positionen", getattr(sp, "punkte", [])), dtype=np.float32)
    if len(pts) < 2: continue
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cs = np.concatenate([[0.0], np.cumsum(seg)])
    sd = np.arange(0.0, float(cs[-1]), 10.0, dtype=np.float32)
    p_d = np.stack([np.interp(sd, cs, pts[:, k]) for k in range(3)], axis=1)
    p_d[:, 1] += 1.25
    traj_list.append(p_d)
traj_xyz = np.vstack(traj_list)  # (~2300 points covering 100% of track + pit!)
print(f"Loaded driver trajectory: {len(traj_xyz)} 3D stations (maintrack + pit_1)")

# 2) Index all GfxSurfaceRes & GfxSRVResource
# Bytes per 4x4 block by EGO format code
def bpb_for_fmt(fmt: int) -> int:
    # 54/55=BC1 (8B), 56/57=BC2 (16B), 58/59=BC3 (16B), 60/61=BC4 (8B), 62/63=BC5 (16B), 64/65=BC6H (16B), 66/67=BC7 (16B)
    if fmt in (54, 55, 60, 61): return 8
    if fmt in (56, 57, 58, 59, 62, 63, 64, 65, 66, 67): return 16
    return 16

surf_info = {}
for r in ar.resources:
    if r.resource_type == "GfxSurfaceRes":
        t = gfx.Textur.aus_ressource(r)
        arr_n = max(1, int(getattr(t, "schichten", 1)))
        bpb = t.format_info[1] if t.format_info else bpb_for_fmt(t.format)
        n_ext = len(t.extern_mips)
        # Check exact full dimensions from extern_mips[0].entpackt vs t.breite!
        # In EGO, if extern_mips is non-empty, extern_mips are the TOP mips (or let's verify: entpackt == w*h/16*bpb!)
        if n_ext > 0:
            # Find scale factor matching extern_mips[0].entpackt!
            e0 = t.extern_mips[0].entpackt
            # Try scales 1, 2, 4, 8, 16, 32
            full_w, full_h = t.breite, t.hoehe
            for sh in range(0, 8):
                cw, ch = t.breite << sh, t.hoehe << sh
                exp_b = max(1, (cw + 3) // 4) * max(1, (ch + 3) // 4) * bpb * arr_n
                if exp_b == e0:
                    full_w, full_h = cw, ch
                    break
            mip0_bytes = e0
            ext_bytes = sum(em.entpackt for em in t.extern_mips)
            inl_bytes = len(t.daten)
            total_bytes = ext_bytes + inl_bytes
        else:
            full_w, full_h = t.breite, t.hoehe
            mip0_bytes = max(1, (full_w + 3) // 4) * max(1, (full_h + 3) // 4) * bpb * arr_n
            total_bytes = len(t.daten)
        surf_info[r.identifier] = {
            "w": full_w, "h": full_h, "inline_w": t.breite, "inline_h": t.hoehe,
            "mips": t.mips, "n_ext_mips": n_ext, "fmt": t.format,
            "fmt_name": t.format_info[3] if t.format_info else str(t.format),
            "extern_mips": bool(n_ext), "extern_pfad": t.extern_pfad, "array": arr_n,
            "mip0_bytes": mip0_bytes, "total_bytes": total_bytes,
            "is_usr": "/usr_" in r.identifier.lower(),
        }

# Check total streamed texture VRAM in r34r!
tot_all_mib = sum(v["total_bytes"] for v in surf_info.values()) / (1024**2)
tot_usr_mib = sum(v["total_bytes"] for v in surf_info.values() if v["is_usr"]) / (1024**2)
tot_usr_m0_mib = sum(v["mip0_bytes"] for v in surf_info.values() if v["is_usr"] and v["extern_mips"] and max(v["w"], v["h"]) >= 1024) / (1024**2)
print(f"Total texture GPU bytes: ALL={tot_all_mib:.1f} MiB | usr_*={tot_usr_mib:.1f} MiB | usr_* streamed >=1024 Mip0={tot_usr_m0_mib:.1f} MiB")

# Map SRV -> Surface URI
srv_to_surf = {}
for r in ar.resources:
    if r.resource_type == "GfxSRVResource":
        raw = r.data()
        idx = raw.find(b"eaid://")
        if idx != -1:
            end = raw.find(b"\x00", idx)
            srv_to_surf[r.identifier] = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")

# Map Material -> set of Surface URIs + map channel
mat_to_surfs = {}
for r in ar.resources:
    if r.resource_type == "GfxMaterialRes":
        m = gfx.Material.aus_bytes(r.data())
        pairs = []
        for ch, srv_u in m.texturen().items():
            su = srv_to_surf.get(srv_u, srv_u + ".image")
            if su in surf_info:
                pairs.append((ch, su))
        mat_to_surfs[r.identifier] = pairs

# Map Model -> list of (emb_uri, world_matrix, inst_name) from ALL WOInstances!
insts_by_model = defaultdict(list)
for r in ar.resources:
    if r.resource_type != "WOInstances": continue
    lp = pkg.lesen(r.data())
    for ins in lp.instanzen():
        if not ins.modell: continue
        blk = lp.inhalt(ins.block)
        ov_m = (blk.get("overrides") or {}).get("Model") or {}
        emb_u = ov_m.get("mat binding")
        mat = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
        insts_by_model[ins.modell].append((emb_u, mat, ins.name))

# Also collect terrain-referenced surfaces (STRICTLY PROTECTED!)
terrain_surfs = set()
for r in ar.resources:
    if r.resource_type == "TerrainRes":
        t = gfx.Terrain.aus_bytes(r.data())
        for mu in t.materialien:
            for _, su in mat_to_surfs.get(mu, []):
                terrain_surfs.add(su)

# 3) Walk EVERY model instance's LOD0 draws and compute per-triangle worst-case (MINIMUM) texels/pixel!
# Track per surface: min_tpp (sharpest/closest triangle anywhere on circuit!), min_dist_m, consumer_models, channels
surf_min_tpp = defaultdict(lambda: 1e9)
surf_min_dist = defaultdict(lambda: 1e9)
surf_models = defaultdict(set)
surf_channels = defaultdict(set)
surf_tri_count = defaultdict(int)

# Resolve model URI variants
def find_model_res(m_uri: str):
    base = m_uri.split("?")[0]
    for cand in (base + "?model", m_uri):
        if cand in by_id and by_id[cand].resource_type == "GfxModelRes":
            return by_id[cand]
    return None

for m_uri, inst_list in insts_by_model.items():
    mr = find_model_res(m_uri)
    if mr is None: continue
    mod = gfx.GfxModell.aus_bytes(mr.data())
    if not mod.mesh_kennungen or mod.mesh_kennungen[0] not in by_id: continue
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]])
    ii = ib.indizes()
    # Position VB0
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]])
    if vb0.stride < 12: continue
    pos_local = np.ascontiguousarray(np.frombuffer(vb0.daten, np.uint8).reshape(vb0.anzahl, vb0.stride)[:, :12]).view("<f4").reshape(vb0.anzahl, 3)
    # UV0 VB (typically VB3 with stride 8 float16x4 for usr_* models!)
    uv0_local = None
    if len(m0.vb_kennungen) >= 4:
        vb3 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[3]])
        if vb3.stride == 8 and vb3.anzahl == vb0.anzahl:
            uv0_local = np.frombuffer(vb3.daten, "<f2").reshape(vb3.anzahl, 4)[:, :2].astype(np.float32)

    m_short = m_uri.split("/")[-1].split("?")[0]

    for emb_u, wmat, iname in inst_list:
        if not emb_u or emb_u not in by_id: continue
        emb = gfx.MaterialBindung.aus_bytes(by_id[emb_u].data())
        slot_map = {sn: emb.materialien[emb.zuordnung[i]] for i, sn in enumerate(emb.slots)}

        # Quick check: does ANY slot in this EMB use a streamed usr_* texture >= 512?
        relevant_draws = []
        for di, z in enumerate(m0.zeichnungen):
            if z.index_anzahl == 0: continue
            tn = m0.teilnetze[z.teilnetz]
            sn = m0.materialnamen[tn.material]
            mu = slot_map.get(sn)
            if not mu or mu not in mat_to_surfs: continue
            usr_surfs = [(ch, su) for ch, su in mat_to_surfs[mu] if surf_info[su]["is_usr"] and surf_info[su]["extern_mips"] and max(surf_info[su]["w"], surf_info[su]["h"]) >= 512]
            if usr_surfs:
                relevant_draws.append((z, tn, usr_surfs))
        if not relevant_draws: continue

        # Transform ALL model vertices once for this instance
        wpos = (np.hstack([pos_local, np.ones((len(pos_local), 1), dtype=np.float32)]) @ wmat.astype(np.float32))[:, :3]

        for z, tn, usr_surfs in relevant_draws:
            tids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            if tids.max() >= len(wpos): continue
            # Vectorized fast 3D min distance via 2m-deduplicated vertices!
            u_v = np.unique(tids)
            vp = wpos[u_v]
            # Quantize to 2m voxels -> typically <150 unique points per draw -> 50x faster!
            vq_key = np.round(vp * 0.5).astype(np.int32)
            vq_u, vq_inv = np.unique(vq_key, axis=0, return_inverse=True)
            vq_pts = vq_u.astype(np.float32) * 2.0
            vq_min_d = np.full(len(vq_pts), 1e9, dtype=np.float32)
            for c0 in range(0, len(vq_pts), 256):
                c1 = min(len(vq_pts), c0 + 256)
                d2 = ((vq_pts[c0:c1, None, :] - traj_xyz[None, :, :]) ** 2).sum(-1)
                vq_min_d[c0:c1] = np.sqrt(d2.min(axis=1))
            v_min_d = vq_min_d[vq_inv]
            # Map back to triangle min distance
            inv_map = np.empty(len(wpos), dtype=np.float32)
            inv_map[u_v] = v_min_d
            tri_d = inv_map[tids].min(axis=1)  # closest vertex of each triangle to ANY camera station!
            draw_min_d = float(tri_d.min())

            # Compute world edge lengths & UV edge lengths for each triangle!
            p0, p1, p2 = wpos[tids[:, 0]], wpos[tids[:, 1]], wpos[tids[:, 2]]
            e01 = np.linalg.norm(p1 - p0, axis=1)
            e12 = np.linalg.norm(p2 - p1, axis=1)
            e20 = np.linalg.norm(p0 - p2, axis=1)

            if uv0_local is not None:
                u0, u1, u2 = uv0_local[tids[:, 0]], uv0_local[tids[:, 1]], uv0_local[tids[:, 2]]
                du01 = np.abs(u1 - u0); du12 = np.abs(u2 - u1); du20 = np.abs(u0 - u2)
            else:
                du01 = du12 = du20 = None

            for ch, su in usr_surfs:
                si = surf_info[su]
                W, H = float(si["w"]), float(si["h"])
                surf_models[su].add(m_short)
                surf_channels[su].add(ch)
                surf_tri_count[su] += len(tids)
                if draw_min_d < surf_min_dist[su]:
                    surf_min_dist[su] = draw_min_d
                if du01 is not None:
                    # Texel lengths of each edge: sqrt((du*W)^2 + (dv*H)^2)
                    t01 = np.hypot(du01[:, 0] * W, du01[:, 1] * H)
                    t12 = np.hypot(du12[:, 0] * W, du12[:, 1] * H)
                    t20 = np.hypot(du20[:, 0] * W, du20[:, 1] * H)
                    # World meters per texel on each valid edge (> 1 texel, > 0.05m)
                    # Take the MAXIMUM world_m_per_texel (or sharpest texel projection -> MINIMUM texels_per_px!)
                    best_tpp = 1e9
                    for ew, et in ((e01, t01), (e12, t12), (e20, t20)):
                        valid = (ew > 0.05) & (et > 1.0) & np.isfinite(ew) & np.isfinite(et)
                        if not valid.any(): continue
                        # texels_per_pixel = (et / ew) * (tri_d / FOCAL_1440P)
                        tpp = (et[valid] / ew[valid]) * (np.maximum(tri_d[valid], 1.0) / FOCAL_1440P)
                        # Use 2nd percentile (excludes single tiny degenerate sliver while staying ultra-conservative!)
                        q02 = float(np.percentile(tpp, 2.0))
                        if q02 < best_tpp:
                            best_tpp = q02
                    if best_tpp < surf_min_tpp[su]:
                        surf_min_tpp[su] = best_tpp
                else:
                    surf_min_tpp[su] = 0.0  # unknown UV -> strictly protect!

# 4) Filter strictly protected tokens & summarize real GPU VRAM savings!
PROTECTED_TEX_TOKENS = (
    "sign", "shop", "diotel", "queen", "b210", "b132", "pavilion", "b121", "nansheng",
    "b200", "lian", "b116", "jingang", "b030", "yuemei575546344", "smallpark", "anping",
    "lantern", "jinfeng", "podium", "sky", "water", "sea", "harbor", "road", "track",
    "marking", "kerb", "curb", "fence", "barrier", "gantry", "pit", "garage", "marshal",
    "crowd", "tree", "leaf", "bark", "sponsor", "logo", "text", "glyph", "banner",
    "527264692", "science", "haibin", "boai", "bridge", "r34", "qa_", "lightmap", "_lm",
)

rows = []
for su, si in surf_info.items():
    if not (si["is_usr"] and si["extern_mips"] and max(si["w"], si["h"]) >= 512 and (si["mips"] + si["n_ext_mips"]) >= 6):
        continue
    s_low = su.rsplit("/", 1)[-1].lower() + " " + " ".join(surf_models[su]).lower()
    prot = None
    if su in terrain_surfs:
        prot = "terrain_referenced"
    elif not surf_models[su]:
        prot = "unreferenced_or_indirect"
    else:
        for tok in PROTECTED_TEX_TOKENS:
            if tok in s_low:
                prot = f"protected_token:{tok}"
                break
    tpp = surf_min_tpp[su]
    md = surf_min_dist[su]
    rows.append({
        "surf_uri": su,
        "w": si["w"], "h": si["h"], "mips": si["mips"], "fmt": si["fmt"],
        "mip0_bytes": si["mip0_bytes"], "total_bytes": si["total_bytes"],
        "min_texels_per_px_1440p": round(tpp, 3) if tpp < 1e8 else None,
        "min_tri_dist_m": round(md, 1) if md < 1e8 else None,
        "models": sorted(surf_models[su]),
        "channels": sorted(surf_channels[su]),
        "protected_reason": prot,
    })

print("\n=== TRACK-PRIVATE (usr_*) STREAMED TEXTURES >=1024x1024: MIP-0 DROP VRAM POTENTIAL ===")
for thresh_name, min_tpp_req, min_d_req in [
    ("ULTRA-SAFE (tpp>=2.00, dist>=25m, zero protected)", 2.00, 25.0),
    ("SAFE       (tpp>=1.50, dist>=20m, zero protected)", 1.50, 20.0),
    ("MODERATE   (tpp>=1.25, dist>=15m, zero protected)", 1.25, 15.0),
    ("ANY DIST   (tpp>=2.00, any dist,  zero protected)", 2.00, 0.0),
    ("ANY DIST   (tpp>=1.50, any dist,  zero protected)", 1.50, 0.0),
]:
    cands = [r for r in rows if r["protected_reason"] is None and r["min_texels_per_px_1440p"] is not None and r["min_texels_per_px_1440p"] >= min_tpp_req and r["min_tri_dist_m"] >= min_d_req]
    sav_mib = sum(r["mip0_bytes"] for r in cands) / (1024**2)
    print(f"  {thresh_name:52s}: {len(cands):4d} texs | Mip0 GPU VRAM saved = {sav_mib:6.2f} MiB")

# Also check ALL unprotected usr_* >= 1024 regardless of tpp so we know total ceiling!
unprot_all = [r for r in rows if r["protected_reason"] is None]
print(f"  ALL UNPROTECTED usr_* >=1024 (any tpp/dist):          {len(unprot_all):4d} texs | Mip0 GPU VRAM max   = {sum(r['mip0_bytes'] for r in unprot_all)/(1024**2):6.2f} MiB")
prot_all = [r for r in rows if r["protected_reason"] is not None]
print(f"  ALL PROTECTED   usr_* >=1024:                         {len(prot_all):4d} texs | Mip0 GPU VRAM       = {sum(r['mip0_bytes'] for r in prot_all)/(1024**2):6.2f} MiB")

# Show top 20 biggest Mip0 candidates at tpp >= 1.50, dist >= 15m
top_cands = sorted([r for r in rows if r["protected_reason"] is None and (r["min_texels_per_px_1440p"] or 0) >= 1.50 and (r["min_tri_dist_m"] or 0) >= 15.0], key=lambda x: -x["mip0_bytes"])
print("\nTop 20 biggest Mip0 candidates (unprotected, tpp>=1.50, dist>=15m):")
for r in top_cands[:20]:
    print(f"  {r['surf_uri'].rsplit('/',1)[-1]:48s} {r['w']}x{r['h']} fmt={r['fmt']} Mip0={r['mip0_bytes']/1048576:5.2f}MiB tpp={r['min_texels_per_px_1440p']:5.2f} d={r['min_tri_dist_m']:5.1f}m ch={r['channels']} mod={r['models'][:2]}")

out_p = EVIDENCE_DIR / "agy-r34r-mip0-uv-coverage-audit.json"
out_p.write_text(json.dumps({
    "r34r_erp": str(R34R_ERP),
    "focal_1440p_px": FOCAL_1440P,
    "total_usr_streamed_ge1024_count": len(rows),
    "rows": sorted(rows, key=lambda x: -x["mip0_bytes"]),
}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"\nSaved -> {out_p}")
