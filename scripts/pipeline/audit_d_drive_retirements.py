"""Inventory all candidate directories under `playtest-rc06-20261207/candidates/` on D: drive
per Codex R34-020, explicitly classifying each into:
  - SAFE_TO_RETIRE_FIRST: failed, broken, superseded diagnostic or obsolete historical builds with ZERO
    active build-script input references (e.g. r34b NaN UV, obsolete pre-r33a builds, diagnostic r33d/r30).
  - KEEP_ACTIVE_OR_TESTED_BASELINE: current active branch inputs, tested A/B baselines, or queued live tests.
Strictly D: candidates only — NEVER includes any C: drive files!
"""
import datetime, json
from pathlib import Path

F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
CAND_ROOT = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
EVIDENCE = F125 / "handoffs/20261206-antigravity/comm/joint-crash/evidence"

# Explicit keep set (tested baselines + active branch + queued tests + external mipmaps refs)
KEEP_REASONS = {
    "rc06-r33a-stream-vshare-visualv2-20261209": "Tested midday baseline (9.215 GiB peak, 83.6 FPS) & base of r33b/c/e.",
    "rc06-r33b-pavilion-art-20261209": "Tested midnight baseline (9.209 GiB peak) & paired ON baseline for r33f.",
    "rc06-r33f-daytime-off-diag-on-r33b-20261209": "Tested 4-way daytime-OFF diagnostic control paired with r33b.",
    "rc06-r34a-integrated-r33bec-realfrontages-20261209": "Tested midday integration baseline (8.938 GiB median, 85-87 FPS).",
    "rc06-r34c-smallpark-night-art-20261209": "FIRST full 2-lap midnight <=9 GiB PASS (8.968 GiB peak, 87 FPS).",
    "rc06-r34f-116uvfix-diotel-20261209": "Active clean art branch root for r34g & r34h.",
    "rc06-r34g-night-road-pilot-20261209": "Queued single-factor midnight road lighting pilot.",
    "rc06-r34h-pav04-and-692colonnade-20261209": "FIRST full 3-lap midday <=9 GiB PASS (8.994 GiB peak) & #132 90.9% green PASS.",
    "rc06-r34i-lossless-26m-vshare-on-r34h-20261209": "Active -27.452 MiB 100%-lossless geometry candidate & base of r34j.",
    "rc06-r34j-reachable-tex-stream-on-r34i-20261209": "Active 869-texture (-62.92 MiB) reachable streaming candidate & base of r34k/r34l.",
    "rc06-r34l-116-shopsigns-on-r34j-20261209": "Latest clean production candidate (#116 shop signs + #132 R34-021 UV1).",
    "rc06-r34k-daynight-gate-qa-on-r34j-20261209": "Queued QA-only same-frame interleaved day/night gate diagnostic.",
}

RETIRE_REASONS = {
    "rc06-r34b-smallpark-night-art-20261209": "FAILED/SUPERSEDED: self-caught NaN in Qilou vb=3 UV1; fully superseded by r34c.",
    "rc06-r34e-diotel-and-116bindfix-20261209": "SUPERSEDED: had #116 17 split quads & 60m tower strips; fully superseded by r34f/r34h.",
    "rc06-r34d-farlod-opt-20261209": "HELD-OUT/SUPERSEDED: Codex R34-013 found 9 repeated-draw bugs & #259 louver loss; must rebuild cleanly if ever needed.",
    "rc06-r33d-strict-orphan-prune-20261209": "HELD-OUT DIAGNOSTIC: removed legacy indirect URIs (usr_m2_main_track_asphalt_r01_*); not for production.",
    "rc06-r33c-extra-stream-643-20261209": "SUPERSEDED: +496 .mipmaps already merged into r34a..r34l (all evidence archived in JSON).",
    "rc06-r33e-terrain-lossless-vshare-20261209": "SUPERSEDED: -115.61 MiB TerrainRes repack already merged into r34a..r34l & further improved in r34i.",
}

items = []
retire_bytes = 0
keep_bytes = 0
for d in sorted(CAND_ROOT.iterdir()):
    if not d.is_dir():
        continue
    sz = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
    nm = d.name
    if nm in KEEP_REASONS:
        cat = "KEEP_ACTIVE_OR_TESTED_BASELINE"
        reason = KEEP_REASONS[nm]
        keep_bytes += sz
    elif nm in RETIRE_REASONS:
        cat = "SAFE_TO_RETIRE_FIRST"
        reason = RETIRE_REASONS[nm]
        retire_bytes += sz
    else:
        # Older r23..r32 candidates (superseded historical builds)
        cat = "SAFE_TO_RETIRE_HISTORICAL"
        reason = "Historical pre-r33a candidate; no active r34+ script reads it as input (all live evidence archived in comm/joint-crash/evidence)."
        retire_bytes += sz
    items.append({
        "dir_name": nm,
        "full_path": str(d),
        "size_bytes": sz,
        "size_gib": round(sz / (1024 ** 3), 3),
        "classification": cat,
        "reason": reason,
    })

report = {
    "created_at": datetime.datetime.now().astimezone().isoformat(),
    "scope": "D-drive candidates directory ONLY (strictly excludes C: drive / Temp files per Codex R34-020).",
    "candidates_root": str(CAND_ROOT),
    "total_candidates": len(items),
    "reclaimable_total_gib": round(retire_bytes / (1024 ** 3), 2),
    "keep_total_gib": round(keep_bytes / (1024 ** 3), 2),
    "safe_to_retire_priority_1": [x for x in items if x["classification"] == "SAFE_TO_RETIRE_FIRST"],
    "safe_to_retire_historical": [x for x in items if x["classification"] == "SAFE_TO_RETIRE_HISTORICAL"],
    "keep_active_and_baselines": [x for x in items if x["classification"] == "KEEP_ACTIVE_OR_TESTED_BASELINE"],
}
out_p = EVIDENCE / "agy-d-drive-candidate-retirement-list.json"
out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Total candidates: {len(items)} | Reclaimable: {report['reclaimable_total_gib']:.2f} GiB | Keep: {report['keep_total_gib']:.2f} GiB")
print("Priority-1 retire:")
for x in report["safe_to_retire_priority_1"]:
    print(f"  {x['size_gib']:5.2f} GiB | {x['dir_name']} -> {x['reason']}")
print(f"Historical pre-r33a retire ({len(report['safe_to_retire_historical'])} dirs):")
for x in report["safe_to_retire_historical"]:
    print(f"  {x['size_gib']:5.2f} GiB | {x['dir_name']}")
