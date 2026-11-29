"""Build the deploy package: dist/nordest/, the site root exactly as it is served at https://nordest.virtualux.it/
(index.html at the top), and dist/nordest.zip, the same folder zipped with index.html at the root of the archive.

The package is web/ without the developer pages (web/dev/) and without files that only matter to a Git-based Vercel
deployment (web/.vercelignore). Nothing is added: robots.txt and sitemap.xml live in web/ so that a Vercel project
whose Root Directory is `web` serves the same files as an upload of this folder.

There is no source zip: the help panel links the public repository instead. The zip is deterministic (sorted entries,
fixed timestamps and permissions), so rebuilding from unchanged files gives a byte-identical archive.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from .core.paths import ROOT, WEB

NAME = "nordest"
DIST = ROOT / "dist"

SKIP_NAMES = {"__pycache__", ".DS_Store"}
SKIP_SUFFIXES = {".pyc", ".part"}
# Developer pages (art gallery, trailer maker) stay out of the public site (SPEC section 10).
SITE_SKIP_DIRS = {"dev"}
# Files of web/ that are instructions to the host, not part of the site.
SITE_SKIP_FILES = {".vercelignore"}
# What the site cannot work without.
REQUIRED = ("index.html", "data/world.json", "data/cities.json", "data/nation.json")

ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def site_files(web: Path) -> list[Path]:
    """The files of web/ that make up the public site, sorted by their path relative to web/."""
    out = []
    for f in web.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(web)
        if rel.parts[0] in SITE_SKIP_DIRS or rel.as_posix() in SITE_SKIP_FILES:
            continue
        if SKIP_NAMES & set(rel.parts) or f.suffix in SKIP_SUFFIXES:
            continue
        out.append(f)
    return sorted(out, key=lambda f: f.relative_to(web).as_posix())


def _zip(path: Path, files: list[Path], base: Path) -> int:
    """Write `files` (relative to `base`, no folder prefix) into `path`, deterministically. Returns the zip's size."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(files, key=lambda f: f.relative_to(base).as_posix()):
            info = zipfile.ZipInfo(f.relative_to(base).as_posix(), ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes(), compresslevel=9)
    tmp.replace(path)
    return path.stat().st_size


def build_package(web: Path = WEB, dist: Path = DIST) -> dict:
    """Copy the site into dist/<NAME>/ and zip it into dist/<NAME>.zip. Returns a summary."""
    missing = [p for p in REQUIRED if not (web / p).exists()]
    if missing:
        raise SystemExit(f"web/ is incomplete ({', '.join(missing)} missing): run `uv run python -m pipeline all` first")
    site = dist / NAME
    if site.exists():
        shutil.rmtree(site)
    site.mkdir(parents=True)

    files = site_files(web)
    for f in files:
        dst = site / f.relative_to(web)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst)

    bundle = dist / f"{NAME}.zip"
    zip_size = _zip(bundle, [site / f.relative_to(web) for f in files], site)
    return {
        "site": site,
        "zip": bundle,
        "files": len(files),
        "bytes": sum(f.stat().st_size for f in files),
        "data_bytes": sum(f.stat().st_size for f in files if f.relative_to(web).parts[0] == "data"),
        "zip_bytes": zip_size,
    }


def cmd_package() -> None:
    s = build_package()
    mb = lambda b: f"{b / 1e6:.1f} MB"
    print(f"{s['site'].relative_to(ROOT)}/  {s['files']} files, {mb(s['bytes'])} (data/ {mb(s['data_bytes'])})"
          f"  ← the site root of https://nordest.virtualux.it/")
    print(f"{s['zip'].relative_to(ROOT)}  {mb(s['zip_bytes'])}  (the same folder zipped, index.html at the top)")
