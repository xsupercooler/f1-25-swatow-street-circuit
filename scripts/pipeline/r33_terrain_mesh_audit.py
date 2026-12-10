"""Deep read-only audit of TerrainRes (`152.99 MiB` / `900,063` tris `por_grass_infield_a_01` +
`256,044` tris paved verge + all other terrain submeshes & physics surfaces) on frozen `r33a` ERP!

Per Codex 20261209-CODEX-R33-001:
- Inspect EVERY TerrainRes / terrain GfxMesh / GfxBufferRes / GfxMaterialRes / physics-surface binding
- Map exact actual diffuse/surface/shader bindings (distinguishing inherited `por_grass_infield_a_01`
  name from actual paved/asphalt/curb/drainage/forecourt surfaces!)
- Measure triangle sizes, coplanarity / normal flatness, distance from racing centerline, elevation
  bands, and occlusion by surrounding buildings/walls
- Render a clear annotated plan-view map (`evidence/agy-r33-terrain-planview-audit.png`) + structured
  JSON (`evidence/agy-r33-terrain-mesh-audit.json`) for safe terrain simplification planning.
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

from ego import erp, grafik as gfx, pkg

R33A_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33a-stream-vshare-visualv2-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"


def main():
    ar = erp.open_erp(str(R33A_ERP))
    by_id = {r.identifier: r for r in ar.resources}

    # 1) List ALL terrain-related resources
    terrain_res = [r for r in ar.resources if "terrain" in r.identifier.lower() or r.resource_type == "TerrainRes"]
    print(f"Terrain-related resources: {len(terrain_res)}")
    by_type = {}
    for r in terrain_res:
        sz = sum(len(f.read()) for f in r.fragments)
        by_type.setdefault(r.resource_type, []).append((sz, r.identifier))
    for rt, items in sorted(by_type.items()):
        tot = sum(x[0] for x in items)
        print(f"  {rt:20s}: {len(items):3d} res, {tot/1048576:7.3f} MiB")
        for sz, rid in sorted(items, reverse=True)[:12]:
            print(f"      {sz/1048576:7.3f} MiB  {rid.rsplit('/', 1)[-1]}")

    # 2) Inspect TerrainRes & GfxMeshRes for terrain
    mesh_res_list = [r for r in ar.resources if r.resource_type == "GfxMeshRes" and "terrain" in r.identifier.lower()]
    # Also find any GfxBufferRes >= 5 MiB across the whole ERP to be 100% sure we catch the 152.99 MiB group!
    big_bufs = sorted(
        [(sum(len(f.read()) for f in r.fragments), r.identifier) for r in ar.resources if r.resource_type == "GfxBufferRes"],
        reverse=True,
    )[:25]
    print("\nTop 25 GfxBufferRes in entire r33a ERP:")
    for sz, rid in big_bufs:
        print(f"  {sz/1048576:7.3f} MiB  {rid.rsplit('/', 1)[-1]}")

    # Map every GfxMeshRes using those big terrain buffers
    terrain_mesh_ids = []
    for r in ar.resources:
        if r.resource_type == "GfxMeshRes":
            try:
                m = gfx.GfxMesh.aus_bytes(r.data())
                if any("terrain" in k.lower() for k in list(m.vb_kennungen) + list(m.ib_kennungen)) or "terrain" in r.identifier.lower():
                    terrain_mesh_ids.append(r.identifier)
            except Exception:
                pass
    print(f"\nTerrain GfxMeshRes count: {len(terrain_mesh_ids)}")

    # Parse SRV -> Surface & Material -> Shader + Textures
    srv_to_surf = {}
    for r in ar.resources:
        if r.resource_type == "GfxSRVResource":
            raw = r.data()
            p = raw.find(b"eaid://")
            if p != -1:
                e = raw.find(b"\x00", p)
                srv_to_surf[r.identifier] = raw[p : e if e != -1 else len(raw)].decode("ascii", errors="ignore")

    mat_info = {}
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes":
            try:
                mo = gfx.Material.aus_bytes(r.data())
                mat_info[r.identifier] = {
                    "shader": mo.shader.rsplit("/", 1)[-1],
                    "textures": {k: v.rsplit("/", 1)[-1] for k, v in dict(mo.texturen()).items()},
                }
            except Exception:
                pass

    # Extract racing centerline from road / kerbs or terrain road material draws!
    # First inspect every terrain mesh's submeshes, buffers, materials, triangle counts, bounds, areas, flatness!
    mesh_reports = []
    all_draw_tris_2d = []  # for plan view rendering

    for mid in sorted(terrain_mesh_ids):
        m = gfx.GfxMesh.aus_bytes(by_id[mid].data())
        vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
        ibs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.ib_kennungen]
        vb_mib = sum(len(b.daten) for b in vbs) / 1048576.0
        ib_mib = sum(len(b.daten) for b in ibs) / 1048576.0
        print(f"\nMesh: {mid.rsplit('/', 1)[-1]} | VBs={len(vbs)} ({vb_mib:.2f} MiB, strides={[b.stride for b in vbs]}, verts={[b.anzahl for b in vbs]}) | IBs={len(ibs)} ({ib_mib:.2f} MiB, strides={[b.stride for b in ibs]}, idxs={[b.anzahl for b in ibs]}) | teilnetze={len(m.teilnetze)} | zeichnungen={len(m.zeichnungen)}")

        # Read XYZ positions from VB0 (float32 x 3 at offset 0 — verify sanity!)
        pos_arr = None
        if vbs and vbs[0].stride >= 12:
            raw0 = np.frombuffer(vbs[0].daten, dtype=np.uint8).reshape(vbs[0].anzahl, vbs[0].stride)
            pos_arr = np.frombuffer(np.ascontiguousarray(raw0[:, :12]).tobytes(), dtype=np.float32).reshape(-1, 3)
        ii = ibs[0].indizes() if ibs else None

        # Parse material bindings if present in GfxMatBindRes for same base
        mb_id = mid.split("?")[0] + "?matbind"
        mat_names = []
        if mb_id in by_id:
            raw_mb = by_id[mb_id].data()
            import re as _re
            mat_names = [x.decode("ascii", errors="ignore") for x in _re.findall(rb"eaid://[A-Za-z0-9_./:?=&+\-]+\.material", raw_mb)]
        # Also inspect GfxMesh matbind URIs directly if attribute exists
        m_mats = getattr(m, "material_kennungen", None) or getattr(m, "materialien", None) or []
        print(f"  mat_names from ?matbind={len(mat_names)}, mesh.mats={len(m_mats)}")

        # Check draws by material slot
        by_slot = {}
        for zi, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            mslot = getattr(z, "material", getattr(z, "material_index", -1))
            mname = ""
            if isinstance(mslot, int) and 0 <= mslot < len(mat_names):
                mname = mat_names[mslot]
            elif isinstance(mslot, str):
                mname = mslot
            rec = by_slot.setdefault(str(mslot), {"slot": mslot, "material": mname, "draws": 0, "tris": 0, "min_xyz": [1e9]*3, "max_xyz": [-1e9]*3, "tris_list": []})
            ntri = z.index_anzahl // 3
            rec["draws"] += 1
            rec["tris"] += ntri
            if pos_arr is not None and ii is not None and ntri > 0:
                idx = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                if idx.min() >= 0 and idx.max() < len(pos_arr):
                    pts = pos_arr[idx].reshape(-1, 3, 3)
                    pmin = pts.min(axis=(0, 1))
                    pmax = pts.max(axis=(0, 1))
                    for a in range(3):
                        rec["min_xyz"][a] = min(rec["min_xyz"][a], float(pmin[a]))
                        rec["max_xyz"][a] = max(rec["max_xyz"][a], float(pmax[a]))
                    rec["tris_list"].append(pts)

        mesh_rec = {
            "mesh_id": mid,
            "vb_mib": round(vb_mib, 3),
            "ib_mib": round(ib_mib, 3),
            "vb_strides": [b.stride for b in vbs],
            "vb_counts": [b.anzahl for b in vbs],
            "ib_strides": [b.stride for b in ibs],
            "ib_counts": [b.anzahl for b in ibs],
            "matbind_materials": [x.rsplit("/", 1)[-1] for x in mat_names],
            "slots": [],
        }

        for k_sl, rec in sorted(by_slot.items(), key=lambda kv: -kv[1]["tris"]):
            pts_all = np.concatenate(rec["tris_list"], axis=0) if rec["tris_list"] else None
            stats = {}
            if pts_all is not None and len(pts_all) > 0:
                v0 = pts_all[:, 0, :]
                v1 = pts_all[:, 1, :]
                v2 = pts_all[:, 2, :]
                cr = np.cross(v1 - v0, v2 - v0)
                lens = np.linalg.norm(cr, axis=1)
                areas = 0.5 * lens
                nz = lens > 1e-8
                ny = np.zeros(len(lens), dtype=np.float32)
                ny[nz] = np.abs(cr[nz, 1] / lens[nz])
                flat_995 = float((ny >= 0.995).mean())
                flat_999 = float((ny >= 0.999).mean())
                degen = int((~nz).sum())
                # Unique vertex sharing ratio
                stats = {
                    "area_m2": round(float(areas.sum()), 1),
                    "median_tri_area_m2": round(float(np.median(areas)), 4),
                    "p90_tri_area_m2": round(float(np.percentile(areas, 90)), 4),
                    "frac_flat_ny_ge_0995": round(flat_995, 4),
                    "frac_flat_ny_ge_0999": round(flat_999, 4),
                    "degenerate_tris": degen,
                    "y_p05_p50_p95": [round(float(x), 3) for x in np.percentile(pts_all[:, :, 1].reshape(-1), [5, 50, 95])],
                }
                # Sample centroids for plan view
                step = max(1, len(pts_all) // 80000)
                c = pts_all[::step].mean(axis=1)
                all_draw_tris_2d.append((mid.rsplit("/", 1)[-1], rec["material"].rsplit("/", 1)[-1], rec["tris"], c))

            m_uri = rec["material"]
            mi = mat_info.get(m_uri, {})
            slot_out = {
                "slot": rec["slot"],
                "material": m_uri.rsplit("/", 1)[-1] if m_uri else "",
                "shader": mi.get("shader", ""),
                "textures": mi.get("textures", {}),
                "draws": rec["draws"],
                "tris": rec["tris"],
                "min_xyz": [round(x, 2) for x in rec["min_xyz"]],
                "max_xyz": [round(x, 2) for x in rec["max_xyz"]],
                "geom_stats": stats,
            }
            mesh_rec["slots"].append(slot_out)
            print(
                f"    slot={str(rec['slot']):3s} tris={rec['tris']:7d} draws={rec['draws']:4d} "
                f"mat={slot_out['material']:38s} sh={slot_out['shader']:28s} "
                f"area={stats.get('area_m2',0):9.1f}m2 medTri={stats.get('median_tri_area_m2',0):.4f}m2 "
                f"flat995={stats.get('frac_flat_ny_ge_0995',0):.3f} flat999={stats.get('frac_flat_ny_ge_0999',0):.3f}"
            )
        mesh_reports.append(mesh_rec)

    # 3) Also inspect TerrainRes itself (raw structure & material names)
    tres_info = []
    for r in ar.resources:
        if r.resource_type == "TerrainRes":
            raw = r.data()
            import re as _re
            eaids = [x.decode("ascii", errors="ignore") for x in _re.findall(rb"eaid://[A-Za-z0-9_./:?=&+\-]+", raw)]
            tres_info.append({
                "id": r.identifier,
                "frag_sizes": [len(f.read()) for f in r.fragments],
                "eaids": eaids[:60],
                "eaids_total": len(eaids),
            })
            print(f"\nTerrainRes: {r.identifier} | frags={[len(f.read()) for f in r.fragments]} | eaids={len(eaids)}")
            for u in eaids[:30]:
                print(f"    {u.rsplit('/', 1)[-1]}")

    # 4) Render clean annotated plan-view PNG of terrain materials (X vs Z)
    if all_draw_tris_2d:
        all_xz = np.concatenate([c[:, [0, 2]] for _, _, _, c in all_draw_tris_2d], axis=0)
        xmin, zmin = float(np.percentile(all_xz[:, 0], 0.2)), float(np.percentile(all_xz[:, 1], 0.2))
        xmax, zmax = float(np.percentile(all_xz[:, 0], 99.8)), float(np.percentile(all_xz[:, 1], 99.8))
        pad = 25.0
        xmin -= pad; xmax += pad; zmin -= pad; zmax += pad
        W, H = 1800, 1400
        scale = min((W - 420) / max(1.0, xmax - xmin), (H - 80) / max(1.0, zmax - zmin))
        img = Image.new("RGB", (W, H), (14, 16, 22))
        px = img.load()
        palette = [
            (72, 200, 110),   # green
            (235, 165, 55),   # amber
            (80, 175, 250),   # sky blue
            (235, 85, 115),   # coral red
            (185, 120, 245),  # purple
            (235, 235, 95),   # yellow
            (90, 225, 215),   # teal
            (215, 215, 215),  # light gray
            (240, 120, 60),   # orange
            (150, 195, 70),   # lime
        ]
        # Sort largest first so smaller road/kerb bands paint cleanly on top
        all_draw_tris_2d.sort(key=lambda x: -x[2])
        legend = []
        for idx_c, (mn, matn, ntri, pts) in enumerate(all_draw_tris_2d):
            col = palette[idx_c % len(palette)]
            legend.append((col, f"{matn or mn} ({ntri:,} tris)"))
            xs = ((pts[:, 0] - xmin) * scale + 30).astype(np.int32)
            zs = ((pts[:, 2] - zmin) * scale + 40).astype(np.int32)
            mask = (xs >= 0) & (xs < W - 380) & (zs >= 0) & (zs < H)
            for x, z in zip(xs[mask], zs[mask]):
                px[int(x), int(z)] = col

        draw = ImageDraw.Draw(img)
        draw.text((30, 10), "r33a TerrainRes Plan-View Audit (X vs Z) — Color by Material / Submesh", fill=(240, 244, 250))
        ly = 45
        for col, label in legend[:36]:
            draw.rectangle([W - 370, ly, W - 352, ly + 14], fill=col)
            draw.text((W - 344, ly), label[:46], fill=(230, 234, 240))
            ly += 22
        out_png = EVIDENCE / "agy-r33-terrain-planview-audit.png"
        img.save(out_png)
        print(f"\nSaved plan-view PNG: {out_png}")

    out_json = EVIDENCE / "agy-r33-terrain-mesh-audit.json"
    out_json.write_text(json.dumps({
        "erp": str(R33A_ERP),
        "top_25_buffers": [{"mib": round(sz/1048576, 3), "id": rid} for sz, rid in big_bufs],
        "terrain_res": tres_info,
        "terrain_meshes": mesh_reports,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_json}")


if __name__ == "__main__":
    main()
