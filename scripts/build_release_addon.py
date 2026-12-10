"""Reproducible Swofty Release Addon Packager for Swatow Street Circuit (track.shantou_n_dev).

Usage:
  python scripts/build_release_addon.py --version 1.0.0 --author "Swatow Circuit Project"
"""
from __future__ import annotations
import argparse, hashlib, json, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [
    str(ROOT / "tools/Mapeditor-0.6.0/Mapeditor/werkzeugkasten"),
    str(ROOT / "tools/python-deps"),
]
from ego import erp, grafik as gfx


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def repack_release(base_zip: Path, erp_path: Path, out_zip: Path, version: str, author: str, description: str | None = None) -> dict:
    ar = erp.ErpFile.open(erp_path)
    try:
        ref_mips = set()
        for r in ar.resources:
            if r.resource_type == "GfxSurfaceRes":
                try:
                    t = gfx.Textur.aus_ressource(r)
                    if t.extern_pfad:
                        ref_mips.add(t.extern_pfad.replace("\\", "/").split("/")[-1])
                except Exception:
                    pass
    finally:
        ar.close()

    if out_zip.exists():
        out_zip.unlink()

    kept_mips = 0
    pruned_mips = 0
    with zipfile.ZipFile(base_zip, "r") as zin, zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            fn = info.filename
            if fn.endswith(".mipmaps"):
                if fn.split("/")[-1] not in ref_mips:
                    pruned_mips += 1
                    continue
                zout.writestr(info, zin.read(fn))
                kept_mips += 1
            elif fn == "swofty.json":
                sw = json.loads(zin.read(fn).decode("utf-8"))
                sw["version"] = version
                sw["author"] = author
                if description:
                    sw["description"] = description
                sw["operations"]["files"] = [
                    e for e in sw.get("operations", {}).get("files", [])
                    if not (e.get("source", "").endswith(".mipmaps") and e["source"].split("/")[-1] not in ref_mips)
                ]
                zout.writestr(fn, json.dumps(sw, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif fn == "track/manifest.json":
                mf = json.loads(zin.read(fn).decode("utf-8"))
                mf["version"] = version
                mf["author_name"] = author
                zout.writestr(fn, json.dumps(mf, indent=2, ensure_ascii=False).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            elif fn.endswith("shantou_n_dev.erp"):
                zout.write(erp_path, arcname=fn, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(info, zin.read(fn))

    return {
        "version": version,
        "author": author,
        "erp_sha256": sha256_file(erp_path),
        "zip_path": str(out_zip),
        "zip_sha256": sha256_file(out_zip),
        "zip_bytes": out_zip.stat().st_size,
        "kept_mipmaps": kept_mips,
        "pruned_orphan_mipmaps": pruned_mips,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-zip", type=Path, default=ROOT / "release/swatow-street-circuit-v1.0.0.zip")
    ap.add_argument("--erp", type=Path, default=ROOT / "release/shantou_n_dev.erp")
    ap.add_argument("--version", required=True)
    ap.add_argument("--author", default="Swatow Circuit Project")
    ap.add_argument("--out-zip", type=Path, default=None)
    args = ap.parse_args()
    out_zip = args.out_zip or (ROOT / f"release/swatow-street-circuit-v{args.version}.zip")
    if out_zip.resolve() == args.base_zip.resolve():
        raise SystemExit("--out-zip must differ from --base-zip!")
    rep = repack_release(args.base_zip, args.erp, out_zip, args.version, args.author)
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
