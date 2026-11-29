"""OpenStreetMap motorways, main railway lines and power plants inside the map window, through the Overpass API.

Three queries, each saved as its own file; Overpass instances are tried in order (as in osm_rivers) and the manifest
records which one answered each. The data is live (no versions): the interim keeps, per file, the timestamp of the
OpenStreetMap data the instance served (`timestamp_osm_base`).

* motorways: every way tagged `highway=motorway` (carriageways; slip roads are `motorway_link` and are left out),
  with `ref` (A4, A22…) and `name`;
* rail: every way tagged `railway=rail` and `usage=main`, with `highspeed`;
* plants: every node, way and relation tagged `power=plant`, at its centre, with the tags that say what it burns or
  turns and how much it can deliver (`plant:source`, `plant:method`, `plant:storage`, `plant:output:electricity`).

The window includes Austria, Switzerland and the neighbouring Italian regions: the builders keep what is inside.
"""

from __future__ import annotations

import json
import urllib.parse

from ..core import fetch
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

INSTANCES = [
    "https://overpass-api.de/api/interpreter",  # the main public instance
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",  # VK Maps mirror (listed on the OSM wiki)
]
BBOX = f"({LAT[0]},{LON[0]},{LAT[1]},{LON[1]})"
QUERIES = {
    "motorways.json": f'[out:json][timeout:180];way["highway"="motorway"]{BBOX};out geom;',
    "rail_main.json": f'[out:json][timeout:180];way["railway"="rail"]["usage"="main"]{BBOX};out geom;',
    "power_plants.json": f'[out:json][timeout:180];nwr["power"="plant"]{BBOX};out tags center;',
}
PLANT_TAGS = ("name", "name:it", "name:de", "operator", "plant:source", "plant:method", "plant:storage",
              "plant:output:electricity", "plant:type", "start_date", "wikidata")


def _lines(doc: dict, keep_tags: tuple[str, ...]) -> list[dict]:
    out = []
    for el in doc["elements"]:
        if el.get("type") != "way" or not el.get("geometry"):
            continue
        tags = el.get("tags", {})
        out.append({"id": el["id"], **{k: tags.get(k) for k in keep_tags},
                    "line": [(round(p["lon"], 5), round(p["lat"], 5)) for p in el["geometry"] if p]})
    return sorted(out, key=lambda w: w["id"])


def plants_of(doc: dict) -> list[dict]:
    """Every power=plant element with a position (a node's own, a way's or relation's centre) and its tags."""
    out = []
    for el in doc["elements"]:
        if "lat" in el and "lon" in el:
            lat, lon = el["lat"], el["lon"]
        elif el.get("center"):
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue
        tags = el.get("tags", {})
        out.append({"osm": f"{el['type']}/{el['id']}", "lon": round(lon, 5), "lat": round(lat, 5),
                    "tags": {k: tags[k] for k in PLANT_TAGS if k in tags}})
    return sorted(out, key=lambda p: p["osm"])


class OsmInfrastructure(Source):
    info = SourceInfo(
        id="osm_infrastructure",
        title="OpenStreetMap: autostrade, ferrovie principali e centrali elettriche",
        publisher="OpenStreetMap contributors, tramite l'API Overpass",
        homepage="https://www.openstreetmap.org/copyright",
        license="ODbL 1.0. © OpenStreetMap contributors (https://www.openstreetmap.org/copyright). I file derivati "
        "(infrastructure.json, resources.json) restano sotto ODbL",
        description="Tre interrogazioni Overpass sul riquadro della mappa (10–14° E, 44–48° N): le carreggiate "
        "autostradali (highway=motorway), le linee ferroviarie principali (railway=rail con usage=main) e le centrali "
        "elettriche (power=plant) con fonte e potenza dichiarate dai mappatori. È un dato vivo: la data dei dati è "
        "quella del servizio che ha risposto.",
        used_for=["Autostrade e ferrovie sugli esagoni", "Centrali elettriche (risorse) e potenza per provincia"],
    )

    def fetch(self, force=False):
        for name, query in QUERIES.items():
            last = None
            for base in INSTANCES:
                try:
                    self.download(f"{base}?data={urllib.parse.quote(query)}", name, force=force)
                    break
                except fetch.OfflineError:
                    raise
                except Exception as exc:  # this instance is unreachable or overloaded: try the next
                    print(f"      {base} failed ({exc})")
                    last = exc
            else:
                raise last

    def process(self):
        manifest = fetch.read_manifest(self.id)
        docs = {name: json.loads((self.raw_dir / name).read_text(encoding="utf-8")) for name in QUERIES}
        meta = {
            name: {"osm_base": doc.get("osm3s", {}).get("timestamp_osm_base"),
                   "instance": manifest.get(name, {}).get("url", "").split("?", 1)[0] or None}
            for name, doc in docs.items()
        }
        motorways = _lines(docs["motorways.json"], ("ref", "name"))
        rail = _lines(docs["rail_main.json"], ("name", "highspeed"))
        plants = plants_of(docs["power_plants.json"])
        bases = sorted({m["osm_base"] for m in meta.values() if m["osm_base"]})
        print(f"    {len(motorways)} motorway ways, {len(rail)} main-line rail ways, {len(plants)} power plants; "
              f"data as of {', '.join(bases)}")
        return {
            "vintage": f"OpenStreetMap, dati al {bases[-1][:10]}" if bases else "OpenStreetMap",
            "_files": list(QUERIES),
            "queries": meta,
            "motorways": motorways,
            "rail": rail,
            "plants": plants,
        }
