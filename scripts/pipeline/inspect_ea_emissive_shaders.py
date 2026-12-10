"""Inspect official EA F1 25 emissive/day-night shaders (`bulb*`, `lights_animated*`, `object_auto_illuminate`)
and dump real shipped EA `.material` examples from `singapore_common.erp` and `abu_dhabi_common.erp`!"""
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
from ego import erp, grafik as gfx

SH_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25\shader_package_2025")
dxc = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe"))[-1]
tmp = Path(r"D:\Codex\RacingGame\.cache\shantou\tmp_sh_inspect.dxbc")
tmp.parent.mkdir(parents=True, exist_ok=True)

# 1) List ALL shader ERPs containing bulb / light / illum / emiss / window / neon / night
print("=== RELEVANT SHADER ERPS IN shader_package_2025 ===")
for p in sorted(SH_DIR.glob("*.sm51.erp")):
    nm = p.name.lower()
    if any(k in nm for k in ("bulb", "illum", "light", "emiss", "glow", "night", "window", "neon", "sign")):
        print(" ", p.name)

# 2) Dump VS input signature of object_auto_illuminate vs object_opaque + PS globals of bulb* & lights_animated*!
def inspect_shader_erp(fname: str):
    p = SH_DIR / fname
    if not p.exists():
        print("MISSING:", fname)
        return
    ar = erp.open_erp(p)
    print(f"\n=== {fname} ({len(ar.resources)} resources) ===")
    for r in ar.resources:
        rshort = r.identifier.rsplit("/", 1)[-1]
        data = bytes(r.fragments[0].read())
        i = 0; c = 0
        vs_done = False; ps_done = 0
        while True:
            j = data.find(b"DXBC", i)
            if j < 0: break
            sz = struct.unpack_from("<I", data, j + 24)[0]
            tmp.write_bytes(data[j : j + sz])
            out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
            is_vs = "Vertex Shader" in out
            ep = [ln.strip() for ln in out.splitlines() if "define void @" in ln][:1]
            if is_vs and not vs_done:
                vs_done = True
                sig = [ln for ln in out.splitlines() if ln.startswith("; ") and any(t in ln for t in ("POSITION", "NORMAL", "TANGENT", "UV", "COLOR", "TEXCOORD", "Name "))]
                print(f"  [{rshort}] VS chunk {c} {ep}:")
                for s in sig[:12]: print("   ", s)
            elif not is_vs and ps_done < 2:
                ps_done += 1
                has_sky = ("skyLight" in out) or ("t77" in out) or ("g_skyLights" in out)
                # Look for all cbuffer & resource names in comments!
                res_lines = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("; ") and any(k in ln for k in ("cbuffer ", "g_skyLights", "g_track", "g_scene", "PerMaterial", "night", "sun", "tod", "auto", "illum", "emiss", "bulb", "intensity"))]
                print(f"  [{rshort}] PS chunk {c} {ep} has_sky={has_sky}:")
                for rl in res_lines[:18]: print("   ", rl)
            c += 1; i = j + 4

for fn in ("object_auto_illuminate.nefx2.sm51.erp", "bulb.nefx2.sm51.erp", "lights_animated.nefx2.sm51.erp"):
    inspect_shader_erp(fn)
tmp.unlink(missing_ok=True)

# 3) Dump 1 real official EA material from singapore_common.erp for each bulb/lights_animated shader!
ar_sg = erp.open_erp(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp")
seen = set()
print("\n=== OFFICIAL SINGAPORE EMISSIVE MATERIALS ===")
for r in ar_sg.resources:
    if r.resource_type != "GfxMaterialRes": continue
    m = gfx.Material.aus_bytes(r.data())
    if m.shader in seen: continue
    if any(k in m.shader.lower() for k in ("bulb", "lights_animated", "lights_scrolling")):
        seen.add(m.shader)
        print(f"  SHADER: {m.shader}  (from {r.identifier.rsplit('/',1)[-1]})")
        print(f"    puffer={m.puffer}")
        print(f"    konst={dict(m.konstanten())}")
        print(f"    tex={dict(m.texturen())}")
