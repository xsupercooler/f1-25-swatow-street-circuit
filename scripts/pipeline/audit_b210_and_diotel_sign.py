"""Inspect #210 (`usr_rc03_b210_582929201.idf`) and `usr_rc23_smallpark_signboards.idf` in frozen r34j
around the DIOTEL 皇后酒店 rooftop/balcony region for Codex R34-022."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"

ar = erp.open_erp(R34J_ERP)
by_id = {r.identifier: r for r in ar.resources}

def get_instances(target_substr: str):
    hits = []
    for r in ar.resources:
        if r.resource_type != "WOInstances":
            continue
        try:
            lp = pkg.lesen(r.data())
        except Exception:
            continue
        for inst in lp.instanzen():
            txt = " ".join(str(x) for x in [inst.name, inst.modell] if x)
            if target_substr in txt:
                m = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                hits.append({
                    "layer": r.identifier,
                    "name": inst.name,
                    "modell": inst.modell,
                    "pos": m[3, :3].tolist(),
                    "mat": m.tolist(),
                })
    return hits

b210_insts = get_instances("usr_rc03_b210_582929201")
sign_insts = get_instances("usr_rc23_smallpark_signboards")
print("B210 instances:", json.dumps(b210_insts, indent=2, ensure_ascii=False))
print("Signboards instances:", json.dumps(sign_insts, indent=2, ensure_ascii=False))

def dump_model_slots(idf_uri: str, world_mat: np.ndarray, filter_box=None):
    emb_uri = idf_uri.replace(".idf", ".emb?context=default")
    emb = gfx.MaterialBindung.aus_bytes(by_id[emb_uri].data())
    mod = gfx.GfxModell.aus_bytes(by_id[idf_uri + "?model"].data())
    for lod_i, mk in enumerate(mod.mesh_kennungen):
        m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
        vb3 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[3]])
        ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
        pos_l = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
        uv4 = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)
        pos_h = np.hstack([pos_l, np.ones((len(pos_l), 1), dtype=np.float32)])
        pos_w = (pos_h @ world_mat.astype(np.float32))[:, :3]

        print(f"\n=== MODEL {idf_uri.split('/')[-1]} LOD{lod_i} (draws={len(m.zeichnungen)}) ===")
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            slot = m.materialnamen[tn.material]
            mat_uri = emb.material_fuer(slot)
            mat = gfx.Material.aus_bytes(by_id[mat_uri].data()) if mat_uri in by_id else None
            texs = dict(mat.texturen()) if mat else {}
            consts = dict(mat.konstanten()) if mat else {}
            ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            pw = pos_w[ids]
            tc = pw.mean(axis=1)
            if filter_box is not None:
                lo, hi = filter_box
                mask = (
                    (tc[:, 0] >= lo[0]) & (tc[:, 0] <= hi[0]) &
                    (tc[:, 1] >= lo[1]) & (tc[:, 1] <= hi[1]) &
                    (tc[:, 2] >= lo[2]) & (tc[:, 2] <= hi[2])
                )
                sub_ids = ids[mask]
                sub_pw = pw[mask]
            else:
                sub_ids = ids
                sub_pw = pw
            if len(sub_ids) == 0:
                continue
            pmin = sub_pw.reshape(-1, 3).min(axis=0).round(2).tolist()
            pmax = sub_pw.reshape(-1, 3).max(axis=0).round(2).tolist()
            uvs = uv4[sub_ids.reshape(-1)]
            u0_rng = [round(float(uvs[:, 0].min()), 3), round(float(uvs[:, 0].max()), 3)]
            v0_rng = [round(float(uvs[:, 1].min()), 3), round(float(uvs[:, 1].max()), 3)]
            print(f"  draw {di:2d} slot={slot:2s} tris={len(sub_ids):5d}/{len(ids):5d} wbox={pmin}..{pmax} uv0={u0_rng}x{v0_rng} shader={Path(mat.shader).name if mat else None} diff={texs.get('me_diffuseMap','').split('/')[-1]} lm={texs.get('me_lightMap','').split('/')[-1]} selfIllum={consts.get('me_selfIlluminationLevel')}")

b210_m = np.array(b210_insts[0]["mat"], dtype=np.float64)
dump_model_slots("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf", b210_m)

mod210 = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
m210 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
vb0_210 = gfx.GfxPuffer.aus_ressource(by_id[m210.vb_kennungen[0]])
p210 = np.frombuffer(vb0_210.daten, "<f4").reshape(-1, 3)
p210_w = (np.hstack([p210, np.ones((len(p210), 1), dtype=np.float32)]) @ b210_m.astype(np.float32))[:, :3]
bmin = p210_w.min(axis=0) - np.array([6.0, 2.0, 6.0])
bmax = p210_w.max(axis=0) + np.array([6.0, 8.0, 6.0])
print(f"\nB210 world bbox: {p210_w.min(axis=0).round(2)} .. {p210_w.max(axis=0).round(2)}")

if sign_insts:
    sm = np.array(sign_insts[0]["mat"], dtype=np.float64)
    dump_model_slots("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf", sm, filter_box=(bmin, bmax))

# Also inspect ALL other instances near B210 (including lights/bulbs/signboards!)
print("\n=== ALL LAYER INSTANCES NEAR B210 ===")
for r in ar.resources:
    if r.resource_type != "WOInstances":
        continue
    try:
        lp = pkg.lesen(r.data())
    except Exception:
        continue
    for inst in lp.instanzen():
        pos = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
        if (bmin[0] - 8 <= pos[0] <= bmax[0] + 8) and (bmin[2] - 8 <= pos[2] <= bmax[2] + 8):
            print(f"  [{r.identifier.split('/')[-1]}] {inst.name} mod={str(inst.modell).split('/')[-1]} pos={pos.round(2)}")
