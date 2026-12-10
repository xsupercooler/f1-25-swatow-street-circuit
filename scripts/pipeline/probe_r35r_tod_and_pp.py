"""Compare core_assets overrides, sequence_data TOD, postprocess.layer, and RTT lighting between Official F1 25 and Shantou."""
from __future__ import annotations
import sys
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")

ar = erp.ErpFile.open(ST)
non_trk = [r for r in ar.resources if "/tracks/shantou_n_dev/" not in r.identifier]
by_pfx = {}
for r in non_trk:
    parts = r.identifier.split("/")
    k = "/".join(parts[:5])
    by_pfx.setdefault(k, []).append((r.resource_type, r.identifier.split("/")[-1], len(r.data())))
print(f"=== NON-SHANTOU RESOURCES IN shantou_n_dev.erp ({len(non_trk)}) ===")
for k, v in sorted(by_pfx.items()):
    print(f"  {k} ({len(v)}):", v[:5])

st_tod = {r.identifier: r.data() for r in ar.resources if "sequence_data" in r.identifier}
ar.close()

print("\n=== OFFICIAL F1 25 sequence_data COMPARISON ===")
for ep in GAME.rglob("*.erp"):
    if "tracks\\" in str(ep): continue
    if ep.stat().st_size > 200_000_000: continue
    try:
        raw = ep.read_bytes()
        if b"sequence_data.timeofday.tod" in raw:
            print("  FOUND OFFICIAL TOD IN:", ep.relative_to(GAME))
            a2 = erp.ErpFile.open(ep)
            for r in a2.resources:
                if "sequence_data" in r.identifier:
                    d_off = r.data()
                    d_st = st_tod.get(r.identifier)
                    nm = r.identifier.split("/")[-1]
                    print(f"    {nm}: official={len(d_off)} B, shantou={len(d_st) if d_st else None} B, same={d_off == d_st}")
            a2.close()
    except Exception:
        pass

print("\n=== POSTPROCESS.LAYER DIFF (SG vs ZV vs ST) ===")
for tag, p in [
    ("SG", GAME / r"environment_package\tracks\singapore\wep\singapore_common.erp"),
    ("ZV", GAME / r"environment_package\tracks\zandvoort\wep\zandvoort_common.erp"),
    ("ST", ST),
]:
    a = erp.ErpFile.open(p)
    r = next(rr for rr in a.resources if rr.identifier.endswith("-postprocess.layer"))
    pk = pkg.lesen(r.data())
    for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        ov = pk.feld(b, "overrides").wert.ziel
        pp = pk.feld(ov, "PostProcess").wert.ziel
        d = {str(pk.wert(f.name)): round(float(pk.wert(f.wert)), 4) if isinstance(pk.wert(f.wert), float) else pk.wert(f.wert) for f in pp.felder}
        print(f"  {tag}: {d}")
    a.close()
