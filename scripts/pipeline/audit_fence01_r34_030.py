"""Inspect Fence Segment 01 (240-541m, 14,328 steel tris bound to alpha mesh + 8,176 wire tris)
and its adjacent fence segments in frozen r34p for Codex R34-030."""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx

R34P_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209/shantou_n_dev.erp"
ar = erp.open_erp(R34P_ERP)
by = {r.identifier: r for r in ar.resources}

fences = sorted(r.identifier for r in ar.resources if r.resource_type == "GfxModelRes" and "fence" in r.identifier.lower())
print(f"Found {len(fences)} fence models:")
for fu in fences[:8]:
    idf = fu.replace("?model", "")
    emb = gfx.MaterialBindung.aus_bytes(by[idf.replace(".idf", ".emb?context=default")].data())
    mod = gfx.GfxModell.aus_bytes(by[fu].data())
    print(f"\n=== {idf.split('/')[-1]} (LODs={len(mod.mesh_kennungen)}) ===")
    for sl in emb.slots:
        mu = emb.material_fuer(sl)
        mat = gfx.Material.aus_bytes(by[mu].data()) if mu in by else None
        print(f"  EMB slot={sl} -> {mu.split('/')[-1]} (shader={Path(mat.shader).name if mat else None}, diff={dict(mat.texturen()).get('me_diffuseMap','').split('/')[-1] if mat else None})")
    for li, mk in enumerate(mod.mesh_kennungen):
        m = gfx.GfxMesh.aus_bytes(by[mk].data())
        print(f"  LOD{li} ({mk.split('/')[-1]}): draws={len(m.zeichnungen)}")
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            sl = m.materialnamen[tn.material]
            print(f"    draw {di}: slot={sl} tris={z.index_anzahl // 3} tn={z.teilnetz} mat_idx={tn.material}")
