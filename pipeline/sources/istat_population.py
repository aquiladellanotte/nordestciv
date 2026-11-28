"""ISTAT resident population on 1 January, by municipality and single year of age (POSAS, demo.istat.it).

One zip per year with one CSV: `;`-separated, UTF-8 (with a BOM in some years only), a title line before the header,
ages 0-100 (100 = 100 and over) plus a total row with age 999. The last column is the total of both sexes.

Each year's file has the municipal geography of its own date (863 municipalities in the two regions in 2019, 842 in
2025): nothing is harmonised here, a builder brings every year to the current geography with the Situas crosswalk.
The provincial files of the same years are kept as published, as an independent check of the municipal sums.
2026 is not fetched: its file is an estimate, not a count.
"""

from __future__ import annotations

import csv
import io
import zipfile
from typing import Iterable

from ..core.source import Source, SourceInfo

YEARS = range(2019, 2026)
BASE = "https://demo.istat.it/data/posas"
LEVELS = ("Comuni", "Province")
# Province code prefixes (first three digits of the municipality code) of the mapped regions:
# 021 Bolzano, 022 Trento, 023-029 the seven provinces of Veneto.
PROVINCES = tuple(f"{p:03d}" for p in range(21, 30))
# Age bands of the interim: (key, first age, last age); 100 is "100 and over".
BANDS = (("0_14", 0, 14), ("15_17", 15, 17), ("18_34", 18, 34), ("35_64", 35, 64), ("65_plus", 65, 100))
TOTAL_AGE = 999
# Key columns. The provincial files are keyed by the 3-digit province code (COD_PROV: Venezia is 027, not its
# UTS code 227), the same as the first three digits of the municipality codes.
COMUNE_COLUMN, PROVINCE_COLUMN = "Codice comune", "Codice provincia"


def _file(year: int, level: str) -> str:
    return f"POSAS_{year}_it_{level}.zip"


def band_of(age: int) -> str:
    for key, lo, hi in BANDS:
        if lo <= age <= hi:
            return key
    raise ValueError(f"age {age} is outside 0-100")


def read_posas(lines: Iterable[str], code_column: str, keep=lambda code: True) -> dict[str, dict]:
    """{code: {"total", "bands"}} from the lines of a POSAS CSV (title line, header, one row per code and age).

    `code_column` is the header of the key column; `keep(code)` selects the rows. The total is the last column
    ("Totale"), read from the age-999 row; the bands must add up to it.
    """
    it = iter(lines)
    title = next(it, "")
    if not title.lstrip('﻿"').startswith("Popolazione"):
        raise ValueError(f"POSAS: unexpected title line {title[:80]!r}")
    reader = csv.reader(it, delimiter=";")
    header = next(reader)
    if header[-1] != "Totale" or code_column not in header or "Età" not in header:
        raise ValueError(f"POSAS: unexpected header {header}")
    k_code, k_age = header.index(code_column), header.index("Età")
    bands: dict[str, dict[str, int]] = {}
    totals: dict[str, int] = {}
    for row in reader:
        if not row or not any(row):
            continue
        if len(row) != len(header):
            raise ValueError(f"POSAS: row of {len(row)} fields, header has {len(header)}: {row[:4]}")
        code = row[k_code]
        if not keep(code):
            continue
        age, n = int(row[k_age]), int(row[-1])
        if age == TOTAL_AGE:
            if code in totals:
                raise ValueError(f"POSAS: two total rows for {code}")
            totals[code] = n
            continue
        b = bands.setdefault(code, {key: 0 for key, _, _ in BANDS})
        b[band_of(age)] += n
    if set(bands) != set(totals):
        raise ValueError(f"POSAS: codes without a total row or without age rows: {sorted(set(bands) ^ set(totals))[:5]}")
    out = {}
    for code in sorted(totals):
        if sum(bands[code].values()) != totals[code]:
            raise ValueError(f"POSAS: age rows of {code} add up to {sum(bands[code].values())}, total row {totals[code]}")
        out[code] = {"total": totals[code], "bands": bands[code]}
    return out


def _lines(path) -> Iterable[str]:
    """Text lines of the single CSV in a POSAS zip (a BOM, when present, is dropped)."""
    with zipfile.ZipFile(path) as z:
        (name,) = [n for n in z.namelist() if n.lower().endswith(".csv")]
        with z.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            yield from text


class IstatPopulation(Source):
    info = SourceInfo(
        id="istat_population",
        title="Popolazione residente al 1° gennaio per età, sesso e stato civile (POSAS), comuni e province",
        publisher="Istat",
        homepage="https://demo.istat.it/app/?i=POS",
        license="CC BY 4.0. Fonte: Istat, popolazione residente al 1° gennaio; elaborazione propria",
        description=f"Residenti per comune ed età singola, al 1° gennaio degli anni {YEARS[0]}–{YEARS[-1]}, ciascun "
        f"anno alla geografia comunale della sua data. Si tengono il totale e cinque classi di età (0–14, 15–17, "
        f"18–34, 35–64, 65 e più). I totali provinciali pubblicati servono da riscontro. Il {YEARS[-1] + 1} non si "
        f"usa: è una stima.",
        used_for=["Popolazione dei comuni, dei SLL e delle province", "Crescita della popolazione",
                  "Indice di vecchiaia", "Riscontro dei totali provinciali"],
    )

    def fetch(self, force=False):
        for year in YEARS:
            for level in LEVELS:
                self.download(f"{BASE}/{_file(year, level)}", _file(year, level), force=force, expect_binary=True)

    def process(self):
        comuni, provinces = {}, {}
        for year in YEARS:
            comuni[str(year)] = read_posas(_lines(self.raw_dir / _file(year, "Comuni")), COMUNE_COLUMN,
                                           lambda c: c[:3] in PROVINCES)
            provinces[str(year)] = {
                code: v["total"]
                for code, v in read_posas(_lines(self.raw_dir / _file(year, "Province")), PROVINCE_COLUMN,
                                          lambda c: c in PROVINCES).items()
            }
        return {
            "vintage": f"Popolazione residente al 1° gennaio, {YEARS[0]}–{YEARS[-1]}",
            "_files": [_file(y, level) for y in YEARS for level in LEVELS],
            "years": list(YEARS),
            "province_key": "Codice provincia (COD_PROV, 3 cifre: le prime tre del codice comune)",
            "comuni": comuni,
            "provinces": provinces,
        }

