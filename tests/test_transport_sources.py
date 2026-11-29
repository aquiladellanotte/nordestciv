"""Transport sources: Eurostat SDMX-CSV parsing, the REP_MAR code list, Wikidata ICAO results, UN/LOCODE
coordinates and the OpenStreetMap Overpass answers (hermetic: synthetic inputs only)."""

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


class UnLocodeTest(unittest.TestCase):
    def test_coordinates(self):
        self.assertEqual(th.parse_coordinates("4526N 01220E"), (12.33333, 45.43333))
        self.assertEqual(th.parse_coordinates("4514N 01217E"), (12.28333, 45.23333))
        self.assertEqual(th.parse_coordinates("3352S 15112W"), (-151.2, -33.86667))
        for bad in ("", "4575N 01220E", "45N 12E", None):
            with self.subTest(bad):
                self.assertIsNone(th.parse_coordinates(bad))

    def test_ports_only(self):
        csv = ("Change,Country,Location,Name,NameWoDiacritics,Subdivision,Status,Function,Date,IATA,Coordinates,Remarks\n"
               ",IT,VCE,Venezia,Venezia,VE,AI,12345--B,0907,,4526N 01220E,\n"
               ",IT,PLE,Polverigi,Polverigi,AN,RL,--3-----,0701,,4331N 01323E,\n"
               ",IT,ALI,Alicudi,Alicudi,,AI,1-------,9812,,,\n"
               ",AT,VIE,Wien,Wien,9,AI,1234----,0601,,4813N 01622E,\n")
        ports = th.locode_ports(csv)
        self.assertEqual(set(ports), {"ITVCE", "ITALI"})
        self.assertEqual((ports["ITVCE"]["lon"], ports["ITVCE"]["lat"]), (12.33333, 45.43333))
        self.assertIsNone(ports["ITALI"]["lon"])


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
