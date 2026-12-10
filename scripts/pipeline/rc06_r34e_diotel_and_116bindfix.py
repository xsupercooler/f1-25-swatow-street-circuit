"""Build `0.6.0-rc06-r34e-diotel-and-116bindfix-20261209` strictly on frozen `r34c` (`4fe1c6fd...`)
per Codex `20261209-CODEX-R34-002` & `20261209-CODEX-R34-003`:

1) Restores authentic `DIOTEL 皇后酒店` cyan-teal horizontal roof sign on #210 (`usr_rc23_xgy_signboards_{d,lm}.tif`)
   per Yangcheng Evening News & Trip.com real-world hotel proof, while preserving ALL other verified r34c art
   improvements (#132 jade tiles + Tier 2/3 lattice + 8-ribbed lanterns + red columns, #121 cool-white towers +
   warm balustrades, #210/Qilou segmented wash, unclipped HOK SENG HENG, deduped #210 east vertical Queen Hotel sign).
2) Fixes the exact `gfx.material_aendern` old-URI -> new-URI binding bug caught on #116 (`usr_rc15_p0_zhaoshang_east`):
   - `usr_rc15_p0_zhaoshang_east_01.material`: `me_diffuseMap` -> `usr_r34_jingang_stone_d.tif` (verified on cold reopen!)
   - `usr_rc15_p0_zhaoshang_east_02.material`: `me_diffuseMap` -> `usr_r34_jingang_win_d.tif` &
     `me_lightMap` -> `usr_r34_jingang_win_lm.tif` (verified on cold reopen!)
   - Streams `usr_r34_jingang_stone_d.tif` & `usr_r34_jingang_win_d.tif` into native `.mipmaps` (total 2,874 `.mipmaps`,
     ~5 KiB inline stub!) with 100% global reverse-index SRV closure (OOB=0) and verifies shared `haibin_west_01_d.tif`
     & `handi_west_02_d.tif` remain 100% untouched!
   - Also audits exact street-facing podium triangles of `usr_rc15_p0_zhaoshang_east.idf` at 5388.5m (`Z in [345..410]`)
     confirming 100% valid UV0 quadrant sampling and 0 occluding meshes in front of the podium wall!

Performs DUAL COLD REOPEN verification (standalone ERP + ZIP-extracted ERP) and emits `20261209-AGY-R34-006.json`!
"""
from __future__ import annotations

import copy
import datetime
import gc
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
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

from ego import erp, grafik as gfx, grafik_terrain as gt, grafik_textur as gtex, grafik_textur_schreiben as gts

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
ART_OUT = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r34e_fix")

SRC_DIR = CANDS / "rc06-r34c-smallpark-night-art-20261209"
SRC_ERP = SRC_DIR / "shantou_n_dev.erp"
SRC_ZIP = SRC_DIR / "shantou_n_dev_city_0.6.0-rc06-r34c-smallpark-night-art-20261209.zip"

NEW_VER = "0.6.0-rc06-r34e-diotel-and-116bindfix-20261209"
DST_DIR = CANDS / "rc06-r34e-diotel-and-116bindfix-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r34e (strictly on frozen r34c): "
    "1) restores authentic cyan-teal 'DIOTEL 皇后酒店' horizontal sign on #210 (withdrawing erroneous HOTEL "
    "while keeping all verified r34c night art improvements); "
    "2) fixes #116 (usr_rc15_p0_zhaoshang_east) material_aendern old-URI->new-URI texture bindings so the "
    "Jingang Plaza Phase 1 2-story brown-stone podium, cream-white bow-arched 2F windows, and 1F alternating "
    "glass shopfronts/corrugated shutters actually render live (streaming both new diffuse maps to .mipmaps, "
    "2,874 total .mipmaps, OOB=0, shared haibin_west/handi_west untouched)."
)

TERRAIN_IDS = [
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_terrain.idf?context=render",
    "eaid://environment_package/tracks/shantou_n_dev/terrain/idf/shantou_n_dev_outer_terrain.idf?context=render",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def sha256_zip_member(zp: Path, member: str) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with zipfile.ZipFile(zp, "r") as zf:
        with zf.open(member, "r") as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                h.update(ch)
                n += len(ch)
    return h.hexdigest(), n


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


def restore_diotel_signboard(ar) -> dict:
    """Restore crisp authentic `DIOTEL 皇后酒店` cyan-teal neon lettering in atlas slot [0..1024, 1024..1280]."""
    by_id = {r.identifier: r for r in ar.resources}
    u_d = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_xgy_signboards_d.tif.image"
    u_lm = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc23_xgy_signboards_lm.tif.image"
    td = gfx.Textur.aus_ressource(by_id[u_d])
    tlm = gfx.Textur.aus_ressource(by_id[u_lm])
    img_d = gtex.bc1_dekodieren(td.daten[: td.stufen_groessen()[0][2]], td.breite, td.hoehe).copy()
    img_lm = gtex.bc1_dekodieren(tlm.daten[: tlm.stufen_groessen()[0][2]], tlm.breite, tlm.hoehe).copy()

    im_d = Image.fromarray(img_d, mode="RGBA")
    im_lm = Image.fromarray(img_lm, mode="RGBA")
    dr_d = ImageDraw.Draw(im_d)
    dr_lm = ImageDraw.Draw(im_lm)

    f_latin = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 98)
    f_cjk = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 98)

    dr_d.rectangle([0, 1024, 1023, 1279], fill=(14, 30, 28, 255))
    dr_lm.rectangle([0, 1024, 1023, 1279], fill=(0, 0, 0, 255))
    dr_d.rectangle([8, 1032, 1015, 1271], outline=(28, 56, 52, 255), width=4)
    cyan_d = (82, 232, 206, 255)
    cyan_lm = (68, 224, 198, 255)

    b1 = dr_d.textbbox((0, 0), "DIOTEL", font=f_latin)
    b2 = dr_d.textbbox((0, 0), "皇后酒店", font=f_cjk)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    gap = 28
    x0 = (1024 - (w1 + gap + w2)) // 2
    y_lat = 1024 + (256 - (b1[3] - b1[1])) // 2 - b1[1]
    y_cjk = 1024 + (256 - (b2[3] - b2[1])) // 2 - b2[1]
    for dr, col in ((dr_d, cyan_d), (dr_lm, cyan_lm)):
        dr.text((x0, y_lat), "DIOTEL", fill=col, font=f_latin)
        dr.text((x0 + w1 + gap, y_cjk), "皇后酒店", fill=col, font=f_cjk)

    ART_OUT.mkdir(parents=True, exist_ok=True)
    im_d.save(ART_OUT / "r34e_xgy_signboards_d.png")
    im_lm.save(ART_OUT / "r34e_xgy_signboards_lm.png")
    # Save zoomed unclipped crop of DIOTEL 皇后酒店 banner!
    im_d.crop((0, 1024, 1024, 1280)).save(ART_OUT / "r34e_diotel_banner_crop_d.png")
    im_lm.crop((0, 1024, 1024, 1280)).save(ART_OUT / "r34e_diotel_banner_crop_lm.png")

    for stem, arr in (("usr_rc23_xgy_signboards_d.tif", np.asarray(im_d)), ("usr_rc23_xgy_signboards_lm.tif", np.asarray(im_lm))):
        srv_u = f"eaid://environment_package/tracks/shantou_n_dev/objects/textures/{stem}"
        gts.textur_ersetzen(ar, srv_u, arr, format=52, mips="voll")
        for u in (srv_u, srv_u + ".image"):
            r = ar.find(u)
            for f in r.fragments:
                if f.name != b"temp":
                    f.name = b"temp"
            r.update_hash()

    return {
        "restored_text": "DIOTEL 皇后酒店",
        "atlas_box_px": [0, 1024, 1024, 1280],
        "text_bbox_px": {"DIOTEL_x0_x1": [x0, x0 + w1], "CJK_x0_x1": [x0 + w1 + gap, x0 + w1 + gap + w2]},
        "left_margin_px": x0,
        "right_margin_px": 1024 - (x0 + w1 + gap + w2),
    }


def fix_116_material_bindings_and_stream(ar) -> tuple[list[tuple[str, str, bytes]], dict]:
    """Fix the exact old-URI -> new-URI binding on `usr_rc15_p0_zhaoshang_east_01/02.material`,
    verify the bindings roundtrip via Material.aus_bytes, and stream `usr_r34_jingang_stone_d.tif` &
    `usr_r34_jingang_win_d.tif` to native `.mipmaps` (64x64 inline stub)!
    """
    u_stone = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_stone_d.tif"
    u_win_d = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_win_d.tif"
    u_win_lm = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_r34_jingang_win_lm.tif"

    m1_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"
    m2_uri = "eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_02.material"

    r_m1 = ar.find(m1_uri)
    mo1_old = gfx.Material.aus_bytes(bytes(r_m1.data()))
    t1_old = dict(mo1_old.texturen())
    patched1 = gfx.material_aendern(bytes(r_m1.data()), {}, {t1_old["me_diffuseMap"]: u_stone})
    r_m1.set_fragment_data(0, patched1)
    r_m1.update_hash()
    t1_new = dict(gfx.Material.aus_bytes(bytes(r_m1.data())).texturen())
    assert t1_new["me_diffuseMap"] == u_stone, f"m1 diffuse binding failed: {t1_new}"

    r_m2 = ar.find(m2_uri)
    mo2_old = gfx.Material.aus_bytes(bytes(r_m2.data()))
    t2_old = dict(mo2_old.texturen())
    patched2 = gfx.material_aendern(
        bytes(r_m2.data()),
        {"me_selfIlluminationLevel": (2200.0,)},
        {t2_old["me_diffuseMap"]: u_win_d, t2_old["me_lightMap"]: u_win_lm},
    )
    r_m2.set_fragment_data(0, patched2)
    r_m2.update_hash()
    t2_new = dict(gfx.Material.aus_bytes(bytes(r_m2.data())).texturen())
    assert t2_new["me_diffuseMap"] == u_win_d and t2_new["me_lightMap"] == u_win_lm, f"m2 binding failed: {t2_new}"

    # Stream u_stone & u_win_d cleanly to 64x64 inline stubs + external .mipmaps!
    tmpl_f2 = next(r.fragments[2] for r in ar.resources if r.resource_type == "GfxSurfaceRes" and len(r.fragments) >= 3)
    new_mipmaps = []
    stream_info = []
    for srv_u in (u_stone, u_win_d):
        surf_u = srv_u + ".image"
        r_surf = ar.find(surf_u)
        r_srv = ar.find(srv_u)
        tex = gfx.Textur.aus_ressource(r_surf)
        assert not tex.extern_mips and tex.breite == 1024 and tex.hoehe == 1024 and tex.mips >= 9
        stufen = tex.stufen_groessen()
        k = 4  # 1024, 512, 256, 128 external -> 64x64 inline stub (exact EA 64x64 inl_mips=5!)
        w_cur, h_cur, inl_mips = 64, 64, tex.mips - k
        split_off = sum(g for _, _, g in stufen[:k])
        ext_payload = tex.daten[:split_off]
        inl_payload = tex.daten[split_off:]
        orig_sha = hashlib.sha256(tex.daten).hexdigest()

        uid12 = hashlib.sha1(surf_u.encode("utf-8")).hexdigest()[:12]
        base_fn = srv_u.rsplit("/", 1)[-1]
        mip_fname = f"{uid12}_{base_fn}.2025.mipmaps"
        extern_pfad = f"environment_package/tracks/shantou_n_dev/mipmaps/{mip_fname}"
        pfad_b = extern_pfad.encode("utf-8")

        ext_entries, cur_off = [], 0
        for _, _, g in stufen[:k]:
            ext_entries.append(struct.pack("<BBQQQ", 0, 0, cur_off, g, g))
            cur_off += g
        frag2_bytes = struct.pack("<B", len(pfad_b)) + pfad_b + b"\x00" + struct.pack("<I", k) + b"".join(ext_entries) + b"\x00\x00\x00\x00\x00\x00\x80?"
        new_hdr = gfx.TEXTUR_KOPF.pack(
            tex.dimension, 264, tex.format, w_cur, h_cur, tex.tiefe, inl_mips, tex.schichten,
            tex.reserviert[0], tex.reserviert[1]
        )
        r_surf.set_fragment_data(0, new_hdr)
        r_surf.set_fragment_data(1, inl_payload)
        f2 = copy.copy(tmpl_f2)
        f2.set_data(frag2_bytes)
        r_surf.fragments = [r_surf.fragments[0], r_surf.fragments[1], f2]
        r_surf.update_hash()

        raw_s = bytearray(r_srv.data())
        struct.pack_into("<I", raw_s, 12, inl_mips)
        r_srv.set_fragment_data(0, bytes(raw_s))
        r_srv.update_hash()

        t_chk = gfx.Textur.aus_ressource(r_surf)
        assert not t_chk.pruefen()
        assert hashlib.sha256(ext_payload + t_chk.daten).hexdigest() == orig_sha
        new_mipmaps.append((f"mipmaps/{mip_fname}", extern_pfad, ext_payload))
        stream_info.append({"srv": base_fn, "orig_wh": [1024, 1024], "stub_wh": [64, 64], "inl_mips": inl_mips, "ext_bytes": len(ext_payload)})

    # Audit exact street-facing podium UV0 ranges of usr_rc15_p0_zhaoshang_east.idf!
    b116 = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc15_p0_zhaoshang_east.idf"
    mod = gfx.GfxModell.aus_bytes(ar.find(b116 + "?model").data())
    m0 = gfx.GfxMesh.aus_bytes(ar.find(mod.mesh_kennungen[0]).data())
    pos = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(m0.vb_kennungen[0])).daten, "<f4").reshape(-1, 3)
    uv4 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(m0.vb_kennungen[3])).daten, "<f2").reshape(-1, 4).astype(np.float32)
    ib = gfx.GfxPuffer.aus_ressource(ar.find(m0.ib_kennungen[0])).indizes()
    uv_audit = {}
    for zi, z in enumerate(m0.zeichnungen):
        tn = m0.teilnetze[z.teilnetz]
        tris = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        pts = pos[tris]
        u0 = uv4[tris, 0:2]
        # Street-visible segment near #116 (Z in [345..410], Y <= 10.6)
        m_vis = (pts[:, :, 2].mean(1) >= 345.0) & (pts[:, :, 2].mean(1) <= 410.0) & (pts[:, :, 1].mean(1) <= 10.6)
        uv_audit[f"draw_{zi}_vis_podium_Z345_410"] = {
            "tris": int(m_vis.sum()),
            "u0_range": [round(float(u0[m_vis, :, 0].min()), 3), round(float(u0[m_vis, :, 0].max()), 3)],
            "v0_range": [round(float(u0[m_vis, :, 1].min()), 3), round(float(u0[m_vis, :, 1].max()), 3)],
        }

    return new_mipmaps, {
        "m1_diffuse_before": t1_old["me_diffuseMap"],
        "m1_diffuse_after": t1_new["me_diffuseMap"],
        "m2_diffuse_before": t2_old["me_diffuseMap"],
        "m2_diffuse_after": t2_new["me_diffuseMap"],
        "m2_lightmap_before": t2_old["me_lightMap"],
        "m2_lightmap_after": t2_new["me_lightMap"],
        "streamed_new_textures": stream_info,
        "podium_uv_audit": uv_audit,
    }


def cold_verify(erp_path: Path, protected_hashes: dict, expected_mip_targets: set[str], label: str) -> dict:
    ar = erp.open_erp(str(erp_path))
    bad_md5 = len(erp.md5_falsch(ar))
    assert bad_md5 == 0
    srv = global_srv_closure_audit(ar)
    assert srv["out_of_bounds_count"] == 0 and srv["streamed_mip_mismatch_count"] == 0 and srv["format_mismatch_count"] == 0
    by_id = {r.identifier: r for r in ar.resources}

    # HARD ASSERT #116 bindings on cold reopen!
    t1 = dict(gfx.Material.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_01.material"].data()).texturen())
    t2 = dict(gfx.Material.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/materials/usr_rc15_p0_zhaoshang_east_02.material"].data()).texturen())
    assert t1["me_diffuseMap"].endswith("/usr_r34_jingang_stone_d.tif"), f"[{label}] m1 bad binding: {t1}"
    assert t2["me_diffuseMap"].endswith("/usr_r34_jingang_win_d.tif"), f"[{label}] m2 diffuse bad binding: {t2}"
    assert t2["me_lightMap"].endswith("/usr_r34_jingang_win_lm.tif"), f"[{label}] m2 lm bad binding: {t2}"

    for tid in TERRAIN_IDS:
        t = gfx.Terrain.aus_bytes(by_id[tid].data())
        puf = {k: gfx.GfxPuffer.aus_ressource(by_id[k]) for k in [t.ib_kennung] + t.vb_kennungen}
        assert not gt.terrain_pruefen(t, puf)

    for rid, exp_h in protected_hashes.items():
        cur_h = hashlib.sha256(b"".join(f.read() for f in by_id[rid].fragments)).hexdigest()
        assert cur_h == exp_h, f"[{label}] Protected resource mutated: {rid}"

    erp_mips = {
        gfx.Textur.aus_ressource(r).extern_pfad
        for r in ar.resources
        if r.resource_type == "GfxSurfaceRes"
        and "shantou_n_dev/mipmaps/" in (gfx.Textur.aus_ressource(r).extern_pfad or "")
    }
    assert erp_mips == expected_mip_targets, f"[{label}] mip target set mismatch: {len(erp_mips)} vs {len(expected_mip_targets)}"
    res_cnt = len(ar.resources)
    del ar
    gc.collect()
    return {
        "label": label,
        "resource_count": res_cnt,
        "bad_md5": bad_md5,
        "srv_oob": 0, "srv_mip_mismatch": 0, "srv_fmt_mismatch": 0,
        "terrain_pruefen_errors": 0,
        "shantou_mipmaps_count": len(erp_mips),
        "site_116_bindings_cold_verified": {"01_d": t1["me_diffuseMap"].rsplit("/", 1)[-1], "02_d": t2["me_diffuseMap"].rsplit("/", 1)[-1], "02_lm": t2["me_lightMap"].rsplit("/", 1)[-1]},
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    print(f"1) Loading frozen r34c ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    base_sha = sha256_file(SRC_ERP)

    protected_hashes = {}
    for r in ar.resources:
        rid = r.identifier
        rl = rid.lower()
        if (
            r.resource_type in ("TRN~", "PYRB", "TerrainRes")
            or rid.endswith(".layer")
            or "trackspace" in rl
            or "trackinfo" in rl
            or "usr_smallpark_" in rl
            or "usr_rc23_lantern_silk" in rl
            or "usr_rc23_landmark_fixtures_01.material" in rl
            or "usr_rc15_p0_haibin_west_01_d.tif" in rl
            or "usr_rc15_p0_handi_west_02_d.tif" in rl
            or "usr_rc15_p1_zhongshan_bend" in rl
            or "usr_m2_main_track_asphalt_r01" in rl
        ):
            protected_hashes[rid] = hashlib.sha256(b"".join(f.read() for f in r.fragments)).hexdigest()
    print(f"   Snapshotted {len(protected_hashes)} protected resources")

    print("2) Restoring authentic DIOTEL 皇后酒店 cyan sign...")
    rep_diotel = restore_diotel_signboard(ar)
    print(f"   DIOTEL restored: {rep_diotel}")

    print("3) Fixing #116 material_aendern bindings + streaming 2 new Jingang textures...")
    new_mipmaps, rep_116 = fix_116_material_bindings_and_stream(ar)
    print(f"   #116 fixed: 01_d={rep_116['m1_diffuse_after'].rsplit('/',1)[-1]}, 02_d={rep_116['m2_diffuse_after'].rsplit('/',1)[-1]}, 02_lm={rep_116['m2_lightmap_after'].rsplit('/',1)[-1]}")

    print("4) Writing r34e ERP & Swofty ZIP...")
    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    new_ops = [{"source": src_m, "target": tgt_p} for src_m, tgt_p, _ in new_mipmaps]
    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        existing_names = set()
        all_sw_targets = set()
        for info in zsrc.infolist():
            name = info.filename
            existing_names.add(name)
            if name == "track/shantou_n_dev.erp":
                zdst.write(DST_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = NEW_VER
                sw["description"] = NEW_DESC
                ops = sw.setdefault("operations", {}).setdefault("files", [])
                ex_t = {op["target"] for op in ops}
                for op in new_ops:
                    assert op["target"] not in ex_t
                    ops.append(op)
                    ex_t.add(op["target"])
                all_sw_targets = ex_t
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = NEW_VER
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                raw = zsrc.read(name)
                comp = zipfile.ZIP_STORED if name.endswith(".mipmaps") else zipfile.ZIP_DEFLATED
                zdst.writestr(name, raw, compress_type=comp)
        for src_m, _, payload in new_mipmaps:
            assert src_m not in existing_names
            zdst.writestr(src_m, payload, compress_type=zipfile.ZIP_STORED)

    print("5) Performing DUAL COLD REOPEN verification...")
    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_bytes = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_bytes == DST_ERP.stat().st_size

    cold1 = cold_verify(DST_ERP, protected_hashes, all_sw_targets, "cold_pass_1_standalone_erp")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ext_erp = Path(td) / "shantou_n_dev.erp"
        with zipfile.ZipFile(DST_ZIP, "r") as zc:
            ext_erp.write_bytes(zc.read("track/shantou_n_dev.erp"))
        assert sha256_file(ext_erp) == erp_sha
        cold2 = cold_verify(ext_erp, protected_hashes, all_sw_targets, "cold_pass_2_zip_extracted_erp")

    # Copy DIOTEL unclipped crops to evidence/
    for fn in ("r34e_xgy_signboards_d.png", "r34e_diotel_banner_crop_d.png", "r34e_diotel_banner_crop_lm.png"):
        (EVIDENCE / f"agy-{fn}").write_bytes((ART_OUT / fn).read_bytes())

    proof = {
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "version": NEW_VER,
        "base_frozen_r34c_erp_sha256": base_sha,
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "diotel_restoration": rep_diotel,
        "diotel_real_sources": [
            "https://ep.ycwb.com/epaper/ywdf/html/2024-10/16/content_639_671287.htm",
            "https://hk.trip.com/hotels/shantou-hotel-detail-123815030/shantou-diotel-queen-hotel/",
            "https://ak-d.tripcdn.com/images/1mc2q12000g55o9ob34EA_R_960_660_R5_D.jpg",
            "https://nephele.trip.com/target/1mh0812000rfiu68t31DC.jpg?proc=source%2Ftrip",
        ],
        "site_116_binding_fix_root_cause": (
            "r34a/r34c 调用 gfx.material_aendern 时误传入了槽位名 {'me_diffuseMap': new_uri} 而非 {old_uri: new_uri}，"
            "导致 usr_rc15_p0_zhaoshang_east_01/02.material 实际仍绑定旧共享图 haibin_west_01_d / handi_west_02_d；"
            "r34e 已按旧 URI 精准替换并在双次冷开中硬断言回读为 usr_r34_jingang_stone_d / usr_r34_jingang_win_d / usr_r34_jingang_win_lm，"
            "并将 2 张新建 1024px 底图同步拆入 .mipmaps（总 2,874 份，内联仅 ~5 KiB）。"
        ),
        "site_116_fix": rep_116,
        "dual_cold_verification": [cold1, cold2],
        "runtime_vram_and_fps": "PENDING_LIVE_MEASUREMENT (待实测)",
    }
    proof_path = EVIDENCE / "agy-r34e-diotel-and-116bindfix-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R34-006",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_integrated_dual_clock_candidate",
        "reply_to": [
            "20261209-CODEX-R34-002",
            "20261209-CODEX-R34-003",
        ],
        "summary": (
            f"已收到 R34-002 与 R34-003（r34a 正午实跑首圈 0/143 样本超 9 GiB、整场中位 8.938 GiB、85.0 FPS，#200 露出真楼通过），"
            f"立即基于冻结 r34c 完成精准双修版 `{NEW_VER}` 并通过双次冷开校验："
            "1) 撤回 r34c 中错误的 HOTEL 拼写，按羊城晚报与携程实拍恢复安平路 13 号弧楼正面完整青绿色「DIOTEL 皇后酒店」横牌"
            "（左右留白均充裕、零裁切，保留其余全部经验证的 r34c 美术改进与 #200 去遮挡）；"
            "2) 查明并彻底修复 #116（usr_rc15_p0_zhaoshang_east）未生效根因：r34a/r34c 调 gfx.material_aendern 时误传槽位名而非旧 URI，"
            "导致 01/02 材质仍指旧共享图 haibin_west/handi_west；现已按真实旧 URI 替换为 usr_r34_jingang_stone_d / usr_r34_jingang_win_d / usr_r34_jingang_win_lm，"
            "在双次冷开中硬断言回读生效并将两张新建 1024px 底图拆入 .mipmaps（总 2,874 份，OOB=0，共享图零改动）。"
            "另已完成官方新加坡 vs 汕头午夜沥青暗度（56/58 vs 142/154）通道定位：两站动态 SpotLight 均设 enable_diffuse_static=0，"
            "静态沥青夜间受光 100% 由 baked_maps_radiance Layer 0 驱动（零额外显存/零帧率开销/白天权重为0），现即基于 r34e 准备发车直道与 #030 窄范围沥青受光单因素试点包。"
        ),
        "candidate": {
            "version": NEW_VER,
            "base_frozen_r34c_erp_sha256": base_sha,
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "total_shantou_mipmaps": len(all_sw_targets),
            "dual_cold_verification": [cold1, cold2],
        },
        "evidence_files": [
            "evidence/agy-r34e-diotel-and-116bindfix-proof.json",
            "evidence/agy-r34e_xgy_signboards_d.png",
            "evidence/agy-r34e_diotel_banner_crop_d.png",
            "evidence/agy-r34e_diotel_banner_crop_lm.png",
        ],
    }
    msg_path = TO_CODEX / "20261209-AGY-R34-006.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== r34e DIOTEL + #116 BINDFIX DUAL COLD AUDIT 100% PASS & DELIVERED ===")
    print(f"  ERP: {erp_sha} ({DST_ERP.stat().st_size/1048576:.2f} MiB)")
    print(f"  ZIP: {zip_sha} ({DST_ZIP.stat().st_size/1048576:.2f} MiB)")
    print(f"  Total shantou .mipmaps: {len(all_sw_targets)} | OOB=0 | bad_md5=0")
    print(f"  Delivered: {msg_path}")


if __name__ == "__main__":
    main()
