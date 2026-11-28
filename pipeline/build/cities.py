"""Cities = local labour systems (SLL 2021) whose central municipality is in the two regions.

Ported from the original (metro areas placed at their principal city). Here:

* A city is an SLL whose central municipality (`situas.sll[...].centre`) is in Veneto or Trentino-Alto Adige. Its
  figures add up only its member municipalities inside the regions (SPEC section 5, rule 1); members outside are
  listed in `members_outside`. Municipalities of the regions whose SLL is centred outside get no city (rule 2): they
  are listed in nation.json `outside_sll`, with their population, so that the people of the map add up.
* Name: the ISTAT name of the central municipality (bilingual where there is one). Position: the hex with the most
  census residents (`_world.pop`) among the hexes assigned to the central municipality, or, if it owns none, among
  the hexes where one of its sample points falls; unique per city (bigger cities choose first, a taken hex passes to
  the next candidate, then to the nearest free land hex within 2 rings, as the original's `free_cell`).
* Figures from the `_comuni` interim (all on the 2026 codes): population and its series, yields and jobs (see
  yields.py), value added as Gold. `pop_scale` (SPEC section 5, rule 4) lets the three most populous cities reach
  the frontend's largest city-art tier.
For the City view each city also gets its member municipalities, a hex footprint (cells where most samples are
member municipalities), ranks among all cities and its 5 nearest peers by population (see docs/DATA_CONTRACTS.md).
"""

from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

from ..core.hexgrid import HexGrid
from ..core.store import load_interim, load_interim_payload, write_web
from .yields import JOBS_NOTE, YIELD_KEYS, economy, industry_labels, yield_table

REQUIRES = ["_world", "_comuni", "situas", "istat_population", "istat_sbs"]
PRODUCES = ["cities.json", "nation.json"]

CITY_ART_TOP = 5_000_000  # population of the largest city-art tier ("megalopolis") in web/js/render/art/city.js
POP_SCALE_RANK = 3  # the three most populous cities reach that tier (SPEC section 5, rule 4)
POSITION_RULE = (
    "Il banner di ogni città sta sull'esagono con più residenti (griglia di popolazione del censimento 2021) tra gli "
    "esagoni assegnati al comune centrale del sistema locale del lavoro; se il comune centrale non ha esagoni propri, "
    "tra quelli in cui cade uno dei suoi punti di campionamento. Le città più popolose scelgono per prime: se "
    "l'esagono è già preso si passa al successivo per residenti, poi all'esagono libero di terra più vicino entro due "
    "anelli. x e y sono il centro dell'esagono."
)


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


def place(world: dict, grid: HexGrid, centres: list[tuple[str, int, int]]) -> dict[str, tuple[int, str]]:
    """{city id: (cell, how)} for centres [(city id, municipality index, province index)] in choosing order."""
    owner = world["owner"]
    taken: set[int] = set()
    out = {}
    for cid, k, state in centres:
        cands, how = candidate_cells(world, k)
        if not cands:
            raise ValueError(f"city {cid}: its central municipality (index {k}) has no hex and no sample point")
        cell = next((c for c in cands if c not in taken), None)
        if cell is None:
            x, y = grid.center(*grid.col_row(cands[0]))
            cell = free_cell(grid, owner, taken, cands[0], x, y, state)
            how += "+moved"
            if cell is None:
                cell, how = cands[0], how + "+shared"
        elif cell != cands[0]:
            how += "+next"
        taken.add(cell)
        out[cid] = (cell, how)
    return out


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
    comuni, years = cm["comuni"], cm["years"]
    if "pop" not in world:
        raise ValueError("_world has no `pop` (residents per hex): rebuild the world")
    grid = HexGrid(**world["grid"])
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
        series = econ.pop("pop_series")
        cities.append(
            {
                "id": code,
                "name": name,
                "full": f"Sistema locale del lavoro di {name}",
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

    placed = place(world, grid, [(c["id"], county_index[c["centre"]], state_index[c["centre"][:3]]) for c in cities])
    unusual = {}
    for c in cities:
        cell, how = placed[c["id"]]
        x, y = grid.center(*grid.col_row(cell))
        c["x"], c["y"], c["cell"] = round(x, 1), round(y, 1), cell
        if how != "own":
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


def check(web_dir: Path) -> list[tuple[str, str]]:
    """Phase 2 closing criteria on cities.json and nation.json (SPEC section 8): count, banner cells on land and
    unique, the ten most populous for a human to judge, every null yield explained, people conserved."""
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
