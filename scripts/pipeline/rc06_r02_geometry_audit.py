"""Geometry & asset audit for RC06-r02:
- Road clear widths along Start/Finish + straightaways
- Exact Start/Finish grid positions (grid_01..04)
- Boai Footbridge exact lower deck Y height directly over road
- S03 Podium footprint & clearance
- SCON concrete barrier wall top-edge height & total perimeter
- Native EA gantry/startlight/fence material & texture check
"""
from __future__ import annotations
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
DISK_F1 = Path(r"D:\SteamLibrary\steamapps\common\F1 25")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

def read_mesh_positions(ar, mesh_id: str) -> np.ndarray | None:
    mr = ar.find(mesh_id)
    if mr is None:
        return None
    # Use gfx.GfxMesh / modell_import or inspect mesh class
    for cname in ("GfxMesh", "Mesh", "Netz"):
        cls = getattr(gfx, cname, None)
        if cls is not None:
            m = cls.aus_bytes(mr.data())
            return m
    return None

with erp.open_erp(str(SHANTOU_ERP)) as ar:
    print("gfx classes:", [a for a in dir(gfx) if a[0].isupper()])
    # 1. TRN~ SCON walls & road surface
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)

    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_tris = tris[scon_mask]
    scon_v = verts[np.unique(scon_tris.ravel())]
    scon_top = scon_v[scon_v[:, 1] > 0.7]
    print(f"SCON vertical walls: {len(scon_tris)} tris, {len(scon_v)} verts, top_verts(>0.7m)={len(scon_top)}, top_Y median={np.median(scon_top[:,1]):.3f}m, p10={np.percentile(scon_top[:,1],10):.3f}m, p90={np.percentile(scon_top[:,1],90):.3f}m")

    # 2. Maintrack spline + Grid positions + Road widths
    st = SL.lade(ar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    seg = np.diff(pts, axis=0)
    ds = np.linalg.norm(seg[:, [0, 2]], axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    hdg = np.arctan2(seg[:, 2], seg[:, 0])

    # Check grid slots!
    print("\nGrid / Start / Pit plaetze:")
    grid_pts = []
    for pl in (st.plaetze.values() if isinstance(st.plaetze, dict) else st.plaetze):
        nm = getattr(pl, "name", str(pl))
        if "grid" in nm.lower() or "start" in nm.lower() or "pole" in nm.lower():
            pos = getattr(pl, "position", getattr(pl, "pos", None))
            grid_pts.append((nm, pos))
    for nm, pos in sorted(grid_pts)[:8]:
        print(f"  {nm}: {pos}")

    print("\nRoad clear width (SCON L / R) & wall top Y at Start/Finish + key straights:")
    for target_s in [0, 25, 99, 180, 480, 600, 1200, 1500, 2250, 2900, 3600, 3900, 5100, 5260, 5676, 5850, 6050, 6220]:
        idx = min(len(seg) - 1, int(np.searchsorted(s_cum, target_s)))
        p0 = pts[idx]
        fwd = np.array([seg[idx, 0], 0.0, seg[idx, 2]])
        fwd /= (np.linalg.norm(fwd) + 1e-9)
        right = np.array([-fwd[2], 0.0, fwd[0]])
        rel = scon_top - p0
        along = rel[:, 0] * fwd[0] + rel[:, 2] * fwd[2]
        lat = rel[:, 0] * right[0] + rel[:, 2] * right[2]
        m_n = np.abs(along) < 8.0
        lat_n = lat[m_n]
        y_n = scon_top[m_n, 1]
        pos_m = lat_n > 2.5
        neg_m = lat_n < -2.5
        r_d = float(lat_n[pos_m].min()) if pos_m.any() else -1
        l_d = float((-lat_n[neg_m]).min()) if neg_m.any() else -1
        # wall center offset & bend
        i0 = max(0, int(np.searchsorted(s_cum, max(0, target_s - 35))))
        i1 = min(len(hdg) - 1, int(np.searchsorted(s_cum, min(s_cum[-1] - 1, target_s + 35))))
        dh = abs(math.degrees(math.atan2(math.sin(hdg[i1] - hdg[i0]), math.cos(hdg[i1] - hdg[i0]))))
        mid_off = 0.5 * (r_d - l_d) if (r_d > 0 and l_d > 0) else 0.0
        print(f"  s={target_s:4d}m | pt={np.round(p0,1).tolist()} | fwd={np.round(fwd[[0,2]],3).tolist()} | L={l_d:5.1f}m R={r_d:5.1f}m span={l_d+r_d:5.1f}m off={mid_off:+5.2f}m | bend70={dh:4.1f}deg | wallY={float(np.median(y_n)) if len(y_n) else 0:.2f}")

    # 3. Inspect Boai Footbridge exact vertex Y over road (using raw VB decode or GfxNetz)
    # Check what materials & textures por_dressing_gantry_a/b/c and core_barr_fence_standard_b use!
    print("\n=== NATIVE SHANTOU GANTRY & FENCE TEXTURES ===")
    for sub in ["por_dressing_gantry", "core_barr_fence_standard_b", "por_barr_fence_a", "core_lights_start"]:
        mats = [r.identifier for r in ar.resources if r.resource_type == "GfxMaterialRes" and sub.split("_")[0] in r.identifier.lower()]
        # Find exact matbinds for sub
        mbs = [r for r in ar.resources if r.resource_type == "GfxMatBindRes" and sub in r.identifier.lower()]
        print(f"\n  [{sub}] MatBinds ({len(mbs)}):")
        for mb_r in mbs[:5]:
            mb = gfx.GfxMaterialBindung.aus_bytes(mb_r.data())
            # print all string URIs in mb
            import re
            uris = re.findall(rb"eaid://[^\x00]+", mb_r.data())
            print(f"    {mb_r.identifier.split('/')[-1]}:")
            for u in uris[:12]:
                us = u.decode("ascii", "ignore")
                print(f"      -> {us.split('/')[-1]}")
                mr = ar.find(us)
                if mr:
                    t_uris = re.findall(rb"eaid://[^\x00]+\.tif", mr.data())
                    if t_uris:
                        print(f"         tex: {[t.decode('ascii','ignore').split('/')[-1] for t in t_uris[:4]]}")

# 4. Also check Baku bak_gantry_a, Las Vegas core_sponsor_startgantry_a, Jeddah jed_dressing_start_gantry_a, Miami mia_dressing_gantry_a!
print("\n=== OFFICIAL F1 25 START & SPONSOR GANTRY TEXTURES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname, kw in [
    ("las_vegas", "core_sponsor_startgantry_a"),
    ("jeddah", "jed_dressing_start_gantry_a"),
    ("baku", "bak_gantry_a"),
    ("miami", "mia_dressing_gantry_a"),
    ("singapore", "sin_gantry_sponsor_i"),
]:
    erp_p = env_root / tname / "wep" / f"{tname}_common.erp"
    with erp.open_erp(str(erp_p)) as tar:
        mbs = [r for r in tar.resources if r.resource_type == "GfxMatBindRes" and kw in r.identifier.lower()]
        print(f"\n  [{tname}/{kw}] MatBinds ({len(mbs)}):")
        for mb_r in mbs[:4]:
            import re
            uris = re.findall(rb"eaid://[^\x00]+", mb_r.data())
            print(f"    {mb_r.identifier.split('/')[-1]}:")
            for u in uris[:10]:
                us = u.decode("ascii", "ignore")
                print(f"      -> {us.split('/')[-1]}")
                mr = tar.find(us)
                if mr:
                    t_uris = re.findall(rb"eaid://[^\x00]+\.tif", mr.data())
                    if t_uris:
                        print(f"         tex: {[t.decode('ascii','ignore').split('/')[-1] for t in t_uris[:4]]}")
