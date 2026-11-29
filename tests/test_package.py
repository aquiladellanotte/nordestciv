"""`pipeline package`: dist/nordest/ is the site root (index.html at the top, no web/dev/, no source zip, nothing
left from the original's site) and dist/nordest.zip is the same folder, deterministic."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from pipeline import package as P
from pipeline.core.paths import WEB


def fake_web(base: Path) -> Path:
    web = base / "web"
    files = {
        "index.html": "<!doctype html>",
        "data/world.json": "{}",
        "data/cities.json": "[]",
        "data/nation.json": "{}",
        "js/main.js": "",
        "robots.txt": "User-agent: *",
        "dev/art.html": "dev only",
        "dev/trailer/stage.js": "dev only",
        ".vercelignore": "/dev",
        "js/__pycache__/x.pyc": "",
        "css/.DS_Store": "",
    }
    for rel, text in files.items():
        p = web / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return web


class PackageTest(unittest.TestCase):
    def test_name(self):
        self.assertEqual(P.NAME, "nordest")

    def test_layout_and_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = fake_web(Path(tmp))
            s = P.build_package(web, Path(tmp) / "dist")
            site = Path(tmp) / "dist" / "nordest"
            self.assertEqual(s["site"], site)
            got = sorted(p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file())
            self.assertEqual(got, ["data/cities.json", "data/nation.json", "data/world.json", "index.html", "js/main.js",
                                   "robots.txt"])
            with zipfile.ZipFile(s["zip"]) as z:
                self.assertEqual(sorted(z.namelist()), got)  # index.html at the root of the zip, no folder prefix
            self.assertFalse(list(Path(tmp).rglob("*-source.zip")))

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = fake_web(Path(tmp))
            a = P.build_package(web, Path(tmp) / "d1")["zip"].read_bytes()
            (web / "index.html").touch()  # a newer mtime must not change the archive
            b = P.build_package(web, Path(tmp) / "d2")["zip"].read_bytes()
            self.assertEqual(a, b)
            with zipfile.ZipFile(Path(tmp) / "d1" / "nordest.zip") as z:
                names = z.namelist()
                self.assertEqual(names, sorted(names))
                self.assertEqual({i.date_time for i in z.infolist()}, {P.ZIP_TIME})

    def test_incomplete_web_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = fake_web(Path(tmp))
            (web / "data" / "world.json").unlink()
            with self.assertRaises(SystemExit):
                P.build_package(web, Path(tmp) / "dist")

    def test_real_site(self):
        """The real web/: what the package would hold (no copy is written)."""
        rels = [f.relative_to(WEB).as_posix() for f in P.site_files(WEB)]
        self.assertIn("index.html", rels)
        self.assertIn("robots.txt", rels)
        self.assertIn("sitemap.xml", rels)
        self.assertFalse([r for r in rels if r.startswith("dev/")])
        self.assertNotIn(".vercelignore", rels)
        self.assertFalse([r for r in rels if r.endswith(".zip") or "usaciv" in r.lower()])
        # SPEC section 10: web/data stays under about 10 MB
        data = sum(f.stat().st_size for f in P.site_files(WEB) if f.relative_to(WEB).parts[0] == "data")
        self.assertLess(data, 10_000_000)

    def test_vercelignore_keeps_dev_out(self):
        lines = [l.strip() for l in (WEB / ".vercelignore").read_text().splitlines() if l.strip() and not l.startswith("#")]
        self.assertIn("/dev", lines)


if __name__ == "__main__":
    unittest.main()
