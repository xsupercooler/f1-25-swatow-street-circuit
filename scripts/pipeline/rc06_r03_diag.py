"""Deep diagnostic for RC06-r03:
1. Why are shadow-side buildings (Photo 4 west/final sector) & S04 grandstand (Photo 1) pitch black?
   Compare Shantou vs Baku: TimeOfDay, IBLSH, IBLConfig, DDGIRes, BakedLightList, and exact material params
   of S04 grandstand + Photo 4 west-sector buildings!
2. Decode core_barr_fence_bend_a_01_da.tif (RGB + Alpha!) to see why the top overhang looked opaque dark!
3. Identify EXACT buildings in:
   - Photo 2 (looking down s=2924m toward PIRELLI gantry — big grid-window building on right & Jinfengtan area)
   - Photo 3 (looking at Xiaogongyuan Zhongshan Pavilion + rounded hotel — crude featureless grey tower upper-right!)
   - Photo 4 (final sector / west sector — dark buildings on left!)
4. Check por_dressing_gantry_a & mia_dressing_gantry_a visibility/materials in Photo 2!
"""
from __future__ import annotations
import math
from pathlib import Path
import re
import sys
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, pkg, streckenlogik as SL

ERP_PATH = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"
BAKU_COMMON = DISK_F1 / "2025_asset_groups/environment_package/tracks/baku/wep/baku_common.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews")
OUT_DIR.mkdir(parents=True, exist_ok=True)

with erp.open_erp(str(ERP_PATH)) as sar:
    print("=== 1. CATCH FENCE TEXTURE ALPHA DIAGNOSTIC ===")
    for r in sar.resources:
        if r.resource_type == "GfxSurfaceRes" and "core_barr_fence_bend_a_01_da" in r.identifier.lower():
            t = gfx.Textur.aus_ressource(r)
            im = tex.textur_bild(t).convert("RGBA")
            arr = np.array(im)
            print(f"  {r.identifier.split('/')[-1]}: {im.size}, alpha min={arr[...,3].min()}, max={arr[...,3].max()}")
            # Print mean alpha in 8 vertical strips (v=0..1)
            h = arr.shape[0]
            for k in range(8):
                a_band = arr[k*h//8:(k+1)*h//8, :, 3]
                print(f"    v=[{k/8:.3f}..{(k+1)/8:.3f}]: mean_alpha={a_band.mean():.1f}, opaque_frac={(a_band>128).mean():.3f}")
            im.save(OUT_DIR / "diag_fence_01_da_rgb.png")
            Image.fromarray(arr[..., 3]).save(OUT_DIR / "diag_fence_01_da_alpha.png")

    print("\n=== 2. SHANTOU LIGHTING / GI / IBL / TIMEOFDAY RESOURCES ===")
    for r in sar.resources:
        if r.resource_type in ("TimeOfDay", "TimeOfDayConfig", "IBLConfig", "IBLSH", "DDGIRes", "LightMapLocRes", "BakedLightList"):
            print(f"  [{r.resource_type:16s}] {r.identifier} ({len(r.data())}B)")

    # Check S04 grandstand & Photo 4 dark building material parameters!
    print("\n=== 3. INSPECT S04 GRANDSTAND + DARK BUILDING MATERIALS ===")
    def dump_mat_params(mat_r):
        m = gfx.Material.aus_bytes(mat_r.data())
        p_dict = {p.name: p.wert for p in m.parameter}
        interesting = {k: p_dict[k] for k in sorted(p_dict) if any(w in k.lower() for w in ("cubemap", "lightmap", "ambient", "diffuse", "albedo", "colour", "color", "rough", "metal", "spec", "tint", "shadow", "ao", "ddgi", "ibl", "gi", "emissive"))}
        print(f"  MAT {mat_r.identifier.split('/')[-1]:45s} | shader={m.shader.split('/')[-1]}")
        print(f"      params={interesting}")

    for kw in ("s04_grandstand", "s04_", "rc03_s04", "fuping_1069451090", "usr_rc03_s01_pit_complex", "por_dressing_gantry_a"):
        hits = [r for r in sar.resources if r.resource_type == "GfxMaterialRes" and kw in r.identifier.lower()]
        if hits:
            dump_mat_params(hits[0])

    # Collect ALL placed buildings/structures in dressing.layer & buildings.layer with world AABB
    placed = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lr = next((r for r in sar.resources if r.identifier.endswith(lname)), None)
        if not lr:
            continue
        lp = pkg.lesen(lr.data())
        for ins in lp.instanzen():
            ex = ins.export()
            mod = str(ex.get("modell") or "")
            if not mod:
                continue
            mid = mod.split("?")[0] + "?model"
            mr = sar.find(mid)
            if not mr:
                continue
            m = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(m.aabb_min), np.array(m.aabb_max)
            M = np.array(ex["matrix"], dtype=float).reshape(4, 4)
            corners = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])])
            wc = corners @ M
            wmin = wc[:, :3].min(axis=0)
            wmax = wc[:, :3].max(axis=0)
            placed.append({
                "layer": lname,
                "name": ex.get("name", ""),
                "mod": mid.split("/")[-1].replace("?model", ""),
                "mid": mid,
                "emb": ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", ""),
                "wmin": wmin,
                "wmax": wmax,
                "center": 0.5 * (wmin + wmax),
                "size": wmax - wmin,
            })

    # A. PHOTO 2 (looking along s=2924m -> PIRELLI gantry! Car is ~150m before gantry, s~2750..2924m)
    print("\n=== 4A. BUILDINGS ALONG PHOTO 2 (s=2700..3050m, PIRELLI GANTRY / JINFENGTAN APPROACH) ===")
    st = SL.lade(sar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    seg = np.diff(pts, axis=0)
    ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    idx2 = int(np.searchsorted(s_cum, 2860.0))
    p2 = pts[idx2]
    print(f"  Photo 2 track pt (s=2860m): {np.round(p2,1).tolist()}")
    near2 = [b for b in placed if b["size"][1] > 5.0 and b["size"][0] < 160 and np.linalg.norm(b["center"][[0,2]] - p2[[0,2]]) < 140.0]
    for b in sorted(near2, key=lambda x: np.linalg.norm(x["center"][[0,2]] - p2[[0,2]]))[:15]:
        print(f"    {b['mod']:48s} | c={np.round(b['center'],1).tolist()} | sz={np.round(b['size'],1).tolist()}")

    # B. PHOTO 3 (Xiaogongyuan: find Zhongshan Pavilion position, then list ALL tall buildings >22m within 350m!)
    print("\n=== 4B. PHOTO 3 (XIAOGONGYUAN CRUDE FEATURELESS GREY TOWER IN UPPER-RIGHT DISTANCE) ===")
    pav = [b for b in placed if "pavilion" in b["mod"].lower() or "zhongshan" in b["mod"].lower() or "smallpark" in b["mod"].lower() or "132" in b["mod"].lower()]
    for b in pav[:10]:
        print(f"  Pavilion candidate: {b['mod']:45s} | c={np.round(b['center'],1).tolist()} | sz={np.round(b['size'],1).tolist()}")
    # Find actual Zhongshan Pavilion center (around smallpark!)
    if pav:
        # Pick the one matching pavilion height ~12-18m
        p_ref = next((b for b in pav if "pavilion" in b["mod"].lower() or "132" in b["mod"].lower()), pav[0])
        pc = p_ref["center"]
        print(f"  Searching tall buildings (H > 22m) within 550m of pavilion {np.round(pc,1).tolist()}:")
        talls = [b for b in placed if b["size"][1] > 22.0 and b["size"][0] < 140 and np.linalg.norm(b["center"][[0,2]] - pc[[0,2]]) < 550.0]
        for b in sorted(talls, key=lambda x: np.linalg.norm(x["center"][[0,2]] - pc[[0,2]]))[:25]:
            d = np.linalg.norm(b["center"][[0,2]] - pc[[0,2]])
            dx, dz = b["center"][0] - pc[0], b["center"][2] - pc[2]
            print(f"    d={d:5.1f}m (dx={dx:+6.1f}, dz={dz:+6.1f}) | {b['mod']:48s} | sz={np.round(b['size'],1).tolist()} | h={b['wmax'][1]:.1f}m")

    # C. PHOTO 4 (West / final sector straight — minimap arrow is on bottom-left west straight heading south/southeast, s~4800..5300m!)
    print("\n=== 4C. PHOTO 4 (WEST/FINAL SECTOR DARK BUILDINGS, s=4700..5300m) ===")
    idx4 = int(np.searchsorted(s_cum, 5050.0))
    p4 = pts[idx4]
    print(f"  Photo 4 track pt (s=5050m): {np.round(p4,1).tolist()}")
    near4 = [b for b in placed if b["size"][1] > 6.0 and b["size"][0] < 160 and np.linalg.norm(b["center"][[0,2]] - p4[[0,2]]) < 140.0]
    for b in sorted(near4, key=lambda x: np.linalg.norm(x["center"][[0,2]] - p4[[0,2]]))[:12]:
        print(f"    {b['mod']:48s} | c={np.round(b['center'],1).tolist()} | sz={np.round(b['size'],1).tolist()}")
        # Inspect first material of the first dark tall building!
        if b["size"][1] > 18.0 and b["emb"]:
            er = sar.find(b["emb"])
            if er:
                em = gfx.MaterialBindung.aus_bytes(er.data())
                if em.materialien:
                    mr = sar.find(em.materialien[0])
                    if mr:
                        dump_mat_params(mr)

    # D. Check Shantou LightProbes coverage at Photo 1 (S04 grandstand) and Photo 4 (s=5050m)!
    print("\n=== 5. LIGHTPROBE COVERAGE AT PHOTO 1 (START/S04) & PHOTO 4 (s=5050m) ===")
    lp_r = sar.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer")
    lp = pkg.lesen(lp_r.data())
    probes = [(i.name, np.array(i.position)) for i in lp.instanzen() if i.position is not None]
    for label, qpt in [("Start/S04 (s=0)", pts[0]), ("S04 Grandstand (~[160,0,610])", np.array([160,0,610])), ("Photo 4 (s=5050m)", p4), ("Jinfengtan (s=2860m)", p2)]:
        ds_p = [np.linalg.norm(p[1][[0,2]] - qpt[[0,2]]) for p in probes]
        bi = int(np.argmin(ds_p))
        print(f"  {label:30s}: nearest probe={probes[bi][0]} at d={ds_p[bi]:.1f}m pos={np.round(probes[bi][1],1).tolist()}")

# 6. Compare Shantou vs Baku TimeOfDay & IBLSH!
print("\n=== 6. COMPARE SHANTOU vs BAKU TIMEOFDAY / IBLSH / DDGI ===")
with erp.open_erp(str(BAKU_COMMON)) as bar:
    for r in bar.resources:
        if r.resource_type in ("TimeOfDay", "TimeOfDayConfig", "IBLConfig", "IBLSH", "DDGIRes"):
            print(f"  BAKU [{r.resource_type:16s}] {r.identifier} ({len(r.data())}B)")
    # Also check one Baku building material parameters!
    b_mats = [r for r in bar.resources if r.resource_type == "GfxMaterialRes" and "building" in r.identifier.lower()]
    if b_mats:
        m = gfx.Material.aus_bytes(b_mats[0].data())
        p_dict = {p.name: p.wert for p in m.parameter}
        print(f"  BAKU BLDG MAT {b_mats[0].identifier.split('/')[-1]} | shader={m.shader.split('/')[-1]}")
        print(f"      params={ {k: p_dict[k] for k in sorted(p_dict) if any(w in k.lower() for w in ('cubemap','lightmap','ambient','rough','metal','spec','ao','ddgi','ibl','gi'))} }")
