"""Final micro-probe before building r35p:
1) Inspect `usr_rc03_s06_road_markings` slots/materials (find exact cause of green/white road-edge squares in Figs 2/3/4!)
2) Inspect exact XZ profile of the 602 MSC barrier tris vs pit lane & F1Garage1..10 (Figs 5/6!)
3) Inspect `shantou_n_dev-podium.layer` vs `singapore-podium.layer` `SunOverrideComponent` & `rtt_placement` transforms!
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
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
ar = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)

print("=== 1) usr_rc03_s06_road_markings SLOTS & MATERIALS ===")
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s06_road_markings"
m0 = gfx.GfxMesh.aus_bytes(ar.find(f"{base}.idf?lod=0&mesh").data())
p0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
ibp = gfx.GfxPuffer.aus_ressource(ar.find(f"{base}.idf?lod=all&ib=0"))
ib = np.frombuffer(ibp.daten, "<u4" if ibp.stride == 4 else "<u2")
emb_raw = ar.find(f"{base}.emb?context=default").data()
mats = [s.decode("ascii") for s in re.findall(rb"eaid://[a-zA-Z0-9_/:.?-]+?\.material", emb_raw)]
print("  slots:", m0.materialnamen)
for z in m0.zeichnungen:
    tn = m0.teilnetze[z.teilnetz]; sn = m0.materialnamen[tn.material]
    vids = np.unique(ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)
    pts = p0[vids]
    in_st = np.sum((pts[:,0]>=280)&(pts[:,0]<=420)&(pts[:,2]>=620)&(pts[:,2]<=675))
    mu = mats[tn.material] if tn.material < len(mats) else "?"
    rm = ar.find(mu) if mu != "?" else None
    gm = gfx.Material.aus_bytes(rm.data()) if rm else None
    k = gm.konstanten() if gm else {}
    dm = gm.texturen().get("me_diffuseMap","") if gm else ""
    d_rgb = None
    if dm and ar.find(dm+".image"):
        arr = np.array(gt.textur_bild(gfx.Textur.aus_ressource(ar.find(dm+".image"))), dtype=np.float32)
        d_rgb = arr.mean(axis=(0,1)).round(0).tolist()
    print(f"  slot={sn} tris={z.index_anzahl//3:5d} in_start={in_st:4d} mat={mu.rsplit('/',1)[-1]:38s} sh={gm.shader.rsplit('/',1)[-1] if gm else '?':24s} tint={k.get('me_diffuseTint')} si={k.get('me_selfIlluminationLevel')} glow={k.get('me_glowLevel')} dRGB={d_rgb}")

print("\n=== 2) GARAGE 1..10 vs PIT LANE SPLINE vs INTRUDING BARRIERS ===")
r_sp = next(r for r in ar.resources if r.identifier.endswith("shantou_n_dev_ai_track.trackspacespline"))
doc = bxml.read_resource(r_sp)
for el in doc.root.children:
    if isinstance(el, bxml.Element) and el.name == "Spline":
        sp_nm = el.attrib.get("name", "")
        pts = [tuple(float(v) for v in c.attrib["position"].split(",")) for c in el.children if isinstance(c, bxml.Element) and c.name == "Knot"]
        if not pts: continue
        pa = np.array(pts)
        m = (pa[:,0] >= -265) & (pa[:,0] <= -125) & (pa[:,2] >= 500) & (pa[:,2] <= 610)
        if np.any(m):
            sub = pa[m]
            print(f"  spline {sp_nm:14s} in X[-265..-125]: count={len(sub)} Z_at_X=-250:{sub[np.argmin(np.abs(sub[:,0]+250)), 2]:.2f} Z_at_X=-200:{sub[np.argmin(np.abs(sub[:,0]+200)), 2]:.2f} Z_at_X=-140:{sub[np.argmin(np.abs(sub[:,0]+140)), 2]:.2f}")

# Check ALL TerrainRes barrier lines at X=-200 (cross-section along Z from 510 to 605)!
tr = gfx.Terrain.aus_bytes(ar.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
ib_t = gfx.GfxPuffer.aus_ressource(ar.find(tr.ib_kennung)).indizes()
pos6 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[6])).daten, "<f4").reshape(-1, 3)
print("  Cross-section at X in [-205..-195] (Garage 5 at [-200.7, 576.3]):")
for mi_i, m_uri in enumerate(tr.materialien):
    if "usr_rc05_ea_barrier_" in m_uri or "concrete" in m_uri or "track" in m_uri:
        vb0 = tr.material_puffer[mi_i][0]
        puf = gfx.GfxPuffer.aus_ressource(ar.find(tr.vb_kennungen[vb0]))
        pv = np.frombuffer(puf.daten, "<f4").reshape(-1, puf.stride // 4)[:, :3]
        zs = []
        for z in tr.zeichnungen:
            if z.material == mi_i:
                t = (ib_t[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
                c = pv[t].mean(axis=1)
                m = (c[:,0] >= -205) & (c[:,0] <= -195) & (c[:,2] >= 510) & (c[:,2] <= 610)
                if np.any(m): zs.extend(c[m, 2].tolist())
        if zs:
            za = np.array(zs)
            # Cluster Z values into bands (2m gap)
            za.sort()
            bands = [[za[0], za[0]]]
            for v in za[1:]:
                if v - bands[-1][1] > 2.0: bands.append([v, v])
                else: bands[-1][1] = v
            print(f"    {m_uri.rsplit('/',1)[-1]:38s} Z_bands={[(round(a,1), round(b,1)) for a,b in bands]}")

print("\n=== 3) PODIUM SunOverrideComponent & RTT TRANSFORMS (SHANTOU vs SINGAPORE) ===")
for tag, ax, suf in [("ST", ar, "shantou_n_dev-podium.layer"), ("SG", ar_sg, "singapore-podium.layer")]:
    p = pkg.lesen(next(x for x in ax.resources if x.identifier.endswith(suf)).data())
    print(f"  --- {tag} ---")
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel; nm = p.wert(p.feld(b,"name").wert); tp = p.wert(p.feld(b,"template").wert)
        if tp in ("SunOverrideComponent", "CutscenePlacement", "StaticCamera", "CutscenePlacementParcFerme"):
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
            print(f"    {nm:42s} {ex}")

ar.close(); ar_sg.close()
