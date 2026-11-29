"""districts builder: location quotients, the district rule at its thresholds, specialities and badges, the tourism
metric, the catalogue against the ATECO classification, check(); and the two sources it reads (tourism, ATECO)."""

import json
import tempfile
import unittest
from pathlib import Path

from pipeline.build import districts as D
from pipeline.core.paths import INTERIM, WEB_DATA
from pipeline.sources import istat_ateco, istat_tourism

SECTION_OF = {"05": "B", "06": "B", "15": "C", "28": "C", "30": "C", "50": "H", "51": "H", "55": "I", "56": "I"}


def rec(total, sections=None, divisions=None, groups=None):
    return {"total": total, "sections": sections or {}, "divisions": divisions or {}, "groups": groups or {}}


def asia():
    """Italy of 1,000,000 persons employed: manufacturing 20%, tanning 0.2%, footwear 0.4%, hotels and restaurants
    6%, hotels 1%, water transport 0.1%. City A = 001 + 002 (100,000), B = 003 (50,000)."""
    italy = rec(1_000_000, {"C": 200_000, "I": 60_000},
                {"15": 6_000, "55": 12_000, "56": 48_000, "50": 1_000, "05": 100, "06": 200},
                {"151": 2_000, "152": 4_000, "551": 10_000, "501": 500, "503": 500})
    comuni = {
        # A: manufacturing 30,000 (LQ 1.5), tanning 6,000 (LQ 30)
        "001": rec(80_000, {"C": 28_000}, {"15": 6_500}, {"151": 6_000, "152": 500}),
        "002": rec(20_000, {"C": 2_000, "I": 1_000}, {"56": 1_000}),
        # B: average manufacturing (LQ 1.0), footwear 1,200 (LQ 6, 2.4% of jobs) and 1,000 hotel jobs (LQ 2)
        "003": rec(50_000, {"C": 10_000, "I": 4_000}, {"15": 1_200, "55": 1_000, "56": 3_000, "50": 600},
                   {"152": 1_200, "551": 1_000, "503": 600}),
    }
    return {"year": 2024, "comuni": comuni, "italy": italy}


def catalog():
    """The real catalogue with the Industrial zone's specialities expanded on the synthetic classification."""
    out = []
    for d in D.CATALOG:
        e = dict(d)
        if d["sub_all_groups"]:
            e["sub"] = D.expand_groups(d["naics"], ["151", "152", "281", "551"], SECTION_OF)
        out.append(e)
    return out


class LqTest(unittest.TestCase):
    def test_lq(self):
        self.assertAlmostEqual(D.lq(20_000, 100_000, 80_000, 1_000_000), 2.5)
        self.assertAlmostEqual(D.lq(10, 100, 10, 100), 1.0)
        self.assertIsNone(D.lq(None, 100_000, 80_000, 1_000_000))
        self.assertIsNone(D.lq(5, 0, 80_000, 1_000_000))
        self.assertIsNone(D.lq(5, 100, 0, 1_000_000))

    def test_excess(self):
        self.assertEqual(D.excess(1000, 0.8), 0)
        self.assertEqual(D.excess(1000, 1.0), 0)
        self.assertAlmostEqual(D.excess(1000, 4), 750)

    def test_metrics_sum_members_and_absent_is_zero(self):
        m = D.Metrics(asia())
        self.assertEqual(m.total(["001", "002"]), {"emp": 100_000, "known": 2})
        self.assertIsNone(m.total(["999"])["emp"])
        self.assertEqual(m.industry(["C"], ["001", "002"])["emp"], 30_000)
        self.assertEqual(m.industry(["151"], ["002"]), {"emp": 0, "suppressed": 0})
        self.assertEqual(m.us(["55", "56"]), 60_000)

    def test_level_and_containment(self):
        self.assertEqual([D.level(c) for c in ("C", "15", "151")], ["sections", "divisions", "groups"])
        with self.assertRaises(ValueError):
            D.level("1511")
        self.assertTrue(D.contains("C", "151", SECTION_OF))
        self.assertTrue(D.contains("15", "151", SECTION_OF))
        self.assertFalse(D.contains("15", "C", SECTION_OF))
        self.assertFalse(D.contains("C", "551", SECTION_OF))
        self.assertEqual(D.expand_groups(["C", "05"], ["052", "151", "152", "551"], {**SECTION_OF, "05": "B"}),
                         ["052", "151", "152"])


class RuleTest(unittest.TestCase):
    def setUp(self):
        self.m = D.Metrics(asia())
        self.cat = catalog()

    def ids(self, ds):
        return [d["id"] for d in ds]

    def test_broad_district_with_speciality(self):
        ds = D.evaluate(self.m, ["001", "002"], 100_000, catalog=self.cat)
        iz = next(d for d in ds if d["id"] == "industrial_zone")
        self.assertEqual((iz["via"], iz["sub"], iz["lq"], iz["emp"]), ("broad", "151", 1.5, 30_000))
        self.assertEqual((iz["suppressed"], iz["lower_bound"]), (0, False))

    def test_specialty_district(self):
        ds = D.evaluate(self.m, ["003"], 50_000, wet=False, catalog=self.cat)
        iz = next(d for d in ds if d["id"] == "industrial_zone")
        self.assertEqual((iz["via"], iz["sub"]), ("specialty", "152"))
        self.assertLess(iz["lq"], D.MIN_LQ)

    def test_specialty_needs_min_jobs(self):
        a = asia()
        a["comuni"]["003"]["groups"]["152"] = D.MIN_JOBS - 1
        ds = D.evaluate(D.Metrics(a), ["003"], 50_000, wet=False, catalog=self.cat)
        self.assertNotIn("industrial_zone", self.ids(ds))

    def test_broad_threshold_exactly(self):
        # One municipality of 100,000 with I at exactly LQ 1.25 (7,500 of 6%) passes; one person less does not
        for emp, passes in ((7_500, True), (7_499, False)):
            a = asia()
            a["comuni"]["004"] = rec(100_000, {"I": emp}, {"56": emp})
            ds = D.evaluate(D.Metrics(a), ["004"], 100_000, wet=False, catalog=self.cat)
            self.assertEqual("tourist_district" in self.ids(ds), passes, emp)

    def test_small_city_passes_by_share(self):
        # 20,000 persons employed: 300 hotel jobs are 1.5% (>= MIN_SHARE) although under MIN_JOBS
        a = asia()
        a["comuni"]["005"] = rec(20_000, {"I": 1_800}, {"55": 300, "56": 1_500}, {"551": 300})
        ds = D.evaluate(D.Metrics(a), ["005"], 20_000, wet=False, catalog=self.cat)
        t = next(d for d in ds if d["id"] == "tourist_district")
        self.assertEqual((t["via"], t["sub"]), ("broad", None))  # 300 < MIN_JOBS: no speciality

    def test_floor_of_persons_employed(self):
        # 2,000 persons employed: hotels and restaurants pass LQ and share at 249 and at 250; the floor decides
        self.assertEqual(D.MIN_DISTRICT_JOBS, 250)
        for emp, passes in ((249, False), (250, True)):
            a = asia()
            a["comuni"]["007"] = rec(2_000, {"I": emp}, {"56": emp})
            ds = D.evaluate(D.Metrics(a), ["007"], 2_000, wet=False, catalog=self.cat)
            self.assertEqual("tourist_district" in self.ids(ds), passes, emp)

    def test_floor_is_for_cities_only(self):
        # A municipality of 1,000 persons employed with 150 in hotels and restaurants keeps its district
        a = asia()
        a["comuni"]["009"] = rec(1_000, {"I": 150}, {"56": 150})
        m = D.Metrics(a)
        self.assertIn("tourist_district", self.ids(D.evaluate(m, ["009"], 1_000, True, self.cat, floor=0)))
        self.assertNotIn("tourist_district", self.ids(D.evaluate(m, ["009"], 1_000, True, self.cat)))

    def test_floor_leaves_badge_logic_alone(self):
        # A city whose only sub-floor district is not its strongest keeps the same badge district
        a = asia()
        a["comuni"]["008"] = rec(2_000, {"C": 1_000, "I": 249}, {"15": 500, "56": 249}, {"151": 0})
        a2 = asia()
        a2["comuni"]["008"] = rec(2_000, {"C": 1_000, "I": 250}, {"15": 500, "56": 250}, {"151": 0})
        b1 = D.badge_for(D.badge_district(D.evaluate(D.Metrics(a), ["008"], 2_000, wet=False, catalog=self.cat)))
        ds2 = D.evaluate(D.Metrics(a2), ["008"], 2_000, wet=False, catalog=self.cat)
        b2 = D.badge_for(D.badge_district(ds2))
        self.assertEqual(self.ids(ds2), ["industrial_zone", "tourist_district"])
        self.assertEqual(b1, b2)
        self.assertEqual(b1["district"], "industrial_zone")

    def test_harbor_needs_water(self):
        a = asia()
        a["comuni"]["003"]["divisions"]["50"] = 1_000
        a["comuni"]["003"]["groups"]["503"] = 1_000
        m = D.Metrics(a)
        self.assertIn("harbor", self.ids(D.evaluate(m, ["003"], 50_000, wet=True, catalog=self.cat)))
        self.assertNotIn("harbor", self.ids(D.evaluate(m, ["003"], 50_000, wet=False, catalog=self.cat)))

    def test_ranked_by_strength_and_capped(self):
        ds = D.evaluate(self.m, ["001", "002", "003"], 150_000, catalog=self.cat)
        self.assertEqual([d["strength"] for d in ds], sorted((d["strength"] for d in ds), reverse=True))
        self.assertLessEqual(len(ds), D.MAX_PER_CITY)

    def test_entertainment_and_tourism_do_not_share_hotels(self):
        ent, tour = D.BY_ID["entertainment_complex"], D.BY_ID["tourist_district"]
        self.assertFalse(any(D.contains(a, b, SECTION_OF) or D.contains(b, a, SECTION_OF)
                             for a in ent["naics"] for b in tour["naics"]))
        self.assertIn("55", tour["naics"])


class SpecialityTest(unittest.TestCase):
    def test_highest_lq_wins_then_persons_employed_then_code(self):
        subs = [("152", 22.1, 4047, 3864, False), ("323", 30.0, 1000, 967, False), ("325", 17.0, 2969, 2794, False)]
        self.assertEqual(D.pick_speciality(subs)[0], "323")
        tie = [("152", 5.0, 1000, 800, False), ("151", 5.0, 2000, 1600, False), ("150", 5.0, 2000, 1600, False)]
        self.assertEqual(D.pick_speciality(tie)[0], "150")
        self.assertIsNone(D.pick_speciality([]))

    def test_highest_lq_names_the_sub_but_ranking_keeps_the_original_strength(self):
        # City of 100,000: footwear 7,000 (LQ 17.5, 6,600 above the norm) and tanning 4,000 (LQ 20, 3,800 above it)
        a = asia()
        a["comuni"]["006"] = rec(100_000, {"C": 20_000}, {"15": 11_000}, {"151": 4_000, "152": 7_000})
        ds = D.evaluate(D.Metrics(a), ["006"], 100_000, wet=False, catalog=catalog())
        iz = next(d for d in ds if d["id"] == "industrial_zone")
        self.assertEqual((iz["via"], iz["sub"], iz["sub_lq"], iz["sub_emp"]), ("specialty", "151", 20.0, 4000))
        self.assertEqual(iz["strength"], 6600)

    def test_italian_numbers(self):
        self.assertEqual((D.it_num(18845824), D.it_num(1.25), D.it_num(29.78, 1), D.it_pct(0.005), D.it_pct(0.01)),
                         ("18.845.824", "1,25", "29,8", "0,5%", "1%"))
        self.assertIn("almeno 1,25 e sono almeno 1.000 o l'1%", D.RULE_TEXT)
        self.assertNotRegex(D.RULE_TEXT, r"\d,\d{3}\b|\d\.\d{1,2}\b")


class BadgeTest(unittest.TestCase):
    def test_label_from_speciality_or_generic(self):
        best = {"id": "industrial_zone", "lq": 2.7, "sub": "151", "sub_lq": 29.8, "lower_bound": False}
        b = D.badge_for(best, {"151": "Preparazione e concia del cuoio"})
        self.assertEqual((b["label"], b["district"], b["basis"], b["sub"]), ("Città della concia", "industrial_zone",
                                                                             "asia", "151"))
        self.assertEqual(b["text"], "Preparazione e concia del cuoio: 29,8× la quota italiana di addetti")
        self.assertFalse(b["nickname_missing"])
        self.assertEqual(D.badge_for(dict(best, sub_lq=2.9))["label"], "Città delle fabbriche")
        self.assertEqual(D.badge_for(dict(best, sub=None, sub_lq=None))["label"], "Città delle fabbriche")
        self.assertIsNone(D.badge_for(None))

    def test_missing_nickname_is_flagged(self):
        b = D.badge_for({"id": "industrial_zone", "lq": 2.0, "sub": "999", "sub_lq": 9.0})
        self.assertEqual(b["label"], "Città delle fabbriche")
        self.assertTrue(b["nickname_missing"])

    def test_extreme_district_names_the_badge(self):
        ds = [{"id": "industrial_zone", "lq": 1.6, "share": 0.13, "strength": 13245},
              {"id": "tourist_district", "lq": 7.0, "share": 0.047, "strength": 11693},
              {"id": "aqueduct", "lq": 3.0, "share": 0.028, "strength": 5730}]
        self.assertEqual(D.badge_district(ds)["id"], "tourist_district")
        ds[1]["share"] = 0.02  # extreme but small: the strongest district stays
        self.assertEqual(D.badge_district(ds)["id"], "industrial_zone")
        self.assertIsNone(D.badge_district([]))

    def test_one_vocabulary_of_nicknames(self):
        labels = [d["badge"]["label"] for d in D.CATALOG] + list(D.NICKNAMES.values())
        labels += [v for d in D.CATALOG for v in d["badge"]["labels"].values()]
        for label in labels:
            self.assertTrue(label.startswith("Città "), label)
        self.assertEqual(len({d["badge"]["label"] for d in D.CATALOG}), len(D.CATALOG))


class TourismTest(unittest.TestCase):
    def test_metric_with_a_missing_member(self):
        tour = {"001": {"arrivals": 100, "nights": 400}, "002": {"arrivals": 50, "nights": 200}}
        t = D.tourism_metric(["001", "002", "003"], tour, {"001": 10, "002": 10, "003": 10})
        self.assertEqual((t["nights"], t["arrivals"], t["nights_per_resident"]), (600, 150, 20.0))
        self.assertEqual((t["members"], t["missing"], t["lower_bound"]), ([2, 3], ["003"], True))
        t = D.tourism_metric(["001"], tour, {"001": 10})
        self.assertFalse(t["lower_bound"])
        t = D.tourism_metric(["003"], tour, {"003": 10})
        self.assertIsNone(t["nights_per_resident"])  # unknown, not 0
        self.assertTrue(t["lower_bound"])

    def test_old_codes_are_carried_to_2026(self):
        rows = {"024046": {"arrivals": 10, "nights": 30}, "024128": {"arrivals": 5, "nights": 7},
                "021001": {"arrivals": 1, "nights": 2}}
        out = D.tourism_by_comune(rows, {"024046": "024128"}, {"024128", "021001"})
        self.assertEqual(out, {"024128": {"arrivals": 15, "nights": 37}, "021001": {"arrivals": 1, "nights": 2}})
        with self.assertRaises(KeyError):
            D.tourism_by_comune({"099999": {"arrivals": 1, "nights": 1}}, {}, {"021001"})


TOURISM_ROWS = [
    {"A": "IT: Arrivi e presenze ..."},
    {"A": "", "I": "Arrivi / Arrivals", "R": "Presenze / Nights spent"},
    {"H": "flags", "I": "Totale esercizi / \nTotal", "L": "Esercizi alberghieri / \nHotels",
     "R": "Totale esercizi / \nTotal", "U": "Esercizi alberghieri / \nHotels"},
    {"A": "Anno / Year", "G": "Cod. Istat", "I": "Residenti", "J": "Non residenti", "K": "Totale / Totals",
     "L": "Residenti", "M": "Non residenti", "N": "Totale / Totals", "R": "Residenti", "S": "Non residenti",
     "T": "Totale / Totals", "U": "Residenti", "V": "Non residenti", "W": "Totale / Totals"},
    {"A": "2025", "G": "021001", "H": "(f)", "K": "20529", "N": "(*)", "T": "97192", "W": "(*)"},
    {"A": "2025", "G": "022001", "H": "(f)", "K": "-", "N": "-", "T": "-", "W": "-"},
    {"A": "2025", "G": "001001", "H": "(f)", "K": "5", "T": "9"},
    {"A": "2024", "G": "021001", "H": "", "K": "1", "T": "2"},
    {"A": "L'assenza di un comune indica ..."},
    {"A": "(f) Dal 2025 i dati includono gli affitti privati /"},
    {"A": "From 2025, data include ..."},
]


class TourismSourceTest(unittest.TestCase):
    def test_parse(self):
        out = istat_tourism.parse(TOURISM_ROWS, year=2025)
        self.assertEqual(out["comuni"], {"021001": {"arrivals": 20529, "nights": 97192, "flag": "(f)"},
                                         "022001": {"arrivals": 0, "nights": 0, "flag": "(f)"}})
        self.assertEqual(out["years"], [2024, 2025])
        self.assertEqual(out["flags"], {"(f)": "Dal 2025 i dati includono gli affitti privati"})

    def test_year_must_be_the_latest(self):
        with self.assertRaises(ValueError):
            istat_tourism.parse(TOURISM_ROWS, year=2024)

    def test_hidden_total_is_refused(self):
        rows = [dict(r) for r in TOURISM_ROWS]
        rows[4]["T"] = "(*)"
        with self.assertRaises(ValueError):
            istat_tourism.parse(rows, year=2025)

    def test_counts(self):
        self.assertEqual((istat_tourism.count("12"), istat_tourism.count("-"), istat_tourism.count("(*)")),
                         (12, 0, None))


class AtecoSourceTest(unittest.TestCase):
    def test_parse(self):
        rows = [{"A": "Codice\nAteco 2007", "B": "Titolo"}, {"A": "C", "B": "ATTIVITÀ MANIFATTURIERE"},
                {"A": "15", "B": "FABBRICAZIONE DI ARTICOLI IN PELLE"}, {"A": "15.1", "B": "PREPARAZIONE E CONCIA"},
                {"A": "15.11", "B": "Preparazione e concia del cuoio"}, {"A": "15.11.00", "B": "Concia"}]
        out = istat_ateco.parse(rows)
        self.assertEqual(out["groups"], {"151": "PREPARAZIONE E CONCIA"})
        self.assertEqual(out["subcategories"], {"151100": "Concia"})
        self.assertEqual(out["section_of"], {"15": "C"})
        self.assertEqual(istat_ateco.sentence_case("FABBRICAZIONE DI CALZATURE"), "Fabbricazione di calzature")
        with self.assertRaises(ValueError):
            istat_ateco.parse(rows + [{"A": "15.1", "B": "again"}])


@unittest.skipUnless((INTERIM / "istat_ateco.json").exists(), "istat_ateco not processed")
class CatalogTest(unittest.TestCase):
    """The catalogue against the real ATECO 2007 classification."""

    @classmethod
    def setUpClass(cls):
        cls.ateco = json.loads((INTERIM / "istat_ateco.json").read_text())["data"]

    def test_codes_exist(self):
        for d in D.CATALOG:
            for code in d["naics"] + d["sub"] + list(d["badge"]["labels"]):
                self.assertIn(code, self.ateco[D.level(code)], f"{d['id']} {code}")
        for code in D.NICKNAMES:
            self.assertIn(code, self.ateco["groups"], code)
            self.assertIn(self.ateco["section_of"][code[:2]], ("B", "C"), code)

    def test_specialities_inside_their_district(self):
        for d in D.CATALOG:
            for s in d["sub"]:
                self.assertTrue(any(D.contains(c, s, self.ateco["section_of"]) for c in d["naics"]), f"{d['id']} {s}")

    def test_no_code_in_two_districts_unless_intended(self):
        self.assertEqual(D.catalog_overlaps(D.CATALOG, self.ateco["section_of"]), D.INTENDED_OVERLAPS)


class CheckTest(unittest.TestCase):
    def doc(self):
        m = D.Metrics(asia())
        ds = D.evaluate(m, ["001", "002"], 100_000, catalog=catalog())
        tm = D.tourism_metric(["001", "002"], {"001": {"arrivals": 1, "nights": 5}}, {"001": 1, "002": 1})
        cat = [dict(d, sub={s: s for s in d["sub"]}) for d in D.CATALOG]
        codes = {c for d in catalog() for c in d["naics"] + d["sub"]}
        return {"version": 1, "vintage": "v", "year": 2024, "sources": ["istat_asia"], "rule": {"text": D.RULE_TEXT},
                "catalog": cat, "industries": {c: {"title": "t", "us_emp": 1} for c in codes},
                "national": {"emp": 1_000_000, "avg_pay": None},
                "cities": {"A": {"emp": 100_000, "avg_pay": None, "counties": [2, 2],
                                 "top": [{"naics": "151", "emp": 6000, "lq": 30.0}],
                                 "districts": ds, "badge": D.badge_for(ds[0]), "tourism": tm,
                                 "lq_codes": {"151": [6000, 30.0]}},
                           "B": None},
                "counties": {}}

    def run_check(self, doc, cities=None):
        with tempfile.TemporaryDirectory() as tmp:
            if doc is not None:
                (Path(tmp) / "districts.json").write_text(json.dumps(doc))
            if cities is not None:
                (Path(tmp) / "cities.json").write_text(json.dumps(cities))
            return D.check(Path(tmp))

    def test_missing_file_is_a_note(self):
        self.assertEqual([lv for lv, _ in self.run_check(None)], ["NOTE"])

    def test_valid(self):
        lines = self.run_check(self.doc(), [{"id": "A", "name": "Arzignano"}, {"id": "B", "name": "B"}])
        self.assertFalse([m for lv, m in lines if lv == "FAIL"], lines)
        self.assertIn("PASS", [lv for lv, m in lines if "Arzignano" in m])

    def test_plausibility_miss_is_a_warn_not_a_fail(self):
        doc = self.doc()
        for d in doc["cities"]["A"]["districts"]:
            d["sub"] = "152"
        lines = self.run_check(doc, [{"id": "A", "name": "Arzignano"}, {"id": "B", "name": "B"}])
        self.assertIn("WARN", [lv for lv, m in lines if "Arzignano" in m])
        self.assertFalse([m for lv, m in lines if lv == "FAIL"])

    def test_violations(self):
        cases = {
            "badge": lambda d: d["cities"]["A"].update(badge=None),
            "badge district": lambda d: d["cities"]["A"]["badge"].update(district="spaceport"),
            "lower_bound": lambda d: d["cities"]["A"]["districts"][0].update(lower_bound=False, suppressed=3),
            "unknown": lambda d: d["cities"]["A"]["districts"].append({"id": "spaceport", "emp": 1}),
            "catalog": lambda d: d["catalog"].pop(),
            "top": lambda d: d["cities"]["A"]["top"].append({"naics": "9999"}),
            "title": lambda d: d["industries"].pop("151"),
            "tourism": lambda d: d["cities"]["A"]["tourism"].update(lower_bound=False),
        }
        for what, change in cases.items():
            d = self.doc()
            change(d)
            with self.subTest(what=what):
                self.assertTrue(any(lv == "FAIL" for lv, _ in self.run_check(d)), what)
        self.assertTrue(any(lv == "FAIL" for lv, _ in self.run_check(self.doc(), [{"id": "A"}, {"id": "C"}])))


@unittest.skipUnless((WEB_DATA / "districts.json").exists(), "districts.json not built")
class BuiltDataTest(unittest.TestCase):
    def test_check_has_no_fail(self):
        lines = D.check(WEB_DATA)
        self.assertFalse([m for lv, m in lines if lv == "FAIL"], lines)


if __name__ == "__main__":
    unittest.main()
