"""Lenses = per-hex map overlays built from municipal data (and land cover).

Ten lenses have the municipality (comune) as their unit (SPEC section 6): each value is computed once per
municipality on the 842 codes of 1 January 2026 and then spread onto the hexes the way the original spreads county
values. Each land hex of the regions is sampled at 7 points (see world.py, `county_samples`); a municipality's
residents are spread over the hexes in proportion to how many of all its sample points fall in each hex, so every
municipality's people are counted exactly once (all 842 are hit by a sample). Density = those residents ÷ the hex's
land area, exactly as the original. Every other municipal lens is the mean of the municipalities in the hex weighted
by those residents, except the mean altitude, a property of the land, which is weighted by the hex's share of each
municipality's area (its number of samples). The three land-cover lenses are per hex (SPEC "Uso del suolo").

The municipal formulas live here (`comune_metrics`) so counties.json shows the identical numbers. Sources published
in an older municipal geography (altimetry 2021, IdroGEO 2024 before the January 2024 mergers) are brought to the
2026 codes with the Situas crosswalk before any ratio is taken: numerators and denominators are summed over the
merged municipalities, never the ratios averaged; for the mean altitude the written rule is the area-weighted mean
of the merged municipalities. A null part (suppressed or not available) makes the merged value null.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

from ..core.hexgrid import HexGrid
from ..core.paths import INTERIM, WEB_DATA
from ..core.store import load_interim, load_interim_payload, write_web
from .comuni import harmonise, target

REQUIRES = ["_world", "_comuni", "worldcover", "situas", "istat_population", "istat_sbs", "istat_asia",
            "mef_irpef", "istat_altimetry", "ispra_idrogeo", "istat_tourism"]
PRODUCES = ["lenses.json"]

GROUPS = [
    {"id": "people", "name": "Persone"},
    {"id": "prosperity", "name": "Economia"},
    {"id": "hazards", "name": "Rischi naturali"},
    {"id": "land", "name": "Territorio"},
]


def ratio(num, den) -> float | None:
    """num / den, or None if either is missing or the denominator is 0."""
    if num is None or not den:
        return None
    return num / den


def nice(v: float, up: bool) -> float:
    """v rounded outward (up or down) to 2 significant digits."""
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def percentile_domain(values: list, log: bool) -> list[float] | None:
    """[2nd, 98th] percentile of the non-null hex values, rounded outward; positive values only on a log scale."""
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return None
    lo, hi = vals[int(0.02 * (len(vals) - 1))], vals[int(0.98 * (len(vals) - 1))]
    lo, hi = nice(lo, False), nice(hi, True)
    return [lo, hi] if hi > lo else [lo, nice(vals[-1], True)]


def symmetric_domain(values: list) -> list[float] | None:
    """[-m, m] with m the larger of |2nd| and |98th| percentile, rounded up: zero sits in the middle of the ramp."""
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    m = max(abs(vals[int(0.02 * (len(vals) - 1))]), abs(vals[int(0.98 * (len(vals) - 1))]))
    m = nice(m, True) or nice(max(abs(vals[0]), abs(vals[-1])), True) or 1
    return [-m, m]


DOMAIN_NOTE = " I colori coprono dal 2° al 98° percentile degli esagoni; i valori oltre sono disegnati con i colori estremi."
SYMMETRIC_NOTE = (" I colori sono centrati sullo zero e arrivano al più grande, in valore assoluto, tra il 2° e il 98° "
                  "percentile degli esagoni; i valori oltre sono disegnati con i colori estremi.")
POP_SPREAD = (" Un esagono che tocca più comuni mostra la media dei loro valori, pesata sui residenti di ciascun comune "
              "in proporzione alla parte del comune che cade nell'esagono.")
AREA_SPREAD = (" Un esagono che tocca più comuni mostra la media dei loro valori, pesata sulla parte dell'esagono che "
               "cade in ciascun comune.")


def _n(v: float, digits: int = 0) -> str:
    """A number in Italian format (thousands with '.', decimals with ',') for texts shown on screen."""
    s = f"{v:,.{digits}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


# ---------------------------------------------------------------- municipal values (shared with counties.json)


def tourism_by_comune(rows: dict[str, dict], crosswalk: dict[str, str], current) -> dict[str, int]:
    """{2026 code: nights} from the source's codes; merged codes add up. A municipality without a row stays absent
    (under the confidentiality threshold: unknown, never 0). Same rule as districts.py."""
    out: dict[str, int] = {}
    for code in sorted(rows):
        t = target(code, crosswalk, current)
        out[t] = out.get(t, 0) + rows[code]["nights"]
    return out


def altitude_by_comune(rows: dict[str, dict], crosswalk: dict[str, str], current) -> tuple[dict, dict]:
    """{2026 code: {"altitude", "alt_area_km2"}} and the merged targets. A merged municipality's mean is the mean of
    its parts weighted by their area (the written rule of the altitude lens)."""
    vals, merged, _ = harmonise({c: {"w": r["mean"] * r["area_km2"], "area": r["area_km2"]} for c, r in rows.items()},
                                crosswalk, current)
    return {c: {"altitude": v["w"] / v["area"], "alt_area_km2": v["area"]} for c, v in vals.items()}, merged


HAZARD_KEYS = ["pop_2021", "landslide_p3p4", "pop_2011", "flood_p2"]


def comune_metrics(cm: dict, crosswalk: dict, irpef: dict, alt: dict, ispra: dict, tour: dict) -> tuple[dict, dict]:
    """{2026 code: {figures and lens values}} for every municipality of `cm` (the _comuni interim's "comuni"), and
    {source: {2026 code: [source codes]}} for the merged ones.

    Ratios are left unrounded; None where a part is missing (suppressed or not available). Inputs are the interims'
    "comuni" dicts of mef_irpef, istat_altimetry, ispra_idrogeo and istat_tourism.
    """
    current = set(cm)
    first, last = "2019", "2025"
    tax, merged_tax, _ = harmonise({c: {"taxpayers": r["taxpayers"], "income_total": r["income_total"]}
                                    for c, r in irpef.items()}, crosswalk, current)
    altitude, merged_alt = altitude_by_comune(alt, crosswalk, current)
    hz, merged_hz, _ = harmonise({c: {k: r[k] for k in HAZARD_KEYS} for c, r in ispra.items()}, crosswalk, current)
    nights = tourism_by_comune(tour, crosswalk, current)
    out = {}
    for code in sorted(current):
        r = cm[code]
        pop, pop0 = r["population"][last], r["population"][first]
        b = r["age_bands"]
        asia = r["asia"]
        t, h, a = tax[code], hz[code], altitude[code]
        n = nights.get(code)
        out[code] = {
            "population": pop, "population_2019": pop0, "area_km2": r["area_km2"],
            "density": ratio(pop, r["area_km2"]),
            "growth": ratio(pop - pop0, pop0),
            "pop_0_14": b["0_14"], "pop_65_plus": b["65_plus"],
            "old_age": None if ratio(b["65_plus"], b["0_14"]) is None else 100 * b["65_plus"] / b["0_14"],
            "taxpayers": t["taxpayers"], "income_total": t["income_total"],
            "income": ratio(t["income_total"], t["taxpayers"]),
            "value_added": r["value_added"], "sbs_employed": r["sbs_persons_employed"],
            "productivity": ratio(r["value_added"], r["sbs_persons_employed"]),
            "asia_total": asia["total"], "asia_manufacturing": asia["sections"].get("C", 0),  # absent section = none
            "manufacturing": ratio(asia["sections"].get("C", 0), asia["total"]),
            "nights": n, "tourism": ratio(n, pop),
            "altitude": a["altitude"], "alt_area_km2": a["alt_area_km2"],
            "hz_pop_2021": h["pop_2021"], "landslide_pop": h["landslide_p3p4"],
            "landslide": ratio(h["landslide_p3p4"], h["pop_2021"]),
            "hz_pop_2011": h["pop_2011"], "flood_pop": h["flood_p2"],
            "flood": ratio(h["flood_p2"], h["pop_2011"]),
        }
    merges = {k: v for k, v in (("mef_irpef", merged_tax), ("istat_altimetry", merged_alt), ("ispra_idrogeo", merged_hz))
              if v}
    return out, merges


def load_metrics() -> tuple[dict, dict, dict]:
    """(metrics by code, merges, the interim payloads used) from the pipeline's interims."""
    cm = load_interim("_comuni")
    situas = load_interim("situas")
    p = {name: load_interim_payload(name) for name in ("mef_irpef", "istat_altimetry", "ispra_idrogeo", "istat_tourism")}
    metrics, merges = comune_metrics(cm["comuni"], situas["crosswalk"], p["mef_irpef"]["data"]["comuni"],
                                     p["istat_altimetry"]["data"]["comuni"], p["ispra_idrogeo"]["data"]["comuni"],
                                     p["istat_tourism"]["data"]["comuni"])
    return metrics, merges, {**p, "_comuni": cm}


# ---------------------------------------------------------------- spreading onto hexes


def hex_parts(samples: list[list[int]], people: list) -> list[list[tuple[int, float, int]]]:
    """Per cell: [(municipality index, residents in the hex, samples of the municipality in the hex)].

    A municipality's residents (`people[k]`, None = unknown) are spread over the hexes in proportion to how many of
    all its sample points fall in each hex (the original's rule). A municipality that no sample hits is not on the map.
    """
    total_hits = Counter(k for s in samples for k in s if k >= 0)
    out = []
    for s in samples:
        hits = Counter(k for k in s if k >= 0)
        out.append([(k, (people[k] or 0) * h / total_hits[k], h) for k, h in sorted(hits.items())])
    return out


def spread(parts, values: list, weight: str = "people") -> list:
    """Mean of the municipal values over each hex's parts, weighted by residents ("people") or by the hex's share of
    each municipality's area ("area": its samples). Parts with a null value are left out; None where none has one."""
    out = [None] * len(parts)
    for i, ps in enumerate(parts):
        vals = [(values[k], p if weight == "people" else h) for k, p, h in ps if values[k] is not None]
        wsum = sum(w for _, w in vals)
        if wsum:
            out[i] = sum(v * w for v, w in vals) / wsum
    return out


def density_values(parts, samples, hex_area: float) -> list:
    """Residents ÷ land area of the hex (its share of samples that fall in a municipality), as the original."""
    out = [None] * len(parts)
    for i, ps in enumerate(parts):
        if ps:
            land = sum(1 for k in samples[i] if k >= 0) or 1
            out[i] = sum(p for _, p, _ in ps) / (hex_area * land / len(samples[i]))
    return out


def _round(v, fmt: str):
    if v is None:
        return None
    if fmt == "pct":
        return round(v, 4)
    if fmt == "int":
        return round(v, 2) if v < 100 else round(v)
    return round(v, 1 if abs(v) < 1000 else 0)


# ---------------------------------------------------------------- lens definitions

# id → (municipal metric, spread weight, metadata). Text placeholders are filled from the data in build().
COMUNE_LENSES = {
    "density": ("density", "density", {
        "group": "people", "name": "Densità abitativa", "icon": "l-people", "emoji": "👥",
        "unit": "abitanti per km²", "format": "int", "scale": "log", "higher_is": "neutral",
        "ramp": ["#1b1035", "#4b2377", "#9a3b8a", "#e0645e", "#f9b24a", "#fff3a8"],
        "source": "istat_population", "sources": ["istat_population", "situas"], "year": "2025",
        "description": "Residenti al 1° gennaio 2025 per km² di terra. I residenti di ogni comune sono distribuiti sui "
        "suoi esagoni in proporzione alla parte del comune che ciascuno copre, poi divisi per la superficie di terra "
        "dell'esagono. Nella tabella dei comuni la densità è invece residenti ÷ superficie ufficiale del comune "
        "(Istat, confini al 1° gennaio 2026).",
        "note": "Dentro un comune i residenti sono distribuiti in modo uniforme: l'abitato e i boschi dello stesso "
        "comune hanno lo stesso colore. La superficie ufficiale usata nella tabella comprende le acque interne "
        "(laguna, laghi), che la mappa invece esclude: per Venezia e i comuni del Garda la mappa mostra una densità "
        "più alta della tabella. La superficie sulla mappa è misurata con 7 punti per esagono: per i comuni più "
        "piccoli può scostarsi di molto da quella ufficiale.",
    }),
    "growth": ("growth", "people", {
        "group": "people", "name": "Crescita della popolazione 2019–2025", "icon": "l-growth", "emoji": "📈",
        "unit": "variazione dei residenti", "format": "pct", "signed": True, "scale": "linear", "higher_is": "neutral",
        "ramp": ["#8c2d04", "#d9762b", "#f3d6a4", "#f2f2ec", "#a9d3e3", "#3d8fc2", "#0b4a85"],
        "source": "istat_population", "sources": ["istat_population", "situas"], "year": "2019–2025",
        "description": "Variazione dei residenti tra il 1° gennaio 2019 e il 1° gennaio 2025: (residenti 2025 − "
        "residenti 2019) ÷ residenti 2019. I residenti del 2019 sono riportati ai confini del 2026 sommando i comuni "
        "che si sono fusi dopo (raccordo dei codici di Istat Situas).",
        "note": "Mette insieme nascite, morti e trasferimenti: non dice perché un comune cresce o cala. Nei comuni "
        "piccoli poche persone fanno molti punti percentuali ({max_growth_note}).",
    }),
    "old_age": ("old_age", "people", {
        "group": "people", "name": "Indice di vecchiaia", "icon": "l-age", "emoji": "👵",
        "unit": "anziani ogni 100 giovani", "format": "float", "scale": "linear", "higher_is": "neutral",
        "ramp": ["#00224e", "#35456c", "#666970", "#948e77", "#c8b866", "#fee838"],
        "source": "istat_population", "sources": ["istat_population"], "year": "2025",
        "description": "Residenti di 65 anni e più diviso residenti da 0 a 14 anni, per 100, al 1° gennaio 2025 "
        "(Istat, popolazione per età). 100 vuol dire tanti anziani quanti bambini e ragazzi; 200, il doppio.",
        "note": "Confronta solo due fasce d'età e non dice nulla di quelle in mezzo. Nei comuni con pochi bambini "
        "basta qualche nascita per spostarlo molto.",
    }),
    "income": ("income", "people", {
        "group": "prosperity", "name": "Reddito medio dichiarato", "icon": "l-income", "emoji": "💶",
        "unit": "€ per contribuente", "format": "usd", "scale": "linear", "higher_is": "good",
        "ramp": ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"],
        "source": "mef_irpef", "sources": ["mef_irpef"], "year": "2024",
        "description": "Reddito complessivo dichiarato ai fini IRPEF per l'anno d'imposta 2024 (dichiarazioni del "
        "2025) diviso il numero dei contribuenti del comune. Fonte: MEF - Dipartimento delle Finanze.",
        "note": "È il reddito dichiarato al fisco per contribuente, non il reddito delle famiglie: mancano i redditi "
        "esenti o tassati a parte (come gli affitti a cedolare secca) e chi non presenta la dichiarazione. È una "
        "media: pochi redditi molto alti la alzano.",
    }),
    "productivity": ("productivity", "people", {
        "group": "prosperity", "name": "Valore aggiunto per addetto", "icon": "l-productivity", "emoji": "💼",
        "unit": "€ per addetto", "format": "usd", "scale": "linear", "higher_is": "good",
        "ramp": ["#0b2a2e", "#165a5c", "#2f8f83", "#7cc29a", "#d4ecb0", "#ffffe0"],
        "source": "istat_sbs", "sources": ["istat_sbs"], "year": "2023",
        "description": "Valore aggiunto delle imprese di industria e servizi con unità locali nel comune diviso i loro "
        "addetti, nel 2023 (Istat, risultati economici delle imprese a livello territoriale): numeratore e "
        "denominatore vengono dalla stessa tavola.",
        "note": "Non è il PIL né il reddito di chi abita nel comune: mancano agricoltura, finanza e pubblica "
        "amministrazione, e un grande stabilimento pesa molto in un comune piccolo. Vuoti {suppressed}: Istat "
        "oscura il loro valore aggiunto per riservatezza statistica.",
    }),
    "manufacturing": ("manufacturing", "people", {
        "group": "prosperity", "name": "Quota di addetti nella manifattura", "icon": "l-manufacturing", "emoji": "🏭",
        "unit": "quota degli addetti delle imprese", "format": "pct", "scale": "linear", "higher_is": "neutral",
        "ramp": ["#1a1a1a", "#3d3226", "#6b5131", "#a0703a", "#d29a4c", "#f6d58f"],
        "source": "istat_asia", "sources": ["istat_asia"], "year": "2024",
        "description": "Addetti delle unità locali della manifattura (sezione ATECO C) diviso gli addetti di tutte le "
        "sezioni, nel 2024 (Istat, registro ASIA delle unità locali, medie annue), contati nel comune dove si lavora.",
        "note": "Conta solo le imprese: mancano agricoltura, pubblica amministrazione e i dipendenti pubblici di "
        "scuola e sanità. Gli addetti sono contati dove lavorano, non dove abitano.",
    }),
    "tourism": ("tourism", "people", {
        "group": "prosperity", "name": "Presenze turistiche per abitante", "icon": "l-tourism", "emoji": "🧳",
        "unit": "notti per residente", "format": "float", "scale": "log", "higher_is": "neutral",
        "ramp": ["#0c1d2e", "#163f5c", "#22708a", "#3fa3a3", "#8ed0b0", "#e6f5d0"],
        "source": "istat_tourism", "sources": ["istat_tourism", "istat_population"], "year": "2025",
        "description": "Presenze (notti trascorse dai clienti negli esercizi ricettivi) nel 2025 diviso i residenti al "
        "1° gennaio 2025 (Istat, movimento dei clienti negli esercizi ricettivi, dati comunali).",
        "note": "Istat, nota {flag}: {flag_text}. I comuni sotto la soglia di riservatezza statistica non sono "
        "pubblicati e restano vuoti ({n_missing} su {n_comuni}).",
    }),
    "altitude": ("altitude", "area", {
        "group": "land", "name": "Altitudine media", "icon": "l-altitude", "emoji": "⛰️",
        "unit": "m s.l.m.", "format": "int", "scale": "linear", "higher_is": "neutral",
        "ramp": ["#0f3b2c", "#3d6b3a", "#8a9a52", "#c9b779", "#e8dccb", "#ffffff"],
        "source": "istat_altimetry", "sources": ["istat_altimetry", "situas"], "year": "2021",
        "description": "Media delle quote del territorio del comune, calcolata da Istat sul modello altimetrico "
        "NASADEM entro i confini al 31 dicembre 2021. Per i comuni nati dalle fusioni successive ({merged}) è la "
        "media dei comuni fusi pesata sulla loro superficie: è una regola di questo progetto, non un dato Istat.",
        "note": "È la media di tutto il territorio del comune, cime e boschi compresi: il paese di solito sta più in "
        "basso. Per la quota del singolo esagono vale il rilievo della mappa.",
    }),
    "landslide": ("landslide", "people", {
        "group": "hazards", "name": "Popolazione in aree a pericolosità da frana", "icon": "l-landslide", "emoji": "🪨",
        "unit": "quota dei residenti", "format": "pct", "scale": "linear", "higher_is": "bad",
        "ramp": ["#14161f", "#2e2a4a", "#5b3466", "#93405f", "#cf6a4a", "#f4b860"],
        "source": "ispra_idrogeo", "sources": ["ispra_idrogeo", "situas"], "year": "2024",
        "description": "Residenti in aree a pericolosità da frana elevata e molto elevata (P3 e P4, mosaicatura ISPRA "
        "2024) diviso i residenti del censimento 2021 sui quali ISPRA calcola l'indicatore. Per i comuni nati da "
        "fusioni dopo i confini del file ({merged}) si sommano i residenti esposti e i residenti dei comuni fusi. "
        "Citazione: {citation}.",
        "note": "Conta chi abita dove la mappa di pericolosità segna un'area a rischio, non le frane avvenute né il "
        "danno atteso. È una quota dei residenti del 2021: il numero di persone è nella tabella dei comuni.",
    }),
    "flood": ("flood", "people", {
        "group": "hazards", "name": "Popolazione in aree a pericolosità da alluvione", "icon": "l-flood", "emoji": "🌊",
        "unit": "quota dei residenti", "format": "pct", "scale": "linear", "higher_is": "bad",
        "ramp": ["#0d1626", "#16304f", "#1f4f7a", "#2f78a6", "#62a9cf", "#c4e4f2"],
        "source": "ispra_idrogeo", "sources": ["ispra_idrogeo", "situas"], "year": "2020",
        "description": "Residenti in aree a pericolosità idraulica media (scenario P2, mosaicatura ISPRA 2020) diviso "
        "i residenti del censimento 2011 sui quali ISPRA calcola l'indicatore. Per i comuni nati da fusioni dopo i "
        "confini del file ({merged}) si sommano i residenti esposti e i residenti dei comuni fusi. Citazione: "
        "{citation}.",
        "note": "La base dei residenti è il censimento 2011 e la mappa di pericolosità è del 2020: chi abita lì da "
        "dopo il 2011 non è contato. È lo scenario di pericolosità media (P2), non un elenco delle alluvioni avvenute.",
    }),
}
# The order of the lenses in lenses.json (land-cover lenses after the altitude).
ORDER = ["density", "growth", "old_age", "income", "productivity", "manufacturing", "tourism", "altitude",
         "forest", "farmland", "developed", "landslide", "flood"]

LAND_NOTE = ("Copertura del suolo vista dal satellite nel 2021 (ESA WorldCover, 10 m), non destinazione urbanistica "
             "né proprietà.")
# Land lenses from the world builder's per-hex land-cover shares (ESA WorldCover), 0..100 → 0..1.
LAND_LENSES = {
    "forest": (
        ["forest"],
        {
            "name": "Bosco", "icon": "l-forest", "emoji": "🌲",
            "ramp": ["#0b1f0f", "#14401c", "#1f6b2b", "#3a9443", "#7fc07a", "#d5efcd"],
            "description": "Quota della terra dell'esagono coperta da alberi (ESA WorldCover, classe 10).",
            "note": LAND_NOTE + " Conta gli alberi, non il bosco come categoria: possono rientrarvi frutteti e "
            "filari alberati.",
        },
    ),
    "farmland": (
        ["crop", "pasture"],
        {
            "name": "Coltivi, prati e pascoli", "icon": "l-farmland", "emoji": "🚜",
            "ramp": ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
            "description": "Quota della terra dell'esagono a coltivi oppure a prati e pascoli (ESA WorldCover, "
            "classi 40 e 30). Vigneti e frutteti possono risultare tra gli alberi o tra gli arbusti.",
            "note": LAND_NOTE + " Le praterie d'alta quota rientrano tra prati e pascoli.",
        },
    ),
    "developed": (
        ["developed"],
        {
            "name": "Edificato", "icon": "l-developed", "emoji": "🏙️",
            "ramp": ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
            "description": "Quota della terra dell'esagono coperta da edifici, strade e altre superfici artificiali "
            "(ESA WorldCover, classe 50).",
            "note": LAND_NOTE + " Giardini, parchi e viali alberati in città non contano come edificato.",
        },
    ),
}


def _merged_names(merges: dict, names: dict) -> str:
    return ", ".join(names[c] for c in sorted(merges, key=lambda c: names[c])) or "nessuno"


def comune_lens_texts(metrics: dict, merges: dict, payloads: dict) -> dict[str, dict]:
    """The placeholders of COMUNE_LENSES' texts, from the data."""
    cm = payloads["_comuni"]["comuni"]
    names = {c: r["name"] for c, r in cm.items()}
    tour = payloads["istat_tourism"]["data"]
    flags = sorted({r["flag"] for r in tour["comuni"].values() if r.get("flag")})
    if len(flags) != 1:
        raise ValueError(f"istat_tourism: expected one flag on the {tour['year']} rows, got {flags}")
    ispra = payloads["ispra_idrogeo"]["data"]
    top = max(metrics.values(), key=lambda m: abs(m["growth"]))
    supp = sorted(c for c, m in metrics.items() if m["productivity"] is None)
    return {
        "growth": {"max_growth_note": f"il valore più lontano dallo zero è {top['growth'] * 100:+.1f}%".replace(".", ",")
                   + f" a {names[next(c for c, m in metrics.items() if m is top)]}, {_n(top['population'])} residenti"},
        "productivity": {"suppressed": " e ".join(names[c] for c in supp) or "nessuno"},
        "tourism": {"flag": flags[0], "flag_text": tour["flags"][flags[0]].rstrip("."),
                    "n_missing": sum(1 for m in metrics.values() if m["nights"] is None), "n_comuni": len(metrics)},
        "altitude": {"merged": _merged_names(merges.get("istat_altimetry", {}), names)},
        "landslide": {"merged": _merged_names(merges.get("ispra_idrogeo", {}), names), "citation": ispra["citations"][0]},
        "flood": {"merged": _merged_names(merges.get("ispra_idrogeo", {}), names), "citation": ispra["citations"][1]},
    }


def comune_lenses(world: dict, metrics: dict, texts: dict) -> list[dict]:
    """The ten municipal lenses (values per hex), in COMUNE_LENSES order."""
    grid = HexGrid(**world["grid"])
    samples = world["county_samples"]
    codes = world["counties"]
    people = [metrics[c]["population"] for c in codes]
    parts = hex_parts(samples, people)
    hex_area = 1.5 * math.sqrt(3) * grid.radius**2
    lenses = []
    for lid, (metric, weight, meta) in COMUNE_LENSES.items():
        if weight == "density":
            values = density_values(parts, samples, hex_area)
        else:
            values = spread(parts, [metrics[c][metric] for c in codes], weight)
        lens = {"id": lid, **meta, "values": [_round(v, meta["format"]) for v in values]}
        fill = texts.get(lid, {})
        lens["description"] = lens["description"].format(**fill) + (AREA_SPREAD if weight == "area" else "" if
                                                                     weight == "density" else POP_SPREAD)
        lens["note"] = lens["note"].format(**fill)
        lenses.append(lens)
    return lenses


def land_lenses(world: dict) -> list[dict]:
    owner, pct, cover = world["owner"], world["pct"], world["cover"]
    out = []
    for lid, (keys, meta) in LAND_LENSES.items():
        values = [  # cover 0 = no land pixels: no data, not 0%
            round(sum(pct[k][i] for k in keys) / 100, 2) if owner[i] >= 0 and cover[i] else None
            for i in range(len(owner))
        ]
        out.append(
            {
                "id": lid, "group": "land", **meta, "unit": "quota della terra", "format": "pct",
                "scale": "linear", "higher_is": "neutral", "source": "worldcover", "sources": ["worldcover"],
                "year": "2021", "values": values,
            }
        )
    return out


def _stats(vals: list) -> str:
    v = sorted(x for x in vals if x is not None)
    return f"min {v[0]}, median {v[len(v) // 2]}, max {v[-1]}" if v else "no values"


def build() -> None:
    world = load_interim("_world")
    metrics, merges, payloads = load_metrics()
    if set(world["counties"]) != set(metrics):
        raise ValueError("_world counties and _comuni codes differ")
    texts = comune_lens_texts(metrics, merges, payloads)
    by_id = {l["id"]: l for l in comune_lenses(world, metrics, texts) + land_lenses(world)}
    lenses = [by_id[i] for i in ORDER]
    for lens in lenses:
        if lens["id"] == "growth":
            lens["domain"] = symmetric_domain(lens["values"])
            lens["description"] += SYMMETRIC_NOTE
        else:
            lens["domain"] = percentile_domain(lens["values"], lens["scale"] == "log")
            lens["description"] += DOMAIN_NOTE
    groups = [g for g in GROUPS if any(l["group"] == g["id"] for l in lenses)]
    vintage = "Comuni ai confini del 1° gennaio 2026; dati 2019–2025 (anno indicato in ogni lente)"
    write_web("lenses.json", {"vintage": vintage, "groups": groups, "lenses": lenses})
    for lens in lenses:
        m = lens["id"] if lens["id"] in COMUNE_LENSES else None
        muni = f"; municipalities: {_stats([metrics[c][COMUNE_LENSES[m][0]] for c in metrics])}, " \
               f"{sum(1 for x in metrics.values() if x[COMUNE_LENSES[m][0]] is None)} null" if m else ""
        print(f"    {lens['id']}: domain {lens['domain']}; hexes {_stats(lens['values'])}{muni}")
    for src, mg in merges.items():
        print(f"    {src}: {len(mg)} merged 2026 municipalities: {sorted(mg)}")


# ---------------------------------------------------------------- check

PLAUSIBLE = {  # municipal value ranges outside which something is wrong with the data or the formula
    # old_age: a hamlet with 6 children and 85 residents over 65 reaches 1,417, a real value; the bound only
    # catches a formula error (e.g. the bands swapped or a share instead of "per 100")
    "density": (0.5, 10_000), "growth": (-0.5, 0.5), "old_age": (20, 5_000), "income": (8_000, 60_000),
    "productivity": (5_000, 400_000), "manufacturing": (0, 1), "tourism": (0, 2_000), "altitude": (-5, 3_000),
    "landslide": (0, 1), "flood": (0, 1),
}
NULL_EXPECTED = {  # lens → why a municipality may be null (anything else is a FAIL)
    "productivity": "valore aggiunto oscurato da Istat",
    "tourism": "comune sotto la soglia di riservatezza (nessuna riga)",
}
SPOT_TOLERANCE = 1e-6


def _spot_rows(interim_dir: Path) -> list[tuple[str, str, float | None, float | None]] | None:
    """[(code, lens, value recomputed from the raw interims, value from the builder's formula)] for three
    municipalities chosen by rule: the most and the least populated in 2025 and the most populated of those created
    by a merger after the oldest geography of the sources (2021). None when the interims are not there."""
    def raw(name):
        p = interim_dir / f"{name}.json"
        return json.loads(p.read_text())["data"] if p.exists() else None

    pop, cm, situas = raw("istat_population"), raw("_comuni"), raw("situas")
    others = {n: raw(n) for n in ("mef_irpef", "istat_altimetry", "ispra_idrogeo", "istat_tourism", "istat_sbs",
                                  "istat_asia")}
    if not (pop and cm and situas and all(others.values())):
        return None
    cw = situas["crosswalk"]
    p25, p19 = pop["comuni"]["2025"], pop["comuni"]["2019"]
    by_pop = sorted(p25, key=lambda c: p25[c]["total"])
    alt = others["istat_altimetry"]["comuni"]
    merged = sorted({cw[c] for c in alt if cw.get(c, c) != c}, key=lambda c: -p25[c]["total"])
    chosen = [by_pop[-1], by_pop[0]] + merged[:1]

    def parts(rows, code):
        return [c for c in rows if cw.get(c, c) == code]

    metrics = comune_metrics(cm["comuni"], cw, others["mef_irpef"]["comuni"], alt, others["ispra_idrogeo"]["comuni"],
                             others["istat_tourism"]["comuni"])[0]
    out = []
    for code in chosen:
        m = metrics[code]
        p = p25[code]["total"]
        p0 = sum(p19[c]["total"] for c in parts(p19, code))
        b = p25[code]["bands"]
        irp = [others["mef_irpef"]["comuni"][c] for c in parts(others["mef_irpef"]["comuni"], code)]
        al = [alt[c] for c in parts(alt, code)]
        hz = [others["ispra_idrogeo"]["comuni"][c] for c in parts(others["ispra_idrogeo"]["comuni"], code)]
        tr = others["istat_tourism"]["comuni"]
        nights = [tr[c]["nights"] for c in parts(tr, code)]
        sbs = [others["istat_sbs"]["comuni"][c] for c in parts(others["istat_sbs"]["comuni"], code)]
        va = None if any(s["value_added"] is None for s in sbs) else sum(s["value_added"] for s in sbs)
        pe = None if any(s["persons_employed"] is None for s in sbs) else sum(s["persons_employed"] for s in sbs)
        asia = others["istat_asia"]["comuni"][code]
        want = {
            "density": p / situas["comuni"][code]["area_km2"],
            "growth": p / p0 - 1,
            "old_age": 100 * b["65_plus"] / b["0_14"],
            "income": sum(r["income_total"] for r in irp) / sum(r["taxpayers"] for r in irp),
            "productivity": va / pe if va is not None and pe else None,
            "manufacturing": asia["sections"].get("C", 0) / asia["total"],
            "tourism": sum(nights) / p if nights else None,
            "altitude": sum(r["mean"] * r["area_km2"] for r in al) / sum(r["area_km2"] for r in al),
            "landslide": sum(r["landslide_p3p4"] for r in hz) / sum(r["pop_2021"] for r in hz),
            "flood": sum(r["flood_p2"] for r in hz) / sum(r["pop_2011"] for r in hz),
        }
        out += [(code, k, v, m[k]) for k, v in want.items()]
    return out


def check(web_dir) -> list[tuple[str, str]]:
    """Every lens has a year, a source and a caveat; municipal values in plausible ranges with their nulls explained
    (from counties.json); spot values recomputed from the interims (only for the pipeline's own web/data)."""
    path = Path(web_dir) / "lenses.json"
    if not path.exists():
        return [("NOTE", "lenses.json missing (pipeline.check reports it)")]
    doc = json.loads(path.read_text())
    out = []
    lenses = [l for l in doc.get("lenses", []) if isinstance(l, dict)]
    bad = [l.get("id") for l in lenses
           if not (isinstance(l.get("year"), str) and l["year"].strip() and isinstance(l.get("source"), str)
                   and l["source"] and isinstance(l.get("note"), str) and l["note"].strip())]
    out.append(("FAIL", f"lenses without year, source or caveat (note): {bad}") if bad else
               ("PASS", f"all {len(lenses)} lenses have a year, a source and a caveat (note)"))
    by_id = {l.get("id"): l for l in lenses}
    expected = set(COMUNE_LENSES) | set(LAND_LENSES)
    missing = sorted(expected - set(by_id))
    if missing:
        out.append(("NOTE", f"lenses not in this file: {missing}"))
    for lid in COMUNE_LENSES:
        lens = by_id.get(lid)
        if lens is None:
            continue
        srcs = lens.get("sources") or []
        if lens.get("source") not in srcs:
            out.append(("FAIL", f"lens {lid}: source {lens.get('source')!r} is not among sources {srcs}"))
        vals = sorted(v for v in lens.get("values") or [] if v is not None)
        if vals:
            out.append(("PASS", f"lens {lid} ({lens.get('year')}): {len(vals)} hexes, min {vals[0]}, median "
                                f"{vals[len(vals) // 2]}, max {vals[-1]}, domain {lens.get('domain')}"))

    cpath = Path(web_dir) / "counties.json"
    if cpath.exists():
        out += _municipal_lines(json.loads(cpath.read_text()))
    else:
        out.append(("NOTE", "counties.json missing: municipal ranges and nulls not checked"))

    if Path(web_dir).resolve() != WEB_DATA.resolve():
        out.append(("NOTE", "spot values not recomputed (not the pipeline's own web/data)"))
        return out
    rows = _spot_rows(INTERIM)
    if rows is None:
        out.append(("NOTE", "spot values not recomputed: interims missing"))
        return out
    wrong = [(c, k, w, g) for c, k, w, g in rows
             if (w is None) != (g is None) or (w is not None and abs(w - g) > SPOT_TOLERANCE * max(1, abs(w)))]
    codes = sorted({c for c, *_ in rows})
    out.append(("FAIL", f"spot values differ from the interims: {wrong[:5]}") if wrong else
               ("PASS", f"spot values recomputed from the interims for {codes}: {len(rows)} values agree"))
    return out


def _municipal_lines(doc: dict) -> list[tuple[str, str]]:
    cols = doc.get("columns") or []
    rows = doc.get("rows") or []
    if not all(k in cols for k in PLAUSIBLE):
        return [("NOTE", "counties.json has no lens columns: municipal ranges not checked")]
    out = []
    j = {k: cols.index(k) for k in cols}
    for key, (lo, hi) in PLAUSIBLE.items():
        vals = [(r[j["geoid"]], r[j[key]]) for r in rows]
        nulls = [g for g, v in vals if v is None]
        off = [(g, v) for g, v in vals if v is not None and not lo <= v <= hi]
        if off:
            out.append(("FAIL", f"{key}: {len(off)} municipalities outside {lo}…{hi}: {off[:5]}"))
        if nulls and key not in NULL_EXPECTED:
            out.append(("FAIL", f"{key}: {len(nulls)} unexplained null municipalities: {nulls[:5]}"))
        elif nulls:
            out.append(("NOTE", f"{key}: {len(nulls)} null municipalities ({NULL_EXPECTED[key]})"))
    out.append(("PASS", f"municipal lens values within plausible ranges for {len(rows)} municipalities"
                if not any(lv == "FAIL" for lv, _ in out) else "municipal ranges checked"))
    return out
