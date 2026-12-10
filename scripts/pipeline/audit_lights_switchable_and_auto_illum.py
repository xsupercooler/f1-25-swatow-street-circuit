"""1) Disassemble `lights_switchable_wsm.nefx2` chunk 2 (gbuffer_export_ps) to see exact `g_scene.illuminationLevel` (cb4[330].x) math!
2) Search ALL official F1 25 ERPs (excluding shantou_n_dev) for `lights_switchable` real `.material` instances!
3) Check `object_auto_illuminate.nefx2` VS & PS chunk 2 + `PerMaterial` heap index offsets to diagnose WHY `E0/E1/E2/E+` rendered dark in r34k4!"""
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
tmp = Path(r"D:\Codex\RacingGame\.cache\shantou\tmp_sw.dxbc")
tmp.parent.mkdir(parents=True, exist_ok=True)

# 1) Disassemble lights_switchable_wsm.nefx2 chunk 2 (gbuffer_export_ps)
ar_sw = erp.open_erp(SH_DIR / "lights_switchable.nefx2.sm51.erp")
print("=== lights_switchable.nefx2.sm51.erp resources ===")
for r in ar_sw.resources:
    print(" ", r.identifier)
    data = bytes(r.fragments[0].read())
    i = 0; c = 0
    while True:
        j = data.find(b"DXBC", i)
        if j < 0: break
        sz = struct.unpack_from("<I", data, j + 24)[0]
        tmp.write_bytes(data[j : j + sz])
        out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
        if c == 2 and "gbuffer_export_ps" in out:
            print(f"--- {r.identifier} chunk 2 gbuffer_export_ps (key lines) ---")
            for ln in out.splitlines():
                if any(k in ln for k in ("rawBufferLoad", "cbufferLoadLegacy", "i32 330", "createHandleFromHeap", "sample", "storeOutput", "SV_Target", "fmul", "fadd", "legacyF32ToF16")):
                    if "cbufferLoadLegacy" in ln and "i32 330" not in ln: continue
                    print(" ", ln)
        c += 1; i = j + 4

# 2) Search official F1 25 track ERPs for `lights_switchable`!
print("\n=== OFFICIAL TRACK ERPs USING lights_switchable ===")
hits = []
for p in sorted(glob.glob(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\*\wep\*_common.erp")):
    if "shantou" in p.lower(): continue
    ar = erp.open_erp(p)
    for r in ar.resources:
        if r.resource_type != "GfxMaterialRes": continue
        raw = r.data()
        if b"lights_switchable" in raw:
            m = gfx.Material.aus_bytes(raw)
            hits.append((Path(p).name, r.identifier, m))
            if len(hits) <= 5:
                print(f"  HIT {Path(p).name} :: {r.identifier}")
                print("    shader:", m.shader, "puffer:", m.puffer)
                for pa in m.parameter: print("   ", pa)
print("Total official lights_switchable materials:", len(hits))

# 3) Check WHY object_auto_illuminate rendered black in r34k4: inspect VS chunk 1 (gbuffer VS!) AND PS chunk 2!
ar_ai = erp.open_erp(SH_DIR / "object_auto_illuminate.nefx2.sm51.erp")
data_ai = bytes(ar_ai.resources[0].fragments[0].read())
i = 0; c = 0
print("\n=== object_auto_illuminate.nefx2 ALL CHUNKS ===")
while True:
    j = data_ai.find(b"DXBC", i)
    if j < 0: break
    sz = struct.unpack_from("<I", data_ai, j + 24)[0]
    tmp.write_bytes(data_ai[j : j + sz])
    out = subprocess.check_output([dxc, "-dumpbin", str(tmp)], text=True, stderr=subprocess.STDOUT)
    ep = next((ln.strip() for ln in out.splitlines() if "define void @" in ln), "?")
    kind = "VS" if "Vertex Shader" in out else "PS"
    print(f"  chunk {c:2d}: {kind} {ep}")
    if c in (1, 2):
        for ln in out.splitlines():
            if any(k in ln for k in ("Input signature", "POSITION", "NORMAL", "TANGENT", "TEXCOORD", "UV0", "rawBufferLoad", "createHandleFromHeap", "sample", "storeOutput")):
                print("   ", ln)
    c += 1; i = j + 4
tmp.unlink(missing_ok=True)
