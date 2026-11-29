"""infrastructure builder: hex rasterisation of lines at this map's hex size, the land rules, route names, the
airport and port rules, and its check()."""

import json
import math
import tempfile
import unittest
from pathlib import Path

from pipeline.build import infrastructure as infra
from pipeline.core.hexgrid import HexGrid
from pipeline.core.paths import WEB_DATA
from pipeline.core.region import HEX_KM

GRID = HexGrid(HEX_KM, 12, 10)
W, H = GRID.cols * math.sqrt(3) * HEX_KM, GRID.rows * 1.5 * HEX_KM


class IdentityProj:
    """lon/lat are already map km in these tests."""

    def __call__(self, lon, lat):
        return lon, lat


def centre(cell):
    return GRID.center(*GRID.col_row(cell))


def row_y(row):
    return centre(GRID.index(0, row))[1]


class ScaleTest(unittest.TestCase):
    def test_sampling_distance_scales_with_the_hex(self):
        self.assertAlmostEqual(infra.SAMPLE_KM, 4.0 * HEX_KM / 25)
        self.assertLess(infra.SAMPLE_KM, HEX_KM / 2)  # several samples per hex: no hex is skipped


class HexLineTest(unittest.TestCase):
    def test_walk_steps_are_neighbours_and_ends_are_kept(self):
        for a, b in [(0, GRID.size - 1), (13, 58), (5, 5), (40, 41), (GRID.index(11, 0), GRID.index(0, 9))]:
            path = infra.hex_walk(GRID, a, b)
            self.assertEqual(path[0], a)
            self.assertEqual(path[-1], b)
            self.assertEqual(len(path), infra.hex_distance(GRID, a, b) + 1)
            for u, v in zip(path, path[1:]):
                self.assertIn(v, GRID.neighbours(u))

    def test_straighten_drops_corner_clips(self):
        a, b, c = GRID.index(2, 2), GRID.index(2, 3), GRID.index(3, 2)
        self.assertIn(c, GRID.neighbours(a))
        self.assertEqual(infra.straighten(GRID, [a, b, c]), [a, c])

    def test_horizontal_line_along_row_boundary_does_not_zigzag(self):
        y = (row_y(2) + row_y(3)) / 2
        runs = infra.sample_cells(GRID, [(0.1, y), (W - 0.1, y)])
        links = {l for run in runs for l in infra.links_of(GRID, run)}
        cells = {c for l in links for c in l}
        self.assertGreater(len(links), 5)
        self.assertLessEqual(len(links), len(cells) - 1)  # each column crossed once: no sawtooth
        self.assertTrue({GRID.col_row(c)[1] for c in cells} <= {2, 3})

    def test_keep_breaks_runs(self):
        y = row_y(4)
        runs = infra.sample_cells(GRID, [(0.1, y), (W - 0.1, y)], keep=lambda x, _: not 0.4 * W < x < 0.6 * W)
        self.assertEqual(len(runs), 2)

    def test_a_diagonal_line_has_no_gaps(self):
        links = {l for run in infra.sample_cells(GRID, [(0.5, 0.5), (W - 1, H - 2)]) for l in infra.links_of(GRID, run)}
        adj = {}
        for a, b in links:
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
        ends = [c for c, n in adj.items() if len(n) == 1]
        self.assertEqual(len(ends), 2, "one connected path, two ends")


class LandRuleTest(unittest.TestCase):
    def test_allowed(self):
        owner = [0, -1, -2, 3]
        self.assertTrue(infra.allowed(owner, 0, 3))
        self.assertTrue(infra.allowed(owner, 0, 1))  # one end on land of the regions is enough (a lagoon bridge)
        self.assertFalse(infra.allowed(owner, 1, 1))  # no end on land of the regions
        self.assertFalse(infra.allowed(owner, 0, 2))  # an end on foreign land (Austria, Lombardy…)


class RouteNameTest(unittest.TestCase):
    def test_route_names(self):
        self.assertEqual(infra.route_name("A4;E70"), "A4")
        self.assertEqual(infra.route_name("E45;A22"), "A22")
        self.assertEqual(infra.route_name("A 22"), "A22")
        self.assertEqual(infra.route_name("E55"), "E55")
        self.assertEqual(infra.route_name("SPV"), "SPV")
        self.assertIsNone(infra.route_name(None))
        self.assertIsNone(infra.route_name(""))

    def test_route_order(self):
        self.assertEqual(min(["A57", "A4", "A22"], key=infra._route_key), "A4")
        self.assertEqual(min(["SPV", "A31"], key=infra._route_key), "A31")


class RoadsTest(unittest.TestCase):
    def test_links_names_and_land_rules(self):
        owner = [0] * GRID.size
        foreign = GRID.index(9, 5)
        owner[foreign] = -2
        y5, y7 = row_y(5), row_y(7)
        ways = [
            {"ref": "A4;E70", "line": [(0.1, y5), (0.5 * W, y5)]},
            {"ref": "A4", "line": [(0.5 * W, y5), (W - 0.1, y5)]},  # the next way of the same motorway
            {"ref": "A57", "line": [(0.1, y5), (0.3 * W, y5)]},  # shares links with the A4
            {"ref": "A31", "line": [(0.1, y7), (0.6 * W, y7)]},
        ]
        roads = infra.build_roads(GRID, IdentityProj(), owner, ways, W, H)
        pairs = [(a, b) for a, b, *_ in roads]
        self.assertEqual(len(pairs), len(set(pairs)))
        for a, b, cls, name in roads:
            self.assertLess(a, b)
            self.assertIn(b, GRID.neighbours(a))
            self.assertNotIn(foreign, (a, b))
            self.assertEqual(cls, 0)
        row5 = [r for r in roads if GRID.col_row(r[0])[1] == 5]
        self.assertTrue(row5 and all(r[3] == "A4" for r in row5), "the lowest number wins on shared links")
        self.assertTrue(any(r[3] == "A31" for r in roads))
        # the two A4 ways join without a gap; the foreign hex breaks the line, which resumes after it
        cols = {GRID.col_row(c)[0] for r in row5 for c in r[:2]}
        self.assertEqual(cols, set(range(GRID.cols)) - {9})
        self.assertEqual(sum(1 for r in row5 if GRID.col_row(r[0])[0] < 9), 8)

    def test_rail_one_tier_and_no_end_outside(self):
        owner = [-1] * GRID.size
        for c in range(GRID.size):
            if GRID.col_row(c)[0] < 6:
                owner[c] = 1
        y = row_y(3)
        rail = infra.build_rail(GRID, IdentityProj(), owner, [{"line": [(0.1, y), (W - 0.1, y)]}], W, H)
        self.assertTrue(rail)
        self.assertTrue(all(t == 0 for _, _, t in rail))
        self.assertTrue(all(owner[a] >= 0 or owner[b] >= 0 for a, b, _ in rail))
        self.assertLessEqual(max(GRID.col_row(b)[0] for _, b, _ in rail), 6)  # water beyond: one link out at most


class FakeLocator:
    """Every point is inside; the cell is the one at (lon, lat) taken as map km."""

    names = {"027042": "Venezia"}

    def place(self, lon, lat, rings=None):
        if lon is None:
            return None
        return {"x": lon, "y": lat, "cell": GRID.cell_at(lon, lat), "county": "027042", "cbsa": "0525", "state": "VE"}


class SitesTest(unittest.TestCase):
    def test_hub_classes(self):
        self.assertEqual(infra.hub_class(2_000, 100_000), "L")
        self.assertEqual(infra.hub_class(300, 100_000), "M")
        self.assertEqual(infra.hub_class(60, 100_000), "S")
        self.assertEqual(infra.hub_class(10, 100_000), "N")
        self.assertIsNone(infra.hub_class(None, 100_000))

    def test_airports_latest_year_stale_series_and_order(self):
        def yrs(**kw):
            return {y: {"passengers": p, "departing": p // 2 if p else None} for y, p in kw.items()}

        euro = {"airports": {
            "IT_LIPX": {"icao": "LIPX", "years": {"2024": {"passengers": 90, "departing": 45},
                                                  "2025": {"passengers": 100, "departing": 50}}},
            "IT_LIPZ": {"icao": "LIPZ", "years": {"2025": {"passengers": 300, "departing": 150}}},
            "IT_LIPB": {"icao": "LIPB", "years": {"2012": {"passengers": 30, "departing": 15}}},
            "IT_LIPN": {"icao": "LIPN", "years": {"2001": {"passengers": 30, "departing": 15}}},
            "IT_LIRF": {"icao": "LIRF", "years": {"2025": {"passengers": 999, "departing": 500}}},
        }}
        coords = {k: {"item": "Q1", "lon": 3.0, "lat": 3.0, "name": f"aeroporto {k}"} for k in ("LIPX", "LIPZ", "LIPB", "LIPN")}
        airports, year, unplaced, stale = infra.build_airports(FakeLocator(), euro, coords)
        self.assertEqual(year, 2025)
        self.assertEqual([a["id"] for a in airports], ["LIPZ", "LIPX", "LIPB"])
        self.assertEqual(unplaced, ["LIRF"])  # no coordinates: not placed
        self.assertTrue(stale and stale[0].startswith("LIPN"))
        lipx = airports[1]
        self.assertEqual((lipx["passengers"], lipx["passengers_prev"], lipx["enplanements"]), (100, 90, 50))
        lipb = airports[2]
        self.assertIsNone(lipb["passengers"])
        self.assertIsNone(lipb["hub"])
        self.assertIn("2012", lipb["note"])
        self.assertEqual(airports[0]["name"], "Aeroporto LIPZ")

    def test_ports_rank_aggregates_and_missing_coordinates(self):
        euro = {"ports": {
            "IT_0ITVCE": {"locode": "ITVCE", "name": "Venezia", "years": {"2025": {"tonnes": 28_000_000}}},
            "IT_0ITCHI": {"locode": "ITCHI", "name": "Chioggia", "years": {"2025": {"tonnes": 1_000_000}}},
            "IT_0ITGOA": {"locode": "ITGOA", "name": "Genova", "years": {"2025": {"tonnes": 50_000_000}}},
            "IT_0IT88P": {"locode": "IT88P", "name": "Italy (offshore installations) - other ports",
                          "years": {"2025": {"tonnes": 6_000_000}}},
            "IT_0ITTRS": {"locode": "ITTRS", "name": "Trieste", "years": {"2025": {"tonnes": 60_000_000}}},
        }}
        locode = {"ITVCE": {"item": "Q641", "name": "Venezia", "lon": 3.0, "lat": 3.0, "kind": "comune"},
                  "ITCHI": {"item": "Q55416", "name": "Chioggia", "lon": 3.0, "lat": 6.0, "kind": "comune"},
                  "ITGOA": {"item": "Q1", "name": "Genova", "lon": None, "lat": None, "kind": "port"}}

        class OnlyVenice(FakeLocator):
            def place(self, lon, lat, rings=None):
                return None if lon is None else super().place(lon, lat)

        ports, year, missing = infra.build_ports(OnlyVenice(), euro, locode)
        self.assertEqual(year, 2025)
        self.assertEqual([p["id"] for p in ports], ["ITVCE", "ITCHI"])
        self.assertEqual([p["rank"] for p in ports], [3, 4])  # after Trieste and Genova; the aggregate is no port
        self.assertEqual(ports[0]["tons"], 28_000_000)
        self.assertEqual(ports[0]["unit"], "t")
        self.assertEqual((ports[0]["wikidata"], ports[0]["position"]), ("Q641", "comune"))
        self.assertIn("IT_0ITGOA Genova", missing)
        self.assertIn("IT_0ITTRS Trieste", missing)


def write_world(web, owner=None):
    owner = owner if owner is not None else [0] * GRID.size
    (web / "world.json").write_text(json.dumps({
        "grid": GRID.to_dict(), "owner": owner, "counties": [{"geoid": "027042", "name": "Venezia"}],
        "states": [{"abbr": "VE"}]}))
    (web / "cities.json").write_text(json.dumps([{"id": "0525"}]))


def good_doc():
    a = GRID.index(3, 3)
    b = GRID.neighbours(a)[0]
    x, y = centre(a)
    return {
        "version": 1, "vintage": {"roads": "v"}, "sources": ["osm_infrastructure"], "license": "ODbL 1.0",
        "rules": infra.RULES, "road_classes": infra.ROAD_CLASSES, "rail_tiers": infra.RAIL_TIERS,
        "roads": [[min(a, b), max(a, b), 0, "A4"]], "rail": [[min(a, b), max(a, b), 0]],
        "ports": [{"id": "ITVCE", "name": "Venezia", "tons": 5, "domestic": None, "foreign": None, "imports": None,
                   "exports": None, "rank": 1, "x": x, "y": y, "cell": a, "county": "027042", "cbsa": "0525",
                   "state": "VE"}],
        "airports": [{"id": "LIPZ", "hub": "L", "enplanements": 10, "enplanements_prev": None, "cargo_lbs": None,
                      "passengers": 20, "passengers_prev": None, "note": None,
                      "x": x + 0.3, "y": y, "cell": a, "county": None, "cbsa": None, "state": "VE"},
                     {"id": "LIPB", "hub": None, "enplanements": None, "enplanements_prev": None, "cargo_lbs": None,
                      "passengers": None, "passengers_prev": None, "note": "serie ferma al 2012",
                      "x": x, "y": y, "cell": a, "county": None, "cbsa": None, "state": "VE"}],
    }


class CheckTest(unittest.TestCase):
    def run_check(self, doc, owner=None):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp)
            write_world(web, owner)
            if doc is not None:
                (web / "infrastructure.json").write_text(json.dumps(doc))
            return infra.check(web)

    def levels(self, lines):
        return {lv for lv, _ in lines}

    def test_missing_file_is_a_note(self):
        self.assertEqual(self.levels(self.run_check(None)), {"NOTE"})

    def test_good_file_passes(self):
        lines = self.run_check(good_doc())
        self.assertNotIn("FAIL", self.levels(lines), lines)
        self.assertIn("PASS", self.levels(lines))

    def test_violations_fail(self):
        def non_neighbour(d):
            d["roads"][0][1] = d["roads"][0][0] + 5

        def dup(d):
            d["rail"].append(list(d["rail"][0]))

        def water_site(d):
            d["ports"][0]["cell"] = 0

        def bad_city(d):
            d["airports"][0]["cbsa"] = "9999"

        def missing_key(d):
            del d["airports"]

        def foreign_end(d):
            d["roads"][0] = [0, 1, 0, "A4"]

        def no_license(d):
            d["license"] = "?"

        def no_note(d):
            d["airports"][1]["note"] = None

        def unsorted(d):
            d["airports"][0]["passengers"], d["airports"][1]["passengers"] = None, 20
            d["airports"].insert(0, dict(d["airports"][1], id="X", passengers=5, note=None))

        owner = [0] * GRID.size
        owner[0] = -1
        owner[1] = -2
        for change in (non_neighbour, dup, water_site, bad_city, missing_key, foreign_end, no_license, no_note,
                       unsorted):
            doc = good_doc()
            change(doc)
            with self.subTest(change.__name__):
                self.assertIn("FAIL", self.levels(self.run_check(doc, owner)))


class BuiltDataTest(unittest.TestCase):
    def test_check_has_no_fail(self):
        if not (WEB_DATA / "infrastructure.json").exists():
            self.skipTest("infrastructure.json not built")
        lines = infra.check(WEB_DATA)
        self.assertEqual([m for lv, m in lines if lv == "FAIL"], [])
        self.assertTrue(any(lv == "PASS" for lv, _ in lines))


if __name__ == "__main__":
    unittest.main()
