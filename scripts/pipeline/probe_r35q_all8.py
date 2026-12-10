"""Comprehensive forensic audit for r35q covering ALL 8 user items against Official F1 25 Singapore, Monza, and Zandvoort!"""
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p2-safetycar-apron-on-r35p-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"
MZ = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\monza\wep\monza_common.erp"
ZV = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\zandvoort\wep\zandvoort_common.erp"

ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)
ar_mz = erp.ErpFile.open(MZ)

print("=================================================================")
print("ITEM #1: DRIVER PORTRAIT BLACK SILHOUETTES (RTT LIGHTING IN SG vs ST)")
print("=================================================================")
for tag, ax, pfx in [("ST", ar_st, "shantou_n_dev"), ("SG", ar_sg, "singapore")]:
    print(f"\n--- {tag} podium.layer ALL instances ---")
    rp = next(r for r in ax.resources if r.identifier.endswith(f"{pfx}-podium.layer"))
    p = pkg.lesen(rp.data())
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
        ov = p.feld(b, "overrides").wert.ziel
        ex = {}
        for f in ov.felder:
            k = p.wert(f.name)
            if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                if k == "WorldObject":
                    m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                    ex["pos"] = [round(float(m[12]),2), round(float(m[13]),2), round(float(m[14]),2)]
                else:
                    ex[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
        print(f"  [{tp:26s}] {nm:42s} {ex}")

    # Find ALL lights / probes / cameras within 30m of rtt_placement or tunnel_placement across ALL layers!
    rtt_pos = None
    for inst in p.instanzen():
        if "rtt_placement" in inst.name:
            M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
            rtt_pos = M[3, :3]
    print(f"  --- {tag} ALL layer instances within 35m of rtt_placement {rtt_pos.round(1).tolist()} ---")
    for r in ax.resources:
        if r.identifier.endswith(".layer"):
            pl = pkg.lesen(r.data())
            ins = pl.feld(pl.wurzel.ziel, "instances")
            if ins is None: continue
            for ref in ins.wert.ziel.werte:
                b = ref.ziel; nm = pl.wert(pl.feld(b,"name").wert); tp = pl.wert(pl.feld(b,"template").wert)
                ov = pl.feld(b, "overrides").wert.ziel
                pos = None; info = {}
                for f in ov.felder:
                    k = pl.wert(f.name)
                    if k == "WorldObject" and f.wert.typ == 0x80:
                        tf = pl.feld(f.wert.ziel, "transform")
                        if tf:
                            m = pl.wert(tf.wert)
                            pos = np.array([float(m[12]), float(m[13]), float(m[14])])
                    elif f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi" and k in ("SpotLight","PointLight","DirectionalLight","ImageBasedLight","SunOverrideComponent","LitPlanarReflection","Light"):
                        info[k] = {pl.wert(ff.name): pl.wert(ff.wert) for ff in f.wert.ziel.felder}
                if pos is not None and np.linalg.norm(pos - rtt_pos) <= 35.0:
                    print(f"    [{r.identifier.rsplit('/',1)[-1]:30s}] [{tp:20s}] {nm:38s} pos={pos.round(1).tolist()} {info}")

print("\n  --- SG ALL layers containing 'rtt' or 'tunnel' or 'podium' or 'sun' or 'light' ---")
for r in ar_sg.resources:
    if r.identifier.endswith(".layer"):
        ln = r.identifier.rsplit("/",1)[-1]
        if any(k in ln.lower() for k in ["light", "podium", "rtt", "tunnel", "anim", "garage", "pit", "char", "crew", "wall"]):
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances")
            cnt = len(ins.wert.ziel.werte) if ins else 0
            tps = {}
            if ins:
                for ref in ins.wert.ziel.werte:
                    tp = p.wert(p.feld(ref.ziel,"template").wert)
                    tps[tp] = tps.get(tp, 0) + 1
            print(f"  SG LAYER {ln:44s} n={cnt:4d} tps={tps}")

print("\n=================================================================")
print("ITEM #2: GRASS MATERIALS IN SHANTOU vs MONZA")
print("=================================================================")
print("--- Shantou grass-related materials ---")
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes":
        rn = r.identifier.rsplit("/",1)[-1]
        if any(k in rn.lower() for k in ["grass", "lawn", "turf", "park", "tidal_03", "tidal_05", "tidal_10", "tidal_13", "haibin", "promenade"]):
            gm = gfx.Material.aus_bytes(r.data())
            print(f"  ST {rn:42s} sh={gm.shader.rsplit('/',1)[-1]:26s} tex={ {k:v.rsplit('/',1)[-1] for k,v in gm.texturen().items()} }")

print("\n--- Monza grass materials & textures ---")
for r in ar_mz.resources:
    if r.resource_type == "GfxMaterialRes" and "grass" in r.identifier.lower():
        gm = gfx.Material.aus_bytes(r.data())
        print(f"  MZ {r.identifier.rsplit('/',1)[-1]:42s} sh={gm.shader.rsplit('/',1)[-1]:26s} tex={ {k:v.rsplit('/',1)[-1] for k,v in gm.texturen().items()} }")

print("\n=================================================================")
print("ITEM #3: PIT WALL ENGINEERS (SG & MONZA animatedcharacters / pitwall)")
print("=================================================================")
for tag, ax in [("SG", ar_sg), ("MZ", ar_mz), ("ST", ar_st)]:
    for r in ax.resources:
        if r.identifier.endswith(".layer") and any(k in r.identifier.lower() for k in ["animatedchar", "pitwall", "pit_wall", "engineer", "gantry", "pitboard", "crew"]):
            p = pkg.lesen(r.data())
            ins = p.feld(p.wurzel.ziel, "instances")
            cnt = len(ins.wert.ziel.werte) if ins else 0
            sample = []
            if ins:
                for ref in ins.wert.ziel.werte[:8]:
                    b = ref.ziel
                    nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
                    sample.append((nm, tp))
            print(f"  {tag} {r.identifier.rsplit('/',1)[-1]:46s} n={cnt:4d} sample={sample[:5]}")

# Also check SG_F1!
ar_sgf1 = erp.ErpFile.open(SG_F1)
for r in ar_sgf1.resources:
    if r.identifier.endswith(".layer") and any(k in r.identifier.lower() for k in ["animatedchar", "pitwall", "garage", "pit", "light", "podium", "rtt"]):
        p = pkg.lesen(r.data())
        ins = p.feld(p.wurzel.ziel, "instances")
        cnt = len(ins.wert.ziel.werte) if ins else 0
        if cnt > 0:
            tps = {}
            sample = []
            for ref in ins.wert.ziel.werte:
                b = ref.ziel
                nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
                tps[tp] = tps.get(tp, 0) + 1
                if len(sample) < 6: sample.append((nm, tp))
            print(f"  SG_F1 {r.identifier.rsplit('/',1)[-1]:44s} n={cnt:4d} tps={tps} sample={sample[:4]}")
ar_sgf1.close()

print("\n=================================================================")
print("ITEM #4: PIT GARAGE INTERIOR HEIGHT & LML & LIGHTS")
print("=================================================================")
# Check usr_rc03_s01_pit_complex LML & exact garage interior Y bounds around F1Garage1 (-252.98, 0, 568.91) & F1Garage5 (-200.71, 0, 576.29)
p_dr = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
r_rad_lml = ar_st.find(licht.LML_RADIANCE_KENNUNG)
lk = licht.Lichtkarte.aus_bytes(r_rad_lml.data())
uid_to_lml = {e.uid.hex().lower(): e for e in lk.eintraege}
for inst in p_dr.instanzen():
    if "pit_complex" in (inst.modell or "").lower() or "pit" in inst.name.lower():
        uh = str(inst.uniqueid).lower().replace("-", "")
        print(f"  PIT INST: {inst.name:48s} lml={uid_to_lml.get(uh)}")

base_pit = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
# Sample vertices directly above F1Garage5 (-200.71, 576.29) in Z=[574..592]
sub_g5 = p_pit[(p_pit[:,0] >= -206) & (p_pit[:,0] <= -195) & (p_pit[:,2] >= 572) & (p_pit[:,2] <= 596)]
ys = np.unique(np.round(sub_g5[:, 1], 2))
print(f"  pit_complex around Garage 5 (X[-206..-195], Z[572..596]): Z=[{sub_g5[:,2].min():.1f},{sub_g5[:,2].max():.1f}] unique Y={ys[:20].tolist()}")

print("\n=================================================================")
print("ITEM #5: ALL BUILDING SURFACE MAPS & SINGAPORE BUILDING MATERIALS")
print("=================================================================")
# Count ALL surface maps referenced by ALL building/object materials in Shantou!
srf_counts = {}
for r in ar_st.resources:
    if r.resource_type == "GfxMaterialRes" and "/objects/materials/" in r.identifier:
        gm = gfx.Material.aus_bytes(r.data())
        sm = gm.texturen().get("me_surfaceMap", "")
        if sm:
            srf_counts[sm] = srf_counts.get(sm, 0) + 1
print("  Top 15 surface maps in Shantou objects/materials:")
for sm, cnt in sorted(srf_counts.items(), key=lambda x: -x[1])[:15]:
    ri = ar_st.find(sm + ".image")
    if ri:
        t = gfx.Textur.aus_ressource(ri)
        arr = np.array(gt.textur_bild(t), dtype=np.float32)
        print(f"    {cnt:4d}x {sm.rsplit('/',1)[-1]:36s} {t.breite}x{t.hoehe} ext={t.extern_pfad is not None!s:5s} meanRGB={arr[...,:3].mean(axis=(0,1)).round(1).tolist()} maxG={arr[...,1].max():.0f}")
    else:
        print(f"    {cnt:4d}x {sm.rsplit('/',1)[-1]:36s} (no .image)")

print("\n  Sample Official Singapore building materials (shader + surfaceMap meanRGB + constants):")
sg_shown = 0
for r in ar_sg.resources:
    if r.resource_type == "GfxMaterialRes" and any(k in r.identifier.lower() for k in ["bldg", "building", "hotel", "tower", "office", "shop", "facade"]):
        gm = gfx.Material.aus_bytes(r.data())
        sm = gm.texturen().get("me_surfaceMap", "")
        s_rgb = None
        if sm and ar_sg.find(sm + ".image"):
            t = gfx.Textur.aus_ressource(ar_sg.find(sm + ".image"))
            arr = np.array(gt.textur_bild(t), dtype=np.float32)
            s_rgb = arr[..., :3].mean(axis=(0, 1)).round(1).tolist()
        print(f"    SG {r.identifier.rsplit('/',1)[-1]:38s} sh={gm.shader.rsplit('/',1)[-1]:26s} srf={sm.rsplit('/',1)[-1]:30s} sRGB={s_rgb} k={ {k:v for k,v in gm.konstanten().items() if any(w in k.lower() for w in ['spec','rough','gloss','smooth','metal','refl','fres'])} }")
        sg_shown += 1
        if sg_shown >= 12: break

print("\n=================================================================")
print("ITEM #8: XIAOGONGYUAN SIGNBOARDS MATERIAL & SURFACE MAP")
print("=================================================================")
sb_emb = ar_st.find("eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.emb?context=default")
for mu in [s.decode("ascii") for s in re.findall(rb"eaid://[a-zA-Z0-9_/:.?-]+?\.material", sb_emb.data())]:
    gm = gfx.Material.aus_bytes(ar_st.find(mu).data())
    sm = gm.texturen().get("me_surfaceMap", "")
    s_rgb = None
    if sm and ar_st.find(sm + ".image"):
        arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar_st.find(sm + ".image"))), dtype=np.float32)
        s_rgb = arr[..., :3].mean(axis=(0, 1)).round(1).tolist()
    print(f"  SB MAT {mu.rsplit('/',1)[-1]}: sh={gm.shader.rsplit('/',1)[-1]} tex={ {k:v.rsplit('/',1)[-1] for k,v in gm.texturen().items()} } sRGB={s_rgb} k={gm.konstanten()}")

ar_st.close(); ar_sg.close(); ar_mz.close()
