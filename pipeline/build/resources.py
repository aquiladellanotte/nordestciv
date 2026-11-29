"""Tile resources: the power plants of at least 10 MW, placed on the hex map.

Like strategic resources on a Civ tile, but only meaningful sites. Here (SPEC section 6) the resources are power plants
only, from OpenStreetMap (`power=plant`), with one threshold for every source: a capacity of at least MIN_MW written in
`plant:output:electricity`. Only about one plant in five carries a number there (survey, docs/FONTI.md F16), so the
plants without one are absent from the map: every type's description says "impianti con potenza indicata in
OpenStreetMap", and `coverage` counts them. The original's per-type thresholds (gas plants of 1,500 MW…) and its
per-hex sums of wind and solar plants are not used.

A plant's type is its first source in `plant:source` that maps to a type (OpenStreetMap lists the main one first;
the tooltip lists the others), hydro with `plant:method=water-pumped-storage` being pumped storage; a plant without
`plant:source` takes the type its `plant:method` implies, if any. Plants inside the two regions only: the hex of the
point must lie inside the regions' outlines; the item sits on that hex, or on the nearest land hex of the regions next
to it (a plant on a lake shore). Each item is tagged with its province and (if any) the cities.json city whose
municipalities include the municipality at the cell's centre, and `summary` totals the mapped sites per type, for the
two regions and per province.

The JRC Open Power Plants Database (2019) is a cross-check only: `crosscheck` holds, per type, how many plants of at
least MIN_MW each database has inside the regions and how many pair up (same type, within MATCH_KM). JRC figures are
never shown on the map.

`types` is listed in rank order (most significant first); the frontend uses that order when only one icon fits a cell.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from ..core.store import load_interim, load_interim_payload, write_web
from .infrastructure import Locator

REQUIRES = ["_world", "world.json", "cities.json", "osm_infrastructure", "jrc_ppdb"]
PRODUCES = ["resources.json"]

MIN_MW = 10.0  # SPEC section 6: plants of 10 MW and more
MATCH_KM = 3.0  # cross-check: an OSM and a JRC plant of the same type within this distance are the same plant
RINGS = 1  # a plant whose hex is water of the regions (a lake shore) moves to the nearest land hex next to it
SOURCE = "osm_infrastructure"
OSM_LICENSE = ("Le centrali derivano da OpenStreetMap: © OpenStreetMap contributors, dati disponibili sotto la Open "
               "Database License (ODbL 1.0), https://www.openstreetmap.org/copyright. Questo file è un database "
               "derivato e resta sotto ODbL.")
FROM_OSM = (f"Impianti con potenza indicata in OpenStreetMap (plant:output:electricity) di almeno {MIN_MW:.0f} MW. "
            "Le centrali per cui OpenStreetMap non indica la potenza, che sono la grande maggioranza, non compaiono: il "
            "conto non è quindi la potenza installata. Il valore è la potenza dichiarata dai mappatori.")


def _t(id, name, emoji, color, what, icon=None):
    return {"id": id, "name": name, "category": "energy", "emoji": emoji, "icon": icon or f"r-{id}", "color": color,
            "unit": "MW", "description": f"{what} {FROM_OSM}", "source": SOURCE}


TYPES = [
    _t("nuclear", "Centrale nucleare", "☢️", "#e8d44d", "Centrali nucleari."),
    _t("hydro", "Centrale idroelettrica", "💧", "#3fa7d6",
       "Centrali idroelettriche, ad acqua fluente o a bacino (plant:source=hydro)."),
    _t("coal_plant", "Centrale a carbone", "🏭", "#5a5a5a",
       "Centrali termoelettriche il cui primo combustibile in OpenStreetMap è il carbone; gli altri sono nella "
       "scheda."),
    _t("gas_plant", "Centrale a gas", "⚡", "#f08a24",
       "Centrali termoelettriche il cui primo combustibile in OpenStreetMap è il gas; gli altri sono nella scheda."),
    _t("oil_plant", "Centrale a gasolio o olio", "🛢️", "#3a2f2a",
       "Centrali termoelettriche il cui primo combustibile in OpenStreetMap è un derivato del petrolio.", "r-oil"),
    _t("waste", "Termovalorizzatore", "♻️", "#8a7a5a",
       "Impianti che producono elettricità bruciando rifiuti (plant:source=waste)."),
    _t("biomass", "Centrale a biomasse", "🌿", "#6b8e23",
       "Impianti a biomasse, biogas o biometano (plant:source biomass, biogas, wood, biofuel, biomethane)."),
    _t("geothermal", "Centrale geotermica", "♨️", "#d9534f", "Centrali geotermiche."),
    _t("pumped_storage", "Impianto di pompaggio", "🔄", "#2f7fb8",
       "Centrali idroelettriche di pompaggio (plant:method=water-pumped-storage): batterie della rete fatte di due "
       "bacini."),
    _t("wind", "Parco eolico", "🌬️", "#9fd8cb", "Parchi eolici (plant:source=wind)."),
    _t("solar", "Impianto fotovoltaico", "☀️", "#ffc93c",
       "Impianti fotovoltaici a terra o su grandi coperture (plant:source=solar); i piccoli impianti sui tetti non "
       "sono centrali."),
    _t("battery", "Accumulo a batterie", "🔋", "#7bc96f", "Impianti di accumulo a batterie (plant:source=battery)."),
]
RANK = {t["id"]: i for i, t in enumerate(TYPES)}
TYPE_NAME = {t["id"]: t["name"] for t in TYPES}

SOURCE_TYPE = {
    "nuclear": "nuclear", "hydro": "hydro", "coal": "coal_plant", "gas": "gas_plant", "oil": "oil_plant",
    "diesel": "oil_plant", "waste": "waste", "biomass": "biomass", "biogas": "biomass", "wood": "biomass",
    "biofuel": "biomass", "biomethane": "biomass", "geothermal": "geothermal", "wind": "wind", "solar": "solar",
    "battery": "battery",
}
METHOD_TYPE = {  # only when plant:source is missing
    "photovoltaic": "solar", "run-of-the-river": "hydro", "water-storage": "hydro",
    "water-pumped-storage": "pumped_storage", "wind_turbine": "wind", "anaerobic_digestion": "biomass",
    "battery-storage": "battery",
}
METHOD_IT = {"run-of-the-river": "ad acqua fluente", "water-storage": "a bacino", "water-pumped-storage": "di pompaggio",
             "photovoltaic": "fotovoltaico", "combustion": "a combustione", "anaerobic_digestion": "digestione anaerobica",
             "gasification": "gassificazione", "thermal": "termico", "wind_turbine": "aerogeneratori"}
SOURCE_IT = {"hydro": "acqua", "coal": "carbone", "gas": "gas", "oil": "olio combustibile", "diesel": "gasolio",
             "waste": "rifiuti", "biomass": "biomasse", "biogas": "biogas", "wood": "legno", "biofuel": "biocarburanti",
             "biomethane": "biometano", "geothermal": "geotermia", "wind": "vento", "solar": "sole",
             "battery": "batterie", "hydrogen": "idrogeno", "livestock_waste": "reflui zootecnici", "nuclear": "uranio"}

_POWER = re.compile(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*(GW|MW|kW|W)p?\s*$", re.IGNORECASE)
_UNIT_MW = {"gw": 1000.0, "mw": 1.0, "kw": 0.001, "w": 1e-6}


def parse_mw(text: str | None) -> float | None:
    """MW from an OpenStreetMap power value: '12 MW', '12.5MW', '800 kW', '1 GW', '5 MWp' (peak, for solar).

    A comma is read as the decimal separator ('10,935 MW' = 10.935 MW: Italian mappers' habit; the OSM convention is
    a dot). Several values separated by ';' are summed, if every one parses. 'yes', a bare number without a unit, a
    misspelt unit ('7.3 WM') and anything else give None: the capacity is not stated."""
    if not text:
        return None
    total = 0.0
    for part in str(text).split(";"):
        m = _POWER.match(part)
        if not m:
            return None
        total += float(m.group(1).replace(",", ".")) * _UNIT_MW[m.group(2).lower()]
    return total


def plant_type(tags: dict) -> str | None:
    """The resources type of an OpenStreetMap plant (see the module docstring), or None."""
    method = tags.get("plant:method")
    for s in (tags.get("plant:source") or "").split(";"):
        t = SOURCE_TYPE.get(s.strip())
        if t:
            return "pumped_storage" if t == "hydro" and method == "water-pumped-storage" else t
    if not tags.get("plant:source"):
        return METHOD_TYPE.get(method)
    return None


def detail_of(tags: dict, osm_id: str) -> str:
    parts = []
    sources = [SOURCE_IT.get(s.strip(), s.strip()) for s in (tags.get("plant:source") or "").split(";") if s.strip()]
    if sources:
        parts.append("fonte " + ", ".join(sources))
    if tags.get("plant:method"):
        parts.append(METHOD_IT.get(tags["plant:method"], tags["plant:method"]))
    if tags.get("operator"):
        parts.append(f"gestore {tags['operator']}")
    if tags.get("start_date"):
        parts.append(f"in servizio dal {tags['start_date']}")
    if tags.get("plant:storage"):
        parts.append(f"accumulo {tags['plant:storage']}")
    parts.append(f"OpenStreetMap {osm_id}")
    return "; ".join(parts)


def power_plants(loc: Locator, plants: list[dict]) -> tuple[list[dict], dict]:
    """(items, coverage) for the OSM plants inside the regions."""
    items, cov = [], Counter()
    for p in plants:
        if not loc.inside(p["lon"], p["lat"]):
            continue
        tags = p["tags"]
        cov["plants"] += 1
        t, mw = plant_type(tags), parse_mw(tags.get("plant:output:electricity"))
        if mw is None:
            cov["no_capacity"] += 1
            continue
        if t is None:
            cov["no_type"] += 1
            continue
        if mw < MIN_MW:
            cov["below_threshold"] += 1
            continue
        at = loc.place(p["lon"], p["lat"], rings=RINGS)
        if at is None:
            cov["no_land_hex"] += 1
            continue
        name = tags.get("name:it") or tags.get("name") or f"{TYPE_NAME[t]} senza nome"
        items.append({"type": t, "name": " ".join(name.split()), "x": at["x"], "y": at["y"], "cell": at["cell"],
                      "value": round(mw, 1), "detail": detail_of(tags, p["osm"]), "state": at["state"],
                      "cbsa": at["cbsa"], "osm": p["osm"], "lon": p["lon"], "lat": p["lat"]})
    coverage = {
        "plants": cov["plants"],  # power=plant elements whose hex is inside the regions
        "with_capacity": cov["plants"] - cov["no_capacity"],
        "without_capacity": cov["no_capacity"],
        "below_threshold": cov["below_threshold"],
        "without_type": cov["no_type"],
        "without_land_hex": cov["no_land_hex"],
        "mapped": len(items),
        "note": f"Centrali di OpenStreetMap (power=plant) dentro le due regioni: quante hanno una potenza numerica, "
                f"quante sono sotto i {MIN_MW:.0f} MW e quante finiscono sulla mappa.",
    }
    return items, coverage


def _km(a, b) -> float:
    """Distance between two (lon, lat) points in km (equirectangular: exact enough at 3 km)."""
    lat = math.radians((a[1] + b[1]) / 2)
    return 6371.0 * math.hypot(math.radians(b[0] - a[0]) * math.cos(lat), math.radians(b[1] - a[1]))


def match_plants(osm: list[dict], jrc: list[dict], max_km: float = MATCH_KM) -> list[tuple[int, int, float]]:
    """One-to-one pairs (osm index, jrc index, km) of plants of the same type within `max_km`, nearest pairs first."""
    cands = sorted((_km((o["lon"], o["lat"]), (j["lon"], j["lat"])), i, k)
                   for i, o in enumerate(osm) for k, j in enumerate(jrc) if o["type"] == j["type"])
    used_o, used_j, out = set(), set(), []
    for d, i, k in cands:
        if d > max_km:
            break
        if i in used_o or k in used_j:
            continue
        used_o.add(i)
        used_j.add(k)
        out.append((i, k, d))
    return out


def crosscheck(loc: Locator, items: list[dict], jrc_plants: list[dict]) -> tuple[dict, list, list]:
    """(crosscheck block, OSM items without a JRC twin, JRC plants without an OSM twin)."""
    jrc = [p for p in jrc_plants if p["mw"] >= MIN_MW and loc.inside(p["lon"], p["lat"])]
    pairs = match_plants(items, jrc)
    by_type = {}
    for t in [t["id"] for t in TYPES] + ["other"]:
        n_osm = sum(1 for it in items if it["type"] == t)
        n_jrc = sum(1 for p in jrc if p["type"] == t)
        if n_osm or n_jrc:
            by_type[t] = {"osm": n_osm, "jrc": n_jrc, "matched": sum(1 for i, _, _ in pairs if items[i]["type"] == t)}
    paired_o, paired_j = {i for i, _, _ in pairs}, {k for _, k, _ in pairs}
    block = {
        "source": "jrc_ppdb",
        "max_km": MATCH_KM,
        "min_mw": MIN_MW,
        "by_type": by_type,
        "note": "Riscontro con la banca dati JRC-PPDB-OPEN (dati 2019), non mostrato sulla mappa: per tipo, quante "
                f"centrali da {MIN_MW:.0f} MW in su ha ciascuna banca dati dentro le due regioni e quante coincidono "
                f"(stesso tipo, entro {MATCH_KM:.0f} km).",
    }
    return block, [items[i] for i in range(len(items)) if i not in paired_o], \
        [jrc[k] for k in range(len(jrc)) if k not in paired_j]


def _settle(items: list[dict], grid) -> int:
    """Move any point whose rounded position is not in its cell (a plant moved off a lake hex) to that cell's
    centre, so x/y and cell always agree. Returns how many moved."""
    moved = 0
    for it in items:
        if grid.cell_at(it["x"], it["y"]) != it["cell"]:
            it["x"], it["y"] = (round(v, 1) for v in grid.center(*grid.col_row(it["cell"])))
            moved += 1
    return moved


SUMMARY_NOTE = (f"Totali delle sole centrali sulla mappa: impianti da {MIN_MW:.0f} MW in su con potenza indicata in "
                "OpenStreetMap. Non sono la potenza installata delle province né delle due regioni.")


def summarize(items: list[dict], types: list[dict]) -> dict:
    """{type: {count, value, unit}} for the two regions ("national") and per province, over the mapped items."""
    def blank(t):
        return {"count": 0, "value": 0, "unit": t["unit"]}

    by_id = {t["id"]: t for t in types}
    national = {t["id"]: blank(t) for t in types}
    states: dict[str, dict] = {}
    for it in items:
        t = by_id[it["type"]]
        rows = [national[t["id"]]]
        if it["state"]:
            rows.append(states.setdefault(it["state"], {}).setdefault(t["id"], blank(t)))
        for row in rows:
            row["count"] += 1
            if it["value"] is not None:
                row["value"] += it["value"]
    for row in [*national.values(), *(r for st in states.values() for r in st.values())]:
        row["value"] = round(row["value"])
    return {"note": SUMMARY_NOTE, "national": national, "states": dict(sorted(states.items()))}


def build() -> None:
    world = load_interim("_world")
    loc = Locator(world)
    osm_payload = load_interim_payload("osm_infrastructure")
    items, coverage = power_plants(loc, osm_payload["data"]["plants"])
    items.sort(key=lambda it: (RANK[it["type"]], -(it["value"] or 0), it["osm"]))
    moved = _settle(items, loc.grid)
    jrc_payload = load_interim_payload("jrc_ppdb")
    check_block, osm_alone, jrc_alone = crosscheck(loc, items, jrc_payload["data"]["plants"])
    for it in items:
        del it["lon"], it["lat"]
    present = {it["type"] for it in items}
    types = [t for t in TYPES if t["id"] in present]
    write_web("resources.json", {
        "version": 1,  # (fork) the rest of this block, too
        "vintage": osm_payload["vintage"],
        "sources": [SOURCE, "jrc_ppdb"],
        "license": OSM_LICENSE,
        "types": types,
        "items": items,
        "summary": summarize(items, types),
        "coverage": coverage,
        "crosscheck": check_block,
    })
    counts = Counter(it["type"] for it in items)
    mw = defaultdict(float)
    for it in items:
        mw[it["type"]] += it["value"]
    print("    " + ", ".join(f"{t['id']} {counts[t['id']]} ({mw[t['id']]:,.0f} MW)" for t in types))
    print(f"    {len(items)} plants of at least {MIN_MW:g} MW; coverage {coverage}; {moved} moved to their cell's centre")
    print(f"    cross-check with JRC: {check_block['by_type']}")
    print("    OSM plants without a JRC twin: " + "; ".join(f"{it['name']} ({it['type']}, {it['value']} MW)" for it in osm_alone))
    print("    JRC plants without an OSM twin: " + "; ".join(f"{p['name']} ({p['type']}, {p['mw']} MW)" for p in jrc_alone))


# ------------------------------------------------------------------ check


def check(web_dir: Path) -> list[tuple[str, str]]:
    """resources.json: shape, sites on land of the regions, the threshold, ODbL, plants per type, coverage of
    OpenStreetMap's capacity tag and the JRC cross-check (NOTE lines). The core shape and the summary are also
    checked by pipeline/check.py."""
    import json

    path = Path(web_dir) / "resources.json"
    if not path.exists():
        return [("NOTE", "resources.json not built (optional; run: build resources)")]
    doc = json.loads(path.read_text())
    out: list[tuple[str, str]] = []
    for k in ("types", "items", "summary"):
        if k not in doc:
            return [("FAIL", f"resources.json lacks '{k}'")]
    if SOURCE in {t.get("source") for t in doc["types"]} and "ODbL" not in str(doc.get("license", "")):
        out.append(("FAIL", "resources.json is derived from OpenStreetMap but its `license` does not say ODbL"))
    types = {t.get("id"): t for t in doc["types"]}
    wpath = Path(web_dir) / "world.json"
    world = json.loads(wpath.read_text()) if wpath.exists() else None
    owner = (world or {}).get("owner") or []
    abbrs = {s.get("abbr") for s in (world or {}).get("states", [])}
    keys = {"type", "name", "x", "y", "cell", "value", "detail", "state", "cbsa"}
    bad = []
    for it in doc["items"]:
        if not isinstance(it, dict) or not keys <= it.keys():
            bad.append(f"{it!r:.60}: keys")
            continue
        if it["type"] not in types:
            bad.append(f"{it['name']}: unknown type {it['type']}")
        if not isinstance(it["value"], (int, float)) or it["value"] < MIN_MW:
            bad.append(f"{it['name']}: value {it['value']!r} below {MIN_MW:g} MW or missing")
        c = it["cell"]
        if owner and not (isinstance(c, int) and 0 <= c < len(owner) and owner[c] >= 0):
            bad.append(f"{it['name']}: cell {c!r} is not land of the regions")
        if abbrs and it["state"] not in abbrs:
            bad.append(f"{it['name']}: unknown province {it['state']!r}")
    if bad:
        out.append(("FAIL", f"resources.json: {len(bad)} bad items, e.g. {bad[:3]}"))
    else:
        out.append(("PASS", f"resources.json: {len(doc['items'])} power plants of at least {MIN_MW:g} MW, all on land "
                            "of the regions"))
    counts, mw = Counter(), defaultdict(float)
    for it in doc["items"]:
        if isinstance(it, dict):
            counts[it.get("type")] += 1
            mw[it.get("type")] += it.get("value") or 0
    out.append(("NOTE", "resources.json plants per type: " + ", ".join(
        f"{t} {counts[t]} ({mw[t]:,.0f} MW)".replace(",", ".") for t in types)))
    cov = doc.get("coverage")
    if isinstance(cov, dict):
        out.append(("NOTE", f"resources.json coverage: {cov.get('plants')} OpenStreetMap plants inside the regions, "
                            f"{cov.get('without_capacity')} without a numeric capacity (absent from the map), "
                            f"{cov.get('below_threshold')} below {MIN_MW:g} MW, {cov.get('without_type')} without a "
                            f"known source, {cov.get('mapped')} mapped"))
    cc = doc.get("crosscheck")
    if isinstance(cc, dict) and isinstance(cc.get("by_type"), dict):
        rows = cc["by_type"]
        out.append(("NOTE", f"resources.json cross-check with JRC-PPDB-OPEN 2019 (plants >= {cc.get('min_mw')} MW in "
                            f"the regions; same type within {cc.get('max_km')} km): " + "; ".join(
            f"{t}: OSM {r.get('osm')}, JRC {r.get('jrc')}, matched {r.get('matched')}" for t, r in rows.items())))
        tot = {k: sum(r.get(k, 0) for r in rows.values()) for k in ("osm", "jrc", "matched")}
        out.append(("NOTE", f"resources.json cross-check totals: OSM {tot['osm']}, JRC {tot['jrc']}, matched "
                            f"{tot['matched']}"))
    return out
