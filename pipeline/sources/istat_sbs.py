"""ISTAT economic results of firms at territorial level, "Frame territoriale" (F05): value added and persons employed.

One workbook of the release's zip holds the tables, by municipality (total, industry, services), by province and by
local labour system (SLL 2021). Firms of industry and services only: no agriculture (A), finance (K), public
administration (O), households (T) or extraterritorial bodies (U), so this is not GDP.

Reading pitfalls: the header row is not always at the same position (it is the row whose first cell is
"Ripartizione"); cells hidden for statistical confidentiality hold "*" ("**" for an indicator with value added <= 0)
and stay null, never rebuilt from other figures; the region code column says 21/22 for Bolzano/Trento, so
municipalities are picked by the province prefix of their code; province rows have a name and no code. Money is
published in thousands of euro and stored in euro.
"""

from __future__ import annotations

import io
import zipfile
from typing import Iterable, Iterator

from ..core.source import Source, SourceInfo
from ._istat_util import in_regions
from ._resource_util import xlsx_rows

YEAR = 2023
URL = "https://www.istat.it/wp-content/uploads/2026/01/Tavole.zip"
FILE = "Tavole.zip"
WORKBOOK = "Tavole/1. Appendice Statistica Frame territoriale.xlsx"
SHEETS = {
    "total": "Tav.39_Comuni_Totale",
    "industry": "Tav.40_Comuni_Industria",
    "services": "Tav.41_Comuni_Servizi",
    "provinces": "Tav.5_Province_Tot",
    "sll": "Tav.42_Sistemi_Locali",
}
HEADER_FIRST = "Ripartizione"
# The region code column of these tables: Veneto 05, and Trentino-Alto Adige (04) as its two autonomous provinces.
REGION_CODES = ("05", "21", "22")
N_PROVINCES = 9

COMUNE = "Codice Comune Istat"
UNITS = "Numero unità locali"
EMPLOYED = "Addetti"
VALUE_ADDED = "Valore aggiunto (migliaia di euro)"
REGION = "Codice Regione"
PROVINCE = "Unità territoriale sovracomunale"
SLL = "Sistemi Locali (SL) 2021"
SLL_NAME = "Denominazione SL 2021"


class Suppressed:
    """Marker for a cell hidden by the source ("*" or "**")."""

    def __repr__(self):
        return "SUPPRESSED"


SUPPRESSED = Suppressed()


def cell(text: str):
    """A table cell: int or float, SUPPRESSED for "*"/"**", None for an empty cell."""
    text = (text or "").strip()
    if not text:
        return None
    if set(text) == {"*"}:
        return SUPPRESSED
    value = float(text)
    return int(value) if value.is_integer() else value


def plain(value):
    """A cell value as stored: SUPPRESSED becomes null."""
    return None if value is SUPPRESSED else value


def euro(thousands):
    """Thousands of euro -> whole euro (null stays null, SUPPRESSED becomes null)."""
    thousands = plain(thousands)
    return None if thousands is None else round(thousands * 1000)


def table_records(rows: Iterable[dict[str, str]], first: str = HEADER_FIRST) -> Iterator[dict[str, str]]:
    """Rows below the header, as {header: text}. The header is the first row whose column A is `first`;
    header texts are whitespace-normalised ("Valore aggiunto  (migliaia..." -> "Valore aggiunto (migliaia...")."""
    header = None
    for row in rows:
        if header is None:
            if row.get("A", "").strip() == first:
                header = {col: " ".join(text.split()) for col, text in row.items() if text.strip()}
            continue
        yield {name: row.get(col, "") for col, name in header.items()}
    if header is None:
        raise ValueError(f"no header row starting with {first!r}")


def _need(rec: dict, *names: str) -> None:
    missing = [n for n in names if n not in rec]
    if missing:
        raise KeyError(f"columns {missing} not found (have {sorted(rec)})")


def comuni_table(records: Iterable[dict[str, str]], keep=in_regions) -> dict[str, dict]:
    """{municipality code: {"local_units", "persons_employed", "value_added"}} (raw cells, value added in thousands)."""
    out: dict[str, dict] = {}
    for rec in records:
        _need(rec, COMUNE, UNITS, EMPLOYED, VALUE_ADDED)
        code = rec[COMUNE].strip()
        if not keep(code):
            continue
        if code in out:
            raise ValueError(f"municipality {code} listed twice")
        out[code] = {"local_units": cell(rec[UNITS]), "persons_employed": cell(rec[EMPLOYED]),
                     "value_added": cell(rec[VALUE_ADDED])}
    return out


def provinces_table(records: Iterable[dict[str, str]], regions=REGION_CODES) -> dict[str, dict]:
    """{province name as published: {"persons_employed", "value_added" (euro)}} for the provinces of `regions`."""
    out: dict[str, dict] = {}
    for rec in records:
        _need(rec, REGION, PROVINCE, EMPLOYED, VALUE_ADDED)
        if rec[REGION].strip().zfill(2) not in regions or not rec[PROVINCE].strip():
            continue
        name = rec[PROVINCE].strip()
        if name in out:
            raise ValueError(f"province {name!r} listed twice")
        out[name] = {"persons_employed": plain(cell(rec[EMPLOYED])), "value_added": euro(cell(rec[VALUE_ADDED]))}
    return out


def sll_table(records: Iterable[dict[str, str]]) -> dict[str, dict]:
    """{4-digit SLL 2021 code: {"name", "persons_employed", "value_added" (euro)}} for every SLL listed."""
    out: dict[str, dict] = {}
    for rec in records:
        _need(rec, SLL, SLL_NAME, EMPLOYED, VALUE_ADDED)
        code = rec[SLL].strip()
        if not (len(code) == 4 and code.isdigit()):
            continue  # the ITALIA row and the notes
        if code in out:
            raise ValueError(f"SLL {code} listed twice")
        out[code] = {"name": rec[SLL_NAME].strip(), "persons_employed": plain(cell(rec[EMPLOYED])),
                     "value_added": euro(cell(rec[VALUE_ADDED]))}
    return out


def merge_comuni(total: dict, industry: dict, services: dict) -> dict[str, dict]:
    """One record per municipality of the total table. A municipality missing from the industry (or services)
    table has no local units there: its value stays null, not 0. "suppressed" is true when any of the stored
    figures was hidden by the source."""
    unknown = sorted((set(industry) | set(services)) - set(total))
    if unknown:
        raise ValueError(f"municipalities in the industry/services tables but not in the total: {unknown[:5]}")
    out = {}
    for code in sorted(total):
        t = total[code]
        ind = industry.get(code, {}).get("value_added")
        ser = services.get(code, {}).get("value_added")
        cells = (t["persons_employed"], t["value_added"], ind, ser)
        if t["local_units"] is SUPPRESSED or t["local_units"] is None:
            raise ValueError(f"municipality {code}: no number of local units")
        out[code] = {
            "local_units": t["local_units"],
            "persons_employed": plain(t["persons_employed"]),
            "value_added": euro(t["value_added"]),
            "value_added_industry": euro(ind),
            "value_added_services": euro(ser),
            "suppressed": any(c is SUPPRESSED for c in cells),
        }
    return out


class IstatSbs(Source):
    info = SourceInfo(
        id="istat_sbs",
        title=f"Risultati economici delle imprese a livello territoriale (Frame territoriale), anno {YEAR}",
        publisher="Istat",
        homepage="https://www.istat.it/tavole-di-dati/risultati-economici-delle-imprese-e-delle-multinazionali-a-"
        "livello-territoriale-anno-2023/",
        license="CC BY 4.0. Fonte: Istat, Risultati economici delle imprese a livello territoriale (Frame "
        "territoriale); elaborazione propria",
        description=f"Valore aggiunto, addetti e unità locali delle imprese di industria e servizi nel {YEAR}, per "
        "comune (totale, industria, servizi), per provincia e per sistema locale del lavoro 2021. Mancano "
        "agricoltura, finanza e assicurazioni e pubblica amministrazione: non è il PIL. I valori oscurati dalla "
        "fonte per segreto statistico restano vuoti.",
        used_for=["Oro: valore aggiunto delle imprese di industria e servizi", "Lente: valore aggiunto per addetto",
                  "Totali provinciali e per SLL di confronto"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            workbook = io.BytesIO(z.read(WORKBOOK))

        def records(kind):
            return table_records(xlsx_rows(workbook, SHEETS[kind]))

        total, industry, services = (comuni_table(records(k)) for k in ("total", "industry", "services"))
        comuni = merge_comuni(total, industry, services)
        provinces = provinces_table(records("provinces"))
        if len(provinces) != N_PROVINCES:
            raise ValueError(f"{SHEETS['provinces']}: {len(provinces)} provinces of the regions, not {N_PROVINCES}")
        sll = sll_table(records("sll"))
        hidden = sorted(c for c, r in comuni.items() if r["value_added"] is None)
        print(f"    {len(comuni)} municipalities (value added hidden in {hidden or 'none'}), "
              f"{len(provinces)} provinces, {len(sll)} SLL")
        return {
            "vintage": f"Frame territoriale {YEAR}",
            "_files": [FILE],
            "year": YEAR,
            "geography": f"confini {YEAR}",
            "comuni": comuni,
            "provinces": provinces,
            "sll": sll,
        }
