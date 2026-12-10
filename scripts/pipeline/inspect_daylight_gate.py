import json, sys
from pathlib import Path

p = Path(r"D:\Codex\RacingGame\F125_Shantou\handoffs\20261206-antigravity\comm\joint-crash\evidence\codex-r34c-native-daylight-shaders.json")
d = json.loads(p.read_text(encoding="utf-8"))
print("Top keys:", list(d.keys()))
for sh, info in d.get("shader_programs", {}).items():
    refs = set()
    for pr in info.get("programs", []):
        for k, v in pr.get("referenced_register_components", {}).items():
            refs.add((k, str(v)))
    print(f"  SHADER {sh:40s}: progs={len(info.get('programs', [])):2d} | cbuf_refs={sorted(refs)}")

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx
ar = erp.open_erp(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34i-lossless-26m-vshare-on-r34h-20261209\shantou_n_dev.erp")
print("\nSignboard & #030-08 / #132 materials in r34i:")
for r in ar.resources:
    rl = r.identifier.lower()
    if r.identifier.endswith(".material") and any(k in rl for k in ("030", "signboard", "lantern", "210", "200")):
        m = gfx.Material.aus_bytes(r.data())
        if "lightmap" in m.shader.lower() or "bulb" in m.shader.lower() or "030" in rl:
            k_dict = dict(m.konstanten())
            si = k_dict.get("me_selfIlluminationLevel")
            gl = k_dict.get("me_glow")
            if si is not None or "030_08" in rl or "030_09" in rl or "signboard" in rl:
                print(f"  {Path(r.identifier).name:50s} | {Path(m.shader).name:36s} | selfIllum={si} glow={gl}")
