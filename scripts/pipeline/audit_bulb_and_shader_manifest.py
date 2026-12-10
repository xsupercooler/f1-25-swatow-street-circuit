"""1) Check `shader_package_2025` for any manifest/index ERP & check `game_package` for `object_auto_illuminate`.
2) Disassemble official shipped `bulb.nefx2`, `bulb_area.nefx2`, `bulb_emissive.nefx2`, `bulb_opaque.nefx2` PS chunks
   to see EXACTLY how official EA tracks (Singapore / Abu Dhabi / Bahrain / Las Vegas) gate emissive bulbs/signs by time of day!"""
import glob
import struct
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]
from ego import erp

ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
SH_DIR = ROOT / "shader_package_2025"
dxc = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe"))[-1]
tmp = Path(r"D:\Codex\RacingGame\.cache\shantou\tmp_bulb.dxbc")
tmp.parent.mkdir(parents=True, exist_ok=True)

# 1) Check non-sm51 files in shader_package_2025 + check game_package for shader names
print("=== Non-sm51 files in shader_package_2025 ===")
for p in sorted(SH_DIR.iterdir()):
    if ".sm51" not in p.name:
        print(" ", p.name, p.stat().st_size)

# 2) Disassemble bulb_emissive.nefx2 & bulb.nefx2 chunk 1 (pre_forward_plus_ps) + chunk 2 (if gbuffer)
ar_b = erp.open_erp(SH_DIR / "bulb.nefx2.sm51.erp")
for r in ar_b.resources:
    rshort = r.identifier.rsplit("/", 1)[-1]
    if rshort not in ("bulb.nefx2", "bulb_emissive.nefx2", "bulb_opaque.nefx2"):
        continue
    data = bytes(r.fragments[0].read())
    print(f"\n=== {rshort} ===")
    i = 0; c = 0
    while True:
        j = data.find(b"DXBC", i)
        if j < 0: break
        sz = struct.unpack_from("<I", data, j + 24)[0]
        tmp.write_bytes(data[j : j + sz])
        out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
        ep = next((ln.strip() for ln in out.splitlines() if "define void @" in ln), "?")
        kind = "VS" if "Vertex Shader" in out else "PS"
        print(f"  chunk {c:2d}: {kind} {ep}")
        if kind == "PS" and c in (1, 2):
            idx = next(k for k, l in enumerate(out.splitlines()) if "define void @" in l)
            for ln in out.splitlines()[idx : idx + 115]:
                if ln.strip().startswith("declare "): break
                print("   ", ln)
        c += 1; i = j + 4

tmp.unlink(missing_ok=True)
