"""Use dxc.exe -dumpbin on candidate EA F1 25 emissive/light/window/bulb shaders to find EVERY shader
whose Pixel Shader ACTUALLY reads a real TOD / sun / night / exposure / illumination register!
Uses D-drive `.cache/shantou` scratch (0 bytes residual!)."""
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
SCRATCH = ROOT / ".cache/shantou/dxc_tod_audit"

TARGETS = [
    ("object_opaque", "lightmap_object_opaque"),
    ("object_opaque", "lightmap_object_opaque_windows"),
    ("object_mask", "lightmap_object_mask"),
    ("object_alpha", "lightmap_object_alpha"),
    ("object_auto_illuminate", "object_auto_illuminate"),
    ("bulb", "bulb"),
    ("bulb", "bulb_area"),
    ("bulb", "bulb_emissive"),
    ("bulb", "bulb_alpha"),
    ("bulb", "bulb_opaque"),
    ("lights_animated", "lights_animated"),
    ("lights_animated", "lights_scrolling"),
    ("lights_switchable", "lights_switchable"),
    ("screen_static", "screen_static"),
]

SCRATCH.mkdir(parents=True, exist_ok=True)
try:
    for pkg_name, sh_name in TARGETS:
        erp_p = GAME / "shader_package_2025" / f"{pkg_name}.nefx2.sm51.erp"
        if not erp_p.exists():
            continue
        with erp.open_erp(erp_p) as ar:
            res = next((r for r in ar.resources if r.identifier.endswith(f"/{sh_name}.nefx2")), None)
            if res is None:
                continue
            body = res.data()
        # Find ALL PS chunks (stage == 0) and inspect what scene/TOD/sun/night/light/exposure vars they ACTUALLY load!
        ps_idx = 0
        loaded_vars_all = set()
        cb_map_sample = {}
        for sig in re.finditer(b"DXBC", body):
            i = sig.start()
            size, n = struct.unpack_from("<II", body, i + 24)
            offsets = struct.unpack_from("<" + "I" * n, body, i + 32)
            o = next((o for o in offsets if body[i + o : i + o + 4] == b"DXIL"), None)
            if o is None:
                continue
            stage = struct.unpack_from("<I", body, i + o + 8)[0] >> 16
            if stage != 0:  # PS only
                continue
            ps_idx += 1
            if ps_idx > 3:  # first 3 PS permutations per shader is plenty to catch scene/TOD gating
                break
            tmpf = SCRATCH / "s.dxil"
            tmpf.write_bytes(body[i : i + size])
            out = subprocess.run([str(DXC), "-dumpbin", str(tmpf)], capture_output=True, text=True, check=True).stdout
            lines = out.splitlines()

            # Parse cbuffer variable offsets per cbuffer block!
            cur_cb = None
            cb_vars = {}  # (cb_name) -> {reg_idx: [var_names]}
            cb_slot_to_name = {}
            for l in lines:
                m_cb = re.match(r";\s*cbuffer\s+(\S+)", l)
                if m_cb:
                    cur_cb = m_cb.group(1)
                    cb_vars.setdefault(cur_cb, {})
                    continue
                if cur_cb and l.startswith("; }"):
                    cur_cb = None
                    continue
                if cur_cb:
                    m_f = re.match(r";\s+\S+\s+(\S+);\s*;\s*Offset:\s*(\d+)", l)
                    if m_f:
                        vn, off = m_f.group(1), int(m_f.group(2))
                        cb_vars[cur_cb].setdefault(off // 16, []).append(f"{vn}@{off%16//4}")
                m_bind = re.match(r";\s*(\S+)\s+cbuffer\s+\S+\s+\S+\s+CB(\d+)", l)
                if m_bind:
                    cb_slot_to_name[int(m_bind.group(2))] = m_bind.group(1)

            # Map %handle -> CB slot via createHandle(i8 2, i32 slot, ...)
            handle_to_cb = {}
            for l in lines:
                mh = re.search(r"(%\d+)\s*=\s*call.*dx\.op\.createHandle\(i32 57, i8 2, i32 (\d+),", l)
                if mh:
                    handle_to_cb[mh.group(1)] = int(mh.group(2))
            for l in lines:
                ml = re.search(r"dx\.op\.cbufferLoadLegacy\.\S+\(i32 59, %dx\.types\.Handle (%\d+), i32 (\d+)\)", l)
                if ml:
                    h, reg = ml.group(1), int(ml.group(2))
                    cb_slot = handle_to_cb.get(h)
                    cb_n = cb_slot_to_name.get(cb_slot, f"CB{cb_slot}")
                    for vn in cb_vars.get(cb_n, {}).get(reg, []):
                        loaded_vars_all.add(f"{cb_n}.{vn}")

            # Also check any texture bindings matching exposure / lightmap / lut / tod
            for l in lines:
                if re.match(r";\s*g_\S+\s+texture", l):
                    tname = l.strip("; ").split()[0]
                    if any(w in tname.lower() for w in ("exp", "lum", "light", "tod", "sun", "night", "sky", "rad", "wsm", "emiss")):
                        loaded_vars_all.add(f"TEX:{tname}")

        interesting = sorted(v for v in loaded_vars_all if any(w in v.lower() for w in ("night", "day", "sun", "tod", "time", "illum", "glow", "emiss", "exp", "lum", "wsm", "colour", "color", "bright", "fade", "light", "sky", "env", "self")))
        print(f"\n[{sh_name:32s}] (PS checked={ps_idx}) interesting loaded vars ({len(interesting)}):")
        for v in interesting[:25]:
            print(f"  {v}")
finally:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH, ignore_errors=False)
assert not SCRATCH.exists()
