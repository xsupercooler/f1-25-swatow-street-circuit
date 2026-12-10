"""2-second final check before writing r35q modules:
1) Verify `key0..19_2019.diffuse.dds` night HDR luminance + check if `shantou_n_dev` has ANY RTT portrait camera/light bug!
2) Check exact UV rectangles of the 13 signboards in `usr_rc23_smallpark_signboards.idf` + check `usr_rc23_xgy_signboards_d.tif.2025.mipmaps` full-res size!
3) Check `PitWallCharacter` orientation in Singapore vs Shantou's 10 pit-wall consoles (`usr_rc03_s01_pit_complex` slots 10..39) & `shantou_n_dev-animatedcharacters_pitboard.layer`!
"""
import sys, re
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, bxml

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p2-safetycar-apron-on-r35p-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"
GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")

ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)
ar_sgf1 = erp.ErpFile.open(SG_F1)

print("=== 1) CHECK ST vs SG PODIUM & RTT MATRICES + DRIVER PORTRAIT LIGHT SOURCE ===")
# Check SG `singapore_common.erp` `singapore-podium.layer` vs `shantou_n_dev-podium.layer` ALL overrides of SunOverrideComponent & CutscenePlacement & StaticCamera!
for tag, ax, ln in [("ST", ar_st, "shantou_n_dev-podium.layer"), ("SG", ar_sg, "singapore-podium.layer")]:
    p = pkg.lesen(next(r for r in ax.resources if r.identifier.endswith(ln)).data())
    print(f"  --- {tag} {ln} ---")
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel; nm = str(p.wert(p.feld(b,"name").wert)); tp = str(p.wert(p.feld(b,"template").wert))
        if tp in ("CutscenePlacement", "StaticCamera", "SunOverrideComponent"):
            ov = p.feld(b, "overrides").wert.ziel
            ex = {}
            for f in ov.felder:
                k = p.wert(f.name)
                if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi":
                    if k == "WorldObject":
                        m = p.wert(p.feld(f.wert.ziel, "transform").wert)
                        ex["M"] = [[round(float(m[r*4+c]),3) for c in range(3)] for r in range(4)]
                    else:
                        ex[k] = {p.wert(ff.name): p.wert(ff.wert) for ff in f.wert.ziel.felder}
            print(f"    [{tp:22s}] {nm:38s} {ex}")

# ALSO check `shantou_n_dev` `keys_2019.diffuse_sh.sh` for probe 0..5 across all 20 keys!
r_sh = ar_st.find("eaid://environment_package/tracks/shantou_n_dev/probes/keys_2019.diffuse_sh.sh")
if r_sh:
    raw = r_sh.data()
    print(f"\n  ST keys_2019.diffuse_sh.sh: len={len(raw)} (20 keys x 84 probes = {20*84} -> {len(raw)/(20*84):.1f} B/probe-key)")
    # Check float32 energy per key (20 keys)
    arr = np.frombuffer(raw[16:], dtype="<f4") if len(raw) % (20*84) != 0 else np.frombuffer(raw, dtype="<f4")
    per_k = len(arr) // 20
    print("  Mean abs SH coeff per key 0..19:", [round(float(np.abs(arr[k*per_k:(k+1)*per_k]).mean()), 2) for k in range(20)])

# ALSO check if Singapore has a `singapore_tod` or `probes` in ANOTHER ERP in `tracks/singapore/` or `lighting_package`!
for sub in ["environment_package/tracks/singapore", "environment_package/lighting_package", "lighting_package"]:
    p_d = GAME_ROOT / "2025_asset_groups" / sub
    if p_d.exists():
        print(f"  DIR {sub}: {[x.name for x in list(p_d.rglob('*.erp'))[:12]]}")

print("\n=== 2) CHECK SG PitWallCharacter FACING DIRECTION vs TRACK ===")
# Check SG maintrack vs PitWallCharacter_0 [702.92, -11.87, 46.65], Z=[0.99, 0, -0.138]
r_sp_sg = next(r for r in ar_sg.resources if r.identifier.endswith("ai_track.trackspacespline"))
doc_sg = bxml.read_resource(r_sp_sg)
for el in doc_sg.root.children:
    if hasattr(el, "name") and el.name == "TrackSpaceSpline":
        pts = np.array([[float(v) for v in cc.attrib["position"].split(",")] for c in el.children if hasattr(c,"children") for cc in c.children if hasattr(cc,"attrib") and "position" in cc.attrib] or [[float(v) for v in c.attrib["position"].split(",")] for c in el.children if hasattr(c,"attrib") and "position" in c.attrib])
        sc = np.array([702.92, -11.87, 46.65])
        d = np.hypot(pts[:,0]-sc[0], pts[:,2]-sc[2])
        i = int(np.argmin(d))
        vec = pts[i] - sc
        print(f"  SG PitWallCharacter_0 -> {el.attrib.get('name'):10s}: dist={d[i]:.2f}m vec={vec.round(2).tolist()} dot(Z,vec)={float(np.dot([0.99,0,-0.138], vec)):+.2f}")

# Check exact centroids of all 10 pit wall consoles in Shantou `usr_rc03_s01_pit_complex` (slots 10..39)!
base_pit = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s01_pit_complex"
m_pit = gfx.GfxMesh.aus_bytes(ar_st.find(f"{base_pit}.idf?lod=0&mesh").data())
p_pit = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
ib_pit = gfx.GfxPuffer.aus_ressource(ar_st.find(f"{base_pit}.idf?lod=all&ib=0")).indizes()
print("\n  Shantou 10 Pit Wall Consoles (from slots 10,13,16,...,37):")
for ci in range(10):
    sn_str = f"{10 + ci*3:02d}"
    for z in m_pit.zeichnungen:
        tn = m_pit.teilnetze[z.teilnetz]
        if m_pit.materialnamen[tn.material] == sn_str:
            pts = p_pit[np.unique(ib_pit[z.start_index:z.start_index+z.index_anzahl].astype(np.int64) + tn.basis_vertex)]
            print(f"    Console {ci:2d} (slot {sn_str}): center=[{pts[:,0].mean():.2f}, {pts[:,1].min():.2f}, {pts[:,2].mean():.2f}] X=[{pts[:,0].min():.2f},{pts[:,0].max():.2f}] Y=[{pts[:,1].min():.2f},{pts[:,1].max():.2f}] Z=[{pts[:,2].min():.2f},{pts[:,2].max():.2f}]")

print("\n=== 3) CHECK XGY SIGNBOARDS FULL-RES MIPMAPS ON DISK & 13 PANELS UV BOUNDS ===")
for fn in ["usr_rc23_xgy_signboards_d.tif.image", "usr_rc23_xgy_signboards_lm.tif.image", "usr_rc23_xgy_signboards_s.tif.image"]:
    t = gfx.Textur.aus_ressource(ar_st.find(f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{fn}"))
    print(f"  {fn:38s} {t.breite}x{t.hoehe} ext={t.extern_pfad} ext_mips={len(t.extern_mips)}")

ar_st.close(); ar_sg.close(); ar_sgf1.close()
