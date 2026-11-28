"""Lenses = per-hex map overlays.

Phase 1 builds the land lenses only, from the world builder's per-hex land-cover shares. The lenses on people,
economy, tourism and hazards (municipality data spread onto the hexes) are added in Phase 4.
"""

from __future__ import annotations

import math

from ..core.hexgrid import HexGrid
from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "worldcover"]
PRODUCES = ["lenses.json"]

GROUPS = [
    {"id": "land", "name": "Territorio"},
]


def nice(v: float, up: bool) -> float:
    """v rounded outward (up or down) to 2 significant digits."""
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def percentile_domain(values: list, log: bool) -> list[float] | None:
    """[2nd, 98th] percentile of the non-null hex values, rounded outward; positive values only on a log scale."""
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return None
    lo, hi = vals[int(0.02 * (len(vals) - 1))], vals[int(0.98 * (len(vals) - 1))]
    lo, hi = nice(lo, False), nice(hi, True)
    return [lo, hi] if hi > lo else [lo, nice(vals[-1], True)]


DOMAIN_NOTE = " I colori coprono dal 2° al 98° percentile degli esagoni; i valori oltre sono disegnati con i colori estremi."

# Land lenses from the world builder's per-hex land-cover shares (ESA WorldCover), 0..100 → 0..1.
LAND_LENSES = {
    "forest": (
        ["forest"],
        {
            "name": "Bosco", "icon": "l-forest", "emoji": "🌲",
            "ramp": ["#0b1f0f", "#14401c", "#1f6b2b", "#3a9443", "#7fc07a", "#d5efcd"],
            "description": "Quota della terra dell'esagono coperta da alberi (ESA WorldCover, classe 10).",
        },
    ),
    "farmland": (
        ["crop", "pasture"],
        {
            "name": "Coltivi, prati e pascoli", "icon": "l-farmland", "emoji": "🚜",
            "ramp": ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
            "description": "Quota della terra dell'esagono a coltivi oppure a prati e pascoli (ESA WorldCover, "
            "classi 40 e 30). Vigneti e frutteti possono risultare tra gli alberi o tra gli arbusti.",
        },
    ),
    "developed": (
        ["developed"],
        {
            "name": "Edificato", "icon": "l-developed", "emoji": "🏙️",
            "ramp": ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
            "description": "Quota della terra dell'esagono coperta da edifici, strade e altre superfici artificiali "
            "(ESA WorldCover, classe 50).",
        },
    ),
}


def build() -> None:
    world = load_interim("_world")
    grid = HexGrid(**world["grid"])
    owner, pct, cover = world["owner"], world["pct"], world["cover"]
    lenses = []
    for lid, (keys, meta) in LAND_LENSES.items():
        values = [  # cover 0 = no land pixels: no data, not 0%
            round(sum(pct[k][i] for k in keys) / 100, 2) if owner[i] >= 0 and cover[i] else None
            for i in range(grid.size)
        ]
        lenses.append(
            {
                "id": lid, "group": "land", **meta, "unit": "quota della terra", "format": "pct",
                "scale": "linear", "higher_is": "neutral", "source": "worldcover", "values": values,
            }
        )
    for lens in lenses:
        lens["domain"] = percentile_domain(lens["values"], lens["scale"] == "log")
        lens["description"] += DOMAIN_NOTE
    groups = [g for g in GROUPS if any(l["group"] == g["id"] for l in lenses)]
    write_web("lenses.json", {"vintage": load_interim_payload("worldcover")["vintage"], "groups": groups, "lenses": lenses})
