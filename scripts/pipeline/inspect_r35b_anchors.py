import sys, inspect
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

ERP_A = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35a-daynight-production-on-r34u2-20261209/shantou_n_dev.erp"
ar = erp.open_erp(ERP_A)
by_id = {r.identifier: r for r in ar.resources}

def get_wmat(token):
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        for ins in pkg.lesen(r.data()).instanzen():
            if ins.modell and token in ins.modell.lower():
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4), ins.uniqueid
    return None, None

# 1) Minzu mz1466 slot 04 near (66.143, -545.971)
wm, uid_m = get_wmat("mz1466_b1_partial_upper")
modm = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_leg_h03_usr_mz1466_b1_partial_upper.idf?model"].data())
mm0 = gfx.GfxMesh.aus_bytes(by_id[modm.mesh_kennungen[0]].data())
ibm = gfx.GfxPuffer.aus_ressource(by_id[mm0.ib_kennungen[0]]).indizes()
pm = (np.hstack([np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[mm0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3), np.ones((gfx.GfxPuffer.aus_ressource(by_id[mm0.vb_kennungen[0]]).anzahl, 1))]) @ wm)[:, :3]
print("=== Minzu mz1466 slot 04 faces near (66.14, -545.97) ===")
for z in mm0.zeichnungen:
    tn = mm0.teilnetze[z.teilnetz]
    if mm0.materialnamen[tn.material] == "04":
        tids = (ibm[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for ti, tri in enumerate(tids):
            pts = pm[tri]
            c = pts.mean(axis=0)
            if np.hypot(c[0]-66.14, c[2]-(-545.97)) < 6.0 and pts[:,1].max() > 2.5:
                nrm = np.cross(pts[1]-pts[0], pts[2]-pts[0]); nrm /= max(float(np.linalg.norm(nrm)), 1e-9)
                print(f"  tri {ti:02d}: c=({c[0]:.2f},{c[1]:.2f},{c[2]:.2f}) Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] nrm={nrm.round(2).tolist()}")

# 2) Fuping shopfront_add slot 01 near (-289.5, -451.0) & (-285.7, -457.2)
wf, uid_f = get_wmat("fuping7772_qa11_shopfront_add")
modf = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_ag_29_fuping7772_qa11_shopfront_add.idf?model"].data())
mf0 = gfx.GfxMesh.aus_bytes(by_id[modf.mesh_kennungen[0]].data())
ibf = gfx.GfxPuffer.aus_ressource(by_id[mf0.ib_kennungen[0]]).indizes()
pf = (np.hstack([np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[mf0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3), np.ones((gfx.GfxPuffer.aus_ressource(by_id[mf0.vb_kennungen[0]]).anzahl, 1))]) @ wf)[:, :3]
print("\n=== Fuping shopfront_add slot 01 near (-289.5, -451.0) ===")
for z in mf0.zeichnungen:
    tn = mf0.teilnetze[z.teilnetz]
    if mf0.materialnamen[tn.material] == "01":
        tids = (ibf[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        for ti, tri in enumerate(tids):
            pts = pf[tri]
            c = pts.mean(axis=0)
            if c[0] > -296.0:
                nrm = np.cross(pts[1]-pts[0], pts[2]-pts[0]); nrm /= max(float(np.linalg.norm(nrm)), 1e-9)
                if abs(nrm[1]) < 0.3:
                    print(f"  tri {ti:02d}: c=({c[0]:.2f},{c[1]:.2f},{c[2]:.2f}) X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] nrm={nrm.round(2).tolist()}")

# 3) Check Anping South Arcades outer wall plane vs recessed window plane
wa, uid_a = get_wmat("anping_south_arcades_r01")
moda = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01.idf?model"].data())
ma0 = gfx.GfxMesh.aus_bytes(by_id[moda.mesh_kennungen[0]].data())
iba = gfx.GfxPuffer.aus_ressource(by_id[ma0.ib_kennungen[0]]).indizes()
pa = (np.hstack([np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[ma0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3), np.ones((gfx.GfxPuffer.aus_ressource(by_id[ma0.vb_kennungen[0]]).anzahl, 1))]) @ wa)[:, :3]
print("\n=== Anping South Arcades UID & outer slot 02/06 offset vs window slot 04 ===")
print("  Anping UID:", uid_a)
# Test 1st window bay (-512.37, 5.8, -78.50) with nrm (-0.44, 0, -0.90)
n0 = np.array([-0.44, 0.0, -0.90]); n0 /= np.linalg.norm(n0)
w0 = np.array([-512.37, 5.8, -78.50])
for sn_chk in ("02", "03", "04", "06"):
    max_d = -1e9
    for z in ma0.zeichnungen:
        tn = ma0.teilnetze[z.teilnetz]
        if ma0.materialnamen[tn.material] != sn_chk: continue
        tids = (iba[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        pts = pa[np.unique(tids)]
        near = (np.hypot(pts[:,0]-w0[0], pts[:,2]-w0[2]) < 1.5) & (pts[:,1] >= 4.2) & (pts[:,1] <= 7.2)
        if near.any():
            d = ((pts[near] - w0[None,:]) @ n0).max()
            max_d = max(max_d, float(d))
    print(f"  slot {sn_chk} max outward projection past window plane: {max_d:.4f}m")
