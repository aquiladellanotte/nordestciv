"""ISTAT permanent census (F07): employed residents aged 15+ by sector of activity, by municipality, 2021.

Six sector classes only, counted where people live; 2021 is the only year published at this detail. The SDMX answer
omits a sector row where a municipality has nobody in that sector: such a gap is read as zero only when the sectors
that are present add up exactly to the municipality's total, otherwise the sector stays absent.
"""

from __future__ import annotations

from ..core.source import Source, SourceInfo
from ._istat_util import check_constant, in_regions, sdmx_download, sdmx_records

YEAR = 2021
FLOW = "IT1,DF_DCSS_EMPLP_2_COM,1.0"
QUERY = f"{FLOW}/A...T..."
FILE = f"occupati_settore_comuni_{YEAR}.csv"
FIXED = {"FREQ": "A", "INDICATOR": "EMPLP", "GENDER": "T", "AGE_CLASS": "Y_GE15", "EMPLOYMENT_STATUS": "99",
         "TIME_PERIOD": str(YEAR)}
TOTAL_CODE = "0010"
SECTORS = {
    "A": "Agricoltura, silvicoltura e pesca",
    "0011": "Industria (sezioni B–F): estrazione, manifattura, energia, costruzioni insieme",
    "0026": "Commercio, alberghi e ristoranti (G, I)",
    "0091": "Trasporti, informazione e comunicazione (H, J)",
    "0092": "Finanza, immobiliare, attività professionali e servizi alle imprese (K–N)",
    "0093": "Altre attività (O–U): pubblica amministrazione, istruzione, sanità, arte, altri servizi",
}


def _int(text: str) -> int:
    value = float(text)
    if value != int(value):
        raise ValueError(f"{FILE}: non-integer count {text!r}")
    return int(value)


def parse_census(records, keep=in_regions) -> dict[str, dict[str, int]]:
    """{municipality code: {"total": n, sector code: n, ...}} as published (missing sectors left out)."""
    comuni: dict[str, dict[str, int]] = {}
    for rec in records:
        check_constant(rec, FIXED, FILE)
        area, code = rec["REF_AREA"], rec["BRANCH_ECON_ACT"]
        if not keep(area):
            continue
        if code != TOTAL_CODE and code not in SECTORS:
            raise ValueError(f"{FILE}: unknown sector {code!r}")
        key = "total" if code == TOTAL_CODE else code
        row = comuni.setdefault(area, {})
        if key in row:
            raise ValueError(f"{FILE}: two values for {area} {code}")
        row[key] = _int(rec["OBS_VALUE"])
    return comuni


def fill_missing_sectors(comuni: dict[str, dict[str, int]]) -> tuple[list[str], list[str]]:
    """Write 0 for the missing sectors of a municipality whose present sectors sum exactly to its total.

    Returns (municipalities filled with zeros, municipalities left with gaps: no total, or sectors not adding up).
    """
    filled, gaps = [], []
    for code, row in sorted(comuni.items()):
        missing = [s for s in SECTORS if s not in row]
        if not missing:
            continue
        if row.get("total") is not None and sum(row[s] for s in SECTORS if s in row) == row["total"]:
            row.update({s: 0 for s in missing})
            filled.append(code)
        else:
            gaps.append(code)
    return filled, gaps


class IstatCensusJobs(Source):
    info = SourceInfo(
        id="istat_census_jobs",
        title=f"Censimento permanente della popolazione: occupati per settore di attività economica, comuni, {YEAR}",
        publisher="Istat",
        homepage="https://esploradati.istat.it/",
        license="CC BY 4.0. Fonte: Istat, Censimento permanente della popolazione e delle abitazioni; "
        "elaborazione propria",
        description=f"Occupati residenti di 15 anni e più, per comune di residenza e per sei classi di settore di "
        f"attività economica, censimento {YEAR} (IstatData, flusso {FLOW}). Contati dove vivono, non dove lavorano. "
        "Un settore assente dalla risposta vale zero solo se gli altri settori sommano esattamente al totale.",
        used_for=["Resa di Cibo (occupati residenti in agricoltura)"],
    )

    def fetch(self, force=False):
        sdmx_download(self, QUERY, FILE, force=force)

    def process(self):
        comuni = parse_census(sdmx_records(self.raw_dir / FILE))
        no_total = sorted(c for c, r in comuni.items() if "total" not in r)
        if no_total:
            raise ValueError(f"{FILE}: no total for {no_total[:5]}")
        filled, gaps = fill_missing_sectors(comuni)
        print(f"    {len(comuni)} municipalities; missing sectors set to 0 (sectors add up to the total): "
              f"{filled or 'none'}; left with gaps: {gaps or 'none'}")
        return {
            "vintage": f"Censimento permanente {YEAR}",
            "_files": [FILE],
            "year": YEAR,
            "geography": f"confini {YEAR}",
            "sectors": dict(SECTORS),
            "comuni": dict(sorted(comuni.items())),
        }
