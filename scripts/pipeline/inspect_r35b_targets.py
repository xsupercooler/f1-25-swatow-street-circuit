import sys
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
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4), ins.modell
    return None, None

for label, base, tok in [
    ("Minzu mz1466", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_leg_h03_usr_mz1466_b1_partial_upper", "mz1466_b1_partial_upper"),
    ("Fuping shopfront_add", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_ag_29_fuping7772_qa11_shopfront_add", "fuping7772_qa11_shopfront_add"),
    ("B235 Nanyue", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b235_572687672", "b235_572687672"),
]:
    w, mn = get_wmat(tok)
    print(f"\n=== {label} ({mn}) ===")
    emb = gfx.MaterialBindung.aus_bytes(by_id[base + ".emb?context=default"].data())
    for sn, mi in zip(emb.slots, emb.zuordnung):
        mu = emb.materialien[mi]
        m = gfx.Material.aus_bytes(by_id[mu].data()) if mu in by_id else None
        if label != "B235 Nanyue" or sn in ("01", "02", "03", "04"):
            print(f"  EMB slot {sn}: {mu.rsplit('/',1)[-1]} | {m.shader.rsplit('/',1)[-1] if m else 'EXT'} | {[v.rsplit('/',1)[-1] for v in (m.texturen().values() if m else [])]}")
    mod = gfx.GfxModell.aus_bytes(by_id[base + ".idf?model"].data())
    for li, mk in enumerate(mod.mesh_kennungen):
        m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
        p = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
        pw = (np.hstack([p, np.ones((len(p), 1))]) @ w)[:, :3]
        print(f"  LOD{li} (draws={len(m.zeichnungen)}, vb_strides={[gfx.GfxPuffer.aus_ressource(by_id[k]).stride for k in m.vb_kennungen]}):")
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]; sn = m.materialnamen[tn.material]
            tids = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            pts = pw[np.unique(tids)]
            if label == "B235 Nanyue":
                if sn != "02": continue
                nrms = np.cross(pw[tids[:,1]]-pw[tids[:,0]], pw[tids[:,2]]-pw[tids[:,0]])
                nrms /= np.maximum(np.linalg.norm(nrms, axis=1, keepdims=True), 1e-9)
                # North-facing tower wall visible from Pavilion (nrm_z < -0.35, Y >= 12m, Z <= 38m)
                nf = (nrms[:, 2] < -0.35) & (pw[tids][:, :, 1].max(axis=1) >= 12.0) & (pw[tids][:, :, 2].min(axis=1) <= 38.0)
                npts = pw[tids[nf]].reshape(-1, 3) if nf.any() else np.zeros((1, 3))
                print(f"    draw[{di:02d}] slot={sn} total={len(tids)} north_tower={nf.sum()} X=[{npts[:,0].min():.2f},{npts[:,0].max():.2f}] Y=[{npts[:,1].min():.2f},{npts[:,1].max():.2f}] Z=[{npts[:,2].min():.2f},{npts[:,2].max():.2f}]")
            else:
                print(f"    draw[{di:02d}] slot={sn} tris={len(tids):4d} X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}]")
