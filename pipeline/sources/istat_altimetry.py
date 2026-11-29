"""ISTAT altimetry of municipalities (F11): mean, median, minimum and maximum elevation of each municipality.

One xlsx, sheet "Comuni 31_12_2021": ISTAT's own processing of the NASADEM elevation model over the municipal
boundaries of 31 December 2021 (845 municipalities in the two regions, before the three Veneto mergers of 2024). The
builder brings it to the 842 municipalities of 2026 with the Situas crosswalk; the mean of a merged municipality is
the mean of its parts weighted by their area (AREA_KMQ of this file), a written rule stated in the lens text.

Reading pitfalls (docs/FONTI.md, F11): two header rows (a group title, then the column names); PRO_COM is numeric,
without leading zeros, and is padded to 6 digits here; the province is read from the padded code, not from
COD_UTS (Venezia is 227 there). Some minimum altitudes are negative (reclaimed land below sea level): kept as they are.
"""

from __future__ import annotations

from typing import Iterable

from ..core.source import Source, SourceInfo
from ._istat_util import in_regions
from ._resource_util import xlsx_rows

URL = "https://www.istat.it/wp-content/uploads/2026/02/Altimetria_Comuni-al-31_12_2021.xlsx"
FILE = "Altimetria_Comuni-al-31_12_2021.xlsx"
SHEET = "Comuni 31_12_2021"
GEOGRAPHY = "31/12/2021"

H_CODE, H_NAME, H_AREA = "PRO_COM", "COMUNE", "AREA_KMQ"
H_MIN, H_MAX, H_MEAN, H_MEDIAN = "ALT MIN", "ALT MAX", "MEDIA", "MEDIANA"


def _num(text: str, where: str, column: str) -> float:
    try:
        return float((text or "").strip())
    except ValueError:
        raise ValueError(f"{where}: {column} is not a number: {text!r}") from None


def parse(rows: Iterable[dict[str, str]], keep=in_regions) -> dict[str, dict]:
    """{6-digit code: {"name", "area_km2", "mean", "median", "min", "max"}} (metres above sea level).

    The header is the first row with a "PRO_COM" cell. Raises on a missing column, a duplicate code or a kept row
    without a number in one of the columns.
    """
    header = None
    out: dict[str, dict] = {}
    for row in rows:
        if header is None:
            if H_CODE in row.values():
                header = {text.strip(): col for col, text in row.items() if text.strip()}
                missing = [h for h in (H_CODE, H_NAME, H_AREA, H_MIN, H_MAX, H_MEAN, H_MEDIAN) if h not in header]
                if missing:
                    raise ValueError(f"{SHEET}: columns {missing} not in the header")
            continue
        raw = row.get(header[H_CODE], "").strip()
        if not raw.isdigit():
            continue
        code = raw.zfill(6)
        if not keep(code):
            continue
        if code in out:
            raise ValueError(f"{SHEET}: municipality {code} listed twice")
        where = f"{SHEET} {code}"
        out[code] = {
            "name": row.get(header[H_NAME], "").strip(),
            "area_km2": round(_num(row.get(header[H_AREA]), where, H_AREA), 4),
            "mean": round(_num(row.get(header[H_MEAN]), where, H_MEAN), 1),
            "median": _num(row.get(header[H_MEDIAN]), where, H_MEDIAN),
            "min": _num(row.get(header[H_MIN]), where, H_MIN),
            "max": _num(row.get(header[H_MAX]), where, H_MAX),
        }
    if header is None:
        raise ValueError(f"{SHEET}: no header row with {H_CODE!r}")
    return out


class IstatAltimetry(Source):
    info = SourceInfo(
        id="istat_altimetry",
        title=f"Altimetria dei comuni, confini al {GEOGRAPHY}",
        publisher="Istat",
        homepage="https://www.istat.it/it/archivio/156224",
        license="CC BY 4.0. Fonte: Istat, Altimetria dei comuni; elaborazione propria",
        description=f"Altitudine minima, massima, media e mediana di ogni comune, in metri sul livello del mare, "
        f"calcolate da Istat sul modello altimetrico NASADEM entro i confini comunali al {GEOGRAPHY}. Per i comuni "
        "nati da fusioni successive la media è la media dei comuni fusi pesata sulla loro superficie.",
        used_for=["Lente: altitudine media"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        comuni = parse(xlsx_rows(self.raw_dir / FILE, SHEET))
        print(f"    {len(comuni)} municipalities of the regions (boundaries of {GEOGRAPHY})")
        return {
            "vintage": f"Altimetria dei comuni al {GEOGRAPHY}",
            "_files": [FILE],
            "geography": GEOGRAPHY,
            "comuni": comuni,
        }
