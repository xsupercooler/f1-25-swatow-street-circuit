"""Check resource overlap between shantou_n_dev.erp and ALL F1 25 second_world RTT ERPs + check ALL swofty sessions for RTT errors."""
from __future__ import annotations
import re, sys
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")

ar_st = erp.ErpFile.open(ST)
st_ids = {r.identifier: r.data() for r in ar_st.resources}
ar_st.close()

print("=== 1) OVERLAP BETWEEN shantou_n_dev.erp AND ALL second_world/*rtt* ERPs ===")
for ep in sorted((GAME / r"environment_package\second_world").rglob("*.erp")):
    if "rtt" not in str(ep).lower():
        continue
    ar = erp.ErpFile.open(ep)
    ov = []
    for r in ar.resources:
        if r.identifier in st_ids:
            same = (r.data() == st_ids[r.identifier])
            ov.append((r.identifier, same, len(r.data()), len(st_ids[r.identifier])))
    print(f"  {ep.relative_to(GAME)}: {len(ar.resources)} res, overlap={len(ov)}")
    for x in ov:
        print("   ", x)
    ar.close()

print("\n=== 2) ALL eaid:// REFS INSIDE rtt_thumb_gen_short_character.erp & rtt_podium.erp ===")
for rel in [
    r"environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp",
    r"environment_package\second_world\rtt_podium\wep\rtt_podium.erp",
]:
    ar = erp.ErpFile.open(GAME / rel)
    refs = set()
    for r in ar.resources:
        for m in re.finditer(rb'eaid://[^\x00"\'<> ]+', r.data()):
            refs.add(m.group(0).decode())
    ar.close()
    print(f"  {Path(rel).name}: {len(refs)} refs")
    for u in sorted(refs):
        in_st = u in st_ids
        print(f"    [in_ST={in_st}] {u}")

print("\n=== 3) CHECK ALL SWOFTY SESSIONS FOR RENDER_TO_TARGET ERRORS ===")
sess_root = Path(r"D:\Codex\RacingGame\.sp\joint-fixtag-20261206\sessions")
for lp in sorted(sess_root.rglob("loader.log"))[-8:]:
    txt = lp.read_text(encoding="utf-8", errors="ignore")
    rtts = [l for l in txt.splitlines() if "RENDER_TO_TARGET" in l or "UI_THUMBNAIL" in l or "BroadcastGridRundown" in l]
    print(f"  {lp.parent.parent.name}/{lp.parent.name}: {len(rtts)} hits")
    for l in rtts[:5]:
        print("   ", l[:200])
