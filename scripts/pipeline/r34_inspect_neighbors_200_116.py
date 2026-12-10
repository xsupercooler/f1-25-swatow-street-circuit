"""Check exact neighbor buildings around #200 (`comp 0` X=[189..223], Z=[-267..-251])
and exact podium vs tower geometry of #116 (`usr_rc15_p0_zhaoshang_east.idf`)!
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
from ego import erp, grafik as g, pkg

R33B_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33b-pavilion-art-20261209/shantou_n_dev.erp"
ar = erp.open_erp(str(R33B_ERP))
ix = {r.identifier: r for r in ar.resources}

print("=== 1) ALL buildings intersecting #200 box X=[180..235], Z=[-280..-235] ===")
for r in ar.resources:
    if not r.identifier.endswith(".layer"):
        continue
    try:
        for ins in pkg.lesen(r.data()).instanzen():
            if not ins.modell:
                continue
            base = ins.modell.split("?")[0]
            if (base + "?model") not in ix:
                continue
            mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
            m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
            vb0 = g.GfxPuffer.aus_ressource(ix[m0.vb_kennungen[0]])
            pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, vb0.stride // 4)[:, :3]
            M = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
            wpos = pos @ M[:3, :3] + M[3, :3]
            mn, mx = wpos.min(0), wpos.max(0)
            if mx[0] >= 180 and mn[0] <= 235 and mx[2] >= -280 and mn[2] <= -235:
                # Filter vertices inside box
                m_in = (wpos[:, 0] >= 180) & (wpos[:, 0] <= 235) & (wpos[:, 2] >= -280) & (wpos[:, 2] <= -235)
                if m_in.any():
                    pin = wpos[m_in]
                    print(f"  {base.rsplit('/',1)[-1]:44s} in_box: X=[{pin[:,0].min():6.2f},{pin[:,0].max():6.2f}] Y=[{pin[:,1].min():5.2f},{pin[:,1].max():5.2f}] Z=[{pin[:,2].min():7.2f},{pin[:,2].max():7.2f}]")
    except Exception:
        pass

print("\n=== 2) #200 comp 0 vertex distribution in usr_rc15_p1_zhongshan_bend.idf ===")
b200 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p1_zhongshan_bend.idf"
m200 = g.GfxMesh.aus_bytes(ix[g.GfxModell.aus_bytes(ix[b200 + "?model"].data()).mesh_kennungen[0]].data())
p200 = np.frombuffer(g.GfxPuffer.aus_ressource(ix[m200.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
i200 = g.GfxPuffer.aus_ressource(ix[m200.ib_kennungen[0]]).indizes()
for zi, z in enumerate(m200.zeichnungen):
    tn = m200.teilnetze[z.teilnetz]
    tris = (i200[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = p200[tris]
    in_c0 = (pts[:, :, 2].mean(1) > -280)
    if in_c0.any():
        pc = pts[in_c0]
        print(f"  draw {zi}: {in_c0.sum()} / {len(tris)} tris in Z>-280 | X=[{pc[:,:,0].min():.2f},{pc[:,:,0].max():.2f}] Y=[{pc[:,:,1].min():.2f},{pc[:,:,1].max():.2f}] Z=[{pc[:,:,2].min():.2f},{pc[:,:,2].max():.2f}]")
        # Show X histogram of tris in comp 0
        cx = pc[:, :, 0].mean(1)
        for x0 in range(188, 224, 4):
            n = int(((cx >= x0) & (cx < x0 + 4)).sum())
            if n:
                ymax = float(pc[(cx >= x0) & (cx < x0 + 4), :, 1].max())
                print(f"      X=[{x0},{x0+4}): {n:4d} tris, ymax={ymax:.2f}")

print("\n=== 3) #116 podium (Y<=10) vs towers (Y>10) in usr_rc15_p0_zhaoshang_east.idf ===")
b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
m116 = g.GfxMesh.aus_bytes(ix[g.GfxModell.aus_bytes(ix[b116 + "?model"].data()).mesh_kennungen[0]].data())
p116 = np.frombuffer(g.GfxPuffer.aus_ressource(ix[m116.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
i116 = g.GfxPuffer.aus_ressource(ix[m116.ib_kennungen[0]]).indizes()
for zi, z in enumerate(m116.zeichnungen):
    tn = m116.teilnetze[z.teilnetz]
    tris = (i116[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    pts = p116[tris]
    yc = pts[:, :, 1].mean(1)
    pod = pts[yc <= 10.0]
    tow = pts[yc > 10.0]
    print(f"  draw {zi}: podium(Y<=10)={len(pod)} tris Y=[{pod[:,:,1].min():.2f},{pod[:,:,1].max():.2f}] X=[{pod[:,:,0].min():.2f},{pod[:,:,0].max():.2f}] Z=[{pod[:,:,2].min():.2f},{pod[:,:,2].max():.2f}]")
    if len(tow):
        print(f"          towers(Y>10) ={len(tow)} tris Y=[{tow[:,:,1].min():.2f},{tow[:,:,1].max():.2f}]")
    # Print street-facing wall vertices (min X per Z slice) for podium
    if zi == 0:
        for z0 in range(340, 490, 10):
            m = (pod[:, :, 2].mean(1) >= z0) & (pod[:, :, 2].mean(1) < z0 + 10)
            if m.any():
                ps = pod[m]
                print(f"      Z=[{z0},{z0+10}): {int(m.sum()):4d} tris | X=[{ps[:,:,0].min():.2f},{ps[:,:,0].max():.2f}] Ymax={ps[:,:,1].max():.2f}")
