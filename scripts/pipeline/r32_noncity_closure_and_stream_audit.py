"""Full ERP Reference-Closure & Non-City VRAM Audit on frozen `r31c-stream-cubemapfix-srvfix` / `r30d` (READ-ONLY):
Answers Codex 20261209-CODEX-R32-005 Action 2: Where is the remaining >=0.33-0.60 GiB needed to bring
Steam whole-card peak from 9.325 GiB stably <= 9.00 GiB (with safety margin)?
Checks:
  1) Exact active reference closure from ALL .layer / .wep / scene-graph roots -> models -> meshes/buffers/embs -> materials -> SRVs -> GfxSurfaceRes!
     Separates STRICTLY UNREFERENCED (dead/orphaned) resources (with zero path from any layer, UI, sky, IBL, terrain, probe, or shader!)
     vs ACTIVE NON-CITY resources vs ACTIVE CITY resources.
  2) Exact breakdown of ALL remaining inline GfxSurfaceRes in `r31c-stream-cubemapfix-srvfix` (which ones are still inline, by category & size).
  3) Exact breakdown of ALL GfxBufferRes in `r32-lossless-vshare` (city vs non-city, active vs orphaned, top 30 non-city buffers!).
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R31C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r31c-stream-cubemapfix-srvfix-20261209/shantou_n_dev.erp"
R32_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r32-lossless-vshare-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

EAID_RE = re.compile(rb"eaid://[A-Za-z0-9_./?:=&+\-%]+")


def main():
    ar = erp.open_erp(str(R31C_ERP))
    rmap = {r.identifier: r for r in ar.resources}
    print(f"Loaded r31c ERP: {len(ar.resources)} resources.")

    # Step 1: Build complete directed dependency graph by scanning ALL eaid:// URI references inside EVERY resource!
    # Also identify root resources: all .layer, .wep, .scene, .trackspacespline, .crowdplacement, .ai, .pvs,
    # lightprobes, sky, ibl, timeofday, postprocess, fog, lights, terrain, ui/osd, baked_maps, and anything non-object/non-buffer/non-surface/non-mat!
    non_leaf_roots = set()
    ref_graph: dict[str, set[str]] = {}
    for r in ar.resources:
        rid = r.identifier
        rt = r.resource_type
        # Root types (everything that isn't a purely referenced asset: mesh/model/buffer/mat/emb/srv/surface)
        if rt not in ("GfxBufferRes", "GfxMeshRes", "GfxModelRes", "ModelProxyRes", "GfxMatBindRes", "GfxMaterialRes", "GfxSRVResource", "GfxSurfaceRes"):
            non_leaf_roots.add(rid)
        # Also protect critical global textures/probes/baked/ui/sky/ibl/terrain/garage/pit/podium/road/crowd/car
        rl = rid.lower()
        if any(k in rl for k in ["baked_maps", "probe", "sky", "ibl", "envmap", "cubemap", "lut", "ui/", "osd", "minimap", "terrain", "track_surface", "tracksurface", "skidmark", "road_mark", "grid", "kerb", "curb", "pit", "garage", "podium", "crowd", "vehicle", "car", "safety", "marshal", "vfx", "audio", "font"]):
            non_leaf_roots.add(rid)

        # Extract all eaid:// strings from all fragments except large raw pixel/vertex payload fragments
        refs = set()
        for fi, f in enumerate(r.fragments):
            if rt in ("GfxBufferRes", "GfxSurfaceRes") and fi == 1:
                continue
            raw = f.read()
            for m in EAID_RE.findall(raw):
                s = m.decode("ascii", errors="ignore")
                refs.add(s)
                # Normalize ?context=render -> ?model, ?render, .emb?context=default
                base = s.split("?")[0]
                if base.endswith(".idf"):
                    refs.add(base + "?model")
                    refs.add(base + "?render")
                    refs.add(base[:-4] + ".emb?context=default")
                if base.endswith(".tif"):
                    refs.add(base)
                    refs.add(base + ".image")
        ref_graph[rid] = refs

    # BFS reachability from non_leaf_roots
    reachable = set(non_leaf_roots)
    queue = list(non_leaf_roots)
    while queue:
        cur = queue.pop()
        for nxt in ref_graph.get(cur, ()):
            if nxt in rmap and nxt not in reachable:
                reachable.add(nxt)
                queue.append(nxt)

    # Also add ?model -> all ?lod=...&mesh, vb, ib, .emb companions for any reachable .idf
    # (already covered by EAID_RE inside ?model and ?mesh!)

    unreach_by_type = {}
    unreach_bytes_by_type = {}
    unreach_models = {}
    unreach_surfaces = []
    for r in ar.resources:
        if r.identifier in reachable:
            continue
        rt = r.resource_type
        unreach_by_type[rt] = unreach_by_type.get(rt, 0) + 1
        sz = sum(len(f.read()) for f in r.fragments)
        unreach_bytes_by_type[rt] = unreach_bytes_by_type.get(rt, 0) + sz
        if rt == "GfxBufferRes":
            stem = r.identifier.split("?")[0].rsplit("/", 1)[-1]
            unreach_models[stem] = unreach_models.get(stem, 0) + sz
        elif rt == "GfxSurfaceRes":
            t = gfx.Textur.aus_ressource(r)
            unreach_surfaces.append((sz, r.identifier.rsplit("/", 1)[-1], f"{t.breite}x{t.hoehe} ext={len(t.extern_mips)}"))

    print("\n=== STRICTLY UNREFERENCED (ORPHANED) RESOURCES IN r31c ERP ===")
    tot_orphan_b = sum(unreach_bytes_by_type.values())
    print(f"  Total orphaned resources: {sum(unreach_by_type.values())} / {len(ar.resources)}, uncompressed payload = {tot_orphan_b/1048576.0:.2f} MiB")
    for rt, cnt in sorted(unreach_by_type.items(), key=lambda kv: -unreach_bytes_by_type[kv[0]]):
        print(f"    {rt:18s}: count={cnt:5d}, raw={unreach_bytes_by_type[rt]/1048576.0:7.2f} MiB")
    print("  Top 20 orphaned GfxBufferRes models:")
    for st, b in sorted(unreach_models.items(), key=lambda kv: -kv[1])[:20]:
        print(f"    {st:50s} {b/1048576.0:6.2f} MiB")
    unreach_surfaces.sort(reverse=True)
    print("  Top 15 orphaned GfxSurfaceRes:")
    for b, st, info in unreach_surfaces[:15]:
        print(f"    {st:50s} {b/1048576.0:6.2f} MiB ({info})")

    # Step 2: Breakdown of ALL ACTIVE remaining INLINE GfxSurfaceRes in r31c (>16 KiB, extern_mips==[])!
    inline_groups = {}
    inline_big_streamable = []
    tot_inline_b = 0
    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        t = gfx.Textur.aus_ressource(r)
        if t.extern_mips:
            continue
        sz = len(t.daten)
        tot_inline_b += sz
        rid = r.identifier
        rl = rid.lower()
        if rid not in reachable:
            grp = "ORPHANED_UNREACHABLE"
        elif "baked_maps" in rl:
            grp = "baked_maps"
        elif "probe" in rl or "cubemap" in rl or "sky" in rl:
            grp = "probes_sky_ibl"
        elif "terrain" in rl or "tracksurface" in rl or "skidmark" in rl or "road_mark" in rl:
            grp = "terrain_road_markings"
        elif "_lm." in rl or "lightmap" in rl:
            grp = "lightmaps_lm"
        elif "stage" in rl:
            grp = "stage_carrier_shared"
        elif "shantou_n_dev/objects/textures/usr_" in rl:
            grp = "shantou_usr_still_inline"
        else:
            grp = "other_active_inline"
        rec = inline_groups.setdefault(grp, [0, 0])
        rec[0] += 1; rec[1] += sz
        if grp in ("shantou_usr_still_inline", "stage_carrier_shared", "other_active_inline") and max(t.breite, t.hoehe) >= 512 and t.schichten == 1 and t.tiefe == 1 and t.format in (52, 53, 54, 57, 58, 59, 65, 66, 70, 71):
            inline_big_streamable.append((sz, grp, rid.rsplit("/", 1)[-1], t.breite, t.hoehe, t.mips, t.format, t.flags))

    print(f"\n=== ALL REMAINING INLINE GfxSurfaceRes IN r31c ({tot_inline_b/1048576.0:.2f} MiB total) ===")
    for g, (cnt, b) in sorted(inline_groups.items(), key=lambda kv: -kv[1][1]):
        print(f"  {g:28s}: count={cnt:5d}, inline={b/1048576.0:7.2f} MiB")
    inline_big_streamable.sort(reverse=True)
    tot_sb = sum(x[0] for x in inline_big_streamable)
    print(f"  Additional >=512px BC-format active inline candidates: {len(inline_big_streamable)} textures, {tot_sb/1048576.0:.2f} MiB")
    for x in inline_big_streamable[:25]:
        print(f"    {x[0]/1048576.0:5.2f}MiB [{x[1]:24s}] {x[2]:46s} {x[3]}x{x[4]} m={x[5]} fmt={x[6]} fl={x[7]}")

    # Step 3: Breakdown of ALL ACTIVE GfxBufferRes in r32-lossless-vshare (City vs Non-City)!
    ar32 = erp.open_erp(str(R32_ERP))
    budget_ev = json.loads((EVIDENCE / "codex-r30d-city-geometry-native-budget.json").read_text(encoding="utf-8"))
    city_assets = {r["asset"] for r in budget_ev["rows"] if "near_tris" in r}
    buf_groups = {}
    noncity_models = {}
    for r in ar32.resources:
        if r.resource_type != "GfxBufferRes":
            continue
        sz = len(r.fragments[1].read())
        base_stem = r.identifier.split("?")[0].rsplit("/", 1)[-1]
        if r.identifier not in reachable:
            grp = "ORPHANED_UNREACHABLE"
        elif base_stem in city_assets:
            grp = "ACTIVE_CITY_200"
        elif "terrain" in r.identifier.lower():
            grp = "ACTIVE_TERRAIN"
        elif "stage" in r.identifier.lower():
            grp = "ACTIVE_STAGE_CARRIER"
        elif base_stem.startswith("usr_"):
            grp = "ACTIVE_NONCITY_USR"
        else:
            grp = "ACTIVE_OTHER_EA"
        rec = buf_groups.setdefault(grp, [0, 0])
        rec[0] += 1; rec[1] += sz
        if grp in ("ACTIVE_NONCITY_USR", "ACTIVE_STAGE_CARRIER", "ACTIVE_OTHER_EA", "ACTIVE_TERRAIN"):
            noncity_models[f"[{grp}] {base_stem}"] = noncity_models.get(f"[{grp}] {base_stem}", 0) + sz

    print("\n=== ALL GfxBufferRes IN r32-lossless-vshare (ACTIVE vs ORPHANED) ===")
    for g, (cnt, b) in sorted(buf_groups.items(), key=lambda kv: -kv[1][1]):
        print(f"  {g:24s}: count={cnt:5d}, raw={b/1048576.0:7.2f} MiB")
    print("  Top 25 active NON-CITY GfxBufferRes models:")
    for k, b in sorted(noncity_models.items(), key=lambda kv: -kv[1])[:25]:
        print(f"    {k:68s} {b/1048576.0:6.2f} MiB")

    out = EVIDENCE / "agy-r32-noncity-closure-and-stream-audit.json"
    out.write_text(json.dumps({
        "orphaned_by_type": {k: {"count": unreach_by_type[k], "mib": round(unreach_bytes_by_type[k]/1048576.0, 3)} for k in unreach_by_type},
        "orphaned_top_models_mib": {k: round(v/1048576.0, 3) for k, v in sorted(unreach_models.items(), key=lambda kv: -kv[1])[:30]},
        "r31c_remaining_inline_groups": {k: {"count": v[0], "mib": round(v[1]/1048576.0, 3)} for k, v in inline_groups.items()},
        "additional_streamable_count": len(inline_big_streamable),
        "additional_streamable_mib": round(tot_sb/1048576.0, 3),
        "r32_buffer_groups": {k: {"count": v[0], "mib": round(v[1]/1048576.0, 3)} for k, v in buf_groups.items()},
        "top_noncity_buffer_models_mib": {k: round(v/1048576.0, 3) for k, v in sorted(noncity_models.items(), key=lambda kv: -kv[1])[:35]},
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full non-city audit -> {out}")


if __name__ == "__main__":
    main()
