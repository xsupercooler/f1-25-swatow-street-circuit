"""Check #210 LightMapLocRes entry (by FNV1a hash or layer inspect), slot 07 radial clearance vs balustrade
geometry (slots 02/03/06/13/20), and inspect what #210 slot 14/19 look like."""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, licht, pkg

R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"
ar = erp.open_erp(R34J_ERP)
by = {r.identifier: r for r in ar.resources}

# 1) Check LightMapLocRes for #210 vs #132 using pkg.fnv1a / UUID!
r_loc = next(r for r in ar.resources if r.resource_type == "LightMapLocRes")
locs = licht.Lichtkarte.aus_bytes(r_loc.data())
print("Total LightMapLocRes entries:", len(locs.eintraege))
lp = pkg.lesen(by["eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"].data())
loc_by_uid = {e.uniqueid: e for e in locs.eintraege if hasattr(e, "uniqueid")}
print("Sample LightMapLocRes entry:", locs.eintraege[0])
uid_attr = next((a for a in ("uniqueid", "id", "kennung", "hash", "uid") if hasattr(locs.eintraege[0], a)), None)
print("Entry attrs:", [a for a in dir(locs.eintraege[0]) if not a.startswith("_")])
by_id_loc = {getattr(e, uid_attr): e for e in locs.eintraege} if uid_attr else {}
for inst in lp.instanzen():
    if inst.modell and any(k in inst.modell for k in ("usr_smallpark_pavilion", "usr_rc03_b210_582929201", "usr_rc23_smallpark_signboards")):
        uid = getattr(inst, "uniqueid", None)
        print(f"  {inst.name}: uid={uid} -> loc={by_id_loc.get(uid)}")

# 2) Check radial clearance of #210 slot 07 (Y=14.10..14.96) vs all other slots of #210 at Y in [13.9..15.2]!
idf = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf"
mod = gfx.GfxModell.aus_bytes(by[idf + "?model"].data())
m = gfx.GfxMesh.aus_bytes(by[mod.mesh_kennungen[0]].data())
pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[m.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3) + np.array([0.517, 0, 0.577], np.float32)
ib = gfx.GfxPuffer.aus_ressource(by[m.ib_kennungen[0]]).indizes()

# Compute center of B210 curved front arc (approx X=-464.5, Z=-106.5)
cx, cz = -464.5, -106.5
print("\n=== #210 RADIAL DISTANCES AT Y in [14.0..15.1] ON NORTH FRONT (Z < -110.5) ===")
for z in m.zeichnungen:
    tn = m.teilnetze[z.teilnetz]
    sl = m.materialnamen[tn.material]
    ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    p = pos[ids].reshape(-1, 3)
    sel = (p[:, 1] >= 14.0) & (p[:, 1] <= 15.1) & (p[:, 2] < -110.5)
    if sel.any():
        sp = p[sel]
        rad = np.hypot(sp[:, 0] - cx, sp[:, 2] - cz)
        print(f"  slot={sl:2s}: verts={int(sel.sum()):5d} r_min={rad.min():.3f} r_med={np.median(rad):.3f} r_max={rad.max():.3f} z_min={sp[:,2].min():.3f}")

# 3) Also check what usr_rc23_smallpark_signboards.idf slot 02 comp 0..10 look like in detail (are any of them top spotlight hoods?)
idf_s = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf"
ms = gfx.GfxMesh.aus_bytes(by[gfx.GfxModell.aus_bytes(by[idf_s + "?model"].data()).mesh_kennungen[0]].data())
ps = np.frombuffer(gfx.GfxPuffer.aus_ressource(by[ms.vb_kennungen[0]]).daten, "<f4").reshape(-1, 3)
ibs = gfx.GfxPuffer.aus_ressource(by[ms.ib_kennungen[0]]).indizes()
print("\n=== usr_rc23_smallpark_signboards.idf ALL TRIS WITH Y > 12.0 NEAR B210 (X in [-472..-457], Z in [-115..-105]) ===")
for di, z in enumerate(ms.zeichnungen):
    tn = ms.teilnetze[z.teilnetz]
    sl = ms.materialnamen[tn.material]
    ids = (ibs[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
    tp = ps[ids]
    tc = tp.mean(1)
    h = (tc[:, 0] >= -472) & (tc[:, 0] <= -457) & (tc[:, 2] >= -115) & (tc[:, 2] <= -105) & (tc[:, 1] >= 12.0)
    print(f"  slot={sl}: {int(h.sum())} tris with Y>=12.0 | Y range={tp[h,:,1].min():.2f}..{tp[h,:,1].max():.2f} | Z range={tp[h,:,2].min():.2f}..{tp[h,:,2].max():.2f}")
    # Also check Y < 12.0 near B210 (these are the preserved vertical corner signs!)
    h_lo = (tc[:, 0] >= -472) & (tc[:, 0] <= -457) & (tc[:, 2] >= -115) & (tc[:, 2] <= -105) & (tc[:, 1] < 12.0)
    print(f"  slot={sl}: {int(h_lo.sum())} tris with Y<12.0 (PRESERVED photo signs!) | Y range={tp[h_lo,:,1].min():.2f}..{tp[h_lo,:,1].max():.2f}")
