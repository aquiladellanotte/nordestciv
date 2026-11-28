"""Coordinate conversion (UTM zone 32N, ETRS89-LAEA) and the shapefile readers."""

import struct
import unittest

from pipeline.core.geo import Laea, MapProjection, Shape, TransverseMercator, read_dbf, read_shp_polygons

# (lon, lat) -> EPSG:32632 easting, northing in metres, computed with PROJ 9 (GDAL 3.12).
REFERENCE = [
    ((9.0, 45.0), (500000.000, 4982950.400)),
    ((12.3388, 45.4341), (761151.810, 5036599.338)),
    ((10.5449, 46.5086), (618523.666, 5151718.352)),
    ((13.1, 45.0), (823142.965, 4991132.861)),
    ((11.35, 46.5), (680317.354, 5152286.445)),
    ((10.3, 47.2), (598463.202, 5228209.441)),
    ((13.2, 44.7), (832750.478, 4958211.419)),
]


class TransverseMercatorTest(unittest.TestCase):
    def test_matches_proj_to_the_millimetre(self):
        tm = TransverseMercator()
        for (lon, lat), (e, n) in REFERENCE:
            x, y = tm(lon, lat)
            self.assertAlmostEqual(x * 1000, e, delta=0.002, msg=f"easting of {lon}, {lat}")
            self.assertAlmostEqual(y * 1000, n, delta=0.002, msg=f"northing of {lon}, {lat}")

    def test_inverse_round_trip(self):
        tm = TransverseMercator()
        for (lon, lat), _ in REFERENCE:
            lon2, lat2 = tm.inverse(*tm(lon, lat))
            self.assertAlmostEqual(lon2, lon, places=8)
            self.assertAlmostEqual(lat2, lat, places=8)

    def test_map_projection_is_km_from_the_top_left_with_y_down(self):
        proj = MapProjection(min_x=600.0, max_y=5220.0, margin=15.0)
        self.assertEqual(proj.from_utm(600.0, 5220.0), (15.0, 15.0))
        self.assertEqual(proj.from_utm(610.0, 5200.0), (25.0, 35.0))
        x, y = proj(11.35, 46.5)
        self.assertAlmostEqual(x, 680.317354 - 600 + 15, places=5)
        self.assertAlmostEqual(y, 5220 - 5152.286445 + 15, places=5)
        lon, lat = proj.inverse(x, y)
        self.assertAlmostEqual(lon, 11.35, places=8)
        self.assertAlmostEqual(lat, 46.5, places=8)
        self.assertEqual(MapProjection(**proj.to_dict()).from_utm(610.0, 5200.0), (25.0, 35.0))


# EPSG:3035 easting, northing in metres -> (lon, lat), computed with PROJ 9.
LAEA_REFERENCE = [
    ((4329000, 2383000), (10.100493253, 44.557902799)),
    ((4592000, 2698000), (13.584693753, 47.336565968)),
    ((4460500, 2540500), (11.797536972, 45.962222910)),
]


class LaeaTest(unittest.TestCase):
    def test_inverse_matches_proj(self):
        laea = Laea()
        for (e, n), (lon, lat) in LAEA_REFERENCE:
            lon2, lat2 = laea.inverse(e / 1000, n / 1000)
            self.assertAlmostEqual(lon2, lon, delta=1e-7, msg=f"longitude of {e}, {n}")
            self.assertAlmostEqual(lat2, lat, delta=1e-7, msg=f"latitude of {e}, {n}")

    def test_forward_matches_proj(self):
        laea = Laea()
        for (e, n), (lon, lat) in LAEA_REFERENCE:
            x, y = laea(lon, lat)
            # 1e-9 degrees of rounding in the reference is about 0.1 mm
            self.assertAlmostEqual(x * 1000, e, delta=0.001)
            self.assertAlmostEqual(y * 1000, n, delta=0.001)

    def test_round_trips(self):
        laea = Laea()
        for (e, n), _ in LAEA_REFERENCE:
            x, y = laea(*laea.inverse(e / 1000, n / 1000))
            self.assertAlmostEqual(x, e / 1000, delta=1e-6)
            self.assertAlmostEqual(y, n / 1000, delta=1e-6)
        for lon, lat in ((10.0, 52.0), (12.3388, 45.4341), (13.9, 44.1), (10.05, 47.95)):
            lon2, lat2 = laea.inverse(*laea(lon, lat))
            self.assertAlmostEqual(lon2, lon, places=9)
            self.assertAlmostEqual(lat2, lat, places=9)

    def test_projection_centre_is_the_false_origin(self):
        x, y = Laea()(10.0, 52.0)
        self.assertAlmostEqual(x, 4321.0, places=9)
        self.assertAlmostEqual(y, 3210.0, places=9)
        lon, lat = Laea().inverse(4321.0, 3210.0)
        self.assertAlmostEqual(lon, 10.0, places=12)
        self.assertAlmostEqual(lat, 52.0, places=12)


def polygon_record(number: int, rings: list[list[tuple[float, float]]]) -> bytes:
    points = [p for ring in rings for p in ring]
    starts, at = [], 0
    for ring in rings:
        starts.append(at)
        at += len(ring)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    body = struct.pack("<i4d2i", 5, min(xs), min(ys), max(xs), max(ys), len(rings), len(points))
    body += struct.pack(f"<{len(rings)}i", *starts) + b"".join(struct.pack("<2d", *p) for p in points)
    return struct.pack(">2i", number, len(body) // 2) + body


def dbf(fields: list[tuple[str, int]], rows: list[list[str]]) -> bytes:
    record_len = 1 + sum(size for _, size in fields)
    head = struct.pack("<B3xIHH20x", 3, len(rows), 32 + 32 * len(fields) + 1, record_len)
    for name, size in fields:
        head += name.encode().ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([size]) + b"\0" * 15
    body = b"".join(b" " + b"".join(v.encode("utf-8").ljust(size) for v, (_, size) in zip(row, fields)) for row in rows)
    return head + b"\r" + body


class ShapefileTest(unittest.TestCase):
    def test_polygons_with_a_hole_and_a_null_shape(self):
        outer = [(0.0, 0.0), (0.0, 10.0), (10.0, 10.0), (10.0, 0.0), (0.0, 0.0)]
        hole = [(4.0, 4.0), (6.0, 4.0), (6.0, 6.0), (4.0, 6.0), (4.0, 4.0)]
        null = struct.pack(">2i", 2, 2) + struct.pack("<i", 0)
        data = b"\0" * 100 + polygon_record(1, [outer, hole]) + null + polygon_record(3, [outer])
        shapes = list(read_shp_polygons(data))
        self.assertEqual([len(s) for s in shapes], [2, 0, 1])
        self.assertEqual(shapes[0][1], hole)
        ring = Shape(shapes[0])
        self.assertTrue(ring.contains(1, 1))
        self.assertFalse(ring.contains(5, 5), "the hole is outside (even-odd rule)")

    def test_dbf_text_is_utf8_and_stripped(self):
        rows = list(read_dbf(dbf([("PRO_COM_T", 6), ("COMUNE", 40)], [["021008", "Bolzano/Bozen"], ["022250", "Sèn Jan"]])))
        self.assertEqual(rows, [{"PRO_COM_T": "021008", "COMUNE": "Bolzano/Bozen"}, {"PRO_COM_T": "022250", "COMUNE": "Sèn Jan"}])


if __name__ == "__main__":
    unittest.main()
