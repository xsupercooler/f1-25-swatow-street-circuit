import os, sys, struct, re
from pathlib import Path
from collections import Counter

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
ST_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')

print("=== 1. COUNT ALL LIGHTS PER LAYER IN SHANTOU vs SINGAPORE vs LAS VEGAS vs BAHRAIN ===")
def count_lights(erp_paths, lbl):
    c = Counter()
    by_layer = {}
    rtt_idx = []
    total_spot = 0
    for p in erp_paths:
        if not p.exists(): continue
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if r.identifier.endswith('.layer'):
                ln = r.identifier.split('/')[-1]
                pk = pkg.lesen(r.data())
                for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
                    b = ref.ziel
                    tpl = str(pk.wert(pk.feld(b, 'template').wert))
                    nm = str(pk.wert(pk.feld(b, 'name').wert))
                    if 'light' in tpl.lower() or 'probe' in tpl.lower():
                        c[tpl] += 1
                        by_layer.setdefault(ln, Counter())[tpl] += 1
                        if tpl == 'SpotLight':
                            total_spot += 1
                            if 'rtt' in nm.lower():
                                rtt_idx.append((ln, nm, total_spot))
        ar.close()
    print(f"\n[{lbl}] total lights/probes: {dict(c)}")
    for ln, lc in sorted(by_layer.items()):
        print(f"  {ln:45s}: {dict(lc)}")
    if rtt_idx:
        print(f"  RTT SpotLight indices: {rtt_idx}")

count_lights([ST_ERP], 'SHANTOU')
count_lights([F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp', F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_f1.erp'], 'SINGAPORE')
count_lights([F1_ROOT / r'environment_package\tracks\las_vegas\wep\las_vegas_common.erp'], 'LAS_VEGAS')
count_lights([F1_ROOT / r'environment_package\tracks\bahrain\wep\bahrain_common.erp'], 'BAHRAIN')

print("\n=== 2. INSPECT singapore-lights.layer WorldLightMap & singapore-floodlights.layer SAMPLE ===")
sg = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp')
for lnm in ['singapore-lights.layer', 'singapore-floodlights.layer']:
    r = next((x for x in sg.resources if x.identifier.endswith(lnm)), None)
    if not r: continue
    pk = pkg.lesen(r.data())
    insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
    print(f"\n[{lnm}] ({len(insts)} instances), first 2:")
    for ref in insts[:2]:
        b = ref.ziel
        print(f"  * {pk.wert(pk.feld(b, 'name').wert)} ({pk.wert(pk.feld(b, 'template').wert)})")
        ov = pk.feld(b, 'overrides').wert.ziel
        for fl in ov.felder:
            fn = str(pk.wert(fl.name))
            val = pk.wert(fl.wert)
            if hasattr(val, 'felder'):
                print(f"    {fn}:")
                for sfl in val.felder:
                    print(f"      {pk.wert(sfl.name)} = {repr(pk.wert(sfl.wert))[:100]}")
sg.close()

print("\n=== 3. SEARCH ui_package ERPs FOR BroadcastGridRundown / GridRundown / rtt_ / portrait ===")
for p in sorted((F1_ROOT / 'ui_package').rglob('*.erp')):
    try:
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            d = r.data()
            for kw in [b'GridRundown', b'BroadcastGrid', b'tunnel_rtt', b'rtt_Driver', b'rtt_podium', b'rtt_thumb']:
                if kw in d:
                    print(f"  UI HIT [{p.name}] {r.identifier} ({r.resource_type}) -> {kw.decode()}")
                    for m in list(re.finditer(rb'[A-Za-z0-9_./:-]*(?:rtt|Rundown|Portrait|portrait|Driver|Camera|World)[A-Za-z0-9_./:-]*', d))[:15]:
                        s = m.group().decode('ascii', 'ignore')
                        if len(s) >= 5:
                            print(f"      {s}")
                    break
        ar.close()
    except Exception:
        pass

print("\n=== 4. CHECK ALL SESSIONS IN .sp\\joint-fixtag-20261206\\sessions FOR RENDER_TO_TARGET / RTT ===")
sdir = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\sessions')
if sdir.exists():
    for lg in sorted(sdir.glob('*/game-logs/loader.log'))[-6:]:
        txt = lg.read_text(encoding='utf-8', errors='replace')
        rtt_lines = [l.strip() for l in txt.splitlines() if 'RENDER_TO_TARGET' in l or 'BroadcastGrid' in l or 'rtt' in l.lower()]
        rtt_lines = [l for l in rtt_lines if '[bind]' not in l and '[core] bind ' not in l]
        print(f"  {lg.parent.parent.name}: {len(rtt_lines)} rtt/grid lines")
        for l in rtt_lines[:8]:
            print(f"    {l[:180]}")
