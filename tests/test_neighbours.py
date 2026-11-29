"""Phase 5 data: the labels of the fog (neighbours.py, natural_earth, istat_boundaries `neighbours`) and the names the
search accepts (cities.alt_names, counties.json `alt_names`), on small synthetic inputs: no network, no data/raw."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import check
from pipeline.build import counties, neighbours
from pipeline.build.cities import alt_names
from pipeline.core.geo import MapProjection, TransverseMercator
from pipeline.core.hexgrid import HexGrid
from pipeline.core.region import LAT, LON
from pipeline.sources.istat_boundaries import window_utm
from pipeline.sources.natural_earth import NaturalEarth


def square(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


class AltNamesTest(unittest.TestCase):
    def test_bilingual_halves_then_wikidata_labels_without_repeats(self):
        rec = {"name": "Ortisei/St. Ulrich", "name_it": "Ortisei", "name_other": "St. Ulrich"}
        labels = {"it": "Ortisei", "de": "St. Ulrich in Gröden", "lld": "Urtijëi"}
        self.assertEqual(alt_names(rec, labels), ["Ortisei", "St. Ulrich", "St. Ulrich in Gröden", "Urtijëi"])

    def test_case_spacing_and_apostrophes_do_not_make_a_new_name(self):
        rec = {"name": "Cortina d'Ampezzo", "name_it": "Cortina d'Ampezzo", "name_other": None}
        labels = {"it": "cortina  d'ampezzo", "de": "Cortina d’Ampezzo", "lld": "Anpezo"}
        self.assertEqual(alt_names(rec, labels), ["Anpezo"])

    def test_wikidata_disambiguation_in_brackets_is_dropped(self):
        rec = {"name": "Arco", "name_it": "Arco", "name_other": None}
        self.assertEqual(alt_names(rec, {"it": "Arco (Trentino)", "de": "Arco", "lld": None}), [])
        rec = {"name": "Val di Zoldo", "name_it": "Val di Zoldo", "name_other": None}
        self.assertEqual(alt_names(rec, {"lld": "Val de Zoldo (chemun)"}), ["Val de Zoldo"])

    def test_nothing_to_add(self):
        rec = {"name": "Verona", "name_it": "Verona", "name_other": None}
        self.assertEqual(alt_names(rec, {"it": "Verona", "de": "Verona", "lld": None}), [])
        self.assertEqual(alt_names(rec, None), [])

    def test_same_half_twice_is_listed_once(self):
        rec = {"name": "Gais/Gais", "name_it": "Gais", "name_other": "Gais"}
        self.assertEqual(alt_names(rec, {"it": "Gais", "de": "Gais", "lld": "Gais"}), ["Gais"])

    def test_shape_errors(self):
        self.assertEqual(check.alt_name_errors("Bolzano/Bozen", ["Bolzano", "Bozen", "Bulsan"]), [])
        self.assertTrue(check.alt_name_errors("Verona", []))
        self.assertTrue(check.alt_name_errors("Verona", [""]))
        self.assertTrue(check.alt_name_errors("Verona", ["verona"]))
        self.assertTrue(check.alt_name_errors("Badia/Abtei", ["Badia", "badia"]))

    def test_counties_check_wants_both_halves_and_the_city_lists(self):
        cols = ["geoid", "name"]
        j = {k: cols.index(k) for k in cols}
        rows = [["021008", "Bolzano/Bozen"], ["023091", "Verona"]]
        with tempfile.TemporaryDirectory() as tmp:
            cities = Path(tmp) / "cities.json"
            cities.write_text(json.dumps([{"name": "Bolzano/Bozen", "centre": "021008",
                                           "alt_names": ["Bolzano", "Bozen"]}]))
            ok = counties._check_alt_names({"alt_names": {"021008": ["Bolzano", "Bozen"]}}, j, rows, cities)
            self.assertEqual([lv for lv, _ in ok], ["PASS", "PASS"])
            half = counties._check_alt_names({"alt_names": {"021008": ["Bolzano"]}}, j, rows, cities)
            self.assertEqual([lv for lv, _ in half], ["FAIL", "FAIL"])


class SourcesTest(unittest.TestCase):
    def test_window_utm_holds_the_window_corners(self):
        x0, y0, x1, y1 = window_utm()
        tm = TransverseMercator()
        for lon in LON:
            for lat in LAT:
                x, y = tm(lon, lat)
                self.assertTrue(x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6)

    def test_natural_earth_keeps_foreign_countries_in_the_window_with_italian_names(self):
        def feature(a3, name_it, ring):
            return {"type": "Feature", "properties": {"ADM0_A3": a3, "NAME_IT": name_it, "NAME": a3},
                    "geometry": {"type": "Polygon", "coordinates": [ring]}}

        inside = [[11, 47.5], [12, 47.5], [12, 47.8], [11, 47.8], [11, 47.5]]
        far = [[2, 50], [3, 50], [3, 51], [2, 51], [2, 50]]
        doc = {"type": "FeatureCollection", "features": [
            feature("AUT", "Austria", inside), feature("ITA", "Italia", inside), feature("BEL", "Belgio", far)]}
        src = NaturalEarth()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / src.id / src._path()
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(doc))
            with mock.patch("pipeline.core.source.RAW", Path(tmp)):
                out = src.process()
                self.assertEqual([(c["code"], c["name"]) for c in out["countries"]], [("AUT", "Austria")])
                doc["features"][0]["properties"]["NAME_IT"] = None
                path.write_text(json.dumps(doc))
                with self.assertRaises(ValueError):
                    src.process()


class NeighboursTest(unittest.TestCase):
    """A 10 × 6 grid: the regions in the middle columns, an Italian region to the west, a country to the east."""

    def world(self):
        grid = HexGrid(1.5, 10, 6)
        owner = []
        for i in range(grid.size):
            col, _ = grid.col_row(i)
            owner.append(-2 if col < 3 or col > 6 else 0)
        return {"grid": grid.to_dict(), "projection": {"min_x": 600.0, "max_y": 5200.0, "margin": 0.0},
                "owner": owner}

    def sources(self, world):
        proj = MapProjection(**world["projection"])
        width = 3 * 3 ** 0.5 * 1.5  # map km of the west strip (3 columns)
        x0, y1 = proj.to_utm(-5, -5)
        x1, y0 = proj.to_utm(width, 30)
        bounds = {"neighbours": [{"code": "03", "name": "Lombardia", "rings": [square(x0, y0, x1, y1)]}]}
        lon0, lat1 = proj.inverse(7 * 3 ** 0.5 * 1.5 - 1.3, -5)
        lon1, lat0 = proj.inverse(40, 30)
        ne = {"countries": [{"code": "AUT", "name": "Austria", "rings": [square(lon0, lat0, lon1, lat1)]}]}
        return bounds, ne

    def test_every_fog_hex_takes_its_territory(self):
        world = self.world()
        found, unnamed = neighbours.territories(world, *self.sources(world))
        by = {t["id"]: t for t in found}
        self.assertEqual(sorted(by), ["03", "AUT"])
        self.assertEqual(by["03"]["kind"], "region")
        self.assertEqual(by["AUT"]["name"], "Austria")
        self.assertEqual(len(by["03"]["cells"]) + len(by["AUT"]["cells"]) + len(unnamed),
                         sum(1 for o in world["owner"] if o == -2))
        self.assertTrue(all(world["owner"][c] == -2 for t in found for c in t["cells"]))

    def test_anchor_prefers_an_inner_hex_near_the_centroid(self):
        grid = HexGrid(1.5, 10, 10)
        block = [grid.index(c, r) for c in range(2, 7) for r in range(2, 7)]
        cell = neighbours.anchor(block, grid)
        self.assertIn(cell, block)
        self.assertEqual(grid.col_row(cell), (4, 4))
        nb = grid.neighbours(cell)
        self.assertTrue(len(nb) == 6 and all(n in block for n in nb))
        line = [grid.index(c, 0) for c in range(5)]  # no inner hex: the nearest to the centroid
        self.assertEqual(neighbours.anchor(line, grid), grid.index(2, 0))

    def test_check(self):
        world = self.world()
        grid = HexGrid(**world["grid"])
        cell = grid.index(1, 2)
        x, y = grid.center(1, 2)
        doc = {"version": 1, "vintage": {}, "sources": neighbours.SOURCES, "rule": "r", "min_hexes": 3,
               "labels": [{"id": "03", "kind": "region", "name": "Lombardia", "hexes": 12, "cell": cell,
                           "x": round(x, 2), "y": round(y, 2)}]}
        wjson = {**world, "width": 30.0, "height": 30.0}
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp)
            self.assertEqual(neighbours.check(wd)[0][0], "NOTE")
            (wd / "world.json").write_text(json.dumps(wjson))
            (wd / "neighbours.json").write_text(json.dumps(doc))
            self.assertTrue(all(lv == "PASS" for lv, _ in neighbours.check(wd)))
            doc["labels"][0]["cell"] = grid.index(4, 2)  # inside the regions
            doc["labels"][0]["name"] = " "
            (wd / "neighbours.json").write_text(json.dumps(doc))
            levels = [lv for lv, _ in neighbours.check(wd)]
            self.assertEqual(levels.count("FAIL"), 2)


if __name__ == "__main__":
    unittest.main()
