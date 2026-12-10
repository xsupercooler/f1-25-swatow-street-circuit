import sys, struct
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]
from ego import erp, grafik as gfx

ar30 = erp.open_erp(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r30c-20261209\shantou_n_dev.erp")
ar31 = erp.open_erp(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r31-stream-ab-20261209\shantou_n_dev.erp")
m30 = {r.identifier: r for r in ar30.resources}
m31 = {r.identifier: r for r in ar31.resources}

print("=== 6 GENUINE WORKING EA NATIVE STREAMED TEXTURES IN r30c ===")
cnt = 0
for r in ar30.resources:
    if r.resource_type != "GfxSurfaceRes":
        continue
    t = gfx.Textur.aus_ressource(r)
    if t.extern_mips and t.format in (52, 54, 70):
        srv_id = r.identifier[:-6] if r.identifier.endswith(".image") else None
        srv = m30.get(srv_id)
        f0 = r.fragments[0].read()
        f2 = r.fragments[2].read() if len(r.fragments) > 2 else b""
        srv_raw = srv.data() if srv else b""
        print(f"EA: {r.identifier}")
        print(f"  frags={[(f.name, len(f.read()), f.compression) for f in r.fragments]}")
        print(f"  f0(40B)={struct.unpack('<10I', f0)}")
        print(f"  tex: w={t.breite} h={t.hoehe} mips={t.mips} flags={t.flags} fmt={t.format} ext_cnt={len(t.extern_mips)} pfad={t.extern_pfad}")
        print(f"  ext: {[(e.flag, e.codec, e.offset, e.gepackt, e.entpackt) for e in t.extern_mips[:3]]}")
        print(f"  f2_head={f2[:24].hex()} f2_tail={f2[-24:].hex()}")
        if srv_raw:
            print(f"  SRV({len(srv_raw)}B)={struct.unpack('<' + str(len(srv_raw)//4) + 'I', srv_raw[:len(srv_raw)//4*4])}")
        cnt += 1
        if cnt >= 6:
            break

print("\n=== 3 OUR GENERATED r31-stream-ab TEXTURES (BEFORE vs AFTER) ===")
cnt = 0
for r in ar31.resources:
    if r.resource_type != "GfxSurfaceRes":
        continue
    t = gfx.Textur.aus_ressource(r)
    if t.extern_pfad and "shantou_n_dev/mipmaps/" in t.extern_pfad:
        r0 = m30[r.identifier]
        srv_id = r.identifier[:-6]
        srv0 = m30.get(srv_id)
        srv1 = m31.get(srv_id)
        f0_0 = r0.fragments[0].read()
        f0_1 = r.fragments[0].read()
        f2_1 = r.fragments[2].read() if len(r.fragments) > 2 else b""
        print(f"R31: {r.identifier}")
        print(f"  BEFORE frags={[(f.name, len(f.read()), f.compression) for f in r0.fragments]} f0={struct.unpack('<10I', f0_0)}")
        print(f"  AFTER  frags={[(f.name, len(f.read()), f.compression) for f in r.fragments]} f0={struct.unpack('<10I', f0_1)}")
        print(f"  tex: w={t.breite} h={t.hoehe} mips={t.mips} flags={t.flags} fmt={t.format} ext_cnt={len(t.extern_mips)} pfad={t.extern_pfad}")
        print(f"  ext: {[(e.flag, e.codec, e.offset, e.gepackt, e.entpackt) for e in t.extern_mips[:3]]}")
        print(f"  f2_tail={f2_1[-24:].hex()}")
        if srv0 and srv1:
            s0 = srv0.data(); s1 = srv1.data()
            print(f"  SRV BEFORE={struct.unpack('<' + str(len(s0)//4) + 'I', s0[:len(s0)//4*4])}")
            print(f"  SRV AFTER ={struct.unpack('<' + str(len(s1)//4) + 'I', s1[:len(s1)//4*4])}")
        cnt += 1
        if cnt >= 3:
            break
