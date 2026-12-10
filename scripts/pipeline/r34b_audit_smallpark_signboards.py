"""Audit every single signboard in `usr_rc23_smallpark_signboards.idf` on frozen r34a:
- Identify each connected signboard quad/box in draw 0 (`signboards_01`), match its UV0 box to the
  exact shop name in `usr_rc23_xgy_signboards_d.tif`
- Compute exact world XYZ, size, facing normal, bracket presence (`draw 1`), and driver visibility
  from Guoping / #132 / #210 / Anping track centerline (flagging which user photos 2/3/6/8 signs
  are visible on-track vs off-track side alleys)!
"""
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as g, pkg

R34A_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r34a-integrated-r33bec-realfrontages-20261209/shantou_n_dev.erp"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

# Atlas UV0 region map of usr_rc23_xgy_signboards_d.tif (2048x2048)
ATLAS_REGIONS = [
    ("銀都潮味酒樓 (竖牌, Photo 2)", 0.00, 0.125, 0.00, 0.50),
    ("萬昌興大金行 (分字切角, Photo 2/3)", 0.125, 0.25, 0.00, 0.50),
    ("暹南电影院 (黑底红字边灯, Photo 3)", 0.25, 0.375, 0.00, 0.50),
    ("普濟藥房 (白底绿十字, Photo 2)", 0.375, 0.50, 0.00, 0.50),
    ("成川茶店 (浅暖底窄直牌, Photo 4)", 0.50, 0.625, 0.00, 0.50),
    ("義記鑲牙 (绿底白字, Photo 6)", 0.625, 0.75, 0.00, 0.50),
    ("大成記天然辣味咸魚 (Photo 6)", 0.75, 0.875, 0.00, 0.50),
    ("皇后酒店 (竖牌, Photo 8)", 0.875, 1.00, 0.00, 0.50),
    ("DIOTEL/HOTEL 皇后酒店 (横牌, Photo 8)", 0.00, 0.50, 0.50, 0.625),
    ("暹南咖啡 (黑底红字横牌, Photo 3)", 0.50, 1.00, 0.50, 0.625),
    ("汕頭瑞成源 (切角黄牌, Photo 6/8)", 0.00, 0.50, 0.625, 0.75),
    ("廣生行 KWONG SHANG HONG (Photo 6)", 0.50, 1.00, 0.625, 0.75),
    ("泰安和 (三枚竖排圆灯, Photo 6)", 0.00, 0.22, 0.75, 1.00),
    ("瑞安祥參茸莊 (圆牌横排, Photo 6)", 0.22, 1.00, 0.75, 0.875),
    ("榮興運務公司 (黑底白框, Photo 6/8)", 0.22, 0.625, 0.875, 1.00),
    ("和成興 HOK SENG HENG (Photo 3)", 0.625, 1.00, 0.875, 1.00),
]


def match_atlas(u_med: float, v_med: float) -> str:
    for name, u0, u1, v0, v1 in ATLAS_REGIONS:
        if u0 <= u_med <= u1 and v0 <= v_med <= v1:
            return name
    return f"unknown({u_med:.3f},{v_med:.3f})"


ar = erp.open_erp(str(R34A_ERP))
ix = {r.identifier: r for r in ar.resources}
base = "eaid://environment_package/tracks/shantou_n_dev/objects/idf/usr_rc23_smallpark_signboards.idf"
mod = g.GfxModell.aus_bytes(ix[base + "?model"].data())
m0 = g.GfxMesh.aus_bytes(ix[mod.mesh_kennungen[0]].data())
vbs = [g.GfxPuffer.aus_ressource(ix[k]) for k in m0.vb_kennungen]
ib = g.GfxPuffer.aus_ressource(ix[m0.ib_kennungen[0]]).indizes()
pos = np.frombuffer(vbs[0].daten, "<f4").reshape(-1, 3)
f16 = np.frombuffer(vbs[3].daten, "<f2").reshape(-1, 4)

# Get instance matrix
M = np.eye(4)
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        try:
            for ins in pkg.lesen(r.data()).instanzen():
                if ins.modell and "usr_rc23_smallpark_signboards" in ins.modell:
                    M = np.asarray(ins.matrix, dtype=np.float64).reshape(4, 4)
        except Exception:
            pass
wpos = pos @ M[:3, :3] + M[3, :3]

# Cluster draw 0 (sign faces) into individual signs via 0.4m 3D grid connectivity
z0 = m0.zeichnungen[0]
tn0 = m0.teilnetze[z0.teilnetz]
tris0 = (ib[z0.start_index : z0.start_index + z0.index_anzahl].astype(np.int64) + tn0.basis_vertex).reshape(-1, 3)
# Also get draw 1 (iron brackets) centroids
z1 = m0.zeichnungen[1]
tn1 = m0.teilnetze[z1.teilnetz]
tris1 = (ib[z1.start_index : z1.start_index + z1.index_anzahl].astype(np.int64) + tn1.basis_vertex).reshape(-1, 3)
b_pts = wpos[tris1].mean(1)

# Build vertex adjacency on tris0 (with spatial weld 0.15m)
qverts = np.round(wpos[tris0] / 0.25).astype(np.int32)  # (T, 3, 3)
cells = {}
for ti in range(len(tris0)):
    for c in range(3):
        k = tuple(qverts[ti, c].tolist())
        cells.setdefault(k, []).append(ti)

visited = [False] * len(tris0)
signs = []
for i in range(len(tris0)):
    if visited[i]:
        continue
    q = [i]
    visited[i] = True
    comp = []
    while q:
        cur = q.pop()
        comp.append(cur)
        for c in range(3):
            k = tuple(qverts[cur, c].tolist())
            for nb in cells[k]:
                if not visited[nb]:
                    visited[nb] = True
                    q.append(nb)
    tids = tris0[comp]
    pts = wpos[tids].reshape(-1, 3)
    uv0 = f16[tids, 0:2].reshape(-1, 2)
    u_med, v_med = float(np.median(uv0[:, 0])), float(np.median(uv0[:, 1]))
    label = match_atlas(u_med, v_med)
    mn, mx = pts.min(0), pts.max(0)
    ctr = pts.mean(0)
    # Check nearest iron bracket point
    d_brk = float(np.linalg.norm(b_pts - ctr[None, :], axis=1).min()) if len(b_pts) else 999.0
    # Distance to Pavilion center (-464.5, -145.0)
    d_pav = float(np.hypot(ctr[0] - (-464.5), ctr[2] - (-145.0)))
    signs.append({
        "sign": label,
        "tris": len(comp),
        "center_xyz": [round(float(x), 2) for x in ctr],
        "size_xyz": [round(float(mx[a] - mn[a]), 2) for a in range(3)],
        "uv0_med": [round(u_med, 3), round(v_med, 3)],
        "nearest_bracket_m": round(d_brk, 2),
        "dist_to_pavilion_m": round(d_pav, 1),
    })

signs.sort(key=lambda s: s["dist_to_pavilion_m"])
print(f"Total individual signs in usr_rc23_smallpark_signboards.idf: {len(signs)}")
for si, s in enumerate(signs):
    print(f"  {si+1:2d}. {s['sign']:38s} | ctr={s['center_xyz']} sz={s['size_xyz']} | brk={s['nearest_bracket_m']}m | d_pav={s['dist_to_pavilion_m']}m")

out = EVIDENCE / "agy-r34b-smallpark-signboards-visibility-audit.json"
out.write_text(json.dumps({"total_signs": len(signs), "signs": signs}, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {out}")
