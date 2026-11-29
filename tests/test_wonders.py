"""Wonders: the four selection rules (UNESCO deduplication and the representative component, parks by decreed area
with their hexes, universities by enrolment, cultural properties by sitelinks with the type filter and the per-hex
cap), the parsers of their sources (MUR page matrix, EUAP GML, WFS exception reports) and wonders.json's check()."""

import copy
import json
from collections import Counter
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from pipeline.build import wonders as W
from pipeline.core.geo import ShapeIndex
from pipeline.core.hexgrid import HexGrid
from pipeline.core.paths import WEB_DATA
from pipeline.sources import euap, mur_ustat, unesco_whc, wikidata_sites as wds

from test_check import dataset


class FakeLoc:
    """place(lon, lat): inside the regions when lon < 100, on cell int(lon)."""

    def place(self, lon, lat):
        if lon is None or lon >= 100:
            return None
        return {"x": float(lon), "y": float(lat), "cell": int(lon), "county": "021001", "cbsa": None, "state": "BZ"}


def site_item(qid, whs, lon=None, lat=0.0, sl=1, comune=False, part_of=(), criteria=(), start=(), it=None):
    whs = [whs] if isinstance(whs, str) else list(whs)
    return {"item": qid, "whs": whs, "sites": sorted({wds.site_key(w) for w in whs}, key=int), "lon": lon, "lat": lat,
            "several_coords": False, "sitelinks": sl, "comune": comune, "part_of": list(part_of),
            "criteria": list(criteria), "start": list(start), "labels": {"it": it or qid, "de": None, "en": None}}


class UnescoTest(unittest.TestCase):
    def test_ids(self):
        self.assertEqual([wds.site_key(w) for w in ("712-004", "1237rev", "733bis-001", "394", "x")],
                         ["712", "1237", "733", "394", None])
        self.assertTrue(wds.is_component_id("712-004"))
        self.assertFalse(wds.is_component_id("712bis"))
        self.assertEqual(wds.criterion("UNESCO World Heritage criterion (vii)"), "vii")
        self.assertIsNone(wds.criterion("cultural"))

    def test_one_wonder_per_site_and_the_representative_component(self):
        items = [
            # Venezia: the site item and the city, which holds the same bare id and is part of the site
            site_item("Q11352141", "394", lon=5.0, sl=3, criteria=["i", "ii"], start=["1987-01-01"],
                      it="Venezia e la sua laguna"),
            site_item("Q641", "394", lon=6.0, sl=232, comune=True, part_of=["Q11352141"]),
            # Verona: two bare ids, the comune is demoted
            site_item("Q2028", "797", lon=7.0, sl=142, comune=True),
            site_item("Q3678423", "797", lon=7.0, sl=3, it="centro storico di Verona"),
            # a serial site: the component inside with most sitelinks wins; the outside one does not count
            site_item("Q370956", ["712", "712bis"], lon=200.0, sl=24),
            site_item("Q3", "712-001", lon=8.0, sl=5),
            site_item("Q4", "712-004", lon=9.0, sl=39),
            site_item("Q5", "712-010", lon=300.0, sl=50),
            site_item("Q6", "712-011", lon=9.0, sl=39),  # identical point, same sitelinks: the lower item wins
            # natural criteria only; components with identical coordinates count separately
            site_item("Q65028346", "1237rev", lon=None, sl=0, criteria=["vii", "viii"]),
            site_item("Q10", "1237rev-004", lon=11.0, sl=0),
            site_item("Q11", "1237rev-005", lon=11.0, sl=0),
            # a single-point site inside, and a site entirely outside
            site_item("Q598892", "824", lon=12.0, sl=40, criteria=["ii", "iii"]),
            site_item("Q757067", "269", lon=150.0, sl=37),
        ]
        out, taken = W.unesco_sites(FakeLoc(), items)
        by = {w["metrics"]["unesco_id"]: w for w in out}
        self.assertEqual(list(by), ["394", "712", "797", "824", "1237"])  # by site number; 269 is outside
        self.assertEqual([w["rank"] for w in out], [1, 2, 3, 4, 5])
        v = by["394"]
        self.assertEqual((v["name"], v["metrics"]["wikidata"], v["metrics"]["placed_at"], v["cell"]),
                         ("Venezia e la sua laguna", "Q11352141", "Q641", 6))
        self.assertEqual((v["metrics"]["year"], v["kind"]), (None, "landmark"))  # no official year to agree with
        self.assertNotIn("year_wikidata", v["metrics"])
        self.assertEqual(by["797"]["metrics"]["wikidata"], "Q3678423")
        self.assertEqual(by["797"]["name"], "Centro storico di Verona")  # capitalised Italian label
        vi = by["712"]
        self.assertEqual((vi["metrics"]["placed_at"], vi["metrics"]["components"], vi["metrics"]["components_inside"]),
                         ("Q4", 4, 3))
        d = by["1237"]
        self.assertEqual((d["kind"], d["metrics"]["components_inside"], d["metrics"]["year"]), ("natural", 2, None))
        o = by["824"]
        self.assertEqual((o["metrics"]["placed_at"], o["metrics"]["components_inside"]), ("Q598892", 0))
        self.assertTrue({"Q11352141", "Q641", "Q370956", "Q4", "Q598892"} <= taken)
        self.assertTrue(all(w["curated"] is False and w["source"] == "wikidata_sites" for w in out))


def fake_grid_loc(owner, cols, rows, radius=1.0):
    """A Locator on a tiny grid where lon/lat are map km already."""
    loc = W.Locator.__new__(W.Locator)
    loc.grid = HexGrid(radius, cols, rows)
    loc.owner = owner
    loc.admin = [0 if o >= 0 else -1 for o in owner]
    loc.proj = lambda lon, lat: (lon, lat)
    loc.world = {"county": [0 if o >= 0 else -1 for o in owner]}
    loc.codes = ["021001"]
    loc.county_ids = []
    loc.county_index = ShapeIndex([])
    loc.names = {"021001": "A"}
    loc.abbr = {"021": "BZ"}
    loc.city_of = {}
    return loc


def square(x0, y0, x1, y1, hole=None):
    rings = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    if hole:
        hx0, hy0, hx1, hy1 = hole
        rings.append([(hx0, hy0), (hx1, hy0), (hx1, hy1), (hx0, hy1)])
    return rings


def park(code, decreed, rings, type_="PNR", computed=None):
    return {"code": code, "name": f"Parco naturale {code}", "type": type_, "type_name": "t", "decreed_ha": decreed,
            "computed_ha": computed, "rings": rings, "act": None}


class ParkTest(unittest.TestCase):
    def setUp(self):
        # 8 x 8 grid, radius 1: the left half (x < 7) is land of the regions, the right half foreign land
        g = HexGrid(1.0, 8, 8)
        self.owner = [0 if g.center(*g.col_row(i))[0] < 7 else -2 for i in range(g.size)]
        self.loc = fake_grid_loc(self.owner, 8, 8)

    def test_ranked_by_decreed_area_with_cells_inside_the_regions(self):
        areas = [
            park("A", 100.0, square(0, 0, 6, 6), computed=900.0),  # small decree, large polygon: ranks by decree
            park("B", 500.0, square(0, 6, 14, 12)),  # straddles the border: cells only inside, decree kept
            park("C", 9999.0, square(8, 0, 14, 6)),  # all outside
            park("D", 300.0, square(0, 0, 2, 2), type_="RNR"),  # a reserve, not a park
            park("E", None, square(0, 0, 3, 3)),  # no decreed area: left out, never ranked by the polygon
        ]
        out, more, left = W.parks(self.loc, areas)
        self.assertEqual([w["id"] for w in out], ["euap-B", "euap-A"])
        b = out[0]
        self.assertEqual(b["metrics"]["area_km2"], 5.0)
        self.assertTrue(b["cells"] and all(self.owner[c] >= 0 for c in b["cells"]))
        self.assertGreater(b["metrics"]["hexes_outside"], 0)
        self.assertIn(b["cell"], b["cells"])
        self.assertEqual(out[1]["metrics"]["area_km2_polygon"], 9.0)
        self.assertEqual({a["code"] for a in left}, {"C", "E"})
        self.assertEqual(more, [])
        with mock.patch.object(W, "N_PARKS", 1):
            out, more, _ = W.parks(self.loc, areas)
        self.assertEqual(([w["id"] for w in out], [a["code"] for a in more]), (["euap-B"], ["A"]))

    def test_holes_are_not_covered(self):
        cells_full, _ = self.loc.covered_cells(W.Shape([[(x, y) for x, y in r] for r in square(0, 0, 6, 6)]))
        cells_hole, _ = self.loc.covered_cells(W.Shape(square(0, 0, 6, 6, hole=(1.5, 1.5, 4.5, 4.5))))
        self.assertLess(len(cells_hole), len(cells_full))
        g = self.loc.grid
        self.assertFalse([c for c in cells_hole if 1.5 < g.center(*g.col_row(c))[0] < 4.5
                          and 1.5 < g.center(*g.col_row(c))[1] < 4.5])

    def test_small_share_inside_is_left_out(self):
        g = HexGrid(1.0, 24, 8)
        owner = [0 if g.center(*g.col_row(i))[0] < 7 else -2 for i in range(g.size)]
        out, _, left = W.parks(fake_grid_loc(owner, 24, 8), [park("F", 100.0, square(6.5, 0, 42, 12))])
        self.assertEqual(out, [])
        self.assertEqual(left[0]["code"], "F")

    def test_short_names(self):
        self.assertEqual(W.park_short("Parco naturale provinciale dell' Adamello Brenta"), "Adamello Brenta")
        self.assertEqual(W.park_short("Parco nazionale dello Stelvio"), "Stelvio")
        self.assertEqual(W.park_short("Parco regionale dei Colli Euganei"), "Colli Euganei")


def landmark(qid, sl, lon, classes):
    return {"item": qid, "lon": lon, "lat": 0.0, "sitelinks": sl, "labels": {"it": None, "de": f"{qid} de", "en": None},
            "classes": classes}


ADM = {"admitted": ["Q41176"], "excluded": []}


class LandmarkTest(unittest.TestCase):
    SOFT, HARD = {"Q486972", "Q8502"}, {"Q1076486"}

    def test_type_filter(self):
        def ok(classes):
            return W.admitted({"classes": classes}, self.SOFT, self.HARD)[0]

        self.assertTrue(ok({"Q16970": ADM}))
        convent = {"Q1128397": {"admitted": ["Q44613"], "excluded": ["Q486972"]}}
        self.assertTrue(ok(convent), "a soft exclusion does not apply to a class that is also admitted")
        city = {"Q515": {"admitted": [], "excluded": ["Q486972"]}, "Q839954": {"admitted": ["Q839954"], "excluded": []}}
        self.assertFalse(ok(city), "a settlement that is also an archaeological site stays out")
        stadium = {"Q483110": {"admitted": ["Q41176"], "excluded": ["Q1076486"]}}
        self.assertFalse(ok(stadium), "a hard exclusion always applies")
        self.assertFalse(ok({"Q8502": {"admitted": [], "excluded": ["Q8502"]}}))
        self.assertFalse(ok({}))

    def test_cap_per_hex_quota_taken_and_ties(self):
        items = [landmark("Q1", 60, 5.0, {"c": ADM}), landmark("Q2", 50, 5.2, {"c": ADM}),  # Q2: third on cell 5
                 landmark("Q3", 55, 5.5, {"c": ADM}),
                 landmark("Q4", 40, 7.0, {"c": ADM}), landmark("Q9", 40, 8.0, {"c": ADM}),  # tie: Q4 first
                 landmark("Q5", 70, 9.0, {"c": ADM}),  # taken by the UNESCO rule
                 landmark("Q6", 80, 500.0, {"c": ADM}),  # outside the regions
                 landmark("Q7", 90, 3.0, {"c": {"admitted": [], "excluded": ["Q8502"]}})]  # excluded type
        out, stats = W.landmarks(FakeLoc(), items, {"Q41176": "edificio"}, self.SOFT, self.HARD, {"Q5"}, 4)
        self.assertEqual([w["metrics"]["wikidata"] for w in out], ["Q1", "Q3", "Q4", "Q9"])
        self.assertEqual([w["rank"] for w in out], [1, 2, 3, 4])
        self.assertEqual(stats["capped"], [(50, "Q2 de")])
        self.assertEqual(stats["outside"], 1)
        self.assertEqual(out[0]["name"], "Q1 de")  # no Italian label: the German one
        self.assertEqual(out[0]["metrics"]["label"], "de")
        self.assertEqual(out[0]["metrics"]["types"], ["edificio"])
        out, _ = W.landmarks(FakeLoc(), items, {}, self.SOFT, self.HARD, {"Q5"}, 2)
        self.assertEqual(len(out), 2)


class UniversityTest(unittest.TestCase):
    NAMES = {"021008": "Bolzano/Bozen", "027042": "Venezia", "028060": "Padova", "099001": "Padova"}

    def test_seat_from_the_official_name(self):
        self.assertEqual(W.seat_municipality("Libera Università di Bolzano", self.NAMES), "021008")
        self.assertEqual(W.seat_municipality("Università degli studi Ca' Foscari di Venezia", self.NAMES), "027042")
        self.assertIsNone(W.seat_municipality("Università degli Studi di Padova", self.NAMES), "ambiguous name")
        self.assertIsNone(W.seat_municipality("Politecnico", self.NAMES))

    def test_ranked_by_enrolled(self):
        loc = mock.Mock(names={"021008": "Bolzano/Bozen", "027042": "Venezia"})
        loc.place = FakeLoc().place
        unis = [{"id": "bolzano", "name": "Libera Università di Bolzano", "enrolled": 3422, "women": 1,
                 "international": None, "year": "2024/2025", "kind": "Non statale", "url": "u"},
                {"id": "venezia-iuav", "name": "Università Iuav di Venezia", "enrolled": 4821, "women": 2,
                 "international": 3, "year": "2024/2025", "kind": "Statale", "url": "u"},
                {"id": "x", "name": "Università di Nessunluogo", "enrolled": 9e9, "women": None, "international": None,
                 "year": None, "kind": "Statale", "url": "u"}]
        points = {"021008": {"lon": 1.0, "lat": 0.0}, "027042": {"lon": 2.0, "lat": 0.0}}
        out, missing = W.universities(loc, unis, points)
        self.assertEqual([w["id"] for w in out], ["univ-venezia-iuav", "univ-bolzano"])
        self.assertEqual(missing, ["Università di Nessunluogo"])
        self.assertIsNone(out[1]["metrics"]["international"])  # unknown stays null
        self.assertEqual(out[0]["metrics"]["seat"], "027042")


PAGE = """<html><h1 style="text-transform: uppercase;">Universit&#224; degli Studi di Padova</h1>
<script>$(function() { $('#T01-STUD').DataTable({ data: [["Immatricolati <span class='x'>tip</span>","12871","6977",
"604","2024/2025"],["Iscritti <span class='table-tooltip'><strong>Iscritti</strong> Per ISCRITTO</span>","72543",
"40156","-","2024/2025"],["Laureati","15806","9041","1422","2024"]], columns: [{title:"Studenti",type:"string"},
{title:"Totali",type:"num"},{title:"di cui donne",type:"num"},{title:"di cui studenti internazionali <span>t</span>",
type:"num"},{title:"Anno di riferimento",type:"string"}], paging: false }); });</script>
<script>$(function() { $('#T03-DSU').DataTable({ data: [["Contribuzione","2097"],], columns: [{title:"C"}], paging:
false }); });</script></html>"""
INDEX = """<div class="tab-pane" id="istituti"><table><tbody>
<tr><td><a href="/dati/didattica/italia/atenei-non-statali/bolzano">Libera Università di Bolzano</a></td>
<td>Trentino-Alto Adige</td><td>Non statale</td></tr><tr><td><a href="/dati/didattica/italia/atenei-statali/trento">
Università degli Studi di Trento</a></td><td>Trentino-Alto Adige</td><td>Statale</td></tr></tbody></table></div>"""


class MurPageTest(unittest.TestCase):
    def test_enrolment_matrix(self):
        e = mur_ustat.enrolment(PAGE)
        self.assertEqual(e, {"name": "Università degli Studi di Padova", "enrolled": 72543, "women": 40156,
                             "international": None, "year": "2024/2025"})
        self.assertEqual(mur_ustat.data_tables(PAGE)["T03-DSU"]["rows"], [["Contribuzione", "2097"]])

    def test_unexpected_page(self):
        with self.assertRaises(ValueError):
            mur_ustat.enrolment("<html>no tables</html>")
        with self.assertRaises(ValueError):
            mur_ustat.enrolment(PAGE.replace('title:"Totali"', 'title:"Percentuale"'))

    def test_index(self):
        rows = mur_ustat.index_rows(INDEX)
        self.assertEqual([(r["path"].rsplit("/", 1)[-1], r["name"], r["region"], r["kind"]) for r in rows],
                         [("bolzano", "Libera Università di Bolzano", "Trentino-Alto Adige", "Non statale"),
                          ("trento", "Università degli Studi di Trento", "Trentino-Alto Adige", "Statale")])
        with self.assertRaises(ValueError):
            mur_ustat.index_rows("<html></html>")


GML = """<?xml version='1.0' encoding="ISO-8859-1" ?>
<wfs:FeatureCollection xmlns:ms="http://mapserver.gis.umn.edu/mapserver" xmlns:gml="http://www.opengis.net/gml"
  xmlns:wfs="http://www.opengis.net/wfs">
  <gml:featureMember><ms:SP.SITIPROTETTI.EUAP gml:id="SP.SITIPROTETTI.EUAP.1">
    <ms:boundary><gml:MultiSurface srsName="EPSG:4326"><gml:surfaceMembers><gml:Polygon>
      <gml:exterior><gml:LinearRing><gml:posList srsDimension="2">46.0 11.0 46.0 12.0 47.0 12.0 47.0 11.0 46.0 11.0
      </gml:posList></gml:LinearRing></gml:exterior>
      <gml:interior><gml:LinearRing><gml:posList srsDimension="2">46.4 11.4 46.4 11.6 46.6 11.6 46.4 11.4</gml:posList>
      </gml:LinearRing></gml:interior>
    </gml:Polygon></gml:surfaceMembers></gml:MultiSurface></ms:boundary>
    <ms:codice_are>EUAP0017</ms:codice_are><ms:tipo>PNZ</ms:tipo><ms:nome_gazze>Parco  nazionale dello Stelvio</ms:nome_gazze>
    <ms:superficie>130734.00000</ms:superficie><ms:area_ha>0.00000</ms:area_ha><ms:naz_reg>nazionale</ms:naz_reg>
  </ms:SP.SITIPROTETTI.EUAP></gml:featureMember>
</wfs:FeatureCollection>"""
EXCEPTION = """<?xml version="1.0" encoding="ISO-8859-1"?>
<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows" version="1.1.0">
<ows:Exception exceptionCode="NoApplicableCode"><ows:ExceptionText>msWFSGetFeature(): WFS server error.
</ows:ExceptionText></ows:Exception></ows:ExceptionReport>"""


class EuapTest(unittest.TestCase):
    def write(self, text):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".gml", delete=False, encoding="iso-8859-1")
        tmp.write(text)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return Path(tmp.name)

    def test_gml_rings_in_lat_lon_order(self):
        f, = euap.parse_features(ET.fromstring(GML.encode("iso-8859-1")))
        self.assertEqual((f["code"], f["type"], f["name"], f["decreed_ha"], f["computed_ha"]),
                         ("EUAP0017", "PNZ", "Parco nazionale dello Stelvio", 130734.0, None))
        outer, inner = f["rings"]
        self.assertEqual(outer[:2], [(11.0, 46.0), (12.0, 46.0)])  # (lon, lat)
        self.assertEqual(inner[0], (11.4, 46.4))
        shape = W.Shape(f["rings"])
        self.assertTrue(shape.contains(11.2, 46.2))
        self.assertFalse(shape.contains(11.45, 46.42))  # in the hole

    def test_wfs_answers(self):
        self.assertEqual(euap.check_wfs(self.write(GML)), 1)
        with self.assertRaisesRegex(euap.WfsError, "exception report"):
            euap.check_wfs(self.write(EXCEPTION))
        with self.assertRaises(euap.WfsError):
            euap.check_wfs(self.write(GML[: len(GML) // 2]))  # cut short
        with self.assertRaises(euap.WfsError):
            euap.check_wfs(self.write(GML.replace("<gml:featureMember>", "<x>").replace("</gml:featureMember>", "</x>")))


class WikidataResultTest(unittest.TestCase):
    def test_check_result_and_items(self):
        e = "http://www.wikidata.org/entity/"
        result = {"head": {"vars": ["item", "whs", "coord", "sl"]}, "results": {"bindings": [
            {"item": {"value": e + "Q4"}, "whs": {"value": "712-004"}, "coord": {"value": "Point(11.5 45.5)"},
             "sl": {"value": "39"}, "label_it": {"value": "La Rotonda"}},
            {"item": {"value": e + "Q4"}, "whs": {"value": "712-004"}, "coord": {"value": "Point(11.4 45.5)"},
             "sl": {"value": "39"}, "critlabel": {"value": "(ii)"}, "start": {"value": "1994-01-01T00:00:00Z"}}]}}
        self.assertEqual(wds.check_result(result, {"item", "whs"}), 2)
        with self.assertRaises(ValueError):
            wds.check_result(result, {"item", "class"})
        with self.assertRaises(ValueError):
            wds.check_result({"error": "timeout"}, set())
        it, = wds.unesco_items(result)
        self.assertEqual((it["lon"], it["lat"], it["several_coords"]), (11.4, 45.5, True))  # lowest (lon, lat)
        self.assertEqual((it["sites"], it["criteria"], it["start"], it["labels"]["it"]),
                         (["712"], ["ii"], ["1994-01-01"], "La Rotonda"))


def good_doc():
    rules = [{"id": "unesco", "kind": "landmark", "kinds": ["natural", "landmark"], "sources": ["acs_5yr"], "text": "t"},
             {"id": "landmark", "kind": "landmark", "kinds": ["landmark"], "sources": ["acs_5yr"], "text": "t"}]
    w = [{"id": "unesco-1", "name": "S", "short": "S", "kind": "natural", "rule": "unesco", "rank": 1,
          "metrics": {"unesco_id": "1", "components": 2, "components_inside": 1}, "x": 1.0, "y": 1.0, "cell": 0,
          "cells": None, "county": "021001", "cbsa": "0401", "state": "AL", "curated": False, "source": "acs_5yr"}]
    w += [{"id": f"wd-Q{k}", "name": "L", "short": "L", "kind": "landmark", "rule": "landmark", "rank": k,
           "metrics": {"sitelinks": 30}, "x": 1.0, "y": 1.0, "cell": [0, 1, 3, 4][k % 4] if k > 8 else k // 2 % 2,
           "cells": None, "county": None, "cbsa": None, "state": "AL", "curated": False, "source": "acs_5yr"}
          for k in range(1, 4)]
    return {"version": 1, "vintage": {}, "sources": ["acs_5yr"], "rules": rules, "wonders": w}


class WondersCheckTest(unittest.TestCase):
    def run_check(self, doc):
        web, _ = dataset()
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("world.json", "cities.json", "sources.json"):
                (Path(tmp) / name).write_text(json.dumps(web[name]))
            if doc is not None:
                (Path(tmp) / "wonders.json").write_text(json.dumps(doc))
            return W.check(Path(tmp))

    def test_missing_file_is_a_note(self):
        self.assertEqual([lv for lv, _ in self.run_check(None)], ["NOTE"])

    def test_valid_file_passes(self):
        lines = self.run_check(good_doc())
        self.assertFalse([m for lv, m in lines if lv == "FAIL"], lines)
        self.assertTrue(any("UNESCO sites found" in m for _, m in lines))

    def test_violations_fail(self):
        cases = {
            "ocean cell": lambda d: d["wonders"][0].update(cell=2),
            "foreign cell": lambda d: d["wonders"][0].update(cell=5),
            "rule": lambda d: d["wonders"][0].update(rule="nope"),
            "kind": lambda d: d["wonders"][1].update(kind="natural"),
            "unknown kinds": lambda d: d["rules"][0].update(kinds=["natural", "castle"]),
            "rank": lambda d: d["wonders"][2].update(rank=1),
            "curated": lambda d: d["wonders"][0].update(curated=True),
            "curated rule": lambda d: d["rules"][1].update(curated=True),
            "no source": lambda d: d["wonders"][0].pop("source"),
            "source not of the rule": lambda d: d["wonders"][0].update(source="other"),
            "source not in sources.json": lambda d: (d["sources"].append("ghost"),
                                                     d["rules"][0]["sources"].append("ghost")),
            "rule without sources": lambda d: d["rules"][0].pop("sources"),
            "duplicate id": lambda d: d["wonders"][2].update(id="wd-Q1"),
            "three per hex": lambda d: [x.update(cell=0) for x in d["wonders"][1:4]],
            "sitelinks zero": lambda d: d["wonders"][1]["metrics"].update(sitelinks=0),
            "components": lambda d: d["wonders"][0]["metrics"].update(components_inside=3),
            "cells": lambda d: d["wonders"][0].update(cells=[5]),
            "cbsa": lambda d: d["wonders"][0].update(cbsa="99999"),
            "county": lambda d: d["wonders"][0].update(county="099999"),
            "state": lambda d: d["wonders"][0].update(state="ZZ"),
            "rule order": lambda d: d["wonders"].reverse(),
            "official year published": lambda d: d["wonders"][0]["metrics"].update(year=2009, year_source="unesco_whc"),
            "year without its source": lambda d: d["wonders"][0]["metrics"].update(year=1998),
            "wrong year kept": lambda d: d["wonders"][0]["metrics"].update(year_wikidata=1998),
            "list block published": lambda d: d.update(unesco_check={}),
        }
        for what, change in cases.items():
            doc = copy.deepcopy(good_doc())
            change(doc)
            with self.subTest(what=what):
                self.assertTrue([m for lv, m in self.run_check(doc) if lv == "FAIL"], what)


WHC = """<query columns="3" rows="3">
<row><id_number>394</id_number><date_inscribed>1987</date_inscribed><secondary_dates></secondary_dates>
 <iso_code>it</iso_code><latitude>5.5</latitude><longitude>6.0</longitude><geolocations/></row>
<row><id_number>1237</id_number><date_inscribed>2009</date_inscribed><secondary_dates>2011,x</secondary_dates>
 <iso_code>it</iso_code><latitude></latitude><longitude></longitude><geolocations>
 <poi><latitude>46.0</latitude><longitude>500.0</longitude><iso2>it</iso2></poi>
 <poi><latitude>0.0</latitude><longitude>11.0</longitude><iso2>it</iso2></poi></geolocations></row>
<row><id_number>9999</id_number><date_inscribed>2020</date_inscribed><latitude>0</latitude><longitude>13.0</longitude></row>
<row><id_number>n/a</id_number></row>
</query>"""


class UnescoListTest(unittest.TestCase):
    def test_parse_and_check(self):
        sites = {s["id"]: s for s in unesco_whc.parse_list(ET.fromstring(WHC))}
        self.assertEqual(list(sites), ["394", "1237", "9999"])
        self.assertEqual((sites["1237"]["year"], sites["1237"]["secondary"], sites["1237"]["points"]),
                         (2009, [2011], [(500.0, 46.0), (11.0, 0.0)]))
        self.assertEqual(sites["394"]["points"], [(6.0, 5.5)])  # the site's own point when there are no components
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "l.xml"
            p.write_text(WHC)
            self.assertEqual(unesco_whc.check_list(p), 4)
            p.write_text("<!DOCTYPE html><html><title>Just a moment...</title></html>")
            with self.assertRaises(ValueError):
                unesco_whc.check_list(p)

    def test_year_from_the_official_list_and_cross_check(self):
        official = {s["id"]: s for s in unesco_whc.parse_list(ET.fromstring(WHC))}
        items = [site_item("Q1", "1237rev", lon=11.0, criteria=["vii"], start=["1998-01-01"]),
                 site_item("Q2", "824", lon=12.0, start=["1997-01-01"])]
        items.append(site_item("Q3", "394", lon=13.0, start=["1987-01-01"]))
        out, _ = W.unesco_sites(FakeLoc(), items, official)
        by = {w["metrics"]["unesco_id"]: w["metrics"] for w in out}
        self.assertEqual(by["1237"], {**by["1237"], "year": None})  # Wikidata 1998 against 2009: no year
        self.assertNotIn("year_source", by["1237"])
        self.assertEqual((by["824"]["year"]), None)  # not in the list: nothing to agree with
        self.assertEqual((by["394"]["year"], by["394"]["year_source"]), (1987, "wikidata"))  # agreeing: Wikidata's
        self.assertFalse(any("year_wikidata" in m for m in by.values()))
        with mock.patch.object(W, "PUBLISH_UNESCO_YEAR", True):
            on = {w["metrics"]["unesco_id"]: w["metrics"] for w in W.unesco_sites(FakeLoc(), items, official)[0]}
        self.assertEqual((on["1237"]["year"], on["1237"]["year_source"]), (2009, "unesco_whc"))
        self.assertEqual(on["824"]["year"], None)
        cc = W.official_crosscheck(FakeLoc(), official, ["824", "1237"])
        self.assertEqual(cc, {"official_in_regions": ["394", "1237", "9999"], "found": ["824", "1237"],
                              "only_official": ["394", "9999"], "only_wikidata": ["824"]})


class SiteYearTest(unittest.TestCase):
    def test_agree_and_differ(self):
        self.assertEqual(W.site_year(1987, 1987, False), {"year": 1987, "year_source": "wikidata"})
        self.assertEqual(W.site_year(1998, 2009, False), {"year": None})
        self.assertEqual(W.site_year(None, 2009, False), {"year": None})
        self.assertEqual(W.site_year(1997, None, False), {"year": None})
        self.assertEqual(W.site_year(1998, 2009, True), {"year": 2009, "year_source": "unesco_whc"})
        self.assertEqual(W.site_year(1998, None, True), {"year": None})

    def test_switch_is_off_and_rule_text_follows_it(self):
        self.assertFalse(W.PUBLISH_UNESCO_YEAR, "the official year needs UNESCO's written authorization")
        off = W.rules(Counter(), 20, {"Q1": "edificio"}, {}, {}, "2024/2025", 16)[0]
        self.assertEqual(off["sources"], ["wikidata_sites"])
        self.assertIn("non si ripubblica", off["text"])
        with mock.patch.object(W, "PUBLISH_UNESCO_YEAR", True):
            on = W.rules(Counter(), 20, {"Q1": "edificio"}, {}, {}, "2024/2025", 16)[0]
        self.assertEqual(on["sources"], ["wikidata_sites", "unesco_whc"])


class CapAllRulesTest(unittest.TestCase):
    def test_other_rules_fill_hexes_first(self):
        placed = [{"cell": 5}, {"cell": 5}, {"cell": 5}, {"cell": 7}]  # e.g. a UNESCO site and two universities
        items = [landmark("Q1", 90, 5.0, {"c": ADM}), landmark("Q2", 80, 7.0, {"c": ADM}),
                 landmark("Q3", 70, 7.5, {"c": ADM}), landmark("Q4", 60, 8.0, {"c": ADM})]
        out, stats = W.landmarks(FakeLoc(), items, {}, set(), set(), set(), 2, placed)
        self.assertEqual([w["metrics"]["wikidata"] for w in out], ["Q2", "Q4"])  # Q1: full hex; Q3: 7 now full
        self.assertEqual([n for _, n in stats["capped"]], ["Q1 de", "Q3 de"])


class BuiltWondersTest(unittest.TestCase):
    @unittest.skipUnless((WEB_DATA / "wonders.json").exists(), "web/data/wonders.json not built")
    def test_built_file_has_no_fail(self):
        lines = W.check(WEB_DATA)
        self.assertFalse([m for lv, m in lines if lv == "FAIL"], lines)
        doc = json.loads((WEB_DATA / "wonders.json").read_text())
        self.assertTrue(all(w["curated"] is False for w in doc["wonders"]))
        self.assertEqual(len({w["metrics"]["unesco_id"] for w in doc["wonders"] if w["rule"] == "unesco"}),
                         sum(w["rule"] == "unesco" for w in doc["wonders"]), "one wonder per UNESCO site")


if __name__ == "__main__":
    unittest.main()
