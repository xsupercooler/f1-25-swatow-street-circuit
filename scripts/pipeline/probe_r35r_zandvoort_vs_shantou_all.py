import os, sys, json, re
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
SP_DIR = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206')
ST_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')

print("=== 1. CHECK mapeditor.traeger_3cd240fb NON-MIPMAP FILES ===")
tr_dir = SP_DIR / 'addons' / 'mapeditor.traeger_3cd240fb'
if tr_dir.exists():
    for p in sorted(tr_dir.rglob('*')):
        if p.is_file() and 'mipmaps' not in p.parts:
            print(f"  {p.relative_to(tr_dir)} ({p.stat().st_size}B)")
    sj = tr_dir / 'swofty.json'
    if sj.exists():
        sd = json.loads(sj.read_text(encoding='utf-8'))
        print("  traeger swofty.json keys:", list(sd.keys()), "id:", sd.get('id'), "ops:", list(sd.get('operations', {}).keys()))

print("\n=== 2. CHECK SWOFTY conflicts.json & effective.json ===")
for fn in ['conflicts.json', 'effective.json']:
    for p in list(SP_DIR.rglob(fn))[:4]:
        print(f"  FOUND {p.relative_to(SP_DIR)} ({p.stat().st_size}B):")
        print("   ", p.read_text(encoding='utf-8', errors='replace')[:800])

print("\n=== 3. ALL 41 track_overrides IN track\\manifest.json ===")
mf = SP_DIR / 'addons' / 'track.shantou_n_dev' / 'track' / 'manifest.json'
md = json.loads(mf.read_text(encoding='utf-8'))
for ov in md['activation']['track_overrides']:
    print(f"  {ov['path']:40s} = {ov['value']}")

print("\n=== 4. DIFF ALL .layer FILES: ZANDVOORT (common+f1) vs SHANTOU ===")
def get_layers(paths):
    out = {}
    for p in paths:
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if r.identifier.endswith('.layer'):
                short = r.identifier.split('/')[-1]
                # normalize track prefix
                norm = re.sub(r'^(zandvoort|shantou_n_dev|singapore)[-_]', '', short)
                pk = pkg.lesen(r.data())
                insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
                out[norm] = (short, len(insts), p.name)
        ar.close()
    return out

zv_l = get_layers([F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp', F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_f1.erp'])
st_l = get_layers([ST_ERP])
print("Layers in Zandvoort MISSING or EMPTY in Shantou:")
for k in sorted(zv_l):
    z_info = zv_l[k]
    s_info = st_l.get(k)
    if s_info is None or (z_info[1] > 0 and s_info[1] == 0):
        print(f"  {k:45s} | ZV={z_info[1]:4d} ({z_info[2]}) | ST={s_info[1] if s_info else 'MISSING'}")

print("\n=== 5. INSPECT zandvoort-compass.layer, zandvoort-track_data.layer, zandvoort-pvs.layer ===")
zv = erp.ErpFile.open(F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp')
for sfx in ['compass.layer', 'track_data.layer', 'pvs.layer']:
    r = next((x for x in zv.resources if x.identifier.endswith(sfx)), None)
    if r:
        pk = pkg.lesen(r.data())
        insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
        print(f"\n  [{r.identifier.split('/')[-1]}] ({len(insts)} instances):")
        for ref in insts[:5]:
            b = ref.ziel
            print(f"    * {pk.wert(pk.feld(b, 'name').wert)} ({pk.wert(pk.feld(b, 'template').wert)})")
            ov = pk.feld(b, 'overrides').wert.ziel
            for fl in ov.felder:
                fn = str(pk.wert(fl.name))
                val = pk.wert(fl.wert)
                if hasattr(val, 'felder'):
                    print(f"      {fn}:")
                    for sfl in val.felder:
                        print(f"        {pk.wert(sfl.name)} = {repr(pk.wert(sfl.wert))[:100]}")
zv.close()

print("\n=== 6. CHECK ALL rtt_* FILES IN 2025_asset_groups ===")
for p in sorted(F1_ROOT.rglob('*rtt*')):
    print(f"  {p.relative_to(F1_ROOT)} ({p.stat().st_size if p.is_file() else 'DIR'})")
