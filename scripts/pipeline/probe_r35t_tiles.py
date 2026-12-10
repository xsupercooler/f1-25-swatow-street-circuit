import sys, json, collections
sys.path[:0] = [r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207', r'D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten', r'D:\Codex\RacingGame\F125_Shantou\n-test\python-deps']
from ego import erp, licht, pkg
ar = erp.ErpFile.open(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35s-portrait-ab-crewlights-on-r35r-20261209\shantou_n_dev.erp')
E = licht.Lichtkarte.aus_bytes(ar.find(licht.LML_RADIANCE_KENNUNG).data()).eintraege
rows = json.load(open(r'D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\r35t_building_radiance_audit.json'))
byuid = {e.uid.hex(): e for e in E}
def ov(a, b): return not (a.u + a.groesse <= b.u or b.u + b.groesse <= a.u or a.v + a.groesse <= b.v or b.v + b.groesse <= a.v)
L1 = [e for e in E if e.schicht == 1]
print('L1 entries', len(L1), collections.Counter(round(e.groesse, 4) for e in L1).most_common(8))
pk = pkg.lesen(ar.find('eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer').data())
mdl = {i.name: i.modell for i in pk.instanzen()}
cnt = collections.Counter(m for m in mdl.values() if m)
for r in rows:
    if r['h'] > 28 and r['schicht'] == 1:
        e = byuid[r['uid']]
        n = sum(1 for o in L1 if o is not e and ov(e, o))
        print(f"{r['name'][:50]:50s} h={r['h']:5.1f} px4k={e.groesse*4096:6.1f} uv=({e.u:.4f},{e.v:.4f}) overlaps={n} shared={cnt.get(mdl.get(r['name']),0)} mean={r['rad_mean']:.1f}")
