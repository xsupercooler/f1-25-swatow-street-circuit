import sys
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, pkg
G = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
C = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"

def spot_stats(erp_path, layer_sfx, label):
    ar = erp.ErpFile.open(erp_path)
    for r in ar.resources:
        if not r.identifier.endswith(layer_sfx): continue
        pk = pkg.lesen(r.data())
        keys = Counter(); vals = {}
        n = 0
        for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            if str(pk.wert(pk.feld(b, "template").wert)) != "SpotLight": continue
            n += 1
            ov = pk.feld(b, "overrides").wert.ziel
            for fl in ov.felder:
                if str(pk.wert(fl.name)) == "SpotLight":
                    for s in pk.wert(fl.wert).felder:
                        k = str(pk.wert(s.name)); v = pk.wert(s.wert)
                        if isinstance(v, (int, float, str)):
                            keys[k] += 1
                            vals.setdefault(k, Counter())[v if not isinstance(v, float) else round(v, 1)] += 1
        print(f"\n[{label}] {r.identifier.split('/')[-1]}: {n} SpotLights")
        for k in sorted(keys):
            top = vals[k].most_common(4)
            print(f"   {k:32s} set_on={keys[k]:4d}  {top}")
    ar.close()

spot_stats(G / "singapore/wep/singapore_common.erp", "objects_lights.layer", "SG")
spot_stats(G / "las_vegas/wep/las_vegas_common.erp", "objects_lights.layer", "LV")
spot_stats(C / "rc06-r35r-3fixes-on-r35q-20261209/shantou_n_dev.erp", "-lights.layer", "ST r35r")
spot_stats(C / "rc06-r35m-final7-closeout-on-r35k2-20261209/shantou_n_dev.erp", "-lights.layer", "ST r35m")
