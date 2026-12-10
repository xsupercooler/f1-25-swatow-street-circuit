import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg

ERP_T = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34t-mip0-vram-on-r34s-20261209/shantou_n_dev.erp"
OUT_PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35a_audit")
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

print("=== 1) usr_rc23_landmark_fixtures draws & world bboxes ===")
wf, _ = get_wmat("usr_rc23_landmark_fixtures")
modf = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf?model"].data())
mf0 = gfx.GfxMesh.aus_bytes(by_id[modf.mesh_kennungen[0]].data())
ibf = gfx.GfxPuffer.aus_ressource(by_id[mf0.ib_kennungen[0]]).indizes()
vbf = gfx.GfxPuffer.aus_ressource(by_id[mf0.vb_kennungen[0]])
pf = (np.hstack([np.frombuffer(vbf.daten, "<f4").reshape(vbf.anzahl, 3), np.ones((vbf.anzahl, 1))]) @ wf)[:, :3]
for di, z in enumerate(mf0.zeichnungen):
    tn = mf0.teilnetze[z.teilnetz]; sn = mf0.materialnamen[tn.material]
    tids = (ibf[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = pf[np.unique(tids)]
    print(f"  fix draw[{di:02d}] slot={sn} tris={len(tids):5d} X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}]")

for tn in ("usr_rc23_lantern_silk_d.tif", "usr_rc24_pavilion_eave_ww_d.tif", "usr_rc23_pavilion_gold_eave_d.tif"):
    u = f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{tn}.image"
    t = gfx.Textur.aus_ressource(by_id[u], mit_daten=True)
    im = gt.textur_bild(t)
    im.save(OUT_PREV / tn.replace(".tif", ".png"))
    arr = np.asarray(im)
    print(f"  TEX {tn}: meanRGB={arr[...,:3].mean(axis=(0,1)).round(1).tolist()} max={arr[...,:3].max(axis=(0,1)).tolist()}")

print("\n=== 2) Pavilion finial radial profile (slot 01, Y >= 11.70m) ===")
wp, _ = get_wmat("usr_smallpark_pavilion")
modp = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf?model"].data())
mp0 = gfx.GfxMesh.aus_bytes(by_id[modp.mesh_kennungen[0]].data())
ibp = gfx.GfxPuffer.aus_ressource(by_id[mp0.ib_kennungen[0]]).indizes()
vbp = gfx.GfxPuffer.aus_ressource(by_id[mp0.vb_kennungen[0]])
pp = (np.hstack([np.frombuffer(vbp.daten, "<f4").reshape(vbp.anzahl, 3), np.ones((vbp.anzahl, 1))]) @ wp)[:, :3]
z5 = mp0.zeichnungen[5]; tn5 = mp0.teilnetze[z5.teilnetz]
tids5 = (ibp[z5.start_index:z5.start_index+z5.index_anzahl].astype(np.int64) + tn5.basis_vertex).reshape(-1, 3)
v5 = pp[np.unique(tids5)]
fin = v5[v5[:, 1] >= 11.70]
cx, cz = fin[:, 0].mean(), fin[:, 2].mean()
print(f"  Finial center: X={cx:.3f}, Z={cz:.3f}, Y=[{fin[:,1].min():.3f}, {fin[:,1].max():.3f}], verts={len(fin)}")
for y0 in np.arange(11.7, 14.2, 0.15):
    sub = fin[(fin[:,1] >= y0) & (fin[:,1] < y0 + 0.15)]
    if len(sub):
        r = np.hypot(sub[:,0]-cx, sub[:,2]-cz)
        print(f"    Y=[{y0:.2f},{y0+0.15:.2f}]: n={len(sub):3d} r_max={r.max():.3f}m (dia={2*r.max():.3f}m)")

print("\n=== 3) Anping South Arcades window quads (2F & 3F track-facing!) ===")
wa, _ = get_wmat("anping_south_arcades_r01")
moda = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01.idf?model"].data())
ma0 = gfx.GfxMesh.aus_bytes(by_id[moda.mesh_kennungen[0]].data())
iba = gfx.GfxPuffer.aus_ressource(by_id[ma0.ib_kennungen[0]]).indizes()
vba = gfx.GfxPuffer.aus_ressource(by_id[ma0.vb_kennungen[0]])
pa = (np.hstack([np.frombuffer(vba.daten, "<f4").reshape(vba.anzahl, 3), np.ones((vba.anzahl, 1))]) @ wa)[:, :3]
wins = []
for di, z in enumerate(ma0.zeichnungen):
    tn = ma0.teilnetze[z.teilnetz]; sn = ma0.materialnamen[tn.material]
    if sn in ("04", "07", "08"):
        tids = (iba[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for qi in range(0, len(tids), 2):
            pts = pa[np.unique(tids[qi:qi+2])]
            t0 = pa[tids[qi]]
            nrm = np.cross(t0[1]-t0[0], t0[2]-t0[0]); nrm /= (np.linalg.norm(nrm)+1e-9)
            wins.append((sn, pts[:,0].mean(), pts[:,1].min(), pts[:,1].max(), pts[:,2].mean(), nrm.round(2).tolist(), pts[:,0].min(), pts[:,0].max(), pts[:,2].min(), pts[:,2].max()))
wins.sort(key=lambda w: (round(w[2], 1), w[1]))
print(f"  Total window quads: {len(wins)}")
for w in wins:
    if w[2] > 4.0:
        print(f"    slot={w[0]} Y=[{w[2]:.2f},{w[3]:.2f}] c=({w[1]:.2f},{w[4]:.2f}) nrm={w[5]} X=[{w[6]:.2f},{w[7]:.2f}] Z=[{w[8]:.2f},{w[9]:.2f}]")

print("\n=== 4) B210/07 exact UV0 ranges per front arc segment ===")
wb, _ = get_wmat("b210_582929201")
modb = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
mb0 = gfx.GfxMesh.aus_bytes(by_id[modb.mesh_kennungen[0]].data())
ibb = gfx.GfxPuffer.aus_ressource(by_id[mb0.ib_kennungen[0]]).indizes()
vbsb = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in mb0.vb_kennungen]
pb = (np.hstack([np.frombuffer(vbsb[0].daten, "<f4").reshape(vbsb[0].anzahl, 3), np.ones((vbsb[0].anzahl, 1))]) @ wb)[:, :3]
uvs_b = np.frombuffer(vbsb[3].daten, "<f2").reshape(vbsb[3].anzahl, 4).astype(np.float32)
for di, z in enumerate(mb0.zeichnungen):
    tn = mb0.teilnetze[z.teilnetz]; sn = mb0.materialnamen[tn.material]
    if sn == "07":
        tids = (ibb[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for qi in range(0, len(tids), 2):
            vs = np.unique(tids[qi:qi+2])
            t0 = pb[tids[qi]]
            nrm = np.cross(t0[1]-t0[0], t0[2]-t0[0]); nrm /= (np.linalg.norm(nrm)+1e-9)
            print(f"  quad {qi//2}: nrm={nrm.round(2).tolist()} X=[{pb[vs,0].min():.2f},{pb[vs,0].max():.2f}] Z=[{pb[vs,2].min():.2f},{pb[vs,2].max():.2f}] UV0_U=[{uvs_b[vs,0].min():.3f},{uvs_b[vs,0].max():.3f}] UV0_V=[{uvs_b[vs,1].min():.3f},{uvs_b[vs,1].max():.3f}]")
