"""A minimal GeoTIFF reader, standard library only.

It reads exactly what the two raster sources of this project publish (cloud-optimised GeoTIFFs): classic TIFF
(not BigTIFF), tiled, DEFLATE-compressed, one band of 8-bit integers (predictor 1 or 2) or 32-bit floats
(predictor 3), geographic coordinates, with internal overviews as further image directories. Anything else
raises ValueError, so a change of format at the publisher is noticed rather than misread.
"""

from __future__ import annotations

import struct
import sys
import zlib
from array import array
from dataclasses import dataclass
from itertools import accumulate
from pathlib import Path

_TYPES = {1: "B", 2: "c", 3: "H", 4: "I", 5: "II", 6: "b", 7: "B", 8: "h", 9: "i", 10: "ii", 11: "f", 12: "d"}
_WIDTH, _HEIGHT, _BITS, _COMPRESSION, _TILE_W, _TILE_H, _OFFSETS, _COUNTS = 256, 257, 258, 259, 322, 323, 324, 325
_PREDICTOR, _SAMPLE_FORMAT, _PIXEL_SCALE, _TIEPOINT, _GEO_KEYS = 317, 339, 33550, 33922, 34735
_DEFLATE = (8, 32946)


@dataclass(frozen=True)
class Level:
    """One image directory: the full-resolution image (level 0) or an overview."""

    width: int
    height: int
    tile_w: int
    tile_h: int
    bits: int
    is_float: bool
    predictor: int
    offsets: tuple
    counts: tuple

    @property
    def tiles_across(self) -> int:
        return -(-self.width // self.tile_w)

    @property
    def tiles_down(self) -> int:
        return -(-self.height // self.tile_h)


class Tiff:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._f = open(self.path, "rb")
        try:
            self._open()
        except Exception:
            self._f.close()
            raise

    def _open(self) -> None:
        head = self._f.read(8)
        self._bo = {b"II": "<", b"MM": ">"}.get(head[:2])
        if self._bo is None or struct.unpack(self._bo + "H", head[2:4])[0] != 42:
            raise ValueError(f"{self.path.name}: not a classic TIFF")
        self.levels: list[Level] = []
        offset = struct.unpack(self._bo + "I", head[4:8])[0]
        first = None
        while offset:
            tags, offset = self._directory(offset)
            first = first or tags
            if tags[_COMPRESSION][0] not in _DEFLATE or _TILE_W not in tags:
                raise ValueError(f"{self.path.name}: expected a tiled, DEFLATE-compressed image")
            self.levels.append(Level(
                tags[_WIDTH][0], tags[_HEIGHT][0], tags[_TILE_W][0], tags[_TILE_H][0], tags[_BITS][0],
                tags.get(_SAMPLE_FORMAT, (1,))[0] == 3, tags.get(_PREDICTOR, (1,))[0], tags[_OFFSETS], tags[_COUNTS],
            ))
        # Georeferencing of level 0: degrees per pixel and the position of raster point (0, 0).
        sx, sy = first[_PIXEL_SCALE][:2]
        i, j, _, x, y = first[_TIEPOINT][:5]
        keys = first.get(_GEO_KEYS, ())
        raster_type = next((keys[k + 3] for k in range(4, len(keys), 4) if keys[k] == 1025), 1)
        half = 0.0 if raster_type == 2 else 0.5  # 2 = PixelIsPoint: the tie point is a pixel centre
        self.dx, self.dy = sx, sy
        self.lon0 = x + (half - i) * sx  # centre of column 0
        self.lat0 = y - (half - j) * sy  # centre of row 0 (rows go south)

    def close(self) -> None:
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _directory(self, offset: int) -> tuple[dict, int]:
        f, bo = self._f, self._bo
        f.seek(offset)
        (n,) = struct.unpack(bo + "H", f.read(2))
        raw = f.read(n * 12 + 4)
        tags = {}
        for k in range(n):
            tag, kind, count = struct.unpack(bo + "HHI", raw[k * 12 : k * 12 + 8])
            fmt = _TYPES.get(kind)
            if fmt is None:
                continue
            size = struct.calcsize("=" + fmt) * count
            if size <= 4:
                data = raw[k * 12 + 8 : k * 12 + 8 + size]
            else:
                (where,) = struct.unpack(bo + "I", raw[k * 12 + 8 : k * 12 + 12])
                f.seek(where)
                data = f.read(size)
            tags[tag] = data if kind == 2 else struct.unpack(bo + fmt * count, data)
        return tags, struct.unpack(bo + "I", raw[n * 12 : n * 12 + 4])[0]

    def scale(self, level: int) -> float:
        """Level-0 pixels per pixel of `level` (2, 4, 8... for overviews)."""
        return self.levels[0].width / self.levels[level].width

    def lon(self, col: float, level: int = 0) -> float:
        """Longitude of the centre of column `col`."""
        k = self.scale(level)
        return self.lon0 + ((col + 0.5) * k - 0.5) * self.dx

    def lat(self, row: float, level: int = 0) -> float:
        """Latitude of the centre of row `row`."""
        k = self.scale(level)
        return self.lat0 - ((row + 0.5) * k - 0.5) * self.dy

    def _raw(self, lv: Level, tx: int, ty: int) -> bytes:
        k = ty * lv.tiles_across + tx
        self._f.seek(lv.offsets[k])
        data = zlib.decompress(self._f.read(lv.counts[k]))
        if len(data) != lv.tile_w * lv.tile_h * lv.bits // 8:
            raise ValueError(f"{self.path.name}: tile {tx},{ty} has {len(data)} bytes")
        return data

    def byte_rows(self, level: int, tx: int, ty: int) -> list[bytes]:
        """An 8-bit tile as rows of bytes, clipped to the image (edge tiles are padded on disk)."""
        lv = self.levels[level]
        if lv.bits != 8 or lv.is_float or lv.predictor not in (1, 2):
            raise ValueError(f"{self.path.name}: not an 8-bit image")
        data = self._raw(lv, tx, ty)
        w = min(lv.tile_w, lv.width - tx * lv.tile_w)
        rows = []
        for r in range(min(lv.tile_h, lv.height - ty * lv.tile_h)):
            row = data[r * lv.tile_w : (r + 1) * lv.tile_w]
            if lv.predictor == 2:  # horizontal differencing
                row = bytes(map((255).__and__, accumulate(row)))
            rows.append(row[:w])
        return rows

    def float_rows(self, level: int = 0) -> list[array]:
        """A float32 image as rows of array('f'). The floating-point predictor stores each row as byte deltas of
        its four byte planes, most significant first."""
        lv = self.levels[level]
        if lv.bits != 32 or not lv.is_float or lv.predictor != 3:
            raise ValueError(f"{self.path.name}: not a float32 image with the floating-point predictor")
        rows: list[array] = [array("f") for _ in range(lv.height)]
        for ty in range(lv.tiles_down):
            for tx in range(lv.tiles_across):
                data = self._raw(lv, tx, ty)
                tw, n = lv.tile_w, lv.tile_w * 4
                w = min(tw, lv.width - tx * tw)
                for r in range(min(lv.tile_h, lv.height - ty * lv.tile_h)):
                    planes = bytes(map((255).__and__, accumulate(data[r * n : (r + 1) * n])))
                    out = bytearray(n)
                    for k in range(4):
                        out[3 - k :: 4] = planes[k * tw : (k + 1) * tw]  # little-endian floats
                    a = array("f")
                    a.frombytes(bytes(out[: w * 4]))
                    if sys.byteorder == "big":
                        a.byteswap()
                    rows[ty * lv.tile_h + r].extend(a)
        return rows
