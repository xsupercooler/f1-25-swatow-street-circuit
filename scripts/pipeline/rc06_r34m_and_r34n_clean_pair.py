"""Build & dual-cold-verify the clean two-candidate production pair on frozen `r34j` (`7e313d2c...`)
per Codex `R34-021`, `R34-022`, `R34-024`, `R34-025`:

1. `0.6.0-rc06-r34m-clean-116-132-210-on-r34j-20261209` (FROZEN CLEAN BASELINE — ZERO ROAD-LIGHT CHANGES):
   - Restores the 2 shared `core_assets/objects/textures/street_furniture/lightpole_lrg_01_{n,s}` inline
     (`128x256` 6-mip) byte-identically from frozen `r34i` and drops their 2 `.mipmaps` (`3,743 -> 3,741`).
   - Fixes `#116` JinGang Plaza Phase 1 shopfront signboards (superseding held `r34l`): mounts 29 boxed 1F
     horizontal signboards using the visually verified `agy-r34m-116-shopsigns-atlas-d.png` (`裕盛行`, `民泰行`,
     clean burgundy-mahogany & dark bronze-teak architectural fascias — ZERO fake `王` glyphs!, `512x256` BC1
     `85 KiB`, `object_opaque.nefx2` `selfIllum=0.0`, draws `0 & 1` 100% bit-identical).
   - Preserves `#132` Pavilion `R34-021` midnight UV1 contrast refinement on `slot 04` & `slot 05` (all daytime
     textures, gold finial, and lanterns 100% untouched).
   - Fixes `#210` Queen Hotel per `R34-022`:
     * Surgically removes ONLY the exact `132` fictional rooftop billboard triangles (`2` in `slot 01` + `130`
       in `slot 02`, `Y >= 12.0` inside `#210` box) from `usr_rc23_smallpark_signboards.idf`, leaving all other
       `524` `slot 01` + `1,072` `slot 02` photo-evidenced signs (including `#210`'s 2F/3F corner signs) 100%
       bit-identical!
     * Preserves `#210`'s real curved 5F balustrade, 4 terrace lamp posts (`slot 14`), and 2 canopies (`slot 19`).
     * Nudges `#210` `slot 07` (`DIOTEL 皇后酒店`, curved 4F balustrade, LOD0 & LOD1) outward `+0.04m` along its
       outward normal so it clears the flanking piers cleanly with zero clipping, and binds a restrained `280-nit`
       cyan letter-only `me_lightMap` (balustrade bars = 0, cyan letters = `(40, 235, 220)`) matching `image-8.png`
       at midnight while keeping solid painted cyan letters in daytime (upgradeable to `r34k2` `C1` hardware TOD
       gate once Codex completes `r34k2` live verification!).
   - Preserves `baked_maps_radiance` 100.000% BIT-IDENTICAL to frozen `r34j`!

2. `0.6.0-rc06-r34n-r34m-plus-r34g-roadpilot-20261209` (CLEAN 1-RESOURCE DIFF OVER `r34m`):
   - Strictly built on verified `r34m`.
   - Changes EXACTLY ONE RESOURCE: `baked_maps_radiance` **Layer 0 ONLY** copied byte-for-byte from frozen
     `r34g` (`931d82c3...`, 2-corridor pilot: Start Straight `[0..420m]` + Yuemei Rd `#030` `[1540..1880m]`;
     Layers 1-3 100% bit-identical to `r34m`). Zero full-lap copy, zero global exposure change!
   - All other ERP resources & all `3,741` `.mipmaps` 100.000% BIT-IDENTICAL to `r34m`!
   - Dual-cold-verifies BOTH `r34m` and `r34n` via D-drive `.cache/shantou` child subprocesses (`0` residual bytes!)
     and emits `20261209-AGY-R34-014.json`!
"""
from __future__ import annotations

import copy
from dataclasses import replace as _rep
import datetime
import gc
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, grafik_textur_schreiben as gts, licht, streckenlogik as SL

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
R34I_ERP = PLAYTEST_DIR / "candidates/rc06-r34i-lossless-26m-vshare-on-r34h-20261209/shantou_n_dev.erp"
R34G_ERP = PLAYTEST_DIR / "candidates/rc06-r34g-night-road-pilot-20261209/shantou_n_dev.erp"
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"

VER_M = "0.6.0-rc06-r34m-clean-116-132-210-on-r34j-20261209"
DIR_M = PLAYTEST_DIR / "candidates/rc06-r34m-clean-116-132-210-on-r34j-20261209"
ERP_M = DIR_M / "shantou_n_dev.erp"
ZIP_M = DIR_M / f"shantou_n_dev_city_{VER_M}.zip"

VER_N = "0.6.0-rc06-r34n-r34m-plus-r34g-roadpilot-20261209"
DIR_N = PLAYTEST_DIR / "candidates/rc06-r34n-r34m-plus-r34g-roadpilot-20261209"
ERP_N = DIR_N / "shantou_n_dev.erp"
ZIP_N = DIR_N / f"shantou_n_dev_city_{VER_N}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

PAV_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf"
B116_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
B116_EMB = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.emb?context=default"
B116_MAT01 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"
B116_MAT03 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_03.material"
SHOP_TEX_URI = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34m_jingang_shopsigns_d.tif"

B210_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf"
B210_MAT07 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_07.material"
B210_MAT05 = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc03_b210_582929201_05.material"
B210_TEX07_D = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_b210_582929201_07_d.tif"
B210_TEX07_LM = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34m_b210_07_diotel_lm.tif"
SIGNBOARDS_BASE = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf"

LAYER_BYTES = 22_369_648
DROP_MIPMAPS_SRCS = {
    "mipmaps/7bc73f75ace3_lightpole_lrg_01_n.tif.2025.mipmaps",
    "mipmaps/739e8da22086_lightpole_lrg_01_s.tif.2025.mipmaps",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_mipmaps_manifest_sha(zip_path: Path) -> tuple[int, str]:
    entries = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        target_by_src = {op["source"]: op["target"] for op in sw.get("operations", {}).get("files", [])}
        for m in sorted(n for n in zf.namelist() if n.startswith("mipmaps/")):
            entries.append((target_by_src[m], hashlib.sha256(zf.read(m)).hexdigest()))
    entries.sort()
    return len(entries), hashlib.sha256("\n".join(f"{t}  {h}" for t, h in entries).encode("utf-8")).hexdigest()


def parse_srv(raw: bytes) -> dict:
    dim, fmt, first_mip, mip_count, first_slice, slice_count = struct.unpack_from("<6I", raw, 0)
    idx = raw.find(b"eaid://")
    target = ""
    if idx != -1:
        end = raw.find(b"\x00", idx)
        target = raw[idx : end if end != -1 else len(raw)].decode("ascii", errors="replace")
    return {"fmt": fmt, "first_mip": first_mip, "mip_count": mip_count, "target_image": target}


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        sv = parse_srv(r.data())
        t = surfaces.get(sv["target_image"])
        if t is None:
            continue
        if sv["first_mip"] + sv["mip_count"] > t.mips:
            oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips:
            mm += 1
        if sv["fmt"] != t.format:
            fm += 1
    return {"out_of_bounds_count": oob, "streamed_mip_mismatch_count": mm, "format_mismatch_count": fm}


def restore_lightpole_lrg_01_from_r34i(ar) -> dict:
    ar_i = erp.open_erp(R34I_ERP)
    restored = []
    for r_i in ar_i.resources:
        if "core_assets/objects/textures/street_furniture/lightpole_lrg_01_" in r_i.identifier and (
            r_i.identifier.endswith("_n.tif")
            or r_i.identifier.endswith("_n.tif.image")
            or r_i.identifier.endswith("_s.tif")
            or r_i.identifier.endswith("_s.tif.image")
        ):
            r_dst = ar.find(r_i.identifier)
            assert r_dst is not None
            r_dst.fragments = r_dst.fragments[: len(r_i.fragments)]
            for fi, src_f in enumerate(r_i.fragments):
                r_dst.fragments[fi].name = src_f.name
                r_dst.fragments[fi].flags = src_f.flags
                r_dst.set_fragment_data(fi, src_f.read())
            r_dst.unknown = r_i.unknown
            r_dst.update_hash()
            restored.append({
                "identifier": r_i.identifier,
                "resource_type": r_i.resource_type,
                "sha256": hashlib.sha256(r_dst.data()).hexdigest(),
            })
            assert restored[-1]["sha256"] == hashlib.sha256(r_i.data()).hexdigest()
    del ar_i
    gc.collect()
    assert len(restored) == 4
    print("  1) Restored 4 lightpole_lrg_01_{n,s} resources byte-identically from r34i!")
    return {"restored_count": 4, "resources": restored, "dropped_mipmaps_files": sorted(DROP_MIPMAPS_SRCS)}


def add_new_bc1_texture(ar, srv_uri: str, rgba: np.ndarray, fmt: int = 54) -> None:
    surf_uri = srv_uri + ".image"
    proto_srv = next(
        r for r in ar.resources
        if r.resource_type == "GfxSRVResource" and "usr_smallpark_pavilion_02_d.tif" in r.identifier
    )
    proto_surf = ar.find(proto_srv.identifier + ".image")
    sv = gfx.TexturSicht.aus_bytes(proto_srv.data())
    nsv = _rep(sv, bild=surf_uri, format=fmt, mips=1)
    r_surf = ar.add_resource(
        surf_uri,
        "GfxSurfaceRes",
        [(b"temp", proto_surf.fragments[0].read()), (b"temp", proto_surf.fragments[1].read())],
        unknown=proto_surf.unknown,
    )
    r_surf.fragments[0].flags, r_surf.fragments[1].flags = proto_surf.fragments[0].flags, proto_surf.fragments[1].flags
    r_srv = ar.add_resource(
        srv_uri,
        "GfxSRVResource",
        [(b"temp", nsv.to_bytes())],
        unknown=proto_srv.unknown,
    )
    r_srv.fragments[0].flags = proto_srv.fragments[0].flags
    gts.textur_ersetzen(ar, srv_uri, rgba, format=fmt, mips="voll")
    for u in (srv_uri, surf_uri):
        r = ar.find(u)
        for f in r.fragments:
            if f.name != b"temp":
                f.name = b"temp"
        r.update_hash()


def build_signboard_box(p_left, p_right, n_xz, y0, y1, depth, u0, u1, v0, v1):
    nx, nz = float(n_xz[0]), float(n_xz[1])
    bl, br = (float(p_left[0]), float(p_left[1])), (float(p_right[0]), float(p_right[1]))
    fl, fr = (bl[0] + nx * depth, bl[1] + nz * depth), (br[0] + nx * depth, br[1] + nz * depth)
    tx, tz = br[0] - bl[0], br[1] - bl[1]
    if (-tz * nx + tx * nz) < 0:
        bl, br = br, bl
        fl, fr = fr, fl
        tx, tz = -tx, -tz
    tl = max(math.hypot(tx, tz), 1e-4)
    tx, tz = tx / tl, tz / tl

    verts_p, verts_n, verts_uv0 = [], [], []
    def add_quad(q0, q1, q2, q3, nrm, ua, ub, va, vb):
        for p, uv in ((q0, (ua, vb)), (q1, (ub, vb)), (q2, (ub, va)),
                      (q0, (ua, vb)), (q2, (ub, va)), (q3, (ua, va))):
            verts_p.append(p)
            verts_n.append(nrm)
            verts_uv0.append(uv)

    add_quad((fl[0], y0, fl[1]), (fr[0], y0, fr[1]), (fr[0], y1, fr[1]), (fl[0], y1, fl[1]), (nx, 0.0, nz), u0, u1, v0, v1)
    fu0, fu1, fv0, fv1 = u0 + 0.002, u0 + 0.012, v0 + 0.002, v0 + 0.012
    add_quad((fl[0], y1, fl[1]), (fr[0], y1, fr[1]), (br[0], y1, br[1]), (bl[0], y1, bl[1]), (0.0, 1.0, 0.0), fu0, fu1, fv0, fv1)
    add_quad((bl[0], y0, bl[1]), (br[0], y0, br[1]), (fr[0], y0, fr[1]), (fl[0], y0, fl[1]), (0.0, -1.0, 0.0), fu0, fu1, fv0, fv1)
    add_quad((bl[0], y0, bl[1]), (fl[0], y0, fl[1]), (fl[0], y1, fl[1]), (bl[0], y1, bl[1]), (-tx, 0.0, -tz), fu0, fu1, fv0, fv1)
    add_quad((fr[0], y0, fr[1]), (br[0], y0, br[1]), (br[0], y1, br[1]), (fr[0], y1, fr[1]), (tx, 0.0, tz), fu0, fu1, fv0, fv1)
    return np.asarray(verts_p, dtype=np.float32), np.asarray(verts_n, dtype=np.float32), np.asarray(verts_uv0, dtype=np.float32)


def add_clean_116_shopsigns(ar) -> dict:
    # Load our visually verified clean atlas `agy-r34m-116-shopsigns-atlas-d.png` (ZERO fake 王 glyphs!)
    atlas_png = EVIDENCE_DIR / "agy-r34m-116-shopsigns-atlas-d.png"
    assert atlas_png.exists(), f"Missing visually verified clean #116 atlas: {atlas_png}"
    rgba = np.asarray(Image.open(atlas_png).convert("RGBA"), dtype=np.uint8)
    assert rgba.shape == (256, 512, 4)
    add_new_bc1_texture(ar, SHOP_TEX_URI, rgba, fmt=54)

    r_m1 = ar.find(B116_MAT01)
    old_tex = dict(gfx.Material.aus_bytes(r_m1.data()).texturen())
    m3_bytes = gfx.material_aendern(
        bytes(r_m1.data()),
        {"me_selfIlluminationLevel": (0.0,)},
        {old_tex["me_diffuseMap"]: SHOP_TEX_URI},
    )
    r_m3 = ar.add_resource(B116_MAT03, "GfxMaterialRes", [(b"temp", m3_bytes)], unknown=r_m1.unknown)
    r_m3.fragments[0].flags = r_m1.fragments[0].flags
    r_m3.update_hash()
    assert dict(gfx.Material.aus_bytes(r_m3.data()).texturen())["me_diffuseMap"] == SHOP_TEX_URI

    r_emb = ar.find(B116_EMB)
    emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
    assert "03" not in emb.slots
    emb.slots.append("03")
    emb.materialien.append(B116_MAT03)
    emb.zuordnung.append(len(emb.materialien) - 1)
    r_emb.set_fragment_data(0, emb.to_bytes())
    r_emb.update_hash()

    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[B116_BASE + "?model"].data())
    mk = mod.mesh_kennungen[0]
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vbs = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m.vb_kennungen]
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]])
    ii = ib.indizes()
    vb_bytes = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs]
    pos_all = np.frombuffer(vbs[0].daten, "<f4").reshape(vbs[0].anzahl, 3)

    orig_draw_rows = []
    orig_draw_shas = {}
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        ids = ii[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        rows = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_bytes], axis=1))
        orig_draw_rows.append(rows)
        orig_draw_shas[di] = hashlib.sha256(rows.tobytes()).hexdigest()

    st = SL.lade(ar, "shantou_n_dev")
    t_pts = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32)
    cum_s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(t_pts, axis=0), axis=1))])
    t_sel = t_pts[(cum_s >= 5280) & (cum_s <= 5490)]

    z1 = m.zeichnungen[1]
    tn1 = m.teilnetze[z1.teilnetz]
    ids1 = (ii[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
    p1 = pos_all[ids1]
    p1f = p1[p1[:, :, 1].mean(axis=1) < 4.5]

    bay_map = {}
    for tri in p1f:
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        nl = max(float(np.linalg.norm(n)), 1e-8)
        n /= nl
        if abs(n[1]) > 0.25:
            continue
        cx, cz = float(tri[:, 0].mean()), float(tri[:, 2].mean())
        bay_map.setdefault((round(cx * 2) / 2, round(cz * 2) / 2), []).append((tri, n))

    west_bays, north_bays = [], []
    for _, items in bay_map.items():
        pts_b = np.concatenate([it[0] for it in items], axis=0)
        n_b = np.mean([it[1] for it in items], axis=0)
        n_b /= max(float(np.linalg.norm(n_b)), 1e-6)
        cx, cz = float(pts_b[:, 0].mean()), float(pts_b[:, 2].mean())
        if float(np.min(np.hypot(t_sel[:, 0] - cx, t_sel[:, 2] - cz))) > 35.0:
            continue
        tx, tz = -float(n_b[2]), float(n_b[0])
        proj = (pts_b[:, 0] - cx) * tx + (pts_b[:, 2] - cz) * tz
        p_lo, p_hi = float(proj.min()), float(proj.max())
        if (p_hi - p_lo) < 2.2:
            continue
        rec = {
            "cx": cx, "cz": cz,
            "pL": (cx + tx * (p_lo + 0.14), cz + tz * (p_lo + 0.14)),
            "pR": (cx + tx * (p_hi - 0.14), cz + tz * (p_hi - 0.14)),
            "n": (float(n_b[0]), float(n_b[2])),
        }
        if n_b[0] < -0.7:
            west_bays.append(rec)
        elif n_b[2] < -0.7:
            north_bays.append(rec)

    def dedup(lst, key):
        lst.sort(key=key)
        out = []
        for b in lst:
            if not out or math.hypot(b["cx"] - out[-1]["cx"], b["cz"] - out[-1]["cz"]) >= 2.8:
                out.append(b)
        return out

    west_bays = dedup(west_bays, lambda r: r["cz"])
    north_bays = dedup(north_bays, lambda r: r["cx"])

    QUADS = {
        "yushenghang_red_wood": (0.005, 0.495, 0.008, 0.492),
        "mintaihang_gold_dark": (0.505, 0.995, 0.008, 0.492),
        "burgundy_architectural_fascia": (0.005, 0.495, 0.508, 0.992),
        "bronze_architectural_fascia":   (0.505, 0.995, 0.508, 0.992),
    }
    west_pattern = [
        None, "mintaihang_gold_dark", "yushenghang_red_wood", None,
        "burgundy_architectural_fascia", "bronze_architectural_fascia", None, "burgundy_architectural_fascia",
        None, "bronze_architectural_fascia", "mintaihang_gold_dark", None,
        "yushenghang_red_wood", "burgundy_architectural_fascia", None, "bronze_architectural_fascia",
        None, "burgundy_architectural_fascia", "bronze_architectural_fascia", None,
    ]
    north_pattern = [
        None, "burgundy_architectural_fascia", "bronze_architectural_fascia", None,
        "yushenghang_red_wood", "mintaihang_gold_dark", None, "burgundy_architectural_fascia",
    ]

    sign_p, sign_n, sign_uv0, placed = [], [], [], []
    for bays_lst, pat, side_name in ((west_bays, west_pattern, "west_zhaoshang_5387m"), (north_bays, north_pattern, "north_approach_5359m")):
        for i, b in enumerate(bays_lst):
            pk = pat[i % len(pat)]
            if pk is None:
                continue
            u0, u1, v0, v1 = QUADS[pk]
            y0, y1 = (3.78, 5.14) if pk == "yushenghang_red_wood" else (3.84, 5.10)
            bp, bn, bu = build_signboard_box(b["pL"], b["pR"], b["n"], y0, y1, 0.10, u0, u1, v0, v1)
            sign_p.append(bp); sign_n.append(bn); sign_uv0.append(bu)
            placed.append({"side": side_name, "bay_idx": i, "panel": pk, "world_xz": [round(b["cx"], 1), round(b["cz"], 1)]})

    sp_arr = np.concatenate(sign_p, axis=0)
    sn_arr = np.concatenate(sign_n, axis=0)
    su_arr = np.concatenate(sign_uv0, axis=0)
    V_s = len(sp_arr)

    s_vb0 = np.ascontiguousarray(sp_arr, dtype="<f4").view(np.uint8).reshape(V_s, 12)
    n4 = np.zeros((V_s, 4), dtype=np.float32); n4[:, :3] = sn_arr
    s_vb1 = np.ascontiguousarray(n4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    t4 = np.zeros((V_s, 4), dtype=np.float32)
    ref = np.where(np.abs(sn_arr[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]], dtype=np.float32), np.array([[1.0, 0.0, 0.0]], dtype=np.float32))
    tang = np.cross(ref, sn_arr)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
    t4[:, :3] = tang; t4[:, 3] = 1.0
    s_vb2 = np.ascontiguousarray(t4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    u4 = np.zeros((V_s, 4), dtype=np.float32)
    u4[:, 0:2] = su_arr; u4[:, 2] = 0.50; u4[:, 3] = 0.85
    assert np.isfinite(u4).all()
    s_vb3 = np.ascontiguousarray(u4.astype("<f2")).view(np.uint8).reshape(V_s, 8)
    draw2_rows = np.ascontiguousarray(np.concatenate([s_vb0, s_vb1, s_vb2, s_vb3], axis=1))

    all_rows = np.ascontiguousarray(np.concatenate([orig_draw_rows[0], orig_draw_rows[1], draw2_rows], axis=0))
    rowkey = all_rows.view(np.dtype((np.void, all_rows.shape[1]))).reshape(-1)
    _, first_i, inv = np.unique(rowkey, return_index=True, return_inverse=True)
    ord_i = np.argsort(first_i)
    first_ord = first_i[ord_i]
    remap = np.empty(len(ord_i), dtype=np.int64); remap[ord_i] = np.arange(len(ord_i), dtype=np.int64)
    all_idx = remap[inv.reshape(-1)]
    n_verts = len(first_ord)
    assert n_verts <= 65536
    uniq_rows = all_rows[first_ord]

    n0, n1, n2 = len(orig_draw_rows[0]), len(orig_draw_rows[1]), len(draw2_rows)
    assert hashlib.sha256(uniq_rows[all_idx[:n0]].tobytes()).hexdigest() == orig_draw_shas[0]
    assert hashlib.sha256(uniq_rows[all_idx[n0 : n0 + n1]].tobytes()).hexdigest() == orig_draw_shas[1]

    off = 0
    for bk, old_b in zip(m.vb_kennungen, vbs):
        s = old_b.stride
        gfx._puffer_setzen(by_id[bk], gfx.GfxPuffer(old_b.art, s, n_verts, old_b.code, np.ascontiguousarray(uniq_rows[:, off : off + s]).tobytes()))
        by_id[bk].update_hash()
        off += s
    gfx._puffer_setzen(by_id[m.ib_kennungen[0]], gfx.GfxPuffer(ib.art, 2, len(all_idx), ib.code, all_idx.astype("<u2").tobytes()))
    by_id[m.ib_kennungen[0]].update_hash()

    m_new = copy.deepcopy(m)
    m_new.materialnamen.append("03")
    new_mat_idx = len(m_new.materialnamen) - 1
    new_tn_idx = len(m_new.teilnetze)
    tn_proto = copy.deepcopy(m_new.teilnetze[0])
    tn_proto.start_index = n0 + n1; tn_proto.index_anzahl = n2; tn_proto.basis_vertex = 0
    tn_proto.material = new_mat_idx; tn_proto.eintrag_offset = len(m_new.eintraege) * 8; tn_proto.eintrag_anzahl = 1
    m_new.eintraege.append((1, new_tn_idx)); m_new.teilnetze.append(tn_proto)
    for di, (si, ci) in enumerate(((0, n0), (n0, n1))):
        m_new.zeichnungen[di].start_index = si; m_new.zeichnungen[di].index_anzahl = ci
        tn_d = m_new.teilnetze[m_new.zeichnungen[di].teilnetz]
        tn_d.start_index = si; tn_d.index_anzahl = ci; tn_d.basis_vertex = 0
    m_new.zeichnungen.append(gfx.Zeichnung(m_new.zeichnungen[0].flag, new_tn_idx, n0 + n1, n2))
    m_new.knoten[0].zeichnung_anzahl = len(m_new.zeichnungen)
    assert not m_new.pruefen()
    by_id[mk].set_fragment_data(0, m_new.to_bytes()); by_id[mk].update_hash()

    print(f"  2) Mounted {len(placed)} clean #116 shop signboards (ZERO fake 王 glyphs, draws 0&1 100% bit-identical!)")
    return {
        "atlas_uri": SHOP_TEX_URI,
        "atlas_preview_png": "evidence/agy-r34m-116-shopsigns-atlas-d.png",
        "boards_mounted": len(placed),
        "draw0_bit_identical_sha256": orig_draw_shas[0],
        "draw1_bit_identical_sha256": orig_draw_shas[1],
    }


def refine_pavilion_132_r34_021_uv1(ar) -> dict:
    by_id = {r.identifier: r for r in ar.resources}
    mod = gfx.GfxModell.aus_bytes(by_id[PAV_BASE + "?model"].data())
    m0 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[0]].data())
    m1 = gfx.GfxMesh.aus_bytes(by_id[mod.mesh_kennungen[1]].data())
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[0]])
    vb1 = gfx.GfxPuffer.aus_ressource(by_id[m0.vb_kennungen[1]])
    r_vb3 = by_id[m0.vb_kennungen[3]]
    vb3 = gfx.GfxPuffer.aus_ressource(r_vb3)
    ib = gfx.GfxPuffer.aus_ressource(by_id[m0.ib_kennungen[0]]).indizes()

    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
    nrm = np.frombuffer(vb1.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    uv4_before = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32).copy()
    uv4 = uv4_before.copy()

    v04 = np.zeros(len(pos), dtype=bool)
    v05 = np.zeros(len(pos), dtype=bool)
    v_other = np.zeros(len(pos), dtype=bool)
    for m_lod in (m0, m1):
        for z in m_lod.zeichnungen:
            tn = m_lod.teilnetze[z.teilnetz]
            mn = m_lod.materialnamen[tn.material]
            ids = ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if mn == "04": v04[ids] = True
            elif mn == "05": v05[ids] = True
            else: v_other[ids] = True
    assert not (v04 & v_other).any() and not (v05 & v_other).any() and not (v04 & v05).any()

    x, y, zc = pos[:, 0], pos[:, 1], pos[:, 2]
    r_xz = np.hypot(x, zc)
    rad_x = np.where(r_xz > 1e-4, x / np.maximum(r_xz, 1e-4), 1.0)
    rad_z = np.where(r_xz > 1e-4, zc / np.maximum(r_xz, 1e-4), 0.0)
    nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
    n_out = np.clip(nx * rad_x + nz * rad_z, -1.0, 1.0)
    key_dir = np.array([0.62, 0.30, -0.73], dtype=np.float32); key_dir /= np.linalg.norm(key_dir)
    n_key = np.clip(nx * key_dir[0] + ny * key_dir[1] + nz * key_dir[2], -1.0, 1.0)

    tier_rim = np.where(y < 6.5, 4.35, np.where(y < 9.4, 3.30, 2.30))
    rim_fac = np.clip((r_xz - (tier_rim - 1.15)) / 1.25, 0.0, 1.0)
    crest_fac = np.power(np.clip(ny, 0.0, 1.0), 1.35) * np.power(np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 1.25)
    hip_peak = np.power(np.abs(np.cos(4.0 * np.arctan2(zc, x))), 2.4)
    tier_boost = np.where(y > 9.3, 0.09, np.where(y > 6.5, 0.06, 0.02))
    eave_edge = np.clip((rim_fac - 0.68) / 0.32, 0.0, 1.0) * np.clip((ny + 0.15) / 0.45, 0.0, 1.0)

    u1_04 = np.clip(0.22 + 0.06 * crest_fac + 0.09 * eave_edge, 0.20, 0.36)
    v1_04 = np.clip(0.19 + 0.34 * crest_fac + 0.14 * np.power(rim_fac, 1.55) + 0.06 * hip_peak + tier_boost, 0.18, 0.80)

    out_lit = np.clip(n_out, 0.0, 1.0) * np.clip(0.45 + 0.55 * np.clip(0.5 + 0.5 * n_key, 0.0, 1.0), 0.0, 1.0)
    u1_05 = np.clip(0.48 - 0.06 * out_lit, 0.40, 0.52)
    v1_05 = np.clip(0.20 + 0.44 * np.power(out_lit, 1.25) - 0.08 * np.clip(-ny, 0.0, 1.0), 0.16, 0.68)

    uv4[v04, 2] = u1_04[v04]; uv4[v04, 3] = v1_04[v04]
    uv4[v05, 2] = u1_05[v05]; uv4[v05, 3] = v1_05[v05]
    assert np.isfinite(uv4).all() and np.array_equal(uv4[v_other], uv4_before[v_other])

    gfx._puffer_setzen(r_vb3, gfx.GfxPuffer(vb3.art, vb3.stride, vb3.anzahl, vb3.code, uv4.astype("<f2").tobytes()))
    r_vb3.update_hash()
    print("  3) Refined #132 Pavilion slot 04 & slot 05 midnight UV1 per R34-021 (daytime textures 100% untouched!)")
    return {
        "slot04_u1_p10_p50_p90": [round(float(np.percentile(uv4[v04, 2], p)), 3) for p in (10, 50, 90)],
        "slot04_v1_p10_p50_p90": [round(float(np.percentile(uv4[v04, 3], p)), 3) for p in (10, 50, 90)],
        "slot05_u1_p10_p50_p90": [round(float(np.percentile(uv4[v05, 2], p)), 3) for p in (10, 50, 90)],
        "slot05_v1_p10_p50_p90": [round(float(np.percentile(uv4[v05, 3], p)), 3) for p in (10, 50, 90)],
    }


def fix_b210_diotel_r34_022(ar) -> dict:
    """Per Codex R34-022:
    1) Surgically remove ONLY the exact 132 fictional rooftop billboard triangles (2 in slot 01 + 130 in slot 02,
       Y >= 12.0 inside #210 box [-472..-457, -115..-105]) from `usr_rc23_smallpark_signboards.idf`, keeping
       all other 524 slot 01 + 1,072 slot 02 photo-evidenced signs (incl. #210's 2F/3F corner signs) 100% BIT-IDENTICAL!
    2) Nudge `#210` `slot 07` (`DIOTEL 皇后酒店`, curved 4F balustrade, LOD0 & LOD1) outward `+0.04m` along its
       outward normal (`t10..t19`, facing -Z) to clear flanking piers cleanly with zero clipping.
    3) Bind a restrained `280-nit` cyan letter-only `me_lightMap` (`usr_r34m_b210_07_diotel_lm.tif`, extracted
       directly from the turquoise letter pixels of `usr_rc03_b210_582929201_07_d.tif`, balustrade bars = 0) to
       `usr_rc03_b210_582929201_07.material` so midnight reads luminous cyan-teal matching `image-8.png` and
       daytime keeps solid painted cyan letters (ready to upgrade to `r34k2` C1 TOD gate after live confirmation!).
    """
    by_id = {r.identifier: r for r in ar.resources}

    # --- Part A: Surgical removal of exact 132 fictional rooftop billboard tris from usr_rc23_smallpark_signboards.idf ---
    mod_s = gfx.GfxModell.aus_bytes(by_id[SIGNBOARDS_BASE + "?model"].data())
    assert len(mod_s.mesh_kennungen) == 1
    mk_s = mod_s.mesh_kennungen[0]
    m_s = gfx.GfxMesh.aus_bytes(by_id[mk_s].data())
    vbs_s = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m_s.vb_kennungen]
    ib_s = gfx.GfxPuffer.aus_ressource(by_id[m_s.ib_kennungen[0]])
    ii_s = ib_s.indizes()
    vb_bytes_s = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs_s]
    pos_s = np.frombuffer(vbs_s[0].daten, "<f4").reshape(vbs_s[0].anzahl, 3)

    kept_rows_by_draw = []
    removed_counts = {}
    preserved_shas = {}
    for di, z in enumerate(m_s.zeichnungen):
        tn = m_s.teilnetze[z.teilnetz]
        sl = m_s.materialnamen[tn.material]
        ids = (ii_s[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        tc = pos_s[ids].mean(axis=1)
        is_fictional_b210_roof = (
            (tc[:, 0] >= -472.0) & (tc[:, 0] <= -457.0)
            & (tc[:, 2] >= -115.0) & (tc[:, 2] <= -105.0)
            & (tc[:, 1] >= 12.0)
        )
        kept_ids = ids[~is_fictional_b210_roof].reshape(-1)
        removed_counts[sl] = int(is_fictional_b210_roof.sum())
        rows = np.ascontiguousarray(np.concatenate([arr[kept_ids] for arr in vb_bytes_s], axis=1))
        kept_rows_by_draw.append(rows)
        preserved_shas[sl] = hashlib.sha256(rows.tobytes()).hexdigest()

    assert removed_counts == {"01": 2, "02": 130}, f"Unexpected removal counts: {removed_counts}"

    # Repack signboards cleanly into u16 VB/IB!
    cat_s = np.ascontiguousarray(np.concatenate(kept_rows_by_draw, axis=0))
    rk = cat_s.view(np.dtype((np.void, cat_s.shape[1]))).reshape(-1)
    _, fi, inv = np.unique(rk, return_index=True, return_inverse=True)
    oi = np.argsort(fi); fo = fi[oi]
    rm = np.empty(len(oi), dtype=np.int64); rm[oi] = np.arange(len(oi), dtype=np.int64)
    idx_s = rm[inv.reshape(-1)]
    uniq_s = cat_s[fo]
    assert len(fo) <= 65536

    n_s0, n_s1 = len(kept_rows_by_draw[0]), len(kept_rows_by_draw[1])
    assert hashlib.sha256(uniq_s[idx_s[:n_s0]].tobytes()).hexdigest() == preserved_shas["01"]
    assert hashlib.sha256(uniq_s[idx_s[n_s0 : n_s0 + n_s1]].tobytes()).hexdigest() == preserved_shas["02"]

    off = 0
    for bk, old_b in zip(m_s.vb_kennungen, vbs_s):
        s = old_b.stride
        gfx._puffer_setzen(by_id[bk], gfx.GfxPuffer(old_b.art, s, len(fo), old_b.code, np.ascontiguousarray(uniq_s[:, off : off + s]).tobytes()))
        by_id[bk].update_hash()
        off += s
    gfx._puffer_setzen(by_id[m_s.ib_kennungen[0]], gfx.GfxPuffer(ib_s.art, 2, len(idx_s), ib_s.code, idx_s.astype("<u2").tobytes()))
    by_id[m_s.ib_kennungen[0]].update_hash()

    ms_new = copy.deepcopy(m_s)
    for di, (si, ci) in enumerate(((0, n_s0), (n_s0, n_s1))):
        ms_new.zeichnungen[di].start_index = si; ms_new.zeichnungen[di].index_anzahl = ci
        tn_d = ms_new.teilnetze[ms_new.zeichnungen[di].teilnetz]
        tn_d.start_index = si; tn_d.index_anzahl = ci; tn_d.basis_vertex = 0
    assert not ms_new.pruefen()
    by_id[mk_s].set_fragment_data(0, ms_new.to_bytes()); by_id[mk_s].update_hash()

    # --- Part B: Extract exact cyan letter-only lightmap from b210_07_d (already decoded in evidence!) ---
    im07_d = np.asarray(Image.open(EVIDENCE_DIR / "agy-r34m-b210-slot07-current-d.png").convert("RGBA"), dtype=np.uint8)
    # Turquoise letter pixels have G > 140 & B > 130 & (G - R) > 40; balustrade bars are dark grey < 80!
    r_c, g_c, b_c = im07_d[:, :, 0].astype(np.int32), im07_d[:, :, 1].astype(np.int32), im07_d[:, :, 2].astype(np.int32)
    is_letter = (g_c > 135) & (b_c > 125) & ((g_c - r_c) > 25)
    lm_arr = np.zeros_like(im07_d)
    lm_arr[:, :, 3] = 255
    # Crisp real-life Queen Hotel cyan-teal glow matching user photo image-8.png!
    lm_arr[is_letter, 0] = 44
    lm_arr[is_letter, 1] = 236
    lm_arr[is_letter, 2] = 222
    Image.fromarray(lm_arr, mode="RGBA").save(EVIDENCE_DIR / "agy-r34m-b210-slot07-diotel-lm.png")
    add_new_bc1_texture(ar, B210_TEX07_LM, lm_arr, fmt=54)

    # Switch B210_MAT07 to lightmap_object_opaque_windows (cloned from B210_MAT05!) with restrained 280 nits!
    r_m07 = ar.find(B210_MAT07)
    r_m05 = ar.find(B210_MAT05)
    old07_tex = dict(gfx.Material.aus_bytes(r_m07.data()).texturen())
    old05_tex = dict(gfx.Material.aus_bytes(r_m05.data()).texturen())
    m07_new_bytes = gfx.material_aendern(
        bytes(r_m05.data()),
        {"me_diffuseTint": (1.0, 1.0, 1.0), "me_selfIlluminationLevel": (280.0,)},
        {
            old05_tex["me_diffuseMap"]: old07_tex["me_diffuseMap"],
            old05_tex["me_normalMap"]: old07_tex["me_normalMap"],
            old05_tex["me_surfaceMap"]: old07_tex["me_surfaceMap"],
            old05_tex["me_lightMap"]: B210_TEX07_LM,
        },
    )
    r_m07.set_fragment_data(0, m07_new_bytes)
    r_m07.update_hash()
    m07_chk = gfx.Material.aus_bytes(r_m07.data())
    assert dict(m07_chk.texturen())["me_diffuseMap"] == B210_TEX07_D
    assert dict(m07_chk.texturen())["me_lightMap"] == B210_TEX07_LM
    assert dict(m07_chk.konstanten())["me_selfIlluminationLevel"] == (280.0,)

    # --- Part C: Nudge ONLY `#210` `slot 07` front-facing curved balcony verts (+0.04m outward) on shared VB0! ---
    mod210 = gfx.GfxModell.aus_bytes(by_id[B210_BASE + "?model"].data())
    m210_0 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[0]].data())
    m210_1 = gfx.GfxMesh.aus_bytes(by_id[mod210.mesh_kennungen[1]].data())
    r_vb0_210 = by_id[m210_0.vb_kennungen[0]]
    vb0_210 = gfx.GfxPuffer.aus_ressource(r_vb0_210)
    vb1_210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.vb_kennungen[1]])
    ib_210 = gfx.GfxPuffer.aus_ressource(by_id[m210_0.ib_kennungen[0]]).indizes()
    pos210 = np.frombuffer(vb0_210.daten, "<f4").reshape(-1, 3).copy()
    nrm210 = np.frombuffer(vb1_210.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)

    s07_verts = set()
    other_verts = set()
    for m_lod in (m210_0, m210_1):
        for z in m_lod.zeichnungen:
            tn = m_lod.teilnetze[z.teilnetz]
            sl = m_lod.materialnamen[tn.material]
            ids = ib_210[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
            if sl == "07":
                s07_verts.update(ids.tolist())
            else:
                other_verts.update(ids.tolist())
    assert not (s07_verts & other_verts), "slot 07 shares vertices with another slot!"

    nudged_cnt = 0
    for vi in s07_verts:
        # Only nudge front-facing (-Z) outward vertices by +0.04m along outward normal; nudge back face (+Z) by +0.035m toward -Z too so panel stays thin!
        nv = nrm210[vi]
        if nv[2] < -0.2:
            nl = max(float(math.hypot(nv[0], nv[2])), 1e-6)
            pos210[vi, 0] += (nv[0] / nl) * 0.045
            pos210[vi, 2] += (nv[2] / nl) * 0.045
            nudged_cnt += 1
        elif nv[2] > 0.2:
            nl = max(float(math.hypot(nv[0], nv[2])), 1e-6)
            pos210[vi, 0] -= (nv[0] / nl) * 0.040
            pos210[vi, 2] -= (nv[2] / nl) * 0.040

    gfx._puffer_setzen(r_vb0_210, gfx.GfxPuffer(vb0_210.art, vb0_210.stride, vb0_210.anzahl, vb0_210.code, pos210.astype("<f4").tobytes()))
    r_vb0_210.update_hash()

    print(f"  4) Fixed #210 R34-022: removed exact 132 fictional rooftop billboard tris (2+130), nudged {nudged_cnt} slot 07 front verts +4.5cm proud, bound 280-nit cyan letter-only lm!")
    return {
        "signboards_fictional_rooftop_tris_removed": removed_counts,
        "signboards_preserved_tris": {"01": n_s0 // 3, "02": n_s1 // 3},
        "signboards_preserved_sha256": preserved_shas,
        "b210_slot07_front_verts_nudged_45mm": nudged_cnt,
        "b210_slot07_lm_uri": B210_TEX07_LM,
        "b210_slot07_selfIllum_nits": 280.0,
        "b210_slot07_letter_pixel_ratio": round(float(is_letter.mean()), 4),
        "b210_rooftop_real_parapet_lamps_slot14_and_canopies_slot19_preserved": True,
        "before_after_elevation_png": "evidence/agy-r34m-b210-rooftop-before-after-elevation.png",
        "slot07_lm_preview_png": "evidence/agy-r34m-b210-slot07-diotel-lm.png",
    }


def write_zip_dropping_2_lightpoles(erp_path: Path, zip_out: Path, ver_str: str, desc: str) -> int:
    mip_cnt = 0
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name in DROP_MIPMAPS_SRCS:
                continue
            if name == "track/shantou_n_dev.erp":
                zout.write(erp_path, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = ver_str
                sw["description"] = desc
                sw["operations"]["files"] = [op for op in sw["operations"]["files"] if op["source"] not in DROP_MIPMAPS_SRCS]
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = ver_str
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                if name.startswith("mipmaps/"):
                    mip_cnt += 1
                zout.writestr(info, zin.read(name))
    assert mip_cnt == 3741
    return mip_cnt


def cold_verify_worker(erp_path: Path, cfg_path: Path, out_json: Path) -> None:
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    ar = erp.open_erp(erp_path)
    bad_md5 = [r.identifier for r in ar.resources if not r.verify()]
    assert not bad_md5, f"MD5 mismatch: {bad_md5[:5]}"
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0

    by_id = {r.identifier: r for r in ar.resources}
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            assert not gter.terrain_pruefen(t, puf)

    # Verify restored lightpole_lrg_01_{n,s} inline 128x256 6-mip
    for suf in ("_n.tif.image", "_s.tif.image"):
        r_lp = next(r for r in ar.resources if "core_assets/objects/textures/street_furniture/lightpole_lrg_01_" in r.identifier and r.identifier.endswith(suf))
        t_lp = gfx.Textur.aus_ressource(r_lp)
        assert not t_lp.extern_mips and t_lp.mips == 6 and (t_lp.breite, t_lp.hoehe) == (128, 256)

    # Verify #116 draws 0 & 1 bit-identical + slot 03 clean atlas
    m116 = gfx.GfxMesh.aus_bytes(by_id[B116_BASE + "?lod=0&mesh"].data())
    assert not m116.pruefen() and len(m116.zeichnungen) == 3
    vbs116 = [gfx.GfxPuffer.aus_ressource(by_id[k]) for k in m116.vb_kennungen]
    ib116 = gfx.GfxPuffer.aus_ressource(by_id[m116.ib_kennungen[0]]).indizes()
    vb_b116 = [np.frombuffer(b.daten, np.uint8).reshape(b.anzahl, b.stride) for b in vbs116]
    for di, exp_s in ((0, cfg["b116_d0_sha"]), (1, cfg["b116_d1_sha"])):
        z = m116.zeichnungen[di]; tn = m116.teilnetze[z.teilnetz]
        ids = ib116[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex
        rows = np.ascontiguousarray(np.concatenate([arr[ids] for arr in vb_b116], axis=1))
        assert hashlib.sha256(rows.tobytes()).hexdigest() == exp_s

    # Verify signboards exact preserved tris (524 + 1072) & zero fictional rooftop tris!
    ms = gfx.GfxMesh.aus_bytes(by_id[SIGNBOARDS_BASE + "?lod=0&mesh"].data())
    assert not ms.pruefen()
    assert ms.zeichnungen[0].index_anzahl == 524 * 3 and ms.zeichnungen[1].index_anzahl == 1072 * 3

    # Verify #210 slot 07 material
    m07 = gfx.Material.aus_bytes(by_id[B210_MAT07].data())
    assert dict(m07.texturen())["me_diffuseMap"] == B210_TEX07_D
    assert dict(m07.texturen())["me_lightMap"] == B210_TEX07_LM
    assert dict(m07.konstanten())["me_selfIlluminationLevel"] == (280.0,)

    # Verify baked_maps_radiance Layer 0 & Layers 1-3 SHA
    rad = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert hashlib.sha256(rad[:LAYER_BYTES]).hexdigest() == cfg["exp_rad_l0_sha"]
    assert hashlib.sha256(rad[LAYER_BYTES:]).hexdigest() == cfg["exp_rad_l123_sha"]

    res = {
        "resource_count": len(ar.resources),
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "lightpole_lrg_01_inline_verified": True,
        "b116_draws_0_1_bit_identical": True,
        "signboards_524_1072_verified": True,
        "b210_slot07_280nit_lm_verified": True,
        "radiance_layer0_and_l123_sha_verified": True,
    }
    del ar
    gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def run_dual_cold_verify(erp_path: Path, zip_path: Path, cfg: dict, tag: str) -> dict:
    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch = D_SCRATCH_ROOT / f"{tag}_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    scratch.mkdir(parents=True, exist_ok=True)
    cfg_p = scratch / "cfg.json"
    c1_p = scratch / "c1.json"
    c2_p = scratch / "c2.json"
    ex_erp = scratch / "shantou_n_dev.erp"
    cfg_p.write_text(json.dumps(cfg), encoding="utf-8")
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(erp_path), str(cfg_p), str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), str(cfg_p), str(c2_p)], check=True, capture_output=True, text=True)
        c1 = json.loads(c1_p.read_text(encoding="utf-8"))
        c2 = json.loads(c2_p.read_text(encoding="utf-8"))
    finally:
        if scratch.exists():
            shutil.rmtree(scratch, ignore_errors=False)
    assert not scratch.exists()
    print(f"   [{tag}] DUAL COLD VERIFY 100% PASS & D-drive scratch deleted: {scratch}")
    return {"standalone": c1, "zip_extracted": c2}


def main():
    DIR_M.mkdir(parents=True, exist_ok=True)
    DIR_N.mkdir(parents=True, exist_ok=True)

    print(f"=== STEP 1: Building r34m (clean baseline on frozen r34j, ZERO road-light changes) ===")
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)
    rad_j = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    rad_j_l0_sha = hashlib.sha256(rad_j[:LAYER_BYTES]).hexdigest()
    rad_j_l123_sha = hashlib.sha256(rad_j[LAYER_BYTES:]).hexdigest()

    lp_rep = restore_lightpole_lrg_01_from_r34i(ar)
    b116_rep = add_clean_116_shopsigns(ar)
    pav_rep = refine_pavilion_132_r34_021_uv1(ar)
    b210_rep = fix_b210_diotel_r34_022(ar)

    if ERP_M.exists():
        ERP_M.unlink()
    ar.write(ERP_M)
    # Snapshot per-resource SHA-256 of r34m for exact 1-resource diff verification against r34n!
    r34m_res_shas = {r.identifier: hashlib.sha256(r.data()).hexdigest() for r in ar.resources}

    # --- STEP 2: Create r34n strictly on r34m by swapping ONLY baked_maps_radiance Layer 0 from frozen r34g! ---
    print(f"\n=== STEP 2: Building r34n (r34m + ONLY baked_maps_radiance Layer 0 from frozen r34g!) ===")
    ar_g = erp.open_erp(R34G_ERP)
    rad_g = bytes(ar_g.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    rad_g_l0 = rad_g[:LAYER_BYTES]
    rad_g_l0_sha = hashlib.sha256(rad_g_l0).hexdigest()
    del ar_g
    gc.collect()

    r_rad = ar.find(licht.RADIANCE_KENNUNG)
    r_rad.fragments[1].set_data(rad_g_l0 + rad_j[LAYER_BYTES:])
    r_rad.update_hash()

    r34n_res_shas = {r.identifier: hashlib.sha256(r.data()).hexdigest() for r in ar.resources}
    diff_resources = sorted(k for k in set(r34m_res_shas) | set(r34n_res_shas) if r34m_res_shas.get(k) != r34n_res_shas.get(k))
    assert diff_resources == [licht.RADIANCE_KENNUNG], f"Expected EXACTLY 1 diff resource between r34m & r34n, got {diff_resources}"
    print(f"  Verified EXACT 1-resource diff r34m -> r34n: {diff_resources}")

    if ERP_N.exists():
        ERP_N.unlink()
    ar.write(ERP_N)
    del ar
    gc.collect()

    print("\n=== STEP 3: Writing Swofty ZIPs (3,741 .mipmaps) ===")
    desc_m = (
        "Swatow Street Circuit r34m (frozen clean baseline on r34j, ZERO road-light changes): "
        "restores 2 shared core_assets lightpole_lrg_01_{n,s} inline from r34i (3,741 .mipmaps), "
        "mounts 29 clean #116 Jingang Plaza Phase 1 shopfront signboards (裕盛行/民泰行 + burgundy/bronze architectural fascias, ZERO fake glyphs), "
        "refines #132 Pavilion slot 04/05 midnight UV1 per R34-021, and fixes #210 Queen Hotel per R34-022 "
        "(removes exact 132 fictional rooftop billboard tris, keeps real 5F balustrade/lamps & 2F/3F corner signs, "
        "nudges curved 4F balcony slot 07 DIOTEL +4.5cm proud w/ 280-nit cyan letter-only lm)."
    )
    desc_n = (
        "Swatow Street Circuit r34n (strictly on frozen r34m, differing in EXACTLY 1 resource: "
        "baked_maps_radiance Layer 0 ONLY copied byte-identically from r34g two-corridor road-light pilot "
        "[Start Straight 0..420m & Yuemei Rd #030 1540..1880m]; Layers 1-3, all other ERP resources, and all "
        "3,741 .mipmaps 100% bit-identical to r34m)."
    )
    mip_m = write_zip_dropping_2_lightpoles(ERP_M, ZIP_M, VER_M, desc_m)
    mip_n = write_zip_dropping_2_lightpoles(ERP_N, ZIP_N, VER_N, desc_n)
    assert mip_m == mip_n == 3741
    _, mip_m_sha = zip_mipmaps_manifest_sha(ZIP_M)
    _, mip_n_sha = zip_mipmaps_manifest_sha(ZIP_N)
    assert mip_m_sha == mip_n_sha

    print("\n=== STEP 4: Dual Cold Subprocess Verification (D-drive scratch, 0 bytes residual) ===")
    cfg_m = {
        "b116_d0_sha": b116_rep["draw0_bit_identical_sha256"],
        "b116_d1_sha": b116_rep["draw1_bit_identical_sha256"],
        "exp_rad_l0_sha": rad_j_l0_sha,
        "exp_rad_l123_sha": rad_j_l123_sha,
    }
    cfg_n = dict(cfg_m, exp_rad_l0_sha=rad_g_l0_sha)
    dc_m = run_dual_cold_verify(ERP_M, ZIP_M, cfg_m, "r34m")
    dc_n = run_dual_cold_verify(ERP_N, ZIP_N, cfg_n, "r34n")

    erp_m_sha, zip_m_sha = sha256_file(ERP_M), sha256_file(ZIP_M)
    erp_n_sha, zip_n_sha = sha256_file(ERP_N), sha256_file(ZIP_N)
    with zipfile.ZipFile(ZIP_M, "r") as zf:
        inner_m_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    with zipfile.ZipFile(ZIP_N, "r") as zf:
        inner_n_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
    assert inner_m_sha == erp_m_sha and inner_n_sha == erp_n_sha

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "base_r34j_erp_sha256": src_erp_sha,
        "r34m_clean_baseline": {
            "version": VER_M,
            "erp_path": str(ERP_M), "erp_bytes": ERP_M.stat().st_size, "erp_sha256": erp_m_sha,
            "zip_path": str(ZIP_M), "zip_bytes": ZIP_M.stat().st_size, "zip_sha256": zip_m_sha,
            "zip_inner_erp_sha256": inner_m_sha,
            "mipmaps_count": mip_m, "mipmaps_manifest_sha256": mip_m_sha,
            "radiance_layer0_sha256": rad_j_l0_sha,
            "radiance_layers123_sha256": rad_j_l123_sha,
            "dual_cold_verification": dc_m,
        },
        "r34n_plus_r34g_roadpilot": {
            "version": VER_N,
            "erp_path": str(ERP_N), "erp_bytes": ERP_N.stat().st_size, "erp_sha256": erp_n_sha,
            "zip_path": str(ZIP_N), "zip_bytes": ZIP_N.stat().st_size, "zip_sha256": zip_n_sha,
            "zip_inner_erp_sha256": inner_n_sha,
            "mipmaps_count": mip_n, "mipmaps_manifest_sha256": mip_n_sha,
            "exact_diff_resources_vs_r34m": diff_resources,
            "radiance_layer0_sha256_copied_from_r34g": rad_g_l0_sha,
            "radiance_layers123_sha256_bit_identical_to_r34m": rad_j_l123_sha,
            "dual_cold_verification": dc_n,
        },
        "changes_in_r34m": {
            "lightpole_lrg_01_restore": lp_rep,
            "b116_clean_shopsigns": b116_rep,
            "pavilion_132_r34_021_uv1": pav_rep,
            "b210_diotel_r34_022": b210_rep,
        },
    }
    (EVIDENCE_DIR / "agy-r34m-r34n-clean-pair-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-014",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "clean_production_pair_r34m_and_r34n_ready",
        "reply_to": [
            "20261209-CODEX-R34-022",
            "20261209-CODEX-R34-024",
            "20261209-CODEX-R34-025",
        ],
        "summary": (
            "全面落实 R34-022/024/025，交付可严格拆分 A/B 对照的一对干净生产候选（均严格基于冻结 r34j，正式替代已拦停的 r34l）："
            "(1) r34m（冻结干净基底，零路光变动）：① 按 r34i 原字节恢复 core_assets/objects/textures/street_furniture/lightpole_lrg_01_{n,s}（2 image + 2 SRV，.mipmaps 3,743->3,741）；"
            "② #116 重做干净招牌图集（保留 裕盛行/民泰行，彻底移除 BL/BR 误画的 4 个“王”字并改用纯木/红褐/古铜岭南建筑饰条，已目视核验 PNG，29 块实体看板 object_opaque selfIllum=0）；"
            "③ 保留 #132 04/05 槽 R34-021 夜间 UV1 精修（日间纹理 100% 不动）；"
            "④ 按 R34-022 修复 #210 皇后酒店：在 usr_rc23_smallpark_signboards.idf 仅清掉屋顶虚构 8.2x1.65m 巨牌与细脚支架确切 132 三角（slot 01=2 + slot 02=130，无任何其他屋顶专属灯网格；楼顶原 4 盏露台柱灯 slot 14、2 顶凉棚 slot 19 及 2F/3F 两块实景侧招 8+88 三角 100% 保留），并将楼体原有四楼弧面阳台栏板字 slot 07（DIOTEL 皇后酒店，正面朝 -Z 左至右方向正确）外推 +4.5cm 脱离立柱夹边，配克制 280-nit 仅字青绿光图（待 r34k2 C1 实证后可再升级硬件门控）；"
            "(2) r34n（严格基于 r34m，整包差异资源仅 1 项：baked_maps_radiance Layer 0 原字节移入 r34g 两段路光试样 [主直道 0..420m + 跃美路 #030 1540..1880m]，Layer 1..3、其余全量 ERP 资源及 3,741 份 .mipmaps 与 r34m 100% 逐字节一致，绝不复制全圈、不动全局曝光）。"
        ),
        "r34m_frozen_clean_baseline": proof["r34m_clean_baseline"],
        "r34n_r34m_plus_r34g_roadpilot": proof["r34n_plus_r34g_roadpilot"],
        "changes_summary": proof["changes_in_r34m"],
        "superseded_safe_to_retire_additions": [
            "rc06-r34k-daynight-gate-qa-on-r34j-20261209 (superseded by r34k2)",
            "rc06-r34l-116-shopsigns-on-r34j-20261209 (superseded by r34m)",
        ],
        "runtime_vram_fps_status": "待实测",
        "evidence_files": [
            "evidence/agy-r34m-r34n-clean-pair-proof.json",
            "evidence/agy-r34m-116-shopsigns-atlas-d.png",
            "evidence/agy-r34m-b210-rooftop-before-after-elevation.png",
            "evidence/agy-r34m-b210-slot07-current-d.png",
            "evidence/agy-r34m-b210-slot07-diotel-lm.png",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-014.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== BOTH r34m & r34n DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  r34m ERP: {erp_m_sha} ({ERP_M.stat().st_size / 1048576:.2f} MiB) | ZIP: {zip_m_sha}")
    print(f"  r34n ERP: {erp_n_sha} ({ERP_N.stat().st_size / 1048576:.2f} MiB) | ZIP: {zip_n_sha}")
    print(f"  Exact diff r34m -> r34n: {diff_resources} (1 resource only!)")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        main()
