"""Parsers of the territory sources (POSAS population, 1 km population grid, Situas SLL and code crosswalk),
on small synthetic inputs: no network, no data/raw."""

import io
import unittest

from pipeline.core.geo import Laea
from pipeline.sources.istat_pop_grid import in_window, parse_cell_id, read_grid
from pipeline.sources.istat_population import band_of, read_posas
from pipeline.sources.situas import crosswalk_table, sll_tables

HEADER = ('"Codice comune";"Comune";"Età";"Celibi";"Coniugati";"Divorziati";"Vedovi";"Uniti civilmente";'
          '"Maschi già in unione civile (per scioglimento unione)";"Maschi già in unione civile (per decesso del '
          'partner)";"Totale maschi";"Nubili";"Coniugate";"Divorziate";"Vedove";"Unite civilmente";"Femmine già in '
          'unione civile (per scioglimento unione)";"Femmine già in unione civile (per decesso del partner)";'
          '"Totale femmine";"Totale"')


def posas_row(code: str, age: int, total: int) -> str:
    # 20 columns; the empty fields are how 2019-2021 leave the civil-union columns; the total is the last one
    return f'"{code}";"Comune {code}";{age};{total};0;0;0;;;;{total};0;0;0;0;;;;0;{total}'


def posas_text(rows: list[tuple[str, int, int]], bom: bool) -> str:
    lines = ['"Popolazione residente per età, sesso e stato civile al 1° gennaio 2019"', HEADER]
    lines += [posas_row(*r) for r in rows]
    text = "\n".join(lines) + "\n"
    return ("﻿" + text) if bom else text


EDGE_AGES = {14: 1, 15: 2, 17: 4, 18: 8, 34: 16, 35: 32, 64: 64, 65: 128, 100: 256, 0: 512}


class PosasTest(unittest.TestCase):
    def rows(self, code="021008"):
        rows = [(code, age, n) for age, n in EDGE_AGES.items()]
        return rows + [(code, 999, sum(EDGE_AGES.values()))]

    def test_band_edges(self):
        self.assertEqual([band_of(a) for a in (0, 14, 15, 17, 18, 34, 35, 64, 65, 100)],
                         ["0_14", "0_14", "15_17", "15_17", "18_34", "18_34", "35_64", "35_64", "65_plus", "65_plus"])
        with self.assertRaises(ValueError):
            band_of(101)

    def test_parse_with_and_without_bom(self):
        for bom, as_bytes in ((False, False), (True, False), (False, True), (True, True)):
            # bytes are decoded as the source does (utf-8-sig drops a BOM); a stray BOM left in text must not matter
            text = posas_text(self.rows() + self.rows("015146"), bom)
            lines = (io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8-sig", newline="")
                     if as_bytes else io.StringIO(text))
            out = read_posas(lines, "Codice comune", lambda c: c[:3] in ("021", "022"))
            self.assertEqual(list(out), ["021008"], "quoted codes kept as 6-digit text, other provinces dropped")
            self.assertEqual(out["021008"], {
                "total": 1023,  # from the age-999 row, not added to the bands
                "bands": {"0_14": 513, "15_17": 6, "18_34": 24, "35_64": 96, "65_plus": 384},
            })

    def test_bands_must_add_up_to_the_total_row(self):
        rows = self.rows()[:-1] + [("021008", 999, 1000)]
        with self.assertRaises(ValueError):
            read_posas(io.StringIO(posas_text(rows, False)), "Codice comune")

    def test_missing_total_row_and_bad_title_are_errors(self):
        with self.assertRaises(ValueError):
            read_posas(io.StringIO(posas_text(self.rows()[:-1], False)), "Codice comune")
        with self.assertRaises(ValueError):
            read_posas(io.StringIO("\n".join(posas_text(self.rows(), False).splitlines()[1:])), "Codice comune")


class GridTest(unittest.TestCase):
    def test_cell_id(self):
        self.assertEqual(parse_cell_id("CRS3035RES1000mN2540000E4460000"), (4460, 2540))
        for bad in ("CRS3035RES1000mN2540500E4460000", "CRS3035RES100mN2540000E4460000", "N2540000E4460000"):
            with self.assertRaises(ValueError):
                parse_cell_id(bad)

    def test_window_uses_the_cell_centre(self):
        laea = Laea()
        # cell 4460-4461 km E, 2540-2541 km N: centre near 11.80 E, 45.97 N
        self.assertTrue(in_window(4460, 2540, laea, (10, 14), (44, 48)))
        self.assertFalse(in_window(4460, 2540, laea, (12, 14), (44, 48)))
        lon, lat = laea.inverse(4460.5, 2540.5)
        self.assertTrue(in_window(4460, 2540, laea, (lon - 1e-9, 14), (44, 48)))
        self.assertFalse(in_window(4460, 2540, laea, (lon + 1e-9, 14), (44, 48)))

    def test_read_grid_keeps_populated_cells_in_the_window(self):
        text = (
            "GRD_ID;CNTR_ID;Pop_Tot;Pop_Tot_M\r\n"
            "CRS3035RES1000mN2540000E4460000;IT;418;223\r\n"
            "CRS3035RES1000mN2383000E4329000;IT;0;0\r\n"  # inside the window, empty
            "CRS3035RES1000mN1386000E4558000;IT;12;8\r\n"  # Sicily: outside
            "CRS3035RES1000mN2698000E4592000;IT;7;4\r\n"
        )
        total, cells = read_grid(io.StringIO(text, newline=""), (10, 14), (44, 48))
        self.assertEqual(total, 437)
        self.assertEqual(cells, [[4460, 2540, 418], [4592, 2698, 7]])


def comp(sll, com, reg_com, centre=0, **extra):
    r = {"COD_SLL": sll, "DEN_SLL": f"SLL {sll}", "PRO_COM_T": com, "CC_SLL": centre, "COD_REG_SLL": sll[:2],
         "COD_REG_COM": reg_com}
    r.update(extra)
    return r


class SituasTest(unittest.TestCase):
    def test_sll_tables(self):
        composition = [
            comp("0501", "023091", "05", 1), comp("0501", "023001", "05"), comp("0501", "017001", "03"),
            comp("0301", "020030", "03", 1), comp("0301", "023084", "05"),
            comp("0302", "020001", "03", 1),  # no member in the regions: left out
            {"COD_SLL": "0502", "PRO_COM_T": "024001", "CC_SLL": 1, "COD_REG_COM": "05"},  # name and region omitted
        ]
        classes = [{"COD_SLL": "0501", "CLASSE_2021": "C", "CLASSE_2021_NAME": "SL non manifatturieri",
                    "GRUPPO_2021": "C2", "GRUPPO_2021_NAME": "Urbani"}, {"COD_SLL": "0301", "CLASSE_2021": "B"}]
        sll, comune_sll = sll_tables(composition, classes, ("04", "05"))
        self.assertEqual(list(sll), ["0301", "0501", "0502"])
        self.assertEqual(sll["0501"], {"name": "SLL 0501", "region": "05", "centre": "023091",
                                       "members": ["017001", "023001", "023091"], "class": "C",
                                       "class_name": "SL non manifatturieri", "group": "C2", "group_name": "Urbani"})
        self.assertEqual(sll["0301"]["centre"], "020030")
        self.assertEqual((sll["0301"]["class"], sll["0301"]["group"]), ("B", None))
        self.assertEqual((sll["0502"]["name"], sll["0502"]["region"], sll["0502"]["class"]), (None, None, None))
        self.assertEqual(comune_sll, {"023001": "0501", "023084": "0301", "023091": "0501", "024001": "0502"})

    def test_crosswalk_merger_identity_and_record_without_start_code(self):
        rows = [
            {"PRO_COM_T_DT_IN": "024046", "PRO_COM_T_DT_FI": "024128", "COD_REG_DT_FI": "05"},  # merged
            {"PRO_COM_T_DT_IN": "024102", "PRO_COM_T_DT_FI": "024128", "COD_REG_DT_FI": "05"},
            {"PRO_COM_T_DT_IN": "021008", "PRO_COM_T_DT_FI": "021008", "COD_REG_DT_FI": "04"},  # unchanged
            {"PRO_COM_T_DT_IN": "001001", "PRO_COM_T_DT_FI": "001001", "COD_REG_DT_FI": "01"},  # elsewhere
            {"PRO_COM_T_DT_FI": "081025", "COD_REG_DT_FI": "19"},  # new municipality, no start code
            {"PRO_COM_T_DT_FI": "024130", "COD_REG_DT_FI": "05"},
        ]
        self.assertEqual(crosswalk_table(rows, ("04", "05")),
                         {"021008": "021008", "024046": "024128", "024102": "024128"})

    def test_crosswalk_rejects_a_split(self):
        rows = [{"PRO_COM_T_DT_IN": "024046", "PRO_COM_T_DT_FI": "024128", "COD_REG_DT_FI": "05"},
                {"PRO_COM_T_DT_IN": "024046", "PRO_COM_T_DT_FI": "024129", "COD_REG_DT_FI": "05"}]
        with self.assertRaises(ValueError):
            crosswalk_table(rows, ("04", "05"))


if __name__ == "__main__":
    unittest.main()
