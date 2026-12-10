"""Exact lookup of Diamond Bridge, Chaoshan Podium, and Layer 3 entries in lightmap_locations_radiance using 'uniqueid'."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35p_audit")
PREV.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
ar = erp.ErpFile.open(ST)

uid_to_nm = {}
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        if ins is None: continue
        for ref in ins.wert.ziel.werte:
            b = ref.ziel
            nm = p.wert(p.feld(b, "name").wert)
            uf = p.feld(b, "uniqueid")
            if uf is not None:
                v = p.wert(uf.wert)
                if isinstance(v, bytes):
                    uid_to_nm[v] = nm

r_rad = ar.find("eaid://ego_package/lightmap_locations_radiance")
lml = licht.Lichtkarte.aus_bytes(r_rad.data())
print(f"uid_to_nm={len(uid_to_nm)}, radiance entries={len(lml.eintraege)}")

for e in lml.eintraege:
    nm = uid_to_nm.get(e.uid, e.uid.hex()[:12])
    if any(k in nm.lower() for k in ["footbridge", "chaoshan_podium", "boai"]):
        print(f"  TARGET: {nm:60s} schicht={e.schicht} g={e.groesse:.4f} u={e.u:.4f} v={e.v:.4f}")

print("\nLayer 3 entries:")
for e in sorted([x for x in lml.eintraege if x.schicht == 3], key=lambda x: (round(x.v,3), round(x.u,3))):
    nm = uid_to_nm.get(e.uid, e.uid.hex()[:12])
    print(f"  {nm:60s} g={e.groesse:.4f} u=[{e.u:.4f},{e.u+e.groesse:.4f}] v=[{e.v:.4f},{e.v+e.groesse:.4f}]")

# Also save Layer 3 radiance image preview AND inspect radiance texture dimensions & layers!
r_tex = ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/textures/lightmap_radiance_d.dds.image")
if r_tex is None:
    r_tex = next((r for r in ar.resources if "radiance" in r.identifier.lower() and r.identifier.endswith(".image")), None)
print(f"\nRadiance texture: {r_tex.identifier if r_tex else None}")
if r_tex:
    t = gfx.Textur.aus_ressource(r_tex)
    print(f"  {t.breite}x{t.hoehe} layers={t.schichten} fmt={t.format} mips={t.mips} ext={t.extern_pfad!r}")
    for li in range(t.schichten):
        arr = licht.schicht_daten(t, li)
        print(f"  Layer {li}: shape={arr.shape} dtype={arr.dtype} p50={np.percentile(arr,50,axis=(0,1)).round(1).tolist()} p95={np.percentile(arr,95,axis=(0,1)).round(1).tolist()} max={arr.max(axis=(0,1)).round(1).tolist()}")
        if li in (0, 3):
            # Tonemap preview
            vis = np.clip(arr / np.maximum(np.percentile(arr, 99.5), 1.0), 0, 1)
            vis = (np.power(vis, 1/2.2) * 255).astype(np.uint8)
            Image.fromarray(vis).save(PREV / f"r35n3_rad_layer{li}.png")
            print(f"    Saved r35n3_rad_layer{li}.png")

# Check lightmap_locations (AO/day?) too just in case!
r_lml = ar.find("eaid://ego_package/lightmap_locations")
lml0 = licht.Lichtkarte.aus_bytes(r_lml.data())
print(f"\nNon-radiance LML ({len(lml0.eintraege)} entries) sample:")
for e in lml0.eintraege[:5]:
    print(f"  {uid_to_nm.get(e.uid, e.uid.hex()[:12]):55s} schicht={e.schicht} g={e.groesse:.4f} u={e.u:.4f} v={e.v:.4f}")

ar.close()
