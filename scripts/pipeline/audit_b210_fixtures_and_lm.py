"""Check usr_rc23_landmark_fixtures.idf near #210 and lightmap_locations_radiance for #210 & #132."""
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

idf = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
mod = gfx.GfxModell.aus_bytes(by[idf + "?model"].data())
emb = gfx.MaterialBindung.aus_bytes(by[idf.replace(".idf", ".emb?context=default")].data())
m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
ib = gfx.GfxPuffer.aus_ressource(by[m.ib_kennungen[0]]).indizes()
print("=== usr_rc23_landmark_fixtures.idf NEAR B210 ===")
for di, z in enumerate(m.zeichnungen):
    tn = m.teilnetze[z.teilnetz]
    sl = m.materialnamen[tn.material]
    mat_name = emb.material_fuer(sl).split("/")[-1]
    ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    p = pos[ids]
    tc = p.mean(1)
    h = (tc[:, 0] >= -475) & (tc[:, 0] <= -453) & (tc[:, 2] >= -118) & (tc[:, 2] <= -96)
    if h.any():
        hp = p[h].reshape(-1, 3)
        print(f"  draw {di} slot={sl} mat={mat_name} tris={int(h.sum())}/{len(ids)} bbox={hp.min(0).round(2).tolist()}..{hp.max(0).round(2).tolist()}")
        # Cluster by connected component!
        h_idx = np.nonzero(h)[0]
        parent = list(range(len(h_idx)))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        v2t = {}
        for k, ti in enumerate(h_idx):
            for v in p[ti]:
                vk = (int(round(v[0] * 100)), int(round(v[1] * 100)), int(round(v[2] * 100)))
                if vk in v2t:
                    ra, rb = find(k), find(v2t[vk])
                    if ra != rb:
                        parent[ra] = rb
                else:
                    v2t[vk] = k
        comps = {}
        for k, ti in enumerate(h_idx):
            comps.setdefault(find(k), []).append(ti)
        for ci, (_, tlist) in enumerate(sorted(comps.items(), key=lambda kv: -p[kv[1], :, 1].max())):
            cp = p[tlist].reshape(-1, 3)
            print(f"    comp {ci:2d}: tris={len(tlist):3d} bbox={cp.min(0).round(2).tolist()}..{cp.max(0).round(2).tolist()}")

# 2) Check lightmap_locations_radiance
print("\n=== lightmap_locations_radiance FOR B210 & PAVILION ===")
r_loc = next(r for r in ar.resources if r.resource_type == "LightMapLocRes")
locs = licht.LightMapOrte.aus_bytes(r_loc.data())
print("  LightMapOrte attrs:", [x for x in dir(locs) if not x.startswith("_")])
for k, v in (locs.eintraege.items() if isinstance(locs.eintraege, dict) else enumerate(locs.eintraege)):
    if any(w in str(k).lower() or w in str(v).lower() for w in ("b210", "pavilion", "smallpark_signboards", "582929201")):
        print(" ", k, "->", v)
