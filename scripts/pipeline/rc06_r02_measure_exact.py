"""Measure exact millimeter geometry for RC06-r02 engineering:
1. Boai Footbridge underside girder Y & Z width
2. S03 Podium geometry & Pit Complex clearance
3. Start/Finish (s=0) exact track + pit-wall cross-section
4. Official F1 25 sponsor textures inside shantou_n_dev.erp & baku_f1.erp
5. Native EA fence mesh (core_barr_fence_standard_b) & gantry (por_dressing_gantry_a/c, bak_gantry_a, core_sponsor_startgantry_a) exact clearances!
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

from ego import erp, grafik as gfx, streckenlogik as SL, trn as TRN

SHANTOU_ERP = ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_stage3_lod1_perf.erp"

def read_vb0_pos(ar, vb_id: str) -> np.ndarray | None:
    r = ar.find(vb_id)
    if r is None:
        return None
    pb = gfx.GfxPuffer.aus_ressource(r)
    stride = len(pb.daten) // pb.anzahl
    arr = np.frombuffer(pb.daten, dtype=np.uint8).reshape(pb.anzahl, stride)
    if stride == 6 or stride == 8:
        # float16 positions!
        return arr[:, :6].copy().view(np.float16).reshape(pb.anzahl, 3).astype(np.float32)
    return arr[:, :12].copy().view(np.float32).reshape(pb.anzahl, 3)

with erp.open_erp(str(SHANTOU_ERP)) as sar:
    # 1. Boai Footbridge exact girder underside
    pos = read_vb0_pos(sar, "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_swatow_boai_haibin_footbridge_r27.idf?lod=all&vb=0")
    print(f"=== 1. BOAI FOOTBRIDGE (pos=[380.69, 0.0, 657.94]) ===")
    print(f"  ALL verts N={len(pos)}: X=[{pos[:,0].min():.2f},{pos[:,0].max():.2f}], Y=[{pos[:,1].min():.2f},{pos[:,1].max():.2f}], Z=[{pos[:,2].min():.2f},{pos[:,2].max():.2f}]")
    mid = pos[(np.abs(pos[:, 0]) < 10.0) & (pos[:, 1] > 2.5)]
    print(f"  OVER-ROAD (|X|<10m, Y>2.5m): minY={mid[:,1].min():.3f}m, maxY={mid[:,1].max():.3f}m")
    for ylo, yhi in [(4.0, 5.5), (5.5, 6.5), (6.5, 7.5), (7.5, 11.5)]:
        sl = mid[(mid[:, 1] >= ylo) & (mid[:, 1] < yhi)]
        if len(sl):
            print(f"    Y in [{ylo:.1f},{yhi:.1f}]: N={len(sl):4d}, X=[{sl[:,0].min():.2f},{sl[:,0].max():.2f}], Y=[{sl[:,1].min():.3f},{sl[:,1].max():.3f}], Z=[{sl[:,2].min():.2f},{sl[:,2].max():.2f}]")

    # 2. S03 Chaoshan Podium exact geometry
    pos_p = read_vb0_pos(sar, "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_s03_chaoshan_podium.idf?lod=all&vb=0")
    print(f"\n=== 2. S03 PODIUM (pos=[-312.39, 4.56, 550.93]) ===")
    print(f"  ALL verts N={len(pos_p)}: X=[{pos_p[:,0].min():.2f},{pos_p[:,0].max():.2f}], Y=[{pos_p[:,1].min():.2f},{pos_p[:,1].max():.2f}], Z=[{pos_p[:,2].min():.2f},{pos_p[:,2].max():.2f}]")
    for ylo, yhi in [(-5.0, -0.3), (-0.3, 0.3), (0.3, 3.0), (3.0, 5.0)]:
        sl = pos_p[(pos_p[:, 1] >= ylo) & (pos_p[:, 1] < yhi)]
        if len(sl):
            print(f"    local Y in [{ylo:+.1f},{yhi:+.1f}] (world Y [{4.56+ylo:.2f},{4.56+yhi:.2f}]): N={len(sl):4d}, X=[{sl[:,0].min():.2f},{sl[:,0].max():.2f}], Z=[{sl[:,2].min():.2f},{sl[:,2].max():.2f}]")

    # 3. Native Shantou Gantries & Fence exact clearances
    print("\n=== 3. NATIVE SHANTOU GANTRIES & FENCE CLEARANCES ===")
    for label, vb_id in [
        ("por_gantry_a", "eaid://environment_package/tracks/shantou_n_dev/stage7/0b2120823aa8879622fe73db49486a36/por_dressing_gantry_a.idf?lod=all&vb=0"),
        ("por_gantry_b", "eaid://environment_package/tracks/shantou_n_dev/stage7/e1e9f8c4ffd18d198cf7378b53488328/por_dressing_gantry_b.idf?lod=all&vb=0"),
        ("por_gantry_c", "eaid://environment_package/tracks/shantou_n_dev/stage7/64337c752cbafd2fb308ca0968dc9f0a/por_dressing_gantry_c.idf?lod=all&vb=0"),
        ("core_lights_start", "eaid://environment_package/tracks/shantou_n_dev/stage6/1e1ba5440d22aa7b583c81464c7a098a/core_lights_start_a_left_01.idf?lod=all&vb=0"),
        ("core_barr_fence_b", "eaid://environment_package/tracks/shantou_n_dev/stage8/1818435a12925f6b8695cecaa392e42d/core_barr_fence_standard_b.idf?lod=all&vb=0"),
    ]:
        p = read_vb0_pos(sar, vb_id)
        if p is not None:
            mid_p = p[(np.abs(p[:, 0]) < 5.0) & (p[:, 1] > 1.5)]
            clr = float(mid_p[:, 1].min()) if len(mid_p) else -1.0
            print(f"  {label:20s}: X=[{p[:,0].min():.2f},{p[:,0].max():.2f}] Y=[{p[:,1].min():.2f},{p[:,1].max():.2f}] Z=[{p[:,2].min():.2f},{p[:,2].max():.2f}] | center_clearY={clr:.2f}m")

    # 4. Exact Start/Finish (s=0) cross-section (every SCON & road edge!)
    print("\n=== 4. START/FINISH (s=0) & GRID CROSS-SECTION ===")
    trn_r = next(r for r in sar.resources if r.resource_type == "TRN~")
    jf = TRN.JpakFile.from_bytes(trn_r.data())
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(jf.geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_top = verts[np.unique(tris[scon_mask].ravel())]
    scon_top = scon_top[scon_top[:, 1] > 0.7]

    st = SL.lade(sar, "shantou_n_dev")
    mt = st.splines["maintrack"]
    pts = np.array([[p[0], p[1], p[2]] for p in mt.punkte], dtype=float)
    p0 = pts[0]
    fwd = np.array([pts[1, 0] - pts[0, 0], 0.0, pts[1, 2] - pts[0, 2]])
    fwd /= np.linalg.norm(fwd)
    right = np.array([-fwd[2], 0.0, fwd[0]])  # Note: +Z is north/inland, -Z is south/bay
    # Check grid slots lateral offsets relative to p0
    for pl in st.plaetze:
        if "GridSlot" in pl["name"] and pl["nummer"] in (1, 2, 3, 4):
            gp = np.array(pl["position"]) - p0
            print(f"  {pl['name']}: along={np.dot(gp, fwd):+.2f}m, lat(+north)={np.dot(gp, right):+.2f}m")
    rel = scon_top - p0
    along = rel[:, 0] * fwd[0] + rel[:, 2] * fwd[2]
    lat = rel[:, 0] * right[0] + rel[:, 2] * right[2]
    # Bin lateral wall locations near s=0 (|along| < 8m)
    near_lat = np.sort(lat[np.abs(along) < 8.0])
    # Find distinct clusters of walls
    clusters = []
    for x in near_lat:
        if not clusters or x - clusters[-1][-1] > 1.0:
            clusters.append([x])
        else:
            clusters[-1].append(x)
    print(f"  Walls at s=0 (lat +north/-south): {[(round(min(c),2), round(max(c),2), len(c)) for c in clusters]}")

    # 5. Check Shantou's own barrier sponsor textures (EA SPORTS F1 25, PIRELLI, ARAMCO, QATAR, DHL, MSC!)
    print("\n=== 5. EXISTING SPONSOR TEXTURES IN SHANTOU ===")
    for r in sorted(sar.resources, key=lambda x: x.identifier):
        if r.resource_type == "GfxSRVResource" and ("spon" in r.identifier.lower() or "barrier" in r.identifier.lower() or "board" in r.identifier.lower()):
            if r.identifier.lower().endswith(("_d.tif", "_da.tif")):
                print(" ", r.identifier)

# 6. Check baku_common bak_gantry_a & las_vegas core_sponsor_startgantry_a & miami mia_dressing_gantry_a clearances!
print("\n=== 6. OFFICIAL F1 25 START/SPONSOR GANTRY CLEARANCES ===")
env_root = DISK_F1 / "2025_asset_groups/environment_package/tracks"
for tname, vb_sub in [
    ("las_vegas", "core_sponsor_startgantry_a.idf?lod=all&vb=0"),
    ("jeddah", "jed_dressing_start_gantry_a.idf?lod=all&vb=0"),
    ("baku", "bak_gantry_a.idf?lod=all&vb=0"),
    ("miami", "mia_dressing_gantry_a.idf?lod=all&vb=0"),
    ("singapore", "sin_gantry_sponsor_i.idf?lod=all&vb=0"),
]:
    with erp.open_erp(str(env_root / tname / "wep" / f"{tname}_common.erp")) as tar:
        vr = next((r for r in tar.resources if r.identifier.endswith(vb_sub)), None)
        if vr:
            p = read_vb0_pos(tar, vr.identifier)
            # Determine span axis (larger of X or Z)
            sx, sz = p[:,0].max()-p[:,0].min(), p[:,2].max()-p[:,2].min()
            ax = 0 if sx >= sz else 2
            mid_p = p[(np.abs(p[:, ax]) < 4.0) & (p[:, 1] > 1.5)]
            clr = float(mid_p[:, 1].min()) if len(mid_p) else -1.0
            print(f"  {tname:10s} {vb_sub.split('.')[0]:28s}: spanAxis={'X' if ax==0 else 'Z'} X=[{p[:,0].min():.2f},{p[:,0].max():.2f}] Y=[{p[:,1].min():.2f},{p[:,1].max():.2f}] Z=[{p[:,2].min():.2f},{p[:,2].max():.2f}] | clearY={clr:.2f}m")
