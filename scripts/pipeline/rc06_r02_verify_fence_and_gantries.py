"""Inspect:
1. Exact vertex/index/material structure of native EA core_barr_fence_standard_b.idf in Shantou (for zero-VRAM faithful tiling!).
2. SCON concrete barrier top-edge polyline extraction stats (count, total length, pit-lane exclusion).
3. Exact binary PKG structure of baku_f1.erp objects_sponsors.layer DynamicLightStaticCollision vs shantou objects_sponsors.layer.
4. Check if our 5 gantry stations have any nearby buildings/trees colliding with gantry legs!
"""
from __future__ import annotations
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

with erp.open_erp(str(SHANTOU_ERP)) as sar:
    # 1. Inspect core_barr_fence_standard_b LOD0 mesh structure
    fb_mid = "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?model"
    fb_m = gfx.GfxModell.aus_bytes(sar.find(fb_mid).data())
    print("=== 1. NATIVE CORE_BARR_FENCE_STANDARD_B ===")
    print("  mesh_kennungen:", fb_m.mesh_kennungen)
    print("  lod_abstaende:", fb_m.lod_abstaende)
    mesh0 = gfx.GfxMesh.aus_bytes(sar.find(fb_m.mesh_kennungen[0]).data())
    print("  LOD0 teilnetze:", len(mesh0.teilnetze), "materialnamen:", mesh0.materialnamen)
    for ti, tn in enumerate(mesh0.teilnetze):
        print(f"    part {ti}: mat={tn.material} ({mesh0.materialnamen[tn.material]}), tris={tn.index_anzahl//3}, streams={tn.strom_anzahl}")
    # Also check LOD1 & LOD2 tri counts
    for li, mk in enumerate(fb_m.mesh_kennungen):
        ml = gfx.GfxMesh.aus_bytes(sar.find(mk).data())
        print(f"  LOD{li}: total tris={sum(t.index_anzahl//3 for t in ml.teilnetze)}")

    # 2. Extract SCON top-edge horizontal segments (edges where both vertices have Y > 1.05m and edge length 0.3..12m)
    print("\n=== 2. SCON TOP-EDGE SEGMENTS ===")
    trn_r = next(r for r in sar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_tris = tris[scon_mask]
    # Find all horizontal top edges (both endpoints Y in [1.05, 1.35])
    # Also track face normal (pointing toward road!)
    edges = []
    edge_norms = []
    for t_idx, tri in enumerate(scon_tris):
        pts3 = verts[tri]
        # face normal in XZ
        n3 = np.cross(pts3[1] - pts3[0], pts3[2] - pts3[0])
        n2 = np.array([n3[0], n3[2]])
        nl = np.linalg.norm(n2)
        if nl < 1e-6:
            continue
        n2 /= nl
        for a, b in ((0, 1), (1, 2), (2, 0)):
            pa, pb = pts3[a], pts3[b]
            if 1.05 <= pa[1] <= 1.35 and 1.05 <= pb[1] <= 1.35:
                elen = math.hypot(pb[0] - pa[0], pb[2] - pa[2])
                if 0.3 <= elen <= 20.0:
                    edges.append((pa, pb, elen))
                    edge_norms.append(n2)
    print(f"  Raw SCON top edges: {len(edges)}, total raw length={sum(e[2] for e in edges):.1f}m")
    # Deduplicate overlapping opposite-side faces of the same 0.4m-thick barrier wall!
    # Check how thick SCON walls are
    mids = np.array([0.5 * (e[0] + e[1]) for e in edges])
    print(f"  Edge lengths: min={min(e[2] for e in edges):.2f}m, median={np.median([e[2] for e in edges]):.2f}m, max={max(e[2] for e in edges):.2f}m")

    # 3. Inspect Shantou objects_sponsors.layer raw content & Baku objects_sponsors.layer start lights block!
    print("\n=== 3. OBJECTS_SPONSORS.LAYER COMPARISON ===")
    sp_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-objects_sponsors.layer")
    sp_lp = pkg.lesen(sp_r.data())
    print(f"  Shantou objects_sponsors.layer: {len(sp_r.data())}B, instanzen={len(sp_lp.instanzen())}")
    # Also check how dressing.layer adds instances (template RenderModel vs DynamicLightStaticCollision)
    dr_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer")
    dr_lp = pkg.lesen(dr_r.data())
    print(f"  Shantou dressing.layer: {len(dr_r.data())}B, instanzen={len(dr_lp.instanzen())}")

    # Check if DynamicLightStaticCollision exists in ANY Shantou layer!
    for r in sar.resources:
        if r.identifier.endswith(".layer") and b"DynamicLightStaticCollision" in r.data():
            print(f"  DynamicLightStaticCollision FOUND in Shantou: {r.identifier.split('/')[-1]}")

# Check baku_f1 objects_sponsors.layer
baku_f1 = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_f1.erp"
with erp.open_erp(str(baku_f1)) as bar:
    br = bar.find("eaid://environment_package/tracks/baku/wep/baku-objects_sponsors.layer")
    blp = pkg.lesen(br.data())
    print(f"\n  Baku objects_sponsors.layer: {len(br.data())}B, instanzen={len(blp.instanzen())}")
    for ins in blp.instanzen():
        ex = ins.export()
        if "lights_start" in str(ex).lower():
            print("  Baku start light instance template:", ex["template"], "name:", ex["name"])
            print("    block type:", type(ins.block), "fields:", [f.name for f in ins.block.felder] if hasattr(ins.block, "felder") else dir(ins.block))
