"""Districts: real industry specialisation (ISTAT ASIA local units) as strategy-game districts, per city and per
municipality. Ported from the original (BLS QCEW, US metros); the rule and its thresholds are the original's.

A city (an SLL) adds up its member municipalities inside the two regions (cities.json `counties`). Persons employed
are ASIA's annual averages in the local units of firms, counted where people work (`istat_asia`, 2024); ASIA hides
nothing, so `suppressed` is always 0 and `lower_bound` false. ASIA has no agriculture, no public administration and
no public bodies (state universities and hospitals, schools): the original's Government plaza and Encampment
cannot be measured and are dropped.

Location quotient (LQ) = (the city's persons employed in the district's ATECO codes ÷ the city's persons employed in
all activities ASIA covers) ÷ (the same ratio for Italy). Italy's figures come from the same ASIA file.

The rule (published in the file as `rule`), copied from the original:
* A district's score is the LQ of the sum of its codes (`naics`: ATECO 2007 sections, divisions or groups here).
* It **appears** when that LQ is at least MIN_LQ and it has at least MIN_JOBS persons employed or MIN_SHARE of the
  city's ("broad"), or when one of its specialities (`sub`, 3-digit ATECO groups) has an LQ of at least SPECIALTY_LQ
  with at least SPECIALTY_JOBS persons employed or SPECIALTY_SHARE of the city's, and never under MIN_JOBS
  ("specialty"). (Fork) Either way a city's district needs at least MIN_DISTRICT_JOBS persons employed: this map's
  addition, because MIN_SHARE of a small Alpine SLL is a few dozen people. Municipalities (`counties`) do not get the
  floor: in a municipality of a few hundred jobs a district of 150 can be a quarter of all its work.
* The listed speciality (`sub`) is the one with the highest LQ (SPEC section 6, which here overrides the original's
  "most persons employed above the norm") among those that pass the specialty test, or, when none does, among those
  with at least MIN_JOBS persons employed and LQ > 1; ties go to more persons employed, then the lower code.
* Districts are ranked by strength = persons employed above the national norm (emp - emp / LQ), taking the larger of
  the district's and its qualifying specialities' (as in the original); up to MAX_PER_CITY are kept. Harbor needs a footprint hex on or
  next to water, or on a mapped river.
* The city type `badge` comes from the strongest district, unless another listed district is extreme (LQ >= BADGE_LQ
  and >= BADGE_SHARE of the city's persons employed), in which case the strongest such district wins. Its label is
  the speciality's nickname when the speciality has LQ >= SPECIALTY_LQ (the NICKNAMES table, also in
  docs/DISTRETTI.md), else the district's generic nickname. No district -> no badge ("diversified").

Fork additions: the Tourist district (ATECO 55 + 56, the same rule; hotels are counted here only, not in the
Entertainment complex), which carries the city's nights spent per resident (`istat_tourism`); per city `tourism`
(nights and arrivals of the members that have a row ÷ residents of all members, a lower bound when a member has no
row), `istat_class` (ISTAT's own specialisation class of the SLL, as a cross-check) and `lq_codes` (persons employed
and LQ of every section, division and group with at least LQ_CODES_MIN persons employed, for the plausibility tests
and the UI).
"""

from __future__ import annotations

import json
from pathlib import Path

from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.store import load_interim, load_interim_payload, write_web
from ..sources.istat_ateco import sentence_case
from .comuni import target

REQUIRES = ["istat_asia", "istat_ateco", "istat_tourism", "situas", "_comuni", "_world", "cities.json", "world.json"]
PRODUCES = ["districts.json"]

MIN_LQ = 1.25
MIN_JOBS = 1000
MIN_SHARE = 0.01
SPECIALTY_LQ = 3.0
SPECIALTY_JOBS = 5000      # a speciality alone makes a district only when it is a real share of the city:
SPECIALTY_SHARE = 0.005    # at least this many persons employed, or this share of the city's
MIN_DISTRICT_JOBS = 250    # (fork) floor for any district, broad or by a speciality: this map's addition to the
                           # original's thresholds (decided with Filippo, 29 November 2026; derogation from SPEC §6)
MAX_PER_CITY = 5
TOP_INDUSTRIES = 8
BADGE_LQ = 6.0
BADGE_SHARE = 0.03
LQ_CODES_MIN = 50          # (fork) lq_codes lists codes with at least this many persons employed in the city
ALL_OWN: list[int] = []    # ASIA has no ownership split: kept as an empty list for the contract's `own`

def it_num(x: float, decimals: int | None = None) -> str:
    """A number written the Italian way: "1.000", "1,25", "29,8" (decimals=None: as few as needed, at most 3)."""
    if decimals is None:
        text = f"{x:,.3f}".rstrip("0").rstrip(".")
    else:
        text = f"{x:,.{decimals}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def it_pct(share: float) -> str:
    """A share as an Italian percentage: 0.01 -> "1%", 0.005 -> "0,5%"."""
    return it_num(share * 100) + "%"


RULE_TEXT = (
    f"Un distretto compare quando gli addetti delle sue attività hanno un quoziente di localizzazione (la quota di "
    f"addetti della città in quelle attività divisa per la quota italiana) di almeno {it_num(MIN_LQ)} e sono almeno "
    f"{it_num(MIN_JOBS)} o l'{it_pct(MIN_SHARE)} degli addetti della città, oppure quando una delle sue specialità (un "
    f"gruppo ATECO a tre cifre) ha un quoziente di almeno {it_num(SPECIALTY_LQ)} con almeno {it_num(SPECIALTY_JOBS)} "
    f"addetti o lo {it_pct(SPECIALTY_SHARE)} degli addetti della città (e mai meno di {it_num(MIN_JOBS)}). La "
    f"specialità mostrata è quella con il quoziente più alto tra le specialità che superano questa prova, o, se "
    f"nessuna la supera, tra quelle con almeno {it_num(MIN_JOBS)} addetti e quoziente sopra 1. I distretti sono "
    f"ordinati per quanti addetti hanno in più della norma italiana (addetti meno addetti diviso il quoziente); al "
    f"massimo {MAX_PER_CITY} per città. Un porto richiede anche un esagono della città sull'acqua o accanto "
    f"all'acqua o a un fiume della mappa. Gli addetti della città sono la somma dei suoi comuni nelle due regioni "
    f"(Istat, registro ASIA delle unità locali: addetti delle imprese, dove lavorano). Il tipo di città prende il "
    f"nome dal distretto più forte, oppure da un distretto con quoziente di almeno {it_num(BADGE_LQ)} e almeno il "
    f"{it_pct(BADGE_SHARE)} degli addetti della città quando c'è, e ha il soprannome della sua specialità quando "
    f"questa ha un quoziente di almeno {it_num(SPECIALTY_LQ)}. Le soglie sono quelle della mappa originale da cui "
    f"deriva questa, con un'aggiunta di questa mappa: il distretto di una città deve comunque "
    f"avere almeno {it_num(MIN_DISTRICT_JOBS)} addetti, in qualunque modo si qualifichi, perché nelle città piccole "
    f"l'{it_pct(MIN_SHARE)} degli addetti può essere poche decine di persone. Il minimo non vale per i distretti dei "
    f"singoli comuni, dove 150 addetti possono essere un quarto di tutto il lavoro del comune. ASIA non conta la pubblica amministrazione né gli enti pubblici (università statali, ospedali "
    f"pubblici, scuole, forze armate): per questo non ci sono i distretti del governo e militare, e il Campus conta "
    f"solo università e ricerca private. Le presenze turistiche per abitante accompagnano il distretto turistico ma "
    f"non lo assegnano da sole: nessuna città con molte presenze resta senza distretto turistico per la regola degli "
    f"addetti."
)


def _d(id, name, color, codes, sub, badge, labels, description, caveat=None, sub_all_groups=False):
    return {
        "id": id, "name": name, "icon": "d-" + id.replace("_", "-"), "color": color, "naics": codes, "own": ALL_OWN,
        "sub": sub, "sub_all_groups": sub_all_groups, "badge": {"id": badge[0], "label": badge[1], "labels": labels},
        "description": description, "caveat": caveat,
    }


# `naics` holds ATECO 2007 codes (the field keeps the original's name, see docs/DATA_CONTRACTS.md); `sub` lists the
# specialities (3-digit groups; their titles come from the classification at build time). The nicknames are the
# table of docs/DISTRETTI.md: wording only, the numbers decide which applies.
CATALOG = [
    _d("campus", "Campus", "#4a7bd0", ["72", "854", "62", "582", "631"],
       ["721", "722", "854", "620", "582", "631"],
       ("scientific", "Città della conoscenza"),
       {"721": "Città della ricerca", "722": "Città della ricerca", "854": "Città universitaria",
        "620": "Città del digitale", "582": "Città del digitale", "631": "Città del digitale"},
       "Scienza e tecnologia: ricerca e sviluppo, università private, produzione di software, consulenza "
       "informatica, elaborazione dati e hosting.",
       "Solo imprese: le università statali e gli enti pubblici di ricerca non sono in ASIA."),
    _d("commercial_hub", "Centro finanziario", "#d0a23a", ["K"],
       ["641", "651", "661"],
       ("commercial", "Città della finanza"),
       {"641": "Città delle banche", "651": "Città delle assicurazioni", "661": "Città della finanza"},
       "Finanza e assicurazioni: banche, assicurazioni, attività ausiliarie dei servizi finanziari."),
    _d("industrial_zone", "Zona industriale", "#c2643a", ["C", "05", "06"],
       [],
       ("industrial", "Città delle fabbriche"),
       {},  # filled from NICKNAMES below
       "Manifattura, più estrazione di carbone, petrolio e gas naturale.",
       sub_all_groups=True),
    _d("harbor", "Porto", "#2f8fb0", ["50"],
       ["501", "502", "503", "504"],
       ("maritime", "Città portuale"),
       {"501": "Città portuale", "502": "Città portuale", "503": "Città portuale", "504": "Città portuale"},
       "Trasporto marittimo e per vie d'acqua: passeggeri e merci, per mare e per acque interne (lagune, laghi, "
       "fiumi).",
       "I servizi portuali (movimentazione merci, agenzie) stanno nel gruppo ATECO 52.2 insieme a quelli di terra e "
       "aerei, quindi non si contano. Solo per città con un esagono sull'acqua o accanto all'acqua o a un fiume."),
    _d("theater_square", "Piazza dei teatri", "#a15bc4", ["90", "59", "60"],
       ["900", "591", "592", "601", "602"],
       ("cultural", "Città delle arti"),
       {"900": "Città delle arti", "591": "Città del cinema", "592": "Città della musica", "601": "Città dei media",
        "602": "Città dei media"},
       "Cultura e media: attività creative, artistiche e di intrattenimento, cinema, video e musica registrata, "
       "radio e televisione."),
    _d("entertainment_complex", "Complesso per lo svago", "#d0508a", ["92", "93"],
       ["920", "931", "932"],
       ("entertainment", "Città dello svago"),
       {"920": "Città del gioco", "931": "Città dello sport", "932": "Città dello svago"},
       "Svago: lotterie, scommesse e case da gioco, impianti sportivi, palestre e club sportivi, parchi di "
       "divertimento e altre attività ricreative.",
       "Gli alberghi non sono qui (nell'originale sì): stanno nel distretto turistico."),
    _d("aerodrome", "Aeroporto", "#6a8fb8", ["51", "303"],
       ["511", "512", "303"],
       ("aviation", "Città aeroportuale"),
       {"511": "Città aeroportuale", "512": "Città aeroportuale", "303": "Città dell'aerospazio"},
       "Aviazione: trasporto aereo di passeggeri e merci e costruzione di aeromobili e veicoli spaziali.",
       "I servizi aeroportuali stanno nel gruppo ATECO 52.2 insieme a quelli di terra e marittimi, quindi non si "
       "contano."),
    _d("aqueduct", "Acquedotto e diga", "#3aa0a0", ["35", "36", "37"],
       ["351", "352", "360", "370"],
       ("utility", "Città dell'energia"),
       {"351": "Città dell'energia", "352": "Città del gas", "360": "Città dell'acqua", "370": "Città dell'acqua"},
       "Servizi a rete: produzione e distribuzione di energia elettrica e gas, acquedotti e reti fognarie."),
    _d("tourist_district", "Distretto turistico", "#3f9e5a", ["55", "56"],
       ["551", "552", "553", "559", "561", "562", "563"],
       ("touristic", "Città turistica"),
       {"551": "Città turistica", "552": "Città delle vacanze", "553": "Città dei campeggi"},
       "Turismo: alberghi, alloggi per vacanze, campeggi e altri alloggi, ristoranti e bar. Accanto agli addetti "
       "si mostrano le presenze turistiche per abitante (Istat, movimento dei clienti negli esercizi ricettivi).",
       "Ristoranti e bar servono anche i residenti: per questo il quoziente delle città grandi resta vicino a 1."),
]

# Nicknames of the Industrial zone's specialities (3-digit ATECO groups). Every group that comes out as some city's
# badge speciality must be here (the check says so otherwise); the same table is in docs/DISTRETTI.md.
NICKNAMES = {
    "101": "Città della carne",
    "102": "Città del pesce",
    "103": "Città della frutta",
    "105": "Città del latte",
    "110": "Città delle bevande",
    "141": "Città dell'abbigliamento",
    "143": "Città della maglieria",
    "151": "Città della concia",
    "152": "Città della calzatura",
    "161": "Città del legno",
    "162": "Città del legno",
    "171": "Città della carta",
    "172": "Città della carta",
    "206": "Città delle fibre sintetiche",
    "211": "Città della farmaceutica",
    "231": "Città del vetro",
    "237": "Città della pietra",
    "241": "Città dell'acciaio",
    "244": "Città dei metalli",
    "245": "Città delle fonderie",
    "255": "Città della forgiatura",
    "256": "Città della meccanica",
    "257": "Città degli utensili",
    "259": "Città dei prodotti in metallo",
    "265": "Città degli strumenti",
    "267": "Città dell'ottica",
    "271": "Città dei motori elettrici",
    "272": "Città delle batterie",
    "273": "Città dei cavi",
    "274": "Città delle lampade",
    "275": "Città degli elettrodomestici",
    "279": "Città degli apparecchi elettrici",
    "281": "Città delle macchine",
    "282": "Città delle macchine",
    "283": "Città delle macchine agricole",
    "284": "Città delle macchine utensili",
    "289": "Città delle macchine",
    "293": "Città della componentistica auto",
    "304": "Città dei veicoli militari",
    "309": "Città dei mezzi di trasporto",
    "310": "Città del mobile",
    "321": "Città dell'oro",
    "323": "Città degli articoli sportivi",
    "325": "Città dell'occhiale",
}
BY_ID = {d["id"]: d for d in CATALOG}
BY_ID["industrial_zone"]["badge"]["labels"] = dict(NICKNAMES)
IDS = [d["id"] for d in CATALOG]


def level(code: str) -> str:
    """ASIA level of an ATECO code: "sections" (one letter), "divisions" (2 digits), "groups" (3 digits)."""
    if len(code) == 1 and code.isalpha():
        return "sections"
    if code.isdigit() and len(code) == 2:
        return "divisions"
    if code.isdigit() and len(code) == 3:
        return "groups"
    raise ValueError(f"not an ASIA activity code: {code!r}")


def contains(a: str, b: str, section_of: dict[str, str]) -> bool:
    """True when ATECO code `a` contains code `b` (or is it): "C" ⊃ "15" ⊃ "151"."""
    if a == b:
        return True
    la, lb = level(a), level(b)
    if la == "sections":
        return lb != "sections" and section_of.get(b[:2]) == a
    return la == "divisions" and lb == "groups" and b.startswith(a)


def expand_groups(codes: list[str], groups, section_of: dict[str, str]) -> list[str]:
    """Every 3-digit group contained in one of `codes`, in code order."""
    return [g for g in sorted(groups) if any(contains(c, g, section_of) for c in codes)]


# Codes deliberately counted in two districts, as in the original (aerospace manufacturing, NAICS 3364, was in both
# the Industrial zone's 31-33 and the Aerodrome).
INTENDED_OVERLAPS = {("C", "303")}


def catalog_overlaps(catalog: list[dict], section_of: dict[str, str]) -> set[tuple[str, str]]:
    """Pairs (containing code, contained code) of different districts' `naics` that overlap."""
    out = set()
    for i, d in enumerate(catalog):
        for e in catalog[i + 1:]:
            for a in d["naics"]:
                for b in e["naics"]:
                    if contains(a, b, section_of):
                        out.add((a, b))
                    elif contains(b, a, section_of):
                        out.add((b, a))
    return out


class Metrics:
    """Adds up ASIA municipality entries (persons employed) for a set of municipalities; Italy for the denominator."""

    def __init__(self, asia: dict):
        self.comuni = asia["comuni"]
        self.italy = asia["italy"]
        self.us_emp = self.italy["total"]

    def total(self, codes: list[str]) -> dict:
        emp = 0.0
        known = 0
        for f in codes:
            e = self.comuni.get(f)
            if e and e.get("total") is not None:
                emp += e["total"]
                known += 1
        return {"emp": emp if known else None, "known": known}

    def industry(self, activities: list[str], codes: list[str]) -> dict:
        """{emp, suppressed} over municipalities: ASIA hides nothing, and an absent code is 0 persons employed."""
        emp = 0.0
        for f in codes:
            rec = self.comuni.get(f)
            if rec is None:
                continue
            for a in activities:
                emp += rec[level(a)].get(a, 0) or 0
        return {"emp": emp, "suppressed": 0}

    def us(self, activities: list[str]) -> float:
        """Italy's persons employed in `activities` (the "nation" of the original's names)."""
        return sum(self.italy[level(a)].get(a, 0) or 0 for a in activities)


def _r(x, nd=3):
    return None if x is None else round(x, nd)


def lq(emp, total, us_emp, us_total):
    """Location quotient: (emp / total) / (us_emp / us_total); None when it cannot be computed."""
    if emp is None or not total or not us_emp or not us_total:
        return None
    return (emp / total) / (us_emp / us_total)


def excess(emp, q) -> float:
    """Persons employed above the national norm: emp - emp / LQ (0 when LQ <= 1)."""
    return emp * (1 - 1 / q) if emp and q and q > 1 else 0.0


def pick_speciality(subs: list[tuple]) -> tuple | None:
    """The listed speciality: the highest LQ (SPEC section 6: "il settore con il quoziente più alto"); ties go to
    more persons employed, then to the lower code. `subs` are (code, lq, emp, excess, lower_bound) tuples."""
    return min(subs, key=lambda x: (-x[1], -x[2], x[0]), default=None)


def evaluate(m: Metrics, fips: list[str], total: float | None, wet: bool = True, catalog=None,
             floor: float = MIN_DISTRICT_JOBS) -> list[dict]:
    """Every district that passes the rule for this set of municipalities, strongest first (max MAX_PER_CITY).

    `floor` is the fork's minimum of persons employed for any district: MIN_DISTRICT_JOBS for cities, 0 for a
    single municipality (the `counties` block keeps the original's rule).

    `catalog` entries need "id", "naics" and "sub" as a list of group codes (build() passes the expanded catalogue).
    """
    out = []
    if not total:
        return out
    for d in catalog or CATALOG:
        if d["id"] == "harbor" and not wet:
            continue
        v = m.industry(d["naics"], fips)
        if v["emp"] is None:
            continue
        dlq = lq(v["emp"], total, m.us(d["naics"]), m.us_emp)
        share = v["emp"] / total
        broad = dlq is not None and dlq >= MIN_LQ and (v["emp"] >= MIN_JOBS or share >= MIN_SHARE)
        subs = []
        for code in d["sub"]:
            s = m.industry([code], fips)
            if s["emp"] is None or s["emp"] < MIN_JOBS:
                continue
            slq = lq(s["emp"], total, m.us([code]), m.us_emp)
            if slq is not None and slq > 1:
                subs.append((code, slq, s["emp"], excess(s["emp"], slq), s["suppressed"] > 0))
        special = [x for x in subs if x[1] >= SPECIALTY_LQ
                   and (x[2] >= SPECIALTY_JOBS or x[2] >= SPECIALTY_SHARE * total)]
        best_sub = pick_speciality(special or subs)
        specialty = bool(special)
        if not (broad or specialty) or v["emp"] < floor:
            continue
        # ranking as in the original: the qualifying speciality with most persons employed above the norm
        strength = max(excess(v["emp"], dlq) if broad else 0, max(x[3] for x in special) if specialty else 0)
        out.append({
            "id": d["id"], "lq": _r(dlq, 2), "emp": round(v["emp"]), "share": _r(share, 4),
            "avg_pay": None,
            "sub": best_sub[0] if best_sub else None, "sub_lq": _r(best_sub[1], 2) if best_sub else None,
            "sub_emp": round(best_sub[2]) if best_sub else None,
            "sub_lower_bound": bool(best_sub[4]) if best_sub else None,
            "via": "broad" if broad else "specialty", "strength": round(strength),
            "suppressed": v["suppressed"], "lower_bound": v["suppressed"] > 0,
        })
    out.sort(key=lambda r: -r["strength"])
    return out[:MAX_PER_CITY]


def badge_district(dists: list[dict]) -> dict | None:
    """The district the city type is named after: the strongest, unless a listed district is extreme."""
    if not dists:
        return None
    extreme = [d for d in dists if d["lq"] is not None and d["lq"] >= BADGE_LQ and (d["share"] or 0) >= BADGE_SHARE]
    return max(extreme, key=lambda d: d["strength"]) if extreme else dists[0]


def badge_for(best: dict | None, titles: dict[str, str] | None = None) -> dict | None:
    """The city type: the district's badge, labelled by its speciality's nickname when that has LQ >= SPECIALTY_LQ.

    `titles` maps codes to the titles shown in the text (the classification's); a code without one shows as itself.
    `nickname_missing` is true when the speciality qualifies but the nickname table has no entry for it.
    """
    if not best:
        return None
    d = BY_ID[best["id"]]
    titles = titles or {}
    sub = best["sub"]
    use_sub = sub is not None and best["sub_lq"] is not None and best["sub_lq"] >= SPECIALTY_LQ
    labels = d["badge"]["labels"]
    label = labels.get(sub, d["badge"]["label"]) if use_sub else d["badge"]["label"]
    if use_sub:
        ge = "≥" if best.get("sub_lower_bound") else ""
        text = f"{titles.get(sub, 'ATECO ' + sub)}: {ge}{it_num(best['sub_lq'], 1)}× la quota italiana di addetti"
    else:
        ge = "≥" if best.get("lower_bound") else ""
        text = f"{d['name']}: {ge}{it_num(best['lq'], 1)}× la quota italiana di addetti"
    return {"id": d["badge"]["id"], "label": label, "district": d["id"], "text": text, "basis": "asia",
            "sub": sub if use_sub else None, "nickname_missing": bool(use_sub and sub not in labels)}


def wet_cities(cities: list[dict], world_i: dict, world: dict) -> set[str]:
    """Ids of cities with a footprint hex on or next to water, or on a mapped river."""
    grid = HexGrid(**world_i["grid"])
    water = world_i["water"]
    river_cells = set()
    for r in world.get("rivers") or []:
        pts = r.get("pts") or []
        for i in range(0, len(pts) - 2, 2):
            x0, y0, x1, y1 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
            n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / 4))
            for k in range(n + 1):
                c = grid.cell_at(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)
                if c is not None and 0 <= c < len(water):
                    river_cells.add(c)
    out = set()
    for c in cities:
        cells = c.get("footprint") or ([c["cell"]] if c.get("cell") is not None else [])
        for cell in cells:
            if cell in river_cells or any(water[n] > 0 for n in [cell, *grid.neighbours(cell)]):
                out.add(c["id"])
                break
    return out


# ---------------------------------------------------------------------------------------------- tourism (fork)


def tourism_by_comune(rows: dict[str, dict], crosswalk: dict[str, str], current) -> dict[str, dict]:
    """{2026 code: {"arrivals", "nights"}} from the source's codes (comuni.target; merged codes add up).
    A municipality without a row stays absent: unknown, never 0."""
    out: dict[str, dict] = {}
    for code in sorted(rows):
        t = target(code, crosswalk, current)
        r = out.setdefault(t, {"arrivals": 0, "nights": 0})
        r["arrivals"] += rows[code]["arrivals"]
        r["nights"] += rows[code]["nights"]
    return out


def tourism_metric(members: list[str], tour: dict[str, dict], population: dict[str, int]) -> dict:
    """Nights and arrivals of the members with a row, per resident of all members.

    `lower_bound` is true when some member has no row (its guests are unknown, so the sum can only be larger);
    nights_per_resident is None when no member has a row or the population is unknown.
    """
    have = [c for c in members if c in tour]
    pop = sum(population.get(c) or 0 for c in members)
    nights = sum(tour[c]["nights"] for c in have) if have else None
    arrivals = sum(tour[c]["arrivals"] for c in have) if have else None
    return {
        "nights": nights, "arrivals": arrivals,
        "nights_per_resident": _r(nights / pop, 1) if nights is not None and pop else None,
        "members": [len(have), len(members)], "missing": [c for c in members if c not in tour],
        "lower_bound": len(have) < len(members),
    }


# ---------------------------------------------------------------------------------------------- build


def build() -> None:
    payload = load_interim_payload("istat_asia")
    asia = payload["data"]
    ateco = load_interim("istat_ateco")
    tour_p = load_interim_payload("istat_tourism")
    tour_src = tour_p["data"]
    situas = load_interim("situas")
    comuni = load_interim("_comuni")["comuni"]
    world_i = load_interim("_world")
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    world = json.loads((WEB_DATA / "world.json").read_text())
    m = Metrics(asia)
    section_of = ateco["section_of"]

    for lv in ("sections", "divisions", "groups"):
        unknown = sorted(set(asia["italy"][lv]) - set(ateco[lv]))
        if unknown:
            raise ValueError(f"ASIA {lv} not in the ATECO classification: {unknown}")

    def title(code: str) -> str:
        return sentence_case(ateco[level(code)][code])

    catalog = []
    for d in CATALOG:
        e = dict(d)
        e["naics"] = list(d["naics"])
        subs = expand_groups(d["naics"], ateco["groups"], section_of) if d["sub_all_groups"] else d["sub"]
        e["sub"] = subs
        catalog.append(e)
    overlaps = catalog_overlaps(catalog, section_of)
    if overlaps - INTENDED_OVERLAPS:
        raise ValueError(f"ATECO codes counted in two districts: {sorted(overlaps - INTENDED_OVERLAPS)}")
    all_codes = [c for d in catalog for c in d["naics"]]

    wet = wet_cities(cities, world_i, world)
    current = set(comuni)
    tour = tourism_by_comune(tour_src["comuni"], situas["crosswalk"], current)
    # residents of the tourism year, or the latest year there is when the population series stops earlier
    years = sorted(next(iter(comuni.values()))["population"])
    pop_year = str(tour_src["year"]) if str(tour_src["year"]) in years else years[-1]
    population = {c: r["population"][pop_year] for c, r in comuni.items()}

    detail = sorted(asia["italy"]["groups"])
    lq_universe = sorted(asia["italy"]["sections"]) + sorted(asia["italy"]["divisions"]) + detail
    titles = {c: title(c) for c in lq_universe}

    out_cities: dict[str, dict] = {}
    used_codes: set[str] = set(all_codes) | {s for d in catalog for s in d["sub"]}
    for c in cities:
        fips = c.get("counties") or []
        tot = m.total(fips)
        if tot["emp"] is None:
            out_cities[c["id"]] = None
            continue
        total = tot["emp"]
        top = []
        lq_codes = {}
        for code in lq_universe:
            v = m.industry([code], fips)
            if v["emp"] < LQ_CODES_MIN:
                continue
            ilq = lq(v["emp"], total, m.us([code]), m.us_emp)
            if ilq is None:
                continue
            lq_codes[code] = [round(v["emp"]), _r(ilq, 2)]
            used_codes.add(code)
            if level(code) == "groups" and v["emp"] >= MIN_JOBS:
                top.append({"naics": code, "emp": round(v["emp"]), "lq": _r(ilq, 2), "avg_pay": None,
                            "oty_pct": None, "suppressed": 0, "lower_bound": False})
        top.sort(key=lambda r: -r["lq"])
        dists = evaluate(m, fips, total, c["id"] in wet, catalog)
        tm = tourism_metric(fips, tour, population)
        for d in dists:
            if d["id"] == "tourist_district":
                d["nights_per_resident"] = tm["nights_per_resident"]
                d["nights_lower_bound"] = tm["lower_bound"]
        cls = situas["sll"][c["id"]]
        out_cities[c["id"]] = {
            "emp": round(total), "avg_pay": None,
            "counties": [tot["known"], len(fips)],
            "top": top[:TOP_INDUSTRIES],
            "districts": dists,
            "badge": badge_for(badge_district(dists), titles),
            "tourism": tm,
            "istat_class": {k: cls.get(k) for k in ("class", "class_name", "group", "group_name")},
            "lq_codes": lq_codes,
        }

    out_counties = {}
    for f in sorted(current):
        rec = asia["comuni"].get(f)
        if not rec or not rec.get("total"):
            continue
        dists = evaluate(m, [f], rec["total"], True, catalog, floor=0)
        out_counties[f] = {"emp": round(rec["total"]), "districts": [[d["id"], d["lq"], d["emp"]] for d in dists]}

    industries = {c: {"title": titles.get(c) or title(c), "us_emp": round(m.us([c]))} for c in sorted(used_codes)}
    cat_out = []
    for d in catalog:
        e = {k: v for k, v in d.items() if k != "sub_all_groups"}
        e["sub"] = {s: titles.get(s) or title(s) for s in d["sub"]}
        e["badge"] = {"id": d["badge"]["id"], "label": d["badge"]["label"], "labels": dict(d["badge"]["labels"])}
        cat_out.append(e)
    flags = sorted({r["flag"] for r in tour_src["comuni"].values() if r.get("flag")})
    n_lb = sum(1 for r in out_cities.values() if r and r["tourism"]["lower_bound"])
    doc = {
        "version": 1,
        "vintage": payload.get("vintage") or f"ASIA unità locali {asia['year']}",
        "year": asia["year"],
        "sources": ["istat_asia", "istat_ateco", "istat_tourism", "situas"],
        "rule": {"min_lq": MIN_LQ, "min_jobs": MIN_JOBS, "min_share": MIN_SHARE, "specialty_lq": SPECIALTY_LQ,
                 "specialty_jobs": SPECIALTY_JOBS, "specialty_share": SPECIALTY_SHARE,
                 "min_district_jobs": MIN_DISTRICT_JOBS,
                 "max_per_city": MAX_PER_CITY, "harbor_needs_water": True, "badge_lq": BADGE_LQ,
                 "badge_share": BADGE_SHARE, "college_share": None, "text": RULE_TEXT,
                 "county_note": "I distretti dei comuni seguono la stessa regola, senza la prova dell'acqua per il "
                                f"porto e senza il minimo di {it_num(MIN_DISTRICT_JOBS)} addetti delle città."},
        "catalog": cat_out,
        "industries": industries,
        "national": {"emp": round(m.us_emp), "avg_pay": None, "area": "Italia"},
        "tourism": {"year": tour_src["year"], "population_year": int(pop_year),
                    "flags": {f: tour_src["flags"][f] for f in flags},
                    "note": "Presenze (notti) negli esercizi ricettivi dei comuni pubblicati, divise per i residenti "
                            "di tutti i comuni della città. I comuni sotto la soglia di riservatezza statistica non "
                            "sono pubblicati da Istat: dove mancano, il valore è un minimo (≥)."},
        "cities": out_cities,
        "counties": out_counties,
    }
    write_web("districts.json", doc)
    badges = [r["badge"] for r in out_cities.values() if r and r["badge"]]
    missing = sorted({b["sub"] for b in badges if b["nickname_missing"]})
    print(f"    {len(out_cities)} cities, {len(badges)} with a city type; tourism rows for "
          f"{len(tour)} of {len(current)} municipalities ({n_lb} cities are lower bounds)"
          + (f"; NICKNAMES lacks {missing}" if missing else ""))


# ---------------------------------------------------------------------------------------------- check


def check(web_dir: Path) -> list[tuple[str, str]]:
    web_dir = Path(web_dir)
    p = web_dir / "districts.json"
    if not p.exists():
        return [("NOTE", "districts.json: missing (optional, skipped)")]
    out: list[tuple[str, str]] = []
    bad = lambda m: out.append(("FAIL", f"districts.json: {m}"))  # noqa: E731
    try:
        doc = json.loads(p.read_text())
    except ValueError as exc:
        return [("FAIL", f"districts.json: invalid JSON ({exc})")]
    if not isinstance(doc, dict):
        return [("FAIL", "districts.json: top level is not an object")]
    for k in ("version", "vintage", "year", "sources", "rule", "catalog", "industries", "national", "cities", "counties"):
        if k not in doc:
            bad(f"missing key {k!r}")
    if out:
        return out
    sp = web_dir / "sources.json"
    if sp.exists() and isinstance(doc["sources"], list):
        try:
            known = {x.get("id") for x in json.loads(sp.read_text()) if isinstance(x, dict)}
        except (ValueError, AttributeError):
            known = None
        if known is not None and set(doc["sources"]) - known:
            out.append(("WARN", f"districts.json: sources missing from sources.json: {sorted(set(doc['sources']) - known)}"))
    if doc["version"] != 1:
        bad(f"version {doc['version']!r} != 1")
    if not isinstance(doc["sources"], list) or not doc["sources"]:
        bad("sources must be a non-empty list")
    if not isinstance(doc["rule"], dict) or not isinstance(doc["rule"].get("text"), str):
        bad("rule.text missing")
    cat = doc["catalog"]
    ids = [d.get("id") for d in cat] if isinstance(cat, list) else []
    if ids != IDS:
        bad(f"catalog ids {ids} != {IDS}")
    for d in cat if isinstance(cat, list) else []:
        for k in ("name", "icon", "color", "naics", "own", "sub", "badge", "description"):
            if k not in d:
                bad(f"catalog {d.get('id')}: missing {k!r}")
    industries = doc["industries"] if isinstance(doc["industries"], dict) else {}
    for d in cat if isinstance(cat, list) else []:
        for code in list(d.get("naics") or []) + list(d.get("sub") or {}):
            if not (industries.get(code) or {}).get("title"):
                bad(f"catalog {d.get('id')}: code {code} has no title in industries")
    cities_path = web_dir / "cities.json"
    city_list = None
    if cities_path.exists():
        try:
            city_list = [c for c in json.loads(cities_path.read_text()) if isinstance(c, dict)]
        except (ValueError, TypeError, AttributeError):
            city_list = None
    cities = doc["cities"] if isinstance(doc["cities"], dict) else {}
    if city_list is not None:
        city_ids = {c.get("id") for c in city_list}
        missing = city_ids - set(cities)
        extra = set(cities) - city_ids
        if missing:
            bad(f"{len(missing)} cities.json ids missing, e.g. {sorted(missing)[:3]}")
        if extra:
            bad(f"{len(extra)} ids not in cities.json, e.g. {sorted(extra)[:3]}")
    n_null = n_badge = n_lower = 0
    counts = {i: 0 for i in IDS}
    no_nick = []
    for cid, row in cities.items():
        if row is None:
            n_null += 1
            continue
        if not isinstance(row.get("emp"), (int, float)) or row["emp"] <= 0:
            bad(f"city {cid}: emp must be a positive number")
        dl = row.get("districts")
        if not isinstance(dl, list) or len(dl) > MAX_PER_CITY:
            bad(f"city {cid}: districts must be a list of at most {MAX_PER_CITY}")
            continue
        for d in dl:
            if d.get("id") not in counts:
                bad(f"city {cid}: unknown district {d.get('id')!r}")
                continue
            counts[d["id"]] += 1
            if d.get("emp") is None or d["emp"] <= 0:
                bad(f"city {cid}: district {d['id']} without jobs")
            if d.get("lower_bound") != (d.get("suppressed", 0) > 0):
                bad(f"city {cid}: district {d['id']} lower_bound disagrees with suppressed")
            if d.get("lower_bound"):
                n_lower += 1
        for t in row.get("top") or []:
            if t.get("naics") not in industries:
                bad(f"city {cid}: top industry {t.get('naics')!r} not in industries")
        b = row.get("badge")
        if b is not None:
            n_badge += 1
            if not dl or b.get("district") not in {d.get("id") for d in dl}:
                bad(f"city {cid}: badge does not name one of its districts")
            if b.get("nickname_missing"):
                no_nick.append(f"{cid} {b.get('sub')}")
        elif dl:
            bad(f"city {cid}: districts but no badge")
    if any(lv == "FAIL" for lv, _ in out):
        return out
    out.append(("PASS", f"districts.json: {len(cities)} cities ({n_null} without ASIA data), {n_badge} with a city "
                        f"type, {len(doc['counties'])} municipalities"))
    out.append(("NOTE", "districts.json: cities per district: " + ", ".join(f"{k} {v}" for k, v in counts.items())))
    out.append(("NOTE", f"districts.json: {n_lower} city districts are lower bounds (ASIA hides nothing)"))
    if no_nick:
        out.append(("WARN", f"districts.json: badge specialities without a nickname in the table: {', '.join(no_nick)}"))
    else:
        out.append(("PASS", "districts.json: every badge speciality has a nickname in the table"))
    out.extend(_tourism_lines(cities))
    if city_list is not None:
        out.extend(plausibility(doc, city_list))
    return out


def _tourism_lines(cities: dict) -> list[tuple[str, str]]:
    rows = {cid: r.get("tourism") for cid, r in cities.items() if r}
    if not rows or any(not isinstance(t, dict) for t in rows.values()):
        return [("NOTE", "districts.json: no tourism block (older file)")]
    lb = sorted(cid for cid, t in rows.items() if t.get("lower_bound"))
    bad = [cid for cid, t in rows.items() if t.get("lower_bound") != (t["members"][0] < t["members"][1])]
    if bad:
        return [("FAIL", f"districts.json: tourism lower_bound disagrees with members in {bad[:5]}")]
    n_missing = sum(t["members"][1] - t["members"][0] for t in rows.values())
    return [("NOTE", f"districts.json: nights per resident are lower bounds in {len(lb)} of {len(rows)} cities "
                     f"({n_missing} member municipalities without a published row)")]


# ---------------------------------------------------------------------------------------------- plausibility (SPEC §6)

# Cities of SPEC section 6, by their name in cities.json (the SLL takes the name of its central municipality).
GARDA = ("Lazise", "Malcesine", "Arco")  # SLL centred on the Garda shore (Riva del Garda is in Arco's SLL)
MOUNTAIN_PROVINCES = ("BZ", "TN", "BL")  # Bolzano, Trento, Belluno: the Dolomite provinces (cities.json states)
TOURIST_GROUP = "Sistemi locali turistici"  # ISTAT's own class of the SLL
MECHANICS = ("25", "28")  # metal products and machinery


def _ev(row: dict, code: str) -> str:
    v = (row.get("lq_codes") or {}).get(code)
    return f"ATECO {code} LQ {v[1]:.1f}, {v[0]:,} addetti" if v else f"ATECO {code} under 50 addetti"


def _district(row: dict, did: str) -> dict | None:
    return next((d for d in row.get("districts") or [] if d.get("id") == did), None)


def _speciality(row: dict) -> str:
    iz = _district(row, "industrial_zone")
    if not iz:
        return "no industrial zone"
    return f"industrial zone LQ {iz['lq']}, speciality {iz['sub']} (LQ {iz['sub_lq']}, {iz['sub_emp']:,} addetti)"


def plausibility(doc: dict, city_list: list[dict]) -> list[tuple[str, str]]:
    """The expectations of SPEC section 6, as PASS/WARN with the numbers. A WARN is reported, never patched."""
    cities = doc["cities"]
    industries = doc.get("industries") or {}
    nat = (doc.get("national") or {}).get("emp")
    by_name = {}
    for c in city_list:
        by_name[(c.get("name") or "").split("/")[0]] = c
    out = []

    def row_of(name):
        c = by_name.get(name)
        return (c, cities.get(c["id"])) if c and cities.get(c["id"]) else (c, None)

    def line(ok, text):
        out.append(("PASS" if ok else "WARN", f"plausibility: {text}"))

    def sub_test(name, codes, what):
        c, row = row_of(name)
        if row is None:
            out.append(("WARN", f"plausibility: {name} not found"))
            return
        iz = _district(row, "industrial_zone")
        ok = bool(iz and iz.get("sub") in codes)
        line(ok, f"{name} → {what}: {_speciality(row)}; " + "; ".join(_ev(row, k) for k in codes)
             + f"; badge {row['badge']['label'] if row.get('badge') else None!r}")

    sub_test("Arzignano", ("151",), "concia (151)")
    sub_test("Montebelluna", ("152", "323"), "calzatura sportiva (152 calzature, 323 articoli sportivi)")
    sub_test("Belluno", ("325",), "occhialeria (325)")
    sub_test("Pieve di Cadore", ("325",), "occhialeria (325)")
    # Vicenza: jewellery as the speciality, and mechanics (25 + 28 together) at or above the district threshold
    c, row = row_of("Vicenza")
    if row is not None:
        iz = _district(row, "industrial_zone")
        codes = row.get("lq_codes") or {}
        emp = sum(codes.get(k, [0])[0] for k in MECHANICS)
        it = sum((industries.get(k) or {}).get("us_emp") or 0 for k in MECHANICS)
        mlq = (emp / row["emp"]) / (it / nat) if emp and it and nat else None
        ok = bool(iz and iz.get("sub") == "321" and mlq is not None and mlq >= MIN_LQ)
        line(ok, f"Vicenza → oreficeria (321) e meccanica (25+28): {_speciality(row)}; meccanica 25+28 LQ "
                 f"{mlq if mlq is None else round(mlq, 2)}, {emp:,} addetti; " + "; ".join(_ev(row, k) for k in MECHANICS))
    c, row = row_of("Venezia")
    if row is not None:
        t, h = _district(row, "tourist_district"), _district(row, "harbor")
        line(bool(t and h), f"Venezia → turismo e porto: tourist district "
             f"{'LQ %s, %s addetti, %s notti per abitante' % (t['lq'], format(t['emp'], ','), t.get('nights_per_resident')) if t else 'absent'}; "
             f"harbor {'LQ %s, %s addetti, speciality %s' % (h['lq'], format(h['emp'], ','), h['sub']) if h else 'absent'}; "
             f"badge {row['badge']['label'] if row.get('badge') else None!r}")

    def tourism_set(label, names):
        rows = [(n, row_of(n)[1]) for n in names]
        miss = [n for n, r in rows if r is None or not _district(r, "tourist_district")]
        badge_t = [n for n, r in rows if r and r.get("badge") and r["badge"]["district"] == "tourist_district"]
        detail = "; ".join(
            f"{n} LQ {_district(r, 'tourist_district')['lq']}, "
            f"{_district(r, 'tourist_district').get('nights_per_resident')} notti/ab."
            for n, r in rows if r and _district(r, "tourist_district"))
        line(not miss, f"{label} → turismo: {len(names) - len(miss)} of {len(names)} have a tourist district "
                       f"({detail})" + (f"; without: {', '.join(miss)}" if miss else "")
                       + f"; city type turistica for {len(badge_t)} of {len(names)}")

    mountain = sorted(n for n, c in by_name.items() if cities.get(c["id"])
                      and (cities[c["id"]].get("istat_class") or {}).get("group_name") == TOURIST_GROUP
                      and any(s in MOUNTAIN_PROVINCES for s in (c.get("states") or [])))
    tourism_set("valli dolomitiche (SLL classed 'turistici' by ISTAT in BZ, TN, BL)", mountain)
    tourism_set("sponda del Garda", list(GARDA))
    return out
