"""Airports and ports as tile improvements: Eurostat traffic figures and the coordinates to place them.

Three sources:

* `eurostat_transport` – Eurostat `avia_paoa` (passengers carried and passengers departing, per reporting airport,
                         yearly) and `mar_go_aa` (gross weight of goods handled, per main port, yearly, thousand
                         tonnes; stored in tonnes). Both through the SDMX 2.1 dissemination API, as SDMX-CSV, for
                         every reporting airport and port: the builder keeps those whose position falls inside the two
                         regions. Only the Italian rows are kept in the interim.
* `wikidata_airports`  – the coordinates (P625) and Italian name of every Wikidata item with an Italian ICAO code
                         (P239 starting with "LI"), one SPARQL query, official endpoint first and the QLever mirror as
                         fallback (as wikidata_comuni). Eurostat's airport codes are "IT_" + ICAO.
  The port names come from Eurostat's REP_MAR code list (TSV); names starting "Italy" are national aggregates
  (offshore installations, other ports, confidential data), not ports.
* `wikidata_ports`     – the coordinates of every Wikidata item with an Italian UN/LOCODE (P1937 starting with "IT"),
                         one SPARQL query with the same endpoints and checks as `wikidata_airports`. Eurostat's port
                         codes are "IT_" + an extra character + the five-character UN/LOCODE (IT_0ITVCE → ITVCE). The
                         code is often on the town (Venezia, Chioggia), not on a port item: see locode_table().

Live services without versions: the sha256 in the manifest is what pins a run.
"""

from __future__ import annotations

import csv
import io
import json
import urllib.parse

from ..core import fetch
from ..core.source import Source, SourceInfo
from .wikidata_comuni import INSTANCES as SPARQL_INSTANCES, HEADERS as SPARQL_HEADERS, italian_date, parse_point

EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/"
AVIA = {"file": "avia_paoa.csv", "first_year": None,  # whole history: an airport whose series ended is still listed
        "key": "avia_paoa/A.PAS.PAS_CRD+PAS_CRD_DEP..TOTAL.TOTAL"}  # freq.unit.tra_meas.rep_airp.tra_cov.schedule
PORTS = {"file": "mar_go_aa.csv", "first_year": 2018, "key": "mar_go_aa/A.TOTAL.THS_T."}  # freq.direct.unit.rep_mar
PORT_NAMES = {"file": "rep_mar_codelist.tsv",
              "url": "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/REP_MAR?format=TSV&lang=en"}
COUNTRY = "IT"


def eurostat_url(spec: dict) -> str:
    start = f"&startPeriod={spec['first_year']}" if spec["first_year"] else ""
    return f"{EUROSTAT}{spec['key']}?format=SDMX-CSV{start}"


def _num(text: str):
    text = (text or "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def sdmx_rows(text: str) -> list[dict]:
    """The rows of an SDMX-CSV answer as dicts keyed by the header (dimension ids, TIME_PERIOD, OBS_VALUE…).

    Raises ValueError if the header lacks TIME_PERIOD or OBS_VALUE (an error page, a changed format)."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    if not reader.fieldnames or not {"TIME_PERIOD", "OBS_VALUE"} <= set(reader.fieldnames):
        raise ValueError(f"not an SDMX-CSV answer (header {reader.fieldnames!r})")
    return list(reader)


def series_by(rows: list[dict], key: str, measure: str | None = None) -> dict[str, dict[str, dict]]:
    """{code: {year: {measure: value}}} for the rows of country COUNTRY ("IT_…" codes in column `key`).

    `measure` names the column that tells several measures apart (tra_meas); without it the measure is "value".
    A missing or non-numeric OBS_VALUE (e.g. a confidential cell) is null, never 0."""
    out: dict[str, dict[str, dict]] = {}
    for r in rows:
        code = (r.get(key) or "").strip()
        if not code.startswith(COUNTRY + "_"):
            continue
        year = (r.get("TIME_PERIOD") or "").strip()
        m = (r.get(measure) or "").strip() if measure else "value"
        out.setdefault(code, {}).setdefault(year, {})[m] = _num(r.get("OBS_VALUE"))
    return {c: dict(sorted(ys.items())) for c, ys in sorted(out.items())}


def codelist_names(text: str) -> dict[str, str]:
    """{code: English label} from a Eurostat codelist in TSV (code, tab, label per line)."""
    out = {}
    for line in text.lstrip("\ufeff").splitlines():
        code, _, label = line.partition("\t")
        if code.strip() and label.strip():
            out[code.strip()] = label.strip()
    return out


def last_update(rows: list[dict]) -> str | None:
    dates = sorted({(r.get("LAST UPDATE") or "").strip() for r in rows} - {""})
    return dates[-1] if dates else None


class EurostatTransport(Source):
    info = SourceInfo(
        id="eurostat_transport",
        title="Eurostat: passeggeri degli aeroporti (avia_paoa) e merci dei porti (mar_go_aa)",
        publisher="Eurostat",
        homepage="https://ec.europa.eu/eurostat/web/transport/database",
        license="Riuso libero, anche commerciale, citando la fonte (https://ec.europa.eu/eurostat/help/copyright-"
        "notice). «Fonte: Eurostat, avia_paoa e mar_go_aa»",
        description="Per ogni aeroporto che dichiara il traffico: passeggeri trasportati (arrivi più partenze) e "
        "passeggeri in partenza, per anno. Per ogni porto principale: peso lordo delle merci movimentate, in migliaia "
        "di tonnellate (qui convertite in tonnellate), per anno. Due chiamate all'API SDMX di Eurostat, più l'elenco "
        "dei codici dei porti (REP_MAR) per i loro nomi; si tengono le righe italiane.",
        used_for=["Aeroporti ordinati per passeggeri", "Porti con le tonnellate movimentate"],
    )

    def fetch(self, force=False):
        for spec in (AVIA, PORTS):
            path = self.download(eurostat_url(spec), spec["file"], force=force)
            try:
                sdmx_rows(path.read_text(encoding="utf-8"))
            except ValueError:
                self.discard(spec["file"])
                raise
        self.download(PORT_NAMES["url"], PORT_NAMES["file"], force=force)

    def process(self):
        avia = sdmx_rows((self.raw_dir / AVIA["file"]).read_text(encoding="utf-8"))
        ports = sdmx_rows((self.raw_dir / PORTS["file"]).read_text(encoding="utf-8"))
        airports = {
            code: {"icao": code.split("_", 1)[1],
                   "years": {y: {"passengers": v.get("PAS_CRD"), "departing": v.get("PAS_CRD_DEP")}
                             for y, v in ys.items()}}
            for code, ys in series_by(avia, "rep_airp", "tra_meas").items()
        }
        names = codelist_names((self.raw_dir / PORT_NAMES["file"]).read_text(encoding="utf-8"))
        harbours = {
            code: {"locode": code.split("_", 1)[1][-5:], "name": names.get(code),
                   "years": {y: {"tonnes": None if v["value"] is None else round(v["value"] * 1000)}
                             for y, v in ys.items()}}
            for code, ys in series_by(ports, "rep_mar").items()
        }
        def latest(table, field):
            ys = [y for rec in table.values() for y, v in rec["years"].items() if v[field] is not None]
            return max(ys) if ys else None
        a_year, p_year = latest(airports, "passengers"), latest(harbours, "tonnes")
        print(f"    {len(airports)} Italian reporting airports (latest year {a_year}), {len(harbours)} Italian ports "
              f"(latest year {p_year})")
        return {
            "vintage": f"Eurostat avia_paoa {a_year}, mar_go_aa {p_year}",
            "_files": [AVIA["file"], PORTS["file"], PORT_NAMES["file"]],
            "updated": {"avia_paoa": last_update(avia), "mar_go_aa": last_update(ports)},
            "airports": airports,
            "ports": harbours,
        }


# --------------------------------------------------------------------------------------------- Wikidata (ICAO)

ICAO_PREFIX = "LI"  # Italian ICAO codes
ICAO_QUERY = f"""PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?item ?icao ?coord ?label_it WHERE {{
  ?item wdt:P239 ?icao .
  FILTER(STRSTARTS(?icao, "{ICAO_PREFIX}"))
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ ?item rdfs:label ?label_it . FILTER(LANG(?label_it) = "it") }}
}}"""
ICAO_FILE = "icao_it.json"


def check_icao_result(result) -> None:
    """Raise ValueError unless `result` is a SPARQL JSON result with the query's variables."""
    if not isinstance(result, dict) or not isinstance(result.get("results", {}).get("bindings"), list):
        raise ValueError("no results.bindings")
    missing = {"item", "icao", "coord"} - set(result.get("head", {}).get("vars", []))
    if missing:
        raise ValueError(f"variables missing from the head: {sorted(missing)}")


def _qnum(iri: str) -> int:
    q = iri.rsplit("/", 1)[-1]
    return int(q[1:]) if q[1:].isdigit() else 1 << 62


def icao_table(result: dict) -> tuple[dict, list[str]]:
    """({ICAO: {item, lon, lat, name}}, [ICAO codes on several items]) from a SPARQL JSON result.

    Several items with the same code: the one with coordinates, then the lowest item number, wins. Several
    best-rank coordinates: the lowest (longitude, latitude). The Italian label is the item's (lowest if several)."""
    items: dict[str, dict[str, dict]] = {}
    for b in result["results"]["bindings"]:
        icao = b.get("icao", {}).get("value", "").strip().upper()
        if not icao or "item" not in b:
            continue
        it = items.setdefault(icao, {}).setdefault(b["item"]["value"], {"coords": set(), "labels": set()})
        if "coord" in b and (p := parse_point(b["coord"]["value"])) is not None:
            it["coords"].add(p)
        if "label_it" in b:
            it["labels"].add(b["label_it"]["value"])
    out, several = {}, []
    for icao, cands in sorted(items.items()):
        if len(cands) > 1:
            several.append(icao)
        iri = min(cands, key=lambda i: (not cands[i]["coords"], _qnum(i)))
        it = cands[iri]
        lon, lat = min(it["coords"]) if it["coords"] else (None, None)
        out[icao] = {"item": iri.rsplit("/", 1)[-1], "lon": lon, "lat": lat,
                     "name": min(it["labels"]) if it["labels"] else None}
    return out, several


class WikidataAirports(Source):
    info = SourceInfo(
        id="wikidata_airports",
        title="Wikidata: coordinate degli aeroporti italiani per codice ICAO",
        publisher="Wikidata (Wikimedia Foundation e contributori)",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0. Wikidata (CC0)",
        description="Per ogni elemento con un codice ICAO italiano (proprietà P239, codici che iniziano per LI): "
        "le coordinate (P625) e il nome in italiano. Una sola interrogazione SPARQL. Serve a collocare sulla mappa "
        "gli aeroporti di Eurostat, che hanno il codice ICAO ma non la posizione.",
        used_for=["Aeroporti: posizione sulla mappa e nome"],
    )

    def fetch(self, force=False):
        last = None
        for base in SPARQL_INSTANCES:
            try:
                path = self.download(f"{base}?{urllib.parse.urlencode({'query': ICAO_QUERY})}", ICAO_FILE,
                                     force=force, headers=SPARQL_HEADERS)
                try:
                    check_icao_result(json.loads(path.read_text(encoding="utf-8")))
                except ValueError as exc:  # a 200 cut short by the endpoint's time limit
                    self.discard(ICAO_FILE)
                    raise ValueError(f"not a complete SPARQL JSON result ({exc})") from exc
                return
            except fetch.OfflineError:
                raise
            except Exception as exc:  # unreachable, overloaded or rate-limiting: try the next endpoint
                print(f"      {base} failed ({exc})")
                last = exc
        raise last

    def process(self):
        result = json.loads((self.raw_dir / ICAO_FILE).read_text(encoding="utf-8"))
        check_icao_result(result)
        airports, several = icao_table(result)
        entry = fetch.read_manifest(self.id).get(ICAO_FILE, {})
        when = italian_date(entry["retrieved"]) if entry.get("retrieved") else None
        print(f"    {len(airports)} Italian ICAO codes, {sum(a['lon'] is not None for a in airports.values())} with "
              f"coordinates; {len(several)} on several items")
        return {
            "vintage": f"Wikidata, consultato il {when}" if when else "Wikidata",
            "_files": [ICAO_FILE],
            "endpoint": entry.get("url", "").split("?", 1)[0] or None,
            "airports": airports,
            "several_items": several,
        }


# --------------------------------------------------------------------------------------------- Wikidata (UN/LOCODE)

PORT_CLASSES = ("Q44782", "Q283202")  # port, harbour (an instance of either or of a subclass of either)
COMUNE_OF_ITALY = "Q747074"
LOCODE_QUERY = f"""PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?item ?code ?coord ?port ?comune ?label_it WHERE {{
  ?item wdt:P1937 ?code .
  FILTER(STRSTARTS(?code, "{COUNTRY}"))
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ VALUES ?port {{ {" ".join("wd:" + q for q in PORT_CLASSES)} }} ?item wdt:P31/wdt:P279* ?port . }}
  OPTIONAL {{ ?item wdt:P31 ?comune . FILTER(?comune = wd:{COMUNE_OF_ITALY}) }}
  OPTIONAL {{ ?item rdfs:label ?label_it . FILTER(LANG(?label_it) = "it") }}
}}"""
LOCODE_FILE = "locode_it.json"


def check_locode_result(result) -> None:
    """Raise ValueError unless `result` is a SPARQL JSON result with the query's variables."""
    if not isinstance(result, dict) or not isinstance(result.get("results", {}).get("bindings"), list):
        raise ValueError("no results.bindings")
    missing = {"item", "code", "coord", "port", "comune"} - set(result.get("head", {}).get("vars", []))
    if missing:
        raise ValueError(f"variables missing from the head: {sorted(missing)}")


def locode_table(result: dict) -> tuple[dict, list[str]]:
    """({UN/LOCODE: {item, lon, lat, name, kind}}, [codes on several items]) from a SPARQL JSON result.

    Codes are compared without spaces and in capitals ('IT VCE' = 'ITVCE'). Several items with the same code (the
    port and its town; sometimes an airport too): an instance of port or harbour (or a subclass) wins, then a
    comune of Italy, then any other item; within each, an item with coordinates, then the lowest item number.
    Several best-rank coordinates: the lowest (longitude, latitude). `kind` is "port", "comune" or "other"."""
    items: dict[str, dict[str, dict]] = {}
    for b in result["results"]["bindings"]:
        code = "".join(b.get("code", {}).get("value", "").split()).upper()
        if not code or "item" not in b:
            continue
        it = items.setdefault(code, {}).setdefault(b["item"]["value"],
                                                   {"port": False, "comune": False, "coords": set(), "labels": set()})
        it["port"] |= "port" in b
        it["comune"] |= "comune" in b
        if "coord" in b and (p := parse_point(b["coord"]["value"])) is not None:
            it["coords"].add(p)
        if "label_it" in b:
            it["labels"].add(b["label_it"]["value"])
    out, several = {}, []
    for code, cands in sorted(items.items()):
        if len(cands) > 1:
            several.append(code)
        iri = min(cands, key=lambda i: (not cands[i]["port"], not cands[i]["comune"], not cands[i]["coords"],
                                        _qnum(i)))
        it = cands[iri]
        lon, lat = min(it["coords"]) if it["coords"] else (None, None)
        out[code] = {"item": iri.rsplit("/", 1)[-1], "lon": lon, "lat": lat,
                     "name": min(it["labels"]) if it["labels"] else None,
                     "kind": "port" if it["port"] else "comune" if it["comune"] else "other"}
    return out, several


class WikidataPorts(Source):
    info = SourceInfo(
        id="wikidata_ports",
        title="Wikidata: coordinate delle località italiane per codice UN/LOCODE",
        publisher="Wikidata (Wikimedia Foundation e contributori)",
        homepage="https://www.wikidata.org/",
        license="CC0 1.0. Wikidata (CC0)",
        description="Per ogni elemento con un codice UN/LOCODE italiano (proprietà P1937, codici che iniziano per IT): "
        "le coordinate (P625), il nome in italiano e se è un porto o un comune. Una sola interrogazione SPARQL. Serve a "
        "collocare sulla mappa i porti di Eurostat, il cui codice contiene l'UN/LOCODE (IT_0ITVCE → ITVCE). Il codice "
        "sta spesso sul comune, non sul porto: in quel caso la posizione è quella del comune ed è indicativa.",
        used_for=["Porti: posizione sulla mappa"],
    )

    def fetch(self, force=False):
        last = None
        for base in SPARQL_INSTANCES:
            try:
                path = self.download(f"{base}?{urllib.parse.urlencode({'query': LOCODE_QUERY})}", LOCODE_FILE,
                                     force=force, headers=SPARQL_HEADERS)
                try:
                    check_locode_result(json.loads(path.read_text(encoding="utf-8")))
                except ValueError as exc:  # a 200 cut short by the endpoint's time limit
                    self.discard(LOCODE_FILE)
                    raise ValueError(f"not a complete SPARQL JSON result ({exc})") from exc
                return
            except fetch.OfflineError:
                raise
            except Exception as exc:  # unreachable, overloaded or rate-limiting: try the next endpoint
                print(f"      {base} failed ({exc})")
                last = exc
        raise last

    def process(self):
        result = json.loads((self.raw_dir / LOCODE_FILE).read_text(encoding="utf-8"))
        check_locode_result(result)
        places, several = locode_table(result)
        entry = fetch.read_manifest(self.id).get(LOCODE_FILE, {})
        when = italian_date(entry["retrieved"]) if entry.get("retrieved") else None
        kinds = {k: sum(1 for p in places.values() if p["kind"] == k) for k in ("port", "comune", "other")}
        print(f"    {len(places)} Italian UN/LOCODE codes on Wikidata items ({kinds}); {len(several)} on several items")
        return {
            "vintage": f"Wikidata, consultato il {when}" if when else "Wikidata",
            "_files": [LOCODE_FILE],
            "endpoint": entry.get("url", "").split("?", 1)[0] or None,
            "places": places,
            "several_items": several,
        }
