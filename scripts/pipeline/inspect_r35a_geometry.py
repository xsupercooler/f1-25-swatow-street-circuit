import sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, licht, pkg

ERP_T = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34t-mip0-vram-on-r34s-20261209/shantou_n_dev.erp"
ZIP_T = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34t-mip0-vram-on-r34s-20261209/shantou_n_dev_city_0.6.0-rc06-r34t-mip0-vram-on-r34s-20261209.zip"
ERP_P = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209/shantou_n_dev.erp"
OUT_PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35a_audit")
OUT_PREV.mkdir(parents=True, exist_ok=True)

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

def dump_tex(tex_name, out_png):
    u = f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{tex_name}.image"
    if u not in by_id:
        print("  MISSING TEX:", u); return
    t = gfx.Textur.aus_ressource(by_id[u], mit_daten=True)
    # Decode inline mip 0 (always available without needing external path)
    img = gt.textur_bild(t)
    img.save(out_png)
    arr = np.asarray(img)
    print(f"  DUMPED {tex_name}: inline=({t.breite}x{t.hoehe}) img={arr.shape} meanRGB={arr[...,:3].mean(axis=(0,1)).round(1).tolist()} max={arr[...,:3].max(axis=(0,1)).tolist()} ext={len(t.extern_mips)}")

print("=== 1) Finding lantern materials & EMBs ===")
for r in ar.resources:
    if r.resource_type == "GfxMaterialRes" and ("lantern" in r.identifier.lower() or "denglong" in r.identifier.lower() or "fixture" in r.identifier.lower()):
        m = gfx.Material.aus_bytes(r.data())
        print("  MAT:", r.identifier.rsplit("/",1)[-1], "|", m.shader.rsplit("/",1)[-1], "|", {k:v.rsplit("/",1)[-1] for k,v in m.texturen().items()})
for r in ar.resources:
    if ".emb" in r.identifier.lower():
        emb = gfx.MaterialBindung.aus_bytes(r.data())
        for sn, mi in zip(emb.slots, emb.zuordnung):
            if any(tok in emb.materialien[mi].lower() for tok in ("lantern", "pavilion_l", "smallpark_sign")):
                print("  EMB:", r.identifier.rsplit("/",1)[-1], "slot", sn, "->", emb.materialien[mi].rsplit("/",1)[-1])

print("\n=== 2) Dumping target textures ===")
for tn in [
    "usr_rc28_b030_shaoshi_d.tif", "usr_rc28_b030_shaoshi_lm.tif",
    "usr_rc28_b030_kaimeiduo_d.tif", "usr_rc28_b030_kaimeiduo_lm.tif",
    "usr_rc03_b210_582929201_07_d.tif", "usr_r34p_b210_07_diotel_lm.tif",
    "usr_smallpark_pavilion_01_d.tif", "usr_smallpark_pavilion_04_d.tif",
    "usr_smallpark_pavilion_05_d.tif", "usr_smallpark_pavilion_06_d.tif",
]:
    dump_tex(tn, OUT_PREV / (tn.replace(".tif", ".png")))

def inspect_uv1_and_geom(label, base_uri, token, slots_filter=None):
    w, _ = get_wmat(token)
    mod = gfx.GfxModell.aus_bytes(by_id[base_uri + ".idf?model"].data())
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m0.vb_kennungen]
    pos = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)
    wpos = (np.hstack([pos, np.ones((len(pos), 1))]) @ w)[:, :3]
    uv0 = np.frombuffer(vbs[2].daten, "<f2").reshape(vbs[2].anzahl, -1).astype(np.float32) if len(vbs) > 2 else None
    uv1 = np.frombuffer(vbs[3].daten, "<f2").reshape(vbs[3].anzahl, -1).astype(np.float32) if len(vbs) > 3 else None
    print(f"\n=== {label} (lods={len(mod.mesh_kennungen)}, vbs={[v.stride for v in vbs]}) ===")
    for di, z in enumerate(m0.zeichnungen):
        if z.index_anzahl == 0: continue
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        if slots_filter and sn not in slots_filter: continue
        tids = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        uverts = np.unique(tids)
        pts = wpos[uverts]
        u1s = f"UV1=[{uv1[uverts,0].min():.3f}..{uv1[uverts,0].max():.3f}, {uv1[uverts,1].min():.3f}..{uv1[uverts,1].max():.3f}]" if uv1 is not None and uv1.shape[1]>=2 else "no-uv1"
        print(f"  draw[{di:02d}] slot={sn} tris={len(tids):5d} X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}] {u1s}")

inspect_uv1_and_geom("B030 Yuemei", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_codex_b3_yuemei575546344_five_visible_r02", "yuemei575546344", {"08", "09"})
inspect_uv1_and_geom("B210 Queen Hotel", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201", "b210_582929201", {"07"})
inspect_uv1_and_geom("Pavilion #132", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion", "usr_smallpark_pavilion")
inspect_uv1_and_geom("Anping South Arcades", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01", "anping_south_arcades_r01")

print("\n=== Inspecting Queen201 draw[25] in r34p vs B210/07 ===")
arp = erp.open_erp(ERP_P)
by_idp = {r.identifier: r for r in arp.resources}
wq, _ = get_wmat("queen_201_streetfront_r02")
wb, _ = get_wmat("b210_582929201")
modb = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
mb0 = gfx.GfxMesh.aus_bytes(by_id[modb.mesh_kennungen[0]].data())
ibb = gfx.GfxPuffer.aus_ressource(by_id[mb0.ib_kennungen[0]]).indizes()
vbb = gfx.GfxPuffer.aus_ressource(by_id[mb0.vb_kennungen[0]])
pb = (np.hstack([np.frombuffer(vbb.daten, "<f4").reshape(vbb.anzahl, 3), np.ones((vbb.anzahl, 1))]) @ wb)[:, :3]
for z in mb0.zeichnungen:
    tn = mb0.teilnetze[z.teilnetz]
    if mb0.materialnamen[tn.material] == "07":
        tids = (ibb[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        b07 = pb[np.unique(tids)]
        print(f"  B210/07 world X=[{b07[:,0].min():.2f},{b07[:,0].max():.2f}] Y=[{b07[:,1].min():.2f},{b07[:,1].max():.2f}] Z=[{b07[:,2].min():.2f},{b07[:,2].max():.2f}]")

modq = gfx.GfxModell.aus_bytes(by_idp["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_queen_201_streetfront_r02.idf?model"].data())
for li in (0, 1):
    mq = gfx.GfxMesh.aus_bytes(by_idp[modq.mesh_kennungen[li]].data())
    ibq = gfx.GfxPuffer.aus_ressource(by_idp[mq.ib_kennungen[0]]).indizes()
    vbq = gfx.GfxPuffer.aus_ressource(by_idp[mq.vb_kennungen[0]])
    pq = (np.hstack([np.frombuffer(vbq.daten, "<f4").reshape(vbq.anzahl, 3), np.ones((vbq.anzahl, 1))]) @ wq)[:, :3]
    for di in (1, 19, 24, 25):
        if di >= len(mq.zeichnungen): continue
        z = mq.zeichnungen[di]; tn = mq.teilnetze[z.teilnetz]; sn = mq.materialnamen[tn.material]
        tids = (ibq[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        pts = pq[np.unique(tids)]
        print(f"  Q201 LOD{li} draw[{di:02d}] slot={sn} tris={len(tids):5d} X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}]")
