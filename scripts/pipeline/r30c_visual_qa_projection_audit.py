"""Read-only forensic 3D->1440p projection audit on frozen r30c ERP for Codex 20261209-CODEX-R30-008 & R31-002.
NEVER modifies any ERP, ZIP, or frozen candidate!
"""
from __future__ import annotations

import csv
import dataclasses
import json
import math
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207"),
]

from ego import erp, grafik as gfx, pkg

try:
    import texture2ddecoder
except Exception:
    texture2ddecoder = None

R30C_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r30c-20261209/shantou_n_dev.erp"
RUN_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/night-drive-runs/20261209-015220-rc06-r30c-20261209-shantou-midday-5fb7c2-6be70f"
OUT_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r30c_visual_qa")
OUT_DIR.mkdir(parents=True, exist_ok=True)
EVIDENCE_OUT = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence/agy-r30c-visual-qa-projection-audit.json"

CX_P, CZ_P = -464.49164, -144.99457


def load_poses():
    cmp_data = json.loads((RUN_DIR / "r29-night-vs-r30c-day-same-graphics.json").read_text(encoding="utf-8"))
    poses = {}
    for k in ["200", "132", "210", "116"]:
        im = cmp_data["B"]["images"][k]
        poses[im["file"]] = {
            "tag": k,
            "lap": 2,
            "station_m": im["station_m"],
            "xyz": im["pose"]["xyz_m"],
            "yaw": im["pose"]["vehicle_yaw_rad"],
        }

    lap1_frames = {}
    for line in (RUN_DIR / "events.jsonl").read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("status") == "captured" and ev.get("png") in {"003-200.png", "006-132.png", "007-210.png", "009-116.png"}:
            fid = int(ev["alignment"]["left"]["frame_id"])
            lap1_frames[fid] = (ev["png"], ev["target"], ev["alignment"]["station_estimate_m"])

    with open(RUN_DIR / "telemetry.csv", "r", encoding="utf-8", newline="") as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            fid_str = row.get("frame_id")
            if not fid_str:
                continue
            try:
                fid = int(float(fid_str))
            except Exception:
                continue
            if fid in lap1_frames and row.get("world_x_m"):
                png, tag, st = lap1_frames[fid]
                if png not in poses:
                    poses[png] = {
                        "tag": tag,
                        "lap": 1,
                        "station_m": st,
                        "xyz": [float(row["world_x_m"]), float(row["world_y_m"]), float(row["world_z_m"])],
                        "yaw": float(row["vehicle_yaw_rad"]),
                    }
    return poses


def parse_all_instances(ar):
    insts = []
    for r in ar.resources:
        if not r.identifier.endswith(".layer"):
            continue
        try:
            lp = pkg.lesen(r.data())
            for ins in lp.instanzen():
                if not ins.modell:
                    continue
                pos = np.array(ins.position, dtype=np.float64)
                insts.append({
                    "layer": r.identifier.rsplit("/", 1)[-1],
                    "name": ins.name,
                    "uid": ins.uniqueid,
                    "model": ins.modell,
                    "pos": pos,
                    "matrix": ins.matrix,
                })
        except Exception:
            pass
    return insts


def transform_pts(verts_local: np.ndarray, matrix) -> np.ndarray:
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape == (16,):
        m = m.reshape(4, 4)
    # Check whether translation is in row 3 or col 3
    if np.linalg.norm(m[3, :3]) >= np.linalg.norm(m[:3, 3]):
        return verts_local @ m[:3, :3] + m[3, :3]
    else:
        return verts_local @ m[:3, :3].T + m[:3, 3]


def project_pts(pts_world, cam_pos, yaw, W=2560, H=1440, hfov_deg=78.0, pitch_deg=-1.5):
    fwd0 = np.array([math.sin(yaw), 0.0, math.cos(yaw)], dtype=np.float64)
    right = np.array([-math.cos(yaw), 0.0, math.sin(yaw)], dtype=np.float64)
    up0 = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    pr = math.radians(pitch_deg)
    fwd = fwd0 * math.cos(pr) + up0 * math.sin(pr)
    up = -fwd0 * math.sin(pr) + up0 * math.cos(pr)

    rel = pts_world - cam_pos[None, :]
    z = rel @ fwd
    x = rel @ right
    y = rel @ up
    fx = (W * 0.5) / math.tan(math.radians(hfov_deg * 0.5))
    fy = fx
    z_safe = np.where(z > 0.1, z, 0.1)
    u = W * 0.5 + (x / z_safe) * fx
    v = H * 0.5 - (y / z_safe) * fy
    return u, v, z, x, y, fx


def decode_tex_top_mip(r_map, tex_id: str, out_png: Path | None = None) -> dict:
    r = r_map.get(tex_id)
    if r is None:
        return {"status": "missing_resource", "tex_id": tex_id}
    try:
        tex = gfx.Textur.aus_ressource(r)
        info = {
            "tex_id": tex_id,
            "w": tex.breite,
            "h": tex.hoehe,
            "fmt": tex.format,
            "mips": tex.mips,
            "flags": tex.flags,
            "extern_pfad": tex.extern_pfad,
            "extern_mips": len(tex.extern_mips),
        }
        if texture2ddecoder is not None and tex.daten:
            raw = tex.daten
            w, h = tex.breite, tex.hoehe
            # Common EA formats: 52/54=BC1(DXT1), 57=BC3(DXT5), 65=BC5, 70/71=BC7
            dec = None
            if tex.format in (52, 54, 53):
                dec = texture2ddecoder.decode_bc1(raw, w, h)
            elif tex.format in (57, 58, 59):
                dec = texture2ddecoder.decode_bc3(raw, w, h)
            elif tex.format in (70, 71):
                dec = texture2ddecoder.decode_bc7(raw, w, h)
            elif tex.format in (65, 66):
                dec = texture2ddecoder.decode_bc5(raw, w, h)
            if dec is not None:
                arr = np.frombuffer(dec, dtype=np.uint8).reshape(h, w, 4)
                # texture2ddecoder outputs BGRA!
                rgba = arr[:, :, [2, 1, 0, 3]]
                rgb = rgba[:, :, :3].astype(np.float32)
                lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
                sat = rgb.max(axis=2) - rgb.min(axis=2)
                info["rgb_mean"] = [round(float(rgb[:, :, c].mean()), 1) for c in range(3)]
                info["rgb_std"] = [round(float(rgb[:, :, c].std()), 1) for c in range(3)]
                info["lum_p10_p50_p90"] = [round(float(np.percentile(lum, q)), 1) for q in (10, 50, 90)]
                info["sat_mean"] = round(float(sat.mean()), 1)
                if out_png is not None:
                    im = Image.fromarray(rgba, mode="RGBA")
                    if w > 512 or h > 512:
                        im = im.resize((min(w, 512), min(h, 512)), Image.Resampling.LANCZOS)
                    im.save(out_png)
                    info["saved_png"] = str(out_png)
        return info
    except Exception as e:
        return {"status": f"err:{e}", "tex_id": tex_id}


def main():
    poses = load_poses()
    for k, v in sorted(poses.items()):
        print(f"  {k}: lap={v['lap']} s={v['station_m']:.2f} xyz={[round(c,2) for c in v['xyz']]} yaw={v['yaw']:.4f}")

    ar = erp.open_erp(str(R30C_ERP))
    r_map = {r.identifier: r for r in ar.resources}
    res_idx = gfx.RessourcenIndex([str(R30C_ERP)])
    insts = parse_all_instances(ar)
    print(f"Loaded {len(insts)} scene instances across all layers.")

    # Inspect GeladenesModell / Netz dataclass fields once
    sample_mod = gfx.modell_laden(res_idx, "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_smallpark_pavilion.idf", lod=0)
    print("GeladenesModell fields:", [f.name for f in dataclasses.fields(sample_mod)])
    if sample_mod.netze:
        print("Netz fields:", [f.name for f in dataclasses.fields(sample_mod.netze[0])])

    audit = {"poses": poses, "front_left_200_and_116": {}, "lantern_132_and_210": {}}

    # =========================================================================
    # PART 1: #200 (003-200.png) & #116 (009-116.png) front-left dark-gray wall
    # =========================================================================
    for png, roi in [
        ("003-200.png", (0, 220, 1280, 820)),   # Giant dark-gray gridded wall + blank horizontal signboard
        ("009-116.png", (0, 150, 1500, 760)),   # Giant dark-gray arched Qilou storefronts + blank horizontal sign strip
    ]:
        p = poses[png]
        cam = np.array(p["xyz"], dtype=np.float64) + np.array([0.0, 0.72, 0.0])
        yaw = p["yaw"]
        fwd = np.array([math.sin(yaw), 0.0, math.cos(yaw)])
        right = np.array([-math.cos(yaw), 0.0, math.sin(yaw)])

        # Find all nearby instances in front of camera
        candidates = []
        for ins in insts:
            # Skip trees/crowds/barriers/cars/markings for initial focus? No, keep ALL buildings/dressing within 95m!
            rel = ins["pos"] - cam
            dist = float(np.linalg.norm(rel))
            z = float(rel @ fwd)
            if dist < 110.0 and z > -35.0:
                candidates.append((dist, ins))
        candidates.sort(key=lambda t: t[0])

        img_base = Image.open(RUN_DIR / png).convert("RGB")
        draw = ImageDraw.Draw(img_base)
        u0, v0, u1, v1 = roi
        draw.rectangle([u0, v0, u1, v1], outline=(0, 255, 255), width=3)

        submesh_hits = []
        loaded_cache = {}
        for dist, ins in candidates:
            mid = ins["model"]
            # Skip pure track/barrier/crowd/tree to focus on buildings/facades/signs, unless very close
            mlow = mid.lower()
            if any(k in mlow for k in ["crowd", "tree", "st_", "catchfence", "barrier", "curb", "kerb", "tyre", "skid", "track_surface", "road_mark", "light_pole", "lamp"]):
                continue
            if mid not in loaded_cache:
                try:
                    loaded_cache[mid] = gfx.modell_laden(res_idx, mid, lod=0, welt=True)
                except Exception:
                    loaded_cache[mid] = None
            gm = loaded_cache[mid]
            if gm is None or not gm.netze:
                continue

            for ni, netz in enumerate(gm.netze):
                pts_l = np.asarray(netz.positionen, dtype=np.float64)
                if len(pts_l) == 0:
                    continue
                pts_w = transform_pts(pts_l, ins["matrix"])
                u, v, z, x, y, _ = project_pts(pts_w, cam, yaw)
                in_front = z > 1.0
                if not np.any(in_front):
                    continue
                in_roi = in_front & (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)
                # Also check bbox overlap with ROI for giant 2-triangle quads whose vertices lie off-screen!
                u_f = u[in_front]; v_f = v[in_front]; z_f = z[in_front]
                box_ov = (u_f.max() >= u0) and (u_f.min() <= u1) and (v_f.max() >= v0) and (v_f.min() <= v1)
                if not box_ov:
                    continue
                # Compute clipped screen area & min Z inside/crossing ROI
                cu0 = max(u0, float(u_f.min())); cu1 = min(u1, float(u_f.max()))
                cv0 = max(v0, float(v_f.min())); cv1 = min(v1, float(v_f.max()))
                area_px = max(0.0, cu1 - cu0) * max(0.0, cv1 - cv0)
                if area_px < 4000:
                    continue

                mat_id = netz.material or ""
                shader = ""
                texs = {}
                rm = r_map.get(mat_id)
                if rm is not None:
                    try:
                        mobj = gfx.Material.aus_bytes(rm.data())
                        shader = mobj.shader
                        texs = dict(mobj.texturen())
                    except Exception:
                        pass

                z_med = float(np.median(z[in_roi])) if np.any(in_roi) else float(np.median(z_f))
                z_min = float(z[in_roi].min()) if np.any(in_roi) else float(z_f.min())
                submesh_hits.append({
                    "model": mid.rsplit("/", 1)[-1],
                    "model_full": mid,
                    "inst_name": ins["name"],
                    "inst_pos": [round(float(c), 2) for c in ins["pos"]],
                    "netz_idx": ni,
                    "verts": len(pts_l),
                    "tris": len(netz.indizes) // 3 if hasattr(netz, "indizes") else 0,
                    "z_min_m": round(z_min, 2),
                    "z_med_m": round(z_med, 2),
                    "screen_box": [round(cu0), round(cv0), round(cu1), round(cv1)],
                    "screen_area_px": round(area_px),
                    "world_y_range": [round(float(pts_w[:, 1].min()), 2), round(float(pts_w[:, 1].max()), 2)],
                    "mat": mat_id.rsplit("/", 1)[-1],
                    "mat_full": mat_id,
                    "shader": shader,
                    "textures": {k: v_t.rsplit("/", 1)[-1] for k, v_t in texs.items()},
                    "textures_full": texs,
                })

        # Sort by closest z_min first, then largest screen area
        submesh_hits.sort(key=lambda h: (h["z_min_m"], -h["screen_area_px"]))
        print(f"\n=== {png} FRONT-LEFT ROI HITS (top 20 closest) ===")
        decoded_tex_cache = {}
        colors = [(255, 60, 60), (60, 255, 60), (255, 255, 0), (255, 0, 255), (0, 200, 255), (255, 140, 0)]
        for idx, h in enumerate(submesh_hits[:20]):
            # Decode diffuse texture for top 12
            if idx < 12:
                diff_uri = None
                for tk, tv in h["textures_full"].items():
                    if "albedo" in tk.lower() or "diffuse" in tk.lower() or "colour" in tk.lower() or "color" in tk.lower() or tk.lower().endswith("_d"):
                        diff_uri = tv
                        break
                if diff_uri is None and h["textures_full"]:
                    diff_uri = next(iter(h["textures_full"].values()))
                if diff_uri:
                    if diff_uri not in decoded_tex_cache:
                        safe_fn = f"{p['tag']}_tex_{len(decoded_tex_cache):02d}_{diff_uri.rsplit('/',1)[-1].replace('.image','')}.png"
                        decoded_tex_cache[diff_uri] = decode_tex_top_mip(r_map, diff_uri, OUT_DIR / safe_fn)
                    h["diffuse_stats"] = decoded_tex_cache[diff_uri]

            sb = h["screen_box"]
            if idx < 6:
                col = colors[idx % len(colors)]
                draw.rectangle(sb, outline=col, width=3)
                draw.text((sb[0] + 6, sb[1] + 6 + 18 * idx), f"[{idx}] {h['model']}#{h['netz_idx']} z={h['z_min_m']}m {h['mat']}", fill=col)

            ds = h.get("diffuse_stats", {})
            rgb_s = f"rgb={ds.get('rgb_mean')} std={ds.get('rgb_std')} sat={ds.get('sat_mean')}" if "rgb_mean" in ds else ds.get("status", "")
            print(f"  [{idx:02d}] z={h['z_min_m']:5.1f}m area={h['screen_area_px']:7d} box={sb} | {h['model']}#{h['netz_idx']} | mat={h['mat']} | sh={h['shader']} | {rgb_s}")

        ov_path = OUT_DIR / f"overlay_{png}"
        img_base.save(ov_path)
        audit["front_left_200_and_116"][png] = {
            "pose": p,
            "overlay_png": str(ov_path),
            "top_hits": [{k: v for k, v in h.items() if k != "textures_full"} for h in submesh_hits[:25]],
        }

    # =========================================================================
    # PART 2: #132 (006-132.png) & #210 (007-210.png) red lantern & cord audit
    # =========================================================================
    fix_id = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
    fix_inst = next(ins for ins in insts if ins["model"] == fix_id)
    gm_fix = gfx.modell_laden(res_idx, fix_id, lod=0, welt=True)
    print(f"\n=== usr_rc23_landmark_fixtures.idf submeshes ({len(gm_fix.netze)}) ===")
    lantern_components = []
    for ni, netz in enumerate(gm_fix.netze):
        pts_w = transform_pts(np.asarray(netz.positionen, dtype=np.float64), fix_inst["matrix"])
        tris = np.asarray(netz.indizes, dtype=np.int32).reshape(-1, 3)
        mat_name = (netz.material or "").rsplit("/", 1)[-1]
        print(f"  submesh[{ni}]: verts={len(pts_w)} tris={len(tris)} mat={mat_name} y=[{pts_w[:,1].min():.2f}, {pts_w[:,1].max():.2f}]")

        # Connected components by shared vertices (spatial quantization 1mm to merge split seams)
        qpts = np.round(pts_w * 1000).astype(np.int64)
        _, inv = np.unique(qpts, axis=0, return_inverse=True)
        parent = list(range(len(np.unique(inv))))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        for t in tris:
            a, b, c = int(inv[t[0]]), int(inv[t[1]]), int(inv[t[2]])
            union(a, b); union(b, c)

        comp_verts: dict[int, list[int]] = {}
        for vi in range(len(pts_w)):
            root = find(int(inv[vi]))
            comp_verts.setdefault(root, []).append(vi)

        for root, vidxs in comp_verts.items():
            vp = pts_w[vidxs]
            mn = vp.min(axis=0); mx = vp.max(axis=0)
            ctr = 0.5 * (mn + mx)
            sz = mx - mn
            r_pav = math.hypot(ctr[0] - CX_P, ctr[2] - CZ_P)
            lantern_components.append({
                "submesh": ni,
                "mat": mat_name,
                "vcount": len(vidxs),
                "center": [round(float(c), 4) for c in ctr],
                "min": [round(float(c), 4) for c in mn],
                "max": [round(float(c), 4) for c in mx],
                "size": [round(float(c), 4) for c in sz],
                "dist_to_pavilion_xz": round(r_pav, 2),
                "is_pavilion": r_pav < 6.0,
            })

    outside_comps = [c for c in lantern_components if not c["is_pavilion"]]
    inside_comps = [c for c in lantern_components if c["is_pavilion"]]
    print(f"Total fixture components: {len(lantern_components)} (pavilion={len(inside_comps)}, outside_pavilion={len(outside_comps)})")

    for png in ["006-132.png", "007-210.png"]:
        p = poses[png]
        cam = np.array(p["xyz"], dtype=np.float64) + np.array([0.0, 0.72, 0.0])
        yaw = p["yaw"]
        img_base = Image.open(RUN_DIR / png).convert("RGB")
        draw = ImageDraw.Draw(img_base)

        vis_outside = []
        for idx, c in enumerate(outside_comps):
            pt = np.array([c["center"]], dtype=np.float64)
            u, v, z, x, y, fx = project_pts(pt, cam, yaw)
            zf = float(z[0]); uf = float(u[0]); vf = float(v[0])
            if 1.0 < zf < 140.0 and -50 <= uf <= 2610 and -50 <= vf <= 1490:
                diam_x = max(c["size"][0], c["size"][2])
                min_thick = min(c["size"][0], c["size"][2])
                px_w = (diam_x / zf) * fx
                px_h = (c["size"][1] / zf) * fx
                rec = {
                    "comp_idx": idx,
                    "submesh": c["submesh"],
                    "mat": c["mat"],
                    "center": c["center"],
                    "y_range": [c["min"][1], c["max"][1]],
                    "size_m": c["size"],
                    "dist_cam_m": round(zf, 2),
                    "uv_1440p": [round(uf, 1), round(vf, 1)],
                    "proj_w_px": round(px_w, 2),
                    "proj_h_px": round(px_h, 2),
                }
                vis_outside.append(rec)
                col = (0, 255, 255) if c["size"][1] > 0.6 else (255, 255, 0)
                r_draw = max(8, int(px_w * 0.6))
                draw.ellipse([uf - r_draw, vf - r_draw, uf + r_draw, vf + r_draw], outline=col, width=2)
                draw.text((uf + r_draw + 3, vf - 8), f"s{c['submesh']} z={zf:.1f}m w={px_w:.1f}px", fill=col)

        vis_outside.sort(key=lambda r: r["dist_cam_m"])
        print(f"\n=== {png} VISIBLE OUTSIDE-PAVILION FIXTURE COMPONENTS ({len(vis_outside)}) ===")
        for r in vis_outside[:30]:
            print(f"  z={r['dist_cam_m']:5.1f}m uv=({r['uv_1440p'][0]:6.1f},{r['uv_1440p'][1]:6.1f}) proj=({r['proj_w_px']:5.2f}x{r['proj_h_px']:5.2f}px) | s{r['submesh']} {r['mat']} ctr={r['center']} sz={r['size_m']}")

        # Also check Pavilion Tier 1/2/3 cord/rod thickness at 006-132
        pav_rods = [c for c in inside_comps if c["size"][1] > 0.5 and max(c["size"][0], c["size"][2]) < 0.15]
        pav_rod_px = []
        for c in pav_rods:
            pt = np.array([c["center"]], dtype=np.float64)
            u, v, z, _, _, fx = project_pts(pt, cam, yaw)
            if z[0] > 1.0:
                w_m = max(c["size"][0], c["size"][2])
                pav_rod_px.append({"center": c["center"], "size_m": c["size"], "z_m": round(float(z[0]), 2), "rod_px": round(float((w_m / z[0]) * fx), 2)})

        ov_path = OUT_DIR / f"overlay_{png}"
        img_base.save(ov_path)
        audit["lantern_132_and_210"][png] = {
            "pose": p,
            "overlay_png": str(ov_path),
            "visible_outside_components": vis_outside,
            "pavilion_thin_rod_count": len(pav_rods),
            "pavilion_rod_samples": pav_rod_px[:8],
        }

    EVIDENCE_OUT.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full projection audit JSON -> {EVIDENCE_OUT}")


if __name__ == "__main__":
    main()
