"""Check B210 slots 14 & 19, and exact lightmap_locations_radiance entries for #210 & #132."""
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

from ego import erp, grafik as gfx, licht

R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"
ar = erp.open_erp(R34J_ERP)
by = {r.identifier: r for r in ar.resources}

print("licht funcs:", [x for x in dir(licht) if not x.startswith("_")])
r_loc = next(r for r in ar.resources if r.resource_type == "LightMapLocRes")
locs = licht.Lichtkarte.aus_bytes(r_loc.data())
for e in locs.eintraege:
    s = str(e).lower()
    if any(w in s for w in ("b210", "pavilion", "smallpark_signboards", "582929201")):
        print("  LOC:", e)

# Inspect B210 slots 14 & 19 materials/bboxes/components
idf = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf"
emb = gfx.MaterialBindung.aus_bytes(by[idf.replace(".idf", ".emb?context=default")].data())
mod = gfx.GfxModell.aus_bytes(by[idf + "?model"].data())
m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3) + np.array([0.517, 0, 0.577], np.float32)
ib = gfx.GfxPuffer.aus_ressource(by[m.ib_kennungen[0]]).indizes()
for sl_t in ("14", "19"):
    mu = emb.material_fuer(sl_t)
    mat = gfx.Material.aus_bytes(by[mu].data())
    for z in m.zeichnungen:
        tn = m.teilnetze[z.teilnetz]
        if m.materialnamen[tn.material] == sl_t:
            ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            p = pos[ids]
            print(f"\nB210 slot {sl_t}: tris={len(ids)} bbox={p.reshape(-1,3).min(0).round(2).tolist()}..{p.reshape(-1,3).max(0).round(2).tolist()} diff={dict(mat.texturen()).get('me_diffuseMap','').split('/')[-1]} const_tint={dict(mat.konstanten()).get('me_diffuseTint')}")
            # Cluster into connected components
            parent = list(range(len(ids)))
            def find(a):
                while parent[a] != a:
                    parent[a] = parent[parent[a]]
                    a = parent[a]
                return a
            v2t = {}
            for ti in range(len(ids)):
                for v in p[ti]:
                    vk = (int(round(v[0]*100)), int(round(v[1]*100)), int(round(v[2]*100)))
                    if vk in v2t:
                        ra, rb = find(ti), find(v2t[vk])
                        if ra != rb: parent[ra] = rb
                    else:
                        v2t[vk] = ti
            comps = {}
            for ti in range(len(ids)): comps.setdefault(find(ti), []).append(ti)
            print(f"  components={len(comps)}")
            for ci, (_, tl) in enumerate(list(comps.items())[:8]):
                cp = p[tl].reshape(-1, 3)
                print(f"    c{ci}: tris={len(tl)} bbox={cp.min(0).round(2).tolist()}..{cp.max(0).round(2).tolist()}")
