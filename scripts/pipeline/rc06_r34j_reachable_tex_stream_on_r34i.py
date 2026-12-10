"""Build `0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209` strictly on frozen `r34i` (`227f842f...`)
per Codex `20261209-CODEX-R34-017` (reachable inline BC texture streaming onto external `.mipmaps`):

- Strictly traces reachable textures from ALL active `.layer` WOInstances -> GfxModelRes/ModelProxyRes
  -> GfxMatBindRes (.emb) + TerrainRes + .layer materials -> GfxMaterialRes -> GfxSRVResource -> GfxSurfaceRes.
- Streams ONLY 100%-Official-Singapore-proven safe `(shader, slot)` pairs:
    * `object_opaque.nefx2` (`me_diffuseMap`, `me_normalMap`, `me_surfaceMap`)
    * `lightmap_object_opaque_windows.nefx2` (`me_diffuseMap`, `me_normalMap`, `me_surfaceMap`, `me_lightMap` — 52/52 streamed in Singapore!)
    * `object_mask.nefx2` (`me_diffuseMap`, `me_normalMap`, `me_surfaceMap`)
    * `object_alpha.nefx2` (`me_diffuseMap`, `me_normalMap`, `me_surfaceMap`)
    * `lightmap_object_opaque.nefx2` / `lightmap_object_alpha.nefx2` / `speedtree_*` (same PBR+lightmap slots)
  while keeping ALL `terrain_*`, `ts_*`, `water`, `bulb*`, `decal*`, `sky*`, `baked_maps_*`, `worldlightmap`,
  `ai_trackspace`, `probe`, `cubemap`, `specular` 100% INLINE & UNTOUCHED!
- Preserves 100.000% of original compressed BC mip blocks bit-for-bit (`sha256(ext_payload + inl_payload) == orig_sha`
  hard-asserted on EVERY converted texture! Zero recompression, zero loss of signboard fine lines or near-camera detail!).
- Native EA inline stub floor: `max(w_cur, h_cur) <= 64` (or `min >= 32` rectangular EA rule), `inl_mips >= 4`.
- Updates EVERY referencing `GfxSRVResource` (canonical + alias SRVs) via global reverse-index!
- Preserves 100% of frozen `r34i` (`-27.452 MiB` lossless vshare, `#132` slot 04 celadon, `OSM 527264692` 5.1m white
  colonnade + 10 courtyard trees, `#116`, `DIOTEL`, all existing 2,874 `.mipmaps` byte-identical, physics & layers untouched),
  independent of `r34g` road lighting and with ZERO terrain simplification mixed in!
- Uses Codex `R34-009` compliant D-drive `.cache/shantou` subprocess dual-cold-verify (0 bytes left on C: or D: cache!)
  and emits full itemized manifest JSON (`evidence/agy-r34j-reachable-stream-manifest.json`) + `20261209-AGY-R34-011.json`.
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
SRC_DIR = PLAYTEST_DIR / "candidates/rc06-r34i-lossless-26m-vshare-on-r34h-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34i-lossless-26m-vshare-on-r34h-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
VER_STR = "0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209"
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / f"shantou_n_dev_city_{VER_STR}.zip"

EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
D_SCRATCH_ROOT = ROOT / ".cache/shantou"

# Strictly Official-Singapore-verified safe shaders & slots!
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
    "/ui/", "osd", "sky", "water",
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
    # Verify TerrainRes integrity
    ter_errs = []
    for r_t in ar.resources:
        if r_t.resource_type == "TerrainRes":
            t = gfx.Terrain.aus_bytes(r_t.data())
            puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
            ter_errs.extend(gter.terrain_pruefen(t, puf))
    assert not ter_errs, f"[{label}] terrain_pruefen errors: {ter_errs}"

    # Verify every shantou_n_dev/mipmaps/* surface passes Textur.pruefen() & matches ZIP manifest!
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
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5_count": 0,
        "srv_closure": srv,
        "terrain_pruefen_errors": 0,
        "shantou_mipmaps_surface_count": len(found_ext_paths),
        "all_shantou_textures_pruefen_ok": True,
    }


def main():
    print(f"1) Loading frozen r34i ERP: {SRC_ERP}")
    src_erp_sha = sha256_file(SRC_ERP)
    ar = erp.open_erp(SRC_ERP)
    by_id = {r.identifier: r for r in ar.resources}

    # Global reverse index: surface_uri -> [ErpResource(GfxSRVResource)]
    srv_to_surf = {}
    surf_to_srvs = defaultdict(list)
    for r in ar.resources:
        if r.resource_type == "GfxSRVResource":
            sv = parse_srv(r.data())
            tgt = sv["target_image"]
            if tgt:
                srv_to_surf[r.identifier] = tgt
                surf_to_srvs[tgt].append(r)

    # Grab existing valid fragment-2 template from an already-streamed shantou texture
    tmpl_f2 = None
    existing_ext_paths = set()
    for r in ar.resources:
        if r.resource_type == "GfxSurfaceRes":
            t = gfx.Textur.aus_ressource(r)
            if t.extern_pfad:
                existing_ext_paths.add(t.extern_pfad)
                if tmpl_f2 is None and len(r.fragments) >= 3 and "shantou_n_dev/mipmaps/" in t.extern_pfad:
                    tmpl_f2 = r.fragments[2]
    assert tmpl_f2 is not None, "Could not locate streamed fragment-2 template!"
    existing_shantou_mips = {p for p in existing_ext_paths if "shantou_n_dev/mipmaps/" in p}
    print(f"   Existing shantou .mipmaps in r34i: {len(existing_shantou_mips)}")

    # 2) Trace ALL reachable materials from active .layer WOInstances + TerrainRes + direct .layer refs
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

    # Map EVERY reachable surface -> all (shader, slot) pairs using it (must ALL be safe!)
    surf_usage = defaultdict(set)  # surf_uri -> {(shader_name, slot_name)}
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

    print(f"2) Reachable surfaces via {len(active_mat_uris)} active materials: {len(surf_usage)}")

    # 3) Convert ONLY 100%-safe reachable inline BC textures -> external .mipmaps (<=64px inline stub, inl_mips>=4)
    new_mipmaps = []  # (zip_src_member, target_path, ext_payload)
    manifest_rows = []
    skipped_reasons = Counter()
    by_suffix = defaultdict(lambda: [0, 0, 0])  # cnt, orig_B, ext_B
    by_slot_cat = defaultdict(lambda: [0, 0, 0])
    by_shader = defaultdict(lambda: [0, 0])
    by_fallback = Counter()
    alias_srvs_updated = []
    total_orig_inl_b = 0
    total_new_inl_b = 0
    total_ext_b = 0
    total_srvs_updated = 0

    for surf_id in sorted(surf_usage.keys()):
        r_surf = by_id[surf_id]
        tex = gfx.Textur.aus_ressource(r_surf)
        if tex.extern_mips:
            continue  # already streamed

        sl = surf_id.lower()
        if any(k in sl for k in EXCL_URI_SUBSTR):
            skipped_reasons["excluded_system_or_ui_or_sky"] += 1
            continue

        usage = surf_usage[surf_id]
        # EVERY (shader, slot) referencing this surface must be in our Singapore-proven safe whitelist!
        all_safe = all((sh in SAFE_SHADER_SLOTS and slot in SAFE_SHADER_SLOTS[sh]) for sh, slot in usage)
        if not all_safe:
            unsafe_sh = sorted({f"{sh}:{slot}" for sh, slot in usage if not (sh in SAFE_SHADER_SLOTS and slot in SAFE_SHADER_SLOTS[sh])})
            skipped_reasons["unsafe_shader_or_slot:" + unsafe_sh[0].split(":")[0]] += 1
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
        for rs in srvs:
            sv = parse_srv(rs.data())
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

        # Native EA inline stub floor: max(w_cur, h_cur) <= 64 (or rectangular min >= 32), inl_mips >= 4!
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

        ext_stufen = stufen[:k]
        split_off = sum(g for _, _, g in ext_stufen)
        ext_payload = tex.daten[:split_off]
        inl_payload = tex.daten[split_off:]
        assert len(ext_payload) + len(inl_payload) == len(tex.daten)
        orig_sha = hashlib.sha256(tex.daten).hexdigest()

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
        assert cur_off == len(ext_payload)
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

        # Update ALL referencing GfxSRVResource entries (canonical + alias)!
        for rs in srvs:
            srv_raw = bytearray(rs.data())
            struct.pack_into("<I", srv_raw, 12, inl_mips)
            rs.set_fragment_data(0, bytes(srv_raw))
            rs.update_hash()
            total_srvs_updated += 1
            if rs.identifier + ".image" != surf_id:
                alias_srvs_updated.append({
                    "srv": rs.identifier,
                    "target_surface": surf_id,
                    "mips_before": tex.mips,
                    "mips_after": inl_mips,
                })

        # Immediate roundtrip & bit-identity SHA-256 assertion!
        t_chk = gfx.Textur.aus_ressource(r_surf)
        assert not t_chk.pruefen(), f"pruefen failed on {surf_id}: {t_chk.pruefen()}"
        assert hashlib.sha256(ext_payload + t_chk.daten).hexdigest() == orig_sha

        new_mipmaps.append((f"mipmaps/{mip_fname}", extern_pfad, ext_payload))
        total_orig_inl_b += len(tex.daten)
        total_new_inl_b += len(inl_payload)
        total_ext_b += len(ext_payload)

        # Classification stats for Codex R34-017 audit
        fn_tail = surf_id.split("/")[-1]
        if fn_tail.endswith(".tif.image"):
            suf = ".tif.image"
        elif fn_tail.endswith(".texture"):
            suf = ".texture"
        else:
            suf = "." + ".".join(fn_tail.split(".")[-2:])
        slots_used = sorted({slot for _, slot in usage})
        shaders_used = sorted({sh for sh, _ in usage})
        if "me_lightMap" in slots_used:
            scat = "lightmap_emissive (me_lightMap)"
        elif "me_diffuseMap" in slots_used:
            scat = "diffuse (me_diffuseMap)"
        elif "me_normalMap" in slots_used:
            scat = "normal (me_normalMap)"
        elif "me_surfaceMap" in slots_used:
            scat = "surface (me_surfaceMap)"
        else:
            scat = "other (" + ",".join(slots_used) + ")"

        by_suffix[suf][0] += 1
        by_suffix[suf][1] += len(tex.daten)
        by_suffix[suf][2] += len(ext_payload)
        by_slot_cat[scat][0] += 1
        by_slot_cat[scat][1] += len(tex.daten)
        by_slot_cat[scat][2] += len(ext_payload)
        sh_key = "+".join(shaders_used)
        by_shader[sh_key][0] += 1
        by_shader[sh_key][1] += len(ext_payload)
        by_fallback[f"{w_cur}x{h_cur} (inl_mips={inl_mips})"] += 1

        manifest_rows.append({
            "surface_uri": surf_id,
            "suffix": suf,
            "slot_category": scat,
            "slots": slots_used,
            "shaders": shaders_used,
            "format": fname,
            "orig_wh": [tex.breite, tex.hoehe],
            "orig_mips": tex.mips,
            "inline_fallback_wh": [w_cur, h_cur],
            "inl_mips": inl_mips,
            "ext_mips": k,
            "orig_bytes": len(tex.daten),
            "ext_bytes": len(ext_payload),
            "inl_bytes": len(inl_payload),
            "srvs_updated": len(srvs),
            "extern_pfad": extern_pfad,
            "bit_identical_sha256": orig_sha,
        })

    new_total_shantou_mips = len(existing_shantou_mips) + len(new_mipmaps)
    print(
        f"3) Converted {len(new_mipmaps)} reachable inline textures ({total_srvs_updated} SRVs incl. {len(alias_srvs_updated)} alias SRVs): "
        f"inline {total_orig_inl_b/1048576:.2f} -> {total_new_inl_b/1048576:.2f} MiB "
        f"(-{total_ext_b/1048576:.3f} MiB offloaded to .mipmaps; total shantou .mipmaps: {len(existing_shantou_mips)} -> {new_total_shantou_mips})"
    )
    print("   By slot category:")
    for k_c, (cnt, ob, eb) in sorted(by_slot_cat.items(), key=lambda kv: -kv[1][2]):
        print(f"     {k_c:34s}: {cnt:4d} tex | orig={ob/1048576:6.2f} -> ext={eb/1048576:6.2f} MiB")
    print("   By fallback stub:", dict(by_fallback))
    print("   Skipped reasons:", dict(skipped_reasons))

    # 4) Write r34j ERP & Swofty ZIP (preserving all 2,874 prior .mipmaps byte-identically + appending new ones!)
    print("4) Saving r34j ERP & Swofty ZIP...")
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(OUT_ERP)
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
                    f"Swatow Street Circuit r34j (strictly on frozen r34i): 100%-lossless bit-identical native "
                    f".mipmaps streaming of {len(new_mipmaps)} additional reachable safe-shader BC textures "
                    f"(-{total_ext_b/1048576:.2f} MiB inline ERP -> external .mipmaps, total {new_total_shantou_mips} .mipmaps; "
                    f"<=64px EA inline stubs, global SRV closure OOB=0, zero recompression, zero geometry/terrain/lighting changes)."
                )
                ops = sw.setdefault("operations", {}).setdefault("files", [])
                existing_targets = {op["target"] for op in ops}
                for op in new_ops:
                    assert op["target"] not in existing_targets, f"Target clash: {op['target']}"
                    ops.append(op)
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = VER_STR
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zdst.writestr(info, zsrc.read(name))
        for src_m, _, payload in new_mipmaps:
            assert src_m not in existing_members, f"ZIP member clash: {src_m}"
            zdst.writestr(src_m, payload, compress_type=zipfile.ZIP_STORED)

    # 5) Codex R34-009 compliant D-drive subprocess DUAL COLD REOPEN verification!
    print("5) Performing Codex R34-009 compliant DUAL COLD REOPEN verification (D-drive scratch subprocess)...")
    out_erp_sha = sha256_file(OUT_ERP)
    out_zip_sha = sha256_file(OUT_ZIP)

    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        mf = json.loads(zf.read("track/manifest.json").decode("utf-8"))
        assert sw["version"] == VER_STR and mf["version"] == VER_STR
        assert "RC06-r20" not in sw.get("description", "")
        zip_inner_erp_sha = hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest()
        zip_mip_targets = {
            op["target"] for op in sw.get("operations", {}).get("files", [])
            if op["source"].startswith("mipmaps/")
        }
        zip_mip_members = {n for n in zf.namelist() if n.startswith("mipmaps/")}
        assert len(zip_mip_targets) == len(zip_mip_members) == new_total_shantou_mips
    assert zip_inner_erp_sha == out_erp_sha

    all_expected_ext = existing_shantou_mips | {tgt_p for _, tgt_p, _ in new_mipmaps}
    assert all_expected_ext == zip_mip_targets

    c1 = cold_verify(OUT_ERP, all_expected_ext, new_total_shantou_mips, "standalone_erp")

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    scratch_dir = D_SCRATCH_ROOT / f"r34j_cold_verify_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    ex_erp = scratch_dir / "shantou_n_dev.erp"
    res_json = scratch_dir / "cold_verify_result.json"
    exp_json = scratch_dir / "expected_mips.json"
    exp_json.write_text(json.dumps(sorted(all_expected_ext)), encoding="utf-8")
    try:
        with zipfile.ZipFile(OUT_ZIP, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--cold-verify-worker",
                str(ex_erp),
                str(exp_json),
                str(res_json),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        c2 = json.loads(res_json.read_text(encoding="utf-8"))
    finally:
        if scratch_dir.exists():
            shutil.rmtree(scratch_dir, ignore_errors=False)
    assert not scratch_dir.exists(), f"Scratch dir failed to delete: {scratch_dir}"
    print(f"   D-drive scratch verified & 100% deleted (0 bytes left on C: or D: cache): {scratch_dir}")

    # Write full itemized manifest JSON to D: evidence/
    manifest = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_STR,
        "base_candidate": "0.6.0-rc06-r34i-lossless-26m-vshare-on-r34h-20261209",
        "base_erp_sha256": src_erp_sha,
        "erp_path": str(OUT_ERP),
        "erp_bytes": OUT_ERP.stat().st_size,
        "erp_sha256": out_erp_sha,
        "zip_path": str(OUT_ZIP),
        "zip_bytes": OUT_ZIP.stat().st_size,
        "zip_sha256": out_zip_sha,
        "zip_inner_erp_sha256": zip_inner_erp_sha,
        "erp_matches_zip_inner": True,
        "summary": {
            "converted_textures_count": len(manifest_rows),
            "srvs_updated_count": total_srvs_updated,
            "alias_srvs_updated_count": len(alias_srvs_updated),
            "inline_before_bytes": total_orig_inl_b,
            "inline_after_stub_bytes": total_new_inl_b,
            "offloaded_to_mipmaps_bytes": total_ext_b,
            "offloaded_to_mipmaps_mib": round(total_ext_b / 1048576, 3),
            "shantou_mipmaps_before": len(existing_shantou_mips),
            "shantou_mipmaps_after": new_total_shantou_mips,
            "by_suffix": {k: {"count": v[0], "orig_mib": round(v[1]/1048576, 3), "offloaded_mib": round(v[2]/1048576, 3)} for k, v in by_suffix.items()},
            "by_material_slot_category": {k: {"count": v[0], "orig_mib": round(v[1]/1048576, 3), "offloaded_mib": round(v[2]/1048576, 3)} for k, v in by_slot_cat.items()},
            "by_shader": {k: {"count": v[0], "offloaded_mib": round(v[1]/1048576, 3)} for k, v in by_shader.items()},
            "fallback_stub_distribution": dict(by_fallback),
            "skipped_reasons": dict(skipped_reasons),
        },
        "alias_srvs_updated": alias_srvs_updated,
        "dual_cold_verification": {"standalone": c1, "zip_extracted": c2},
        "converted_textures_manifest": manifest_rows,
    }
    manifest_path = EVIDENCE_DIR / "agy-r34j-reachable-stream-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Emit 20261209-AGY-R34-011.json replying to R34-017 AND R34-018!
    msg = {
        "msg_id": "20261209-AGY-R34-011",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "isolated_candidate_ready_and_daylight_gate_analysis",
        "reply_to": [
            "20261209-CODEX-R34-017",
            "20261209-CODEX-R34-018",
        ],
        "summary": (
            f"收悉 R34-017/018：(1) 按 R34-017 批准，严格基于冻结 r34i（不捆绑 r34g 路光、不混入地形简面）交付下一轮可达安全纹理原生流送候选 r34j，"
            f"从实挂层/LOD/Terrain 路由精准筛选并逐块无损外置 {len(manifest_rows)} 张官方新加坡已验证安全着色器/槽位 BC 纹理"
            f"（{total_orig_inl_b/1048576:.2f} -> {total_new_inl_b/1048576:.2f} MiB，外置 {total_ext_b/1048576:.3f} MiB 至 .mipmaps，"
            f"总 .mipmaps {len(existing_shantou_mips)} -> {new_total_shantou_mips}；更新 {total_srvs_updated} 个 SRV 含 {len(alias_srvs_updated)} 个别名 SRV，"
            f"每张图原压缩块 100% 逐字节 SHA-256 还原，全地形/水面/灯泡/烘焙图保持原内嵌，全程 D 盘 .cache 子进程冷验并实删复核）；"
            f"(2) 已核实 R34-018 #030-08 正午白字漏光机理：基于你方 DXIL 字节码反射与官方新加坡/吉达对照，lightmap_object_opaque_windows.nefx2 "
            f"及 bulb_area 均不读取 nightLightIntensity，而是以物理尼特常数直接叠加；#030-08/_09 设 1400 nits 在正午阴影下叠加显著（+31.4 RGB），"
            f"而 #132 红灯笼 360 nits 正午无明显暖光。下一步可立刻按你方要求制作 #030 同画面紧挨交错笔画日夜门控对照 QA 包并查全 shader_package 是否存在原生时段门控着色器。"
        ),
        "candidate": {
            "version": VER_STR,
            "base_candidate": "0.6.0-rc06-r34i-lossless-26m-vshare-on-r34h-20261209",
            "base_erp_sha256": src_erp_sha,
            "erp_path": str(OUT_ERP),
            "erp_bytes": OUT_ERP.stat().st_size,
            "erp_sha256": out_erp_sha,
            "zip_path": str(OUT_ZIP),
            "zip_bytes": OUT_ZIP.stat().st_size,
            "zip_sha256": out_zip_sha,
            "zip_inner_erp_sha256": zip_inner_erp_sha,
            "erp_matches_zip_inner": True,
            "shantou_mipmaps_before": len(existing_shantou_mips),
            "shantou_mipmaps_after": new_total_shantou_mips,
            "offloaded_inline_to_mipmaps_bytes": total_ext_b,
            "offloaded_inline_to_mipmaps_mib": round(total_ext_b / 1048576, 3),
            "runtime_vram_fps_status": "待实测（外置至 .mipmaps 不直接等同实机必降字节，具体起跑与末圈整卡驻留及1536外置池表现以你方实测为准；未改任何用户画质或全局池设置）",
        },
        "r34j_stream_breakdown": manifest["summary"],
        "r34_017_scope_notes_ack": {
            "official_comparison_revised": "接受 R34-017 修订：后续官方对照均按 common+f1+共享包口径，不以单包体或未挂层 601 模型直接映射实机 FPS/显存差值，不整批删孤立模型。",
            "planar_terrain_kept_separate": "严格遵守不混入主地形简面；仅在需要时另立独立诊断包且经车手核对前绝不动路面/斑马线/物理。",
        },
        "r34_018_daylight_gate_findings": {
            "dxil_and_ea_comparison": (
                "核对 codex-r34c-native-daylight-shaders.json 与官方新加坡/吉达实包：官方 52 份新加坡与 13 份吉达建筑发光材质全用 "
                "lightmap_object_opaque_windows.nefx2（me_selfIlluminationLevel=300..5000，me_glow=0.0），其 13 个 DXIL 程序均未读取 "
                "nightLightIntensity（仅 deferred_render 75 个程序读取 cb4[330] illuminationLevel/dynamicObjectIllumination）。"
            ),
            "why_030_08_leaked_while_132_passed": (
                "#030-08（usr_yuemei_575546344_r01_08.material）为 1400 nits 白字，在正午阴影下约占阴影漫反射亮度 15-25%，导致 ON-OFF +31.4 RGB；"
                "而 #132 红灯笼（usr_rc23_landmark_fixtures_01.material）仅 360 nits，正午阴影下占比极低因此无成片暖光。"
            ),
            "next_step_on_r34_018": (
                "我将马上扫描游戏完整 shader_package 核查是否存在任何读取 nightLightIntensity(cb4[330].z) 的原生前景/招牌着色器；"
                "若存在则采用原生时段门控，若全系前景着色器均无硬件时段门控，则按你方建议在 #030-08 制作同帧紧挨交错笔画 QA 对照包并标定白天零感/夜间饱满的物理尼特或烘焙辐射通道。"
            ),
        },
        "dual_cold_verification": {
            "standalone_erp_bad_md5": 0,
            "zip_extracted_erp_bad_md5": 0,
            "zip_extracted_verified_in_child_subprocess_on_d_cache": True,
            "d_cache_scratch_deleted_and_asserted_absent": True,
            "c_drive_temp_files_created": 0,
            "srv_out_of_bounds": 0,
            "srv_streamed_mip_mismatch": 0,
            "srv_format_mismatch": 0,
            "terrain_pruefen_errors": 0,
            "all_shantou_textures_pruefen_ok": True,
            "every_converted_texture_bit_identical_sha256": True,
        },
        "evidence_files": [
            "evidence/agy-r34j-reachable-stream-manifest.json",
        ],
    }
    msg_path = TO_CODEX_DIR / "20261209-AGY-R34-011.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== r34j REACHABLE TEXTURE STREAMING DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {out_erp_sha} ({OUT_ERP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  ZIP: {out_zip_sha} ({OUT_ZIP.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Manifest: {manifest_path}")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--cold-verify-worker":
        exp_set = set(json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")))
        res = cold_verify(Path(sys.argv[2]), exp_set, len(exp_set), "zip_extracted_erp_subprocess")
        Path(sys.argv[4]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    else:
        main()
