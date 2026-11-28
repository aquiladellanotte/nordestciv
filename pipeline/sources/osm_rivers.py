"""OpenStreetMap river relations inside the map window, through the Overpass API.

Overpass instances are tried in order; the manifest records which one answered. The data is live (no versions):
the interim keeps the timestamp of the OpenStreetMap data the instance served.
"""

import json
import urllib.parse

from ..core import fetch
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

INSTANCES = [
    "https://overpass-api.de/api/interpreter",  # the main public instance
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",  # VK Maps mirror (listed on the OSM wiki)
]
QUERY = (
    "[out:json][timeout:180];"
    f'relation["waterway"="river"]({LAT[0]},{LON[0]},{LAT[1]},{LON[1]});'
    "out geom;"
)
FILE = "river_relations.json"
MAIN_ROLES = {"main_stream", ""}  # side streams, anabranches, distributaries and tributaries are left out


class OsmRivers(Source):
    info = SourceInfo(
        id="osm_rivers",
        title="OpenStreetMap: river relations (waterway=river)",
        publisher="OpenStreetMap contributors, via the Overpass API",
        homepage="https://www.openstreetmap.org/copyright",
        license="ODbL 1.0. © OpenStreetMap contributors (https://www.openstreetmap.org/copyright). Derived files stay "
        "under ODbL",
        description="The main stream of every river mapped as a relation inside the map window. Natural Earth, which "
        "the original map used, lacks the Brenta, the Isarco and the Tagliamento.",
        used_for=["Rivers on the map"],
    )

    def fetch(self, force=False):
        last = None
        for base in INSTANCES:
            try:
                self.download(f"{base}?data={urllib.parse.quote(QUERY)}", FILE, force=force)
                return
            except fetch.OfflineError:
                raise
            except Exception as exc:  # this instance is unreachable or overloaded: try the next
                print(f"      {base} failed ({exc})")
                last = exc
        raise last

    def process(self):
        doc = json.loads((self.raw_dir / FILE).read_text(encoding="utf-8"))
        rivers = []
        for el in doc["elements"]:
            tags = el.get("tags", {})
            lines = [
                [(round(p["lon"], 5), round(p["lat"], 5)) for p in m["geometry"]]
                for m in el.get("members", [])
                if m["type"] == "way" and m.get("role", "") in MAIN_ROLES and m.get("geometry")
            ]
            if lines:
                rivers.append({
                    "id": el["id"], "name": tags.get("name:it") or tags.get("name"), "name_osm": tags.get("name"),
                    "name_de": tags.get("name:de"), "wikidata": tags.get("wikidata"),
                    "destination": tags.get("destination"), "lines": lines,
                })
        base = doc.get("osm3s", {}).get("timestamp_osm_base")
        return {
            "vintage": f"OpenStreetMap, data as of {base}",
            "_files": [FILE],
            "osm_base": base,
            "rivers": sorted(rivers, key=lambda r: r["id"]),
        }
