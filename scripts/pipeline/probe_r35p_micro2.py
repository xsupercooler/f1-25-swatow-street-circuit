"""Quick final micro-probe for r35p:
1) Exact culprit of pale-green/white road-edge squares (check ALL meshes & TerrainRes near X=[320..420], Z=[630..670] AND pit entry X=[-250..-100], Z=[555..585]!).
2) Verify por_track_pit_01.material & por_track_a.material & core_track_surface_a_01 availability.
3) Full 4x4 matrices (forward/up/right/pos) of podium_placement, parfer_pl, rtt_placement, tunnel_placement, tunnel_rtt_Driver_Default_Head, F1Garage1..10.
4) Official Singapore cutscene SpotLights & ImageBasedLight probes + Shantou lightprobes.layer structure.
5) Diamond bridge & Chaoshan podium LML/materials/bounds + Layer 3 BL free UV region + building srf textures.
"""
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"

ar = erp.ErpFile.open(ST)

print("=== 1) PALE-GREEN ROAD-EDGE SQUARES HUNT ===")
# Scan ALL IDF meshes in shantou_n_dev-scene/track layers OR all GfxMeshRes with vertices inside X=[320..410], Z=[635..670], Y=[-0.1..0.35]
# Especially check usr_rc03_s06_road_markings, usr_rc03_s05_street_lamp_double, usr_swatow_*, etc.
culprits = []
for r in ar.resources:
    uid = r.identifier
    if uid.endswith(".idf?lod=0&mesh") and "shantou_n_dev/objects/idf/" in uid:
        base = uid[:-len(".idf?lod=0&mesh")]
        r_vb = ar.find(f"{base}.idf?lod=all&vb=0")
        if r_vb is None:
            continue
        puf = gfx.GfxPuffer.aus_ressource(r_vb)
        if puf.stride < 12:
            continue
        pts = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
        # Only check world-space meshes (large coords)
        in_haibin = (pts[:,0] >= 320) & (pts[:,0] <= 420) & (pts[:,2] >= 630) & (pts[:,2] <= 670) & (pts[:,1] >= -0.2) & (pts[:,1] <= 0.35)
        if np.any(in_haibin):
            sub = pts[in_haibin]
            culprits.append((base.rsplit("/",1)[-1], int(in_haibin.sum()), float(sub[:,1].min()), float(sub[:,1].max()), base))
for nm, cnt, y0, y1, base in sorted(culprits, key=lambda x: -x[1]):
    print(f"  IDF {nm:52s} verts_in_box={cnt:5d} Y=[{y0:.3f},{y1:.3f}]")
    if cnt <= 2000:
        m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
        r_emb = ar.find(f"{base}.emb?context=default")
        mats = [s.decode("ascii") for s in re.findall(rb"eaid://[a-zA-Z0-9_/:.?-]+?\.material", r_emb.data())] if r_emb else []
        for z in m0.zeichnungen:
            tn = m0.teilnetze[z.teilnetz]
            mu = mats[tn.material] if tn.material < len(mats) else "?"
            rm = ar.find(mu) if mu != "?" else None
            gm = gfx.Material.aus_bytes(rm.data()) if rm else None
            dm = gm.texturen().get("me_diffuseMap", "") if gm else ""
            d_rgb = None
            if dm and ar.find(dm + ".image"):
                arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar.find(dm + ".image"))), dtype=np.float32)
                d_rgb = arr.mean(axis=(0,1)).round(0).tolist()
            k = gm.konstanten() if gm else {}
            print(f"      slot={m0.materialnamen[tn.material]:18s} tris={z.index_anzahl//3:4d} mat={mu.rsplit('/',1)[-1]:34s} tint={k.get('me_diffuseTint')} glow={k.get('me_glowLevel')} dRGB={d_rgb}")

# ALSO check TerrainRes materials inside X=[320..420], Z=[630..670], Y=[-0.2..0.35]
print("\n  --- TerrainRes in X=[320..420], Z=[630..670] ---")
tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
for mi_i, m_uri in enumerate(tr.materialien):
    vb0 = tr.material_puffer[mi_i][0]
    puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
    pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
    tot = 0; ymin = 999; ymax = -999
    for z in tr.zeichnungen:
        if z.material == mi_i:
            t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
            c = pv[t].mean(axis=1)
            m = (c[:,0]>=320)&(c[:,0]<=420)&(c[:,2]>=630)&(c[:,2]<=670)&(c[:,1]>=-0.2)&(c[:,1]<=0.35)
            if np.any(m):
                tot += int(m.sum()); ymin = min(ymin, float(c[m,1].min())); ymax = max(ymax, float(c[m,1].max()))
    if tot:
        print(f"  TRN {m_uri.rsplit('/',1)[-1]:44s} tris={tot:5d} Y=[{ymin:.3f},{ymax:.3f}]")

# ALSO check ALL placed instances (non-world-space meshes!) near Haibin X=[320..420], Z=[630..670] or Pit Entry X=[-250..-100], Z=[550..585]!
print("\n  --- Layer instances near Haibin X=[320..420], Z=[630..670] ---")
for r in ar.resources:
    if r.identifier.endswith(".layer") and not any(k in r.identifier for k in ["crowd", "tree", "audio", "light"]):
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        if ins is None: continue
        hits = []
        for ref in ins.wert.ziel.werte:
            b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
            ov = p.feld(b, "overrides").wert.ziel
            for f in ov.felder:
                if p.wert(f.name) == "WorldObject" and f.wert.typ == 0x80:
                    tf = p.feld(f.wert.ziel, "transform")
                    if tf is not None:
                        m = p.wert(tf.wert)
                        x, y, z = float(m[12]), float(m[13]), float(m[14])
                        if 310 <= x <= 430 and 625 <= z <= 675 and -1 <= y <= 4:
                            hits.append((nm, tp, round(x,1), round(y,2), round(z,1)))
        if hits:
            print(f"  LAYER {r.identifier.rsplit('/',1)[-1]}: {len(hits)} hits, sample={hits[:12]}")

print("\n=== 2) POR_TRACK_A & POR_TRACK_PIT_01 MATERIALS ===")
for suf in ["por_track_a.material", "por_track_pit_01.material"]:
    r = next(x for x in ar.resources if x.identifier.endswith(suf))
    gm = gfx.Material.aus_bytes(r.data())
    print(f"  {r.identifier} (shader={gm.shader})")
    for k, v in gm.texturen().items():
        has_img = ar.find(v + ".image") is not None
        print(f"    tex {k:22s} = {v} (in_erp={has_img})")
    for k, v in gm.konstanten().items():
        print(f"    par {k:22s} = {v}")

print("\n=== 3) FULL 4x4 TRANSFORMS OF PODIUM / PARC FERME / RTT / GARAGES ===")
for suf in ["shantou_n_dev-podium.layer", "shantou_n_dev-pitlane.layer", "shantou_n_dev-garages.layer", "shantou_n_dev-track.layer", "shantou_n_dev-lightprobes.layer"]:
    r = next((x for x in ar.resources if x.identifier.endswith(suf)), None)
    if r is None: continue
    p = pkg.lesen(r.data())
    ins = p.feld(p.wurzel.ziel, "instances")
    if ins is None: continue
    print(f"  LAYER {suf} ({len(ins.wert.ziel.werte)} insts):")
    shown = 0
    for ref in ins.wert.ziel.werte:
        b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
        on = nm.lower()
        if suf.endswith("lightprobes.layer"):
            if shown < 3 or any(k in on for k in ["podium", "garage", "pit", "rtt", "tunnel"]):
                ov = p.feld(b, "overrides").wert.ziel
                info = {}
                for f in ov.felder:
                    k = p.wert(f.name)
                    if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                        if k == "WorldObject":
                            m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                            info["pos"] = [round(float(m[12]),2), round(float(m[13]),2), round(float(m[14]),2)]
                        else:
                            info[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
                print(f"    [{tp}] {nm}: {info}")
                shown += 1
        elif any(k in on for k in ["podium_placement", "parfer", "rtt_placement", "tunnel_placement", "tunnel_rtt", "f1garage"]):
            ov = p.feld(b, "overrides").wert.ziel
            for f in ov.felder:
                if p.wert(f.name) == "WorldObject" and f.wert.typ == 0x80:
                    m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                    r0 = [round(float(v),3) for v in m[0:3]]
                    r1 = [round(float(v),3) for v in m[4:7]]
                    r2 = [round(float(v),3) for v in m[8:11]]
                    t  = [round(float(v),2) for v in m[12:15]]
                    print(f"    [{tp}] {nm:38s} pos={t} X={r0} Y={r1} Z={r2}")

print("\n=== 4) DIAMOND BRIDGE & CHAOSHAN PODIUM LML + LAYER 3 BL OCCUPANCY ===")
for nm_key in ["usr_swatow_boai_haibin_footbridge_r27", "usr_rc03_s03_chaoshan_podium"]:
    r_lml = ar.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{nm_key}.lml?context=render")
    if r_lml:
        lml = licht.Lml.aus_bytes(r_lml.data())
        print(f"  LML {nm_key}: schicht={lml.schicht} u={lml.u_versatz:.4f} v={lml.v_versatz:.4f} su={lml.u_skala:.4f} sv={lml.v_skala:.4f}")
    else:
        print(f"  LML {nm_key}: NOT FOUND")

# Check ALL LMLs using Layer 3 (schicht == 3)
print("  All LMLs on schicht == 3:")
l3_items = []
for r in ar.resources:
    if r.identifier.endswith(".lml?context=render"):
        lml = licht.Lml.aus_bytes(r.data())
        if lml.schicht == 3:
            l3_items.append((r.identifier.rsplit("/",1)[-1], lml.u_versatz, lml.v_versatz, lml.u_skala, lml.v_skala))
for nm, u, v, su, sv in sorted(l3_items, key=lambda x: (round(x[2],2), round(x[1],2))):
    print(f"    {nm:48s} u=[{u:.3f},{u+su:.3f}] v=[{v:.3f},{v+sv:.3f}]")

print("\n=== 5) BUILDING SRF TEXTURES (tile/metal/glass) ===")
for suf in ["usr_rc04_ea_srf_tile.tif.image", "usr_rc04_ea_srf_metal.tif.image", "usr_rc04_ea_srf_glass.tif.image", "panel_sponsor_a_s.tif.image"]:
    r = next((x for x in ar.resources if x.identifier.endswith(suf)), None)
    if r:
        t = gfx.Textur.aus_ressource(r)
        arr = np.array(gt.textur_bild(t), dtype=np.float32)
        print(f"  {suf:34s} {t.breite}x{t.hoehe} fmt={t.format} mips={t.mip_anzahl} ext={t.mip_pfad!r} mean={arr.mean(axis=(0,1)).round(1).tolist()} max={arr.max(axis=(0,1)).round(0).tolist()}")

ar.close()

print("\n=== 6) OFFICIAL SINGAPORE CUTSCENE SPOTLIGHTS (podium/garage/rtt/anim) ===")
for path in [SG, SG_F1]:
    sga = erp.ErpFile.open(path)
    print(f"  --- {Path(path).name} ---")
    for r in sga.resources:
        if r.identifier.endswith(".layer") and any(k in r.identifier.lower() for k in ["light", "podium", "anim", "garage", "pit"]):
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances")
            if ins is None: continue
            spots = []
            for ref in ins.wert.ziel.werte:
                b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
                if tp == "SpotLight":
                    on = nm.lower()
                    if any(k in on for k in ["podium", "garage", "pit", "key", "fill", "rim", "rtt", "tunnel", "parfer", "anim", "grid"]):
                        ov = p.feld(b, "overrides").wert.ziel
                        pos = None; sl = {}
                        for f in ov.felder:
                            k = p.wert(f.name)
                            if k == "WorldObject" and f.wert.typ == 0x80:
                                m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                                pos = [round(float(m[12]),1), round(float(m[13]),1), round(float(m[14]),1)]
                            elif k == "SpotLight" and f.wert.typ == 0x80:
                                sl = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
                        spots.append((nm, pos, sl.get("intensity"), sl.get("cutoff"), sl.get("falloff_angle"), sl.get("cutoff_angle"), sl.get("colour"), sl.get("enable_diffuse_dynamic"), sl.get("enable_diffuse_static")))
            if spots:
                print(f"    LAYER {r.identifier.rsplit('/',1)[-1]} ({len(spots)} matching spots):")
                for sp in spots[:20]:
                    print(f"      {sp}")
    sga.close()
