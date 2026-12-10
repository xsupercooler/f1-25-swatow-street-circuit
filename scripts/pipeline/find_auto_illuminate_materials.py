"""1) Extract exact material parameter names, types, defaults, and texture slots of `object_auto_illuminate.nefx2`
   from `object_auto_illuminate.nefx2.sm51.erp` AND search ALL ERPs in F1 25 (incl. core_assets, frontend, etc.)
   for any real shipped `.material` file using `object_auto_illuminate.nefx2` (so we can clone a 100% valid
   EA binary `.material` resource!).
2) Also check ALL ERPs in `shader_package_2025` for any other `auto_illuminate` or `skyLights`-gated shader!
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")

# 1) Inspect object_auto_illuminate.nefx2 shader reflection strings (material parameter names!)
with erp.open_erp(GAME / "shader_package_2025/object_auto_illuminate.nefx2.sm51.erp") as ar:
    res = next(r for r in ar.resources if r.identifier.endswith("/object_auto_illuminate.nefx2"))
    body = res.data()
    # Extract all `me_*` strings from the shader metadata!
    me_names = sorted(set(m.decode("ascii") for m in re.findall(rb"me_[A-Za-z0-9_]+", body)))
    print("=== object_auto_illuminate.nefx2 MATERIAL PARAMETERS (`me_*`) ===")
    for nm in me_names:
        print(" ", nm)
    # Also find exact order in the material parameter metadata block before DXBC!
    first_dxbc = body.find(b"DXBC")
    hdr_strings = [m.decode("ascii") for m in re.findall(rb"me_[A-Za-z0-9_]+", body[:first_dxbc])]
    print("  Ordered me_* before first DXBC:", hdr_strings)

# 2) List ALL shader ERPs in shader_package_2025 whose name mentions illum / night / auto / sky / light / sign / neon / window / glow!
print("\n=== ALL CANDIDATE SHADER ERPs IN shader_package_2025 ===")
for p in sorted((GAME / "shader_package_2025").glob("*.sm51.erp")):
    if any(k in p.name.lower() for k in ("illum", "night", "auto", "light", "bulb", "glow", "emiss", "screen", "jumbo", "window", "sign")):
        print(" ", p.name)

# 3) Search ALL ERPs under 2025_asset_groups for ANY shipped GfxMaterialRes using `object_auto_illuminate`!
print("\n=== SEARCH ALL 2025_asset_groups ERPs FOR SHIPPED `object_auto_illuminate` .material ===")
hits = []
for p in sorted((GAME / "2025_asset_groups").rglob("*.erp")):
    if "ai" in p.parts or "audio" in p.parts or "probes" in p.parts:
        continue
    try:
        raw = p.read_bytes()
        if b"object_auto_illuminate" not in raw:
            continue
        with erp.open_erp(p) as ar:
            for r in ar.resources:
                if r.resource_type == "GfxMaterialRes":
                    m = gfx.Material.aus_bytes(r.data())
                    if "object_auto_illuminate" in m.shader:
                        hits.append((str(p.relative_to(GAME)), r.identifier, dict(m.konstanten()), dict(m.texturen())))
    except Exception:
        pass
print(f"Found {len(hits)} shipped `object_auto_illuminate` materials across F1 25!")
for h in hits[:15]:
    print("  ERP:", h[0])
    print("    MAT:", h[1])
    print("    CONST:", h[2])
    print("    TEX:", h[3])
