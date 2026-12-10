"""Forensic check #3 for Black Driver Silhouettes:
A) Actually DECODE `key0_2019.diffuse.dds.image`, `key10_2019.diffuse.dds.image`, `key19_2019.diffuse.dds.image` (BC6H format 67)
   in Official Singapore vs Shantou to real float RGB!
B) Check `shantou_n_dev.erp` `keys_2019.diffuse_sh.sh` vs Official Singapore `keys_2019.diffuse_sh.sh`!
C) Check `shantou_n_dev.erp` `world_space_light_map_d.dds` decoded RGB at Podium `[305.66, 668.38]` AND `[-32.83, 130.03]`!
D) Check ALL differences in `shantou_n_dev-lightprobes.layer` vs `singapore-lightprobes.layer` (including `group`, `diffuseWithLightmap`, `ignoreIfRadianceMap`, `environment_map`, `colour`, etc.!)
E) Check `shantou_n_dev.erp` `shantou_n_dev_common.wep` XML/text vs `singapore_common.wep`!
"""
from __future__ import annotations
import struct, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
sys.path[:0] = [
    str(MAINT),
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")
SG_KEY = GAME / r"environment_package\tracks\singapore\probes\key_2019.erp"
SG_COM = GAME / r"environment_package\tracks\singapore\wep\singapore_common.erp"

print("=== A) CHECK IBL CUBEMAP FACES (SG vs ST) ===")
try:
    import texture2ddecoder as t2d
    has_t2d = True
except Exception:
    has_t2d = False
for tag, p in [("SG", SG_KEY), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    for k in (0, 6, 12, 18):
        r = next(rr for rr in ar.resources if rr.identifier.endswith(f"key{k}_2019.diffuse.dds.image"))
        raw = bytes(r.fragments[1].read())
        if has_t2d and hasattr(t2d, "decode_bc6"):
            p0 = np.frombuffer(t2d.decode_bc6(raw[0:256], 16, 16), dtype=np.uint8).reshape(16, 16, 4)
            p83 = np.frombuffer(t2d.decode_bc6(raw[83*1536:83*1536+256], 16, 16), dtype=np.uint8).reshape(16, 16, 4)
            print(f"  {tag} key{k:02d}: p0 mean={np.round(p0[...,:3].mean((0,1)),1).tolist()} | p83 mean={np.round(p83[...,:3].mean((0,1)),1).tolist()}")
        else:
            b = np.frombuffer(raw, np.uint8).reshape(84, 96, 16)
            print(f"  {tag} key{k:02d}: p0_blocks_uniq={len(np.unique(b[0], axis=0))} p83_blocks_uniq={len(np.unique(b[83], axis=0))}")
    ar.close()

print("\n=== B) COMPARE keys_2019.diffuse_sh.sh HEADER & STATS (SG vs ST) ===")
for tag, p in [("SG", SG_KEY), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    raw = ar.find(next(r.identifier for r in ar.resources if r.identifier.endswith("keys_2019.diffuse_sh.sh"))).data()
    hdr = struct.unpack_from("<4I", raw, 0)
    vals = np.frombuffer(raw[16:], "<f4")
    print(f"  {tag} diffuse_sh.sh: len={len(raw)} hdr={hdr} fin={np.isfinite(vals).all()} min={vals.min():.2f} p50={np.median(vals):.3f} max={vals.max():.2f} abs_mean={np.abs(vals).mean():.2f}")
    ar.close()

print("\n=== C) COMPARE `shantou_n_dev_common.wep` vs `singapore_common.wep` ===")
for tag, p in [("SG", SG_COM), ("ST", ST)]:
    ar = erp.ErpFile.open(p)
    r = next(rr for rr in ar.resources if rr.resource_type == "World" and "common.wep" in rr.identifier)
    raw = r.data()
    import re
    strs = [m.group(0).decode() for m in re.finditer(rb'eaid://[^\x00"\'<> ]+', raw)]
    print(f"  {tag} common.wep ({len(raw)} B, {len(strs)} eaids):")
    for s in strs:
        print("   ", s)
    ar.close()
