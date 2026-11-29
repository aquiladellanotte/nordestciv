"""MEF, IRPEF returns by municipality (F10): number of taxpayers and total declared income ("reddito complessivo").

One zip with one CSV per tax year, published by the Department of Finance: `;`-separated, UTF-8, one row per
municipality of Italy in the geography of the year of the returns (tax year 2024, returns filed in 2025: the 842
municipalities of the two regions as on 1 January 2026, so no crosswalk is needed; the builder checks it).

Reading pitfalls (docs/FONTI.md, F10): the header ends with a ";" and so has one field more than the rows (an empty
last name, dropped here); there is a spurious row "Mancante/errata" (missing or wrong municipality: code 0), skipped
because it is not a municipality; items declared by 3 taxpayers or fewer are empty cells (hidden by the source) and
stay null, while "0" is a true zero. The two figures used here are never empty in the two regions: process() raises
if they are, rather than guess.
"""

from __future__ import annotations

import csv
import io
import zipfile
from typing import Iterable

from ..core.source import Source, SourceInfo
from ._istat_util import in_regions

YEAR = 2024  # tax year ("anno d'imposta"); the returns were filed in 2025
URL = ("https://www1.finanze.gov.it/finanze/analisi_stat/public/v_4_0_0/contenuti/"
       f"Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_{YEAR}.zip")
FILE = f"Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_{YEAR}.zip"
CREDIT = "MEF - Dipartimento delle Finanze"  # the attribution the licence asks for, word for word

C_YEAR = "Anno di imposta"
C_CODE = "Codice Istat Comune"
C_NAME = "Denominazione Comune"
C_TAXPAYERS = "Numero contribuenti"
C_INCOME_N = "Reddito complessivo - Frequenza"
C_INCOME = "Reddito complessivo - Ammontare in euro"


def _count(text: str, where: str, column: str) -> int | None:
    """A published integer; None for an empty (hidden) cell."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"{where}: {column} is not an integer: {text!r}") from None


def parse(lines: Iterable[str], year: int = YEAR, keep=in_regions) -> dict[str, dict]:
    """{6-digit municipality code: {"name", "taxpayers", "income_declarants", "income_total"}} from the CSV lines.

    `income_total` is the amount of "reddito complessivo" in euro, `income_declarants` the number of returns that
    declare it, `taxpayers` all taxpayers of the municipality. Raises on a missing column, a row of another tax year,
    a municipality listed twice, or an empty taxpayers / income cell in a kept row.
    """
    reader = csv.reader(lines, delimiter=";")
    header = [h.strip() for h in next(reader)]
    while header and not header[-1]:
        header.pop()  # the trailing ";" of the header line
    missing = [c for c in (C_YEAR, C_CODE, C_NAME, C_TAXPAYERS, C_INCOME_N, C_INCOME) if c not in header]
    if missing:
        raise ValueError(f"MEF IRPEF: columns {missing} not in the header")
    col = {name: header.index(name) for name in header}
    out: dict[str, dict] = {}
    for row in reader:
        if not row or not any(cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise ValueError(f"MEF IRPEF: row of {len(row)} fields, header has {len(header)}: {row[:5]}")
        code = row[col[C_CODE]].strip()
        if not keep(code):
            continue  # other regions, and the "Mancante/errata" row (code 0)
        where = f"MEF IRPEF {code}"
        if row[col[C_YEAR]].strip() != str(year):
            raise ValueError(f"{where}: tax year {row[col[C_YEAR]]!r}, expected {year}")
        if code in out:
            raise ValueError(f"{where}: municipality listed twice")
        rec = {
            "name": row[col[C_NAME]].strip(),
            "taxpayers": _count(row[col[C_TAXPAYERS]], where, C_TAXPAYERS),
            "income_declarants": _count(row[col[C_INCOME_N]], where, C_INCOME_N),
            "income_total": _count(row[col[C_INCOME]], where, C_INCOME),
        }
        empty = [k for k in ("taxpayers", "income_total") if rec[k] is None]
        if empty:
            raise ValueError(f"{where}: empty {empty}; the lens rule needs both")
        out[code] = rec
    return out


class MefIrpef(Source):
    info = SourceInfo(
        id="mef_irpef",
        title=f"Dichiarazioni IRPEF su base comunale, anno d'imposta {YEAR}",
        publisher="MEF - Dipartimento delle Finanze",
        homepage="https://www1.finanze.gov.it/finanze/pagina_dichiarazioni/public/dichiarazioni.php",
        license=f"CC BY 3.0 IT. Fonte: {CREDIT}; elaborazione propria",
        description=f"Numero di contribuenti e reddito complessivo dichiarato ai fini IRPEF per l'anno d'imposta {YEAR} "
        f"(dichiarazioni presentate nel {YEAR + 1}), per comune, ai confini del 1° gennaio 2026. È il reddito "
        "dichiarato al fisco da chi presenta la dichiarazione, non il reddito delle famiglie: mancano i redditi "
        "esenti, quelli tassati a parte (per esempio gli affitti con cedolare secca) e chi non dichiara.",
        used_for=["Lente: reddito medio dichiarato per contribuente"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise ValueError(f"{FILE}: expected one CSV, found {names}")
            with z.open(names[0]) as f:
                comuni = parse(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
        print(f"    tax year {YEAR}: {len(comuni)} municipalities of the regions; "
              f"{sum(r['taxpayers'] for r in comuni.values()):,} taxpayers")
        return {
            "vintage": f"IRPEF anno d'imposta {YEAR}",
            "_files": [FILE],
            "year": YEAR,
            "geography": "confini del 1° gennaio 2026 (842 comuni)",
            "credit": CREDIT,
            "comuni": comuni,
        }
