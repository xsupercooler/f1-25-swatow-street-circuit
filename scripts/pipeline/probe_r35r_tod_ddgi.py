import sys, struct, re
from pathlib import Path
sys.path[:0] = [r'D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten', r'D:\Codex\RacingGame\F125_Shantou\n-test\python-deps']
from ego import erp

F1 = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
ST = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')

st = erp.ErpFile.open(ST)
sg = erp.ErpFile.open(F1 / r'environment_package\tracks\singapore\wep\singapore_common.erp')
cat = erp.ErpFile.open(F1 / r'environment_package\tracks\common_all_tracks.erp')
sg_m = {r.identifier: r.data() for r in sg.resources}
cat_m = {r.identifier: r.data() for r in cat.resources}

print('=== 1. CHECK ALL shared_textures/default/* IN SHANTOU vs SINGAPORE/COMMON_ALL_TRACKS ===')
for r in st.resources:
    if 'shared_textures/default/' in r.identifier:
        sd = r.data()
        gd = sg_m.get(r.identifier) or cat_m.get(r.identifier)
        if gd is None:
            print(f'  [NO-REF] {r.identifier} ({len(sd)}B)')
        elif sd == gd:
            print(f'  [SAME  ] {r.identifier} ({len(sd)}B)')
        else:
            print(f'  [DIFF!!] {r.identifier} ST={len(sd)}B vs OFF={len(gd)}B')

print('\n=== 2. CHECK TODD CURVE LIST IN sequence_data.timeofday.tod ===')
tod = cat_m['eaid://environment_package/core_assets/sequence_data/sequence_data.timeofday.tod']
strs = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_/\.\-]{3,}', tod[:3700])]
print(f'Strings in SLST (0..3700): {len(strs)}')
for off, s in strs[:50]:
    print(f'  0x{off:04x}: {s}')

print('\n=== 3. CHECK SINGAPORE DDGIRes Vista + Garage volumes ===')
sg_ddgi = erp.ErpFile.open(F1 / r'environment_package\tracks\singapore\probes\config.ddgi.erp')
dtxt = next(r for r in sg_ddgi.resources if r.resource_type == 'DDGIRes').data().decode('utf-8')
vols = re.findall(r'<volume name="([^"]+)">', dtxt)
print('Singapore DDGI volumes:', vols)
m = re.search(r'<volume name="Vista">.*?</volume>', dtxt, re.S)
if m:
    print(m.group(0))
sg_ddgi.close()

print('\n=== 4. CHECK rc06_step5d FOR ambient_top_intensity ===')
p5 = Path(r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_step5d_lighting_buildings_barriers_crowds.py')
if p5.exists():
    for i, l in enumerate(p5.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if any(k in l for k in ['Skylight', 'ambient_top', 'ambient_bottom', '95000']):
            print(f'  L{i}: {l[:140]}')

st.close(); sg.close(); cat.close()
