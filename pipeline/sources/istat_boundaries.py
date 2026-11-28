"""ISTAT administrative boundaries (generalised version): municipalities, provinces and regions of the mapped regions."""

import zipfile

from ..core.geo import read_dbf, read_shp_polygons
from ..core.region import BOUNDARY_YEAR, REGIONS
from ..core.source import Source, SourceInfo

STAMP = f"0101{BOUNDARY_YEAR}"
FILE = f"Limiti{STAMP}_g.zip"
URL = f"https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/{BOUNDARY_YEAR}/{FILE}"
LAYERS = {"comuni": f"Com{STAMP}_g", "provinces": f"ProvCM{STAMP}_g", "regions": f"Reg{STAMP}_g"}


class IstatBoundaries(Source):
    info = SourceInfo(
        id="istat_boundaries",
        title=f"Confini delle unità amministrative a fini statistici al 1° gennaio {BOUNDARY_YEAR} (versione generalizzata)",
        publisher="Istat",
        homepage="https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/",
        license="CC BY 4.0. Fonte: Istat, confini delle unità amministrative a fini statistici; elaborazione propria",
        description="Generalised outlines of municipalities, provinces and regions, in UTM zone 32N (WGS84). Used to "
        "decide which province and municipality each hex belongs to. The outlines include inland water (the Venice "
        "lagoon, the Veneto shore of Lake Garda): water is decided from land cover, not from these outlines.",
        used_for=["Province borders", "Municipality lookup for lenses", "Which hexes are inside the two regions"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def _read(self, z: zipfile.ZipFile, layer: str):
        """(attributes, rings in UTM km) for the records of one layer that lie in the mapped regions."""
        stem = f"{LAYERS[layer]}/{LAYERS[layer]}_WGS84"
        shapes = read_shp_polygons(z.read(stem + ".shp"))
        for rec, rings in zip(read_dbf(z.read(stem + ".dbf")), shapes, strict=True):
            if rec["COD_REG"].zfill(2) in REGIONS:
                yield rec, [[(round(x / 1000, 3), round(y / 1000, 3)) for x, y in ring] for ring in rings]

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
        }
