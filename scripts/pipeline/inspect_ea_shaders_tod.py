import re, sys
from pathlib import Path

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp

SH_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25\shader_package_2025")

# Inspect key candidate shaders & scan all .sm51.erp for material parameter names mentioning night/day/tod/switch/auto/illum!
for sp in sorted(SH_DIR.glob("*.sm51.erp")):
    nm = sp.name.lower()
    if any(k in nm for k in ("auto_illum", "lights_switch", "bulb", "object_opaque", "lightmap", "emiss", "night", "window", "sign", "neon", "led", "screen", "glow")):
        try:
            ar = erp.open_erp(sp)
            print(f"\n=== {sp.name} ({len(ar.resources)} res) ===")
            for r in ar.resources:
                raw = b"".join(f.read() for f in r.fragments)
                # Extract me_* material parameter names and night/tod/switch keywords!
                me_params = sorted(set(m.decode("ascii", errors="ignore") for m in re.findall(rb"me_[A-Za-z0-9_]{2,40}", raw)))
                tod_keys = sorted(set(m.decode("ascii", errors="ignore") for m in re.findall(rb"[A-Za-z0-9_]{0,20}(?:nightLight|NightLight|timeOfDay|TimeOfDay|autoIllum|AutoIllum|dayNight|DayNight|switch|Switch)[A-Za-z0-9_]{0,20}", raw)))
                if me_params or tod_keys:
                    print(f"  {Path(r.identifier).name:45s} me={me_params[:18]}")
                    if tod_keys:
                        print(f"    tod_keys={tod_keys[:12]}")
        except Exception as e:
            print(f"  err {sp.name}: {e}")
