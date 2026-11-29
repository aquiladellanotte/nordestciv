"""cities, states and citizens builders on a small synthetic world: which SLL become cities, what they add up, the
yield mapping, Gold with a suppressed member, pop_scale, the banner position rule, the age row; and the Phase 2
checks on the built files."""

import json
import tempfile
import unittest
from pathlib import Path

from pipeline.build import cities, citizens, states, yields
from pipeline.core.hexgrid import HexGrid
from pipeline.core.paths import WEB_DATA

YEARS = {"population": [2019, 2025], "age": 2025, "sbs": 2023, "asia": 2024, "census": 2021}
GROWTH = [2019, 2025]


def rec(code, sll, pop=(1000, 1100), va=1_000_000, sections=None, agri=10, bands=None):
    """A _comuni record."""
    sections = {"C": 100.4, "F": 20.3, "M": 5.2, "J": 1.1, "R": 2.0, "G": 30.0} if sections is None else sections
    p = pop[1]
    bands = bands or {"0_14": p * 15 // 100, "15_17": p * 5 // 100, "18_34": p * 20 // 100, "35_64": p * 45 // 100,
                      "65_plus": p - p * 85 // 100}
    return {"code": code, "name": f"Comune {code}", "province": code[:3], "abbr": {"021": "BZ", "022": "TN"}[code[:3]],
            "sll": sll, "population": {"2019": pop[0], "2025": pop[1]}, "age_bands": bands,
            "value_added": va, "value_added_suppressed": va is None,
            "asia": {"total": sum(sections.values()), "sections": sections},
            "census": {"total": 400, "A": agri}}


COMUNI = {
    "021001": rec("021001", "0401", pop=(5000, 5200)),
    "022001": rec("022001", "0401", pop=(1000, 900), va=None, agri=30, sections={"C": 9.6, "B": 1.0}),
    "021002": rec("021002", "0402", pop=(800, 820)),
    "021003": rec("021003", "0337", pop=(300, 310)),  # its SLL is centred outside the regions
}
SLL = {
    "0401": {"name": "UNO", "centre": "021001", "members": ["021001", "022001", "017001"]},  # 017001: outside
    "0402": {"name": "DUE", "centre": "021002", "members": ["021002"]},
    "0337": {"name": "MANTOVA", "centre": "020030", "members": ["020030", "021003"]},
}


class PlanTest(unittest.TestCase):
    def test_cities_and_municipalities_outside(self):
        members, outside = cities.plan_cities(COMUNI, SLL)
        self.assertEqual(members, {"0401": ["021001", "022001"], "0402": ["021002"]})
        self.assertEqual(outside, [{"sll": "0337", "name": "MANTOVA", "comuni": ["021003"]}])

    def test_unknown_sll_raises(self):
        with self.assertRaises(KeyError):
            cities.plan_cities({**COMUNI, "021009": rec("021009", "9999")}, SLL)


class EconomyTest(unittest.TestCase):
    def test_yield_mapping_and_members_outside_do_not_count(self):
        members, _ = cities.plan_cities(COMUNI, SLL)
        e = yields.economy([COMUNI[c] for c in members["0401"]], GROWTH, 2023)  # 017001 has no record: not summed
        self.assertEqual(e["population"], 6100)
        self.assertEqual(e["pop_series"], {"2019": 6000, "2025": 6100})
        self.assertEqual(e["growth"], round(6100 / 6000 - 1, 4))
        self.assertEqual(e["employed"], 800)
        y = e["yields"]
        self.assertEqual(y["food"], 40, "census section A of both members")
        self.assertEqual(y["production"], round(100.4 + 20.3 + 9.6 + 1.0), "ASIA B + C + F")
        self.assertEqual(y["science"], round(5.2 + 1.1), "ASIA M + J")
        self.assertEqual(y["culture"], 2, "ASIA R")
        self.assertEqual(e["jobs"]["trade"], 30)
        self.assertEqual(e["jobs"]["agriculture"], y["food"])
        self.assertEqual(e["jobs"]["utilities"], 0, "a section a municipality lacks has no persons employed")
        self.assertEqual(set(e["jobs"]), set(yields.INDUSTRIES))
        for k in ("median_income", "median_rent", "home_value", "unemployment", "rent_burden", "gdp_by_industry"):
            self.assertIsNone(e[k], k)

    def test_gold_with_a_suppressed_member(self):
        e = yields.economy([COMUNI["021001"], COMUNI["022001"]], GROWTH, 2023)
        self.assertEqual(e["gdp"], 1_000_000, "the disclosed member only, never reconstructed")
        self.assertEqual(e["yields"]["gold"], e["gdp"])
        self.assertEqual(e["gdp_suppressed"], ["022001"])
        alone = yields.economy([COMUNI["022001"]], GROWTH, 2023)
        self.assertIsNone(alone["gdp"], "null only when every member is suppressed")
        self.assertEqual(yields.economy([COMUNI["021002"]], GROWTH, 2023)["gdp_suppressed"], [])

    def test_growth_cap(self):
        self.assertIsNone(yields.rate(130, 100))
        self.assertEqual(yields.rate(120, 100), 0.2)

    def test_yield_definitions(self):
        table = yields.yield_table({"census": 2021, "asia": 2024, "sbs": 2023})
        self.assertEqual([y["key"] for y in table], yields.YIELD_KEYS)
        self.assertEqual({y["key"]: y["unit"] for y in table}["gold"], "eur")
        self.assertTrue(all("{" not in y["description"] for y in table))
        self.assertTrue(all(k in yields.INDUSTRIES for y in table for k in y["industries"]))


class PopScaleTest(unittest.TestCase):
    def test_rounded_up_to_two_significant_digits(self):
        self.assertEqual(cities.pop_scale([636092, 611627, 604988, 10]), 8.3)  # 8.2646… → 8.3
        self.assertEqual(cities.pop_scale([900000, 800000, 400000]), 13)  # 12.5 → 13
        self.assertEqual(cities.pop_scale([900000, 800000, 500000]), 10, "an exact value is not rounded up")
        self.assertEqual(cities.pop_scale([9e6, 8e6, 6_000_000]), 0.84)  # 0.8333… → 0.84
        self.assertIsNone(cities.pop_scale([1, 2]))

    def test_the_third_city_reaches_the_top_tier(self):
        pops = [700001, 650003, 604988]
        self.assertGreaterEqual(pops[2] * cities.pop_scale(pops), cities.CITY_ART_TOP)


class PositionTest(unittest.TestCase):
    """A 4×2 grid. Municipality 0 owns cells 0-2, municipality 1 owns cell 3, municipality 2 owns no hex but has
    sample points in cells 4 and 5; cell 7 is land outside the regions."""

    def world(self):
        s = lambda *ks: list(ks) + [ks[-1]] * (7 - len(ks))  # noqa: E731
        return {
            "grid": {"radius": 1.5, "cols": 4, "rows": 2},
            "owner": [0, 0, 0, 0, 0, 0, 0, -2],
            "county": [0, 0, 0, 1, 1, 1, 1, -1],
            "county_samples": [s(0), s(0), s(0), s(1), s(1, 2), s(1, 2, 2), s(1), []],
            "pop": [100, 900, 900, 50, 10, 5, 0, 0],
            "counties": ["021001", "021002", "021003"],
        }

    def test_most_residents_then_ties_by_samples_and_index(self):
        w = self.world()
        cands, how = cities.candidate_cells(w, 0)
        self.assertEqual((cands, how), ([1, 2, 0], "own"))

    def test_central_municipality_without_its_own_hex(self):
        w = self.world()
        self.assertEqual(cities.candidate_cells(w, 2), ([4, 5], "samples"))

    def test_unique_cells_bigger_city_first(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        placed = cities.place(w, g, [("A", 0, 0), ("B", 0, 0), ("C", 2, 0)])
        self.assertEqual(placed["A"], (1, "own"))
        self.assertEqual(placed["B"], (2, "own+next"), "a taken hex passes to the next candidate")
        self.assertEqual(placed["C"], (4, "samples"))
        self.assertEqual(len({c for c, _ in placed.values()}), 3)
        self.assertTrue(all(w["owner"][c] >= 0 for c, _ in placed.values()))

    def test_no_candidate_left_moves_to_a_free_land_hex(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        placed = cities.place(w, g, [("A", 1, 0), ("B", 1, 0), ("C", 1, 0), ("D", 1, 0), ("E", 1, 0)])
        cells = [c for c, _ in placed.values()]
        self.assertEqual(len(set(cells)), 5)
        self.assertTrue(placed["E"][1].endswith("+moved"))
        self.assertNotEqual(placed["E"][0], 7, "never on land outside the regions")

    def test_snaps_to_a_more_populated_neighbour_of_the_municipality(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        point = (0.3, 0.2)  # inside cell 0 (100 residents); its neighbour cell 1 has 900
        self.assertEqual(g.cell_at(*point), 0)
        self.assertEqual(cities.place(w, g, [("A", 0, 0, point)])["A"], (1, "wikidata_near"))
        x, y, source = cities.banner_position(g, 1, point)
        self.assertEqual(source, "wikidata_near")
        self.assertEqual((x, y), tuple(round(v, 1) for v in g.center(*g.col_row(1))),
                         "snapped: x, y = the banner hex's centre")

    def test_point_hex_kept_and_neighbour_of_another_municipality_ignored(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        point = (7.6, 0.3)  # inside cell 3 (municipality 1, 50 residents); neighbour cell 2 (900) is municipality 0
        self.assertEqual(g.cell_at(*point), 3)
        self.assertIn(2, g.neighbours(3))
        self.assertEqual(cities.place(w, g, [("A", 1, 0, point)])["A"], (3, "wikidata"))
        self.assertEqual(cities.banner_position(g, 3, point), (7.6, 0.3, "wikidata"), "x, y = the point itself")
        # rounding to 0.1 km would push a point next to the edge (x = 1.299) into cell 1: more digits are kept
        self.assertEqual(cities.banner_position(g, 0, (1.2649, 0.0)), (1.26, 0.0, "wikidata"))

    def test_tie_goes_to_the_point_hex(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        point = (5.0, 0.1)  # inside cell 2 (900 residents), as many as its neighbour cell 1
        self.assertEqual(g.cell_at(*point), 2)
        self.assertEqual(cities.place(w, g, [("A", 0, 0, point)])["A"], (2, "wikidata"))

    def test_municipality_samples_count_as_belonging(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        point = g.center(*g.col_row(4))  # cell 4: county 1, but municipality 2 has a sample there
        self.assertEqual(cities.place(w, g, [("A", 2, 0, point)])["A"], (4, "wikidata"),
                         "cell 5 (also sampled by 2) has fewer residents")

    def test_point_on_water_goes_to_the_nearest_land_hex_of_the_province(self):
        w = self.world()
        w["owner"][3] = -1  # cell 3 is water
        g = HexGrid(**w["grid"])
        point = (7.5, 0.6)  # in cell 3; no hex of the ring belongs to municipality 2 (cells 4, 5)
        self.assertEqual(g.cell_at(*point), 3)
        # cell 6 (centre 6.50, 2.25) is nearer to the point than cell 2 (5.20, 0)
        self.assertEqual(cities.place(w, g, [("A", 2, 0, point)])["A"], (6, "wikidata+nearest"))
        self.assertEqual(cities.banner_position(g, 6, point)[2], "wikidata_near")
        w["owner"][6] = 1  # cell 6 belongs to another province: the nearest of province 0 is cell 2
        self.assertEqual(cities.place(w, g, [("A", 2, 0, point)])["A"], (2, "wikidata+nearest"))

    def test_point_on_land_outside_the_regions_or_off_the_grid(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        self.assertEqual(g.cell_at(9.1, 2.25), 7)  # cell 7: land outside the regions
        cell, how = cities.place(w, g, [("A", 2, 0, (9.1, 2.25))])["A"]
        self.assertEqual(how, "wikidata+nearest")
        self.assertIn(cell, (3, 6), "a neighbour of cell 7 in province 0")
        self.assertEqual(cities.place(w, g, [("A", 1, 0, (-50.0, -50.0))])["A"], (0, "wikidata+nearest"))

    def test_missing_coordinates_fall_back_to_the_residents_rule(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        placed = cities.place(w, g, [("A", 0, 0, None), ("C", 2, 0, None)])
        self.assertEqual(placed, {"A": (1, "own"), "C": (4, "samples")})
        x, y, source = cities.banner_position(g, 1, None)
        self.assertEqual(source, "residents")
        self.assertEqual((x, y), tuple(round(v, 1) for v in g.center(*g.col_row(1))), "x, y = the hex centre")

    def test_two_cities_wanting_the_same_hex(self):
        w = self.world()
        g = HexGrid(**w["grid"])
        point = (0.6, 0.0)  # in cell 0; both cities snap to cell 1 (900 residents)
        placed = cities.place(w, g, [("A", 0, 0, point), ("B", 0, 0, point)])
        self.assertEqual(placed["A"], (1, "wikidata_near"), "the bigger city chooses first")
        self.assertEqual(placed["B"], (0, "wikidata_near+moved"), "the free land hex nearest to the point")
        self.assertEqual(cities.banner_position(g, 0, point)[2], "wikidata")

    def test_footprint_majority(self):
        w = self.world()
        feet = cities.footprints(w, {"A": ["021001"], "B": ["021002", "021003"]})
        self.assertEqual(feet, {"A": {0, 1, 2}, "B": {3, 4, 5, 6}})


class StatesTest(unittest.TestCase):
    published = {"population": {"022": 900}, "sbs": {"Trento": {"value_added": 1_234_000}}}

    def test_published_population_and_gold(self):
        e = states.province_economy(COMUNI, YEARS, "022", self.published, "Trento")
        self.assertEqual(e["population"], e["population_published"])
        self.assertEqual(e["gdp"], 1_234_000)
        self.assertEqual(e["yields"]["gold"], 1_234_000)
        self.assertIsNone(e["gdp_comuni"], "the province's only municipality is suppressed")
        self.assertEqual(e["gdp_suppressed"], ["022001"])

    def test_mismatches_fail_loudly(self):
        with self.assertRaises(ValueError):
            states.province_economy(COMUNI, YEARS, "022", {**self.published, "population": {"022": 901}}, "Trento")
        with self.assertRaises(KeyError):
            states.province_economy(COMUNI, YEARS, "022", self.published, "Trento/Trient")

    def run_check(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "states.json").write_text(json.dumps(rows))
            (d / "world.json").write_text(json.dumps({"counties": [{"geoid": "021001", "name": "A"},
                                                                     {"geoid": "021002", "name": "B"}]}))
            return states.check(d)

    def test_gold_gap_criterion(self):
        row = {"abbr": "BZ", "fips": "021", "population": 10, "population_published": 10,
               "gdp": 1_000_900, "gdp_comuni": 1_000_000, "gdp_suppressed": []}
        self.assertEqual({lv for lv, _ in self.run_check([row])}, {"PASS"}, "900 € ≤ 2 × 500 € of rounding")
        self.assertIn("FAIL", {lv for lv, _ in self.run_check([{**row, "gdp": 1_001_100}])})
        lines = self.run_check([{**row, "gdp": 5_000_000, "gdp_suppressed": ["021002"]}])
        self.assertTrue(any(lv == "PASS" and "021002 B" in m for lv, m in lines), lines)
        lines = self.run_check([{**row, "gdp": 900_000, "gdp_suppressed": ["021002"]}])
        self.assertIn("FAIL", {lv for lv, _ in lines}, "a suppressed municipality cannot explain a negative gap")
        self.assertIn("FAIL", {lv for lv, _ in self.run_check([{**row, "population_published": 11}])})

    def test_missing_file_is_a_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual([lv for lv, _ in states.check(Path(tmp))], ["NOTE"])
            self.assertEqual([lv for lv, _ in cities.check(Path(tmp))], ["NOTE"])


class CitizensTest(unittest.TestCase):
    def test_age_row(self):
        bands = citizens.age_bands([COMUNI["021001"], COMUNI["022001"]])
        r = citizens.row(bands, "age")
        self.assertEqual(r["counts"], {"child": 780 + 260 + 135 + 45, "young": 1040 + 180, "midlife": 2340 + 405,
                                       "elder": 780 + 135})
        self.assertEqual(r["total"], 6100)
        self.assertEqual(sum(r["figures"].values()), citizens.FIGURES["age"])
        self.assertEqual(list(r["figures"]), ["child", "young", "midlife", "elder"])
        self.assertIsNone(r["median"])

    def test_rows_without_a_source_are_null(self):
        bands = citizens.age_bands([COMUNI["021002"]])
        full = citizens.full_row(bands, None, True)
        for name in ("workforce", "commute", "education", "nativity"):
            self.assertIsNone(full[name], name)
        self.assertIsNone(citizens.full_row(None, None, True))

    def test_specialists_against_the_regions(self):
        nat = citizens.full_row(citizens.age_bands(list(COMUNI.values())), None, True)
        old = rec("021009", "0401", pop=(100, 1000), bands={"0_14": 10, "15_17": 10, "18_34": 30, "35_64": 150,
                                                             "65_plus": 800})
        r = citizens.full_row(citizens.age_bands([old]), nat, True)
        self.assertTrue(r["specialists"])
        self.assertEqual(r["specialists"][0]["key"], "elder")
        self.assertEqual(sum(r["age"]["figures"].values()), 10)


class VeniceCheckTest(unittest.TestCase):
    """cities._venice_check on a 3×3 world: cell 4 is an island of Venezia, one neighbour its populous mainland."""

    def world(self):
        g = HexGrid(1.5, 3, 3)
        mainland = g.neighbours(4)[0]
        owner = [-1] * 9
        county = [-1] * 9
        pop = [0] * 9
        for c, p in ((4, 10), (mainland, 100)):
            owner[c], county[c], pop[c] = 0, 0, p
        return {"grid": g.to_dict(), "owner": owner, "county": county, "pop": pop,
                "counties": [{"geoid": "027042", "name": "Venezia"}]}, mainland

    def test_island_passes_mainland_fails(self):
        w, mainland = self.world()
        city = {"name": "Venezia", "centre": "027042"}
        [(lv, msg)] = cities._venice_check([{**city, "cell": 4}], w)
        self.assertEqual(lv, "PASS", msg)
        [(lv, msg)] = cities._venice_check([{**city, "cell": mainland}], w)
        self.assertEqual(lv, "FAIL", msg)

    def test_no_venice_is_a_note(self):
        w, _ = self.world()
        self.assertEqual(cities._venice_check([{"name": "X", "centre": "021001", "cell": 4}], w)[0][0], "NOTE")


class BuiltDataTest(unittest.TestCase):
    """The Phase 2 closing criteria on the files the pipeline built (skipped when they are missing)."""

    def test_checks_have_no_fail(self):
        for name, mod in (("cities.json", cities), ("states.json", states), ("citizens.json", citizens)):
            with self.subTest(name):
                if not (WEB_DATA / name).exists():
                    self.skipTest(f"{name} not built")
                lines = mod.check(WEB_DATA)
                self.assertEqual([m for lv, m in lines if lv == "FAIL"], [])
                self.assertTrue(any(lv == "PASS" for lv, _ in lines))


if __name__ == "__main__":
    unittest.main()
