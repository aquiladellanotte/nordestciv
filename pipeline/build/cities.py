"""Cities (local labour systems, SLL) and the summary of the whole map.

Phase 1 writes the two files the browser needs to open the map: an empty city list and a summary whose figures are
all null. Phase 2 fills them from the ISTAT sources (SLL composition, population, value added, jobs).
"""

from __future__ import annotations

from ..core.region import BOUNDARY_YEAR
from ..core.store import write_web
from .yields import YIELDS, empty_economy

REQUIRES = ["_world"]
PRODUCES = ["cities.json", "nation.json"]


def build() -> None:
    write_web("cities.json", [])
    write_web(
        "nation.json",
        {
            "vintage": f"Confini al 1° gennaio {BOUNDARY_YEAR}; dati economici non ancora caricati",
            "year": BOUNDARY_YEAR,
            "gdp_vintage": None,
            "nation": empty_economy(),
            "yields": [{k: v for k, v in y.items() if k != "industries"} for y in YIELDS],
            "industries": {},
        },
    )
