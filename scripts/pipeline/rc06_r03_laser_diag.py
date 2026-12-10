"""Laser diagnostic for:
1. Exact cause of pitch-black shadow faces on S04 Grandstand (Photo 1) & Photo 4 left buildings
   by comparing their material/surface-map/AO/vertex-color/normals/DDGI/IBL against bright buildings!
2. Exact building IDs for:
   - Photo 2 right-side giant grid-window building (near s=2860..2950m) + Jinfengtan backdrop (usr_fuping_1069451090)
   - Photo 3 upper-right crude grey featureless tower behind Xiaogongyuan Zhongshan Pavilion & rounded hotel!
   - Photo 4 left-side pitch-black buildings (s=4950..5200m)!
"""
from __future__ import annotations
import math
from pathlib import Path
import re
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_textur as tex, pkg, streckenlogik as SL

ERP_PATH = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/shantou_n_dev.erp"

with erp.open_erp(str(ERP_PATH)) as sar:
    # Helper to load all placed buildings with world AABB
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
            wmin, wmax = wc[:, :3].min(axis=0), wc[:, :3].max(axis=0)
            placed.append({
                "name": ex.get("name", ""),
                "mod": mid.split("/")[-1].replace("?model", ""),
                "mid": mid,
                "emb": ex.get("daten", {}).get("overrides", {}).get("Model", {}).get("mat binding", ""),
                "wmin": wmin, "wmax": wmax, "center": 0.5 * (wmin + wmax), "size": wmax - wmin,
            })

    # 1. Inspect Photo 1 S04 Grandstand & Photo 4 left dark buildings vs Photo 2 bright buildings!
    print("=== 1. MATERIAL / SURFACE MAP / VERTEX COLOR COMPARISON (BLACK vs BRIGHT) ===")
    def inspect_full_building(mod_substr: str):
        b = next((x for x in placed if mod_substr.lower() in x["mod"].lower()), None)
        if not b:
            print(f"  [NOT FOUND] {mod_substr}")
            return
        print(f"\n  BUILDING: {b['mod']} | center={np.round(b['center'],1).tolist()} | sz={np.round(b['size'],1).tolist()}")
        # Check mesh vertex elements (does it have vertex colors or lightmap UVs?)
        m = gfx.GfxModell.aus_bytes(sar.find(b["mid"]).data())
        if m.mesh_kennungen:
            gm = gfx.GfxMesh.aus_bytes(sar.find(m.mesh_kennungen[0]).data())
            print(f"    LOD0 elements: {[(e.verwendung, e.index, e.format, e.slot) for e in gm.elemente]}")
            # Check normal & tangent or vertex color VB if present!
            for vb_id in gm.vb_kennungen:
                vr = sar.find(vb_id)
                if vr:
                    pb = gfx.GfxPuffer.aus_ressource(vr)
                    print(f"    VB {vb_id.split('&')[-1]}: count={pb.anzahl}, stride={len(pb.daten)//max(1,pb.anzahl)}")
        er = sar.find(b["emb"])
        if er:
            em = gfx.MaterialBindung.aus_bytes(er.data())
            for mi, mu in enumerate(em.materialien[:4]):
                mr = sar.find(mu)
                if not mr:
                    continue
                mat = gfx.Material.aus_bytes(mr.data())
                tex_uris = [u.decode("ascii", "ignore") for u in re.findall(rb"eaid://[^\x00]+\.tif", mr.data())]
                # Inspect _d and _s mean pixel values!
                tex_stats = []
                for tu in dict.fromkeys(tex_uris):
                    sr = sar.find(tu + ".image")
                    if sr:
                        im = tex.textur_bild(gfx.Textur.aus_ressource(sr)).convert("RGBA")
                        arr = np.array(im, dtype=float)
                        mean_rgba = np.round(arr.reshape(-1, 4).mean(axis=0), 1).tolist()
                        tex_stats.append(f"{tu.split('/')[-1]}={mean_rgba}")
                # Check all non-zero scalar params
                p_all = {p.name: p.wert for p in mat.parameter if not isinstance(p.wert, str) and p.wert is not None}
                p_sel = {k: p_all[k] for k in sorted(p_all) if any(w in k.lower() for w in ("tint", "glow", "rough", "metal", "ao", "occl", "cube", "light", "ssrt", "ssao", "spec", "env", "albedo", "bias"))}
                print(f"    MAT[{mi}] {mu.split('/')[-1]} ({mat.shader.split('/')[-1]}):")
                print(f"      params: {p_sel}")
                print(f"      tex_mean_RGBA: {tex_stats}")

    # Compare S04 Grandstand (BLACK), Photo 4 left dark building (BLACK), vs Photo 2 right building (BRIGHT!)
    inspect_full_building("s04_haibin_gs")
    inspect_full_building("b238_572687653")
    inspect_full_building("b213_532956281")
    inspect_full_building("b230_572687654")
    inspect_full_building("fuping_1069451090")

    # 2. Exact buildings in PHOTO 2 (around s=2780..2940m, right side & left side of PIRELLI gantry!)
    print("\n=== 2. PHOTO 2 (s=2780..2940m, LOOKING TOWARD PIRELLI GANTRY AT s=2924m) ===")
    st = SL.lade(sar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    seg = np.diff(pts, axis=0)
    s_cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(seg[:, [0, 2]], axis=1))])
    idx2 = int(np.searchsorted(s_cum, 2860.0))
    p2 = pts[idx2]
    fwd2 = np.array([seg[idx2, 0], seg[idx2, 2]]); fwd2 /= np.linalg.norm(fwd2)
    right2 = np.array([-fwd2[1], fwd2[0]])  # wait: check cross(fwd, up) -> right of driver!
    # In Y-up right-handed coords: fwd=(fx,0,fz), up=(0,1,0) => fwd x up = (-fz, 0, fx) = RIGHT? Let's verify sign:
    # If fwd=(0,0,-1) (north), right=(+1,0,0) (east): (-(-1), 0, 0) = (+1,0,0) YES! So right = (-fz, fx)!
    for b in placed:
        if b["size"][1] < 6.0 or b["size"][0] > 140:
            continue
        rel = b["center"][[0, 2]] - p2[[0, 2]]
        along = float(np.dot(rel, fwd2))
        lat = float(np.dot(rel, right2))
        if -40 <= along <= 220 and abs(lat) < 75:
            side = "RIGHT" if lat > 0 else "LEFT"
            print(f"  {side:5s} along={along:+6.1f}m lat={lat:+5.1f}m | {b['mod']:48s} | sz={np.round(b['size'],1).tolist()} | c={np.round(b['center'],1).tolist()}")

    # 3. Exact crude featureless grey tower in PHOTO 3 UPPER-RIGHT (behind Xiaogongyuan Pavilion & rounded hotel!)
    print("\n=== 3. PHOTO 3 (XIAOGONGYUAN UPPER-RIGHT CRUDE GREY TOWER) ===")
    # Find car position in Xiaogongyuan looking at Zhongshan Pavilion (s ~ 4500..4800m!)
    pav = next(b for b in placed if "pavilion" in b["mod"].lower() or "132" in b["mod"].lower())
    pc = pav["center"]
    print(f"  Zhongshan Pavilion: {pav['mod']} center={np.round(pc,1).tolist()}")
    # Find closest maintrack point to pavilion
    d_pav = np.linalg.norm(pts[:, [0, 2]] - pc[[0, 2]], axis=1)
    pi = int(np.argmin(d_pav))
    print(f"  Nearest maintrack to Pavilion: s={s_cum[pi]:.1f}m pt={np.round(pts[pi],1).tolist()}")
    # In Photo 3, car is facing the Pavilion (pavilion is left-of-center, rounded hotel is center, crude grey tower is upper-right behind!)
    # Let's list ALL buildings > 18m tall within 50..320m of the Pavilion!
    for b in sorted(placed, key=lambda x: np.linalg.norm(x["center"][[0,2]] - pc[[0,2]])):
        d = np.linalg.norm(b["center"][[0,2]] - pc[[0,2]])
        if 30.0 <= d <= 320.0 and b["wmax"][1] >= 18.0 and b["size"][0] < 120:
            # Check how many textures/materials it has (crude box often has 1 simple grey/neutral material!)
            n_mats = 0
            m0 = ""
            if b["emb"] and sar.find(b["emb"]):
                em = gfx.MaterialBindung.aus_bytes(sar.find(b["emb"]).data())
                n_mats = len(em.materialien)
                m0 = em.materialien[0].split("/")[-1] if em.materialien else ""
            print(f"  d={d:5.1f}m (dx={b['center'][0]-pc[0]:+6.1f}, dz={b['center'][2]-pc[2]:+6.1f}) | H={b['wmax'][1]:5.1f}m | sz={np.round(b['size'],1).tolist()} | mats={n_mats} ({m0[:32]}) | {b['mod']}")

    # 4. Inspect shantou DDGIRes & IBLConfig & TimeOfDay!
    print("\n=== 4. INSPECT SHANTOU IBLCONFIG & DDGI ===")
    for rid in [
        "eaid://environment_package/tracks/shantou_n_dev/probes/config_diffuse_2019.ibl",
        "eaid://ego_package/ddgi_resource",
    ]:
        r = sar.find(rid)
        if r:
            raw = r.data()
            print(f"  {rid.split('/')[-1]}: {len(raw)}B, preview={raw[:260]}")
