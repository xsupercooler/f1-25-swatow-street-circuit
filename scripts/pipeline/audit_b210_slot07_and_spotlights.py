"""Inspect all 20 tris of #210 slot 07 + every light/bulb/spotlight near #210 rooftop for R34-022."""
from __future__ import annotations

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
by = {r.identifier: r for r in ar.resources}

# 1) All 20 tris of #210 slot 07
mod = gfx.GfxModell.aus_bytes(by["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
vb0 = gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]])
vb1 = gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[1]])
vb3 = gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[3]])
ib = gfx.GfxPuffer.aus_ressource(by[m.ib_kennungen[0]]).indizes()
pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3) + np.array([0.517, 0, 0.577], np.float32)
nrm = np.frombuffer(vb1.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
uv = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)
z = m.zeichnungen[6]
tn = m.teilnetze[z.teilnetz]
ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
print("=== #210 SLOT 07 ALL 20 TRIS ===")
for i in range(len(ids)):
    t = pos[ids[i]]
    gn = np.cross(t[1] - t[0], t[2] - t[0])
    gn /= max(float(np.linalg.norm(gn)), 1e-8)
    print(f"  t{i:2d} gn={gn.round(2).tolist()} vn={nrm[ids[i][0]].round(2).tolist()} x={t[:,0].round(2).tolist()} z={t[:,2].round(2).tolist()} u={uv[ids[i],0].round(3).tolist()} uv1={uv[ids[i][0],2:].round(3).tolist()}")

# 2) Check ALL lights in shantou_n_dev-lights.layer & ALL bulbs/spotlights within 20m of (-463.7, 18.2, -111.9)
print("\n=== ALL LIGHTS / INSTANCES WITHIN 20m OF B210 ROOFTOP (-463.7, 18.2, -111.9) ===")
for r in ar.resources:
    if r.resource_type != "WOInstances":
        continue
    try:
        lp = pkg.lesen(r.data())
    except Exception:
        continue
    for inst in lp.instanzen():
        if inst.matrix is None or len(inst.matrix) != 16:
            continue
        p = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
        d = float(np.hypot(p[0] + 463.7, p[2] + 111.9))
        if d <= 22.0 and ("light" in r.identifier.lower() or p[1] > 12.0 or "sign" in str(inst.name).lower() or "queen" in str(inst.name).lower() or "diotel" in str(inst.name).lower()):
            print(f"  [{r.identifier.split('/')[-1]}] {inst.name} mod={str(inst.modell).split('/')[-1]} pos={p.round(2).tolist()} d={d:.1f}m")

# 3) Check ALL bulb models in the entire ERP for ANY vertices within 15m of (-463.7, 18.2, -111.9) and Y > 12!
print("\n=== ALL BULB / LAMP / SIGN MODELS WITH VERTS IN [-473..-455, 12..24, -118..-104] ===")
for r in ar.resources:
    if r.resource_type != "GfxMeshRes":
        continue
    if not any(k in r.identifier.lower() for k in ("bulb", "sign", "lamp", "light", "spot", "smallpark", "xgy", "queen")):
        continue
    try:
        ms = gfx.GfxMesh.aus_bytes(r.data())
        vb0 = gfx.GfxPuffer.aus_ressource(by[ms.vb_kennungen[0]])
        pp = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
        hit = (pp[:, 0] >= -473) & (pp[:, 0] <= -455) & (pp[:, 1] >= 12.0) & (pp[:, 1] <= 24.0) & (pp[:, 2] >= -118) & (pp[:, 2] <= -104)
        if hit.any():
            hp = pp[hit]
            print(f"  MESH {r.identifier.split('/')[-1]}: {int(hit.sum())} verts bbox={hp.min(axis=0).round(2).tolist()}..{hp.max(axis=0).round(2).tolist()}")
    except Exception:
        pass
