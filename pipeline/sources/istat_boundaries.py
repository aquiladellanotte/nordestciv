"""ISTAT administrative boundaries (generalised version): municipalities, provinces and regions of the mapped regions,
plus **(fork)** the outlines and names of the other Italian regions that reach into the map window (`neighbours`), for
the labels of the fog. The file is national: nothing more is downloaded for them.
"""

import zipfile

from ..core.geo import TransverseMercator, read_dbf, read_shp_polygons
from ..core.region import BOUNDARY_YEAR, LAT, LON, REGIONS
from ..core.source import Source, SourceInfo

STAMP = f"0101{BOUNDARY_YEAR}"
FILE = f"Limiti{STAMP}_g.zip"
URL = f"https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/{BOUNDARY_YEAR}/{FILE}"
LAYERS = {"comuni": f"Com{STAMP}_g", "provinces": f"ProvCM{STAMP}_g", "regions": f"Reg{STAMP}_g"}


def window_utm() -> tuple[float, float, float, float]:
    """UTM 32N km bounding box (x0, y0, x1, y1) of the whole-degree window of core.region (its edges, sampled)."""
    tm = TransverseMercator()
    steps = 40
    edge = [(LON[0] + (LON[1] - LON[0]) * k / steps, lat) for k in range(steps + 1) for lat in LAT]
    edge += [(lon, LAT[0] + (LAT[1] - LAT[0]) * k / steps) for k in range(steps + 1) for lon in LON]
    pts = [tm(lon, lat) for lon, lat in edge]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


class IstatBoundaries(Source):
    info = SourceInfo(
        id="istat_boundaries",
        title=f"Confini delle unità amministrative a fini statistici al 1° gennaio {BOUNDARY_YEAR} (versione generalizzata)",
        publisher="Istat",
        homepage="https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/",
        license="CC BY 4.0. Fonte: Istat, confini delle unità amministrative a fini statistici; elaborazione propria",
        description="Confini generalizzati di comuni, province e regioni, in proiezione UTM fuso 32N (WGS84). Servono a "
        "decidere a quale provincia e a quale comune appartiene ogni esagono. I confini comprendono le acque interne "
        "(la laguna di Venezia, la sponda veneta del lago di Garda): l'acqua si decide dall'uso del suolo, non da "
        "questi confini. Delle altre regioni italiane che entrano nel riquadro della mappa si tengono confine e nome.",
        used_for=["Confini delle province", "Comune di ogni esagono per le lenti",
                  "Quali esagoni stanno dentro le due regioni", "Nomi delle regioni confinanti sulla nebbia"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def _read(self, z: zipfile.ZipFile, layer: str, mapped: bool = True):
        """(attributes, rings in UTM km) for the records of one layer that lie in the mapped regions (or, with
        `mapped=False`, in the other regions)."""
        stem = f"{LAYERS[layer]}/{LAYERS[layer]}_WGS84"
        shapes = read_shp_polygons(z.read(stem + ".shp"))
        for rec, rings in zip(read_dbf(z.read(stem + ".dbf")), shapes, strict=True):
            if (rec["COD_REG"].zfill(2) in REGIONS) == mapped:
                yield rec, [[(round(x / 1000, 3), round(y / 1000, 3)) for x, y in ring] for ring in rings]

    def _neighbours(self, z: zipfile.ZipFile) -> list[dict]:
        """The other regions with an outline vertex inside the map's whole-degree window, with only such rings."""
        x0, y0, x1, y1 = window_utm()
        out = []
        for r, rings in self._read(z, "regions", mapped=False):
            near = [ring for ring in rings if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in ring)]
            if near:
                out.append({"code": r["COD_REG"].zfill(2), "name": r["DEN_REG"], "rings": near})
        return sorted(out, key=lambda r: r["code"])

    def process(self):
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            regions = [
                {"code": r["COD_REG"].zfill(2), "name": r["DEN_REG"], "rings": rings} for r, rings in self._read(z, "regions")
            ]
            # A metropolitan city (Venezia) has its name in DEN_UTS and "-" in DEN_PROV; COD_PROV is the prefix of
            # the municipality codes for every province.
            provinces = [
                {"code": r["COD_PROV"].zfill(3), "uts": r["COD_UTS"].zfill(3), "abbr": r["SIGLA"], "name": r["DEN_UTS"],
                 "kind": r["TIPO_UTS"], "region": r["COD_REG"].zfill(2), "rings": rings}
                for r, rings in self._read(z, "provinces")
            ]
            neighbours = self._neighbours(z)
            comuni = [
                {"pro_com": r["PRO_COM_T"], "name": r["COMUNE"], "name_other": r["COMUNE_A"] or None,
                 "province": r["COD_PROV"].zfill(3), "region": r["COD_REG"].zfill(2), "rings": rings}
                for r, rings in self._read(z, "comuni")
            ]
        return {
            "vintage": f"Confini al 1° gennaio {BOUNDARY_YEAR}",
            "_files": [FILE],
            "crs": "EPSG:32632, km",
            "regions": sorted(regions, key=lambda r: r["code"]),
            "provinces": sorted(provinces, key=lambda p: p["code"]),
            "comuni": sorted(comuni, key=lambda c: c["pro_com"]),
            "neighbours": neighbours,
        }
