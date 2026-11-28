"""The world builder: relief and cover rules, raster-to-hex assignment, river joining, and the plausibility of
the built map (SPEC section 4)."""

import math
import unittest
from collections import Counter

from pipeline.build import world
from pipeline.core.geo import Laea, MapProjection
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
        self.assertEqual(world.dominant_cover({10: 71, 50: 29}, 100, 300), 1)
        self.assertEqual(world.dominant_cover({70: 55, 60: 45}, 100, 3000), 11)
        self.assertEqual(world.dominant_cover({30: 5, 90: 3, 95: 3}, 11, 2), 8, "wetland classes are summed")

    def test_urban_follows_residents(self):
        least = math.ceil(world.URBAN_MIN_DENSITY * world.HEX_AREA_KM2)  # 8,769 residents on a 1.5 km hex
        self.assertEqual(least, 8769)
        self.assertTrue(world.is_urban(least))
        self.assertFalse(world.is_urban(least - 1))
        self.assertEqual(world.dominant_cover({10: 90, 50: 10}, 100, 300, least), world.URBAN_ID, "residents, not pixels")
        self.assertEqual(world.dominant_cover({}, 0, 0, least), world.URBAN_ID, "a dense hex is urban without land pixels")

    def test_urban_where_built_up_is_the_largest_group(self):
        # The other half of the rule, the only one that applies outside the regions (no residents there).
        self.assertEqual(world.dominant_cover({40: 30, 50: 70}, 100, 30, 0), world.URBAN_ID, "a port or industrial zone")
        self.assertEqual(world.dominant_cover({50: 10}, 10, 5), world.URBAN_ID, "only built-up pixels")
        self.assertEqual(world.dominant_cover({10: 30, 30: 25, 40: 20, 50: 25}, 100, 300, 8000), 1,
                         "built-up must be the largest group, not just large")
        self.assertEqual(world.dominant_cover({10: 50, 50: 50}, 100, 300), 1, "a tie goes to the natural cover")

    def test_inhabited_water_becomes_land(self):
        L, C, K = world.LAND, world.COAST, world.LAKE
        water = [L, C, C, K, C, L]
        admin = [0, 0, -1, 2, 1, 0]
        n = world.LAND_MIN_RESIDENTS
        residents = [n * 5, n, n * 9, n + 1, n - 1, 0]
        self.assertEqual(world.inhabited_water(water, admin, residents), [1, 3], "outside the outlines (2) stays water")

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


class AllocateResidentsTest(unittest.TestCase):
    """Census grid cells (ETRS89-LAEA) onto hexes: each quarter-cell goes to the hex holding its centre."""

    def setUp(self):
        self.laea = Laea()
        self.proj = MapProjection(min_x=650.0, max_y=5130.0, margin=3.0)
        self.grid = HexGrid.covering(40.0, 40.0, 1.5)

    def corner_of(self, x, y):
        """LAEA km of a map point."""
        return self.laea(*self.proj.inverse(x, y))

    def test_conservation(self):
        e0, n0 = (math.floor(v) for v in self.corner_of(8.0, 30.0))
        cells = [[e0 + de, n0 + dn, 7 + 13 * de + dn] for de in range(20) for dn in range(20)]
        got, lost = world.allocate_residents(cells, 1, self.grid, self.proj, self.laea)
        self.assertEqual(lost, 0)
        self.assertAlmostEqual(sum(got), sum(p for *_, p in cells), places=6)
        self.assertGreater(sum(1 for r in got if r), 60, "400 km² spread over many hexes")

    def test_quarters_split_across_hexes(self):
        # A cell centred on the edge between two hexes of a row: its west quarters fall in one, its east in the other.
        x0, y0 = self.grid.center(5, 6)
        edge = (x0 + math.sqrt(3) / 2 * 1.5, y0)
        cx, cy = self.corner_of(*edge)
        cell = [cx - 0.5, cy - 0.5, 100]
        got, lost = world.allocate_residents([cell], 1, self.grid, self.proj, self.laea)
        west, east = self.grid.index(5, 6), self.grid.index(6, 6)
        self.assertEqual((got[west], got[east], lost), (50.0, 50.0, 0))

    def test_off_grid(self):
        e, n = self.corner_of(-20.0, -20.0)
        got, lost = world.allocate_residents([[e, n, 40]], 1, self.grid, self.proj, self.laea)
        self.assertEqual((sum(got), lost), (0, 40))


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
