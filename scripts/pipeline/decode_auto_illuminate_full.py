"""Decode exact g_scene offsets 5296/5792/5808, g_skyLights struct, material constants, and FULL main() IR
of `object_auto_illuminate.nefx2` AND find real examples of `object_auto_illuminate.nefx2` across ALL 24 official EA tracks!"""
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

from ego import erp, grafik as gfx

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
DXC = next(Path(r"C:\Program Files (x86)\Windows Kits\10\bin").glob("*/x64/dxc.exe"))
SCRATCH = ROOT / ".cache/shantou/dxc_autoillum2"

SCRATCH.mkdir(parents=True, exist_ok=True)
try:
    with erp.open_erp(GAME / "shader_package_2025/object_auto_illuminate.nefx2.sm51.erp") as ar:
        res = next(r for r in ar.resources if r.identifier.endswith("/object_auto_illuminate.nefx2"))
        body = res.data()
    for sig in re.finditer(b"DXBC", body):
        i = sig.start()
        size, n = struct.unpack_from("<II", body, i + 24)
        offsets = struct.unpack_from("<" + "I" * n, body, i + 32)
        o = next((o for o in offsets if body[i + o : i + o + 4] == b"DXIL"), None)
        if o is None: continue
        if (struct.unpack_from("<I", body, i + o + 8)[0] >> 16) != 0: continue
        tmpf = SCRATCH / "s.dxil"
        tmpf.write_bytes(body[i : i + size])
        out = subprocess.run([str(DXC), "-dumpbin", str(tmpf)], capture_output=True, text=True, check=True).stdout
        lines = out.splitlines()
        print("=== g_scene OFFSETS AROUND 5280..5900 & g_skyLights STRUCT & PerBatch ===")
        in_sky = False
        for ln in lines:
            if "Resource bind info for g_skyLights" in ln:
                in_sky = True
            if in_sky:
                print(" ", ln)
                if ln.strip() == "; }":
                    in_sky = False
            m_off = re.search(r"Offset:\s*(\d+)", ln)
            if m_off:
                ov = int(m_off.group(1))
                if (5264 <= ov <= 5328) or (5776 <= ov <= 5888):
                    print("  [g_scene]", ln)
        print("\n=== FULL PS ENTRY BODY OF object_auto_illuminate.nefx2 ===")
        s_idx = next(k for k, l in enumerate(lines) if l.startswith("define void @"))
        for ln in lines[s_idx:]:
            if ln.startswith("declare ") or ln.startswith("attributes "):
                break
            print(" ", ln)
        break
finally:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH, ignore_errors=False)
assert not SCRATCH.exists()

print("\n=== OFFICIAL TRACK MATERIALS USING object_auto_illuminate.nefx2 ===")
TRACKS_ROOT = GAME / "2025_asset_groups/environment_package/tracks"
for td in sorted(TRACKS_ROOT.iterdir()):
    if not td.is_dir(): continue
    for sub in (td / f"{td.name}_common.erp", td / "wep" / f"{td.name}_common.erp", td / "wep" / f"{td.name}_f1.erp"):
        if not sub.exists(): continue
        with erp.open_erp(sub) as ar:
            for r in ar.resources:
                if r.resource_type == "GfxMaterialRes":
                    m = gfx.Material.aus_bytes(r.data())
                    if "object_auto_illuminate" in m.shader:
                        print(f"  [{td.name}/{sub.name}] {r.identifier.split('/')[-1]}")
                        print(f"    const={dict(m.konstanten())}")
                        print(f"    tex={dict(m.texturen())}")
