import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg, streckenlogik as SL

ERP_C = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35c-outer-clear-030real-on-r35b-20261209/shantou_n_dev.erp"
ar = erp.open_erp(ERP_C)
by_id = {r.identifier: r for r in ar.resources}

st = SL.lade(ar, "shantou_n_dev")
pm = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pm, axis=0), axis=1))])

# 1) Find all street lamps / gantries near Xinxing Rd s=[430..700m]
m_xx = (cs >= 430.0) & (cs <= 700.0)
xx_pts = pm[m_xx]
xx_cs = cs[m_xx]
print(f"=== Xinxing Rd [430..700m]: X=[{xx_pts[:,0].min():.1f},{xx_pts[:,0].max():.1f}] Z=[{xx_pts[:,2].min():.1f},{xx_pts[:,2].max():.1f}] ===")
for sm in (450.0, 510.0, 565.55, 620.0, 680.0):
    ci = int(np.argmin(np.abs(cs - sm)))
    print(f"  station {sm:.2f}m -> {pm[ci].round(2).tolist()}")

lamps = []
for r in ar.resources:
    if r.resource_type != "WOInstances": continue
    for ins in pkg.lesen(r.data()).instanzen():
        if not ins.modell: continue
        ml = ins.modell.lower()
        if any(k in ml for k in ("light", "lamp", "gantry", "flood", "pole")):
            pos = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
            d2 = np.sum((xx_pts[:, [0, 2]] - pos[[0, 2]][None, :]) ** 2, axis=1)
            mi = int(np.argmin(d2))
            if d2[mi] < 22.0 ** 2:
                lamps.append((float(xx_cs[mi]), float(np.sqrt(d2[mi])), pos.round(2).tolist(), ins.modell.rsplit("/", 1)[-1].split("?")[0]))
lamps.sort()
print(f"Found {len(lamps)} street lamps within 22m of Xinxing [430..700m]:")
for l in lamps[:25]:
    print(" ", l)

# 2) Check Handi hosts near (-102.53, -652.12) & driver@3623.3m
ci_h = int(np.argmin(np.abs(cs - 3623.32)))
print(f"\n=== Handi driver@3623.32m: {pm[ci_h].round(2).tolist()} (target sign: [-102.53, 3.4, -652.12]) ===")
for r in ar.resources:
    if r.resource_type != "WOInstances": continue
    for ins in pkg.lesen(r.data()).instanzen():
        if ins.modell and ("handi_west" in ins.modell.lower() or "handi" in ins.modell.lower()):
            pos = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)[3, :3]
            if np.hypot(pos[0] - (-102.53), pos[2] - (-652.12)) < 90.0:
                print("  Handi host:", ins.modell.rsplit("/", 1)[-1], "pos=", pos.round(2).tolist())
for r in ar.resources:
    if ".emb" in r.identifier.lower() and "handi_west" in r.identifier.lower():
        emb = gfx.MaterialBindung.aus_bytes(r.data())
        print("  handi_west EMB slots:", emb.slots)
        mod = gfx.GfxModell.aus_bytes(by_id[r.identifier.replace(".emb?context=default", ".idf?model")].data())
        for li, mk in enumerate(mod.mesh_kennungen):
            m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
            print(f"  handi_west LOD{li}: draws={len(m.zeichnungen)} vb_strides={[gfx.GfxPuffer.aus_ressource(by_id[k]).stride for k in m.vb_kennungen]}")
