"""Inspect exact world geometry, submeshes, connected building blocks, and neighbors
for #200 (`usr_rc15_p1_zhongshan_bend.idf`) and #116 (`usr_rc15_p0_zhaoshang_east.idf`) on frozen r33b!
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

targets = [
    "usr_rc15_p1_zhongshan_bend",
    "usr_ag_89_lian_garden_033_bldg",
    "usr_rc03_w7_c03_1069451475",
    "usr_rc15_p0_zhaoshang_east",
    "usr_ag_23_zhaoshang1084",
]


def to_world(pos, ins):
    # Check pkg instance transform
    if hasattr(ins, "matrix") and ins.matrix is not None:
        m = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
        return pos @ m[:3, :3] + m[3, :3]
    if hasattr(ins, "welt_matrix"):
        m = np.asarray(ins.welt_matrix(), dtype=np.float64).reshape(4, 4)
        return pos @ m[:3, :3] + m[3, :3]
    p = np.zeros(3)
    if hasattr(ins, "position"):
        p = np.asarray(ins.position, dtype=np.float64)[:3]
    return pos + p


for r in ar.resources:
    if not r.identifier.endswith(".layer"):
        continue
    try:
        for ins in pkg.lesen(r.data()).instanzen():
            if not ins.modell:
                continue
            if any(t in ins.modell for t in targets):
                base = ins.modell.split("?")[0]
                name = base.rsplit("/", 1)[-1]
                mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
                m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
                vb0 = g.GfxPuffer.aus_ressource(ix[m0.vb_kennungen[0]])
                pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, vb0.stride // 4)[:, :3]
                M = np.asarray(ins.transform, dtype=np.float64).reshape(4, 4) if hasattr(ins, "transform") else None
                wpos = (pos @ M[:3, :3] + M[3, :3]) if M is not None else to_world(pos, ins)
                print(f"\n=== {name} (layer={r.identifier.rsplit('/',1)[-1]}, lods={len(mod.mesh_kennungen)}, draws0={len(m0.zeichnungen)}) ===")
                print(f"  ins attrs: {[a for a in dir(ins) if not a.startswith('_')]}")
                if hasattr(ins, "position"):
                    print(f"  pos={ins.position}, rot={getattr(ins, 'rotation', None)}, scale={getattr(ins, 'scale', None)}")
                print(f"  local min={pos.min(0).round(2).tolist()} max={pos.max(0).round(2).tolist()}")
                print(f"  world min={wpos.min(0).round(2).tolist()} max={wpos.max(0).round(2).tolist()}")
                # Inspect per-draw bounding boxes for rc15 models!
                if "rc15_" in name:
                    ib = g.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]]).indizes()
                    for zi, z in enumerate(m0.zeichnungen):
                        tn = m0.teilnetze[z.teilnetz]
                        ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                        wp = wpos[ids]
                        print(f"    draw {zi}: tris={z.index_anzahl//3:5d} mat={z.material} world_min={wp.min(0).round(2).tolist()} world_max={wp.max(0).round(2).tolist()}")
    except Exception as e:
        print("ERR:", r.identifier, e)
