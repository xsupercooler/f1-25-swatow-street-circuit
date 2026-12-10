"""Forensic Side-by-Side Resident VRAM + GPU Cost Profiler:
Shantou `r34h` vs Official EA F1 25 `singapore_common.erp` (and `singapore_n_common` if present).
Measures exact resident static geometry (VB/IB), inline vs streamed texture pools,
WOInstances / instanced draw & triangle counts, unique materials, shadow flags,
alpha/overdraw shaders, LOD switch distances, and dynamic lights!
"""
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

SHANTOU_ERP = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r34h-pav04-and-692colonnade-20261209\shantou_n_dev.erp")
SGP_DIR = Path(r"D:\SteamLibrary\steamapps\common\F125\2025_asset_groups\environment_package\tracks\singapore\wep")
if not SGP_DIR.exists():
    SGP_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep")

print("Singapore ERP dir:", SGP_DIR, "exists:", SGP_DIR.exists())
if SGP_DIR.exists():
    for p in sorted(SGP_DIR.glob("*.erp")):
        print(f"  SGP ERP: {p.name:35s} {p.stat().st_size/1048576:7.2f} MiB")


def profile_erp(erp_path: Path, label: str) -> dict:
    ar = erp.open_erp(erp_path)
    by_id = {r.identifier: r for r in ar.resources}

    # 1) Buffer pool breakdown (Model VB/IB vs Terrain VB/IB vs Other)
    ter_bufs = set()
    ter_draws = 0
    ter_tris = 0
    for r in ar.resources:
        if r.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r.data())
            ter_bufs.add(t.ib_kennung)
            for k in t.vb_kennungen:
                ter_bufs.add(k)
            ter_draws += len(getattr(t, "zeichnungen", []))

    vb_model_b = ib_model_b = vb_ter_b = ib_ter_b = other_buf_b = 0
    buf_by_owner = defaultdict(int)
    for r in ar.resources:
        if r.resource_type != "GfxBufferRes":
            continue
        b = gfx.GfxPuffer.aus_ressource(r)
        nbytes = len(b.daten)
        is_ib = ("&ib=" in r.identifier) or (b.art == 1)
        if r.identifier in ter_bufs:
            if is_ib:
                ib_ter_b += nbytes
            else:
                vb_ter_b += nbytes
        elif ".idf?" in r.identifier:
            owner = r.identifier.split("?")[0]
            buf_by_owner[owner] += nbytes
            if is_ib:
                ib_model_b += nbytes
            else:
                vb_model_b += nbytes
        else:
            other_buf_b += nbytes

    # 2) Texture pool breakdown (Inline vs Streamed, category breakdown!)
    tex_inline_b = 0
    tex_stream_inline_b = 0
    tex_stream_cnt = 0
    tex_inline_cnt = 0
    tex_cat_inline = defaultdict(int)
    tex_cat_cnt = Counter()
    big_inline_tex = []

    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        t = gfx.Textur.aus_ressource(r)
        raw_px = sum(len(f.read()) for f in r.fragments[1:])
        rl = r.identifier.lower()
        if "baked_maps_radiance" in rl:
            cat = "baked_maps_radiance"
        elif "baked_maps_ao" in rl:
            cat = "baked_maps_ao"
        elif "worldlightmap" in rl or "world_lightmap" in rl:
            cat = "world_lightmap"
        elif "_lm." in rl or "lightmap" in rl:
            cat = "lightmap_emissive_lm"
        elif "sky" in rl or "cubemap" in rl or "env" in rl or "ibl" in rl or "probe" in rl:
            cat = "sky_env_probe"
        elif "terrain" in rl or "track_surface" in rl or "asphalt" in rl:
            cat = "terrain_track"
        elif t.extern_mips:
            cat = "streamed_stub"
        else:
            cat = "inline_object_or_other"

        if t.extern_mips:
            tex_stream_cnt += 1
            tex_stream_inline_b += raw_px
        else:
            tex_inline_cnt += 1
            tex_inline_b += raw_px
            if raw_px >= 512 * 1024:
                big_inline_tex.append((raw_px, t.breite, t.hoehe, t.schichten, t.format_info[3], r.identifier))
        tex_cat_inline[cat] += raw_px
        tex_cat_cnt[cat] += 1

    # 3) Materials & Shaders breakdown
    shader_cnt = Counter()
    mat_cnt = 0
    for r in ar.resources:
        if r.identifier.endswith(".material"):
            mat_cnt += 1
            try:
                m = gfx.Material.aus_bytes(r.data())
                shader_cnt[Path(m.shader).name] += 1
            except Exception:
                pass

    # 4) Instances, Instanced Draws, Instanced LOD0 Triangles, LOD switch distances!
    model_stats = {}
    for r in ar.resources:
        if r.resource_type != "GfxModelRes":
            continue
        base = r.identifier.split("?")[0]
        try:
            mod = gfx.GfxModell.aus_bytes(r.data())
            l0_tris = l0_draws = l1_tris = l1_draws = 0
            if mod.mesh_kennungen:
                m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
                l0_draws = len(m0.zeichnungen)
                l0_tris = sum(z.index_anzahl // 3 for z in m0.zeichnungen)
            if len(mod.mesh_kennungen) > 1 and mod.mesh_kennungen[1] in by_id:
                m1 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[1]].data())
                l1_draws = len(m1.zeichnungen)
                l1_tris = sum(z.index_anzahl // 3 for z in m1.zeichnungen)
            lod_d = list(getattr(mod, "lod_abstaende", []))
            model_stats[base] = {
                "lods": len(mod.mesh_kennungen),
                "l0_draws": l0_draws,
                "l0_tris": l0_tris,
                "l1_draws": l1_draws,
                "l1_tris": l1_tris,
                "lod_dists": [round(float(x), 1) for x in lod_d],
            }
        except Exception:
            pass

    inst_total = 0
    inst_with_model = 0
    inst_l0_draws = 0
    inst_l0_tris = 0
    inst_l1_tris = 0
    single_lod_inst_tris = 0
    inst_by_model = Counter()
    lights_cnt = Counter()
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        try:
            lp = pkg.lesen(r.data())
            for ins in lp.instanzen():
                inst_total += 1
                if ins.modell:
                    inst_with_model += 1
                    mb = ins.modell.split("?")[0]
                    inst_by_model[mb] += 1
                    ms = model_stats.get(mb)
                    if ms:
                        inst_l0_draws += ms["l0_draws"]
                        inst_l0_tris += ms["l0_tris"]
                        inst_l1_tris += ms["l1_tris"] if ms["lods"] > 1 else ms["l0_tris"]
                        if ms["lods"] == 1:
                            single_lod_inst_tris += ms["l0_tris"]
                else:
                    if "light" in r.identifier.lower() or "spot" in ins.name.lower() or "point" in ins.name.lower():
                        lights_cnt[Path(r.identifier).name] += 1
        except Exception:
            pass

    # Top 20 heaviest models by resident VB+IB bytes & by instanced LOD0 tris!
    top_vb = sorted([(b, k) for k, b in buf_by_owner.items()], reverse=True)[:20]
    top_inst_tris = []
    for mb, cnt in inst_by_model.items():
        ms = model_stats.get(mb)
        if ms:
            top_inst_tris.append((cnt * ms["l0_tris"], cnt, ms["l0_tris"], ms["l0_draws"], ms["lods"], Path(mb).name, buf_by_owner.get(mb, 0)))
    top_inst_tris.sort(reverse=True)

    # Top 20 instanced draw-call contributors!
    top_inst_draws = []
    for mb, cnt in inst_by_model.items():
        ms = model_stats.get(mb)
        if ms:
            top_inst_draws.append((cnt * ms["l0_draws"], cnt, ms["l0_draws"], ms["l0_tris"], ms["lods"], Path(mb).name))
    top_inst_draws.sort(reverse=True)

    # Breakdown of resident model VB+IB by asset family prefix!
    fam_bytes = defaultdict(int)
    fam_models = Counter()
    for mb, b in buf_by_owner.items():
        nm = Path(mb).name.lower()
        if nm.startswith("usr_ag_"):
            fam = "usr_ag_*"
        elif nm.startswith("usr_rc03_b"):
            fam = "usr_rc03_b* (city buildings)"
        elif nm.startswith("usr_rc03_s"):
            fam = "usr_rc03_s* (street/grandstand/track props)"
        elif nm.startswith("usr_rc15_") or nm.startswith("usr_rc16_") or nm.startswith("usr_rc2"):
            fam = "usr_rc15/16/2x_* (hero/landmarks)"
        elif nm.startswith("usr_codex_"):
            fam = "usr_codex_*"
        elif nm.startswith("usr_hb_"):
            fam = "usr_hb_* (haibin landmass)"
        elif nm.startswith("usr_smallpark") or nm.startswith("usr_jinfeng"):
            fam = "usr_smallpark/jinfeng"
        elif nm.startswith("usr_"):
            fam = "usr_other"
        else:
            fam = "ea_native_non_usr"
        fam_bytes[fam] += b
        fam_models[fam] += 1

    res = {
        "label": label,
        "erp_mib": round(erp_path.stat().st_size / 1048576, 2),
        "resources_total": len(ar.resources),
        "buffers_mib": {
            "model_vb_mib": round(vb_model_b / 1048576, 2),
            "model_ib_mib": round(ib_model_b / 1048576, 2),
            "terrain_vb_mib": round(vb_ter_b / 1048576, 2),
            "terrain_ib_mib": round(ib_ter_b / 1048576, 2),
            "other_buf_mib": round(other_buf_b / 1048576, 2),
            "TOTAL_STATIC_BUFFERS_MIB": round((vb_model_b + ib_model_b + vb_ter_b + ib_ter_b + other_buf_b) / 1048576, 2),
        },
        "model_vb_ib_by_family_mib": {k: {"mib": round(v / 1048576, 2), "models": fam_models[k]} for k, v in sorted(fam_bytes.items(), key=lambda kv: -kv[1])},
        "textures": {
            "streamed_count": tex_stream_cnt,
            "streamed_inline_stubs_mib": round(tex_stream_inline_b / 1048576, 2),
            "inline_only_count": tex_inline_cnt,
            "inline_only_mib": round(tex_inline_b / 1048576, 2),
            "TOTAL_INLINE_TEXTURE_MIB": round((tex_stream_inline_b + tex_inline_b) / 1048576, 2),
            "by_category_mib": {k: {"mib": round(v / 1048576, 2), "count": tex_cat_cnt[k]} for k, v in sorted(tex_cat_inline.items(), key=lambda kv: -kv[1])},
            "top15_inline_textures": [
                {"mib": round(b / 1048576, 2), "wh": f"{w}x{h}x{sc}", "fmt": fm, "uri": u.split("/")[-1]}
                for b, w, h, sc, fm, u in sorted(big_inline_tex, reverse=True)[:15]
            ],
        },
        "materials_count": mat_cnt,
        "top12_shaders": shader_cnt.most_common(12),
        "scene_gpu_load": {
            "unique_models": len(model_stats),
            "instances_total": inst_total,
            "instances_with_model": inst_with_model,
            "instanced_lod0_draws": inst_l0_draws,
            "instanced_lod0_tris_M": round(inst_l0_tris / 1e6, 2),
            "instanced_far_lod_tris_M": round(inst_l1_tris / 1e6, 2),
            "single_lod_only_instanced_tris_M": round(single_lod_inst_tris / 1e6, 2),
            "terrain_draws": ter_draws,
            "lights_by_layer": dict(lights_cnt),
        },
        "top15_models_by_vb_ib": [{"mib": round(b / 1048576, 2), "name": Path(k).name} for b, k in top_vb[:15]],
        "top15_instanced_tris": [
            {"total_M": round(tot / 1e6, 2), "insts": c, "l0_tris": t, "l0_draws": d, "lods": l, "vb_mib": round(vb / 1048576, 2), "name": nm}
            for tot, c, t, d, l, nm, vb in top_inst_tris[:15]
        ],
        "top15_instanced_draws": [
            {"total_draws": tot, "insts": c, "l0_draws": d, "l0_tris": t, "lods": l, "name": nm}
            for tot, c, d, t, l, nm in top_inst_draws[:15]
        ],
    }
    return res


p_st = profile_erp(SHANTOU_ERP, "shantou_r34h")
sgp_erp = SGP_DIR / "singapore_common.erp"
p_sgp = profile_erp(sgp_erp, "singapore_common") if sgp_erp.exists() else None

out = {"shantou_r34h": p_st, "singapore_common": p_sgp}
out_path = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/agy-r34h-vs-singapore-vram-gpu-audit.json"
out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print("\n=== SUMMARY: SHANTOU r34h vs OFFICIAL SINGAPORE ===")
for k in ("buffers_mib", "textures", "scene_gpu_load"):
    print(f"\n[{k}]")
    st_v = {kk: vv for kk, vv in p_st[k].items() if not isinstance(vv, list) and kk != "by_category_mib"}
    print("  SHANTOU  :", st_v)
    if p_sgp:
        sg_v = {kk: vv for kk, vv in p_sgp[k].items() if not isinstance(vv, list) and kk != "by_category_mib"}
        print("  SINGAPORE:", sg_v)
print("\n[SHANTOU Model VB+IB by Family]:")
for k, v in p_st["model_vb_ib_by_family_mib"].items():
    print(f"  {k:40s}: {v['mib']:7.2f} MiB ({v['models']} models)")
print("\n[SHANTOU Inline Texture Categories]:")
for k, v in p_st["textures"]["by_category_mib"].items():
    print(f"  {k:30s}: {v['mib']:7.2f} MiB ({v['count']} tex)")
if p_sgp:
    print("\n[SINGAPORE Inline Texture Categories]:")
    for k, v in p_sgp["textures"]["by_category_mib"].items():
        print(f"  {k:30s}: {v['mib']:7.2f} MiB ({v['count']} tex)")
print("\n[SHANTOU Top 10 Instanced Tris]:")
for it in p_st["top15_instanced_tris"][:10]:
    print(" ", it)
print("\n[SHANTOU Top 10 Instanced Draws]:")
for it in p_st["top15_instanced_draws"][:10]:
    print(" ", it)
print("\n[SHANTOU Top 10 Shaders]:", p_st["top12_shaders"][:10])
if p_sgp:
    print("[SINGAPORE Top 10 Shaders]:", p_sgp["top12_shaders"][:10])
