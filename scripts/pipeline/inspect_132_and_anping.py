"""Quick read-only inspection of #132 Pavilion (`usr_smallpark_pavilion`) & Anping South Arcades (`usr_smallpark_anping_south_arcades_r01`) slots."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]
import numpy as np
from ego import erp, grafik as gfx

ar = erp.open_erp(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34r-fence01-b210-clean-on-r34p-20261209\shantou_n_dev.erp")
by_id = {r.identifier: r for r in ar.resources}

for label, base in [
    ("#132 PAVILION", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion"),
    ("ANPING SOUTH ARCADES R01", "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_anping_south_arcades_r01"),
]:
    print(f"\n=== {label} ===")
    emb = gfx.MaterialBindung.aus_bytes(by_id[base + ".emb?context=default"].data())
    mod = gfx.GfxModell.aus_bytes(by_id[base + ".idf?model"].data())
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    ii = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
    for di, z in enumerate(m0.zeichnungen):
        tn = m0.teilnetze[z.teilnetz]
        sn = m0.materialnamen[tn.material]
        vids = np.unique(ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex)
        pts = pos[vids]
        m_uri = emb.materialien[emb.zuordnung[emb.slots.index(sn)]]
        mat = gfx.Material.aus_bytes(by_id[m_uri].data())
        sh = mat.shader.rsplit("/", 1)[-1]
        texs = dict(mat.texturen())
        df = texs.get("me_diffuseMap", "").rsplit("/", 1)[-1]
        lm = texs.get("me_lightMap", "").rsplit("/", 1)[-1]
        si = dict(mat.konstanten()).get("me_selfIlluminationLevel", (None,))[0]
        print(f"  draw[{di:02d}] slot={sn} tris={z.index_anzahl//3:6d} Y=[{pts[:,1].min():5.2f}..{pts[:,1].max():5.2f}] sh={sh:36s} si={str(si):6s} d={df} lm={lm}")
