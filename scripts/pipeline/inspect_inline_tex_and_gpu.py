import json, sys
from pathlib import Path
from collections import Counter, defaultdict

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

ERP_PATH = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34h-pav04-and-692colonnade-20261209\shantou_n_dev.erp")
ar = erp.open_erp(ERP_PATH)
by_id = {r.identifier: r for r in ar.resources}

# 1) Exact breakdown of ALL inline-only GfxSurfaceRes (397.68 MiB!)
cats = defaultdict(lambda: [0, 0])  # bytes, count
top_inline = []
for r in ar.resources:
    if r.resource_type != "GfxSurfaceRes":
        continue
    t = gfx.Textur.aus_ressource(r)
    if t.extern_mips:
        continue
    raw_px = sum(len(f.read()) for f in r.fragments[1:])
    rid = r.identifier
    nm = rid.split("/")[-1].lower()
    if "baked_maps_radiance" in nm:
        c = "baked_maps_radiance"
    elif "baked_maps_ao" in nm:
        c = "baked_maps_ao"
    elif "worldlightmap" in nm:
        c = "worldlightmap"
    elif "_lm." in nm:
        c = "emissive_lightmap (_lm)"
    elif "shantou_n_dev" in rid.lower() and nm.startswith("usr_"):
        if "_n." in nm:
            c = "shantou_usr_normal_inline"
        elif "_s." in nm:
            c = "shantou_usr_surface_inline"
        else:
            c = "shantou_usr_diffuse_other_inline"
    elif "shantou_n_dev" in rid.lower():
        c = "shantou_non_usr_inline"
    elif "sky" in rid.lower() or "probe" in rid.lower() or "cubemap" in rid.lower():
        c = "sky_cubemap_probe"
    else:
        c = "other_ea_package_inline"
    cats[c][0] += raw_px
    cats[c][1] += 1
    top_inline.append((raw_px, t.breite, t.hoehe, t.schichten, t.format_info[3], c, rid))

print("=== INLINE-ONLY GfxSurfaceRes BREAKDOWN ===")
tot_b = sum(v[0] for v in cats.values())
for k, (b, cnt) in sorted(cats.items(), key=lambda kv: -kv[1][0]):
    print(f"  {k:34s}: {b/1048576:7.2f} MiB ({cnt:4d} tex)")
print(f"  TOTAL INLINE-ONLY                 : {tot_b/1048576:7.2f} MiB")

print("\nTop 25 largest inline-only textures:")
for b, w, h, sc, fm, c, rid in sorted(top_inline, reverse=True)[:25]:
    print(f"  {b/1048576:6.2f} MiB | {w:4d}x{h:4d}x{sc} {fm:16s} | {c:28s} | {rid.split('/')[-1]}")

# 2) Check `single_lod_only` models (3.03 M instanced tris!)
inst_cnt = Counter()
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell:
                inst_cnt[ins.modell.split("?")[0]] += 1

single_lod = []
for mb, cnt in inst_cnt.items():
    rm = by_id.get(mb + "?model")
    if not rm:
        continue
    mod = gfx.GfxModell.aus_bytes(rm.data())
    if len(mod.mesh_kennungen) == 1:
        m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
        tris = sum(z.index_anzahl // 3 for z in m0.zeichnungen)
        single_lod.append((cnt * tris, cnt, tris, len(m0.zeichnungen), Path(mb).name))

single_lod.sort(reverse=True)
print(f"\n=== SINGLE-LOD-ONLY ACTIVE MODELS ({len(single_lod)} models, {sum(x[0] for x in single_lod)/1e6:.2f}M instanced tris!) ===")
for tot, c, t, d, nm in single_lod[:20]:
    print(f"  {tot/1e6:5.3f}M tris ({c:3d}x {t:7d}t, {d:2d} draws) | {nm}")

# 3) Check Singapore's `singapore_night` / `singapore_common` baked_maps_radiance / baked_maps_ao!
sgp_dir = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore")
print("\nSingapore all .erp files under tracks/singapore:")
for p in sorted(sgp_dir.rglob("*.erp")):
    print(f"  {p.relative_to(sgp_dir)} : {p.stat().st_size/1048576:.2f} MiB")
