"""Check which official shipped EA F1 25 shaders read `g_scene.illuminationLevel` (cb4[330].x, off=5280)
or `g_scene.nightLightIntensity` (cb4[330].z, off=5288) or `g_skyLights` (t77)!"""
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

SH_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25\shader_package_2025")
dxc = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe"))[-1]
tmp = Path(r"D:\Codex\RacingGame\.cache\shantou\tmp_cb330.dxbc")
tmp.parent.mkdir(parents=True, exist_ok=True)

for fname in (
    "bulb.nefx2.sm51.erp",
    "lights_animated.nefx2.sm51.erp",
    "lights_switchable.nefx2.sm51.erp",
    "object_opaque.nefx2.sm51.erp",
    "object_auto_illuminate.nefx2.sm51.erp",
):
    ar = erp.open_erp(SH_DIR / fname)
    for r in ar.resources:
        rshort = r.identifier.rsplit("/", 1)[-1]
        data = bytes(r.fragments[0].read())
        i = 0; c = 0
        hits = []
        while True:
            j = data.find(b"DXBC", i)
            if j < 0: break
            sz = struct.unpack_from("<I", data, j + 24)[0]
            tmp.write_bytes(data[j : j + sz])
            out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
            if "Pixel Shader" in out:
                lines = out.splitlines()
                ep = next((ln.strip() for ln in lines if "define void @" in ln), "?")
                # Find every cbufferLoadLegacy on reg 330 (offset 5280..5292 -> illuminationLevel / nightLightIntensity!)
                c330 = []
                for idx_l, ln in enumerate(lines):
                    if "cbufferLoadLegacy" in ln and "i32 330)" in ln:
                        c330.append(ln.strip())
                        for nxt in lines[idx_l + 1 : idx_l + 5]:
                            if "extractvalue" in nxt:
                                c330.append("  " + nxt.strip())
                has_sky = "g_skyLights" in out
                if c330 or has_sky:
                    hits.append((c, ep, has_sky, c330[:6]))
            c += 1; i = j + 4
        if hits:
            print(f"\n=== {fname} :: {rshort} ({len(hits)} PS chunks use cb4[330] or t77) ===")
            for c_i, ep, hs, c330 in hits[:4]:
                print(f"  chunk {c_i} {ep} g_skyLights={hs}")
                for l in c330:
                    print("   ", l)
tmp.unlink(missing_ok=True)
