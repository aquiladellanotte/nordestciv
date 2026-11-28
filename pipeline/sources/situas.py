"""Situas (ISTAT): official names, codes and surface areas of municipalities, provinces and regions.

The portal's reports are served as JSON without authentication. Keys with a null value are left out of a record.
The files are generated on request, so their checksum changes between downloads even when the data does not.
"""

import json

from ..core.region import BOUNDARY_YEAR, REGIONS
from ..core.source import Source, SourceInfo

DATE = f"01/01/{BOUNDARY_YEAR}"
BASE = "https://situas-servizi.istat.it/publish/reportspooljson"
# report id -> (file stem, what it is)
REPORTS = {
    61: ("comuni_names", "Elenco dei codici e delle denominazioni delle unità territoriali"),
    74: ("comuni_size", "Comuni - Dimensione"),
    63: ("provinces_size", "Province/Uts - Dimensione"),
    66: ("regions_size", "Regione - Dimensione"),
}


def _file(stem: str) -> str:
    return f"{stem}_{BOUNDARY_YEAR}0101.json"


class Situas(Source):
    info = SourceInfo(
        id="situas",
        title="Situas: codici, denominazioni e superfici delle unità territoriali",
        publisher="Istat",
        homepage="https://situas.istat.it/web/",
        license="CC BY 4.0. Fonte: Istat, Sistema informativo territoriale delle unità amministrative e statistiche "
        "(Situas); elaborazione propria",
        description=f"Official municipality names (Italian and other language), province codes and surface areas "
        f"in km², at the administrative geography of {DATE}.",
        used_for=["Official surface areas (density, map checks)", "Bilingual municipality names"],
    )

    def fetch(self, force=False):
        for pfun, (stem, _) in REPORTS.items():
            self.download(f"{BASE}?pfun={pfun}&pdata={DATE}", _file(stem), force=force)

    def _rows(self, stem: str) -> list[dict]:
        rows = json.loads((self.raw_dir / _file(stem)).read_text(encoding="utf-8"))["resultset"]
        return [r for r in rows if str(r.get("COD_REG", "")).zfill(2) in REGIONS]

    def process(self):
        size = {r["PRO_COM_T"]: r for r in self._rows("comuni_size")}
        comuni = {}
        for r in self._rows("comuni_names"):
            s = size.get(r["PRO_COM_T"], {})
            comuni[r["PRO_COM_T"]] = {
                "name": r["COMUNE"], "name_it": r.get("COMUNE_IT"), "name_other": r.get("COMUNE_A"),
                "uts": str(r["COD_UTS"]).zfill(3), "abbr": r.get("SIGLA_AUTOMOBILISTICA"),
                "area_km2": s.get("AREA_KMQ"),
            }
        provinces = {str(r["COD_UTS"]).zfill(3): {"name": r.get("DEN_UTS"), "area_km2": r.get("AREA_KMQ"), "comuni": r.get("N_COM")}
                     for r in self._rows("provinces_size")}
        regions = {str(r["COD_REG"]).zfill(2): {"name": r.get("DEN_REG"), "area_km2": r.get("AREA_KMQ"), "comuni": r.get("N_COM")}
                   for r in self._rows("regions_size")}
        return {
            "vintage": f"Situas, unità territoriali al {DATE}",
            "_files": [_file(stem) for stem, _ in REPORTS.values()],
            "comuni": comuni,
            "provinces": provinces,
            "regions": regions,
        }
