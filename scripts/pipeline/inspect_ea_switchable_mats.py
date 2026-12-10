import sys
from pathlib import Path

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx

TRACKS_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks")
targets = ("object_auto_illuminate", "lights_switchable", "lightmap_object_opaque.nefx2", "lightmap_object_opaque_forward", "radiance_object_opaque", "bulb_emissive", "bulb_opaque", "screen_static")

for trk in ("abu_dhabi", "bahrain", "jeddah", "las_vegas", "lasvegas", "qatar", "singapore", "monaco", "baku"):
    tdir = TRACKS_ROOT / trk / "wep"
    if not tdir.exists():
        continue
    for cerp in sorted(tdir.glob("*common*.erp")):
        ar = erp.open_erp(cerp)
        found = []
        for r in ar.resources:
            if r.identifier.endswith(".material"):
                m = gfx.Material.aus_bytes(r.data())
                sh = Path(m.shader).name
                if any(t in sh.lower() for t in targets):
                    found.append((Path(r.identifier).name, sh, dict(m.konstanten()), dict(m.texturen())))
        if found:
            print(f"\n=== {trk.upper()} ({len(found)} hits) ===")
            seen_sh = set()
            for nm, sh, ks, tx in found:
                if sh not in seen_sh:
                    seen_sh.add(sh)
                    print(f"  [{sh}] {nm}")
                    print(f"    consts: { {k: v for k, v in ks.items() if 'HeapIndex' not in k} }")
                    print(f"    tex:    { {k: Path(v).name for k, v in tx.items()} }")
