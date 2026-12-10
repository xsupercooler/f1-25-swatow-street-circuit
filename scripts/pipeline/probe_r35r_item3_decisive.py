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
OFF_TOD = F1_ROOT / r'environment_package\second_world\race_day_interview_pitlane_common.erp'
ADDON_ST = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons\track.shantou_n_dev')

print("=== 1. ALL NON-MIPMAP FILES IN track.shantou_n_dev ADDON ===")
for p in sorted(ADDON_ST.rglob('*')):
    if p.is_file() and 'mipmaps' not in p.parts:
        print(f"  {p.relative_to(ADDON_ST)} ({p.stat().st_size}B)")

print("\n=== 2. INSPECT track/ METADATA FILES IN track.shantou_n_dev ADDON ===")
for p in sorted(ADDON_ST.rglob('*')):
    if p.is_file() and p.suffix.lower() in ('.json', '.xml', '.txt', '.toml', '.yaml') and p.name != '.swofty-files.json':
        if p.stat().st_size < 50000:
            print(f"\n--- {p.relative_to(ADDON_ST)} ---")
            print(p.read_text(encoding='utf-8', errors='replace')[:2500])

print("\n=== 3. CHECK Mapeditor-0.6.0 DOCS / COMMENTS FOR licht / rtt / driver / black / podium / probe ===")
for p in sorted((F125 / 'toolchain' / 'Mapeditor-0.6.0').rglob('*')):
    if p.is_file() and p.suffix.lower() in ('.md', '.txt', '.py'):
        txt = p.read_text(encoding='utf-8', errors='replace')
        low = txt.lower()
        if any(k in low for k in ['schwarz', 'fahrer', 'silhouette', 'portrait', 'rtt_placement', 'tunnel_rtt', 'driver_default', 'rtt_podium', 'rtt_thumb']):
            print(f"  HIT {p.relative_to(F125 / 'toolchain' / 'Mapeditor-0.6.0')}:")
            for ln, line in enumerate(txt.splitlines(), 1):
                if any(k in line.lower() for k in ['schwarz', 'fahrer', 'silhouette', 'portrait', 'rtt', 'podium', 'driver']):
                    print(f"    L{ln}: {line.strip()[:150]}")

print("\n=== 4. INSPECT ALL 4 OVERLAPPING blank_* TEXTURES (ST vs RTT_THM vs SINGAPORE) ===")
st = erp.ErpFile.open(ST_ERP)
sg = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp')
thm = erp.ErpFile.open(F1_ROOT / r'environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp')
pod = erp.ErpFile.open(F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp')

for nm in ['blank_grey_a_01_da.tif.image', 'blank_black_a_01_d.tif.image', 'blank_normal_a_01_n.tif.image']:
    for lbl, ar in [('ST', st), ('SG', sg), ('THM', thm), ('POD', pod)]:
        r = next((x for x in ar.resources if x.identifier.endswith(nm)), None)
        if r:
            d = r.data()
            # GfxSurfaceRes header: u32[0..9]
            hdr = struct.unpack_from('<10I', d, 0)
            print(f"  {nm:30s} [{lbl:3s}]: len={len(d):3d}B fmt={hdr[2]}({hex(hdr[2])}) w={hdr[3]} h={hdr[4]} mips={hdr[6]} arr={hdr[7]} payload={d[40:56].hex()}")

print("\n=== 5. INSPECT TODD STRUCTURE OF sequence_data.timeofday.tod & sequence_data.weather.tod ===")
off = erp.ErpFile.open(OFF_TOD)
for nm in ['sequence_data.timeofday.tod', 'sequence_data.weather.tod']:
    sd = next(r for r in st.resources if r.identifier.endswith(nm)).data()
    od = next(r for r in off.resources if r.identifier.endswith(nm)).data()
    # Find all 4CC tags in od
    tags = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[A-Z0-9_]{4}', od) if m.group() in (b'TODD', b'SLST', b'SEQN', b'TRCK', b'CURV', b'KEYS', b'NAME', b'DATA', b'EVNT', b'PROP')]
    print(f"\n[{nm}] major tags: {tags[:25]}")
    # Print ALL readable strings >= 4 chars in first 2000 bytes or near diffs
    diff_offs = [i for i in range(min(len(sd), len(od))) if sd[i] != od[i]]
    # Decode chunk around each diff group
    groups = []
    for o in diff_offs:
        if not groups or o > groups[-1][1] + 24:
            groups.append([o, o])
        else:
            groups[-1][1] = o
    print(f"  Diff groups ({len(groups)}):")
    for a, b in groups:
        # Look backward up to 600 bytes for any ASCII identifier
        pre = od[max(0, a-600):a]
        ids = re.findall(rb'[A-Za-z][A-Za-z0-9_.\-]{3,}', pre)
        print(f"    0x{a:04x}..0x{b:04x} ({b-a+1}B) preceding_ids={[x.decode() for x in ids[-6:]]}")
        # Show aligned floats at 4-byte boundary
        a4 = a & ~3
        b4 = min(len(od), ((b + 4) & ~3))
        ofs = struct.unpack_from(f'<{(b4-a4)//4}f', od, a4)
        sfs = struct.unpack_from(f'<{(b4-a4)//4}f', sd, a4)
        pairs = [(round(o,4), round(s,4)) for o, s in zip(ofs, sfs) if o != s]
        print(f"      float diffs (first 8): {pairs[:8]}")

st.close(); sg.close(); thm.close(); pod.close(); off.close()
