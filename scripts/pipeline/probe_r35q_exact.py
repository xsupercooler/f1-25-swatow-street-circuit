"""Final 3-second forensic check before writing r35q modules:
1) Item #1 (RTT Black Driver Silhouettes):
   - Inspect config_diffuse_2019.ibl XML & 84 probe positions in shantou_n_dev-lightprobes.layer!
   - Inspect ALL 12 instances in singapore-animatedcharacters.layer AND singapore-podium.layer / singapore_common.erp!
   - Check why drivers in Fig 1 were pitch-black (check if `rtt_placement` is outside all 84 probes, check `shantou_n_dev-podium.layer` SunOverrideComponent vs Singapore, AND check `shantou_n_dev` `common_front_end` / `databases` / `swofty`!).
2) Item #2 (Grass):
   - Check ALL Monza grass textures (including external .mipmaps resolution in Steam F1 25 folder!) AND inspect `usr_s06_layer1..4_d.tif` + Haibin promenade grass (`usr_haibin_raised_walk_seed_05_r01_02_d.tif`, `usr_rc03_s02_renmin_tidal_03/10/13_d.tif`, `usr_r35j_005_park_lawn_d.tif`)!
3) Item #3 (Pit Wall Engineers):
   - Measure exact local offset of `PitWallCharacter_0..11` vs `pit_perch` models in Official Singapore (`singapore_f1.erp` + `singapore_common.erp`)!
   - Check if `shantou_n_dev-animatedcharacters_pitboard.layer` is already loaded by `shantou_n_dev_common.wep` (YES! We saw it in line 21!) and what template/fields `PitWallCharacter` uses!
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
from ego import erp, grafik as gfx, grafik_textur as gt, pkg, licht

ST = r"D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\candidates\rc06-r35p2-safetycar-apron-on-r35p-20261209\shantou_n_dev.erp"
SG = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_common.erp"
SG_F1 = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\singapore\wep\singapore_f1.erp"
MZ = r"D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\monza\wep\monza_common.erp"
GAME_ROOT = Path(r"D:\SteamLibrary\steamapps\common\F1 25")

ar_st = erp.ErpFile.open(ST)
ar_sg = erp.ErpFile.open(SG)
ar_sgf1 = erp.ErpFile.open(SG_F1)
ar_mz = erp.ErpFile.open(MZ)

print("=== 1) ITEM #1: RTT PROBE COVERAGE + IBL CONFIG + DRIVER PORTRAIT CHECK ===")
# Print config_diffuse_2019.ibl first 25 lines
r_iblc = ar_st.find("eaid://environment_package/tracks/shantou_n_dev/probes/config_diffuse_2019.ibl")
print("  config_diffuse_2019.ibl:")
for ln in r_iblc.data().decode("utf-8", errors="ignore").splitlines()[:22]:
    print("   ", ln)

# Check ALL 84 original probes vs rtt_placement [-32.83, -62.38, 130.03] and vs podium [305.66, 4.56, 668.38] and vs garages [-200, 3, 576]!
p_pr = pkg.lesen(ar_st.find("eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-lightprobes.layer").data())
orig_probes = []
for idx, ref in enumerate(p_pr.feld(p_pr.wurzel.ziel, "instances").wert.ziel.werte):
    b = ref.ziel; nm = str(p_pr.wert(p_pr.feld(b,"name").wert))
    if "R35P_IBL_" in nm: continue
    ov = p_pr.feld(b, "overrides").wert.ziel
    m = p_pr.wert(p_pr.feld(p_pr.feld(ov,"WorldObject").wert.ziel, "transform").wert)
    rad = float(p_pr.wert(p_pr.feld(p_pr.feld(ov,"ImageBasedLight").wert.ziel, "radius").wert))
    orig_probes.append((idx, nm, np.array([float(m[12]), float(m[13]), float(m[14])]), rad))

for label, pt in [("OLD_RTT (-32.8,-62.4,130.0)", np.array([-32.83,-62.38,130.03])),
                  ("UNDER_PODIUM (305.7,-65.4,668.4)", np.array([305.66,-65.44,668.38])),
                  ("PODIUM (305.7,4.6,668.4)", np.array([305.66,4.56,668.38])),
                  ("GARAGE5 (-200.7,2.0,576.3)", np.array([-200.71,2.0,576.29]))]:
    dists = [(float(np.linalg.norm(pos - pt)), rad, idx, nm, pos.round(1).tolist()) for idx, nm, pos, rad in orig_probes]
    dists.sort()
    inside = [x for x in dists if x[0] <= x[1]]
    print(f"  {label}: inside_orig_probes={len(inside)}, nearest={dists[0]}")

# ALSO check if Official Singapore has a `podium_lights` or `rtt` light in ANY SG ERP or SG `singapore-lights.layer` / `singapore-objects_lights.layer`!
# Wait: check Singapore's `singapore-lightprobes.layer` nearest probe to SG `rtt_placement` [694.59, -75.93, 79.21]!
p_sgpr = pkg.lesen(ar_sg.find("eaid://environment_package/tracks/singapore/wep/singapore-lightprobes.layer").data())
sg_rtt = np.array([694.59, -75.93, 79.21])
sg_dists = []
for ref in p_sgpr.feld(p_sgpr.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel; nm = str(p_sgpr.wert(p_sgpr.feld(b,"name").wert))
    ov = p_sgpr.feld(b, "overrides").wert.ziel
    m = p_sgpr.wert(p_sgpr.feld(p_sgpr.feld(ov,"WorldObject").wert.ziel, "transform").wert)
    rad = float(p_sgpr.wert(p_sgpr.feld(p_sgpr.feld(ov,"ImageBasedLight").wert.ziel, "radius").wert))
    pos = np.array([float(m[12]), float(m[13]), float(m[14])])
    sg_dists.append((float(np.linalg.norm(pos - sg_rtt)), rad, nm, pos.round(1).tolist()))
sg_dists.sort()
print(f"  SG RTT [694.6,-75.9,79.2] nearest probes: {sg_dists[:3]}")

# Check SG `singapore-podium.layer` full matrices for `podium_placement`, `rtt_placement`, `tunnel_rtt_Driver_Default_Head`!
p_sgpod = pkg.lesen(ar_sg.find("eaid://environment_package/tracks/singapore/wep/singapore-podium.layer").data())
for inst in p_sgpod.instanzen():
    sn = inst.name.split("$")[-1]
    if sn in ("podium_placement", "tunnel_placement", "rtt_placement", "tunnel_rtt_Driver_Default_Head"):
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        print(f"  SG {sn:34s} pos={M[3,:3].round(2).tolist()} X={M[0,:3].round(3).tolist()} Y={M[1,:3].round(3).tolist()} Z={M[2,:3].round(3).tolist()}")

# Check if SG has ANY lights in singapore_common/singapore_f1 near SG RTT [694.6, -75.9, 79.2] (even within 120m!)
p_sgol = pkg.lesen(ar_sg.find("eaid://environment_package/tracks/singapore/wep/singapore-objects_lights.layer").data())
near_sg_rtt = []
for ref in p_sgol.feld(p_sgol.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel; nm = str(p_sgol.wert(p_sgol.feld(b,"name").wert))
    ov = p_sgol.feld(b, "overrides").wert.ziel
    m = p_sgol.wert(p_sgol.feld(p_sgol.feld(ov,"WorldObject").wert.ziel, "transform").wert)
    pos = np.array([float(m[12]), float(m[13]), float(m[14])])
    if abs(pos[1] - (-75.9)) < 35.0 or np.linalg.norm(pos - sg_rtt) < 100.0:
        near_sg_rtt.append((nm, pos.round(1).tolist(), round(float(np.linalg.norm(pos - sg_rtt)),1)))
print(f"  SG objects_lights near RTT (dist<100 or Y near -76): {len(near_sg_rtt)} sample={near_sg_rtt[:6]}")

# WAIT A SECOND! Check `shantou_n_dev` `common_front_end` / `shantou_n_dev_track.erp` / `shantou_n_dev-sky.layer` / `shantou_n_dev-postprocess.layer` / `shantou_n_dev-timeofday.layer`!
for ln in ["shantou_n_dev-sky.layer", "shantou_n_dev-timeofday.layer", "shantou_n_dev-postprocess.layer"]:
    rl = next((r for r in ar_st.resources if r.identifier.endswith(ln)), None)
    if rl:
        pl = pkg.lesen(rl.data())
        ins = pl.feld(pl.wurzel.ziel, "instances")
        print(f"  ST {ln}: {len(ins.wert.ziel.werte) if ins else 0} insts")
        if ins:
            for ref in ins.wert.ziel.werte[:6]:
                b = ref.ziel; nm = pl.wert(pl.feld(b,"name").wert); tp = pl.wert(pl.feld(b,"template").wert)
                ov = pl.feld(b, "overrides").wert.ziel
                ex = {pl.wert(f.name): {pl.wert(ff.name): pl.wert(ff.wert) for ff in f.wert.ziel.felder} for f in ov.felder if f.wert.typ == 0x80 and f.wert.ziel.kennung == b"!idi" and pl.wert(f.name) != "WorldObject"}
                print(f"    [{tp}] {nm}: {ex}")

print("\n=== 2) ITEM #2: MONZA FULL-RES GRASS TEXTURES & SHANTOU GRASS LAYERS ===")
for fn in ["core_grass_a_02_dh.tif", "core_grass_a_02_n.tif", "core_grass_a_02_s.tif",
           "core_grass_a_03_dh.tif", "core_grass_a_03_n.tif", "core_grass_a_03_s.tif",
           "core_grass_a_04_dh.tif", "core_grass_a_04_n.tif", "core_grass_a_04_s.tif",
           "mza_grs_wsm_a_d.tif", "mza_grs_wsm_a_n.tif", "mza_grs_wsm_a_s.tif"]:
    rm = next((r for r in ar_mz.resources if r.identifier.endswith(fn + ".image")), None)
    if rm:
        tm = gfx.Textur.aus_ressource(rm)
        ext_ok = (GAME_ROOT / "2025_asset_groups" / tm.extern_pfad).exists() if tm.extern_pfad else False
        ext_ok2 = (GAME_ROOT / tm.extern_pfad).exists() if tm.extern_pfad else False
        print(f"  MZ {fn:24s} {tm.breite}x{tm.hoehe} ext={tm.extern_pfad} exists_in_game={ext_ok or ext_ok2}")

# Also inspect Shantou `usr_s06_layer1..4_d.tif` meanRGB & sizes!
for li in range(1, 5):
    rs = ar_st.find(f"eaid://environment_package/tracks/shantou_n_dev/terrain/textures/usr_s06_layer{li}_d.tif.image")
    if rs:
        ts = gfx.Textur.aus_ressource(rs)
        arr = np.array(gt.textur_bild(ts), dtype=np.float32)
        print(f"  ST usr_s06_layer{li}_d.tif: {ts.breite}x{ts.hoehe} fmt={ts.format} ext={ts.extern_pfad is not None} meanRGB={arr[...,:3].mean(axis=(0,1)).round(0).tolist()}")

print("\n=== 3) ITEM #3: EXACT PIT WALL CHARACTER vs PIT PERCH OFFSET IN SINGAPORE ===")
p_sgac = pkg.lesen(ar_sgf1.find("eaid://environment_package/tracks/singapore/wep/singapore-animatedcharacters.layer").data())
sg_chars = []
for ref in p_sgac.feld(p_sgac.wurzel.ziel, "instances").wert.ziel.werte:
    b = ref.ziel; nm = str(p_sgac.wert(p_sgac.feld(b,"name").wert))
    ov = p_sgac.feld(b, "overrides").wert.ziel
    m = p_sgac.wert(p_sgac.feld(p_sgac.feld(ov,"WorldObject").wert.ziel, "transform").wert)
    M = np.array(m, dtype=np.float64).reshape(4, 4)
    pidx = 0
    for f in ov.felder:
        if p_sgac.wert(f.name) == "PitwallPlacement" and f.wert.typ == 0x80:
            pidx = int(p_sgac.wert(p_sgac.feld(f.wert.ziel, "pit index").wert))
    sg_chars.append((pidx, nm, M[3,:3], M[0,:3], M[2,:3]))
sg_chars.sort()
print(f"  SG PitWallCharacter ({len(sg_chars)}):")
for pidx, nm, pos, rx, rz in sg_chars[:4]:
    print(f"    idx={pidx:2d} {nm:38s} pos={pos.round(2).tolist()} X={rx.round(3).tolist()} Z={rz.round(3).tolist()}")

# Find pit_perch models in SG_F1 objects_garages_f1.layer!
p_sgg = pkg.lesen(ar_sgf1.find("eaid://environment_package/tracks/singapore/wep/singapore-objects_garages_f1.layer").data())
for inst in p_sgg.instanzen():
    if "perch" in (inst.modell or "").lower() or "perch" in inst.name.lower():
        M = np.array(inst.matrix, dtype=np.float64).reshape(4, 4)
        # Find nearest sg_char
        near = min(sg_chars, key=lambda c: float(np.linalg.norm(c[2] - M[3,:3])))
        diff = near[2] - M[3,:3]
        print(f"  SG PERCH {inst.name:38s} pos={M[3,:3].round(2).tolist()} Z={M[2,:3].round(3).tolist()} -> char_offset={diff.round(2).tolist()}")
        break

ar_st.close(); ar_sg.close(); ar_sgf1.close(); ar_mz.close()
