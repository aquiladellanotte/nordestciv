"""Provinces ("states" in the data contract): the same economic profile as a city, ranks, name, region, official
area, land-cover shares, a label anchor and the MW of the power plants mapped in resources.json (`energy`, not the
province's total capacity: see resources.py).

The economic profile sums the province's municipalities from the `_comuni` interim (all on the 2026 codes, see
yields.py), with two published figures: `population` must equal Istat's provincial total (the build fails
otherwise; it is kept as `population_published`), and Gold (`gdp`) is the provincial value added that Istat
publishes, which includes the municipalities it suppresses. `gdp_comuni` is the sum of the disclosed municipal
values and `gdp_suppressed` lists the suppressed municipalities: the gap between the two figures is theirs (and
the source's rounding to thousands of euro). Ranks are among the nine provinces (1 = largest).

The label anchor is the province's "pole of inaccessibility" on the hex map (the hex farthest from the border, by
hex steps, or one nearly as deep that fits a bigger name), turned along the province's long axis when that helps,
and sized to fit the run of the province's own hexes through the anchor. `size` assumes ~0.6 em per character.
"""

from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path

from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import HEX_KM
from ..core.store import load_interim, write_web
from .yields import YIELDS, economy

REQUIRES = ["_world", "world.json", "_comuni", "situas", "resources.json"]
PRODUCES = ["states.json"]

# Suggested font height range, map km: the original's 14..110 km on 25 km hexes, scaled to this map's hexes.
MIN_LABEL_KM, MAX_LABEL_KM = 14.0 * HEX_KM / 25, 110.0 * HEX_KM / 25
PCT_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"]


def label_anchor(grid: HexGrid, owner: list[int], s: int, name: str) -> dict | None:
    """{x, y, angle, size} for state index `s`, or None if it owns no hex (e.g. DC).

    angle: degrees, clockwise on screen (y down), in (-90, 90]. size: suggested font height in map km.
    """
    cells = [i for i, o in enumerate(owner) if o == s]
    if not cells:
        return None
    # Multi-source BFS from the border hexes inward.
    dist = {}
    queue = deque()
    for c in cells:
        nb = grid.neighbours(c)
        if len(nb) < 6 or any(owner[n] != s for n in nb):
            dist[c] = 0
            queue.append(c)
    while queue:
        c = queue.popleft()
        for n in grid.neighbours(c):
            if owner[n] == s and n not in dist:
                dist[n] = dist[c] + 1
                queue.append(n)
    pts = {c: grid.center(*grid.col_row(c)) for c in cells}
    mx = sum(p[0] for p in pts.values()) / len(cells)
    my = sum(p[1] for p in pts.values()) / len(cells)

    # Principal axis of the hex centres. Labels stay horizontal unless tilting them
    # along a clearly elongated state (at most 45°) allows a much bigger name.
    sxx = sum((p[0] - mx) ** 2 for p in pts.values())
    syy = sum((p[1] - my) ** 2 for p in pts.values())
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts.values())
    theta = 0.5 * math.atan2(2 * sxy, sxx - syy)  # (-90°, 90°], clockwise on screen
    angles = [0.0] + ([theta] if 1 <= abs(math.degrees(theta)) <= 45 else [])
    step = grid.radius / 4

    def reach(x: float, y: float, ux: float, uy: float) -> float:
        """Distance (km) from (x, y) along (ux, uy) before leaving the state's hexes."""
        t = 0.0
        while True:
            c = grid.cell_at(x + (t + step) * ux, y + (t + step) * uy)
            if c < 0 or owner[c] != s:
                return t + step / 2
            t += step

    def fit(c: int, t: float) -> float:
        """Font height (km) for a label centred on hex c at angle t: ~0.6 em per character
        over 90% of the local run through c, and no taller than 80% of the local breadth.
        The run is then re-measured along the label's top and bottom edges (twice), so the
        whole box, not just its centre line, stays inside the state."""
        (x, y), ux, uy = pts[c], math.cos(t), math.sin(t)
        across = 2 * min(reach(x, y, -uy, ux), reach(x, y, uy, -ux))
        h, offsets = 0.8 * across, [0.0]
        for _ in range(3):
            along = min(
                2 * min(reach(x - o * uy, y + o * ux, ux, uy), reach(x - o * uy, y + o * ux, -ux, -uy))
                for o in offsets
            )
            h = min(h, 0.9 * along / (0.6 * max(len(name), 4)))
            offsets = [0.0, h / 2, -h / 2]
        return h

    # Candidates: the pole of inaccessibility and hexes nearly as deep; pick the one (and angle)
    # that fits the biggest label, a tilted label only if it is 25% bigger than a flat one.
    far = max(dist.values())
    best = None
    for c in cells:
        if dist[c] < far - 1:
            continue
        for t in angles:
            size = fit(c, t) / (1.25 if t else 1.0)
            score = (round(size), -math.hypot(pts[c][0] - mx, pts[c][1] - my))
            if best is None or score > best[0]:
                best = (score, c, t, size * (1.25 if t else 1.0))
    _, pole, angle, size = best
    px, py = pts[pole]
    return {
        "x": round(px, 1),
        "y": round(py, 1),
        "angle": round(math.degrees(angle), 1),
        "size": round(max(MIN_LABEL_KM, min(MAX_LABEL_KM, size)), 2),
    }


def land_shares(world: dict, s: int) -> dict | None:
    """Mean world `pct` (0..100) over the state's cells with land-cover samples, as 0..1 fractions."""
    pct, cover, owner = world.get("pct"), world.get("cover"), world["owner"]
    if not pct or not cover:
        return None
    cells = [i for i, o in enumerate(owner) if o == s and cover[i]]
    if not cells:
        return None
    return {k: round(sum(pct[k][i] for i in cells) / len(cells) / 100, 3) for k in PCT_KEYS}


ENERGY_NOTE = ("Conta solo le centrali sulla mappa: impianti da 10 MW in su con potenza indicata in OpenStreetMap. "
               "La maggior parte delle centrali non ha la potenza in OpenStreetMap, quindi questa non è la potenza "
               "installata della provincia.")


def energy_by_state() -> dict[str, dict] | None:
    """abbr → {unit, total, by_type, sites, note} summed from resources.json items of every MW type
    (provinces without a mapped site get zeros under "", the default row); None if resources.json is not built."""
    path = WEB_DATA / "resources.json"
    if not path.exists():
        return None
    res = json.loads(path.read_text())
    mw_types = [t["id"] for t in res["types"] if t["unit"] == "MW"]
    mw: dict[str, dict] = {}
    sites: dict[str, dict] = {}
    for it in res["items"]:
        if it["type"] in mw_types and it.get("state"):
            mw.setdefault(it["state"], dict.fromkeys(mw_types, 0))[it["type"]] += it["value"] or 0
            sites.setdefault(it["state"], dict.fromkeys(mw_types, 0))[it["type"]] += 1
    out = {}
    for abbr in ["", *mw]:
        by_type = {k: round(v) for k, v in mw.get(abbr, dict.fromkeys(mw_types, 0)).items()}
        out[abbr] = {"unit": "MW", "total": sum(by_type.values()), "by_type": by_type,
                     "sites": sites.get(abbr, dict.fromkeys(mw_types, 0)), "note": ENERGY_NOTE}
    return out


def province_economy(comuni: dict, years: dict, fips: str, published: dict, sbs_name: str) -> dict:
    """The economic profile of province `fips`, with the published population and value added (see above)."""
    recs = [r for r in comuni.values() if r["province"] == fips]
    growth_years = [years["population"][0], years["population"][-1]]
    econ = economy(recs, growth_years, years["sbs"])
    econ.pop("pop_series")
    pop_published = published["population"].get(fips)
    if econ["population"] != pop_published:
        raise ValueError(f"province {fips}: municipal population {econ['population']} != published {pop_published}")
    if sbs_name not in published["sbs"]:
        raise KeyError(f"province {fips} {sbs_name!r} has no published value added; the source names "
                       f"{sorted(published['sbs'])}")
    econ["population_published"] = pop_published  # (fork)
    econ["gdp_comuni"] = econ["gdp"]  # (fork) the sum of the disclosed municipal value added
    econ["gdp"] = published["sbs"][sbs_name]["value_added"]
    econ["yields"]["gold"] = econ["gdp"]
    return econ


def build() -> None:
    world = load_interim("_world")
    cm = load_interim("_comuni")
    names = {code[-2:]: rec["name"] for code, rec in load_interim("situas")["provinces"].items()}  # UTS code → name
    meta = json.loads((WEB_DATA / "world.json").read_text())["states"]
    grid = HexGrid(**world["grid"])
    owner = world["owner"]
    energy = energy_by_state()
    if energy is None:
        print("    resources.json not built yet: energy left null")
    states = []
    for i, m in enumerate(meta):
        if names.get(m["fips"][-2:]) != m["name"]:
            raise ValueError(f"province {m['fips']}: Situas name {names.get(m['fips'][-2:])!r} != world.json {m['name']!r}")
        econ = province_economy(cm["comuni"], cm["years"], m["fips"], cm["provinces_published"], m["name"])
        states.append(
            {
                "fips": m["fips"],
                "abbr": m["abbr"],
                "name": m["name"],
                "region": m["region"],
                "region_name": m["region_name"],
                "area_km2": m["area_km2"],
                **econ,
                "ranks": {},
                "label": label_anchor(grid, owner, i, m["name"]),
                "land": land_shares(world, i),
                "energy": dict(energy.get(m["abbr"]) or energy[""]) if energy is not None else None,
            }
        )
    for y in YIELDS:
        key = y["key"]
        ranked = sorted((s for s in states if s["yields"][key] is not None), key=lambda s: -s["yields"][key])
        for r, s in enumerate(ranked, 1):
            s["ranks"][key] = r
        for s in states:
            s["ranks"].setdefault(key, None)
    write_web("states.json", states)
    gaps = ", ".join(f"{s['abbr']} {s['gdp'] - (s['gdp_comuni'] or 0):+,}" for s in states)
    print(f"    {len(states)} provinces; published − municipal value added (euro): {gaps}")


# ---------------------------------------------------------------------------------------------- check

ROUNDING_EUR = 500  # the source publishes thousands of euro: half a thousand per municipality


def _eur(v: float, sign: bool = False) -> str:
    """1234567 → '1.234.567 €' (Italian thousands separator)."""
    return (f"{v:+,.0f}" if sign else f"{v:,.0f}").replace(",", ".") + " €"


def check(web_dir: Path) -> list[tuple[str, str]]:
    """Phase 2 closing criteria on states.json (SPEC section 8): population equals Istat's provincial totals, and
    the published provincial value added equals the sum of the municipalities within the source's rounding, or,
    where Istat suppressed some, exceeds it (the gap is theirs; they stay null). Reads world.json for names."""
    web_dir = Path(web_dir)
    sp, wp, np_ = web_dir / "states.json", web_dir / "world.json", web_dir / "nation.json"
    if not sp.exists():
        return [("NOTE", "states.json: missing")]
    states = json.loads(sp.read_text())
    out: list[tuple[str, str]] = []

    def line(ok: bool, text: str) -> None:
        out.append(("PASS" if ok else "FAIL", text))

    need = ("population", "population_published", "gdp", "gdp_comuni", "gdp_suppressed")
    lacking = [s.get("abbr") for s in states if not all(k in s for k in need)]
    if lacking:
        return [("FAIL", f"states.json: {lacking} lack one of {list(need)}")]
    bad = [f"{s['abbr']} {s['population']} != {s['population_published']}" for s in states
           if s["population"] is None or s["population"] != s["population_published"]]
    line(not bad, "province population = Istat's published total in every province" + (f" (not: {bad})" if bad else ""))
    if np_.exists():
        nation = json.loads(np_.read_text()).get("nation") or {}
        total = sum(s["population"] or 0 for s in states)
        line(nation.get("population") == total,
             f"nation population {nation.get('population')} = sum of the provinces {total}")
    counties = json.loads(wp.read_text()).get("counties", []) if wp.exists() else []
    name_of = {c.get("geoid"): c.get("name") for c in counties}
    for s in states:
        n = sum(1 for c in counties if str(c.get("geoid", "")).startswith(s["fips"])) or None
        gap = s["gdp"] - s["gdp_comuni"] if s["gdp"] is not None and s["gdp_comuni"] is not None else None
        if gap is None:
            line(False, f"{s['abbr']}: gold published {s['gdp']!r}, municipal sum {s['gdp_comuni']!r}")
        elif not s["gdp_suppressed"]:
            tol = ROUNDING_EUR * n if n else None
            line(tol is not None and abs(gap) <= tol,
                 f"{s['abbr']}: published gold − sum of {n} municipalities = {_eur(gap, True)} "
                 f"(within the source's rounding, ±{_eur(tol or 0)})")
        else:
            who = ", ".join(f"{c} {name_of.get(c, '?')}" for c in s["gdp_suppressed"])
            line(gap > 0, f"{s['abbr']}: published gold − sum of the disclosed municipalities = {_eur(gap, True)}, explained "
                          f"by the municipalities Istat suppresses (left null): {who}")
    return out
