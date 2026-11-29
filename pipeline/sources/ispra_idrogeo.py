"""ISPRA IdroGEO (F12): residents in landslide and flood hazard areas, by municipality.

One CSV generated on request by the IdroGEO platform for all 7,899 municipalities of Italy (the region filter of
the export does not work, so the two regions are picked here by the province prefix of the code). The file is made
afresh at every download, so its sha256 differs from the one recorded in docs/FONTI.md even when the data are the same.

The two indicators used, each with its own reference population (docs/FONTI.md, F12):

* landslides: `popfr_p3p4`, residents in areas of high and very high landslide hazard (P3 + P4, ISPRA mosaic 2024),
  out of the census 2021 residents `pop_res021`;
* floods: `pop_idr_p2`, residents in areas of medium flood hazard (P2, ISPRA mosaic 2020), out of the census
  **2011** residents `pop_res011`.

Reading pitfalls: `pro_com` is numeric without leading zeros (padded to 6 digits here); the geography is that of
2024 before the January 2024 mergers (845 municipalities in the two regions); `-1` means "not available" and becomes
null (the high flood scenario `pop_idr_p3` is -1 in every municipality of Bolzano, which is why it is not used).
"""

from __future__ import annotations

import csv
from typing import Iterable

from ..core.source import Source, SourceInfo
from ._istat_util import in_regions

URL = "https://idrogeo.isprambiente.it/api/pir/comuni/export?outputFormat=csv"
FILE = "pir_comuni.csv"
CITATIONS = (
    "ISPRA (2024) Pericolosità e indicatori di rischio frane – Piattaforma IdroGEO https://idrogeo.isprambiente.it",
    "ISPRA (2020) Pericolosità e indicatori di rischio alluvioni – Piattaforma IdroGEO https://idrogeo.isprambiente.it",
)
NOT_AVAILABLE = -1
COLUMNS = {  # interim key → CSV column
    "pop_2021": "pop_res021",
    "landslide_p3p4": "popfr_p3p4",
    "pop_2011": "pop_res011",
    "flood_p2": "pop_idr_p2",
}


def value(text: str, where: str, column: str) -> int | None:
    """A published count: None for -1 (not available) or an empty cell."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        v = float(text)
    except ValueError:
        raise ValueError(f"{where}: {column} is not a number: {text!r}") from None
    if v == NOT_AVAILABLE:
        return None
    if v < 0 or not v.is_integer():
        raise ValueError(f"{where}: {column} is not a count: {text!r}")
    return int(v)


def parse(lines: Iterable[str], keep=in_regions) -> dict[str, dict]:
    """{6-digit code: {"name", "pop_2021", "landslide_p3p4", "pop_2011", "flood_p2"}} (residents; None = n/a)."""
    reader = csv.DictReader(lines)
    missing = [c for c in ["pro_com", "comune", *COLUMNS.values()] if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"IdroGEO: columns {missing} not in the header")
    out: dict[str, dict] = {}
    for row in reader:
        raw = (row.get("pro_com") or "").strip()
        if not raw.isdigit():
            continue
        code = raw.zfill(6)
        if not keep(code):
            continue
        if code in out:
            raise ValueError(f"IdroGEO: municipality {code} listed twice")
        where = f"IdroGEO {code}"
        out[code] = {"name": row["comune"].strip(), **{k: value(row[c], where, c) for k, c in COLUMNS.items()}}
    return out


class IspraIdrogeo(Source):
    info = SourceInfo(
        id="ispra_idrogeo",
        title="IdroGEO, pericolosità e indicatori di rischio frane e alluvioni per comune",
        publisher="ISPRA",
        homepage="https://idrogeo.isprambiente.it/",
        license="CC BY 4.0. " + " — ".join(CITATIONS) + "; elaborazione propria",
        description="Residenti in aree a pericolosità da frana elevata e molto elevata (mosaicatura ISPRA 2024, su "
        "residenti del censimento 2021) e in aree a pericolosità idraulica media (mosaicatura ISPRA 2020, su "
        "residenti del censimento 2011), per comune. Il file è generato al momento della richiesta.",
        used_for=["Lente: popolazione in aree a pericolosità da frana",
                  "Lente: popolazione in aree a pericolosità da alluvione"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)

    def process(self):
        with open(self.raw_dir / FILE, encoding="utf-8-sig", newline="") as f:
            comuni = parse(f)
        n_na = {k: sum(1 for r in comuni.values() if r[k] is None) for k in COLUMNS}
        print(f"    {len(comuni)} municipalities of the regions; not available: {n_na}")
        return {
            "vintage": "IdroGEO: frane 2024, alluvioni 2020",
            "_files": [FILE],
            "geography": "confini 2024, prima delle fusioni del 22/01/2024 (845 comuni)",
            "citations": list(CITATIONS),
            "years": {"landslide_map": 2024, "landslide_population": 2021, "flood_map": 2020, "flood_population": 2011},
            "comuni": comuni,
        }
