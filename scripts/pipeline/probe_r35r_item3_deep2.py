import os, sys, struct, re
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
ST_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')
SG_ERP = F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp'
ZV_ERP = F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp'
OFF_TOD = F1_ROOT / r'environment_package\second_world\race_day_interview_pitlane_common.erp'
RTT_POD = F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp'

def show_block(pk, bl, ind=4):
    for fl in bl.felder:
        fn = str(pk.wert(fl.name)) if hasattr(fl.name, 'typ') else str(fl.name)
        try:
            val = pk.wert(fl.wert)
        except Exception:
            val = fl.wert
        if hasattr(val, 'felder'):
            print(' '*ind + f"{fn}:")
            show_block(pk, val, ind+2)
        elif hasattr(val, 'werte'):
            arr = []
            for x in val.werte[:16]:
                try: arr.append(pk.wert(x))
                except Exception: arr.append(x)
            print(' '*ind + f"{fn} = {arr}")
        else:
            print(' '*ind + f"{fn} = {repr(val)[:140]}")

print("=== 1. COMPARE timeofday.layer, postprocess.layer, fog.layer, sky.layer (SHANTOU vs SINGAPORE vs ZANDVOORT) ===")
for layer_sfx in ['timeofday.layer', 'postprocess.layer', 'fog.layer', 'sky.layer']:
    print(f"\n--- LAYER: *{layer_sfx} ---")
    for lbl, p in [('SHANTOU', ST_ERP), ('SINGAPORE', SG_ERP), ('ZANDVOORT', ZV_ERP)]:
        ar = erp.ErpFile.open(p)
        r = next((x for x in ar.resources if x.identifier.endswith(layer_sfx)), None)
        if not r:
            print(f"  [{lbl}] MISSING")
            ar.close()
            continue
        pk = pkg.lesen(r.data())
        insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
        print(f"  [{lbl}] {r.identifier.split('/')[-1]} ({len(insts)} instances):")
        for ref in insts:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, 'name').wert))
            tpl = str(pk.wert(pk.feld(b, 'template').wert))
            print(f"    * {nm} ({tpl})")
            show_block(pk, b, 6)
        ar.close()

print("\n=== 2. CHECK SPOTLIGHT AXIS CONVENTION IN rtt_podium.erp vs Spot_R35P_RTT_* ===")
for lbl, p, lsub, names in [
    ('RTT_PODIUM', RTT_POD, '', ['DriverLighting$front_01', 'DriverLighting$right_01', 'DriverLighting$left_01', 'DriverLighting$down_01', 'ZonePositions$DriverPosition', 'animation$rtt_podium_Driver_Default_Head']),
    ('SHANTOU_RTT', ST_ERP, '', ['Lights$Spot_R35P_RTT_Key', 'Lights$Spot_R35P_RTT_Fill', 'Lights$Spot_R35P_RTT_Rim', 'podium$rtt_placement', 'podium$tunnel_rtt_Driver_Default_Head']),
]:
    ar = erp.ErpFile.open(p)
    print(f"\n[{lbl}] transforms:")
    for r in ar.resources:
        if r.identifier.endswith('.layer'):
            pk = pkg.lesen(r.data())
            for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
                b = ref.ziel
                nm = str(pk.wert(pk.feld(b, 'name').wert))
                if nm in names:
                    ov = pk.feld(b, 'overrides').wert.ziel
                    mat = None
                    for fl in ov.felder:
                        if str(pk.wert(fl.name)) == 'WorldObject':
                            wo = pk.wert(fl.wert)
                            for wfl in wo.felder:
                                if str(pk.wert(wfl.name)) == 'transform':
                                    mat = pk.wert(wfl.wert)
                    if mat:
                        print(f"  {nm}:")
                        print(f"    X={mat[0:3]}  Y={mat[4:7]}  Z={mat[8:11]}  POS={mat[12:15]}")
                    else:
                        print(f"  {nm}: no WorldObject.transform (defaults to origin 0,0,0)")
    ar.close()

print("\n=== 3. COMPARE IBLConfig (config_diffuse_2019.ibl / config_specular_2019.ibl) SHANTOU vs SINGAPORE ===")
st = erp.ErpFile.open(ST_ERP)
for nm in ['config_diffuse_2019.ibl', 'config_specular_2019.ibl']:
    r = next((x for x in st.resources if x.identifier.endswith(nm)), None)
    if r:
        d = r.data()
        print(f"  SHANTOU {r.identifier} ({len(d)}B) head={d[:64]}")
        strs = re.findall(rb'[A-Za-z0-9_./:\-\?=&]{4,}', d)
        print("    strings:", [s.decode('ascii', 'ignore') for s in strs[:30]])
st.close()

sg_key_erps = list((F1_ROOT / r'environment_package\tracks\singapore').rglob('*.erp'))
print(f"\nSingapore ERPs ({len(sg_key_erps)}):")
for p in sorted(sg_key_erps):
    print(f"  {p.relative_to(F1_ROOT)} ({p.stat().st_size}B)")

sg_key = F1_ROOT / r'environment_package\tracks\singapore\probes\key_2019.erp'
if sg_key.exists():
    ar = erp.ErpFile.open(sg_key)
    print(f"\nSingapore key_2019.erp ({len(ar.resources)} resources):")
    for r in ar.resources:
        print(f"  {r.resource_type:20s} {len(r.data()):9d}B  {r.identifier}")
    ar.close()

print("\n=== 4. CHECK SHANTOU probes/key* RESOURCES IN shantou_n_dev.erp ===")
st = erp.ErpFile.open(ST_ERP)
for r in st.resources:
    if 'probes/' in r.identifier.lower() or 'key0' in r.identifier.lower() or 'key1' in r.identifier.lower():
        print(f"  {r.resource_type:20s} {len(r.data()):9d}B  {r.identifier}")
st.close()

print("\n=== 5. SEARCH Mapeditor-0.6.0 & handoffs FOR rtt / portrait / silhouette / sequence_data / key_2019 ===")
for base in [F125 / 'toolchain' / 'Mapeditor-0.6.0']:
    if not base.exists(): continue
    for p in base.rglob('*.py'):
        txt = p.read_text(encoding='utf-8', errors='replace')
        low = txt.lower()
        if any(k in low for k in ['rtt', 'podium', 'sequence_data', 'ddgi', 'skylight', 'key_2019', 'baked_light']):
            print(f"  MAPEDITOR HIT: {p.relative_to(base)}")
            for ln, line in enumerate(txt.splitlines(), 1):
                if any(k in line.lower() for k in ['rtt', 'podium', 'sequence_data', 'ddgi', 'skylight', 'key_2019', 'baked_light']):
                    print(f"    L{ln}: {line.strip()[:140]}")
