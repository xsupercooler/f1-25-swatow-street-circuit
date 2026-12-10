import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

r34f_erp = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34f-116uvfix-diotel-20261209\shantou_n_dev.erp"
ar = erp.open_erp(r34f_erp)
by_id = {r.identifier: r for r in ar.resources}

# 1) Inspect #132 Pavilion materials & draws (especially slot 04 vs 02 vs 01 vs 05 vs 06)
pav_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_xiaogongyuan_pavilion_132.idf"
if pav_base + "?model" not in by_id:
    for k in by_id:
        if "pavilion" in k.lower() and k.endswith("?model"):
            pav_base = k[:-6]
            break
print("Pavilion base:", pav_base)
mod = gfx.GfxModell.aus_bytes(by_id[pav_base + "?model"].data())
m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
ii = ib.indizes()
print("VBs:", [(k.split("?")[-1], b.anzahl, b.stride) for k, b in zip(m.vb_kennungen, vbs)])
pos = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, -1)[:, :3]
uv4 = np.frombuffer(vbs[3].daten, "<f4").reshape(vbs[3].anzahl, -1)

print("Material names:", m.materialnamen)
for di, z in enumerate(m.zeichnungen):
    tn = m.teilnetze[z.teilnetz]
    mat_n = m.materialnamen[tn.material]
    ids = (ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    p = pos[ids]
    u = uv4[ids] if ids.max() < len(uv4) else np.zeros((len(ids), 3, 4), dtype=np.float32)
    v0, v1, v2 = p[:, 0], p[:, 1], p[:, 2]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    fn = cross / np.maximum(np.linalg.norm(cross, axis=1, keepdims=True), 1e-8)
    yc = p[:, :, 1].mean(axis=1)
    rc = np.hypot(p[:, :, 0].mean(axis=1), p[:, :, 2].mean(axis=1))
    u1s = f"u1=[{u[:,:,2].min():.3f},{u[:,:,2].max():.3f}] v1=[{u[:,:,3].min():.3f},{u[:,:,3].max():.3f}]" if u.shape[-1] >= 4 else f"uv_cols={u.shape[-1]}"
    print(f"  draw {di}: mat={mat_n:6s} tris={len(ids):6d} area={areas.sum():7.2f} Y=[{yc.min():.2f},{yc.max():.2f}] R=[{rc.min():.2f},{rc.max():.2f}] ny_p50={np.median(fn[:,1]):.3f} {u1s}")

# Check material URIs for pavilion slots
for r in ar.resources:
    if "pavilion" in r.identifier.lower() and r.identifier.endswith(".material"):
        mat = gfx.Material.aus_bytes(r.data())
        print("  MAT:", Path(r.identifier).name, "shader:", mat.shader, "tex:", dict(mat.texturen()))

# 2) Inspect usr_hb_landmass_east_city_west_r02 slot 01 & its world instance position!
lm_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_hb_landmass_east_city_west_r02.idf"
print("\nLandmass:", lm_base, "exists:", (lm_base + "?model") in by_id)
for res in ar.resources:
    if res.identifier.endswith(".layer"):
        lp = pkg.lesen(res.data())
        for ins in lp.instanzen():
            if ins.modell and "usr_hb_landmass_east_city_west_r02" in ins.modell:
                print("  INST:", res.identifier, ins.name, "pos:", ins.position, "rot:", getattr(ins, "rotation", None))

if (lm_base + "?model") in by_id:
    mod2 = gfx.GfxModell.aus_bytes(by_id[lm_base + "?model"].data())
    print("  meshes:", mod2.mesh_kennungen)
    for mk in mod2.mesh_kennungen:
        m2 = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        vbs2 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m2.vb_kennungen]
        ib2 = gfx.GfxPuffer.aus_ressource(by_id[m2.ib_kennungen[0]])
        ii2 = ib2.indizes()
        pos2 = np.frombuffer(vbs2[0].daten, "<f4").reshape(-1, 3)
        print(f"  Mesh {mk}: mats={m2.materialnamen}")
        for di, z in enumerate(m2.zeichnungen):
            tn = m2.teilnetze[z.teilnetz]
            ids = (ii2[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            p = pos2[ids]
            print(f"    draw {di}: mat={m2.materialnamen[tn.material]} tris={len(ids)} X=[{p[:,:,0].min():.1f},{p[:,:,0].max():.1f}] Y=[{p[:,:,1].min():.2f},{p[:,:,1].max():.2f}] Z=[{p[:,:,2].min():.1f},{p[:,:,2].max():.1f}]")
            # Connected components in draw 0 (slot 01) by Y_max > 35m!
            if m2.materialnamen[tn.material] == "01":
                # Find tall tris (Y > 25m)
                tall = p[:, :, 1].max(axis=1) > 25.0
                pt = p[tall]
                print(f"      slot 01 tall(Y>25m) tris={tall.sum()} X=[{pt[:,:,0].min():.1f},{pt[:,:,0].max():.1f}] Y=[{pt[:,:,1].min():.2f},{pt[:,:,1].max():.2f}] Z=[{pt[:,:,2].min():.1f},{pt[:,:,2].max():.1f}]")
