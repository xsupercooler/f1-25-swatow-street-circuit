import os, sys, hashlib
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
SHANTOU_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')
LOADER_LOG = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\sessions\20261209-065428\game-logs\loader.log')
ADDONS_DIR = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons')

def safe_feld(pk, block, name):
    try:
        return pk.feld(block, name)
    except Exception:
        return None

def get_pos(pk, b):
    try:
        f = safe_feld(pk, b, 'transform')
        if f is not None:
            v = pk.wert(f.wert)
            if isinstance(v, (list, tuple)) and len(v) >= 15:
                return (float(v[12]), float(v[13]), float(v[14]))
        for fld in getattr(b, 'felder', []):
            if fld.name in ('position', 'world_transform', 'transform'):
                v = pk.wert(fld.wert)
                if isinstance(v, (list, tuple)) and len(v) == 16:
                    return (float(v[12]), float(v[13]), float(v[14]))
                if isinstance(v, (list, tuple)) and len(v) == 3:
                    return (float(v[0]), float(v[1]), float(v[2]))
        # Check properties list
        fp = safe_feld(pk, b, 'properties')
        if fp is not None:
            for pr in fp.wert.ziel.werte:
                pb = pr.ziel
                pn = str(pk.wert(safe_feld(pk, pb, 'name').wert)) if safe_feld(pk, pb, 'name') else ''
                if pn in ('position', 'transform', 'world_position'):
                    pv = safe_feld(pk, pb, 'value')
                    if pv:
                        vv = pk.wert(pv.wert)
                        if isinstance(vv, (list, tuple)) and len(vv) >= 15:
                            return (float(vv[12]), float(vv[13]), float(vv[14]))
                        if isinstance(vv, (list, tuple)) and len(vv) == 3:
                            return (float(vv[0]), float(vv[1]), float(vv[2]))
    except Exception:
        pass
    return None

def dump_layer_entities(erp_path, filter_fn=None):
    ar = erp.ErpFile.open(erp_path)
    print(f"\n=== LAYER DUMP: {erp_path.name} ===")
    for r in ar.resources:
        if r.identifier.endswith('.layer'):
            ln = r.identifier.split('/')[-1]
            pk = pkg.lesen(r.data())
            insts = safe_feld(pk, pk.wurzel.ziel, 'instances')
            if not insts:
                continue
            for ref in insts.wert.ziel.werte:
                b = ref.ziel
                nm = str(pk.wert(safe_feld(pk, b, 'name').wert)) if safe_feld(pk, b, 'name') else '?'
                tpl = str(pk.wert(safe_feld(pk, b, 'template').wert)) if safe_feld(pk, b, 'template') else '?'
                pos = get_pos(pk, b)
                if filter_fn is None or filter_fn(ln, nm, tpl, pos):
                    pstr = f"({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})" if pos else ""
                    print(f"  {ln} | {nm} | {tpl} {pstr}")
    ar.close()

print("=== 1. GAME LOG EVENTS (excluding [bind]/[core] bind) ===")
lines = LOADER_LOG.read_text(encoding='utf-8', errors='replace').splitlines()
real_lines = [(i, l) for i, l in enumerate(lines, 1) if '[bind]' not in l and '[core] bind ' not in l]
print(f"Real runtime lines: {len(real_lines)}")
for i, l in real_lines:
    low = l.lower()
    if any(k in low for k in ['render_to_target', 'rtt', 'portrait', 'thumb', 'generator', 'podium', 'broadcastgrid', 'results', 'error', 'fail', 'warn', 'missing', 'fallback', 'shantou', 'world', 'second_world', 'sequence', 'ddgi', 'probe']):
        print(f"  L{i}: {l[:220]}")

print("\n=== 2. INSPECT rtt_podium.erp & rtt_thumb_gen_short_character.erp LAYERS ===")
dump_layer_entities(F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp')
dump_layer_entities(F1_ROOT / r'environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp')

print("\n=== 3. ZANDVOORT & MONZA key_light / fill_light / rtt / podium / anims ===")
def interesting_ent(ln, nm, tpl, pos):
    low = (nm + ' ' + tpl).lower()
    return any(k in low for k in ['key_light', 'fill_light', 'rtt', 'driver', 'head', 'podium', 'spotlight', 'sunoverride'])
dump_layer_entities(F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp', interesting_ent)
dump_layer_entities(F1_ROOT / r'environment_package\tracks\monza\wep\monza_common.erp', interesting_ent)

print("\n=== 4. SHANTOU core_assets / sequence_data / sky / ddgi / probes vs OFFICIAL F1 25 ===")
st = erp.ErpFile.open(SHANTOU_ERP)
st_core = {}
for r in st.resources:
    low = r.identifier.lower()
    if any(k in low for k in ['core_assets', 'sequence_data', '.ddgi', 'probes/', 'sky']):
        d = r.data()
        st_core[r.identifier] = (r.resource_type, len(d), hashlib.sha256(d).hexdigest()[:12])
st.close()

all_env_erps = [p for p in (F1_ROOT / 'environment_package').rglob('*.erp') if 'shantou' not in str(p).lower()]
matches_by_res = {}
for p in all_env_erps:
    try:
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if r.identifier in st_core:
                d = r.data()
                h = hashlib.sha256(d).hexdigest()[:12]
                same = (h == st_core[r.identifier][2])
                matches_by_res.setdefault(r.identifier, []).append((str(p.relative_to(F1_ROOT)), len(d), h, same))
        ar.close()
    except Exception:
        continue

for k in sorted(st_core):
    ms = matches_by_res.get(k, [])
    if ms:
        same_cnt = sum(1 for x in ms if x[3])
        diff_cnt = len(ms) - same_cnt
        sample = next((x for x in ms if not x[3]), ms[0])
        flag = "DIFF!!" if diff_cnt > 0 and same_cnt == 0 else ("MIXED" if diff_cnt > 0 else "IDENTICAL")
        print(f"  [{flag:9s}] {k}: st={st_core[k][1]}B/{st_core[k][2]} | off={len(ms)} (same={same_cnt},diff={diff_cnt}) ex={sample[0]}({sample[1]}B/{sample[2]})")
    else:
        print(f"  [UNIQUE   ] {k}: st={st_core[k][1]}B/{st_core[k][2]}")

print("\n=== 5. SWOFTY ADDONS DIRECTORY ===")
if ADDONS_DIR.exists():
    for p in sorted(ADDONS_DIR.iterdir()):
        print(f"  ADDON: {p.name}")
        for sub in sorted(p.rglob('*'))[:25]:
            if sub.is_file():
                print(f"    {sub.relative_to(p)} ({sub.stat().st_size}B)")
