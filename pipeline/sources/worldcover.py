"""ESA WorldCover 2021 (10 m land cover): one GeoTIFF per 3 x 3 degree tile.

Raster sources keep their tiles in data/raw and put only the tile index in the interim: the world builder reads
the tiles with core.tiff (see docs/DATA_CONTRACTS.md, "Pipeline conventions").
"""

from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo
from ..core.tiff import Tiff

YEAR, VERSION = 2021, "v200"
BASE = f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/{VERSION}/{YEAR}/map"
STEP = 3  # degrees per tile; names give the south-west corner


def tile_name(lat: int, lon: int) -> str:
    return f"ESA_WorldCover_10m_{YEAR}_{VERSION}_N{lat:02d}E{lon:03d}_Map"


TILES = [
    (lat, lon)
    for lat in range(LAT[0] // STEP * STEP, LAT[1], STEP)
    for lon in range(LON[0] // STEP * STEP, LON[1], STEP)
]

CLASSES = {
    10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up",
    60: "Bare / sparse vegetation", 70: "Snow and ice", 80: "Permanent water bodies", 90: "Herbaceous wetland",
    95: "Mangroves", 100: "Moss and lichen",
}
NODATA = 0  # open sea, or outside the product


class WorldCover(Source):
    info = SourceInfo(
        id="worldcover",
        title=f"ESA WorldCover 10 m {YEAR} {VERSION}",
        publisher="European Space Agency, WorldCover consortium; hosted on the AWS Open Data Registry",
        homepage="https://esa-worldcover.org/en/data-access",
        license=f"CC BY 4.0. © ESA WorldCover project {YEAR} / Contains modified Copernicus Sentinel data ({YEAR}) "
        "processed by ESA WorldCover consortium",
        description=f"Land cover in 11 classes on a 10 m grid, from Sentinel-1 and Sentinel-2 images of {YEAR}. Each "
        "hex's land cover and its land or water status come from all the pixels inside it (about 80,000). Open sea "
        "has no data in this product and is read as water.",
        used_for=["Hex land cover", "Forest / cropland / built-up shares", "Land vs. water (sea, lagoon, lakes)"],
    )

    def fetch(self, force=False):
        for lat, lon in TILES:
            name = tile_name(lat, lon)
            self.download(f"{BASE}/{name}.tif", f"{name}.tif", force=force, expect_binary=True)

    def process(self):
        tiles = []
        for lat, lon in TILES:
            file = f"{tile_name(lat, lon)}.tif"
            with Tiff(self.raw_dir / file) as t:
                tiles.append({"file": file, "lat": lat, "lon": lon,
                              "levels": [[lv.width, lv.height] for lv in t.levels]})
        return {
            "vintage": f"ESA WorldCover {YEAR} {VERSION}",
            "_files": [t["file"] for t in tiles],
            "classes": {str(k): v for k, v in CLASSES.items()},
            "nodata": NODATA,
            "tiles": tiles,
        }
