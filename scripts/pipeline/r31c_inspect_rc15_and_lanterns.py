"""Inspect usr_rc15_p1_zhongshan_bend.idf, usr_rc15_p0_zhaoshang_east.idf, and ALL outside-pavilion
lanterns in usr_rc23_landmark_fixtures.idf on frozen r30c ERP (READ-ONLY).
Also checks nearby real buildings & street-view reference assets to plan clean zero/minimal-VRAM visual polish.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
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
try:
    import texture2ddecoder
except Exception:
    texture2ddecoder = None

R30C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30c-20261209/shantou_n_dev.erp"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r31c_inspect")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CX_P, CZ_P = -464.49164, -144.99457


def decode_tex(r_map, uri: str, save_path: Path):
    r = r_map.get(uri + ".image") or r_map.get(uri)
    if r is None:
        return {"status": "missing"}
    tex = gfx.Textur.aus_ressource(r)
    w, h = tex.breite, tex.hoehe
    info = {"w": w, "h": h, "fmt": tex.format, "mips": tex.mips}
    arr = None
    if texture2ddecoder is not None:
        dec = None
        if tex.format in (52, 53, 54):
            dec = texture2ddecoder.decode_bc1(tex.daten, w, h)
        elif tex.format in (57, 58, 59):
            dec = texture2ddecoder.decode_bc3(tex.daten, w, h)
        elif tex.format in (70, 71):
            dec = texture2ddecoder.decode_bc7(tex.daten, w, h)
        elif tex.format in (65, 66):
            dec = texture2ddecoder.decode_bc5(tex.daten, w, h)
        if dec is not None:
            arr = np.frombuffer(dec, dtype=np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0, 3]]
    else:
        bcn_map = {52: 1, 53: 1, 54: 1, 57: 3, 58: 3, 59: 3, 65: 5, 66: 5, 70: 7, 71: 7}
        if tex.format in bcn_map:
            try:
                im = Image.frombytes("RGBA", (w, h), tex.daten, "bcn", (bcn_map[tex.format],))
                arr = np.array(im)
            except Exception as e:
                info["decode_err"] = str(e)
    if arr is not None:
        Image.fromarray(arr, "RGBA").save(save_path)
        info["png"] = str(save_path)
        rgb = arr[:, :, :3].astype(np.float32)
        info["rgb_mean"] = [round(float(rgb[:, :, c].mean()), 1) for c in range(3)]
    return info


def main():
    ar = erp.open_erp(str(R30C_ERP))
    r_map = {r.identifier: r for r in ar.resources}
    idx = gfx.RessourcenIndex([str(R30C_ERP)])

    # Parse dressing layer to get exact instance matrices
    inst_by_model = {}
    all_building_insts = []
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        try:
            lp = pkg.lesen(r.data())
            for ins in lp.instanzen():
                if not ins.modell:
                    continue
                base = ins.modell.split("?")[0]
                inst_by_model.setdefault(base, []).append(ins)
                all_building_insts.append((r.identifier.rsplit("/", 1)[-1], ins))
        except Exception:
            pass

    report = {"rc15_models": {}, "outside_pavilion_fixtures": []}

    for stem in ["usr_rc15_p1_zhongshan_bend", "usr_rc15_p0_zhaoshang_east", "usr_rc23_landmark_fixtures"]:
        idf = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{stem}.idf"
        emb = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{stem}.emb?context=default"
        gm = gfx.modell_laden(idx, idf, lod=0, welt=True)
        inss = inst_by_model.get(idf, [])
        print(f"\n=== {stem} (instances={len(inss)}) ===")
        for ins in inss:
            print(f"  inst: name={ins.name} uid={ins.uniqueid} pos={[round(c,2) for c in ins.position]}")
        print(f"  AABB: {[round(x,2) for x in gm.modell.aabb_min]} .. {[round(x,2) for x in gm.modell.aabb_max]}")
        mats_info = []
        if emb in r_map:
            mats = re.findall(rb"eaid://[^\x00]+\.material", r_map[emb].data())
            for mi, mb in enumerate(mats):
                ms = mb.decode()
                mo = gfx.Material.aus_bytes(r_map[ms].data())
                tdict = dict(mo.texturen())
                minfo = {"idx": mi, "mat": ms, "shader": mo.shader, "textures": tdict, "decoded": {}}
                print(f"  mat[{mi}] {ms.rsplit('/',1)[-1]} shader={mo.shader}")
                for tk, tv in tdict.items():
                    print(f"    {tk} -> {tv.rsplit('/',1)[-1]}")
                    if stem.startswith("usr_rc15") and any(k in tk.lower() for k in ["albedo", "diffuse", "colour", "color", "emissive", "lightmap"]):
                        p_out = OUT_DIR / f"{stem}_m{mi}_{tk}.png"
                        minfo["decoded"][tk] = decode_tex(r_map, tv, p_out)
                mats_info.append(minfo)
        netze_info = []
        for ni, n in enumerate(gm.netze):
            p = np.asarray(n.positionen)
            uvs = np.asarray(n.uvs) if (n.uvs is not None and len(n.uvs) > 0) else None
            if uvs is not None and uvs.ndim == 3:
                uvs = uvs[0]
            uv_rng = [np.round(uvs.min(0), 3).tolist(), np.round(uvs.max(0), 3).tolist()] if uvs is not None and len(uvs) else None
            ninfo = {
                "ni": ni, "slot": n.material, "verts": len(p), "tris": len(n.dreiecke),
                "min": np.round(p.min(0), 2).tolist(), "max": np.round(p.max(0), 2).tolist(),
                "uv0_range": uv_rng,
            }
            print(f"  netz[{ni}] slot={n.material} verts={len(p)} tris={len(n.dreiecke)} bbox={ninfo['min']}..{ninfo['max']} uv0={uv_rng}")
            netze_info.append(ninfo)
        report["rc15_models"][stem] = {"mats": mats_info, "netze": netze_info}

    # Decompose ALL connected components in usr_rc23_landmark_fixtures.idf outside Pavilion!
    fix_idf = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
    gm_fix = gfx.modell_laden(idx, fix_idf, lod=0, welt=True)
    ins_fix = inst_by_model[fix_idf][0]
    m_fix = np.asarray(ins_fix.matrix, dtype=np.float64).reshape(4, 4)
    print(f"\nFixture matrix translation row={m_fix[3,:3].round(3).tolist()} col={m_fix[:3,3].round(3).tolist()}")

    def xform(pts):
        if np.linalg.norm(m_fix[3, :3]) >= np.linalg.norm(m_fix[:3, 3]):
            return pts @ m_fix[:3, :3] + m_fix[3, :3]
        return pts @ m_fix[:3, :3].T + m_fix[:3, 3]

    # Group all outside-pavilion components by (x,z) column (within 0.6m)
    clusters = []
    for ni, n in enumerate(gm_fix.netze):
        pts_w = xform(np.asarray(n.positionen, dtype=np.float64))
        tris = np.asarray(n.dreiecke, dtype=np.int32)
        qpts = np.round(pts_w * 1000).astype(np.int64)
        _, inv = np.unique(qpts, axis=0, return_inverse=True)
        parent = list(range(int(inv.max()) + 1))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for t in tris:
            a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
            parent[b] = a; parent[c] = a
        comp = {}
        for vi in range(len(pts_w)):
            comp.setdefault(find(int(inv[vi])), []).append(vi)
        for vidxs in comp.values():
            vp = pts_w[vidxs]
            mn, mx = vp.min(0), vp.max(0)
            ctr = 0.5 * (mn + mx)
            r_pav = math.hypot(ctr[0] - CX_P, ctr[2] - CZ_P)
            if r_pav >= 6.0:
                # Attach to existing XZ cluster within 0.6m
                matched = None
                for cl in clusters:
                    if math.hypot(ctr[0] - cl["x"], ctr[2] - cl["z"]) < 0.6:
                        matched = cl
                        break
                part = {
                    "submesh": ni, "slot": n.material, "verts": len(vidxs),
                    "min": [round(float(x), 3) for x in mn],
                    "max": [round(float(x), 3) for x in mx],
                    "size": [round(float(x), 3) for x in (mx - mn)],
                }
                if matched is None:
                    clusters.append({
                        "x": round(float(ctr[0]), 3), "z": round(float(ctr[2]), 3),
                        "r_pav": round(r_pav, 2),
                        "y_min": round(float(mn[1]), 3), "y_max": round(float(mx[1]), 3),
                        "parts": [part],
                    })
                else:
                    matched["y_min"] = min(matched["y_min"], round(float(mn[1]), 3))
                    matched["y_max"] = max(matched["y_max"], round(float(mx[1]), 3))
                    matched["parts"].append(part)

    clusters.sort(key=lambda c: c["r_pav"])
    print(f"\n=== ALL OUTSIDE-PAVILION FIXTURE CLUSTERS ({len(clusters)} total!) ===")
    for ci, cl in enumerate(clusters):
        slots = sorted({p["slot"] for p in cl["parts"]})
        print(f"  [{ci:02d}] r_pav={cl['r_pav']:6.2f}m xz=({cl['x']:7.2f}, {cl['z']:7.2f}) y=[{cl['y_min']:.2f}, {cl['y_max']:.2f}] parts={len(cl['parts'])} slots={slots}")
    report["outside_pavilion_fixtures"] = clusters

    OUT_DIR.joinpath("rc15_and_lanterns_inspect.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved inspection JSON -> {OUT_DIR / 'rc15_and_lanterns_inspect.json'}")


if __name__ == "__main__":
    main()
