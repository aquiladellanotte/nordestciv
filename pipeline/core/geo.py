"""Small, dependency-free geometry helpers.

Everything on the map lives in "map km": UTM zone 32N (the projection of the ISTAT boundary files), in km,
shifted so the top-left of the map is (0, 0) and y points *down* (like screen coordinates). Both the hex grid
and the browser use this space. UTM is conformal, not equal-area: over this map the area error stays under 0.2%.
"""

from __future__ import annotations

import json
import math
import struct
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from typing import IO, Iterable, Iterator


class TransverseMercator:
    """Ellipsoidal transverse Mercator (Krueger series to n^3: sub-millimetre inside a UTM zone), output in km.

    Defaults are UTM zone 32N on WGS84 (EPSG:32632; ETRS89 / EPSG:25832 differs by well under a metre):
    central meridian 9 E, scale 0.9996, false easting 500 km.
    """

    def __init__(self, lon0=9.0, k0=0.9996, false_e=500.0, false_n=0.0, a=6378.137, inv_f=298.257223563):
        f = 1 / inv_f
        n = f / (2 - f)
        self.lon0 = math.radians(lon0)
        self.false_e, self.false_n = false_e, false_n
        self.e = math.sqrt(f * (2 - f))
        self.ka = k0 * a / (1 + n) * (1 + n * n / 4 + n**4 / 64)
        self.alpha = (n / 2 - 2 * n * n / 3 + 5 * n**3 / 16, 13 * n * n / 48 - 3 * n**3 / 5, 61 * n**3 / 240)
        self.beta = (n / 2 - 2 * n * n / 3 + 37 * n**3 / 96, n * n / 48 + n**3 / 15, 17 * n**3 / 480)
        self.delta = (2 * n - 2 * n * n / 3 - 2 * n**3, 7 * n * n / 3 - 8 * n**3 / 5, 56 * n**3 / 15)

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        """(lon, lat) in degrees -> (easting, northing) in km."""
        s = math.sin(math.radians(lat))
        t = math.sinh(math.atanh(s) - self.e * math.atanh(self.e * s))
        dl = math.radians(lon) - self.lon0
        xi = math.atan2(t, math.cos(dl))
        eta = math.atanh(math.sin(dl) / math.sqrt(1 + t * t))
        x, y = eta, xi
        for j, a in enumerate(self.alpha, 1):
            x += a * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
            y += a * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
        return self.false_e + self.ka * x, self.false_n + self.ka * y

    def inverse(self, x: float, y: float) -> tuple[float, float]:
        """(easting, northing) in km -> (lon, lat) in degrees."""
        xi, eta = (y - self.false_n) / self.ka, (x - self.false_e) / self.ka
        xi1, eta1 = xi, eta
        for j, b in enumerate(self.beta, 1):
            xi1 -= b * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
            eta1 -= b * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
        chi = math.asin(math.sin(xi1) / math.cosh(eta1))
        lat = chi + sum(d * math.sin(2 * j * chi) for j, d in enumerate(self.delta, 1))
        return math.degrees(self.lon0 + math.atan2(math.sinh(eta1), math.cos(xi1))), math.degrees(lat)


class Laea:
    """Ellipsoidal Lambert azimuthal equal-area, oblique aspect (Snyder, "Map Projections: A Working Manual", 1987,
    pp. 187-190), output in km.

    Defaults are ETRS89-LAEA (EPSG:3035), the grid of the European 1 km population cells: GRS80, centre 52 N 10 E,
    false easting 4321 km, false northing 3210 km.
    """

    def __init__(self, lat0=52.0, lon0=10.0, false_e=4321.0, false_n=3210.0, a=6378.137, inv_f=298.257222101):
        f = 1 / inv_f
        self.a, self.e2 = a, f * (2 - f)
        self.e = math.sqrt(self.e2)
        self.lon0 = math.radians(lon0)
        self.false_e, self.false_n = false_e, false_n
        self.qp = self._q(1.0)
        self.rq = a * math.sqrt(self.qp / 2)
        phi1 = math.radians(lat0)
        beta1 = math.asin(self._q(math.sin(phi1)) / self.qp)
        self.sin_b1, self.cos_b1 = math.sin(beta1), math.cos(beta1)
        m1 = math.cos(phi1) / math.sqrt(1 - self.e2 * math.sin(phi1) ** 2)
        self.d = a * m1 / (self.rq * self.cos_b1)

    def _q(self, s: float) -> float:
        """Snyder's q (eq. 3-12) for sin(latitude) = s."""
        e, e2 = self.e, self.e2
        return (1 - e2) * (s / (1 - e2 * s * s) - math.log((1 - e * s) / (1 + e * s)) / (2 * e))

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        """(lon, lat) in degrees -> (easting, northing) in km."""
        beta = math.asin(max(-1.0, min(1.0, self._q(math.sin(math.radians(lat))) / self.qp)))
        dl = math.radians(lon) - self.lon0
        sb, cb = math.sin(beta), math.cos(beta)
        b = self.rq * math.sqrt(2 / (1 + self.sin_b1 * sb + self.cos_b1 * cb * math.cos(dl)))
        x = b * self.d * cb * math.sin(dl)
        y = b / self.d * (self.cos_b1 * sb - self.sin_b1 * cb * math.cos(dl))
        return self.false_e + x, self.false_n + y

    def inverse(self, x: float, y: float) -> tuple[float, float]:
        """(easting, northing) in km -> (lon, lat) in degrees."""
        x, y = x - self.false_e, y - self.false_n
        rho = math.hypot(x / self.d, self.d * y)
        if rho == 0:
            beta, lon = math.asin(self.sin_b1), self.lon0
        else:
            ce = 2 * math.asin(rho / (2 * self.rq))
            sc, cc = math.sin(ce), math.cos(ce)
            beta = math.asin(cc * self.sin_b1 + self.d * y * sc * self.cos_b1 / rho)
            lon = self.lon0 + math.atan2(x * sc, self.d * rho * self.cos_b1 * cc - self.d**2 * y * self.sin_b1 * sc)
        # Latitude from the authalic latitude: Snyder eq. 3-16, iterated to convergence.
        e, e2 = self.e, self.e2
        q = self.qp * math.sin(beta)
        phi = beta
        for _ in range(20):
            s = math.sin(phi)
            w = 1 - e2 * s * s
            step = w * w / (2 * math.cos(phi)) * (q / (1 - e2) - s / w + math.log((1 - e * s) / (1 + e * s)) / (2 * e))
            phi += step
            if abs(step) < 1e-14:
                break
        return math.degrees(lon), math.degrees(phi)


@dataclass
class MapProjection:
    """lon/lat -> map km (origin top-left, y down). min_x / max_y are UTM km of the mapped area's west / north edge."""

    min_x: float
    max_y: float
    margin: float

    def __post_init__(self):
        self._utm = TransverseMercator()

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        return self.from_utm(*self._utm(lon, lat))

    def from_utm(self, x: float, y: float) -> tuple[float, float]:
        """UTM 32N km (the ISTAT boundary files, already projected) -> map km."""
        return x - self.min_x + self.margin, self.max_y - y + self.margin

    def to_utm(self, x: float, y: float) -> tuple[float, float]:
        return x + self.min_x - self.margin, self.max_y + self.margin - y

    def inverse(self, x: float, y: float) -> tuple[float, float]:
        """map km -> (lon, lat)."""
        return self._utm.inverse(*self.to_utm(x, y))

    def to_dict(self) -> dict:
        return {"min_x": self.min_x, "max_y": self.max_y, "margin": self.margin}


def ring_contains(ring: list[tuple[float, float]], x: float, y: float) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


class Shape:
    """A (multi)polygon as a bag of rings; even-odd rule handles holes."""

    def __init__(self, rings: Iterable[list[tuple[float, float]]]):
        self.rings = [r for r in rings if len(r) >= 3]
        xs = [p[0] for r in self.rings for p in r] or [0]
        ys = [p[1] for r in self.rings for p in r] or [0]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))

    def contains(self, x: float, y: float) -> bool:
        x0, y0, x1, y1 = self.bbox
        if x < x0 or x > x1 or y < y0 or y > y1:
            return False
        inside = False
        for r in self.rings:
            if ring_contains(r, x, y):
                inside = not inside
        return inside


class ShapeIndex:
    """Bucket shapes by coarse grid square so point lookups only test a few shapes."""

    def __init__(self, shapes: list[Shape], cell_km: float = 10.0):
        self.shapes = shapes
        self.cell = cell_km
        self.buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
        for k, s in enumerate(shapes):
            x0, y0, x1, y1 = s.bbox
            for gx in range(int(x0 // cell_km), int(x1 // cell_km) + 1):
                for gy in range(int(y0 // cell_km), int(y1 // cell_km) + 1):
                    self.buckets[(gx, gy)].append(k)

    def locate(self, x: float, y: float) -> int:
        for k in self.buckets.get((int(x // self.cell), int(y // self.cell)), ()):
            if self.shapes[k].contains(x, y):
                return k
        return -1


# --- file formats -----------------------------------------------------------

KML_NS = "{http://www.opengis.net/kml/2.2}"


def read_kml_placemarks(fileobj: IO[bytes]) -> Iterator[tuple[dict, list[list[tuple[float, float]]]]]:
    """Yield (properties, rings) for each Placemark in a Census cartographic KML."""
    for _, el in ET.iterparse(fileobj):
        if el.tag != KML_NS + "Placemark":
            continue
        props = {sd.get("name"): (sd.text or "") for sd in el.iter(KML_NS + "SimpleData")}
        rings = []
        for coords in el.iter(KML_NS + "coordinates"):
            pts = []
            for tok in (coords.text or "").split():
                lon, lat = tok.split(",")[:2]
                pts.append((round(float(lon), 5), round(float(lat), 5)))
            rings.append(pts)
        yield props, rings
        el.clear()


def read_dbf(data: bytes, encoding: str = "utf-8") -> Iterator[dict]:
    """Records of a dBase III table as {field: stripped text} (deleted records are skipped)."""
    n, header_len, record_len = struct.unpack("<IHH", data[4:12])
    fields, p, pos = [], 32, 1  # byte 0 of a record is the deletion flag
    while data[p] != 0x0D:
        name, size = data[p : p + 11].split(b"\0")[0].decode("ascii"), data[p + 16]
        fields.append((name, pos, pos + size))
        pos += size
        p += 32
    for k in range(n):
        rec = data[header_len + k * record_len : header_len + (k + 1) * record_len]
        if rec[:1] == b"*":
            continue
        yield {name: rec[a:b].decode(encoding).strip() for name, a, b in fields}


def read_shp_polygons(data: bytes) -> Iterator[list[list[tuple[float, float]]]]:
    """Rings of every record of a polygon shapefile (shape type 5), in file coordinates; [] for a null shape.

    Holes are separate rings: Shape's even-odd rule handles them.
    """
    p = 100
    while p < len(data):
        (words,) = struct.unpack(">i", data[p + 4 : p + 8])
        rec = data[p + 8 : p + 8 + 2 * words]
        p += 8 + 2 * words
        (kind,) = struct.unpack("<i", rec[:4])
        if kind == 0:
            yield []
            continue
        if kind != 5:
            raise ValueError(f"shapefile record of type {kind}, expected polygons (5)")
        n_parts, n_points = struct.unpack("<ii", rec[36:44])
        parts = struct.unpack(f"<{n_parts}i", rec[44 : 44 + 4 * n_parts]) + (n_points,)
        xy = struct.unpack(f"<{2 * n_points}d", rec[44 + 4 * n_parts : 44 + 4 * n_parts + 16 * n_points])
        yield [[(xy[2 * k], xy[2 * k + 1]) for k in range(a, b)] for a, b in zip(parts, parts[1:])]


def geojson_rings(geom: dict) -> list[list[tuple[float, float]]]:
    t, c = geom["type"], geom["coordinates"]
    polys = [c] if t == "Polygon" else c if t == "MultiPolygon" else []
    return [[(round(x, 5), round(y, 5)) for x, y, *_ in ring] for poly in polys for ring in poly]


def geojson_lines(geom: dict) -> list[list[tuple[float, float]]]:
    t, c = geom["type"], geom["coordinates"]
    lines = [c] if t == "LineString" else c if t == "MultiLineString" else []
    return [[(round(x, 5), round(y, 5)) for x, y, *_ in line] for line in lines]


def load_geojson(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["features"]


def bbox_intersects(points: Iterable[tuple[float, float]], bbox: tuple[float, float, float, float]) -> bool:
    x0, y0, x1, y1 = bbox
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in points)
