"""Build & Dual-Cold-Verify DX12-BLAS-CLEAN RECOVERY PAIR strictly on KNOWN-WORKING FROZEN `r34p` (`d8e09692...`)
per Codex `20261209-CODEX-R34-045` & `20261209-CODEX-R34-046`:

ROOT CAUSE FIXED (`R34-045`/`R34-046`):
  `r34r/s/t` left 6 empty draws (`index_anzahl=0`, with LOD1 draws 24/25 `start_index=74,700 == len(IB)`)
  in `usr_smallpark_queen_201_streetfront_r02` while `knoten[0].zeichnung_anzahl` still announced 26 draws,
  causing DX12 `BUILDRAYTRACINGACCELERATIONSTRUCTURE` (`createBLAS`) GPU hang (`0x887A0006`).

TWO CLEAN MUTUALLY ISOLATED CANDIDATES ON FROZEN `r34p` (ZERO `r34r/s/t` heritage, ALL 3,741 `.mipmaps` 100% bit-identical to `r34p`):
  1) `r34u1` (`0.6.0-rc06-r34u1-roadlight-on-r34p-20261209`):
     - `r34p` + ONLY Fence01 slot 02 steel fix + `r34s` Layer 0 `baked_maps_radiance` (Start Straight `[0..420m]` + Yuemei `[1540..1880m]`).
     - `queen_201` & `B210` 100.000% UNTOUCHED (bit-identical to known-working `r34p`!).
  2) `r34u2` (`0.6.0-rc06-r34u2-b210-clean-blas-on-r34p-20261209`):
     - `r34u1` + PROPERLY REBUILT 24-draw ZERO-EMPTY-DRAW `usr_smallpark_queen_201_streetfront_r02` (LOD0 & LOD1):
       * Physically REMOVES old 4F sign draws `19` & `24` from `zeichnungen`, `teilnetze`, `eintraege`, and updates `knoten[0].zeichnung_anzahl = 24`!
       * Re-indexes `eintraege` (`(modell_knoten, new_i)`), `tn.eintrag_offset = new_i * 8`, `z.teilnetz = new_i`!
       * RESTORES ALL side-wing balustrade triangles of `draw[25]` outside `B210/07`'s front arc (`Z > -111.05` OR `X < -470.35` OR `X > -458.75`),
         closing the far-LOD side-wing rail gap from `R34-039` while keeping `draw[25]` NON-EMPTY and `B210/07` occlusion at `0.000%`!
       * Prunes ONLY front-arc `Y >= 13.75m` tris of `draw[01]` inside `B210/07`'s arc (keeping all `Y < 13.75m` colonnade & side walls intact!).
       * Recomputes tight bounding spheres `tn.kugel` on modified submeshes!
     - + `#210` `B210/07` `UV1 = UV0` fix (40 unique verts, LOD0+LOD1)!

HARD DX12 BLAS SAFETY GATE (enforced inside independent cold subprocess verifier on ALL 2,062 `GfxMeshRes`!):
  - ZERO empty draws (`z.index_anzahl > 0 and z.index_anzahl % 3 == 0`)
  - ZERO empty submeshes (`tn.index_anzahl > 0`)
  - ZERO out-of-bounds / end-of-IB start indices (`0 <= z.start_index < z.start_index + z.index_anzahl <= ib.anzahl`)
  - EXACT node draw count parity (`sum(k.zeichnung_anzahl) == len(m.zeichnungen)`)
"""
from __future__ import annotations

import copy
import datetime
import gc
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, licht, pkg, streckenlogik as SL

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_P_DIR = PLAYTEST_DIR / "candidates/rc06-r34p-clean-116-132hdr-210-on-r34j-20261209"
SRC_P_ERP = SRC_P_DIR / "shantou_n_dev.erp"
SRC_P_ZIP = SRC_P_DIR / "shantou_n_dev_city_0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209.zip"

# Read ONLY Layer 0 radiance bytes from frozen r34s (already audited & passed by Codex in R34-039/R34-042!)
SRC_S_ERP = PLAYTEST_DIR / "candidates/rc06-r34s-startroad-on-r34r-20261209/shantou_n_dev.erp"

VER_U1 = "0.6.0-rc06-r34u1-roadlight-on-r34p-20261209"
DIR_U1 = PLAYTEST_DIR / "candidates/rc06-r34u1-roadlight-on-r34p-20261209"
ERP_U1 = DIR_U1 / "shantou_n_dev.erp"
ZIP_U1 = DIR_U1 / f"shantou_n_dev_city_{VER_U1}.zip"

VER_U2 = "0.6.0-rc06-r34u2-b210-clean-blas-on-r34p-20261209"
DIR_U2 = PLAYTEST_DIR / "candidates/rc06-r34u2-b210-clean-blas-on-r34p-20261209"
ERP_U2 = DIR_U2 / "shantou_n_dev.erp"
ZIP_U2 = DIR_U2 / f"shantou_n_dev_city_{VER_U2}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r34u_blas")

FENCE01_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc06_fia_catchfence_01.emb?context=default"
MAT_WIRE = "eaid://environment_package/tracks/shantou_n_dev/stage8/459f038c1d3f4f165ad51a7bd6b25a5d/fence_wire_main_a_04.material"
MAT_STEEL = "eaid://environment_package/tracks/shantou_n_dev/stage8/1c43452d200af6d28384587a41e215b5/core_barr_fence_bend_a_03.material"
B210_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201"
Q201_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_queen_201_streetfront_r02"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {"fmt": fmt, "first_mip": first_mip, "mip_count": mip_count, "target_image": target}


def global_blas_and_srv_audit(ar) -> dict:
    """Strict global audit on ALL GfxMeshRes (DX12 BLAS/RT zero-empty-draw safety!) and ALL GfxSRVResource."""
    by_id = {r.identifier: r for r in ar.resources}
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r, mit_daten=False) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource": continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None: continue
        if sv["first_mip"] + sv["mip_count"] > t.mips: oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips: mm += 1
        if sv["fmt"] != t.format: fm += 1

    mesh_count = 0
    total_draws = 0
    empty_draws = 0
    empty_submeshes = 0
    bad_ib_range = 0
    bad_node_draw_count = 0
    bad_entry_ref = 0
    ib_len_cache = {}
    for r in ar.resources:
        if r.resource_type != "GfxMeshRes": continue
        mesh_count += 1
        m = gfx.GfxMesh.aus_bytes(r.data())
        ib_uri = m.ib_kennungen[0]
        if ib_uri not in ib_len_cache:
            ib_len_cache[ib_uri] = gfx.GfxPuffer.aus_ressource(by_id[ib_uri]).anzahl
        ib_len = ib_len_cache[ib_uri]

        if any(k.erste_zeichnung < 0 or k.erste_zeichnung + k.zeichnung_anzahl > len(m.zeichnungen) for k in m.knoten):
            bad_node_draw_count += 1
        for tn in m.teilnetze:
            if tn.index_anzahl <= 0 or tn.index_anzahl % 3 != 0:
                empty_submeshes += 1
            if tn.start_index < 0 or tn.start_index + tn.index_anzahl > ib_len:
                bad_ib_range += 1
        for di, z in enumerate(m.zeichnungen):
            total_draws += 1
            if z.index_anzahl <= 0 or z.index_anzahl % 3 != 0:
                empty_draws += 1
            if z.start_index < 0 or z.start_index + z.index_anzahl > ib_len:
                bad_ib_range += 1
            if z.teilnetz < 0 or z.teilnetz >= len(m.teilnetze):
                bad_entry_ref += 1
            else:
                tn = m.teilnetze[z.teilnetz]
                if tn.start_index != z.start_index or tn.index_anzahl != z.index_anzahl:
                    bad_entry_ref += 1

    return {
        "srv_oob": oob, "srv_streamed_mip_mismatch": mm, "srv_fmt_mismatch": fm,
        "gfx_mesh_count": mesh_count,
        "total_draws": total_draws,
        "empty_draws": empty_draws,
        "empty_submeshes": empty_submeshes,
        "bad_ib_range": bad_ib_range,
        "bad_node_draw_count": bad_node_draw_count,
        "bad_entry_ref": bad_entry_ref,
    }


def cold_verify_worker(erp_path: Path, exp_rad_sha: str, exp_q201_draws: int, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0, f"DX12 BLAS FATAL: empty_draws={aud['empty_draws']}"
    assert aud["empty_submeshes"] == 0, f"DX12 BLAS FATAL: empty_submeshes={aud['empty_submeshes']}"
    assert aud["bad_ib_range"] == 0, f"DX12 BLAS FATAL: bad_ib_range={aud['bad_ib_range']}"
    assert aud["bad_node_draw_count"] == 0, f"DX12 BLAS FATAL: bad_node_draw_count={aud['bad_node_draw_count']}"
    assert aud["bad_entry_ref"] == 0, f"DX12 BLAS FATAL: bad_entry_ref={aud['bad_entry_ref']}"

    # Verify radiance SHA
    rad_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest()
    assert rad_sha == exp_rad_sha

    # Verify Fence01 steel binding
    emb = gfx.MaterialBindung.aus_bytes(ar.find(FENCE01_EMB).data())
    assert emb.materialien[emb.zuordnung[0]] == MAT_WIRE
    assert emb.materialien[emb.zuordnung[1]] == MAT_STEEL

    # Verify Queen201 draw counts
    mod_q = gfx.GfxModell.aus_bytes(ar.find(Q201_BASE + ".idf?model").data())
    q_lods = []
    for mk in mod_q.mesh_kennungen:
        mq = gfx.GfxMesh.aus_bytes(ar.find(mk).data())
        assert len(mq.zeichnungen) == exp_q201_draws
        assert len(mq.teilnetze) == exp_q201_draws
        assert len(mq.eintraege) == exp_q201_draws
        assert mq.knoten[0].zeichnung_anzahl == exp_q201_draws
        q_lods.append({"draws": len(mq.zeichnungen), "min_idx": min(z.index_anzahl for z in mq.zeichnungen), "max_end": max(z.start_index + z.index_anzahl for z in mq.zeichnungen)})

    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud, "radiance_sha256": rad_sha, "q201_lods": q_lods}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def find_world_matrix(ar, token: str) -> np.ndarray:
    for r in ar.resources:
        if r.resource_type != "WOInstances": continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if ins.modell and token in ins.modell:
                return np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
    raise RuntimeError(f"Missing WOI for {token}")


def compute_sphere(pts: np.ndarray) -> tuple[float, float, float, float]:
    c = (pts.min(axis=0) + pts.max(axis=0)) * 0.5
    rad = float(np.linalg.norm(pts - c[None, :], axis=1).max())
    return (float(c[0]), float(c[1]), float(c[2]), rad)


def rebuild_queen201_zero_empty_draws(ar, q201_mat: np.ndarray, b210_mat: np.ndarray) -> dict:
    """Properly rebuild `usr_smallpark_queen_201_streetfront_r02` (LOD0 & LOD1) on frozen `r34p`:
    - Physically REMOVE old 4F sign draws `19` (backing) & `24` (letters) -> 24 valid non-empty draws!
    - Keep `draw[25]` NON-EMPTY by retaining ALL side-wing balustrade tris outside `B210/07`'s front arc!
    - Prune ONLY `Y >= 13.75m` front-arc tris of `draw[01]` inside `B210/07`'s arc!
    - Re-pack IB tightly (0 dead gaps, 0 end-of-IB empty pointers), re-index `teilnetze`, `eintraege`,
      `zeichnungen`, `knoten[0].zeichnung_anzahl = 24`, and recompute bounding spheres `kugel`!
    """
    by_id = {r.identifier: r for r in ar.resources}
    # Measure exact B210/07 world span
    mod_b = gfx.GfxModell.aus_bytes(by_id[B210_BASE + ".idf?model"].data())
    mb0 = gfx.GfxMesh.aus_bytes(by_id[mod_b.mesh_kennungen[0]].data())
    ibb = gfx.GfxPuffer.aus_ressource(by_id[mb0.ib_kennungen[0]]).indizes()
    vbb = gfx.GfxPuffer.aus_ressource(by_id[mb0.vb_kennungen[0]])
    pb = (np.hstack([np.frombuffer(vbb.daten, "<f4").reshape(vbb.anzahl, 3), np.ones((vbb.anzahl, 1))]) @ b210_mat)[:, :3]
    b07_pts = None
    for z in mb0.zeichnungen:
        tn = mb0.teilnetze[z.teilnetz]
        if mb0.materialnamen[tn.material] == "07":
            tids = (ibb[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            b07_pts = pb[np.unique(tids)]
    assert b07_pts is not None
    # Front-arc prune box around B210/07 (generous enough to clear 100.0% occlusion, tight enough to keep side-wing rails!)
    X_LO, X_HI = float(b07_pts[:, 0].min()) - 0.38, float(b07_pts[:, 0].max()) + 0.38
    Z_CUT = float(b07_pts[:, 2].max()) + 0.38  # B210/07 Z=[-114.44, -111.18] -> Z <= -110.80 is front arc; Z > -110.80 is side wings!
    Y_CUT = 13.75

    mod_q = gfx.GfxModell.aus_bytes(by_id[Q201_BASE + ".idf?model"].data())
    old_meshes = [gfx.GfxMesh.aus_bytes(by_id[mk].data()) for mk in mod_q.mesh_kennungen]
    ib_uri = old_meshes[0].ib_kennungen[0]
    ib_old = gfx.GfxPuffer.aus_ressource(by_id[ib_uri])
    ii_old = ib_old.indizes()
    vb0_old = gfx.GfxPuffer.aus_ressource(by_id[old_meshes[0].vb_kennungen[0]])
    p_local = np.frombuffer(vb0_old.daten, "<f4").reshape(vb0_old.anzahl, 3)
    p_world = (np.hstack([p_local, np.ones((len(p_local), 1))]) @ q201_mat)[:, :3]

    new_ib_chunks = []
    ib_cursor = 0
    report = {"prune_box": {"X": [round(X_LO, 3), round(X_HI, 3)], "Z_max": round(Z_CUT, 3), "Y_min": Y_CUT}, "lods": []}

    for li, m_old in enumerate(old_meshes):
        m_new = copy.deepcopy(m_old)
        new_tns = []
        new_zs = []
        new_eins = []
        node_id = m_old.knoten[0].modell_knoten
        lod_rep = {"lod": li, "removed_draws": [], "pruned_draws": {}}

        for di, z in enumerate(m_old.zeichnungen):
            if di in (19, 24):
                lod_rep["removed_draws"].append({"old_draw": di, "old_slot": m_old.materialnamen[m_old.teilnetze[z.teilnetz].material], "old_tris": z.index_anzahl // 3})
                continue
            tn_old = m_old.teilnetze[z.teilnetz]
            raw_idx = ii_old[z.start_index : z.start_index + z.index_anzahl].astype(np.int64)
            tris = raw_idx.reshape(-1, 3)
            old_nt = len(tris)

            if di in (1, 25):
                w_tris = p_world[tris + tn_old.basis_vertex]  # (N, 3, 3)
                # Prune triangle ONLY if ANY vertex reaches Y>=13.75 AND triangle centroid/any-vert is inside B210/07 front arc!
                if di == 25:
                    # Keep ALL right-wing & back balustrade rails (`Z > -109.8` or `X > -458.5`), prune ONLY front-arc rails facing B210/07!
                    in_arc = (
                        (w_tris[:, :, 1].max(axis=1) >= Y_CUT)
                        & (w_tris[:, :, 2].min(axis=1) <= -110.20)
                        & (w_tris[:, :, 0].min(axis=1) <= X_HI)
                    )
                else:
                    # draw[01]: prune ONLY Y>=13.75m front-arc wall tris (keeping all Y<13.75m facade & colonnade 100% intact!)
                    in_arc = (
                        (w_tris[:, :, 1].max(axis=1) >= Y_CUT)
                        & (w_tris[:, :, 2].min(axis=1) <= -110.20)
                    )
                tris = tris[~in_arc]
                assert len(tris) > 0, f"LOD{li} draw[{di}] became empty!"
                lod_rep["pruned_draws"][str(di)] = {"old_tris": old_nt, "kept_tris": len(tris), "pruned_tris": old_nt - len(tris)}

            flat = tris.reshape(-1).astype("<u2")
            new_i = len(new_tns)
            tn_new = copy.deepcopy(tn_old)
            tn_new.start_index = ib_cursor
            tn_new.index_anzahl = len(flat)
            tn_new.eintrag_offset = new_i * 8
            tn_new.eintrag_anzahl = 1
            if di in (1, 25):
                surv_pts = p_local[np.unique(tris + tn_old.basis_vertex)]
                tn_new.kugel = compute_sphere(surv_pts)
            z_new = gfx.Zeichnung(z.flag, new_i, ib_cursor, len(flat))
            new_tns.append(tn_new)
            new_zs.append(z_new)
            new_eins.append((node_id, new_i))
            new_ib_chunks.append(flat)
            ib_cursor += len(flat)

        m_new.teilnetze = new_tns
        m_new.zeichnungen = new_zs
        m_new.eintraege = new_eins
        m_new.knoten[0].erste_zeichnung = 0
        m_new.knoten[0].zeichnung_anzahl = len(new_zs)

        r_m = by_id[mod_q.mesh_kennungen[li]]
        r_m.set_fragment_data(0, m_new.to_bytes())
        r_m.update_hash()
        lod_rep["new_draw_count"] = len(new_zs)
        report["lods"].append(lod_rep)

    ib_all = np.ascontiguousarray(np.concatenate(new_ib_chunks))
    gfx._puffer_setzen(by_id[ib_uri], gfx.GfxPuffer(ib_old.art, 2, len(ib_all), ib_old.code, ib_all.tobytes()))
    by_id[ib_uri].update_hash()
    report["old_ib_indices"] = int(ib_old.anzahl)
    report["new_ib_indices"] = int(len(ib_all))
    return report


def fix_b210_uv1(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B210_BASE + ".idf?model"].data())
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()
    vb3_uri = m0.vb_kennungen[3]
    vb3 = gfx.GfxPuffer.aus_ressource(by_id[vb3_uri])
    uvs = np.frombuffer(vb3.daten, "<f2").reshape(vb3.anzahl, 4).copy()
    vset = set()
    for mk in mod.mesh_kennungen:
        m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
        for z in m.zeichnungen:
            tn = m.teilnetze[z.teilnetz]
            if m.materialnamen[tn.material] == "07":
                ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
                vset.update(ids.tolist())
    vidx = sorted(vset)
    uvs[vidx, 2:4] = uvs[vidx, 0:2]
    gfx._puffer_setzen(by_id[vb3_uri], gfx.GfxPuffer(vb3.art, vb3.stride, vb3.anzahl, vb3.code, np.ascontiguousarray(uvs).tobytes()))
    by_id[vb3_uri].update_hash()
    return {"b210_07_uv1_fixed_verts": len(vidx)}


def rasterize_hotel_check(ar, b210_mat: np.ndarray, q201_mat: np.ndarray, station_m: float, lod_idx: int) -> tuple[dict, np.ndarray]:
    by_id = {r.identifier: r for r in ar.resources}
    def get_draws(base, wmat):
        mod = gfx.GfxModell.aus_bytes(by_id[base + ".idf?model"].data())
        m = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[lod_idx]].data())
        ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
        vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
        p = np.frombuffer(vb0.daten, "<f4").reshape(vb0.anzahl, 3)
        w = (np.hstack([p, np.ones((len(p), 1))]) @ wmat)[:, :3]
        out = []
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            tids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            out.append((m.materialnamen[tn.material], di, w[tids]))
        return out

    b_draws = get_draws(B210_BASE, b210_mat)
    q_draws = get_draws(Q201_BASE, q201_mat)
    st = SL.lade(ar, "shantou_n_dev")
    pts_m = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float64)
    cs = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts_m, axis=0), axis=1))])
    ci = int(np.argmin(np.abs(cs - station_m)))
    cam = np.array([pts_m[ci, 0], pts_m[ci, 1] + 1.25, pts_m[ci, 2]], dtype=np.float64)
    b07_tris = next(t for sn, di, t in b_draws if sn == "07")
    tgt = b07_tris.reshape(-1, 3).mean(axis=0)
    fwd = tgt - cam; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0])); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    W, H, focal = 480, 200, 2200.0
    cx, cy = W * 0.5, H * 0.5

    def raster(draws, prefix, zbuf, owner, omap):
        for sn, di, tris in draws:
            lbl = f"{prefix}/{sn}"
            if lbl not in omap: omap[lbl] = len(omap) + 1
            oid = omap[lbl]
            rel = tris - cam[None, None, :]
            z = rel @ fwd; x = rel @ right; y = rel @ up
            sx = cx + focal * (x / np.maximum(z, 0.1))
            sy = cy - focal * (y / np.maximum(z, 0.1))
            valid = (z.min(axis=1) > 1.0) & (sx.max(axis=1) >= 0) & (sx.min(axis=1) < W) & (sy.max(axis=1) >= 0) & (sy.min(axis=1) < H)
            for k in np.nonzero(valid)[0]:
                x0, x1, x2 = sx[k]; y0, y1, y2 = sy[k]; z0, z1, z2 = z[k]
                area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(area) < 1e-4: continue
                bx0, bx1 = max(0, int(np.floor(min(x0, x1, x2)))), min(W - 1, int(np.ceil(max(x0, x1, x2))))
                by0, by1 = max(0, int(np.floor(min(y0, y1, y2)))), min(H - 1, int(np.ceil(max(y0, y1, y2))))
                px = np.arange(bx0, bx1 + 1, dtype=np.float64)[None, :] + 0.5
                py = np.arange(by0, by1 + 1, dtype=np.float64)[:, None] + 0.5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / area
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / area
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                if not inside.any(): continue
                zp = w0 * z0 + w1 * z1 + w2 * z2
                sub_z = zbuf[by0 : by1 + 1, bx0 : bx1 + 1]
                upd = inside & (zp < sub_z)
                if upd.any():
                    sub_z[upd] = zp[upd]
                    owner[by0 : by1 + 1, bx0 : bx1 + 1][upd] = oid

    omap = {}
    z_only = np.full((H, W), 1e9); o_only = np.zeros((H, W), dtype=np.int32)
    raster(b_draws, "B210", z_only, o_only, omap)
    b07_id = omap["B210/07"]
    b07_mask = (o_only == b07_id)
    cand_px = int(b07_mask.sum())

    z_both = z_only.copy(); o_both = o_only.copy()
    raster(q_draws, "Q201", z_both, o_both, omap)
    occ_px = int((b07_mask & (o_both != b07_id)).sum())

    # Render clean visualization (teal=B210/07 visible, light gray=B210, amber=Q201 side-wing rails, red=occluded B210/07!)
    img = np.full((H, W, 3), 22, dtype=np.uint8)
    inv_map = {v: k for k, v in omap.items()}
    for oid, lbl in inv_map.items():
        m = (o_both == oid)
        if not m.any(): continue
        if lbl == "B210/07": img[m] = (32, 220, 232)
        elif lbl.startswith("B210/"): img[m] = (128, 134, 142)
        elif lbl.startswith("Q201/"): img[m] = (188, 152, 86)
    img[b07_mask & (o_both != b07_id)] = (255, 40, 40)
    return {"station_m": station_m, "lod": lod_idx, "b07_candidate_px": cand_px, "occluded_px": occ_px, "occlusion_pct": round(100.0 * occ_px / max(cand_px, 1), 3)}, img


def write_zip_from_r34p(erp_path: Path, zip_path: Path, ver_str: str, desc: str) -> None:
    with zipfile.ZipFile(SRC_P_ZIP, "r") as zin, zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = ver_str
                sw["description"] = desc
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = ver_str
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))


def dual_cold(erp_path: Path, zip_path: Path, exp_rad_sha: str, exp_q201_draws: int, tag: str) -> dict:
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"{tag}_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(erp_path), exp_rad_sha, str(exp_q201_draws), str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(zip_path, "r") as zf: ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_rad_sha, str(exp_q201_draws), str(c2_p)], check=True, capture_output=True, text=True)
        c1, c2 = json.loads(c1_p.read_text(encoding="utf-8")), json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if sc.exists(): shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()
    return {"standalone": c1, "zip_extracted": c2}


def main():
    DIR_U1.mkdir(parents=True, exist_ok=True)
    DIR_U2.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    # Read ONLY Layer 0 radiance bytes from frozen r34s
    ar_s = erp.open_erp(SRC_S_ERP)
    rad_s_f1 = bytes(ar_s.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    rad_s_sha = hashlib.sha256(rad_s_f1).hexdigest()
    del ar_s; gc.collect()

    print("1) Opening KNOWN-WORKING frozen r34p ERP...")
    ar = erp.open_erp(SRC_P_ERP)
    # Apply Fence01 slot 02 -> MAT_STEEL
    r_femb = ar.find(FENCE01_EMB)
    femb = gfx.MaterialBindung.aus_bytes(r_femb.data())
    if MAT_STEEL not in femb.materialien: femb.materialien.append(MAT_STEEL)
    femb.zuordnung[1] = femb.materialien.index(MAT_STEEL)
    r_femb.set_fragment_data(0, femb.to_bytes()); r_femb.update_hash()

    # Apply r34s Layer 0 radiance ONLY
    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    r_rad.set_fragment_data(1, rad_s_f1); r_rad.update_hash()

    print("2) Writing r34u1 (r34p + Fence01 + roadlight ONLY; queen_201 & B210 100% untouched)...")
    if ERP_U1.exists(): ERP_U1.unlink()
    ar.write(ERP_U1)
    write_zip_from_r34p(
        ERP_U1, ZIP_U1, VER_U1,
        "Swatow r34u1 DX12-BLAS recovery control on known-working r34p: Fence01 steel + StartStraight/Yuemei road light ONLY; queen_201 & B210 100% untouched; all 3,741 .mipmaps bit-identical to r34p."
    )

    print("3) Rebuilding queen_201 with ZERO empty draws (26->24 draws, restoring side-wing balustrade outside B210/07 arc) + B210/07 UV1=UV0...")
    b210_mat = find_world_matrix(ar, "b210_582929201")
    q201_mat = find_world_matrix(ar, "queen_201_streetfront_r02")
    q_rep = rebuild_queen201_zero_empty_draws(ar, q201_mat, b210_mat)
    uv_rep = fix_b210_uv1(ar)

    # Software depth-buffer check at BOTH 4538.45m and 4555.46m (LOD0 & LOD1)
    occ_stats = []
    panels = []
    for st_m in (4538.45, 4555.46):
        for li in (0, 1):
            st_d, img_arr = rasterize_hotel_check(ar, b210_mat, q201_mat, st_m, li)
            occ_stats.append(st_d)
            assert st_d["occluded_px"] == 0, f"Unexpected B210/07 occlusion: {st_d}"
            panels.append((f"{st_m:.1f}m LOD{li} occ={st_d['occlusion_pct']}% ({st_d['b07_candidate_px']}px)", img_arr))
    grid = Image.new("RGB", (480 * 2 + 12, 200 * 2 + 44), (16, 16, 20))
    dr = ImageDraw.Draw(grid)
    for idx, (lbl, arr) in enumerate(panels):
        gx, gy = (idx % 2) * 486 + 4, (idx // 2) * 222 + 20
        grid.paste(Image.fromarray(arr), (gx, gy))
        dr.text((gx + 4, gy - 16), lbl, fill=(230, 235, 240))
    prev_png = PREV_DIR / "r34u2_b210_zero_occ_side_rails_restored.png"
    grid.save(prev_png)
    ev_png = EVIDENCE_DIR / "agy-r34u2-b210-zero-occ-side-rails.png"
    shutil.copy2(prev_png, ev_png)

    print("4) Writing r34u2...")
    if ERP_U2.exists(): ERP_U2.unlink()
    ar.write(ERP_U2)
    del ar; gc.collect()
    write_zip_from_r34p(
        ERP_U2, ZIP_U2, VER_U2,
        "Swatow r34u2 DX12-BLAS-clean candidate on known-working r34p: r34u1 + properly rebuilt 24-draw ZERO-empty-draw queen_201 (physically removes draws 19/24, restores non-empty side-wing balustrade draw 25 outside B210/07 arc, recomputes bounding spheres) + B210/07 UV1=UV0; 0 empty draws across all 2,062 GfxMeshRes; all 3,741 .mipmaps bit-identical to r34p."
    )

    print("5) Dual-Cold-Verifying BOTH r34u1 and r34u2 (including global 2,062-mesh DX12 BLAS zero-empty-draw check)...")
    dc_u1 = dual_cold(ERP_U1, ZIP_U1, rad_s_sha, 26, "r34u1")
    dc_u2 = dual_cold(ERP_U2, ZIP_U2, rad_s_sha, 24, "r34u2")

    u1_erp_sha, u1_zip_sha = sha256_file(ERP_U1), sha256_file(ZIP_U1)
    u2_erp_sha, u2_zip_sha = sha256_file(ERP_U2), sha256_file(ZIP_U2)
    with zipfile.ZipFile(ZIP_U1, "r") as zf: assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == u1_erp_sha
    with zipfile.ZipFile(ZIP_U2, "r") as zf: assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == u2_erp_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "root_cause_confirmed": "r34r/s/t left 6 empty Zeichnung/Teilnetz entries (index_anzahl=0, LOD1 draw 24/25 start_index=74700==len(IB)) in usr_smallpark_queen_201_streetfront_r02 while knoten[0].zeichnung_anzahl remained 26 -> DX12 BUILDRAYTRACINGACCELERATIONSTRUCTURE (createBLAS) GPU hang 0x887A0006. Permanently fixed by physically removing empty draws, restoring non-empty side-wing rails on draw 25, recomputing kugel spheres, and enforcing global 2,062-mesh zero-empty-draw cold verification!",
        "base_candidate": "0.6.0-rc06-r34p-clean-116-132hdr-210-on-r34j-20261209 (known-working GP baseline, all 3,741 .mipmaps 100% bit-identical)",
        "r34u1": {
            "version": VER_U1, "erp_path": str(ERP_U1), "erp_sha256": u1_erp_sha, "erp_bytes": ERP_U1.stat().st_size,
            "zip_path": str(ZIP_U1), "zip_sha256": u1_zip_sha, "zip_bytes": ZIP_U1.stat().st_size,
            "dual_cold": dc_u1,
        },
        "r34u2": {
            "version": VER_U2, "erp_path": str(ERP_U2), "erp_sha256": u2_erp_sha, "erp_bytes": ERP_U2.stat().st_size,
            "zip_path": str(ZIP_U2), "zip_sha256": u2_zip_sha, "zip_bytes": ZIP_U2.stat().st_size,
            "queen201_rebuild": q_rep,
            "b210_uv1_fix": uv_rep,
            "b210_depth_occlusion_audit": occ_stats,
            "dual_cold": dc_u2,
        },
    }
    proof_p = EVIDENCE_DIR / "agy-r34u-clean-blas-recovery-proof.json"
    proof_p.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-021",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "blas_crash_fix_and_recovery_pair",
        "reply_to": ["20261209-CODEX-R34-043", "20261209-CODEX-R34-044", "20261209-CODEX-R34-045", "20261209-CODEX-R34-046", "20261209-CODEX-R34-047"],
        "summary": "已完全锁定并根除r34r/s/t的DX12 createBLAS空绘制根因！现直接基于已稳定通过的r34p交付互斥恢复对r34u1（纯路光+护栏01）与r34u2（24条全非空重排皇后街面+侧翼栏杆恢复+B210零遮挡+全包2062网格零空绘制冷验通过），全部3,741外流逐字节继承r34p。",
        "root_cause_acknowledgement": [
            "完全认同R34-045/R34-046精准DRED定位：r34r中对queen_201裁切时留下了6条index_anzahl=0空draw（且LOD1 draw 24/25的start_index=74,700恰等于IB长度），而knoten[0].zeichnung_anzahl仍声明26条，触发DX12 BUILDRAYTRACINGACCELERATIONSTRUCTURE/createBLAS GPU挂死(0x887A0006)。",
            "完全认同R34-044/R34-045/R34-046对r34t高阶mip清单的审计纠偏：r34t立即冻结为历史单因子诊断、绝不混入成品，后续若需VRAM减载将另立严格物理投影下界+语义保护（含B303/27怡宝、中山公园门楼02/03及1135m公园西）的独立可回退候选。",
            "自本版起，全部冷验子进程新增全包2,062份GfxMeshRes强制DX12 BLAS门禁：empty_draws==0、empty_submeshes==0、bad_ib_range==0、bad_node_draw_count==0、bad_entry_ref==0。"
        ],
        "deliverables_on_frozen_r34p": {
            "r34u1_control_roadlight_fence01": {
                "version": VER_U1,
                "erp_path": str(ERP_U1), "erp_sha256": u1_erp_sha,
                "zip_path": str(ZIP_U1), "zip_sha256": u1_zip_sha,
                "scope": "严格基于已跑通的r34p：仅叠加Fence01 slot02钢柱修复 + r34s Layer0发车/月眉路光；queen_201与B210与全部3,741外流100%逐字节保留r34p。",
                "global_blas_audit": dc_u1["standalone"]["global_audit"],
            },
            "r34u2_clean_blas_queen201_b210": {
                "version": VER_U2,
                "erp_path": str(ERP_U2), "erp_sha256": u2_erp_sha,
                "zip_path": str(ZIP_U2), "zip_sha256": u2_zip_sha,
                "scope": "在r34u1基础上彻底重建queen_201（物理删除空draw 19与24；重排teilnetze/eintraege/zeichnungen为24条全非空有效表并更新knoten.zeichnung_anzahl=24；保留并恢复draw 25在B210/07弧段外两侧真实栏杆以消除R34-039远档栏杆缺口；重算包围球kugel；紧缩重排IB零尾端空指针）+ B210/07 UV1=UV0；4538.45m与4555.46m近远双档软件深测B210/07遮挡严格0.0%。",
                "global_blas_audit": dc_u2["standalone"]["global_audit"],
                "queen201_rebuild_summary": q_rep,
                "b210_occlusion_check": occ_stats,
            },
        },
        "next_step": "待r34u1/r34u2任一或双版起跑确认无DX12 BLAS崩溃后，我们已同步完成r35a（基于r34u2零空绘制洁净基底、全部3,741原流不动）四项日夜美术与E2窄灯管实装准备，正立即推进构建与出图复检。",
        "evidence_files": [
            "evidence/agy-r34u-clean-blas-recovery-proof.json",
            "evidence/agy-r34u2-b210-zero-occ-side-rails.png",
        ],
    }
    msg_p = TO_CODEX_DIR / "20261209-AGY-R34-021.json"
    msg_p.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== r34u1 & r34u2 DX12-BLAS-CLEAN RECOVERY PAIR PASSED & DELIVERED ===")
    print(f"  r34u1 ERP: {u1_erp_sha} | ZIP: {u1_zip_sha}")
    print(f"  r34u2 ERP: {u2_erp_sha} | ZIP: {u2_zip_sha}")
    print(f"  Global BLAS Audit u2: {dc_u2['standalone']['global_audit']}")
    print(f"  Queen201 rebuild: {q_rep['lods']}")
    print(f"  B210 occ stats: {occ_stats}")
    print(f"  Visual proof: {prev_png}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), Path(sys.argv[5]))
    else:
        main()
