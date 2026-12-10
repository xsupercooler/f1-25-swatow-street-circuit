import json
import sys
from pathlib import Path
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx

inv_path = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\n-landmark-integration\haibin-landward-full-massing-r01\source\inventory.json")
inv = json.loads(inv_path.read_text(encoding="utf-8"))
print("Inventory type:", type(inv), "keys/len:", list(inv.keys()) if isinstance(inv, dict) else len(inv))

def find_way(obj):
    if isinstance(obj, dict):
        for k in ("way", "osm_id", "id", "way_id"):
            if str(obj.get(k, "")) == "527264692":
                return obj
        for v in obj.values():
            r = find_way(v)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for it in obj:
            r = find_way(it)
            if r is not None:
                return r
    return None

w692 = find_way(inv)
print("Found 527264692 in inventory:", json.dumps(w692, indent=2, ensure_ascii=False)[:2500] if w692 else None)

# Also inspect footprint-registration JSON from Codex evidence!
fp_path = Path(r"D:\Codex\RacingGame\F125_Shantou\handoffs\20261206-antigravity\comm\joint-crash\evidence\night-drive-runs\20261209-032856-r34a-integrated-r33bec-realfront-96239cce-shantou-midday-f30965-77fac9\r34a-start-footprint-registration.json")
if fp_path.exists():
    fp = json.loads(fp_path.read_text(encoding="utf-8"))
    print("\nfootprint-registration keys:", list(fp.keys()) if isinstance(fp, dict) else len(fp))
    print(json.dumps(fp, indent=2, ensure_ascii=False)[:2000])
