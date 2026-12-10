"""Pinpoint:
1) Item #1: EXACT reason drivers in Starting Grid / Post-Race RTT portraits are #000000 black silhouettes!
   Check SG wep/*.erp, ST World/TimeOfDay/IBLSH, AND verify RTT camera forward vector & SpotLight cone direction & night TOD!
2) Item #3: Find exact Pit Wall Control Stands (`pit_perch`) in Shantou & how World loads layers (so PitWallCharacter works 100%!).
3) Item #2: Inspect Monza grass textures (`core_grass_a_02/03/04_dh.tif` + `mza_grs_wsm_a/b_d.tif`) & Shantou Haibin promenade grass meshes!
4) Item #7: Check exact 12 triangles of `usr_rc05_pit_entry_kit` slot=01 vs `maintrack` & `pit_1`!
"""
import re, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
PREV = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35q_audit")
PREV.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p2-safetycar-apron-on-r35p-20261209\shantou_n_dev.erp"
SG_DIR = Path(r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep")
MZ = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\monza\wep\monza_common.erp"

print("=== 1) SINGAPORE WEP ERP FILES ===")
for p in sorted(SG_DIR.glob("*.erp")):
    print(f"  {p.name:44s} {p.stat().st_size//1024:7d} KB")

# Check which SG ERP has TimeOfDay, IBLSH, World, and RTT lights!
for fn in ["singapore_common.erp", "singapore_f1.erp", "singapore_night.erp", "singapore_clear.erp", "singapore_sunset.erp", "singapore_midday.erp"]:
    fp = SG_DIR / fn
    if not fp.exists():
        # Try glob matching!
        cands = list(SG_DIR.glob(f"*{fn.split('_')[1].split('.')[0]}*.erp"))
        fp = cands[0] if cands else None
    if fp and fp.exists():
        ax = erp.ErpFile.open(fp)
        rts = {}
        for r in ax.resources:
            if r.resource_type in ("TimeOfDay", "TimeOfDayConfig", "IBLSH", "IBLConfig", "World", "WOInstances", "BakedLightList"):
                rts.setdefault(r.resource_type, []).append(r.identifier.rsplit("/", 1)[-1])
        print(f"  SG {fp.name}: { {k: (len(v), v[:4]) for k,v in rts.items()} }")
        ax.close()

ar_st = erp.ErpFile.open(ST)
print("\n=== 2) SHANTOU World, TimeOfDay, IBLSH, & RTT CAMERA / LIGHTS CHECK ===")
for r in ar_st.resources:
    if r.resource_type in ("World", "TimeOfDay", "TimeOfDayConfig", "IBLSH", "IBLConfig"):
        print(f"  [{r.resource_type:16s}] {r.identifier} ({len(r.data())} B)")
        if r.resource_type == "World" and ("f1" in r.identifier.lower() or "common" in r.identifier.lower() or "shantou" in r.identifier.lower()):
            layers = [s.decode("ascii") for s in re.findall(rb"[a-zA-Z0-9_/-]+?\.layer", r.data())]
            print(f"      layers ({len(layers)}): {[x.rsplit('/',1)[-1] for x in layers if any(w in x for w in ['light','podium','anim','char','garage','probe','pit'])]}")

# Check ALL TimeOfDay XML/BXML contents in ST vs SG!
print("\n  --- ST TimeOfDay resources ---")
for r in ar_st.resources:
    if r.resource_type in ("TimeOfDay", "TimeOfDayConfig"):
        raw = r.data()
        txt = raw.decode("utf-8", errors="ignore")
        if "<" in txt[:64]:
            print(f"  {r.identifier.rsplit('/',1)[-1]} (XML, {len(txt)} chars):")
            for line in txt.splitlines():
                if any(k in line.lower() for k in ["ibl", "rtt", "podium", "sun", "light", "diffuse", "specular", "ambient", "night", "exposure", "sky", "probe"]):
                    print("    ", line.strip()[:140])
        else:
            print(f"  {r.identifier.rsplit('/',1)[-1]} (binary, {len(raw)} B)")

# Check ST IBLSH resources! Are they ZEROED OUT?!
print("\n  --- ST IBLSH resources (float32 values!) ---")
for r in ar_st.resources:
    if r.resource_type == "IBLSH" or r.identifier.endswith(".sh"):
        raw = r.data()
        arr = np.frombuffer(raw[:(len(raw)//4)*4], dtype="<f4")
        fin = arr[np.isfinite(arr) & (np.abs(arr) < 1e6)]
        print(f"  [{r.resource_type}] {r.identifier.rsplit('/',1)[-1]:40s} len={len(raw):6d} min={fin.min():.4f} max={fin.max():.4f} mean={fin.mean():.4f} nonzero={(np.abs(fin)>1e-6).sum()}/{len(fin)}")

# Check ST key0..17 diffuse/specular cubemap textures! Are they ZEROED OUT?!
print("\n  --- ST key*_2019.diffuse/specular.dds brightness! ---")
for r in ar_st.resources:
    if ("key0_2019" in r.identifier or "key1_2019" in r.identifier or "key17_2019" in r.identifier or "key12_2019" in r.identifier) and r.identifier.endswith(".image"):
        t = gfx.Textur.aus_ressource(r)
        raw_b = t.daten[:min(len(t.daten), 4096)]
        print(f"  {r.identifier.rsplit('/',1)[-1]:38s} {t.breite}x{t.hoehe} layers={t.schichten} fmt={t.format} bytes={len(t.daten)} nonzero_bytes={np.count_nonzero(np.frombuffer(t.daten, dtype=np.uint8))}/{len(t.daten)}")

# ALSO check if any SG night ERP has a `podium` or `rtt` light or `IBLSH`!
for p in sorted(SG_DIR.glob("*.erp")):
    if any(k in p.name.lower() for k in ["night", "clear", "tod", "sky", "light"]):
        ax = erp.ErpFile.open(p)
        ibls = [r for r in ax.resources if r.resource_type in ("IBLSH", "IBLConfig", "TimeOfDay")]
        spots_rtt = []
        for r in ax.resources:
            if r.identifier.endswith(".layer"):
                pl = pkg.lesen(r.data())
                ins = pl.feld(pl.wurzel.ziel, "instances")
                if ins is None: continue
                for ref in ins.wert.ziel.werte:
                    b = ref.ziel; nm = str(pl.wert(pl.feld(b,"name").wert))
                    if any(k in nm.lower() for k in ["rtt", "tunnel", "podium", "driver", "portrait"]):
                        spots_rtt.append((r.identifier.rsplit("/",1)[-1], nm, pl.wert(pl.feld(b,"template").wert)))
        if ibls or spots_rtt:
            print(f"  SG {p.name}: ibl/tod={[r.identifier.rsplit('/',1)[-1] for r in ibls[:8]]} rtt_objs={spots_rtt[:8]}")
        ax.close()

print("\n=== 3) ITEM #3: FIND SHANTOU PIT WALL CONSOLES IN MESHES & LAYERS ===")
# Check `usr_rc03_s01_pit_complex` or `objects_garages_f1` or `shantou_n_dev` for pit wall consoles!
# Wait: earlier `objects_garages_f1.layer` had 0 templates! Where are the pit consoles rendered?
# Check ALL meshes in Shantou near the pit wall (between maintrack Z~555 and pitlane Z~565, X=[-260..-100])!
base_pit = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
m_pit = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base_pit}.idf?lod=0&mesh").data())
p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
ib_pit = gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&ib=0")).indizes()
print("  usr_rc03_s01_pit_complex slots in south pit-wall strip (Z < Z_gar - 8.5):")
for z in m_pit.zeichnungen:
    tn = m_pit.teilnetze[z.teilnetz]
    pts = p_pit[np.unique(ib_pit[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)]
    zg = 568.91 + 0.1412 * (pts[:,0] + 252.98)
    south = pts[pts[:,2] < zg - 8.5]
    if len(south) >= 10:
        print(f"    slot={m_pit.materialnamen[tn.material]:6s} south_verts={len(south):4d} X=[{south[:,0].min():.1f},{south[:,0].max():.1f}] Y=[{south[:,1].min():.2f},{south[:,1].max():.2f}] Z=[{south[:,2].min():.1f},{south[:,2].max():.1f}]")

# Also check ALL World-space IDFs with vertices in the pit-wall strip (X=[-265..-100], Z_gar-16 < Z < Z_gar-8)!
for r in ar_st.resources:
    if r.identifier.endswith(".idf?lod=0&mesh") and "shantou_n_dev/objects/idf/" in r.identifier:
        base = r.identifier[:-len(".idf?lod=0&mesh")]
        rv = ar_st.find(f"{base}.idf?lod=all&vb=0")
        if not rv: continue
        pf = gfx.GfxPuffer.aus_ressource(rv)
        if pf.stride < 12: continue
        pts = np.frombuffer(pf.daten, "<f4").reshape(-1, pf.stride//4)[:, :3]
        if len(pts) == 0: continue
        zg = 568.91 + 0.1412 * (pts[:,0] + 252.98)
        m = (pts[:,0] >= -265) & (pts[:,0] <= -100) & (pts[:,2] >= zg - 16.0) & (pts[:,2] <= zg - 8.5) & (pts[:,1] >= 0.3) & (pts[:,1] <= 4.5)
        if np.sum(m) >= 20:
            sub = pts[m]
            print(f"  PITWALL MESH {base.rsplit('/',1)[-1]:44s} verts={int(m.sum()):5d} X=[{sub[:,0].min():.1f},{sub[:,0].max():.1f}] Y=[{sub[:,1].min():.2f},{sub[:,1].max():.2f}] Z=[{sub[:,2].min():.1f},{sub[:,2].max():.1f}]")

print("\n=== 4) ITEM #7: EXACT 12 TRIANGLES OF usr_rc05_pit_entry_kit slot=01 vs maintrack & pit_1 ===")
r_sp = next(r for r in ar_st.resources if r.identifier.endswith("ai_track.trackspacespline"))
doc = bxml.read_resource(r_sp)
sps = {}
for el in doc.root.children:
    if hasattr(el, "name") and el.name == "TrackSpaceSpline":
        pts = [[float(v) for v in cc.attrib["position"].split(",")] for c in el.children if hasattr(c,"children") for cc in c.children if hasattr(cc,"attrib") and "position" in cc.attrib]
        if not pts:
            pts = [[float(v) for v in c.attrib["position"].split(",")] for c in el.children if hasattr(c,"attrib") and "position" in c.attrib]
        sps[el.attrib.get("name","")] = np.array(pts)
base_pe = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc05_pit_entry_kit"
m_pe = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base_pe}.idf?lod=0&mesh").data())
p_pe = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pe}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
ib_pe = gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pe}.idf?lod=all&ib=0")).indizes()
for z in m_pe.zeichnungen:
    tn = m_pe.teilnetze[z.teilnetz]
    if m_pe.materialnamen[tn.material] == "01":
        vids = np.unique(ib_pe[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)
        for vi in vids:
            pt = p_pe[vi]
            # Find nearest maintrack & pit_1 Z at this X
            mt = sps["maintrack"]; mt_s = mt[(mt[:,0]>=-425)&(mt[:,0]<=-340)&(mt[:,2]>=500)]
            p1 = sps["pit_1"]; p1_s = p1[(p1[:,0]>=-425)&(p1[:,0]<=-340)]
            mz = float(mt_s[np.argmin(np.abs(mt_s[:,0]-pt[0])), 2]) if len(mt_s) else 0
            pz = float(p1_s[np.argmin(np.abs(p1_s[:,0]-pt[0])), 2]) if len(p1_s) else 0
            print(f"    v{vi:3d}: X={pt[0]:7.2f} Y={pt[1]:.3f} Z={pt[2]:6.2f} | maintrack_Z={mz:6.2f} (d={pt[2]-mz:+.2f}) | pit1_Z={pz:6.2f} (d={pt[2]-pz:+.2f})")

print("\n=== 5) ITEM #2: HAIBIN PROMENADE GRASS & MONZA GRASS PREVIEW ===")
ar_mz = erp.ErpFile.open(MZ)
for fn in ["core_grass_a_02_dh.tif", "core_grass_a_03_dh.tif", "core_grass_a_04_dh.tif", "mza_grs_wsm_a_d.tif", "mza_grs_wsm_b_d.tif"]:
    rm = next((r for r in ar_mz.resources if r.identifier.endswith(fn + ".image")), None)
    if rm:
        im = gt.textur_bild(gfx.Textur.aus_ressource(rm))
        im.save(PREV / f"mz_{fn.replace('.tif','.png')}")
        print(f"  Saved mz_{fn.replace('.tif','.png')} ({im.size})")
ar_mz.close()
ar_st.close()
