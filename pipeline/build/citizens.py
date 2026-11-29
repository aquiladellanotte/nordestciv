"""Citizens: each city's mix of people for the City View's person icons.

Ported from the original (ACS 1-year tables). Version 1 of this map fills only the age row, from Istat's resident
population by age on 1 January of the latest year (`_comuni` age bands, summed over the city's member municipalities
inside the regions): children 0-17, young adults 18-34, middle-aged 35-64, elders 65+. The other rows (workforce,
commute, education, nativity) have no municipal source in version 1 (agreed with Filippo) and are null for every
city and for the national row, never zeros.

Icon counts (`figures`) are computed here with largest-remainder rounding, so each row's figures add up exactly to
its icon count and the frontend only draws them. The national row is the two regions together.

`specialists` lists the categories whose share is at least SPECIALIST_HIGH or at most SPECIALIST_LOW times the
national share (up to MAX_HIGH over-represented, strongest first, then up to MAX_LOW under-represented; categories
under MIN_SHARE in both the city and the nation are skipped as noise). `reliable` is true everywhere: the figures are
registry counts, not survey estimates.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

REQUIRES = ["_comuni", "cities.json"]
PRODUCES = ["citizens.json"]

FIGURES = {"workforce": 20, "age": 10, "commute": 10}
SPECIALIST_HIGH = 1.5
SPECIALIST_LOW = 0.67
MIN_SHARE = 0.01
MAX_HIGH, MAX_LOW = 4, 2  # specialists kept: the strongest over- and under-represented categories


def _it(x: float) -> str:
    """A ratio in Italian notation for the rule text: 1.5 -> "1,5"."""
    return f"{x:g}".replace(".", ",")


NO_SOURCE = "Nessuna fonte comunale nella versione 1: riga vuota (null)"


def _g(key, label, icon, bands=None):
    """A category: `bands` = the `_comuni` age bands it adds (None for the rows without a source)."""
    lines = f"Istat, popolazione residente per età: classi {' + '.join(b.replace('_plus', '+').replace('_', '–') for b in bands)}" if bands else NO_SOURCE
    return {"key": key, "label": label, "icon": icon, "lines": lines, "_bands": bands}


GROUPS = {
    "workforce": [
        _g("executive", "Dirigenti e imprenditori", "c-executive"),
        _g("engineer", "Ingegneri, informatici e scienziati", "c-engineer"),
        _g("scholar", "Insegnanti, giuristi, artisti e giornalisti", "c-scholar"),
        _g("healer", "Professioni sanitarie", "c-healer"),
        _g("service", "Servizi alle persone (ristorazione, pulizie, cura, sicurezza)", "c-service"),
        _g("clerk", "Commercio e impiego d'ufficio", "c-clerk"),
        _g("farmer", "Agricoltori, pescatori e forestali", "c-farmer"),
        _g("builder", "Edili e manutentori", "c-builder"),
        _g("maker", "Operai di fabbrica, trasporti e magazzino", "c-maker"),
    ],
    "age": [
        _g("child", "Bambini e ragazzi (0–17 anni)", "c-child", ["0_14", "15_17"]),
        _g("young", "Giovani adulti (18–34)", "c-young", ["18_34"]),
        _g("midlife", "Età di mezzo (35–64)", "c-midlife", ["35_64"]),
        _g("elder", "Anziani (65 e oltre)", "c-elder", ["65_plus"]),
    ],
    "commute": [
        _g("drove_alone", "Auto da soli", "c-car"),
        _g("carpool", "Auto in compagnia", "c-carpool"),
        _g("transit", "Mezzi pubblici", "c-transit"),
        _g("walk", "A piedi", "c-walk"),
        _g("other", "Bicicletta, moto e altro", "c-bike"),
        _g("home", "Da casa", "c-home"),
    ],
    "education": [
        _g("less_than_hs", "Fino alla licenza media", "c-edu0"),
        _g("high_school", "Diploma", "c-edu1"),
        _g("some_college", "Formazione post-diploma", "c-edu2"),
        _g("bachelors", "Laurea triennale", "c-edu3"),
        _g("graduate", "Laurea magistrale o dottorato", "c-edu4"),
    ],
    "nativity": [
        _g("born_in_state", "Nati in questa provincia", "c-local"),
        _g("other_state", "Nati in un'altra provincia", "c-newcomer"),
        _g("native_abroad", "Cittadini italiani nati all'estero", "c-abroad"),
        _g("foreign_born", "Nati in un altro paese", "c-immigrant"),
    ],
}
ROW_LABELS = {
    "workforce": "Occupati per professione",
    "age": "Residenti per età",
    "commute": "Occupati per mezzo di trasporto verso il lavoro",
    "education": "Adulti per titolo di studio",
    "nativity": "Residenti per luogo di nascita",
}


def largest_remainder(values: dict[str, float], n: int) -> dict[str, int]:
    """Integer counts summing exactly to n, proportional to `values` (Hamilton's method).

    Ties in the remainders go to the larger value, then to the earlier key, so the result is deterministic.
    Negative values count as 0. All-zero input → all zeros.
    """
    keys = list(values)
    vals = [max(0.0, float(values[k] or 0)) for k in keys]
    total = sum(vals)
    if total <= 0 or n <= 0:
        return {k: 0 for k in keys}
    quotas = [v * n / total for v in vals]
    base = [math.floor(q) for q in quotas]
    left = n - sum(base)
    order = sorted(range(len(keys)), key=lambda i: (-(quotas[i] - base[i]), -vals[i], i))
    for i in order[:left]:
        base[i] += 1
    return dict(zip(keys, base))


def age_bands(recs: list[dict]) -> dict[str, int] | None:
    """The `_comuni` age bands summed over municipality records, or None for no records."""
    if not recs:
        return None
    out: dict[str, int] = {}
    for r in recs:
        for k, v in r["age_bands"].items():
            out[k] = out.get(k, 0) + v
    return out


def row(bands: dict | None, name: str) -> dict | None:
    """A row from summed age bands; None for every row without a source, or no residents."""
    if not bands or any(g["_bands"] is None for g in GROUPS[name]):
        return None
    counts = {g["key"]: sum(bands[b] for b in g["_bands"]) for g in GROUPS[name]}
    total = sum(bands.values())
    if total <= 0 or sum(counts.values()) != total:
        return None
    out = {"total": total, "counts": counts, "shares": {k: round(v / total, 3) for k, v in counts.items()}}
    if name in FIGURES:
        out["figures"] = largest_remainder(counts, FIGURES[name])
    if name == "age":
        out["median"] = None  # no median age by municipality in the source used
    return out


def specialists(r: dict, nat: dict) -> list[dict]:
    hi, lo = [], []
    for name in GROUPS:
        a, b = r.get(name), nat.get(name)
        if not a or not b:
            continue
        for k, n in a["counts"].items():
            s, ns = n / a["total"], b["counts"][k] / b["total"]
            if not ns or (s < MIN_SHARE and ns < MIN_SHARE):
                continue
            ratio = s / ns
            item = {"row": name, "key": k, "share": round(s, 3), "national": round(ns, 3), "ratio": round(ratio, 2)}
            if ratio >= SPECIALIST_HIGH:
                hi.append(item)
            elif ratio <= SPECIALIST_LOW:
                lo.append(item)
    hi.sort(key=lambda x: -x["ratio"])
    lo.sort(key=lambda x: x["ratio"])
    return hi[:MAX_HIGH] + lo[:MAX_LOW]


def full_row(bands: dict | None, nat: dict | None, reliable: bool) -> dict | None:
    parts = {name: row(bands, name) for name in GROUPS}
    if all(v is None for v in parts.values()):
        return None
    if nat is not None:
        parts["specialists"] = specialists(parts, nat)
    parts["reliable"] = reliable
    return parts


def build() -> None:
    cm = load_interim("_comuni")
    comuni = cm["comuni"]
    year = cm["years"]["age"]
    cities = json.loads((WEB_DATA / "cities.json").read_text())
    national = full_row(age_bands(list(comuni.values())), None, True)
    if national is None:
        raise ValueError("_comuni has no age bands for the national row")
    national.pop("reliable", None)
    national["specialists"] = []
    out = {}
    for c in cities:
        out[c["id"]] = full_row(age_bands([comuni[g] for g in c["counties"]]), national, True)
    groups = {name: [{k: v for k, v in g.items() if k != "_bands"} for g in gs] for name, gs in GROUPS.items()}
    doc = {
        "version": 1,
        "vintage": f"Istat, popolazione residente per età al 1° gennaio {year}",
        "year": year,
        "sources": ["istat_population"],
        "figures": dict(FIGURES),
        "rows": dict(ROW_LABELS),
        "groups": groups,
        "rule": {
            "specialist_high": SPECIALIST_HIGH, "specialist_low": SPECIALIST_LOW, "min_share": MIN_SHARE,
            "max_high": MAX_HIGH, "max_low": MAX_LOW,
            "text": f"Le figure sono arrotondate con il metodo dei resti più grandi, così ogni riga torna esatta. Uno "
                    f"specialista è una categoria la cui quota è almeno {_it(SPECIALIST_HIGH)} volte o al massimo "
                    f"{_it(SPECIALIST_LOW)} volte quella del Nord-Est (si saltano le categorie sotto l'{MIN_SHARE:.0%} "
                    f"sia qui sia nel Nord-Est); se ne elencano fino a {MAX_HIGH} sopra e {MAX_LOW} sotto. Nella "
                    f"versione 1 c'è solo la riga dell'età: le altre righe non hanno una fonte comunale e sono vuote. "
                    f"Il Nord-Est è la somma dei comuni delle due regioni; le città sommano solo i loro comuni dentro "
                    f"le due regioni.",
        },
        "national": national,
        "cities": out,
    }
    write_web("citizens.json", doc)
    print(f"    {len(out)} cities; age row only ({year}), other rows null")


# ---------------------------------------------------------------------------------------------- check


def _check_row(cid: str, r: dict, bad) -> None:
    for name in GROUPS:
        if name not in r:
            bad(f"{cid}: missing row {name!r}")
            continue
        v = r[name]
        if v is None:
            continue
        keys = [g["key"] for g in GROUPS[name]]
        if list(v.get("counts", {})) != keys or list(v.get("shares", {})) != keys:
            bad(f"{cid}: {name} categories differ from groups")
            continue
        if any(x is None or x < 0 for x in v["counts"].values()):
            bad(f"{cid}: {name} has negative or null counts")
        if sum(v["counts"].values()) != v["total"]:
            bad(f"{cid}: {name} counts sum {sum(v['counts'].values())} != total {v['total']}")
        if name in FIGURES:
            f = v.get("figures") or {}
            if list(f) != keys or sum(f.values()) != FIGURES[name]:
                bad(f"{cid}: {name} figures must cover every category and sum to {FIGURES[name]}")


def check(web_dir: Path) -> list[tuple[str, str]]:
    web_dir = Path(web_dir)
    p = web_dir / "citizens.json"
    if not p.exists():
        return [("NOTE", "citizens.json: missing (optional, skipped)")]
    out: list[tuple[str, str]] = []
    bad = lambda m: out.append(("FAIL", f"citizens.json: {m}"))  # noqa: E731
    try:
        doc = json.loads(p.read_text())
    except ValueError as exc:
        return [("FAIL", f"citizens.json: invalid JSON ({exc})")]
    if not isinstance(doc, dict):
        return [("FAIL", "citizens.json: top level is not an object")]
    for k in ("version", "vintage", "year", "sources", "figures", "groups", "national", "cities"):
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
            out.append(("WARN", f"citizens.json: sources missing from sources.json: {sorted(set(doc['sources']) - known)}"))
    if doc["version"] != 1:
        bad(f"version {doc['version']!r} != 1")
    if doc["figures"] != FIGURES:
        bad(f"figures {doc['figures']} != {FIGURES}")
    for name, gs in GROUPS.items():
        got = [g.get("key") for g in doc["groups"].get(name, [])]
        if got != [g["key"] for g in gs]:
            bad(f"groups.{name} keys {got} differ from the contract")
        for g in doc["groups"].get(name, []):
            if not g.get("label") or not g.get("lines"):
                bad(f"groups.{name}.{g.get('key')}: label and lines are required")
    if not isinstance(doc["national"], dict):
        bad("national row missing")
    else:
        _check_row("national", doc["national"], bad)
    cities = doc["cities"] if isinstance(doc["cities"], dict) else {}
    cp = web_dir / "cities.json"
    if cp.exists():
        try:
            ids = {c.get("id") for c in json.loads(cp.read_text()) if isinstance(c, dict)}
        except (ValueError, TypeError, AttributeError):
            ids = None
        if ids is not None:
            if ids - set(cities):
                bad(f"{len(ids - set(cities))} cities.json ids missing, e.g. {sorted(ids - set(cities))[:3]}")
            if set(cities) - ids:
                bad(f"{len(set(cities) - ids)} ids not in cities.json")
    n_null = 0
    row_null = {name: 0 for name in GROUPS}
    for cid, r in cities.items():
        if r is None:
            n_null += 1
            continue
        _check_row(cid, r, bad)
        for name in GROUPS:
            if r.get(name) is None:
                row_null[name] += 1
        if not isinstance(r.get("reliable"), bool):
            bad(f"{cid}: reliable must be a boolean")
    if any(lv == "FAIL" for lv, _ in out[:50]):
        return out[:50]
    out.append(("PASS", f"citizens.json: {len(cities)} cities, {n_null} without any row"))
    out.append(("NOTE", "citizens.json: cities without a row (no source in version 1): "
                + ", ".join(f"{k} {v}" for k, v in row_null.items())))
    return out
