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

st = erp.ErpFile.open(ST_ERP)
st_map = {r.identifier: r for r in st.resources}

print("=== 1. CHECK OVERLAP BETWEEN shantou_n_dev.erp AND ALL character_package ERPs ===")
char_erps = list((F1_ROOT / 'character_package').rglob('*.erp'))
print(f"Scanning {len(char_erps)} character_package ERPs (sample + heads/bodies)...")
overlaps = {}
for p in char_erps[:200]:
    try:
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if r.identifier in st_map:
                same = (r.data() == st_map[r.identifier].data())
                overlaps.setdefault(r.identifier, [0, 0])
                overlaps[r.identifier][0 if same else 1] += 1
        ar.close()
    except Exception:
        pass
print(f"Character package overlaps: {len(overlaps)}")
for k, (sc, dc) in sorted(overlaps.items()):
    print(f"  same={sc} diff={dc}  {k}")

print("\n=== 2. CHECK ALL 77 ASSET GROUPS REGISTERED FOR shantou_n_dev IN loader.log ===")
lg = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\sessions\20261209-065428\game-logs\loader.log')
for line in lg.read_text(encoding='utf-8', errors='replace').splitlines():
    if '[assets]   asset_groups/' in line and '/ai/' not in line:
        print(' ', line.split('[assets]')[1].strip())

print("\n=== 3. CHECK SINGAPORE vs ZANDVOORT vs SHANTOU asset_groups LIST (does shantou miss any non-AI assetgroup?) ===")
for trk in ['singapore', 'zandvoort']:
    erps = [str(p.relative_to(F1_ROOT / 'environment_package' / 'tracks' / trk)) for p in sorted((F1_ROOT / 'environment_package' / 'tracks' / trk).rglob('*.erp')) if 'ai\\' not in str(p)]
    print(f"  [{trk}] non-AI ERPs ({len(erps)}): {erps}")

print("\n=== 4. CHECK WorldLightMap PIXELS AT PODIUM / RTT_PLACEMENT (305.66, 668.38) & GLOBALLY ===")
r_wlm = st_map['eaid://environment_package/tracks/shantou_n_dev/terrain/textures/world_space_light_map_d.dds.image']
d = r_wlm.data()
hdr = struct.unpack_from('<10I', d, 0)
print(f"  SHANTOU WLM hdr={hdr}, len={len(d)}")
# Compare with Singapore WLM!
sg = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp')
r_sg_wlm = next(r for r in sg.resources if 'world_space_light_map_d.dds.image' in r.identifier)
gd = r_sg_wlm.data()
ghdr = struct.unpack_from('<10I', gd, 0)
print(f"  SINGAPORE WLM hdr={ghdr}, len={len(gd)}")
sg.close()

print("\n=== 5. CHECK IF ANY EARLIER SCRIPT MODIFIED Skylight / WorldLightMap / lightprobes / podium ===")
mdir = Path(r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207')
for fn in ['rc06_r19_step17_ui_night_race_floodlights_and_city_glow.py', 'rc06_r20_step18_clean_pit_crowds_and_true_ea_night.py', 'rc06_r35q_final_8fixes_on_r35p2.py']:
    p = mdir / fn
    if p.exists():
        print(f"\n--- {fn} matching Skylight / rtt / lightprobes / WorldLightMap ---")
        for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            if any(k in line for k in ['Skylight', 'ambient_top', 'ambient_bottom', 'rtt_placement', 'Spot_R35P_RTT', 'WorldLightMap', 'Shantou_IBL_83']):
                print(f"  L{i}: {line[:140]}")

print("\n=== 6. CHECK ALL 13 OFFICIAL ERPs WITH sequence_data.timeofday.tod ===")
for p in sorted((F1_ROOT / 'environment_package').rglob('*.erp')):
    if 'shantou' in str(p).lower(): continue
    try:
        ar = erp.ErpFile.open(p)
        if any(r.identifier.endswith('sequence_data.timeofday.tod') for r in ar.resources):
            print(f"  HAS sequence_data.timeofday.tod: {p.relative_to(F1_ROOT)}")
        ar.close()
    except Exception:
        pass

st.close()
