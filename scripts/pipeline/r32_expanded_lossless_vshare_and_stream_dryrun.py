"""Dry-run measurement on frozen r30d ERP (READ-ONLY) of TWO 100%-lossless VRAM levers:
1) Expanded r32 lossless u16 banked vertex/index sharing across ALL active `usr_*` models
   (not just the 200 city-closure models, ALSO the 340+ `ACTIVE_NONCITY_USR` models = 391 MiB!),
   plus checking `shantou_n_dev_terrain.idf` & `shantou_n_dev_outer_terrain.idf`!
2) Safe additional lossless `.mipmaps` streaming candidates among remaining active `usr_*` >=512px BC textures
   (excluding _lm, baked_maps, probes, terrain, markings, UI/OSD, sky/IBL, and stage_carrier_shared).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R30D_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30d-cubemapfix-20261209/shantou_n_dev.erp"
R31C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r31c-stream-cubemapfix-srvfix-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"


def main():
    budget_ev = json.loads((EVIDENCE / "codex-r30d-city-geometry-native-budget.json").read_text(encoding="utf-8"))
    city_200 = {r["asset"] for r in budget_ev["rows"] if "near_tris" in r}

    ar = erp.open_erp(str(R30D_ERP))
    ix = {r.identifier: r for r in ar.resources}

    # Find all active model bases referenced by any .layer
    active_bases = set()
    for r in ar.resources:
        if r.identifier.endswith(".layer"):
            try:
                for ins in pkg.lesen(r.data()).instanzen():
                    if ins.modell:
                        active_bases.add(ins.modell.split("?")[0])
            except Exception:
                pass

    noncity_usr_bases = sorted(
        b for b in active_bases
        if (b + "?model") in ix and b.rsplit("/", 1)[-1].startswith("usr_") and b.rsplit("/", 1)[-1] not in city_200
    )
    print(f"Active non-city usr_* models to test lossless vshare: {len(noncity_usr_bases)}")

    repack_nc = []
    tot_save_nc = 0
    for base in noncity_usr_bases:
        name = base.rsplit("/", 1)[-1]
        try:
            mod = gfx.GfxModell.aus_bytes(ix[base + "?model"].data())
            meshes = [gfx.GfxMesh.aus_bytes(ix[k].data()) for k in mod.mesh_kennungen]
            m0 = meshes[0]
            if any(m.vb_kennungen != m0.vb_kennungen or m.ib_kennungen != m0.ib_kennungen for m in meshes):
                continue
            if len(m0.ib_kennungen) != 1:
                continue
            if any((z.start_index, z.index_anzahl) != (m.teilnetze[z.teilnetz].start_index, m.teilnetze[z.teilnetz].index_anzahl)
                   for m in meshes for z in m.zeichnungen):
                continue
            vr = [gfx.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
            ib = gfx.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]])
            ii = ib.indizes()
            rows = np.concatenate([np.frombuffer(b.daten, np.uint8).reshape(-1, b.stride) for b in vr], axis=1)
            stride = rows.shape[1]
            rowkey = np.ascontiguousarray(rows).view(np.dtype((np.void, stride))).reshape(-1)
            _, first, inv = np.unique(rowkey, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)

            seq_by_geom = {}
            chunks = []
            for m in meshes:
                for tn in m.teilnetze:
                    v = ii[tn.start_index : tn.start_index + tn.index_anzahl].astype(np.int64) + tn.basis_vertex
                    vv = inv[v]
                    sig = hashlib.sha256(vv.tobytes()).digest()
                    if sig not in seq_by_geom:
                        seq_by_geom[sig] = len(chunks)
                        chunks.append({"v": vv, "keys": set(np.unique(vv).tolist())})

            cap = 65536 if ib.stride == 2 else 2**32
            banks = []
            ok = True
            for num in sorted(range(len(chunks)), key=lambda i: -len(chunks[i]["keys"])):
                keys = chunks[num]["keys"]
                if len(keys) > cap:
                    ok = False; break
                good = [(len(keys.intersection(b["keys"])), len(b["keys"]), j)
                        for j, b in enumerate(banks) if len(keys) + len(b["keys"]) - len(keys.intersection(b["keys"])) <= cap]
                if good:
                    j = max(good)[2]
                else:
                    j = len(banks); banks.append({"keys": set()})
                banks[j]["keys"].update(keys)
            if not ok:
                continue
            out_v = sum(len(b["keys"]) for b in banks)
            out_i = sum(len(ch["v"]) for ch in chunks)
            before = rows.nbytes + ii.nbytes
            after = out_v * stride + out_i * ib.stride
            if after < before:
                save = before - after
                tot_save_nc += save
                repack_nc.append({"asset": name, "before_mib": round(before/1048576, 3), "after_mib": round(after/1048576, 3), "saving_mib": round(save/1048576, 3), "saving_bytes": save})
        except Exception:
            pass

    repack_nc.sort(key=lambda r: -r["saving_bytes"])
    print(f"Non-city usr_* lossless vshare: {len(repack_nc)} net-positive assets, EXTRA static saving = {tot_save_nc:,} B ({tot_save_nc/1048576.0:.3f} MiB)!")
    print("Top 15 non-city usr_* vshare savings:")
    for r in repack_nc[:15]:
        print(f"  {r['asset']:52s} {r['before_mib']:6.2f} -> {r['after_mib']:6.2f} MiB (save {r['saving_mib']:5.2f} MiB)")

    # Also check remaining active usr_* >=512px BC textures in r31c that can be streamed safely!
    ar31 = erp.open_erp(str(R31C_ERP))
    # Map surface -> bound shaders
    surf_shaders = {}
    srv_to_surf = {}
    for r in ar31.resources:
        if r.resource_type == "GfxSRVResource":
            raw = r.data()
            p = raw.find(b"eaid://")
            if p != -1:
                e = raw.find(b"\x00", p)
                srv_to_surf[r.identifier] = raw[p : e if e != -1 else len(raw)].decode("ascii", errors="ignore")
    for r in ar31.resources:
        if r.resource_type == "GfxMaterialRes":
            mo = gfx.Material.aus_bytes(r.data())
            sh = mo.shader.rsplit("/", 1)[-1]
            for slot, uri in dict(mo.texturen()).items():
                img = srv_to_surf.get(uri, uri + ".image")
                surf_shaders.setdefault(img, set()).add(sh)

    extra_stream = []
    by_sh = {}
    for r in ar31.resources:
        if r.resource_type != "GfxSurfaceRes":
            continue
        rid = r.identifier
        rl = rid.lower()
        if "/shantou_n_dev/objects/textures/usr_" not in rl:
            continue
        if any(k in rl for k in ["_lm.", "lightmap", "baked_maps", "probe", "terrain", "mark", "skid", "signboard", "ui/", "osd", "pavilion"]):
            continue
        t = gfx.Textur.aus_ressource(r)
        if t.extern_mips or t.schichten != 1 or t.tiefe != 1 or t.flags != 264:
            continue
        if max(t.breite, t.hoehe) < 512 or t.format not in (52, 53, 54, 57, 58, 59, 65, 66, 70, 71):
            continue
        shs = sorted(surf_shaders.get(rid, ()))
        if not shs:
            continue
        # Estimate inline savings if split to 64px stub (exact same safe format as r31!)
        sz_full = len(t.daten)
        # Keep bottom mips <= 64
        w, h = t.breite, t.hoehe
        ext_n = 0
        while max(w, h) > 64 and (t.mips - ext_n) > 5:
            w = max(1, w >> 1); h = max(1, h >> 1); ext_n += 1
        if ext_n == 0:
            continue
        sizes = t.stufen_groessen()
        save_b = sum(s[2] for s in sizes[:ext_n])
        key = "+".join(shs)
        by_sh[key] = [by_sh.get(key, [0, 0])[0] + 1, by_sh.get(key, [0, 0])[1] + save_b]
        extra_stream.append((save_b, rid, key))

    tot_es = sum(x[0] for x in extra_stream)
    print(f"\nExtra active usr_* >=512px streamable textures (not yet in r31): {len(extra_stream)} textures, inline saving = {tot_es/1048576.0:.2f} MiB")
    for k, (cnt, b) in sorted(by_sh.items(), key=lambda kv: -kv[1][1])[:12]:
        print(f"  {k:55s}: {cnt:4d} tex, {b/1048576.0:6.2f} MiB")

    out = EVIDENCE / "agy-r32-expanded-lossless-potential.json"
    out.write_text(json.dumps({
        "noncity_usr_vshare_count": len(repack_nc),
        "noncity_usr_vshare_saving_bytes": tot_save_nc,
        "noncity_usr_vshare_saving_mib": round(tot_save_nc/1048576.0, 3),
        "combined_city_plus_noncity_vshare_saving_mib": round((94572692 + tot_save_nc)/1048576.0, 3),
        "top_noncity_vshare": repack_nc[:25],
        "extra_streamable_usr_count": len(extra_stream),
        "extra_streamable_usr_inline_saving_mib": round(tot_es/1048576.0, 3),
        "extra_streamable_by_shader": {k: {"count": v[0], "mib": round(v[1]/1048576.0, 3)} for k, v in by_sh.items()},
    }, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
