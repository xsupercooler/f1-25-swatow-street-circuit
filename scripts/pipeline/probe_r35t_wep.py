import sys, json
sys.path[:0] = [r'D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten', r'D:\Codex\RacingGame\F125_Shantou\n-test\python-deps']
from ego import erp, pkg
ar = erp.ErpFile.open(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35s-portrait-ab-crewlights-on-r35r-20261209\shantou_n_dev.erp')
r = ar.find('eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev_common.wep')
pk = pkg.lesen(r.data())
print('kennung', pk.kennung)
c = pk.inhalt()
print(json.dumps(c, ensure_ascii=False)[:1500])
w = pk.wurzel.ziel
for f in w.felder:
    print('field', pk.wert(f.name), hex(f.wert.typ), f.wert.ziel.kennung if f.wert.typ == 0x80 and f.wert.ziel else '')
lay = pk.feld(w, 'layers').wert.ziel
print('layers block', lay.kennung, lay.datentyp, getattr(lay, 'bereichslaenge', None), len(lay.werte))
print(lay.werte[:3])
ar.close()
