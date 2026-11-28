"""The game-concept → real-data mapping, in one place.

Each yield is defined once here and exported to the browser, so the UI and the Almanac always describe exactly what
was computed. Agreed with Filippo (a derogation to SPEC section 6, see docs/RESE.md):

* Food = employed residents in agriculture, forestry and fishing (Istat permanent census, ATECO section A), counted
  where they live;
* Production, Science and Culture = persons employed in the local units of firms (Istat ASIA local units), counted
  where they work: Production = sections B + C + F, Science = M + J, Culture = R;
* Gold = value added of the firms in industry and services (Istat, economic results of firms at
  territorial level), in euro. It is not GDP: agriculture, finance and the public sector are missing.

`jobs` (persons employed by industry) keeps the original's industry keys wherever an ATECO section matches a NAICS
sector one to one, so the frontend's colours and icons keyed on them keep working. Two keys merge or rename sectors:
`utilities` = D + E (energy, water, sewerage and waste), `trade` = G (wholesale and retail in one section: the
original's `wholesale` and `retail` cannot be split). `agriculture` comes from the census (residents, another year),
because ASIA does not cover section A. ASIA does not cover public administration (O) either: no `public_admin` key.
"""

from __future__ import annotations

# industry key → (source in the _comuni record, ATECO sections, Italian label). Order = display order.
INDUSTRIES = {
    "agriculture": ("census", ["A"], "Agricoltura, silvicoltura e pesca (A): occupati residenti, censimento {census}"),
    "mining": ("asia", ["B"], "Estrazione di minerali (B)"),
    "manufacturing": ("asia", ["C"], "Attività manifatturiere (C)"),
    "utilities": ("asia", ["D", "E"], "Energia, acqua, reti fognarie e rifiuti (D, E)"),
    "construction": ("asia", ["F"], "Costruzioni (F)"),
    "trade": ("asia", ["G"], "Commercio all'ingrosso e al dettaglio, riparazione di veicoli (G)"),
    "transportation": ("asia", ["H"], "Trasporto e magazzinaggio (H)"),
    "accommodation": ("asia", ["I"], "Alloggio e ristorazione (I)"),
    "information": ("asia", ["J"], "Informazione e comunicazione (J)"),
    "finance": ("asia", ["K"], "Attività finanziarie e assicurative (K)"),
    "real_estate": ("asia", ["L"], "Attività immobiliari (L)"),
    "professional": ("asia", ["M"], "Attività professionali, scientifiche e tecniche (M)"),
    "admin": ("asia", ["N"], "Noleggio, agenzie di viaggio, servizi di supporto alle imprese (N)"),
    "education": ("asia", ["P"], "Istruzione (P), solo imprese"),
    "health": ("asia", ["Q"], "Sanità e assistenza sociale (Q), solo imprese"),
    "arts": ("asia", ["R"], "Attività artistiche, sportive, di intrattenimento e divertimento (R)"),
    "other": ("asia", ["S"], "Altre attività di servizi (S)"),
}
# ASIA sections that the jobs keys cover: every section ASIA publishes (A and O are outside its field).
ASIA_SECTIONS = [s for src, secs, _ in INDUSTRIES.values() if src == "asia" for s in secs]

JOBS_NOTE = (
    "Addetti delle unità locali delle imprese per settore ATECO, contati nel comune dove lavorano (Istat, registro "
    "ASIA unità locali, {asia}); l'agricoltura (sezione A), che ASIA non copre, è contata con gli occupati residenti "
    "del censimento permanente {census}. Mancano la pubblica amministrazione (sezione O) e i dipendenti pubblici di "
    "scuola e sanità. Gli addetti sono medie annue: i totali sono arrotondati all'unità."
)

YIELDS = [
    {
        "key": "food",
        "icon": "y-food",
        "emoji": "🌾",
        "label": "Cibo",
        "color": "#7fbf3f",
        "unit": "workers",
        "industries": ["agriculture"],
        "description": "Occupati di 15 anni e più in agricoltura, silvicoltura e pesca (sezione ATECO A), contati "
        "nel comune dove vivono (Istat, censimento permanente della popolazione, {census}).",
    },
    {
        "key": "production",
        "icon": "y-production",
        "emoji": "⚙️",
        "label": "Produzione",
        "color": "#d9823b",
        "unit": "workers",
        "industries": ["manufacturing", "construction", "mining"],
        "description": "Addetti delle unità locali delle imprese di manifattura, costruzioni ed estrazione di "
        "minerali (sezioni ATECO C, F e B), contati nel comune dove lavorano (Istat, registro ASIA unità locali, "
        "{asia}; media annua).",
    },
    {
        "key": "gold",
        "icon": "y-gold",
        "emoji": "💰",
        "label": "Oro",
        "color": "#f2c94c",
        "unit": "eur",
        "industries": [],
        "description": "Valore aggiunto delle imprese di industria e servizi, in euro, nel comune delle unità "
        "locali (Istat, risultati economici delle imprese a livello territoriale, {sbs}; Istat pubblica migliaia di "
        "euro). Non è il PIL: mancano agricoltura, finanza e assicurazioni, pubblica amministrazione, famiglie e "
        "organismi extraterritoriali. Per una città è la somma dei suoi comuni dentro le due regioni: i comuni che "
        "Istat oscura per riservatezza statistica restano fuori e non sono ricostruiti. Per le province e per il "
        "Nord-Est è il totale provinciale pubblicato da Istat, che li comprende.",
    },
    {
        "key": "science",
        "icon": "y-science",
        "emoji": "🔬",
        "label": "Scienza",
        "color": "#4fa3e0",
        "unit": "workers",
        "industries": ["professional", "information"],
        "description": "Addetti delle unità locali delle imprese di attività professionali, scientifiche e tecniche "
        "e di informazione e comunicazione (sezioni ATECO M e J), contati nel comune dove lavorano (Istat, registro "
        "ASIA unità locali, {asia}; media annua).",
    },
    {
        "key": "culture",
        "icon": "y-culture",
        "emoji": "🎭",
        "label": "Cultura",
        "color": "#b07ce0",
        "unit": "workers",
        "industries": ["arts"],
        "description": "Addetti delle unità locali delle imprese di attività artistiche, sportive, di "
        "intrattenimento e divertimento (sezione ATECO R), contati nel comune dove lavorano (Istat, registro ASIA "
        "unità locali, {asia}; media annua).",
    },
]
YIELD_KEYS = [y["key"] for y in YIELDS]

MAX_GROWTH = 0.25  # as the original's growth.py: a sanity cap, |growth| above it is null


def yield_table(years: dict) -> list[dict]:
    """YIELDS with each description's source years filled in (`years`: {"census", "asia", "sbs"})."""
    return [{**y, "description": y["description"].format(**years)} for y in YIELDS]


def industry_labels(years: dict) -> dict[str, str]:
    """nation.json `industries`: {key: Italian label}."""
    return {k: label.format(**years) for k, (_, _, label) in INDUSTRIES.items()}


def rate(latest: float | None, earlier: float | None) -> float | None:
    """latest / earlier - 1, rounded; None if either is missing or |rate| > MAX_GROWTH (as the original)."""
    if not latest or not earlier:
        return None
    g = latest / earlier - 1
    return round(g, 4) if abs(g) <= MAX_GROWTH else None


def _jobs_of(rec: dict) -> dict[str, float]:
    out = {}
    for key, (src, secs, _) in INDUSTRIES.items():
        part = rec[src] if src == "census" else rec["asia"]["sections"]
        out[key] = sum(part.get(s, 0) for s in secs)  # an ASIA section missing for a comune has no persons employed
    return out


def economy(recs: list[dict], growth_years: list[int], gdp_year: int) -> dict:
    """The economic profile shared by a city, a province and the whole map, summed over `recs` (_comuni records).

    Gold is the sum of the disclosed municipal value added; `gdp_suppressed` lists the municipalities Istat
    suppressed (they stay out, never reconstructed). Gold is null only when every municipality is suppressed.
    """
    jobs_raw = [_jobs_of(r) for r in recs]
    jobs = {k: round(sum(j[k] for j in jobs_raw)) for k in INDUSTRIES}
    disclosed = [r["value_added"] for r in recs if r["value_added"] is not None]
    gold = sum(disclosed) if disclosed else None
    first, last = (str(y) for y in growth_years)
    pop_series = {y: sum(r["population"][y] for r in recs) for y in sorted(recs[0]["population"])} if recs else {}
    population = pop_series.get(last)
    yields = {}
    for y in YIELDS:
        yields[y["key"]] = gold if y["key"] == "gold" else round(sum(sum(j[k] for k in y["industries"]) for j in jobs_raw))
    return {
        "population": population,
        "yields": yields,
        "jobs": jobs,
        "employed": sum(r["census"]["total"] for r in recs),
        "median_income": None,
        "median_rent": None,
        "home_value": None,
        "unemployment": None,
        "rent_burden": None,
        "gdp": gold,
        "gdp_year": gdp_year,
        "gdp_by_industry": None,
        "gdp_suppressed": sorted(r["code"] for r in recs if r["value_added"] is None),  # (fork)
        "growth": rate(pop_series.get(last), pop_series.get(first)),
        "growth_years": list(growth_years),
        "pop_series": pop_series,
    }


def empty_economy() -> dict:
    """The economic profile with every figure unknown (null)."""
    return {
        "population": None,
        "yields": {k: None for k in YIELD_KEYS},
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
