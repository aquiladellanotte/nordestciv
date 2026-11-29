"""Copernicus DEM GLO-90: one GeoTIFF per square degree.

Raster sources keep their tiles in data/raw and put only the tile index in the interim: the world builder reads
the tiles with core.tiff (see docs/DATA_CONTRACTS.md, "Pipeline conventions").
"""

from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo
from ..core.tiff import Tiff

BASE = "https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com"


def tile_name(lat: int, lon: int) -> str:
    """Tile whose south-west corner is (lat, lon), northern and eastern hemisphere."""
    return f"Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM"


TILES = [(lat, lon) for lat in range(LAT[0], LAT[1]) for lon in range(LON[0], LON[1])]


class CopernicusDem(Source):
    info = SourceInfo(
        id="copernicus_dem",
        title="Copernicus DEM GLO-90 (versione 2021)",
        publisher="Agenzia spaziale europea (ESA) / Copernicus; distribuito dal registro AWS Open Data",
        homepage="https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM",
        # The credit line is the one the licence prescribes, word for word: it stays in English.
        license="Licenza Copernicus gratuita. «Produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus "
        "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved»",
        description="Un modello digitale della superficie su una griglia di 3 secondi d'arco (qui circa 90 m in "
        "direzione nord-sud e 65 m in direzione est-ovest): le quote comprendono edifici e chiome degli alberi; mare e "
        "laguna sono a 0. Quota e rilievo di ogni esagono vengono da tutti i punti che vi cadono (circa 1.000).",
        used_for=["Quota", "Rilievo (colline, montagne, alta montagna)", "Distinguere i laghi dal mare"],
    )

    def fetch(self, force=False):
        for lat, lon in TILES:
            name = tile_name(lat, lon)
            self.download(f"{BASE}/{name}/{name}.tif", f"{name}.tif", force=force, expect_binary=True)

    def process(self):
        tiles = []
        for lat, lon in TILES:
            file = f"{tile_name(lat, lon)}.tif"
            with Tiff(self.raw_dir / file) as t:
                lv = t.levels[0]
                tiles.append({"file": file, "lat": lat, "lon": lon, "width": lv.width, "height": lv.height})
        return {
            "vintage": "Copernicus DEM GLO-90, versione 2021",
            "_files": [t["file"] for t in tiles],
            "tiles": tiles,
        }
