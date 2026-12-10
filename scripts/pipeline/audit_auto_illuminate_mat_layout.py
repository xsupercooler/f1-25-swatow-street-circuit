"""Verify EVERY g_materialBuffer byte offset read across ALL VS & PS permutations of `object_auto_illuminate.nefx2`
AND dump the exact GfxMaterialRes binary parameter layout of `object_opaque.nefx2` (`B030_MAT01`)."""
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
R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"
SCRATCH = ROOT / ".cache/shantou/dxc_autoillum_all"

# 1) Dump B030_MAT01 (`object_opaque.nefx2`) exact MaterialParameter fields & puffer!
ar = erp.open_erp(R34J_ERP)
m01 = gfx.Material.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_yuemei_575546344_r01_01.material").data())
print(f"=== B030_MAT01 (object_opaque.nefx2) puffer={m01.puffer} werte_len={len(m01.werte)} ===")
for p in m01.parameter:
    print(f"  {p.name:30s} art={p.art} typ=0x{p.typ:x} kl={p.klasse} gr={p.groesse:3d} slot={p.slot:2d} cb_off={p.cb_offset:3d} w_off={p.wert_offset:3d} h_off={p.heap_offset:3d} val={p.wert} tex={p.textur}")

# 2) Disassemble EVERY SINGLE DXBC chunk in object_auto_illuminate.nefx2 and list EVERY g_materialBuffer load!
SCRATCH.mkdir(parents=True, exist_ok=True)
try:
    with erp.open_erp(GAME / "shader_package_2025/object_auto_illuminate.nefx2.sm51.erp") as ar_s:
        body = next(r for r in ar_s.resources if r.identifier.endswith("/object_auto_illuminate.nefx2")).data()
    print(f"\n=== ALL DXBC CHUNKS IN object_auto_illuminate.nefx2 ===")
    for ci, sig in enumerate(re.finditer(b"DXBC", body)):
        i = sig.start()
        size, n = struct.unpack_from("<II", body, i + 24)
        offsets = struct.unpack_from("<" + "I" * n, body, i + 32)
        o = next((o for o in offsets if body[i + o : i + o + 4] == b"DXIL"), None)
        if o is None: continue
        stage = {0: "PS", 1: "VS", 5: "CS"}.get(struct.unpack_from("<I", body, i + o + 8)[0] >> 16, "?")
        tmpf = SCRATCH / "s.dxil"
        tmpf.write_bytes(body[i : i + size])
        out = subprocess.run([str(DXC), "-dumpbin", str(tmpf)], capture_output=True, text=True, check=True).stdout
        lines = out.splitlines()
        entry = next((l.strip() for l in lines if l.startswith("define void @")), "")
        # Find handle bound to t100 (g_materialBuffer)
        t100_h = None
        for l in lines:
            mh = re.search(r"(%\d+)\s*=\s*call.*createHandleFromBinding\(.*i32 100, i32 100", l)
            if mh: t100_h = mh.group(1)
        # Find annotated ByteAddressBuffer handle wrapping t100_h
        bab_h = None
        if t100_h:
            for l in lines:
                ma = re.search(rf"(%\d+)\s*=\s*call.*annotateHandle\(.*%dx\.types\.Handle {re.escape(t100_h)},", l)
                if ma: bab_h = ma.group(1)
        # Find base offset var (cbufferLoadLegacy reg 1 of PerBatch) and all add i32 base, K + rawBufferLoad on bab_h!
        adds = {}
        loads = []
        if bab_h:
            for l in lines:
                m_add = re.search(r"(%\d+)\s*=\s*add i32 (%\d+), (\d+)", l)
                if m_add:
                    adds[m_add.group(1)] = int(m_add.group(3))
                m_ld = re.search(rf"rawBufferLoad\.(\S+)\(i32 139, %dx\.types\.Handle {re.escape(bab_h)}, i32 (%\d+), i32 undef, i8 (\d+)", l)
                if m_ld:
                    tp, var, mask = m_ld.group(1), m_ld.group(2), int(m_ld.group(3))
                    off = adds.get(var, 0)
                    loads.append((off, tp, mask))
        uses_sky = "g_skyLights" in out
        print(f"  chunk {ci:2d} [{stage}] {entry:40s} uses_sky={uses_sky!s:5s} mat_loads={sorted(set(loads))}")
finally:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH, ignore_errors=False)
assert not SCRATCH.exists()
