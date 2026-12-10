import os, sys, struct, re
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
ST_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')

def dump_inst(pk, b, ind=4):
    def show(bl, i):
        for fl in bl.felder:
            fn = str(pk.wert(fl.name)) if hasattr(fl.name, 'typ') else str(fl.name)
            try: val = pk.wert(fl.wert)
            except Exception: val = fl.wert
            if hasattr(val, 'felder'):
                print(' '*i + f"{fn}:")
                show(val, i+2)
            else:
                print(' '*i + f"{fn} = {repr(val)[:140]}")
    show(b, ind)

print("=== 1. CHECK GlobalProbe IN SINGAPORE, ZANDVOORT, MONZA, BAHRAIN, BAKU vs SHANTOU ===")
for trk in ['singapore', 'zandvoort', 'monza', 'bahrain', 'baku']:
    p = F1_ROOT / f'environment_package\\tracks\\{trk}\\wep\\{trk}_common.erp'
    ar = erp.ErpFile.open(p)
    r = next((x for x in ar.resources if x.identifier.endswith('-lightprobes.layer')), None)
    if r:
        pk = pkg.lesen(r.data())
        insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
        g = [ref.ziel for ref in insts if 'global' in str(pk.wert(pk.feld(ref.ziel, 'name').wert)).lower() or 'fallback' in str(pk.wert(pk.feld(ref.ziel, 'name').wert)).lower()]
        # Also find max radius probe
        max_r = (-1, None, None)
        for ref in insts:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, 'name').wert))
            ov = pk.feld(b, 'overrides').wert.ziel
            rad = 0.0
            for fl in ov.felder:
                if str(pk.wert(fl.name)) == 'ImageBasedLight':
                    ibl = pk.wert(fl.wert)
                    for sfl in ibl.felder:
                        if str(pk.wert(sfl.name)) == 'radius':
                            rad = float(pk.wert(sfl.wert))
            if rad > max_r[0]:
                max_r = (rad, nm, b)
        print(f"\n[{trk.upper()}] total probes={len(insts)}, named Global={len(g)}, largest radius={max_r[0]} ({max_r[1]})")
        if g:
            dump_inst(pk, g[0], 4)
        elif max_r[2]:
            dump_inst(pk, max_r[2], 4)
    ar.close()

print("\n=== 2. CHECK SHANTOU WorldLightMap & Lights$Skylight vs ZANDVOORT & BAHRAIN ===")
for lbl, p in [
    ('SHANTOU', ST_ERP),
    ('ZANDVOORT', F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp'),
    ('BAHRAIN', F1_ROOT / r'environment_package\tracks\bahrain\wep\bahrain_common.erp'),
]:
    ar = erp.ErpFile.open(p)
    r = next((x for x in ar.resources if x.identifier.endswith('-lights.layer')), None)
    if r:
        pk = pkg.lesen(r.data())
        print(f"\n[{lbl}] {r.identifier.split('/')[-1]}:")
        for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
            b = ref.ziel
            tpl = str(pk.wert(pk.feld(b, 'template').wert))
            if tpl in ('Skylight', 'WorldLightMap'):
                print(f"  * {pk.wert(pk.feld(b, 'name').wert)} ({tpl})")
                dump_inst(pk, b, 4)
    ar.close()

print("\n=== 3. CHECK SHANTOU probes/key0..19_2019.diffuse.dds.image & specular.dds.image RAW BYTES AT SLOT 83 vs SLOT 0 ===")
st = erp.ErpFile.open(ST_ERP)
sgk = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\probes\key_2019.erp')
for nm in ['key0_2019.diffuse.dds.image', 'key10_2019.diffuse.dds.image', 'key19_2019.diffuse.dds.image']:
    sd = next(r for r in st.resources if r.identifier.endswith(nm)).data()[40:]
    gd = next(r for r in sgk.resources if r.identifier.endswith(nm)).data()[40:]
    # 129024 bytes = 84 probes * 6 faces * 256 bytes (16x16 BC6H = 16 blocks * 16 bytes = 256 bytes/face)
    per_probe = len(sd) // 84
    st_s0 = sd[0:per_probe]
    st_s83 = sd[83*per_probe:84*per_probe]
    sg_s15 = gd[15*per_probe:16*per_probe] # Singapore GlobalProbe slot=15
    print(f"  {nm}: per_probe={per_probe}B | ST slot0 nonzero={(np.frombuffer(st_s0, np.uint8)!=0).mean():.3f} head={st_s0[:16].hex()} | ST slot83 nonzero={(np.frombuffer(st_s83, np.uint8)!=0).mean():.3f} head={st_s83[:16].hex()} | SG slot15 nonzero={(np.frombuffer(sg_s15, np.uint8)!=0).mean():.3f} head={sg_s15[:16].hex()}")
    print(f"    ST slot0 == SG slot0? {sd[:per_probe] == gd[:per_probe]} | ST == SG overall? {sd == gd}")

print("\n=== 4. CHECK SHANTOU WorldLightMap TEXTURE PIXELS ===")
r_wlm = next((r for r in st.resources if 'world_space_light_map' in r.identifier.lower()), None)
if r_wlm:
    print(f"  Found WLM tex: {r_wlm.identifier} ({r_wlm.resource_type}, {len(r_wlm.data())}B)")
for r in st.resources:
    if 'world' in r.identifier.lower() and ('light' in r.identifier.lower() or 'wlm' in r.identifier.lower()):
        print(f"  Match: {r.identifier} ({r.resource_type}, {len(r.data())}B)")

st.close(); sgk.close()
