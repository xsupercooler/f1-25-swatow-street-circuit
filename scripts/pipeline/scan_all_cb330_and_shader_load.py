"""1) Scan ALL .sm51.erp in shader_package_2025 for `cb4[330].x` (`illuminationLevel`) or `cb4[330].z` (`nightLightIntensity`)!
2) Check `shader_package_2025/object_auto_illuminate.nefx2.sm51.erp` vs `object_opaque.nefx2.sm51.erp`:
   check `F1 25\2025_asset_groups\game_package\` & `singapore_common.erp` to see HOW F1 25 loads `.nefx2.sm51.erp` files!"""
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
tmp = Path(r"D:\Codex\RacingGame\.cache\shantou\tmp_cb330_all.dxbc")
tmp.parent.mkdir(parents=True, exist_ok=True)

# 1) Check ALL .sm51.erp for cb4[330].x (0) or cb4[330].z (2) in ANY PS!
hits = []
for ep_p in sorted(SH_DIR.glob("*.sm51.erp")):
    if "_amd" in ep_p.name: continue
    try: ar = erp.open_erp(ep_p)
    except Exception: continue
    for r in ar.resources:
        data = bytes(r.fragments[0].read())
        i = 0; c = 0
        while True:
            j = data.find(b"DXBC", i)
            if j < 0: break
            sz = struct.unpack_from("<I", data, j + 24)[0]
            tmp.write_bytes(data[j : j + sz])
            out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
            if "Pixel Shader" in out and "i32 330)" in out:
                lines = out.splitlines()
                ep = next((ln.strip() for ln in lines if "define void @" in ln), "?")
                comps = set()
                for k, ln in enumerate(lines):
                    if "cbufferLoadLegacy" in ln and "i32 330)" in ln:
                        for nxt in lines[k + 1 : k + 5]:
                            if "extractvalue" in nxt:
                                comps.add(nxt.strip().split(",")[-1].strip())
                if "0" in comps or "2" in comps:
                    hits.append((ep_p.name, r.identifier.rsplit("/", 1)[-1], c, ep, sorted(comps)))
                    break
            c += 1; i = j + 4
tmp.unlink(missing_ok=True)

print(f"=== ALL EA SHADERS READING g_scene.illuminationLevel (.0) OR nightLightIntensity (.2) ({len(hits)}) ===")
for h in hits:
    print(" ", h)

# 2) Check which of those shaders are ACTUALLY USED by official EA tracks!
hit_names = {h[1] for h in hits}
used_in_tracks = {}
for p in sorted(glob.glob(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\*\wep\*_common.erp")):
    if "shantou" in p.lower(): continue
    raw = Path(p).read_bytes()
    for hn in hit_names:
        if hn.encode("ascii") in raw:
            used_in_tracks.setdefault(hn, []).append(Path(p).name)
print("\n=== OFFICIAL TRACK USAGE OF THOSE SHADERS ===")
for hn, trs in sorted(used_in_tracks.items()):
    print(f"  {hn:44s}: {len(trs)} tracks ({trs[:6]})")
