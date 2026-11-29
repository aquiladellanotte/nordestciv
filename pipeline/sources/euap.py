"""EUAP: the official list of Italian protected areas (Elenco ufficiale delle aree protette, 6th update, 2010), from
the WFS of the Ministry of the Environment's national geoportal, as GML 3.1.1.

The service answers on http only. It is flaky: during the survey 3 requests in 8 came back as HTTP 200 carrying an
OGC exception report instead of features, so every answer is parsed and checked before it is kept (a
`FeatureCollection` with features in it); a bad answer is discarded and asked again after a pause, a few times.
The BBOX filter of the service does not work: the whole of Italy is downloaded and filtered here.

Each area keeps its official code, name, type and decreed area (`superficie`, hectares). The layer has a second area
field, computed from the polygon, which disagrees with the decree (Dolomiti Bellunesi: 15,030 ha decreed, 31,011
computed): the decreed area is the official one and the one used. Polygons are given in latitude, longitude order
(EPSG:4326 axis order in GML 3); they are kept as (lon, lat) rings, outer and inner, rounded to 5 decimals, only for
the areas whose bounding box meets the map window.
"""

from __future__ import annotations

import time
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

from ..core import fetch
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

URL = ("http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/wfs/EUAP.map&service=WFS&version=1.1.0&request=GetFeature"
       "&typeName=SP.SITIPROTETTI.EUAP")
FILE = "euap.gml"
ATTEMPTS = 4  # the service recovers after a pause (docs/FONTI.md, F14)
PAUSE = 30  # seconds between attempts after an exception report
GML = "{http://www.opengis.net/gml}"
# EUAP area types (field `tipo`). Parks are the first two; their polygons are kept.
TYPES = {
    "PNZ": "Parco nazionale",
    "PNR": "Parco naturale regionale o provinciale",
    "RNS": "Riserva naturale statale",
    "RNR": "Riserva naturale regionale o provinciale",
    "MAR": "Area marina protetta",
    "GAPN": "Altra area protetta nazionale",
    "AANP": "Altra area naturale protetta",
}
PARK_TYPES = ("PNZ", "PNR")
DIGITS = 4  # decimals kept on polygon coordinates (about 10 m; a hex is 1.5 km across)


class WfsError(ValueError):
    """The WFS answered without a usable feature collection (an exception report, an empty or truncated body)."""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def check_wfs(path: Path) -> int:
    """Number of features in a WFS GetFeature answer; raises WfsError for an exception report, a document that is not
    a FeatureCollection, a collection without features, or XML that does not parse to the end."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise WfsError(f"not well-formed XML ({exc})") from exc
    name = _local(root.tag)
    if "Exception" in name:
        text = " ".join(t.strip() for t in root.itertext() if t.strip())
        raise WfsError(f"exception report: {text[:200]}")
    if name != "FeatureCollection":
        raise WfsError(f"root element is {name}, not FeatureCollection")
    n = sum(1 for el in root if _local(el.tag) in ("featureMember", "featureMembers") for _ in
            (el if _local(el.tag) == "featureMembers" else [el]))
    if not n:
        raise WfsError("feature collection without features")
    return n


def _ring(pos_list: str) -> list[tuple[float, float]]:
    """A GML posList in latitude, longitude order (EPSG:4326 in GML 3) -> [(lon, lat)], rounded to DIGITS, without
    repeated consecutive points."""
    v = [float(t) for t in pos_list.split()]
    if len(v) % 2:
        raise ValueError(f"posList with an odd number of values ({len(v)})")
    out: list[tuple[float, float]] = []
    for lat, lon in zip(v[0::2], v[1::2]):
        p = (round(lon, DIGITS), round(lat, DIGITS))
        if not out or out[-1] != p:
            out.append(p)
    return out


def _bbox(rings) -> list[float]:
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    return [min(xs), min(ys), max(xs), max(ys)]


def parse_features(root: ET.Element) -> list[dict]:
    """Every feature of an EUAP FeatureCollection: {code, name, type, scope, decreed_ha, computed_ha, act, manager,
    rings}. `rings`: every exterior and interior ring of every polygon, as [(lon, lat)] (holes are kept as rings: an
    even-odd point test, as core.geo.Shape does, leaves them out). An area of 0 or a missing one is null."""
    out = []
    for member in root:
        if _local(member.tag) != "featureMember":
            continue
        for feat in member:
            f = {_local(c.tag): (c.text or "").strip() for c in feat}
            rings = [_ring(pl.text or "") for pl in feat.iter(f"{GML}posList")]
            rings = [r for r in rings if len(r) >= 3]

            def area(key):
                try:
                    v = float(f.get(key) or "")
                except ValueError:
                    return None
                return v if v > 0 else None

            out.append({
                "code": f.get("codice_are") or None,
                "name": " ".join((f.get("nome_gazze") or "").split()) or None,
                "type": f.get("tipo") or None,
                "scope": f.get("naz_reg") or None,
                "decreed_ha": area("superficie"),
                "computed_ha": area("area_ha"),
                "act": " ".join((f.get("provvedime") or "").split()) or None,
                "manager": " ".join((f.get("ente_gesto") or "").split()) or None,
                "rings": rings,
            })
    return out


def in_window(bbox, lon=LON, lat=LAT) -> bool:
    return bbox[0] <= lon[1] and bbox[2] >= lon[0] and bbox[1] <= lat[1] and bbox[3] >= lat[0]


class Euap(Source):
    info = SourceInfo(
        id="euap",
        title="Elenco ufficiale delle aree protette (EUAP), VI aggiornamento 2010",
        publisher="Ministero dell'Ambiente e della Sicurezza Energetica, Geoportale Nazionale",
        homepage="http://www.pcn.minambiente.it/mattm/",
        license="CC BY 4.0. Fonte: Ministero dell'Ambiente e della Sicurezza Energetica, Geoportale Nazionale, "
        "Elenco ufficiale delle aree protette (EUAP), VI aggiornamento 2010",
        description="Le aree protette ufficiali d'Italia, con codice EUAP, nome, tipo (parco nazionale, parco naturale "
        "regionale o provinciale, riserva…), superficie da decreto e poligono, dal servizio WFS del Geoportale "
        "Nazionale. Si scarica tutta Italia (il filtro geografico del servizio non funziona) e si tengono le aree che "
        "toccano la mappa. L'elenco è fermo al 2010.",
        used_for=["Meraviglie: parchi nazionali e naturali, in ordine di superficie, con la terra protetta"],
    )

    def fetch(self, force=False):
        for n in range(1, ATTEMPTS + 1):
            try:
                features = check_wfs(self.download(URL, FILE, force=force or n > 1))
            except (WfsError, urllib.error.HTTPError) as exc:
                if isinstance(exc, urllib.error.HTTPError):
                    exc.close()
                    if exc.code != 403:  # the CDN in front of the service sometimes refuses a request for a while
                        raise
                self.discard(FILE)
                if n == ATTEMPTS:
                    raise
                print(f"      attempt {n}: {exc}; asking again in {PAUSE}s")
                time.sleep(PAUSE)
                continue
            print(f"      {features} features")
            return

    def process(self):
        root = ET.parse(self.raw_dir / FILE).getroot()
        feats = parse_features(root)
        areas = []
        for f in feats:
            if not f["rings"]:
                continue
            box = _bbox(f["rings"])
            if not in_window(box):
                continue
            park = f["type"] in PARK_TYPES
            areas.append({**f, "type_name": TYPES.get(f["type"]), "bbox": box, "rings": f["rings"] if park else None})
        areas.sort(key=lambda a: a["code"] or "")
        parks = [a for a in areas if a["rings"]]
        print(f"    {len(feats)} protected areas in Italy, {len(areas)} in the map window, {len(parks)} of them parks "
              f"({', '.join(a['code'] for a in parks)})")
        return {
            "vintage": "EUAP, VI aggiornamento (2010)",
            "_files": [FILE],
            "features_italy": len(feats),
            "types": TYPES,
            "areas": areas,
        }
