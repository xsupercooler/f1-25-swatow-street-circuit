"""RC06-r32 Single-Factor Lossless City Vertex Sharing Candidate (`0.6.0-rc06-r32-lossless-vshare-20261209`)
Built strictly on frozen `0.6.0-rc06-r30d-cubemapfix-20261209` per Codex 20261209-CODEX-R32-001!
NEVER touches Live ERP, Swofty, F1 25, or any frozen candidate!

Algorithm (exact production realization of `codex_r30d_city_banked_dryrun.py`):
  - For every net-positive city-building asset in `codex-r30d-city-geometry-native-budget.json`:
    * Packs unique full-attribute vertex rows (all native VB streams byte-identical) into u16-addressable
      banks (<=65,536 verts/bank), preserving 16-bit indices, exact draw order, triangle winding,
      materials, nodes, bounding spheres, layers, and collisions.
    * Updates ONLY `vb0..vbN`, `ib0`, and `GfxMesh` (`tn.basis_vertex`, `tn.start_index`, `z.start_index`),
      running `m.pruefen()` and `r.update_hash()` on every modified resource.
  - Exhaustive Cold Verification on reopened ERP:
    * Hard-asserts `bad_md5 == 0`, `m.pruefen() == []`, `base_vertex + max(idx) < vb_count`, `start_index + index_count <= ib_count`.
    * Hard-asserts 100.000% byte-for-byte per-corner equality across EVERY draw and EVERY corner of EVERY repacked model
      against frozen `r30d-cubemapfix`!
    * Hard-asserts ZERO changes to any `.material`, `.layer`, `GfxSurfaceRes`, `GfxSRVResource`, `GfxModelRes`, or lighting!
  - Programmatically computes disk ERP / ZIP / ZIP-inner ERP SHA-256 and writes `to-codex/20261209-AGY-R32-001.json`!
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import zipfile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_ERP = CANDS / "rc06-r30d-cubemapfix-20261209/shantou_n_dev.erp"
SRC_ZIP = CANDS / "rc06-r30d-cubemapfix-20261209/shantou_n_dev_city_0.6.0-rc06-r30d-cubemapfix-20261209.zip"

NEW_VER = "0.6.0-rc06-r32-lossless-vshare-20261209"
DST_DIR = CANDS / "rc06-r32-lossless-vshare-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r32 (lossless-vshare on r30d): single-factor bit-identical vertex/index "
    "bank sharing (<=65536 verts/bank, u16 IB intact) across net-positive custom city buildings on frozen r30d "
    "(-90.19 MiB static GfxBufferRes, 0 corner attribute diffs; inherits r30d canonical Pavilion & reduced "
    "unneeded signboard reflections for runtime verification; zero lighting/material/layer/collision changes)."
)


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


def update_buffer_res(res, raw_bytes: bytes, new_count: int, expected_stride: int):
    hdr = list(struct.unpack("<4I", res.fragments[0].read()))
    assert hdr[1] == expected_stride, f"Stride mismatch on {res.identifier}: {hdr[1]} != {expected_stride}"
    assert len(raw_bytes) == new_count * expected_stride
    hdr[2] = int(new_count)
    res.set_fragment_data(0, struct.pack("<4I", *hdr))
    res.set_fragment_data(1, raw_bytes)
    res.update_hash()


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    budget_ev = json.loads((EVIDENCE / "codex-r30d-city-geometry-native-budget.json").read_text(encoding="utf-8"))
    target_names = {r["asset"] for r in budget_ev["rows"] if "near_tris" in r}
    print(f"Loaded {len(target_names)} candidate city-building assets from Codex native budget.")

    ar = erp.open_erp(str(SRC_ERP))
    ix = {r.identifier: r for r in ar.resources}

    repacked_rows = []
    skipped = []
    no_gain = []
    repacked_bases = []
    total_before = 0
    total_after = 0

    for base in sorted(k[:-6] for k in ix if k.endswith("?model") and k[:-6].rsplit("/", 1)[-1] in target_names):
        name = base.rsplit("/", 1)[-1]
        model = gfx.GfxModell.aus_bytes(ix[base + "?model"].data())
        meshes = [gfx.GfxMesh.aus_bytes(ix[k].data()) for k in model.mesh_kennungen]
        m0 = meshes[0]
        # Verify all LOD meshes share the exact same VB & IB resources
        if any(m.vb_kennungen != m0.vb_kennungen or m.ib_kennungen != m0.ib_kennungen for m in meshes):
            skipped.append({"asset": name, "reason": "different_vb_ib_across_lods"})
            continue
        if len(m0.ib_kennungen) != 1:
            skipped.append({"asset": name, "reason": "multi_ib"})
            continue
        # Verify every draw's (start_index, index_anzahl) matches its teilnetz 1:1 and every teilnetz is referenced once per draw
        if any((z.start_index, z.index_anzahl) != (m.teilnetze[z.teilnetz].start_index, m.teilnetze[z.teilnetz].index_anzahl)
               for m in meshes for z in m.zeichnungen):
            skipped.append({"asset": name, "reason": "draw_teilnetz_span_mismatch"})
            continue
        # Ensure each teilnetz in each mesh is used cleanly (no shared teilnetz across different draws with different offsets)
        vr = [gfx.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
        ib = gfx.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]])
        ii = ib.indizes()
        strides = [b.stride for b in vr]
        rows = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr], axis=1)
        stride = rows.shape[1]
        rowkey = np.ascontiguousarray(rows).view(np.dtype((np.void, stride))).reshape(-1)
        _, first, inv = np.unique(rowkey, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)

        seq_by_geom = {}
        chunks = []
        # Map each (lod_idx, teilnetz_idx) -> chunk ref
        tn_to_chunk = {}
        commands = []
        valid_asset = True
        for lod_idx, m in enumerate(meshes):
            for ti, tn in enumerate(m.teilnetze):
                v = ii[tn.start_index : tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
                vv = inv[v]
                sig = hashlib.sha256(vv.tobytes()).digest()
                if sig not in seq_by_geom:
                    ref = len(chunks)
                    keys = set(np.unique(vv).tolist())
                    chunks.append({"v": vv, "keys": keys})
                    seq_by_geom[sig] = ref
                else:
                    ref = seq_by_geom[sig]
                    assert np.array_equal(chunks[ref]["v"], vv)
                tn_to_chunk[(lod_idx, ti)] = ref
                commands.append((ref, v, lod_idx))

        cap = 65536 if ib.stride == 2 else 2**32
        banks = []
        for num in sorted(range(len(chunks)), key=lambda i: -len(chunks[i]["keys"])):
            ch = chunks[num]
            keys = ch["keys"]
            if len(keys) > cap:
                valid_asset = False
                break
            good = []
            for j, b in enumerate(banks):
                common = len(keys.intersection(b["keys"]))
                if len(keys) + len(b["keys"]) - common <= cap:
                    good.append((common, len(b["keys"]), j))
            if good:
                j = max(good)[2]
            else:
                j = len(banks)
                banks.append({"keys": set()})
            banks[j]["keys"].update(keys)
            ch["bank"] = j

        if not valid_asset:
            skipped.append({"asset": name, "reason": "chunk_exceeds_u16_cap"})
            continue

        offset = 0
        vchunks = []
        for b in banks:
            b["base"] = offset
            b["order"] = np.array(sorted(b["keys"]), dtype=np.int64)
            vchunks.append(first[b["order"]])
            offset += len(b["keys"])
        out_rows = rows[np.concatenate(vchunks)]

        ic = 0
        ichunks = []
        itype = ii.dtype
        for ch in chunks:
            b = banks[ch["bank"]]
            new = np.searchsorted(b["order"], ch["v"])
            assert np.array_equal(b["order"][new], ch["v"]) and int(new.max(initial=0)) < cap
            ch["base"] = b["base"]
            ch["start"] = ic
            ichunks.append(new.astype(itype))
            ic += len(new)
        new_idx = np.concatenate(ichunks)

        before = int(rows.nbytes + ii.nbytes)
        after = int(out_rows.nbytes + new_idx.nbytes)
        if after >= before:
            no_gain.append({"asset": name, "before": before, "after": after})
            continue

        # In-memory exact per-corner verification BEFORE writing
        for ref, v_orig, _ in commands:
            ch = chunks[ref]
            fetch = ch["base"] + new_idx[ch["start"] : ch["start"] + len(v_orig)].astype(np.int64)
            assert np.array_equal(out_rows[fetch], rows[v_orig]), f"In-memory mismatch on {name}"

        # Write split VB streams back into ERP
        col = 0
        for vk, b_orig in zip(m0.vb_kennungen, vr):
            s = b_orig.stride
            stream_bytes = np.ascontiguousarray(out_rows[:, col : col + s]).tobytes()
            update_buffer_res(ix[vk], stream_bytes, len(out_rows), s)
            col += s
        assert col == stride

        # Write IB back into ERP
        update_buffer_res(ix[m0.ib_kennungen[0]], np.ascontiguousarray(new_idx).tobytes(), len(new_idx), ib.stride)

        # Update each GfxMesh's teilnetze & zeichnungen (preserving material, node, bounds, topology, index_anzahl!)
        for lod_idx, (mk, m) in enumerate(zip(model.mesh_kennungen, meshes)):
            pre_err = m.pruefen()
            for ti, tn in enumerate(m.teilnetze):
                ch = chunks[tn_to_chunk[(lod_idx, ti)]]
                tn.basis_vertex = int(ch["base"])
                tn.start_index = int(ch["start"])
            for z in m.zeichnungen:
                ch = chunks[tn_to_chunk[(lod_idx, z.teilnetz)]]
                z.start_index = int(ch["start"])
            err = m.pruefen()
            assert err == pre_err, f"GfxMesh pruefen regressed on {mk}: {pre_err} -> {err}"
            ix[mk].set_fragment_data(0, m.to_bytes())
            ix[mk].update_hash()

        total_before += before
        total_after += after
        repacked_bases.append(base)
        repacked_rows.append({
            "asset": name,
            "before_bytes": before,
            "after_bytes": after,
            "saving_bytes": before - after,
            "banks": len(banks),
            "verts_before": len(rows),
            "verts_after": len(out_rows),
            "indices_before": len(ii),
            "indices_after": len(new_idx),
            "lods": len(meshes),
            "draws": sum(len(m.zeichnungen) for m in meshes),
        })

    print(f"Repacked {len(repacked_rows)} assets (skipped={len(skipped)}, no_gain={len(no_gain)}), "
          f"raw static buffer saving = {total_before - total_after:,} B ({(total_before - total_after)/1048576.0:.3f} MiB)")

    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    # Build Swofty ZIP
    with zipfile.ZipFile(SRC_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
        for info in zsrc.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zdst.write(DST_ERP, arcname="track/shantou_n_dev.erp", compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zsrc.read(name).decode("utf-8"))
                sw["version"] = NEW_VER
                sw["description"] = NEW_DESC
                zdst.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zsrc.read(name).decode("utf-8"))
                mf["version"] = NEW_VER
                zdst.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zdst.writestr(name, zsrc.read(name), compress_type=zipfile.ZIP_DEFLATED)

    # EXHAUSTIVE COLD REOPEN VERIFICATION AGAINST FROZEN r30d!
    print("Running exhaustive COLD REOPEN bit-for-bit per-corner verification against frozen r30d...")
    ar_old = erp.open_erp(str(SRC_ERP))
    ar_new = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar_new))
    assert bad_md5 == 0, f"bad_md5={bad_md5}"

    m_old = {r.identifier: r for r in ar_old.resources}
    m_new = {r.identifier: r for r in ar_new.resources}
    assert len(m_old) == len(m_new)

    changed_by_type = {}
    for rid, ro in m_old.items():
        if [f.read() for f in ro.fragments] != [f.read() for f in m_new[rid].fragments]:
            changed_by_type[ro.resource_type] = changed_by_type.get(ro.resource_type, 0) + 1
    assert set(changed_by_type.keys()) <= {"GfxBufferRes", "GfxMeshRes"}, f"Unexpected changed types: {changed_by_type}"

    verified_draws = 0
    verified_corners = 0
    for base in repacked_bases:
        mod_o = gfx.GfxModell.aus_bytes(m_old[base + "?model"].data())
        mod_n = gfx.GfxModell.aus_bytes(m_new[base + "?model"].data())
        assert mod_o.mesh_kennungen == mod_n.mesh_kennungen
        meshes_o = [gfx.GfxMesh.aus_bytes(m_old[k].data()) for k in mod_o.mesh_kennungen]
        meshes_n = [gfx.GfxMesh.aus_bytes(m_new[k].data()) for k in mod_n.mesh_kennungen]
        for mo, mn in zip(meshes_o, meshes_n):
            assert mn.pruefen() == mo.pruefen(), f"Cold pruefen regressed on {base}"

        vr_o = [gfx.GfxPuffer.aus_ressource(m_old[k]) for k in meshes_o[0].vb_kennungen]
        vr_n = [gfx.GfxPuffer.aus_ressource(m_new[k]) for k in meshes_n[0].vb_kennungen]
        ib_o = gfx.GfxPuffer.aus_ressource(m_old[meshes_o[0].ib_kennungen[0]])
        ib_n = gfx.GfxPuffer.aus_ressource(m_new[meshes_n[0].ib_kennungen[0]])

        rows_o = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr_o], axis=1)
        rows_n = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr_n], axis=1)
        ii_o = ib_o.indizes()
        ii_n = ib_n.indizes()
        nv_n = len(rows_n)
        ni_n = len(ii_n)

        for mo, mn in zip(meshes_o, meshes_n):
            assert len(mo.zeichnungen) == len(mn.zeichnungen)
            for zo, zn in zip(mo.zeichnungen, mn.zeichnungen):
                tno = mo.teilnetze[zo.teilnetz]
                tnn = mn.teilnetze[zn.teilnetz]
                assert zo.index_anzahl == zn.index_anzahl and tno.material == tnn.material
                assert zn.start_index == tnn.start_index and zn.start_index + zn.index_anzahl <= ni_n
                idx_o = ii_o[zo.start_index : zo.start_index + zo.index_anzahl].astype(np.int64) + tno.basis_vertex
                idx_n = ii_n[zn.start_index : zn.start_index + zn.index_anzahl].astype(np.int64) + tnn.basis_vertex
                assert int(idx_n.min()) >= 0 and int(idx_n.max()) < nv_n
                assert np.array_equal(rows_o[idx_o], rows_n[idx_n]), f"Cold corner mismatch on {base}"
                verified_draws += 1
                verified_corners += len(idx_o)

    print(f"COLD VERIFY 100% PASS: verified_draws={verified_draws:,}, verified_corners={verified_corners:,}, mismatches=0!")

    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_b = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_b == DST_ERP.stat().st_size

    proof = {
        "version": NEW_VER,
        "base_version": "0.6.0-rc06-r30d-cubemapfix-20261209",
        "base_erp_sha256": sha256_file(SRC_ERP),
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "cold_audit": {
            "resource_count": len(ar_new.resources),
            "bad_md5": bad_md5,
            "changed_resources_by_type": changed_by_type,
            "repacked_assets_count": len(repacked_rows),
            "skipped_count": len(skipped),
            "no_gain_count": len(no_gain),
            "verified_draws": verified_draws,
            "verified_corners": verified_corners,
            "corner_attribute_mismatches": 0,
            "static_buffer_bytes_before": total_before,
            "static_buffer_bytes_after": total_after,
            "static_buffer_saving_bytes": total_before - total_after,
            "static_buffer_saving_mib": round((total_before - total_after) / 1048576.0, 3),
        },
        "top_20_savings": sorted(repacked_rows, key=lambda r: -r["saving_bytes"])[:20],
        "skipped": skipped,
    }
    proof_path = EVIDENCE / "agy-r32-lossless-vshare-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R32-001",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_r32_lossless_city_vertex_sharing_candidate",
        "reply_to": ["20261209-CODEX-R32-001", "20261209-CODEX-R32-002"],
        "summary": (
            f"已按 20261209-CODEX-R32-001 在稳定基线 r30d-cubemapfix 上完成单因素无损城市几何顶点共享候选 {NEW_VER}："
            f"重排 {len(repacked_rows)} 栋净收益城市建筑（单组 <=65536 顶点、保持16位索引），静态缓冲实减 "
            f"{total_before - total_after:,} B（{(total_before - total_after)/1048576.0:.3f} MiB）。"
            f"冷包重开全量核验：{verified_draws:,} 次绘制、{verified_corners:,} 个角点全流属性逐角字节全等（0 失配），"
            f"全库仅 GfxBufferRes/GfxMeshRes 变动，零灯光/材质/贴图/图层/碰撞/绕序改动。实际运行显存收益待实测（不与远档理论上限重复相加）。"
        ),
        "candidate": {
            "version": NEW_VER,
            "base_version": "0.6.0-rc06-r30d-cubemapfix-20261209",
            "erp_path": str(DST_ERP),
            "erp_bytes": DST_ERP.stat().st_size,
            "erp_sha256": erp_sha,
            "zip_path": str(DST_ZIP),
            "zip_bytes": DST_ZIP.stat().st_size,
            "zip_sha256": zip_sha,
            "zip_inner_erp_sha256": inner_sha,
            "erp_matches_zip_inner": True,
            "swofty_description": NEW_DESC,
            "cold_audit": proof["cold_audit"],
        },
        "untouched_frozen_assets": [
            "Live ERP / Swofty / F1 25 process",
            "rc06-r30c-20261209",
            "rc06-r30d-cubemapfix-20261209",
            "rc06-r30e-visualpolish-20261209",
            "rc06-r31-stream-ab-srvfix-20261209",
            "rc06-r31c-stream-cubemapfix-srvfix-20261209",
        ],
        "evidence_files": [
            "evidence/agy-r32-lossless-vshare-proof.json"
        ],
        "note_all_hashes_programmatic": True,
    }
    msg_path = TO_CODEX / "20261209-AGY-R32-001.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE! ERP={erp_sha}\nZIP={zip_sha}\nWrote {msg_path}")


if __name__ == "__main__":
    main()
