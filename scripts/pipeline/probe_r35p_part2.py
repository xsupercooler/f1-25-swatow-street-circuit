"""Forensic Probe Part 2 for r35p:
1) Exact object causing bright green/white squares along road edge (Figs 2/3/4)
2) Exact `MSC CRUISES` wall intersecting GARAGE 01 / 02 (Figs 5/6)
3) Official Singapore vs Shantou: `podium.layer` (`SunOverrideComponent`, `CutscenePlacement`),
   `lightprobes.layer` (`84` ImageBasedLights!), `lights.layer` (`Skylight`, `WorldLightMap`, pit/garage/podium spots),
   `animations.layer` (`2` SpotLights!), `cutsceneplacementcareer.layer`, and Driver Portrait / Grid Lineup lighting!
4) Podium floor material & LML (Fig 8 flat yellow floor) + Diamond bridge materials & slots (Fig 2).
"""
import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35n3-singapore-final-on-r35m-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)

def dump_layer_objs(ar, suffix):
    r = next((x for x in ar.resources if x.identifier.endswith(suffix)), None)
    if not r: return []
    p = pkg.lesen(r.data())
    out = []
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        nm = p.wert(p.feld(b, "name").wert)
        tp = p.wert(p.feld(b, "template").wert)
        ov = p.feld(b, "overrides").wert.ziel
        pos = None
        if p.feld(ov, "WorldObject") is not None:
            wo = p.feld(ov, "WorldObject").wert.ziel
            if p.feld(wo, "transform") is not None:
                m = p.wert(p.feld(wo, "transform").wert)
                pos = [round(float(m[12]), 1), round(float(m[13]), 1), round(float(m[14]), 1)]
        extra = {}
        for f in ov.felder:
            k = p.wert(f.name)
            if k != "WorldObject" and f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                extra[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
        out.append((tp, nm, pos, extra))
    return out

print("=== 1) F1 GARAGES & INTRUDING MSC CRUISES WALL (FIGS 5 & 6) ===")
garages = [x for x in dump_layer_objs(ar_st, "shantou_n_dev-vehicles.layer") if x[0] == "F1Garage"]
print(f"  Shantou F1Garages ({len(garages)}):")
g_pts = []
for tp, nm, pos, ex in garages:
    print(f"    {nm:35s} pos={pos}")
    g_pts.append(pos)
g_pts = np.array(g_pts)
gx0, gx1 = g_pts[:,0].min() - 15, g_pts[:,0].max() + 15
gz0, gz1 = g_pts[:,2].min() - 15, g_pts[:,2].max() + 15
print(f"  Garage zone XZ: [{gx0:.1f}..{gx1:.1f}] x [{gz0:.1f}..{gz1:.1f}]")

# Check TerrainRes barriers & dressing instances inside garage zone!
tr = gfx.Terrain.aus_bytes(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render").data())
ib = gfx.GfxPuffer.aus_ressource(ar_st.find(tr.ib_kennung)).indizes()
p6 = gfx.GfxPuffer.aus_ressource(ar_st.find(tr.vb_kennungen[6]))
pos6 = np.frombuffer(p6.daten, "<f4").reshape(-1, p6.stride // 4)[:, :3]
for mi_i, m_uri in enumerate(tr.materialien):
    if "usr_rc05_ea_barrier_" in m_uri:
        tris_in = []
        for z in tr.zeichnungen:
            if z.material == mi_i:
                t = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
                c = pos6[t].mean(axis=1)
                m = (c[:,0] >= gx0) & (c[:,0] <= gx1) & (c[:,2] >= gz0) & (c[:,2] <= gz1)
                if np.any(m):
                    tris_in.append(c[m])
        if tris_in:
            pts = np.vstack(tris_in)
            print(f"  TERRAIN BARRIER IN GARAGE ZONE: {m_uri.rsplit('/',1)[-1]:38s} tris={len(pts)} X=[{pts[:,0].min():.1f}..{pts[:,0].max():.1f}] Z=[{pts[:,2].min():.1f}..{pts[:,2].max():.1f}] Y=[{pts[:,1].min():.2f}..{pts[:,1].max():.2f}]")

p_d = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer").data())
for inst in p_d.instanzen():
    x, y, z = inst.matrix[12], inst.matrix[13], inst.matrix[14]
    mn = (inst.modell or "").rsplit("/", 1)[-1].replace(".idf?context=render", "")
    if (gx0 - 30 <= x <= gx1 + 30 and gz0 - 30 <= z <= gz1 + 30) or any(k in mn.lower() for k in ("pit", "garage", "msc", "podium", "scrut")):
        if not any(k in mn.lower() for k in ("tree", "oak", "palm", "plane", "bush", "crowd", "spectator", "stand")):
            print(f"  DRESSING NEAR GARAGE: {mn:48s} pos={[round(x,1), round(y,2), round(z,1)]}")

print("\n=== 2) BRIGHT GREEN/WHITE ROAD-EDGE RECTANGLES (FIGS 2/3/4) ===")
# Check ALL TerrainRes materials near Start straight [200..450, Z~600..700]
for mi_i, m_uri in enumerate(tr.materialien):
    vb0_i = [v for v in tr.material_puffer[mi_i] if v >= 0]
    if not vb0_i: continue
    pv = gfx.GfxPuffer.aus_ressource(ar_st.find(tr.vb_kennungen[vb0_i[0]]))
    pv_pos = np.frombuffer(pv.daten, "<f4").reshape(-1, pv.stride // 4)[:, :3]
    cnt_s = 0; y_rng = [99, -99]
    for z in tr.zeichnungen:
        if z.material == mi_i:
            t = (ib[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + z.basis_vertex).reshape(-1, 3)
            c = pv_pos[t].mean(axis=1)
            m = (c[:,0] >= 250) & (c[:,0] <= 420) & (c[:,2] >= 610) & (c[:,2] <= 685)
            if np.any(m):
                cnt_s += int(np.sum(m))
                y_rng = [min(y_rng[0], float(c[m,1].min())), max(y_rng[1], float(c[m,1].max()))]
    if cnt_s > 0:
        print(f"  START TERRAIN MAT [{mi_i:2d}] {m_uri.rsplit('/',1)[-1]:42s} tris={cnt_s:4d} Y=[{y_rng[0]:.2f}..{y_rng[1]:.2f}]")

print("\n=== 3) PODIUM LAYER & CUTSCENE LIGHTS (SHANTOU vs SINGAPORE) ===")
print("  SHANTOU podium.layer:")
for tp, nm, pos, ex in dump_layer_objs(ar_st, "shantou_n_dev-podium.layer"):
    print(f"    {tp:26s} {nm:42s} pos={pos} keys={list(ex.keys())}")
print("  SINGAPORE podium.layer:")
for tp, nm, pos, ex in dump_layer_objs(ar_sg, "singapore-podium.layer"):
    print(f"    {tp:26s} {nm:42s} pos={pos} keys={list(ex.keys())}")
print("  SINGAPORE animations.layer:")
for tp, nm, pos, ex in dump_layer_objs(ar_sg, "singapore-animations.layer"):
    print(f"    {tp:26s} {nm:42s} pos={pos} ex={ex}")

print("\n=== 4) LIGHTPROBES (`84` ImageBasedLight): SHANTOU vs SINGAPORE ===")
st_lp = dump_layer_objs(ar_st, "shantou_n_dev-lightprobes.layer")
sg_lp = dump_layer_objs(ar_sg, "singapore-lightprobes.layer")
st_lp_pos = np.array([x[2] for x in st_lp if x[2]])
sg_lp_pos = np.array([x[2] for x in sg_lp if x[2]])
print(f"  SHANTOU lightprobes ({len(st_lp)}): bbox={st_lp_pos.min(0).round(1).tolist()}..{st_lp_pos.max(0).round(1).tolist()}")
print("    sample 0:", st_lp[0])
near_g_lp = [x for x in st_lp if x[2] and gx0-40 <= x[2][0] <= gx1+40 and gz0-40 <= x[2][2] <= gz1+40]
print(f"    SHANTOU lightprobes near garages/podium: {len(near_g_lp)}")
for x in near_g_lp[:8]: print("     ", x[1], x[2], x[3])
print(f"  SINGAPORE lightprobes ({len(sg_lp)}): sample 0:", sg_lp[0])

print("\n=== 5) SHANTOU & SINGAPORE SKYLIGHT + EXISTING NON-CIRCUIT SPOTLIGHTS ===")
for tp, nm, pos, ex in dump_layer_objs(ar_st, "shantou_n_dev-lights.layer"):
    if tp != "SpotLight" or ("Spot_Circuit_" not in nm and "Spot_AtmBeam_" not in nm):
        print(f"  ST LIGHT: {tp:16s} {nm:38s} pos={pos} ex={ex}")
for tp, nm, pos, ex in dump_layer_objs(ar_sg, "singapore-lights.layer"):
    print(f"  SG LIGHT: {tp:16s} {nm:38s} pos={pos} ex={ex}")

print("\n=== 6) SHANTOU CUTSCENECAREER LAYER (DRIVER PORTRAITS / GRID LINEUP!) ===")
for tp, nm, pos, ex in dump_layer_objs(ar_st, "shantou_n_dev-cutsceneplacementcareer.layer"):
    print(f"  ST CAREER: {tp:22s} {nm:42s} pos={pos}")
for tp, nm, pos, ex in dump_layer_objs(ar_sg, "singapore-cutsceneplacementcareer.layer"):
    print(f"  SG CAREER: {tp:22s} {nm:42s} pos={pos}")

ar_st.close(); ar_sg.close()
