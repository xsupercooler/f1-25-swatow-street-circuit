"""Forensic audit for all 3 r35r items:
1. Item #1 (Fig 1): Find EVERY building encroaching onto track asphalt / inside barriers (incl. SE corner `"汕头商..."`)!
2. Item #2 (Fig 2): Audit ALL `por_dressing_brake_marker_a` (and any other 50/100/150/200/300 distance boards) vs track & barriers!
3. Item #3: Ruthless root-cause audit of Black Driver Portraits on Starting Grid & Post-Race Results!
"""
from __future__ import annotations
import re, struct, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg

GAME = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
ST = Path(r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35q-final-8fixes-on-r35p2-20261209\shantou_n_dev.erp")


def audit_item3_black_portraits():
    print("================ ITEM #3: BLACK DRIVER PORTRAITS DEEP AUDIT ================")
    # 1) Compare key0/10 diffuse & specular DDS raw non-zero stats across SG, ZV, ST
    for tag, p in [
        ("SG_KEY", GAME / r"2025_asset_groups\environment_package\tracks\singapore\probes\key_2019.erp"),
        ("ZV_KEY", GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\probes\key_2019.erp"),
        ("ST", ST),
    ]:
        ar = erp.ErpFile.open(p)
        for suf in ("key0_2019.diffuse.dds.image", "key10_2019.diffuse.dds.image", "key0_2019.specular.dds.image"):
            rr = next(r for r in ar.resources if r.identifier.endswith(suf))
            b1 = rr.fragments[1].read()
            arr = np.frombuffer(b1, np.uint8)
            print(f"  {tag} {suf}: f0={len(rr.fragments[0].read())} f1={len(b1)} nz={float((arr!=0).mean()):.3f} mean={arr.mean():.1f}")
        ar.close()

    # 2) Compare DDGIRes across SG, ZV, ST!
    for tag, p in [
        ("SG_DDGI", GAME / r"2025_asset_groups\environment_package\tracks\singapore\probes\config.ddgi.erp"),
        ("ZV_DDGI", GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\probes\config.ddgi.erp"),
        ("ST_DDGI", ST),
    ]:
        ar = erp.ErpFile.open(p)
        r = ar.find("eaid://ego_package/ddgi_resource")
        d = r.data()
        u32 = struct.unpack_from("<10I", d, 0)
        f32 = [round(v, 2) for v in struct.unpack_from("<16f", d, 0)]
        print(f"  {tag}: len={len(d)} u32={u32[:8]} f32={f32[:10]}")
        ar.close()

    # 3) Compare podium.layer ALL instances & fields across SG, ZV, ST!
    for tag, p in [
        ("SG_POD", GAME / r"2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"),
        ("ZV_POD", GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\wep\zandvoort_common.erp"),
        ("ST_POD", ST),
    ]:
        ar = erp.ErpFile.open(p)
        r = next(rr for rr in ar.resources if rr.identifier.endswith("-podium.layer"))
        pk = pkg.lesen(r.data())
        print(f"  --- {tag} ---")
        for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, "name").wert))
            tpl = str(pk.wert(pk.feld(b, "template").wert))
            if any(k in nm.lower() for k in ("rtt", "tunnel", "podium_placement", "day", "night", "garage")):
                ov = pk.feld(b, "overrides").wert.ziel
                info = {}
                for f in ov.felder:
                    fn = str(pk.wert(f.name))
                    if f.wert.typ == 0x80:
                        sub = {}
                        for sf in f.wert.ziel.felder:
                            sfn = str(pk.wert(sf.name))
                            val = pk.wert(sf.wert)
                            if sfn == "transform":
                                M = np.array(val, dtype=np.float64).reshape(4, 4)
                                sub["pos"] = np.round(M[3, :3], 2).tolist()
                                sub["Z"] = np.round(M[2, :3], 3).tolist()
                            else:
                                sub[sfn] = val
                        info[fn] = sub
                print("   ", nm, f"({tpl}):", info)
        ar.close()

    # 4) Compare TimeOfDay / sky.layer / postprocess.layer / timeofday.layer between ZV, SG, ST!
    for tag, p in [
        ("SG", GAME / r"2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"),
        ("ZV", GAME / r"2025_asset_groups\environment_package\tracks\zandvoort\wep\zandvoort_common.erp"),
        ("ST", ST),
    ]:
        ar = erp.ErpFile.open(p)
        tods = [(r.resource_type, r.identifier.split("/")[-1], len(r.data())) for r in ar.resources if r.resource_type in ("TimeOfDay", "TimeOfDayConfig", "DDGIRes", "IBLConfig", "BakedLightList")]
        print(f"  {tag} env/TOD resources:", tods)
        ar.close()

    # 5) Check ST shantou_n_dev-cutsceneplacement.layer & sky.layer & timeofday.layer & postprocess.layer!
    ar = erp.ErpFile.open(ST)
    for suf in ("-sky.layer", "-timeofday.layer", "-postprocess.layer", "-fog.layer", "-cutsceneplacement.layer", "-cutsceneplacementcareer.layer"):
        r = next((rr for rr in ar.resources if rr.identifier.endswith(suf)), None)
        if r is None: continue
        pk = pkg.lesen(r.data())
        print(f"  ST {suf}:")
        for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
            b = ref.ziel
            nm = str(pk.wert(pk.feld(b, "name").wert))
            tpl = str(pk.wert(pk.feld(b, "template").wert))
            ov = pk.feld(b, "overrides").wert.ziel
            d = {}
            for f in ov.felder:
                fn = str(pk.wert(f.name))
                if f.wert.typ == 0x80 and fn != "WorldObject":
                    sub = {}
                    for sf in f.wert.ziel.felder:
                        sfn = str(pk.wert(sf.name))
                        try:
                            v = pk.wert(sf.wert)
                            if not isinstance(v, (bytes, bytearray)) and len(str(v)) < 120:
                                sub[sfn] = v
                        except: pass
                    d[fn] = sub
            print("   ", nm, f"({tpl})", d)
    ar.close()


def audit_items1_and_2():
    print("\n================ ITEMS #1 & #2: BUILDINGS & BRAKE MARKERS AUDIT ================")
    ar = erp.ErpFile.open(ST)
    tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
    ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()

    bar_pts, trk_pts, road_pts = [], [], []
    for mi_i, mu in enumerate(tr.materialien):
        nm = mu.rsplit("/", 1)[-1]
        vb0 = tr.material_puffer[mi_i][0]
        puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
        pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
        if nm.startswith("usr_rc05_ea_barrier_"):
            for z in tr.zeichnungen:
                if z.material == mi_i:
                    idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                    bar_pts.append(pv[np.unique(idx)])
        elif nm in ("por_track_a.material", "por_line_a.material"):
            for z in tr.zeichnungen:
                if z.material == mi_i:
                    idx = ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex
                    tris = pv[idx].reshape(-1, 3, 3)
                    c = tris.mean(axis=1)
                    if nm == "por_track_a.material":
                        trk_pts.append(c)
                    road_pts.append(c)
                    road_pts.append(0.5 * (tris[:, 0] + tris[:, 1]))
                    road_pts.append(0.5 * (tris[:, 1] + tris[:, 2]))
                    road_pts.append(0.5 * (tris[:, 2] + tris[:, 0]))
    bar_xz = np.vstack(bar_pts)[:, [0, 2]]
    trk_xz = np.vstack(trk_pts)[:, [0, 2]]
    road_xz = np.vstack(road_pts)[:, [0, 2]]
    keys = np.round(road_xz).astype(np.int32)
    _, uidx = np.unique(keys[:, 0] * 100000 + keys[:, 1], return_index=True)
    road_grid = road_xz[uidx]

    # ITEM #2: ALL brake markers!
    bms = []
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            ln = r.identifier.split("/")[-1]
            pk = pkg.lesen(r.data())
            for inst in pk.instanzen():
                mod = (inst.modell or "").lower()
                if "brake_marker" in mod or "distance" in mod:
                    M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
                    p = M[3, :3]
                    dt = np.linalg.norm(trk_xz - p[[0, 2]], axis=1)
                    db = np.linalg.norm(bar_xz - p[[0, 2]], axis=1)
                    it = int(np.argmin(dt))
                    ib = int(np.argmin(db))
                    v_tb = bar_xz[ib] - trk_xz[it]
                    v_tp = p[[0, 2]] - trk_xz[it]
                    # Also distance from track centerline along normal to nearest barrier!
                    proj = float(np.dot(v_tp, v_tb) / max(np.dot(v_tb, v_tb), 1e-6))
                    bms.append((ln, inst.name, round(float(dt[it]), 2), round(float(db[ib]), 2), round(proj, 2), np.round(p, 2).tolist(), np.round(bar_xz[ib], 2).tolist()))
    print(f"--- ITEM #2: ALL BRAKE MARKERS ({len(bms)}) ---")
    for b in sorted(bms, key=lambda x: x[4]):
        print(" ", b)

    # ITEM #1: ALL buildings encroaching on track asphalt (`por_track_a` / `por_line_a`)!
    hits = []
    for ln in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        pk = pkg.lesen(ar.find(f"eaid://environment_package/tracks/shantou_n_dev/wep/{ln}").data())
        for inst in pk.instanzen():
            mod = inst.modell or ""
            if not mod or any(k in mod.lower() for k in ("gantry", "bridge", "footbridge", "fence", "catchfence", "pit_entry", "pit_complex", "podium", "sign_gantry", "traffic_signal", "lamp", "light", "tree", "curb", "kerb", "grid", "start", "sponsor", "barrier", "road_sign", "post", "pole", "awning", "lantern", "brake_marker")):
                continue
            base = mod.split("?")[0]
            r_vb0 = ar.find(base + "?lod=all&vb=0")
            r_ib0 = ar.find(base + "?lod=all&ib=0")
            r_m0 = ar.find(base + "?lod=0&mesh")
            if r_vb0 is None or r_ib0 is None or r_m0 is None: continue
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            pts = np.frombuffer(gfx.GfxPuffer.aus_ressource(r_vb0).daten, "<f4").reshape(-1, 3)
            w = pts @ M[:3, :3] + M[3, :3]
            mn = w[:, [0, 2]].min(axis=0) - 2.0
            mx = w[:, [0, 2]].max(axis=0) + 2.0
            near_road = road_grid[(road_grid[:, 0] >= mn[0]) & (road_grid[:, 0] <= mx[0]) & (road_grid[:, 1] >= mn[1]) & (road_grid[:, 1] <= mx[1])]
            if len(near_road) == 0: continue
            m0 = gfx.GfxMesh.aus_bytes(r_m0.data())
            ib = gfx.GfxPuffer.aus_ressource(r_ib0).indizes()
            all_t = []
            for z in m0.zeichnungen:
                tn = m0.teilnetze[z.teilnetz]
                idx = ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex
                if idx.max() < len(w):
                    all_t.append(idx.reshape(-1, 3))
            if not all_t: continue
            tris = w[np.vstack(all_t)]
            low_m = (tris[:, :, 1].min(axis=1) <= 3.5) & (tris[:, :, 1].max(axis=1) >= 0.3)
            ltris = tris[low_m]
            if len(ltris) == 0: continue
            samp = np.concatenate([
                ltris[:, 0, [0, 2]], ltris[:, 1, [0, 2]], ltris[:, 2, [0, 2]],
                ltris[:, :, [0, 2]].mean(axis=1),
                0.5 * (ltris[:, 0, [0, 2]] + ltris[:, 1, [0, 2]]),
                0.5 * (ltris[:, 1, [0, 2]] + ltris[:, 2, [0, 2]]),
                0.5 * (ltris[:, 2, [0, 2]] + ltris[:, 0, [0, 2]]),
            ], axis=0)
            if len(samp) > 6000:
                samp = samp[::max(1, len(samp) // 6000)]
            d2 = ((samp[:, None, :] - near_road[None, :, :]) ** 2).sum(axis=2)
            md = float(np.sqrt(d2.min()))
            if md < 1.8:
                si, ri = np.unravel_index(int(np.argmin(d2)), d2.shape)
                cnt1 = int((d2.min(axis=0) < 1.0).sum())
                hits.append((round(md, 2), cnt1, ln, inst.name, base.split("/")[-1], np.round(near_road[ri], 1).tolist()))
    hits.sort()
    print(f"--- ITEM #1: BUILDINGS WITHIN 1.8m OF DRIVABLE ASPHALT ({len(hits)}) ---")
    for h in hits[:45]:
        print(" ", h)
    ar.close()


if __name__ == "__main__":
    audit_item3_black_portraits()
    audit_items1_and_2()
