"""Inspect exact parameter metadata (fragments, constant names, types, byte offsets) of
`object_auto_illuminate.nefx2` AND check whether `bulb_emissive.nefx2` / `lights_animated.nefx2` also gate on `g_skyLights[0].colour`!"""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import struct
import subprocess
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

# 1) Inspect object_auto_illuminate.nefx2.sm51.erp fragments & ALL ASCII strings in fragment 0!
with erp.open_erp(GAME / "shader_package_2025/object_auto_illuminate.nefx2.sm51.erp") as ar:
    for r in ar.resources:
        print(f"Res: {r.resource_type} {r.identifier} frags={len(r.fragments)}")
        for fi, fr in enumerate(r.fragments):
            d = fr.read()
            print(f"  frag[{fi}] name={fr.name} len={len(d)}")
            # Dump strings before DXBC (or across whole frag 0!)
            cut = d.find(b"DXBC")
            chunk = d[:cut] if cut != -1 else d
            words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z_][A-Za-z0-9_./:-]{2,80}", chunk)]
            print(f"    pre-DXBC len={len(chunk)}, words={words[:80]}")

# Also compare with object_opaque.nefx2 frag[0] so we see the EXACT shader param table layout!
with erp.open_erp(GAME / "shader_package_2025/object_opaque.nefx2.sm51.erp") as ar:
    r = next(x for x in ar.resources if x.identifier.endswith("/object_opaque.nefx2"))
    print(f"\nCompare object_opaque.nefx2 frags={len(r.fragments)}")
    for fi, fr in enumerate(r.fragments):
        d = fr.read()
        cut = d.find(b"DXBC")
        chunk = d[:cut] if cut != -1 else d
        words = [w.decode("ascii", "ignore") for w in re.findall(rb"[A-Za-z_][A-Za-z0-9_./:-]{2,80}", chunk)]
        print(f"  frag[{fi}] name={fr.name} len={len(d)} pre-DXBC={len(chunk)} words={words[:40]}")

# Check if shader_package_2025 has a separate `.nefx2` metadata/description ERP!
print("\n=== CHECK ALL FILES IN shader_package_2025 MATCHING auto_illuminate OR common/desc/meta ===")
for p in sorted((GAME / "shader_package_2025").rglob("*")):
    if any(k in p.name.lower() for k in ("auto", "meta", "desc", "common", "mat", "param", "index", "header")):
        print(" ", p.relative_to(GAME / "shader_package_2025"), p.stat().st_size)
