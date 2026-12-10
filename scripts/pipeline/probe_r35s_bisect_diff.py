import sys, hashlib
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode = True
F125 = Path(r"D:\Codex\RacingGame\F125_Shantou")
sys.path[:0] = [str(F125 / "toolchain/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"), str(F125 / "n-test/python-deps")]
from ego import erp, pkg

C = F125 / "assets/main2-production-20261201/playtest-rc06-20261207/candidates"
A = C / sys.argv[1] / "shantou_n_dev.erp"
B = C / sys.argv[2] / "shantou_n_dev.erp"

def load(p):
    ar = erp.ErpFile.open(p)
    d = {}
    for r in ar.resources:
        d[r.identifier] = (r.resource_type, hashlib.sha1(r.data()).hexdigest(), len(r.data()))
    return ar, d

ara, da = load(A)
arb, db = load(B)
added = [k for k in db if k not in da]
removed = [k for k in da if k not in db]
changed = [k for k in db if k in da and db[k][1] != da[k][1]]
print(f"added={len(added)} removed={len(removed)} changed={len(changed)}")
print("added by type:", Counter(db[k][0] for k in added))
print("removed by type:", Counter(da[k][0] for k in removed))
print("changed by type:", Counter(db[k][0] for k in changed))
for k in sorted(changed):
    if db[k][0] not in ("GfxSurfaceRes", "GfxBufferRes", "GfxMeshRes"):
        print("  CHG", db[k][0], da[k][2], "->", db[k][2], k)
for k in sorted(added):
    if db[k][0] not in ("GfxSurfaceRes", "GfxBufferRes", "GfxMeshRes", "GfxSRVResource"):
        print("  ADD", db[k][0], db[k][2], k)
for k in sorted(removed):
    print("  DEL", da[k][0], da[k][2], k)

# Layer instance diffs
def insts(ar, uri):
    r = ar.find(uri)
    if r is None: return {}
    pk = pkg.lesen(r.data())
    out = {}
    for ref in pk.feld(pk.wurzel.ziel, "instances").wert.ziel.werte:
        b = ref.ziel
        out[str(pk.wert(pk.feld(b, "name").wert))] = str(pk.wert(pk.feld(b, "template").wert))
    return out

for k in sorted(changed):
    if k.endswith(".layer"):
        ia, ib = insts(ara, k), insts(arb, k)
        add_i = [n for n in ib if n not in ia]
        del_i = [n for n in ia if n not in ib]
        print(f"\n LAYER {k.split('/')[-1]}: {len(ia)} -> {len(ib)}; +{len(add_i)} -{len(del_i)}")
        print("   + templates:", Counter(ib[n] for n in add_i))
        print("   - templates:", Counter(ia[n] for n in del_i))
        for n in add_i[:6]: print("     +", n, ib[n])
        for n in del_i[:6]: print("     -", n, ia[n])
ara.close(); arb.close()
