"""Natural Earth 1:10m admin-0 countries: the foreign countries in the map window, for the labels of the fog.

Only the countries other than Italy whose outline meets the whole-degree window of `core.region` are kept, with their
Italian name (`NAME_IT`) and their rings in lon/lat. Italian land is never decided here: the world builder takes the
two regions from the ISTAT boundaries, and the neighbouring Italian regions also come from ISTAT (`istat_boundaries`,
`neighbours`). The file is pinned to the natural-earth-vector release the original pinned (docs/FONTI.md, F23).
"""

from ..core.geo import bbox_intersects, geojson_rings, load_geojson
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

# Pinned to a release tag so the content (and sha256) cannot change under the same URL.
TAG = "v5.1.2"
BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{TAG}/geojson"
NAME = "ne_10m_admin_0_countries"
BBOX = (LON[0], LAT[0], LON[1], LAT[1])
HOME = "ITA"  # ADM0_A3 of the country whose regions come from ISTAT


class NaturalEarth(Source):
    info = SourceInfo(
        id="natural_earth",
        title="Natural Earth 1:10m, confini degli Stati (admin 0)",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Pubblico dominio. «Made with Natural Earth. Free vector and raster map data @ naturalearthdata.com»",
        description="I confini degli Stati alla scala 1:10m. Si tengono gli Stati diversi dall'Italia il cui confine "
        f"entra nel riquadro della mappa (10–14° E, 44–48° N), con il nome in italiano (campo NAME_IT). Il file è "
        f"quello della versione {TAG} di natural-earth-vector, la stessa fissata dalla mappa originale.",
        used_for=["Nomi dei Paesi confinanti sulla nebbia ai bordi della mappa"],
    )

    def _path(self) -> str:
        return f"{TAG}/{NAME}.geojson"

    def fetch(self, force=False):
        self.download(f"{BASE}/{NAME}.geojson", self._path(), force=force)

    def process(self):
        countries = []
        for f in load_geojson(self.raw_dir / self._path()):
            p = f["properties"]
            if p.get("ADM0_A3") == HOME:
                continue
            # A country crossing the window has vertices inside it; rings away from it (islands, far exclaves) go.
            rings = [r for r in geojson_rings(f["geometry"]) if bbox_intersects(r, BBOX)]
            if rings:
                countries.append({"code": p["ADM0_A3"], "name": p.get("NAME_IT") or None, "name_en": p.get("NAME"),
                                  "rings": rings})
        missing = [c["code"] for c in countries if not c["name"]]
        if missing:
            raise ValueError(f"{NAME}: no NAME_IT for {', '.join(missing)}")
        return {
            "vintage": f"Natural Earth {TAG} (1:10m)",
            "_files": [self._path()],
            "countries": sorted(countries, key=lambda c: c["code"]),
        }
