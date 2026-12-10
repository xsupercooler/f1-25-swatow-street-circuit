"""Dump the full DXIL Pixel Shader of `object_auto_illuminate.nefx2` (and check how it uses `g_skyLights`!)
and also inspect `lightmap_object_opaque_windows.nefx2` PS!"""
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
DXC = next(Path(r"C:\Program Files (x86)\Windows Kits\10\bin").glob("*/x64/dxc.exe"))
SCRATCH = ROOT / ".cache/shantou/dxc_autoillum"
OUT_TXT = ROOT / ".cache/shantou/auto_illum_ps.txt"

SCRATCH.mkdir(parents=True, exist_ok=True)
try:
    with erp.open_erp(GAME / "shader_package_2025/object_auto_illuminate.nefx2.sm51.erp") as ar:
        for r in ar.resources:
            print("Resource in object_auto_illuminate:", r.identifier)
        res = next(r for r in ar.resources if r.identifier.endswith("/object_auto_illuminate.nefx2"))
        body = res.data()
    ps_chunks = []
    for sig in re.finditer(b"DXBC", body):
        i = sig.start()
        size, n = struct.unpack_from("<II", body, i + 24)
        offsets = struct.unpack_from("<" + "I" * n, body, i + 32)
        o = next((o for o in offsets if body[i + o : i + o + 4] == b"DXIL"), None)
        if o is None: continue
        stage = struct.unpack_from("<I", body, i + o + 8)[0] >> 16
        if stage != 0: continue
        tmpf = SCRATCH / "s.dxil"
        tmpf.write_bytes(body[i : i + size])
        out = subprocess.run([str(DXC), "-dumpbin", str(tmpf)], capture_output=True, text=True, check=True).stdout
        ps_chunks.append(out)
    print(f"Found {len(ps_chunks)} PS chunks in object_auto_illuminate.nefx2")
    # Print the first PS chunk that actually uses g_skyLights!
    for idx, txt in enumerate(ps_chunks):
        if "g_skyLights" in txt:
            print(f"\n=== PS #{idx} (len={len(txt)} chars) ===")
            # Print resource bindings + material cbuffer + main body
            lines = txt.splitlines()
            in_main = False
            for ln in lines:
                if "cbuffer" in ln or "me_" in ln or "skyLight" in ln.lower() or "sun" in ln.lower() or "night" in ln.lower() or "illum" in ln.lower() or "auto" in ln.lower() or "Resource Bindings" in ln or "g_skyLights" in ln:
                    print(" ", ln)
            # Dump the LLVM IR main() of the first matching PS!
            s_idx = next((k for k, l in enumerate(lines) if "define void @main()" in l), None)
            if s_idx is not None:
                print("\n--- define void @main() ---")
                for ln in lines[s_idx : s_idx + 180]:
                    print(" ", ln)
            break
finally:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH, ignore_errors=False)
assert not SCRATCH.exists()
