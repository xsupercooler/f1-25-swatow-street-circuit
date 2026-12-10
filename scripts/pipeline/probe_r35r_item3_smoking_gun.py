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
OFF_TOD = F1_ROOT / r'environment_package\second_world\race_day_interview_pitlane_common.erp'

print("=== 1. READ live_images.h & SEARCH spectator-director FOR rtt / portrait / silhouette ===")
live_h = Path(r'D:\Codex\RacingGame\spectator-director\vendor\swofty\packages\sdk\include\swofty\live_images.h')
if live_h.exists():
    print(live_h.read_text(encoding='utf-8', errors='replace')[:3000])

spec_dir = Path(r'D:\Codex\RacingGame\spectator-director')
for p in spec_dir.rglob('*'):
    if p.is_file() and p.suffix.lower() in ('.h', '.hpp', '.c', '.cpp', '.md', '.txt', '.py', '.json'):
        if p == live_h:
            continue
        try:
            txt = p.read_text(encoding='utf-8', errors='replace')
            low = txt.lower()
            if any(k in low for k in ['tunnel_rtt', 'rtt_placement', 'rtt_podium', 'rtt_thumb', 'game_rtt_tex', 'render_to_target', 'driver_default_head', 'silhouette']):
                print(f"  HIT in {p.relative_to(spec_dir)}:")
                for ln, line in enumerate(txt.splitlines(), 1):
                    if any(k in line.lower() for k in ['rtt', 'portrait', 'render_to_target', 'silhouette', 'driver_default']):
                        print(f"    L{ln}: {line[:160]}")
        except Exception:
            pass

print("\n=== 2. CHECK ALL shantou_n_dev.erp RESOURCES FOR bake / ddgi / probes / rtt / podium / tod ===")
st = erp.ErpFile.open(ST_ERP)
for r in st.resources:
    low = r.identifier.lower()
    if any(k in low for k in ['bake', 'ddgi', 'probes', 'rtt', 'podium', '.wep', '.tod', 'light_list', 'radiance', '_ao']):
        if not low.endswith(('.tif', '.tif.image', '.dds', '.dds.image', '.idf?lod=all&vb=0', '.idf?lod=all&ib=0')):
            print(f"  {r.resource_type:22s} {len(r.data()):9d}B  {r.identifier}")

print("\n=== 3. CHECK shantou_n_dev_common.wep vs singapore_common.wep (ALL LAYERS & SUB-RESOURCES) ===")
def dump_wep_strings(erp_path, wep_substr):
    ar = erp.ErpFile.open(erp_path)
    for r in ar.resources:
        if r.resource_type == 'World' and wep_substr in r.identifier.lower():
            d = r.data()
            strs = re.findall(rb'[A-Za-z0-9_./:\-\$\?=&]{5,}', d)
            print(f"\n  [{r.identifier}] ({len(d)}B) strings:")
            for s in sorted(set(x.decode('ascii', 'ignore') for x in strs)):
                if any(k in s.lower() for k in ['layer', 'probe', 'bake', 'ddgi', 'tod', 'sky', 'light', 'podium', 'rtt', 'shantou', 'singapore', 'core_assets']):
                    print(f"    {s}")
    ar.close()

dump_wep_strings(ST_ERP, 'shantou_n_dev_common.wep')
dump_wep_strings(SG_ERP, 'singapore_common.wep')

print("\n=== 4. CHECK EventGraph FOR rtt / podium / tunnel_rtt / light / driver ===")
def dump_eg_hits(erp_path):
    ar = erp.ErpFile.open(erp_path)
    for r in ar.resources:
        if r.resource_type == 'EventGraph' and len(r.data()) > 1000:
            d = r.data()
            strs = re.findall(rb'[A-Za-z0-9_./:\-\$]{4,}', d)
            hits = sorted(set(x.decode('ascii', 'ignore') for x in strs if any(k in x.lower() for k in [b'rtt', b'podium', b'tunnel', b'portrait', b'driver', b'sunoverride', b'skylight', b'exposure'])))
            print(f"\n  [{erp_path.name} / {r.identifier.split('/')[-1]}] hits ({len(hits)}):")
            for h in hits[:60]:
                print(f"    {h}")
    ar.close()

dump_eg_hits(ST_ERP)
dump_eg_hits(SG_ERP)

print("\n=== 5. INSPECT Spot_R35P_RTT_* IN shantou_n_dev-lights.layer ===")
for r in st.resources:
    if r.identifier.endswith('.layer'):
        pk = pkg.lesen(r.data())
        for ref in pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, 'name').wert))
            if 'r35p_rtt' in nm.lower() or 'rtt' in nm.lower() or 'skylight' in nm.lower() or 'sun' in nm.lower():
                tpl = str(pk.wert(pk.feld(b, 'template').wert))
                print(f"  [{r.identifier.split('/')[-1]}] {nm} ({tpl})")
                # print fields with resolved field names!
                def show_b(bl, ind=4):
                    for fl in bl.felder:
                        fn = str(pk.wert(fl.name)) if hasattr(fl.name, 'typ') else str(fl.name)
                        try:
                            val = pk.wert(fl.wert)
                        except Exception:
                            val = fl.wert
                        if hasattr(val, 'felder'):
                            print(' '*ind + f"{fn}:")
                            show_b(val, ind+2)
                        else:
                            print(' '*ind + f"{fn} = {repr(val)[:120]}")
                show_b(b, 4)

print("\n=== 6. CHECK EXACT FLOAT DIFFS IN sequence_data.timeofday.tod ===")
sr = next(r for r in st.resources if r.identifier.endswith('sequence_data.timeofday.tod'))
off = erp.ErpFile.open(OFF_TOD)
or_ = next(r for r in off.resources if r.identifier.endswith('sequence_data.timeofday.tod'))
sd, od = sr.data(), or_.data()
print(f"timeofday.tod lengths: st={len(sd)} vs off={len(od)}")
# Find all ASCII strings in both and compare chunks
for idx in range(0, min(len(sd), len(od)), 4):
    if sd[idx:idx+4] != od[idx:idx+4]:
        # find nearest preceding ASCII label
        chunk = od[max(0, idx-120):idx]
        lbls = re.findall(rb'[A-Za-z_][A-Za-z0-9_]{3,}', chunk)
        lbl = lbls[-1].decode('ascii', 'ignore') if lbls else '?'
        sf = struct.unpack_from('<f', sd, idx)[0]
        of = struct.unpack_from('<f', od, idx)[0]
        print(f"  off=0x{idx:04x} (near {lbl:28s}): OFF={of:12.4g}  ST={sf:12.4g}")
        if idx > 12000:
            break
off.close()
st.close()
