"""Inspect:
1) How `baked_maps_radiance` Layer 1 quadrants were generated / what UV1 regions correspond to
   neutral/cool-white vs warm-gold vs dark shadow!
2) Current geometry, materials, and UV1 distributions of:
   - usr_smallpark_pavilion.idf (#132)
   - usr_smallpark_department_store.idf (#121 Nansheng)
   - usr_rc03_b210_582929201.idf (#210 Queen Hotel)
   - usr_smallpark_queen_201_streetfront_r02.idf
   - usr_smallpark_anping_south_arcades_r01.idf
   - usr_rc23_smallpark_signboards.idf (existing Xiaogongyuan old signboards!)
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

R34A_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34a-integrated-r33bec-realfrontages-20261209/shantou_n_dev.erp"
ar = erp.open_erp(str(R34A_ERP))
ix = {r.identifier: r for r in ar.resources}

# 1) Check existing models' UV1 distributions
models = [
    "usr_smallpark_pavilion.idf",
    "usr_smallpark_department_store.idf",
    "usr_rc03_b210_582929201.idf",
    "usr_smallpark_queen_201_streetfront_r02.idf",
    "usr_smallpark_anping_south_arcades_r01.idf",
    "usr_rc23_smallpark_signboards.idf",
]

# Get world transform for each model from dressing.layer
inst_map = {}
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        try:
            for ins in pkg.lesen(r.data()).instanzen():
                if ins.modell:
                    nm = ins.modell.split("?")[0].rsplit("/", 1)[-1]
                    if nm in models:
                        inst_map.setdefault(nm, []).append(np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4))
        except Exception:
            pass

for nm in models:
    base = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm}"
    mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
    m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
    vbs = [g.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
    ib = g.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)
    f16 = np.frombuffer(vbs[3].daten, "<f2").reshape(-1, 4) if len(vbs) >= 4 and vbs[3].stride == 8 else None
    M = inst_map.get(nm, [np.eye(4)])[0]
    wpos = pos @ M[:3, :3] + M[3, :3]
    print(f"\n=== {nm} (lods={len(mod.mesh_kennungen)}, draws={len(m0.zeichnungen)}, insts={len(inst_map.get(nm, []))}) ===")
    print(f"  world bbox: min={wpos.min(0).round(2).tolist()} max={wpos.max(0).round(2).tolist()}")
    # Parse matbind materials
    mb_r = ix.get(base.replace("/idf/", "/matbind/").replace(".idf", ".emb?context=default"))
    if mb_r is None:
        mb_r = next((r for r in ar.resources if r.resource_type == "GfxMatBindRes" and nm.replace(".idf", ".emb") in r.identifier), None)
    mats = []
    if mb_r is not None:
        import re
        mats = [x.decode() for x in re.findall(rb"eaid://[A-Za-z0-9_./:?=&+\-]+\.material", mb_r.data())]
    for zi, z in enumerate(m0.zeichnungen[:22]):
        tn = m0.teilnetze[z.teilnetz]
        ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        wp = wpos[ids]
        mn_m = mats[zi].rsplit("/", 1)[-1] if zi < len(mats) else f"slot_{zi}"
        uv1_s = ""
        if f16 is not None:
            u1 = f16[ids, 2]
            v1 = f16[ids, 3]
            uv1_s = f"u1=[{u1.min():.3f},{np.median(u1):.3f},{u1.max():.3f}] v1=[{v1.min():.3f},{np.median(v1):.3f},{v1.max():.3f}]"
        sh_s = ""
        if zi < len(mats) and mats[zi] in ix:
            mo = g.Material.aus_bytes(ix[mats[zi]].data())
            sh_s = mo.shader.rsplit("/", 1)[-1]
            diff = dict(mo.texturen()).get("me_diffuseMap", "").rsplit("/", 1)[-1]
            sh_s += f" d={diff}"
        print(f"  d{zi:02d} ({len(ids)//3:5d}t) {mn_m:40s} Y=[{wp[:,1].min():4.1f},{wp[:,1].max():4.1f}] {uv1_s} | {sh_s}")
