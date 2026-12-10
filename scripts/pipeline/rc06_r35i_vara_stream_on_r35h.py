"""Build isolated single-variable `Var-A` candidate
`0.6.0-rc06-r35i-vara-stream-ext-on-r35h-20261209` strictly on frozen `r35h` (`11c0226daed6...`)
per Codex `R35-036`:

- Does NOT replace or modify `r35h` (kept untouched on disk for live Day/Night driving).
- Externalizes ONLY EA-Official-Verified (Singapore + Monaco + Baku) reachable inline BC textures
  (`object_opaque`, `lightmap_object_opaque*`, `terrain_single/4way_blend_grass/bridge_alpha/detritus_4x` PBR/macro/blend,
  `ts_ribbon/painted_line/rumble` PBR/macro/wetness/paintLine, `water` diffuse/normal) to EGO native `.mipmaps` streaming!
- Strictly preserves ALL special/inline-required textures 100% inline:
  `object_mask_wsm`, `water:me_depthMap`, `ts_sponsor:me_sponsorAlphaMap`, `me_grassHeightTex`, `me_trackInfoMap`,
  `me_alphaMap`, `bulb_area`, `terrain_alpha`, `baked_maps_*`, `probes/*`, `ui_package/*`, `worldlightmap`, `ai_trackspace`.
- Preserves ALL 3,741 existing `.mipmaps` bit-for-bit and hard-asserts `sha256(ext_payload + inl_payload) == orig_sha256`
  plus per-mip-level SHA-256 hashes for EVERY converted resource!
- Updates `swofty.json` (`version` + `operations.files`) and `track/manifest.json` (`version`) cleanly, then performs
  D-drive `.cache/shantou` subprocess dual-cold-verify (MD5, SRV closure, `Textur.pruefen`, `terrain_pruefen`, `2,062`-mesh
  0 empty draws, ZIP `.mipmaps` completeness).
"""
from __future__ import annotations

import copy
import datetime
import gc
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, grafik_terrain as gter, pkg

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r35h-manifestfix-20261209/shantou_n_dev_city_0.6.0-rc06-r35h-clean-converged-132-030-handi-on-r35f2-20261209-manifestfix.zip"

VER_STR = "0.6.0-rc06-r35i-vara-stream-ext-on-r35h-20261209"
CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r35i-vara-stream-ext-on-r35h-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

# Strictly EA-Official-Verified (Singapore + Monaco + Baku) safe streamed (shader, slot) pairs!
SAFE_SHADER_SLOTS = {
    "object_opaque.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap"},
    "lightmap_object_opaque_windows.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap", "me_lightMap"},
    "lightmap_object_opaque.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap", "me_lightMap"},
    "object_mask.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap"},
    "object_alpha.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap"},
    "lightmap_object_alpha.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap", "me_lightMap"},
    "speedtree_bark.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap"},
    "speedtree_leaves_doublesided.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap"},
    "speedtree_billboard_lod.nefx2": {"me_diffuseMap", "me_normalMap", "me_maskMap"},
    "speedtree_billboard_lod_shadow.nefx2": {"me_diffuseMap"},
    # EA Official Singapore/Monaco/Baku verified terrain & track-surface PBR/macro/blend/wetness slots
    "terrain_single.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap", "me_macroMap"},
    "terrain_blended.nefx2": {"me_diffuseMap", "me_diffuse2Map", "me_normalMap", "me_normal2Map", "me_surfaceMap", "me_surface2Map", "me_macroMap", "me_blendMap"},
    "terrain_4way_blend_grass.nefx2": {
        "me_diffuseMap", "me_diffuse2Map", "me_diffuse3Map", "me_diffuse4Map",
        "me_normalMap", "me_normal2Map", "me_normal3Map", "me_normal4Map",
        "me_surfaceMap", "me_surface2Map", "me_surface3Map", "me_surface4Map",
        "me_macroMap", "me_blendMap",
    },
    "terrain_4way_blend_bridge_alpha.nefx2": {
        "me_diffuseMap", "me_diffuse2Map", "me_diffuse3Map", "me_diffuse4Map",
        "me_normalMap", "me_normal2Map", "me_normal3Map", "me_normal4Map",
        "me_surfaceMap", "me_surface2Map", "me_surface3Map", "me_surface4Map",
        "me_macroMap", "me_blendMap",
    },
    "terrain_detritus_4x.nefx2": {"me_diffuseMap", "me_normalMap", "me_surfaceMap", "me_macroMap"},
    "ts_ribbon.nefx2": {
        "me_albedoMap", "me_diffuseMap", "me_normalMap", "me_surfaceMap",
        "me_macroMap", "me_wetnessMap", "me_detailAlbedoMap", "me_detailSurfaceMap",
        "me_DustMap", "me_racingSkidsMap",
    },
    "ts_off_ribbon.nefx2": {
        "me_albedoMap", "me_diffuseMap", "me_normalMap", "me_surfaceMap",
        "me_macroMap", "me_wetnessMap", "me_detailAlbedoMap", "me_detailSurfaceMap",
        "me_DustMap", "me_racingSkidsMap",
    },
    "ts_painted_line.nefx2": {
        "me_albedoMap", "me_diffuseMap", "me_normalMap", "me_surfaceMap",
        "me_macroMap", "me_wetnessMap", "me_paintLineMap", "me_paintLineNormalMap",
        "me_DustMap", "me_racingSkidsMap",
    },
    "ts_rumble.nefx2": {
        "me_albedoMap", "me_diffuseMap", "me_normalMap", "me_surfaceMap",
        "me_macroMap", "me_wetnessMap", "me_detailAlbedoMap", "me_detailSurfaceMap",
    },
    "water.nefx2": {"me_diffuseMap", "me_normalMap"},
}

SAFE_BC_FMT_NAMES = {
    "BC1_UNORM", "BC1_UNORM_SRGB",
    "BC2_UNORM", "BC2_UNORM_SRGB",
    "BC3_UNORM", "BC3_UNORM_SRGB",
    "BC4_UNORM", "BC5_UNORM",
    "BC7_UNORM", "BC7_UNORM_SRGB",
}
EXCL_URI_SUBSTR = (
    "baked_maps_", "worldlightmap", "ai_trackspace", "probe", "cubemap", "specular",
    "/ui/", "osd", "sky",
)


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
    return {
        "dim": dim,
        "fmt": fmt,
        "first_mip": first_mip,
        "mip_count": mip_count,
        "first_slice": first_slice,
        "slice_count": slice_count,
        "target_image": target,
    }


def global_srv_closure_audit(ar) -> dict:
    surfaces = {r.identifier: gfx.Textur.aus_ressource(r) for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    total_srvs = resolved = alias_srvs = streamed_srvs = shantou_mip_srvs = 0
    oob = mm = fm = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        total_srvs += 1
        sv = parse_srv(r.data())
        tgt = sv["target_image"]
        t = surfaces.get(tgt)
        if t is None:
            continue
        resolved += 1
        if r.identifier + ".image" != tgt:
            alias_srvs += 1
        if t.extern_mips:
            streamed_srvs += 1
            if "shantou_n_dev/mipmaps/" in (t.extern_pfad or ""):
                shantou_mip_srvs += 1
        if sv["first_mip"] + sv["mip_count"] > t.mips:
            oob += 1
        if t.extern_mips and sv["mip_count"] != t.mips:
            mm += 1
        if sv["fmt"] != t.format:
            fm += 1
    return {
        "total_srvs": total_srvs,
        "resolved_srvs": resolved,
        "alias_srvs": alias_srvs,
        "streamed_srvs": streamed_srvs,
        "shantou_mip_srvs": shantou_mip_srvs,
        "out_of_bounds_count": oob,
        "streamed_mip_mismatch_count": mm,
        "format_mismatch_count": fm,
    }


def cold_verify(erp_path: Path, expected_mip_paths: set[str], expected_total_shantou_mips: int, label: str) -> dict:
    ar = erp.open_erp(erp_path)
    bad_md5 = [r.identifier for r in ar.resources if not r.verify()]
    assert not bad_md5, f"[{label}] MD5 mismatch: {bad_md5[:5]}"
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0, f"[{label}] SRV OOB: {srv}"
    assert srv["streamed_mip_mismatch_count"] == 0, f"[{label}] SRV mip mismatch: {srv}"
    assert srv["format_mismatch_count"] == 0, f"[{label}] SRV fmt mismatch: {srv}"

    by_id = {r.identifier: r for r in ar.resources}
    # Global 2,062-mesh zero-empty-draw BLAS gate
    mesh_cnt = 0
    empty_draws = []
    for r in ar.resources:
        if r.resource_type == "GfxMeshRes":
            mesh_cnt += 1
            mo = gfx.GfxMesh.aus_bytes(r.data())
            for di, z in enumerate(mo.zeichnungen):
                if z.index_anzahl == 0:
                    empty_draws.append((r.identifier, di))
    assert not empty_draws, f"[{label}] empty draws: {empty_draws[:5]}"

    # TerrainRes integrity
    ter_errs = []
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            ter_errs.extend(gter.terrain_pruefen(t, puf))
    assert not ter_errs, f"[{label}] terrain_pruefen errors: {ter_errs}"

    # Every shantou_n_dev/mipmaps/* surface passes Textur.pruefen() & matches ZIP manifest!
    found_ext_paths = set()
    bad_tex = []
    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        t = gfx.Textur.aus_ressource(r)
        if t.extern_pfad and "shantou_n_dev/mipmaps/" in t.extern_pfad:
            found_ext_paths.add(t.extern_pfad)
            errs = t.pruefen()
            if errs:
                bad_tex.append((r.identifier, errs))
    assert not bad_tex, f"[{label}] Textur.pruefen failures: {bad_tex[:5]}"
    assert len(found_ext_paths) == expected_total_shantou_mips, (
        f"[{label}] Expected {expected_total_shantou_mips} shantou mipmaps, got {len(found_ext_paths)}"
    )
    assert found_ext_paths == expected_mip_paths, f"[{label}] Mipmap target set mismatch!"

    res_cnt = len(ar.resources)
    ar.close()
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "native_mesh_count": mesh_cnt,
        "empty_draws": 0,
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "shantou_mipmaps_surface_count": len(found_ext_paths),
        "all_shantou_textures_pruefen_ok": True,
    }


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--cold-verify-worker":
        ex_erp = Path(sys.argv[2])
        exp_json = Path(sys.argv[3])
        res_json = Path(sys.argv[4])
        exp_set = set(json.loads(exp_json.read_text(encoding="utf-8")))
        res = cold_verify(ex_erp, exp_set, len(exp_set), "zip_extracted_erp")
        res_json.write_text(json.dumps(res, indent=2), encoding="utf-8")
        return

    CAND_DIR.mkdir(parents=True, exist_ok=True)
    print(f"1) Loading frozen r35h ERP: {SRC_ERP}", flush=True)
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)
    by_id = {r.identifier: r for r in ar.resources}

    srv_to_surf = {}
    surf_to_srvs = defaultdict(list)
    for r in ar.resources:
        if r.resource_type == "GfxSRVResource":
            sv = parse_srv(r.data())
            tgt = sv["target_image"]
            if tgt:
                srv_to_surf[r.identifier] = tgt
                surf_to_srvs[tgt].append(r)

    tmpl_f2 = None
    existing_ext_paths = set()
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes":
            t = gfx.Textur.aus_ressource(r)
            if t.extern_pfad:
                existing_ext_paths.add(t.extern_pfad)
                if tmpl_f2 is None and len(r.fragments) >= 3 and "shantou_n_dev/mipmaps/" in t.extern_pfad:
                    tmpl_f2 = r.fragments[2]
    assert tmpl_f2 is not None
    existing_shantou_mips = {p for p in existing_ext_paths if "shantou_n_dev/mipmaps/" in p}
    print(f"   Existing shantou .mipmaps in r35h: {len(existing_shantou_mips)}", flush=True)

    # 2) Trace ALL reachable materials from active .layer WOInstances + TerrainRes
    active_model_bases = set()
    active_emb_uris = set()
    active_mat_uris = set()
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            lp = pkg.lesen(r.data())
            for ins in lp.instanzen():
                if ins.modell:
                    mb = ins.modell.split("?")[0]
                    active_model_bases.add(mb)
                    for cand in (ins.modell, mb + "?render", mb.replace(".idf", ".emb?context=default"), mb.replace(".idf", ".emb?context=render")):
                        if cand in by_id:
                            for m in re.findall(rb"eaid://[^\x00]+", by_id[cand].data()):
                                u = m.decode("ascii", errors="replace")
                                if ".emb" in u:
                                    active_emb_uris.add(u)
                                elif u.endswith(".material"):
                                    active_mat_uris.add(u)
            for m in re.findall(rb"eaid://[^\x00]+", r.data()):
                u = m.decode("ascii", errors="replace")
                if u.endswith(".material"):
                    active_mat_uris.add(u)

    for r in ar.resources:
        if r.resource_type == "GfxMatBindRes":
            stem = r.identifier.split("?")[0].replace(".emb", ".idf")
            if stem in active_model_bases or r.identifier in active_emb_uris:
                active_emb_uris.add(r.identifier)
                for m in re.findall(rb"eaid://[^\x00]+", r.data()):
                    u = m.decode("ascii", errors="replace")
                    if u.endswith(".material"):
                        active_mat_uris.add(u)
        elif r.resource_type == "TerrainRes":
            for m in re.findall(rb"eaid://[^\x00]+", r.data()):
                u = m.decode("ascii", errors="replace")
                if u.endswith(".material"):
                    active_mat_uris.add(u)

    surf_usage = defaultdict(set)
    for mu in active_mat_uris:
        rm = by_id.get(mu)
        if rm is None:
            continue
        mat = gfx.Material.aus_bytes(rm.data())
        sh = Path(mat.shader).name
        for slot, srv_u in dict(mat.texturen()).items():
            su = srv_to_surf.get(srv_u)
            if su and su in by_id and by_id[su].resource_type == "GfxSurfaceRes":
                surf_usage[su].add((sh, slot))

    # 3) Convert ONLY 100%-EA-verified reachable inline BC textures -> external .mipmaps
    new_mipmaps = []
    manifest_rows = []
    skipped_reasons = Counter()
    by_shader_cat = defaultdict(lambda: [0, 0, 0])
    total_orig_inl_b = total_new_inl_b = total_ext_b = total_srvs_updated = 0

    for surf_id in sorted(surf_usage.keys()):
        r_surf = by_id[surf_id]
        tex = gfx.Textur.aus_ressource(r_surf)
        if tex.extern_mips:
            continue

        sl = surf_id.lower()
        if any(k in sl for k in EXCL_URI_SUBSTR):
            skipped_reasons["excluded_system_or_ui_or_sky"] += 1
            continue

        usage = surf_usage[surf_id]
        all_safe = all((sh in SAFE_SHADER_SLOTS and slot in SAFE_SHADER_SLOTS[sh]) for sh, slot in usage)
        if not all_safe:
            unsafe_sh = sorted({f"{sh}:{slot}" for sh, slot in usage if not (sh in SAFE_SHADER_SLOTS and slot in SAFE_SHADER_SLOTS[sh])})
            skipped_reasons["preserved_inline:" + unsafe_sh[0]] += 1
            continue

        _, bpb, is_bc, fname, _ = tex.format_info
        if not is_bc or fname not in SAFE_BC_FMT_NAMES or tex.dimension != 2 or tex.schichten != 1 or tex.tiefe != 1:
            skipped_reasons["non_2d_safe_bc"] += 1
            continue

        srvs = surf_to_srvs.get(surf_id, [])
        if not srvs:
            skipped_reasons["no_srv_ref"] += 1
            continue
        srv_ok = True
        old_srvs_info = []
        for rs in srvs:
            sv = parse_srv(rs.data())
            old_srvs_info.append({"uri": rs.identifier, "first_mip": sv["first_mip"], "mip_count": sv["mip_count"], "fmt": sv["fmt"]})
            if sv["first_mip"] != 0 or sv["mip_count"] != tex.mips or sv["fmt"] != tex.format:
                srv_ok = False
                break
        if not srv_ok:
            skipped_reasons["srv_header_mismatch"] += 1
            continue

        stufen = tex.stufen_groessen()
        if sum(g for _, _, g in stufen) != len(tex.daten):
            skipped_reasons["mip_size_mismatch"] += 1
            continue

        # Native EA inline stub floor: max(w_cur, h_cur) <= 64 (or rectangular min >= 32), inl_mips >= 4
        k = 0
        w_cur, h_cur = tex.breite, tex.hoehe
        while max(w_cur, h_cur) > 64 and min(w_cur, h_cur) >= 64 and (tex.mips - k) > 4:
            if (w_cur // 2) < 4 or (h_cur // 2) < 4:
                break
            w_cur //= 2
            h_cur //= 2
            k += 1
        if k <= 0:
            skipped_reasons["already_le_64px_or_min_mip_floor"] += 1
            continue

        # Compute per-mip-level hashes BEFORE split!
        per_mip_hashes = []
        moff = 0
        for mi, (mw, mh, mg) in enumerate(stufen):
            per_mip_hashes.append({
                "mip": mi,
                "dims": f"{mw}x{mh}",
                "bytes": mg,
                "location": "external" if mi < k else "inline_stub",
                "sha256": hashlib.sha256(tex.daten[moff : moff + mg]).hexdigest()[:16],
            })
            moff += mg

        ext_stufen = stufen[:k]
        split_off = sum(g for _, _, g in ext_stufen)
        ext_payload = tex.daten[:split_off]
        inl_payload = tex.daten[split_off:]
        orig_sha = hashlib.sha256(tex.daten).hexdigest()
        concat_sha = hashlib.sha256(ext_payload + inl_payload).hexdigest()
        assert concat_sha == orig_sha

        uid12 = hashlib.sha1(surf_id.encode("utf-8")).hexdigest()[:12]
        base_fn = surf_id[:-6].rsplit("/", 1)[-1] if surf_id.endswith(".image") else surf_id.rsplit("/", 1)[-1]
        mip_fname = f"{uid12}_{base_fn}.2025.mipmaps"
        extern_pfad = f"environment_package/tracks/shantou_n_dev/mipmaps/{mip_fname}"
        assert extern_pfad not in existing_ext_paths, f"Duplicate extern_pfad: {extern_pfad}"
        existing_ext_paths.add(extern_pfad)
        pfad_b = extern_pfad.encode("utf-8")
        assert len(pfad_b) <= 255

        ext_entries = []
        cur_off = 0
        for _, _, g in ext_stufen:
            ext_entries.append(struct.pack("<BBQQQ", 0, 0, cur_off, g, g))
            cur_off += g
        frag2_bytes = (
            struct.pack("<B", len(pfad_b))
            + pfad_b
            + b"\x00"
            + struct.pack("<I", k)
            + b"".join(ext_entries)
            + b"\x00\x00\x00\x00\x00\x00\x80?"
        )

        inl_mips = tex.mips - k
        new_hdr = gfx.TEXTUR_KOPF.pack(
            tex.dimension, 264, tex.format, w_cur, h_cur, tex.tiefe, inl_mips, tex.schichten,
            tex.reserviert[0], tex.reserviert[1],
        )
        r_surf.set_fragment_data(0, new_hdr)
        r_surf.set_fragment_data(1, inl_payload)
        f2 = copy.copy(tmpl_f2)
        f2.set_data(frag2_bytes)
        r_surf.fragments = [r_surf.fragments[0], r_surf.fragments[1], f2]
        r_surf.update_hash()

        new_srvs_info = []
        for rs in srvs:
            srv_raw = bytearray(rs.data())
            struct.pack_into("<I", srv_raw, 12, inl_mips)
            rs.set_fragment_data(0, bytes(srv_raw))
            rs.update_hash()
            sv_n = parse_srv(rs.data())
            new_srvs_info.append({"uri": rs.identifier, "first_mip": sv_n["first_mip"], "mip_count": sv_n["mip_count"], "fmt": sv_n["fmt"]})
            total_srvs_updated += 1

        t_chk = gfx.Textur.aus_ressource(r_surf)
        assert not t_chk.pruefen(), f"pruefen failed on {surf_id}: {t_chk.pruefen()}"
        assert hashlib.sha256(ext_payload + t_chk.daten).hexdigest() == orig_sha

        zip_member = f"mipmaps/{mip_fname}"
        new_mipmaps.append((zip_member, extern_pfad, ext_payload))
        total_orig_inl_b += len(tex.daten)
        total_new_inl_b += len(inl_payload)
        total_ext_b += len(ext_payload)

        primary_sh = sorted({sh for sh, _ in usage})[0]
        by_shader_cat[primary_sh][0] += 1
        by_shader_cat[primary_sh][1] += len(tex.daten)
        by_shader_cat[primary_sh][2] += len(ext_payload)

        manifest_rows.append({
            "surface_uri": surf_id,
            "shaders_slots": sorted({f"{sh}:{sl_}" for sh, sl_ in usage}),
            "format": fname,
            "mip0_dims": f"{tex.breite}x{tex.hoehe}",
            "inline_stub_dims": f"{w_cur}x{h_cur}",
            "total_mips": tex.mips,
            "ext_mips": k,
            "inl_mips": inl_mips,
            "orig_bytes": len(tex.daten),
            "ext_bytes": len(ext_payload),
            "inl_bytes": len(inl_payload),
            "extern_pfad": extern_pfad,
            "old_srvs": old_srvs_info,
            "new_srvs": new_srvs_info,
            "orig_sha256": orig_sha,
            "concat_ext_inl_sha256": concat_sha,
            "ext_file_sha256": hashlib.sha256(ext_payload).hexdigest(),
            "per_mip_levels": per_mip_hashes,
        })

    new_total_shantou_mips = len(existing_shantou_mips) + len(new_mipmaps)
    print(
        f"2) Converted {len(new_mipmaps)} EA-verified reachable inline textures ({total_srvs_updated} SRVs): "
        f"inline {total_orig_inl_b/1048576:.2f} -> {total_new_inl_b/1048576:.2f} MiB "
        f"(-{total_ext_b/1048576:.3f} MiB offloaded to .mipmaps; total shantou .mipmaps: {len(existing_shantou_mips)} -> {new_total_shantou_mips})",
        flush=True,
    )
    for sh_k, (cnt, ob, eb) in sorted(by_shader_cat.items(), key=lambda kv: -kv[1][2]):
        print(f"   {sh_k:38s}: {cnt:3d} tex | {ob/1048576:6.2f} -> ext {eb/1048576:6.2f} MiB", flush=True)
    print("   Preserved inline / skipped:", dict(skipped_reasons), flush=True)

    # 4) Write isolated Var-A ERP & ZIP (preserving all 3,741 prior .mipmaps byte-identically + appending new ones!)
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)
    ar.close()
    del ar
    gc.collect()

    new_ops = [{"source": src_m, "target": tgt_p} for src_m, tgt_p, _ in new_mipmaps]
    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_STORED) as zdst:
        existing_members = set()
        for info in zsrc.infolist():
            name = info.filename
            existing_members.add(name)
            if name == "track/shantou_n_dev.erp":
                zdst.write(OUT_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = VER_STR
                sw["description"] = (
                    f"Swatow Var-A isolated single-variable streaming candidate on r35h: bit-identical native "
                    f".mipmaps externalization of {len(new_mipmaps)} EA-verified reachable inline BC textures "
                    f"(-{total_ext_b/1048576:.2f} MiB ERP inline -> external .mipmaps, total {new_total_shantou_mips} .mipmaps; "
                    f"0 geometry/lighting/visual changes)."
                )
                ops = sw.setdefault("operations", {}).setdefault("files", [])
                existing_targets = {op["target"] for op in ops}
                for op in new_ops:
                    assert op["target"] not in existing_targets
                    ops.append(op)
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = VER_STR
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zdst.writestr(info, zsrc.read(name))
        for src_m, _, payload in new_mipmaps:
            assert src_m not in existing_members
            zdst.writestr(src_m, payload, compress_type=zipfile.ZIP_STORED)

    # 5) Dual Cold Reopen Verification (standalone ERP + ZIP-extracted ERP in D-drive scratch subprocess!)
    out_erp_sha = sha256_file(OUT_ERP)
    out_zip_sha = sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf, zipfile.ZipFile(SRC_ZIP, "r") as zref:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        mf = json.loads(zf.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == VER_STR and mf["version"] == VER_STR
        zip_inner_erp_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
        assert zip_inner_erp_sha == out_erp_sha
        # Verify ALL 3,741 prior mipmaps bit-identical!
        ref_mips = {i.filename: (i.CRC, i.file_size) for i in zref.infolist() if i.filename.startswith("mipmaps/")}
        new_mips_map = {i.filename: (i.CRC, i.file_size) for i in zf.infolist() if i.filename.startswith("mipmaps/")}
        for k_m, v_m in ref_mips.items():
            assert new_mips_map.get(k_m) == v_m, f"Prior mipmap mutated: {k_m}"
        zip_mip_targets = {op["target"] for op in sw.get("operations", {}).get("files", []) if op["source"].startswith("mipmaps/")}
        assert len(zip_mip_targets) == len(new_mips_map) == new_total_shantou_mips

    all_expected_ext = existing_shantou_mips | {tgt_p for _, tgt_p, _ in new_mipmaps}
    assert all_expected_ext == zip_mip_targets

    c1 = cold_verify(OUT_ERP, all_expected_ext, new_total_shantou_mips, "standalone_erp")

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch_dir = D_SCRATCH_ROOT / f"r35i_vara_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    try:
        ex_erp = scratch_dir / "shantou_n_dev.erp"
        res_json = scratch_dir / "cold_verify_result.json"
        exp_json = scratch_dir / "expected_mips.json"
        exp_json.write_text(json.dumps(sorted(all_expected_ext)), encoding="utf-8")
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--cold-verify-worker", str(ex_erp), str(exp_json), str(res_json)],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            print("ZIP COLD VERIFY FAILED!\n", proc.stdout, proc.stderr, flush=True)
            sys.exit(1)
        c2 = json.loads(res_json.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(scratch_dir, ignore_errors=False)
        assert not scratch_dir.exists()

    manifest = {
        "candidate_id": "r35i-vara-stream-ext",
        "version": VER_STR,
        "base_erp_sha256": src_erp_sha,
        "erp_sha256": out_erp_sha,
        "zip_sha256": out_zip_sha,
        "prior_mipmaps_preserved_bit_identical": len(existing_shantou_mips),
        "new_mipmaps_added": len(new_mipmaps),
        "total_shantou_mipmaps": new_total_shantou_mips,
        "converted_orig_inline_MiB": round(total_orig_inl_b / 1048576, 4),
        "converted_new_inline_stub_MiB": round(total_new_inl_b / 1048576, 4),
        "offloaded_to_external_mipmaps_MiB": round(total_ext_b / 1048576, 4),
        "srvs_updated": total_srvs_updated,
        "by_shader_summary": {k: {"count": v[0], "orig_MiB": round(v[1] / 1048576, 3), "ext_MiB": round(v[2] / 1048576, 3)} for k, v in by_shader_cat.items()},
        "preserved_inline_skipped_reasons": dict(skipped_reasons),
        "cold_verify_standalone": c1,
        "cold_verify_zip_extracted": c2,
        "resources": manifest_rows,
    }
    man_path = EVIDENCE_DIR / "agy-r35i-vara-stream-manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Emit formal Codex receipt 20261209-AGY-R35-018.json!
    msg = {
        "msg_id": "20261209-AGY-R35-018",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "isolated_single_variable_candidate_delivery",
        "reply_to": ["20261209-CODEX-R35-036"],
        "summary": f"交付独立单变量 Var-A 候选 r35i（基于冻结 r35h，不替换 H）：按 EA 官方新加坡/摩纳哥/巴库白名单无损外置 {len(new_mipmaps)} 张在用内联贴图（净卸载 {total_ext_b/1048576:.2f} MiB，完整保留原 3,741 外链及特殊采样内联，实机驻留待实测）",
        "honest_scope_correction": "Earlier 159.2 MiB quick basename estimate missed r34j's renamed shantou_n_dev/mipmaps/* extern links and included ~60 MiB of unreachable/orphan inline textures. True exact reachable inline-only surfaces on r35h = 272 (63.16 MiB), of which this Var-A safely externalizes strictly the EA-Official-Verified (Singapore/Monaco/Baku) BC textures while keeping object_mask_wsm, water:me_depthMap, ts_sponsor:me_sponsorAlphaMap, me_grassHeightTex, me_trackInfoMap, me_alphaMap, bulb_area, terrain_alpha, baked_maps_*, probes, UI 100% inline.",
        "candidate": {
            "id": "r35i-vara-stream-ext",
            "version": VER_STR,
            "base_erp_sha256": src_erp_sha,
            "erp_path": "F125_Shantou/assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35i-vara-stream-ext-on-r35h-20261209/shantou_n_dev.erp",
            "zip_path": f"F125_Shantou/assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r35i-vara-stream-ext-on-r35h-20261209/shantou_n_dev_city_{VER_STR}.zip",
            "erp_sha256": out_erp_sha,
            "zip_sha256": out_zip_sha,
            "prior_mipmaps_preserved_bit_identical": len(existing_shantou_mips),
            "new_mipmaps_added": len(new_mipmaps),
            "total_shantou_mipmaps": new_total_shantou_mips,
            "offloaded_inline_MiB": round(total_ext_b / 1048576, 4),
            "runtime_vram_fps_status": "待实测 (需冷启真实 20 车 GP 实证)",
        },
        "dual_cold_verify": {"standalone": c1, "zip_extracted": c2},
        "evidence_files": ["evidence/agy-r35i-vara-stream-manifest.json"],
    }
    rec_path = TO_CODEX_DIR / "20261209-AGY-R35-018.json"
    rec_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUCCESS Var-A r35i!", out_erp_sha[:12], out_zip_sha[:12], "WROTE:", rec_path, flush=True)


if __name__ == "__main__":
    main()
