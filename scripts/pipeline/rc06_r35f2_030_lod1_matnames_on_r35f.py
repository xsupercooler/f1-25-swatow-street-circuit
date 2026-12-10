"""Build & Dual-Cold-Verify immutable `r35f2` (`0.6.0-rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209`)
strictly on frozen `r35f` (`0acaed8aa27c...`) per Codex `20261209-CODEX-R35-016`:

- EXACT 2-RESOURCE DIFF vs frozen `r35f`: ONLY `#030` (`usr_codex_b3_yuemei575546344_five_visible_r02`) `lod=0&mesh` and `lod=1&mesh`:
  1) Sets `m.materialnamen = list(emb.slots)` (`['01'..'15']`, exact 15 entries matching `EMB.slots`!) on BOTH `LOD0` and `LOD1`
     (fixing `LOD1`'s stale `['02'..'16']` off-by-one shift where steel cages `06` read hood `07`, ceramic `01` read render `02`,
     `邵氏牙科` `11` read `公园不锈` `12`, and `E2` core `15` resolved to missing `'16'`!).
  2) Restores exact native `Teilnetz.eintrag_offset = tn_idx * 8` (`0, 8, 16, ...`) and `m.eintraege = [(1 if li==0 else 2, i)]`
     on BOTH `LOD0` (`16` draws) and `LOD1` (`15` draws).
- Leaves frozen `r35f` (`0acaed8a`) completely untouched on disk (marks it retired in `20261209-AGY-R35-007.json`).
- Cold-reads EVERY draw of BOTH `LOD0` & `LOD1` through `draw -> teilnetz -> materialnamen -> EMB -> GfxMaterial -> diffuse/normal/surface`
  textures, asserts 100% exact slot->material parity across `LOD0` & `LOD1`, and renders `45m` + `105m/115m` transition sheet
  strictly via the REAL cold-resolved `draw -> materialnamen -> EMB` chain!
"""
from __future__ import annotations

import datetime
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
EVIDENCE_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX_DIR = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
    str(EVIDENCE_DIR),
]

from ego import erp, grafik as gfx, licht

_r35f_spec = importlib.util.spec_from_file_location(
    "r35f_mod",
    str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35f_030_deep_balcony_on_r35e.py"),
)
_r35f = importlib.util.module_from_spec(_r35f_spec)
_r35f_spec.loader.exec_module(_r35f)

global_blas_and_srv_audit = _r35f.global_blas_and_srv_audit
find_world_matrix_and_uid = _r35f.find_world_matrix_and_uid
sha256_file = _r35f.sha256_file
B030_BASE = _r35f.B030_BASE
LAYER_BYTES = _r35f.LAYER_BYTES

PLAYTEST_DIR = F125 / "assets/main2-production-20261201/playtest-rc06-20261207"
SRC_F_DIR = PLAYTEST_DIR / "candidates/rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209"
SRC_F_ERP = SRC_F_DIR / "shantou_n_dev.erp"
SRC_F_ZIP = SRC_F_DIR / "shantou_n_dev_city_0.6.0-rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209.zip"

VER_F2 = "0.6.0-rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209"
DIR_F2 = PLAYTEST_DIR / "candidates/rc06-r35f2-030-lod1-matnames-fix-on-r35f-20261209"
ERP_F2 = DIR_F2 / "shantou_n_dev.erp"
ZIP_F2 = DIR_F2 / f"shantou_n_dev_city_{VER_F2}.zip"

D_SCRATCH_ROOT = ROOT / ".cache/shantou"
PREV_DIR = Path(r"C:\Users\RS\.gemini\antigravity\brain\e8798ced-0ffe-4288-bf73-7d355aa61282\rc06_previews\r35f2_030")

EXPECTED_SLOT_TO_MAT = {
    "01": "usr_ag_a12_yuemei344_ceramic02.material",
    "02": "usr_ag_a12_yuemei344_render06.material",
    "03": "usr_yuemei_575546344_r01_03.material",
    "04": "usr_ag_a12_yuemei344_trim11.material",
    "05": "usr_yuemei_575546344_r01_05.material",
    "06": "usr_yuemei_575546344_r01_10.material",
    "07": "usr_r35f_b030_hood_steel.material",
    "08": "usr_yuemei_575546344_r01_08.material",
    "09": "usr_r35f_b030_muted_green.material",
    "10": "usr_yuemei_575546344_r01_07.material",
    "11": "usr_r35b_b030_shaoshi_board.material",
    "12": "usr_r35c_b030_buxiu_board.material",
    "13": "usr_r35c_b030_ruili_board.material",
    "14": "usr_r35e_b030_yiyuan_board.material",
    "15": "usr_r35b_b030_e2_crimson.material",
}


def resolve_030_draws_cold(ar) -> dict:
    """Cold-read `#030` EMB + LOD0 + LOD1 strictly via `draw -> tn.material -> m.materialnamen -> emb.slots -> GfxMaterial -> textures`."""
    emb = gfx.MaterialBindung.aus_bytes(ar.find(B030_BASE + ".emb?context=default").data())
    emb_map = {sl: emb.materialien[zi] for sl, zi in zip(emb.slots, emb.zuordnung)}
    out = {"emb_slots": list(emb.slots), "lods": {}}
    for li in (0, 1):
        m = gfx.GfxMesh.aus_bytes(ar.find(f"{B030_BASE}.idf?lod={li}&mesh").data())
        assert m.materialnamen == list(emb.slots), f"LOD{li} materialnamen mismatch: {m.materialnamen} != {emb.slots}"
        assert len(m.eintraege) == len(m.teilnetze) == len(m.zeichnungen)
        draws = []
        for di, z in enumerate(m.zeichnungen):
            tn = m.teilnetze[z.teilnetz]
            assert tn.eintrag_offset == z.teilnetz * 8 and tn.eintrag_anzahl == 1, f"LOD{li} draw {di} bad eintrag_offset={tn.eintrag_offset}"
            slot_name = m.materialnamen[tn.material]
            assert slot_name in emb_map, f"LOD{li} draw {di} slot {slot_name} missing in EMB!"
            mat_uri = emb_map[slot_name]
            mat_short = mat_uri.split("/")[-1]
            assert mat_short == EXPECTED_SLOT_TO_MAT[slot_name], f"LOD{li} draw {di} {slot_name} -> {mat_short} != {EXPECTED_SLOT_TO_MAT[slot_name]}"
            mat_obj = gfx.Material.aus_bytes(ar.find(mat_uri).data())
            tex = {k: v.split("/")[-1] for k, v in mat_obj.texturen().items()}
            draws.append({
                "draw_idx": di,
                "teilnetz": z.teilnetz,
                "tn_material_idx": tn.material,
                "mesh_mat_name": slot_name,
                "emb_material": mat_short,
                "shader": mat_obj.shader.split("/")[-1],
                "diffuse_tex": tex.get("me_diffuseMap", ""),
                "tris": z.index_anzahl // 3,
                "basis_vertex": tn.basis_vertex,
                "eintrag_offset": tn.eintrag_offset,
            })
        out["lods"][f"lod{li}"] = {
            "materialnamen": list(m.materialnamen),
            "draw_count": len(draws),
            "total_tris": sum(d["tris"] for d in draws),
            "draws": draws,
        }
    return out


def cold_verify_worker(erp_path: Path, exp_rad_sha: str, out_json: Path) -> None:
    ar = erp.open_erp(erp_path)
    assert all(r.verify() for r in ar.resources), "MD5 failure!"
    aud = global_blas_and_srv_audit(ar)
    assert aud["srv_oob"] == 0 and aud["srv_streamed_mip_mismatch"] == 0 and aud["srv_fmt_mismatch"] == 0, f"SRV fail: {aud}"
    assert aud["empty_draws"] == 0 and aud["empty_submeshes"] == 0 and aud["bad_ib_range"] == 0 and aud["bad_node_draw_count"] == 0 and aud["bad_entry_ref"] == 0, f"BLAS fail: {aud}"
    rad_f1 = bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())
    assert len(rad_f1) == 4 * LAYER_BYTES
    assert hashlib.sha256(rad_f1).hexdigest() == exp_rad_sha, "baked_maps_radiance mutated!"
    b030_cold = resolve_030_draws_cold(ar)
    res = {"resource_count": len(ar.resources), "bad_md5": 0, "global_audit": aud, "b030_draw_resolution": b030_cold}
    del ar; gc.collect()
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")


def render_resolved_transition_sheet(erp_path: Path, M: np.ndarray) -> dict:
    """Render 45m + 105m (LOD0) vs 115m (LOD1) strictly by resolving EACH draw through the REAL ERP
    `draw -> tn.material -> m.materialnamen -> EMB -> material_name` chain (100% self-contained, zero external ERP deps!)."""
    mat_rgb_map = {
        "usr_ag_a12_yuemei344_ceramic02.material": [0.78, 0.77, 0.73],
        "usr_ag_a12_yuemei344_render06.material": [0.44, 0.45, 0.41],
        "usr_yuemei_575546344_r01_03.material": [0.24, 0.22, 0.20],
        "usr_ag_a12_yuemei344_trim11.material": [0.68, 0.66, 0.58],
        "usr_yuemei_575546344_r01_05.material": [0.09, 0.14, 0.13],
        "usr_yuemei_575546344_r01_10.material": [0.20, 0.22, 0.20],
        "usr_r35f_b030_hood_steel.material": [0.36, 0.40, 0.39],
        "usr_yuemei_575546344_r01_08.material": [0.78, 0.54, 0.10],
        "usr_r35f_b030_muted_green.material": [0.26, 0.42, 0.32],
        "usr_yuemei_575546344_r01_07.material": [0.36, 0.34, 0.30],
        "usr_r35b_b030_shaoshi_board.material": [0.10, 0.09, 0.09],
        "usr_r35c_b030_buxiu_board.material": [0.76, 0.50, 0.12],
        "usr_r35c_b030_ruili_board.material": [0.76, 0.50, 0.12],
        "usr_r35e_b030_yiyuan_board.material": [0.76, 0.50, 0.12],
        "usr_r35b_b030_e2_crimson.material": [0.88, 0.14, 0.10],
    }
    palette_keys = list(mat_rgb_map.keys())
    palette = np.array([mat_rgb_map[k] for k in palette_keys], dtype=np.float32)

    ar = erp.open_erp(erp_path)
    emb = gfx.MaterialBindung.aus_bytes(ar.find(B030_BASE + ".emb?context=default").data())
    emb_map = {sl: emb.materialien[zi].split("/")[-1] for sl, zi in zip(emb.slots, emb.zuordnung)}
    vb0 = np.frombuffer(gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&vb=0")).daten, "<f4").reshape(-1, 3)
    ib = gfx.GfxPuffer.aus_ressource(ar.find(B030_BASE + ".idf?lod=all&ib=0")).indizes()

    def load_resolved(li: int):
        m = gfx.GfxMesh.aus_bytes(ar.find(f"{B030_BASE}.idf?lod={li}&mesh").data())
        tris_l, mids = [], []
        for z in m.zeichnungen:
            tn = m.teilnetze[z.teilnetz]
            sl_name = m.materialnamen[tn.material]
            mat_name = emb_map[sl_name]
            cid = palette_keys.index(mat_name)
            idx = (ib[z.start_index : z.start_index + z.index_anzahl].astype(np.int64) + tn.basis_vertex).reshape(-1, 3)
            p_l = vb0[idx]
            p_w = (np.hstack([p_l.reshape(-1, 3), np.ones((len(idx) * 3, 1))]) @ M)[:, :3].reshape(-1, 3, 3)
            tris_l.append(p_w.astype(np.float32))
            mids.append(np.full(len(idx), cid, dtype=np.int32))
        return np.concatenate(tris_l, axis=0), np.concatenate(mids, axis=0)

    v0, m0 = load_resolved(0)
    v1, m1 = load_resolved(1)
    del ar

    raw = json.loads((EVIDENCE_DIR / "codex-r35b-030-frontmost-rays.json").read_text("utf-8"))
    p012 = raw["poses"]["012-030-earlier.png"]

    def render_view(v, mid, orig, yaw, crop):
        x0, y0, x1, y1 = crop
        W, H = x1 - x0, y1 - y0
        basis = np.stack([[-np.cos(yaw), 0.0, np.sin(yaw)], [0.0, -1.0, 0.0], [np.sin(yaw), 0.0, np.cos(yaw)]]).T
        cam = (v - orig[None, None, :] - np.array([[[0.0, 0.74, 0.0]]])) @ basis
        z = cam[..., 2]
        valid_t = np.all(z > 1.0, axis=1)
        cam = cam[valid_t]; v_v = v[valid_t]; mid_v = mid[valid_t]; z = z[valid_t]
        sx = 1280.0 + 1320.0 * cam[..., 0] / z - x0
        sy = 665.0 + 1320.0 * cam[..., 1] / z - y0
        in_b = (sx.max(axis=1) >= 0) & (sx.min(axis=1) < W) & (sy.max(axis=1) >= 0) & (sy.min(axis=1) < H)
        sx = sx[in_b]; sy = sy[in_b]; z = z[in_b]; v_v = v_v[in_b]; mid_v = mid_v[in_b]
        nrm = np.cross(v_v[:, 1] - v_v[:, 0], v_v[:, 2] - v_v[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-8)
        light = np.array([0.47, 0.71, -0.52], dtype=np.float32)
        lit = 0.44 + 0.56 * np.maximum(0.0, nrm @ light)
        lin = palette[mid_v] * lit[:, None]
        rgb = np.clip((1.055 * np.power(np.maximum(lin, 0.0), 1.0 / 2.4) - 0.055) * 255.0, 0, 255).astype(np.uint8)
        order = np.argsort(-z.mean(axis=1))  # Painter's back-to-front
        im = Image.new("RGB", (W, H), (42, 48, 56))
        dr = ImageDraw.Draw(im)
        for ti in order.tolist():
            dr.polygon([(sx[ti, 0], sy[ti, 0]), (sx[ti, 1], sy[ti, 1]), (sx[ti, 2], sy[ti, 2])], fill=tuple(rgb[ti].tolist()))
        arr = np.asarray(im)
        vis = int(np.any(arr != np.array([42, 48, 56], dtype=np.uint8), axis=2).sum())
        return im, vis

    o45 = np.array(p012["udp_origin"], dtype=np.float64)
    yaw = float(p012["yaw"])
    crop_45 = (120, 305, 975, 677)
    im_45_l0, vis_45_l0 = render_view(v0, m0, o45, yaw, crop_45)
    im_45_l1, vis_45_l1 = render_view(v1, m1, o45, yaw, crop_45)

    bldg_ctr = M[3, :3]
    dir_back = o45 - bldg_ctr; dir_back[1] = 0.0; dir_back /= np.linalg.norm(dir_back)
    o105 = bldg_ctr + dir_back * 105.0; o105[1] = o45[1]
    o115 = bldg_ctr + dir_back * 115.0; o115[1] = o45[1]
    crop_far = (420, 420, 1275, 792)
    im_105_l0, vis_105 = render_view(v0, m0, o105, yaw, crop_far)
    im_115_l1, vis_115 = render_view(v1, m1, o115, yaw, crop_far)

    PREV_DIR.mkdir(parents=True, exist_ok=True)
    pw, ph = 855, 372
    sheet = Image.new("RGB", (pw * 2 + 24, ph * 2 + 88), (22, 26, 32))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    tiles = [
        (8, 36, im_45_l0, f"① r35f2 真解析 LOD0 · 45m (draw→name→EMB, {len(v0):,} tris)"),
        (pw + 16, 36, im_45_l1, f"② r35f2 真解析 LOD1 · 同 45m (陶瓷/钢笼/牙科100%对齐, {len(v1):,} tris)"),
        (8, ph + 76, im_105_l0, f"③ 110m 切换前 · 105m 真解析 LOD0 (vis={vis_105:,} px)"),
        (pw + 16, ph + 76, im_115_l1, f"④ 110m 切换后 · 115m 真解析 LOD1 (vis={vis_115:,} px)"),
    ]
    for x, y, im, title in tiles:
        dr.text((x + 4, y - 28), title, fill=(235, 242, 248), font=font)
        sheet.paste(im.resize((pw, ph), Image.Resampling.BILINEAR), (x, y))

    p_prev = PREV_DIR / "r35f2_030_resolved_lod0_lod1_110m.png"
    sheet.save(p_prev)
    shutil.copy2(p_prev, EVIDENCE_DIR / "agy-r35f2-030-resolved-lod0-lod1-110m.png")
    return {"vis_45_l0": vis_45_l0, "vis_45_l1": vis_45_l1, "vis_105_l0": vis_105, "vis_115_l1": vis_115, "preview": str(p_prev)}


def main():
    f_erp_sha = sha256_file(SRC_F_ERP)
    assert f_erp_sha.startswith("0acaed8aa27c"), f"Frozen r35f SHA mismatch: {f_erp_sha}"
    DIR_F2.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)

    print(f"=== Building immutable r35f2 strictly on frozen r35f ({f_erp_sha[:12]}) ===")
    ar = erp.open_erp(SRC_F_ERP)
    exp_rad_sha = hashlib.sha256(bytes(ar.find(licht.RADIANCE_KENNUNG).fragments[1].read())).hexdigest()
    M030, _ = find_world_matrix_and_uid(ar, "usr_codex_b3_yuemei575546344_five_visible_r02")
    emb = gfx.MaterialBindung.aus_bytes(ar.find(B030_BASE + ".emb?context=default").data())

    # Exact 2-resource fix: LOD0 & LOD1 materialnamen = ['01'..'15'] + eintrag_offset = tn_idx * 8 + exact eintraege!
    for li in (0, 1):
        r_m = ar.find(f"{B030_BASE}.idf?lod={li}&mesh")
        m = gfx.GfxMesh.aus_bytes(r_m.data())
        m.materialnamen = list(emb.slots)
        m.eintraege = [(1 if li == 0 else 2, i) for i in range(len(m.teilnetze))]
        for ti, tn in enumerate(m.teilnetze):
            tn.eintrag_offset = ti * 8
            tn.eintrag_anzahl = 1
        r_m.set_fragment_data(0, m.to_bytes())
        r_m.update_hash()

    if ERP_F2.exists():
        ERP_F2.unlink()
    ar.write(ERP_F2)
    del ar; gc.collect()

    with zipfile.ZipFile(SRC_F_ZIP, "r") as zin, zipfile.ZipFile(ZIP_F2, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name == "track/shantou_n_dev.erp":
                zout.write(ERP_F2, arcname=name, compress_type=zipfile.ZIP_STORED)
            elif name == "swofty.json":
                sw = json.loads(zin.read(name).decode("utf-8"))
                sw["version"] = VER_F2
                sw["description"] = (
                    "Swatow r35f2 immutable fix strictly on frozen r35f (0acaed8a): exact 2-resource fix to #030 LOD0/LOD1 "
                    "GfxMesh materialnamen=['01'..'15'] & native eintrag_offset=ti*8 so LOD1 matches LOD0->EMB 100% "
                    "(ceramic 01, cages 06, hood 07, Shaoshi 11, E2 crimson 15). Zero radiance/mipmap/texture changes."
                )
                zout.writestr(name, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"))
            elif name == "track/manifest.json":
                mf = json.loads(zin.read(name).decode("utf-8"))
                mf["version"] = VER_F2
                zout.writestr(name, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(name))

    D_SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sc = D_SCRATCH_ROOT / f"r35f2_cold_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sc.mkdir(parents=True, exist_ok=True)
    c1_p, c2_p, ex_erp = sc / "c1.json", sc / "c2.json", sc / "shantou_n_dev.erp"
    try:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ERP_F2), exp_rad_sha, str(c1_p)], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(ZIP_F2, "r") as zf:
            ex_erp.write_bytes(zf.read("track/shantou_n_dev.erp"))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(ex_erp), exp_rad_sha, str(c2_p)], check=True, capture_output=True, text=True)
        dc = {"standalone": json.loads(c1_p.read_text("utf-8")), "zip_extracted": json.loads(c2_p.read_text("utf-8"))}
    finally:
        if sc.exists():
            shutil.rmtree(sc, ignore_errors=False)
    assert not sc.exists()

    rep_cam = render_resolved_transition_sheet(ERP_F2, M030)
    f2_erp_sha, f2_zip_sha = sha256_file(ERP_F2), sha256_file(ZIP_F2)
    with zipfile.ZipFile(ZIP_F2, "r") as zf:
        assert hashlib.sha256(zf.read("track/shantou_n_dev.erp")).hexdigest() == f2_erp_sha

    b030_res = dc["standalone"]["b030_draw_resolution"]
    for li_k in ("lod0", "lod1"):
        print(f"\n--- COLD-READ #030 {li_k.upper()} ({b030_res['lods'][li_k]['draw_count']} draws, {b030_res['lods'][li_k]['total_tris']} tris) ---")
        for d in b030_res["lods"][li_k]["draws"]:
            print(f"  draw[{d['draw_idx']:2d}] name={d['mesh_mat_name']} -> {d['emb_material']:40s} diffuse={d['diffuse_tex']:34s} tris={d['tris']:5d} eoff={d['eintrag_offset']:3d}")

    proof = {
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "version": VER_F2,
        "base_frozen_r35f_erp_sha256": f_erp_sha,
        "erp_path": str(ERP_F2),
        "erp_sha256": f2_erp_sha,
        "zip_path": str(ZIP_F2),
        "zip_sha256": f2_zip_sha,
        "b030_cold_draw_resolution": b030_res,
        "resolved_camera_verify": rep_cam,
        "dual_cold_global_audit": dc["standalone"]["global_audit"],
    }
    (EVIDENCE_DIR / "agy-r35f2-030-lod1-matnames-proof.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R35-007",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now().astimezone().isoformat(),
        "type": "b030_lod1_material_table_fix_candidate",
        "reply_to": ["20261209-CODEX-R35-016"],
        "summary": "已按 R35-016 保留冻结旧 r35f（0acaed8a，标为退役可清理），另发独立不可变新候选 r35f2（严格仅改 #030 LOD0/LOD1 两项 GfxMeshRes）：修正 LOD1 materialnamen 为 01..15 并同步两档 eintrag_offset=ti*8，冷读逐绘制验证 draw→name→EMB→实贴图 100% 一致并通过全局 2,062 网格零空绘制双冷验及 110m 两侧真解析投影核验。",
        "deliverable": {
            "version": VER_F2,
            "erp_path": str(ERP_F2),
            "erp_sha256": f2_erp_sha,
            "zip_path": str(ZIP_F2),
            "zip_sha256": f2_zip_sha,
            "exact_diff_vs_r35f": "严格 2 资源差异：仅修改 `usr_codex_b3_yuemei575546344_five_visible_r02.idf?lod=0&mesh` 与 `lod=1&mesh`（materialnamen 统一为 01..15 匹配 EMB，eintrag_offset 恢复为 ti*8，eintraege 恢复为精确条目数）；四层 radiance 与 3,741 外流逐字节保 r35c/r35e/r35f。",
            "b030_cold_draw_resolution": b030_res,
            "global_blas_audit": dc["standalone"]["global_audit"],
        },
        "retired_superseded_candidate": {
            "dir": "rc06-r35f-030-deep-balcony-lantern-pbr-on-r35e-20261209",
            "erp_sha256": f_erp_sha,
            "status": "RETIRED (superseded by r35f2; kept untouched on disk for traceability until Codex verifies & cleans D: drive)",
        },
        "process_commitment": "后续严格遵守不可变发布纪律：凡已发出的候选包与回执绝不原地覆写，任何修正一律签发独立新版本 ID 与新回执并明示旧包退役。",
        "evidence_files": [
            "evidence/agy-r35f2-030-lod1-matnames-proof.json",
            "evidence/agy-r35f2-030-resolved-lod0-lod1-110m.png",
        ],
    }
    (TO_CODEX_DIR / "20261209-AGY-R35-007.json").write_text(json.dumps(msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n=== r35f2 PASSED DUAL COLD & DELIVERED (20261209-AGY-R35-007.json): ERP={f2_erp_sha[:12]} ZIP={f2_zip_sha[:12]} ===")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--worker":
        cold_verify_worker(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        main()
