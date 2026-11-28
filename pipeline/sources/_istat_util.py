"""Helpers shared by the ISTAT economic sources: the SDMX data service, CSV streaming, the regions' code prefixes.

Not a source itself (no Source subclass), so the registry ignores it.

The SDMX service (esploradati.istat.it) bans an IP address for 1-2 days above 5 requests a minute, so every call
goes through sdmx_download(), which declares a minimum interval for the host (core.fetch.throttle) and caches the
answer like any other download. Only data calls are made: metadata endpoints (dataflow lists, structures,
availableconstraint) are never needed by the pipeline.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Iterator

from ..core import fetch

SDMX_HOST = "esploradati.istat.it"
SDMX_DATA = f"https://{SDMX_HOST}/SDMXWS/rest/data/"
SDMX_MIN_INTERVAL = 20  # seconds between requests: well under ISTAT's 5 a minute
SDMX_CSV = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
SDMX_CSV_FIRST = b"DATAFLOW,"  # every SDMX-CSV answer starts with this column

# ISTAT province codes (the first 3 digits of a municipality code) of the two regions: Bolzano 021 and Trento 022
# (Trentino-Alto Adige, 04), Verona 023 ... Rovigo 029 (Veneto, 05). The same in every geography since 2010.
PROVINCE_CODES = tuple(f"{n:03d}" for n in range(21, 30))


def in_regions(code: str) -> bool:
    """True for a 6-digit municipality code of the two regions."""
    return len(code) == 6 and code.isdigit() and code[:3] in PROVINCE_CODES


def sdmx_download(source, query: str, rel_path: str, *, force: bool = False) -> Path:
    """GET SDMX_DATA + `query` as SDMX-CSV through source.download (one request, cached, throttled).

    An answer that is not SDMX-CSV (e.g. an HTML error page sent with status 200) is discarded and raised,
    so it is never cached as data.
    """
    fetch.throttle(SDMX_HOST, SDMX_MIN_INTERVAL)
    path = source.download(SDMX_DATA + query, rel_path, force=force, headers=SDMX_CSV)
    with open(path, "rb") as f:
        head = f.read(len(SDMX_CSV_FIRST))
    if head != SDMX_CSV_FIRST:
        source.discard(rel_path)
        raise fetch.UnexpectedContentError(f"{SDMX_DATA + query}: not SDMX-CSV (starts with {head!r})")
    return path


def csv_records(lines: Iterable[str]) -> Iterator[dict[str, str]]:
    """Yield the rows of a CSV text (first line = header) as {column: text}, one at a time."""
    reader = csv.reader(lines)
    header = next(reader)
    for row in reader:
        if row:
            yield dict(zip(header, row))


def sdmx_records(path: Path) -> Iterator[dict[str, str]]:
    """Stream the rows of a cached SDMX-CSV file (the whole file is never held in memory)."""
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv_records(f)


def check_constant(rec: dict[str, str], expected: dict[str, str], where: str) -> None:
    """Raise if a row's fixed dimensions are not the ones the query asked for (they would be double counted)."""
    for key, want in expected.items():
        if rec.get(key) != want:
            raise ValueError(f"{where}: unexpected {key}={rec.get(key)!r} (wanted {want!r}) in row {rec}")
