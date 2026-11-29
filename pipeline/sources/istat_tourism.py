"""ISTAT occupancy in collective accommodation (F09): arrivals and nights spent by municipality of destination.

The municipal figures are not in the SDMX service (there only capacity is by municipality): they are a static zip of
xlsx files attached to the data browser, downloaded once. Its host is ISTAT's rate-limited SDMX host
(esploradati.istat.it), so the download is throttled like every other request there; no SDMX endpoint is called.

Reading pitfalls (docs/FONTI.md, F09): the workbook is `2_dati_comunali.xlsx`, sheet "Comunali annuali | Annual
data"; the header spans three rows (group "Arrivi"/"Presenze", type of establishment, residence of guests), so
columns are found by the three header texts, not by letter; "(*)" hides a detail for statistical confidentiality
(the totals of the two regions are never hidden), "-" means "not observed" (zero); municipalities below the
confidentiality threshold have no row at all, so they are absent from the interim (unknown, never 0). Codes are as
published in each year's geography (older years still use the pre-2024 codes of Sovizzo and Alano di Piave): the
districts builder brings them to the 2026 codes with the comuni builder's crosswalk. Every row carries a flag
column; the legend under the table explains the letters, and the texts are kept so the UI can show the caveat
(2025, flag (f): private non-business rentals are included from that year, so totals are not comparable with earlier
years).
"""

from __future__ import annotations

import io
import re
import zipfile
from typing import Iterable

from ..core import fetch
from ..core.source import Source, SourceInfo
from ._istat_util import SDMX_HOST, SDMX_MIN_INTERVAL, in_regions
from ._resource_util import xlsx_rows

YEAR = 2025  # the latest year in the file (SPEC section 7); process() refuses a file with a later one
URL = f"https://{SDMX_HOST}/databrowser/DWL/Servizi/DCSC_Occupancy_in_collective_accommodation.zip"
FILE = "DCSC_Occupancy_in_collective_accommodation.zip"
WORKBOOK = "2_dati_comunali.xlsx"
SHEET = "Comunali annuali | Annual data"

H_YEAR = "Anno / Year"
H_CODE = "Cod. Istat"
H_FLAG = "flags"
G_ARRIVALS = "Arrivi"
G_NIGHTS = "Presenze"
T_TOTAL_EST = "Totale esercizi"
R_TOTAL = "Totale"
HIDDEN = "(*)"
NOT_OBSERVED = "-"


def _first(text: str) -> str:
    return " ".join((text or "").split())


def find_columns(rows: Iterable[dict[str, str]]) -> tuple[dict[str, str], int]:
    """Column letters of year, code, flag, total arrivals and total nights from the three header rows.

    Returns ({"year", "code", "flag", "arrivals", "nights"}: letter, number of rows read up to the last header row).
    Group and type cells are merged cells (text in the first column only), so they are carried to the right.
    """
    group_row = type_row = None
    for n, row in enumerate(rows, 1):
        texts = {c: _first(t) for c, t in row.items()}
        if group_row is None and any(t.startswith(G_ARRIVALS) for t in texts.values()):
            group_row = texts
        elif group_row is not None and type_row is None and H_FLAG in texts.values():
            type_row = texts
        elif type_row is not None and texts.get("A") == H_YEAR:
            return _columns(group_row, type_row, texts), n
    raise ValueError(f"{SHEET}: header rows not found")


def _order(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + ord(ch) - 64
    return n


def _columns(group_row: dict, type_row: dict, leaf_row: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    group = kind = ""
    for col in sorted(set(group_row) | set(type_row) | set(leaf_row), key=_order):
        group = group_row.get(col) or group
        kind = type_row.get(col) or kind
        leaf = leaf_row.get(col, "")
        if leaf == H_YEAR:
            out["year"] = col
        elif leaf == H_CODE:
            out["code"] = col
        if type_row.get(col) == H_FLAG:
            out["flag"] = col
        if kind.startswith(T_TOTAL_EST) and leaf.startswith(R_TOTAL):
            if group.startswith(G_ARRIVALS):
                out.setdefault("arrivals", col)
            elif group.startswith(G_NIGHTS):
                out.setdefault("nights", col)
    missing = {"year", "code", "flag", "arrivals", "nights"} - set(out)
    if missing:
        raise ValueError(f"{SHEET}: columns {sorted(missing)} not found in the header")
    return out


def count(text: str) -> int | None:
    """A published count: int, 0 for "-" (not observed), None for "(*)" (hidden)."""
    text = (text or "").strip()
    if text == HIDDEN:
        return None
    if text == NOT_OBSERVED:
        return 0
    value = float(text)
    if not value.is_integer() or value < 0:
        raise ValueError(f"not a count: {text!r}")
    return int(value)


def legend(rows: Iterable[dict[str, str]]) -> dict[str, str]:
    """{"(f)": Italian text} from the flag legend under the table (Italian part, before the " / " English one)."""
    out = {}
    for row in rows:
        text = _first(row.get("A", ""))
        m = re.match(r"^(\([a-z]\))\s+(.*)$", text)
        if m:
            out[m.group(1)] = m.group(2).split(" / ")[0].rstrip(" /")
    return out


def parse(rows: Iterable[dict[str, str]], year: int = YEAR, keep=in_regions) -> dict:
    """{"comuni": {code: {"arrivals", "nights", "flag"}}, "years": [...], "flags": {...}} for `year`.

    Raises if a municipality is listed twice in the year, if a kept total is hidden, or if the file has a year later
    than `year` (the constant must then move to the latest year).
    """
    rows = iter(rows)
    cols, _ = find_columns(rows)
    comuni: dict[str, dict] = {}
    years: set[int] = set()
    notes = []
    for row in rows:
        y = row.get(cols["year"], "").strip()
        if not (len(y) == 4 and y.isdigit()):
            notes.append(row)
            continue
        years.add(int(y))
        if int(y) != year:
            continue
        code = row.get(cols["code"], "").strip()
        if not keep(code):
            continue
        if code in comuni:
            raise ValueError(f"{SHEET}: municipality {code} listed twice in {year}")
        arrivals, nights = count(row.get(cols["arrivals"])), count(row.get(cols["nights"]))
        if arrivals is None or nights is None:
            raise ValueError(f"{SHEET}: hidden total for {code} in {year}")
        comuni[code] = {"arrivals": arrivals, "nights": nights, "flag": row.get(cols["flag"], "").strip() or None}
    if not years or max(years) > year:
        raise ValueError(f"{SHEET}: years {sorted(years)}; YEAR = {year} is not the latest")
    flags = legend(notes)
    unknown = {r["flag"] for r in comuni.values() if r["flag"]} - set(flags)
    if unknown:
        raise ValueError(f"{SHEET}: flags without a legend: {sorted(unknown)}")
    return {"comuni": comuni, "years": sorted(years), "flags": flags}


class IstatTourism(Source):
    info = SourceInfo(
        id="istat_tourism",
        title=f"Movimento dei clienti negli esercizi ricettivi, dati comunali, anno {YEAR}",
        publisher="Istat",
        homepage=URL,  # the file is attached to the data browser; no landing page of its own was verified
        license="CC BY 4.0. Fonte: Istat, Movimento dei clienti negli esercizi ricettivi; elaborazione propria",
        description=f"Arrivi e presenze (notti) dei clienti negli esercizi ricettivi nel {YEAR}, per comune di "
        "destinazione. I comuni sotto la soglia di riservatezza statistica non sono pubblicati: per loro il dato "
        "manca. Dal 2025 i dati comprendono gli alloggi privati in affitto in forma non imprenditoriale: i totali non "
        "sono confrontabili con quelli degli anni precedenti.",
        used_for=["Distretto turistico: presenze per abitante", "Lente: presenze turistiche per abitante"],
    )

    def fetch(self, force=False):
        fetch.throttle(SDMX_HOST, SDMX_MIN_INTERVAL)
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            workbook = io.BytesIO(z.read(WORKBOOK))
        out = parse(xlsx_rows(workbook, SHEET))
        flags = sorted({r["flag"] for r in out["comuni"].values() if r["flag"]})
        print(f"    {YEAR}: {len(out['comuni'])} municipalities of the regions with a row; flags {flags}")
        return {
            "vintage": f"Movimento dei clienti negli esercizi ricettivi {YEAR}",
            "_files": [FILE],
            "year": YEAR,
            "geography": f"codici comunali come pubblicati per il {YEAR}",
            **out,
        }
