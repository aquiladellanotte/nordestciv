"""The world builder: relief and cover rules, raster-to-hex assignment, river joining, and the plausibility of
the built map (SPEC section 4)."""

import math
import unittest
from collections import Counter

from pipeline.build import world
from pipeline.core.geo import MapProjection
from pipeline.core.hexgrid import HexGrid
from pipeline.core.paths import WEB_DATA


class RulesTest(unittest.TestCase):
    def test_relief_classes(self):
        self.assertEqual(world.classify_relief(12, 2), world.FLAT)
        self.assertEqual(world.classify_relief(300, world.RELIEF_HILLS_STD), world.HILLS)
        self.assertEqual(world.classify_relief(900, world.RELIEF_MOUNTAINS_STD), world.MOUNTAINS)
        self.assertEqual(world.classify_relief(world.RELIEF_MOUNTAINS_MEAN, 5), world.MOUNTAINS, "a high plateau")
        self.assertEqual(world.classify_relief(world.RELIEF_PEAKS_MEAN, 5), world.PEAKS)

    def test_valley_floor(self):
        floor = [250 + k % 7 for k in range(60)] + [600 + 20 * k for k in range(40)]  # 60% flat, then a slope
        self.assertTrue(world.is_valley_floor(floor))
        self.assertFalse(world.is_valley_floor([200 + 15 * k for k in range(100)]))
        self.assertFalse(world.is_valley_floor([1, 2, 3]), "too few samples to tell")

    def test_dominant_cover(self):
        self.assertEqual(world.dominant_cover({}, 0, 100), 0)
        self.assertEqual(world.dominant_cover({10: 60, 40: 40}, 100, 300), 1)
        self.assertEqual(world.dominant_cover({10: 60, 40: 40}, 100, world.FOREST_MIXED_FROM_M), 3)
        self.assertEqual(world.dominant_cover({10: 60, 40: 40}, 100, world.FOREST_CONIFER_FROM_M), 2)
        self.assertEqual(world.dominant_cover({10: 60, 50: 40}, 100, 300), world.URBAN_ID, "built-up wins from 30%")
        self.assertEqual(world.dominant_cover({10: 71, 50: 29}, 100, 300), 1)
        self.assertEqual(world.dominant_cover({70: 55, 60: 45}, 100, 3000), 11)
        self.assertEqual(world.dominant_cover({50: 10}, 10, 5), world.URBAN_ID)
        self.assertEqual(world.dominant_cover({30: 5, 90: 3, 95: 3}, 11, 2), 8, "wetland classes are summed")

    def test_chain_lines_joins_ways_in_any_order_and_direction(self):
        a, b, c = [(0, 0), (1, 0)], [(2, 0), (1, 0)], [(2, 0), (3, 1)]
        (line,) = world.chain_lines([b, c, a])
        self.assertIn(line, ([(0, 0), (1, 0), (2, 0), (3, 1)], [(3, 1), (2, 0), (1, 0), (0, 0)]))
        self.assertEqual(len(world.chain_lines([a, [(5, 5), (6, 6)]])), 2, "a gap keeps the pieces apart")

    def test_window(self):
        self.assertEqual(world.window(10.0, 10.05, 10.0, 0.01, 100), range(0, 6))
        self.assertEqual(world.window(46.9, 46.95, 47.0, -0.01, 100), range(5, 11), "rows count southwards")
        self.assertEqual(len(world.window(20, 21, 10.0, 0.01, 100)), 0)


class RasterRunsTest(unittest.TestCase):
    """raster_runs must give every pixel the hex a pixel-by-pixel projection gives it."""

    def test_same_assignment_as_brute_force(self):
        proj = MapProjection(min_x=650.0, max_y=5130.0, margin=3.0)
        grid = HexGrid.covering(30.0, 24.0, 1.5)
        lon0, lat0, dx, dy = 10.92, 46.33, 0.0007, 0.0005
        lon_of, lat_of = (lambda c: lon0 + c * dx), (lambda r: lat0 - r * dy)
        rows, cols = range(0, 500), range(3, 640)
        for seg in (8, 64):
            got = {}
            for r, a, b, cell in world.raster_runs(grid, proj, lon_of, lat_of, rows, cols, seg):
                for c in range(a, b):
                    self.assertNotIn((r, c), got, "a pixel is yielded once")
                    got[(r, c)] = cell
            # Positions are interpolated between exactly projected points 128 pixels apart. A parallel is an arc
            # in UTM, so here (7 km between those points) a pixel can sit up to about a metre off its exact place.
            # The only pixels allowed to differ are the ones within 2 m of a hex edge.
            near_edge = unexplained = 0
            for r in rows:
                for c in cols:
                    x, y = proj(lon_of(c), lat_of(r))
                    want, have = grid.cell_at(x, y), got.get((r, c), -1)
                    if have == want:
                        continue
                    near = {grid.cell_at(x + dx, y + dy) for dx in (-0.002, 0, 0.002) for dy in (-0.002, 0, 0.002)}
                    near_edge += have in near
                    unexplained += have not in near
            self.assertEqual(unexplained, 0, f"seg {seg}")
            self.assertLess(near_edge, len(rows) * len(cols) // 1000, f"seg {seg}: pixels on a hex edge")
            self.assertGreater(len(set(got.values())), 100)


class BuiltWorldTest(unittest.TestCase):
    """The plausibility checks of SPEC section 4, on the map that is shipped in web/data."""

    @unittest.skipUnless((WEB_DATA / "world.json").exists(), "web/data/world.json not built")
    def test_plausibility_checks_pass(self):
        lines = world.check(WEB_DATA)
        self.assertGreaterEqual(sum(level == "PASS" for level, _ in lines), 8, lines)
        self.assertEqual([text for level, text in lines if level != "PASS"], [])

    def test_hex_area(self):
        self.assertAlmostEqual(world.HEX_AREA_KM2, 5.8457, places=3)
        self.assertAlmostEqual(world.HEX_AREA_KM2, 6 * (math.sqrt(3) / 4) * 1.5**2, places=9)


if __name__ == "__main__":
    unittest.main()
