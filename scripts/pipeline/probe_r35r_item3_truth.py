import os, sys, struct, re, hashlib
from pathlib import Path

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, pkg

F1_ROOT = Path(r'D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups')
ST_ERP = Path(r'D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp')
OFF_TOD = F1_ROOT / r'environment_package\second_world\race_day_interview_pitlane_common.erp'
RTT_THM = F1_ROOT / r'environment_package\second_world\rtt_thumb_gen\wep\rtt_thumb_gen_short_character.erp'
RTT_POD = F1_ROOT / r'environment_package\second_world\rtt_podium\wep\rtt_podium.erp'
SG_KEY  = F1_ROOT / r'environment_package\tracks\singapore\probes\key_2019.erp'

st = erp.ErpFile.open(ST_ERP)

print("=== 1. CHECK IF SHANTOU CONTAINS ANY character_package / driver / rtt / ui_package / ego_package RESOURCES ===")
for r in st.resources:
    low = r.identifier.lower()
    if any(k in low for k in ['character', 'driver', 'rtt', 'ego_package', 'ui_package', 'second_world', 'trackinfo']):
        print(f"  {r.resource_type:22s} {len(r.data()):9d}B  {r.identifier}")

print("\n=== 2. CHECK ALL 13 OFFICIAL ERPs CONTAINING sequence_data.timeofday.tod & PARSE AS PKG ===")
off = erp.ErpFile.open(OFF_TOD)
for nm in ['sequence_data.timeofday.tod', 'sequence_data.weather.tod']:
    sr = next(r for r in st.resources if r.identifier.endswith(nm))
    or_ = next(r for r in off.resources if r.identifier.endswith(nm))
    sd, od = sr.data(), or_.data()
    print(f"\n[{nm}] magic: st={sd[:16]}  off={od[:16]}")
    # Try parsing as pkg
    try:
        spk = pkg.lesen(sd)
        opk = pkg.lesen(od)
        def flatten(pk, b, pfx=''):
            out = {}
            for fl in getattr(b, 'felder', []):
                fn = str(pk.wert(fl.name)) if hasattr(fl.name, 'typ') else str(fl.name)
                key = f"{pfx}.{fn}" if pfx else fn
                try: v = pk.wert(fl.wert)
                except Exception: v = fl.wert
                if hasattr(v, 'felder'):
                    out.update(flatten(pk, v, key))
                elif hasattr(v, 'werte'):
                    for i, it in enumerate(v.werte):
                        try: iv = pk.wert(it)
                        except Exception: iv = it
                        if hasattr(iv, 'felder'):
                            out.update(flatten(pk, iv, f"{key}[{i}]"))
                        else:
                            out[f"{key}[{i}]"] = iv
                else:
                    out[key] = v
            return out
        sf = flatten(spk, spk.wurzel.ziel)
        of = flatten(opk, opk.wurzel.ziel)
        diffs = [(k, of.get(k), sf.get(k)) for k in sorted(set(sf)|set(of)) if of.get(k) != sf.get(k)]
        print(f"  PKG parsed! total keys={len(sf)}, diffs={len(diffs)}")
        for k, ov, sv in diffs[:40]:
            print(f"    DIFF {k}: OFF={ov}  ST={sv}")
    except Exception as e:
        print(f"  Not PKG ({e}), checking track/curve names...")
        # Search for ASCII strings in binary TOD
        strs = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_.\-]{4,}', od)]
        diff_offs = [i for i in range(min(len(sd), len(od))) if sd[i] != od[i]]
        print(f"  Total byte diffs: {len(diff_offs)}, first 10 ranges:")
        # group contiguous diff offsets
        ranges = []
        for o in diff_offs:
            if not ranges or o > ranges[-1][1] + 16:
                ranges.append([o, o])
            else:
                ranges[-1][1] = o
        for a, b in ranges[:20]:
            prev_s = [s for pos, s in strs if pos <= a]
            lbl = prev_s[-3:] if prev_s else []
            print(f"    0x{a:04x}..0x{b:04x} ({b-a+1}B) near {lbl}")
off.close()

print("\n=== 3. CHECK keys_2019.diffuse_sh.sh ACTUAL FLOAT VALUES (SHANTOU vs SINGAPORE) ===")
r_st_sh = next(r for r in st.resources if r.identifier.endswith('keys_2019.diffuse_sh.sh'))
sg_k = erp.ErpFile.open(SG_KEY)
r_sg_sh = next(r for r in sg_k.resources if r.identifier.endswith('keys_2019.diffuse_sh.sh'))

def stats_sh(buf, lbl):
    print(f"\n[{lbl}] keys_2019.diffuse_sh.sh len={len(buf)}B, head16={buf[:16].hex()}")
    # 241936 = 16 + 241920 = 16 + 84 * 20 * 36 * 4 (84 probes * 20 TOD keys * 9 SH coeffs * 4? No: 241920 / (84*20) = 144 bytes = 36 floats = 3x12 or 9x4!)
    hdr = struct.unpack_from('<4I', buf, 0)
    print(f"  hdr4I={hdr}, payload={len(buf)-16}B, per_probe_key={(len(buf)-16)/(84*20):.1f}B")
    vals = struct.unpack_from(f'<{(len(buf)-16)//4}f', buf, 16)
    import numpy as np
    arr = np.array(vals, dtype=np.float32).reshape(20, 84, -1)  # or (84, 20, 36)
    print(f"  global min={arr.min():.4f}, max={arr.max():.4f}, mean={arr.mean():.4f}, abs_mean={np.abs(arr).mean():.4f}, nan={np.isnan(arr).sum()}, zero_frac={(arr==0).mean():.4f}")
    # Check both (20,84,36) and (84,20,36) along slot 83!
    a1 = np.array(vals, dtype=np.float32).reshape(20, 84, 36)
    a2 = np.array(vals, dtype=np.float32).reshape(84, 20, 36)
    print(f"  as (20,84,36): key0 mean={np.abs(a1[0]).mean():.3f}, key10 mean={np.abs(a1[10]).mean():.3f}, key19 mean={np.abs(a1[19]).mean():.3f} | slot0={np.abs(a1[:,0,:]).mean():.3f}, slot83={np.abs(a1[:,83,:]).mean():.3f}")
    print(f"  as (84,20,36): slot0={np.abs(a2[0]).mean():.3f}, slot83={np.abs(a2[83]).mean():.3f}")
    print(f"  first 12 floats: {[round(float(x),4) for x in vals[:12]]}")

stats_sh(r_st_sh.data(), 'SHANTOU')
stats_sh(r_sg_sh.data(), 'SINGAPORE')
sg_k.close()

print("\n=== 4. CHECK rtt_thumb_gen_short_character.wep & rtt_podium.wep DEPENDENCIES ===")
for p in [RTT_THM, RTT_POD]:
    ar = erp.ErpFile.open(p)
    print(f"\n[{p.name}] World/EventGraph/Material strings:")
    for r in ar.resources:
        if r.resource_type in ('World', 'GfxMaterialRes'):
            d = r.data()
            strs = sorted(set(s.decode('ascii', 'ignore') for s in re.findall(rb'eaid://[A-Za-z0-9_./:\-\?=&]+', d)))
            print(f"  {r.identifier}: {strs}")
    ar.close()

print("\n=== 5. CHECK IF SHANTOU HAS ANY DIFF ON rtt_thumb_gen / rtt_podium REFERENCED ASSETS ===")
st_ids = {r.identifier: len(r.data()) for r in st.resources}
for p in [RTT_THM, RTT_POD]:
    ar = erp.ErpFile.open(p)
    overlap = [r.identifier for r in ar.resources if r.identifier in st_ids]
    print(f"  Overlap between shantou_n_dev.erp and {p.name}: {len(overlap)} -> {overlap[:10]}")
    ar.close()

print("\n=== 6. CHECK SHANTOU baked_maps_ao & baked_maps_radiance & baked_light_list & lightmap_locations ===")
for nm in ['baked_light_list', 'lightmap_locations_radiance', 'baked_maps_ao', 'baked_maps_radiance']:
    r = next((x for x in st.resources if nm in x.identifier), None)
    if r:
        d = r.data()
        print(f"  {r.identifier}: {r.resource_type}, {len(d)}B, head32={d[:32].hex()}")

st.close()
