"""Draw the twenty numbers for docs/VERIFICA.md, reproducibly.

Run from the repository root: python3 -I docs/verifica/sample.py .
Reads only web/data/*.json (what the site shows). Frames are built in a fixed,
documented order; one random.Random(20261129) is used for all draws, stratum by stratum.
"""
import json
import random
import sys
from pathlib import Path

root = Path(sys.argv[1])
web = root / "web" / "data"
load = lambda n: json.loads((web / n).read_text(encoding="utf-8"))

cities = load("cities.json")            # list, sorted by population (file order)
states = load("states.json")            # file order
counties = load("counties.json")
districts = load("districts.json")
wonders = load("wonders.json")["wonders"]
infra = load("infrastructure.json")
resources = load("resources.json")["items"]
world = load("world.json")

rng = random.Random(20261129)
draws = []

# 1. City population (2 cities, without replacement), frame = cities.json order.
for c in rng.sample(cities, 2):
    draws.append(("1 popolazione città", c["id"], c["name"], "population", c["population"]))

# 2. City yields: frame = (city in file order) x (food, production, gold, science, culture).
YIELDS = ["food", "production", "gold", "science", "culture"]
frame2 = [(c, y) for c in cities for y in YIELDS]
for c, y in rng.sample(frame2, 3):
    draws.append(("2 resa città", c["id"], c["name"], y, c["yields"][y]))

# 3. Province figures: frame = (province in file order) x (population, gdp, jobs);
#    for "jobs" a sector is then drawn among the province's jobs keys (file order).
frame3 = [(s, k) for s in states for k in ("population", "gdp", "jobs")]
for s, k in rng.sample(frame3, 2):
    if k == "jobs":
        sector = rng.choice(list(s["jobs"]))
        draws.append(("3 provincia", s["abbr"], s["name"], "jobs." + sector, s["jobs"][sector]))
    else:
        draws.append(("3 provincia", s["abbr"], s["name"], k, s[k]))

# 4. Municipal lenses: 5 kinds drawn among eight (without replacement), then for kind 1 which of
#    density/growth/old_age, then a municipality (counties.json row order). A null draws a replacement.
cols = counties["columns"]
rows = counties["rows"]
KINDS = ["density|growth|old_age", "income", "productivity", "manufacturing", "tourism",
         "altitude", "landslide", "flood"]
for kind in rng.sample(KINDS, 5):
    col = rng.choice(["density", "growth", "old_age"]) if "|" in kind else kind
    j = cols.index(col)
    while True:
        r = rng.choice(rows)
        draws.append(("4 comune", r[0], r[1], col, r[j]))
        if r[j] is not None:
            break
        # null: keep it (to be checked as a real null) and draw a replacement

# 5. Districts: frame = every (city, district) in districts.json, cities in key order, districts in list order.
frame5 = [(cid, d) for cid, cd in districts["cities"].items() if cd for d in cd["districts"]]
for cid, d in rng.sample(frame5, 2):
    draws.append(("5 distretto", cid, d["id"], "emp+lq", (d["emp"], d["lq"])))

# 6. Wonders: frame = every wonder with its metric (unesco: year; park: area_km2;
#    university: enrolled; landmark: sitelinks), file order.
MET = {"unesco": "year", "park": "area_km2", "university": "enrolled", "landmark": "sitelinks"}
for w in rng.sample(wonders, 2):
    m = MET[w["rule"]]
    draws.append(("6 meraviglia", w["id"], w["name"], m, w["metrics"][m]))

# 7. Infrastructure: frame = airports (passengers) then ports (tons), file order.
frame7 = [("airport", a, "passengers") for a in infra["airports"]] + \
         [("port", p, "tons") for p in infra["ports"]]
for kind, x, f in rng.sample(frame7, 2):
    draws.append(("7 infrastruttura", x["id"], x["name"], f, x[f]))

# 8. Power plants: frame = resources.json items, file order.
p = rng.choice(resources)
draws.append(("8 centrale", p["osm"], p["name"], "value", p["value"]))

# 9. One inhabited hex (world.json pop > 0), frame = cell indices in order.
inhabited = [i for i, v in enumerate(world["pop"]) if v > 0]
cell = rng.choice(inhabited)
draws.append(("9 esagono", cell, world["counties"][world["county"][cell]]["name"], "pop", world["pop"][cell]))

for n, d in enumerate(draws, 1):
    print(n, *d, sep=" | ")
