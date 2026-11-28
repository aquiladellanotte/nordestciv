"""The game-concept → real-data mapping, in one place.

Each yield is defined once here and exported to the browser, so the UI and the
Almanac always describe exactly what was computed.

Status: the definitions below are the ones agreed for this map (docs/PIANO.md, point 7); the numbers are
computed by the cities builder from Phase 2 on. Until then every value is null.
"""

from __future__ import annotations

YIELDS = [
    {
        "key": "food",
        "icon": "y-food",
        "emoji": "🌾",
        "label": "Cibo",
        "color": "#7fbf3f",
        "unit": "workers",
        "industries": ["agriculture"],
        "description": "Occupati in agricoltura, silvicoltura e pesca, contati dove vivono (Istat, censimento "
        "permanente della popolazione).",
    },
    {
        "key": "production",
        "icon": "y-production",
        "emoji": "⚙️",
        "label": "Produzione",
        "color": "#d9823b",
        "unit": "workers",
        "industries": ["manufacturing", "construction", "mining"],
        "description": "Addetti delle imprese di manifattura, costruzioni ed estrazione, contati dove lavorano "
        "(Istat, registro delle unità locali).",
    },
    {
        "key": "gold",
        "icon": "y-gold",
        "emoji": "💰",
        "label": "Oro",
        "color": "#f2c94c",
        "unit": "usd",
        "industries": [],
        "description": "Valore aggiunto delle imprese di industria e servizi (Istat). Non è il PIL: mancano "
        "agricoltura, finanza e settore pubblico.",
    },
    {
        "key": "science",
        "icon": "y-science",
        "emoji": "🔬",
        "label": "Scienza",
        "color": "#4fa3e0",
        "unit": "workers",
        "industries": ["professional", "information"],
        "description": "Addetti delle imprese di attività professionali, scientifiche e tecniche e di informazione "
        "e comunicazione, contati dove lavorano (Istat, registro delle unità locali).",
    },
    {
        "key": "culture",
        "icon": "y-culture",
        "emoji": "🎭",
        "label": "Cultura",
        "color": "#b07ce0",
        "unit": "workers",
        "industries": ["arts"],
        "description": "Addetti delle imprese di arte, spettacolo e tempo libero, contati dove lavorano (Istat, "
        "registro delle unità locali).",
    },
]


def empty_economy() -> dict:
    """The economic profile shared by a city, a province and the whole map, with every figure unknown (null)."""
    return {
        "population": None,
        "yields": {y["key"]: None for y in YIELDS},
        "jobs": {},
        "employed": None,
        "median_income": None,
        "median_rent": None,
        "home_value": None,
        "unemployment": None,
        "rent_burden": None,
        "gdp": None,
        "gdp_year": None,
        "growth": None,
        "growth_years": None,
    }
