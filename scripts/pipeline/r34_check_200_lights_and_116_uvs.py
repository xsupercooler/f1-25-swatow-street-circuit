"""Check (1) any night-light geometry floating on #200 comp 0 (X=[188..224], Z=[-268..-250], Y>29)
and (2) exact podium/window UV & XZ geometry of #116 (`usr_rc15_p0_zhaoshang_east.idf`)!
"""
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as g

R33B_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33b-pavilion-art-20261209/shantou_n_dev.erp"
ar = erp.open_erp(str(R33B_ERP))
ix = {r.identifier: r for r in ar.resources}

print("=== 1) Check rc19 / rc20 night lights on #200 fake 61.9m tower (X=[188..224], Z=[-268..-250], Y>29) ===")
for nm in ("usr_rc19_shantou_night_lights.idf", "usr_rc20_shantou_night_lights.idf"):
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
    mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
    m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
    pos = np.frombuffer(g.GfxPuffer.aus_ressource(ix[m0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    ib = g.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]]).indizes()
    hit_tris = 0
    for z in m0.zeichnungen:
        tn = m0.teilnetze[z.teilnetz]
        tris = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        c = pos[tris].mean(1)
        m = (c[:, 0] >= 188) & (c[:, 0] <= 224) & (c[:, 2] >= -268) & (c[:, 2] <= -250) & (c[:, 1] > 29)
        hit_tris += int(m.sum())
    print(f"  {nm}: {hit_tris} tris floating above Y=29m on #200 fake box")

print("\n=== 2) #116 usr_rc15_p0_zhaoshang_east.idf podium geometry & UV inspection ===")
b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
m116 = g.GfxMesh.aus_bytes(ix[g.GfxModell.aus_bytes(ix[b116 + "?model"].data()).mesh_kennungen[0]].data())
vbs = [g.GfxPuffer.aus_ressource(ix[k]) for k in m116.vb_kennungen]
print("  VBs:", [(k.rsplit("/", 1)[-1], b.stride, b.anzahl) for k, b in zip(m116.vb_kennungen, vbs)])
pos = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)
uv0 = np.frombuffer(vbs[2].daten, "<f4").reshape(-1, 2)
ib = g.GfxPuffer.aus_ressource(ix[m116.ib_kennungen[0]]).indizes()
for zi, z in enumerate(m116.zeichnungen):
    tn = m116.teilnetze[z.teilnetz]
    tris = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = pos[tris]
    uvs = uv0[tris]
    yc = pts[:, :, 1].mean(1)
    print(f"  draw {zi}: total={len(tris)} tris")
    for label, mask in [("podium Y<=10.6", yc <= 10.6), ("towers Y>10.6", yc > 10.6)]:
        if mask.any():
            u = uvs[mask]
            p = pts[mask]
            # Check normals on podium
            cr = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            nrm = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-9)
            street_facing = (nrm[:, 0] < -0.5) & (np.abs(nrm[:, 1]) < 0.3)
            print(
                f"    {label:16s}: {int(mask.sum()):5d} tris | street(-X)={int(street_facing.sum()):4d} | "
                f"uv0_u=[{u[:,:,0].min():.3f},{u[:,:,0].max():.3f}] uv0_v=[{u[:,:,1].min():.3f},{u[:,:,1].max():.3f}]"
            )
            if zi == 1 and label.startswith("podium"):
                # Show Y bands of 1F and 2F podium windows!
                y1 = p[:, :, 1].min(1)
                y2 = p[:, :, 1].max(1)
                print(f"      podium window Ymin unique={np.unique(np.round(y1, 2))[:10]} Ymax unique={np.unique(np.round(y2, 2))[:10]}")
