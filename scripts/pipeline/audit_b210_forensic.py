"""Forensic check for Codex R34-022 on #210 DIOTEL:
1) Compare UV0 left-to-right orientation of #210 slot 07 vs usr_rc23_smallpark_signboards comp 0.
2) Check #210 slot 07 geometric normals, VB1 encoding, UV1, and whether usr_smallpark_queen_201_streetfront_r02 overlaps it.
3) Scan EVERY model in the entire ERP for ANY triangles in [-470..-458, 16.8..21.5, -114.5..-107.5] (to locate the top spotlights!).
"""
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
by_id = {r.identifier: r for r in ar.resources}

# 1) Compare signboards comp 0 vs #210 slot 07
def inspect_tri_uv(idf_uri, slot_target, offset, y_min=13.5):
    mod = gfx.GfxModell.aus_bytes(by_id[idf_uri + "?model"].data())
    m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
    vb1 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[1]])
    vb3 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[3]])
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3) + np.array(offset, dtype=np.float32)
    uv4 = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)
    print(f"\n=== {idf_uri.split('/')[-1]} slot={slot_target} vb1.stride={vb1.stride} vb1.code={vb1.code} ===")
    for z in m.zeichnungen:
        tn = m.teilnetze[z.teilnetz]
        if m.materialnamen[tn.material] != slot_target:
            continue
        ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos[ids]
        tc = p.mean(axis=1)
        sel = (tc[:, 0] >= -472) & (tc[:, 0] <= -456) & (tc[:, 2] >= -116) & (tc[:, 2] <= -106) & (tc[:, 1] >= y_min)
        s_ids = ids[sel]
        s_p = p[sel]
        print(f"  matched {len(s_ids)} tris")
        for i in range(min(6, len(s_ids))):
            tri = s_p[i]
            gn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            gn /= max(float(np.linalg.norm(gn)), 1e-8)
            u = uv4[s_ids[i], :2]
            raw_n = np.frombuffer(vb1.daten, np.uint8).reshape(-1, vb1.stride)[s_ids[i]]
            print(f"  tri {i}: geom_n={gn.round(3).tolist()} | x={tri[:,0].round(2).tolist()} y={tri[:,1].round(2).tolist()} z={tri[:,2].round(2).tolist()} | u={u[:,0].round(3).tolist()} v={u[:,1].round(3).tolist()} | vb1_u8={raw_n[0].tolist()}")

inspect_tri_uv("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf", "01", [0, 0, 0], y_min=16.0)
inspect_tri_uv("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf", "07", [0.517, 0.0, 0.577], y_min=13.5)

# 2) Scan EVERY single placed mesh instance in the entire ERP for triangles in [-470.5..-458.5, 16.5..21.5, -114.5..-107.0]
print("\n=== ALL MESHES WITH ANY TRIANGLE IN ROOFTOP BILLBOARD VOLUME [-470.5..-458.5, 16.5..21.5, -114.5..-107.0] ===")
# Gather all instances from all WOInstances
seen_models = {}
for r in ar.resources:
    if r.resource_type != "WOInstances":
        continue
    try:
        lp = pkg.lesen(r.data())
    except Exception:
        continue
    for inst in lp.instanzen():
        if not inst.modell or inst.matrix is None or len(inst.matrix) != 16:
            continue
        idf_u = inst.modell.split("?")[0]
        if (idf_u + "?model") not in by_id:
            continue
        mat4 = np.array(inst.matrix, dtype=np.float32).reshape(4, 4)
        # Quick coarse check using model mesh vb0
        mod = gfx.GfxModell.aus_bytes(by_id[idf_u + "?model"].data())
        if not mod.mesh_kennungen:
            continue
        m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
        vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
        pp = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
        pw = (np.hstack([pp, np.ones((len(pp), 1), dtype=np.float32)]) @ mat4)[:, :3]
        hit = (pw[:, 0] >= -470.5) & (pw[:, 0] <= -458.5) & (pw[:, 1] >= 16.5) & (pw[:, 1] <= 21.5) & (pw[:, 2] >= -114.5) & (pw[:, 2] <= -107.0)
        if not hit.any():
            continue
        # Check per-slot breakdown!
        ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
        emb_u = idf_u.replace(".idf", ".emb?context=default")
        emb = gfx.MaterialBindung.aus_bytes(by_id[emb_u].data()) if emb_u in by_id else None
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            slot = m.materialnamen[tn.material]
            ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            tp = pw[ids]
            tc = tp.mean(axis=1)
            th = (tc[:, 0] >= -470.5) & (tc[:, 0] <= -458.5) & (tc[:, 1] >= 16.5) & (tc[:, 1] <= 21.5) & (tc[:, 2] >= -114.5) & (tc[:, 2] <= -107.0)
            if th.any():
                hp = tp[th].reshape(-1, 3)
                mu = emb.material_fuer(slot) if emb else ""
                sh = ""
                if mu in by_id:
                    sh = Path(gfx.Material.aus_bytes(by_id[mu].data()).shader).name
                print(f"  [{r.identifier.split('/')[-1]}] {idf_u.split('/')[-1]} slot={slot} ({sh}) tris={int(th.sum())} bbox={hp.min(axis=0).round(2).tolist()}..{hp.max(axis=0).round(2).tolist()}")

# Also check usr_smallpark_queen_201_streetfront_r02.idf near #210 slot 07 (Y=13.5..15.5)
print("\n=== CHECK usr_smallpark_queen_201_streetfront_r02.idf NEAR #210 SLOT 07 (Y=13.5..15.5) ===")
idf201 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_queen_201_streetfront_r02.idf"
mod201 = gfx.GfxModell.aus_bytes(by_id[idf201 + "?model"].data())
m201 = gfx.GfxMesh.aus_bytes(by_id[mod201.mesh_kennungen[0]].data())
vb0_201 = gfx.GfxPuffer.aus_ressource(by_id[m201.vb_kennungen[0]])
ib_201 = gfx.GfxPuffer.aus_ressource(by_id[m201.ib_kennungen[0]]).indizes()
p201 = np.frombuffer(vb0_201.daten, "<f4").reshape(-1, 3)
emb201 = gfx.MaterialBindung.aus_bytes(by_id[idf201.replace(".idf", ".emb?context=default")].data())
for di, z in enumerate(m201.zeichnungen):
    tn = m201.teilnetze[z.teilnetz]
    slot = m201.materialnamen[tn.material]
    ids = (ib_201[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    tp = p201[ids]
    tc = tp.mean(axis=1)
    th = (tc[:, 0] >= -471.5) & (tc[:, 0] <= -458.0) & (tc[:, 1] >= 13.5) & (tc[:, 1] <= 15.5) & (tc[:, 2] >= -115.5) & (tc[:, 2] <= -110.5)
    if th.any():
        hp = tp[th].reshape(-1, 3)
        mu = emb201.material_fuer(slot)
        mat = gfx.Material.aus_bytes(by_id[mu].data())
        print(f"  queen_201 slot={slot} tris={int(th.sum())} bbox={hp.min(axis=0).round(2).tolist()}..{hp.max(axis=0).round(2).tolist()} diff={dict(mat.texturen()).get('me_diffuseMap','').split('/')[-1]}")
