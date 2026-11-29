"""wikidata_comuni: parsing a SPARQL JSON result (WKT points, duplicate items, several coordinates, missing labels and
coordinates) on a synthetic answer."""

import unittest

from pipeline.sources import wikidata_comuni as wd

ENTITY = "http://www.wikidata.org/entity/"


def row(qid, code, coord=None, comune=False, **labels):
    b = {"item": {"type": "uri", "value": ENTITY + qid}, "code": {"type": "literal", "value": code}}
    if coord is not None:
        b["coord"] = {"type": "literal", "value": coord}
    if comune:
        b["comune"] = {"type": "uri", "value": ENTITY + wd.COMUNE_OF_ITALY}
    for lang, v in labels.items():
        b[f"label_{lang}"] = {"type": "literal", "value": v, "xml:lang": lang}
    return b


def result(*rows):
    return {"head": {"vars": ["item", "code", "coord", "comune", "label_it", "label_de", "label_lld"]},
            "results": {"bindings": list(rows)}}


class PointTest(unittest.TestCase):
    def test_longitude_first(self):
        self.assertEqual(wd.parse_point("Point(12.331944444 45.439722222)"), (12.331944444, 45.439722222))
        self.assertEqual(wd.parse_point("POINT(11.35 46.49)"), (11.35, 46.49), "QLever writes POINT")

    def test_globe_prefix_and_bad_values(self):
        self.assertEqual(wd.parse_point("<http://www.wikidata.org/entity/Q2> Point(1.5 -2)"), (1.5, -2.0))
        self.assertIsNone(wd.parse_point("Point(200 45)"))
        self.assertIsNone(wd.parse_point("LINESTRING(1 2, 3 4)"))
        self.assertIsNone(wd.parse_point(""))


class TableTest(unittest.TestCase):
    def test_labels_and_missing(self):
        res = result(
            row("Q641", "027042", "Point(12.33 45.44)", True, it="Venezia", de="Venedig", lld="Unieja"),
            row("Q6526", "021008", "Point(11.35 46.49)", True, it="Bolzano", de="Bozen"),  # no Ladin label
            row("Q9", "023001", None, True, it="Senza coordinate"),
            row("Q99", "015146", "Point(9.19 45.46)", True, it="Milano"),  # not asked for
        )
        comuni, missing, stats = wd.comuni_table(res, ["027042", "021008", "023001", "024001"])
        self.assertEqual(set(comuni), {"027042", "021008"})
        self.assertEqual(comuni["027042"], {"item": "Q641", "lon": 12.33, "lat": 45.44,
                                            "labels": {"it": "Venezia", "de": "Venedig", "lld": "Unieja"}})
        self.assertEqual(comuni["021008"]["labels"], {"it": "Bolzano", "de": "Bozen", "lld": None})
        self.assertEqual(missing, ["023001", "024001"], "no coordinates; no item at all")
        self.assertEqual(stats, {"several_items": [], "several_coords": []})

    def test_several_items_prefer_the_comune_then_the_lowest_id(self):
        res = result(
            row("Q21192478", "027029", "POINT(12.95 45.73)", False, it="Frazione"),
            row("Q47143", "027029", "POINT(12.83 45.78)", True, it="Portogruaro"),
            row("Q500", "027001", "Point(12.0 45.0)", False),
            row("Q40", "027001", "Point(12.1 45.1)", False),
        )
        comuni, missing, stats = wd.comuni_table(res, ["027029", "027001"])
        self.assertEqual(comuni["027029"]["item"], "Q47143", "the instance of comune of Italy wins")
        self.assertEqual(comuni["027001"]["item"], "Q40", "else the lowest item number (not string order)")
        self.assertEqual(stats["several_items"], ["027001", "027029"])
        self.assertEqual(missing, [])

    def test_several_coordinates_and_repeated_rows(self):
        res = result(
            row("Q1", "022001", "Point(11.2 46.1)", True, it="Uno", de="Eins"),
            row("Q1", "022001", "Point(11.1 46.2)", True, it="Uno", de="Eins"),  # a second best-rank value
            row("Q1", "022001", "Point(11.1 46.2)", True, it="Uno", de="Eins"),  # the same row twice
        )
        comuni, _, stats = wd.comuni_table(res, ["022001"])
        self.assertEqual((comuni["022001"]["lon"], comuni["022001"]["lat"]), (11.1, 46.2), "lowest (lon, lat)")
        self.assertEqual(stats["several_coords"], ["022001"])

    def test_check_result(self):
        wd.check_result(result())
        for bad in ({}, {"head": {"vars": ["item"]}, "results": {"bindings": []}}, []):
            with self.assertRaises(ValueError):
                wd.check_result(bad)

    def test_italian_date(self):
        self.assertEqual(wd.italian_date("2026-11-29T08:28:40+00:00"), "29 novembre 2026")

    def test_one_query_for_both_endpoints(self):
        self.assertIn("PREFIX wdt:", wd.QUERY)
        self.assertNotIn("wikibase:label", wd.QUERY, "QLever has no label service")
        self.assertIn("query.wikidata.org", wd.fetch.MIN_INTERVAL)
        self.assertGreaterEqual(wd.fetch.MIN_INTERVAL["query.wikidata.org"], 60)


if __name__ == "__main__":
    unittest.main()
