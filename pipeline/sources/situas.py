"""Situas (ISTAT): official names, codes and surface areas of municipalities, provinces and regions; composition and
classification of the 2021 local labour market areas (SLL); the crosswalk of municipality codes since 2018.

The portal's reports are served as JSON without authentication. Keys with a null value are left out of a record.
The files are generated on request, so their checksum changes between downloads even when the data does not.
"""

import json

from ..core.region import BOUNDARY_YEAR, REGIONS
from ..core.source import Source, SourceInfo

DATE = f"01/01/{BOUNDARY_YEAR}"
BASE = "https://situas-servizi.istat.it/publish/reportspooljson"
# report id -> (file stem, what it is); all asked at the geography of DATE
REPORTS = {
    61: ("comuni_names", "Elenco dei codici e delle denominazioni delle unità territoriali"),
    74: ("comuni_size", "Comuni - Dimensione"),
    63: ("provinces_size", "Province/Uts - Dimensione"),
    66: ("regions_size", "Regione - Dimensione"),
    408: ("sll_comuni", "Sistemi locali del lavoro 2021 - Composizione comunale"),
    444: ("sll_classes", "Sistemi locali del lavoro 2021 - Classificazione per specializzazione produttiva"),
}
# Report 99 maps the codes valid on one date to those valid on another. The first population year used (POSAS,
# 1 January 2019) has the municipal geography of 31 December 2018.
CROSSWALK_PFUN = 99
CROSSWALK_FROM = "31/12/2018"


def _file(stem: str) -> str:
    return f"{stem}_{BOUNDARY_YEAR}0101.json"


def _stamp(date: str) -> str:
    """'31/12/2018' -> '20181231'."""
    d, m, y = date.split("/")
    return f"{y}{m}{d}"


CROSSWALK_FILE = f"crosswalk_{_stamp(CROSSWALK_FROM)}_{BOUNDARY_YEAR}0101.json"


def _reg(value) -> str:
    return str(value if value is not None else "").zfill(2)


def sll_tables(composition: list[dict], classes: list[dict], regions=REGIONS) -> tuple[dict, dict]:
    """(sll, comune_sll) from the rows of reports 408 (composition) and 444 (classification).

    sll: every SLL with at least one member municipality in `regions`, with all its members (also those outside).
    comune_sll: municipality code -> SLL code, for the municipalities of `regions` only.
    """
    members: dict[str, list[str]] = {}
    head: dict[str, dict] = {}
    centre: dict[str, str] = {}
    comune_sll: dict[str, str] = {}
    for r in composition:
        code, com = r.get("COD_SLL"), r.get("PRO_COM_T")
        if code is None or com is None:
            continue
        members.setdefault(code, []).append(com)
        head.setdefault(code, r)
        if r.get("CC_SLL") in (1, "1"):
            if code in centre and centre[code] != com:
                raise ValueError(f"SLL {code} has two central municipalities: {centre[code]}, {com}")
            centre[code] = com
        if _reg(r.get("COD_REG_COM")) in regions:
            if com in comune_sll and comune_sll[com] != code:
                raise ValueError(f"municipality {com} is in two SLL: {comune_sll[com]}, {code}")
            comune_sll[com] = code
    cls = {r["COD_SLL"]: r for r in classes if r.get("COD_SLL") is not None}
    sll = {}
    for code in sorted(set(comune_sll.values())):
        h, c = head[code], cls.get(code, {})
        sll[code] = {
            "name": h.get("DEN_SLL"),
            "region": _reg(h.get("COD_REG_SLL")) if h.get("COD_REG_SLL") is not None else None,
            "centre": centre.get(code),
            "members": sorted(members[code]),
            "class": c.get("CLASSE_2021"), "class_name": c.get("CLASSE_2021_NAME"),
            "group": c.get("GRUPPO_2021"), "group_name": c.get("GRUPPO_2021_NAME"),
        }
    return sll, dict(sorted(comune_sll.items()))


def crosswalk_table(rows: list[dict], regions=REGIONS) -> dict[str, str]:
    """old code -> current code, from the rows of report 99, for the current codes in `regions`.

    Records without a start code (a municipality created from parts of others, not from whole ones) are skipped.
    Only whole-municipality mergers and renumberings can be carried by a code-to-code table: an old code that maps
    to two current codes (a split) raises ValueError.
    """
    out: dict[str, str] = {}
    for r in rows:
        old, new = r.get("PRO_COM_T_DT_IN"), r.get("PRO_COM_T_DT_FI")
        if old is None or new is None or _reg(r.get("COD_REG_DT_FI")) not in regions:
            continue
        if out.get(old, new) != new:
            raise ValueError(f"old municipality code {old} maps to two current codes: {out[old]}, {new}")
        out[old] = new
    return dict(sorted(out.items()))


class Situas(Source):
    info = SourceInfo(
        id="situas",
        title="Situas: codici, denominazioni, superfici, sistemi locali del lavoro e variazioni dei comuni",
        publisher="Istat",
        homepage="https://situas.istat.it/web/",
        license="CC BY 4.0. Fonte: Istat, Sistema informativo territoriale delle unità amministrative e statistiche "
        "(Situas); elaborazione propria",
        description=f"Nomi ufficiali dei comuni (in italiano e nell'altra lingua), codici delle province e superfici "
        f"in km² alla geografia amministrativa del {DATE}; composizione comunale e classe di specializzazione "
        f"produttiva dei sistemi locali del lavoro 2021; raccordo dei codici comunali dal {CROSSWALK_FROM} al {DATE} "
        f"(solo fusioni: i valori dei comuni fusi si sommano).",
        used_for=["Superfici ufficiali (densità, controlli della mappa)", "Nomi bilingui dei comuni",
                  "Città: sistemi locali del lavoro e loro comuni", "Riporto dei dati per comune alla geografia "
                  f"del {DATE}"],
    )

    def fetch(self, force=False):
        for pfun, (stem, _) in REPORTS.items():
            self.download(f"{BASE}?pfun={pfun}&pdata={DATE}", _file(stem), force=force)
        self.download(f"{BASE}?pfun={CROSSWALK_PFUN}&pdatada={CROSSWALK_FROM}&pdataa={DATE}", CROSSWALK_FILE,
                      force=force)

    def _all(self, name: str) -> list[dict]:
        return json.loads((self.raw_dir / name).read_text(encoding="utf-8"))["resultset"]

    def _rows(self, stem: str) -> list[dict]:
        return [r for r in self._all(_file(stem)) if _reg(r.get("COD_REG")) in REGIONS]

    def process(self):
        size = {r["PRO_COM_T"]: r for r in self._rows("comuni_size")}
        comuni = {}
        for r in self._rows("comuni_names"):
            s = size.get(r["PRO_COM_T"], {})
            comuni[r["PRO_COM_T"]] = {
                "name": r["COMUNE"], "name_it": r.get("COMUNE_IT"), "name_other": r.get("COMUNE_A"),
                "uts": str(r["COD_UTS"]).zfill(3), "abbr": r.get("SIGLA_AUTOMOBILISTICA"),
                "area_km2": s.get("AREA_KMQ"),
            }
        provinces = {str(r["COD_UTS"]).zfill(3): {"name": r.get("DEN_UTS"), "area_km2": r.get("AREA_KMQ"), "comuni": r.get("N_COM")}
                     for r in self._rows("provinces_size")}
        regions = {str(r["COD_REG"]).zfill(2): {"name": r.get("DEN_REG"), "area_km2": r.get("AREA_KMQ"), "comuni": r.get("N_COM")}
                   for r in self._rows("regions_size")}
        sll, comune_sll = sll_tables(self._all(_file("sll_comuni")), self._all(_file("sll_classes")))
        crosswalk = crosswalk_table(self._all(CROSSWALK_FILE))
        # Every table is at the geography of DATE: the same municipalities must come out of each.
        for name, codes in (("comune_sll", set(comune_sll)), ("crosswalk targets", set(crosswalk.values()))):
            if codes != set(comuni):
                raise ValueError(f"situas: {name} has {len(codes)} municipalities, the names report {len(comuni)} "
                                 f"(missing {sorted(set(comuni) - codes)[:5]}, extra {sorted(codes - set(comuni))[:5]})")
        return {
            "vintage": f"Situas, unità territoriali al {DATE}; SLL 2021; raccordo dei codici dal {CROSSWALK_FROM}",
            "_files": [_file(stem) for stem, _ in REPORTS.values()] + [CROSSWALK_FILE],
            "comuni": comuni,
            "provinces": provinces,
            "regions": regions,
            "sll": sll,
            "comune_sll": comune_sll,
            "crosswalk": crosswalk,
        }
