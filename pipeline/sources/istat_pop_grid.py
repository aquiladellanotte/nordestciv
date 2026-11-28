"""ISTAT 1 km population grid of the 2021 census (the Italian part of the European GEOSTAT grid).

One zip with one `;`-separated CSV (UTF-8 with a BOM). Each row is a cell of the ETRS89-LAEA grid (EPSG:3035),
identified as `CRS3035RES1000mN<northing>E<easting>`: metres of the cell's south-west corner. Only populated cells
are listed. The interim keeps the corner in km and the residents of every populated cell whose centre lies inside
the map's lon/lat window.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from typing import Iterable, Iterator

from ..core.geo import Laea
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

URL = "https://www.istat.it/wp-content/uploads/2023/07/GrigliaPop2021_Ind_ITA_CSV.zip"
FILE = "GrigliaPop2021_Ind_ITA_CSV.zip"
CELL_M = 1000
GRD_ID = re.compile(r"CRS3035RES1000mN(\d+)E(\d+)")


def parse_cell_id(grd_id: str) -> tuple[int, int]:
    """'CRS3035RES1000mN2540000E4460000' -> (4460, 2540): easting and northing of the south-west corner, in km."""
    m = GRD_ID.fullmatch(grd_id)
    if not m:
        raise ValueError(f"unexpected grid cell id {grd_id!r}")
    n, e = int(m[1]), int(m[2])
    if n % CELL_M or e % CELL_M:
        raise ValueError(f"grid cell id {grd_id!r} is not on the 1 km lattice")
    return e // CELL_M, n // CELL_M


def in_window(e_km: int, n_km: int, laea: Laea, lon=LON, lat=LAT) -> bool:
    """True if the centre of the 1 km cell with south-west corner (e_km, n_km) lies inside the lon/lat window."""
    x, y = laea.inverse(e_km + 0.5, n_km + 0.5)
    return lon[0] <= x <= lon[1] and lat[0] <= y <= lat[1]


def read_grid(lines: Iterable[str], lon=LON, lat=LAT) -> tuple[int, list[list[int]]]:
    """(sum of Pop_Tot over the whole file, [[e_km, n_km, pop], ...] for populated cells centred in the window)."""
    reader = csv.reader(lines, delimiter=";")
    header = next(reader)
    if "GRD_ID" not in header or "Pop_Tot" not in header:
        raise ValueError(f"population grid: unexpected header {header}")
    k_id, k_pop = header.index("GRD_ID"), header.index("Pop_Tot")
    laea = Laea()
    total, cells, seen = 0, [], set()
    for row in reader:
        if not row or not any(row):
            continue
        e, n = parse_cell_id(row[k_id])
        if (e, n) in seen:
            raise ValueError(f"population grid: cell {row[k_id]} listed twice")
        seen.add((e, n))
        pop = int(row[k_pop])
        if pop < 0:
            raise ValueError(f"population grid: negative population in {row[k_id]}")
        total += pop
        if pop > 0 and in_window(e, n, laea, lon, lat):
            cells.append([e, n, pop])
    return total, sorted(cells)


def _lines(path) -> Iterator[str]:
    with zipfile.ZipFile(path) as z:
        (name,) = z.namelist()
        with z.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            yield from text


class IstatPopGrid(Source):
    info = SourceInfo(
        id="istat_pop_grid",
        title="Griglia di popolazione a 1 km, censimento permanente 2021",
        publisher="Istat",
        homepage="https://www.istat.it/notizia/statistiche-sulla-popolazione-per-griglia-regolare/",
        license="CC BY 4.0. Fonte: Istat, censimento permanente della popolazione 2021, griglia regolare a 1 km; "
        "elaborazione propria",
        description="Residenti al censimento 2021 in celle di 1 km della griglia europea ETRS89-LAEA (EPSG:3035), "
        "la stessa della griglia Eurostat, per la sola parte italiana. Si tengono le celle abitate il cui centro cade "
        f"nel rettangolo {LON[0]}–{LON[1]}° E, {LAT[0]}–{LAT[1]}° N.",
        used_for=["Tessere urbane: residenti per esagono"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        total, cells = read_grid(_lines(self.raw_dir / FILE))
        return {
            "vintage": "Censimento permanente della popolazione 2021, griglia a 1 km",
            "_files": [FILE],
            "crs": "EPSG:3035",
            "cell_km": CELL_M // 1000,
            "total_italy": total,
            "cells": cells,
        }
