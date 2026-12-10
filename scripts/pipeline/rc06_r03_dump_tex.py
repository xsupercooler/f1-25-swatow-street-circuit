from pathlib import Path
import sys
sys.path[:0] = [
    r"D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten",
    r"D:\Codex\RacingGame\F125_Shantou\n-test\python-deps",
]
from ego import erp, grafik as gfx, grafik_textur as tex

out = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
targets = [
    "usr_rc03_b235_572687672_07_d.tif.image",
    "usr_rc03_b235_572687672_01_d.tif.image",
    "usr_rc03_leg_h02_usr_ag_125_gongyuan614_host_01_d.tif.image",
    "usr_rc03_leg_h02_usr_ag_125_gongyuan614_host_03_d.tif.image",
    "usr_rc03_leg_h01_usr_north_fg_zhenping_front_02_d.tif.image",
]
with erp.open_erp(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\shantou_n_dev.erp") as ar:
    for t in targets:
        r = next((x for x in ar.resources if x.identifier.endswith(t)), None)
        if r:
            im = tex.textur_bild(gfx.Textur.aus_ressource(r))
            p = out / f"chk_{t.split('.')[0]}.png"
            im.save(p)
            print("Saved", p.name, im.size)
