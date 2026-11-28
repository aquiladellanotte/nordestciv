"""ISTAT ASIA local units (F06): persons employed in the local units of firms, by municipality and ATECO 2007 group.

One SDMX call answers for every municipality of Italy and for Italy as a whole (REF_AREA "IT"), so location
quotients can be computed from a single file. Persons employed are counted where they work (annual average), in
firms only: no agriculture (A), public administration (O), division 94, households (T) or extraterritorial bodies (U).
Combinations missing from the answer are zeros; nothing is suppressed.
"""

from __future__ import annotations

import re
from collections import Counter

from ..core.source import Source, SourceInfo
from ._istat_util import check_constant, in_regions, sdmx_download, sdmx_records

YEAR = 2024
FLOW = "IT1,183_285_DF_DICA_ASIAULP_3,1.0"
QUERY = f"{FLOW}/A..LUEMPDAA..TOTAL?startPeriod={YEAR}&endPeriod={YEAR}"
FILE = f"asia_ul_addetti_ateco3_{YEAR}.csv"
FIXED = {"FREQ": "A", "DATA_TYPE": "LUEMPDAA", "PERS_EMPL_SIZE_CLASS": "TOTAL", "TIME_PERIOD": str(YEAR)}
TOTAL_CODE = "0010"  # all covered activities


def classify(code: str) -> str | None:
    """Which level of ATECO 2007 an activity code is, from its form: "total", "sections" (one letter),
    "divisions" (2 digits), "groups" (3 digits); None for a code that fits none of these."""
    if code == TOTAL_CODE:
        return "total"
    if re.fullmatch(r"[A-Z]", code):
        return "sections"
    if re.fullmatch(r"\d{2}", code):
        return "divisions"
    if re.fullmatch(r"\d{3}", code):
        return "groups"
    return None


def _empty() -> dict:
    return {"total": None, "sections": {}, "divisions": {}, "groups": {}}


def parse_asia(records, keep=in_regions) -> tuple[dict, dict, int, Counter]:
    """(municipalities kept, Italy, number of municipalities in the file, unclassified codes with row counts).

    `records` are SDMX-CSV rows; a municipality is a 6-digit REF_AREA, kept when keep(code) is true.
    Other areas (regions, provinces, size classes of municipality) are ignored.
    """
    comuni: dict[str, dict] = {}
    italy = _empty()
    seen: set[str] = set()
    unclassified: Counter = Counter()
    for rec in records:
        check_constant(rec, FIXED, FILE)
        area, code = rec["REF_AREA"], rec["ECON_ACTIVITY_NACE_2007"]
        is_comune = len(area) == 6 and area.isdigit()
        if area == "IT":
            target = italy
        elif is_comune:
            seen.add(area)
            if not keep(area):
                continue
            target = comuni.setdefault(area, _empty())
        else:
            continue
        level = classify(code)
        if level is None:
            unclassified[code] += 1
            continue
        value = round(float(rec["OBS_VALUE"]), 2)
        if level == "total":
            if target["total"] is not None:
                raise ValueError(f"{FILE}: two totals for {area}")
            target["total"] = value
        else:
            if code in target[level]:
                raise ValueError(f"{FILE}: two values for {area} {code}")
            target[level][code] = value
    return comuni, italy, len(seen), unclassified


class IstatAsia(Source):
    info = SourceInfo(
        id="istat_asia",
        title=f"Addetti delle unità locali delle imprese per comune e gruppo Ateco 2007, anno {YEAR}",
        publisher="Istat",
        homepage="https://esploradati.istat.it/",
        license="CC BY 4.0. Fonte: Istat, Registro statistico delle unità locali (ASIA UL); elaborazione propria",
        description=f"Addetti (media annua) delle unità locali delle imprese nel {YEAR}, per comune e per gruppo, "
        "divisione e sezione Ateco 2007, per tutti i comuni d'Italia e per l'Italia intera (IstatData, flusso "
        f"{FLOW}). Contati nel luogo di lavoro. Esclusi agricoltura, pubblica amministrazione, organizzazioni "
        "associative (divisione 94), famiglie e organismi extraterritoriali.",
        used_for=["Rese di Produzione, Scienza e Cultura", "Distretti (quoziente di localizzazione)",
                  "Lente: quota di addetti nella manifattura"],
    )

    def fetch(self, force=False):
        sdmx_download(self, QUERY, FILE, force=force)

    def process(self):
        comuni, italy, n_italy, unclassified = parse_asia(sdmx_records(self.raw_dir / FILE))
        if unclassified:
            print(f"    ! activity codes of no known ATECO level, ignored: {dict(unclassified)}")
        missing_total = sorted(c for c, v in comuni.items() if v["total"] is None)
        if italy["total"] is None or missing_total:
            raise ValueError(f"{FILE}: no total for Italy or for {missing_total[:5]}")
        print(f"    {n_italy} municipalities in Italy, {len(comuni)} in the regions; Italy total {italy['total']:,}")
        return {
            "vintage": f"ASIA unità locali {YEAR}",
            "_files": [FILE],
            "year": YEAR,
            "comuni": dict(sorted(comuni.items())),
            "italy": italy,
        }
