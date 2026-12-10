"""Ultra-focused 5-point root-cause check for Black Driver Portraits (Item #3):
1. Check ALL fields of `podium$rtt_placement`, `podium$tunnel_rtt_Driver_Default_Head`, `podium$LitPlanarReflection` in SG vs ZV vs ST.
2. Decode the EXACT channel names & float values changed in `sequence_data.timeofday.tod` & `weather.tod`!
3. Compare `BakedLightList` (`eaid://ego_package/baked_light_list`) in SG vs ZV vs ST!
4. Compare `world_space_light_map_d.dds` header & values in SG vs ST!
5. Check ALL `shantou_n_dev-lights.layer` `Skylight` + `WorldLightMap` + `SpotLight` fields vs SG & ZV & `rtt_thumb_gen`!
"""
from __future__ import annotations
import struct, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")
SG_COM = GAME / r"environment_package\tracks\singapore\wep\singapore_common.erp"
ZV_COM = GAME / r"environment_package\tracks\zandvoort\wep\zandvoort_common.erp"

print("=== 1) FULL FIELDS OF rtt_placement, tunnel_rtt_Driver_Default_Head, LitPlanarReflection ===")
for tag, p in [("SG", SG_COM), ("ZV", ZV_COM), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    r = next(rr for rr in ar.resources if rr.identifier.endswith("-podium.layer"))
    pk = pkg.lesen(r.data())
    print(f"--- {tag} ---")
    for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = str(pk.wert(pk.feld(b, "name").wert))
        tpl = str(pk.wert(pk.feld(b, "template").wert))
        if any(k in nm for k in ("rtt", "LitPlanar")):
            ov = pk.feld(b, "overrides").wert.ziel
            out = {}
            for f in ov.felder:
                fn = str(pk.wert(f.name))
                sub = {}
                if f.wert.typ == 0x80:
                    for sf in f.wert.ziel.felder:
                        sfn = str(pk.wert(sf.name))
                        val = pk.wert(sf.wert)
                        if sfn == "transform":
                            M = np.array(val, dtype=np.float64).reshape(4, 4)
                            sub["M_rows"] = [np.round(M[i], 3).tolist() for i in range(4)]
                        else:
                            sub[sfn] = val
                out[fn] = sub
            print(" ", nm, f"({tpl}):", out)
    ar.close()

print("\n=== 2) DECODE `sequence_data.timeofday.tod` & `weather.tod` DIFFS ===")
a1 = erp.ErpFile.open(GAME / r"environment_package\second_world\f1_world\wep\f1_world.erp")
a2 = erp.ErpFile.open(ST)
for fn in ("sequence_data.timeofday.tod", "sequence_data.weather.tod"):
    u = f"eaid://environment_package/core_assets/sequence_data/{fn}"
    d1, d2 = a1.find(u).data(), a2.find(u).data()
    # Find nearest preceding ASCII string before each diff cluster!
    import re
    str_pos = [(m.start(), m.group(0).decode()) for m in re.finditer(rb"[A-Za-z_][A-Za-z0-9_ .-]{3,}", d1)]
    diffs = [i for i in range(len(d1)) if d1[i] != d2[i]]
    clusters = []
    for idx in diffs:
        if not clusters or idx > clusters[-1][1] + 24:
            clusters.append([idx, idx])
        else:
            clusters[-1][1] = idx
    print(f"  {fn}: {len(clusters)} diff clusters")
    for c0, c1 in clusters:
        prev_strs = [s for pos, s in str_pos if pos < c0][-3:]
        f1 = [round(struct.unpack_from("<f", d1, o)[0], 3) for o in range(c0 & ~3, min(len(d1)-3, (c1+4) & ~3), 4) if d1[o:o+4] != d2[o:o+4]]
        f2 = [round(struct.unpack_from("<f", d2, o)[0], 3) for o in range(c0 & ~3, min(len(d1)-3, (c1+4) & ~3), 4) if d1[o:o+4] != d2[o:o+4]]
        print(f"    bytes [{c0}..{c1}] near {prev_strs}:")
        print(f"      OFF: {f1[:12]}")
        print(f"      ST : {f2[:12]}")
a1.close(); a2.close()

print("\n=== 3) BAKED LIGHT LIST COMPARISON (SG vs ZV vs ST) ===")
for tag, p in [
    ("SG", GAME / r"environment_package\tracks\singapore\bake\singapore_light_list.bake.erp"),
    ("ZV", GAME / r"environment_package\tracks\zandvoort\bake\zandvoort_light_list.bake.erp"),
    ("ST", ST),
]:
    ar = erp.ErpFile.open(p)
    r = ar.find("eaid://ego_package/baked_light_list")
    d = r.data()
    print(f"  {tag}: len={len(d)} head_u32={struct.unpack_from('<8I', d, 0)}")
    ar.close()

print("\n=== 4) WORLD SPACE LIGHT MAP COMPARISON (SG vs ST) ===")
for tag, p in [("SG", SG_COM), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    r = next(rr for rr in ar.resources if "world_space_light_map_d.dds.image" in rr.identifier)
    t = gfx.Textur.aus_ressource(r)
    print(f"  {tag}: {r.identifier} dim={t.dimension} fmt={t.format} {t.breite}x{t.hoehe} mips={t.mips} ext={t.extern_pfad} f1_len={len(r.fragments[1].read())}")
    ar.close()
