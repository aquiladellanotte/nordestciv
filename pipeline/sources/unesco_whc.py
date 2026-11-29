"""UNESCO World Heritage Centre: the official World Heritage List, in the XML export of the list.

whc.unesco.org answered curl from this network with a browser check (HTTP 403, "Just a moment…", 29 November 2026),
so the project owner downloaded the file with a browser and handed it over in data/manual/unesco_whc/. The source
asks the address once through download() and, only when that fails (or returns something that is not the list),
adopts the hand-delivered copy (Source.download_or_manual), recorded in the manifest as delivered by hand with its
address marked as presumed. On 29 November 2026 the pipeline's own request was answered (HTTP 200) with a file
byte-identical to the hand-delivered one, so the manifest holds an ordinary download.

Terms: the site's Syndication page (kept as a raw file) says that "Any republication, online or in any other form,
of any UNESCO/WHC data requires prior written authorization" and asks for the notice "Copyright © 1992 - [current
year] UNESCO/World Heritage Centre. All rights reserved." The licence field says so: publishing needs a decision.

Only three things are taken from the file: the site number (`id_number`), the year of inscription
(`date_inscribed`; `secondary_dates` lists extensions) and the coordinates (the site's own `latitude`/`longitude`
and the component points `geolocations/poi`), for a cross-check of the sites found through Wikidata. The file is
parsed with xml.etree as untrusted data; a row without a numeric id or year keeps null there.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from ..core.source import Source, SourceInfo

URL = "https://whc.unesco.org/en/list/xml/"  # the list's XML export
FILE = "whc-list.xml"
TERMS_URL = "https://whc.unesco.org/en/syndication/"  # the site's terms for its XML/RSS/KML/XLS feeds
TERMS_FILE = "syndication.html"
DELIVERED = "2026-11-29"
DELIVERED_BY = "delivered by the project owner, downloaded with a browser from whc.unesco.org"
NOTE = ("The exact page the file was downloaded from is not known; its root element matches the World Heritage "
        "List's XML export, so this address is presumed, not verified.")


def check_list(path: Path) -> int:
    """Number of sites in a World Heritage List XML export; ValueError for anything else (an HTML page, another
    document, a list without rows)."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"not well-formed XML ({exc})") from exc
    if root.tag != "query":
        raise ValueError(f"root element is {root.tag!r}, not 'query'")
    rows = root.findall("row")
    if not rows or not any(r.findtext("id_number") for r in rows):
        raise ValueError("no <row> with an id_number")
    return len(rows)


def _num(text: str | None) -> float | None:
    try:
        return float(text) if text is not None and text.strip() else None
    except ValueError:
        return None


def _int(text: str | None) -> int | None:
    t = (text or "").strip()
    return int(t) if t.isdigit() else None


def parse_list(root: ET.Element) -> list[dict]:
    """[{id, year, secondary, iso, lon, lat, points: [(lon, lat)]}] for every <row>, sorted by site number.
    `points` are the component points (`geolocations/poi`) and the site's own point, without repeats."""
    out = []
    for row in root.findall("row"):
        sid = (row.findtext("id_number") or "").strip()
        if not sid.isdigit():
            continue
        lon, lat = _num(row.findtext("longitude")), _num(row.findtext("latitude"))
        points = []
        for poi in row.iter("poi"):
            p = (_num(poi.findtext("longitude")), _num(poi.findtext("latitude")))
            if None not in p and p not in points:
                points.append(p)
        if lon is not None and lat is not None and (lon, lat) not in points:
            points.append((lon, lat))
        out.append({
            "id": sid, "year": _int(row.findtext("date_inscribed")),
            "secondary": [int(y) for y in (row.findtext("secondary_dates") or "").split(",") if y.strip().isdigit()],
            "iso": [c.strip() for c in (row.findtext("iso_code") or "").split(",") if c.strip()],
            "lon": lon, "lat": lat, "points": points,
        })
    out.sort(key=lambda s: int(s["id"]))
    return out


class UnescoWhc(Source):
    info = SourceInfo(
        id="unesco_whc",
        title="UNESCO, Lista del patrimonio mondiale (esportazione XML)",
        publisher="Centro del patrimonio mondiale dell'UNESCO (UNESCO World Heritage Centre)",
        homepage="https://whc.unesco.org/en/list/",
        license="Nessuna licenza aperta. La pagina «Syndication» del sito (letta il 29 novembre 2026) dice: «Any "
        "republication, online or in any other form, of any UNESCO/WHC data requires prior written authorization»: "
        "per pubblicare serve un'autorizzazione scritta. Credito richiesto: «Copyright © 1992 - [anno corrente] "
        "UNESCO/World Heritage Centre. All rights reserved.»",
        description="La lista ufficiale dei siti del patrimonio mondiale. Se ne prendono solo il numero del sito, "
        "l'anno di iscrizione e le coordinate (per un riscontro dei siti trovati in Wikidata). Il sito non risponde "
        "sempre alla pipeline: se la richiesta fallisce si usa la copia scaricata con il browser dal responsabile del "
        "progetto e consegnata a mano (il 29 novembre 2026), e il manifesto lo dice. Si conserva anche la pagina "
        "delle condizioni d'uso del sito.",
        used_for=["Solo riscontro, non ripubblicato: l'anno di iscrizione di Wikidata si mostra solo dove coincide con "
                  "questa lista, e i siti UNESCO trovati in Wikidata si confrontano con quelli della lista che hanno un "
                  "punto nelle due regioni. Nessun dato di questa lista è scritto nei file della mappa"],
    )

    def fetch(self, force=False):
        path = self.download_or_manual(URL, FILE, delivered=DELIVERED, delivered_by=DELIVERED_BY, note=NOTE,
                                       validate=check_list, force=force)
        print(f"      {check_list(path)} sites")
        self.download(TERMS_URL, TERMS_FILE, force=force)  # the terms the licence field quotes

    def process(self):
        sites = parse_list(ET.parse(self.raw_dir / FILE).getroot())
        print(f"    {len(sites)} World Heritage sites; {sum(1 for s in sites if 'it' in s['iso'])} with Italy")
        return {
            "vintage": "Centro del patrimonio mondiale dell'UNESCO, Lista del patrimonio mondiale, consultata il "
                       "29 novembre 2026 (solo riscontro, non ripubblicata)",
            "_files": [FILE, TERMS_FILE],
            "sites": sites,
        }
