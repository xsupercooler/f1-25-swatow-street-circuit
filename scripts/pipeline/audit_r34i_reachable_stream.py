"""Audit exact reachable inline textures on frozen `r34i` strictly via:
WOInstances (all .layer) -> ModelProxyRes / GfxModelRes -> GfxMatBindRes (.emb) + TerrainRes
-> GfxMaterialRes -> GfxSRVResource -> GfxSurfaceRes!
Matches Codex R34-017 exact routing (`1,083` reachable inline textures / `111.28 MiB`) and classifies
every texture by suffix, material slot (diffuse/normal/surface/lightmap/other), shader, format,
alias SRVs, and safe streamable savings (<= 64px native inline tail).
"""
import json, re, struct, sys
from pathlib import Path
from collections import Counter, defaultdict

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

R34I_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34i-lossless-26m-vshare-on-r34h-20261209\shantou_n_dev.erp")
ar = erp.open_erp(R34I_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1) Build global reverse index of SRV -> SurfaceRes
srv_to_surf = {}
surf_to_srvs = defaultdict(list)
for r in ar.resources:
    if r.resource_type == "GfxSRVResource":
        raw = r.data()
        idx = raw.find(b"eaid://")
        if idx != -1:
            end = raw.find(b"\x00", idx)
            tgt = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
            srv_to_surf[r.identifier] = tgt
            surf_to_srvs[tgt].append(r.identifier)

# 2) Trace reachable models & terrains from all .layer WOInstances + TerrainRes
active_model_bases = set()
active_emb_uris = set()
active_mat_uris = set()

for r in ar.resources:
    if r.identifier.endswith(".layer"):
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell:
                mb = ins.modell.split("?")[0]
                active_model_bases.add(mb)
                # Also check ModelProxyRes (?render) or matching .emb
                for cand in (ins.modell, mb + "?render", mb.replace(".idf", ".emb?context=default"), mb.replace(".idf", ".emb?context=render")):
                    if cand in by_id:
                        raw = by_id[cand].data()
                        for m in re.findall(rb"eaid://[^\x00]+", raw):
                            u = m.decode("ascii", errors="replace")
                            if ".emb" in u:
                                active_emb_uris.add(u)
                            elif u.endswith(".material"):
                                active_mat_uris.add(u)

# Also check all .emb belonging to any active_model_base
for r in ar.resources:
    if r.resource_type == "GfxMatBindRes":
        stem = r.identifier.split("?")[0].replace(".emb", ".idf")
        if stem in active_model_bases or r.identifier in active_emb_uris:
            active_emb_uris.add(r.identifier)
            for m in re.findall(rb"eaid://[^\x00]+", r.data()):
                u = m.decode("ascii", errors="replace")
                if u.endswith(".material"):
                    active_mat_uris.add(u)

# Also check TerrainRes materials!
for r in ar.resources:
    if r.resource_type == "TerrainRes":
        for m in re.findall(rb"eaid://[^\x00]+", r.data()):
            u = m.decode("ascii", errors="replace")
            if u.endswith(".material"):
                active_mat_uris.add(u)

# Also check .layer direct material references (decals, skies, etc.)
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        for m in re.findall(rb"eaid://[^\x00]+", r.data()):
            u = m.decode("ascii", errors="replace")
            if u.endswith(".material"):
                active_mat_uris.add(u)

print(f"Active model bases: {len(active_model_bases)}, active EMBs: {len(active_emb_uris)}, active Materials: {len(active_mat_uris)}")

# 3) Trace Materials -> SRVs -> Surfaces!
surf_slots = defaultdict(set)
surf_shaders = defaultdict(set)
surf_mats = defaultdict(set)
for mu in active_mat_uris:
    rm = by_id.get(mu)
    if rm is None:
        continue
    mat = gfx.Material.aus_bytes(rm.data())
    sh = Path(mat.shader).name
    for slot, srv_u in dict(mat.texturen()).items():
        surf_u = srv_to_surf.get(srv_u)
        if surf_u and surf_u in by_id:
            surf_slots[surf_u].add(slot)
            surf_shaders[surf_u].add(sh)
            surf_mats[surf_u].add(mu)

print(f"Total reachable surfaces via active materials: {len(surf_slots)}")

# Classify reachable inline-only surfaces!
inline_reach = []
for su, slots in sorted(surf_slots.items()):
    r = by_id[su]
    if r.resource_type != "GfxSurfaceRes":
        continue
    t = gfx.Textur.aus_ressource(r)
    if t.extern_mips:
        continue
    raw_px = sum(len(f.read()) for f in r.fragments[1:])
    inline_reach.append((raw_px, su, t, sorted(slots), sorted(surf_shaders[su]), len(surf_to_srvs[su])))

print(f"Reachable INLINE-ONLY surfaces: {len(inline_reach)} ({sum(x[0] for x in inline_reach)/1048576:.2f} MiB)")

# Check streamability breakdown!
safe_bc_fmts = {"BC1_UNORM", "BC1_UNORM_SRGB", "BC2_UNORM", "BC2_UNORM_SRGB", "BC3_UNORM", "BC3_UNORM_SRGB", "BC4_UNORM", "BC5_UNORM", "BC7_UNORM", "BC7_UNORM_SRGB"}
by_suffix = defaultdict(lambda: [0, 0, 0])  # count, total_B, save_B
by_slot_cat = defaultdict(lambda: [0, 0, 0])
by_shader = Counter()
skipped_reasons = Counter()
streamable = []

def compute_split(t):
    # Compute exact mip byte sizes for 2D BC texture
    _, bpb, is_bc, fname, _ = t.format_info
    if not is_bc or fname not in safe_bc_fmts or t.dimension != 2 or t.schichten != 1 or t.tiefe != 1:
        return None, "non_bc_or_array_or_3d"
    # Keep tail where max(w_cur, h_cur) <= 64 and inl_mips >= 4 (or min(w_cur, h_cur) >= 32 for non-square, like EA!)
    w, h = t.breite, t.hoehe
    if max(w, h) <= 64 or t.mips <= 4:
        return None, "already_le_64px_or_few_mips"
    mip_sizes = []
    cw, ch = w, h
    for mi in range(t.mips):
        bw = max(1, (cw + 3) // 4)
        bh = max(1, (ch + 3) // 4)
        mip_sizes.append((cw, ch, bw * bh * bpb))
        cw = max(1, cw // 2)
        ch = max(1, ch // 2)
    # Find smallest k >= 1 such that remaining tail has max(w_k, h_k) <= 64 (or if rectangular, min >= 32 & inl_mips >= 4)
    k = 0
    for i in range(1, t.mips - 3):  # keep at least 4 inline mips!
        wk, hk, _ = mip_sizes[i]
        if max(wk, hk) <= 64:
            k = i
            break
    if k == 0:
        # Try rectangular EA rule: min(wk, hk) >= 32 and max(wk, hk) <= 256 and inl_mips >= 4
        for i in range(1, t.mips - 3):
            wk, hk, _ = mip_sizes[i]
            if min(wk, hk) >= 32 and max(wk, hk) <= 256:
                k = i
    if k == 0:
        return None, "no_valid_ea_split"
    ext_b = sum(s for _, _, s in mip_sizes[:k])
    inl_b = sum(s for _, _, s in mip_sizes[k:])
    return (k, mip_sizes[k][0], mip_sizes[k][1], t.mips - k, ext_b, inl_b), "ok"

for raw_px, su, t, slots, shaders, n_srvs in inline_reach:
    # Check lightmap / emissive slot safety
    has_lm = any("lightmap" in s.lower() or "emissive" in s.lower() or "selfillum" in s.lower() for s in slots)
    sl = su.lower()
    if any(k in sl for k in ("baked_maps_", "ai_trackspace", "worldlightmap")):
        skipped_reasons["system_baked_or_trackspace"] += 1
        continue
    split, reason = compute_split(t)
    if split is None:
        skipped_reasons[reason] += 1
        continue
    k, tw, th, inl_m, ext_b, inl_b = split
    # Suffix classification
    base_name = su.split("/")[-1]
    if base_name.endswith(".tif.image"):
        suf = ".tif.image"
    elif base_name.endswith(".texture"):
        suf = ".texture"
    elif base_name.endswith(".dds.image"):
        suf = ".dds.image"
    elif base_name.endswith(".tga.image"):
        suf = ".tga.image"
    else:
        suf = "other:" + ".".join(base_name.split(".")[-2:])
    # Slot category
    if has_lm:
        scat = "lightmap_emissive"
    elif any("diffuse" in s.lower() or "albedo" in s.lower() or "colour" in s.lower() for s in slots):
        scat = "diffuse_albedo"
    elif any("normal" in s.lower() or "bump" in s.lower() for s in slots):
        scat = "normal_bump"
    elif any("surface" in s.lower() or "spec" in s.lower() or "rough" in s.lower() for s in slots):
        scat = "surface_spec"
    else:
        scat = "other:" + ",".join(slots[:2])

    by_suffix[suf][0] += 1
    by_suffix[suf][1] += raw_px
    by_suffix[suf][2] += ext_b
    by_slot_cat[scat][0] += 1
    by_slot_cat[scat][1] += raw_px
    by_slot_cat[scat][2] += ext_b
    for sh in shaders:
        by_shader[sh] += 1
    streamable.append((ext_b, raw_px, su, t.breite, t.hoehe, t.mips, t.format_info[3], k, tw, th, inl_m, suf, scat, n_srvs, shaders))

print(f"\nStreamable reachable inline textures: {len(streamable)}, total inline={sum(x[1] for x in streamable)/1048576:.2f} MiB, externalizable={sum(x[0] for x in streamable)/1048576:.2f} MiB")
print("Skipped reasons:", dict(skipped_reasons))
print("\nBy suffix:")
for k, v in sorted(by_suffix.items(), key=lambda kv: -kv[1][2]):
    print(f"  {k:20s}: {v[0]:4d} tex | total={v[1]/1048576:6.2f} MiB | save={v[2]/1048576:6.2f} MiB")
print("\nBy material slot category:")
for k, v in sorted(by_slot_cat.items(), key=lambda kv: -kv[1][2]):
    print(f"  {k:25s}: {v[0]:4d} tex | total={v[1]/1048576:6.2f} MiB | save={v[2]/1048576:6.2f} MiB")
print("\nTop shaders on streamable:")
for sh, cnt in by_shader.most_common(12):
    print(f"  {sh:42s}: {cnt:4d}")
print("\nAlias SRVs (>1 SRV pointing to same surface):", sum(1 for x in streamable if x[13] > 1))
print("Top 15 largest streamable:")
for x in sorted(streamable, reverse=True)[:15]:
    print(f"  save={x[0]/1048576:5.2f} MiB | {x[3]:4d}x{x[4]:4d} m={x[5]:2d}->{x[8]}x{x[9]}({x[10]}m) {x[6]:14s} srvs={x[13]} | {x[12]:18s} | {x[2].split('/')[-1]}")
