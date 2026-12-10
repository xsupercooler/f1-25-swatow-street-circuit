import os, sys, struct, re, json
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

print("=== 1. CHECK singapore\\singapore_common.erp (root, NOT wep/) ===")
sg_root = F1_ROOT / r'environment_package\tracks\singapore\singapore_common.erp'
ar = erp.ErpFile.open(sg_root)
print(f"singapore_common.erp (root): {len(ar.resources)} resources")
for r in ar.resources:
    print(f"  {r.resource_type:22s} {len(r.data()):9d}B  {r.identifier}")
ar.close()

print("\n=== 2. COMPARE config.ddgi (SHANTOU vs SINGAPORE vs ZANDVOORT) ===")
st = erp.ErpFile.open(ST_ERP)
r_st_ddgi = next(r for r in st.resources if r.resource_type == 'DDGIRes')
print("[SHANTOU DDGIRes]:")
print(r_st_ddgi.data().decode('utf-8', errors='replace'))

for trk in ['singapore', 'zandvoort']:
    p = F1_ROOT / f'environment_package\\tracks\\{trk}\\probes\\config.ddgi.erp'
    if p.exists():
        ar = erp.ErpFile.open(p)
        r = next((x for x in ar.resources if x.resource_type == 'DDGIRes'), None)
        if r:
            print(f"\n[{trk.upper()} DDGIRes]:")
            print(r.data().decode('utf-8', errors='replace')[:1800])
        ar.close()

print("\n=== 3. COMPARE IBLConfig XML (SHANTOU vs SINGAPORE) & CHECK PROBE NAME MATCHING ===")
r_st_ibl = next(r for r in st.resources if r.identifier.endswith('config_diffuse_2019.ibl'))
st_ibl_txt = r_st_ibl.data().decode('utf-8', errors='replace')
print("[SHANTOU config_diffuse_2019.ibl] head & tail:")
print(st_ibl_txt[:600])
print("...")
print(st_ibl_txt[-400:])

# Check exact names in shantou_n_dev-lightprobes.layer vs config_diffuse_2019.ibl
r_lp = next(r for r in st.resources if r.identifier.endswith('shantou_n_dev-lightprobes.layer'))
pk = pkg.lesen(r_lp.data())
lp_names = []
for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
    b = ref.ziel
    nm = str(pk.wert(pk.feld(b, 'name').wert))
    tpl = str(pk.wert(pk.feld(b, 'template').wert))
    lp_names.append((nm, tpl))
print(f"\nSHANTOU lightprobes.layer instances: {len(lp_names)}")
print("  first 5:", lp_names[:5])
print("  last 5:", lp_names[-5:])
xml_names = re.findall(r'name="([^"]+)"', st_ibl_txt)
print(f"  IBLConfig XML probe names: {len(xml_names)}, first 3={xml_names[:3]}, last 3={xml_names[-3:]}")
lp_name_set = {x[0] for x in lp_names}
missing_in_layer = [n for n in xml_names if n not in lp_name_set]
missing_in_xml = [n for n, t in lp_names if n not in set(xml_names)]
print(f"  In XML but NOT in lightprobes.layer: {len(missing_in_layer)} -> {missing_in_layer[:5]}")
print(f"  In lightprobes.layer but NOT in XML: {len(missing_in_xml)} -> {missing_in_xml[:5]}")

# Compare with Singapore's config_diffuse_2019.ibl and singapore-lightprobes.layer!
sg_k = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\probes\key_2019.erp')
r_sg_ibl = next(r for r in sg_k.resources if r.identifier.endswith('config_diffuse_2019.ibl'))
print("\n[SINGAPORE config_diffuse_2019.ibl] head:")
print(r_sg_ibl.data().decode('utf-8', errors='replace')[:700])
sg_k.close()

sg_w = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp')
r_sg_lp = next(r for r in sg_w.resources if r.identifier.endswith('singapore-lightprobes.layer'))
pk_sg = pkg.lesen(r_sg_lp.data())
sg_lp_insts = pk_sg.feld(pk_sg.wurzel.ziel, 'instances').wert.ziel.werte
print(f"\nSINGAPORE lightprobes.layer instances: {len(sg_lp_insts)}")
for ref in sg_lp_insts[:3]:
    b = ref.ziel
    print("  SG LP:", pk_sg.wert(pk_sg.feld(b, 'name').wert), pk_sg.wert(pk_sg.feld(b, 'template').wert))
# Print last 2 of Shantou lightprobes (including Shantou_IBL_83!)
print("\nSHANTOU lightprobes.layer last 2 FULL DUMP:")
def show_b(pk, bl, ind=4):
    for fl in bl.felder:
        fn = str(pk.wert(fl.name)) if hasattr(fl.name, 'typ') else str(fl.name)
        try: val = pk.wert(fl.wert)
        except Exception: val = fl.wert
        if hasattr(val, 'felder'):
            print(' '*ind + f"{fn}:")
            show_b(pk, val, ind+2)
        else:
            print(' '*ind + f"{fn} = {repr(val)[:140]}")
for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte[-2:]:
    show_b(pk, ref.ziel, 4)
print("\nSINGAPORE lightprobes.layer first 2 FULL DUMP:")
for ref in sg_lp_insts[:2]:
    show_b(pk_sg, ref.ziel, 4)
sg_w.close()

print("\n=== 4. CHECK track.json FULL CONTENTS ===")
tj = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons\track.shantou_n_dev\assets\track.json')
print(tj.read_text(encoding='utf-8', errors='replace'))

print("\n=== 5. CHECK IF ANY OTHER LAYER IN SHANTOU OR SINGAPORE HAS OverrideZone / LightingRig / Character / RTT ===")
sg_w = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp')
for r in sg_w.resources:
    if r.identifier.endswith('.layer'):
        pk2 = pkg.lesen(r.data())
        for ref in pk2.feld(pk2.wurzel.ziel, 'instances').wert.ziel.werte:
            b = ref.ziel
            nm = str(pk2.wert(pk2.feld(b, 'name').wert))
            tpl = str(pk2.wert(pk2.feld(b, 'template').wert))
            if any(k in (nm+' '+tpl).lower() for k in ['overridezone', 'rtibl', 'realtimeimage', 'rtt', 'character', 'driver', 'portrait', 'exposure', 'tunnel', 'compass', 'generaltrack']):
                print(f"  SG [{r.identifier.split('/')[-1]}] {nm} ({tpl})")
sg_w.close()
st.close()
