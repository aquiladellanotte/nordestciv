"""Wikidata: UNESCO World Heritage sites and cultural properties ranked by Wikipedia language versions, through two
SPARQL queries (one request each).

* `unesco`: every item with a World Heritage Site ID (P757), worldwide: the site items (bare id, e.g. "712", "712bis",
  "1237rev") and their components ("712-004"). For each: coordinates (P625), sitelinks, whether it is an instance of
  "comune of Italy" (Q747074), "part of" (P361), the World Heritage criteria (P2614, with their English label, which
  names the criterion: "(vii)"), the start time of its World Heritage designation (P1435 = Q9259, qualifier P580)
  and the labels in Italian, German and English. The interim keeps the sites that have at least one item in the map
  window, with all their items (a site item may lie outside it: the pile dwellings' point is in Switzerland).
* `landmarks`: the items in the map window with coordinates, at least SITELINKS_FLOOR sitelinks and at least one
  class (P31) that is, or is a subclass (P279*) of, one of the ADMITTED types. For each direct class the query
  returns which admitted and which EXCLUDED types it descends from; the wonders builder applies the rule (see
  pipeline/build/wonders.py). The type lists live here because the query needs them; the rule text quotes them.

Both queries are plain SPARQL 1.1 with explicit PREFIX lines, `rdfs:label` (no label service) and a map window
computed from the WKT literal with string functions, so the same text runs on the official endpoint and on the
QLever mirror. Endpoints are tried in order (official first, throttled to one request a minute as in
wikidata_comuni); every answer is checked to be a complete SPARQL JSON result with the query's variables before it
is kept, otherwise it is discarded and the next endpoint is asked. The data is live: the vintage is the retrieval
date. Several best-rank coordinates on one item: the lowest (longitude, latitude) wins, as in wikidata_comuni.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse

from ..core import fetch
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo
from .wikidata_comuni import INSTANCES, OFFICIAL_MIN_INTERVAL, italian_date, parse_point

fetch.throttle("query.wikidata.org", OFFICIAL_MIN_INTERVAL)
HEADERS = {"Accept": "application/sparql-results+json"}
RETRY_PAUSE = 60  # seconds before a second round over the endpoints (QLever answers 429 to bursts)
COMUNE_OF_ITALY = "Q747074"
WORLD_HERITAGE_SITE = "Q9259"
SITELINKS_FLOOR = 20  # cultural properties need articles in at least this many Wikipedia (and sister) editions

# Admitted types for cultural properties: an item enters if one of its classes is, or descends from, one of these.
ADMITTED = {
    "Q41176": "edificio", "Q16970": "chiesa", "Q44613": "monastero", "Q160742": "abbazia", "Q16560": "palazzo",
    "Q3950": "villa", "Q23413": "castello", "Q57821": "fortificazione", "Q16748868": "mura cittadine",
    "Q12518": "torre", "Q24354": "teatro", "Q54831": "anfiteatro", "Q33506": "museo", "Q4989906": "monumento",
    "Q5003624": "monumento commemorativo", "Q483453": "fontana", "Q174782": "piazza", "Q12280": "ponte",
    "Q12284": "canale artificiale", "Q839954": "sito archeologico", "Q167346": "orto botanico", "Q1107656": "giardino",
    "Q39614": "cimitero",
}
# Excluded types. "Soft": a class that descends from one of these excludes the item, unless that same class also
# descends from an admitted type (a convent descends from "building" and from "human settlement"; a naval arsenal from
# "building" and from "administrative territorial entity"). "Hard": a class that descends from one of these always
# excludes the item (a stadium is a building, but not a cultural property; a fashion company can be a "store").
EXCLUDED_SOFT = {
    "Q486972": "insediamento umano", "Q56061": "divisione amministrativa", "Q8502": "montagna",
    "Q35145263": "oggetto geografico naturale", "Q473972": "area protetta", "Q1190554": "evento",
    "Q838948": "opera d'arte",
}
EXCLUDED_HARD = {"Q4830453": "impresa", "Q1076486": "impianto sportivo", "Q3918": "università"}
EXCLUDED = {**EXCLUDED_SOFT, **EXCLUDED_HARD}

PREFIXES = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
PREFIX p: <http://www.wikidata.org/prop/>
PREFIX ps: <http://www.wikidata.org/prop/statement/>
PREFIX pq: <http://www.wikidata.org/prop/qualifier/>
"""
LABELS = """  OPTIONAL { ?item rdfs:label ?label_it . FILTER(LANG(?label_it) = "it") }
  OPTIONAL { ?item rdfs:label ?label_de . FILTER(LANG(?label_de) = "de") }
  OPTIONAL { ?item rdfs:label ?label_en . FILTER(LANG(?label_en) = "en") }
"""
UNESCO_QUERY = PREFIXES + f"""SELECT ?item ?whs ?coord ?sl ?comune ?part ?crit ?critlabel ?start ?label_it ?label_de ?label_en
WHERE {{
  ?item wdt:P757 ?whs .
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ ?item wikibase:sitelinks ?sl . }}
  OPTIONAL {{ ?item wdt:P31 ?comune . FILTER(?comune = wd:{COMUNE_OF_ITALY}) }}
  OPTIONAL {{ ?item wdt:P361 ?part . }}
  OPTIONAL {{ ?item wdt:P2614 ?crit . OPTIONAL {{ ?crit rdfs:label ?critlabel . FILTER(LANG(?critlabel) = "en") }} }}
  OPTIONAL {{ ?item p:P1435 ?heritage . ?heritage ps:P1435 wd:{WORLD_HERITAGE_SITE} . ?heritage pq:P580 ?start . }}
{LABELS}}}"""


def _values(qids) -> str:
    return " ".join(f"wd:{q}" for q in qids)


LANDMARK_QUERY = PREFIXES + f"""SELECT ?item ?sl ?coord ?class ?type ?excl ?label_it ?label_de ?label_en WHERE {{
  ?item wdt:P625 ?coord ; wikibase:sitelinks ?sl .
  FILTER(?sl >= {SITELINKS_FLOOR})
  BIND(STRAFTER(UCASE(STR(?coord)), "POINT(") AS ?xy)
  BIND(xsd:double(STRBEFORE(?xy, " ")) AS ?lon)
  BIND(xsd:double(STRBEFORE(STRAFTER(?xy, " "), ")")) AS ?lat)
  FILTER(?lon >= {LON[0]} && ?lon <= {LON[1]} && ?lat >= {LAT[0]} && ?lat <= {LAT[1]})
  FILTER EXISTS {{ VALUES ?root {{ {_values(ADMITTED)} }} ?item wdt:P31/wdt:P279* ?root . }}
  ?item wdt:P31 ?class .
  OPTIONAL {{ VALUES ?type {{ {_values(ADMITTED)} }} ?class wdt:P279* ?type . }}
  OPTIONAL {{ VALUES ?excl {{ {_values(EXCLUDED)} }} ?class wdt:P279* ?excl . }}
{LABELS}}}"""

QUERIES = {
    "unesco": (UNESCO_QUERY, "unesco.json", {"item", "whs", "coord", "sl"}),
    "landmarks": (LANDMARK_QUERY, "landmarks.json", {"item", "sl", "coord", "class", "type", "excl"}),
}
LANGS = ("it", "de", "en")
_SITE = re.compile(r"^(\d+)")
_ROMAN = re.compile(r"\(([ivx]+)\)", re.IGNORECASE)


def check_result(result, wanted: set[str]) -> int:
    """Number of rows of a SPARQL JSON result; ValueError unless it has results.bindings and the `wanted` variables."""
    if not isinstance(result, dict) or not isinstance(result.get("results", {}).get("bindings"), list):
        raise ValueError("no results.bindings")
    missing = wanted - set(result.get("head", {}).get("vars", []))
    if missing:
        raise ValueError(f"variables missing from the head: {sorted(missing)}")
    return len(result["results"]["bindings"])


def site_key(whs: str) -> str | None:
    """'712-004' -> '712', '1237rev' -> '1237', '733bis-001' -> '733': the UNESCO site number (extensions and
    revisions of a site keep its number); None for an id that does not start with digits."""
    m = _SITE.match((whs or "").strip())
    return m.group(1) if m else None


def is_component_id(whs: str) -> bool:
    """True for a component id ('712-004'), False for a site id ('712', '712bis', '1237rev')."""
    return "-" in (whs or "")


def criterion(label: str | None) -> str | None:
    """'(vii)' or 'UNESCO World Heritage criterion (vii)' -> 'vii'; None if the label names no criterion."""
    m = _ROMAN.search(label or "")
    return m.group(1).lower() if m else None


def _qid(iri: str) -> str:
    return iri.rsplit("/", 1)[-1]


def _v(b: dict, key: str) -> str | None:
    return b.get(key, {}).get("value")


def _int(v: str | None) -> int | None:
    try:
        return int(v) if v is not None else None
    except ValueError:
        return None


def _labels(store: dict, b: dict) -> None:
    for lang in LANGS:
        v = _v(b, f"label_{lang}")
        if v is not None:
            store.setdefault(lang, set()).add(v)


def _finish(it: dict) -> dict:
    """Sets → sorted lists / one value, so the interim is deterministic."""
    coords = sorted(it.pop("_coords"))
    it["lon"], it["lat"] = coords[0] if coords else (None, None)
    it["several_coords"] = len(coords) > 1
    it["labels"] = {lang: min(it["labels"][lang]) if lang in it["labels"] else None for lang in LANGS}
    return it


def unesco_items(result: dict) -> list[dict]:
    """[{item, whs: [ids], sites: [site numbers], lon, lat, several_coords, sitelinks, comune, part_of, criteria,
    start, labels}] from the unesco query's result, one per item, sorted by item number."""
    items: dict[str, dict] = {}
    for b in result["results"]["bindings"]:
        if "item" not in b or "whs" not in b:
            continue
        q = _qid(b["item"]["value"])
        it = items.setdefault(q, {"item": q, "whs": set(), "_coords": set(), "sitelinks": None, "comune": False,
                                  "part_of": set(), "criteria": set(), "start": set(), "labels": {}})
        it["whs"].add(b["whs"]["value"].strip())
        p = parse_point(_v(b, "coord") or "")
        if p is not None:
            it["_coords"].add(p)
        sl = _int(_v(b, "sl"))
        if sl is not None:
            it["sitelinks"] = max(sl, it["sitelinks"] or 0)
        it["comune"] |= "comune" in b
        if "part" in b:
            it["part_of"].add(_qid(b["part"]["value"]))
        c = criterion(_v(b, "critlabel"))
        if c:
            it["criteria"].add(c)
        if _v(b, "start"):
            it["start"].add(b["start"]["value"][:10])
        _labels(it["labels"], b)
    out = []
    for q in sorted(items, key=lambda q: int(q[1:]) if q[1:].isdigit() else 1 << 62):
        it = _finish(items[q])
        it["whs"] = sorted(it["whs"])
        it["sites"] = sorted({k for k in (site_key(w) for w in it["whs"]) if k}, key=int)
        it["part_of"] = sorted(it["part_of"])
        it["criteria"] = sorted(it["criteria"], key=lambda r: ("i ii iii iv v vi vii viii ix x".split().index(r)
                                                               if r in "i ii iii iv v vi vii viii ix x".split() else 99))
        it["start"] = sorted(it["start"])
        out.append(it)
    return out


def landmark_items(result: dict) -> list[dict]:
    """[{item, lon, lat, several_coords, sitelinks, labels, classes: {class: {admitted: [...], excluded: [...]}}}]
    from the landmarks query's result, one per item, sorted by item number."""
    items: dict[str, dict] = {}
    for b in result["results"]["bindings"]:
        if "item" not in b or "class" not in b:
            continue
        q = _qid(b["item"]["value"])
        it = items.setdefault(q, {"item": q, "_coords": set(), "sitelinks": None, "labels": {}, "classes": {}})
        p = parse_point(_v(b, "coord") or "")
        if p is not None:
            it["_coords"].add(p)
        sl = _int(_v(b, "sl"))
        if sl is not None:
            it["sitelinks"] = max(sl, it["sitelinks"] or 0)
        c = it["classes"].setdefault(_qid(b["class"]["value"]), {"admitted": set(), "excluded": set()})
        if "type" in b:
            c["admitted"].add(_qid(b["type"]["value"]))
        if "excl" in b:
            c["excluded"].add(_qid(b["excl"]["value"]))
        _labels(it["labels"], b)
    out = []
    for q in sorted(items, key=lambda q: int(q[1:]) if q[1:].isdigit() else 1 << 62):
        it = _finish(items[q])
        it["classes"] = {k: {"admitted": sorted(v["admitted"]), "excluded": sorted(v["excluded"])}
                         for k, v in sorted(it["classes"].items())}
        out.append(it)
    return out


def _in_window(lon, lat) -> bool:
    return lon is not None and LON[0] <= lon <= LON[1] and LAT[0] <= lat <= LAT[1]


class WikidataSites(Source):
    info = SourceInfo(
        id="wikidata_sites",
        title="Wikidata: siti del patrimonio mondiale UNESCO e beni culturali",
        publisher="Wikidata (Wikimedia Foundation e contributori)",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0. Wikidata (CC0)",
        description="Due interrogazioni SPARQL. La prima: ogni elemento con identificativo del patrimonio mondiale "
        "UNESCO (proprietà P757), sito o sua componente, con coordinate, numero di versioni linguistiche di "
        "Wikipedia (sitelinks), criteri UNESCO (P2614) e anno di iscrizione (P1435, qualificatore P580). La seconda: "
        "gli edifici, i monumenti, le piazze, i ponti, i musei e gli altri tipi ammessi dalla regola delle meraviglie "
        "che stanno nella finestra della mappa e hanno almeno " f"{SITELINKS_FLOOR} pagine nei progetti Wikimedia "
        "(sitelinks), con le loro classi (P31). I sitelinks cambiano nel tempo: valgono alla data di consultazione.",
        used_for=["Meraviglie: siti UNESCO", "Meraviglie: beni culturali in ordine di versioni linguistiche"],
    )

    def _fetch_one(self, query: str, rel: str, wanted: set[str], force: bool) -> None:
        last = None
        for round_ in (1, 2):
            if round_ == 2:
                print(f"      every endpoint failed; asking again in {RETRY_PAUSE}s")
                time.sleep(RETRY_PAUSE)
            for base in INSTANCES:
                try:
                    path = self.download(f"{base}?{urllib.parse.urlencode({'query': query})}", rel, force=force,
                                         headers=HEADERS)
                    try:
                        rows = check_result(json.loads(path.read_text(encoding="utf-8")), wanted)
                    except ValueError as exc:  # e.g. the official endpoint's 60 s limit: a 200 cut short
                        self.discard(rel)
                        raise ValueError(f"not a complete SPARQL JSON result ({exc})") from exc
                    url = fetch.read_manifest(self.id).get(rel, {}).get("url", "")
                    print(f"      {rows} rows from {url.split('?', 1)[0]}")  # the endpoint that answered (cache)
                    return
                except fetch.OfflineError:
                    raise
                except Exception as exc:  # unreachable, overloaded or rate-limiting: try the next endpoint
                    print(f"      {base} failed ({exc})")
                    last = exc
        raise last

    def fetch(self, force=False):
        for query, rel, wanted in QUERIES.values():
            self._fetch_one(query, rel, wanted, force)

    def process(self):
        manifest = fetch.read_manifest(self.id)
        raw = {name: json.loads((self.raw_dir / rel).read_text(encoding="utf-8"))
               for name, (_, rel, wanted) in QUERIES.items()}
        for name, (_, _, wanted) in QUERIES.items():
            check_result(raw[name], wanted)

        everything = unesco_items(raw["unesco"])
        near = {s for it in everything if _in_window(it["lon"], it["lat"]) for s in it["sites"]}
        unesco = [it for it in everything if set(it["sites"]) & near]
        landmarks = [it for it in landmark_items(raw["landmarks"]) if _in_window(it["lon"], it["lat"])]

        endpoints = {name: (manifest.get(rel, {}).get("url") or "").split("?", 1)[0] or None
                     for name, (_, rel, _) in QUERIES.items()}
        dates = sorted(manifest[rel]["retrieved"] for _, rel, _ in QUERIES.values() if rel in manifest)
        when = italian_date(dates[-1]) if dates else None
        print(f"    UNESCO: {len(everything)} items worldwide, {len(near)} sites with an item in the map window "
              f"({len(unesco)} items kept); cultural properties: {len(landmarks)} items with at least "
              f"{SITELINKS_FLOOR} sitelinks in the window; endpoints {endpoints}")
        return {
            "vintage": f"Wikidata, consultato il {when}" if when else "Wikidata",
            "_files": [rel for _, rel, _ in QUERIES.values()],
            "endpoints": endpoints,
            "sitelinks_floor": SITELINKS_FLOOR,
            "admitted": ADMITTED,
            "excluded_soft": EXCLUDED_SOFT,
            "excluded_hard": EXCLUDED_HARD,
            "unesco": unesco,
            "landmarks": landmarks,
        }
