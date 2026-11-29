"""Phase 4: the three new sources (MEF IRPEF, ISTAT altimetry, ISPRA IdroGEO), the municipal lens formulas, the
merged-municipality rules, null handling, the spreading onto hexes and the counties.json aggregates."""

import math
import unittest

from pipeline.build import counties as K
from pipeline.build import lenses as L
from pipeline.sources import ispra_idrogeo, istat_altimetry, mef_irpef

# ------------------------------------------------------------------------------------------------ sources

MEF_HEADER = ("Anno di imposta;Codice catastale;Codice Istat Comune;Denominazione Comune;Sigla Provincia;Regione;"
              "Codice Istat Regione;Numero contribuenti;Reddito da fabbricati - Frequenza;"
              "Reddito complessivo - Frequenza;Reddito complessivo - Ammontare in euro; ")  # one field too many


def mef_lines(*rows):
    return [MEF_HEADER, *rows]


class MefIrpefTest(unittest.TestCase):
    def test_extra_header_field_spurious_row_and_other_regions(self):
        lines = mef_lines(
            "2024;A001;028001;ABANO TERME;PD;Veneto;05;15850;8183;15464;458689229",
            "2024;A004;098001;ABBADIA CERRETO;LO;Lombardia;03;210;97;201;4849913",  # another region
            "2024;0;0;0;0;Mancante/errata;0;5305;5;5125;59441143",  # the spurious row
            "2024;A005;021001;ALDINO;BZ;Trentino;04;1300;;1290;30000000",  # a hidden cell elsewhere is fine
        )
        out = mef_irpef.parse(lines)
        self.assertEqual(sorted(out), ["021001", "028001"])
        self.assertEqual(out["028001"], {"name": "ABANO TERME", "taxpayers": 15850, "income_declarants": 15464,
                                         "income_total": 458689229})

    def test_empty_taxpayers_or_income_raises(self):
        with self.assertRaises(ValueError):
            mef_irpef.parse(mef_lines("2024;A001;028001;ABANO TERME;PD;Veneto;05;;8183;15464;458689229"))
        with self.assertRaises(ValueError):
            mef_irpef.parse(mef_lines("2024;A001;028001;ABANO TERME;PD;Veneto;05;15850;8183;15464;"))

    def test_other_year_duplicate_and_short_row_raise(self):
        row = "2024;A001;028001;ABANO TERME;PD;Veneto;05;15850;8183;15464;458689229"
        for bad in ([row.replace("2024", "2023", 1)], [row, row], ["2024;A001;028001"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                mef_irpef.parse(mef_lines(*bad))


ALT_ROWS = [
    {"A": "DATI COMUNALI", "I": "DATI ALTIMETRICI ESPRESSI IN METRI S.L.M"},
    {"A": "COD_RIP", "B": "COD_REG", "E": "PRO_COM", "F": "COMUNE", "H": "AREA_KMQ", "I": "ALT MIN", "J": "ALT MAX",
     "L": "MEDIA", "M": "MEDIANA"},
    {"A": "1", "B": "1", "E": "1001", "F": "Agliè", "H": "13.1", "I": "279", "J": "525", "L": "348.7", "M": "338"},
    {"A": "2", "B": "4", "E": "21001", "F": "Aldino/Aldein", "H": "62.6882554843", "I": "508", "J": "2425",
     "L": "1437.17108", "M": "1454"},
    {"A": "2", "B": "5", "E": "27042", "F": "Venezia", "H": "415.9", "I": "-2", "J": "10", "L": "1.5", "M": "1"},
]


class AltimetryTest(unittest.TestCase):
    def test_numeric_code_padded_and_regions_kept(self):
        out = istat_altimetry.parse(ALT_ROWS)
        self.assertEqual(sorted(out), ["021001", "027042"], "001001 (Piemonte) is not in the regions")
        self.assertEqual(out["021001"]["mean"], 1437.2)
        self.assertEqual(out["021001"]["area_km2"], 62.6883)
        self.assertEqual(out["027042"]["min"], -2.0, "negative minimum kept")

    def test_missing_header_or_column_raises(self):
        with self.assertRaises(ValueError):
            istat_altimetry.parse(ALT_ROWS[2:])
        with self.assertRaises(ValueError):
            istat_altimetry.parse([{k: v for k, v in ALT_ROWS[1].items() if k != "L"}, ALT_ROWS[3]])


ISPRA_LINES = [
    '"cod_reg","cod_prov","pro_com","comune","pop_res011","pop_res021","pop_idr_p3","pop_idr_p2","popfr_p3p4"',
    '"4","21","21001","Aldino/Aldein","1650","1660","-1","12","3"',
    '"3","15","15146","Milano","1242123","1371498","10","20","0"',
    '"5","28","28098","Vighizzolo d\'Este","900","880","0","-1","0"',
]


class IdroGeoTest(unittest.TestCase):
    def test_padding_minus_one_and_regions(self):
        out = ispra_idrogeo.parse(ISPRA_LINES)
        self.assertEqual(sorted(out), ["021001", "028098"])
        self.assertEqual(out["021001"], {"name": "Aldino/Aldein", "pop_2021": 1660, "landslide_p3p4": 3,
                                         "pop_2011": 1650, "flood_p2": 12})
        self.assertIsNone(out["028098"]["flood_p2"], "-1 = not available, never 0")

    def test_bad_values_raise(self):
        for bad in ('"5","28","28098","X","900","880","0","-3","0"', '"5","28","28098","X","900","880","0","1.5","0"'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ispra_idrogeo.parse([ISPRA_LINES[0], bad])


# ------------------------------------------------------------------------------------------------ municipal metrics

# Two current municipalities: 024128 (Sovizzo, merged in 2024 from 024044 and 024103) and 021001.
CROSSWALK = {"024044": "024128", "024103": "024128"}


def rec(pop19, pop25, b014, b65, va, pe, asia_total, asia_c, area):
    return {"population": {"2019": pop19, "2025": pop25}, "age_bands": {"0_14": b014, "65_plus": b65},
            "value_added": va, "sbs_persons_employed": pe, "asia": {"total": asia_total, "sections": {"C": asia_c}},
            "area_km2": area}


CM = {
    "021001": rec(1000, 900, 100, 250, 20_000_000, 400, 500.0, 100.0, 60.0),
    "024128": rec(7000, 7700, 1000, 1500, None, None, 2000.0, 0, 30.0),  # value added suppressed; no section C
}
IRPEF = {"021001": {"taxpayers": 700, "income_total": 17_500_000},
         "024128": {"taxpayers": 5000, "income_total": 125_000_000}}
ALT = {"021001": {"mean": 1400.0, "area_km2": 60.0},
       "024044": {"mean": 100.0, "area_km2": 10.0}, "024103": {"mean": 200.0, "area_km2": 30.0}}
ISPRA = {"021001": {"pop_2021": 1000, "landslide_p3p4": 50, "pop_2011": 950, "flood_p2": None},
         "024044": {"pop_2021": 1000, "landslide_p3p4": 10, "pop_2011": 900, "flood_p2": 90},
         "024103": {"pop_2021": 6000, "landslide_p3p4": 30, "pop_2011": 5100, "flood_p2": 510}}
TOUR = {"021001": {"nights": 45_000, "arrivals": 9000}}  # 024128 has no row: under the confidentiality threshold


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.m, self.merges = L.comune_metrics(CM, CROSSWALK, IRPEF, ALT, ISPRA, TOUR)

    def test_formulas(self):
        a = self.m["021001"]
        self.assertAlmostEqual(a["density"], 900 / 60)
        self.assertAlmostEqual(a["growth"], -0.1)
        self.assertAlmostEqual(a["old_age"], 250.0, msg="65+ ÷ 0-14 × 100")
        self.assertAlmostEqual(a["income"], 25_000)
        self.assertAlmostEqual(a["productivity"], 50_000, msg="value added ÷ persons employed of the same table")
        self.assertAlmostEqual(a["manufacturing"], 0.2)
        self.assertAlmostEqual(a["tourism"], 50.0)
        self.assertEqual(a["altitude"], 1400.0)
        self.assertAlmostEqual(a["landslide"], 0.05)

    def test_merged_municipality_sums_numerators_and_denominators(self):
        b = self.m["024128"]
        self.assertAlmostEqual(b["landslide"], 40 / 7000, msg="(10 + 30) ÷ (1000 + 6000), not the mean of the shares")
        self.assertAlmostEqual(b["flood"], 600 / 6000)
        self.assertAlmostEqual(b["altitude"], (100 * 10 + 200 * 30) / 40, msg="area-weighted mean of the merged ones")
        self.assertEqual(b["alt_area_km2"], 40.0)
        self.assertEqual(self.merges["istat_altimetry"], {"024128": ["024044", "024103"]})
        self.assertNotIn("mef_irpef", self.merges, "the IRPEF file is already on the 2026 codes")

    def test_nulls_stay_null(self):
        b, a = self.m["024128"], self.m["021001"]
        self.assertIsNone(b["productivity"], "suppressed value added: never reconstructed")
        self.assertIsNone(b["tourism"], "no row in the source: unknown, never 0")
        self.assertIsNone(b["nights"])
        self.assertIsNone(a["flood"], "-1 (not available) in the source")
        self.assertEqual(b["manufacturing"], 0, "an absent ASIA section is a true zero")

    def test_null_part_of_a_merger_makes_it_null(self):
        ispra = {**ISPRA, "024044": {**ISPRA["024044"], "landslide_p3p4": None}}
        m, _ = L.comune_metrics(CM, CROSSWALK, IRPEF, ALT, ispra, TOUR)
        self.assertIsNone(m["024128"]["landslide"])
        self.assertIsNone(m["024128"]["landslide_pop"])
        self.assertAlmostEqual(m["024128"]["flood"], 0.1, msg="only the field with the null part is null")

    def test_unknown_code_raises(self):
        with self.assertRaises(KeyError):
            L.comune_metrics(CM, CROSSWALK, {**IRPEF, "099999": IRPEF["021001"]}, ALT, ISPRA, TOUR)

    def test_tourism_of_merged_codes_adds_up(self):
        out = L.tourism_by_comune({"024044": {"nights": 10}, "024103": {"nights": 5}}, CROSSWALK, set(CM))
        self.assertEqual(out, {"024128": 15})


# ------------------------------------------------------------------------------------------------ spreading


class SpreadTest(unittest.TestCase):
    # Cell 0: all 7 samples in municipality 0; cell 1: 4 in 0, 3 in 1; cell 2: 6 in 1 and one off the regions;
    # cell 3 is not land of the regions. Municipality 0 has 11 samples in all, municipality 1 has 9.
    SAMPLES = [[0] * 7, [0, 0, 0, 0, 1, 1, 1], [1, 1, 1, 1, 1, 1, -1], []]
    PEOPLE = [1100, 1000]

    def parts(self):
        return L.hex_parts(self.SAMPLES, self.PEOPLE)

    def test_every_resident_counted_once(self):
        parts = self.parts()
        total = sum(p for ps in parts for _, p, _ in ps)
        self.assertAlmostEqual(total, 2100)
        self.assertAlmostEqual(dict((k, p) for k, p, _ in parts[1])[0], 1100 * 4 / 11)
        self.assertAlmostEqual(dict((k, p) for k, p, _ in parts[1])[1], 1000 * 3 / 9)
        self.assertEqual(parts[3], [])

    def test_density_conserves_population(self):
        area = 2.0
        d = L.density_values(self.parts(), self.SAMPLES, area)
        land = [sum(1 for k in s if k >= 0) / len(s) if s else 0 for s in self.SAMPLES]
        self.assertAlmostEqual(sum(v * area * f for v, f in zip(d, land) if v is not None), 2100)
        self.assertIsNone(d[3])

    def test_pure_hex_shows_the_municipal_value_and_mixed_hex_a_weighted_mean(self):
        parts = self.parts()
        people = L.spread(parts, [10.0, 20.0], "people")
        area = L.spread(parts, [10.0, 20.0], "area")
        self.assertEqual(people[0], 10.0)
        self.assertEqual(people[2], 20.0)
        p0, p1 = 1100 * 4 / 11, 1000 * 3 / 9
        self.assertAlmostEqual(people[1], (10 * p0 + 20 * p1) / (p0 + p1))
        self.assertAlmostEqual(area[1], (10 * 4 + 20 * 3) / 7, msg="area weights = samples in the hex")
        self.assertIsNone(people[3])

    def test_null_municipality_left_out(self):
        out = L.spread(self.parts(), [None, 20.0], "people")
        self.assertIsNone(out[0], "a hex wholly in a null municipality is null")
        self.assertEqual(out[1], 20.0, "the other municipality of a mixed hex still shows")

    def test_domains(self):
        vals = list(range(-50, 101))
        self.assertEqual(L.symmetric_domain([v / 1000 for v in vals]), [-0.097, 0.097])
        self.assertEqual(L.percentile_domain([0, 1, 10, 100, 1000, None], True), [1, 100])


# ------------------------------------------------------------------------------------------------ aggregates


class AggregateTest(unittest.TestCase):
    def setUp(self):
        self.m, _ = L.comune_metrics(CM, CROSSWALK, IRPEF, ALT, ISPRA, TOUR)

    def test_sums_not_means_of_ratios(self):
        a = K.aggregate(list(self.m.values()))
        self.assertEqual(a["population"], 8600)
        self.assertAlmostEqual(a["income"], (17_500_000 + 125_000_000) / 5700)
        self.assertAlmostEqual(a["old_age"], 100 * 1750 / 1100)
        self.assertAlmostEqual(a["growth"], 8600 / 8000 - 1)
        self.assertAlmostEqual(a["altitude"], (1400 * 60 + 175 * 40) / 100)
        self.assertAlmostEqual(a["landslide"], 90 / 8000)

    def test_null_member_and_tourism_lower_bound(self):
        a = K.aggregate(list(self.m.values()))
        self.assertIsNone(a["productivity"], "a suppressed member makes value added per person employed null")
        self.assertIsNone(a["flood"], "a member with no data makes the share null")
        self.assertTrue(a["tourism_lower_bound"])
        self.assertAlmostEqual(a["tourism"], 45_000 / 8600, msg="nights of members with a row ÷ all residents")
        pub = K.aggregate(list(self.m.values()), {"value_added": 30_000_000, "persons_employed": 600})
        self.assertAlmostEqual(pub["productivity"], 50_000, msg="published provincial totals include suppressed ones")

    def test_single_member_equals_the_municipality(self):
        a = K.aggregate([self.m["021001"]])
        for key in ("density", "growth", "old_age", "income", "productivity", "manufacturing", "tourism", "altitude",
                    "landslide"):
            self.assertTrue(math.isclose(a[key], self.m["021001"][key]), key)
        self.assertFalse(a["tourism_lower_bound"])


if __name__ == "__main__":
    unittest.main()
