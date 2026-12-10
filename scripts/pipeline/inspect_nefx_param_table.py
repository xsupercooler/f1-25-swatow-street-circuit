"""Extract the EXACT `me_*` parameter names, types, defaults, and byte offsets from `object_auto_illuminate.nefx2`
(comparing against `object_opaque.nefx2` so we get 100% exact binary GfxMaterialRes compatibility!)"""
from __future__ import annotations

from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")

for pkg_n, sh_n in (("object_auto_illuminate", "object_auto_illuminate"), ("object_opaque", "object_opaque")):
    with erp.open_erp(GAME / f"shader_package_2025/{pkg_n}.nefx2.sm51.erp") as ar:
        r = next(x for x in ar.resources if x.identifier.endswith(f"/{sh_n}.nefx2"))
        d = r.data()
    # Strip all DXBC blobs to inspect the pure NEFX metadata container!
    pos = 0
    non_dxbc = bytearray()
    for m in re.finditer(b"DXBC", d):
        i = m.start()
        if i < pos:
            continue
        non_dxbc.extend(d[pos:i])
        sz = struct.unpack_from("<I", d, i + 24)[0]
        pos = i + sz
    non_dxbc.extend(d[pos:])
    words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z_][A-Za-z0-9_.]{2,80}", bytes(non_dxbc))]
    print(f"\n=== {sh_n}.nefx2 (total={len(d)}, non-DXBC={len(non_dxbc)}) ===")
    # Print ALL unique words in non-DXBC metadata!
    seen = []
    for w in words:
        if w not in seen:
            seen.append(w)
    print("  ALL metadata strings:", seen)
    # Also search for `me_` anywhere in the ENTIRE file `d`!
    me_any = sorted(set(w.decode("ascii") for w in re.findall(rb"me_[A-Za-z0-9_]+", d)))
    print("  me_* anywhere in file:", me_any)
    # Also check ALL 4-char FourCC chunk tags in `non_dxbc`!
    tags = [w.decode("ascii") for w in re.findall(rb"[A-Z]{4}", bytes(non_dxbc)[:400])]
    print("  FourCC-like tags in first 400B:", tags[:20])
