"""Detailed audit of #210 slot 07 (curved balcony sign) and every component of
usr_rc23_smallpark_signboards.idf + lights/bulbs near #210 for Codex R34-022."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

R34J_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34j-reachable-tex-stream-on-r34i-20261209/shantou_n_dev.erp"
R34J_ZIP = R34J_ERP.parent / "shantou_n_dev_city_0.6.0-rc06-r34j-reachable-tex-stream-on-r34i-20261209.zip"
OUT_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

ar = erp.open_erp(R34J_ERP)
by_id = {r.identifier: r for r in ar.resources}

# 1) Decode usr_rc03_b210_582929201_07_d.tif (check if inline or streamed in zip!)
u07 = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc03_b210_582929201_07_d.tif"
t07 = gfx.Textur.aus_ressource(by_id[u07 + ".image"])
mip_fn = getattr(t07, "mip_datei", "") or getattr(t07, "pfad", "")
print(f"b210_07_d: {t07.breite}x{t07.hoehe} fmt={t07.format} mips={t07.mips} extern={t07.extern_mips} mip_fn={mip_fn}")
import zipfile
if t07.extern_mips:
    with zipfile.ZipFile(R34J_ZIP, "r") as zf:
        sw = json.loads(zf.read("swofty.json").decode("utf-8"))
        mip_bytes = None
        for op in sw.get("operations", {}).get("files", []):
            if "usr_rc03_b210_582929201_07_d" in op["target"]:
                mip_bytes = zf.read(op["source"])
                print("  Loaded mipmaps from zip:", op["source"], len(mip_bytes), "bytes")
                break
        # Full resolution is (breite << len(extern_mips), hoehe << len(extern_mips))
        fw = t07.breite << len(t07.extern_mips)
        fh = t07.hoehe << len(t07.extern_mips)
        m0_sz = t07.extern_mips[0].entpackt
        import io, struct as _st
        dds_hdr = (
            b"DDS "
            + _st.pack("<7I", 124, 0x00081007, fh, fw, m0_sz, 0, 1)
            + b"\x00" * 44
            + _st.pack("<2I4s5I", 32, 0x4, b"DXT1", 0, 0, 0, 0, 0)
            + _st.pack("<5I", 0x1000, 0, 0, 0, 0)
        )
        im07 = Image.open(io.BytesIO(dds_hdr + mip_bytes[:m0_sz])).convert("RGBA")
else:
    im07 = Image.fromarray(gfx.textur_bild(t07))
im07.save(OUT_DIR / "agy-r34m-b210-slot07-current-d.png")
print("  Saved agy-r34m-b210-slot07-current-d.png:", im07.size)

# Also check #210 slot 07 material, geometry, normals, UV0, UV1 across ALL LODs
emb210 = gfx.MaterialBindung.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.emb?context=default"].data())
m07_uri = emb210.material_fuer("07")
m07 = gfx.Material.aus_bytes(by_id[m07_uri].data())
print("  b210 slot 07 mat:", m07_uri, "shader=", m07.shader, "tex=", dict(m07.texturen()), "const=", dict(m07.konstanten()))

# Get B210 world matrix
b210_mat = np.eye(4, dtype=np.float32)
b210_mat[3, :3] = [0.517, 0.0, 0.577]
mod210 = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc03_b210_582929201.idf?model"].data())
for li, mk in enumerate(mod210.mesh_kennungen):
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
    vb1 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[1]])
    vb3 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[3]])
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3) + b210_mat[3, :3]
    nrm = np.frombuffer(vb1.daten, "<f2").reshape(-1, 4)[:, :3].astype(np.float32)
    uv4 = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        if m.materialnamen[tn.material] == "07":
            ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            p = pos[ids]
            n = nrm[ids]
            u = uv4[ids]
            print(f"  B210 LOD{li} draw {di} slot 07: {len(ids)} tris, Y={p[:,:,1].min():.3f}..{p[:,:,1].max():.3f}, X={p[:,:,0].min():.2f}..{p[:,:,0].max():.2f}, Z={p[:,:,2].min():.2f}..{p[:,:,2].max():.2f}")
            print(f"    avg normal={n.reshape(-1,3).mean(axis=0).round(3)}, uv0={u[:,:,0].min():.3f}..{u[:,:,0].max():.3f} x {u[:,:,1].min():.3f}..{u[:,:,1].max():.3f}, uv1={u[:,:,2].min():.3f}..{u[:,:,2].max():.3f} x {u[:,:,3].min():.3f}..{u[:,:,3].max():.3f}")
            # Check orientation left-to-right (from driver view looking from -Z toward +Z, i.e., camera at Z~-135 looking +Z toward Z~-112):
            # When facing +Z (looking South toward B210? Wait: check normal Z!)
            for ti in range(min(4, len(ids))):
                print(f"    tri {ti}: p={p[ti].round(2).tolist()} uv0={u[ti,:,:2].round(3).tolist()}")

# 2) Inspect EVERY triangle / connected component of usr_rc23_smallpark_signboards.idf near B210!
print("\n=== usr_rc23_smallpark_signboards.idf COMPONENTS NEAR B210 ===")
mod_s = gfx.GfxModell.aus_bytes(by_id["eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf?model"].data())
print("  Signboards LOD count:", len(mod_s.mesh_kennungen))
for li, mk in enumerate(mod_s.mesh_kennungen):
    m = gfx.GfxMesh.aus_bytes(by_id[mk].data())
    vb0 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[0]])
    vb3 = gfx.GfxPuffer.aus_ressource(by_id[m.vb_kennungen[3]])
    ib = gfx.GfxPuffer.aus_ressource(by_id[m.ib_kennungen[0]]).indizes()
    pos = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
    uv4 = np.frombuffer(vb3.daten, "<f2").reshape(-1, 4).astype(np.float32)
    for di, z in enumerate(m.zeichnungen):
        tn = m.teilnetze[z.teilnetz]
        slot = m.materialnamen[tn.material]
        ids = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
        p = pos[ids]
        tc = p.mean(axis=1)
        near = (tc[:, 0] >= -478) & (tc[:, 0] <= -450) & (tc[:, 2] >= -121) & (tc[:, 2] <= -92)
        near_idx = np.nonzero(near)[0]
        print(f"  LOD{li} draw {di} slot={slot}: {len(near_idx)}/{len(ids)} tris near B210")
        # Connected components among near_idx by shared quantized vertex position (1mm)
        if len(near_idx) == 0:
            continue
        parent = list(range(len(near_idx)))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        v2t = {}
        for k, ti in enumerate(near_idx):
            for v in p[ti]:
                vk = (int(round(v[0] * 100)), int(round(v[1] * 100)), int(round(v[2] * 100)))
                if vk in v2t:
                    ra, rb = find(k), find(v2t[vk])
                    if ra != rb:
                        parent[ra] = rb
                else:
                    v2t[vk] = k
        comps = {}
        for k, ti in enumerate(near_idx):
            comps.setdefault(find(k), []).append(ti)
        for ci, (root, tlist) in enumerate(sorted(comps.items(), key=lambda kv: -p[kv[1], :, 1].max())):
            cp = p[tlist].reshape(-1, 3)
            cu = uv4[ids[tlist].reshape(-1)]
            b0, b1 = cp.min(axis=0), cp.max(axis=0)
            sz = (b1 - b0).round(2).tolist()
            print(f"    comp {ci:2d}: tris={len(tlist):3d} bbox={b0.round(2).tolist()}..{b1.round(2).tolist()} size={sz} uv0=[{cu[:,0].min():.3f},{cu[:,0].max():.3f}]x[{cu[:,1].min():.3f},{cu[:,1].max():.3f}]")

# 3) Check ALL other models & lights/bulbs within 15m of the DIOTEL rooftop billboard [-470..-458, 13..22, -116..-107]!
print("\n=== ALL MODELS WITH TRIS IN ROOFTOP BOX [-472..-456, 13.5..22, -116..-106] ===")
for r in ar.resources:
    if r.resource_type != "WOInstances":
        continue
    try:
        lp = pkg.lesen(r.data())
    except Exception:
        continue
    for inst in lp.instanzen():
        if inst.matrix is None or len(inst.matrix) != 16:
            continue
        mat4 = np.array(inst.matrix, dtype=np.float32).reshape(4, 4)
        pos_i = mat4[3, :3]
        # Check lights/bulbs directly by position
        if -480 <= pos_i[0] <= -448 and -125 <= pos_i[2] <= -90:
            if pos_i[1] > 10.0 or "light" in r.identifier.lower() or "bulb" in str(inst.modell).lower() or "sign" in str(inst.modell).lower() or "spot" in str(inst.name).lower():
                print(f"  INST [{r.identifier.split('/')[-1]}] {inst.name} mod={str(inst.modell).split('/')[-1]} pos={pos_i.round(2).tolist()}")
        # Check mesh tris for any smallpark/rc23/lamp/bulb model near zero-origin
        if inst.modell and any(k in inst.modell.lower() for k in ("bulb", "sign", "lamp", "light", "lantern", "smallpark")):
            idf_u = inst.modell.split("?")[0]
            if (idf_u + "?model") not in by_id or "usr_rc23_smallpark_signboards" in idf_u:
                continue
            md = gfx.GfxModell.aus_bytes(by_id[idf_u + "?model"].data())
            ms = gfx.GfxMesh.aus_bytes(by_id[md.mesh_kennungen[0]].data())
            vb0 = gfx.GfxPuffer.aus_ressource(by_id[ms.vb_kennungen[0]])
            pp = np.frombuffer(vb0.daten, "<f4").reshape(-1, 3)
            pw = (np.hstack([pp, np.ones((len(pp), 1), dtype=np.float32)]) @ mat4)[:, :3]
            hit = (pw[:, 0] >= -472) & (pw[:, 0] <= -456) & (pw[:, 1] >= 13.5) & (pw[:, 1] <= 22.0) & (pw[:, 2] >= -116) & (pw[:, 2] <= -106)
            if hit.any():
                hp = pw[hit]
                print(f"  MESH HIT [{idf_u.split('/')[-1]}] {int(hit.sum())} verts in rooftop box! bbox={hp.min(axis=0).round(2).tolist()}..{hp.max(axis=0).round(2).tolist()}")
