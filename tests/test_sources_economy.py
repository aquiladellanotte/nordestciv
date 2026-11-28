"""The ISTAT economic sources' parsers (istat_sbs, istat_asia, istat_census_jobs) on tiny synthetic inputs.

Hermetic: the workbook is built here in memory, the SDMX answers are CSV strings; no network, no data/raw.
"""

import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import escape

from pipeline.core import fetch
from pipeline.sources import _istat_util, istat_asia, istat_census_jobs, istat_sbs
from pipeline.sources._resource_util import xlsx_rows

_NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
_RNS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def make_xlsx(sheets: dict[str, list[list]]) -> io.BytesIO:
    """A minimal xlsx: {sheet name: rows}; str cells are inline strings, numbers are numbers, None is no cell."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        entries, rels = [], []
        for i, (name, rows) in enumerate(sheets.items(), 1):
            entries.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
            rels.append(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml" '
                        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/>')
            xml_rows = []
            for r, row in enumerate(rows, 1):
                cells = []
                for c, value in enumerate(row):
                    ref = f"{chr(65 + c)}{r}"
                    if value is None:
                        continue
                    if isinstance(value, str):
                        cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
                    else:
                        cells.append(f'<c r="{ref}"><v>{value}</v></c>')
                xml_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet {_NS}><sheetData>{"".join(xml_rows)}</sheetData></worksheet>')
        z.writestr("xl/workbook.xml", f'<workbook {_NS} {_RNS}><sheets>{"".join(entries)}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   f'{"".join(rels)}</Relationships>')
    buf.seek(0)
    return buf


COMUNI_HEADER = ["Ripartizione", "Codice Regione", "Denominazione Regione", "Denominazione Comune",
                 "Codice Comune Istat", "Numero unità locali", "Addetti", "Valore aggiunto  (migliaia di euro)",
                 "Valore aggiunto per addetto (migliaia di euro)"]


def comuni_sheet(rows, title_rows=1):
    return [["Tavola 39 - Principali aggregati. Anno 2023"]] + [[]] * (title_rows - 1) + [COMUNI_HEADER] + rows + [
        ["(*) Dato oscurato per la tutela del segreto statistico"]]


class SbsTableTest(unittest.TestCase):
    def setUp(self):
        total = comuni_sheet([
            ["Nord-ovest", "01", "Piemonte", "Agliè", "001001", 192, 771, 40493, 52.5],
            ["Nord-est", "21", "Bolzano/Bozen", "Aldino", "021001", 150, 420, 20000, 47.6],
            ["Nord-est", "22", "Trento", "Ala", "022001", 600, 2500, 150000, 60.0],
            ["Nord-est", "05", "Veneto", "Arsiero", "024007", 213, "*", "*", "**"],
            ["Nord-est", "05", "Veneto", "Verona", "023091", 27714, 108496, 6719391, 61.9],
            ["Nord-est", "06", "Friuli-Venezia Giulia", "Udine", "030129", 9000, 50000, 3000000, 60.0],
        ])
        industry = comuni_sheet([
            ["Nord-est", "22", "Trento", "Ala", "022001", 100, 900, 60000, 66.6],
            ["Nord-est", "05", "Veneto", "Arsiero", "024007", 30, "*", "*", "*"],
            ["Nord-est", "05", "Veneto", "Verona", "023091", 2000, 20000, 1538100, 76.9],
        ], title_rows=2)  # the header sits one row lower here: Aldino (021001) has no industrial local units
        services = comuni_sheet([
            ["Nord-est", "21", "Bolzano/Bozen", "Aldino", "021001", 150, 420, 20000, 47.6],
            ["Nord-est", "22", "Trento", "Ala", "022001", 500, 1600, 90000, 56.2],
            ["Nord-est", "05", "Veneto", "Arsiero", "024007", 183, 400, 11321, 28.3],
            ["Nord-est", "05", "Veneto", "Verona", "023091", 25714, 88496, 5181291.6, 58.5],
        ])
        provinces = [["Tavola 5"], [], ["Ripartizione", "Codice Regione", "Regione", "Unità territoriale sovracomunale",
                                       "Numero unità locali", "Addetti", "Valore aggiunto  (migliaia di euro)"],
                     ["Nord-est", "05", "Veneto", "Belluno", 15565, 73167, 4615343],
                     ["Nord-est", "21", "Bolzano/Bozen", "Bolzano/Bozen", 50868, 213299, 16163323],
                     ["Nord-est", "22", "Trento", "Trento", 47008, 184193, 12426953],
                     ["Nord-est", "04", "Trentino-Alto Adige", "", 1, 2, 3],
                     ["Nord-est", "06", "Friuli-Venezia Giulia", "Udine", 1, 2, 3],
                     ["Note: i dati sono arrotondati"]]
        sll = [["Tavola 42"], ["Ripartizione", "Regione", "Sistemi Locali (SL) 2021", "Denominazione SL 2021",
                               "Numero unità locali", "Addetti", "Valore aggiunto  (migliaia di euro)"],
               ["Veneto", "Nord-est", "0510", "VERONA", 100, 5000, 300000],
               ["Veneto", "Nord-est", "0599", "PICCOLO", 3, "*", "*"],
               ["ITALIA", "", "", "", 5002251, 18106468, 1073432866]]
        self.wb = make_xlsx({"total": total, "industry": industry, "services": services, "prov": provinces, "sll": sll})

    def records(self, sheet):
        return istat_sbs.table_records(xlsx_rows(self.wb, sheet))

    def test_header_found_at_any_row_and_normalised(self):
        first = next(self.records("industry"))
        self.assertEqual(first["Codice Comune Istat"], "022001")
        self.assertIn("Valore aggiunto (migliaia di euro)", first)  # double space collapsed
        with self.assertRaises(ValueError):
            list(istat_sbs.table_records([{"A": "Tavola"}, {"A": "1"}]))

    def test_cells(self):
        self.assertIs(istat_sbs.cell("*"), istat_sbs.SUPPRESSED)
        self.assertIs(istat_sbs.cell("**"), istat_sbs.SUPPRESSED)
        self.assertIsNone(istat_sbs.cell(""))
        self.assertEqual(istat_sbs.cell("771"), 771)
        self.assertEqual(istat_sbs.cell("-12"), -12)
        self.assertEqual(istat_sbs.cell("52.533000000000001"), 52.533)
        with self.assertRaises(ValueError):
            istat_sbs.cell("n.d.")
        self.assertEqual(istat_sbs.euro(4615343), 4615343000)
        self.assertEqual(istat_sbs.euro(5181291.6), 5181291600)
        self.assertIsNone(istat_sbs.euro(istat_sbs.SUPPRESSED))
        self.assertIsNone(istat_sbs.euro(None))

    def test_comuni_by_code_prefix_not_region_column(self):
        total = istat_sbs.comuni_table(self.records("total"))
        self.assertEqual(sorted(total), ["021001", "022001", "023091", "024007"])  # Bolzano (21) and Trento (22) kept

    def test_merge(self):
        tables = [istat_sbs.comuni_table(self.records(s)) for s in ("total", "industry", "services")]
        comuni = istat_sbs.merge_comuni(*tables)
        self.assertEqual(comuni["023091"], {
            "local_units": 27714, "persons_employed": 108496, "value_added": 6719391000,
            "value_added_industry": 1538100000, "value_added_services": 5181291600, "suppressed": False})
        arsiero = comuni["024007"]  # hidden cells stay null, never rebuilt (e.g. from industry + services)
        self.assertIsNone(arsiero["persons_employed"])
        self.assertIsNone(arsiero["value_added"])
        self.assertIsNone(arsiero["value_added_industry"])
        self.assertEqual(arsiero["value_added_services"], 11321000)
        self.assertTrue(arsiero["suppressed"])
        aldino = comuni["021001"]  # absent from the industry table: null, not 0, and not "suppressed"
        self.assertIsNone(aldino["value_added_industry"])
        self.assertFalse(aldino["suppressed"])
        with self.assertRaises(ValueError):
            istat_sbs.merge_comuni({}, tables[1], {})

    def test_provinces_by_region_code_21_22(self):
        provinces = istat_sbs.provinces_table(self.records("prov"))
        self.assertEqual(provinces, {
            "Belluno": {"persons_employed": 73167, "value_added": 4615343000},
            "Bolzano/Bozen": {"persons_employed": 213299, "value_added": 16163323000},
            "Trento": {"persons_employed": 184193, "value_added": 12426953000},
        })

    def test_sll(self):
        sll = istat_sbs.sll_table(self.records("sll"))
        self.assertEqual(sll, {"0510": {"name": "VERONA", "persons_employed": 5000, "value_added": 300000000},
                               "0599": {"name": "PICCOLO", "persons_employed": None, "value_added": None}})


ASIA_CSV = """DATAFLOW,FREQ,REF_AREA,DATA_TYPE,ECON_ACTIVITY_NACE_2007,PERS_EMPL_SIZE_CLASS,TIME_PERIOD,OBS_VALUE,OBS_STATUS
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,001001,LUEMPDAA,0010,TOTAL,2024,752.47,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,001001,LUEMPDAA,C,TOTAL,2024,700,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,023091,LUEMPDAA,0010,TOTAL,2024,116343.48,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,023091,LUEMPDAA,C,TOTAL,2024,10000.004,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,023091,LUEMPDAA,10,TOTAL,2024,2500.5,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,023091,LUEMPDAA,107,TOTAL,2024,1200.25,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,023091,LUEMPDAA,C10T12,TOTAL,2024,9,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,022001,LUEMPDAA,0010,TOTAL,2024,3000,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,ITH3,LUEMPDAA,0010,TOTAL,2024,99999,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,INH_UN1000,LUEMPDAA,0010,TOTAL,2024,5,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,IT,LUEMPDAA,0010,TOTAL,2024,18845823.94,
IT1:183_285_DF_DICA_ASIAULP_3(1.0),A,IT,LUEMPDAA,C,TOTAL,2024,3800000,
"""


def records(text):
    return _istat_util.csv_records(io.StringIO(text))


class AsiaTest(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(istat_asia.classify("0010"), "total")
        self.assertEqual(istat_asia.classify("C"), "sections")
        self.assertEqual(istat_asia.classify("10"), "divisions")
        self.assertEqual(istat_asia.classify("107"), "groups")
        for code in ("C10T12", "1071", "0011", "", "c"):
            self.assertIsNone(istat_asia.classify(code))

    def test_parse(self):
        comuni, italy, n_italy, unclassified = istat_asia.parse_asia(records(ASIA_CSV))
        self.assertEqual(sorted(comuni), ["022001", "023091"])  # 001001 is outside; ITH3 and size classes ignored
        self.assertEqual(n_italy, 3)
        self.assertEqual(comuni["023091"], {"total": 116343.48, "sections": {"C": 10000.0}, "divisions": {"10": 2500.5},
                                            "groups": {"107": 1200.25}})
        self.assertEqual(comuni["022001"], {"total": 3000.0, "sections": {}, "divisions": {}, "groups": {}})
        self.assertEqual(italy["total"], 18845823.94)
        self.assertEqual(italy["sections"], {"C": 3800000.0})
        self.assertEqual(dict(unclassified), {"C10T12": 1})

    def test_unexpected_dimension_is_refused(self):
        with self.assertRaises(ValueError):
            istat_asia.parse_asia(records(ASIA_CSV.replace(",TOTAL,2024,752.47", ",0_9,2024,752.47")))
        with self.assertRaises(ValueError):  # another year
            istat_asia.parse_asia(records(ASIA_CSV.replace("TOTAL,2024,3000", "TOTAL,2023,3000")))

    def test_sdmx_download_throttles_and_refuses_non_csv(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(fetch.MIN_INTERVAL, clear=True):
            calls, discarded = [], []

            class FakeSource:
                id = "fake"

                def download(self, url, rel, force=False, headers=None):
                    calls.append((url, headers))
                    path = Path(tmp) / rel
                    path.write_bytes(body)
                    return path

                def discard(self, rel):
                    discarded.append(rel)

            body = ASIA_CSV.encode()
            path = _istat_util.sdmx_download(FakeSource(), istat_asia.QUERY, "a.csv")
            self.assertEqual(path.name, "a.csv")
            self.assertEqual(calls[0][0], "https://esploradati.istat.it/SDMXWS/rest/data/" + istat_asia.QUERY)
            self.assertEqual(calls[0][1], {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
            self.assertGreaterEqual(fetch.MIN_INTERVAL["esploradati.istat.it"], 15)
            body = b"<html>error</html>"
            with self.assertRaises(fetch.UnexpectedContentError):
                _istat_util.sdmx_download(FakeSource(), istat_asia.QUERY, "b.csv")
            self.assertEqual(discarded, ["b.csv"])

    def test_in_regions(self):
        self.assertTrue(_istat_util.in_regions("021001"))
        self.assertTrue(_istat_util.in_regions("029052"))
        for code in ("020001", "030129", "IT", "02100", "ITH31", "0210011"):
            self.assertFalse(_istat_util.in_regions(code))


CENSUS_CSV = """DATAFLOW,FREQ,REF_AREA,INDICATOR,GENDER,AGE_CLASS,EMPLOYMENT_STATUS,BRANCH_ECON_ACT,TIME_PERIOD,OBS_VALUE
X,A,023091,EMPLP,T,Y_GE15,99,0010,2021,112277
X,A,023091,EMPLP,T,Y_GE15,99,A,2021,1626
X,A,023091,EMPLP,T,Y_GE15,99,0011,2021,19815
X,A,023091,EMPLP,T,Y_GE15,99,0026,2021,22658
X,A,023091,EMPLP,T,Y_GE15,99,0091,2021,12974
X,A,023091,EMPLP,T,Y_GE15,99,0092,2021,23120
X,A,023091,EMPLP,T,Y_GE15,99,0093,2021,32084
X,A,022045,EMPLP,T,Y_GE15,99,0010,2021,89
X,A,022045,EMPLP,T,Y_GE15,99,0011,2021,28
X,A,022045,EMPLP,T,Y_GE15,99,0026,2021,18
X,A,022045,EMPLP,T,Y_GE15,99,0091,2021,4
X,A,022045,EMPLP,T,Y_GE15,99,0092,2021,10
X,A,022045,EMPLP,T,Y_GE15,99,0093,2021,29
X,A,025001,EMPLP,T,Y_GE15,99,0010,2021,50
X,A,025001,EMPLP,T,Y_GE15,99,0011,2021,20
X,A,025001,EMPLP,T,Y_GE15,99,0093,2021,20
X,A,001001,EMPLP,T,Y_GE15,99,0010,2021,1114
X,A,ITD3,EMPLP,T,Y_GE15,99,0010,2021,2000000
"""


class CensusTest(unittest.TestCase):
    def test_parse_and_fill(self):
        comuni = istat_census_jobs.parse_census(records(CENSUS_CSV))
        self.assertEqual(sorted(comuni), ["022045", "023091", "025001"])
        self.assertEqual(comuni["023091"], {"total": 112277, "A": 1626, "0011": 19815, "0026": 22658, "0091": 12974,
                                            "0092": 23120, "0093": 32084})
        self.assertNotIn("A", comuni["022045"])
        filled, gaps = istat_census_jobs.fill_missing_sectors(comuni)
        self.assertEqual(filled, ["022045"])  # 28 + 18 + 4 + 10 + 29 = 89: the missing sector A is 0
        self.assertEqual(comuni["022045"]["A"], 0)
        self.assertEqual(gaps, ["025001"])  # 20 + 20 != 50: the missing sectors stay absent
        self.assertEqual(sorted(comuni["025001"]), ["0011", "0093", "total"])

    def test_unknown_sector_or_dimension_is_refused(self):
        with self.assertRaises(ValueError):
            istat_census_jobs.parse_census(records(CENSUS_CSV.replace(",0093,2021,32084", ",0099,2021,32084")))
        with self.assertRaises(ValueError):
            istat_census_jobs.parse_census(records(CENSUS_CSV.replace("T,Y_GE15,99,A,", "M,Y_GE15,99,A,")))

    def test_labels_cover_every_sector(self):
        self.assertEqual(sorted(istat_census_jobs.SECTORS), ["0011", "0026", "0091", "0092", "0093", "A"])


if __name__ == "__main__":
    unittest.main()
