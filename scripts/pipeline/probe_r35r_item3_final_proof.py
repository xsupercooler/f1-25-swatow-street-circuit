import os, sys, struct, re, glob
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

print("=== 1. CHECK WHAT NON-TRACK RESOURCES shantou_n_dev.erp OVERRIDES (NOT tracks/shantou_n_dev/*) ===")
st = erp.ErpFile.open(ST_ERP)
by_prefix = {}
non_track = []
for r in st.resources:
    if '/tracks/shantou_n_dev/' not in r.identifier:
        non_track.append((r.resource_type, len(r.data()), r.identifier))
        parts = r.identifier.split('/')
        pfx = '/'.join(parts[:5])
        by_prefix[pfx] = by_prefix.get(pfx, 0) + 1

print(f"Total resources in shantou_n_dev.erp: {len(st.resources)}, non-track resources: {len(non_track)}")
for k, v in sorted(by_prefix.items(), key=lambda x: -x[1]):
    print(f"  {v:4d}  {k}")

print("\nNon-track NON-texture/NON-mesh/NON-buffer resources:")
for t, sz, nm in sorted(non_track, key=lambda x: x[2]):
    if t not in ('GfxBufferRes', 'GfxMeshRes', 'GfxModelRes', 'ModelProxyRes', 'GfxMatBindRes', 'GfxSurfaceRes', 'GfxSRVResource', 'GfxMaterialRes'):
        print(f"  {t:22s} {sz:9d}B  {nm}")

print("\n=== 2. CHECK ALL SHADER / MATERIAL / CORE_ASSETS RESOURCES IN shantou_n_dev.erp THAT DIFFER FROM F1 25 ===")
# Check if shantou_n_dev.erp contains ANY shader_package or character_package or animation_package or core_assets/shared_materials
for t, sz, nm in sorted(non_track, key=lambda x: x[2]):
    if any(k in nm.lower() for k in ['shader', 'character', 'driver', 'rtt', 'sequence', 'ego_package', 'shared_materials', 'default/textures', 'lighting']):
        print(f"  {t:22s} {sz:9d}B  {nm}")

print("\n=== 3. CHECK SINGAPORE / ZANDVOORT / MONZA / BAHRAIN: DO ANY OFFICIAL TRACK ERPs CONTAIN sequence_data OR core_assets/sky OR ego_package? ===")
for trk in ['singapore', 'zandvoort', 'monza', 'bahrain', 'las_vegas', 'baku']:
    tdir = F1_ROOT / 'environment_package' / 'tracks' / trk
    hits = []
    for p in tdir.rglob('*.erp'):
        ar = erp.ErpFile.open(p)
        for r in ar.resources:
            if any(k in r.identifier.lower() for k in ['sequence_data', 'core_assets/sky', 'ego_package/ddgi', 'ego_package/baked_light', 'blank_grey']):
                hits.append((p.name, r.resource_type, len(r.data()), r.identifier))
        ar.close()
    print(f"\n[{trk.upper()}] hits ({len(hits)}):")
    for h in hits:
        print(f"  {h[0]:32s} {h[1]:18s} {h[2]:9d}B  {h[3]}")

print("\n=== 4. CHECK rc06_r03_finish_diag.py / audit_true_tod_switch.py TO SEE IF WE OR ORIGINAL CARRIER CHANGED sequence_data ===")
mdir = Path(r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207')
for fn in ['audit_true_tod_switch.py', 'audit_all_tracks_eventgraph_and_tod.py', 'probe_r35r_definitive_item3.py']:
    p = mdir / fn
    if p.exists():
        print(f"\n--- {fn} (first 40 lines) ---")
        print('\n'.join(p.read_text(encoding='utf-8', errors='replace').splitlines()[:40]))

print("\n=== 5. CHECK IF EARLIER SHANTOU ERP (e.g. r01/r19/r20/base) HAS SAME sequence_data.timeofday.tod ===")
cands = sorted((F125 / 'assets' / 'main2-production-20261201' / 'playtest-rc06-20261207' / 'candidates').glob('*/shantou_n_dev.erp'))
print(f"Found {len(cands)} candidate ERPs; checking earliest and latest:")
for p in [cands[0], cands[-1]] if cands else []:
    ar = erp.ErpFile.open(p)
    r = next((x for x in ar.resources if x.identifier.endswith('sequence_data.timeofday.tod')), None)
    import hashlib
    print(f"  {p.parent.name}: tod={len(r.data()) if r else None}B sha={hashlib.sha256(r.data()).hexdigest()[:12] if r else None}")
    ar.close()

print("\n=== 6. CHECK SWOFTY PORTABLE DLL / CONFIG / GAMEDATABASES FOR RTT / PORTRAIT / SHANTOU ===")
sw_dir = Path(r'D:\Codex\RacingGame\spectator-director\toolchain\swofty-portable')
for dll in sw_dir.rglob('*.dll'):
    d = dll.read_bytes()
    hits = [m.group().decode('ascii', 'ignore') for m in re.finditer(rb'[A-Za-z0-9_./:-]*(?:rtt_thumb|rtt_podium|tunnel_rtt|game_rtt_tex|RENDER_TO_TARGET|StartGrid|GridRundown|driver_portrait)[A-Za-z0-9_./:-]*', d, re.I)]
    if hits:
        print(f"  DLL {dll.name} hits ({len(set(hits))}): {sorted(set(hits))[:25]}")

st.close()
