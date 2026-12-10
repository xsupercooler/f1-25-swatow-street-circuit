import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg
import numpy as np

ERP_T = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34t-mip0-vram-on-r34s-20261209/shantou_n_dev.erp"
ar = erp.open_erp(ERP_T)
by_id = {r.identifier: r for r in ar.resources}

for needle in [
    "usr_smallpark_pavilion",
    "usr_smallpark_anping_south_arcades_r01",
    "usr_rc03_b210_582929201",
    "usr_smallpark_queen_201_streetfront_r02",
    "yuemei575546344",
    "lantern",
]:
    embs = sorted(r.identifier for r in ar.resources if ".emb" in r.identifier.lower() and needle in r.identifier.lower())
    print(f"\n=== {needle} ({len(embs)} EMBs) ===")
    for eu in embs[:6]:
        emb = gfx.MaterialBindung.aus_bytes(by_id[eu].data())
        print("  EMB:", eu)
        for sn, mi in zip(emb.slots, emb.zuordnung):
            mu = emb.materialien[mi]
            m = gfx.Material.aus_bytes(by_id[mu].data()) if mu in by_id else None
            sh = m.shader.rsplit("/", 1)[-1] if m else "EXT"
            si = None
            if m:
                for p in m.parameter:
                    if p.name == "me_selfIlluminationLevel":
                        si = round(struct.unpack_from("<f", m.werte, p.wert_offset)[0], 2)
            tx = {k: v.rsplit("/", 1)[-1] for k, v in (m.texturen().items() if m else [])}
            print(f"    slot {sn}: {mu.rsplit('/', 1)[-1]} | {sh} | si={si} | {tx}")
