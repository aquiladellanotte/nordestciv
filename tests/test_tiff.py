"""The standard-library GeoTIFF reader, against small files written here in the same layout as the real tiles."""

import struct
import tempfile
import unittest
import zlib
from array import array
from pathlib import Path

from pipeline.core.tiff import Tiff


def diff_bytes(row: bytes) -> bytes:
    return bytes((row[k] - (row[k - 1] if k else 0)) & 255 for k in range(len(row)))


def float_predictor(values: list[float], tile_w: int) -> bytes:
    """A row of float32 the way TIFF predictor 3 stores it: byte planes, most significant first, then byte deltas."""
    raw = array("f", values + [0.0] * (tile_w - len(values))).tobytes()
    planes = b"".join(raw[3 - k :: 4] for k in range(4))
    return diff_bytes(planes)


def write_tiff(path: Path, levels: list[dict], *, point: bool, origin=(11.0, 47.0), pixel=(0.01, 0.01)) -> None:
    """levels: [{"rows": [[...]], "tile": n, "predictor": 1|2|3}], full resolution first."""
    blobs, dirs = [], []
    offset = 8
    for lv in levels:
        rows, tile, pred = lv["rows"], lv["tile"], lv["predictor"]
        h, w = len(rows), len(rows[0])
        offs, counts = [], []
        for ty in range(-(-h // tile)):
            for tx in range(-(-w // tile)):
                out = b""
                for r in range(tile):
                    src = rows[ty * tile + r][tx * tile : (tx + 1) * tile] if ty * tile + r < h else []
                    if pred == 3:
                        out += float_predictor(list(src), tile)
                    else:
                        line = bytes(src) + b"\0" * (tile - len(src))
                        out += diff_bytes(line) if pred == 2 else line
                data = zlib.compress(out)
                offs.append(offset)
                counts.append(len(data))
                blobs.append(data)
                offset += len(data)
        dirs.append((w, h, tile, pred, offs, counts))
    extra = b""

    def stash(data: bytes) -> int:
        nonlocal extra
        where = offset + len(extra)
        extra += data
        return where

    geo_keys = struct.pack("<8H", 1, 1, 0, 1, 1025, 0, 1, 2 if point else 1)
    scale = stash(struct.pack("<3d", pixel[0], pixel[1], 0.0))
    tie = stash(struct.pack("<6d", 0, 0, 0, origin[0], origin[1], 0))
    keys = stash(geo_keys)
    ifds = []
    for k, (w, h, tile, pred, offs, counts) in enumerate(dirs):
        n = len(offs)
        o = offs[0] if n == 1 else stash(struct.pack(f"<{n}I", *offs))
        c = counts[0] if n == 1 else stash(struct.pack(f"<{n}I", *counts))
        tags = [(256, 3, 1, w), (257, 3, 1, h), (258, 3, 1, 32 if pred == 3 else 8), (259, 3, 1, 8),
                (317, 3, 1, pred), (322, 3, 1, tile), (323, 3, 1, tile), (324, 4, n, o), (325, 4, n, c),
                (339, 3, 1, 3 if pred == 3 else 1)]
        if k == 0:
            tags += [(33550, 12, 3, scale), (33922, 12, 6, tie), (34735, 3, 8, keys)]
        ifds.append(sorted(tags))
    start = offset + len(extra)
    body = b""
    for k, tags in enumerate(ifds):
        size = 2 + 12 * len(tags) + 4
        nxt = start + len(body) + size if k < len(ifds) - 1 else 0
        body += struct.pack("<H", len(tags))
        for tag, kind, count, value in tags:
            body += struct.pack("<HHI", tag, kind, count) + (struct.pack("<H2x", value) if kind == 3 and count == 1 else struct.pack("<I", value))
        body += struct.pack("<I", nxt)
    path.write_bytes(b"II" + struct.pack("<HI", 42, start) + b"".join(blobs) + extra + body)


class TiffTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "t.tif"

    def test_bytes_across_tiles_with_an_overview(self):
        full = [[(r * 7 + c * 3) % 251 for c in range(10)] for r in range(6)]
        half = [[(r + c) % 11 * 10 for c in range(5)] for r in range(3)]
        for pred in (1, 2):
            write_tiff(self.path, [{"rows": full, "tile": 4, "predictor": pred}, {"rows": half, "tile": 4, "predictor": pred}], point=False)
            with Tiff(self.path) as t:
                self.assertEqual([(lv.width, lv.height) for lv in t.levels], [(10, 6), (5, 3)])
                got = [[] for _ in range(6)]
                lv = t.levels[0]
                for ty in range(lv.tiles_down):
                    for tx in range(lv.tiles_across):
                        for r, row in enumerate(t.byte_rows(0, tx, ty)):
                            got[ty * 4 + r][tx * 4 : tx * 4] = list(row)
                self.assertEqual(got, full, f"predictor {pred}")
                self.assertEqual([list(r) for r in t.byte_rows(1, 0, 0)], [r[:4] for r in half])
                self.assertEqual([list(r) for r in t.byte_rows(1, 1, 0)], [r[4:] for r in half], "edge tile is clipped")

    def test_pixel_centres_area_and_point(self):
        rows = [[0] * 8 for _ in range(8)]
        write_tiff(self.path, [{"rows": rows, "tile": 8, "predictor": 1}, {"rows": [r[:4] for r in rows[:4]], "tile": 8, "predictor": 1}], point=False)
        with Tiff(self.path) as t:  # pixel is area: the tie point is the corner of pixel (0, 0)
            self.assertAlmostEqual(t.lon(0), 11.005)
            self.assertAlmostEqual(t.lat(0), 46.995)
            self.assertAlmostEqual(t.lon(3), 11.035)
            self.assertAlmostEqual(t.lon(0, 1), 11.01, msg="an overview pixel spans two full-resolution pixels")
            self.assertAlmostEqual(t.lat(1, 1), 46.97)
        write_tiff(self.path, [{"rows": [[1.0] * 4] * 4, "tile": 4, "predictor": 3}], point=True)
        with Tiff(self.path) as t:  # pixel is point: the tie point is the centre of pixel (0, 0)
            self.assertAlmostEqual(t.lon(0), 11.0)
            self.assertAlmostEqual(t.lat(2), 46.98)

    def test_float_rows_with_the_floating_point_predictor(self):
        rows = [[-10.4, 0.0, 175.5, 3467.9, 1e-3], [3905.0, 2.5, -0.25, 65.0, 1234.5678], [0.0] * 5]
        write_tiff(self.path, [{"rows": rows, "tile": 4, "predictor": 3}], point=True)
        with Tiff(self.path) as t:
            got = t.float_rows()
        self.assertEqual([len(r) for r in got], [5, 5, 5])
        for a, b in zip(got, rows):
            for x, y in zip(a, b):
                self.assertAlmostEqual(x, y, places=3)

    def test_other_layouts_are_refused(self):
        self.path.write_bytes(b"II" + struct.pack("<HI", 43, 8))
        with self.assertRaises(ValueError):
            Tiff(self.path)
        write_tiff(self.path, [{"rows": [[1, 2], [3, 4]], "tile": 2, "predictor": 1}], point=False)
        with Tiff(self.path) as t, self.assertRaises(ValueError):
            t.float_rows()


if __name__ == "__main__":
    unittest.main()
