import sys
from pathlib import Path
sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, grafik as gfx
G = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
ST = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35s-portrait-ab-crewlights-on-r35r-20261209/shantou_n_dev.erp"

def dump(p, subs, n=3):
    ar = erp.ErpFile.open(p)
    c = 0
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes" and any(s in r.identifier for s in subs):
            m = gfx.Material.aus_bytes(r.data())
            k = m.konstanten()
            shader = [s for s in getattr(m, "shader", [])] if hasattr(m, "shader") else ""
            print("\n", r.identifier.split("/")[-1], getattr(m, "effekt", "") or "", )
            for kk, vv in k.items():
                print("    ", kk, vv)
            c += 1
            if c >= n: break
    ar.close()

dump(G / "singapore/wep/singapore_common.erp", ["sin_building", "building"], 2)
dump(ST, ["jinfeng148_sw", "jingang4_towers"], 3)
