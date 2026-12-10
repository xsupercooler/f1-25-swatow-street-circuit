"""Quick read-only check of (1) exact refs to por_building_* orphans in r33a and
(2) exact sample materials on frozen r33b for Codex R33-003/R33-004 daytime-off diagnostic!
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [
    str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(F125 / "n-test/python-deps"),
]
from ego import erp, grafik as g, pkg

R33B_ERP = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates/rc06-r33b-pavilion-art-20261209/shantou_n_dev.erp"
ar = erp.open_erp(str(R33B_ERP))

print("=== 1) References to por_building_grandstand_a & por_building_tower_a ===")
for pat in (b"por_building_grandstand_a", b"por_building_tower_a"):
    hits = []
    for r in ar.resources:
        for f in r.fragments:
            if pat in f.read():
                hits.append((r.resource_type, r.identifier.rsplit("/", 1)[-1]))
                break
    print(pat.decode(), "->", hits[:15], f"(total {len(hits)})")

# Check all active layer model bases vs all GfxModelRes in ERP
active_bases = set()
for r in ar.resources:
    if r.identifier.endswith(".layer"):
        try:
            for ins in pkg.lesen(r.data()).instanzen():
                if ins.modell:
                    active_bases.add(ins.modell.split("?")[0])
        except Exception:
            pass

# Check what non-active models exist by prefix
by_id = {r.identifier: r for r in ar.resources}
dead_models = []
for r in ar.resources:
    if r.resource_type == "GfxModelRes":
        base = r.identifier.split("?")[0]
        if base not in active_bases:
            name = base.rsplit("/", 1)[-1]
            # sum buffer sizes of this model
            sz = 0
            try:
                mod = g.GfxModell.aus_bytes(r.data())
                seen_b = set()
                for mk in mod.mesh_kennungen:
                    m = g.GfxMesh.aus_bytes(by_id[mk].data())
                    for bk in list(m.vb_kennungen) + list(m.ib_kennungen):
                        if bk not in seen_b and bk in by_id:
                            seen_b.add(bk)
                            sz += sum(len(f.read()) for f in by_id[bk].fragments)
            except Exception:
                pass
            dead_models.append((sz, name, base))

dead_models.sort(reverse=True)
print(f"\n=== 2) Models NOT in any .layer: {len(dead_models)} ({sum(x[0] for x in dead_models)/1048576:.2f} MiB buffers) ===")
for sz, name, base in dead_models[:30]:
    # Check if base or stem appears in any non-model/mesh/buffer/matbind resource!
    stem = name.split(".")[0].encode("ascii")
    refs = []
    for r in ar.resources:
        if r.identifier.split("?")[0] == base:
            continue
        if r.resource_type in ("GfxBufferRes", "GfxSurfaceRes", "GfxSRVResource", "TRN~", "PYRB"):
            continue
        for f in r.fragments:
            if stem in f.read():
                refs.append(r.resource_type + ":" + r.identifier.rsplit("/", 1)[-1])
                break
    print(f"  {sz/1048576:6.3f} MiB  {name:42s}  ext_refs={refs[:4]}")

print("\n=== 3) Sample materials on r33b for R33-003/R33-004 Daytime-Off Diagnostic ===")
# Inspect signboards (me_selfIlluminationLevel > 0) and pavilion/lantern/qilou materials
sign_mats = []
for r in ar.resources:
    if r.resource_type != "GfxMaterialRes":
        continue
    name = r.identifier.rsplit("/", 1)[-1]
    nl = name.lower()
    if any(k in nl for k in ("sign", "030", "200", "zhongshan_bend", "landmark_fixtures_01", "smallpark_pavilion_06", "smallpark_pavilion_05", "b210", "210_")):
        mo = g.Material.aus_bytes(r.data())
        sh = mo.shader.rsplit("/", 1)[-1]
        sc = {k: v for k, v in dict(mo.werte()).items() if any(w in k.lower() for w in ("illum", "emiss", "light", "night", "glow", "self", "tint", "cube"))}
        tx = {k: v.rsplit("/", 1)[-1] for k, v in dict(mo.texturen()).items()}
        if sc or "pavilion" in nl or "landmark_fixtures_01" in nl or "sign" in nl:
            sign_mats.append((name, sh, sc, tx))
for name, sh, sc, tx in sign_mats[:35]:
    print(f"  {name:48s} | {sh:34s} | sc={sc} | tx={list(tx.items())[:3]}")
