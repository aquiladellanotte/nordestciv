"""Municipalities (comuni): every municipal figure brought to the 842 codes of 1 January 2026, before any sum.

Saves interim "_comuni" for the cities, states and citizens builders (SPEC section 5, rule 5). Each source is
published in its own year's municipal geography: population 2019 in the 863 codes of 31 December 2018, value added
2023 and the census 2021 in the 845 codes of 2021-2023, ASIA 2024 already in the 842 current codes. The Situas
crosswalk (`situas.crosswalk`, old code → 2026 code) carries each old code to its 2026 municipality; codes created
after 2018 are not in it and are their own target. Between 2019 and 2026 there were only mergers, so the values of
the merged municipalities add up. A suppressed (null) part makes the merged value null and the record says so: a
suppressed value is never reconstructed (SPEC section 9, rule 4).
"""

from __future__ import annotations

from ..core.store import load_interim, save_interim

REQUIRES = ["situas", "istat_population", "istat_sbs", "istat_asia", "istat_census_jobs"]
PRODUCES = ["_comuni"]

BANDS = ["0_14", "15_17", "18_34", "35_64", "65_plus"]
CENSUS_KEYS = ["total", "A", "0011", "0026", "0091", "0092", "0093"]


def target(code: str, crosswalk: dict[str, str], current) -> str:
    """The 2026 code a municipality code of any year since 2018 now belongs to; KeyError for an unknown code."""
    t = crosswalk.get(code)
    if t is not None:
        return t
    if code in current:
        return code
    raise KeyError(f"municipality code {code} is neither in the crosswalk nor one of the {len(current)} current codes")


def _add(a, b):
    """a + b for numbers or {key: number} dicts with the same keys; None (suppressed) wins."""
    if a is None or b is None:
        return None
    if isinstance(a, dict):
        if set(a) != set(b):
            raise ValueError(f"cannot add records with different keys: {sorted(a)} vs {sorted(b)}")
        return {k: _add(a[k], b[k]) for k in a}
    return a + b


def _has_null(v) -> bool:
    return v is None or (isinstance(v, dict) and any(_has_null(x) for x in v.values()))


def harmonise(values: dict, crosswalk: dict[str, str], current) -> tuple[dict, dict[str, list[str]], set[str]]:
    """Bring {code: value} from an older geography to the current codes.

    Returns (values by current code, {current code: [source codes]} for every target made of more than one code
    or of a different code, set of current codes whose value has a suppressed (null) part). Every current code must
    receive a value: a source that misses one raises.
    """
    out: dict = {}
    parts: dict[str, list[str]] = {}
    suppressed: set[str] = set()
    for code in sorted(values):
        t = target(code, crosswalk, current)
        v = values[code]
        if _has_null(v):
            suppressed.add(t)
        out[t] = _add(out[t], v) if t in out else v
        parts.setdefault(t, []).append(code)
    missing = set(current) - set(out)
    if missing:
        raise ValueError(f"{len(missing)} current municipalities get no value, e.g. {sorted(missing)[:5]}")
    merged = {t: codes for t, codes in parts.items() if codes != [t]}
    return out, merged, suppressed


def build() -> None:
    situas = load_interim("situas")
    pop = load_interim("istat_population")
    sbs = load_interim("istat_sbs")
    asia = load_interim("istat_asia")
    census = load_interim("istat_census_jobs")
    comuni, crosswalk, comune_sll = situas["comuni"], situas["crosswalk"], situas["comune_sll"]
    current = set(comuni)

    if set(asia["comuni"]) != current:
        raise ValueError(f"ASIA codes differ from the {len(current)} current municipalities: "
                         f"{sorted(set(asia['comuni']) ^ current)[:5]}")
    if set(comune_sll) != current:
        raise ValueError("situas comune_sll does not cover exactly the current municipalities")

    years = [str(y) for y in pop["years"]]
    latest = years[-1]
    population: dict[str, dict[str, int]] = {}
    merges: dict[str, dict] = {}
    for y in years:
        src = pop["comuni"][y]
        vals, merged, supp = harmonise({c: r["total"] for c, r in src.items()}, crosswalk, current)
        if supp:
            raise ValueError(f"population {y}: null values for {sorted(supp)[:5]}")
        published = sum(pop["provinces"][y].values())
        if not sum(vals.values()) == sum(r["total"] for r in src.values()) == published:
            raise ValueError(f"population {y}: harmonised sum {sum(vals.values())} != source total {published}")
        population[y] = vals
        if merged:
            merges[f"population_{y}"] = merged
    for prov, total in pop["provinces"][latest].items():
        got = sum(v for c, v in population[latest].items() if c[:3] == prov)
        if got != total:
            raise ValueError(f"population {latest}, province {prov}: municipal sum {got} != published {total}")
    bands, merged, supp = harmonise({c: r["bands"] for c, r in pop["comuni"][latest].items()}, crosswalk, current)
    if supp or any(sum(bands[c].values()) != population[latest][c] for c in current):
        raise ValueError(f"age bands {latest} do not add up to the population")

    sbs_rows = {c: {"value_added": r["value_added"], "persons_employed": r["persons_employed"]}
                for c, r in sbs["comuni"].items()}
    va, merged_sbs, supp_sbs = harmonise({c: r["value_added"] for c, r in sbs_rows.items()}, crosswalk, current)
    pe, _, _ = harmonise({c: r["persons_employed"] for c, r in sbs_rows.items()}, crosswalk, current)
    # The source's own "suppressed" flag also covers the industry/services split; only a null total counts here.
    if merged_sbs:
        merges[f"sbs_{sbs['year']}"] = merged_sbs

    cen, merged_cen, supp_cen = harmonise(
        {c: {k: r[k] for k in CENSUS_KEYS} for c, r in census["comuni"].items()}, crosswalk, current)
    if supp_cen:
        raise ValueError(f"census {census['year']}: null values for {sorted(supp_cen)[:5]}")
    if merged_cen:
        merges[f"census_{census['year']}"] = merged_cen

    out = {}
    for code in sorted(current):
        m = comuni[code]
        a = asia["comuni"][code]
        suppressed = code in supp_sbs
        out[code] = {
            "code": code,
            "name": m["name"],
            "name_it": m["name_it"],
            "name_other": m["name_other"],
            "province": code[:3],
            "abbr": m["abbr"],
            "area_km2": m["area_km2"],
            "sll": comune_sll[code],
            "population": {y: population[y][code] for y in years},
            "age_bands": bands[code],
            "value_added": None if suppressed else va[code],
            "value_added_suppressed": suppressed,
            "sbs_persons_employed": None if suppressed else pe[code],
            "asia": {"total": a["total"], "sections": a["sections"]},
            "census": cen[code],
        }
    years_meta = {"population": [int(y) for y in years], "age": int(latest), "sbs": sbs["year"],
                  "asia": asia["year"], "census": census["year"]}
    save_interim(
        "_comuni",
        {"years": years_meta, "comuni": out, "merges": merges,
         "provinces_published": {"population": pop["provinces"][latest], "sbs": sbs["provinces"]}},
    )
    n_merged = sum(len(v) for v in merges.values())
    print(f"    {len(out)} municipalities; {n_merged} merged targets across sources; value added suppressed in "
          + (", ".join(f"{c} {comuni[c]['name']}" for c in sorted(supp_sbs)) or "none"))
