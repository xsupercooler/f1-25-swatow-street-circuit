"""Check if ANY other mesh/bulb/light sits on top of the fictional 8.2x1.65m rooftop billboard at
X=[-469..-458], Y=[18.2..21.5], Z=[-113.5..-108.0], AND check #132 Q(1,1) UV1 convention in r34h/r34j."""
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

# 1) Check ALL instances in ALL WOInstances (no name filter!) whose transformed bbox overlaps [-469..-458, 17.0..21.5, -113.5..-107.5]
print("=== UNFILTERED SCAN OF ALL WOInstances IN [-469..-458, 17.0..21.5, -113.5..-107.5] ===")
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
        mat4 = np.array(inst.matrix, dtype=np.float32).reshape(4, 4)
        p = mat4[3, :3]
        if -473 <= p[0] <= -454 and -118 <= p[2] <= -102 and p[1] >= 13.0:
            print(f"  POS HIT [{r.identifier.split('/')[-1]}] name={inst.name} mod={str(inst.modell).split('/')[-1]} pos={p.round(2).tolist()}")
        if not inst.modell:
            continue
        idf_u = inst.modell.split("?")[0]
        if (idf_u + "?model") not in by:
            continue
        if "b210" in idf_u or "smallpark_signboards" in idf_u:
            continue
        mod = gfx.GfxModell.aus_bytes(by[idf_u + "?model"].data())
        if not mod.mesh_kennungen:
            continue
        m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
        vb0 = gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]])
        pp = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
        pw = (np.hstack([pp, np.ones((len(pp), 1), dtype=np.float32)]) @ mat4)[:, :3]
        hit = (pw[:, 0] >= -469.5) & (pw[:, 0] <= -458.5) & (pw[:, 1] >= 17.0) & (pw[:, 1] <= 21.5) & (pw[:, 2] >= -113.5) & (pw[:, 2] <= -107.5)
        if hit.any():
            hp = pw[hit]
            print(f"  MESH HIT [{r.identifier.split('/')[-1]}] name={inst.name} mod={idf_u.split('/')[-1]} verts={int(hit.sum())} bbox={hp.min(axis=0).round(2).tolist()}..{hp.max(axis=0).round(2).tolist()}")

# 2) Check #132 Pavilion UV1 & how Q(1,1) is addressed (0.5..1.0 vs 0..0.5)
mod_p = gfx.GfxModell.aus_bytes(by["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf?model"].data())
mp = gfx.GfxMesh.aus_bytes(by[mod_p.mesh_kennungen[0]].data())
vb3p = gfx.GfxPuffer.aus_ressource(by[mp.vb_kennungen[3]])
ibp = gfx.GfxPuffer.aus_ressource(by[mp.ib_kennungen[0]]).indizes()
uvp = np.frombuffer(vb3p.daten, "<f2").reshape(-1, 4).astype(np.float32)
print("\n=== #132 PAVILION UV1 RANGES PER SLOT (AND LIGHTMAP TRANSFORM!) ===")
for z in mp.zeichnungen:
    tn = mp.teilnetze[z.teilnetz]
    sl = mp.materialnamen[tn.material]
    ids = ibp[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
    u1, v1 = uvp[ids, 2], uvp[ids, 3]
    print(f"  pavilion slot={sl}: u1=[{u1.min():.3f}, {u1.max():.3f}] v1=[{v1.min():.3f}, {v1.max():.3f}]")

# Check LightmapTransform in shantou_n_dev-dressing.layer for pavilion vs b210!
for r in ar.resources:
    if r.identifier.endswith("shantou_n_dev-dressing.layer"):
        lp = pkg.lesen(r.data())
        for inst in lp.instanzen():
            if inst.modell and ("usr_smallpark_pavilion" in inst.modell or "usr_rc03_b210_582929201" in inst.modell):
                print(f"  INST {inst.name}: fields={[ (f.name, f.wert) for f in inst.block.felder if 'light' in f.name.lower() or 'uv' in f.name.lower() or 'rad' in f.name.lower() or 'bake' in f.name.lower() or 'atlas' in f.name.lower() ]}")
