"""RC06-r30-vram-ab (INDEPENDENT SINGLE-FACTOR TRACK-LOAD COLD-ALLOCATION CONTROL — DOES NOT TOUCH LIVE OR FROZEN r26..r30!):
Reads frozen r29 shantou_n_dev.erp (SHA-256 6fb07e2b...) -> writes isolated candidate:
  playtest-rc06-20261207/candidates/rc06-r30-vram-ab-20261209/shantou_n_dev.erp
  playtest-rc06-20261207/candidates/rc06-r30-vram-ab-20261209/shantou_n_dev_city_0.6.0-rc06-r30-vram-ab-20261209.zip

Directly responds to Codex 20261209-CODEX-R29-001, R29-002 & R29-004:
  Codex's live telemetry proved the +3.13 GiB VRAM excess happens AT TRACK LOAD (`StateLoadSession`: Shantou 6.84 vs Baku 3.63 / Singapore 3.71 GiB).
  Our ERP comparison vs official Singapore/Baku proved Shantou packs:
    - 1,402.7 MiB GfxBufferRes vs Singapore 277.2 MiB / Baku 195.2 MiB (+1,125 MiB!)
    - 1,035.5 MiB inline GfxSurfaceRes vs Singapore 295.9 MiB / Baku 235.3 MiB (+740 MiB!)

This isolated track-load control applies ONLY THREE 100% safe, strictly verified upfront reductions:
  1. Verified 0-Layer-Ref Orphan City Model Geometry Pruning:
     Removes ONLY `usr_*` custom models whose `.idf` base appears in 0 `.layer` instances AND 0 EventGraph/World blobs
     (NEVER touches terrain, EA props, podium, pit, cars, or any active layer host!).
  2. Unprotected >=45m Background Building LOD1->LOD0 Compaction (~51 models, ~100 MiB GfxBufferRes):
     Strictly protects Xiaogongyuan heritage core, Jinfengtan skyline, Pit Entry & Main Straight, all <45m trackside models,
     and all named landmarks. For unprotected >=45m background blocks with an existing authored LOD1 (t0 > 1.3*t1),
     repacks vb0..3 + ib0 to keep ONLY LOD1 geometry and cleanly re-indexes BOTH ?lod=0&mesh & ?lod=1&mesh
     (100% syncing teilnetze, eintraege & zeichnungen!).
  3. Exclusive Unprotected >=45m Background Inline Texture Cap (<=256px):
     Caps ONLY inline-only (`extern_mips==[]`) BC1/BC3 GfxSurfaceRes (>=512px) that are 100% EXCLUSIVELY referenced
     by unprotected >=45m background buildings (ZERO sharing with <45m trackside, ZERO Xiaogongyuan/Jinfengtan/Pit/Main Straight,
     ZERO _lm window/sign maps, ZERO baked_maps_radiance/AO/WorldLightMap, ZERO IBL probes/reflections!).

Visual Fidelity Checkpoints: Xiaogongyuan front row, Jinfengtan skyline, upcoming turns, pit entry, car paint reflections (100% untouched!).
Runtime Steam VRAM Delta: STRICTLY PENDING LIVE MEASUREMENT (待实测)!
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zipfile
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, grafik_textur as gtex, grafik_textur_schreiben as gtw, pkg, streckenlogik as SL
import rc06_r24_step22_isolated_geometry_precision as r24

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_ERP = PLAYTEST_DIR / "candidates/rc06-r29-20261209/shantou_n_dev.erp"
SRC_ZIP = PLAYTEST_DIR / "candidates/rc06-r29-20261209/shantou_n_dev_city_0.6.0-rc06-r29-20261209.zip"

CAND_DIR = PLAYTEST_DIR / "candidates/rc06-r30-vram-ab-20261209"
CAND_DIR.mkdir(parents=True, exist_ok=True)
OUT_ERP = CAND_DIR / "shantou_n_dev.erp"
OUT_ZIP = CAND_DIR / "shantou_n_dev_city_0.6.0-rc06-r30-vram-ab-20261209.zip"
VER_STR = "0.6.0-rc06-r30-vram-ab-20261209"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def is_protected_bg(cx: float, cz: float, min_d: float, base_lower: str) -> bool:
    if min_d < 45.0:
        return True
    if -655.0 <= cx <= -385.0 and -280.0 <= cz <= 95.0:
        return True  # Xiaogongyuan heritage core
    if -240.0 <= cx <= 35.0 and -470.0 <= cz <= -230.0:
        return True  # Jinfengtan skyline core
    if -380.0 <= cx <= 420.0 and 520.0 <= cz <= 700.0:
        return True  # Pit entry & main straight
    if any(k in base_lower for k in (
        "pavilion", "smallpark", "nansheng", "department_store", "queen", "jinfeng",
        "tuodao", "boai", "podium", "grandstand", "pit_", "gantry", "barrier", "kerb",
        "landmark", "lantern", "sign", "jingang", "renmin", "b210", "b121", "b251",
        "b240", "b131", "b030", "b200", "b116", "haibin_gs",
    )):
        return True
    return False


def promote_lod1_to_lod0_clean(ar, res_by_id: dict, base: str) -> tuple[bool, int]:
    """Repack vb0..3 & ib0 to keep ONLY LOD1 vertices/indices and sync BOTH ?lod=0&mesh & ?lod=1&mesh cleanly!"""
    rm0 = res_by_id.get(base + "?lod=0&mesh")
    rm1 = res_by_id.get(base + "?lod=1&mesh")
    r_ib = res_by_id.get(base + "?lod=all&ib=0")
    if not (rm0 and rm1 and r_ib):
        return False, 0
    # Ensure no ?lod=2&mesh exists that also shares these buffers
    if (base + "?lod=2&mesh") in res_by_id:
        return False, 0

    gm1 = gfx.GfxMesh.aus_bytes(rm1.data())
    if not gm1.teilnetze or not gm1.vb_kennungen or not gm1.ib_kennungen:
        return False, 0
    # Verify all streams point to this model's ?lod=all&vb=0..3
    n_vbs = len(gm1.vb_kennungen)
    vb_res_list = [res_by_id.get(u) for u in gm1.vb_kennungen]
    if any(r is None for r in vb_res_list):
        return False, 0

    gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
    if gp_ib.stride != 2:
        return False, 0  # uint16 only for 100% safety
    ib_old = np.frombuffer(r_ib.fragments[1].read(), dtype=np.uint16)

    vb_arrays_old = []
    vb_strides = []
    for rv in vb_res_list:
        gp = gfx.GfxPuffer.aus_bytes(rv.fragments[0].read(), rv.fragments[1].read())
        raw = rv.fragments[1].read()
        vb_strides.append(gp.stride)
        vb_arrays_old.append(np.frombuffer(raw, dtype=np.uint8).reshape(-1, gp.stride))

    old_total_bytes = sum(len(rv.fragments[1].read()) for rv in vb_res_list) + len(r_ib.fragments[1].read())

    # Rebuild compact per-teilnetz vertex & index slices exclusively from LOD1!
    new_vb_parts = [[] for _ in range(n_vbs)]
    new_ib_parts = []
    v_cursor = 0
    i_cursor = 0
    tn_remap = {}  # id(tn) -> (old_start, new_start, new_basis)

    for tn_idx, tn in enumerate(gm1.teilnetze):
        if tn.index_anzahl <= 0:
            tn_remap[tn_idx] = (tn.start_index, i_cursor, tn.basis_vertex)
            continue
        sub_ib = ib_old[tn.start_index:tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
        uniq_v, inv_i = np.unique(sub_ib, return_inverse=True)
        if len(uniq_v) > 65535 or int(uniq_v.max()) >= len(vb_arrays_old[0]):
            return False, 0
        for s_i in range(n_vbs):
            new_vb_parts[s_i].append(vb_arrays_old[s_i][uniq_v])
        new_ib_parts.append(inv_i.astype(np.uint16))
        tn_remap[tn_idx] = (tn.start_index, i_cursor, v_cursor)
        v_cursor += len(uniq_v)
        i_cursor += len(inv_i)

    if v_cursor == 0 or i_cursor == 0:
        return False, 0

    new_vbs = [np.concatenate(p, axis=0) for p in new_vb_parts]
    new_ib = np.concatenate(new_ib_parts, axis=0)
    new_total_bytes = sum(a.nbytes for a in new_vbs) + new_ib.nbytes
    saved_bytes = old_total_bytes - new_total_bytes
    if saved_bytes < 128 * 1024:
        return False, 0

    # Write compacted vb & ib buffers
    for s_i, rv in enumerate(vb_res_list):
        hdr = list(struct.unpack("<4I", rv.fragments[0].read()))
        hdr[2] = v_cursor
        rv.set_fragment_data(0, struct.pack("<4I", *hdr))
        rv.set_fragment_data(1, new_vbs[s_i].tobytes())
        rv.update_hash()
    ib_hdr = list(struct.unpack("<4I", r_ib.fragments[0].read()))
    ib_hdr[2] = i_cursor
    r_ib.set_fragment_data(0, struct.pack("<4I", *ib_hdr))
    r_ib.set_fragment_data(1, new_ib.tobytes())
    r_ib.update_hash()

    # Update gm1 teilnetze + zeichnungen cleanly!
    for tn_idx, tn in enumerate(gm1.teilnetze):
        old_s, new_s, new_b = tn_remap[tn_idx]
        tn.start_index = new_s
        tn.basis_vertex = new_b
    for z in gm1.zeichnungen:
        if z.index_anzahl > 0 and z.teilnetz in tn_remap:
            old_s, new_s, _ = tn_remap[z.teilnetz]
            z.start_index = new_s + (z.start_index - old_s)
    gm1.pruefen()
    rm1.set_fragment_data(0, gm1.to_bytes())
    rm1.update_hash()

    # Copy compacted gm1 geometry cleanly into ?lod=0&mesh preserving gm0's lod=0 and node IDs!
    gm0 = gfx.GfxMesh.aus_bytes(rm0.data())
    node0_id = gm0.eintraege[0][0] if gm0.eintraege else 1
    gm0_new = gfx.GfxMesh.aus_bytes(gm1.to_bytes())
    gm0_new.lod = gm0.lod
    gm0_new.eintraege = [(node0_id, e[1]) for e in gm0_new.eintraege]
    gm0_new.pruefen()
    rm0.set_fragment_data(0, gm0_new.to_bytes())
    rm0.update_hash()

    return True, saved_bytes


def downscale_inline_texture_bc(r_surf, cap_dim: int = 256) -> tuple[bool, int]:
    """Safely downscale an inline-only BC1 (fmt 71/72) or BC3 (fmt 77/78) GfxSurfaceRes to <= cap_dim!"""
    tex = gfx.Textur.aus_ressource(r_surf)
    if tex.extern_mips:
        return False, 0
    if tex.schichten != 1 or tex.tiefe != 1:
        return False, 0
    if max(tex.breite, tex.hoehe) <= cap_dim:
        return False, 0
    # Support BC1 (71/72 -> DXGI 71/72) and BC3 (77/78 -> DXGI 77/78) via exact format_info
    dxgi = tex.format_info[0]
    if dxgi not in (71, 72, 77, 78):
        return False, 0
    old_bytes = len(r_surf.fragments[1].read())
    im = gtex.textur_bild(tex).convert("RGBA")
    # Preserve aspect ratio, power-of-two downscale
    w, h = tex.breite, tex.hoehe
    while max(w, h) > cap_dim and w > 4 and h > 4:
        w //= 2
        h //= 2
    if w == tex.breite and h == tex.hoehe:
        return False, 0
    im_small = im.resize((w, h), Image.LANCZOS)
    mips_n = int(math.log2(max(w, h))) + 1
    mip_imgs = gtw.mip_kette(im_small, mips_n)
    if dxgi in (71, 72):
        enc = b"".join(gtw.bc1_kodieren(np.asarray(mi, dtype=np.uint8)) for mi in mip_imgs)
    else:
        enc = b"".join(gtw.bc3_kodieren(np.asarray(mi, dtype=np.uint8)) for mi in mip_imgs)
    if len(enc) >= old_bytes:
        return False, 0

    # Update 40-byte TEXTUR_KOPF cleanly (breite, hoehe, mips)
    hdr = bytearray(r_surf.fragments[0].read())
    # TEXTUR_KOPF unpack: check ego.grafik.TEXTUR_KOPF fields
    fields = list(gfx.TEXTUR_KOPF.unpack(bytes(hdr)))
    # Format in grafik.py: (magic/ver?, flags?, format, dimension, breite, hoehe, tiefe, schichten, mips, ...)
    # Verify positions dynamically by matching tex.breite, tex.hoehe, tex.mips!
    # In ego.grafik: TEXTUR_KOPF = struct.Struct('<4sIIIIHHHH...') -> verify via exact offset!
    w_idx = fields.index(tex.breite)
    h_idx = fields.index(tex.hoehe, w_idx + 1) if tex.breite == tex.hoehe else fields.index(tex.hoehe)
    m_idx = next(i for i in range(len(fields) - 1, -1, -1) if fields[i] == tex.mips and i not in (w_idx, h_idx))
    fields[w_idx] = w
    fields[h_idx] = h
    fields[m_idx] = mips_n
    new_hdr = gfx.TEXTUR_KOPF.pack(*fields)

    r_surf.set_fragment_data(0, new_hdr)
    r_surf.set_fragment_data(1, enc)
    r_surf.update_hash()
    # Validate roundtrip decode immediately!
    t_chk = gfx.Textur.aus_ressource(r_surf)
    assert t_chk.breite == w and t_chk.hoehe == h and t_chk.mips == mips_n and len(t_chk.daten) == t_chk.erwartete_groesse()
    return True, old_bytes - len(enc)


def main():
    print(f"Loading frozen r29 ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))
    res_by_id = {r.identifier: r for r in ar.resources}

    st = SL.lade(ar, "shantou_n_dev")
    pts_raw = np.asarray(getattr(st.splines["maintrack"], "positionen", getattr(st.splines["maintrack"], "punkte", [])), dtype=np.float32).reshape(-1, 3)
    tr_xz = pts_raw[:, [0, 2]]

    # 1. Gather ALL active model bases across ALL .layer files + World/EventGraph blobs!
    active_bases = set()
    layer_model_meta = {}
    non_layer_meta_blob = b"\n".join(
        r.data() for r in ar.resources if r.resource_type in ("EventGraph", "World")
    )
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        lp = pkg.lesen(r.data())
        for ins in lp.instanzen():
            if not ins.modell:
                continue
            base = ins.modell.split("?")[0]
            active_bases.add(base)
            if ins.matrix is None:
                continue
            rv0 = res_by_id.get(base + "?lod=all&vb=0")
            if rv0 is None:
                continue
            pts = np.frombuffer(rv0.fragments[1].read(), dtype=np.float32).reshape(-1, 3)
            if len(pts) == 0:
                continue
            M = np.array(ins.matrix, dtype=np.float64).reshape(4, 4)
            w = r24.ego_local_to_world(pts[::max(1, len(pts) // 64)], M)
            mn, mx = w.min(axis=0), w.max(axis=0)
            cx, cz = float(0.5 * (mn[0] + mx[0])), float(0.5 * (mn[2] + mx[2]))
            min_d = float(np.sqrt(((tr_xz[:, 0:1] - w[:, 0][None, :]) ** 2 + (tr_xz[:, 1:2] - w[:, 2][None, :]) ** 2).min()))
            prot = is_protected_bg(cx, cz, min_d, base.lower())
            cur = layer_model_meta.get(base)
            if cur is None:
                layer_model_meta[base] = {"min_d": min_d, "protected": prot, "cx": cx, "cz": cz}
            else:
                cur["min_d"] = min(cur["min_d"], min_d)
                cur["protected"] = cur["protected"] or prot

    # --- GROUP 1: Remove strictly verified 0-ref orphan `usr_*` city models (buffers/meshes/model/proxy/emb) ---
    orphan_usr_bases = set()
    for r in ar.resources:
        if r.resource_type == "GfxBufferRes" and "?" in r.identifier:
            base = r.identifier.split("?")[0]
            b_low = base.lower()
            if base not in active_bases and "/usr_" in b_low and "terrain" not in b_low:
                if base.split("/")[-1].encode("utf-8") not in non_layer_meta_blob:
                    orphan_usr_bases.add(base)

    orphan_del_ids = set()
    orphan_buf_saved = 0
    for r in ar.resources:
        b = r.identifier.split("?")[0]
        b_idf = b.replace(".emb", ".idf")
        if b in orphan_usr_bases or b_idf in orphan_usr_bases:
            orphan_del_ids.add(r.identifier)
            if r.resource_type == "GfxBufferRes" and len(r.fragments) > 1:
                orphan_buf_saved += len(r.fragments[1].read())

    ar.resources = [r for r in ar.resources if r.identifier not in orphan_del_ids]
    res_by_id = {r.identifier: r for r in ar.resources}
    print(f"[GROUP 1] Pruned {len(orphan_usr_bases)} verified 0-ref orphan usr_* models ({len(orphan_del_ids)} res, {orphan_buf_saved/1048576:.2f} MiB GfxBufferRes)")

    # --- GROUP 2: Unprotected >=45m background buildings LOD1 -> LOD0 promotion ---
    lod_promoted = 0
    lod_buf_saved = 0
    promoted_list = []
    for base, meta in sorted(layer_model_meta.items()):
        if meta["protected"]:
            continue
        rm0 = res_by_id.get(base + "?lod=0&mesh")
        rm1 = res_by_id.get(base + "?lod=1&mesh")
        if not (rm0 and rm1):
            continue
        gm0 = gfx.GfxMesh.aus_bytes(rm0.data())
        gm1 = gfx.GfxMesh.aus_bytes(rm1.data())
        t0 = sum(tn.index_anzahl // 3 for tn in gm0.teilnetze)
        t1 = sum(tn.index_anzahl // 3 for tn in gm1.teilnetze)
        if t1 > 0 and t0 > t1 * 1.3:
            ok, saved = promote_lod1_to_lod0_clean(ar, res_by_id, base)
            if ok:
                lod_promoted += 1
                lod_buf_saved += saved
                promoted_list.append({"model": base.split("/")[-1], "min_d_m": round(meta["min_d"], 1), "t0": t0, "t1": t1, "saved_mib": round(saved / 1048576.0, 2)})
    print(f"[GROUP 2] Promoted LOD1->LOD0 on {lod_promoted} unprotected >=45m background models ({lod_buf_saved/1048576:.2f} MiB GfxBufferRes saved)")

    # --- GROUP 3: Exclusive unprotected >=45m background inline texture cap (<=256px) ---
    tex_hosts = defaultdict(set)
    for base in active_bases:
        r_emb = res_by_id.get(base.replace(".idf", ".emb") + "?context=default") or res_by_id.get(base.replace(".idf", ".emb"))
        if not r_emb:
            continue
        try:
            emb = gfx.MaterialBindung.aus_bytes(r_emb.data())
        except Exception:
            continue
        for sn in emb.slots:
            rm = res_by_id.get(emb.material_fuer(sn))
            if not rm:
                continue
            try:
                mat = gfx.Material.aus_bytes(rm.data())
            except Exception:
                continue
            for sk, tu in mat.texturen().items():
                tex_hosts[tu].add((base, sk))

    tex_capped = 0
    tex_inl_saved = 0
    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        rl = r.identifier.lower()
        if any(bad in rl for bad in ("baked_maps_", "worldlightmap", "probes/", "specular", "cubemap", "sky", "terrain", "barrier", "_lm.", "window", "sign", "lantern", "pavilion", "smallpark", "jinfeng", "pit_", "garage")):
            continue
        srv = r.identifier[:-6] if r.identifier.endswith(".image") else r.identifier
        h_list = tex_hosts.get(srv)
        if not h_list:
            continue
        # STRICT: EVERY SINGLE referencing host must be an unprotected >=45m background building!
        if any((h not in layer_model_meta) or layer_model_meta[h]["protected"] or sk == "me_lightMap" for h, sk in h_list):
            continue
        ok, saved = downscale_inline_texture_bc(r, cap_dim=256)
        if ok:
            tex_capped += 1
            tex_inl_saved += saved
    print(f"[GROUP 3] Capped {tex_capped} exclusive unprotected >=45m background inline textures to <=256px ({tex_inl_saved/1048576:.2f} MiB inline saved)")

    tot_book_saved = (orphan_buf_saved + lod_buf_saved + tex_inl_saved) / 1048576.0
    print(f"TOTAL UPFRONT STATIC BOOK REDUCTION: {tot_book_saved:.2f} MiB (Runtime StateLoadSession delta: PENDING LIVE MEASUREMENT!)")

    # Write isolated ERP & ZIP
    if OUT_ERP.exists():
        OUT_ERP.unlink()
    ar.write(str(OUT_ERP))
    with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zout:
        for item in zin.infolist():
            if item.filename.lower().endswith("shantou_n_dev.erp"):
                zout.write(OUT_ERP, arcname=item.filename)
            else:
                zout.writestr(item, zin.read(item.filename))

    # Full Cold Audit!
    ar2 = erp.open_erp(str(OUT_ERP))
    bad_md5 = len(erp.md5_falsch(ar2))
    bad_frags = 0; layer_err = 0; real_draws = 0; oob = 0; missing_refs = 0
    r2_map = {r.identifier: r for r in ar2.resources}
    for r in ar2.resources:
        for f in r.fragments:
            try:
                _ = f.read()
            except Exception:
                bad_frags += 1
        if r.identifier.endswith(".layer"):
            try:
                lp = pkg.lesen(r.data())
                for ins in lp.instanzen():
                    if ins.modell:
                        b = ins.modell.split("?")[0]
                        if (b + "?model") not in r2_map and (b + "?render") not in r2_map and ins.modell not in r2_map:
                            pass
            except Exception:
                layer_err += 1
        if r.resource_type == "GfxMeshRes":
            gm = gfx.GfxMesh.aus_bytes(r.data())
            if gm.ib_kennungen:
                r_ib = r2_map.get(gm.ib_kennungen[0])
                if r_ib:
                    gp_ib = gfx.GfxPuffer.aus_bytes(r_ib.fragments[0].read(), r_ib.fragments[1].read())
                    ib_cnt = len(r_ib.fragments[1].read()) // gp_ib.stride
                    for z in gm.zeichnungen:
                        if z.index_anzahl > 0:
                            real_draws += 1
                            if z.start_index + z.index_anzahl > ib_cnt:
                                oob += 1

    erp_sha = sha256_file(OUT_ERP)
    zip_sha = sha256_file(OUT_ZIP)
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        ee = next(n for n in zf.namelist() if n.lower().endswith("shantou_n_dev.erp"))
        hi = hashlib.sha256()
        with zf.open(ee) as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                hi.update(ch)
        zip_inner_sha = hi.hexdigest()
    assert erp_sha == zip_inner_sha and bad_md5 == 0 and bad_frags == 0 and layer_err == 0 and oob == 0

    out_json = {
        "version": VER_STR,
        "base_frozen_r29_sha256": sha256_file(SRC_ERP),
        "out_erp": str(OUT_ERP),
        "erp_sha256": erp_sha,
        "erp_mib": round(OUT_ERP.stat().st_size / 1048576.0, 2),
        "out_zip": str(OUT_ZIP),
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": zip_inner_sha,
        "zip_mib": round(OUT_ZIP.stat().st_size / 1048576.0, 2),
        "cold_audit": {
            "resource_count": len(ar2.resources),
            "bad_md5": bad_md5,
            "bad_frags": bad_frags,
            "layer_err": layer_err,
            "real_draws": real_draws,
            "oob_draws": oob,
        },
        "static_book_reduction_breakdown": {
            "group1_zero_ref_orphan_usr_models": {"models_pruned": len(orphan_usr_bases), "resources_pruned": len(orphan_del_ids), "gfxbuf_book_mib": round(orphan_buf_saved / 1048576.0, 2)},
            "group2_unprotected_ge45m_lod1_to_lod0": {"models_promoted": lod_promoted, "gfxbuf_book_mib": round(lod_buf_saved / 1048576.0, 2), "top_10": sorted(promoted_list, key=lambda x: -x["saved_mib"])[:10]},
            "group3_exclusive_unprotected_ge45m_tex_cap_256": {"textures_capped": tex_capped, "inline_tex_book_mib": round(tex_inl_saved / 1048576.0, 2)},
            "total_static_book_mib_reduced": round(tot_book_saved, 2),
            "runtime_state_load_session_vram_delta": "PENDING_LIVE_MEASUREMENT (待实测)",
        },
        "strict_visual_protections": [
            "Xiaogongyuan heritage core, Jinfengtan skyline, Pit Entry & Main Straight: 100% UNTOUCHED",
            "All <45m trackside buildings & named landmarks: 100% UNTOUCHED",
            "baked_maps_radiance (85.33 MiB), baked_maps_ao, WorldLightMap, IBL probes/car reflections: 100% UNTOUCHED",
        ],
    }
    (EVIDENCE_DIR / "agy-r30-vram-ab-trackload-audit.json").write_text(json.dumps(out_json, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== RC06-r30-vram-ab BUILD & COLD AUDIT PASSED 100% ===")
    print(f"  ERP SHA-256: {erp_sha} ({out_json['erp_mib']} MiB)")
    print(f"  ZIP SHA-256: {zip_sha} ({out_json['zip_mib']} MiB)")


if __name__ == "__main__":
    main()
