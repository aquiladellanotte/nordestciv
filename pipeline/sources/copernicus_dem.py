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
        title="Copernicus DEM GLO-90 (2021 release)",
        publisher="European Space Agency / Copernicus; hosted on the AWS Open Data Registry",
        homepage="https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM",
        license="Free Copernicus licence. Produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus "
        "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
        description="A digital surface model on a 3 arc-second grid (about 90 m north-south, 65 m east-west here): "
        "heights include buildings and tree canopy; sea and lagoon are 0. Each hex's elevation and relief come from "
        "all the samples inside it (about 1,000).",
        used_for=["Elevation", "Relief (hills, mountains, peaks)", "Telling lakes from sea"],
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
            "vintage": "Copernicus DEM GLO-90, 2021 release",
            "_files": [t["file"] for t in tiles],
            "tiles": tiles,
        }
