import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, licht, pkg

R34J_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34j-reachable-tex-stream-on-r34i-20261209\shantou_n_dev.erp")
ar = erp.open_erp(R34J_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1) Inspect #030 (usr_codex_b3_yuemei575546344_five_visible_r02.idf) & its material slot 08 & LML entry!
b030_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02.idf"
mod030 = gfx.GfxModell.aus_bytes(by_id[b030_base + "?model"].data())
m030 = gfx.GfxMesh.aus_bytes(by_id[mod030.mesh_kennungen[0]].data())
vbs030 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m030.vb_kennungen]
ib030 = gfx.GfxPuffer.aus_ressource(by_id[m030.ib_kennungen[0]]).indizes()
pos030 = np.frombuffer(vbs030[0].daten, "<f4").reshape(vbs030[0].anzahl, 3)
print("#030 VBs:", [(k.split("?")[-1], b.anzahl, b.stride) for k, b in zip(m030.vb_kennungen, vbs030)])
print("#030 mats:", m030.materialnamen)
for di, z in enumerate(m030.zeichnungen):
    tn = m030.teilnetze[z.teilnetz]
    mn = m030.materialnamen[tn.material]
    if mn in ("08", "09"):
        ids = (ib030[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos030[ids]
        print(f"  #030 draw {di} mat={mn}: tris={len(ids)} X=[{p[:,:,0].min():.2f},{p[:,:,0].max():.2f}] Y=[{p[:,:,1].min():.2f},{p[:,:,1].max():.2f}] Z=[{p[:,:,2].min():.2f},{p[:,:,2].max():.2f}] stroeme={tn.stroeme[:tn.strom_anzahl]}")

# Find #030 instance & LML entry
lml = licht.Lichtkarte.aus_bytes(by_id[licht.LML_RADIANCE_KENNUNG].data())
lml_map = {e.uid.hex(): (e.schicht, round(e.groesse, 3), round(e.u, 3), round(e.v, 3)) for e in getattr(lml, "eintraege", [])}
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and "yuemei575546344" in ins.modell:
                print("  #030 INST:", Path(r.identifier).name, ins.name, "pos:", ins.position, "uid:", ins.uniqueid, "LML:", lml_map.get(ins.uniqueid))

# Check #030-08 material details
m08 = gfx.Material.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_08.material"].data())
print("  #030-08 shader:", m08.shader)
print("  #030-08 tex:", dict(m08.texturen()))
print("  #030-08 consts:", {k: v for k, v in dict(m08.konstanten()).items() if "HeapIndex" not in k})

# 2) Inspect #116 (usr_rc15_p0_zhaoshang_east.idf) 1F bays & driver-visible street face (5359m / 5387m)!
b116_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
mod116 = gfx.GfxModell.aus_bytes(by_id[b116_base + "?model"].data())
m116 = gfx.GfxMesh.aus_bytes(by_id[mod116.mesh_kennungen[0]].data())
vbs116 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m116.vb_kennungen]
ib116 = gfx.GfxPuffer.aus_ressource(by_id[m116.ib_kennungen[0]]).indizes()
pos116 = np.frombuffer(vbs116[0].daten, "<f4").reshape(vbs116[0].anzahl, 3)
print("\n#116 VBs:", [(k.split("?")[-1], b.anzahl, b.stride) for k, b in zip(m116.vb_kennungen, vbs116)])
print("#116 mats:", m116.materialnamen)
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and "zhaoshang_east" in ins.modell:
                print("  #116 INST:", Path(r.identifier).name, ins.name, "pos:", ins.position, "uid:", ins.uniqueid, "LML:", lml_map.get(ins.uniqueid))

# Check 1F window bays in draw 1 (Y < 4.8m) to locate exact lintel fascia band!
z1 = m116.zeichnungen[1]
tn1 = m116.teilnetze[z1.teilnetz]
ids1 = (ib116[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
p1 = pos116[ids1]
ym = p1[:, :, 1].mean(axis=1)
low1f = ym < 4.5
p1f = p1[low1f]
# Group 1F bays by unique horizontal center/normal
v0, v1, v2 = p1f[:, 0], p1f[:, 1], p1f[:, 2]
fn = np.cross(v1 - v0, v2 - v0)
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-8)
print(f"  #116 draw 1 1F tris (Y<4.5m): {low1f.sum()}, Y=[{p1f[:,:,1].min():.2f}, {p1f[:,:,1].max():.2f}], X=[{p1f[:,:,0].min():.1f},{p1f[:,:,0].max():.1f}], Z=[{p1f[:,:,2].min():.1f},{p1f[:,:,2].max():.1f}]")
mid2f = (ym >= 4.5) & (ym < 10.0)
p2f = p1[mid2f]
print(f"  #116 draw 1 2F tris (4.5..10m): {mid2f.sum()}, Y=[{p2f[:,:,1].min():.2f}, {p2f[:,:,1].max():.2f}]")
