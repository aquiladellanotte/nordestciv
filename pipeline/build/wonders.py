"""Wonders: UNESCO World Heritage sites, the largest parks, the universities and the cultural properties with the most
Wikipedia language versions, each picked by a published rule (SPEC section 6, "Meraviglie"). Nothing is hand-picked:
every rule is `curated: false` (the original's hand-picked landmark rule is dropped).

Ported from the original (national parks by visits, R1 universities by R&D, curated landmarks). Here:

* unesco: every World Heritage site with the site itself or one of its components in the two regions, ONE wonder per
  site (Wikidata, `wikidata_sites`). See `unesco_sites`.
* park: the N_PARKS national and regional/provincial nature parks with land in the two regions, by decreed area
  (EUAP, `euap`), each with the hexes it covers in the regions. See `parks`.
* university: every university with its seat in the two regions, by enrolled students (MUR-USTAT, `mur_ustat`),
  placed at the centre of the seat's municipality (`wikidata_comuni`). See `universities`.
* landmark: cultural properties of admitted types ranked by Wikidata sitelinks, at most PER_HEX per hex, up to
  TOTAL wonders in all (`wikidata_sites`). See `landmarks`.

"In the two regions" is the point-in-hex test of the original: the hex holding the point must be land of the
regions (`owner >= 0`); a point on a water hex inside the regions' outlines (the lagoon, a lake) moves to the
nearest land hex of the regions among the six around it, as the original snapped offshore sites. Writes
web/data/wonders.json (loaded eagerly; a few tens of kB).
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from ..core.geo import MapProjection, Shape, ShapeIndex
from ..core.hexgrid import HexGrid
from ..core.paths import INTERIM, WEB_DATA
from ..core.store import load_interim, load_interim_payload, save_interim, write_web
from ..sources.wikidata_sites import is_component_id, site_key

REQUIRES = ["_world", "istat_boundaries", "wikidata_sites", "unesco_whc", "euap", "mur_ustat", "wikidata_comuni",
            "cities.json"]
PRODUCES = ["wonders.json", "_wonders_check"]
SOURCES = ["wikidata_sites", "euap", "mur_ustat", "wikidata_comuni", "istat_boundaries"]

# The official World Heritage List (`unesco_whc`) may NOT be republished: whc.unesco.org's terms require "prior
# written authorization" for "any republication ... of any UNESCO/WHC data". With this off (the default) nothing
# from it reaches web/data: it is only a cross-check, written to the `_wonders_check` interim for check(), and a
# UNESCO wonder shows Wikidata's year (CC0) only where it equals the official one. Turn it on (the official year is
# then published, and unesco_whc cited) ONLY after the project owner has UNESCO's written authorization.
PUBLISH_UNESCO_YEAR = False

TOTAL = 40  # wonders in all: every UNESCO site, N_PARKS parks, every university, then cultural properties
N_PARKS = 10
PARK_TYPES = ("PNZ", "PNR")  # EUAP: national parks; regional and provincial nature parks
PARK_MIN_SHARE = 0.1  # of the hexes a park's polygon covers, the share that must be land of the regions
PER_HEX = 2  # wonders per hex, counting every rule: a cultural property enters only a hex holding fewer (decided
# by Filippo, 29 November 2026; rules 1-3 take precedence and are never dropped, so their hexes may hold more)
EUAP_YEAR = 2010  # the 6th update of the EUAP list
NATURAL_CRITERIA = {"vii", "viii", "ix", "x"}  # UNESCO criteria (vii)-(x) are the natural ones
KINDS = {"natural", "recreation", "coastal", "monument", "university", "landmark"}
RULE_ORDER = ["unesco", "park", "university", "landmark"]
RULE_SOURCE = {"unesco": "wikidata_sites", "park": "euap", "university": "mur_ustat", "landmark": "wikidata_sites"}

UNESCO_YEAR_OFF = (
    "L'anno di iscrizione è quello di Wikidata e si mostra solo dove coincide con quello della Lista del patrimonio "
    "mondiale ufficiale dell'UNESCO, che si consulta come riscontro e non si ripubblica, perché le sue condizioni d'uso "
    "chiedono un'autorizzazione scritta. Dove i due anni non coincidono l'anno non è indicato."
)
UNESCO_YEAR_ON = ("L'anno di iscrizione viene dalla Lista del patrimonio mondiale del Centro del patrimonio mondiale "
                  "UNESCO, ripubblicata con la sua autorizzazione scritta.")
PLACE_TEXT = (
    "Un luogo conta come dentro le due regioni se l'esagono che contiene il suo punto è terra del Veneto o del "
    "Trentino-Alto Adige; un punto su un esagono d'acqua dentro i confini delle due regioni (laguna, lago) passa "
    "all'esagono di terra delle due regioni più vicino tra i sei confinanti."
)
NAME_TEXT = ("Il nome è l'etichetta italiana dell'elemento Wikidata (con l'iniziale maiuscola); se manca, quella "
             "tedesca, poi quella inglese.")


# --- placing points ---------------------------------------------------------------------------------------------


class Locator:
    """lon/lat → (x, y, land cell of the regions) and map km → municipality code / city id / province abbr."""

    def __init__(self, world: dict, boundaries: dict, cities: list[dict]):
        self.world = world
        self.proj = MapProjection(**world["projection"])
        self.grid = HexGrid(**world["grid"])
        self.owner = world["owner"]
        self.admin = world.get("admin") or [-1] * len(self.owner)
        self.codes = list(world["counties"])
        self.county_ids, shapes = [], []
        for c in boundaries["comuni"]:
            self.county_ids.append(c["pro_com"])
            shapes.append(Shape([[self.proj.from_utm(x, y) for x, y in ring] for ring in c["rings"]]))
        self.county_index = ShapeIndex(shapes, 10.0)
        self.names = {c["pro_com"]: c["name"] for c in boundaries["comuni"]}
        self.abbr = {p["code"]: p["abbr"] for p in boundaries["provinces"]}
        self.city_of = {g: c["id"] for c in cities for g in c.get("counties") or []}

    def centre(self, cell: int) -> tuple[float, float]:
        return self.grid.center(*self.grid.col_row(cell))

    def land_cell(self, x: float, y: float) -> int:
        """The land cell of the regions holding (x, y); for a water cell inside the regions' outlines the nearest
        land cell of the regions among its six neighbours (ties: lower index); -1 otherwise."""
        cell = self.grid.cell_at(x, y)
        if cell < 0:
            return -1
        if self.owner[cell] >= 0:
            return cell
        if self.admin[cell] < 0:
            return -1
        land = [n for n in self.grid.neighbours(cell) if self.owner[n] >= 0]
        if not land:
            return -1
        return min(land, key=lambda n: (math.dist(self.centre(n), (x, y)), n))

    def county_at(self, x: float, y: float, cell: int) -> str | None:
        k = self.county_index.locate(x, y)
        if k >= 0:
            return self.county_ids[k]
        i = self.world["county"][cell] if cell >= 0 else -1
        return self.codes[i] if i is not None and i >= 0 else None

    def at_cell(self, cell: int, x: float | None = None, y: float | None = None) -> dict:
        """Position fields for a wonder on `cell`: the point (rounded to 0.1 km) when it lies in that cell, else the
        cell's centre; municipality at the point (or of the cell), its city and province."""
        if x is None or self.grid.cell_at(round(x, 1), round(y, 1)) != cell:
            x, y = self.centre(cell)
            county = self.codes[self.world["county"][cell]] if self.world["county"][cell] >= 0 else None
        else:
            county = self.county_at(x, y, cell)
        x, y = round(x, 1), round(y, 1)
        return {"x": x, "y": y, "cell": cell, "county": county, "cbsa": self.city_of.get(county) if county else None,
                "state": self.abbr.get(county[:3]) if county else None}

    def place(self, lon: float | None, lat: float | None) -> dict | None:
        """Position fields of a lon/lat point, or None if it is not in the two regions (see module doc)."""
        if lon is None or lat is None:
            return None
        x, y = self.proj(lon, lat)
        cell = self.land_cell(x, y)
        return None if cell < 0 else self.at_cell(cell, x, y)

    def covered_cells(self, shape: Shape) -> tuple[list[int], int]:
        """(land cells of the regions whose centre lies inside `shape`, number of grid cells whose centre does)."""
        g, cells, total = self.grid, [], 0
        dy = 1.5 * g.radius
        x0, y0, x1, y1 = shape.bbox
        for row in range(max(0, int(y0 / dy) - 1), min(g.rows, int(y1 / dy) + 2)):
            for col in range(g.cols):
                cx, cy = g.center(col, row)
                if x0 <= cx <= x1 and y0 <= cy <= y1 and shape.contains(cx, cy):
                    total += 1
                    idx = g.index(col, row)
                    if self.owner[idx] >= 0:
                        cells.append(idx)
        return sorted(cells), total


def _qnum(qid: str | None) -> int:
    return int(qid[1:]) if qid and qid[1:].isdigit() else 1 << 62


def label(labels: dict) -> tuple[str | None, str | None]:
    """(name, language) by the name rule: Italian, else German, else English label; (None, None) without labels."""
    for lang in ("it", "de", "en"):
        v = (labels or {}).get(lang)
        if v:
            return v[:1].upper() + v[1:], lang
    return None, None


# --- rule 1: UNESCO ---------------------------------------------------------------------------------------------


def site_groups(items: list[dict]) -> dict[str, dict]:
    """{site number: {site: item | None, components: [items]}} from the wikidata_sites `unesco` items.

    The site's own item holds a site id (no component suffix: '712', '712bis', '1237rev'). Where several items hold
    one, an item that is an instance of "comune of Italy" or is "part of" another of them is a component (Venezia,
    the city, is part of "Venezia e la sua laguna"; Verona, the city, against "centro storico di Verona"); among the
    rest the lowest item number wins and the others become components. Every other item of the site (component ids
    like '712-004') is a component. An item with ids of two sites belongs to both."""
    groups: dict[str, dict] = {}
    for it in items:
        for key in it["sites"]:
            g = groups.setdefault(key, {"cands": [], "components": []})
            own = [w for w in it["whs"] if not is_component_id(w) and site_key(w) == key]
            (g["cands"] if own else g["components"]).append(it)
    out = {}
    for key, g in groups.items():
        cands = g["cands"]
        ids = {c["item"] for c in cands}
        main = [c for c in cands if not c["comune"] and not (set(c["part_of"]) & (ids - {c["item"]}))] or cands
        site = min(main, key=lambda c: _qnum(c["item"])) if main else None
        comps = g["components"] + [c for c in cands if c is not site]
        out[key] = {"site": site, "components": sorted(comps, key=lambda c: _qnum(c["item"]))}
    return out


def unesco_sites(loc, items: list[dict], official: dict | None = None) -> tuple[list[dict], set[str]]:
    """(wonders, Wikidata items taken). A site counts when one of its components, or the site's own point, is in the
    two regions. Position: the component in the regions with the most sitelinks (ties: lower item number); without
    one, the site's own point. Ranked by UNESCO site number. `official`: {site number: unesco_whc site}, for the year
    (see `site_year`)."""
    official = official or {}
    out, taken = [], set()
    for key, g in sorted(site_groups(items).items(), key=lambda kv: int(kv[0])):
        site, comps = g["site"], g["components"]
        inside = [(c, p) for c in comps for p in [loc.place(c["lon"], c["lat"])] if p]
        if inside:
            rep, pos = min(inside, key=lambda cp: (-(cp[0]["sitelinks"] or 0), _qnum(cp[0]["item"])))
        elif site and (pos := loc.place(site["lon"], site["lat"])):
            rep = site
        else:
            continue
        name, lang = label((site or rep)["labels"])
        crit = (site or {}).get("criteria") or []
        wd_years = sorted(int(s[:4]) for s in (site or {}).get("start") or [] if s[:4].isdigit())
        taken |= {rep["item"]} | ({site["item"]} if site else set())
        out.append({
            "id": f"unesco-{key}", "name": name or (site or rep)["item"], "short": name or (site or rep)["item"],
            "kind": "natural" if crit and set(crit) <= NATURAL_CRITERIA else "landmark",
            "rule": "unesco", "rank": None,
            "metrics": {"unesco_id": key, "wikidata": site["item"] if site else None, **site_year(wd_years[0] if wd_years else None, (official.get(key) or {}).get("year")),
                        "criteria": crit, "components": len(comps), "components_inside": len(inside),
                        "placed_at": rep["item"], "placed_at_name": label(rep["labels"])[0],
                        "label": lang if site else None},
            **pos, "cells": None, "curated": False, "source": "wikidata_sites",
        })
    for k, w in enumerate(out, 1):
        w["rank"] = k
    return out, taken


# --- rule 2: parks ----------------------------------------------------------------------------------------------

_PARK_PREFIX = re.compile(r"^parco\s+(?:(?:nazionale|naturale|regionale|provinciale|fluviale)\s+)*"
                          r"(?:(?:dell|dello|della|degli|delle|del|dei|di)\b'?\s*)?", re.IGNORECASE)


def park_short(name: str) -> str:
    """'Parco naturale provinciale dell' Adamello Brenta' -> 'Adamello Brenta'."""
    s = _PARK_PREFIX.sub("", " ".join(name.split())).strip()
    return (s[:1].upper() + s[1:]) if s else name


def eligible_parks(loc, areas: list[dict]) -> tuple[list[dict], list[dict]]:
    """(parks with land in the regions, sorted by decreed area; parks left out with the reason)."""
    keep, left = [], []
    for a in areas:
        if a["type"] not in PARK_TYPES or not a.get("rings"):
            continue
        shape = Shape([[loc.proj(lon, lat) for lon, lat in r] for r in a["rings"]])
        cells, total = loc.covered_cells(shape)
        if not cells or len(cells) < PARK_MIN_SHARE * total:
            if total:
                left.append({**a, "why": f"{len(cells)} of {total} hexes in the regions"})
            continue
        if not a.get("decreed_ha"):
            left.append({**a, "why": "no decreed area"})
            continue
        keep.append({**a, "_cells": cells, "_total": total})
    keep.sort(key=lambda a: (-a["decreed_ha"], a["code"]))
    return keep, left


def parks(loc, areas: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """(wonders, the eligible parks beyond N_PARKS, parks left out). Position: the park's hex in the regions nearest
    to the mean centre of those hexes (ties: lower index)."""
    keep, left = eligible_parks(loc, areas)
    out = []
    for rank, a in enumerate(keep[:N_PARKS], 1):
        cells = a["_cells"]
        cx = sum(loc.centre(c)[0] for c in cells) / len(cells)
        cy = sum(loc.centre(c)[1] for c in cells) / len(cells)
        cell = min(cells, key=lambda c: (math.dist(loc.centre(c), (cx, cy)), c))
        out.append({
            "id": f"euap-{a['code']}", "name": a["name"], "short": park_short(a["name"]), "kind": "natural",
            "rule": "park", "rank": rank,
            "metrics": {"area_km2": round(a["decreed_ha"] / 100, 2),
                        "area_km2_polygon": round(a["computed_ha"] / 100, 2) if a.get("computed_ha") else None,
                        "year": EUAP_YEAR, "unit_type": a.get("type_name"), "euap": a["code"],
                        "hexes": len(cells), "hexes_outside": a["_total"] - len(cells), "act": a.get("act")},
            **loc.at_cell(cell), "cells": cells, "curated": False, "source": "euap",
        })
    return out, keep[N_PARKS:], left


# --- rule 3: universities ---------------------------------------------------------------------------------------

_SEAT = re.compile(r"\bdi\s+(.+?)\s*$")


def seat_municipality(name: str, names: dict[str, str]) -> str | None:
    """The municipality named in a university's official name after its last 'di' ('Università Iuav di Venezia' ->
    Venezia), matched exactly against the Italian part of the ISTAT names ('Bolzano/Bozen' -> 'Bolzano'); None if
    no municipality, or more than one, has that name."""
    m = _SEAT.search(name or "")
    if not m:
        return None
    want = m.group(1).strip().casefold()
    hits = [code for code, n in names.items() if n.split("/")[0].strip().casefold() == want]
    return hits[0] if len(hits) == 1 else None


def uni_short(name: str) -> str:
    return re.sub(r"\s+degli\s+studi\s+", " ", name, flags=re.IGNORECASE)


def universities(loc, unis: list[dict], points: dict) -> tuple[list[dict], list[str]]:
    """(wonders ranked by enrolled students, names that could not be placed). Position: the Wikidata point of the
    seat's municipality."""
    out, missing = [], []
    for u in sorted(unis, key=lambda u: (-(u["enrolled"] or 0), u["id"])):
        seat = seat_municipality(u["name"], loc.names)
        pt = points.get(seat) if seat else None
        pos = loc.place(pt["lon"], pt["lat"]) if pt else None
        if not pos:
            missing.append(u["name"])
            continue
        out.append({
            "id": f"univ-{u['id']}", "name": u["name"], "short": uni_short(u["name"]), "kind": "university",
            "rule": "university", "rank": len(out) + 1,
            "metrics": {"enrolled": u["enrolled"], "women": u["women"], "international": u["international"],
                        "year": u["year"], "type": u["kind"], "seat": seat, "seat_name": loc.names.get(seat),
                        "url": u["url"]},
            **pos, "cells": None, "curated": False, "source": "mur_ustat",
        })
    return out, missing


# --- rule 4: cultural properties ---------------------------------------------------------------------------------


def admitted(item: dict, soft: set[str], hard: set[str]) -> tuple[bool, list[str]]:
    """(admitted?, the admitted types its classes descend from). An item enters when one of its classes descends
    from an admitted type; it stays out when a class descends from a hard-excluded type, or from a soft-excluded
    type while not descending from an admitted one."""
    types, out = set(), False
    for c in (item.get("classes") or {}).values():
        excl = set(c.get("excluded") or [])
        types |= set(c.get("admitted") or [])
        if excl & hard or (excl & soft and not c.get("admitted")):
            out = True
    return bool(types) and not out, sorted(types)


def landmarks(loc, items: list[dict], admitted_names: dict, soft: set[str], hard: set[str], taken: set[str],
              quota: int, placed: list[dict] = ()) -> tuple[list[dict], dict]:
    """(wonders, stats). Admitted items in the regions, not taken by the UNESCO rule, by sitelinks (ties: lower item
    number), the first `quota` that find room: an item enters only a hex holding fewer than PER_HEX wonders so far,
    counting the wonders of the other rules already `placed` and the cultural properties before it."""
    stats = {"admitted": 0, "outside": 0, "excluded": [], "taken": [], "capped": []}
    cands = []
    for it in items:
        ok, types = admitted(it, soft, hard)
        name = label(it["labels"])[0] or it["item"]
        if not ok:
            stats["excluded"].append((it["sitelinks"], name))
            continue
        pos = loc.place(it["lon"], it["lat"])
        if not pos:
            stats["outside"] += 1
            continue
        stats["admitted"] += 1
        if it["item"] in taken:
            stats["taken"].append(name)
            continue
        cands.append((it, types, pos))
    cands.sort(key=lambda t: (-(t[0]["sitelinks"] or 0), _qnum(t[0]["item"])))
    out, per_hex = [], Counter(w["cell"] for w in placed)
    for it, types, pos in cands:
        if len(out) == quota:
            break
        name, lang = label(it["labels"])
        if per_hex[pos["cell"]] >= PER_HEX:
            stats["capped"].append((it["sitelinks"], name))
            continue
        per_hex[pos["cell"]] += 1
        out.append({
            "id": f"wd-{it['item']}", "name": name or it["item"], "short": name or it["item"], "kind": "landmark",
            "rule": "landmark", "rank": len(out) + 1,
            "metrics": {"sitelinks": it["sitelinks"], "wikidata": it["item"],
                        "types": [admitted_names.get(t, t) for t in types], "label": lang},
            **pos, "cells": None, "curated": False, "source": "wikidata_sites",
        })
    stats["last_sitelinks"] = out[-1]["metrics"]["sitelinks"] if out else None
    return out, stats


def site_year(wikidata: int | None, official: int | None, publish_official: bool | None = None) -> dict:
    """{year, year_source?} of a UNESCO wonder. Switch off: Wikidata's year only where it equals the official list's,
    else null (missing on either side, or different). Switch on (`PUBLISH_UNESCO_YEAR`): the official year."""
    on = PUBLISH_UNESCO_YEAR if publish_official is None else publish_official
    if on:
        return {"year": official, "year_source": "unesco_whc"} if official is not None else {"year": None}
    if wikidata is not None and wikidata == official:
        return {"year": wikidata, "year_source": "wikidata"}
    return {"year": None}


def official_crosscheck(loc, official: dict, found: list[str]) -> dict:
    """The sites of the official list with a point (component `poi` or the site's own point) in the two regions, by
    the same position rule as the wonders, against the site numbers found through Wikidata. Reported, never used to
    change the result."""
    inside = sorted((sid for sid, s in official.items() if any(loc.place(lon, lat) for lon, lat in s["points"])),
                    key=int)
    return {"official_in_regions": inside, "found": sorted(found, key=int),
            "only_official": [s for s in inside if s not in found], "only_wikidata": [s for s in found if s not in inside]}


# --- rule texts ---------------------------------------------------------------------------------------------------


def _list(names) -> str:
    names = list(names)
    return ", ".join(names[:-1]) + " e " + names[-1] if len(names) > 1 else "".join(names)


def rules(counts: dict, floor: int, admitted_names: dict, soft: dict, hard: dict, uni_year: str | None,
          n_eligible_parks: int) -> list[dict]:
    return [
        {"id": "unesco", "kind": "landmark", "kinds": ["natural", "landmark"], "year": None,
         "sources": ["wikidata_sites", "unesco_whc"] if PUBLISH_UNESCO_YEAR else ["wikidata_sites"],
         "text": f"I {counts['unesco']} siti del patrimonio mondiale UNESCO che hanno il sito stesso o almeno una sua "
                 "componente nelle due regioni, secondo Wikidata (identificativo UNESCO, proprietà P757). Una sola "
                 "meraviglia per sito: le componenti di un sito seriale (le Dolomiti, le ville palladiane) e i "
                 "doppioni con lo stesso identificativo non si contano due volte. La meraviglia sta sulla componente "
                 "nelle due regioni con più pagine nei progetti Wikimedia (sitelinks di Wikidata); se il sito non ha "
                 "componenti, sul suo "
                 "punto. I siti naturali (soli criteri UNESCO dal vii al x) sono meraviglie naturali, gli altri beni "
                 "culturali. In ordine di numero UNESCO. " + (UNESCO_YEAR_ON if PUBLISH_UNESCO_YEAR else UNESCO_YEAR_OFF)
                 + " " + PLACE_TEXT + " " + NAME_TEXT},
        {"id": "park", "kind": "natural", "kinds": ["natural"], "year": EUAP_YEAR, "sources": ["euap"],
         "text": f"I {counts['park']} parchi più estesi tra i {n_eligible_parks} parchi nazionali e parchi naturali "
                 "regionali o provinciali con terra nelle due regioni, secondo l'Elenco ufficiale delle aree protette "
                 f"(EUAP, VI aggiornamento, {EUAP_YEAR}), in ordine di superficie da decreto. Un parco ha terra nelle "
                 "due regioni se almeno un decimo degli esagoni il cui centro cade nel suo perimetro è terra del "
                 "Veneto o del Trentino-Alto Adige. La terra protetta disegnata sulla mappa sono quegli esagoni. Un "
                 "parco a cavallo del confine regionale (lo Stelvio, che continua in Lombardia) conserva la sua "
                 "superficie intera da decreto, ma la mappa ne mostra solo gli esagoni nelle due regioni. La "
                 "meraviglia sta sull'esagono del parco più vicino al centro dei suoi esagoni."},
        {"id": "university", "kind": "university", "kinds": ["university"], "year": None, "sources": ["mur_ustat"],
         "text": f"Le {counts['university']} università con sede in Veneto e in Trentino-Alto Adige elencate dal "
                 f"portale USTAT del Ministero dell'Università, in ordine di iscritti (anno accademico {uni_year}). Il "
                 "dato è per ateneo: comprende gli iscritti delle sedi distaccate. La meraviglia sta nel centro del "
                 "comune della sede, cioè il comune nominato nella denominazione ufficiale dell'ateneo (coordinate "
                 "del comune in Wikidata)."},
        {"id": "landmark", "kind": "landmark", "kinds": ["landmark"], "year": None, "sources": ["wikidata_sites"],
         "text": f"I {counts['landmark']} beni culturali con più pagine nei progetti Wikimedia (sitelinks di Wikidata: "
                 f"le versioni linguistiche di Wikipedia e dei progetti affini), con almeno {floor} pagine, fino ad "
                 f"arrivare a {TOTAL} meraviglie in tutto. Sono "
                 f"ammessi questi tipi, con i loro sottotipi: {_list(admitted_names.values())}. Restano fuori "
                 f"insediamenti, divisioni amministrative, montagne e altri oggetti geografici naturali, aree "
                 f"protette, eventi e opere d'arte (salvo che la stessa classe sia anche uno dei tipi ammessi: un "
                 f"convento è un edificio anche se Wikidata lo fa discendere dagli insediamenti) e sempre "
                 f"imprese, impianti sportivi e università. Un bene culturale entra solo in un esagono che ha meno di "
                 f"{PER_HEX} meraviglie, contando quelle di tutte le regole: i siti UNESCO, i parchi e le università "
                 "hanno la precedenza e restano anche dove sono già di più; chi non trova posto si salta e si passa "
                 "al successivo in classifica. Niente che sia già un sito UNESCO o la "
                 "componente su cui sta la sua meraviglia. A parità di pagine, l'elemento Wikidata più vecchio (numero più "
                 "basso). "
                 + PLACE_TEXT + " " + NAME_TEXT},
    ]


def build() -> None:
    world = load_interim("_world")
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    loc = Locator(world, load_interim("istat_boundaries"), cities)
    wd_p, euap_p, mur_p = (load_interim_payload(n) for n in ("wikidata_sites", "euap", "mur_ustat"))
    wd, mur = wd_p["data"], mur_p["data"]
    whc_p = load_interim_payload("unesco_whc")
    official = {s["id"]: s for s in whc_p["data"]["sites"]}
    points = load_interim("wikidata_comuni")["comuni"]

    u, taken = unesco_sites(loc, wd["unesco"], official)
    p, more_parks, left_parks = parks(loc, euap_p["data"]["areas"])
    un, unplaced = universities(loc, mur["universities"], points)
    quota = max(0, TOTAL - len(u) - len(p) - len(un))
    soft, hard = set(wd["excluded_soft"]), set(wd["excluded_hard"])
    lm, stats = landmarks(loc, wd["landmarks"], wd["admitted"], soft, hard, taken, quota, u + p + un)
    if len(lm) < quota:
        print(f"    ! only {len(lm)} cultural properties of {quota}: the sitelinks floor stops the list")
    w = u + p + un + lm
    counts = Counter(x["rule"] for x in w)
    n_parks = len(p) + len(more_parks)
    doc = {
        "version": 1,
        "vintage": {"unesco": wd_p.get("vintage"), **({"unesco_list": whc_p.get("vintage")} if PUBLISH_UNESCO_YEAR else {}),
                    "parks": euap_p.get("vintage"), "universities": mur_p.get("vintage"),
                    "landmarks": wd_p.get("vintage")},
        "sources": SOURCES[:1] + ["unesco_whc"] + SOURCES[1:] if PUBLISH_UNESCO_YEAR else SOURCES,
        "rules": rules(counts, wd["sitelinks_floor"], wd["admitted"], wd["excluded_soft"], wd["excluded_hard"],
                       ", ".join(mur["years"]) or None, n_parks),
        "national": {"unesco_sites": len(u), "parks_eligible": n_parks,
                     "universities": len(mur["universities"]),
                     "enrolled": sum(x["enrolled"] or 0 for x in mur["universities"]) if all(
                         x["enrolled"] is not None for x in mur["universities"]) else None,
                     "enrolled_year": ", ".join(mur["years"]) or None},
        "wonders": w,
    }
    write_web("wonders.json", doc)
    # Our own verification against the official list: an interim, never web/data (see PUBLISH_UNESCO_YEAR).
    wd_year = {}
    for key, g in site_groups(wd["unesco"]).items():
        ys = sorted(int(x[:4]) for x in (g["site"] or {}).get("start") or [] if x[:4].isdigit())
        wd_year[key] = ys[0] if ys else None
    save_interim("_wonders_check", {
        "publish_unesco_year": PUBLISH_UNESCO_YEAR,
        "years": {x["metrics"]["unesco_id"]: {"wikidata": wd_year.get(x["metrics"]["unesco_id"]),
                                              "official": (official.get(x["metrics"]["unesco_id"]) or {}).get("year")}
                  for x in u},
        "crosscheck": official_crosscheck(loc, official, [x["metrics"]["unesco_id"] for x in u]),
    })
    print(f"    {len(w)} wonders: {dict(counts)}; landmark quota {quota}, last at {stats['last_sitelinks']} sitelinks")
    print(f"    UNESCO: " + "; ".join(f"{x['metrics']['unesco_id']} {x['name']} ({x['metrics']['components_inside']} "
                                     f"of {x['metrics']['components']} components inside)" for x in u))
    print(f"    parks beyond the first {N_PARKS}: " + ", ".join(f"{a['name']} {a['decreed_ha']:.0f} ha"
                                                              for a in more_parks)
          + "; left out: " + ", ".join(f"{a['name']} ({a['why']})" for a in left_parks))
    if unplaced:
        print(f"    universities not placed: {unplaced}")
    print(f"    landmarks: {stats['admitted']} admitted in the regions; taken by UNESCO: {stats['taken']}; over the "
          f"per-hex cap: {stats['capped'][:12]}")
    print(f"    excluded by type (top): {sorted(stats['excluded'], reverse=True)[:15]}")


# --- check --------------------------------------------------------------------------------


def _load(web_dir: Path, name: str):
    p = Path(web_dir) / name
    return json.loads(p.read_text()) if p.exists() else None


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _verification(web_dir: Path) -> dict | None:
    """The builder's own cross-check with the official UNESCO list (`_wonders_check`), which may not be published and
    so lives in data/interim, not web/data. Found next to the shipped web/data only (web/data -> data/interim): a test
    pointing check() at a synthetic web_dir gets None."""
    if Path(web_dir).resolve() != WEB_DATA.resolve():
        return None
    p = INTERIM / "_wonders_check.json"
    return json.loads(p.read_text())["data"] if p.exists() else None


def check(web_dir) -> list[tuple[str, str]]:
    """Shape of wonders.json against docs/DATA_CONTRACTS.md and the Phase 3 criterion "every wonder cites its rule and
    its source": rules with text and sources, every wonder on a rule and a source of sources.json, ranks, cells on
    land of the regions, a cultural property only on a hex that held fewer than PER_HEX wonders before it; counts per
    rule, the UNESCO sites found, their years against Wikidata's and the cross-check with the official list."""
    path = Path(web_dir) / "wonders.json"
    if not path.exists():
        return [("NOTE", "wonders.json not built (optional)")]
    d = json.loads(path.read_text())
    world = _load(web_dir, "world.json") or {}
    cities = _load(web_dir, "cities.json") or []
    catalog = _load(web_dir, "sources.json")
    g = world.get("grid") or {}
    n_cells = (g.get("cols") or 0) * (g.get("rows") or 0)
    owner = world.get("owner") or []
    counties = {c["geoid"] for c in world.get("counties") or []}
    abbrs = {s.get("abbr") for s in world.get("states") or []}
    city_ids = {c["id"] for c in cities}
    known = {s["id"] for s in catalog} if isinstance(catalog, list) else None

    def cell_ok(c):
        return isinstance(c, int) and not isinstance(c, bool) and (not n_cells or 0 <= c < n_cells) and \
            (not owner or (c < len(owner) and owner[c] >= 0))

    bad = []
    if d.get("version") != 1:
        bad.append("version must be 1")
    top = d.get("sources")
    if not isinstance(top, list) or not top:
        bad.append("sources must be a non-empty list")
        top = []
    if known is not None:
        bad += [f"source {s!r} not in sources.json" for s in top if s not in known]
    rules = {r.get("id"): r for r in d.get("rules") or []}
    for rid, r in rules.items():
        if not (isinstance(r.get("text"), str) and r["text"].strip() and r.get("kind") in KINDS
                and set(r.get("kinds") or [r.get("kind")]) <= KINDS):
            bad.append(f"rule {rid!r}: needs a kind in {sorted(KINDS)}, optional kinds and a text")
        if r.get("curated"):
            bad.append(f"rule {rid!r}: curated rules are not allowed here (SPEC section 6)")
        if not r.get("sources") or not set(r["sources"]) <= set(top):
            bad.append(f"rule {rid!r}: sources must be a non-empty subset of the file's sources")
    if not rules:
        bad.append("no rules")
    ids, ranks = set(), Counter()
    per_hex, crowded = Counter(), []  # wonders per hex so far, in file order (rules 1-3 first, then by rank)
    for x in d.get("wonders") or []:
        tag = f"wonder {x.get('id')!r}"
        if not isinstance(x.get("id"), str) or x["id"] in ids:
            bad.append(f"{tag}: missing or duplicate id")
        ids.add(x.get("id"))
        r = rules.get(x.get("rule"))
        if r is None or x.get("kind") not in (r.get("kinds") or [r.get("kind")]):
            bad.append(f"{tag}: unknown rule or kind not allowed by its rule")
        elif x.get("source") not in (r.get("sources") or []):
            bad.append(f"{tag}: source {x.get('source')!r} is not one of its rule's sources")
        if not isinstance(x.get("rank"), int) or isinstance(x.get("rank"), bool) or x["rank"] < 1:
            bad.append(f"{tag}: rank must be an int >= 1")
        ranks[(x.get("rule"), x.get("rank"))] += 1
        if not isinstance(x.get("name"), str) or not x["name"] or not isinstance(x.get("short"), str):
            bad.append(f"{tag}: name/short missing")
        if not isinstance(x.get("metrics"), dict):
            bad.append(f"{tag}: metrics must be an object")
        if not cell_ok(x.get("cell")) or not _is_num(x.get("x")) or not _is_num(x.get("y")):
            bad.append(f"{tag}: bad cell/x/y (the cell must be land of the regions)")
        if x.get("cells") is not None and (not x["cells"] or not all(cell_ok(c) for c in x["cells"])):
            bad.append(f"{tag}: cells must be null or a non-empty list of land cells of the regions")
        if x.get("county") is not None and counties and x["county"] not in counties:
            bad.append(f"{tag}: county not in world.json")
        if x.get("cbsa") is not None and city_ids and x["cbsa"] not in city_ids:
            bad.append(f"{tag}: cbsa not in cities.json")
        if x.get("state") is not None and abbrs and x["state"] not in abbrs:
            bad.append(f"{tag}: state not a province of world.json")
        if x.get("curated") is not False:
            bad.append(f"{tag}: curated must be false")
        m = x.get("metrics") or {}
        for k in ("enrolled", "area_km2", "sitelinks"):
            if m.get(k) is not None and not (_is_num(m[k]) and m[k] > 0):
                bad.append(f"{tag}: metrics.{k} must be > 0 or null")
        if x.get("rule") == "unesco" and not (isinstance(m.get("components_inside"), int)
                                              and 0 <= m["components_inside"] <= (m.get("components") or 0)):
            bad.append(f"{tag}: metrics.components_inside must be an int between 0 and metrics.components")
        if x.get("rule") == "landmark" and per_hex[x.get("cell")] >= PER_HEX:
            crowded.append((x.get("id"), x.get("cell"), per_hex[x.get("cell")]))
        per_hex[x.get("cell")] += 1
    dup = [k for k, v in ranks.items() if v > 1]
    if dup:
        bad.append(f"duplicate ranks within a rule: {dup[:3]}")
    order = [x.get("rule") for x in d.get("wonders") or []]
    known_order = [r for r in RULE_ORDER if r in order]
    if [r for r in order if r in RULE_ORDER] != sorted((r for r in order if r in RULE_ORDER), key=RULE_ORDER.index):
        bad.append(f"wonders must be in rule order {known_order}")
    out = [("FAIL", f"wonders.json: {m}") for m in bad[:12]]
    if len(bad) > 12:
        out.append(("FAIL", f"wonders.json: … and {len(bad) - 12} more problems"))
    out.append(("FAIL" if crowded else "PASS",
                f"wonders.json: every cultural property is on a hex that held fewer than {PER_HEX} wonders of any "
                f"rule before it" + (f" (not: {crowded[:6]})" if crowded else "")))
    full = {c: n for c, n in per_hex.items() if n > PER_HEX}
    if full:
        out.append(("NOTE", f"wonders.json: hexes over {PER_HEX} wonders, by the precedence of UNESCO sites, parks and "
                            f"universities: {full}"))
    size = path.stat().st_size
    out.append(("WARN" if size > 300_000 else "PASS", f"wonders.json {size / 1e3:.0f} kB (eager budget ~300 kB)"))
    wonders = d.get("wonders") or []
    n = len(wonders)
    by_rule = Counter(x.get("rule") for x in wonders)
    if not bad:
        out.append(("PASS", f"wonders.json: {n} wonders, each with a rule and a source "
                            f"({', '.join(f'{v} {k}' for k, v in by_rule.items())})"))
    if not 30 <= n <= 50:
        out.append(("WARN", f"wonders.json: {n} wonders (SPEC section 6: about 40)"))
    sites = [x for x in wonders if x.get("rule") == "unesco"]
    if sites:
        out.append(("NOTE", "UNESCO sites found (compare with the official list): " + "; ".join(
            f"{(x.get('metrics') or {}).get('unesco_id')} {x.get('name')}" for x in sites)))
    # Published years: with the switch off, only Wikidata's (year_source "wikidata"), never a value from the list.
    on = "unesco_whc" in ((rules.get("unesco") or {}).get("sources") or [])
    wrong = []
    if sites:
        wrong = [x.get("id") for x in sites for m in [x.get("metrics") or {}]
                 if m.get("year") is not None and m.get("year_source") != ("unesco_whc" if on else "wikidata")]
        if "year_wikidata" in str([x.get("metrics") for x in sites]) or (not on and "unesco_check" in d):
            wrong.append("year_wikidata / unesco_check must not be published")
    verification = _verification(web_dir)
    if sites and verification is not None:
        years = verification.get("years") or {}
        for x in sites:
            m, v = x.get("metrics") or {}, years.get((x.get("metrics") or {}).get("unesco_id"), {})
            if not on and m.get("year") is not None and not (m["year"] == v.get("wikidata") == v.get("official")):
                wrong.append(f"{x.get('id')}: year {m['year']} is not Wikidata's year agreeing with the official list")
    if sites:
        out.append(("FAIL" if wrong else "PASS",
                    "wonders.json: UNESCO years " + ("from the official list (published with authorization)" if on else
                                                    "are Wikidata's, shown only where they agree with the official "
                                                    "list; nothing from the list is published")
                    + (f" (not: {wrong[:4]})" if wrong else "")))
    if verification is None:
        out.append(("NOTE", "UNESCO cross-check not available (data/interim/_wonders_check.json missing)"))
    else:
        diff = [(i, v.get("wikidata"), v.get("official")) for i, v in sorted((verification.get("years") or {}).items(),
                                                                             key=lambda kv: int(kv[0]))
                if v.get("wikidata") != v.get("official")]
        out.append(("NOTE", "UNESCO year of inscription, Wikidata against the official list (own verification, not "
                    "published): " + ("; ".join(f"{i}: Wikidata {a}, UNESCO {b}" for i, a, b in diff) if diff
                                      else "no difference")))
    cc = (verification or {}).get("crosscheck")
    if isinstance(cc, dict):
        out.append(("NOTE", f"UNESCO cross-check: {len(cc.get('official_in_regions') or [])} sites of the official list "
                    f"have a point in the two regions, {len(cc.get('found') or [])} were found through Wikidata; only in "
                    f"the official list: {cc.get('only_official') or 'none'}; only through Wikidata: "
                    f"{cc.get('only_wikidata') or 'none'}"))
    return out
