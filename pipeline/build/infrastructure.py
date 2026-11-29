"""Tile improvements: motorways and main railway lines rasterised onto hex links, plus ports and airports.

Lines are never shipped as polylines. Each OpenStreetMap way is clipped to the map, sampled every SAMPLE_KM along its
length, each sample is mapped to its hex, repeats in a row are dropped, a cell whose neighbours on the line already touch is dropped (the line only clipped
its corner; this keeps a road along a row boundary from zigzagging), and every step between two cells becomes a link
between neighbouring cells (a step that skips cells is filled with a hex line walk). The browser draws a link as a
road or rail segment from hex centre to hex centre. Samples on land outside the two regions break the line, and a
link needs one end on land of the regions and neither end on land outside them (Austria, Switzerland, the other
Italian regions).

The original sampled every 4 km on 25 km hexes: every distance here is scaled by HEX_KM / 25. Ways are rasterised one
by one: chaining a motorway's ways end to end (world.chain_lines) joins its two carriageways into loops, and the corner
rule then cuts the loops' tips, leaving gaps; adjacent ways share their end point, so no gap opens between them.

Roads: one class, every carriageway OpenStreetMap tags `highway=motorway` (slip roads are `motorway_link`, left out),
named by its national `ref` (A4, A22, SPV…). Rail: one tier, every way tagged `railway=rail` + `usage=main`.

Airports: every airport of Eurostat's avia_paoa whose position (Wikidata, by ICAO code) falls in a hex inside the two
regions; passengers of the latest year in the dataset; an airport whose series stops earlier stays, with passengers
null and a note if it has data in the last STALE_YEARS years. Ports: every port of Eurostat's mar_go_aa whose position
falls in a hex inside the two regions, the position being that of the Wikidata item carrying the port's UN/LOCODE
(P1937; see transport_hubs.locode_table for the rule when several do); a port without such an item is left out and
listed. A site's `cell` is the land cell of the
regions at its point, or the nearest one up to SITE_RINGS hexes away (ports in the lagoon); x/y stay the true position.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.region import HEX_KM
from ..core.store import load_interim, load_interim_payload, write_web
from .world import chain_lines, clip_polyline

REQUIRES = ["_world", "world.json", "cities.json", "osm_infrastructure", "eurostat_transport", "wikidata_airports",
            "wikidata_ports"]
PRODUCES = ["infrastructure.json"]

SCALE = HEX_KM / 25.0  # the original's hexes were 25 km
SAMPLE_KM = 4.0 * SCALE
SITE_RINGS = 2
STALE_YEARS = 15  # an airport whose series stopped more than this many years before the latest is left out
FOREIGN = -2
ROAD_CLASSES = [{"id": "motorway", "name": "Autostrada"}]
RAIL_TIERS = [{"id": "main", "name": "Linea principale"}]
# FAA's hub classes, by each airport's share of the passengers boarding at all the country's airports (FAA: of US
# enplanements): large >= 1%, medium >= 0.25%, small >= 0.05%, nonhub below. Here: Eurostat's departing passengers
# (PAS_CRD_DEP) over all the Italian airports that report to Eurostat, in the same year.
HUB_SHARES = [("L", 0.01), ("M", 0.0025), ("S", 0.0005), ("N", 0.0)]
HUBS = {"L": "Grande scalo (almeno l'1% dei passeggeri in partenza in Italia)",
        "M": "Scalo medio (dallo 0,25% all'1%)", "S": "Piccolo scalo (dallo 0,05% allo 0,25%)",
        "N": "Scalo minore (meno dello 0,05%)"}
LICENSE = ("Strade e ferrovie derivano da OpenStreetMap: © OpenStreetMap contributors, dati disponibili sotto la "
           "Open Database License (ODbL 1.0), https://www.openstreetmap.org/copyright. Questo file è un database "
           "derivato e resta sotto ODbL.")

RULES = {
    "roads": "Carreggiate autostradali di OpenStreetMap (highway=motorway, svincoli esclusi), campionate ogni "
             f"{SAMPLE_KM * 1000:.0f} m e agganciate ai collegamenti tra centri di esagoni vicini. Una classe sola; il "
             "nome è la sigla nazionale (ref: A4, A22, SPV…), e dove più autostrade passano sugli stessi due esagoni "
             "vince il numero più basso. Si tengono i collegamenti con almeno un capo sulla terra delle due regioni e "
             "nessuno fuori.",
    "rail": "Linee ferroviarie principali di OpenStreetMap (railway=rail con usage=main), campionate ogni "
            f"{SAMPLE_KM * 1000:.0f} m e agganciate ai collegamenti tra centri di esagoni vicini, con la stessa regola "
            "sui confini delle autostrade. Un livello solo: OpenStreetMap non dà il traffico, e le tratte segnate "
            "come alta velocità nelle due regioni sono poche.",
    "ports": "Ogni porto della tabella Eurostat mar_go_aa (porti principali, peso lordo delle merci movimentate) la "
             "cui posizione cade in un esagono delle due regioni. Tonnellate dell'ultimo anno pubblicato (Eurostat dà "
             "migliaia di tonnellate). La posizione è quella dell'elemento Wikidata che porta il codice UN/LOCODE "
             "contenuto nel codice Eurostat (proprietà P1937: IT_0ITVCE → ITVCE); se più elementi hanno lo stesso "
             "codice vince un porto, poi un comune, poi il numero di elemento più basso. Per Venezia e Chioggia il "
             "codice sta sul comune: la posizione è quella del comune ed è indicativa (Venezia cade nel centro "
             "storico, non a Porto Marghera). Il rango è la posizione tra i porti italiani della tabella, per "
             "tonnellate.",
    "airports": "Ogni aeroporto della tabella Eurostat avia_paoa la cui posizione (Wikidata, per codice ICAO) cade in "
                "un esagono delle due regioni, ordinato per passeggeri trasportati (arrivi più partenze) dell'ultimo "
                "anno pubblicato; si danno anche i passeggeri in partenza. Un aeroporto la cui serie si ferma prima "
                f"resta sulla mappa senza passeggeri, con una nota, se ha dati negli ultimi {STALE_YEARS} anni; "
                "altrimenti si esclude. La classe dello scalo dipende dalla sua quota dei passeggeri in partenza sul "
                "totale degli aeroporti italiani che dichiarano a Eurostat: grande dall'1%, medio dallo 0,25%, piccolo "
                "dallo 0,05%, minore sotto. Nessun dato sulle merci.",
}


# ------------------------------------------------------------------ hex helpers


def _axial(grid: HexGrid, cell: int) -> tuple[int, int]:
    col, row = grid.col_row(cell)
    return col - (row - (row & 1)) // 2, row


def _from_axial(grid: HexGrid, q: int, r: int) -> int:
    col = q + (r - (r & 1)) // 2
    if 0 <= col < grid.cols and 0 <= r < grid.rows:
        return grid.index(col, r)
    return -1


def hex_distance(grid: HexGrid, a: int, b: int) -> int:
    (q1, r1), (q2, r2) = _axial(grid, a), _axial(grid, b)
    return (abs(q1 - q2) + abs(r1 - r2) + abs((q1 + r1) - (q2 + r2))) // 2


def hex_walk(grid: HexGrid, a: int, b: int) -> list[int]:
    """Cells on the hex line from a to b, both included (cube lerp with a tiny nudge to break ties)."""
    n = hex_distance(grid, a, b)
    if n <= 1:
        return [a, b] if a != b else [a]
    (q1, r1), (q2, r2) = _axial(grid, a), _axial(grid, b)
    out = []
    for i in range(n + 1):
        t = i / n
        x = q1 + (q2 - q1) * t + 1e-6
        z = r1 + (r2 - r1) * t + 1e-6
        y = -x - z
        rx, ry, rz = round(x), round(y), round(z)
        dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy <= dz:
            rz = -rx - ry
        c = _from_axial(grid, rx, rz)
        if c >= 0 and (not out or out[-1] != c):
            out.append(c)
    return out


def sample_cells(grid: HexGrid, pts: list[tuple[float, float]], keep=None, step: float = SAMPLE_KM) -> list[list[int]]:
    """Runs of distinct consecutive cells along a projected line, sampled every `step` km. `keep(x, y)` False
    breaks the run (the sample is dropped)."""
    runs, run = [], []

    def add(x, y):
        nonlocal run
        if keep is not None and not keep(x, y):
            if len(run) > 1:
                runs.append(run)
            run = []
            return
        c = grid.cell_at(x, y)
        if c < 0:
            return
        if not run or run[-1] != c:
            run.append(c)

    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(steps):
            t = i / steps
            add(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
    if pts:
        add(*pts[-1])
    if len(run) > 1:
        runs.append(run)
    return runs


def straighten(grid: HexGrid, run: list[int]) -> list[int]:
    """Drop detour cells: where the cells before and after a cell are neighbours themselves, the line only clipped
    that cell's corner. Without this, a road running along a row boundary zigzags between two rows."""
    out = []
    for c in run:
        while len(out) >= 2 and c in grid.neighbours(out[-2]):
            out.pop()
        if not out or out[-1] != c:
            out.append(c)
    return out


def links_of(grid: HexGrid, run: list[int]) -> list[tuple[int, int]]:
    out = []
    run = straighten(grid, [c for path in ([run[0]], *(hex_walk(grid, a, b)[1:] for a, b in zip(run, run[1:])))
                            for c in path])
    for a, b in zip(run, run[1:]):
        path = hex_walk(grid, a, b)
        for u, v in zip(path, path[1:]):
            if u != v:
                out.append((u, v) if u < v else (v, u))
    return out


def allowed(owner, a: int, b: int) -> bool:
    """A link needs one end on land of the regions and neither end on land outside them."""
    if owner[a] == FOREIGN or owner[b] == FOREIGN:
        return False
    return owner[a] >= 0 or owner[b] >= 0


# ------------------------------------------------------------------ roads and rail


_REF_SPACE = re.compile(r"^([A-Za-z]+) (\d)")  # 'A 22' → 'A22'


def route_name(ref: str | None) -> str | None:
    """The national route number from an OpenStreetMap `ref`: 'A4;E70' → 'A4', 'A 22' → 'A22', 'E45' → 'E45'.

    Of several values (separated by ';'), the first that is not a European E-route wins; an E-route only if
    nothing else is given."""
    if not ref:
        return None
    parts = [_REF_SPACE.sub(r"\1\2", " ".join(p.split())) for p in ref.split(";") if p.strip()]
    national = [p for p in parts if not (p[:1] in "Ee" and p[1:].isdigit())]
    return (national or parts or [None])[0]


def _route_key(name: str) -> tuple:
    digits = "".join(ch for ch in name if ch.isdigit())
    return (len(digits) or 9, int(digits) if digits else 999, name)


def project_lines(lines, proj, width: float, height: float, chain: bool = False):
    """Projected and clipped to the map rectangle; with `chain`, ways whose ends meet are joined first."""
    pts = [[proj(lon, lat) for lon, lat in line] for line in lines if len(line) >= 2]
    return [piece for line in (chain_lines(pts) if chain else pts) for piece in clip_polyline(line, width, height)]


def rasterise(grid, owner, lines, step: float = SAMPLE_KM) -> list[tuple[int, int]]:
    """Every allowed link along projected `lines`; samples on foreign land break the line."""
    def keep(x, y):
        c = grid.cell_at(x, y)
        return c >= 0 and owner[c] != FOREIGN

    out = []
    for line in lines:
        for run in sample_cells(grid, line, keep, step):
            out += [(a, b) for a, b in links_of(grid, run) if allowed(owner, a, b)]
    return out


def build_roads(grid, proj, owner, ways, width, height):
    by_ref = defaultdict(list)
    for w in ways:
        by_ref[route_name(w.get("ref"))].append(w["line"])
    names = defaultdict(Counter)
    for name, lines in sorted(by_ref.items(), key=lambda kv: str(kv[0])):
        for a, b in rasterise(grid, owner, project_lines(lines, proj, width, height)):
            names[(a, b)][name] += 1
    roads = []
    for (a, b), cnt in sorted(names.items()):
        named = [n for n in cnt if n]
        roads.append([a, b, 0, min(named, key=_route_key) if named else None])
    return roads


def build_rail(grid, proj, owner, ways, width, height):
    pairs = set()
    for w in ways:
        pairs.update(rasterise(grid, owner, project_lines([w["line"]], proj, width, height)))
    return [[a, b, 0] for a, b in sorted(pairs)]


# ------------------------------------------------------------------ sites


class Locator:
    """lon/lat → the site's place on the map: x/y, the regions' land cell, municipality, city and province."""

    def __init__(self, world: dict, rings: int = SITE_RINGS):
        self.grid, self.proj = HexGrid(**world["grid"]), MapProjection(**world["projection"])
        self.owner, self.admin, self.county, self.codes = world["owner"], world["admin"], world["county"], world["counties"]
        self.rings = rings
        meta = json.loads((WEB_DATA / "world.json").read_text())
        self.abbrs = [s["abbr"] for s in meta["states"]]
        self.names = {c["geoid"]: c["name"] for c in meta["counties"]}
        self.city_of = {code: c["id"] for c in json.loads((WEB_DATA / "cities.json").read_text())
                        for code in c["counties"]}

    def land_cell(self, x, y, rings=None) -> int:
        grid, owner = self.grid, self.owner
        cell = grid.cell_at(x, y)
        if cell < 0:
            return -1
        if owner[cell] >= 0:
            return cell
        seen, frontier = {cell}, [cell]
        for _ in range(self.rings if rings is None else rings):
            ring = [n for c in frontier for n in grid.neighbours(c) if n not in seen]
            ring = list(dict.fromkeys(ring))
            seen.update(ring)
            land = [n for n in ring if owner[n] >= 0]
            if land:
                return min(land, key=lambda n: math.dist(grid.center(*grid.col_row(n)), (x, y)))
            frontier = ring
        return -1

    def inside(self, lon, lat) -> bool:
        """True if the point's hex lies inside the outlines of the two regions (land or water)."""
        if lon is None or lat is None:
            return False
        c = self.grid.cell_at(*self.proj(lon, lat))
        return c >= 0 and self.admin[c] >= 0

    def place(self, lon, lat, rings=None) -> dict | None:
        if not self.inside(lon, lat):
            return None
        x, y = self.proj(lon, lat)
        cell = self.land_cell(x, y, rings)
        if cell < 0:
            return None
        ci = self.county[cell]
        code = self.codes[ci] if ci >= 0 else None
        return {"x": round(x, 1), "y": round(y, 1), "cell": cell, "county": code,
                "cbsa": self.city_of.get(code) if code else None, "state": self.abbrs[self.owner[cell]]}


def hub_class(departing, national) -> str | None:
    if departing is None or not national:
        return None
    share = departing / national
    return next(h for h, least in HUB_SHARES if share >= least)


def _int(v):
    return None if v is None else int(round(v))


def build_airports(loc: Locator, euro: dict, coords: dict) -> tuple[list[dict], int | None, list[str], list[str]]:
    """(airports, latest year, ICAO codes without coordinates, airports of the regions left out as stale)."""
    years = [int(y) for a in euro["airports"].values() for y, v in a["years"].items() if v["passengers"] is not None]
    year = max(years) if years else None
    national = sum(a["years"].get(str(year), {}).get("departing") or 0 for a in euro["airports"].values())
    out, unplaced, stale = [], [], []
    for code, a in sorted(euro["airports"].items()):
        c = coords.get(a["icao"])
        if not c or c["lon"] is None:
            unplaced.append(a["icao"])
            continue
        at = loc.place(c["lon"], c["lat"])
        if at is None:
            continue
        cur, prev = a["years"].get(str(year), {}), a["years"].get(str(year - 1), {})
        seen = [int(y) for y, v in a["years"].items() if v["passengers"] is not None]
        last = max(seen) if seen else None
        if last is None or last < year - STALE_YEARS:
            stale.append(f"{a['icao']} {c['name']} (last year {last})")
            continue
        note = None
        if cur.get("passengers") is None:
            note = (f"La serie annuale Eurostat di questo aeroporto si ferma al {last}: nessun dato di traffico per il "
                    f"{year}." if last else f"Nessun dato di traffico Eurostat per il {year}.")
        out.append({
            "id": a["icao"], "name": (c["name"][:1].upper() + c["name"][1:]) if c["name"] else a["icao"], "city": loc.names.get(at["county"]),
            "hub": hub_class(cur.get("departing"), national),
            "enplanements": _int(cur.get("departing")), "enplanements_prev": _int(prev.get("departing")),
            "cargo_lbs": None, "year": year,
            "passengers": _int(cur.get("passengers")), "passengers_prev": _int(prev.get("passengers")),  # (fork)
            "last_year": last, "note": note, "eurostat": code, "wikidata": c["item"],  # (fork)
            **at,
        })
    out.sort(key=lambda a: (-(a["passengers"] or 0), a["id"]))
    return out, year, unplaced, stale


def build_ports(loc: Locator, euro: dict, places: dict) -> tuple[list[dict], int | None, list[str]]:
    """(ports, year, Eurostat codes without coordinates). `places`: the wikidata_ports interim's {UN/LOCODE: {item,
    lon, lat, name, kind}}. Aggregates ("Italy - …") are not ports."""
    real = {c: p for c, p in euro["ports"].items() if not (p.get("name") or "").startswith("Italy")}
    years = [int(y) for p in real.values() for y, v in p["years"].items() if v["tonnes"] is not None]
    year = max(years) if years else None
    tons = {c: p["years"].get(str(year), {}).get("tonnes") for c, p in real.items()}
    order = sorted((c for c in real if tons[c] is not None), key=lambda c: -tons[c])
    rank = {c: k for k, c in enumerate(order, 1)}
    out, missing = [], []
    for code, p in sorted(real.items()):
        ll = places.get(p["locode"])
        if not ll or ll["lon"] is None:
            missing.append(f"{code} {p.get('name')}")
            continue
        at = loc.place(ll["lon"], ll["lat"])
        if at is None:
            continue
        out.append({"id": p["locode"], "name": p.get("name") or ll["name"], "type": "coastal", "rank": rank.get(code),
                    "tons": tons[code], "domestic": None, "foreign": None, "imports": None, "exports": None,
                    "year": year, "unit": "t", "eurostat": code, "wikidata": ll["item"],  # (fork)
                    "position": ll.get("kind"), **at})  # (fork) what the Wikidata item is: port, comune or other
    out.sort(key=lambda p: (p["rank"] is None, p["rank"] or 0))
    return out, year, missing


# ------------------------------------------------------------------ build


def km_of(links: list, radius: float) -> float:
    """Approximate length: links × the distance between neighbouring hex centres."""
    return len(links) * math.sqrt(3) * radius


def build() -> None:
    world = load_interim("_world")
    grid, proj, owner = HexGrid(**world["grid"]), MapProjection(**world["projection"]), world["owner"]
    meta = json.loads((WEB_DATA / "world.json").read_text())
    width, height = meta["width"], meta["height"]
    osm_payload = load_interim_payload("osm_infrastructure")
    osm = osm_payload["data"]
    roads = build_roads(grid, proj, owner, osm["motorways"], width, height)
    rail = build_rail(grid, proj, owner, osm["rail"], width, height)

    loc = Locator(world)
    euro_payload = load_interim_payload("eurostat_transport")
    euro = euro_payload["data"]
    airports, a_year, unplaced, stale = build_airports(loc, euro, load_interim("wikidata_airports")["airports"])
    ports, p_year, no_coords = build_ports(loc, euro, load_interim("wikidata_ports")["places"])

    osm_vintage = osm_payload["vintage"]
    doc = {
        "version": 1,
        "vintage": {"roads": osm_vintage, "rail": osm_vintage, "ports": f"Eurostat mar_go_aa, {p_year}",
                    "airports": f"Eurostat avia_paoa, {a_year}"},
        "sources": ["osm_infrastructure", "eurostat_transport", "wikidata_airports", "wikidata_ports"],
        "license": LICENSE,  # (fork) rule 15: files derived from OpenStreetMap are ODbL
        "rules": RULES,
        "road_classes": ROAD_CLASSES,
        "rail_tiers": RAIL_TIERS,
        "hubs": HUBS,
        "roads": roads,
        "rail": rail,
        "ports": ports,
        "airports": airports,
    }
    write_web("infrastructure.json", doc)
    road_cells = {c for a, b, *_ in roads for c in (a, b) if owner[c] >= 0}
    rail_cells = {c for a, b, _ in rail for c in (a, b) if owner[c] >= 0}
    names = Counter(r[3] for r in roads)
    print(f"    roads: {len(roads)} motorway links on {len(road_cells)} hexes of the regions (~{km_of(roads, grid.radius):,.0f} km), "
          f"routes {dict(sorted(names.items(), key=lambda kv: str(kv[0])))}")
    print(f"    rail: {len(rail)} links on {len(rail_cells)} hexes (~{km_of(rail, grid.radius):,.0f} km)")
    print(f"    airports {a_year}: " + ", ".join(f"{a['id']} {a['name']} {a['passengers']}" for a in airports)
          + (f"; Italian ICAO codes without coordinates: {unplaced}" if unplaced else "")
          + (f"; left out, series stopped more than {STALE_YEARS} years before {a_year}: {stale}" if stale else ""))
    print(f"    ports {p_year}: " + ", ".join(f"{p['id']} {p['name']} {p['tons']} t (#{p['rank']})" for p in ports)
          + f"; Italian ports without a Wikidata position (left out): {no_coords}")


# ------------------------------------------------------------------ check

WINDOW_CARRIAGEWAY_KM = 3068  # survey (docs/FONTI.md F17): motorway carriageways in the whole 10-14 E, 44-48 N window
WINDOW_TRACK_KM = 3315  # same survey: main-line track in the whole window


def _neighbours(grid_doc):
    return HexGrid(grid_doc["radius"], grid_doc["cols"], grid_doc["rows"])


def check(web_dir: Path) -> list[tuple[str, str]]:
    path = Path(web_dir) / "infrastructure.json"
    if not path.exists():
        return [("NOTE", "infrastructure.json not built (optional; run: build infrastructure)")]
    out = []
    doc = json.loads(path.read_text())
    for k in ("version", "vintage", "sources", "rules", "road_classes", "rail_tiers", "roads", "rail", "ports",
              "airports"):
        if k not in doc:
            out.append(("FAIL", f"infrastructure.json lacks '{k}'"))
    if any(lv == "FAIL" for lv, _ in out):
        return out
    if doc["version"] != 1:
        out.append(("FAIL", f"infrastructure.json version {doc['version']!r} (expected 1)"))
    if "osm_infrastructure" in doc["sources"] and "ODbL" not in str(doc.get("license", "")):
        out.append(("FAIL", "infrastructure.json is derived from OpenStreetMap but its `license` does not say ODbL"))
    wpath = Path(web_dir) / "world.json"
    world = json.loads(wpath.read_text()) if wpath.exists() else None
    if not world or "grid" not in world:
        return out + [("NOTE", "infrastructure.json: world.json unavailable, cell checks skipped")]
    grid = _neighbours(world["grid"])
    owner = world.get("owner") or []
    n = grid.size
    county_ids = {c["geoid"] for c in world.get("counties", [])}
    abbrs = {s.get("abbr") for s in world.get("states", [])}
    cpath = Path(web_dir) / "cities.json"
    city_ids = {c["id"] for c in json.loads(cpath.read_text())} if cpath.exists() else None
    spath = Path(web_dir) / "sources.json"
    if spath.exists():
        src = json.loads(spath.read_text())
        ids = {s["id"] for s in (src.get("sources", src) if isinstance(src, dict) else src) if isinstance(s, dict)}
        miss = [s for s in doc["sources"] if s not in ids]
        if ids and miss:
            out.append(("WARN", f"infrastructure.json cites sources missing from sources.json: {miss}"))
        odbl = [s["id"] for s in (src if isinstance(src, list) else []) if isinstance(s, dict)
                and s.get("id") == "osm_infrastructure" and "ODbL" not in str(s.get("license", ""))]
        if odbl:
            out.append(("FAIL", "sources.json: osm_infrastructure is not marked ODbL"))

    def bad_link(link, ncls):
        if not isinstance(link, list) or len(link) < 3:
            return "shape"
        a, b, c = link[:3]
        if not all(isinstance(v, int) for v in (a, b, c)):
            return "types"
        if not (0 <= a < b < n):
            return "order/range"
        if b not in grid.neighbours(a):
            return "not neighbours"
        if len(owner) == n and owner[a] < 0 and owner[b] < 0:
            return "no end on land of the regions"
        if len(owner) == n and FOREIGN in (owner[a], owner[b]):
            return "an end on land outside the regions"
        if not 0 <= c < ncls:
            return "class"
        return None

    width = math.sqrt(3) * world["grid"]["radius"]
    for key, ncls, window_km in (("roads", len(doc["road_classes"]), WINDOW_CARRIAGEWAY_KM),
                                 ("rail", len(doc["rail_tiers"]), WINDOW_TRACK_KM)):
        links = doc[key]
        bad = [(l, why) for l in links if (why := bad_link(l, ncls))]
        pairs = [tuple(l[:2]) for l in links if isinstance(l, list)]
        dup = len(pairs) - len(set(pairs))
        if bad or dup:
            out.append(("FAIL", f"infrastructure.json {key}: {len(bad)} bad links (e.g. {bad[:2]}), {dup} duplicates"))
        else:
            cells = {c for l in links for c in l[:2]}
            out.append(("PASS", f"infrastructure.json {key}: {len(links)} neighbour links on {len(cells)} hexes"))
        km = len(links) * width
        out.append(("NOTE", f"infrastructure.json {key}: about {km:,.0f} km inside the regions (links × {width:.2f} km "
                            f"between hex centres); the survey measured {window_km:,} km in the whole download window "
                            f"({'carriageways, both directions' if key == 'roads' else 'track'}, Austria and the "
                            f"neighbouring regions included)"))
    if any(not (r[3] is None or isinstance(r[3], str)) for r in doc["roads"] if len(r) > 3):
        out.append(("FAIL", "infrastructure.json roads: route name must be a string or null"))
    else:
        routes = Counter(r[3] for r in doc["roads"] if len(r) > 3)
        out.append(("NOTE", "infrastructure.json roads by route (links): " + ", ".join(
            f"{k or 'senza nome'} {v}" for k, v in sorted(routes.items(), key=lambda kv: (-kv[1], str(kv[0]))))))

    def check_sites(key, num_keys):
        probs = []
        for s in doc[key]:
            c = s.get("cell")
            if not isinstance(c, int) or not 0 <= c < n or (len(owner) == n and owner[c] < 0):
                probs.append(f"{s.get('id')}: cell {c!r} is not land of the regions")
                continue
            if any(s.get(k) is not None and not isinstance(s.get(k), (int, float)) for k in num_keys):
                probs.append(f"{s.get('id')}: non-numeric value")
            cx, cy = grid.center(*grid.col_row(c))
            if not all(isinstance(s.get(k), (int, float)) for k in ("x", "y")) or \
                    math.dist((cx, cy), (s["x"], s["y"])) > (SITE_RINGS + 1) * world["grid"]["radius"] * 2:
                probs.append(f"{s.get('id')}: x/y far from its cell")
            if s.get("county") is not None and county_ids and s["county"] not in county_ids:
                probs.append(f"{s.get('id')}: unknown municipality {s['county']}")
            if s.get("cbsa") is not None and city_ids is not None and s["cbsa"] not in city_ids:
                probs.append(f"{s.get('id')}: unknown city {s['cbsa']}")
            if abbrs and s.get("state") not in abbrs:
                probs.append(f"{s.get('id')}: unknown province {s.get('state')!r}")
        ids = [s.get("id") for s in doc[key]]
        if len(ids) != len(set(ids)):
            probs.append("duplicate ids")
        return probs

    for key, nums in (("ports", ("tons", "domestic", "foreign", "imports", "exports", "rank")),
                      ("airports", ("enplanements", "enplanements_prev", "cargo_lbs", "passengers", "passengers_prev"))):
        probs = check_sites(key, nums)
        if probs:
            out.append(("FAIL", f"infrastructure.json {key}: {len(probs)} problems, e.g. {probs[:3]}"))
        else:
            out.append(("PASS", f"infrastructure.json {key}: {len(doc[key])} sites on land of the regions"))
    pas = [a.get("passengers") for a in doc["airports"]]
    if any(p is None and not a.get("note") for p, a in zip(pas, doc["airports"])):
        out.append(("FAIL", "infrastructure.json airports: an airport without passengers has no note"))
    if [p for p in pas if p is not None] != sorted((p for p in pas if p is not None), reverse=True):
        out.append(("FAIL", "infrastructure.json airports: not sorted by passengers"))
    out.append(("NOTE", "infrastructure.json airports: " + "; ".join(
        f"{a.get('id')} {a.get('name')}, {a.get('state')}: "
        + (f"{a['passengers']:,} passengers in {a.get('year')} (hub {a.get('hub')})".replace(",", ".")
           if a.get("passengers") is not None else f"passengers null ({a.get('note')})")
        for a in doc["airports"])))
    out.append(("NOTE", "infrastructure.json ports: " + "; ".join(
        f"{p.get('id')} {p.get('name')}, {p.get('state')}: "
        + (f"{p['tons']:,} t in {p.get('year')} (#{p.get('rank')} in Italy)".replace(",", ".")
           if p.get("tons") is not None else "tonnes null")
        for p in doc["ports"])))
    size = path.stat().st_size
    if size > 300_000:
        out.append(("WARN", f"infrastructure.json is {size / 1e3:.0f} kB (eager files should stay under ~300 kB)"))
    return out
