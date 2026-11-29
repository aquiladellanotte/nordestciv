"""resources builder (power plants): capacity parsing, the type rule, the JRC proximity match, the summary, the
provinces' energy, and its check()."""

import json
import tempfile
import unittest
from pathlib import Path

from pipeline.build import resources as res
from pipeline.build import states
from pipeline.core.paths import WEB_DATA
from pipeline.sources import jrc_ppdb


class PowerTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(res.parse_mw("12 MW"), 12.0)
        self.assertEqual(res.parse_mw("12.5MW"), 12.5)
        self.assertAlmostEqual(res.parse_mw("800 kW"), 0.8)
        self.assertAlmostEqual(res.parse_mw("800 KW"), 0.8)
        self.assertEqual(res.parse_mw("1 GW"), 1000.0)
        self.assertEqual(res.parse_mw("5 MWp"), 5.0)
        self.assertAlmostEqual(res.parse_mw("636,72 kWp"), 0.63672)

    def test_comma_is_a_decimal_separator(self):
        self.assertAlmostEqual(res.parse_mw("10,935 MW"), 10.935)

    def test_several_values_are_summed(self):
        self.assertEqual(res.parse_mw("12 MW;3 MW"), 15.0)
        self.assertAlmostEqual(res.parse_mw("12 MW; 500 kW"), 12.5)
        self.assertIsNone(res.parse_mw("12 MW;yes"))

    def test_no_capacity(self):
        for text in ("yes", "no", "small_installation", "0,552", "12", "7.3 WM", "", None):
            with self.subTest(text):
                self.assertIsNone(res.parse_mw(text))


class TypeTest(unittest.TestCase):
    def test_first_known_source_wins(self):
        self.assertEqual(res.plant_type({"plant:source": "coal;waste;gas;hydrogen"}), "coal_plant")
        self.assertEqual(res.plant_type({"plant:source": "gas;geothermal"}), "gas_plant")
        self.assertEqual(res.plant_type({"plant:source": "livestock_waste;biomass"}), "biomass")
        self.assertEqual(res.plant_type({"plant:source": "biogas"}), "biomass")
        self.assertEqual(res.plant_type({"plant:source": "waste"}), "waste")
        self.assertEqual(res.plant_type({"plant:source": "hydrogen"}), None)

    def test_pumped_storage_and_method_fallback(self):
        self.assertEqual(res.plant_type({"plant:source": "hydro", "plant:method": "water-pumped-storage"}),
                         "pumped_storage")
        self.assertEqual(res.plant_type({"plant:source": "hydro", "plant:method": "run-of-the-river"}), "hydro")
        self.assertEqual(res.plant_type({"plant:method": "photovoltaic"}), "solar")
        self.assertIsNone(res.plant_type({}))

    def test_every_type_has_the_osm_wording(self):
        for t in res.TYPES:
            self.assertIn("potenza indicata in OpenStreetMap", t["description"])
            self.assertEqual(t["unit"], "MW")
            self.assertEqual(t["category"], "energy")
        self.assertTrue(set(res.SOURCE_TYPE.values()) | set(res.METHOD_TYPE.values()) <= set(res.RANK))


class MatchTest(unittest.TestCase):
    def test_nearest_same_type_pairs_within_the_distance(self):
        osm = [{"type": "hydro", "lon": 11.0, "lat": 46.0}, {"type": "hydro", "lon": 11.01, "lat": 46.0},
               {"type": "gas_plant", "lon": 12.0, "lat": 45.5}, {"type": "solar", "lon": 12.0, "lat": 45.0}]
        jrc = [{"type": "hydro", "lon": 11.011, "lat": 46.0},  # 80 m from the second OSM plant
               {"type": "hydro", "lon": 11.0, "lat": 46.02},  # 2.2 km from the first
               {"type": "pumped_storage", "lon": 12.0, "lat": 45.5},  # same place, other type
               {"type": "solar", "lon": 12.0, "lat": 45.05}]  # 5.6 km away
        pairs = res.match_plants(osm, jrc)
        self.assertEqual(sorted((i, k) for i, k, _ in pairs), [(0, 1), (1, 0)])
        self.assertTrue(all(d <= res.MATCH_KM for _, _, d in pairs))

    def test_km(self):
        self.assertAlmostEqual(res._km((11.0, 46.0), (11.0, 46.1)), 11.12, places=1)


class JrcTest(unittest.TestCase):
    CSV = ("eic_p,eic_g,name_p,name_g,capacity_p,capacity_g,type_g,lat,lon,country,NUTS2,status_g\n"
           "P1,G1,ALFA,ALFA1,30,20,Hydro Pumped Storage,46.0,11.0,Italy,ITH1,COMMISSIONED\n"
           "P1,G2,ALFA,ALFA2,30,10,Hydro Water Reservoir,46.0,11.0,Italy,ITH1,\n"
           "P1,G3,ALFA,ALFA3,30,50,Hydro Water Reservoir,46.0,11.0,Italy,ITH1,DECOMMISSIONED\n"
           "P2,G4,BETA,BETA1,400,400,Fossil Gas,41.0,12.0,Italy,ITI4,COMMISSIONED\n")

    def test_units_summed_into_plants_inside_the_window(self):
        plants = jrc_ppdb.plants_of(self.CSV)
        self.assertEqual([p["id"] for p in plants], ["P1"])  # P2 is outside the window
        self.assertEqual(plants[0]["mw"], 30.0)  # the decommissioned unit is left out
        self.assertEqual(plants[0]["type"], "pumped_storage")


class SummaryTest(unittest.TestCase):
    def test_summary(self):
        types = [t for t in res.TYPES if t["id"] in ("hydro", "gas_plant")]
        items = [{"type": "hydro", "value": 12.4, "state": "BZ"}, {"type": "hydro", "value": 20, "state": "TN"},
                 {"type": "gas_plant", "value": 100, "state": "VE"}]
        s = res.summarize(items, types)
        self.assertEqual(s["national"]["hydro"], {"count": 2, "value": 32, "unit": "MW"})
        self.assertEqual(set(s["states"]), {"BZ", "TN", "VE"})
        self.assertEqual(set(s["states"]["VE"]), {"gas_plant"})


def good_doc():
    return {
        "version": 1, "sources": ["osm_infrastructure", "jrc_ppdb"], "license": res.OSM_LICENSE,
        "types": [res.TYPES[res.RANK["hydro"]]],
        "items": [{"type": "hydro", "name": "Centrale", "x": 1.0, "y": 1.0, "cell": 1, "value": 12.0, "detail": "d",
                   "state": "BZ", "cbsa": None}],
        "summary": {"note": "n", "national": {"hydro": {"count": 1, "value": 12, "unit": "MW"}},
                    "states": {"BZ": {"hydro": {"count": 1, "value": 12, "unit": "MW"}}}},
        "coverage": {"plants": 5, "without_capacity": 3, "below_threshold": 1, "without_type": 0, "mapped": 1},
        "crosscheck": {"min_mw": 10, "max_km": 3, "by_type": {"hydro": {"osm": 1, "jrc": 2, "matched": 1}}},
    }


class CheckTest(unittest.TestCase):
    def run_check(self, doc):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp)
            (web / "world.json").write_text(json.dumps({"owner": [-1, 0, -2], "states": [{"abbr": "BZ"}]}))
            if doc is not None:
                (web / "resources.json").write_text(json.dumps(doc))
            return res.check(web)

    def test_missing_file_is_a_note(self):
        self.assertEqual({lv for lv, _ in self.run_check(None)}, {"NOTE"})

    def test_good_file_passes(self):
        lines = self.run_check(good_doc())
        self.assertNotIn("FAIL", {lv for lv, _ in lines}, lines)
        self.assertTrue(any("JRC 2, matched 1" in m for _, m in lines))

    def test_violations_fail(self):
        def below(d):
            d["items"][0]["value"] = 9.5

        def water(d):
            d["items"][0]["cell"] = 0

        def foreign(d):
            d["items"][0]["cell"] = 2

        def no_license(d):
            d["license"] = ""

        def province(d):
            d["items"][0]["state"] = "XX"

        for change in (below, water, foreign, no_license, province):
            doc = good_doc()
            change(doc)
            with self.subTest(change.__name__):
                self.assertIn("FAIL", {lv for lv, _ in self.run_check(doc)})


class BuiltDataTest(unittest.TestCase):
    def test_check_has_no_fail(self):
        if not (WEB_DATA / "resources.json").exists():
            self.skipTest("resources.json not built")
        lines = res.check(WEB_DATA)
        self.assertEqual([m for lv, m in lines if lv == "FAIL"], [])
        self.assertTrue(any(lv == "PASS" for lv, _ in lines))

    def test_province_energy_matches_the_resources(self):
        sp, rp = WEB_DATA / "states.json", WEB_DATA / "resources.json"
        if not (sp.exists() and rp.exists()):
            self.skipTest("states.json or resources.json not built")
        items = json.loads(rp.read_text())["items"]
        for s in json.loads(sp.read_text()):
            with self.subTest(s["abbr"]):
                e = s["energy"]
                self.assertIsNotNone(e)
                want = sum(it["value"] for it in items if it["state"] == s["abbr"])
                self.assertLessEqual(abs(e["total"] - want), len(e["by_type"]))
                self.assertEqual(e["note"], states.ENERGY_NOTE)


if __name__ == "__main__":
    unittest.main()
