"""Compare singapore/abu_dhabi/baku vs shantou_n_dev on *-lights.layer and *-floodlights.layer / *-buildings.layer."""
from __future__ import annotations

from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, pkg

TRACKS_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
SHANTOU_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"

def resolve(lp, v):
    if isinstance(v, pkg.Verweis):
        try:
            return lp.wert(v)
        except Exception:
            return str(v)
    return v

def dump_layer(lbl: str, erp_p: Path, lname: str, max_b: int = 12):
    ar = erp.open_erp(erp_p)
    r = next(x for x in ar.resources if x.identifier.endswith(lname))
    lp = pkg.lesen(r.data())
    print(f"\n================ {lbl} (blocks={len(lp.bloecke)}) ================")
    for bi, b in enumerate(lp.bloecke[:max_b]):
        btyp = resolve(lp, getattr(b, "typ", ""))
        print(f"  Block[{bi}] typ={btyp!r} felder={len(b.felder)}")
        for f in b.felder[:35]:
            fn = resolve(lp, f.name)
            fv = resolve(lp, f.wert)
            if isinstance(fv, (list, tuple)) and len(fv) > 10:
                fv = f"list({len(fv)}): {fv[:6]}..."
            print(f"    .{fn} = {fv!r}")

for lbl, erp_p, lname, mb in (
    ("singapore-lights", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-lights.layer", 17),
    ("abu_dhabi-lights", TRACKS_ROOT / "abu_dhabi/wep/abu_dhabi_common.erp", "abu_dhabi-lights.layer", 17),
    ("baku-lights", TRACKS_ROOT / "baku/wep/baku_common.erp", "baku-lights.layer", 17),
    ("shantou-lights", SHANTOU_ERP, "shantou_n_dev-lights.layer", 17),
    ("singapore-floodlights", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-floodlights.layer", 6),
    ("baku-floodlights", TRACKS_ROOT / "baku/wep/baku_common.erp", "baku-floodlights.layer", 6),
    ("singapore-objects_lights", TRACKS_ROOT / "singapore/wep/singapore_common.erp", "singapore-objects_lights.layer", 6),
):
    dump_layer(lbl, erp_p, lname, mb)
