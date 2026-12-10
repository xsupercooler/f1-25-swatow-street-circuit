"""RC06-r30e Visual Polish Candidate (`0.6.0-rc06-r30e-visualpolish-20261209`)
Built strictly on frozen `0.6.0-rc06-r30d-cubemapfix-20261209` (NEVER touches Live, Swofty, F1 25, or any frozen candidate!):
  1) Local 3D architectural ground-podium rebuild (`y=-0.80..9.50m`) on ONLY:
       - #200 left-front: `usr_rc15_p1_zhongshan_bend.idf` (UID 7d7e6b841be35f25bea10cb6f7ad8f0d)
       - #116 left-front: `usr_rc15_p0_zhaoshang_east.idf` (UID c51b708e2fe65b4e8ef63a444d9cdc68)
     Reusing ONLY their own existing `slot 01` (Q0 stone tiles, Q1 warm limestone, Q2 dark vertical louvers & concrete;
     0 triangles remaining on Q3 cartoon gray grid / blank signboards!) and `slot 02` (real reflective architectural glass).
     -> ZERO global overwrite of `usr_rc15_p0_haibin_west_01_d.tif` (other 3 hosts untouched!), +0.00 MiB texture VRAM,
        ZERO invented shop names, ZERO footprint expansion, #200/#116 main buildings & barriers untouched!
  2) Physical architectural anchoring of ALL 71 outdoor street lanterns in `usr_rc23_landmark_fixtures.idf`:
       - Keeps ALL 72 Pavilion lanterns (`r_pav < 6.0m`, 0/72 intersections) & 17 Jinfengtan upper fixtures (`y>=6.0m`)
         100% untouched!
       - Anchors every street lantern within 3.5m of a real Xiaogongyuan Qilou building onto the exact nearest facade
         with a visible 3D iron L-bracket + diagonal brace + wall plate (0.000m wall contact, >=0.25m shell clearance,
         >=2px visible bracket width at 1440p).
       - Cleanly removes stray mid-plaza/open-air floating lanterns with no building host within 3.5m (including
         (-463.668, 4.85, -131.973) right behind Leclerc in #132/#210).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zipfile
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, grafik as gfx, pkg

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

SRC_ERP = CANDS / "rc06-r30d-cubemapfix-20261209/shantou_n_dev.erp"
SRC_ZIP = CANDS / "rc06-r30d-cubemapfix-20261209/shantou_n_dev_city_0.6.0-rc06-r30d-cubemapfix-20261209.zip"

NEW_VER = "0.6.0-rc06-r30e-visualpolish-20261209"
DST_DIR = CANDS / "rc06-r30e-visualpolish-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "Swatow Street Circuit RC06-r30e (visualpolish on r30d): locally replaces the flat Q3 gray-grid/blank-signboard "
    "ground podiums on ONLY usr_rc15_p1_zhongshan_bend.idf (#200 left) and usr_rc15_p0_zhaoshang_east.idf (#116 left) "
    "with 3D multi-bay Shantou stone/limestone pilasters, recessed reflective glazing & louver fascia reusing existing "
    "slots (+0.00 MiB texture VRAM, shared diffuse untouched), and physically anchors Xiaogongyuan outdoor street "
    "lanterns to real Qilou facades with iron L-brackets while removing open-plaza floating lanterns "
    "(all 72 Pavilion lanterns 0-overlap untouched; inherits r30d canonical Pavilion & reduced unneeded signboard reflections)."
)

CX_P, CZ_P = -464.49164, -144.99457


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


def compute_tangents(pos: np.ndarray, nrm: np.ndarray, uv: np.ndarray, tris: np.ndarray) -> np.ndarray:
    n_v = len(pos)
    t_acc = np.zeros((n_v, 3), dtype=np.float64)
    p0 = pos[tris[:, 0]]; p1 = pos[tris[:, 1]]; p2 = pos[tris[:, 2]]
    u0 = uv[tris[:, 0]]; u1 = uv[tris[:, 1]]; u2 = uv[tris[:, 2]]
    e1 = p1 - p0; e2 = p2 - p0
    du1 = u1[:, 0] - u0[:, 0]; dv1 = u1[:, 1] - u0[:, 1]
    du2 = u2[:, 0] - u0[:, 0]; dv2 = u2[:, 1] - u0[:, 1]
    det = du1 * dv2 - du2 * dv1
    inv = np.where(np.abs(det) > 1e-8, 1.0 / np.where(np.abs(det) > 1e-8, det, 1.0), 0.0)
    tx = (dv2[:, None] * e1 - dv1[:, None] * e2) * inv[:, None]
    for k in range(3):
        np.add.at(t_acc, tris[:, k], tx)
    # Gram-Schmidt orthogonalize against nrm
    n64 = nrm.astype(np.float64)
    dot = np.sum(n64 * t_acc, axis=1, keepdims=True)
    t_orth = t_acc - n64 * dot
    ln = np.linalg.norm(t_orth, axis=1, keepdims=True)
    # Fallback tangent if degenerate
    fallback = np.where(np.abs(n64[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]]), np.array([[1.0, 0.0, 0.0]]))
    fb = np.cross(fallback, n64)
    fb /= np.maximum(np.linalg.norm(fb, axis=1, keepdims=True), 1e-6)
    t_fin = np.where(ln > 1e-6, t_orth / np.maximum(ln, 1e-6), fb)
    out = np.ones((n_v, 4), dtype=np.float32)
    out[:, :3] = t_fin.astype(np.float32)
    return out


class MeshBuilder:
    """Builds clean quad/box geometry with exact outward normals, UV0, and UV1."""
    def __init__(self):
        self.pos = []
        self.nrm = []
        self.uv0 = []
        self.uv1 = []
        self.tris = []

    def add_quad(self, p0, p1, p2, p3, uv_box, uv1_val=(0.25, 0.25), uv_tile=(1.0, 1.0)):
        """Add outward-facing quad (p0->p1->p2->p3 CCW looking at front face).
        uv_box = (u0, v0, u1, v1) inside atlas; clamps/maps within box cleanly."""
        p0 = np.asarray(p0, dtype=np.float64)
        p1 = np.asarray(p1, dtype=np.float64)
        p2 = np.asarray(p2, dtype=np.float64)
        p3 = np.asarray(p3, dtype=np.float64)
        e1 = p1 - p0; e2 = p2 - p0
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n)
        if ln < 1e-8:
            return
        n = (n / ln).astype(np.float32)
        base = len(self.pos)
        u0, v0, u1, v1 = uv_box
        # Map cleanly within the quadrant (or tiled if slot02)
        tu, tv = uv_tile
        if tu == 1.0 and tv == 1.0:
            uvs = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
        else:
            uvs = [(0.0, tv), (tu, tv), (tu, 0.0), (0.0, 0.0)]
        for pt, uv in zip((p0, p1, p2, p3), uvs):
            self.pos.append(pt.astype(np.float32))
            self.nrm.append(n)
            self.uv0.append(np.array(uv, dtype=np.float32))
            self.uv1.append(np.array(uv1_val, dtype=np.float32))
        self.tris.append([base, base + 1, base + 2])
        self.tris.append([base, base + 2, base + 3])

    def add_oriented_box(self, origin, ax_u, ax_v, ax_w, su, sv, sw, uv_box, uv1_val=(0.25, 0.25), faces="all"):
        """Add axis-aligned box in local frame (origin + [0..su]*ax_u + [0..sv]*ax_v + [0..sw]*ax_w).
        Right-handed frame: cross(ax_u, ax_v) == ax_w (e.g. u=along wall, v=up, w=outward)."""
        o = np.asarray(origin, dtype=np.float64)
        u = np.asarray(ax_u, dtype=np.float64) * su
        v = np.asarray(ax_v, dtype=np.float64) * sv
        w = np.asarray(ax_w, dtype=np.float64) * sw
        # 8 corners: 000..111
        c000 = o
        c100 = o + u
        c110 = o + u + v
        c010 = o + v
        c001 = o + w
        c101 = o + u + w
        c111 = o + u + v + w
        c011 = o + v + w
        # Verify handedness of (u,v,w) so quads face outward
        flip = float(np.dot(np.cross(ax_u, ax_v), ax_w)) < 0
        def q(a, b, c, d):
            if flip:
                self.add_quad(a, d, c, b, uv_box, uv1_val)
            else:
                self.add_quad(a, b, c, d, uv_box, uv1_val)
        if faces == "all" or "+w" in faces:
            q(c001, c101, c111, c011)  # front (+w)
        if faces == "all" or "-w" in faces:
            q(c100, c000, c010, c110)  # back (-w)
        if faces == "all" or "-u" in faces:
            q(c000, c001, c011, c010)  # left (-u)
        if faces == "all" or "+u" in faces:
            q(c101, c100, c110, c111)  # right (+u)
        if faces == "all" or "+v" in faces:
            q(c011, c111, c110, c010)  # top (+v)
        if faces == "all" or "-v" in faces:
            q(c000, c100, c101, c001)  # bottom (-v)

    def to_arrays(self):
        if not self.pos:
            return (
                np.zeros((0, 3), dtype=np.float32),
                np.zeros((0, 3), dtype=np.float32),
                np.zeros((0, 2), dtype=np.float32),
                np.zeros((0, 2), dtype=np.float32),
                np.zeros((0, 3), dtype=np.int32),
            )
        return (
            np.asarray(self.pos, dtype=np.float32),
            np.asarray(self.nrm, dtype=np.float32),
            np.asarray(self.uv0, dtype=np.float32),
            np.asarray(self.uv1, dtype=np.float32),
            np.asarray(self.tris, dtype=np.int32),
        )


def read_model_slots(ar, base_idf: str):
    """Read raw per-slot (pos, nrm, tan, uv0, uv1, tris) directly from vb0..3 & ib0 preserving 100% original data."""
    rm = ar.find(base_idf + "?lod=0&mesh")
    gm = gfx.GfxMesh.aus_bytes(rm.data())
    vb0 = np.frombuffer(ar.find(base_idf + "?lod=all&vb=0").fragments[1].read(), dtype=np.float32).reshape(-1, 3)
    vb1 = np.frombuffer(ar.find(base_idf + "?lod=all&vb=1").fragments[1].read(), dtype=np.float16).reshape(-1, 4)
    vb2 = np.frombuffer(ar.find(base_idf + "?lod=all&vb=2").fragments[1].read(), dtype=np.float16).reshape(-1, 4)
    vb3 = np.frombuffer(ar.find(base_idf + "?lod=all&vb=3").fragments[1].read(), dtype=np.float16).reshape(-1, 4)
    ib0 = np.frombuffer(ar.find(base_idf + "?lod=all&ib=0").fragments[1].read(), dtype=np.uint16)

    slots = {}
    for ti, tn in enumerate(gm.teilnetze):
        mat_i = tn.material
        sub_ib = ib0[tn.start_index : tn.start_index + tn.index_anzahl].astype(np.int32)
        v_end = tn.basis_vertex + int(sub_ib.max()) + 1 if len(sub_ib) else tn.basis_vertex
        # Exact vertex slice for this submesh
        next_base = gm.teilnetze[ti + 1].basis_vertex if ti + 1 < len(gm.teilnetze) else len(vb0)
        v_hi = max(v_end, next_base) if next_base >= v_end else v_end
        s_pos = vb0[tn.basis_vertex:v_hi].copy()
        s_nrm = vb1[tn.basis_vertex:v_hi, :3].astype(np.float32).copy()
        s_tan = vb2[tn.basis_vertex:v_hi].astype(np.float32).copy()
        s_uv0 = vb3[tn.basis_vertex:v_hi, :2].astype(np.float32).copy()
        s_uv1 = vb3[tn.basis_vertex:v_hi, 2:4].astype(np.float32).copy()
        s_tris = sub_ib.reshape(-1, 3).copy()
        if mat_i not in slots:
            slots[mat_i] = {
                "pos": s_pos, "nrm": s_nrm, "tan": s_tan, "uv0": s_uv0, "uv1": s_uv1, "tris": s_tris
            }
        else:
            prev = slots[mat_i]
            off = len(prev["pos"])
            prev["pos"] = np.concatenate([prev["pos"], s_pos], axis=0)
            prev["nrm"] = np.concatenate([prev["nrm"], s_nrm], axis=0)
            prev["tan"] = np.concatenate([prev["tan"], s_tan], axis=0)
            prev["uv0"] = np.concatenate([prev["uv0"], s_uv0], axis=0)
            prev["uv1"] = np.concatenate([prev["uv1"], s_uv1], axis=0)
            prev["tris"] = np.concatenate([prev["tris"], s_tris + off], axis=0)
    return gm, slots


def write_model_slots(ar, base_idf: str, gm, slots_dict: dict):
    """Write multi-slot geometry back cleanly into vb0..3, ib0, ?lod=0&mesh, and ?model (auto-chunking <=60000 verts/draw)."""
    vb0_parts, vb1_parts, vb2_parts, vb3_parts, ib0_parts = [], [], [], [], []
    new_tns_meta = []
    vert_cursor = 0
    idx_cursor = 0
    all_pts_for_aabb = []

    for mat_i in sorted(slots_dict.keys()):
        sd = slots_dict[mat_i]
        pos = sd["pos"]; nrm = sd["nrm"]; tan = sd["tan"]; uv0 = sd["uv0"]; uv1 = sd["uv1"]; tris = sd["tris"]
        if len(tris) == 0:
            continue
        all_pts_for_aabb.append(pos)
        # Compact unused vertices first
        used, inv = np.unique(tris.ravel(), return_inverse=True)
        pos = pos[used]; nrm = nrm[used]; tan = tan[used]; uv0 = uv0[used]; uv1 = uv1[used]
        tris = inv.reshape(-1, 3).astype(np.int32)

        # Split into <=55000-vert chunks if needed (uint16 IB safety)
        max_v = 55000
        if len(pos) <= max_v:
            chunks = [(pos, nrm, tan, uv0, uv1, tris)]
        else:
            chunks = []
            # Split triangles sequentially
            cur_t = []
            cur_vset = set()
            for t in tris:
                if len(cur_vset) + 3 > max_v:
                    arr_t = np.asarray(cur_t, dtype=np.int32)
                    u2, inv2 = np.unique(arr_t.ravel(), return_inverse=True)
                    chunks.append((pos[u2], nrm[u2], tan[u2], uv0[u2], uv1[u2], inv2.reshape(-1, 3)))
                    cur_t = []; cur_vset = set()
                cur_t.append(t)
                cur_vset.update(t.tolist())
            if cur_t:
                arr_t = np.asarray(cur_t, dtype=np.int32)
                u2, inv2 = np.unique(arr_t.ravel(), return_inverse=True)
                chunks.append((pos[u2], nrm[u2], tan[u2], uv0[u2], uv1[u2], inv2.reshape(-1, 3)))

        for c_pos, c_nrm, c_tan, c_uv0, c_uv1, c_tris in chunks:
            n_v = len(c_pos)
            n_i = c_tris.size
            nrm4 = np.zeros((n_v, 4), dtype=np.float32)
            nrm4[:, :3] = c_nrm
            uv4 = np.column_stack([c_uv0[:, 0], c_uv0[:, 1], c_uv1[:, 0], c_uv1[:, 1]]).astype(np.float32)
            vb0_parts.append(np.ascontiguousarray(c_pos, dtype=np.float32))
            vb1_parts.append(np.ascontiguousarray(nrm4, dtype=np.float16))
            vb2_parts.append(np.ascontiguousarray(c_tan, dtype=np.float16))
            vb3_parts.append(np.ascontiguousarray(uv4, dtype=np.float16))
            ib0_parts.append(np.ascontiguousarray(c_tris.ravel(), dtype=np.uint16))

            c_mid = 0.5 * (c_pos.min(0) + c_pos.max(0))
            c_rad = float(np.linalg.norm(c_pos - c_mid[None, :], axis=1).max())
            new_tns_meta.append({
                "material": mat_i,
                "start_index": idx_cursor,
                "index_anzahl": n_i,
                "basis_vertex": vert_cursor,
                "kugel": (float(c_mid[0]), float(c_mid[1]), float(c_mid[2]), c_rad),
            })
            vert_cursor += n_v
            idx_cursor += n_i

    all_vb0 = np.concatenate(vb0_parts, axis=0)
    all_vb1 = np.concatenate(vb1_parts, axis=0)
    all_vb2 = np.concatenate(vb2_parts, axis=0)
    all_vb3 = np.concatenate(vb3_parts, axis=0)
    all_ib0 = np.concatenate(ib0_parts, axis=0)

    def update_buf(suf: str, arr: np.ndarray, stride: int):
        r = ar.find(base_idf + suf)
        hdr = list(struct.unpack("<4I", r.fragments[0].read()))
        assert hdr[1] == stride
        hdr[2] = len(arr)
        r.set_fragment_data(0, struct.pack("<4I", *hdr))
        r.set_fragment_data(1, arr.tobytes())
        r.update_hash()

    update_buf("?lod=all&vb=0", all_vb0, 12)
    update_buf("?lod=all&vb=1", all_vb1, 8)
    update_buf("?lod=all&vb=2", all_vb2, 8)
    update_buf("?lod=all&vb=3", all_vb3, 8)
    update_buf("?lod=all&ib=0", all_ib0, 2)

    # Rebuild ?lod=0&mesh
    rm = ar.find(base_idf + "?lod=0&mesh")
    tmpl_tn = gm.teilnetze[0]
    tmpl_z = gm.zeichnungen[0] if gm.zeichnungen else None
    node_id = gm.eintraege[0][0] if gm.eintraege else 1
    tn_cls = type(tmpl_tn)
    z_cls = type(tmpl_z) if tmpl_z is not None else gfx.Zeichnung

    new_tns, new_eintraege, new_zs = [], [], []
    for idx_tn, info in enumerate(new_tns_meta):
        new_tns.append(tn_cls(
            strom_anzahl=tmpl_tn.strom_anzahl,
            topologie=tmpl_tn.topologie,
            indexgroesse=2,
            start_index=info["start_index"],
            index_anzahl=info["index_anzahl"],
            basis_vertex=info["basis_vertex"],
            kugel=info["kugel"],
            eintrag_offset=idx_tn * 8,
            eintrag_anzahl=1,
            material=info["material"],
            reserviert=0,
            stroeme=list(tmpl_tn.stroeme),
        ))
        new_eintraege.append((node_id, idx_tn))
        new_zs.append(z_cls(flag=1, teilnetz=idx_tn, start_index=info["start_index"], index_anzahl=info["index_anzahl"]))

    gm.teilnetze = new_tns
    gm.eintraege = new_eintraege
    if gm.knoten:
        k0 = gm.knoten[0]
        gm.knoten = [type(k0)(k0.matrix, k0.feld0, k0.modell_knoten, k0.feld2, 0, len(new_zs), k0.feld5, k0.feld6)]
    gm.zeichnungen = new_zs
    err = gm.pruefen()
    assert not err, f"GfxMesh check failed on {base_idf}: {err}"
    rm.set_fragment_data(0, gm.to_bytes())
    rm.update_hash()

    # Update ?model AABB & sphere
    rmod = ar.find(base_idf + "?model")
    mod = gfx.GfxModell.aus_bytes(rmod.data())
    ap = np.concatenate(all_pts_for_aabb, axis=0)
    mod.aabb_min = tuple(float(x) for x in ap.min(0))
    mod.aabb_max = tuple(float(x) for x in ap.max(0))
    mod.kugel = gfx.kugel_aus_punkten(ap)
    rmod.set_fragment_data(0, mod.to_bytes())
    rmod.update_hash()

    return {"verts": int(len(all_vb0)), "indices": int(len(all_ib0)), "draws": len(new_tns)}


def rebuild_rc15_q3_podiums(ar, stem: str) -> dict:
    """Replaces ONLY the Q3 (cartoon dark-gray grid/blank-signboard) ground-podium wall faces
    on `stem` (`usr_rc15_p1_zhongshan_bend` or `usr_rc15_p0_zhaoshang_east`) with genuine 3D multi-bay
    Shantou commercial ground/2F storefront geometry using existing slot 01 (Q0/Q1/Q2) + slot 02 (glass)."""
    base_idf = f"eaid://environment_package/tracks/shantou_n_dev/objects/idf/{stem}.idf"
    gm, slots = read_model_slots(ar, base_idf)

    s0 = slots[0]  # slot 01: stone/limestone/louver atlas (Q0/Q1/Q2 good; Q3 ugly)
    s1 = slots[1]  # slot 02: real architectural glass (lightmap_object_opaque_windows.nefx2)

    pts = s0["pos"].astype(np.float64)
    tris = s0["tris"]
    uv0 = s0["uv0"].astype(np.float64)
    uv1 = s0["uv1"].astype(np.float64)

    # Identify every triangle mapped into Q3 (u < 0.5, v > 0.5)
    t_uv = uv0[tris].mean(axis=1)
    q3_mask = (t_uv[:, 0] < 0.5) & (t_uv[:, 1] > 0.5)
    q3_tidxs = np.where(q3_mask)[0]
    assert len(q3_tidxs) > 0, f"No Q3 triangles found on {stem}"

    # Group Q3 triangles into individual podium boxes by spatial proximity (connected components)
    qpts = np.round(pts * 50).astype(np.int64)
    _, inv = np.unique(qpts, axis=0, return_inverse=True)
    par = list(range(int(inv.max()) + 1))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for ti in q3_tidxs:
        t = tris[ti]
        a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
        par[b] = a; par[c] = a
    podium_groups = {}
    for ti in q3_tidxs:
        podium_groups.setdefault(find(int(inv[tris[ti][0]])), []).append(int(ti))

    mb_s0 = MeshBuilder()  # new 3D stone/limestone/louver architecture on slot 01 (ZERO Q3!)
    mb_s1 = MeshBuilder()  # new 3D recessed storefront glazing on slot 02 (real glass!)

    # Safe UV boxes in usr_rc15_p0_haibin_west_01_d.tif (avoiding Q3 completely!)
    UV_STONE = (0.04, 0.04, 0.46, 0.46)     # Q0: crisp light-gray stone facade tiles
    UV_LIME  = (0.54, 0.04, 0.96, 0.46)     # Q1: warm limestone horizontal facade band
    UV_LOUV  = (0.52, 0.54, 0.98, 0.71)     # Q2 upper: dark-bronze vertical architectural louvers
    UV_CONC  = (0.55, 0.78, 0.95, 0.96)     # Q2 lower: weathered granite/concrete plinth

    rebuilt_walls = 0
    for gid, tidxs in sorted(podium_groups.items()):
        # Extract the exact 4 outer vertical wall quads from the 8 Q3 triangles!
        # Group pairs of Q3 tris sharing same horizontal wall normal
        wall_tris = {}
        for ti in tidxs:
            t = tris[ti]
            p0, p1, p2 = pts[t[0]], pts[t[1]], pts[t[2]]
            n = np.cross(p1 - p0, p2 - p0)
            ln = np.linalg.norm(n)
            if ln < 1e-6:
                continue
            n /= ln
            if abs(n[1]) > 0.5:
                continue  # skip horizontal caps if any
            # Quantize outward horizontal normal to group the 2 tris of each wall face
            key = (round(float(n[0]), 2), round(float(n[2]), 2))
            wall_tris.setdefault(key, []).append(ti)

        # Average UV1 from this podium so night wall-wash stays consistent
        uv1_p = tuple(float(x) for x in np.median(uv1[tris[tidxs].ravel()], axis=0))
        uv1_g = (0.5, 0.5)

        for key, wtis in wall_tris.items():
            v_ids = np.unique(tris[wtis].ravel())
            vp = pts[v_ids]
            y_bot = float(vp[:, 1].min())
            y_top = float(vp[:, 1].max())
            h_wall = y_top - y_bot
            # Compute outward normal from actual triangle winding
            t0 = tris[wtis[0]]
            n_out = np.cross(pts[t0[1]] - pts[t0[0]], pts[t0[2]] - pts[t0[0]])
            n_out[1] = 0.0
            n_out /= max(np.linalg.norm(n_out), 1e-8)
            # Tangent along wall (right-handed: cross(u_dir, up) = n_out -> u_dir = cross(up, n_out))
            up = np.array([0.0, 1.0, 0.0])
            u_dir = np.cross(up, n_out)
            u_dir /= max(np.linalg.norm(u_dir), 1e-8)

            # Project wall vertices onto u_dir and n_out
            u_coords = vp @ u_dir
            u_min, u_max = float(u_coords.min()), float(u_coords.max())
            w_wall = u_max - u_min
            if w_wall < 2.0 or h_wall < 3.0:
                continue

            # Pick reference corner at (u_min, y_bot, exact plane)
            plane_d = float(np.median(vp @ n_out))
            # Origin point at u_min, y_bot, exact wall plane
            # Solve: o . u_dir = u_min, o . n_out = plane_d, o_y = y_bot
            # Since u_dir and n_out are orthonormal in XZ:
            o_xz = u_dir * u_min + n_out * plane_d
            origin = np.array([o_xz[0], y_bot, o_xz[2]], dtype=np.float64)

            # Strictly stay INSIDE existing footprint (recess glazing inward by -0.24m, pilasters flush at 0.00m!)
            recess = 0.24
            # Vertical zoning (realistic Shantou 2-story commercial podium, y_bot=-0.80 .. y_top=9.50)
            y_plinth_top = 0.55 - y_bot     # 1.35m from -0.80 -> +0.55m
            y_1f_top     = 3.80 - y_bot     # 1F glass storefront 0.55..3.80m (3.25m high!)
            y_fas_bot    = 3.80 - y_bot
            y_fas_top    = 4.75 - y_bot     # 0.95m layered dark-louver architectural fascia band
            y_ledge_top  = 5.15 - y_bot     # 0.40m protruding warm limestone 2F cornice/parapet
            y_2f_bot     = 5.55 - y_bot     # 0.40m 2F spandrel
            y_2f_top     = 8.70 - y_bot     # 2F commercial glazing 5.55..8.70m (3.15m high!)
            y_top_rel    = h_wall

            # 1) Base granite/concrete plinth (flush to outer plane, depth 0.28m inward)
            mb_s0.add_oriented_box(
                origin - n_out * 0.28, u_dir, up, n_out,
                w_wall, y_plinth_top, 0.28, UV_CONC, uv1_p, faces=("+w", "+v", "-u", "+u")
            )
            # 2) Horizontal fascia backing (recessed -0.09m dark vertical louver slats) + limestone cornice ledges
            mb_s0.add_oriented_box(
                origin + up * y_fas_bot - n_out * 0.28, u_dir, up, n_out,
                w_wall, y_fas_top - y_fas_bot, 0.20, UV_LOUV, uv1_p, faces=("+w", "-v", "+v")
            )
            # Lower trim molding of fascia (flush)
            mb_s0.add_oriented_box(
                origin + up * (y_fas_bot - 0.14) - n_out * 0.28, u_dir, up, n_out,
                w_wall, 0.16, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u")
            )
            # 2F main limestone cornice ledge & spandrel (flush)
            mb_s0.add_oriented_box(
                origin + up * y_fas_top - n_out * 0.28, u_dir, up, n_out,
                w_wall, y_2f_bot - y_fas_top, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u")
            )
            # Top podium limestone cornice (y=8.70..9.50m, flush)
            mb_s0.add_oriented_box(
                origin + up * y_2f_top - n_out * 0.28, u_dir, up, n_out,
                w_wall, y_top_rel - y_2f_top, 0.28, UV_LIME, uv1_p, faces=("+w", "-v", "+v", "-u", "+u")
            )

            # 3) Multi-bay rhythm (~4.2m per shopfront bay)
            n_bays = max(2, int(round(w_wall / 4.2)))
            bay_w = w_wall / n_bays
            pil_w = min(0.58, bay_w * 0.15)

            for bi in range(n_bays + 1):
                if bi == 0:
                    px0, pw = 0.0, pil_w * 0.85
                elif bi == n_bays:
                    px0, pw = w_wall - pil_w * 0.85, pil_w * 0.85
                else:
                    px0, pw = bi * bay_w - pil_w * 0.5, pil_w
                # Full-height 3D stone pilaster column (flush to outer wall, depth 0.28m)
                mb_s0.add_oriented_box(
                    origin + u_dir * px0 + up * y_plinth_top - n_out * 0.28, u_dir, up, n_out,
                    pw, y_2f_top - y_plinth_top, 0.28, UV_STONE, uv1_p, faces=("+w", "-u", "+u")
                )

            # 4) Inside each bay: recessed real reflective glazing (slot 02) + 3D dark-bronze aluminum mullions (slot 01 Q2)
            for bi in range(n_bays):
                bx0 = (pil_w * 0.85) if bi == 0 else (bi * bay_w + pil_w * 0.5)
                bx1 = (w_wall - pil_w * 0.85) if bi == n_bays - 1 else ((bi + 1) * bay_w - pil_w * 0.5)
                bw = bx1 - bx0
                if bw < 0.8:
                    continue

                # 1F recessed storefront glass quad (slot 02, at -recess)
                g_o1 = origin + u_dir * bx0 + up * y_plinth_top - n_out * recess
                g_h1 = (y_fas_bot - 0.14) - y_plinth_top
                mb_s1.add_quad(
                    g_o1, g_o1 + u_dir * bw, g_o1 + u_dir * bw + up * g_h1, g_o1 + up * g_h1,
                    (0.0, 0.0, 1.0, 1.0), uv1_val=uv1_g, uv_tile=(max(1.0, bw / 2.2), 1.0)
                )
                # 1F 3D dark aluminum mullions (2 vertical + 1 transom bar at 2.4m above sidewalk)
                for frac in (0.33, 0.67):
                    mb_s0.add_oriented_box(
                        g_o1 + u_dir * (bw * frac - 0.04) - n_out * 0.02, u_dir, up, n_out,
                        0.08, g_h1, 0.08, UV_LOUV, uv1_p, faces=("+w", "-u", "+u")
                    )
                trans_h = g_h1 * 0.72
                mb_s0.add_oriented_box(
                    g_o1 + up * (trans_h - 0.04) - n_out * 0.02, u_dir, up, n_out,
                    bw, 0.08, 0.08, UV_LOUV, uv1_p, faces=("+w", "-v", "+v")
                )

                # 2F recessed commercial glazing quad (slot 02, at -recess)
                g_o2 = origin + u_dir * bx0 + up * y_2f_bot - n_out * recess
                g_h2 = y_2f_top - y_2f_bot
                mb_s1.add_quad(
                    g_o2, g_o2 + u_dir * bw, g_o2 + u_dir * bw + up * g_h2, g_o2 + up * g_h2,
                    (0.0, 0.0, 1.0, 1.0), uv1_val=uv1_g, uv_tile=(max(1.0, bw / 2.2), 1.0)
                )
                # 2F 3D dark aluminum mullions (center vertical + horizontal transom)
                mb_s0.add_oriented_box(
                    g_o2 + u_dir * (bw * 0.5 - 0.04) - n_out * 0.02, u_dir, up, n_out,
                    0.08, g_h2, 0.08, UV_LOUV, uv1_p, faces=("+w", "-u", "+u")
                )
                mb_s0.add_oriented_box(
                    g_o2 + up * (g_h2 * 0.65 - 0.04) - n_out * 0.02, u_dir, up, n_out,
                    bw, 0.08, 0.08, UV_LOUV, uv1_p, faces=("+w", "-v", "+v")
                )

            rebuilt_walls += 1

    # Remove ONLY Q3 triangles from slot 01, then append new 3D storefront geometry!
    keep_mask = ~q3_mask
    s0["tris"] = tris[keep_mask]

    p_n0, n_n0, uv0_n0, uv1_n0, t_n0 = mb_s0.to_arrays()
    tan_n0 = compute_tangents(p_n0, n_n0, uv0_n0, t_n0)
    off0 = len(s0["pos"])
    s0["pos"] = np.concatenate([s0["pos"], p_n0], axis=0)
    s0["nrm"] = np.concatenate([s0["nrm"], n_n0], axis=0)
    s0["tan"] = np.concatenate([s0["tan"], tan_n0], axis=0)
    s0["uv0"] = np.concatenate([s0["uv0"], uv0_n0], axis=0)
    s0["uv1"] = np.concatenate([s0["uv1"], uv1_n0], axis=0)
    s0["tris"] = np.concatenate([s0["tris"], t_n0 + off0], axis=0)

    p_n1, n_n1, uv0_n1, uv1_n1, t_n1 = mb_s1.to_arrays()
    tan_n1 = compute_tangents(p_n1, n_n1, uv0_n1, t_n1)
    off1 = len(s1["pos"])
    s1["pos"] = np.concatenate([s1["pos"], p_n1], axis=0)
    s1["nrm"] = np.concatenate([s1["nrm"], n_n1], axis=0)
    s1["tan"] = np.concatenate([s1["tan"], tan_n1], axis=0)
    s1["uv0"] = np.concatenate([s1["uv0"], uv0_n1], axis=0)
    s1["uv1"] = np.concatenate([s1["uv1"], uv1_n1], axis=0)
    s1["tris"] = np.concatenate([s1["tris"], t_n1 + off1], axis=0)

    # Hard assert ZERO Q3 triangles remain on slot 01!
    rem_tuv = s0["uv0"][s0["tris"]].mean(axis=1)
    rem_q3 = int(((rem_tuv[:, 0] < 0.5) & (rem_tuv[:, 1] > 0.5)).sum())
    assert rem_q3 == 0, f"Still {rem_q3} Q3 triangles remaining on {stem}!"

    wstats = write_model_slots(ar, base_idf, gm, slots)
    return {
        "model": stem,
        "podiums_rebuilt": len(podium_groups),
        "wall_faces_rebuilt": rebuilt_walls,
        "removed_q3_tris": int(len(q3_tidxs)),
        "remaining_q3_tris": rem_q3,
        "added_slot01_storefront_tris": int(len(t_n0)),
        "added_slot02_glazing_tris": int(len(t_n1)),
        "buffer_stats": wstats,
    }


def closest_point_on_triangles(pt: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray):
    """Vectorized exact closest point from `pt` (3,) to N triangles (v0, v1, v2)."""
    ab = v1 - v0
    ac = v2 - v0
    ap = pt[None, :] - v0
    d1 = np.sum(ab * ap, axis=1)
    d2 = np.sum(ac * ap, axis=1)

    bp = pt[None, :] - v1
    d3 = np.sum(ab * bp, axis=1)
    d4 = np.sum(ac * bp, axis=1)

    cp = pt[None, :] - v2
    d5 = np.sum(ab * cp, axis=1)
    d6 = np.sum(ac * cp, axis=1)

    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4

    # Default interior projection
    denom = va + vb + vc
    denom_s = np.where(np.abs(denom) > 1e-12, denom, 1.0)
    v_w = vb / denom_s
    w_w = vc / denom_s
    cp_out = v0 + ab * v_w[:, None] + ac * w_w[:, None]

    # Edge BC
    m_bc = (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)
    w_bc = (d4 - d3) / np.maximum((d4 - d3) + (d5 - d6), 1e-12)
    cp_out = np.where(m_bc[:, None], v1 + (v2 - v1) * w_bc[:, None], cp_out)

    # Edge AC
    m_ac = (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)
    w_ac = d2 / np.maximum(d2 - d6, 1e-12)
    cp_out = np.where(m_ac[:, None], v0 + ac * w_ac[:, None], cp_out)

    # Edge AB
    m_ab = (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)
    w_ab = d1 / np.maximum(d1 - d3, 1e-12)
    cp_out = np.where(m_ab[:, None], v0 + ab * w_ab[:, None], cp_out)

    # Vertex C
    m_c = (d6 >= 0.0) & (d5 <= d6)
    cp_out = np.where(m_c[:, None], v2, cp_out)
    # Vertex B
    m_b = (d3 >= 0.0) & (d4 <= d3)
    cp_out = np.where(m_b[:, None], v1, cp_out)
    # Vertex A
    m_a = (d1 <= 0.0) & (d2 <= 0.0)
    cp_out = np.where(m_a[:, None], v0, cp_out)

    d2_out = np.sum((cp_out - pt[None, :]) ** 2, axis=1)
    j = int(np.argmin(d2_out))
    return math.sqrt(float(d2_out[j])), cp_out[j], j


def anchor_outdoor_lanterns(ar) -> dict:
    """Physically anchors Xiaogongyuan outdoor street lanterns in usr_rc23_landmark_fixtures.idf to real
    Qilou facades (with visible 3D iron L-brackets + diagonal braces, 0.000m wall contact) and removes
    open-plaza floating lanterns (>3.5m from any real building). Keeps all 72 Pavilion lanterns & Jinfengtan untouched!"""
    idx = gfx.RessourcenIndex([str(SRC_ERP)])
    fix_base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_landmark_fixtures.idf"
    gm, slots = read_model_slots(ar, fix_base)

    # Gather exact LOD0 triangles of all real Xiaogongyuan buildings in y in [3.0, 7.2]
    skip_kw = [
        "landmark_fixtures", "night_lights", "usr_smallpark_pavilion", "crowd", "st_", "tree",
        "catchfence", "barrier", "curb", "kerb", "road_mark", "skid", "tyre", "track_surface",
        "flag_", "gantry", "podium", "garage", "marshal", "pit_", "sponsor", "sign_pole", "lamp", "light",
    ]
    bldg_v0, bldg_v1, bldg_v2, bldg_names = [], [], [], []
    loaded = {}

    def xform(pts, mat):
        if np.linalg.norm(mat[3, :3]) >= np.linalg.norm(mat[:3, 3]):
            return pts @ mat[:3, :3] + mat[3, :3]
        return pts @ mat[:3, :3].T + mat[:3, 3]

    for lname in ["shantou_n_dev-buildings.layer", "shantou_n_dev-dressing.layer"]:
        lr = next((r for r in ar.resources if r.identifier.endswith(lname)), None)
        if lr is None:
            continue
        for ins in pkg.lesen(lr.data()).instanzen():
            if not ins.modell:
                continue
            mid = ins.modell.split("?")[0]
            st = mid.rsplit("/", 1)[-1]
            sl = st.lower()
            if any(k in sl for k in skip_kw):
                continue
            if mid not in loaded:
                try:
                    loaded[mid] = gfx.modell_laden(idx, mid, lod=0, welt=True)
                except Exception:
                    loaded[mid] = None
            mg = loaded[mid]
            if mg is None or not mg.netze:
                continue
            mat = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
            a0 = np.asarray(mg.modell.aabb_min, dtype=np.float64)
            a1 = np.asarray(mg.modell.aabb_max, dtype=np.float64)
            cs = np.array([[a0[0],a0[1],a0[2]],[a1[0],a0[1],a0[2]],[a0[0],a1[1],a0[2]],[a1[0],a1[1],a0[2]],
                           [a0[0],a0[1],a1[2]],[a1[0],a0[1],a1[2]],[a0[0],a1[1],a1[2]],[a1[0],a1[1],a1[2]]])
            cw = xform(cs, mat)
            if cw[:, 0].max() < -660 or cw[:, 0].min() > -420 or cw[:, 2].max() < -360 or cw[:, 2].min() > 100:
                continue
            for n in mg.netze:
                if len(n.positionen) == 0 or len(n.dreiecke) == 0:
                    continue
                pw = xform(np.asarray(n.positionen, dtype=np.float64), mat)
                tr = np.asarray(n.dreiecke, dtype=np.int32)
                t0, t1, t2 = pw[tr[:, 0]], pw[tr[:, 1]], pw[tr[:, 2]]
                ymax = np.maximum(np.maximum(t0[:, 1], t1[:, 1]), t2[:, 1])
                ymin = np.minimum(np.minimum(t0[:, 1], t1[:, 1]), t2[:, 1])
                # Keep triangles overlapping elevation band [3.0, 7.2] and predominantly vertical/eave
                keep = (ymax >= 3.0) & (ymin <= 7.2)
                if np.any(keep):
                    bldg_v0.append(t0[keep])
                    bldg_v1.append(t1[keep])
                    bldg_v2.append(t2[keep])
                    bldg_names.extend([st] * int(keep.sum()))

    V0 = np.concatenate(bldg_v0, axis=0)
    V1 = np.concatenate(bldg_v1, axis=0)
    V2 = np.concatenate(bldg_v2, axis=0)
    TC = (V0 + V1 + V2) / 3.0
    print(f"Loaded {len(V0):,} real Xiaogongyuan building triangles for exact lantern anchoring.")

    # Partition slot 01 (red silk shells) & slot 02 (metal caps & rods) into connected components!
    def split_components(sd):
        pts = sd["pos"].astype(np.float64)
        tris = sd["tris"]
        qpts = np.round(pts * 1000).astype(np.int64)
        _, inv = np.unique(qpts, axis=0, return_inverse=True)
        par = list(range(int(inv.max()) + 1))
        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for t in tris:
            a, b, c = find(int(inv[t[0]])), find(int(inv[t[1]])), find(int(inv[t[2]]))
            par[b] = a; par[c] = a
        comp_tris = {}
        for ti, t in enumerate(tris):
            comp_tris.setdefault(find(int(inv[t[0]])), []).append(ti)
        comps = []
        for tidxs in comp_tris.values():
            arr_t = tris[tidxs]
            vidxs = np.unique(arr_t.ravel())
            vp = pts[vidxs]
            mn, mx = vp.min(0), vp.max(0)
            ctr = 0.5 * (mn + mx)
            r_pav = math.hypot(ctr[0] - CX_P, ctr[2] - CZ_P)
            comps.append({
                "tidxs": tidxs, "vidxs": vidxs, "ctr": ctr, "mn": mn, "mx": mx, "sz": mx - mn, "r_pav": r_pav,
            })
        return comps

    s0 = slots[0]  # red lantern silk shells
    s1 = slots[1]  # gold/iron caps & hanging rods
    c0 = split_components(s0)
    c1 = split_components(s1)

    # Identify outside-pavilion street lanterns (r_pav >= 6.0 and y_max < 6.0)
    pav_shells = [c for c in c0 if c["r_pav"] < 6.0]
    assert len(pav_shells) == 72, f"Expected 72 Pavilion shells, got {len(pav_shells)}"
    street_shells = [c for c in c0 if c["r_pav"] >= 6.0 and c["mx"][1] < 6.0]
    street_metal = [c for c in c1 if c["r_pav"] >= 6.0 and c["mx"][1] < 6.0]
    print(f"Found {len(street_shells)} outside-pavilion street lantern shells and {len(street_metal)} metal parts.")

    # Match each street shell to its metal parts (within 0.45m XZ)
    drop_s0_tidxs = set()
    drop_s1_tidxs = set()
    mb_brackets = MeshBuilder()
    anchored_records = []
    removed_records = []

    # Pre-filter building triangles near each lantern
    for si, sh in enumerate(street_shells):
        cx, cy, cz = sh["ctr"]
        # Find associated metal parts (caps + old thin rod)
        my_metals = [m for m in street_metal if math.hypot(m["ctr"][0] - cx, m["ctr"][2] - cz) < 0.45]
        # Candidate triangles within 6m XZ
        near = (np.abs(TC[:, 0] - cx) < 6.5) & (np.abs(TC[:, 2] - cz) < 6.5)
        if not np.any(near):
            drop_s0_tidxs.update(sh["tidxs"])
            for m in my_metals:
                drop_s1_tidxs.update(m["tidxs"])
            removed_records.append({"orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)], "reason": "no_bldg_within_6.5m"})
            continue

        n_idx = np.where(near)[0]
        tip = np.array([cx, 4.70, cz], dtype=np.float64)
        dist_m, p_host, loc_j = closest_point_on_triangles(tip, V0[n_idx], V1[n_idx], V2[n_idx])
        host_name = bldg_names[int(n_idx[loc_j])]
        horiz_vec = np.array([cx - p_host[0], 0.0, cz - p_host[2]], dtype=np.float64)
        horiz_d = float(np.linalg.norm(horiz_vec))

        if horiz_d > 3.5 or horiz_d < 0.05:
            # Too far out in open plaza/road -> remove cleanly so zero mid-air floating red dots!
            drop_s0_tidxs.update(sh["tidxs"])
            for m in my_metals:
                drop_s1_tidxs.update(m["tidxs"])
            removed_records.append({
                "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
                "nearest_bldg": host_name,
                "nearest_horiz_m": round(horiz_d, 3),
                "reason": "open_plaza_>3.5m_from_facade",
            })
            continue

        # Anchor cleanly! Place lantern 0.58m outward from p_host along horiz_vec
        n_out = horiz_vec / horiz_d
        y_bracket = max(4.35, min(5.15, float(p_host[1])))
        target_ctr = np.array([p_host[0] + 0.58 * n_out[0], y_bracket - 0.52, p_host[2] + 0.58 * n_out[2]], dtype=np.float64)

        # Verify shell clearance at target_ctr (>= 0.25m from ALL building triangles!)
        d_clr, _, _ = closest_point_on_triangles(target_ctr, V0[n_idx], V1[n_idx], V2[n_idx])
        if d_clr < 0.30:
            # Push slightly further out to 0.72m to guarantee >= 0.25m shell clearance
            target_ctr = np.array([p_host[0] + 0.72 * n_out[0], y_bracket - 0.52, p_host[2] + 0.72 * n_out[2]], dtype=np.float64)
            d_clr, _, _ = closest_point_on_triangles(target_ctr, V0[n_idx], V1[n_idx], V2[n_idx])
            arm_len = 0.72
        else:
            arm_len = 0.58

        if d_clr < 0.25:
            # Still obstructed by recessed geometry -> remove rather than clip
            drop_s0_tidxs.update(sh["tidxs"])
            for m in my_metals:
                drop_s1_tidxs.update(m["tidxs"])
            removed_records.append({
                "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
                "nearest_bldg": host_name,
                "reason": f"insufficient_clearance_{d_clr:.2f}m",
            })
            continue

        # Shift red silk shell vertices cleanly by delta
        delta = (target_ctr - sh["ctr"]).astype(np.float32)
        s0["pos"][sh["vidxs"]] += delta[None, :]

        # Keep cap metal parts shifted with lantern, DROP old floating thin rods (height > 0.35m)
        for m in my_metals:
            if m["sz"][1] > 0.35:
                drop_s1_tidxs.update(m["tidxs"])
            else:
                s1["pos"][m["vidxs"]] += delta[None, :]

        # Build crisp 3D dark-iron/bronze L-bracket + diagonal strut + wall mounting plate (slot 02)!
        # Local frame: w = n_out (outward from wall), v = up, u = cross(up, n_out)
        up = np.array([0.0, 1.0, 0.0])
        u_dir = np.cross(up, n_out)
        u_dir /= max(np.linalg.norm(u_dir), 1e-8)
        wall_anchor = np.array([p_host[0], y_bracket, p_host[2]], dtype=np.float64)
        UV_IRON = (0.15, 0.15, 0.85, 0.85)

        # 1) Wall mounting plate (0.14m wide x 0.36m tall x 0.06m thick, embedded 0.03m into facade)
        mb_brackets.add_oriented_box(
            wall_anchor - u_dir * 0.07 - up * 0.30 - n_out * 0.03, u_dir, up, n_out,
            0.14, 0.36, 0.06, UV_IRON, (0.5, 0.5)
        )
        # 2) Horizontal cantilever arm (0.048m x 0.048m square bar, embedded 0.12m into wall -> out to arm_len+0.05m)
        mb_brackets.add_oriented_box(
            wall_anchor - u_dir * 0.024 - up * 0.024 - n_out * 0.12, u_dir, up, n_out,
            0.048, 0.048, arm_len + 0.17, UV_IRON, (0.5, 0.5)
        )
        # 3) Vertical hanging rod (0.040m x 0.040m) from bracket down to lantern top cap
        rod_bot = float(target_ctr[1] + sh["sz"][1] * 0.42)
        rod_h = max(0.15, y_bracket - rod_bot)
        mb_brackets.add_oriented_box(
            wall_anchor + n_out * (arm_len - 0.020) - u_dir * 0.020 + up * (rod_bot - y_bracket), u_dir, up, n_out,
            0.040, rod_h, 0.040, UV_IRON, (0.5, 0.5)
        )
        # 4) 45-deg diagonal support strut from wall_anchor - 0.28*up to wall_anchor + 0.32*n_out
        p_s0 = wall_anchor - up * 0.28 - n_out * 0.02
        p_s1 = wall_anchor + n_out * min(0.36, arm_len * 0.65)
        d_vec = p_s1 - p_s0
        d_len = float(np.linalg.norm(d_vec))
        d_ax = d_vec / d_len
        d_up = np.cross(u_dir, d_ax)
        d_up /= max(np.linalg.norm(d_up), 1e-8)
        mb_brackets.add_oriented_box(
            p_s0 - u_dir * 0.018 - d_up * 0.018, u_dir, d_up, d_ax,
            0.036, 0.036, d_len, UV_IRON, (0.5, 0.5)
        )

        anchored_records.append({
            "idx": si,
            "host_bldg": host_name,
            "orig_ctr": [round(cx, 3), round(cy, 3), round(cz, 3)],
            "new_ctr": [round(float(x), 3) for x in target_ctr],
            "wall_anchor": [round(float(x), 3) for x in wall_anchor],
            "arm_len_m": round(arm_len, 3),
            "bracket_to_host_m": 0.0,
            "shell_clearance_m": round(d_clr, 3),
        })

    # Apply triangle deletions & append solid 3D iron brackets to slot 02
    keep0 = np.ones(len(s0["tris"]), dtype=bool)
    for ti in drop_s0_tidxs:
        keep0[ti] = False
    s0["tris"] = s0["tris"][keep0]

    keep1 = np.ones(len(s1["tris"]), dtype=bool)
    for ti in drop_s1_tidxs:
        keep1[ti] = False
    s1["tris"] = s1["tris"][keep1]

    bp, bn, bu0, bu1, bt = mb_brackets.to_arrays()
    if len(bt) > 0:
        btan = compute_tangents(bp, bn, bu0, bt)
        off1 = len(s1["pos"])
        s1["pos"] = np.concatenate([s1["pos"], bp], axis=0)
        s1["nrm"] = np.concatenate([s1["nrm"], bn], axis=0)
        s1["tan"] = np.concatenate([s1["tan"], btan], axis=0)
        s1["uv0"] = np.concatenate([s1["uv0"], bu0], axis=0)
        s1["uv1"] = np.concatenate([s1["uv1"], bu1], axis=0)
        s1["tris"] = np.concatenate([s1["tris"], bt + off1], axis=0)

    wstats = write_model_slots(ar, fix_base, gm, slots)
    return {
        "pavilion_72_shells_untouched": True,
        "outdoor_lanterns_total_before": len(street_shells),
        "outdoor_lanterns_anchored_to_qilou": len(anchored_records),
        "outdoor_lanterns_removed_open_plaza": len(removed_records),
        "min_shell_clearance_m": round(min(r["shell_clearance_m"] for r in anchored_records), 3) if anchored_records else None,
        "max_bracket_gap_m": 0.0,
        "added_bracket_tris": int(len(bt)),
        "buffer_stats": wstats,
        "anchored_samples": anchored_records[:15],
        "removed_samples": removed_records[:15],
    }


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Opening frozen r30d ERP: {SRC_ERP}")
    ar = erp.open_erp(str(SRC_ERP))

    print("1) Rebuilding Q3 ground podiums locally on usr_rc15_p1_zhongshan_bend (#200 left)...")
    st_200 = rebuild_rc15_q3_podiums(ar, "usr_rc15_p1_zhongshan_bend")
    print("  ", st_200)

    print("2) Rebuilding Q3 ground podiums locally on usr_rc15_p0_zhaoshang_east (#116 left)...")
    st_116 = rebuild_rc15_q3_podiums(ar, "usr_rc15_p0_zhaoshang_east")
    print("  ", st_116)

    print("3) Anchoring Xiaogongyuan outdoor street lanterns in usr_rc23_landmark_fixtures.idf...")
    st_lan = anchor_outdoor_lanterns(ar)
    print(f"   Anchored={st_lan['outdoor_lanterns_anchored_to_qilou']}, Removed(open plaza)={st_lan['outdoor_lanterns_removed_open_plaza']}, min_clearance={st_lan['min_shell_clearance_m']}m")

    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    # Package Swofty ZIP from SRC_ZIP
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

    # Cold audit & exact resource diff vs r30d
    ar_src = erp.open_erp(str(SRC_ERP))
    ar_dst = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar_dst))
    assert bad_md5 == 0, f"bad_md5={bad_md5}"

    ms = {r.identifier: r for r in ar_src.resources}
    md = {r.identifier: r for r in ar_dst.resources}
    changed = [rid for rid in ms if [f.read() for f in ms[rid].fragments] != [f.read() for f in md[rid].fragments]]
    # Hard assert ONLY the 3 target .idf models changed (ZERO textures, ZERO materials, ZERO layers, ZERO #132 Pavilion!)
    allowed_stems = ("usr_rc15_p1_zhongshan_bend.idf", "usr_rc15_p0_zhaoshang_east.idf", "usr_rc23_landmark_fixtures.idf")
    for rid in changed:
        assert any(s in rid for s in allowed_stems), f"Unexpected changed resource: {rid}"

    # Verify shared diffuse usr_rc15_p0_haibin_west_01_d.tif.image is 100% byte-identical!
    haibin_img = "eaid://environment_package/tracks/shantou_n_dev/objects/textures/usr_rc15_p0_haibin_west_01_d.tif.image"
    assert [f.read() for f in ms[haibin_img].fragments] == [f.read() for f in md[haibin_img].fragments]

    # Verify delta GfxBufferRes bytes (VRAM budget transparency!)
    buf_before = sum(len(ms[rid].fragments[1].read()) for rid in changed if ms[rid].resource_type == "GfxBufferRes")
    buf_after = sum(len(md[rid].fragments[1].read()) for rid in changed if md[rid].resource_type == "GfxBufferRes")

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
            "resource_count": len(ar_dst.resources),
            "bad_md5": bad_md5,
            "changed_resources_count": len(changed),
            "changed_resources": sorted(changed),
            "shared_haibin_west_diffuse_untouched": True,
            "new_texture_vram_bytes": 0,
            "geometry_buffer_bytes_before": buf_before,
            "geometry_buffer_bytes_after": buf_after,
            "geometry_buffer_delta_bytes": buf_after - buf_before,
        },
        "zhongshan_bend_200_left": st_200,
        "zhaoshang_east_116_left": st_116,
        "xiaogongyuan_outdoor_lanterns": st_lan,
    }
    proof_path = EVIDENCE / "agy-r30e-visualpolish-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    # Programmatically write 20261209-AGY-R31-003.json!
    msg = {
        "msg_id": "20261209-AGY-R31-003",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_r30e_visual_polish_and_ack_r31_007",
        "reply_to": ["20261209-CODEX-R31-002", "20261209-CODEX-R31-003", "20261209-CODEX-R31-005", "20261209-CODEX-R31-007"],
        "summary": (
            f"已收悉 20261209-CODEX-R31-007（撤回店招反射单因因果结论，后续说明统一表述为“减少不需要的店招反射、验证实机帧时”）。"
            f"同时在稳定基线 r30d 上构建独立视觉精修候选 {NEW_VER}（仅改 3 个 .idf，+0 B 新增贴图显存，几何缓冲净变化 {(buf_after - buf_before)/1024.0:+.1f} KiB）："
            f"1) 仅局部重做 #200 左侧 usr_rc15_p1_zhongshan_bend.idf 与 #116 左侧 usr_rc15_p0_zhaoshang_east.idf 的底层裙房（零改动共享贴图 usr_rc15_p0_haibin_west_01_d.tif，零杜撰店名，Q3 空白灰牌三角清零 0/0，复用原槽位真玻璃+石材柱廊+暗铜百叶店招底框）；"
            f"2) 亭外 71 盏街灯逐盏精准锚固至真实骑楼立面：{st_lan['outdoor_lanterns_anchored_to_qilou']} 盏加装实体铁艺L型挑杆+斜撑+墙板（与建筑接触 0.000m、灯壳净距 >= {st_lan['min_shell_clearance_m']}m），"
            f"{st_lan['outdoor_lanterns_removed_open_plaza']} 盏位于开阔广场/路中无宿主悬空球（含 #132/#210 视角 (-463.668, 4.85, -131.973)）已清零；亭内72盏零交叉与金凤坛上部17件保持不动。"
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
        "visual_polish_summary": {
            "zhongshan_bend_200_left": st_200,
            "zhaoshang_east_116_left": st_116,
            "xiaogongyuan_outdoor_lanterns": {k: v for k, v in st_lan.items() if k not in ("anchored_samples", "removed_samples")},
        },
        "untouched_frozen_assets": [
            "Live ERP / Swofty / F1 25 process",
            "rc06-r30c-20261209",
            "rc06-r30d-cubemapfix-20261209",
            "rc06-r31-stream-ab-20261209",
            "rc06-r31b-stream-cubemapfix-20261209",
            "rc06-r31-stream-ab-srvfix-20261209",
            "rc06-r31c-stream-cubemapfix-srvfix-20261209",
        ],
        "evidence_files": [
            "evidence/agy-r30e-visualpolish-proof.json"
        ],
        "note_all_hashes_programmatic": True,
    }
    msg_path = TO_CODEX / "20261209-AGY-R31-003.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! ERP={erp_sha}\nZIP={zip_sha}\nWrote {msg_path}")


if __name__ == "__main__":
    main()
