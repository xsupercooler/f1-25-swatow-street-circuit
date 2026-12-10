"""Read-only audit on frozen `r34p` for:
1) ALL catchfence segments (`*catchfence*` EMBs) slot materials (confirming ONLY segment 01 has the steel->wire swap)
2) `#210` Queen Hotel (`usr_rc03_b210_582929201`) `slot 07` (`DIOTEL 皇后酒店`) exact shader, material, LOD0/LOD1 draws, vertex/UV0/UV1 layout, shared-vertex check
3) Exact `WOInstances` planar-reflection / PVS flags across all layers in `r34p` (per Codex `R34-032`), plus exact field dump & entity/distance/triangle breakdown!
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
from ego import erp, grafik as gfx, pkg

R34P_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34p-clean-116-132hdr-210-on-r34j-20261209\shantou_n_dev.erp")
OUT_JSON = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\audit_r34p_fence_hotel_planar_pvs.json")

ar = erp.open_erp(R34P_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1. Catchfence audit
fences = []
slot_variants = defaultdict(Counter)
for r in sorted(ar.resources, key=lambda x: x.identifier):
    if "catchfence" in r.identifier.lower() and ".emb" in r.identifier.lower():
        emb = gfx.MaterialBindung.aus_bytes(r.data())
        slots = {i: emb.materialien[emb.zuordnung[i]] for i in range(len(emb.slots))}
        fences.append({"emb": r.identifier, "rtype": r.resource_type, "slot_names": list(emb.slots), "slots": slots})
        for i, m in slots.items():
            slot_variants[i][m] += 1

print(f"=== CATCHFENCE AUDIT: {len(fences)} EMBs total ===")
for idx in sorted(slot_variants):
    print(f"  slot {idx}: {dict(slot_variants[idx])}")
for f in fences:
    # check if any slot differs from majority
    for i, m in f["slots"].items():
        top_m = slot_variants[i].most_common(1)[0][0]
        if m != top_m:
            print(f"  ANOMALY: {f['emb']} slot {i} ({f['slot_names'][i]}) = {m}  (majority = {top_m})")

# 2. #210 Queen Hotel audit
print("\n=== #210 QUEEN HOTEL AUDIT ===")
b210_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201"
emb_r = by_id[b210_base + ".emb?context=default"]
emb = gfx.MaterialBindung.aus_bytes(emb_r.data())
b210_slots = []
for i, sn in enumerate(emb.slots):
    m_uri = emb.materialien[emb.zuordnung[i]]
    mat = gfx.Material.aus_bytes(by_id[m_uri].data())
    if i in (6, 7, 8, 13, 14, 18, 19):
        print(f"  slot {i:02d} (name={sn}): {m_uri} -> {mat.shader}")
        if i == 6:
            print(f"    konstanten={dict(mat.konstanten())}")
            print(f"    texturen={dict(mat.texturen())}")
    b210_slots.append({"idx": i, "name": sn, "mat": m_uri, "shader": mat.shader})

mod = gfx.GfxModell.aus_bytes(by_id[b210_base + ".idf?model"].data())
b210_mesh_rep = []
for mi, mk in enumerate(mod.mesh_kennungen):
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    print(f"  LOD{mi} ({mk}): draws={len(m.zeichnungen)}, vbs={[(v.anzahl, v.stride) for v in vbs]}")
    print(f"    sample z0 attrs: {[a for a in dir(m.zeichnungen[0]) if not a.startswith('_')]}")
    for di, z in enumerate(m.zeichnungen):
        # find material slot index
        if di == 6 or z.material_slot == 6 if hasattr(z, "material_slot") else di == 6:
            pass
    # Print mapping of all draws!
    for di, z in enumerate(m.zeichnungen):
        mslot = getattr(z, "material_slot", getattr(z, "material_index", di))
        if mslot in (6, 7) or di in (6, 7):
            tn = m.teilnetze[z.teilnetz]
            idxs = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            u_idxs = np.unique(idxs)
            # check shared vertices across ALL other draws in this LOD
            shared = []
            for di2, z2 in enumerate(m.zeichnungen):
                if di2 == di: continue
                tn2 = m.teilnetze[z2.teilnetz]
                idxs2 = ii[z2.start_index : z2.start_index + z2.index_anzahl].astype(np.int64) + tn2.basis_vertex
                inter = np.intersect1d(u_idxs, idxs2)
                if len(inter):
                    shared.append((di2, len(inter)))
            uv_arr = np.frombuffer(vbs[2].daten, "<f2").reshape(vbs[2].anzahl, 4)[u_idxs].astype(np.float32)
            pos_arr = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)[u_idxs]
            print(f"    draw[{di}] (slot_attr={mslot}, slot_name={emb.slots[di] if di < len(emb.slots) else '?'}) tris={z.index_anzahl//3} uniq_v={len(u_idxs)} shared={shared}")
            print(f"      pos: min={pos_arr.min(0).round(3).tolist()} max={pos_arr.max(0).round(3).tolist()}")
            print(f"      UV0: u=[{uv_arr[:,0].min():.5f}..{uv_arr[:,0].max():.5f}] v=[{uv_arr[:,1].min():.5f}..{uv_arr[:,1].max():.5f}]")
            print(f"      UV1: u=[{uv_arr[:,2].min():.5f}..{uv_arr[:,2].max():.5f}] v=[{uv_arr[:,3].min():.5f}..{uv_arr[:,3].max():.5f}]")
            b210_mesh_rep.append({
                "lod": mi, "draw_idx": di, "tris": int(z.index_anzahl // 3), "uniq_v": int(len(u_idxs)),
                "shared_other_draws": shared,
                "u0": [float(uv_arr[:,0].min()), float(uv_arr[:,0].max())],
                "v0": [float(uv_arr[:,1].min()), float(uv_arr[:,1].max())],
                "u1": [float(uv_arr[:,2].min()), float(uv_arr[:,2].max())],
                "v1": [float(uv_arr[:,3].min()), float(uv_arr[:,3].max())],
            })

# 3. WOInstances Planar Reflection & PVS audit
print("\n=== WOInstances AUDIT ===")
woi_res = sorted([r for r in ar.resources if r.resource_type == "WOInstances"], key=lambda x: x.identifier)
woi_summary = {}
for r in woi_res:
    lp = pkg.lesen(r.data())
    insts = lp.instanzen()
    print(f"WOI {r.identifier}: {len(insts)} insts (pkg attrs: {[a for a in dir(lp) if not a.startswith('_')]})")
    if insts:
        s0 = insts[0]
        print(f"  inst attrs: {[a for a in dir(s0) if not a.startswith('_')]}")
    # Inspect raw pkg fields via lp.root / lp.eintraege if present
    flag_counts = Counter()
    for inst in insts:
        if hasattr(inst, "objekt") and inst.objekt is not None:
            for fn, fv in inst.objekt.items():
                if any(t in fn.lower() for t in ("reflect", "pvs", "mirror", "shadow", "cull", "planar", "flag", "vis", "occlud", "render", "lod", "dist")):
                    v = lp.wert(fv)
                    if isinstance(v, (bool, int, float, str)):
                        flag_counts[(fn, v)] += 1
        elif hasattr(inst, "felder"):
            for fn, fv in inst.felder.items():
                if any(t in fn.lower() for t in ("reflect", "pvs", "mirror", "shadow", "cull", "planar", "flag", "vis", "occlud", "render", "lod", "dist")):
                    v = lp.wert(fv)
                    if isinstance(v, (bool, int, float, str)):
                        flag_counts[(fn, v)] += 1
    for (fn, v), c in sorted(flag_counts.items()):
        print(f"  {fn}={v}: {c}")
    woi_summary[r.identifier] = {"inst_count": len(insts), "flags": {f"{fn}={v}": c for (fn, v), c in sorted(flag_counts.items())}}

OUT_JSON.write_text(json.dumps({
    "catchfence_count": len(fences),
    "catchfence_slot_variants": {str(k): dict(v) for k, v in slot_variants.items()},
    "b210_slots": b210_slots,
    "b210_mesh_rep": b210_mesh_rep,
    "woi_summary": woi_summary,
}, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved -> {OUT_JSON}")
