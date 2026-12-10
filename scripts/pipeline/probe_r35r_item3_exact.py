import os, sys, struct, json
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
SG_F1  = F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_f1.erp'
ZV_ERP = F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp'
RTT_POD = F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp'
RTT_THM = F1_ROOT / r'environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp'
OFF_TOD = F1_ROOT / r'environment_package\second_world\race_day_interview_pitlane_common.erp'

def dump_block(pk, b, indent=2, max_depth=3):
    if max_depth <= 0 or b is None:
        return
    pad = ' ' * indent
    for f in getattr(b, 'felder', []):
        v = f.wert
        try:
            rv = pk.wert(v)
        except Exception:
            rv = v
        if hasattr(rv, 'felder'):
            print(f"{pad}{f.name}: <Block {getattr(rv, 'typ', '')}>")
            dump_block(pk, rv, indent+2, max_depth-1)
        elif hasattr(rv, 'werte'):
            vals = []
            for item in rv.werte[:16]:
                try:
                    iv = pk.wert(item)
                except Exception:
                    iv = item
                if hasattr(iv, 'felder'):
                    vals.append('<Block>')
                else:
                    vals.append(iv)
            print(f"{pad}{f.name}: list[{len(rv.werte)}] = {vals[:8]}")
            if len(rv.werte) > 0 and hasattr(rv.werte[0], 'ziel') and hasattr(rv.werte[0].ziel, 'felder'):
                for idx, item in enumerate(rv.werte[:12]):
                    print(f"{pad}  [{idx}]:")
                    dump_block(pk, item.ziel, indent+4, max_depth-1)
        else:
            s = repr(rv)
            if len(s) > 120:
                s = s[:120] + '...'
            print(f"{pad}{f.name}: {s}")

def inspect_named_instances(erp_path, layer_substr, name_substrs):
    ar = erp.ErpFile.open(erp_path)
    print(f"\n=== INSTANCES in {erp_path.name} (layer~{layer_substr}) ===")
    for r in ar.resources:
        if r.identifier.endswith('.layer') and (not layer_substr or layer_substr in r.identifier.lower()):
            pk = pkg.lesen(r.data())
            for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
                b = ref.ziel
                nm = str(pk.wert(pk.feld(b, 'name').wert))
                tpl = str(pk.wert(pk.feld(b, 'template').wert))
                if any(s in nm.lower() or s in tpl.lower() for s in name_substrs):
                    print(f"  [{r.identifier.split('/')[-1]}] {nm} ({tpl}):")
                    dump_block(pk, b, indent=4, max_depth=3)
    ar.close()

print("========== 1. COMPARE PODIUM RTT + SUNOVERRIDE + SPOTLIGHTS (SHANTOU vs SINGAPORE vs ZANDVOORT) ==========")
inspect_named_instances(ST_ERP, 'podium', ['rtt', 'spot', 'daytime', 'nighttime', 'garageovercast'])
inspect_named_instances(SG_ERP, 'podium', ['rtt', 'spot', 'daytime', 'nighttime', 'garageovercast'])
inspect_named_instances(ZV_ERP, 'animations', ['key_light', 'fill_light', 'rtt', 'cam', 'place'])

print("\n========== 2. INSPECT rtt_podium.erp & rtt_thumb_gen_short_character.erp LIGHTS & CAMERAS ==========")
inspect_named_instances(RTT_POD, '', ['front_01', 'driverposition', 'driver_default_head'])
inspect_named_instances(RTT_THM, '', ['rembrandt', 'rtibl', 'override', 'driverposition', 'driver_default_head'])

print("\n========== 3. INSPECT SHANTOU vs SINGAPORE WORLD (.wep) & BAKE & DDGI & KEY_2019 RESOURCES ==========")
for lbl, p in [('SHANTOU', ST_ERP), ('SINGAPORE_COMMON', SG_ERP), ('SINGAPORE_F1', SG_F1), ('ZANDVOORT_COMMON', ZV_ERP)]:
    ar = erp.ErpFile.open(p)
    print(f"\n[{lbl}] non-mesh/non-tex lighting/world/probe/bake/tod resources:")
    for r in ar.resources:
        if r.resource_type in ('World', 'EventGraph', 'DDGIRes', 'SHProbesRes', 'TimeOfDay', 'TodConfig', 'BakeRes', 'LightListRes', 'RadianceRes', 'AORes') or any(k in r.identifier.lower() for k in ['.wep', '.bake', '.ddgi', '.tod', 'probes/', 'sequence_data', 'lighting', 'skylight']):
            if not any(r.identifier.endswith(x) for x in ('.idf?lod=all&vb=0', '.idf?lod=all&ib=0', '.tif', '.tif.image', '.dds', '.dds.image')):
                print(f"  {r.resource_type:22s} {len(r.data()):9d}B  {r.identifier}")
    ar.close()

print("\n========== 4. CHECK EXACT DIFF OF sequence_data.timeofday.tod & sequence_data.weather.tod ==========")
st = erp.ErpFile.open(ST_ERP)
off = erp.ErpFile.open(OFF_TOD)
for nm in [
    'eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod',
    'eaid://environment_package/core_assets/sequence_data/sequence_data.weather.tod',
]:
    sr = next((r for r in st.resources if r.identifier == nm), None)
    or_ = next((r for r in off.resources if r.identifier == nm), None)
    if sr and or_:
        sd, od = sr.data(), or_.data()
        print(f"\n{nm.split('/')[-1]}: st={len(sd)}B vs off={len(od)}B")
        # Try UTF-8 text diff if XML/text
        try:
            stxt = sd.decode('utf-8', errors='replace').splitlines()
            otxt = od.decode('utf-8', errors='replace').splitlines()
            diffs = []
            for idx in range(max(len(stxt), len(otxt))):
                sl = stxt[idx] if idx < len(stxt) else '<EOF>'
                ol = otxt[idx] if idx < len(otxt) else '<EOF>'
                if sl != ol:
                    diffs.append((idx+1, ol, sl))
            print(f"  Text line diffs: {len(diffs)}")
            for ln, ol, sl in diffs[:30]:
                print(f"    L{ln} OFF: {ol[:120]}")
                print(f"    L{ln}  ST: {sl[:120]}")
        except Exception as e:
            print("  Not text:", e)
st.close()
off.close()

print("\n========== 5. CHECK track.json & SWOFTY REPO FOR RTT / PORTRAIT / DRIVER ==========")
tj = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons\track.shantou_n_dev\assets\track.json')
if tj.exists():
    print("track.json keys/excerpt:")
    txt = tj.read_text(encoding='utf-8', errors='replace')
    print(txt[:2000])
