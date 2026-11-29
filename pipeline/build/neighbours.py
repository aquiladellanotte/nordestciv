"""Names for the fog: the neighbouring Italian regions and foreign countries that have land in the map window.

**(fork)** The original does not label its foreign land; here the owner asked for it (Phase 5). Every land hex outside
the two regions (`owner == -2` in the world) takes the name of the territory its centre falls in: first the other
Italian regions of the ISTAT boundaries (the same national file the world reads, `istat_boundaries.neighbours`), then
the countries of Natural Earth 1:10m (`natural_earth`, Italian name `NAME_IT`). A territory gets a label when it has at
least MIN_HEXES such hexes. The label's anchor is one of its hexes: the one nearest to the centroid of their centres,
preferring hexes whose six neighbours all belong to the same territory, so the label sits inside it and not on a border.

Reads the `_world` interim only (no world rebuild needed) and writes the small optional file neighbours.json.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from ..core.geo import MapProjection, Shape, ShapeIndex
from ..core.hexgrid import HexGrid
from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "istat_boundaries", "natural_earth"]
PRODUCES = ["neighbours.json"]

FOREIGN = -2  # world owner code of land outside the two regions
MIN_HEXES = 10  # a territory with fewer fog hexes than this gets no label
SOURCES = ["istat_boundaries", "natural_earth"]
RULE = (
    "Ogni esagono di terra fuori dalle due regioni, quello coperto dalla nebbia, prende il nome del territorio in cui "
    "cade il suo centro: una regione italiana secondo i confini Istat al 1° gennaio 2026, altrimenti uno Stato "
    "secondo i confini di Natural Earth alla scala 1:10m, con il suo nome in italiano. Un territorio ha l'etichetta "
    f"se gli appartengono almeno {MIN_HEXES} esagoni. L'etichetta sta su uno dei suoi esagoni: quello più vicino al "
    "baricentro dei loro centri, preferendo gli esagoni i cui sei vicini sono tutti dello stesso territorio."
)


def territories(world: dict, bounds: dict, ne: dict) -> tuple[list[dict], list[int]]:
    """Per territory with at least one fog hex: {id, kind, name, cells}; and the fog hexes left without a territory."""
    grid, proj = HexGrid(**world["grid"]), MapProjection(**world["projection"])
    regions = bounds.get("neighbours", [])
    countries = ne.get("countries", [])
    reg_idx = ShapeIndex([Shape(r["rings"]) for r in regions], cell_km=10.0)  # UTM km
    cty_idx = ShapeIndex([Shape(c["rings"]) for c in countries], cell_km=0.5)  # degrees
    found: dict[str, dict] = {}
    unnamed = []
    for i, o in enumerate(world["owner"]):
        if o != FOREIGN:
            continue
        x, y = grid.center(*grid.col_row(i))
        k = reg_idx.locate(*proj.to_utm(x, y))
        if k >= 0:
            r = regions[k]
            t = found.setdefault(r["code"], {"id": r["code"], "kind": "region", "name": r["name"], "cells": []})
        else:
            k = cty_idx.locate(*proj.inverse(x, y))
            if k < 0:
                unnamed.append(i)
                continue
            c = countries[k]
            t = found.setdefault(c["code"], {"id": c["code"], "kind": "country", "name": c["name"], "cells": []})
        t["cells"].append(i)
    return list(found.values()), unnamed


def anchor(cells: list[int], grid: HexGrid) -> int:
    """The territory's hex nearest to the centroid of its hex centres, among its inner hexes (all six neighbours in
    the territory) if it has any; ties go to the lower index."""
    own = set(cells)
    centres = {i: grid.center(*grid.col_row(i)) for i in cells}
    cx = sum(p[0] for p in centres.values()) / len(cells)
    cy = sum(p[1] for p in centres.values()) / len(cells)
    inner = [i for i in cells if len(nb := grid.neighbours(i)) == 6 and all(n in own for n in nb)]
    pool = inner or cells
    return min(pool, key=lambda i: (math.dist(centres[i], (cx, cy)), i))


def build() -> None:
    world = load_interim("_world")
    bounds = load_interim_payload("istat_boundaries")
    ne = load_interim_payload("natural_earth")
    grid = HexGrid(**world["grid"])
    found, unnamed = territories(world, bounds["data"], ne["data"])
    labels, small = [], []
    for t in sorted(found, key=lambda t: (-len(t["cells"]), t["id"])):
        if len(t["cells"]) < MIN_HEXES:
            small.append({"id": t["id"], "kind": t["kind"], "name": t["name"], "hexes": len(t["cells"])})
            continue
        cell = anchor(t["cells"], grid)
        x, y = grid.center(*grid.col_row(cell))
        labels.append({"id": t["id"], "kind": t["kind"], "name": t["name"], "hexes": len(t["cells"]), "cell": cell,
                       "x": round(x, 2), "y": round(y, 2)})
    for lab in labels:
        print(f"    {lab['name']:24} {lab['hexes']:5} hexes, label on cell {lab['cell']} ({lab['x']}, {lab['y']})")
    for s in small:
        print(f"    {s['name']:24} {s['hexes']:5} hexes: under {MIN_HEXES}, no label")
    write_web("neighbours.json", {
        "version": 1,
        "vintage": {"regions": bounds.get("vintage"), "countries": ne.get("vintage")},
        "sources": SOURCES,
        "rule": RULE,
        "min_hexes": MIN_HEXES,
        "labels": labels,
        "below_min": small,
        "unnamed_hexes": len(unnamed),
    })


# --- checks (run by `pipeline check`, see docs/DATA_CONTRACTS.md "Builder checks") -----------------


def check(web_dir: Path) -> list[tuple[str, str]]:
    web_dir = Path(web_dir)
    path = web_dir / "neighbours.json"
    if not path.exists():
        return [("NOTE", "neighbours.json not built (optional; run: build neighbours)")]
    doc = json.loads(path.read_text())
    missing = [k for k in ("version", "vintage", "sources", "rule", "min_hexes", "labels") if k not in doc]
    if missing:
        return [("FAIL", f"neighbours.json lacks {missing}")]
    out: list[tuple[str, str]] = []
    labels = doc["labels"]
    bad_names = [lab.get("id") for lab in labels if not str(lab.get("name") or "").strip()]
    out.append(("FAIL" if bad_names else "PASS",
                f"neighbours.json: {len(labels)} labels, every one with a name" + (f" (not: {bad_names})" if bad_names else "")))
    ids = [lab.get("id") for lab in labels]
    if len(set(ids)) != len(ids) or any(lab.get("kind") not in ("region", "country") for lab in labels):
        out.append(("FAIL", f"neighbours.json: duplicate ids or unknown kinds in {ids}"))
    few = [lab["id"] for lab in labels if not isinstance(lab.get("hexes"), int) or lab["hexes"] < doc["min_hexes"]]
    if few:
        out.append(("FAIL", f"neighbours.json: labels under min_hexes {doc['min_hexes']}: {few}"))
    wpath = web_dir / "world.json"
    world = json.loads(wpath.read_text()) if wpath.exists() else None
    if not world or "grid" not in world or "owner" not in world:
        return out + [("NOTE", "neighbours.json: world.json unavailable, cell checks skipped")]
    grid, owner = HexGrid(**world["grid"]), world["owner"]
    width, height = world.get("width"), world.get("height")
    wrong = []
    for lab in labels:
        c = lab.get("cell")
        if not isinstance(c, int) or not 0 <= c < grid.size:
            wrong.append(f"{lab.get('name')}: cell {c!r} outside the grid")
            continue
        x, y = grid.center(*grid.col_row(c))
        if owner[c] != FOREIGN:
            wrong.append(f"{lab['name']}: cell {c} is not fog land (owner {owner[c]})")
        if abs(x - lab.get("x", math.inf)) > 0.01 or abs(y - lab.get("y", math.inf)) > 0.01:
            wrong.append(f"{lab['name']}: x, y are not the centre of cell {c}")
        if width is not None and height is not None and not (0 <= x <= width and 0 <= y <= height):
            wrong.append(f"{lab['name']}: ({x:.1f}, {y:.1f}) outside the map window")
    out.append(("FAIL" if wrong else "PASS",
                "neighbours.json: every label sits on a fog land hex inside the map window"
                + (f" (not: {'; '.join(wrong)})" if wrong else "")))
    return out
