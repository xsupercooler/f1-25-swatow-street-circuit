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
RTT_POD = F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp'
RTT_THM = F1_ROOT / r'environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp'

def list_all_in_layer(erp_path, layer_sfx):
    ar = erp.ErpFile.open(erp_path)
    r = next((x for x in ar.resources if x.identifier.endswith(layer_sfx)), None)
    if not r:
        print(f"  [{erp_path.name}] NO *{layer_sfx}")
        ar.close()
        return
    pk = pkg.lesen(r.data())
    insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
    print(f"  [{erp_path.name}] {r.identifier.split('/')[-1]} ({len(insts)} instances):")
    for ref in insts:
        b = ref.ziel
        nm = str(pk.wert(pk.feld(b, 'name').wert))
        tpl = str(pk.wert(pk.feld(b, 'template').wert))
        pos = None
        try:
            ov = pk.feld(b, 'overrides').wert.ziel
            for fl in ov.felder:
                if str(pk.wert(fl.name)) == 'WorldObject':
                    wo = pk.wert(fl.wert)
                    for wfl in wo.felder:
                        if str(pk.wert(wfl.name)) == 'transform':
                            m = pk.wert(wfl.wert)
                            pos = (m[12], m[13], m[14])
        except Exception:
            pass
        pstr = f"({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})" if pos else ""
        print(f"    {nm:48s} | {tpl:26s} | {pstr}")
    ar.close()

print("=== 1. ALL INSTANCES IN podium.layer (SHANTOU vs SINGAPORE vs ZANDVOORT) ===")
list_all_in_layer(ST_ERP, 'podium.layer')
list_all_in_layer(SG_ERP, 'podium.layer')
list_all_in_layer(ZV_ERP, 'podium.layer')

print("\n=== 2. ALL INSTANCES IN cutsceneplacement.layer (SHANTOU vs SINGAPORE) ===")
list_all_in_layer(ST_ERP, 'cutsceneplacement.layer')
list_all_in_layer(SG_ERP, 'cutsceneplacement.layer')

print("\n=== 3. ALL second_world ERPs IN F1 25 ===")
for p in sorted((F1_ROOT / 'environment_package' / 'second_world').rglob('*.erp')):
    print(f"  {p.relative_to(F1_ROOT / 'environment_package' / 'second_world')} ({p.stat().st_size}B)")

print("\n=== 4. INSPECT rtt_podium & rtt_thumb_gen SpotLight FIELD NAMES + VALUES ===")
def dump_lights(p, names):
    ar = erp.ErpFile.open(p)
    for r in ar.resources:
        if r.identifier.endswith('.layer'):
            pk = pkg.lesen(r.data())
            for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
                b = ref.ziel
                nm = str(pk.wert(pk.feld(b, 'name').wert))
                if nm in names:
                    print(f"  [{p.name}] {nm}:")
                    ov = pk.feld(b, 'overrides').wert.ziel
                    for fl in ov.felder:
                        fn = str(pk.wert(fl.name))
                        val = pk.wert(fl.wert)
                        if hasattr(val, 'felder'):
                            print(f"    {fn}:")
                            for sfl in val.felder:
                                sfn = str(pk.wert(sfl.name))
                                sval = pk.wert(sfl.wert)
                                print(f"      {sfn} = {repr(sval)[:120]}")
    ar.close()

dump_lights(RTT_POD, ['DriverLighting$front_01'])
dump_lights(RTT_THM, ['lighting_character_default$DefaultRembrandtKey', 'lighting_character_default$CharacterOverrideZone'])

print("\n=== 5. INSPECT blank_grey_a_01_da.tif & light_colours_a_01_d.tif DIFFS ===")
st = erp.ErpFile.open(ST_ERP)
thm = erp.ErpFile.open(RTT_THM)
for nm in ['blank_grey_a_01_da.tif', 'blank_grey_a_01_da.tif.image']:
    sr = next(r for r in st.resources if r.identifier.endswith(nm))
    tr = next(r for r in thm.resources if r.identifier.endswith(nm))
    print(f"  {nm}: ST={len(sr.data())}B {sr.data()[:48].hex()} | THM={len(tr.data())}B {tr.data()[:48].hex()}")
st.close()
thm.close()

print("\n=== 6. CHECK ALL SHANTOU SCRIPTS IN maintenance/shantou-rc06-ea-polish-20261207 FOR sequence_data / rtt / podium / skylight ===")
mdir = Path(r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207')
for p in sorted(mdir.glob('*.py')):
    txt = p.read_text(encoding='utf-8', errors='replace')
    hits = [k for k in ['sequence_data', 'rtt_placement', 'tunnel_rtt', 'Spot_R35P_RTT', 'Skylight', 'probes_garage'] if k in txt]
    if hits:
        print(f"  {p.name}: {hits}")
