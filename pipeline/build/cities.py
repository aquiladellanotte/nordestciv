"""Cities = local labour systems (SLL 2021) whose central municipality is in the two regions.

Ported from the original (metro areas placed at their principal city). Here:

* A city is an SLL whose central municipality (`situas.sll[...].centre`) is in Veneto or Trentino-Alto Adige. Its
  figures add up only its member municipalities inside the regions (SPEC section 5, rule 1); members outside are
  listed in `members_outside`. Municipalities of the regions whose SLL is centred outside get no city (rule 2): they
  are listed in nation.json `outside_sll`, with their population, so that the people of the map add up.
* Name: the ISTAT name of the central municipality (bilingual where there is one). Position (decided on 29 November
  2026, refined the same day): around the central municipality's Wikidata point (`wikidata_comuni`), the hex holding
  it and its six neighbours; among those that are land of the regions and belong to the municipality, the most
  populated (Wikidata points are sometimes rounded to ~1 km or sit off the built-up centre). If none qualifies, the
  nearest land hex of the municipality's province. `x`, `y` are the projected point when the banner is on the
  point's own hex, else the banner hex's centre. A central
  municipality without Wikidata coordinates falls back to the earlier rule: the hex with the most census residents
  (`_world.pop`) among the hexes assigned to it, or, if it owns none, among the hexes where one of its sample points
  falls (`position_source` says which rule placed the banner). Unique per city: bigger cities choose first, a taken
  hex passes to the next candidate, then to the nearest free land hex within 2 rings, as the original's `free_cell`.
* Figures from the `_comuni` interim (all on the 2026 codes): population and its series, yields and jobs (see
  yields.py), value added as Gold. `pop_scale` (SPEC section 5, rule 4) lets the three most populous cities reach
  the frontend's largest city-art tier.
For the City view each city also gets its member municipalities, a hex footprint (cells where most samples are
member municipalities), ranks among all cities and its 5 nearest peers by population (see docs/DATA_CONTRACTS.md).
"""

from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from pathlib import Path

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.store import load_interim, load_interim_payload, write_web
from .yields import JOBS_NOTE, YIELD_KEYS, economy, industry_labels, yield_table

REQUIRES = ["_world", "_comuni", "situas", "istat_population", "istat_sbs", "wikidata_comuni"]
PRODUCES = ["cities.json", "nation.json"]

CITY_ART_TOP = 5_000_000  # population of the largest city-art tier ("megalopolis") in web/js/render/art/city.js
POP_SCALE_RANK = 3  # the three most populous cities reach that tier (SPEC section 5, rule 4)
POSITION_RULE = (
    "Il banner di ogni città sta nel centro del comune centrale del sistema locale del lavoro. Si parte dal punto che "
    "Wikidata dà come coordinate del comune: si guardano l'esagono che lo contiene e i sei esagoni vicini, e tra quelli "
    "di terra delle due regioni che appartengono al comune centrale (l'esagono è assegnato al comune o vi cade uno "
    "dei suoi punti di campionamento) si sceglie quello con più residenti (griglia di popolazione del censimento "
    "2021); a parità, l'esagono del punto. Il motivo: le coordinate di Wikidata a volte sono arrotondate al centesimo "
    "di grado (circa un chilometro) o stanno fuori dall'abitato; entro un esagono dal punto, l'esagono più popolato "
    "del comune è il centro del paese. Se nessuno dei sette esagoni va bene (il punto cade in acqua o fuori dalle due "
    "regioni), si prende l'esagono di terra più vicino della provincia del comune centrale. Se il comune centrale non "
    "ha coordinate in Wikidata, il banner sta sull'esagono con più residenti tra quelli assegnati al comune, o, se "
    "non ne ha, tra quelli in cui cade uno dei suoi punti di campionamento. Le città più popolose scelgono per prime: "
    "se l'esagono è già preso si passa al successivo candidato, poi all'esagono libero di terra più vicino entro due "
    "anelli. x e y sono il punto di Wikidata quando il banner sta sull'esagono che lo contiene, altrimenti il centro "
    "dell'esagono del banner; per ogni città i dati dicono se il banner sta sul punto di Wikidata, vicino al punto "
    "o sull'esagono più popolato."
)
ALT_LABELS = ("it", "de", "lld")  # Wikidata labels a search accepts besides the displayed name (SPEC section 5, rule 6)
QUALIFIER = re.compile(r"\s*\([^()]*\)\s*$")  # "Arco (Trentino)": Wikidata's disambiguation, not part of the name
NEAREST_RINGS = 10  # ring search radius for a point on water (about 26 km); beyond it every cell is scanned


def _fold(name: str) -> str:
    """A name as a search compares it: case, runs of spaces and the typographic apostrophe do not count."""
    return " ".join(name.replace("\u2019", "'").split()).casefold()


def alt_names(rec: dict, labels: dict | None) -> list[str]:
    """(fork) The other names a search should accept for a municipality, never displayed: the two halves of a
    bilingual Istat name (Situas `name_it`, `name_other`), then its Wikidata labels in Italian, German and Ladin
    (`wikidata_comuni`), each without a trailing qualifier in brackets (Wikidata's disambiguation: "Arco (Trentino)",
    "Val de Zoldo (chemun)"). A name is kept only when it differs from the displayed name and from the names kept
    before it, by `_fold`; the order is that one. [] when there is nothing to add."""
    seen, out = {_fold(rec["name"])}, []
    for name in (rec.get("name_it"), rec.get("name_other"), *((labels or {}).get(lang) for lang in ALT_LABELS)):
        if not isinstance(name, str):
            continue
        name = QUALIFIER.sub("", name).strip()
        if not name or _fold(name) in seen:
            continue
        seen.add(_fold(name))
        out.append(name)
    return out


def ring_search(grid: HexGrid, start: int, max_rings: int):
    """Yield (ring, cell) for every cell within `max_rings` steps of `start`, nearest rings first."""
    seen = {start}
    frontier = [start]
    yield 0, start
    for ring in range(1, max_rings + 1):
        nxt = []
        for c in frontier:
            for n in grid.neighbours(c):
                if n not in seen:
                    seen.add(n)
                    nxt.append(n)
                    yield ring, n
        frontier = nxt


def free_cell(grid: HexGrid, owner, taken: set, cell: int, x: float, y: float, state: int, max_rings=2):
    """Nearest untaken land cell within `max_rings`, preferring `state`; None if there is none."""
    best = None
    for ring, c in ring_search(grid, cell, max_rings):
        if owner[c] < 0 or c in taken:
            continue
        cx, cy = grid.center(*grid.col_row(c))
        score = (owner[c] != state, math.hypot(cx - x, cy - y))
        if best is None or score < best[0]:
            best = (score, c)
    return best[1] if best else None


def candidate_cells(world: dict, k: int) -> tuple[list[int], str]:
    """Land cells of the regions that may hold the banner of the city whose central municipality has index `k`,
    best first (most residents, then most of the 7 samples in the municipality, then cell index); and which rule
    gave them ("own" hexes, or "samples")."""
    owner, county, samples, pop = world["owner"], world["county"], world["county_samples"], world["pop"]
    own = [i for i, c in enumerate(county) if c == k and owner[i] >= 0]
    how = "own"
    if not own:
        own = [i for i, s in enumerate(samples) if k in s and owner[i] >= 0]
        how = "samples"
    own.sort(key=lambda i: (-pop[i], -samples[i].count(k), i))
    return own, how


def nearest_in_province(grid: HexGrid, owner, x: float, y: float, state: int, max_rings=NEAREST_RINGS) -> int | None:
    """The land cell of province `state` (owner == state) whose centre is nearest to (x, y): among the cells within
    `max_rings` of the cell containing the point, or among all cells if there is none there or the point is off the
    grid. Ties: the lower cell index. None if the province has no land cell."""
    def best(cells):
        return min(((math.hypot(cx - x, cy - y), c) for c in cells if owner[c] == state
                    for cx, cy in [grid.center(*grid.col_row(c))]), default=None)

    start = grid.cell_at(x, y)
    found = best(c for _, c in ring_search(grid, start, max_rings)) if start >= 0 else None
    if found is None:
        found = best(range(grid.size))
    return found[1] if found else None


def point_cell(world: dict, grid: HexGrid, k: int, x: float, y: float, state: int) -> tuple[int | None, str]:
    """(cell, how) for the banner of the city whose central municipality has index `k` and Wikidata point (x, y).

    Among the cell containing the point and its six neighbours, those that are land of the regions and belong to
    the municipality (`county` is k, or k is among the cell's `county_samples`): the one with the most residents
    (`pop`); ties: the point's own cell, then the lower index. "wikidata" when that is the point's own cell,
    "wikidata_near" when it is a neighbour. If none qualifies (the point is on water, outside the regions or off the
    grid): the nearest land cell of province `state` ("wikidata+nearest")."""
    owner, county, samples, pop = world["owner"], world["county"], world["county_samples"], world["pop"]
    start = grid.cell_at(x, y)
    ring = [start, *grid.neighbours(start)] if start >= 0 else []
    ok = [c for c in ring if owner[c] >= 0 and (county[c] == k or k in samples[c])]
    if ok:
        best = min(ok, key=lambda c: (-pop[c], c != start, c))
        return best, "wikidata" if best == start else "wikidata_near"
    return nearest_in_province(grid, owner, x, y, state), "wikidata+nearest"


def place(world: dict, grid: HexGrid, centres: list[tuple]) -> dict[str, tuple[int, str]]:
    """{city id: (cell, how)} for centres [(city id, municipality index, province index, point)] in choosing order.

    `point` is the central municipality's (x, y) in map km, or None: then the residents rule (candidate_cells)
    applies. `how` starts with "wikidata", "own" or "samples"; "+next", "+moved", "+shared" tell what uniqueness did.
    """
    owner = world["owner"]
    taken: set[int] = set()
    out = {}
    for cid, k, state, *rest in centres:
        point = rest[0] if rest else None
        if point is not None:
            cell, how = point_cell(world, grid, k, *point, state)
            cands = [cell] if cell is not None else []
        else:
            cands, how = candidate_cells(world, k)
        if not cands:
            raise ValueError(f"city {cid}: its central municipality (index {k}) has no hex and no sample point")
        cell = next((c for c in cands if c not in taken), None)
        if cell is None:
            x, y = point if point is not None else grid.center(*grid.col_row(cands[0]))
            cell = free_cell(grid, owner, taken, cands[0], x, y, state)
            how += "+moved"
            if cell is None:
                cell, how = cands[0], how + "+shared"
        elif cell != cands[0]:
            how += "+next"
        taken.add(cell)
        out[cid] = (cell, how)
    return out


def banner_position(grid: HexGrid, cell: int, point) -> tuple[float, float, str]:
    """(x, y, position_source) of a banner on `cell`: the projected Wikidata point when the cell contains it
    ("wikidata"); else the cell's centre, "wikidata_near" when the city has a Wikidata point (snapped to a more
    populated neighbour, to the nearest land of the province, or moved by uniqueness) and "residents" when it has
    none. So (x, y) never lies outside the banner cell."""
    if point is not None and grid.cell_at(*point) == cell:
        for digits in (1, 2, 3, 6):  # rounded to 0.1 km, unless that crosses the cell's edge
            x, y = round(point[0], digits), round(point[1], digits)
            if grid.cell_at(x, y) == cell:
                return x, y, "wikidata"
    x, y = grid.center(*grid.col_row(cell))
    return round(x, 1), round(y, 1), "wikidata_near" if point is not None else "residents"


FOOTPRINT_MAJORITY = 4  # of a cell's 7 county samples
PEERS = 5
RANK_KEYS = ["population", "gdp", "gdp_per_capita", "growth"] + YIELD_KEYS


def footprints(world: dict, members: dict[str, list[str]]) -> dict[str, set[int]]:
    """City id → land cells of the regions where at least FOOTPRINT_MAJORITY of the 7 samples are member
    municipalities."""
    cbsa_of = {g: code for code, geoids in members.items() for g in geoids}
    by_index = [cbsa_of.get(g) for g in world["counties"]]
    out: dict[str, set[int]] = {}
    for cell, s in enumerate(world["county_samples"]):
        if not s or world["owner"][cell] < 0:
            continue
        votes: dict[str, int] = {}
        for k in s:
            code = by_index[k] if k >= 0 else None
            if code:
                votes[code] = votes.get(code, 0) + 1
        for code, n in votes.items():
            if n >= FOOTPRINT_MAJORITY:
                out.setdefault(code, set()).add(cell)
    return out


def add_ranks(cities: list[dict]) -> None:
    """ranks: 1 = highest among all cities, null where the value is null (cities are sorted by population,
    so ties keep population order). peers: the PEERS cities closest in population (by ratio)."""
    def value(c, key):
        if key == "gdp_per_capita":
            return c["gdp"] / c["population"] if c.get("gdp") is not None and c.get("population") else None
        if key in ("population", "gdp", "growth"):
            return c.get(key)
        return c["yields"].get(key)

    for c in cities:
        c["ranks"] = {}
    for key in RANK_KEYS:
        have = [c for c in cities if value(c, key) is not None]
        have.sort(key=lambda c: -value(c, key))  # stable: ties stay in population order
        for r, c in enumerate(have, 1):
            c["ranks"][key] = r
        for c in cities:
            c["ranks"].setdefault(key, None)
    for i, c in enumerate(cities):
        lp = math.log(c["population"])
        near = sorted((abs(math.log(o["population"]) - lp), j) for j, o in enumerate(cities) if j != i)
        c["peers"] = [cities[j]["id"] for _, j in near[:PEERS]]


def pop_scale(populations: list[int]) -> float | None:
    """CITY_ART_TOP / the POP_SCALE_RANK-th largest population, rounded up to two significant digits."""
    pops = sorted(populations, reverse=True)
    if len(pops) < POP_SCALE_RANK or pops[POP_SCALE_RANK - 1] <= 0:
        return None
    v = Fraction(CITY_ART_TOP, pops[POP_SCALE_RANK - 1])
    mag = Fraction(10) ** (math.floor(math.log10(v)) - 1)
    up = math.ceil(v / mag) * mag
    return int(up) if up.denominator == 1 else float(up)


def plan_cities(comuni: dict, sll: dict) -> tuple[dict[str, list[str]], list[dict]]:
    """({SLL code: member municipalities of the regions} for the SLL centred in the regions,
    [{sll, name, comuni}] for the regions' municipalities whose SLL is centred outside)."""
    by_sll: dict[str, list[str]] = {}
    for code, rec in comuni.items():
        by_sll.setdefault(rec["sll"], []).append(code)
    cities, outside = {}, []
    for code in sorted(by_sll):
        meta = sll.get(code)
        if meta is None:
            raise KeyError(f"SLL {code} of municipalities {by_sll[code][:3]} is not in situas.sll")
        if meta["centre"] in comuni:
            cities[code] = sorted(by_sll[code])
        else:
            outside.append({"sll": code, "name": meta["name"], "comuni": sorted(by_sll[code])})
    return cities, outside


def build() -> None:
    world = load_interim("_world")
    cm = load_interim("_comuni")
    situas = load_interim("situas")
    pop_payload = load_interim_payload("istat_population")
    sbs_payload = load_interim_payload("istat_sbs")
    wd = load_interim("wikidata_comuni")["comuni"]
    comuni, years = cm["comuni"], cm["years"]
    if "pop" not in world:
        raise ValueError("_world has no `pop` (residents per hex): rebuild the world")
    grid = HexGrid(**world["grid"])
    proj = MapProjection(**world["projection"])
    state_index = {code: i for i, code in enumerate(world["states"])}
    county_index = {code: i for i, code in enumerate(world["counties"])}
    abbr_of = {c["province"]: c["abbr"] for c in comuni.values()}
    growth_years = [years["population"][0], years["population"][-1]]
    texts = {"census": years["census"], "asia": years["asia"], "sbs": years["sbs"]}

    members, outside = plan_cities(comuni, situas["sll"])
    cities = []
    for code, codes in members.items():
        meta = situas["sll"][code]
        centre = meta["centre"]
        recs = [comuni[c] for c in codes]
        econ = economy(recs, growth_years, years["sbs"])
        by_prov: dict[str, int] = {}
        for r in recs:
            by_prov[r["province"]] = by_prov.get(r["province"], 0) + r["population"][str(growth_years[1])]
        name = comuni[centre]["name"]
        alts = alt_names(comuni[centre], (wd.get(centre) or {}).get("labels"))
        series = econ.pop("pop_series")
        cities.append(
            {
                "id": code,
                "name": name,
                "full": f"Sistema locale del lavoro di {name}",
                **({"alt_names": alts} if alts else {}),  # (fork) for the search only
                "states": [abbr_of[p] for p in sorted(by_prov, key=lambda p: (-by_prov[p], p))],
                "metro": True,
                "capital": False,
                "x": None,
                "y": None,
                "cell": None,
                **econ,
                "counties": codes,
                "centre": centre,  # (fork)
                "members_outside": sorted(c for c in meta["members"] if c not in comuni),  # (fork)
                "pop_series": series,
            }
        )
    cities.sort(key=lambda c: (-c["population"], c["id"]))

    points = {c["id"]: proj(wd[c["centre"]]["lon"], wd[c["centre"]]["lat"]) if c["centre"] in wd else None
              for c in cities}
    placed = place(world, grid, [(c["id"], county_index[c["centre"]], state_index[c["centre"][:3]], points[c["id"]])
                                 for c in cities])
    unusual = {}
    for c in cities:
        cell, how = placed[c["id"]]
        x, y, c["position_source"] = banner_position(grid, cell, points[c["id"]])  # position_source: (fork)
        c["x"], c["y"], c["cell"] = x, y, cell
        if how not in ("wikidata", "wikidata_near"):
            unusual.setdefault(how, []).append(c["name"])

    feet = footprints(world, {c["id"]: c["counties"] for c in cities})
    own_only = []
    for c in cities:
        cells = feet.get(c["id"], set())
        if c["cell"] not in cells:
            if not cells:
                own_only.append(c["name"])
            cells = cells | {c["cell"]}
        c["footprint"] = sorted(cells)
    add_ranks(cities)

    for o in outside:
        o["population"] = sum(comuni[c]["population"][str(growth_years[1])] for c in o["comuni"])  # (fork)
    nation = economy(list(comuni.values()), growth_years, years["sbs"])
    nation.pop("pop_series")
    published = cm["provinces_published"]
    prov_names = {code: rec["name"] for code, rec in situas["provinces"].items()}
    nation["gdp_comuni"] = nation["gdp"]  # (fork) the sum of the disclosed municipal value added
    nation["gdp"] = sum(published["sbs"][n]["value_added"] for n in prov_names.values())  # the nine published totals
    nation["yields"]["gold"] = nation["gdp"]
    nation["population_published"] = sum(published["population"].values())  # (fork)
    if nation["population"] != nation["population_published"]:
        raise ValueError(f"nation population {nation['population']} != published {nation['population_published']}")
    in_cities = sum(c["population"] for c in cities) + sum(o["population"] for o in outside)
    if in_cities != nation["population"]:
        raise ValueError(f"city + outside_sll population {in_cities} != nation {nation['population']}")

    scale = pop_scale([c["population"] for c in cities])
    print(f"    {len(cities)} cities, {sum(len(o['comuni']) for o in outside)} municipalities in "
          f"{len(outside)} SLL centred outside; pop_scale {scale}")
    for label, items in (
        *((f"placed by rule {how}", names) for how, names in sorted(unusual.items())),
        ("with a one-hex footprint (no cell with a municipality-sample majority)", own_only),
        ("with suppressed value added in a member", [c["name"] for c in cities if c["gdp_suppressed"]]),
    ):
        if items:
            print(f"    {len(items)} {label}: {', '.join(items[:8])}{' …' if len(items) > 8 else ''}")

    write_web("cities.json", cities)
    write_web(
        "nation.json",
        {
            "vintage": f"Istat, {pop_payload['vintage'] or f'popolazione residente al 1° gennaio {growth_years[1]}'}",
            "year": growth_years[1],
            "gdp_vintage": f"Istat, risultati economici delle imprese a livello territoriale, {years['sbs']}"
            + (f" ({sbs_payload['vintage']})" if sbs_payload.get("vintage") else ""),
            "nation": nation,
            "yields": yield_table(texts),
            "industries": industry_labels(texts),
            # (fork) additions
            "jobs_note": JOBS_NOTE.format(**texts),
            "pop_scale": scale,
            "pop_scale_rule": f"{CITY_ART_TOP:,}".replace(",", ".") + f" diviso la popolazione della "
            f"{POP_SCALE_RANK}ª città più popolosa, arrotondato per eccesso a due cifre significative: le prime tre "
            "città raggiungono il livello grafico più grande.",
            "years": {"population": growth_years[1], "growth": growth_years, "pop_series": years["population"],
                      "age": years["age"], "employed": years["census"], "food": years["census"],
                      "jobs": years["asia"], "production": years["asia"], "science": years["asia"],
                      "culture": years["asia"], "gold": years["sbs"]},
            "position_rule": POSITION_RULE,
            "outside_sll": outside,
        },
    )


# ---------------------------------------------------------------------------------------------- check

EXPECTED_CITIES = 52  # SLL 2021 whose central municipality is in the two regions (situas, January 2026)


def _n(v: float) -> str:
    """1234567 → '1.234.567' (Italian thousands separator)."""
    return f"{v:,.0f}".replace(",", ".")


POSITION_SOURCES = {"wikidata", "wikidata_near", "residents"}
VENICE = "027042"  # Venezia: the case that decided the Wikidata rule (its most populated hex is in Mestre)
VENICE_MIN_WATER = 4  # of the banner hex's 6 neighbours: a hex of the lagoon's historic centre


def _venice_check(cities: list[dict], world: dict) -> list[tuple[str, str]]:
    """The banner of the city centred on Venezia is not on the old rule's hex (most residents among the
    municipality's own hexes, from world.json `pop` and `county`) but on a hex mostly ringed by water."""
    city = next((c for c in cities if c.get("centre") == VENICE), None)
    codes = [m.get("geoid") for m in world.get("counties", [])]
    if city is None or VENICE not in codes or "pop" not in world:
        return [("NOTE", f"no city centred on {VENICE} (or world.json without pop/county): Venice banner not checked")]
    grid, owner, k = HexGrid(**world["grid"]), world["owner"], codes.index(VENICE)
    own = [i for i, c in enumerate(world["county"]) if c == k and owner[i] >= 0]
    if not own or not isinstance(city.get("cell"), int):
        return [("FAIL", f"{city.get('name')}: no hex of municipality {VENICE} or no banner cell")]
    old = max(own, key=lambda i: (world["pop"][i], -i))
    nb = grid.neighbours(city["cell"])
    water = sum(owner[n] == -1 for n in nb)
    ok = city["cell"] != old and water >= VENICE_MIN_WATER
    return [("PASS" if ok else "FAIL",
             f"{city['name']} banner on hex {city['cell']} ({water} of {len(nb)} neighbours water; at least "
             f"{VENICE_MIN_WATER} wanted), not on the most populated hex of the municipality ({old})")]


def check(web_dir: Path) -> list[tuple[str, str]]:
    """Phase 2 closing criteria on cities.json and nation.json (SPEC section 8): count, banner cells on land and
    unique, how many banners come from Wikidata coordinates, Venezia's banner in the lagoon (not in Mestre), the ten
    most populous for a human to judge, every null yield explained, people conserved."""
    web_dir = Path(web_dir)
    paths = {n: web_dir / n for n in ("cities.json", "nation.json", "world.json")}
    missing = [n for n in ("cities.json", "nation.json") if not paths[n].exists()]
    if missing:
        return [("NOTE", f"{', '.join(missing)}: missing")]
    cities = json.loads(paths["cities.json"].read_text())
    nat = json.loads(paths["nation.json"].read_text())
    out: list[tuple[str, str]] = []

    def line(ok: bool, text: str) -> None:
        out.append(("PASS" if ok else "FAIL", text))

    if not isinstance(cities, list) or not cities:
        return [("FAIL", "cities.json: no cities")]
    line(len(cities) == EXPECTED_CITIES,
         f"{len(cities)} cities (expected {EXPECTED_CITIES}: SLL 2021 centred in the two regions)")
    if paths["world.json"].exists():
        owner = json.loads(paths["world.json"].read_text())["owner"]
        off = [c["name"] for c in cities if not (isinstance(c.get("cell"), int) and 0 <= c["cell"] < len(owner)
                                                  and owner[c["cell"]] >= 0)]
        line(not off, f"banner cells on land of the regions: {len(cities) - len(off)} of {len(cities)}"
             + (f" (off: {', '.join(off[:8])})" if off else ""))
    else:
        out.append(("NOTE", "world.json missing: banner cells not checked against land"))
    sources = [c.get("position_source") for c in cities]
    bad = [c["name"] for c, s in zip(cities, sources) if s not in POSITION_SOURCES]
    if bad:
        line(False, f"position_source must be one of {sorted(POSITION_SOURCES)}: {', '.join(bad[:8])}")
    else:
        by = {s: [c["name"] for c, v in zip(cities, sources) if v == s] for s in sorted(POSITION_SOURCES)}
        out.append(("NOTE", f"banner positions: {len(by['wikidata'])} on the hex of the Wikidata point, "
                    f"{len(by['wikidata_near'])} snapped near it ({', '.join(by['wikidata_near'][:12]) or '-'}), "
                    f"{len(by['residents'])} fell back to the most populated hex"
                    + (f" ({', '.join(by['residents'][:8])})" if by["residents"] else "")))
    if paths["world.json"].exists():
        out.extend(_venice_check(cities, json.loads(paths["world.json"].read_text())))
    cells = [c.get("cell") for c in cities]
    dup = sorted({x for x in cells if cells.count(x) > 1}, key=str)
    line(not dup, f"banner cells unique: {len(set(cells))} distinct of {len(cells)}" + (f" (shared: {dup[:8]})" if dup else ""))
    top = sorted(cities, key=lambda c: -(c.get("population") or 0))[:10]
    out.append(("NOTE", "ten most populous: " + "; ".join(f"{c['name']} {_n(c['population'])}" for c in top)))

    nulls = [(c["name"], k) for c in cities for k, v in (c.get("yields") or {}).items() if v is None]
    unexplained = [(n, k) for n, k in nulls
                   if not (k == "gold" and next(c for c in cities if c["name"] == n).get("gdp_suppressed"))]
    line(not unexplained, f"null yields: {len(nulls)}" + (f" ({', '.join(f'{n} {k}' for n, k in nulls[:10])})" if nulls else "")
         + (f"; without an explanation: {unexplained[:10]}" if unexplained else ""))
    supp = [(c["name"], c["gdp_suppressed"]) for c in cities if c.get("gdp_suppressed")]
    if any("gdp_suppressed" not in c for c in cities):
        line(False, "cities without the gdp_suppressed field")
    elif supp:
        out.append(("NOTE", "gold leaves out suppressed members (value added never reconstructed): "
                    + "; ".join(f"{n} {', '.join(s)}" for n, s in supp)))

    nation = nat.get("nation") or {}
    outside = nat.get("outside_sll")
    if not isinstance(outside, list) or not all(isinstance(o, dict) and isinstance(o.get("population"), int) for o in outside):
        line(False, "nation.json outside_sll must list {sll, name, comuni, population}")
    else:
        got = sum(c.get("population") or 0 for c in cities) + sum(o["population"] for o in outside)
        line(got == nation.get("population"),
             f"people conserved: cities {_n(sum(c.get('population') or 0 for c in cities))} + municipalities of an "
             f"SLL centred outside {_n(sum(o['population'] for o in outside))} "
             f"({sum(len(o.get('comuni', [])) for o in outside)} municipalities) = {_n(got)}; nation "
             f"{_n(nation.get('population') or 0)}")
    scale = nat.get("pop_scale")
    if isinstance(scale, (int, float)) and len(cities) >= POP_SCALE_RANK:
        third = sorted((c.get("population") or 0 for c in cities), reverse=True)[POP_SCALE_RANK - 1]
        line(scale == pop_scale([c.get("population") or 0 for c in cities]) and third * scale >= CITY_ART_TOP,
             f"pop_scale {scale}: the 3rd city ({_n(third)}) reaches {_n(third * scale)} ≥ {_n(CITY_ART_TOP)}")
    else:
        line(False, f"nation.json pop_scale must be a number, got {scale!r}")
    return out
