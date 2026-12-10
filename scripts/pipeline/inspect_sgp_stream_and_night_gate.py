import re, sys
from pathlib import Path
from collections import Counter, defaultdict

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx

# 1) Check which (shader, slot) pairs are NATIVELY STREAMED in official singapore_common.erp!
sgp_erp = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp")
ar_sgp = erp.open_erp(sgp_erp)
by_sgp = {r.identifier: r for r in ar_sgp.resources}
srv2surf_sgp = {}
for r in ar_sgp.resources:
    if r.resource_type == "GfxSRVResource":
        raw = r.data()
        idx = raw.find(b"eaid://")
        if idx != -1:
            end = raw.find(b"\x00", idx)
            srv2surf_sgp[r.identifier] = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")

sgp_streamed_pairs = Counter()
sgp_inline_pairs = Counter()
for r in ar_sgp.resources:
    if r.identifier.endswith(".material"):
        m = gfx.Material.aus_bytes(r.data())
        sh = Path(m.shader).name
        for slot, srv_u in dict(m.texturen()).items():
            su = srv2surf_sgp.get(srv_u)
            if su and su in by_sgp and by_sgp[su].resource_type == "GfxSurfaceRes":
                t = gfx.Textur.aus_ressource(by_sgp[su])
                if t.extern_mips:
                    sgp_streamed_pairs[(sh, slot)] += 1
                else:
                    sgp_inline_pairs[(sh, slot)] += 1

print("=== OFFICIAL SINGAPORE NATIVELY STREAMED (shader, slot) PAIRS ===")
for (sh, sl), c in sgp_streamed_pairs.most_common(30):
    print(f"  STREAMED {c:4d}x  {sh:38s} | {sl}")
print("\n=== OFFICIAL SINGAPORE INLINE-ONLY (shader, slot) PAIRS ===")
for (sh, sl), c in sgp_inline_pairs.most_common(20):
    print(f"  INLINE   {c:4d}x  {sh:38s} | {sl}")

# 2) Check exact #030-08, #030-09, #132 lantern, and EA Singapore/Las Vegas/Jeddah night-gated signboard shaders!
r34i_erp = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34i-lossless-26m-vshare-on-r34h-20261209\shantou_n_dev.erp")
ar_st = erp.open_erp(r34i_erp)
print("\n=== #030-08 / #030-09 / #132 / #200 / #210 / XGY signboards exact constants ===")
for r in ar_st.resources:
    if r.identifier.endswith(".material"):
        nm = Path(r.identifier).name.lower()
        if any(k in nm for k in ("b030_", "030_08", "030_09", "rc23_smallpark_sign", "rc23_lantern", "rc23_pav", "b200_573786086_20", "b210_582929201_05")):
            m = gfx.Material.aus_bytes(r.data())
            ks = dict(m.konstanten())
            print(f"  {Path(r.identifier).name:48s} | {Path(m.shader).name:36s} | selfIllum={ks.get('me_selfIlluminationLevel')} glow={ks.get('me_glow')} keys={sorted(ks.keys())[:8]}")

# 3) Check official Las Vegas / Singapore / Jeddah signboard/neon/night shaders!
for trk in ("lasvegas", "singapore", "jeddah", "bahrain"):
    p = Path(rf"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\{trk}\wep\{trk}_common.erp")
    if not p.exists():
        continue
    a = erp.open_erp(p)
    sh_c = Counter()
    neon_ex = []
    for r in a.resources:
        if r.identifier.endswith(".material"):
            m = gfx.Material.aus_bytes(r.data())
            sh = Path(m.shader).name
            if any(k in sh.lower() for k in ("lightmap", "illum", "emiss", "bulb", "neon", "sign", "night", "window", "screen", "led")):
                sh_c[sh] += 1
                if len(neon_ex) < 6 and any(k in r.identifier.lower() for k in ("sign", "neon", "billboard", "hotel", "screen", "led", "shop")):
                    ks = dict(m.konstanten())
                    neon_ex.append((Path(r.identifier).name, sh, ks.get("me_selfIlluminationLevel"), ks.get("me_glow"), list(ks.keys())[:6]))
    print(f"\n=== OFFICIAL {trk.upper()} EMISSIVE/NIGHT SHADERS ===")
    for sh, c in sh_c.most_common(12):
        print(f"  {c:4d}x  {sh}")
    for ex in neon_ex:
        print(f"    ex: {ex}")
