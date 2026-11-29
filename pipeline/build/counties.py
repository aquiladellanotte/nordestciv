"""Counties = municipalities (comuni): one row per municipality on the map for the Explorer table (column-oriented).

The metrics are the municipal values behind the lenses (the same formulas, `lenses.comune_metrics`), plus the
official area and density (Situas), the yields of `_comuni` (the same rules as the cities, `yields.py`), land-cover
shares averaged over the municipality's hex samples (world.py `pct`) and the cities.json id of the local labour
system (SLL) the municipality belongs to. Columns of the original that no open municipal source fills here (home
value, poverty, median age, born abroad, degrees, broadband, commute, homeownership, uninsured) are kept, all null.

(fork) An `aggregates` block gives the same lens metrics for every city (SLL), province and the whole map, computed
by summing numerators and denominators over the member municipalities, never by averaging their ratios: the
Explorer's SLL and province tables read them instead of rolling up municipal ratios.
"""

from __future__ import annotations

import json
from collections import Counter

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web
from .cities import _fold, alt_names, candidate_cells, point_cell
from .lenses import COMUNE_LENSES, load_metrics, ratio
from .yields import economy

REQUIRES = ["_world", "_comuni", "situas", "wikidata_comuni", "cities.json", "lenses.json",
            "istat_population", "istat_sbs", "istat_asia", "mef_irpef", "istat_altimetry", "ispra_idrogeo",
            "istat_tourism"]
PRODUCES = ["counties.json"]

LAND = {  # output key → (world pct key, label, description)
    "forest": ("forest", "Bosco", "Quota della terra del comune coperta da alberi (ESA WorldCover, classe 10)"),
    "crop": ("crop", "Coltivi", "Quota della terra del comune a coltivi (ESA WorldCover, classe 40)"),
    "pasture": ("pasture", "Prati e pascoli", "Quota della terra del comune a prati e pascoli (ESA WorldCover, classe 30)"),
    "developed": ("developed", "Edificato", "Quota della terra del comune coperta da edifici, strade e altre superfici "
                  "artificiali (ESA WorldCover, classe 50)"),
}
LAND_NOTE = (", media delle quote degli esagoni sui punti di campionamento che cadono nel comune (ogni esagono conta "
             "una volta per punto). Vuoto per un comune che nessun punto colpisce.")
NOT_SOURCED = "Nessuna fonte comunale aperta usata in questa versione: sempre vuoto."
# Columns of the original without a source here: key → (label, format, unit).
UNSOURCED = {
    "home_value": ("Valore delle case", "usd", "€"), "poverty": ("Povertà", "pct", "quota dei residenti"),
    "median_age": ("Età mediana", "years", "anni"), "foreign_born": ("Nati all'estero", "pct", "quota dei residenti"),
    "bachelors": ("Laureati", "pct", "quota degli adulti"), "broadband": ("Banda larga", "pct", "quota delle famiglie"),
    "commute": ("Tempo per andare al lavoro", "minutes", "minuti"),
    "homeownership": ("Case in proprietà", "pct", "quota delle famiglie"),
    "uninsured": ("Senza assicurazione sanitaria", "pct", "quota dei residenti"),
}


def _field(key, label, fmt, unit, higher_is, source, description, **extra):
    return {"key": key, "label": label, "format": fmt, "unit": unit, "higher_is": higher_is,
            "source": source, "description": description, **extra}


def _lens_field(key: str, lens: dict) -> dict:
    """A counties.json column for a lens metric: the lens's name, unit and rule for one municipality."""
    desc = lens["description"].split(" Un esagono che tocca")[0].split(" I colori coprono")[0]
    note = lens["note"]
    if key == "density":  # the table's density is the official one, not the map's (see lenses.py)
        desc = ("Residenti al 1° gennaio 2025 diviso la superficie ufficiale del comune (Istat, confini al 1° gennaio "
                "2026).")
        note = ("La superficie ufficiale comprende le acque interne: a Venezia (laguna) e nei comuni del Garda la "
                "densità della tabella è molto più bassa di quella della terraferma, che la lente mostra.")
    return _field(key, lens["name"], "float" if key == "density" else lens["format"], lens["unit"],
                  lens["higher_is"], lens["source"], f"{desc} Anno: {lens['year']}. Avvertenza: {note}",
                  lens=key, sources=lens.get("sources", [lens["source"]]), year=lens["year"],
                  **({"signed": True} if lens.get("signed") else {}))


def fields(lenses: dict[str, dict]) -> list[dict]:
    """Column definitions, in column order. `lenses`: lenses.json lenses by id (for the lens columns' texts)."""
    out = [
        _field("geoid", "Codice Istat", "text", None, "neutral", "situas", "Codice Istat del comune a 6 cifre "
               "(confini al 1° gennaio 2026)."),
        _field("name", "Comune", "text", None, "neutral", "situas", "Denominazione ufficiale del comune; nei comuni "
               "bilingui le due forme, come le pubblica Istat (per esempio «Bolzano/Bozen»)."),
        _field("state", "Provincia", "text", None, "neutral", "situas", "Sigla della provincia."),
        _field("population", "Popolazione", "int", "residenti", "neutral", "istat_population",
               "Residenti al 1° gennaio 2025 (Istat, popolazione per età)."),
        _field("land_km2", "Superficie", "km2", "km²", "neutral", "situas", "Superficie ufficiale del comune (Istat "
               "Situas, confini al 1° gennaio 2026), acque interne comprese."),
        _lens_field("density", lenses["density"]),
        _lens_field("income", lenses["income"]),
    ]
    out += [_field(k, label, fmt, unit, "neutral", None, NOT_SOURCED) for k, (label, fmt, unit) in UNSOURCED.items()]
    for key, (_, label, desc) in LAND.items():
        out.append(_field(key, label, "pct", "quota della terra", "neutral", "worldcover", desc + LAND_NOTE))
    out.append(_field("cbsa", "Città (SLL)", "text", None, "neutral", "situas",
                      "Codice Istat del sistema locale del lavoro 2021 a cui appartiene il comune; vuoto per i "
                      "comuni di un sistema locale con il centro fuori dalle due regioni, che non è una città della "
                      "mappa."))
    out.append(_field("cell", "Esagono", "int", None, "neutral", "wikidata_comuni",
                      "Un esagono di terra del comune vicino al suo centro: tra l'esagono che contiene il punto di "
                      "Wikidata e i sei vicini, quello del comune con più residenti (la regola dei banner delle città); "
                      "permette di trovare anche un comune più piccolo di un esagono."))
    # (fork) yields and the other lens metrics, with the counts a table needs
    out += [
        _field("y_food", "Cibo", "int", "occupati residenti", "neutral", "istat_census_jobs",
               "Occupati residenti in agricoltura, silvicoltura e pesca (censimento permanente 2021), come la resa Cibo."),
        _field("y_production", "Produzione", "int", "addetti", "neutral", "istat_asia",
               "Addetti delle imprese di manifattura, costruzioni ed estrazione (ASIA 2024), come la resa Produzione."),
        _field("gdp", "Oro (valore aggiunto)", "usd", "€", "neutral", "istat_sbs",
               "Valore aggiunto delle imprese di industria e servizi nel 2023, come la resa Oro; vuoto dove Istat lo "
               "oscura. Non è il PIL."),
        _field("y_science", "Scienza", "int", "addetti", "neutral", "istat_asia",
               "Addetti delle imprese di attività professionali e di informazione (ASIA 2024), come la resa Scienza."),
        _field("y_culture", "Cultura", "int", "addetti", "neutral", "istat_asia",
               "Addetti delle imprese di attività artistiche e di intrattenimento (ASIA 2024), come la resa Cultura."),
        _field("employees", "Addetti delle imprese", "int", "addetti", "neutral", "istat_asia",
               "Addetti delle unità locali delle imprese, tutte le sezioni ASIA, media annua 2024: il denominatore "
               "della quota della manifattura."),
        _lens_field("growth", lenses["growth"]),
        _lens_field("old_age", lenses["old_age"]),
        _field("taxpayers", "Contribuenti", "int", "contribuenti", "neutral", "mef_irpef",
               "Numero dei contribuenti IRPEF, anno d'imposta 2024 (MEF - Dipartimento delle Finanze): il "
               "denominatore del reddito medio dichiarato."),
        _lens_field("productivity", lenses["productivity"]),
        _lens_field("manufacturing", lenses["manufacturing"]),
        _field("nights", "Presenze turistiche", "int", "notti", "neutral", "istat_tourism",
               "Presenze (notti) negli esercizi ricettivi nel 2025; vuoto per i comuni sotto la soglia di "
               "riservatezza statistica. " + lenses["tourism"]["note"]),
        _lens_field("tourism", lenses["tourism"]),
        _lens_field("altitude", lenses["altitude"]),
        _field("landslide_pop", "Residenti esposti a frane", "int", "residenti", "bad", "ispra_idrogeo",
               "Residenti in aree a pericolosità da frana elevata e molto elevata (ISPRA, mosaicatura 2024; residenti "
               "del censimento 2021)."),
        _lens_field("landslide", lenses["landslide"]),
        _field("flood_pop", "Residenti esposti ad alluvioni", "int", "residenti", "bad", "ispra_idrogeo",
               "Residenti in aree a pericolosità idraulica media (ISPRA, mosaicatura 2020; residenti del censimento "
               "2011)."),
        _lens_field("flood", lenses["flood"]),
    ]
    return out


def _round(v, fmt):
    if v is None:
        return None
    if fmt == "pct":
        return round(v, 4)
    if fmt == "int":
        return round(v)
    return round(v, 1) if abs(v) < 1000 else round(v)


# ---------------------------------------------------------------- aggregates (fork)

AGG_KEYS = ["population", "land_km2", "density", "growth", "old_age", "taxpayers", "income", "productivity",
            "manufacturing", "nights", "tourism", "tourism_lower_bound", "altitude", "landslide_pop", "landslide",
            "flood_pop", "flood"]


def _sum(ms: list[dict], key: str):
    """Sum of `key` over the members; None when any member's value is None."""
    vals = [m[key] for m in ms]
    return None if any(v is None for v in vals) else sum(vals)


def aggregate(ms: list[dict], published_sbs: dict | None = None) -> dict:
    """Lens metrics of a group of municipalities (comune_metrics records), from summed numerators and denominators.

    A member with a null numerator or denominator makes the group's value null (value added per person employed
    in a city with a suppressed member), with one exception: tourism follows districts.json, nights of the members
    with a row ÷ residents of all members, and `tourism_lower_bound` is true when a member has no row.
    `published_sbs` ({"value_added", "persons_employed"}) replaces the municipal sums for value added per person
    employed: the published provincial totals include the suppressed municipalities.
    """
    pop, pop0 = _sum(ms, "population"), _sum(ms, "population_2019")
    have = [m for m in ms if m["nights"] is not None]
    nights = sum(m["nights"] for m in have) if have else None
    va, pe = (published_sbs["value_added"], published_sbs["persons_employed"]) if published_sbs else \
        (_sum(ms, "value_added"), _sum(ms, "sbs_employed"))
    old = ratio(_sum(ms, "pop_65_plus"), _sum(ms, "pop_0_14"))
    alt_area = _sum(ms, "alt_area_km2")
    alt_w = None if alt_area is None else sum(m["altitude"] * m["alt_area_km2"] for m in ms)
    out = {
        "population": pop, "land_km2": _sum(ms, "area_km2"),
        "density": ratio(pop, _sum(ms, "area_km2")),
        "growth": ratio(pop - pop0, pop0) if pop is not None and pop0 else None,
        "old_age": None if old is None else 100 * old,
        "taxpayers": _sum(ms, "taxpayers"), "income": ratio(_sum(ms, "income_total"), _sum(ms, "taxpayers")),
        "productivity": ratio(va, pe),
        "manufacturing": ratio(_sum(ms, "asia_manufacturing"), _sum(ms, "asia_total")),
        "nights": nights, "tourism": ratio(nights, pop), "tourism_lower_bound": len(have) < len(ms),
        "altitude": ratio(alt_w, alt_area),
        "landslide_pop": _sum(ms, "landslide_pop"), "landslide": ratio(_sum(ms, "landslide_pop"), _sum(ms, "hz_pop_2021")),
        "flood_pop": _sum(ms, "flood_pop"), "flood": ratio(_sum(ms, "flood_pop"), _sum(ms, "hz_pop_2011")),
    }
    return out


def _agg_round(rec: dict, fmt: dict) -> list:
    return [rec[k] if isinstance(rec[k], bool) else _round(rec[k], fmt[k]) for k in AGG_KEYS]


def aggregates(metrics: dict, members: dict[str, dict[str, list[str]]], published: dict, fmt: dict) -> dict:
    """{"columns": AGG_KEYS, "cities": {id: row}, "states": {abbr: row}, "nation": row}."""
    out = {"columns": AGG_KEYS}
    for level in ("cities", "states"):
        out[level] = {gid: _agg_round(aggregate([metrics[c] for c in codes], published.get(level, {}).get(gid)), fmt)
                      for gid, codes in members[level].items()}
    out["nation"] = _agg_round(aggregate(list(metrics.values()), published.get("nation")), fmt)
    return out


# ---------------------------------------------------------------- build


def rep_cell(world: dict, grid: HexGrid, proj: MapProjection, k: int, code: str, coords: dict | None) -> int | None:
    """A land cell of municipality index `k` near its Wikidata point (cities.point_cell); without coordinates, the
    most populated hex assigned to it (cities.candidate_cells)."""
    state = world["states"].index(code[:3])
    if coords and coords.get("lon") is not None:
        cell, _ = point_cell(world, grid, k, *proj(coords["lon"], coords["lat"]), state)
        if cell is not None:
            return cell
    cells, _ = candidate_cells(world, k)
    return cells[0] if cells else None


def build() -> None:
    world = load_interim("_world")
    cm = load_interim("_comuni")
    situas = load_interim("situas")
    wd = load_interim("wikidata_comuni")["comuni"]
    metrics, merges, payloads = load_metrics()
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    lens_doc = json.loads((WEB_DATA / "lenses.json").read_text())
    lenses = {l["id"]: l for l in lens_doc["lenses"]}
    missing = [k for k in COMUNE_LENSES if k not in lenses]
    if missing:
        raise ValueError(f"lenses.json lacks the municipal lenses {missing}: build lenses first")
    city_ids = {c["id"] for c in cities}
    grid, proj = HexGrid(**world["grid"]), MapProjection(**world["projection"])
    codes = world["counties"]

    # Land shares: sum each sample's hex share, per municipality (the original's rule).
    land_sum = [Counter() for _ in codes]
    land_n = Counter()
    pct, cover, owner = world["pct"], world["cover"], world["owner"]
    for cell, s in enumerate(world["county_samples"]):
        if not s or not cover[cell] or owner[cell] < 0:
            continue
        for k in s:
            if k < 0:
                continue
            land_n[k] += 1
            for key, (pk, _, _) in LAND.items():
                land_sum[k][key] += pct[pk][cell]

    fs = fields(lenses)
    columns = [f["key"] for f in fs]
    fmt = {f["key"]: f["format"] for f in fs}
    rows = []
    for k, code in enumerate(codes):
        rec, m = cm["comuni"][code], metrics[code]
        econ = economy([rec], [2019, 2025], cm["years"]["sbs"])
        y = econ["yields"]
        sll = rec["sll"]
        row = {
            "geoid": code, "name": rec["name"], "state": rec["abbr"],
            "population": m["population"], "land_km2": round(m["area_km2"], 2),
            **{key: m[key] for key in ("density", "income", "growth", "old_age", "taxpayers", "productivity",
                                       "manufacturing", "nights", "tourism", "altitude", "landslide_pop", "landslide",
                                       "flood_pop", "flood")},
            **{key: None for key in UNSOURCED},
            **{key: (land_sum[k][key] / land_n[k] / 100 if land_n[k] else None) for key in LAND},
            "cbsa": sll if sll in city_ids else None,
            "cell": rep_cell(world, grid, proj, k, code, wd.get(code)),
            "y_food": y["food"], "y_production": y["production"], "gdp": y["gold"], "y_science": y["science"],
            "y_culture": y["culture"], "employees": m["asia_total"],
        }
        rows.append([_round(row[c], fmt[c]) if c not in ("geoid", "name", "state", "cbsa", "cell") else row[c]
                     for c in columns])

    members = {
        "cities": {c["id"]: c["counties"] for c in cities},
        "states": {},
    }
    abbr_of = {rec["province"]: rec["abbr"] for rec in cm["comuni"].values()}
    for code in codes:
        members["states"].setdefault(abbr_of[code[:3]], []).append(code)
    sbs_pub = cm["provinces_published"]["sbs"]
    pnames = {p[-2:]: r["name"] for p, r in situas["provinces"].items()}  # UTS code (Venezia 227) → name
    published = {"states": {}}
    for fips, abbr in abbr_of.items():
        name = pnames.get(fips[-2:])
        if name not in sbs_pub:
            raise KeyError(f"province {fips}: no published value added under {name!r}")
        published["states"][abbr] = sbs_pub[name]
    published["nation"] = {k: sum(p[k] for p in published["states"].values())
                           for k in ("value_added", "persons_employed")}
    for c in cities:  # the members of cities.json must be the municipalities whose SLL is the city
        want = sorted(code for code in codes if cm["comuni"][code]["sll"] == c["id"])
        if sorted(c["counties"]) != want:
            raise ValueError(f"city {c['id']}: cities.json members differ from the Situas SLL composition")
    agg = aggregates(metrics, members, published, {**fmt, "tourism_lower_bound": "bool"})

    # (fork) Names the search accepts besides `name`, only for the municipalities that have some.
    alts = {code: a for code in codes if (a := alt_names(cm["comuni"][code], (wd.get(code) or {}).get("labels")))}

    vintage = lens_doc["vintage"]
    write_web("counties.json", {"vintage": vintage, "fields": fs, "columns": columns, "rows": rows,
                                "aggregates": agg, "merges": merges, "alt_names": alts})
    in_city = sum(1 for r in rows if r[columns.index("cbsa")])
    print(f"    {len(rows)} municipalities, {in_city} in a city (SLL), {len(rows) - in_city} in an SLL centred outside "
          f"the regions; {sum(1 for k in range(len(rows)) if not land_n[k])} without land shares; aggregates for "
          f"{len(agg['cities'])} cities, {len(agg['states'])} provinces; alternative names for {len(alts)}")


# ---------------------------------------------------------------- check


def _check_alt_names(doc: dict, j: dict, rows: list, cities_path) -> list[tuple[str, str]]:
    """(fork) SPEC section 5, rule 6: the search accepts both halves of a bilingual name, and a city's alternative
    names are those of its central municipality."""
    if "alt_names" not in doc:
        return [("NOTE", "counties.json has no alt_names (older file)")]
    alts = doc["alt_names"]
    folded = {g: {_fold(a) for a in v} for g, v in alts.items()}
    lacking = []
    for r in rows:
        name, g = r[j["name"]], r[j["geoid"]]
        halves = [h.strip() for h in name.split("/")] if "/" in name else []
        if any(_fold(h) not in folded.get(g, set()) for h in halves):
            lacking.append(name)
    n_bi = sum(1 for r in rows if "/" in r[j["name"]])
    out = [("FAIL" if lacking else "PASS",
            f"alt_names: both halves of every bilingual name are searchable ({n_bi} bilingual names; "
            f"{len(alts)} of {len(rows)} municipalities have alternative names)"
            + (f"; lacking: {lacking[:5]}" if lacking else ""))]
    if cities_path.exists():
        cities = json.loads(cities_path.read_text())
        if isinstance(cities, list):
            off = [c.get("name") for c in cities if (c.get("alt_names") or []) != alts.get(c.get("centre"), [])]
            out.append(("FAIL" if off else "PASS",
                        f"alt_names: every city has those of its central municipality "
                        f"({sum(1 for c in cities if c.get('alt_names'))} of {len(cities)} cities have some)"
                        + (f"; not: {off[:5]}" if off else "")))
    return out


def check(web_dir) -> list[tuple[str, str]]:
    """counties.json (fork): one row per world.json municipality; lens columns equal to the counts they come from;
    aggregates for every city and province, consistent with cities.json and states.json populations."""
    from pathlib import Path

    path = Path(web_dir) / "counties.json"
    if not path.exists():
        return [("NOTE", "counties.json missing (pipeline.check reports it)")]
    doc = json.loads(path.read_text())
    cols, rows = doc.get("columns") or [], doc.get("rows") or []
    out = []
    need = ["geoid", "population", "taxpayers", "income", "nights", "tourism", "landslide_pop", "landslide",
            "flood_pop", "flood", "cbsa"]
    if not all(k in cols for k in need):
        return [("NOTE", "counties.json without the fork's lens columns (older file)")]
    j = {k: cols.index(k) for k in cols}
    # tourism = nights ÷ population (both in the row): the table and the lens agree
    bad = [r[j["geoid"]] for r in rows if r[j["nights"]] is not None and r[j["population"]]
           and abs(r[j["nights"]] / r[j["population"]] - r[j["tourism"]]) > 0.06]
    nulls_ok = all((r[j["nights"]] is None) == (r[j["tourism"]] is None) for r in rows)
    out.append(("FAIL", f"tourism ≠ nights ÷ population in {bad[:5]}") if bad or not nulls_ok else
               ("PASS", f"tourism = nights ÷ population in every row ({sum(1 for r in rows if r[j['nights']] is None)} "
                        "rows without a row in the source)"))
    sizes = path.stat().st_size
    (out.append(("PASS", f"counties.json: {len(rows)} rows × {len(cols)} columns, {sizes / 1e3:.0f} kB"))
     if sizes < 400_000 else out.append(("WARN", f"counties.json is {sizes / 1e3:.0f} kB (target under 400 kB)")))
    out.extend(_check_alt_names(doc, j, rows, Path(web_dir) / "cities.json"))
    agg = doc.get("aggregates")
    if not isinstance(agg, dict):
        out.append(("NOTE", "counties.json has no aggregates block"))
        return out
    acols = agg.get("columns") or []
    if "population" not in acols:
        out.append(("FAIL", "aggregates: columns lack population"))
        return out
    ap = acols.index("population")
    for name, level, key in (("cities.json", "cities", "id"), ("states.json", "states", "abbr")):
        p = Path(web_dir) / name
        if not p.exists():
            out.append(("NOTE", f"aggregates: {name} missing, {level} not compared"))
            continue
        items = json.loads(p.read_text())
        if not isinstance(items, list):
            continue
        rowsd = agg.get(level) or {}
        miss = [it.get(key) for it in items if it.get(key) not in rowsd]
        diff = [it.get(key) for it in items if it.get(key) in rowsd and rowsd[it[key]][ap] != it.get("population")]
        out.append(("FAIL", f"aggregates {level}: missing {miss[:5]}, population differs from {name} in {diff[:5]}")
                   if miss or diff else
                   ("PASS", f"aggregates {level}: {len(items)} rows, populations equal {name}"))
    return out
