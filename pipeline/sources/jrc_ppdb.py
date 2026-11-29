"""JRC Open Power Plants Database (JRC-PPDB-OPEN, version 1.0): a cross-check for the OpenStreetMap power plants.

The European Commission's Joint Research Centre database of power plants in Europe, with every generating unit's
capacity, fuel, position and status, as of 2019. It is never shown on the map: the resources builder's check()
compares, per fuel, the plants of at least 10 MW each database has inside the two regions and how many match by
proximity. It is old (2019) and still lists plants that have since closed or changed fuel (survey, docs/FONTI.md
F16), which is why it is not the main source.

The zip holds the units table; units are summed into plants by the plant id (`eic_g` units share an `eic_p`).
"""

from __future__ import annotations

import csv
import io
import zipfile

from ..core import fetch
from ..core.region import LAT, LON
from ..core.source import Source, SourceInfo

URL = "https://zenodo.org/api/records/3574566/files/JRC-PPDB-OPEN.ver1.0.zip/content"
FILE = "JRC-PPDB-OPEN.ver1.0.zip"
SHA256 = "3eb7cec2c6960ae4aeff2614cd8cf732cf39ef94eb1b64f9e0af97573fd38e65"  # the survey's download (FONTI.md F16)


UNITS = "JRC_OPEN_UNITS.csv"
# JRC fuel (type_g) -> the resources.json type ids; anything else is "other".
FUEL = {
    "Hydro Water Reservoir": "hydro", "Hydro Run-of-river and poundage": "hydro",
    "Hydro Pumped Storage": "pumped_storage",
    "Fossil Gas": "gas_plant", "Fossil gas": "gas_plant", "Fossil Coal-derived gas": "gas_plant",
    "Fossil Hard coal": "coal_plant", "Fossil Hard Coal": "coal_plant", "Fossil Brown coal/Lignite": "coal_plant",
    "Fossil Oil": "oil_plant", "Nuclear": "nuclear", "Solar": "solar", "Wind Onshore": "wind", "Wind Offshore": "wind",
    "Geothermal": "geothermal", "Biomass": "biomass", "Waste": "waste",
}
CLOSED = {"DECOMMISSIONED"}  # status_g (case-insensitive) of units left out


def _float(text: str):
    try:
        return float((text or "").strip())
    except ValueError:
        return None


def plants_of(text: str) -> list[dict]:
    """Units summed into plants (by eic_p) inside the map window, leaving out decommissioned units.

    A plant's fuel is the type of its largest capacity; its position is that of its first unit with coordinates."""
    plants: dict[str, dict] = {}
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        if (r.get("status_g") or "").strip().upper() in CLOSED:
            continue
        lat, lon, mw = _float(r.get("lat")), _float(r.get("lon")), _float(r.get("capacity_g"))
        if lat is None or lon is None or not (LON[0] <= lon <= LON[1] and LAT[0] <= lat <= LAT[1]):
            continue
        p = plants.setdefault(r["eic_p"], {"id": r["eic_p"], "name": (r.get("name_p") or "").strip(), "lon": lon,
                                           "lat": lat, "country": r.get("country"), "by_type": {}, "units": 0})
        t = FUEL.get((r.get("type_g") or "").strip(), "other")
        p["by_type"][t] = p["by_type"].get(t, 0.0) + (mw or 0.0)
        p["units"] += 1
    out = []
    for p in plants.values():
        p["mw"] = round(sum(p["by_type"].values()), 1)
        p["type"] = max(p["by_type"], key=lambda t: (p["by_type"][t], t))
        out.append(p)
    return sorted(out, key=lambda p: p["id"])


class JrcPpdb(Source):
    info = SourceInfo(
        id="jrc_ppdb",
        title="JRC Open Power Plants Database (JRC-PPDB-OPEN 1.0)",
        publisher="Commissione europea, Centro comune di ricerca (JRC)",
        homepage="https://doi.org/10.5281/zenodo.3574566",
        license="CC BY 4.0. Fonte: Commissione europea, JRC, JRC Open Power Plants Database (JRC-PPDB-OPEN), 2019",
        description="Banca dati europea delle centrali elettriche, con potenza, combustibile e posizione di ogni "
        "gruppo, aggiornata al 2019. Usata solo come riscontro delle centrali di OpenStreetMap: i suoi numeri non "
        "compaiono sulla mappa.",
        used_for=["Riscontro delle centrali elettriche (solo nei controlli)"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        sha = fetch.read_manifest(self.id).get(FILE, {}).get("sha256")
        if sha != SHA256:
            print(f"    ! {FILE} sha256 {sha} differs from the survey's {SHA256}")
        with zipfile.ZipFile(self.raw_dir / FILE) as z:
            plants = plants_of(z.read(UNITS).decode("utf-8"))
        print(f"    {len(plants)} plants in the map window (units in service, summed by plant), "
              f"{sum(p['mw'] >= 10 for p in plants)} of at least 10 MW")
        return {"vintage": "JRC-PPDB-OPEN 1.0 (dati 2019)", "_files": [FILE], "plants": plants}
