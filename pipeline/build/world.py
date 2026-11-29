"""The map itself: hex grid, land/water, relief, land cover, residents, provinces, municipalities, rivers.

Also saves interim "_world" (grid + projection + per-cell province/municipality/water/cover/residents)
so the other builders can drop their data onto the same hexes.

Field names follow the original data contract: a "state" is a province, a "county" is a municipality (comune).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from operator import mul
from pathlib import Path

from ..core.geo import Laea, MapProjection, Shape, ShapeIndex
from ..core.hexgrid import SQRT3, HexGrid
from ..core.paths import RAW
from ..core.region import HEX_KM, LAT, LON, MARGIN_KM
from ..core.store import load_interim, save_interim, write_web
from ..core.tiff import Tiff

REQUIRES = ["istat_boundaries", "situas", "copernicus_dem", "worldcover", "osm_rivers", "istat_pop_grid"]
PRODUCES = ["_world", "world.json"]

HEX_AREA_KM2 = 1.5 * SQRT3 * HEX_KM * HEX_KM

# Cell owner codes (besides province index >= 0)
WATER, FOREIGN = -1, -2

# --- tables (written to world.json so the frontend and Almanac read one definition) ---------

LAND, OCEAN, COAST, LAKE = range(4)
WATER_MIN_SHARE = 0.5  # share of a hex's land-cover pixels that are water before the hex is water
LAKE_MIN_ALT_M = 3  # a water hex whose lowest elevation sample is at least this high is a lake, not sea or lagoon
COAST_HEXES = 4  # sea within this many hexes of land is "coast" (no depth data is used)
LAND_MIN_RESIDENTS = 3000  # a water hex inside the regions' outlines with at least this many residents is land


def _it(n: int) -> str:
    """A whole number in Italian notation (1.500). Only the number: the separators of the sentence around it stay."""
    return f"{n:,}".replace(",", ".")


_LAND_MIN = _it(LAND_MIN_RESIDENTS)
WATER_TABLE = [
    {"id": LAND, "name": "Terra", "rule": "Meno di metà dei pixel WorldCover dell'esagono sono acqua permanente (classe 80) o mare aperto (nessun dato), "
     f"oppure l'esagono sta dentro i confini delle due regioni e ha almeno {_LAND_MIN} residenti."},
    {"id": OCEAN, "name": "Mare aperto", "color": "#1b4266", "rule": f"Mare a più di {COAST_HEXES} esagoni dalla terra."},
    {"id": COAST, "name": "Costa e laguna", "color": "#2d6d97", "rule": f"Mare o laguna entro {COAST_HEXES} esagoni dalla terra."},
    {"id": LAKE, "name": "Lago", "color": "#3a80b0", "rule": f"Esagono d'acqua la cui quota minima nel modello Copernicus è di almeno {LAKE_MIN_ALT_M} m: mare e laguna stanno a quota 0."},
]
WATER_NOTE = (
    "Terra e acqua vengono dall'uso del suolo ESA WorldCover (10 m), non dai confini amministrativi: i confini ISTAT "
    "comprendono la laguna di Venezia e la sponda veneta del lago di Garda. Un esagono è acqua quando almeno metà dei "
    f"suoi pixel lo sono, a meno che stia dentro i confini delle due regioni e vi abitino almeno {_LAND_MIN} persone "
    "secondo la griglia di popolazione del censimento 2021: così restano terra le strisce abitate più strette di mezzo "
    "esagono, come il Lido di Venezia e Chioggia. Non si usano dati di profondità: la distinzione tra costa e mare "
    "aperto dipende solo dalla distanza dalla terra."
)

FLAT, HILLS, MOUNTAINS, PEAKS = range(4)
RELIEF_HILLS_STD, RELIEF_MOUNTAINS_STD = 30, 150  # standard deviation of the hex's elevation samples, metres
RELIEF_MOUNTAINS_MEAN, RELIEF_PEAKS_MEAN = 1900, 2300  # mean elevation, metres
VALLEY_SPREAD_M, VALLEY_SHARE = 60, 0.6
RELIEF_TABLE = [
    {"id": FLAT, "name": "Pianura", "rule": f"Deviazione standard delle quote nell'esagono sotto i {RELIEF_HILLS_STD} m."},
    {"id": HILLS, "name": "Collina", "rule": f"Deviazione standard delle quote di almeno {RELIEF_HILLS_STD} m."},
    {"id": MOUNTAINS, "name": "Montagna", "rule": f"Deviazione standard di almeno {RELIEF_MOUNTAINS_STD} m, oppure quota media di almeno {_it(RELIEF_MOUNTAINS_MEAN)} m."},
    {"id": PEAKS, "name": "Alta montagna", "rule": f"Quota media di almeno {_it(RELIEF_PEAKS_MEAN)} m."},
]
RELIEF_NOTE = (
    "Dal modello Copernicus DEM GLO-90: tutte le quote che cadono nell'esagono (circa 1.000). È un modello di "
    "superficie: comprende edifici e chiome degli alberi. Un esagono di collina o montagna scende di una classe quando "
    f"il {VALLEY_SHARE:.0%} più basso delle sue quote sta entro {VALLEY_SPREAD_M} m: è un fondovalle con un versante sul "
    "bordo. Gli esagoni d'acqua sono sempre pianura."
)

URBAN_MIN_DENSITY = 1500  # residents per km2 of hex area: the density of an Eurostat "urban centre" grid cell
FOREST_MIXED_FROM_M, FOREST_CONIFER_FROM_M = 800, 1200
# id, key, name, colour, WorldCover codes, rule. Ids and keys are fixed by docs/DATA_CONTRACTS.md.
COVER = [
    (1, "forest_deciduous", "Bosco di latifoglie", "#4f7a35", [10], f"Il bosco (classe 10) è il gruppo più esteso e la quota media dell'esagono è sotto gli {FOREST_MIXED_FROM_M} m."),
    (2, "forest_evergreen", "Bosco di conifere", "#2f5a3a", [10], f"Il bosco è il gruppo più esteso e la quota media è di almeno {_it(FOREST_CONIFER_FROM_M)} m."),
    (3, "forest_mixed", "Bosco misto", "#43703f", [10], f"Il bosco è il gruppo più esteso e la quota media è tra {FOREST_MIXED_FROM_M} e {_it(FOREST_CONIFER_FROM_M)} m."),
    (4, "scrub", "Arbusteto", "#c9b07a", [20], "Gli arbusteti (classe 20) sono il gruppo più esteso."),
    (5, "grassland", "Muschi e licheni", "#a9b35a", [100], "Muschi e licheni (classe 100) sono il gruppo più esteso."),
    (6, "pasture", "Prati e pascoli", "#8fb04e", [30], "Prati e pascoli (classe 30) sono il gruppo più esteso."),
    (7, "cropland", "Coltivato", "#c2b84e", [40], "I coltivi (classe 40) sono il gruppo più esteso."),
    (8, "wetland", "Zona umida", "#4f8a6e", [90, 95], "Le zone umide (classi 90 e 95) sono il gruppo più esteso."),
    (9, "urban", "Edificato", "#8a8378", [50], f"L'esagono ha almeno {_it(URBAN_MIN_DENSITY)} residenti per km² della sua superficie "
     f"(almeno {_it(math.ceil(URBAN_MIN_DENSITY * HEX_AREA_KM2))} residenti), qualunque sia l'uso del suolo, "
     "oppure l'edificato (classe 50) è il gruppo più esteso."),
    (10, "barren", "Roccia e suolo nudo", "#bfae95", [60], "Suolo nudo e vegetazione rada (classe 60) sono il gruppo più esteso."),
    (11, "ice", "Neve e ghiaccio", "#e8eef2", [70], "Neve e ghiaccio perenni (classe 70) sono il gruppo più esteso."),
]
COVER_NOTE = (
    "Da ESA WorldCover 2021 (pixel di 10 m): si contano tutti i pixel dell'esagono. Acqua (80) e pixel senza dato sono "
    "esclusi; le quote sono percentuali della terra rimanente, arrotondate all'intero. Un esagono è urbano in due casi: "
    "quando la griglia di popolazione del censimento 2021 vi pone almeno "
    f"{_it(URBAN_MIN_DENSITY)} residenti per km², la densità con cui Eurostat riconosce una cella di centro urbano, "
    "oppure quando l'edificato di WorldCover è il gruppo più esteso fra i suoi pixel di terra (zone industriali, "
    "porti, centri storici stretti tra l'acqua). Gli altri esagoni prendono il gruppo più esteso; la quota di edificato "
    "è la quota di pixel edificati di WorldCover. WorldCover ha una sola classe di bosco: la distinzione tra latifoglie, misto e "
    "conifere segue la quota media dell'esagono ed è solo una scelta di disegno, non un dato. La terra fuori dalle due "
    "regioni è disegnata con il suo uso del suolo, sotto la nebbia, ma senza quote percentuali né residenti: lì un "
    "esagono è urbano solo quando l'edificato è il gruppo più esteso."
)
POP_NOTE = (
    "Residenti al censimento permanente della popolazione 2021, dalla griglia Istat a 1 km. Ogni cella si divide in "
    "quattro quarti con un quarto dei residenti ciascuno, e ogni quarto va all'esagono che ne contiene il centro. Si "
    "tengono solo gli esagoni di terra delle due regioni; i valori sono arrotondati all'intero."
)
# Groups competing for the dominant cover (a hex dense enough is urban before they compete).
GROUPS = {
    "forest": (10,), "scrub": (20,), "grassland": (100,), "pasture": (30,), "cropland": (40,),
    "wetland": (90, 95), "barren": (60,), "ice": (70,), "urban": (50,),
}
GROUP_ID = {"scrub": 4, "grassland": 5, "pasture": 6, "cropland": 7, "wetland": 8, "urban": 9, "barren": 10, "ice": 11}
URBAN_ID = 9
WATER_CODES = (0, 80)  # 0 = no data: open sea in this product
PCT = {
    "forest": (10,), "crop": (40,), "pasture": (30,), "grass": (100,), "shrub": (20,),
    "wetland": (90, 95), "developed": (50,),
}
WORLDCOVER_LEVEL = 0  # 0 = the 10 m pixels; 1, 2... are the file's overviews (majority resampling), faster to read

RIVER_MIN_KM = 40.0  # length inside the two regions, or along their border, before a river is drawn
RIVER_PREFIX = re.compile(r"^(fiume|torrente)\s+", re.I)  # OpenStreetMap names some rivers "Fiume Po", others "Adige"
RIVER_RANKS = [(250, 2), (120, 4), (60, 6)]  # length inside the map (km) -> rank; shorter rivers get 7
RIVER_SIMPLIFY_KM = 4.0 * HEX_KM / 25.0  # the original kept a vertex every 4 km on 25 km hexes
RIVERS_NOTE = (
    f"Aste principali delle relazioni fluviali di OpenStreetMap che corrono per almeno {RIVER_MIN_KM:g} km dentro le "
    "due regioni o lungo il loro confine (entro un esagono). I tratti sopra esagoni d'acqua (laghi, laguna) non sono "
    "disegnati. Dai nomi si toglie il prefisso «Fiume» o «Torrente»."
)


def classify_relief(mean: float, std: float) -> int:
    if mean >= RELIEF_PEAKS_MEAN:
        return PEAKS
    if std >= RELIEF_MOUNTAINS_STD or mean >= RELIEF_MOUNTAINS_MEAN:
        return MOUNTAINS
    if std >= RELIEF_HILLS_STD:
        return HILLS
    return FLAT


def is_valley_floor(samples: list) -> bool:
    """True when the lower 60% of a hex's elevation samples lie within 60 m: the hex is mostly valley floor even
    if a slope at its edge makes the whole hex's spread look hilly or mountainous."""
    if len(samples) < 6:
        return False
    v = sorted(samples)
    lo = v[: max(3, int(len(v) * VALLEY_SHARE))]
    return lo[-1] - lo[0] < VALLEY_SPREAD_M


def forest_id(mean_elev: float) -> int:
    if mean_elev >= FOREST_CONIFER_FROM_M:
        return 2
    return 3 if mean_elev >= FOREST_MIXED_FROM_M else 1


def is_urban(residents: int) -> bool:
    """SPEC section 5 rule 3: a hex is urban from URBAN_MIN_DENSITY residents per km2 of hex area."""
    return residents >= URBAN_MIN_DENSITY * HEX_AREA_KM2


def dominant_cover(counts: dict, land: int, mean_elev: float, residents: int = 0) -> int:
    """Cover id for a hex from its WorldCover class counts (land = pixels that are not water or no-data) and its
    residents: urban by density first, else the largest group, built-up (urban) among them. Only land hexes have
    residents, so a hex with residents is land even if WorldCover shows no land."""
    if is_urban(residents):
        return URBAN_ID
    if not land:
        return 0
    best, best_n = None, 0
    for g, codes in GROUPS.items():  # dict order breaks ties
        n = sum(counts.get(c, 0) for c in codes)
        if n > best_n:
            best, best_n = g, n
    if best is None:
        return 0
    return forest_id(mean_elev) if best == "forest" else GROUP_ID[best]


QUARTERS = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))  # quarter-cell centres, in cell units


def allocate_residents(cells, cell_km: float, grid: HexGrid, proj: MapProjection, laea: Laea) -> tuple[list[float], float]:
    """Residents of a LAEA population grid onto hexes: (residents per hex, residents that fall outside the grid).

    `cells` are [e_km, n_km, pop] with the south-west corner of each cell. A cell is split into four quarters with a
    quarter of its residents each; a quarter goes to the hex holding its centre (LAEA -> lon/lat -> map km).
    """
    out, lost = [0.0] * grid.size, 0.0
    for e, n, pop in cells:
        q = pop / len(QUARTERS)
        for fx, fy in QUARTERS:
            c = grid.cell_at(*proj(*laea.inverse(e + fx * cell_km, n + fy * cell_km)))
            if c >= 0:
                out[c] += q
            else:
                lost += q
    return out, lost


def inhabited_water(water: list[int], admin: list[int], residents: list[int]) -> list[int]:
    """Water hexes inside the regions' outlines with at least LAND_MIN_RESIDENTS residents: they are land.
    WorldCover sees water in a hex whose inhabited land is a strip narrower than half a hex (the Lido, Chioggia)."""
    return [i for i, w in enumerate(water) if w != LAND and admin[i] >= 0 and residents[i] >= LAND_MIN_RESIDENTS]


def simplify(points: list[tuple[float, float]], min_km: float) -> list[tuple[float, float]]:
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) >= min_km:
            out.append(p)
    out.append(points[-1])
    return out


def clip_segment(p, q, w, h):
    """Liang–Barsky: the part of segment p→q inside [0,w]×[0,h], or None."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0), (dx, w - x0), (-dy, y0), (dy, h - y0)):
        if pk == 0:
            if qk < 0:
                return None
            continue
        t = qk / pk
        if pk < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)


def clip_polyline(pts, w, h) -> list[list[tuple[float, float]]]:
    """Split a polyline into the pieces that lie inside the map rectangle."""
    pieces, cur = [], []
    for p, q in zip(pts, pts[1:]):
        seg = clip_segment(p, q, w, h)
        if seg is None:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []
            continue
        a, b = seg
        if cur and math.dist(cur[-1], a) < 1e-9:
            cur.append(b)
        else:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = [a, b]
        if b != q:  # left the map inside this segment
            pieces.append(cur)
            cur = []
    if len(cur) >= 2:
        pieces.append(cur)
    return pieces


def land_runs(pts, is_land, step: float) -> list[list[tuple[float, float]]]:
    """Split a projected polyline (densified every `step` km) into the runs whose points satisfy is_land."""
    runs, cur = [], []
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        n = max(1, math.ceil(math.dist(p, q) / step))
        for j in range(0 if k == 0 else 1, n + 1):
            t = j / n
            pt = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
            if is_land(pt):
                cur.append(pt)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def chain_lines(lines: list[list[tuple[float, float]]], tol: float = 0.05) -> list[list[tuple[float, float]]]:
    """Join polylines whose ends meet (within `tol` km) into longer ones, reversing pieces as needed.

    The ways of an OpenStreetMap river come in no guaranteed order or direction. Ends are matched through a grid of
    `tol`-sized buckets, so this stays fast for rivers made of hundreds of ways.
    """
    def key(p):
        return round(p[0] / tol), round(p[1] / tol)

    ends: dict[tuple, list[int]] = {}
    for k, line in enumerate(lines):
        for p in (line[0], line[-1]):
            ends.setdefault(key(p), []).append(k)
    used, out = [False] * len(lines), []

    def grow(chain: list, forward: bool) -> None:
        while True:
            tip = chain[-1] if forward else chain[0]
            nxt = next((k for k in ends.get(key(tip), ()) if not used[k]), None)
            if nxt is None:
                return
            used[nxt] = True
            piece = lines[nxt] if key(lines[nxt][0]) == key(tip) else lines[nxt][::-1]
            if forward:
                chain.extend(piece[1:])
            else:
                chain[:0] = piece[::-1][:-1]

    for k, line in enumerate(lines):
        if used[k]:
            continue
        used[k] = True
        chain = list(line)
        grow(chain, True)
        grow(chain, False)
        out.append(chain)
    return out


def majority(values: list, centre) -> object:
    """Most common value; ties go to `centre` if it is among the tied, else to the first seen."""
    counts = Counter(values)
    top = max(counts.values())
    tied = [v for v in counts if counts[v] == top]
    return centre if centre in tied else tied[0]


# --- rasters onto hexes ---------------------------------------------------------------------------

KNOT = 128  # raster pixels between exactly projected points; in between, positions are interpolated linearly


def raster_runs(grid: HexGrid, proj: MapProjection, lon_of, lat_of, rows: range, cols: range, seg: int):
    """Walk a lon/lat raster window and yield (row, a, b, cell): pixels a..b-1 of `row` all lie in hex `cell`.

    Runs outside the grid are skipped. A hex is convex and a raster row is, over a few hundred pixels, a straight
    line on the map: when both ends of a stretch of pixels fall in the same hex, so does everything between them.
    Stretches of `seg` pixels are tested that way and halved where the ends disagree, or where both lie outside
    the grid (its ragged edge is not convex).
    """
    cell_at = grid.cell_at
    kc = list(range(cols.start, cols.stop - 1, KNOT)) + [cols.stop - 1]
    kr = list(range(rows.start, rows.stop - 1, KNOT)) + [rows.stop - 1]
    lons = [lon_of(c) for c in kc]

    def knots(r):
        lat = lat_of(r)
        return [proj(lon, lat) for lon in lons]

    def split(r, a, b, ca, cb, xa, ya, dx, dy, c0):
        if ca == cb and (ca >= 0 or b - a <= 2):  # "outside the grid" is not convex: keep halving those
            if ca >= 0:
                yield r, a, b, ca
        elif b - a == 2:
            if ca >= 0:
                yield r, a, a + 1, ca
            if cb >= 0:
                yield r, a + 1, b, cb
        else:
            m = (a + b) // 2
            cl = cell_at(xa + (m - 1 - c0) * dx, ya + (m - 1 - c0) * dy)
            cr = cell_at(xa + (m - c0) * dx, ya + (m - c0) * dy)
            yield from split(r, a, m, ca, cl, xa, ya, dx, dy, c0)
            yield from split(r, m, b, cr, cb, xa, ya, dx, dy, c0)

    for k in range(len(kr) - 1):
        r0, r1 = kr[k], kr[k + 1]
        top, bottom = knots(r0), knots(r1)
        last = k == len(kr) - 2
        for r in range(r0, r1 + 1 if last else r1):
            t = (r - r0) / (r1 - r0) if r1 > r0 else 0.0
            pts = [(x0 + t * (x1 - x0), y0 + t * (y1 - y0)) for (x0, y0), (x1, y1) in zip(top, bottom)]
            for j in range(len(kc) - 1):
                c0, c1 = kc[j], kc[j + 1]
                (xa, ya), (xb, yb) = pts[j], pts[j + 1]
                dx, dy = (xb - xa) / (c1 - c0), (yb - ya) / (c1 - c0)
                stop = c1 + 1 if j == len(kc) - 2 else c1
                for a in range(c0, stop, seg):
                    b = min(a + seg, stop)
                    ca = cell_at(xa + (a - c0) * dx, ya + (a - c0) * dy)
                    if b - a == 1:
                        if ca >= 0:
                            yield r, a, b, ca
                        continue
                    cb = cell_at(xa + (b - 1 - c0) * dx, ya + (b - 1 - c0) * dy)
                    if ca == cb >= 0:
                        yield r, a, b, ca
                    else:
                        yield from split(r, a, b, ca, cb, xa, ya, dx, dy, c0)


def window(lo: float, hi: float, origin: float, step: float, n: int) -> range:
    """Indices 0..n-1 of the raster pixels whose centres (origin + k * step, step may be negative) lie in [lo, hi]."""
    a, b = sorted(((lo - origin) / step, (hi - origin) / step))
    return range(max(0, math.ceil(a)), min(n, math.floor(b) + 1))


def elevation_stats(grid: HexGrid, proj: MapProjection, raw: Path, tiles: list[dict], lon_range, lat_range):
    """Per hex, from every DEM sample inside it: count, sum, sum of squares, min, max, and a thinned sample list
    (every third pixel of every third row) for the valley-floor test."""
    n = [0] * grid.size
    s1, s2 = [0.0] * grid.size, [0.0] * grid.size
    lo, hi = [math.inf] * grid.size, [-math.inf] * grid.size
    thin: list[list] = [[] for _ in range(grid.size)]
    for t in tiles:
        with Tiff(raw / t["file"]) as tif:
            lv = tif.levels[0]
            rows_ = window(lat_range[0], lat_range[1], tif.lat0, -tif.dy, lv.height)
            cols_ = window(lon_range[0], lon_range[1], tif.lon0, tif.dx, lv.width)
            if len(rows_) < 2 or len(cols_) < 2:
                continue
            data = tif.float_rows()
            for r, a, b, cell in raster_runs(grid, proj, tif.lon, tif.lat, rows_, cols_, 8):
                seg = data[r][a:b]
                n[cell] += b - a
                s1[cell] += sum(seg)
                s2[cell] += sum(map(mul, seg, seg))
                m = min(seg)
                if m < lo[cell]:
                    lo[cell] = m
                m = max(seg)
                if m > hi[cell]:
                    hi[cell] = m
                if r % 3 == 0:
                    thin[cell].extend(seg[(-a) % 3 :: 3])
    return n, s1, s2, lo, hi, thin


def cover_counts(grid: HexGrid, proj: MapProjection, raw: Path, tiles: list[dict], lon_range, lat_range, level: int):
    """Per hex, the number of WorldCover pixels of each class code ({code: pixels}) at overview `level`."""
    counts: list[dict] = [{} for _ in range(grid.size)]
    for t in tiles:
        with Tiff(raw / t["file"]) as tif:
            lv = tif.levels[level]
            rows_ = window(lat_range[0], lat_range[1], tif.lat(0, level), tif.lat(1, level) - tif.lat(0, level), lv.height)
            cols_ = window(lon_range[0], lon_range[1], tif.lon(0, level), tif.lon(1, level) - tif.lon(0, level), lv.width)
            if len(rows_) < 2 or len(cols_) < 2:
                continue
            seg = max(4, 64 >> level)
            for ty in range(rows_.start // lv.tile_h, (rows_.stop - 1) // lv.tile_h + 1):
                tr = range(max(rows_.start, ty * lv.tile_h), min(rows_.stop, (ty + 1) * lv.tile_h))
                for tx in range(cols_.start // lv.tile_w, (cols_.stop - 1) // lv.tile_w + 1):
                    tc = range(max(cols_.start, tx * lv.tile_w), min(cols_.stop, (tx + 1) * lv.tile_w))
                    if len(tr) < 2 or len(tc) < 2:
                        continue
                    data = tif.byte_rows(level, tx, ty)
                    r0, c0 = ty * lv.tile_h, tx * lv.tile_w
                    for r, a, b, cell in raster_runs(
                        grid, proj, lambda c: tif.lon(c, level), lambda r_: tif.lat(r_, level), tr, tc, seg
                    ):
                        px = data[r - r0][a - c0 : b - c0]
                        cnt = counts[cell]
                        first = px[0]
                        if px.count(first) == b - a:
                            cnt[first] = cnt.get(first, 0) + b - a
                        else:
                            for code, k in Counter(px).items():
                                cnt[code] = cnt.get(code, 0) + k
    return counts


def build() -> None:
    bounds = load_interim("istat_boundaries")
    situas = load_interim("situas")
    dem = load_interim("copernicus_dem")
    wc = load_interim("worldcover")
    osm = load_interim("osm_rivers")
    popgrid = load_interim("istat_pop_grid")

    provinces = sorted(bounds["provinces"], key=lambda p: p["code"])
    comuni = sorted(bounds["comuni"], key=lambda c: c["pro_com"])
    region_name = {r["code"]: r["name"] for r in bounds["regions"]}

    # Projection: fit the two regions with a margin. The ISTAT rings are already in UTM 32N km.
    xs = [x for p in provinces for ring in p["rings"] for x, _ in ring]
    ys = [y for p in provinces for ring in p["rings"] for _, y in ring]
    proj = MapProjection(min(xs), max(ys), MARGIN_KM)
    width = max(xs) - min(xs) + 2 * MARGIN_KM
    height = max(ys) - min(ys) + 2 * MARGIN_KM
    grid = HexGrid.covering(width, height, HEX_KM)
    print(f"    grid {grid.cols}×{grid.rows} = {grid.size} hexes of {HEX_KM:g} km; map {width:.1f} × {height:.1f} km")

    # Everything the grid can touch, in degrees (hexes stick out of the map rectangle by up to a hex).
    gw, gh = SQRT3 * HEX_KM * (grid.cols + 0.5), 1.5 * HEX_KM * grid.rows + HEX_KM
    corners = [proj.inverse(x, y) for x in (-HEX_KM, gw / 2, gw) for y in (-HEX_KM, gh / 2, gh)]
    lon_range = (min(c[0] for c in corners) - 0.01, max(c[0] for c in corners) + 0.01)
    lat_range = (min(c[1] for c in corners) - 0.01, max(c[1] for c in corners) + 0.01)
    if not (LON[0] <= lon_range[0] and lon_range[1] <= LON[1] and LAT[0] <= lat_range[0] and lat_range[1] <= LAT[1]):
        raise RuntimeError(f"the map ({lon_range}, {lat_range}) does not fit the raster window of core/region.py")

    comune_idx = ShapeIndex([Shape([[proj.from_utm(x, y) for x, y in r] for r in c["rings"]]) for c in comuni], cell_km=5)
    prov_of = {p["code"]: k for k, p in enumerate(provinces)}
    comune_prov = [prov_of[c["province"]] for c in comuni]

    # --- land cover and elevation onto the hexes -------------------------------------------------
    counts = cover_counts(grid, proj, RAW / "worldcover", wc["tiles"], lon_range, lat_range, WORLDCOVER_LEVEL)
    n, s1, s2, lo, hi, thin = elevation_stats(grid, proj, RAW / "copernicus_dem", dem["tiles"], lon_range, lat_range)
    no_cover = sum(1 for c in counts if not c)
    no_elev = n.count(0)
    print(f"    WorldCover: {sum(sum(c.values()) for c in counts) / grid.size:.0f} pixels per hex; "
          f"DEM: {sum(n) / grid.size:.0f} samples per hex; hexes without samples: {no_cover} cover, {no_elev} elevation")

    def mean_std(i):
        if not n[i]:
            return None, None
        m = s1[i] / n[i]
        return m, math.sqrt(max(0.0, s2[i] / n[i] - m * m))

    # --- water: from land cover ------------------------------------------------------------------
    water = [LAND] * grid.size
    for i, cnt in enumerate(counts):
        total = sum(cnt.values())
        wet = sum(cnt.get(c, 0) for c in WATER_CODES)
        if not total or wet >= WATER_MIN_SHARE * total:
            water[i] = LAKE if n[i] and lo[i] >= LAKE_MIN_ALT_M else OCEAN

    # --- administrative lookup: 7 sample points per hex ------------------------------------------
    # The centre plus six points 60% of the way to each corner. `admin` is the province a hex lies in, land or
    # water (the ISTAT outlines include the lagoon and part of Lake Garda); `owner` keeps it for land hexes only.
    offsets = [(0.0, 0.0)] + [
        (0.6 * HEX_KM * math.cos(math.radians(60 * k - 30)), 0.6 * HEX_KM * math.sin(math.radians(60 * k - 30)))
        for k in range(6)
    ]
    samples: list[list[int]] = []
    admin = [-1] * grid.size
    for i in range(grid.size):
        cx, cy = grid.center(*grid.col_row(i))
        smp = [comune_idx.locate(cx + dx, cy + dy) for dx, dy in offsets]
        samples.append(smp)
        inside = [comune_prov[k] for k in smp if k >= 0]
        if len(inside) * 2 > len(smp):
            admin[i] = majority(inside, comune_prov[smp[0]] if smp[0] >= 0 else None)

    # --- residents: the 1 km census grid onto the hexes; inhabited water inside the regions is land ----------------
    laea = Laea()
    residents, lost = allocate_residents(popgrid["cells"], popgrid["cell_km"], grid, proj, laea)
    residents = [round(r) for r in residents]
    flipped = inhabited_water(water, admin, residents)
    for i in flipped:
        water[i] = LAND
    print(f"    population grid: {sum(p for *_, p in popgrid['cells']):,} residents in {len(popgrid['cells']):,} cells, "
          f"{lost:,.0f} off the map grid; {len(flipped)} water hexes inside the regions with at least "
          f"{LAND_MIN_RESIDENTS:,} residents become land: "
          + str([(i, comuni[k]["name"] if (k := samples[i][0]) >= 0 else None, residents[i]) for i in flipped]))
    owner = [WATER if water[i] != LAND else (admin[i] if admin[i] >= 0 else FOREIGN) for i in range(grid.size)]
    pop = [residents[i] if owner[i] >= 0 else 0 for i in range(grid.size)]
    in_outlines = sum(
        p for e, n, p in popgrid["cells"]
        if comune_idx.locate(*proj(*laea.inverse(e + popgrid["cell_km"] / 2, n + popgrid["cell_km"] / 2))) >= 0
    )
    print(f"    {sum(pop):,} residents on the regions' land hexes: {sum(pop) / in_outlines:.2%} of the {in_outlines:,} "
          f"in grid cells centred inside the regions' outlines; "
          f"{sum(residents[i] for i in range(grid.size) if admin[i] >= 0 and owner[i] < 0):,} left on water hexes")

    # --- municipalities for the regions' land cells ----------------------------------------------
    # The hex's municipality must lie in its owner province (majority ownership can differ from the centre
    # point): the centre if it does, else the most common in-province sample. county_samples keep every point,
    # so lenses still area-weight across province lines.
    county = [-1] * grid.size
    county_samples: list[list[int]] = [[] for _ in range(grid.size)]
    for i in range(grid.size):
        if owner[i] < 0:
            continue
        county_samples[i] = samples[i]
        same = [k for k in samples[i] if k >= 0 and comune_prov[k] == owner[i]]
        county[i] = samples[i][0] if samples[i][0] in same else Counter(same).most_common(1)[0][0]
    hit = len({k for smp in county_samples for k in smp if k >= 0})
    print(f"    {sum(o >= 0 for o in owner)} land hexes in the regions; {len(set(county) - {-1})} of {len(comuni)} "
          f"municipalities own a hex, {hit} are hit by a sample point")

    # --- coast vs open sea: distance from land -----------------------------------------------------
    dist = [0 if w == LAND else -1 for w in water]
    frontier = [i for i in range(grid.size) if water[i] == LAND]
    for d in range(1, COAST_HEXES + 1):
        nxt = []
        for i in frontier:
            for j in grid.neighbours(i):
                if dist[j] < 0:
                    dist[j] = d
                    nxt.append(j)
        frontier = nxt
    for i in range(grid.size):
        if water[i] == OCEAN and dist[i] > 0:
            water[i] = COAST

    # --- elevation and relief ----------------------------------------------------------------------
    elev = [0] * grid.size
    elev_max = [0] * grid.size  # highest sample (m): snow on high ranges whose mean is held down by valleys
    relief = [FLAT] * grid.size
    valley_floor = 0
    for i in range(grid.size):
        m, sd = mean_std(i)
        if water[i] != LAND or m is None:
            continue  # water: elevation 0 (no depth data), flat
        elev[i] = round(m)
        elev_max[i] = max(0, round(hi[i]))
        relief[i] = classify_relief(max(m, 0.0), sd)
        if relief[i] in (HILLS, MOUNTAINS) and is_valley_floor(thin[i]):
            relief[i] -= 1
            valley_floor += 1
    sds = sorted(mean_std(i)[1] for i in range(grid.size) if owner[i] >= 0)
    print(f"    elevation spread (std, m) of the regions' land hexes, deciles: {[round(sds[len(sds) * k // 10]) for k in range(1, 10)]}")
    print(f"    relief of the regions' land hexes: {dict(sorted(Counter(relief[i] for i in range(grid.size) if owner[i] >= 0).items()))}; "
          f"{valley_floor} valley-floor hexes eased one class")

    # --- land cover ----------------------------------------------------------------------------------
    cover = [0] * grid.size
    pct = {k: [0] * grid.size for k in PCT}
    for i, cnt in enumerate(counts):
        if water[i] != LAND:
            continue
        land = sum(k for code, k in cnt.items() if code not in WATER_CODES)
        cover[i] = dominant_cover(cnt, land, elev[i], pop[i])
        if owner[i] >= 0 and land:
            for key, codes in PCT.items():
                pct[key][i] = round(100 * sum(cnt.get(c, 0) for c in codes) / land)
    print(f"    cover of the regions' land hexes: {dict(sorted(Counter(cover[i] for i in range(grid.size) if owner[i] >= 0).items()))}")
    dense = Counter(provinces[owner[i]]["abbr"] for i in range(grid.size) if owner[i] >= 0 and is_urban(pop[i]))
    built = Counter(provinces[owner[i]]["abbr"] for i in range(grid.size)
                    if owner[i] >= 0 and cover[i] == URBAN_ID and not is_urban(pop[i]))
    print(f"    urban hexes of the regions: {sum(dense.values())} with at least {URBAN_MIN_DENSITY:,} residents per km² "
          f"{dict(sorted(dense.items()))}, {sum(built.values())} more where built-up is the largest group {dict(sorted(built.items()))}; "
          f"{sum(1 for i in range(grid.size) if owner[i] == FOREIGN and cover[i] == URBAN_ID)} urban hexes outside the regions; "
          f"{sum(1 for i in range(grid.size) if owner[i] >= 0 and cover[i] == 0)} land hexes of the regions without a cover")
    print("    hexes made land by their residents (cell, municipality, residents, cover, elevation, developed %): "
          + str([(i, comuni[county[i]]["name"], pop[i], cover[i], elev[i], pct["developed"][i]) for i in flipped]))

    # --- rivers --------------------------------------------------------------------------------------
    def on_land(pt):
        c = grid.cell_at(*pt)
        return c >= 0 and water[c] == LAND

    near_regions = [a >= 0 for a in admin]  # in the two regions, or one hex away (rivers that are the border)
    for i in range(grid.size):
        if admin[i] >= 0:
            for j in grid.neighbours(i):
                near_regions[j] = True

    def in_regions(pt):
        c = grid.cell_at(*pt)
        return c >= 0 and near_regions[c]

    def length(line):
        return sum(math.dist(a, b) for a, b in zip(line, line[1:]))

    step = HEX_KM / 5
    rivers, kept = [], []
    for rv in osm["rivers"]:
        lines = chain_lines([[proj(lon, lat) for lon, lat in line] for line in rv["lines"]])
        inside = [p for line in lines for p in clip_polyline(line, width, height)]
        km_regions = sum(length(run) for line in inside for run in land_runs(line, in_regions, step))
        if km_regions < RIVER_MIN_KM:
            continue
        km_map = sum(length(line) for line in inside)
        rank = next((r for least, r in RIVER_RANKS if km_map >= least), 7)
        name = RIVER_PREFIX.sub("", rv["name"] or "").strip() or None
        kept.append((name, round(km_regions), round(km_map), rank))
        for line in inside:
            for piece in land_runs(line, on_land, step):
                if length(piece) < HEX_KM:
                    continue  # a corner clipped down to nothing
                pts = simplify(piece, RIVER_SIMPLIFY_KM)
                rivers.append({"name": name, "rank": rank, "pts": [round(v, 2) for p in pts for v in p]})
    kept.sort(key=lambda k: -k[1])
    print(f"    {len(kept)} rivers of at least {RIVER_MIN_KM:g} km in the regions (name, km in regions, km on map, rank): {kept}")

    # --- output ----------------------------------------------------------------------------------------
    cover_table = [{"id": 0, "key": "none", "name": "Nessuno", "rule": "Acqua, oppure nessun pixel di terra in WorldCover."}] + [
        {"id": cid, "key": key, "name": name, "color": color, "worldcover": codes, "rule": rule}
        for cid, key, name, color, codes, rule in COVER
    ]
    tables = {
        "water": WATER_TABLE,
        "relief": RELIEF_TABLE,
        "cover": cover_table,
        "notes": {"water": WATER_NOTE, "relief": RELIEF_NOTE, "cover": COVER_NOTE, "pop": POP_NOTE, "rivers": RIVERS_NOTE},
    }
    hexes = Counter(a for a in admin if a >= 0)
    states_out = [
        {"fips": p["code"], "abbr": p["abbr"], "name": p["name"], "region": p["region"], "region_name": region_name[p["region"]],
         "area_km2": situas["provinces"][p["uts"]]["area_km2"], "hexes": hexes[k]}
        for k, p in enumerate(provinces)
    ]
    counties_out = [{"geoid": c["pro_com"], "name": c["name"]} for c in comuni]
    write_web(
        "world.json",
        {
            "version": 2,
            "grid": grid.to_dict(),
            "width": round(width, 1),
            "height": round(height, 1),
            "margin": MARGIN_KM,
            "utm": proj.to_dict(),
            "owner": owner,
            "county": county,
            "elev": elev,
            "elev_max": elev_max,
            "water": water,
            "relief": relief,
            "cover": cover,
            "pct": pct,
            "pop": pop,
            "tables": tables,
            "states": states_out,
            "counties": counties_out,
            "rivers": rivers,
        },
    )
    save_interim(
        "_world",
        {
            "grid": grid.to_dict(),
            "projection": proj.to_dict(),
            "owner": owner,
            "admin": admin,
            "county": county,
            "county_samples": county_samples,
            "states": [p["code"] for p in provinces],
            "counties": [c["pro_com"] for c in comuni],
            "water": water,
            "cover": cover,
            "pct": pct,
            "elev": elev,
            "pop": pop,
        },
    )


# --- checks (run by `pipeline check`, see docs/DATA_CONTRACTS.md "Builder checks") -----------------

LAND_HEXES = (5000, 6000)  # expected land hexes inside the two regions at 1.5 km (SPEC section 4)
AREA_TOLERANCE = 0.02  # hexes assigned to a province x hex area vs. the official ISTAT area
LOW_M, LOWLAND_PROVINCES = 5, {"VE", "RO", "PD", "TV"}  # the Polesine and the lagoon shore
ICE_MIN_TOP_M = 2500
# Places used only to test the map (lon, lat): not shown anywhere.
SAN_MARCO, SIRMIONE, SALO, GARDA_MID = (12.3388, 45.4341), (10.607, 45.493), (10.522, 45.607), (10.68, 45.62)
HIGHEST_COMUNE = "Stelvio/Stilfs"  # the Ortles, the highest summit of the two regions
MARMOLADA, MARMOLADA_MIN_TOP_M, MARMOLADA_RADIUS_KM = (11.8508, 46.4347), 3200, 30.0  # highest of the Dolomites


def check(web_dir: Path) -> list[tuple[str, str]]:
    """Plausibility of the world (SPEC section 4), from world.json alone."""
    import json

    path = Path(web_dir) / "world.json"
    if not path.exists():
        return [("NOTE", "world.json: missing")]
    w = json.loads(path.read_text())
    if "utm" not in w or not all(k in w for k in ("grid", "owner", "water", "elev", "elev_max", "cover", "county", "states", "counties")):
        return [("NOTE", "world.json has no `utm` frame or per-cell arrays: plausibility checks skipped")]
    grid, proj = HexGrid(**w["grid"]), MapProjection(**w["utm"])
    owner, water, elev, top, cover, county = (w[k] for k in ("owner", "water", "elev", "elev_max", "cover", "county"))
    abbr = [s["abbr"] for s in w["states"]]
    comune = [c["name"] for c in w["counties"]]
    land = [i for i in range(grid.size) if owner[i] >= 0]
    out = []

    def line(ok: bool, text: str) -> None:
        out.append(("PASS" if ok else "FAIL", text))

    line(LAND_HEXES[0] <= len(land) <= LAND_HEXES[1] or grid.radius != 1.5,
         f"{len(land)} land hexes in the regions (expected {LAND_HEXES[0]}–{LAND_HEXES[1]} at 1.5 km)")

    area = 1.5 * SQRT3 * grid.radius**2
    gaps = {s["abbr"]: s["hexes"] * area / s["area_km2"] - 1 for s in w["states"] if s.get("area_km2") and "hexes" in s}
    worst = max(gaps, key=lambda k: abs(gaps[k]), default=None)
    if worst is None:
        out.append(("NOTE", "province areas: no official areas in world.json states"))
    else:
        line(abs(gaps[worst]) < AREA_TOLERANCE,
             f"province areas (hexes × {area:.2f} km²) within {AREA_TOLERANCE:.0%} of the official ISTAT areas: "
             f"worst {worst} {gaps[worst]:+.2%}")

    if land:
        peak = max(land, key=lambda i: top[i])
        line(comune[county[peak]] == HIGHEST_COMUNE,
             f"highest hex ({top[peak]} m) is in {comune[county[peak]]} (expected {HIGHEST_COMUNE}: the Ortles)")
        m = grid.cell_at(*proj(*MARMOLADA))
        mx, my = grid.center(*grid.col_row(m))
        near = [i for i in land if math.dist(grid.center(*grid.col_row(i)), (mx, my)) <= MARMOLADA_RADIUS_KM]
        line(m in near and top[m] >= MARMOLADA_MIN_TOP_M and top[m] == max(top[i] for i in near),
             f"the Marmolada hex tops {top[m]} m and is the highest within {MARMOLADA_RADIUS_KM:g} km "
             f"(expected at least {MARMOLADA_MIN_TOP_M:,} m)")
        low = Counter(abbr[owner[i]] for i in land if elev[i] < LOW_M)
        line(bool(low) and set(low) <= LOWLAND_PROVINCES,
             f"hexes below {LOW_M} m: {dict(low)} (expected only in {sorted(LOWLAND_PROVINCES)}: Polesine and lagoon)")
        ice = [i for i in land if cover[i] == 11]
        low_ice = [i for i in ice if top[i] < ICE_MIN_TOP_M]
        line(bool(ice) and not low_ice,
             f"{len(ice)} ice hexes, {len(low_ice)} of them not reaching {ICE_MIN_TOP_M:,} m "
             f"(lowest top {min((top[i] for i in ice), default=None)} m)")

    def cell(lonlat):
        return grid.cell_at(*proj(*lonlat))

    v = cell(SAN_MARCO)
    wet = sum(1 for j in grid.neighbours(v) if water[j] != LAND) if v >= 0 else 0
    line(v >= 0 and owner[v] >= 0 and abbr[owner[v]] == "VE" and wet >= 4,
         f"the centre of Venice is land of VE with {wet} of 6 neighbouring hexes water (expected at least 4)")
    s1, s2, g = cell(SIRMIONE), cell(SALO), cell(GARDA_MID)
    line(min(s1, s2, g) >= 0 and owner[s1] < 0 and owner[s2] < 0 and water[g] == LAKE,
         "Sirmione and the Brescia shore of Lake Garda carry no data; the middle of the lake is a lake hex")
    names = {r["name"] for r in w.get("rivers", [])}
    wanted = {"Adige", "Po", "Piave", "Brenta", "Isarco", "Tagliamento"}
    line(wanted <= names, f"rivers: {len(names)} drawn; missing from SPEC's list: {sorted(wanted - names) or 'none'}")

    pop = w.get("pop")
    if pop is None:
        out.append(("NOTE", "world.json has no `pop` (residents per hex): residents checks skipped"))
    else:
        bad = len(pop) != grid.size or any(not isinstance(p, int) or p < 0 for p in pop)
        stray = 0 if bad else sum(1 for i in range(grid.size) if pop[i] and owner[i] < 0)
        if bad or stray:
            line(False, f"pop: expected {grid.size} non-negative ints, 0 off the regions' land ({stray} hexes are not)")
        else:
            dense = sum(1 for p in pop if p >= URBAN_MIN_DENSITY * area)
            line(True, f"{sum(pop):,} residents (census 2021) on {sum(1 for p in pop if p)} land hexes; {dense} hexes "
                       f"with at least {URBAN_MIN_DENSITY:,} residents per km², {sum(1 for c in cover if c == URBAN_ID)} urban")
    return out
