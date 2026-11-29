"""Transport sources: Eurostat SDMX-CSV parsing, the REP_MAR code list, Wikidata ICAO and UN/LOCODE
results and the OpenStreetMap Overpass answers (hermetic: synthetic inputs only)."""

import unittest

from pipeline.sources import osm_infrastructure as osm
from pipeline.sources import transport_hubs as th

AVIA = """DATAFLOW,LAST UPDATE,freq,unit,tra_meas,rep_airp,schedule,tra_cov,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD,AT_LOWG,TOTAL,TOTAL,2025,1035264,,
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD,IT_LIPZ,TOTAL,TOTAL,2024,11579304,,
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD,IT_LIPZ,TOTAL,TOTAL,2025,11836223,,
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD_DEP,IT_LIPZ,TOTAL,TOTAL,2025,5921681,,
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD,IT_LIPB,TOTAL,TOTAL,2012,36822,,
ESTAT:AVIA_PAOA(1.0),26/11/26 23:00:00,A,PAS,PAS_CRD,IT_LIPB,TOTAL,TOTAL,2013,,,C
"""
PORTS = """DATAFLOW,LAST UPDATE,freq,direct,unit,rep_mar,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS
ESTAT:MAR_GO_AA(1.0),20/11/26 23:00:00,A,TOTAL,THS_T,BE,2025,270317,,
ESTAT:MAR_GO_AA(1.0),20/11/26 23:00:00,A,TOTAL,THS_T,IT_0ITVCE,2025,28488,,
"""


class SdmxTest(unittest.TestCase):
    def test_rows_and_series(self):
        rows = th.sdmx_rows("﻿" + AVIA)
        s = th.series_by(rows, "rep_airp", "tra_meas")
        self.assertEqual(set(s), {"IT_LIPZ", "IT_LIPB"})  # Austria is left out
        self.assertEqual(s["IT_LIPZ"]["2025"], {"PAS_CRD": 11836223.0, "PAS_CRD_DEP": 5921681.0})
        self.assertIsNone(s["IT_LIPB"]["2013"]["PAS_CRD"])  # a confidential cell stays null, not 0
        self.assertEqual(th.last_update(rows), "26/11/26 23:00:00")

    def test_ports_without_measure_column(self):
        s = th.series_by(th.sdmx_rows(PORTS), "rep_mar")
        self.assertEqual(s, {"IT_0ITVCE": {"2025": {"value": 28488.0}}})

    def test_not_sdmx(self):
        with self.assertRaises(ValueError):
            th.sdmx_rows("<html><body>error</body></html>")

    def test_urls(self):
        self.assertTrue(th.eurostat_url(th.PORTS).endswith("mar_go_aa/A.TOTAL.THS_T.?format=SDMX-CSV&startPeriod=2018"))
        self.assertNotIn("startPeriod", th.eurostat_url(th.AVIA))

    def test_codelist(self):
        names = th.codelist_names("IT_0ITVCE\tVenezia\nIT_0IT88P\tItaly (offshore installations) - other ports\n\n")
        self.assertEqual(names["IT_0ITVCE"], "Venezia")
        self.assertEqual(len(names), 2)


class LocodeTest(unittest.TestCase):
    def b(self, q, code, coord=None, port=False, comune=False, label=None):
        out = {"item": {"value": f"http://www.wikidata.org/entity/{q}"}, "code": {"value": code}}
        if coord:
            out["coord"] = {"value": coord}
        if port:
            out["port"] = {"value": "http://www.wikidata.org/entity/Q44782"}
        if comune:
            out["comune"] = {"value": "http://www.wikidata.org/entity/Q747074"}
        if label:
            out["label_it"] = {"value": label}
        return out

    def result(self, bindings):
        return {"head": {"vars": ["item", "code", "coord", "port", "comune", "label_it"]},
                "results": {"bindings": bindings}}

    def test_port_then_comune_then_lowest_item(self):
        res = self.result([
            self.b("Q641", "ITVCE", "Point(12.331944 45.439722)", comune=True, label="Venezia"),
            self.b("Q1449", "ITGOA", "Point(8.93 44.41)", comune=True, label="Genova"),
            self.b("Q1515803", "ITGOA", "Point(8.90 44.40)", port=True, label="porto di Genova"),
            self.b("Q19326", "ITFCO", "Point(12.23 41.77)", comune=True),
            self.b("Q19101", "ITFCO", "Point(12.25 41.80)"),  # an airport with the same code
            self.b("Q900", "IT XYZ", "Point(10 45)"), self.b("Q800", "ITXYZ"),  # spaces ignored; coordinates first
        ])
        th.check_locode_result(res)
        table, several = th.locode_table(res)
        self.assertEqual(table["ITVCE"], {"item": "Q641", "lon": 12.331944, "lat": 45.439722, "name": "Venezia",
                                          "kind": "comune"})
        self.assertEqual((table["ITGOA"]["item"], table["ITGOA"]["kind"]), ("Q1515803", "port"))
        self.assertEqual(table["ITFCO"]["item"], "Q19326")
        self.assertEqual((table["ITXYZ"]["item"], table["ITXYZ"]["kind"]), ("Q900", "other"))
        self.assertEqual(several, ["ITFCO", "ITGOA", "ITXYZ"])

    def test_bad_result(self):
        with self.assertRaises(ValueError):
            th.check_locode_result({"head": {"vars": ["item", "code", "coord"]}, "results": {"bindings": []}})

    def test_query_filters_italy_and_port_classes(self):
        self.assertIn('wdt:P1937 ?code', th.LOCODE_QUERY)
        self.assertIn('STRSTARTS(?code, "IT")', th.LOCODE_QUERY)
        self.assertIn("wd:Q44782 wd:Q283202", th.LOCODE_QUERY)


class IcaoTest(unittest.TestCase):
    def result(self, bindings):
        return {"head": {"vars": ["item", "icao", "coord", "label_it"]}, "results": {"bindings": bindings}}

    def b(self, q, icao, coord=None, label=None):
        out = {"item": {"value": f"http://www.wikidata.org/entity/{q}"}, "icao": {"value": icao}}
        if coord:
            out["coord"] = {"value": coord}
        if label:
            out["label_it"] = {"value": label}
        return out

    def test_table(self):
        res = self.result([self.b("Q849347", "LIPZ", "Point(12.35194 45.505278)", "aeroporto di Venezia-Marco Polo"),
                           self.b("Q99", "LIPB"), self.b("Q947740", "LIPB", "Point(11.326 46.46)", "aeroporto di Bolzano")])
        th.check_icao_result(res)
        table, several = th.icao_table(res)
        self.assertEqual(table["LIPZ"], {"item": "Q849347", "lon": 12.35194, "lat": 45.505278,
                                         "name": "aeroporto di Venezia-Marco Polo"})
        self.assertEqual(table["LIPB"]["item"], "Q947740")  # the item with coordinates wins over a lower number
        self.assertEqual(several, ["LIPB"])

    def test_bad_result(self):
        with self.assertRaises(ValueError):
            th.check_icao_result({"head": {"vars": ["item"]}, "results": {"bindings": []}})


class OverpassTest(unittest.TestCase):
    def test_plants_and_lines(self):
        doc = {"elements": [
            {"type": "node", "id": 1, "lat": 46.1, "lon": 11.1, "tags": {"power": "plant", "plant:source": "hydro",
                                                                      "plant:output:electricity": "12 MW", "x": "y"}},
            {"type": "way", "id": 2, "center": {"lat": 45.4, "lon": 12.2}, "tags": {"name": "Fusina"}},
            {"type": "relation", "id": 3, "tags": {"name": "no centre"}},
        ]}
        plants = osm.plants_of(doc)
        self.assertEqual([p["osm"] for p in plants], ["node/1", "way/2"])
        self.assertEqual(plants[0]["tags"], {"plant:source": "hydro", "plant:output:electricity": "12 MW"})
        lines = osm._lines({"elements": [{"type": "way", "id": 5, "tags": {"ref": "A4"},
                                          "geometry": [{"lat": 45.0, "lon": 11.0}, {"lat": 45.1, "lon": 11.2}]}]},
                           ("ref", "name"))
        self.assertEqual(lines, [{"id": 5, "ref": "A4", "name": None, "line": [(11.0, 45.0), (11.2, 45.1)]}])

    def test_queries(self):
        self.assertIn('way["highway"="motorway"]', osm.QUERIES["motorways.json"])
        self.assertIn('["usage"="main"]', osm.QUERIES["rail_main.json"])
        self.assertIn('nwr["power"="plant"]', osm.QUERIES["power_plants.json"])
        self.assertTrue(all("(44,10,48,14)" in q for q in osm.QUERIES.values()))


if __name__ == "__main__":
    unittest.main()
