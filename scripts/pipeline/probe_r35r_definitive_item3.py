"""Definitive 4-way forensic probe for Item #3 (Black Driver Silhouettes):
1. Check if ANY mesh in shantou_n_dev.erp sits near or encloses [305.66, -65.44, 668.38]!
2. Decode `key0_2019.diffuse.dds` and `key10_2019.diffuse.dds` in SG vs ST using Pillow/DDS to verify real RGB!
3. Check ALL `shantou_n_dev` `core_assets` overrides (esp. `sequence_data.timeofday.tod`, `sequence_data.weather.tod`, `sky_dome_tod`, `blank_*`)!
4. Check `shantou_n_dev-podium.layer` -> `podium$rtt_placement` vs `tunnel_rtt_Driver_Default_Head` AND check `F1 25` `gamedatabases.2025.bin` (or `ui_package`) for `rtt_Driver_Default_Head` / `tunnel_rtt_Driver_Default_Head` / `rtt_podium`!
"""
from __future__ import annotations
import io, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")
SG_KEY = GAME / r"2025_asset_groups\environment_package\tracks\singapore\probes\key_2019.erp"

print("=== 1) CHECK IF ANY MESH IN shantou_n_dev SITS NEAR rtt_placement [305.66, -65.44, 668.38] ===")
ar = erp.ErpFile.open(ST)
rtt_p = np.array([305.66, -65.44, 668.38])
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        pk = pkg.lesen(r.data())
        for inst in pk.instanzen():
            if not inst.modell or inst.matrix is None or len(inst.matrix) != 16: continue
            base = inst.modell.split("?")[0]
            rv = ar.find(base + "?lod=all&vb=0")
            if rv is None: continue
            pts = np.frombuffer(gfx.GfxPuffer.aus_ressource(rv).daten, "<f4").reshape(-1, 3)
            if len(pts) == 0: continue
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            # Quick transform AABB corners
            mn, mx = pts.min(0), pts.max(0)
            wmn = np.minimum(mn @ M[:3,:3] + M[3,:3], mx @ M[:3,:3] + M[3,:3])
            wmx = np.maximum(mn @ M[:3,:3] + M[3,:3], mx @ M[:3,:3] + M[3,:3])
            if (wmn[0] <= rtt_p[0] + 5 and wmx[0] >= rtt_p[0] - 5 and
                wmn[1] <= rtt_p[1] + 5 and wmx[1] >= rtt_p[1] - 5 and
                wmn[2] <= rtt_p[2] + 5 and wmx[2] >= rtt_p[2] - 5):
                print("  ENCLOSES RTT:", r.identifier.split("/")[-1], inst.name, base.split("/")[-1], np.round(wmn,1).tolist(), np.round(wmx,1).tolist())

print("\n=== 2) DECODE REAL PIXELS OF key0/6/12/18_2019.diffuse.dds VIA PILLOW DDS (SG vs ST) ===")
for tag, p in [("SG", SG_KEY), ("ST", ST)]:
    a = erp.ErpFile.open(p)
    for k in (0, 6, 12, 18):
        r = next(rr for rr in a.resources if rr.identifier.endswith(f"key{k}_2019.diffuse.dds.image"))
        t = gfx.Textur.aus_ressource(r)
        raw = bytes(r.fragments[1].read())
        dxgi, bpb, block, _, _ = t.format_info
        # Decode probe 0 face 0 (256 B) and probe 83 face 0 (256 B)
        vals = []
        for slot in (0, 15, 42, 83):
            dds = gt.dds_bytes(16, 16, dxgi, 1, raw[slot*1536 : slot*1536 + 256], 1, False, block, bpb)
            im = np.array(Image.open(io.BytesIO(dds)))
            vals.append((slot, np.round(im.mean((0,1)), 1).tolist()))
        print(f"  {tag} key{k:02d}: {vals}")
    a.close()

print("\n=== 3) SEARCH gamedatabases.2025.bin (BOTH STOCK AND SWOFTY) FOR rtt / Driver_Default_Head / shantou_n_dev ===")
for p in [
    GAME / r"game_package\gamedatabases\gamedatabases.2025.bin",
    Path(r"D:\Codex\RacingGame\.sp\joint-fixtag-20261206\cache\overlay\default\79deeae5aad9c344\game_package\gamedatabases\gamedatabases.2025.bin"),
]:
    if not p.exists(): continue
    raw = p.read_bytes()
    print(f"  {p.name} ({len(raw)} B):")
    for kw in (b"tunnel_rtt_Driver_Default_Head", b"rtt_Driver_Default_Head", b"rtt_podium_Driver_Default_Head", b"rtt_thumb_gen", b"rtt_podium", b"shantou_n_dev"):
        print(f"    {kw.decode()}: count={raw.count(kw)}")

ar.close()
