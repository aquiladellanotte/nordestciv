"""Number 20: residents of hex 2724 (world.json pop) from the ISTAT 1 km grid.

Own implementation of: ETRS89-LAEA (EPSG:3035) inverse, UTM 32N forward (Krueger series),
the map-km frame described in docs/DATA_CONTRACTS.md (utm.min_x, utm.max_y, margin; y down)
and the pointy-top odd-r hex lookup (geometry as documented in web/js/hex.js).
The projection is first tested on the cities whose banner is the Wikidata point itself.
"""
import csv, json, math, sys, os, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

from vlib import RAW, manifest

A = 6378137.0
F = 1 / 298.257222101          # GRS80 (ETRS89); WGS84 differs by < 0.1 mm here
E2 = F * (2 - F)
E = math.sqrt(E2)


def _q(phi):
    s = math.sin(phi)
    return (1 - E2) * (s / (1 - E2 * s * s) - (1 / (2 * E)) * math.log((1 - E * s) / (1 + E * s)))


def laea_inverse(x, y, lat0=52.0, lon0=10.0, fe=4321000.0, fn=3210000.0):
    p0 = math.radians(lat0)
    qp = _q(math.pi / 2)
    b0 = math.asin(_q(p0) / qp)
    rq = A * math.sqrt(qp / 2)
    d = A * (math.cos(p0) / math.sqrt(1 - E2 * math.sin(p0) ** 2)) / (rq * math.cos(b0))
    X, Y = x - fe, y - fn
    rho = math.hypot(X / d, d * Y)
    c = 2 * math.asin(rho / (2 * rq))
    bp = math.asin(math.cos(c) * math.sin(b0) + d * Y * math.sin(c) * math.cos(b0) / rho)
    lon = math.radians(lon0) + math.atan2(X * math.sin(c),
                                          d * rho * math.cos(b0) * math.cos(c) - d * d * Y * math.sin(b0) * math.sin(c))
    e4, e6 = E2 * E2, E2 ** 3
    lat = (bp + (E2 / 3 + 31 * e4 / 180 + 517 * e6 / 5040) * math.sin(2 * bp)
           + (23 * e4 / 360 + 251 * e6 / 3780) * math.sin(4 * bp) + (761 * e6 / 45360) * math.sin(6 * bp))
    return math.degrees(lat), math.degrees(lon)


def utm32(lat, lon):
    f = 1 / 298.257223563
    n = f / (2 - f)
    a_ = A / (1 + n) * (1 + n * n / 4 + n ** 4 / 64)
    al = [n / 2 - 2 * n * n / 3 + 5 * n ** 3 / 16, 13 * n * n / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240]
    phi, dl = math.radians(lat), math.radians(lon - 9.0)
    k = 2 * math.sqrt(n) / (1 + n)
    t = math.sinh(math.atanh(math.sin(phi)) - k * math.atanh(k * math.sin(phi)))
    xi = math.atan2(t, math.cos(dl))
    eta = math.atanh(math.sin(dl) / math.sqrt(1 + t * t))
    E_ = eta + sum(al[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    N_ = xi + sum(al[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    return 500000 + 0.9996 * a_ * E_, 0.9996 * a_ * N_


world = json.loads(open(Path(__file__).resolve().parents[2] / "web" / "data" / "world.json", encoding="utf-8").read())
U = world["utm"]
R = world["grid"]["radius"]
COLS, ROWS = world["grid"]["cols"], world["grid"]["rows"]


def to_map(lat, lon):
    e, n = utm32(lat, lon)
    return e / 1000 - U["min_x"] + U["margin"], U["max_y"] - n / 1000 + U["margin"]


def cell_at(x, y):
    q = (math.sqrt(3) / 3 * x - y / 3) / R
    r = (2 / 3) * y / R
    rx, rz = round(q), round(r)
    ry = round(-q - r)
    dx, dy, dz = abs(rx - q), abs(ry - (-q - r)), abs(rz - r)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy <= dz:
        rz = -rx - ry
    row = rz
    col = rx + ((row - (row & 1)) >> 1)
    if not (0 <= col < COLS and 0 <= row < ROWS):
        return -1
    return row * COLS + col


def centre(i):
    r, c = divmod(i, COLS)
    return math.sqrt(3) * R * (c + 0.5 * (r & 1)), 1.5 * R * r


# --- Test 1: LAEA origin and a round trip sanity check
print("EPSG guidance 7-2 example (3962799.45, 2999718.85) -> expect 50N 5E:", laea_inverse(3962799.45, 2999718.85))

# --- Test 2: the projection against the cities placed exactly on their Wikidata point
wd = json.loads((RAW / "wikidata_comuni" / "comuni.json").read_text(encoding="utf-8"))["results"]["bindings"]
pts = {}
for b in wd:
    if "coord" in b:
        pts.setdefault(b["code"]["value"], []).append(b["coord"]["value"])
cities = json.loads(open(Path(__file__).resolve().parents[2] / "web" / "data" / "cities.json", encoding="utf-8").read())
worst = 0
for c in cities:
    if c["position_source"] != "wikidata" or len(pts.get(c["centre"], [])) != 1:
        continue
    lon, lat = map(float, pts[c["centre"]][0][6:-1].split())
    x, y = to_map(lat, lon)
    worst = max(worst, abs(x - c["x"]), abs(y - c["y"]))
    assert cell_at(c["x"], c["y"]) == c["cell"], c["name"]
print("cities on their Wikidata point: max |dx|,|dy| vs cities.json x,y (rounded to 0.1 km) =", round(worst, 3), "km")

# --- Hex 2724
TARGET = 2724
print(manifest("istat_pop_grid", "GrigliaPop2021_Ind_ITA_CSV.zip"))
print("hex", TARGET, "owner", world["owner"][TARGET], "county", world["counties"][world["county"][TARGET]],
      "pop on map", world["pop"][TARGET], "centre", tuple(round(v, 3) for v in centre(TARGET)))
cx, cy = centre(TARGET)
z = zipfile.ZipFile(RAW / "istat_pop_grid" / "GrigliaPop2021_Ind_ITA_CSV.zip")
lines = z.read(z.namelist()[0]).decode("utf-8-sig").splitlines()
total = 0.0
for row in csv.DictReader(lines, delimiter=";"):
    gid = row["GRD_ID"]                     # CRS3035RES1000mN<north>E<east>, lower-left corner
    n0 = int(gid.split("mN")[1].split("E")[0])
    e0 = int(gid.split("mN")[1].split("E")[1])
    lat, lon = laea_inverse(e0 + 500.0, n0 + 500.0)
    x, y = to_map(lat, lon)
    if abs(x - cx) > 4 or abs(y - cy) > 4:
        continue
    pop = int(row["Pop_Tot"])
    for de in (250.0, 750.0):
        for dn in (250.0, 750.0):
            la, lo = laea_inverse(e0 + de, n0 + dn)
            qx, qy = to_map(la, lo)
            if cell_at(qx, qy) == TARGET:
                # distance of the quarter centre from the hex centre, vs the inner radius 1.299 km
                dist = math.hypot(qx - cx, qy - cy)
                print(f"  grid cell {gid} pop {pop}: quarter (+{de:.0f},+{dn:.0f}) in hex, {pop/4:.2f} residents, "
                      f"{dist:.3f} km from the hex centre")
                total += pop / 4
print("hex", TARGET, "recomputed:", total, "-> rounded", round(total))


# Margin: for the quarters of the one populated grid cell, distance (km) to the nearest other hex centre minus
# distance to their own hex centre (0 = on an edge). Cell N2619000E4501000.
for de in (250.0, 750.0):
    for dn in (250.0, 750.0):
        la, lo = laea_inverse(4501000 + de, 2619000 + dn)
        qx, qy = to_map(la, lo)
        own = cell_at(qx, qy)
        ox, oy = centre(own)
        d_own = math.hypot(qx - ox, qy - oy)
        r_, c_ = divmod(own, COLS)
        others = [rr * COLS + cc for rr in range(r_ - 2, r_ + 3) for cc in range(c_ - 2, c_ + 3) if (rr, cc) != (r_, c_)]
        d_oth = min(math.hypot(qx - centre(o)[0], qy - centre(o)[1]) for o in others)
        print(f"quarter +{de:.0f},+{dn:.0f}: hex {own}, margin {(d_oth - d_own)/2*1000:.0f} m")
