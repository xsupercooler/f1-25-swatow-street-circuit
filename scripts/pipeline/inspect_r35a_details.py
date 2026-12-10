import sys, struct
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

ERP_T = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34t-mip0-vram-on-r34s-20261209/shantou_n_dev.erp"
ar = erp.open_erp(ERP_T)
by_id = {r.identifier: r for r in ar.resources}

def get_wmat(token):
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and token in ins.modell:
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4), ins.modell
    return None, None

print("=== 1) usr_rc23_landmark_fixtures EMB & draws ===")
for r in ar.resources:
    if ".emb" in r.identifier.lower() and "rc23_landmark_fixtures" in r.identifier.lower():
        emb = gfx.MaterialBindung.aus_bytes(r.data())
        print("EMB:", r.identifier)
        for sn, mi in zip(emb.slots, emb.zuordnung):
            mu = emb.materialien[mi]
            m = gfx.Material.aus_bytes(by_id[mu].data())
            si = None
            for p in m.parameter:
                if p.name == "me_selfIlluminationLevel":
                    si = round(struct.unpack_from("<f", m.werte, p.wert_offset)[0], 2)
            print(f"  slot {sn}: {mu.rsplit('/',1)[-1]} | {m.shader.rsplit('/',1)[-1]} | si={si} | {[v.rsplit('/',1)[-1] for v in m.texturen().values()]}")

print("\n=== 2) B030 slot 08 & 09 individual quads (world coords + UV0) ===")
w030, _ = get_wmat("yuemei575546344")
mod = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf?model"].data())
m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
pos = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)
wpos = (np.hstack([pos, np.ones((len(pos), 1))]) @ w030)[:, :3]
uv0 = np.frombuffer(vbs[2].daten, "<f2").reshape(vbs[2].anzahl, -1).astype(np.float32)
for di, z in enumerate(m0.zeichnungen):
    tn = m0.teilnetze[z.teilnetz]; sn = m0.materialnamen[tn.material]
    if sn in ("08", "09"):
        tids = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        print(f"  slot {sn} ({len(tids)} tris):")
        for qi in range(0, len(tids), 2):
            vs = np.unique(tids[qi:qi+2])
            pts = wpos[vs]; uvs = uv0[vs, :2]
            t0 = wpos[tids[qi]]
            nrm = np.cross(t0[1]-t0[0], t0[2]-t0[0]); nrm /= (np.linalg.norm(nrm)+1e-9)
            print(f"    quad {qi//2}: X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}] nrm={nrm.round(2).tolist()} uvU=[{uvs[:,0].min():.2f},{uvs[:,0].max():.2f}] uvV=[{uvs[:,1].min():.2f},{uvs[:,1].max():.2f}]")

print("\n=== 3) B210/07 individual arc quads ===")
w210, _ = get_wmat("b210_582929201")
mod2 = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
m2 = gfx.GfxMesh.aus_bytes(by_id[mod2.mesh_kennungen[0]].data())
ib2 = gfx.GfxPuffer.aus_ressource(by_id[m2.ib_kennungen[0]]).indizes()
vbs2 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m2.vb_kennungen]
p2 = (np.hstack([np.frombuffer(vbs2[0].daten, "<f4").reshape(vbs2[0].anzahl, 3), np.ones((vbs2[0].anzahl, 1))]) @ w210)[:, :3]
u2 = np.frombuffer(vbs2[2].daten, "<f2").reshape(vbs2[2].anzahl, -1).astype(np.float32)
for di, z in enumerate(m2.zeichnungen):
    tn = m2.teilnetze[z.teilnetz]; sn = m2.materialnamen[tn.material]
    if sn == "07":
        tids = (ib2[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        print(f"  B210/07 ({len(tids)} tris):")
        for ti, tri in enumerate(tids):
            pts = p2[tri]; uvs = u2[tri, :2]
            nrm = np.cross(pts[1]-pts[0], pts[2]-pts[0]); nrm /= (np.linalg.norm(nrm)+1e-9)
            print(f"    tri {ti:02d}: X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}] nrm={nrm.round(2).tolist()} U=[{uvs[:,0].min():.3f},{uvs[:,0].max():.3f}] V=[{uvs[:,1].min():.3f},{uvs[:,1].max():.3f}]")

print("\n=== 4) Anping South Arcades track-facing facade bays ===")
wa, _ = get_wmat("anping_south_arcades_r01")
moda = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01.idf?model"].data())
ma = gfx.GfxMesh.aus_bytes(by_id[moda.mesh_kennungen[0]].data())
iba = gfx.GfxPuffer.aus_ressource(by_id[ma.ib_kennungen[0]]).indizes()
vba = gfx.GfxPuffer.aus_ressource(by_id[ma.vb_kennungen[0]])
pa = (np.hstack([np.frombuffer(vba.daten, "<f4").reshape(vba.anzahl, 3), np.ones((vba.anzahl, 1))]) @ wa)[:, :3]
# Check window draws (04, 07, 08) - only 28 tris each! That tells us exact window sill/top coordinates!
for di, z in enumerate(ma.zeichnungen):
    tn = ma.teilnetze[z.teilnetz]; sn = ma.materialnamen[tn.material]
    if sn in ("04", "07", "08", "09", "10"):
        tids = (iba[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        print(f"  Anping slot {sn} ({len(tids)} tris):")
        # group by Y bands
        yc = pa[tids][:, :, 1].mean(axis=1)
        for ylo, yhi in [(0, 4.5), (4.5, 7.5), (7.5, 11.5)]:
            m_y = (yc >= ylo) & (yc < yhi)
            if m_y.any():
                pts = pa[tids[m_y]].reshape(-1, 3)
                print(f"    Y[{ylo},{yhi}]: n={m_y.sum()} X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}]")
