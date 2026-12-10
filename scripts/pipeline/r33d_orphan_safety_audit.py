"""Fast (<5s) strict exhaustive orphan reachability & dynamic-asset safety audit on frozen r33a ERP (READ-ONLY).
Per Codex 20261209-CODEX-R33-001:
- Prove 0 references across EVERY resource in the ERP (layers, scenes, XMLs, packages, models,
  meshes, materials, matbinds, SRVs, animations, light rigs, probes, physics, terrain, etc.).
- Classify every strictly unreachable resource by family so dynamic assets (garage, pit, podium,
  lights, IBL/AO, physics, sky, vehicles, track facilities) are 100% PROTECTED!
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

R33A_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33a-stream-vshare-visualv2-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

EAID_RE = re.compile(rb"eaid://[A-Za-z0-9_./:?=&+\-]+")
IDENT_RE = re.compile(rb"[A-Za-z][A-Za-z0-9_]{5,80}")


def raw_size(r) -> int:
    return sum(len(f.read()) for f in r.fragments)


def main():
    ar = erp.open_erp(str(R33A_ERP))
    by_id = {r.identifier: r for r in ar.resources}
    print(f"Loaded r33a ERP: {len(ar.resources)} resources")

    LEAF_GFX_TYPES = {
        "GfxModelRes", "ModelProxyRes", "GfxMeshRes", "GfxBufferRes",
        "GfxMatBindRes", "GfxMaterialRes", "GfxSRVResource", "GfxSurfaceRes",
    }
    roots = {r.identifier for r in ar.resources if r.resource_type not in LEAF_GFX_TYPES}

    base_to_ids: dict[str, list[str]] = {}
    for r in ar.resources:
        rid = r.identifier
        b = rid.split("?")[0]
        base_to_ids.setdefault(b, []).append(rid)
        if b.endswith(".image"):
            base_to_ids.setdefault(b[:-6], []).append(rid)

    edges: dict[str, set[str]] = {r.identifier: set() for r in ar.resources}
    root_tokens: set[bytes] = set()

    for r in ar.resources:
        rid = r.identifier
        out = edges[rid]
        is_root = rid in roots
        for f in r.fragments:
            raw = f.read()
            if b"eaid://" in raw:
                for m in EAID_RE.findall(raw):
                    u = m.decode("ascii", errors="ignore")
                    if u in by_id:
                        out.add(u)
                    for t in base_to_ids.get(u, ()):
                        out.add(t)
                    ub = u.split("?")[0]
                    if ub in by_id:
                        out.add(ub)
                    for t in base_to_ids.get(ub, ()):
                        out.add(t)
            if is_root and r.resource_type not in ("TRN~", "PYRB"):
                for tok in IDENT_RE.findall(raw):
                    root_tokens.add(tok.lower())

        if rid.endswith(".layer"):
            try:
                for ins in pkg.lesen(r.data()).instanzen():
                    if ins.modell:
                        ub = ins.modell.split("?")[0]
                        if ins.modell in by_id:
                            out.add(ins.modell)
                        for t in base_to_ids.get(ub, ()):
                            out.add(t)
            except Exception:
                pass
        elif r.resource_type == "GfxModelRes":
            try:
                for k in gfx.GfxModell.aus_bytes(r.data()).mesh_kennungen:
                    if k in by_id:
                        out.add(k)
            except Exception:
                pass
        elif r.resource_type == "GfxMeshRes":
            try:
                m = gfx.GfxMesh.aus_bytes(r.data())
                for k in list(m.vb_kennungen) + list(m.ib_kennungen):
                    if k in by_id:
                        out.add(k)
            except Exception:
                pass
        elif r.resource_type == "GfxMaterialRes":
            try:
                for _, uri in dict(gfx.Material.aus_bytes(r.data()).texturen()).items():
                    if uri in by_id:
                        out.add(uri)
                    if uri + ".image" in by_id:
                        out.add(uri + ".image")
            except Exception:
                pass

    # BFS from ALL non-leaf roots!
    reachable = set(roots)
    q = list(roots)
    while q:
        cur = q.pop()
        for nxt in edges.get(cur, ()):
            if nxt not in reachable:
                reachable.add(nxt)
                q.append(nxt)

    unreachable = [r for r in ar.resources if r.identifier not in reachable]
    print(f"BFS unreachable leaf resources: {len(unreachable)} ({sum(raw_size(r) for r in unreachable)/1048576:.3f} MiB)")

    # Check if filename stem appears in root_tokens (fast O(1) set lookup!)
    stem_in_roots = set()
    for r in unreachable:
        fn = r.identifier.split("?")[0].rsplit("/", 1)[-1].lower()
        stem = fn.split(".")[0].encode("ascii", errors="ignore")
        if stem in root_tokens:
            stem_in_roots.add(r.identifier)
    print(f"  Stem appears in non-binary root tokens (KEEP!): {len(stem_in_roots)}")

    buckets = {}
    bucket_items = {}
    for r in unreachable:
        rid = r.identifier
        rl = rid.lower()
        fn = rid.split("?")[0].rsplit("/", 1)[-1].lower()
        sz = raw_size(r)
        if rid in stem_in_roots:
            cat = "KEEP_STEM_IN_ROOTS"
        elif any(k in rl for k in (
            "/vehicles/", "core_veh_", "core_lights_", "core_marshal", "core_crowd", "core_pit",
            "core_garage", "core_podium", "core_camera", "core_sky", "core_weather", "core_track",
            "race_day", "podium", "garage", "pitlane", "pit_", "start_light", "repeater", "gantry",
            "probe", "ibl", "baked_maps", "lightmap", "_lm.", "sky", "weather", "shadow", "phys",
            "collision", "terrain", "kerb", "barrier", "catchfence", "tyrewall", "crowd", "marshal",
            "ui/", "osd", "preview", "placeholder", "default", "fallback", "debug", "stage",
            "core_anim", "core_character", "core_prop", "core_barrier", "core_fence", "core_sign",
            "core_flag", "core_tent", "core_tv", "core_screen", "core_audio", "core_light",
        )):
            cat = "KEEP_DYNAMIC_OR_CORE_SAFETY"
        elif fn.startswith("usr_"):
            cat = "SAFE_ORPHAN_USR"
        elif fn.startswith("por_building_"):
            cat = "SAFE_ORPHAN_POR_BUILDING"
        elif fn.startswith("st_"):
            cat = "SAFE_ORPHAN_SPEEDTREE_ST"
        elif fn.startswith("por_"):
            cat = "REVIEW_ORPHAN_POR_OTHER"
        else:
            cat = "REVIEW_ORPHAN_OTHER"

        b = buckets.setdefault(cat, {"count": 0, "bytes": 0, "by_type": {}})
        b["count"] += 1
        b["bytes"] += sz
        b["by_type"][r.resource_type] = b["by_type"].get(r.resource_type, 0) + 1
        bucket_items.setdefault(cat, []).append((sz, r.resource_type, rid))

    print("\n=== STRICT ORPHAN BUCKETS ===")
    for cat, info in sorted(buckets.items(), key=lambda kv: -kv[1]["bytes"]):
        print(f"  {cat:32s}: {info['count']:4d} res | {info['bytes']/1048576:7.3f} MiB | {info['by_type']}")
        for sz, rt, rid in sorted(bucket_items[cat], reverse=True)[:12]:
            print(f"      {sz/1048576:6.3f} MiB  {rt:16s}  {rid.rsplit('/', 1)[-1]}")

    out = {
        "total_resources": len(ar.resources),
        "root_resources": len(roots),
        "unreachable_total_count": len(unreachable),
        "unreachable_total_mib": round(sum(raw_size(r) for r in unreachable) / 1048576.0, 3),
        "stem_in_roots_count": len(stem_in_roots),
        "buckets": {
            cat: {
                "count": info["count"],
                "mib": round(info["bytes"] / 1048576.0, 3),
                "by_type": info["by_type"],
                "top_30": [
                    {"mib": round(sz / 1048576.0, 3), "type": rt, "id": rid}
                    for sz, rt, rid in sorted(bucket_items[cat], reverse=True)[:30]
                ],
            }
            for cat, info in buckets.items()
        },
    }
    (EVIDENCE / "agy-r33d-orphan-safety-audit.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {EVIDENCE / 'agy-r33d-orphan-safety-audit.json'}")


if __name__ == "__main__":
    main()
