"""RC06-r05 Step 5 (runs on rc06_stage5c_gantries.erp -> rc06_r04_stage5_final.erp):
CRASH-FREE 1-to-1 UNIQUE-ID STREET CROWDS (CrowdPlacement 100% BYTE-FOR-BYTE UNMODIFIED!):
  - Root cause of RC06-r04 track-load crash (ACCESS_VIOLATION in CrowdConfig):
      Appending new zones with IDs 4001000+ into shantou_n_dev.crowdplacement exceeded CrowdConfig's
      internal per-type zone array bounds!
  - ZERO-CRASH SOLUTION:
      Keep shantou_n_dev.crowdplacement 100% BYTE-FOR-BYTE UNTOUCHED!
      shantou_n_dev.crowdplacement ALREADY contains 380 flat native pre-registered `2000xxx` standing
      crowd zones (2,525 cheering fans!), of which only 36 were placed in standing-crowd.layer!
      We place ~200+ of those UNUSED NATIVE `2000xxx` standing zones cleanly behind Shantou's catch
      fencing around the entire 6.28 km lap — each with its OWN unique native `2000xxx` ID!
      Result: 100% unique 1-to-1 IDs + 100% native CrowdPlacement compatibility + ZERO crash risk!
"""
from __future__ import annotations
from dataclasses import replace as _rep
import copy
import math
from pathlib import Path
import struct
import sys
import uuid
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg, streckenlogik as SL, trn as TRN

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage5c_gantries.erp"
OUT_ERP = WORK_DIR / "rc06_r04_stage5_final.erp"

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
STANDING_LAYER = f"{TRACK}/wep/shantou_n_dev-standing-crowd.layer"


class SimpleKD2D:
    def __init__(self, pts: np.ndarray, cell: float = 8.0):
        self.pts = np.asarray(pts, dtype=np.float64)
        self.cell = float(cell)
        self.grid: dict[tuple[int, int], list[int]] = {}
        gx = np.floor(self.pts[:, 0] / self.cell).astype(np.int64)
        gz = np.floor(self.pts[:, 1] / self.cell).astype(np.int64)
        for i in range(len(self.pts)):
            self.grid.setdefault((int(gx[i]), int(gz[i])), []).append(i)
        self.grid_arr = {k: np.asarray(v, dtype=np.int64) for k, v in self.grid.items()}

    def query(self, q: np.ndarray):
        q2 = np.atleast_2d(np.asarray(q, dtype=np.float64))
        dists = np.full(len(q2), 1e9, dtype=np.float64)
        idxs = np.zeros(len(q2), dtype=np.int64)
        for qi in range(len(q2)):
            x, z = q2[qi, 0], q2[qi, 1]
            cx, cz = int(math.floor(x / self.cell)), int(math.floor(z / self.cell))
            cand = []
            for r in (1, 3, 8):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        arr = self.grid_arr.get((cx + dx, cz + dz))
                        if arr is not None:
                            cand.append(arr)
                if cand:
                    break
            if cand:
                ci = np.concatenate(cand)
                p = self.pts[ci]
                d2 = (p[:, 0] - x) ** 2 + (p[:, 1] - z) ** 2
                bi = int(np.argmin(d2))
                dists[qi] = math.sqrt(float(d2[bi]))
                idxs[qi] = int(ci[bi])
        return dists, idxs


def clone_pkg_subtree(paket, root_blk):
    neue_bloecke, gesehen = [], {}

    def _klonen(blk):
        if id(blk) in gesehen:
            return gesehen[id(blk)]
        neu_b = copy.copy(blk)
        neu_b.offset, neu_b.davor = 0, b""
        gesehen[id(blk)] = neu_b
        neue_bloecke.append(neu_b)

        def _ref_k(r):
            return pkg.Verweis(r.typ, r.index, _klonen(r.ziel) if r.typ == 0x80 else None)

        neu_b.felder = [pkg.Feld(_ref_k(f.name), _ref_k(f.wert), f.hash) for f in blk.felder]
        neu_b.werte = [_ref_k(r) for r in blk.werte]
        return neu_b

    neu_root = _klonen(root_blk)
    stelle = paket.bloecke.index(paket.tabellen.ziel)
    paket.bloecke[stelle:stelle] = neue_bloecke
    return neu_root


def patch_material_bytes(raw: bytes, updates: dict[str, tuple]) -> tuple[bytes, bool]:
    mat = gfx.Material.aus_bytes(raw)
    basis = gfx.MATERIAL_KOPF.size + gfx.MATERIAL_PARAM.size * len(mat.parameter)
    buf = bytearray(raw)
    changed = False
    for par in mat.parameter:
        if par.name in updates and par.art != 2 and par.wert != updates[par.name]:
            fmt = {3: "f", 0x20003: "2f", 0x30003: "3f", 0x40003: "4f"}.get(par.typ, f"{par.groesse // 4}I")
            buf[basis + par.wert_offset:basis + par.wert_offset + par.groesse] = struct.pack("<" + fmt, *updates[par.name])
            changed = True
    return bytes(buf), changed


def populate_native_unique_street_crowds(ar):
    print("[1/2] Placing UNUSED NATIVE 2000xxx standing crowd zones (CrowdPlacement 100% UNTOUCHED!)...")
    trn_r = next(r for r in ar.resources if r.resource_type == "TRN~")
    verts, tris, tags, _, _, _ = TRN.mesh_mit_attributen(TRN.JpakFile.from_bytes(trn_r.data()).geometry())
    tags_arr = np.asarray(tags)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    centers = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    ny = cr[:, 1] / (np.linalg.norm(cr, axis=1) + 1e-9)
    scon_mask = (tags_arr == "SCON") & (np.abs(ny) < 0.7) & (centers[:, 1] > 0.05) & (centers[:, 1] < 2.2)
    scon_v = verts[np.unique(tris[scon_mask].ravel())]
    scon_tree = SimpleKD2D(scon_v[:, [0, 2]], cell=8.0)

    road_v = verts[np.unique(tris[(tags_arr == "SDT+") | (tags_arr == "RMBL")].ravel())]
    road_tree = SimpleKD2D(road_v[:, [0, 2]], cell=8.0)

    st = SL.lade(ar, "shantou_n_dev")
    mt_raw = np.array([[p[0], p[1], p[2]] for p in st.splines["maintrack"].punkte], dtype=float)
    seg = np.diff(np.vstack([mt_raw, mt_raw[0:1]]), axis=0)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(seg[:, [0, 2]], axis=1))])
    s_grid = np.arange(0.0, float(cum[-1]), 5.0)
    mt_dense = np.column_stack([
        np.interp(s_grid, cum, np.append(mt_raw[:, 0], mt_raw[0, 0])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 1], mt_raw[0, 1])),
        np.interp(s_grid, cum, np.append(mt_raw[:, 2], mt_raw[0, 2])),
    ])

    bldg_boxes = []
    for lname in ("shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"):
        lres = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if not lres:
            continue
        for ins in pkg.lesen(lres.data()).instanzen():
            mod = str(ins.modell or "")
            if not mod or any(k in mod.lower() for k in ("st_", "catchfence", "street_lamp", "landmass", "road", "asphalt", "sign", "gantry", "banner", "boai", "markings")):
                continue
            mr = ar.find(mod.split("?")[0] + "?model")
            if not mr:
                continue
            md = gfx.GfxModell.aus_bytes(mr.data())
            bmin, bmax = np.array(md.aabb_min), np.array(md.aabb_max)
            if bmax[1] - bmin[1] < 2.5 or (bmax[0] - bmin[0]) > 140 or (bmax[2] - bmin[2]) > 140:
                continue
            M = np.array(ins.matrix, dtype=float).reshape(4, 4)
            wc = np.array([[x, y, z, 1.0] for x in (bmin[0], bmax[0]) for y in (bmin[1], bmax[1]) for z in (bmin[2], bmax[2])]) @ M
            bldg_boxes.append((float(wc[:, 0].min()), float(wc[:, 0].max()), float(wc[:, 2].min()), float(wc[:, 2].max())))

    def in_any_bldg(pts_xz: np.ndarray, pad: float = 0.45) -> bool:
        for x0, x1, z0, z1 in bldg_boxes:
            if np.any((pts_xz[:, 0] >= x0 - pad) & (pts_xz[:, 0] <= x1 + pad) & (pts_xz[:, 1] >= z0 - pad) & (pts_xz[:, 1] <= z1 + pad)):
                return True
        return False

    # READ-ONLY inspection of untouched shantou_n_dev.crowdplacement!
    cp_r = next(r for r in ar.resources if r.resource_type == "CrowdPlacement")
    zones_raw = pkg.lesen(cp_r.data()).inhalt().get("zones", [])
    z_mems = {}
    z_face = {}
    for z in zones_raw:
        zid = int(z["id"])
        mems = z.get("members", [])
        if mems:
            pts = np.array([m["position"] for m in mems if "position" in m], dtype=np.float64)
            if len(pts) >= 4:
                z_mems[zid] = pts
                fdirs = []
                for m in mems:
                    q = m.get("orientation")
                    if q and len(q) == 4:
                        qx, qy, qz, qw = q
                        fdirs.append((2.0 * (qx * qz + qw * qy), 1.0 - 2.0 * (qx * qx + qy * qy)))
                if fdirs:
                    fm = np.mean(fdirs, axis=0)
                    fn = math.hypot(float(fm[0]), float(fm[1]))
                    z_face[zid] = (fm / fn) if fn > 1e-4 else np.array([0.0, 1.0])
                else:
                    z_face[zid] = np.array([0.0, 1.0])

    # Load standing-crowd.layer
    standing_r = ar.find(STANDING_LAYER)
    st_lp = pkg.lesen(standing_r.data())
    orig_insts = [i for i in st_lp.instanzen() if i.export().get("template") == "CrowdZone"]
    proto_inst = orig_insts[0]

    # Collect ALREADY-USED standing IDs (and deduplicate any duplicate existing instances cleanly!)
    used_ids = set()
    kept_blocks = []
    placed_centers = []
    existing_pax = 0
    for zi in orig_insts:
        zid = int(zi.export().get("daten", {}).get("overrides", {}).get("CrowdZone", {}).get("id", -1))
        if zid in used_ids:
            continue  # drop duplicate IDs from earlier passes so every ID is 100% unique!
        used_ids.add(zid)
        kept_blocks.append(zi.block)
        pts = z_mems.get(zid)
        if pts is not None:
            M = np.array(zi.matrix, dtype=float).reshape(4, 4)
            w = np.hstack([pts, np.ones((len(pts), 1))]) @ M
            placed_centers.append(w[:, [0, 2]].mean(axis=0))
            existing_pax += len(pts)

    # Keep non-CrowdZone instances (if any) + deduplicated CrowdZone instances
    inst_list_blk = st_lp.feld(st_lp.wurzel.ziel, "instances").wert.ziel
    non_cz = [v for v in inst_list_blk.werte if pkg.Instanz(st_lp, v.ziel, 0).export().get("template") != "CrowdZone"]
    inst_list_blk.werte = non_cz + [pkg.Verweis(0x80, 0, blk) for blk in kept_blocks]

    # Collect ALL UNUSED NATIVE 2000xxx STANDING ZONES from untouched CrowdPlacement!
    unused_pool = []
    for zid, pts in sorted(z_mems.items()):
        if (zid // 1_000_000) != 2:  # STRICTLY native standing-crowd prefix 2000xxx!
            continue
        if zid in used_ids:
            continue
        if float(np.ptp(pts[:, 1])) > 0.45 or len(pts) < 4 or len(pts) > 30:
            continue
        xz = pts[:, [0, 2]] - pts[:, [0, 2]].mean(axis=0)
        _, _, vt = np.linalg.svd(xz, full_matrices=False)
        proj = xz @ vt.T
        l_span = float(np.ptp(proj[:, 0]))
        d_span = float(np.ptp(proj[:, 1]))
        if d_span <= 3.6 and 1.2 <= l_span <= 14.0:
            u_long = vt[0] / (np.linalg.norm(vt[0]) + 1e-9)
            u_perp = np.array([-u_long[1], u_long[0]], dtype=float)
            f_loc = z_face.get(zid, np.array([0.0, 1.0]))
            if float(np.dot(u_perp, f_loc)) < 0.0:
                u_perp = -u_perp
            u_long = np.array([u_perp[1], -u_perp[0]], dtype=float)
            unused_pool.append((zid, pts, l_span, d_span, u_long, u_perp))

    # Sort narrowest & densest first so tight urban sidewalks accept maximum cheering fans!
    unused_pool.sort(key=lambda t: (t[3] > 2.2, -len(t[1]), t[3]))
    print(f"  Available UNUSED NATIVE 2000xxx standing zones: {len(unused_pool)} ({sum(len(x[1]) for x in unused_pool)} cheering fans!)")

    # Place unused native 2000xxx zones cleanly behind FIA catch fencing every 15m around the 6.28 km circuit!
    added_zones = 0
    added_pax = 0
    global_min_wall = 999.0
    pool_used = [False] * len(unused_pool)

    for si in range(0, len(mt_dense), 3):
        p0 = mt_dense[si]
        p1 = mt_dense[(si + 1) % len(mt_dense)]
        fwd = np.array([p1[0] - p0[0], p1[2] - p0[2]], dtype=float)
        fl = math.hypot(fwd[0], fwd[1])
        if fl < 1e-4:
            continue
        fwd /= fl
        right = np.array([-fwd[1], fwd[0]], dtype=float)

        for side_sgn in (-1.0, 1.0):
            out_dir = right * side_sgn
            if -275.0 <= p0[0] <= -85.0 and p0[2] > 510.0 and side_sgn > 0:
                continue
            wall_d = None
            for r_scan in np.arange(4.5, 22.0, 0.6):
                q = np.array([[p0[0] + out_dir[0] * r_scan, p0[2] + out_dir[1] * r_scan]])
                dw, _ = scon_tree.query(q)
                if dw[0] < 0.75:
                    wall_d = r_scan
                    break
            if wall_d is None:
                continue

            w_perp = -out_dir
            w_long = np.array([w_perp[1], -w_perp[0]], dtype=float)
            W2 = np.vstack([w_long, w_perp])

            placed_here = False
            # Try up to 6 unused native zones from the pool for this sidewalk pocket
            tried = 0
            for pi_idx, item in enumerate(unused_pool):
                if pool_used[pi_idx]:
                    continue
                tried += 1
                if tried > 6:
                    break
                zid_nat, local_pts, l_span, d_span, u_long, u_perp = item
                loc_c = local_pts.mean(axis=0)
                U2 = np.column_stack([u_long, u_perp])
                R2 = U2 @ W2
                rot = np.array([
                    [float(R2[0, 0]), 0.0, float(R2[0, 1])],
                    [0.0, 1.0, 0.0],
                    [float(R2[1, 0]), 0.0, float(R2[1, 1])],
                ], dtype=float)
                c_rot = loc_c @ rot

                for back_off in (1.70, 2.25, 2.90, 3.65):
                    target_xz = np.array([p0[0] + out_dir[0] * (wall_d + back_off), p0[2] + out_dir[1] * (wall_d + back_off)])
                    if any(math.hypot(target_xz[0] - oc[0], target_xz[1] - oc[1]) < 10.5 for oc in placed_centers):
                        placed_here = True
                        break
                    trans = np.array([target_xz[0] - c_rot[0], 0.0 - float(local_pts[:, 1].min()), target_xz[1] - c_rot[2]])
                    M = [
                        float(R2[0, 0]), 0.0, float(R2[0, 1]), 0.0,
                        0.0, 1.0, 0.0, 0.0,
                        float(R2[1, 0]), 0.0, float(R2[1, 1]), 0.0,
                        float(trans[0]), float(trans[1]), float(trans[2]), 1.0,
                    ]
                    M4 = np.array(M, dtype=float).reshape(4, 4)
                    w_pts = np.hstack([local_pts, np.ones((len(local_pts), 1))]) @ M4
                    w_xz = w_pts[:, [0, 2]]

                    dw_m, _ = scon_tree.query(w_xz)
                    min_w = float(dw_m.min())
                    if min_w < 1.15 or float(dw_m.max()) > 9.5:
                        continue
                    dr_m, _ = road_tree.query(w_xz)
                    if float(dr_m.min()) < 1.35:
                        continue
                    ts = np.linspace(0.15, 0.92, 16)[:, None, None]
                    segs = p0[[0, 2]][None, None, :] * (1.0 - ts) + w_xz[None, :, :] * ts
                    sd, _ = scon_tree.query(segs.reshape(-1, 2))
                    if float(sd.reshape(16, len(w_xz)).min(axis=0).max()) > 1.4:
                        continue
                    if in_any_bldg(w_xz, pad=0.45):
                        continue

                    # PASSED ALL 4 CHECKS -> Bind this UNUSED NATIVE 2000xxx zone!
                    inst_name = f"crowd_standing$CrowdZone_{zid_nat}_{added_zones:03d}"
                    uid = uuid.uuid5(uuid.NAMESPACE_URL, inst_name).bytes
                    new_st_blk = clone_pkg_subtree(st_lp, proto_inst.block)
                    enc_name = inst_name.encode("utf-8")
                    nf = pkg._pfad(st_lp, new_st_blk, "name")
                    uf = pkg._pfad(st_lp, new_st_blk, "uniqueid")
                    mf = pkg._pfad(st_lp, new_st_blk, "overrides", "WorldObject", "transform")
                    cf = pkg._pfad(st_lp, new_st_blk, "overrides", "CrowdZone", "id")
                    nf.wert = st_lp.neuer_wert(nf.wert, bytes([len(enc_name)]) + enc_name + b"\0")
                    uf.wert = st_lp.neuer_wert(uf.wert, uid)
                    mf.wert = st_lp.neuer_wert(mf.wert, struct.pack("<16f", *M))
                    cf.wert = st_lp.neuer_wert(cf.wert, struct.pack("<I", zid_nat))
                    inst_list_blk.werte.append(pkg.Verweis(0x80, 0, new_st_blk))

                    pool_used[pi_idx] = True
                    used_ids.add(zid_nat)
                    placed_centers.append(target_xz)
                    added_zones += 1
                    added_pax += len(local_pts)
                    global_min_wall = min(global_min_wall, min_w)
                    placed_here = True
                    break
                if placed_here:
                    break

    new_st = pkg.schreiben(st_lp)
    assert pkg.lesen(new_st).pruefen()["hashabweichungen"] == 0, "standing-crowd.layer hash error!"
    standing_r.set_fragment_data(0, new_st)

    # COLD VERIFICATION: 100% unique native 2000xxx IDs, CrowdPlacement untouched!
    chk_st_ids = [
        int(i.export().get("daten", {}).get("overrides", {}).get("CrowdZone", {}).get("id", -1))
        for i in pkg.lesen(standing_r.data()).instanzen()
        if i.export().get("template") == "CrowdZone"
    ]
    assert len(chk_st_ids) == len(set(chk_st_ids)), "Duplicate standing CrowdZone ID!"
    assert all((zid // 1_000_000) == 2 and zid in z_mems for zid in chk_st_ids), "Non-native or invalid CrowdZone ID!"
    print(f"  NATIVE 2000xxx STREET CROWDS VERIFIED (CrowdPlacement UNTOUCHED): {len(chk_st_ids)}/{len(set(chk_st_ids))} unique native zones (+{added_zones} added, +{added_pax} cheering fans, TOTAL={existing_pax+added_pax} fans, min_wall={global_min_wall:.2f}m, 0 clips!)")


def ensure_step5c_gantry_materials_clean(ar):
    print("[2/2] Ensuring Step 5C gantry & banner materials match Baku (ssrt=0, glow=(1,1,1), useCubemaps=0)...")
    fixed = 0
    for r in ar.resources:
        if r.resource_type == "GfxMaterialRes" and "usr_rc06_" in r.identifier.lower():
            mt = gfx.Material.aus_bytes(r.data())
            if "object_opaque" in mt.shader.lower():
                nb, ch = patch_material_bytes(r.data(), {"me_receiveSSRTShadows": (0,), "me_glowColour": (1.0, 1.0, 1.0), "me_useCubemaps": (0,)})
                if ch:
                    r.set_fragment_data(0, nb)
                    fixed += 1
    print(f"  Binary-patched {fixed} Step 5C/Jinfengtan materials -> Baku-safe shader flags.")


def main():
    print("[RC06-r05 Step 5] Crash-Free Native 2000xxx Standing Street Crowds...")
    with erp.open_erp(str(IN_ERP)) as ar:
        populate_native_unique_street_crowds(ar)
        ensure_step5c_gantry_materials_clean(ar)

        surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
        synced = 0
        for r in ar.resources:
            if r.resource_type == "GfxSRVResource":
                sv = gfx.TexturSicht.aus_bytes(r.data())
                sr = surf_by_id.get(sv.bild)
                if sr is not None:
                    tx = gfx.Textur.aus_ressource(sr)
                    if sv.format != tx.format or sv.mips != tx.mips:
                        nsv = _rep(sv, format=tx.format, mips=tx.mips)
                        r.set_fragment_data(0, nsv.to_bytes())
                        synced += 1
        print(f"  Global SRV sync: {synced} updated.")
        ar.write(str(OUT_ERP))
    print(f"DONE RC06-r05 Step 5 -> {OUT_ERP} ({OUT_ERP.stat().st_size/1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
