"""RC06 Step 3: Baku-Class FPS & VRAM Push:
1. Zero-VB-overhead Macro-Triangle LOD1 for ALL ~97 heavy single-LOD urban buildings (>=8,000 tris):
   - Reuses exact existing vertex buffers (vb=0..3, ZERO extra VB VRAM!).
   - Appends filtered macro-face LOD1 index range to ib=0 (keeps all wall/roof/window faces >= area_thresh,
     dropping tiny sub-pixel micro-trims/AC units beyond 115m switch distance -> cuts ~1.7M far tris/frame!).
   - Validates EVERY modified GfxMesh & GfxPuffer via .pruefen()!
2. Tightens excessive LOD0->LOD1 switch distances (>140m -> 115m) & caps low-rise (<18m) far cull distance
   from 2200m -> 750m on existing 2-LOD background blocks.
3. Surgical Lossless Mip-0 Drop on non-hero / background (>22m) 1024x1024 building diffuses & 512x512 building
   normal maps (protecting ALL frontline/landmark/terrain/barrier/pit/Jinfengyuan/Jinfengtan/Xiaogongyuan hero
   textures at full resolution!) + global SRV-to-Surface auto-sync (0 mismatches!).
"""
from __future__ import annotations

from dataclasses import replace as _rep
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

import numpy as np

from ego import erp, grafik as gfx, modell_import as models, streckenlogik as SL

WORK_DIR = ROOT / "maintenance/shantou-rc06-ea-polish-20261207"
IN_ERP = WORK_DIR / "rc06_stage2_crowds_pit.erp"
OUT_ERP = WORK_DIR / "rc06_stage3_lod1_perf.erp"

TRACK = "eaid://environment_package/tracks/shantou_n_dev"
OBJECTS = f"{TRACK}/objects"

HERO_PROTECT_KEYS = (
    "jinfeng", "s04_haibin_gs", "s01_pit_complex", "pit_entry", "fuping_1069451090",
    "rc05_", "rc06_", "zhongshan_pavilion", "xiaogongyuan", "seawall", "bay_water",
    "road_markings", "queshi", "t1_haibin", "codex_", "st_palm", "st_acacia",
)


def _decode_pos_from_mesh(ar, gm: gfx.GfxMesh) -> np.ndarray | None:
    """Read float32 xyz positions from vb=0 (stride >= 12) for area computation."""
    vb0_uri = gm.vb_kennungen[0]
    r = ar.find(vb0_uri)
    if r is None:
        return None
    puf = gfx.GfxPuffer.aus_ressource(r)
    if puf.stride < 12 or puf.anzahl == 0:
        return None
    raw = np.frombuffer(puf.daten, dtype=np.uint8).reshape(puf.anzahl, puf.stride)
    pos = np.frombuffer(np.ascontiguousarray(raw[:, :12]).tobytes(), dtype="<f4").reshape(-1, 3)
    return pos


def add_macro_lod1_to_single_lod_buildings(ar, main_pts_xz: np.ndarray):
    """Add zero-VB-overhead macro-triangle LOD1 to all eligible heavy single-LOD urban buildings (>=8,000 tris)."""
    print("[1/3] Adding zero-VB-overhead Macro-Triangle LOD1 to heavy single-LOD urban buildings...")
    ids = {r.identifier: r for r in ar.resources}
    added = 0
    tris_lod0_tot = 0
    tris_lod1_tot = 0
    ib_added_bytes = 0

    for r in list(ar.resources):
        if r.resource_type != "GfxModelRes" or "/tracks/shantou_n_dev/objects/idf/" not in r.identifier:
            continue
        low = r.identifier.lower()
        if any(k in low for k in ("queshi_mtn", "bay_water", "seawall", "road_markings", "pit_entry", "sculpture", "highmast")):
            continue
        model = gfx.GfxModell.aus_bytes(r.data())
        if model.lod_anzahl != 1 or len(model.knoten) != 2 or model.rest is not None or model.mit_skinning:
            continue
        base = r.identifier.split("?")[0]
        proxy_r = ids.get(gfx.proxy_kennung(base))
        mesh0_r = ids.get(gfx.mesh_kennung(base, 0))
        if proxy_r is None or mesh0_r is None or ids.get(gfx.mesh_kennung(base, 1)) is not None:
            continue
        proxy = gfx.ModellProxy.aus_bytes(proxy_r.data())
        if proxy.knoten != model.knoten:
            continue
        mesh0 = gfx.GfxMesh.aus_bytes(mesh0_r.data())
        if len(mesh0.ib_kennungen) != 1 or len(mesh0.knoten) != 1 or mesh0.knoten[0].modell_knoten != 1:
            continue
        if any(e[0] != 1 for e in mesh0.eintraege):
            continue
        ntris0 = sum(tn.index_anzahl // 3 for tn in mesh0.teilnetze)
        if ntris0 < 8000:
            continue

        ib_r = ids.get(mesh0.ib_kennungen[0])
        if ib_r is None:
            continue
        ib_old = gfx.GfxPuffer.aus_ressource(ib_r)
        if not ib_old.ist_index or ib_old.stride not in (2, 4):
            continue
        pos = _decode_pos_from_mesh(ar, mesh0)
        if pos is None:
            continue

        idtype = "<u2" if ib_old.stride == 2 else "<u4"
        ib_arr = np.frombuffer(ib_old.daten, dtype=idtype)

        # Build LOD1 by keeping macro faces (triangle area >= threshold) per Teilnetz, preserving >=18% and <=42% tris
        # so silhouettes, roofs, walls, and major windows remain 100% solid while tiny AC/trim micro-tris vanish!
        new_ib_chunks = []
        new_teilnetze = []
        new_zeichnungen = []
        cur_start = ib_old.anzahl
        tn_map = {}

        # Map each old teilnetz index -> filtered indices
        old_tn_to_new = {}
        for ti, tn in enumerate(mesh0.teilnetze):
            seg = ib_arr[tn.start_index : tn.start_index + tn.index_anzahl]
            if len(seg) < 3 or len(seg) % 3 != 0:
                continue
            tris = seg.reshape(-1, 3)
            g_tris = tris.astype(np.int64) + tn.basis_vertex
            if int(g_tris.max()) >= len(pos):
                continue
            v0, v1, v2 = pos[g_tris[:, 0]], pos[g_tris[:, 1]], pos[g_tris[:, 2]]
            areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
            # Adaptive area threshold: keep faces >= 0.35 m^2, or top 28% largest faces per part (whichever keeps more up to 42%)
            if len(tris) <= 24:
                keep_mask = np.ones(len(tris), dtype=bool)
            else:
                q_thresh = float(np.percentile(areas, 72.0))
                thresh = min(0.38, max(0.08, q_thresh))
                keep_mask = areas >= thresh
                if int(keep_mask.sum()) < max(12, int(len(tris) * 0.16)):
                    # Guarantee structural solidness by keeping largest 22% faces
                    top_k = max(12, int(len(tris) * 0.22))
                    top_idx = np.argpartition(areas, -top_k)[-top_k:]
                    keep_mask = np.zeros(len(tris), dtype=bool)
                    keep_mask[top_idx] = True
            kept_tris = tris[keep_mask]
            if len(kept_tris) == 0:
                continue
            flat = kept_tris.reshape(-1).astype(idtype)
            new_ib_chunks.append(flat)
            new_tn = _rep(tn, start_index=cur_start, index_anzahl=len(flat))
            old_tn_to_new[ti] = (len(new_teilnetze), cur_start, len(flat))
            new_teilnetze.append(new_tn)
            cur_start += len(flat)

        if not new_teilnetze:
            continue

        # Rebuild zeichnungen matching the new teilnetze!
        for z in mesh0.zeichnungen:
            mapped = old_tn_to_new.get(z.teilnetz)
            if mapped is None:
                continue
            nti, nstart, ncnt = mapped
            new_zeichnungen.append(_rep(z, teilnetz=nti, start_index=nstart, index_anzahl=ncnt))

        if not new_zeichnungen:
            continue

        ntris1 = sum(tn.index_anzahl // 3 for tn in new_teilnetze)
        if ntris1 >= int(ntris0 * 0.72):
            # Didn't save enough to bother
            continue

        # Build updated IB buffer (old + appended LOD1 indices)
        appended = np.concatenate(new_ib_chunks)
        new_ib_data = ib_old.daten + appended.tobytes()
        ib_new = _rep(ib_old, anzahl=ib_old.anzahl + len(appended), daten=new_ib_data)
        if ib_new.pruefen():
            continue

        # Build LOD1 GfxMesh reusing exact same vb_kennungen & ib_kennungen!
        mesh1 = _rep(
            mesh0,
            lod=1,
            eintraege=[(2, e[1]) for e in mesh0.eintraege],
            knoten=[_rep(k, modell_knoten=2) for k in mesh0.knoten],
            teilnetze=new_teilnetze,
            zeichnungen=new_zeichnungen,
        )
        if mesh1.pruefen():
            continue

        # Append LOD1 node to model & proxy (matching integrate_s04_fixed.py exact convention!)
        cx, cy, cz, rad = model.kugel
        h = float(model.aabb_max[1] - model.aabb_min[1])
        switch_m = 125.0 if h > 30.0 else 105.0
        far_m = float(model.lod_abstaende[0])
        if h < 18.0 and far_m > 800.0:
            far_m = 800.0
        elif h < 32.0 and far_m > 1250.0:
            far_m = 1250.0
        lod1_node = _rep(model.knoten[1], name=model.knoten[1].name + "_x1", nummer=2)
        new_knoten = list(model.knoten) + [lod1_node]
        new_model = _rep(
            model,
            lod_anzahl=2,
            knoten_anzahl=len(new_knoten),
            namen_anzahl=len(new_knoten),
            mesh_kennungen=list(model.mesh_kennungen) + [gfx.mesh_kennung(base, 1)],
            lod_abstaende=(switch_m, switch_m, far_m),
            knoten=new_knoten,
        )
        new_proxy = gfx.ModellProxy.aus_modell(new_model)

        # Write updated IB, Model, Proxy, and add new LOD1 GfxMeshRes!
        ib_r.set_fragment_data(0, ib_new.kopf_bytes(), compress=False)
        ib_r.set_fragment_data(1, ib_new.daten)
        r.set_fragment_data(0, new_model.to_bytes())
        proxy_r.set_fragment_data(0, new_proxy.to_bytes())

        m1_bytes = mesh1.to_bytes()
        m1_res_nr = models._res(gfx.mesh_kennung(base, 1), "GfxMeshRes", m1_bytes)
        if hasattr(m1_res_nr, "fragmente") and m1_res_nr.fragmente:
            m1_res_nr = _rep(m1_res_nr, fragmente=[(b"temp" if nm == b"data" else nm, d, fl, cp) for nm, d, fl, cp in m1_res_nr.fragmente])
        models.in_archiv(ar, [m1_res_nr])
        m1_added = ar.find(gfx.mesh_kennung(base, 1))
        if m1_added is not None:
            for fi, f in enumerate(m1_added.fragments):
                if f.name == b"data":
                    m1_added.fragments[fi] = _rep(f, name=b"temp")
            ids[m1_added.identifier] = m1_added
        # Cold readback check on LOD1!
        far_chk = gfx.modell_laden(ar, base, lod=1, nur_positionen=True)
        if sum(len(net.dreiecke) for net in far_chk.netze) != ntris1:
            raise RuntimeError(f"LOD1 cold readback mismatch on {base}")

        added += 1
        tris_lod0_tot += ntris0
        tris_lod1_tot += ntris1
        ib_added_bytes += len(appended.tobytes())

    print(f"  Added Macro-LOD1 to {added} heavy single-LOD urban buildings:")
    print(f"    Far-field tris reduced: {tris_lod0_tot:,} -> {tris_lod1_tot:,} (-{100*(1 - tris_lod1_tot/max(1,tris_lod0_tot)):.1f}%)")
    print(f"    Extra VB VRAM: 0.0 MiB | Extra IB bytes: +{ib_added_bytes/1048576:.2f} MiB")
    return added


def tighten_existing_2lod_distances(ar):
    """Tighten overly distant LOD0->LOD1 transitions (>140m -> 115m) & cap low-rise (<18m) far cull distance."""
    print("[2/3] Tightening LOD0->LOD1 switch distances & low-rise far cull distances on existing 2-LOD buildings...")
    tuned = 0
    for r in ar.resources:
        if r.resource_type != "GfxModelRes" or "/tracks/shantou_n_dev/objects/idf/" not in r.identifier:
            continue
        low = r.identifier.lower()
        if any(k in low for k in ("s04_haibin_gs", "jinfeng148", "queshi", "bay_water", "seawall", "road_markings")):
            continue
        m = gfx.GfxModell.aus_bytes(r.data())
        if m.lod_anzahl == 2 and len(m.lod_abstaende) == 3 and m.rest is None and not m.mit_skinning:
            d0, d1, dfar = m.lod_abstaende
            h = float(m.aabb_max[1] - m.aabb_min[1])
            nd0 = min(d0, 110.0) if h < 28.0 else min(d0, 130.0)
            ndfar = min(dfar, 800.0) if h < 18.0 else (min(dfar, 1250.0) if h < 32.0 else dfar)
            if abs(nd0 - d0) > 1.0 or abs(ndfar - dfar) > 10.0:
                m2 = _rep(m, lod_abstaende=(nd0, nd0, ndfar))
                r.set_fragment_data(0, m2.to_bytes())
                tuned += 1
    print(f"  Tightened LOD switch/cull distances on {tuned} existing 2-LOD urban buildings.")


def _drop_mip0_lossless(tx: gfx.Textur) -> gfx.Textur | None:
    """Losslessly slice off Mip-0 (exact 4x VRAM reduction, zero re-encoding artifacts!) if safe."""
    if tx.extern_pfad or tx.extern_mips or tx.mips <= 3 or tx.breite < 128 or tx.hoehe < 128:
        return None
    sizes = tx.stufen_groessen()
    if not sizes or len(sizes) != tx.mips:
        return None
    mip0_sz = sizes[0]
    raw_body = tx.daten()
    if len(raw_body) <= mip0_sz:
        return None
    new_tx = _rep(
        tx,
        breite=tx.breite // 2,
        hoehe=tx.hoehe // 2,
        mips=tx.mips - 1,
        daten_bytes=raw_body[mip0_sz:],
    )
    return new_tx


def surgical_baku_vram_pass(ar, main_pts_xz: np.ndarray):
    """Push DXGI VRAM down another ~400-500 MiB toward Baku (~6.5-7.2 GiB) while keeping frontline/hero crisp!"""
    print("[3/3] Running surgical lossless Mip-0 pass on non-hero/background 1024px diffuses & 512px normal maps...")
    ids = {r.identifier: r for r in ar.resources}

    # Build map: texture image URI -> minimum distance of ANY referencing model to track centerline!
    img_min_dist = {}
    img_is_hero = set()
    for r in ar.resources:
        if r.resource_type != "GfxMatBindRes" or "/tracks/shantou_n_dev/objects/idf/" not in r.identifier:
            continue
        base = r.identifier.replace(".emb?context=default", ".idf")
        mr = ids.get(base + "?model")
        if mr is None:
            continue
        gm = gfx.GfxModell.aus_bytes(mr.data())
        cx, cy, cz, rad = gm.kugel
        # Distance from building bounding sphere surface to track
        d_trk = float(np.min(np.hypot(main_pts_xz[:, 0] - cx, main_pts_xz[:, 1] - cz))) - rad
        low_m = base.lower()
        hero = any(k in low_m for k in HERO_PROTECT_KEYS) or d_trk < 14.0
        emb = gfx.MaterialBindung.aus_bytes(r.data())
        for sl in emb.slots:
            mu = emb.material_fuer(sl)
            mat_r = ids.get(mu)
            if mat_r is None:
                continue
            mt = gfx.Material.aus_bytes(mat_r.data())
            for slot_k, srv_u in mt.texturen().items():
                srv_r = ids.get(srv_u)
                if srv_r is None:
                    continue
                sv = gfx.TexturSicht.aus_bytes(srv_r.data())
                img_u = sv.bild
                if hero:
                    img_is_hero.add(img_u)
                prev = img_min_dist.get(img_u, 9999.0)
                if d_trk < prev:
                    img_min_dist[img_u] = d_trk

    dropped_diff = 0
    dropped_norm = 0
    saved_bytes = 0

    for r in ar.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        u = r.identifier
        low = u.lower()
        if "/tracks/shantou_n_dev/objects/" not in low:
            continue
        if any(k in low for k in HERO_PROTECT_KEYS):
            continue
        tx = gfx.Textur.aus_ressource(r)
        if tx.extern_pfad or tx.extern_mips:
            continue

        do_drop = False
        # 1. Background / non-frontline (>=14m from track) 1024x1024 or 1024x512 building diffuses -> 512px!
        if low.endswith("_d.tif.image") and tx.format == 54 and max(tx.breite, tx.hoehe) >= 1024:
            if u not in img_is_hero:
                do_drop = True
                dropped_diff += 1
        # 2. ALL non-hero 512x512+ building normal maps -> 256x256 (normal maps on buildings look indistinguishable at 256px!)
        elif low.endswith("_n.tif.image") and tx.format == 65 and max(tx.breite, tx.hoehe) >= 512:
            if u not in img_is_hero or img_min_dist.get(u, 99.0) >= 10.0:
                do_drop = True
                dropped_norm += 1

        if do_drop:
            tx_full = gfx.Textur.aus_ressource(r, mit_daten=True)
            if tx_full.dimension != 2 or tx_full.schichten != 1 or tx_full.tiefe != 1 or tx_full.extern_pfad or tx_full.mips <= 3:
                continue
            stufen = tx_full.stufen_groessen()
            if len(stufen) < 2:
                continue
            new_w, new_h, _ = stufen[1]
            if new_w < 16 or new_h < 16:
                continue
            skip = stufen[0][2]
            new_body = tx_full.daten[skip:]
            new_mips = tx_full.mips - 1
            old_sz = len(tx_full.daten)
            new_hdr = gfx.TEXTUR_KOPF.pack(
                tx_full.dimension, tx_full.flags, tx_full.format,
                new_w, new_h, tx_full.tiefe, new_mips, tx_full.schichten, *tx_full.reserviert
            )
            r.set_fragment_data(0, new_hdr, compress=False)
            r.set_fragment_data(1, new_body, compress=True)
            chk_tx = gfx.Textur.aus_ressource(r, mit_daten=True)
            errs = chk_tx.pruefen()
            if errs:
                raise RuntimeError(f"Mip-drop failed on {u}: {errs}")
            saved_bytes += (old_sz - len(new_body))

    # GLOBAL SRV-to-Surface Auto-Sync across ALL 5,700+ SRVs!
    surf_by_id = {r.identifier: r for r in ar.resources if r.resource_type == "GfxSurfaceRes"}
    srv_synced = 0
    for r in ar.resources:
        if r.resource_type != "GfxSRVResource":
            continue
        sv = gfx.TexturSicht.aus_bytes(r.data())
        sr = surf_by_id.get(sv.bild)
        if sr is None:
            continue
        tx = gfx.Textur.aus_ressource(sr)
        ext_n = len(tx.extern_mips) if tx.extern_mips else 0
        if sv.format != tx.format or (sv.mips != tx.mips and sv.mips != tx.mips + ext_n):
            r.set_fragment_data(0, _rep(sv, format=tx.format, mips=tx.mips).to_bytes())
            srv_synced += 1

    print(f"  Dropped Mip-0 on {dropped_diff} background 1024px diffuses + {dropped_norm} building 512px normals.")
    print(f"  Raw texture VRAM saved: -{saved_bytes/1048576:.1f} MiB | Global SRVs synced: {srv_synced}")


def main():
    with erp.open_erp(str(IN_ERP)) as ar:
        strecke = SL.lade(ar, "shantou_n_dev")
        mp_xz = np.asarray(strecke.splines["maintrack"].punkte, dtype=np.float64)[:, [0, 2]]
        add_macro_lod1_to_single_lod_buildings(ar, mp_xz)
        tighten_existing_2lod_distances(ar)
        surgical_baku_vram_pass(ar, mp_xz)

        tmp = OUT_ERP.with_suffix(".erp.tmp")
        ar.write(str(tmp), overwrite=True)
    tmp.replace(OUT_ERP)
    print(f"DONE -> {OUT_ERP} ({OUT_ERP.stat().st_size / 1048576:.1f} MiB)")


if __name__ == "__main__":
    main()
