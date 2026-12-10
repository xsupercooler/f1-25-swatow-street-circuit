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
SG_KEY = F1_ROOT / r'environment_package\tracks\singapore\probes\key_2019.erp'

print("=== 1. FULL track\\manifest.json (excluding huge arrays) ===")
mf = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons\track.shantou_n_dev\track\manifest.json')
data = json.loads(mf.read_text(encoding='utf-8'))
def summarize(obj, depth=0):
    if depth > 4: return "..."
    if isinstance(obj, dict):
        return {k: summarize(v, depth+1) for k, v in obj.items() if k not in ('mipmaps', 'files')}
    if isinstance(obj, list):
        if len(obj) > 8:
            return [summarize(x, depth+1) for x in obj[:5]] + [f"... ({len(obj)} total)"]
        return [summarize(x, depth+1) for x in obj]
    return obj
print(json.dumps(summarize(data), indent=2, ensure_ascii=False)[:4000])

print("\n=== 2. COMPARE key0_2019.diffuse/specular.dds.image HEADERS (SHANTOU vs SINGAPORE) ===")
st = erp.ErpFile.open(ST_ERP)
sgk = erp.ErpFile.open(SG_KEY)
for nm in ['key0_2019.diffuse.dds', 'key0_2019.diffuse.dds.image', 'key0_2019.specular.dds', 'key0_2019.specular.dds.image', 'key10_2019.diffuse.dds.image', 'key19_2019.diffuse.dds.image']:
    sr = next((r for r in st.resources if r.identifier.endswith(nm)), None)
    gr = next((r for r in sgk.resources if r.identifier.endswith(nm)), None)
    sd = sr.data() if sr else b''
    gd = gr.data() if gr else b''
    if nm.endswith('.image'):
        sh = struct.unpack_from('<10I', sd, 0) if len(sd)>=40 else ()
        gh = struct.unpack_from('<10I', gd, 0) if len(gd)>=40 else ()
        print(f"  {nm:32s} ST: len={len(sd):8d} hdr={sh} | SG: len={len(gd):8d} hdr={gh}")
    else:
        print(f"  {nm:32s} ST: len={len(sd):4d} {sd[:32].hex()} | SG: len={len(gd):4d} {gd[:32].hex()}")

print("\n=== 3. COMPARE trackinfo (.trackinfobin / .trackinfotex) SHANTOU vs SINGAPORE vs ZANDVOORT ===")
for lbl, p, pat in [
    ('SHANTOU', ST_ERP, 'trackinfo'),
    ('SINGAPORE', F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp', 'trackinfo'),
    ('ZANDVOORT', F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp', 'trackinfo'),
]:
    ar = erp.ErpFile.open(p)
    for r in ar.resources:
        if pat in r.identifier.lower() and r.resource_type in ('TrackInfoBinary', 'TrackInfoTex'):
            d = r.data()
            print(f"  [{lbl:9s}] {r.resource_type:16s} {len(d):9d}B  head32={d[:32].hex()}  {r.identifier.split('/')[-1]}")
    ar.close()

print("\n=== 4. SEARCH F1 25 database & ui_package FOR rtt_podium / rtt_thumb_gen / tunnel_rtt / rtt_pl ===")
for sub in ['database', 'ui_package']:
    base = F1_ROOT / sub
    if not base.exists(): continue
    for p in base.rglob('*'):
        if p.is_file() and p.stat().st_size < 80_000_000:
            try:
                b = p.read_bytes()
            except Exception:
                continue
            for kw in [b'tunnel_rtt', b'rtt_podium', b'rtt_thumb_gen', b'rtt_Driver_Default', b'rtt_pl']:
                if kw in b:
                    print(f"  FOUND {kw.decode()} in {p.relative_to(F1_ROOT)}")
                    # print surrounding printable context
                    for m in list(re.finditer(kw, b))[:3]:
                        ctx = b[max(0, m.start()-40):min(len(b), m.end()+80)]
                        clean = re.sub(rb'[^\x20-\x7e]+', b' ', ctx).decode('ascii', 'ignore')
                        print(f"    @0x{m.start():x}: {clean}")

print("\n=== 5. CHECK IF SINGAPORE / ZANDVOORT HAVE ANY SPECIAL LIGHTS IN podium OR lights LAYER ===")
for lbl, p in [
    ('SINGAPORE', F1_ROOT / r'environment_package\tracks\singapore\wep\singapore_common.erp'),
    ('ZANDVOORT', F1_ROOT / r'environment_package\tracks\zandvoort\wep\zandvoort_common.erp'),
    ('BAKU', F1_ROOT / r'environment_package\tracks\baku\wep\baku_common.erp'),
]:
    ar = erp.ErpFile.open(p)
    r = next((x for x in ar.resources if x.identifier.endswith('-lights.layer')), None)
    if r:
        pk = pkg.lesen(r.data())
        insts = pk.feld(pk.wurzel.ziel, 'instances').wert.ziel.werte
        print(f"  [{lbl}] {r.identifier.split('/')[-1]}: {len(insts)} instances")
        for ref in insts[:10]:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, 'name').wert))
            tpl = str(pk.wert(pk.feld(b, 'template').wert))
            print(f"    {nm} ({tpl})")
    ar.close()

print("\n=== 6. CHECK SHANTOU swofty.json FOR ANY OVERRIDE OR ASSETGROUP REDIRECTS ===")
sj = Path(r'D:\Codex\RacingGame\.sp\joint-fixtag-20261206\addons\track.shantou_n_dev\swofty.json')
if sj.exists():
    sd = json.loads(sj.read_text(encoding='utf-8'))
    print("swofty.json top-level keys:", list(sd.keys()))
    for k, v in sd.items():
        if k not in ('files', 'mipmaps', 'asset_groups'):
            print(f"  {k}: {str(v)[:300]}")
        elif isinstance(v, (list, dict)):
            print(f"  {k}: len={len(v)}")

st.close(); sgk.close()
