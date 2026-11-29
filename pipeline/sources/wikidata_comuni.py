"""Wikidata: the coordinates (P625) and the Italian, German and Ladin labels of every Italian municipality with an
ISTAT code (P635), through one SPARQL query.

The query keeps the codes of the provinces 021-029 (the two regions), so that the official endpoint answers within
its 60-second limit; without that filter it timed out on 29 November 2026 (a 200 cut short by a stack trace). Every
answer is checked to be a complete SPARQL JSON result before it is kept, otherwise the next endpoint is tried.
The query is plain SPARQL with explicit PREFIX lines and `rdfs:label` (no label service), so the same text runs on
the official endpoint and on the QLever mirror. Endpoints are tried in order; the manifest records which answered.
The official endpoint rate-limits hard (HTTP 429 at more than one request a minute during the survey): it is
throttled to one request a minute. The data is live (no versions): the vintage is the date of retrieval.

Several items with the same code (a municipality and, say, a former one that kept the code): the item that is an
instance of "comune of Italy" (Q747074) wins, then the lowest item number. Several best-rank coordinates on the
winning item (`wdt:P625` already drops deprecated values and keeps preferred over normal): the lowest
(longitude, latitude) wins. Only the 842 municipalities of the situas interim are kept; those without an item or
without coordinates are listed in `missing` and get none (never guessed).
"""

import json
import re
import urllib.parse
from datetime import datetime

from ..core import fetch
from ..core.source import Source, SourceInfo
from ..core.store import load_interim

INSTANCES = [
    "https://query.wikidata.org/sparql",  # the official Wikidata Query Service
    "https://qlever.dev/api/wikidata",  # QLever mirror (University of Freiburg)
]
OFFICIAL_MIN_INTERVAL = 60  # seconds between requests to query.wikidata.org (429 above one a minute)
fetch.throttle("query.wikidata.org", OFFICIAL_MIN_INTERVAL)
HEADERS = {"Accept": "application/sparql-results+json"}
COMUNE_OF_ITALY = "Q747074"
LANGS = ("it", "de", "lld")  # Italian, German, Ladin
QUERY = f"""PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?item ?code ?coord ?comune ?label_it ?label_de ?label_lld WHERE {{
  ?item wdt:P635 ?code .
  FILTER(REGEX(?code, "^02[1-9][0-9][0-9][0-9]$"))
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ ?item wdt:P31 ?comune . FILTER(?comune = wd:{COMUNE_OF_ITALY}) }}
  OPTIONAL {{ ?item rdfs:label ?label_it . FILTER(LANG(?label_it) = "it") }}
  OPTIONAL {{ ?item rdfs:label ?label_de . FILTER(LANG(?label_de) = "de") }}
  OPTIONAL {{ ?item rdfs:label ?label_lld . FILTER(LANG(?label_lld) = "lld") }}
}}"""
FILE = "comuni.json"
MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
          "novembre", "dicembre"]

_POINT = re.compile(r"^\s*(?:<[^>]*>\s*)?Point\(\s*([-+0-9.eE]+)\s+([-+0-9.eE]+)\s*\)\s*$", re.IGNORECASE)


def parse_point(wkt: str) -> tuple[float, float] | None:
    """'Point(12.33 45.44)' (longitude first; optionally preceded by a globe IRI) -> (lon, lat); None otherwise."""
    m = _POINT.match(wkt or "")
    if not m:
        return None
    lon, lat = float(m.group(1)), float(m.group(2))
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return None
    return lon, lat


def check_result(result) -> None:
    """Raise ValueError unless `result` is a SPARQL JSON result with the query's variables."""
    if not isinstance(result, dict) or not isinstance(result.get("results", {}).get("bindings"), list):
        raise ValueError("no results.bindings")
    missing = {"item", "code", "coord"} - set(result.get("head", {}).get("vars", []))
    if missing:
        raise ValueError(f"variables missing from the head: {sorted(missing)}")


def _qid(iri: str) -> str:
    return iri.rsplit("/", 1)[-1]


def _qnum(qid: str) -> int:
    return int(qid[1:]) if qid[1:].isdigit() else 1 << 62


def comuni_table(result: dict, codes) -> tuple[dict, list[str], dict]:
    """(comuni, missing, stats) from a SPARQL JSON result, for the municipality codes in `codes`.

    comuni: {code: {item, lon, lat, labels: {it, de, lld}}} (a label is null where the item has none);
    missing: the codes with no item or no coordinates; stats: counts of the duplicate cases resolved.
    """
    codes = set(codes)
    items: dict[str, dict[str, dict]] = {}  # code -> qid -> {comune, coords, labels}
    for b in result["results"]["bindings"]:
        code = b.get("code", {}).get("value", "").strip()
        if code not in codes or "item" not in b:
            continue
        qid = _qid(b["item"]["value"])
        it = items.setdefault(code, {}).setdefault(qid, {"comune": False, "coords": set(), "labels": {}})
        it["comune"] |= "comune" in b
        if "coord" in b:
            p = parse_point(b["coord"]["value"])
            if p is not None:
                it["coords"].add(p)
        for lang in LANGS:
            v = b.get(f"label_{lang}", {}).get("value")
            if v is not None:
                it["labels"].setdefault(lang, set()).add(v)

    comuni, missing = {}, []
    stats = {"several_items": [], "several_coords": []}
    for code in sorted(codes):
        cands = items.get(code)
        if not cands:
            missing.append(code)
            continue
        qid = min(cands, key=lambda q: (not cands[q]["comune"], _qnum(q)))
        if len(cands) > 1:
            stats["several_items"].append(code)
        it = cands[qid]
        if not it["coords"]:
            missing.append(code)
            continue
        if len(it["coords"]) > 1:
            stats["several_coords"].append(code)
        lon, lat = min(it["coords"])
        comuni[code] = {
            "item": qid, "lon": lon, "lat": lat,
            "labels": {lang: min(it["labels"][lang]) if lang in it["labels"] else None for lang in LANGS},
        }
    return comuni, missing, stats


def italian_date(iso: str) -> str:
    """'2026-11-29T10:00:00+00:00' -> '29 novembre 2026'."""
    d = datetime.fromisoformat(iso).date()
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


class WikidataComuni(Source):
    info = SourceInfo(
        id="wikidata_comuni",
        title="Wikidata: coordinate e nomi dei comuni italiani",
        publisher="Wikidata (Wikimedia Foundation e contributori)",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0. Wikidata (CC0)",
        description="Per ogni comune con codice Istat (proprietà P635): l'elemento Wikidata, le coordinate del comune "
        "(P625, di solito il centro storico o la sede municipale) e i nomi in italiano, tedesco e ladino. Una sola "
        "interrogazione SPARQL; si tengono gli 842 comuni delle due regioni.",
        used_for=["Città: posizione del banner nel centro del comune centrale"],
    )

    def fetch(self, force=False):
        last = None
        for base in INSTANCES:
            try:
                path = self.download(f"{base}?{urllib.parse.urlencode({'query': QUERY})}", FILE, force=force,
                                     headers=HEADERS)
                try:
                    check_result(json.loads(path.read_text(encoding="utf-8")))
                except ValueError as exc:  # e.g. the official endpoint's 60 s timeout: a 200 cut short
                    self.discard(FILE)
                    raise ValueError(f"not a complete SPARQL JSON result ({exc})") from exc
                return
            except fetch.OfflineError:
                raise
            except Exception as exc:  # this endpoint is unreachable, overloaded or rate-limiting: try the next
                print(f"      {base} failed ({exc})")
                last = exc
        raise last

    def process(self):
        result = json.loads((self.raw_dir / FILE).read_text(encoding="utf-8"))
        codes = load_interim("situas")["comuni"]  # the 842 municipalities of the two regions
        comuni, missing, stats = comuni_table(result, codes)
        entry = fetch.read_manifest(self.id).get(FILE, {})
        when = italian_date(entry["retrieved"]) if entry.get("retrieved") else None
        print(f"    {len(comuni)} of {len(codes)} municipalities with coordinates; {len(missing)} missing; "
              f"{len(stats['several_items'])} codes on several items, {len(stats['several_coords'])} items with "
              f"several coordinates")
        return {
            "vintage": f"Wikidata, consultato il {when}" if when else "Wikidata",
            "_files": [FILE],
            "endpoint": entry.get("url", "").split("?", 1)[0] or None,
            "comuni": comuni,
            "missing": missing,
            "several_items": stats["several_items"],
            "several_coords": stats["several_coords"],
        }
