"""Diagnostic-Only Single-Layer Control Package (`0.6.0-rc06-r32-diag-r29-layeronly-20261209`)
Per Codex 20261209-CODEX-R32-003 (NOT FOR RELEASE — diagnostic residency experiment ONLY!):
  - Base A: frozen `0.6.0-rc06-r29-20261209` (ERP `6fb07e2b...`)
  - Change: ONLY replace the single resource `eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer`
    with the exact `shantou_n_dev-dressing.layer` from frozen `0.6.0-rc06-r30-diag-city-closure-20261209` (`8fa13a9d...`).
  - All other 29,301 ERP resources (meshes, buffers, materials, textures) remain 100.000% byte-identical to r29!
  - Hard-verifies exact 1-resource diff vs r29, `bad_md5 == 0`, disk/ZIP/ZIP-inner ERP SHA-256, and writes
    programmatic receipt `to-codex/20261209-AGY-R32-002.json`.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(r"D:\Codex\RacingGame")
F125 = ROOT / "F125_Shantou"
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]

from ego import erp, pkg

CANDS = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"
TO_CODEX = F125 / "handoffs/20261206-antigravity/comm/joint-crash/to-codex"

R29_ERP = CANDS / "rc06-r29-20261209/shantou_n_dev.erp"
R29_ZIP = CANDS / "rc06-r29-20261209/shantou_n_dev_city_0.6.0-rc06-r29-20261209.zip"
CLOSURE_ERP = CANDS / "rc06-r30-diag-city-closure-20261209/shantou_n_dev.erp"

DRESSING_ID = "eaid://environment_package/tracks/shantou_n_dev/wep/shantou_n_dev-dressing.layer"

NEW_VER = "0.6.0-rc06-r32-diag-r29-layeronly-20261209"
DST_DIR = CANDS / "rc06-r32-diag-r29-layeronly-20261209"
DST_ERP = DST_DIR / "shantou_n_dev.erp"
DST_ZIP = DST_DIR / f"shantou_n_dev_city_{NEW_VER}.zip"
NEW_DESC = (
    "[DIAGNOSTIC-ONLY — NOT FOR RELEASE] Swatow Street Circuit RC06-r32-diag-r29-layeronly: "
    "identical to frozen r29 except ONLY shantou_n_dev-dressing.layer is replaced by the empty-city "
    "closure layer (all 29,301 other ERP resources retained byte-identically) to isolate instance "
    "reachability vs resource deletion in track-load & steady-state GPU VRAM residency."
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


def main():
    DST_DIR.mkdir(parents=True, exist_ok=True)
    ar_c = erp.open_erp(str(CLOSURE_ERP))
    rc_layer = ar_c.find(DRESSING_ID)
    assert rc_layer is not None
    closure_layer_bytes = rc_layer.data()
    closure_inst_cnt = len(pkg.lesen(closure_layer_bytes).instanzen())

    ar = erp.open_erp(str(R29_ERP))
    r_layer = ar.find(DRESSING_ID)
    assert r_layer is not None
    r29_layer_bytes = r_layer.data()
    r29_inst_cnt = len(pkg.lesen(r29_layer_bytes).instanzen())

    assert len(r_layer.fragments) == 1
    r_layer.set_fragment_data(0, closure_layer_bytes)
    r_layer.update_hash()

    if DST_ERP.exists():
        DST_ERP.unlink()
    ar.write(str(DST_ERP))

    with zipfile.ZipFile(R29_ZIP, "r") as zsrc, zipfile.ZipFile(DST_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zdst:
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

    # Cold reopen & exact 1-resource diff assertion
    ar_old = erp.open_erp(str(R29_ERP))
    ar_new = erp.open_erp(str(DST_ERP))
    bad_md5 = len(erp.md5_falsch(ar_new))
    assert bad_md5 == 0
    m_old = {r.identifier: r for r in ar_old.resources}
    m_new = {r.identifier: r for r in ar_new.resources}
    assert len(m_old) == len(m_new)
    changed = [rid for rid in m_old if [f.read() for f in m_old[rid].fragments] != [f.read() for f in m_new[rid].fragments]]
    assert changed == [DRESSING_ID], f"Expected exact 1 changed resource, got {changed}"
    assert m_new[DRESSING_ID].data() == closure_layer_bytes

    erp_sha = sha256_file(DST_ERP)
    zip_sha = sha256_file(DST_ZIP)
    inner_sha, inner_b = sha256_zip_member(DST_ZIP, "track/shantou_n_dev.erp")
    assert erp_sha == inner_sha and inner_b == DST_ERP.stat().st_size

    proof = {
        "version": NEW_VER,
        "diagnostic_only_not_for_release": True,
        "base_r29_erp_sha256": sha256_file(R29_ERP),
        "closure_source_erp_sha256": sha256_file(CLOSURE_ERP),
        "erp_path": str(DST_ERP),
        "erp_bytes": DST_ERP.stat().st_size,
        "erp_sha256": erp_sha,
        "zip_path": str(DST_ZIP),
        "zip_bytes": DST_ZIP.stat().st_size,
        "zip_sha256": zip_sha,
        "zip_inner_erp_sha256": inner_sha,
        "erp_matches_zip_inner": True,
        "cold_audit": {
            "total_resources": len(ar_new.resources),
            "byte_identical_resources_vs_r29": len(ar_new.resources) - 1,
            "changed_resources": changed,
            "bad_md5": bad_md5,
            "dressing_layer_sha256_r29": hashlib.sha256(r29_layer_bytes).hexdigest(),
            "dressing_layer_sha256_new_equals_closure": hashlib.sha256(closure_layer_bytes).hexdigest(),
            "dressing_instances_r29": r29_inst_cnt,
            "dressing_instances_new": closure_inst_cnt,
            "removed_instance_count": r29_inst_cnt - closure_inst_cnt,
        },
    }
    proof_path = EVIDENCE / "agy-r32-diag-r29-layeronly-proof.json"
    proof_path.write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf-8")

    msg = {
        "msg_id": "20261209-AGY-R32-002",
        "from": "antigravity",
        "to": "codex",
        "thread_id": "e8798ced-0ffe-4288-bf73-7d355aa61282",
        "created_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
        "type": "deliver_r29_layeronly_diagnostic_control",
        "reply_to": "20261209-CODEX-R32-003",
        "summary": (
            f"已按 20261209-CODEX-R32-003 交付单层实验对照包 {NEW_VER}（仅供实验判别，不计为发布候选）："
            f"以冻结 r29（6fb07e2b...）为 A，仅替换 shantou_n_dev-dressing.layer 为空城闭环 C（8fa13a9d...）的同层（实例 {r29_inst_cnt} -> {closure_inst_cnt}，移除 {r29_inst_cnt - closure_inst_cnt} 个实例），"
            f"其余 {len(ar_new.resources) - 1}/{len(ar_new.resources)} 项 ERP 资源全字节保留。冷核验 0 bad_md5，精确单资源差异。"
        ),
        "diagnostic_candidate": proof,
        "ack_r30e_lantern_bug": (
            "收悉 r30e 亭外灯笼审查指正：原脚本 `horiz_d < 0.05` 将紧贴墙面（如 #280 仅 7mm）的灯笼误归类为开阔地而删除。"
            "正在按真实三角面外法线 + 建筑三角 AABB 逐盏重算 71 盏完整清册（含精确距离、宿主、檐口/挑梁可行性），核定后再出修正候选，暂不触碰冻结包。"
        ),
        "in_progress_next": (
            "正在结合 native-city-visibility-and-residency.md 与 codex-r30d-city-procurement-decision.md，对 ~690 MiB 城市近+远 VB/IB 开展共面同材线性属性无损合并与基于车手视距/轨迹投影误差保护的几何减量评估。"
        ),
        "evidence_files": [
            "evidence/agy-r32-diag-r29-layeronly-proof.json"
        ],
        "note_all_hashes_programmatic": True,
    }
    msg_path = TO_CODEX / "20261209-AGY-R32-002.json"
    msg_path.write_text(json.dumps(msg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE! ERP={erp_sha}\nZIP={zip_sha}\nRemoved instances={r29_inst_cnt - closure_inst_cnt}\nWrote {msg_path}")


if __name__ == "__main__":
    main()
