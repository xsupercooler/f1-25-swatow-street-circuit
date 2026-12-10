"""r35u (from r35t-nb): no atmospheric beams at all (portrait-safe, as r35s), fog restored to r35m (exact r35s state),
keeps tower de-glow + 90 aviation beacons + crew lights; tones down the podium / parc-ferme climb-out / podium-tunnel
key lights that went over-exposed once the beams' volumetric glow no longer pulled the auto-exposure down.
RTT portrait studio lights untouched."""
import gc, json, struct, subprocess, sys, zipfile
from pathlib import Path
sys.dont_write_bytecode = True
MAINT = Path(r"D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207")
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [str(MAINT), str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, pkg
import rc06_r35r_3fixes_on_r35q as R
import rc06_r35t_beamlayer_towers_beacons as Tt

CAND = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
SRC_DIR = CAND / "rc06-r35t-nb-beamlayer-towers-beacons-on-r35s-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r35t-nb-beamlayer-towers-beacons-on-r35s-20261209.zip"
M_ERP = CAND / "rc06-r35m-final7-closeout-on-r35k2-20261209" / "shantou_n_dev.erp"
VER = "0.6.0-rc06-r35u-nobeams-cutscene-exposure-on-r35t-nb-20261209"
OUT = CAND / "rc06-r35u-nobeams-cutscene-exposure-on-r35t-nb-20261209"
OUT_ERP = OUT / "shantou_n_dev.erp"; OUT_ZIP = OUT / f"shantou_n_dev_city_{VER}.zip"; COLD = OUT / "r35u-full-cold-verify.json"
SCALE = {"Lights$Spot_R35P_ParcFerme_": 0.55, "Lights$Spot_R35P_Podium_": 0.55, "Lights$Spot_R35P_Tunnel_": 0.50,
         "Lights$Spot_R35S_CutscenePlacement": 0.50}

OUT.mkdir(parents=True, exist_ok=True)
for f in (OUT_ERP, OUT_ZIP):
    if f.exists(): f.unlink()
ar = erp.ErpFile.open(SRC_ERP)
rep = {"scaled": {}}
try:
    am = erp.ErpFile.open(M_ERP)
    s, d = am.find(Tt.FOG_URI), ar.find(Tt.FOG_URI)
    for i in range(len(s.fragments)): d.set_fragment_data(i, bytes(s.fragments[i].read()))
    d.update_hash(); am.close()
    r = ar.find(Tt.LGT_URI); p = pkg.lesen(r.data())
    for ref in p.feld(p.wurzel.ziel, "instances").wert.ziel.werte:
        nm = str(p.wert(p.feld(ref.ziel, "name").wert))
        k = next((k for k in SCALE if nm.startswith(k)), None)
        if not k: continue
        sl = p.feld(p.feld(ref.ziel, "overrides").wert.ziel, "SpotLight").wert.ziel
        f = p.feld(sl, "intensity"); v = float(p.wert(f.wert)); nv = v * SCALE[k]
        f.wert = p.neuer_wert(f.wert, struct.pack("<f", nv)); rep["scaled"][nm] = [v, nv]
    assert len(rep["scaled"]) == 13, rep
    b = pkg.schreiben(p); pkg.lesen(b).pruefen(); r.set_fragment_data(0, b); r.update_hash()
    ar.write(OUT_ERP)
finally:
    ar.close()
gc.collect()
with zipfile.ZipFile(SRC_ZIP) as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zout:
    for info in zin.infolist():
        if info.filename.endswith("shantou_n_dev.erp"): zout.write(OUT_ERP, arcname=info.filename, compress_type=zipfile.ZIP_STORED)
        elif info.filename in ("swofty.json", "track/manifest.json"):
            o = json.loads(zin.read(info.filename).decode("utf-8")); o["version"] = VER
            zout.writestr(info.filename, json.dumps(o, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        else: zout.writestr(info, zin.read(info.filename))
pr = subprocess.run([sys.executable, "-c", R.COLD_VERIFY_R35R, str(SRC_ERP), str(SRC_ZIP), str(OUT_ERP), str(OUT_ZIP), VER, str(COLD)], capture_output=True, text=True)
if pr.returncode: print(pr.stdout[-2000:], pr.stderr[-3000:]); raise SystemExit(1)
ar = erp.ErpFile.open(OUT_ERP)
try:
    assert ar.find(Tt.OBJL_URI) is None
    assert ar.find(Tt.FOG_URI).data() == erp.ErpFile.open(M_ERP).find(Tt.FOG_URI).data()
    assert not any("AtmBeam" in i.name for i in pkg.lesen(ar.find(Tt.LGT_URI).data()).instanzen())
finally:
    ar.close()
j = json.loads(COLD.read_text(encoding="utf-8")); j["r35u"] = rep; COLD.write_text(json.dumps(j, indent=2), encoding="utf-8")
print(json.dumps(rep, indent=1)); print("PASS", j["erp_sha256"])
