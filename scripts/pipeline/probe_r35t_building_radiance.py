import sys, json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx, licht, pkg
from r35m_modules.bc6h_io import LAYER_BYTES, decode_layer_mip

ST = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35s-portrait-ab-crewlights-on-r35r-20261209/shantou_n_dev.erp"
ar = erp.ErpFile.open(ST)
f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
L = [decode_layer_mip(f1[i*LAYER_BYTES:(i+1)*LAYER_BYTES], mip_level=2) for i in range(4)]  # 1024^2
print("layer means", [round(float(x.mean()),1) for x in L])
lk = licht.Lichtkarte.aus_bytes(ar.find(licht.LML_RADIANCE_KENNUNG).data())
ent = {e.uid.hex().lower(): e for e in lk.eintraege}
print("LML entries", len(ent))
rows = []
for lay in ["shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"]:
    pk = pkg.lesen(ar.find("eaid://environment_package/tracks/shantou_n_dev/wep/" + lay).data())
    for inst in pk.instanzen():
        uid = str(inst.uniqueid).lower().replace("-", "")
        e = ent.get(uid)
        if e is None or not inst.modell: continue
        base = inst.modell.split("?")[0]
        rv0 = ar.find(base + "?lod=all&vb=0"); rv3 = ar.find(base + "?lod=all&vb=3")
        if rv0 is None or rv3 is None: continue
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv0).daten, "<f4").reshape(-1, 3)
        w = pos @ M[:3, :3] + M[3, :3]
        p3 = gfx.GfxPuffer.aus_ressource(rv3)
        if p3.stride != 8: continue
        uv = np.frombuffer(p3.daten, "<f2").reshape(-1, 4).astype(np.float32)[:, 2:4]
        au = np.clip(e.u + e.groesse * uv[:, 0], 0, 0.9999); av = np.clip(e.v + e.groesse * uv[:, 1], 0, 0.9999)
        s = L[e.schicht][(av * 1024).astype(int), (au * 1024).astype(int)].mean(axis=1)
        hi = (w[:, 1] > 20)
        rows.append(dict(name=inst.name, layer=lay, uid=uid, schicht=e.schicht, h=float(w[:, 1].max()),
                         x=float(w[:, 0].mean()), z=float(w[:, 2].mean()), rad_mean=float(s.mean()), rad_p90=float(np.percentile(s, 90)),
                         rad_hi=float(s[hi].mean()) if hi.any() else 0.0, nv=len(w)))
rows.sort(key=lambda r: -r["rad_hi"])
print("n objects", len(rows))
tall = [r for r in rows if r["h"] > 30]
print("tall >30m:", len(tall))
for r in tall[:60]:
    print(f"  {r['name'][:58]:58s} L{r['schicht']} h={r['h']:5.1f} xz=({r['x']:6.0f},{r['z']:6.0f}) mean={r['rad_mean']:6.1f} p90={r['rad_p90']:6.1f} hi={r['rad_hi']:6.1f}")
import statistics
print("median rad_mean all:", statistics.median([r['rad_mean'] for r in rows]))
json.dump(rows, open(MAINT / "r35t_building_radiance_audit.json", "w"), indent=1)
ar.close()
