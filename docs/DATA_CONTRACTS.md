# Data contracts (v2)

The pipeline (Python) and the browser (web/js) agree on these files in `web/data/`. Change a contract here first, then on
both sides. All coordinates are **map km**: UTM zone 32N (EPSG:32632), origin top-left, y **down** (see
`pipeline/core/geo.py`). Per-cell arrays have length `grid.cols * grid.rows`, with index `row * cols + col` (pointy-top,
odd-r layout, see `pipeline/core/hexgrid.py` ⇄ `web/js/hex.js`). `null` always means "no data". Never write `0` as a
stand-in for "unknown".

## This fork: what the original names mean here

The file shapes and field names are those of usaciv, so the map engine reads them unchanged. Read them as follows:

| Name in the files | In usaciv | Here |
|---|---|---|
| `states`, `fips`, `abbr` | US states, FIPS code, postal code | **Provinces**: the 3-digit province code that prefixes municipality codes (`021` … `029`), car-plate code (`BZ`, `VE`…) |
| `counties`, `geoid` | US counties | **Municipalities (comuni)**: 6-digit ISTAT code (`PRO_COM_T`), boundaries of 1 January 2026 |
| city, `cbsa` | Metro / micro areas (CBSA) | **Local labour systems (SLL 2021)** whose central municipality is in the two regions |
| "nation" | The lower 48 | The two regions together (Veneto + Trentino-Alto Adige/Südtirol) |
| "US cells", `owner >= 0` | Cells of the lower 48 | Land cells inside the two regions |
| `owner == -2` ("foreign") | Canada, Mexico | Land outside the two regions: other Italian regions, Austria, Switzerland. Drawn under fog, no data |

Additions to the original contract are marked **(fork)** where they appear. Sections are adapted phase by phase:

| Section | Status |
|---|---|
| Pipeline conventions, world.json | Adapted (Phase 1) |
| cities.json, states.json, nation.json, citizens.json, `_comuni` | Adapted (Phase 2): built from the Istat sources; shape unchanged, additions marked **(fork)** |
| lenses.json, counties.json | Adapted (Phase 4): ten municipal lenses (Istat, MEF, ISPRA) plus the three land-cover lenses; one counties.json row per municipality with an `aggregates` block for cities and provinces. Shape unchanged, additions marked **(fork)**; every lens now requires `year` and `note` |
| districts.json (optional map-layer file) | Adapted (Phase 3): built from ISTAT ASIA 2024, ATECO 2007 and ISTAT tourism 2025; shape unchanged, additions marked **(fork)**; `government_plaza` and `encampment` dropped, `tourist_district` added |
| wonders.json, infrastructure.json, resources.json (optional map-layer files) | Adapted (Phase 3): built from Wikidata, EUAP, MUR-USTAT, OpenStreetMap, Eurostat and UNESCO's official list; shape unchanged, additions marked **(fork)**. The `energy` block of states.json is back, from resources.json |
| neighbours.json (optional map-layer file, **fork**) | New (Phase 5): the names of the neighbouring Italian regions (Istat) and countries (Natural Earth 1:10m) for the fog, with an anchor hex each. Not in the original |
| cities.json `alt_names`, counties.json `alt_names` | New (Phase 5), **(fork)**: the names the search accepts besides the displayed one (SPEC section 5, rule 6). Additive: nothing displayed changes |
| trade.json | Not built yet: the text below is the original's, kept as the shape to follow. `military.json` and `disasters.json` will not be built (out of scope) |

## Pipeline conventions

* **Sources** (`pipeline/sources/*.py`) are discovered automatically: any `Source` subclass with `info = SourceInfo(...)`.
  `process()` returns a dict. It may include `"vintage"` (str) and `"_files"` (list of raw-file paths relative to
  `data/raw/<id>/` that this processing actually used; the Almanac cites only those).
* **Raster sources (fork)** (`copernicus_dem`, `worldcover`) keep their GeoTIFF tiles in `data/raw/<id>/` and put only
  the tile index in the interim (`tiles: [{file, lat, lon, …}]`). The world builder reads the tiles itself with
  `pipeline/core/tiff.py`: 23 million elevation samples and 1.2 billion land-cover pixels do not fit a JSON interim.
* **Builders** (`pipeline/build/*.py`) are discovered automatically: a module with `REQUIRES`, `PRODUCES` and `build()`.
  They run in dependency order. Interims made by builders start with `_`. Helpers without `build()` (e.g. `yields.py`) are fine.
* The **`_world` interim** (made by `world`) holds: `grid`, `projection` (`MapProjection` kwargs: UTM km of the mapped
  area's west and north edge, and the margin), `owner`, `county`, `county_samples` (7 municipality indices per land
  cell of the regions, `[]` for other cells; sample 0 = centre), `states` (province codes, same order as world.json
  states), `counties` (municipality codes), `water`, `cover`, `pct` (same as world.json), and **(fork)** `admin` (the
  province index of every cell inside the regions' outlines, land or water: the lagoon belongs to Venezia), `elev` and
  `pop` (census 2021 residents per cell, same as world.json).
  Builders that need to know whether a cell is land of the regions must use `owner[cell] >= 0`.
* The **`_comuni` interim (fork)** (made by `comuni`) holds every municipal figure on the **842 codes of 1 January
  2026**, brought there before any sum (SPEC section 5, rule 5) with the Situas crosswalk (old code → 2026 code;
  codes created after 2018 are their own target; an unknown code fails the build). Mergers add up; a suppressed
  (null) part makes the merged value null, never reconstructed. `comuni: {code: {code, name, name_it, name_other,
  province (3 digits), abbr, area_km2, sll, population: {"2019": n, …, "2025": n}, age_bands: {"0_14", "15_17",
  "18_34", "35_64", "65_plus"} (latest year), value_added (euro | null), value_added_suppressed, sbs_persons_employed
  (| null), asia: {total, sections: {"B" … "S"}} (persons employed where they work, annual averages; a missing
  section = none), census: {total, "A", "0011", "0026", "0091", "0092", "0093"} (employed residents)}}`, `years:
  {population: [2019 … 2025], age, sbs, asia, census}`, `merges: {"<source>_<year>": {2026 code: [source codes]}}`,
  `provinces_published: {population: {3-digit code: n}, sbs: {province name: {persons_employed, value_added}}}`. The
  builder asserts that every year's population sums to the source's total, that each province's latest population
  equals the published total, and that ASIA has exactly the 842 codes.
* **Territory settings (fork)** live in `pipeline/core/region.py`: `HEX_KM` (hex radius, 1.5), `MARGIN_KM`, the ISTAT
  region codes, the boundary year and the whole-degree window for raster tiles. Nothing else hard-codes them.
* Python is **standard library only**. Downloads go through `Source.download()` (or `Source.download_prefix()` for the
  leading block of a big sorted file), which cache them and record provenance in `data/raw/<id>/manifest.json`;
  `Source.discard(rel_path)` forgets a cached file that turned out to be bad. All three wrap `core.fetch`.
  The file formats the standard library does not read are read by hand: polygon shapefiles and dBase tables
  (`core/geo.py`), tiled DEFLATE GeoTIFFs (`core/tiff.py`).
* **Interims for the fog labels (fork, Phase 5)**: `istat_boundaries` also keeps `neighbours: [{code, name, rings}]`,
  the other Italian regions (`DEN_REG`, the national file already downloaded) with an outline vertex inside the
  whole-degree window of `core/region.py`, rings in UTM km like the rest of that interim. `natural_earth` (Natural
  Earth 1:10m admin-0, pinned to release v5.1.2, public domain) keeps `countries: [{code (ADM0_A3), name (NAME_IT),
  name_en, rings}]` for the countries other than Italy with a vertex in that window, rings in lon/lat; a country
  without `NAME_IT` fails the processing. Only `neighbours.py` reads them; the world builder ignores `neighbours`,
  so no world rebuild follows from them.
* **Sources that read another interim (fork)**: `wikidata_comuni` keeps only the 842 municipalities of the `situas`
  interim and lists those without coordinates in `missing`, so `situas` must be processed first (sources are
  processed in id order, which already does it). Interim: `comuni: {code: {item, lon, lat, labels: {it, de, lld}}}`
  (a label is null where the item has none; **(fork, Phase 5)** the labels feed the `alt_names` of
  cities.json and counties.json), `missing`, `several_items`,
  `several_coords`, `endpoint` (the endpoint that answered).
* Under `--offline` (`core.fetch.OFFLINE`, `Source.offline`) sources skip discovery requests and use the newest complete
  cached data; a download of a file that is not cached raises `OfflineError`.
* **Builder checks.** Any module in `pipeline/build/` may define `check(web_dir: Path) -> list[(level, message)]`, level one
  of `PASS`, `NOTE`, `WARN`, `FAIL`. `pipeline check` discovers and runs them after its own checks (section "builder
  checks", each line prefixed with the module name), so a new builder never edits `pipeline/check.py`. Rules: read only
  `web_dir` (tests point it at a tiny synthetic dataset); report a **missing output as a NOTE** (never WARN/FAIL: the unit
  tests run every discovered check against a dataset without your files); a check that raises is reported as a FAIL.
  Validate your file's shape against this document (keys, types, null rules, cell ranges against world.json) and add a
  short data-quality summary (counts, coverage) as PASS/NOTE lines. The world builder's check holds the plausibility
  tests of SPEC section 4.

## world.json

```jsonc
{
  "version": 2,
  "grid": {"radius": 1.5, "cols": 95, "rows": 128},
  "width": 243.7, "height": 284.7, "margin": 15.0,
  "utm": {"min_x": 605.979, "max_y": 5220.268, "margin": 15.0},   // (fork) MapProjection kwargs: map km ⇄ UTM 32N km
  "owner":  [int],   // -1 water, -2 land outside the two regions, >=0 index into states (provinces)
  "county": [int],   // index into counties (municipalities), -1 if none (water, land outside the regions)
  "elev":   [int],   // metres. Land: mean of all the DEM samples in the hex (a surface model: buildings and canopy
                     // included). Water: 0 (no depth data is used)
  "elev_max": [int], // metres, the highest DEM sample in the hex (0 for water); the art uses it for snow
  "water":  [int],   // 0 land, 1 open sea, 2 coast and lagoon (sea within 4 hexes of land), 3 lake
  "relief": [int],   // 0 flat, 1 hills, 2 mountains, 3 peaks (alpine). 0 for water. A hilly or mountainous hex whose
                     // lower 60% of samples lies within 60 m is eased one class (valley floors)
  "cover":  [int],   // land-cover id (see tables.cover). 0 = none (water). Land outside the regions has a cover too
  "pct": {           // share of the cell's land pixels, 0..100 ints (land cells of the regions; 0 elsewhere)
    "forest": [int], "crop": [int], "pasture": [int], "grass": [int], "shrub": [int],
    "wetland": [int], "developed": [int]
  },
  "pop":    [int],   // (fork) census 2021 residents in the hex, from the ISTAT 1 km grid; 0 off the regions' land
  "tables": {
    "water":  [{"id": 0, "name": "Terra", "rule": "..."}, {"id": 1, "name": "Mare aperto", "color": "#1b4266", "rule": "..."}, ...],
    "relief": [{"id": 0, "name": "Pianura", "rule": "..."}, ...],
    "cover":  [{"id": 1, "key": "forest_deciduous", "name": "Bosco di latifoglie", "color": "#4f7a35", "worldcover": [10], "rule": "..."}, ...],
    "notes":  {"water": "...", "relief": "...", "cover": "...", "pop": "...", "rivers": "..."}   // "pop" (fork)
  },
  "states":   [{"fips": "021", "abbr": "BZ", "name": "Bolzano/Bozen",
                "region": "04", "region_name": "Trentino-Alto Adige/Südtirol",   // (fork)
                "area_km2": 7397.8415,   // (fork) official ISTAT surface area (Situas), inland water included
                "hexes": 1260}],         // (fork) cells inside the province's outline, land or water
  "counties": [{"geoid": "021001", "name": "Aldino/Aldein"}],   // the bilingual ISTAT form where there is one
  "rivers":   [{"name": "Adige", "rank": 2, "pts": [x0, y0, x1, y1, ...]}]   // clipped to the map; not drawn over water hexes
}
```

Texts that the interface shows (`name`, `rule`, `notes`) are in Italian.

**Water** comes from land cover, not from the administrative outlines (which include the Venice lagoon and the Veneto
shore of Lake Garda): a hex is water when at least half of its WorldCover pixels are permanent water (class 80) or have
no data (open sea). A water hex is a lake when its lowest DEM sample is at least 3 m high (sea and lagoon are at 0).
**(fork)** One amendment: a hex inside the regions' outlines that this rule makes water but that holds at least 3,000
residents (`pop` rule below) is land, with cover, elevation and relief from its own pixels like any land hex. It keeps
inhabited strips narrower than half a hex, such as the Lido of Venice and Chioggia.

**Owner** of a land hex: the province holding the majority of its 7 sample points (centre + six points 60% of the way
to each corner), looked up in the ISTAT municipality outlines; land with fewer than 4 points inside the regions is -2.

**Relief** from the standard deviation and the mean of the hex's DEM samples: hills from 30 m of deviation, mountains
from 150 m or a mean of 1,900 m, peaks from a mean of 2,300 m. The thresholds are written in `tables.relief`.

Cover ids (fixed, with the original keys) and the ESA WorldCover classes behind them: 0 none · 1 forest_deciduous ·
2 forest_evergreen · 3 forest_mixed (all three: class 10, tree cover; split by the hex's mean elevation, below 800 m,
from 1,200 m, and in between: a drawing choice, WorldCover has one tree class) · 4 scrub (20 shrubland) · 5 grassland
(100 moss and lichen) · 6 pasture (30 grassland: meadows and pastures) · 7 cropland (40) · 8 wetland (90, 95) · 9 urban
(50 built-up) · 10 barren (60) · 11 ice (70). A cell is **urban** (9) when its residents (`pop`) are at least 1,500
per km² of hex area (8,769 residents on a 1.5 km hex; the density of a Eurostat urban-centre grid cell; SPEC section 5,
rule 3), whatever its pixels, **or** when built-up is the largest group among its land pixels. Otherwise its cover is
that largest group (ties go to the natural cover). The rule is the same for every land cell: outside the two regions
there are no residents, so only the built-up half can apply there. `pct` keys: forest 10, crop 40, pasture 30, grass 100,
shrub 20, wetland 90 + 95, developed 50 (`developed` stays the WorldCover built-up share).

**Residents (fork)**: `pop` comes from the ISTAT 1 km population grid of the 2021 census (ETRS89-LAEA cells). Each
cell is split into four quarters with a quarter of its residents each, and a quarter goes to the hex holding its
centre. Values are kept for land hexes of the regions (`owner >= 0`), rounded to integers, and are 0 elsewhere.

**Rivers**: the main streams of OpenStreetMap river relations that run for at least 40 km inside the two regions or
along their border (within one hex). `rank` (2, 4, 6 or 7: smaller is wider) follows the length on the map: from 250,
120 and 60 km.

## cities.json

Built by `pipeline/build/cities.py` (Phase 2). A list sorted by population, descending. A city is a **local labour
system (SLL 2021)** whose central municipality is in the two regions: 52 today.

```jsonc
{
  "id": "0528",                   // 4-digit SLL 2021 code (Istat)
  "name": "Padova", "full": "Sistema locale del lavoro di Padova",   // name: the central municipality's Istat name,
                                  // bilingual where there is one ("Bolzano/Bozen")
  "alt_names": ["Bolzano", "Bozen", "Bulsan"],  // (fork) only where there are some: the central municipality's
                                  // counties.json alt_names, for the search; never displayed instead of `name`
  "states": ["PD", "VE"],         // abbrs of the provinces of its members in the regions, most populous first
  "metro": true, "capital": false, // every city: there is no national capital on this map
  "x": 133.8, "y": 204.8,         // map km: the Wikidata point, or the banner cell's centre (see "Position")
  "cell": 8696,                   // land cell of the regions (owner >= 0), unique per city; banners anchor here
  "position_source": "wikidata_near", // (fork) "wikidata" (x, y = the Wikidata point, in the banner cell),
                                  // "wikidata_near" (snapped near the point; x, y = the cell centre) or "residents"
                                  // (no Wikidata point: most populated hex; x, y = the cell centre)
  "population": 636092,           // residents on 1 January of nation.json `year` (Istat), members in the regions
  "employed": 284624,             // employed residents aged 15+ (Istat permanent census, nation.json years.employed)
  "yields": {"food": 5121, "production": 76992, "gold": 14919243000, "science": 36722, "culture": 1853},  // see docs/RESE.md
  "jobs": {"agriculture": 5121, "mining": 10, "manufacturing": 59043, "...": 0},  // persons employed by industry (below)
  "median_income": null, "median_rent": null, "home_value": null, "unemployment": null, "rent_burden": null,  // no source
  "gdp": 14919243000, "gdp_year": 2023,   // = yields.gold, euro: value added of firms (not GDP), see below
  "gdp_by_industry": null,                // no municipal source
  "gdp_suppressed": [],                   // (fork) members whose value added Istat suppressed, left out of gdp
  "growth": 0.0026, "growth_years": [2019, 2025],
  "counties": ["027003", "..."],          // member municipalities inside the regions (6-digit codes, 2026), sorted
  "centre": "028060",                     // (fork) the central municipality
  "members_outside": [],                  // (fork) members outside the regions (they never count), sorted
  "footprint": [7939, 8033, "..."],       // land cells of the regions that make up the city, sorted (see below)
  "pop_series": {"2019": 634412, "...": 0, "2025": 636092},
  "ranks": {"population": 1, "gdp": 1, "gdp_per_capita": 25, "growth": 23,
            "food": 2, "production": 1, "gold": 1, "science": 1, "culture": 3},   // 1 = top; null if value null
  "peers": ["0525", "0505", "..."]        // ids of the 5 cities closest in population
}
```

* **Members (SPEC section 5, rules 1-2)**: the SLL's municipalities from Situas, on the boundaries of 1 January 2026.
  Every figure sums only the members inside the regions (`counties`); the others are listed in `members_outside`
  (Verona: two in Lombardy; Storo, Pieve di Cadore). Municipalities of the regions whose SLL is centred outside get no
  city: nation.json `outside_sll` lists them.
* **Figures** come from the `_comuni` interim, where every source is already on the 2026 codes. `population` and
  `pop_series` (every year of `nation.years.pop_series`, on today's members, so like for like) from Istat's resident
  population; `employed` and Food from the 2021 census (residents); the other yields and `jobs` from ASIA local units
  2024 (where people work); Gold from the value added of firms 2023. Definitions, sector table and caveats:
  `docs/RESE.md` and `pipeline/build/yields.py`.
* **`jobs`** keys (Italian labels in nation.json `industries`): agriculture (census, residents), mining (B),
  manufacturing (C), utilities (D + E), construction (F), **trade (G; new key: wholesale + retail)**, transportation
  (H), accommodation (I), information (J), finance (K), real_estate (L), professional (M), admin (N), education (P),
  health (Q), arts (R), other (S). No `public_admin` (O: not in ASIA), `wholesale`, `retail`, `management`. Values
  are whole persons (ASIA's annual averages summed, then rounded).
* **Gold (`gdp`)** = the sum of the members' value added; a member Istat suppressed (2023: Arsiero 024007 and Laghi
  024049, in Schio's SLL) is left out and listed in `gdp_suppressed` (never reconstructed). `gdp` is null only if every
  member is suppressed. Unit `eur`.
* **Position (fork rule, decided on 29 November 2026)**: the banner goes to the centre of the central
  municipality, found from its coordinates in Wikidata (P625, source `wikidata_comuni`), projected to map km. Take the
  cell that contains the point and its six neighbours; among those that are land of the regions (`owner >= 0`) and
  belong to the central municipality (`_world.county` is the municipality, or the municipality is among the cell's
  `_world.county_samples`), the banner cell is the one with the most census residents (`_world.pop`); ties: the
  point's own cell, then the lower index. Why: Wikidata coordinates are sometimes rounded to hundredths of a degree
  (about 1 km) or sit off the built-up centre; within one hex of the point, the municipality's most populated hex is
  the town centre. If none of the seven cells qualifies (the point is on water, on land outside the regions or off
  the grid), the land cell of the central municipality's province (`owner ==` its index) whose centre is nearest to
  the point (searched within 10 rings, then over the whole grid; ties: lower index). The cell may be assigned to a
  neighbouring municipality (`county` is decided by the cell's centre sample) when the central one has a sample in
  it. **Fallback** for a central municipality without Wikidata coordinates (none today): the earlier rule, the hex
  with the most residents among the hexes whose municipality is the central one, or, if it has none, among the hexes
  where one of its 7 sample points falls (ties: more samples in the municipality, then the lower cell index). Either
  way, bigger cities choose first; a taken hex passes to the next candidate, then to the nearest free land cell of
  the regions within 2 rings. **`x`, `y` and `position_source`**: the projected Wikidata point and `"wikidata"` when
  the banner cell contains the point; otherwise the banner cell's centre, with `"wikidata_near"` (the city has a
  Wikidata point but the banner was snapped to a neighbour, to the nearest land of the province or moved by
  uniqueness) or `"residents"` (no Wikidata point). So `x`, `y` never lie outside the banner cell. They are rounded to
  0.1 km, with more digits only where that rounding would cross the cell's edge (Malcesine: 2 digits). The rule is also
  written in nation.json `position_rule`.
* **`footprint`**: a land cell of the regions (`owner >= 0`) belongs to a city when at least 4 of its 7 municipality
  samples (`_world.county_samples`) fall in the city's `counties`. The city's own `cell` is always included, so
  `footprint` is never empty.
* **`ranks`**: rank among all cities, 1 = highest, for `population`, `gdp`, `gdp_per_capita` (`gdp / population`),
  `growth` (1 = fastest growing) and each yield key. `null` where the value is null; non-null ranks are a permutation of
  1..N, ties broken by population.
* **`peers`**: the 5 other cities whose population is closest to this one's, by ratio (|log(p / q)|), nearest first.

**Growth** (cities, states and `nation.nation`): `growth = population(end) / population(2019) - 1`, a fraction, over
`growth_years = [2019, end]`, where `end` equals nation.json `year` (2025). Both populations are Istat's resident
population on 1 January, each brought to the 2026 municipalities before summing, so a city or province is compared on
the same territory in both years. `growth` is **null** (never a guess) above ±25% (the original's sanity cap; nothing
comes near it). Today every city, every province and the nation have a rate. `check` fails if a state or the nation has
none while `growth_years` is set, if rows disagree on `growth_years`, or if it does not end at nation.json `year`.

**Checks** (`cities.check`, the Phase 2 closing criteria): 52 cities; banner cells on land of the regions and unique;
`position_source` valid, with the count of each of its three values; the banner of the city centred on
Venezia (027042) not on the municipality's most populated hex (world.json `pop`, i.e. Mestre) and with at least 4 of
its 6 neighbours water (the lagoon's historic centre);
the ten most populous listed for a human to judge; every null yield explained (only Gold, by `gdp_suppressed`);
population of the cities + of the `outside_sll` municipalities = the nation's population; `pop_scale` lets the third
city reach the top city-art tier.

## states.json

Built by `pipeline/build/states.py`. A list of the nine **provinces**, in the same order as world.json `states`, each
with the same economic fields as a city (`population`, `employed`, `yields`, `jobs`, medians, `unemployment`,
`rent_burden`, `gdp`, `gdp_year`, `gdp_by_industry`, `gdp_suppressed`, `growth`/`growth_years` as above), summed over
the province's municipalities, plus `fips` (3-digit province code), `abbr`, `name`, **(fork)** `region`,
`region_name`, `area_km2` (as world.json), `ranks: {yieldKey: 1..9}` (1 = largest), and `label: {x, y, angle, size}`.

```jsonc
{"fips": "024", "abbr": "VI", "name": "Vicenza", "region": "05", "region_name": "Veneto", "area_km2": 2722.4814,
 "population": 854163,                   // must equal Istat's published provincial total (the build fails otherwise)
 "population_published": 854163,         // (fork) that published total
 "gdp": 22046514000, "gdp_year": 2023,   // = yields.gold: the PUBLISHED provincial value added (euro)
 "gdp_comuni": 21972072000,              // (fork) sum of the disclosed municipal value added (null if none)
 "gdp_suppressed": ["024007", "024049"], // (fork) municipalities whose value added Istat suppresses
 "...": "the other economic fields, ranks, label, land, energy"}
```

* **Gold**: the province's value added as Istat publishes it (matched by name; an unmatched name fails the build). It
  includes the suppressed municipalities, so `gdp − gdp_comuni` is their value added plus the source's rounding
  (thousands of euro). `check` (the Phase 2 criterion agreed with Filippo): with no suppressed municipality the gap
  must be within 500 € per municipality of the province; otherwise it must be positive, and the check line names the
  suppressed municipalities. 2023: only Vicenza has any (gap 74,442,000 €); elsewhere the gap is at most 5,000 €.
* **`label`** is an optional suggested anchor for the big province name: `angle` in degrees clockwise, `size` a
  suggested font height in map km, clamped to the original's 14..110 km scaled to the hex size. The frontend may
  compute its own.

Also, per state:

```jsonc
"land": {"forest": 0.312, "crop": 0.204, "pasture": 0.051, "grass": 0.12, "shrub": 0.08, "wetland": 0.06,
         "developed": 0.044},   // or null (no hexes)
"energy": {"unit": "MW", "total": 1995,
           "by_type": {"hydro": 0, "coal_plant": 976, "gas_plant": 1002, "waste": 0, "biomass": 17,
                       "pumped_storage": 0, "solar": 0},
           "sites": {"hydro": 0, "coal_plant": 1, "gas_plant": 2, "...": 0},
           "note": "Conta solo le centrali sulla mappa: ... non è la potenza installata della provincia."}
```

* **`land`**: land-cover shares as **0..1 fractions**: the mean of world.json `pct` over the state's cells
  (`owner == index`) that have land-cover samples (`cover > 0`). Keys are world.json `pct` keys. `null` for a state
  without such cells.
* **`energy`** (Phase 3): MW summed from the resources.json items whose `state` is the province (the province of the
  item's cell), for every resource type with unit `MW` present in resources.json (all such types appear; `0` means no
  mapped site, a real zero for the map, not for the province). **It only counts the mapped plants: 10 MW or more with
  a capacity written in OpenStreetMap**, and most plants have none there, so it is **not** the province's installed
  capacity; `note` (Italian, for the UI) says so in plain words. `sites` = number of mapped plants per type.
  `energy` is `null` if resources.json was not built.

## nation.json

Built by `pipeline/build/cities.py`.

```jsonc
{
  "vintage": "Istat, Popolazione residente al 1° gennaio, 2019–2025", "year": 2025,
  "gdp_vintage": "Istat, risultati economici delle imprese a livello territoriale, 2023 (…)",
  "nation": { /* same economic shape as a city, over ALL 842 municipalities (also those without a city), with: */
    "gdp": 139559217000,               // = yields.gold: the sum of the nine PUBLISHED provincial totals
    "gdp_comuni": 139484779000,        // (fork) sum of the disclosed municipal value added
    "gdp_suppressed": ["024007", "024049"],
    "population_published": 5939724   // (fork) sum of the published provincial totals (= population)
  },
  "yields": [{"key": "food", "icon": "y-food", "emoji": "🌾", "label": "Cibo", "color": "#7fbf3f",
              "unit": "workers|eur", "industries": ["agriculture"], "description": "..."}],   // gold: "eur"
  "industries": {"agriculture": "Agricoltura, silvicoltura e pesca (A): occupati residenti, censimento 2021", "...": "..."},
  // (fork) additions
  "jobs_note": "...",                  // what `jobs` counts, in Italian
  "pop_scale": 8.3,                    // SPEC section 5, rule 4, see below
  "pop_scale_rule": "...",
  "years": {"population": 2025, "growth": [2019, 2025], "pop_series": [2019, …, 2025], "age": 2025,
            "employed": 2021, "food": 2021, "jobs": 2024, "production": 2024, "science": 2024, "culture": 2024,
            "gold": 2023},             // which year each figure refers to
  "position_rule": "...",              // the banner position rule (cities.json "Position"), in Italian
  "outside_sll": [{"sll": "0337", "name": "MANTOVA", "comuni": ["023084"], "population": 2959}]
                                       // municipalities of the regions whose SLL is centred outside: no city
}
```

* **`pop_scale`**: 5,000,000 (the `megalopolis` tier of `web/js/render/art/city.js`) divided by the population of the
  third most populous city, rounded **up** to two significant digits, so the three most populous cities (Padova,
  Venezia, Verona) reach the largest city art once the frontend multiplies populations by it (frontend change pending).
* **`outside_sll`**: SPEC section 5, rule 2. 2025: 17 municipalities in 5 SLL (Mantova, Poggio Rusco, Lignano
  Sabbiadoro, Pordenone, Ferrara), `name` as Istat writes the SLL. With `population`, so that cities + these =
  `nation.population` (checked).
* The yields' descriptions and the `industries` labels are in Italian and name the source year.

## lenses.json

Produced by `pipeline/build/lenses.py`.

```jsonc
{
  "vintage": "Comuni ai confini del 1° gennaio 2026; dati 2019–2025 (anno indicato in ogni lente)",
  "groups": [{"id": "people", "name": "Persone"}, {"id": "prosperity", "name": "Economia"},
             {"id": "hazards", "name": "Rischi naturali"}, {"id": "land", "name": "Territorio"}],
  "lenses": [{
    "id": "density", "group": "people", "name": "Densità abitativa", "icon": "l-people", "emoji": "👥",
    "unit": "abitanti per km²", "format": "int|usd|pct|float|minutes|years",   // pct values are 0..1 fractions
    "scale": "log|linear", "domain": [7.5, 1300],   // 2nd-98th percentile of the hex values, computed at build time
    "ramp": ["#..", "..."], "higher_is": "good|bad|neutral",
    "source": "istat_population", "description": "...",
    "sources": ["istat_population", "situas"],   // (fork) every source whose numbers enter the lens; includes `source`
    "year": "2025",                // (fork) required: the year(s) of the data, as shown ("2019–2025" for a change)
    "signed": true,                // (fork) optional, pct lenses only: values may be negative (-1..1), e.g. growth
    "values": [number|null],       // per cell; null on cells that are not land of the regions
    "note": "..."                  // (fork: required) the caveat the legend always shows: what the number does not say
  }]
}
```

**(fork)** `format: "usd"` is a money amount: the front end prints it in euro (`web/js/format.js` `money`). `check`
requires a non-empty `year` and `note` on every lens (SPEC section 6: every lens has a year, a source and a caveat), and
that `sources`, when present, lists `source`.

**Categorical lenses** (`"format": "category"`): each value is an integer index into `categories` (or null);
`"categories": [{"id": "catholic", "name": "Catholic", "color": "#…", "description"?: "…"}]` (≥ 2), `ramp` = the
categories' colours in the same order, `"scale": "linear"`, `"domain": [0, n - 1]` (so the ramp stops land exactly on the
colours). The legend shows swatches (click one to show only it) and tooltips show the category name. `check` enforces all
of this.

**(fork) The lenses of this fork** (SPEC section 6; `pipeline/build/lenses.py`; texts in Italian, the rule stated in
`description` and in `docs/LENTI.md`). Ten have the municipality as their unit: the value is computed once per
municipality on the 842 codes of 2026 (`lenses.comune_metrics`, shared with counties.json) and spread onto the hexes
the original's way. A municipality's 2025 residents are spread over its hexes in proportion to how many of all its
sample points (`_world.county_samples`) fall in each hex; `density` = those residents ÷ the hex's land area (as the
original, so it conserves the population: `check` compares it with `_comuni`); every other municipal lens is the mean
of the hex's municipalities weighted by those residents, except `altitude`, weighted by the hex's samples (area). A
municipality with a null value is left out of the mean; a hex wholly in it is null. Domains are the 2nd–98th
percentile of the hex values (the original's `DOMAIN_NOTE`), except `growth` (symmetric around 0). The order below is
the order in the file; the original's ids are kept where the meaning carries over (`density`, `income`, the land lenses).

| id | group | format, scale | year | sources | municipal value | null |
|---|---|---|---|---|---|---|
| `density` | `people` | `int`, log | 2025 | `istat_population`, `situas` | residents ÷ Situas area (counties.json); the hex shows residents ÷ its land area | never |
| `growth` | `people` | `pct`, `signed: true`, linear, domain `[-m, m]` | 2019–2025 | `istat_population`, `situas` | (pop 2025 − pop 2019) ÷ pop 2019, 2019 brought to the 2026 codes (`_comuni`); no 25 % cap (the cities' `rate()` cap is not applied to municipalities) | never |
| `old_age` | `people` | `float`, linear | 2025 | `istat_population` | residents 65+ ÷ residents 0–14 × 100 (`_comuni.age_bands`) | never |
| `income` | `prosperity` | `usd` (euro), linear | 2024 | `mef_irpef` | reddito complessivo (amount) ÷ number of taxpayers, tax year 2024; the file has exactly the 842 codes | never |
| `productivity` | `prosperity` | `usd` (euro), linear | 2023 | `istat_sbs` | value added ÷ persons employed of the same table | 2 (Arsiero, Laghi: suppressed) |
| `manufacturing` | `prosperity` | `pct`, linear | 2024 | `istat_asia` | ASIA section C ÷ all sections | never |
| `tourism` | `prosperity` | `float`, log | 2025 | `istat_tourism`, `istat_population` | nights 2025 ÷ residents 2025; `note` carries ISTAT's flag (f) | 147 (no row: under the confidentiality threshold) |
| `altitude` | `land` | `int`, linear | 2021 | `istat_altimetry`, `situas` | ISTAT `MEDIA`; for the 2024 mergers the area-weighted mean of the merged municipalities (stated in the text) | never |
| `forest`, `farmland`, `developed` | `land` | `pct`, linear | 2021 | `worldcover` | per hex, unchanged from Phase 1 | cells without land pixels |
| `landslide` | `hazards` | `pct`, linear | 2024 | `ispra_idrogeo`, `situas` | `popfr_p3p4` ÷ `pop_res021`; mergers sum numerators and denominators; `-1` → null | never (no `-1` in the regions) |
| `flood` | `hazards` | `pct`, linear | 2020 | `ispra_idrogeo`, `situas` | `pop_idr_p2` ÷ `pop_res011` (census **2011**, said in `note`); same treatment | never |

The exposed-population lenses show the **share** of residents, not the count: on a map of municipalities from 125 to
255,000 residents a count would mostly redraw population; the counts are in counties.json (`landslide_pop`,
`flood_pop`). Icons not yet in `web/js/icons.js` fall back to the emoji: `l-growth` 📈, `l-age` (exists) 👵,
`l-productivity` 💼, `l-manufacturing` 🏭, `l-tourism` 🧳, `l-altitude` ⛰️, `l-landslide` 🪨, `l-flood` 🌊.

`lenses.py` defines `check(web_dir)`: every lens has `year`, `source` and `note` (FAIL otherwise); per-lens hex
summary; municipal values (read from counties.json) inside plausible ranges and nulls only where explained; and, for the
pipeline's own `web/data` only (the unit tests point `web_dir` elsewhere), the ten values of three municipalities chosen
by rule (most and least populated, most populated of the 2024 mergers) recomputed from the source interims.

## resources.json

Built by `pipeline/build/resources.py` (Phase 3) from `osm_infrastructure` (OpenStreetMap `power=plant`), with
`jrc_ppdb` as a cross-check only. In this fork the resources are **power plants only** (SPEC section 6): every plant of
**at least 10 MW** whose capacity is written as a number in OpenStreetMap (`plant:output:electricity`), inside the two
regions. Plants without a numeric capacity (most of them) are absent: every type's `description` says "impianti con
potenza indicata in OpenStreetMap". The original's per-type thresholds and its per-hex sums of wind and solar plants are
not used. Texts are in Italian.

```jsonc
{
  "version": 1, "vintage": "OpenStreetMap, dati al 2026-11-29",        // (fork)
  "sources": ["osm_infrastructure", "jrc_ppdb"],                       // (fork)
  "license": "… © OpenStreetMap contributors … ODbL 1.0 …",            // (fork) rule 15: derived from OSM, stays ODbL
  "types": [{"id": "hydro", "name": "Centrale idroelettrica", "category": "energy",
             "emoji": "💧", "icon": "r-hydro", "color": "#3fa7d6",
             "unit": "MW", "description": "… Impianti con potenza indicata in OpenStreetMap …", "source": "osm_infrastructure"}],
  "items": [{"type": "hydro", "name": "Centrale Santa Massenza", "x": 62.4, "y": 131.8, "cell": 5534,
             "value": 350.0, "detail": "fonte acqua; a bacino; gestore …; OpenStreetMap relation/6655144",
             "state": "TN", "cbsa": "0420", "osm": "relation/6655144"}],                 // osm: (fork)
  "summary": {…},
  "coverage": {"plants": 534, "with_capacity": 76, "without_capacity": 458, "below_threshold": 31,   // (fork)
               "without_type": 2, "without_land_hex": 0, "mapped": 43, "note": "…"},
  "crosscheck": {"source": "jrc_ppdb", "max_km": 3.0, "min_mw": 10.0, "note": "…",                  // (fork)
                 "by_type": {"hydro": {"osm": 33, "jrc": 57, "matched": 23}, "…": {}}}
}
```

* **Types** (rank order; only types with items appear): `nuclear`, `hydro`, `coal_plant`, `gas_plant`, **(fork)**
  `oil_plant` (icon `r-oil`), **(fork)** `waste` (termovalorizzatori), **(fork)** `biomass` (biomass, biogas, wood,
  biofuel, biomethane), `geothermal`, `pumped_storage`, `wind`, `solar`, `battery`. All are category `energy`, unit
  `MW`. `waste` and `biomass` have no icon in `web/js/icons.js` yet (`r-waste`, `r-biomass`): the map draws them as a
  plain disc of the type's colour until it gets one.
* **Type rule**: the first value of `plant:source` that maps to a type (OpenStreetMap lists the main source first;
  `detail` lists all of them); `hydro` with `plant:method=water-pumped-storage` is `pumped_storage`; a plant without
  `plant:source` takes the type its `plant:method` implies (photovoltaic → solar, run-of-the-river or water-storage →
  hydro, anaerobic digestion → biomass…), else it is left out (`coverage.without_type`).
* **Capacity** (`value`, MW, one decimal): `plant:output:electricity` read as `<number> <GW|MW|kW|W>` (an optional `p`
  for peak); a comma is a decimal separator; several values separated by `;` are summed if all parse; `yes`, a number
  without unit or a misspelt unit is "not stated". It is what the mappers wrote, not a measured figure.
* **Inside the regions**: the hex of the plant's point (node, or the centre of the way or relation) lies inside the
  regions' outlines (`_world.admin >= 0`, land or water); the item's `cell` is that hex if it is land of the regions,
  else the nearest land hex of the regions next to it. `state` = the province owning `cell`; `cbsa` = the cities.json
  city whose municipalities include `world.county[cell]`, or `null`. x/y are the true position (moved to the cell's
  centre only if they fell outside it).
* **`coverage`** counts the OpenStreetMap plants inside the regions: with and without a numeric capacity, below the
  threshold, without a known source, mapped.
* **`crosscheck`**: per type, the plants of at least 10 MW inside the regions in OpenStreetMap (`osm`, the items) and
  in the JRC Open Power Plants Database 2019 (`jrc`: units not decommissioned, summed per plant, type of the largest
  capacity) and how many pair up one-to-one, nearest first, with the same type within `max_km` (`matched`). JRC figures
  are never shown on the map; `resources.py` `check()` reports these counts as NOTE lines.

The frontend draws at most one icon per cell at low zoom (the highest-ranked type wins) and may show more when zoomed in.

```jsonc
"summary": {
  "note": "Totali delle sole centrali sulla mappa … Non sono la potenza installata …",
  "national": {"hydro": {"count": 33, "value": 2557, "unit": "MW"}, "...": {}},   // the two regions
  "states":   {"TN": {"hydro": {"count": 12, "value": 987, "unit": "MW"}, "...": {}}}   // only types present
}
```

`summary.national` (the two regions together) has every type in `types`; `summary.states` has, per province abbr with
at least one item, the types present there. `value` is the rounded sum of the items' `value`. `pipeline/check.py`
validates the core shape and the summary; `resources.py` `check()` adds the threshold, land, province, ODbL, per-type,
coverage and cross-check lines.

## counties.json

One row per county on the map (the lower 48 + DC, world.json `counties` order), **column-oriented**:

```jsonc
{
  "vintage": "ACS 2024 5-year",
  "fields": [{"key": "population", "label": "Population", "format": "int", "unit": "people", "higher_is": "neutral",
              "source": "acs_5yr", "description": "..."}],    // one entry per column, in column order
  "columns": ["geoid", "name", "state", "population", "land_km2", "density", "income", "home_value", "poverty",
              "median_age", "foreign_born", "bachelors", "broadband", "commute", "homeownership", "uninsured",
              "forest", "crop", "pasture", "developed", "cbsa", "cell"],
  "rows": [["01001", "Autauga County", "AL", 59285, 1539.6, 38.5, 69841, 197900, 0.11, 39.1, ...,  "33860"]]
}
```

`rows[i][j]` is column `columns[j]` of county i; `fields` describes each column (`fields[j].key == columns[j]`).
`format` is one of the lens formats plus `text` (geoid, name, state, cbsa) and `km2`; as in lenses, `pct` values are
**0..1 fractions**. County metrics are computed exactly as the matching lenses (lens id `age` → `median_age`, `home` →
`home_value`). `density` = ACS population ÷ Gazetteer land area (people / km²). Land shares (`forest`, `crop`,
`pasture`, `developed`, same groupings as world.json `pct`) are the mean of the hex shares over the county's sample
points (`_world.county_samples`: a hex counts once per sample of the county in it), `null` for small counties that no
sample hits. `cbsa` is the cities.json id of the metro/micro area the county belongs to (OMB delineation), or `null`
(not in a CBSA, or in one too small for ACS 1-year data and so not in cities.json). `cell` (format `int`) is a
representative US land cell: the one nearest the county's Gazetteer centre point, in its own state where possible, so a
county smaller than a hex can still be ringed and framed. `null` always means no data.

**(fork) As built here** (`pipeline/build/counties.py`, Phase 4): one row per **municipality**, the 842 of world.json
`counties` in the same order; about 215 kB. The original's columns keep their keys and meaning: `geoid` (6-digit code),
`name` (the official name, bilingual where Situas has two forms: `Aldino/Aldein`), `state` (province car-plate code, the
states.json `abbr`), `population` (residents on 1 January 2025), `land_km2` (the official Situas area, **inland water
included**: lagoon and lakes), `density` (population ÷ `land_km2`; the density *lens* divides by the land on the map
instead), `income` (the `income` lens: declared income per taxpayer), the land shares, `cbsa` (the cities.json id of
the municipality's SLL 2021; `null` for the 17 municipalities of SLLs centred outside the regions) and `cell` (a land
cell of the municipality near its Wikidata point, by `cities.point_cell`, the city-banner rule). `home_value`,
`poverty`, `median_age`, `foreign_born`, `bachelors`, `broadband`, `commute`, `homeownership`, `uninsured` have no open
municipal source in this version: the columns are there, **always null**. The US-only columns after `cell` (faith,
wellbeing, disasters, veterans, armed forces) are not built.

After `cell`, in this order: `y_food`, `y_production`, `gdp`, `y_science`, `y_culture` (the five yields of `_comuni`,
same rules as the cities, `yields.py`; `gdp` is value added, null where suppressed), `employees` (ASIA persons employed,
all sections), `growth` (`signed: true`), `old_age`, `taxpayers`, `productivity`, `manufacturing`, `nights`, `tourism`,
`altitude`, `landslide_pop`, `landslide`, `flood_pop`, `flood`. Each lens column equals the municipal value of the lens
with the same id. **(fork) field keys**: lens columns carry `lens` (the lens id), `sources` and `year`; a `pct` column
with `"signed": true` may be negative (`check` allows −1..1 there, 0..1 elsewhere).

**(fork) `aggregates`**, the lens metrics of every city, province and the whole map, for the Explorer's SLL and
province tables (the front end's population-weighted roll-up of municipal ratios is not exact for ratios):

```jsonc
"aggregates": {
  "columns": ["population", "land_km2", "density", "growth", "old_age", "taxpayers", "income", "productivity",
              "manufacturing", "nights", "tourism", "tourism_lower_bound", "altitude", "landslide_pop", "landslide",
              "flood_pop", "flood"],
  "cities": {"0528": [636092, 1040, 611.4, 0.0026, 215.8, ...]},   // cities.json id → row (in-region members only)
  "states": {"BZ": [...]},                                         // states.json abbr → row
  "nation": [...]                                                  // the 842 municipalities
},
"merges": {"istat_altimetry": {"024128": ["024044", "024103"]}, "ispra_idrogeo": {...}}   // 2026 code ← source codes
```

Every ratio is Σ numerator ÷ Σ denominator over the members (never a mean of ratios): density over the official
areas, `old_age` from summed age bands, `income` from summed income and taxpayers, `altitude` area-weighted (altimetry
areas). A member with a null makes the group null (value added per person employed in Schio), with two exceptions:
provinces and the whole map take value added and persons employed from Istat's published provincial totals (which
include the suppressed municipalities, as states.json `gdp`); `tourism` follows districts.json: nights of the members
with a row ÷ residents of all members, with `tourism_lower_bound: true` when a member has no row. Populations equal
cities.json and states.json (`check`).

**(fork) `alt_names`** (Phase 5, SPEC section 5 rule 6: "the search accepts Italian, German and Ladin"), outside
`columns` so the Explorer's table does not change:

```jsonc
"alt_names": {"021061": ["Ortisei", "St. Ulrich", "St. Ulrich in Gröden", "Urtijëi"], "025016": ["Anpezo"]}
```

geoid → the other names a search should accept for the municipality; a municipality with none is absent. Rule
(`cities.alt_names`): the two halves of the Istat name when it has two forms (Situas `name_it`, `name_other`: the
`Bolzano/Bozen` and `San Giovanni di Fassa-Sèn Jan` kind), then the Wikidata labels in Italian, German and Ladin
(`wikidata_comuni`), in that order, without a trailing qualifier in brackets (Wikidata's disambiguation: "Arco
(Trentino)", "Val de Zoldo (chemun)"), each kept only if it differs from the displayed `name` and from the names kept
before it, ignoring case, runs of spaces and the typographic apostrophe. Values come verbatim from the sources
(Wikidata's Ladin labels include some that are only copies of the German or Italian name; those are dropped as
repeats). cities.json `alt_names` is the list of the central municipality. `check`: lists of distinct trimmed strings
that never repeat the displayed name, keys among the rows, both halves of every bilingual name present, every city
equal to its central municipality.

## Optional map-layer files

Every file below is **optional**: the app and `check` work without it, and each owning builder validates its own file with
a `check(web_dir)` (see Pipeline conventions). Shared rules:

* Top level always has `"version": 1`, `"vintage"` (a human string, or `{part: string}`), and `"sources": [source ids]`
  (sources.json ids, so the Almanac can cite them).
* `cell` = a world.json cell index (pointy-top odd-r, `row * cols + col`); a site's `cell` is a US land cell (`owner >= 0`)
  unless stated. `x`, `y` = map km. `county` = 5-digit GEOID from world.json `counties` (or null), `cbsa` = a cities.json
  `id` (or null), `state` = postal abbr.
* Money is **US dollars** (not thousands or millions) unless the key says otherwise (`_musd`); shares are 0..1 fractions;
  `null` = unknown, never `0`. A value that is a **lower bound** (suppressed parts left out) says so (`lower_bound: true`
  or a `suppressed` count).
* Rules that pick things (districts, wonders, routes) are published inside the file as text (`rule` / `rules`) so the UI
  and the Almanac can quote them.
* **Loading** (browser): `infrastructure`, `wonders` and **(fork)** `neighbours` load eagerly right after the first frame
  (keep each **under ~300 kB**); `citizens`, `districts` (and `counties`) load on demand with `app.loadData(name)`.
  **(fork)** `military`, `trade` and `disasters` are not built here and the browser never requests them.

### citizens.json (lazy)

Per city, the citizen mix for the City View's person icons, built by `pipeline/build/citizens.py`. **Version 1 fills
only the age row** (agreed with Filippo), from Istat's resident population by age on 1 January of `year`
(`istat_population`, through the `_comuni` interim), summed over the city's `counties` (members inside the regions).
The other four rows have no municipal source in version 1 and are `null` in every city and in the national row. Figures
are computed in the pipeline with **largest-remainder rounding** (each row's figures sum exactly to its `figures`
count), so the frontend only draws icons.

```jsonc
{
  "version": 1, "vintage": "Istat, popolazione residente per età al 1° gennaio 2025", "year": 2025,
  "sources": ["istat_population"],
  "figures": {"workforce": 20, "age": 10, "commute": 10},   // icons per row (education/nativity have no figures)
  "rows": {"workforce": "Occupati per professione", "age": "Residenti per età", "commute": "…", "education": "…", "nativity": "…"},
  "groups": {   // the categories of each row, in display order; labels in Italian
    "workforce": [{"key": "executive", "label": "Dirigenti e imprenditori", "icon": "c-executive",
                   "lines": "Nessuna fonte comunale nella versione 1: riga vuota (null)"},
                  {"key": "engineer"}, {"key": "scholar"}, {"key": "healer"}, {"key": "service"}, {"key": "clerk"},
                  {"key": "farmer"}, {"key": "builder"}, {"key": "maker"}],
    "age": [{"key": "child", "label": "Bambini e ragazzi (0–17 anni)", "icon": "c-child",
             "lines": "Istat, popolazione residente per età: classi 0–14 + 15–17"},
            {"key": "young"}, {"key": "midlife"}, {"key": "elder"}],
    "commute": [{"key": "drove_alone"}, {"key": "carpool"}, {"key": "transit"}, {"key": "walk"}, {"key": "other"}, {"key": "home"}],
    "education": [{"key": "less_than_hs"}, {"key": "high_school"}, {"key": "some_college"}, {"key": "bachelors"}, {"key": "graduate"}],
    "nativity": [{"key": "born_in_state"}, {"key": "other_state"}, {"key": "native_abroad"}, {"key": "foreign_born"}]
  },   // every entry has "label", "lines" (where its figure comes from) and a suggested "icon" id
  "rule": {"specialist_high": 1.5, "specialist_low": 0.67, "min_share": 0.01, "max_high": 4, "max_low": 2, "text": "…"},
  "national": { /* the two regions together (all 842 municipalities); "specialists": [] and no "reliable" */ },
  "cities": {"0528": { /* a row */ }}   // every cities.json id
}
// a row:
{
  "workforce": null, "commute": null, "education": null, "nativity": null,   // no source in version 1
  "age": {"total": 636092, "counts": {"child": 91358, "young": 111856, "midlife": 275602, "elder": 157276},
          "shares": {"child": 0.144, …}, "figures": {"child": 1, "young": 2, "midlife": 4, "elder": 3}, "median": null /* no median age by municipality in the source used */},
  "specialists": [],   // same shape as the original's; none today: no city's age share reaches 1.5× or 0.67× the regions'
  "reliable": true   // registry counts, not survey estimates: true everywhere
}
```

* `counts` are whole people; `total` = their sum = the population of the row; `shares` = count ÷ `total`, 3 decimals.
* Age bands (Istat): child = 0–14 + 15–17, young = 18–34, midlife = 35–64, elder = 65 and over.
* `specialists`: categories whose share is ≥ 1.5× (up to 4, strongest first) or ≤ 0.67× (up to 2, strongest first)
  the share of the two regions; categories under 1% both in the city and in the regions are skipped as noise. Ratios
  are computed from unrounded shares.

### districts.json (lazy)

**Adapted (Phase 3).** Real industry specialisation from ISTAT ASIA local units 2024 (`istat_asia`: persons employed
in the local units of firms, where they work, by municipality and 3-digit ATECO 2007 group, all Italy in one file),
as strategy-game districts, built by `pipeline/build/districts.py` (rule and thresholds copied from the original; see
`docs/DISTRETTI.md`). **City values are sums of member municipalities inside the regions** (cities.json `counties`),
and LQ = (city persons employed in the district's ATECO codes ÷ city total) ÷ (the same ratio for **Italy**, from
the same file: "national" means Italy here, not the two regions). The total is everything ASIA covers (no
agriculture, no public administration, no public bodies). ASIA hides nothing: `suppressed` is always 0 and
`lower_bound` false. Titles come from `istat_ateco` (ATECO 2007 aggiornamento 2022 structure file, sentence case).
Nights spent come from `istat_tourism` (2025). About 300 kB: load on demand.

```jsonc
{
  "version": 1, "vintage": "ASIA unità locali 2024", "year": 2024,
  "sources": ["istat_asia", "istat_ateco", "istat_tourism", "situas"],
  "rule": {"min_lq": 1.25, "min_jobs": 1000, "min_share": 0.01, "specialty_lq": 3.0, "specialty_jobs": 5000,
           "specialty_share": 0.005,
           "min_district_jobs": 250,                          // (fork) floor for a city's district, broad or
                                                              // specialty; not applied to `counties`
           "max_per_city": 5, "harbor_needs_water": true, "badge_lq": 6.0,
           "badge_share": 0.03, "college_share": null,        // no IPEDS rule here
           "text": "…(Italian; quote this in the UI)…", "county_note": "…"},
  "catalog": [{
    "id": "industrial_zone", "name": "Zona industriale", "icon": "d-industrial-zone", "color": "#c2643a",
    "naics": ["C", "05", "06"],      // ATECO 2007 codes summed (section letter, 2-digit division or 3-digit group);
                                     // the key keeps the original's name
    "own": [],                       // no ownership split in ASIA
    "sub": {"151": "Preparazione e concia del cuoio; …", …},   // specialities: 3-digit groups → ISTAT title
                                     // (the Industrial zone lists every group of C, 05 and 06)
    "badge": {"id": "industrial", "label": "Città delle fabbriche", "labels": {"151": "Città della concia", …}},
    "description": "…", "caveat": null
  }],
  "industries": {"151": {"title": "Preparazione e concia del cuoio; …", "us_emp": 69037}},  // every code used in
                                     // the file; us_emp = persons employed in ITALY (key name of the original)
  "national": {"emp": 18845824, "avg_pay": null, "area": "Italia"},
  "tourism": {"year": 2025, "population_year": 2025,                                            // (fork)
              "flags": {"(f)": "Dal 2025 i dati includono … non sono pertanto confrontabili con gli anni precedenti"},
              "note": "…"},          // the UI must show the (f) caveat next to any nights figure
  "cities": {"0506": {
    "emp": 87019, "avg_pay": null, "counties": [32, 32],        // [members with ASIA data, members in the regions]
    "top": [{"naics": "151", "emp": 9493, "lq": 29.78, "avg_pay": null, "oty_pct": null,
             "suppressed": 0, "lower_bound": false}],           // up to 8 groups by LQ, ≥ 1,000 persons employed
    "districts": [{"id": "industrial_zone", "lq": 2.66, "emp": 47719, "share": 0.5484, "avg_pay": null,
                   "sub": "151", "sub_lq": 29.78, "sub_emp": 9493, "sub_lower_bound": false,
                   "via": "broad", "strength": 29747, "suppressed": 0, "lower_bound": false}],
                   // tourist_district entries also carry "nights_per_resident" and "nights_lower_bound" (fork)
    "badge": {"id": "industrial", "label": "Città della concia", "district": "industrial_zone", "basis": "asia",
              "text": "Preparazione e concia del cuoio; …: 29,8× la quota italiana di addetti",  // Italian numbers
              "sub": "151",                  // (fork) the speciality that names it, null for a generic label
              "nickname_missing": false}     // (fork) true if the speciality qualifies but has no nickname yet
           | null,                           // no district: "diversified"
    "tourism": {"nights": 289746, "arrivals": 120503, "nights_per_resident": 1.4,   // (fork) members with a row;
                "members": [25, 32], "missing": ["024003", …], "lower_bound": true},  // ÷ residents of all members;
                                                // null values when no member has a row (unknown, never 0)
    "istat_class": {"class": "A", "class_name": "SL del \"Made in Italy\"", "group": "A3",   // (fork) situas:
                    "group_name": "Sistemi locali delle pelli, cuoio e calzature"},      // ISTAT's own class
    "lq_codes": {"C": [47719, 2.66], "15": [9775, 15.18], "151": [9493, 29.78], …}       // (fork) [emp, LQ] of
  } | null},                                   // every section, division and group with ≥ 50 persons employed
  "counties": {"024005": {"emp": 340, "districts": [["industrial_zone", 2.89, 203], …]}}  // [id, lq, emp], same rule
}                                              // (no Harbor water test, no 250 floor), all 842 municipalities
```

Districts (fixed ids, in this order; ATECO 2007). The original's `government_plaza` and `encampment` are **dropped**:
ASIA does not cover public administration or the armed forces.

| id | name | summed ATECO | specialities (`sub`) | badge id |
|---|---|---|---|---|
| campus | Campus | 72, 854, 62, 582, 631 | 721, 722, 854, 620, 582, 631 | scientific |
| commercial_hub | Centro finanziario | K | 641, 651, 661 | commercial |
| industrial_zone | Zona industriale | C, 05, 06 | every group of C, 05, 06 (99) | industrial |
| harbor | Porto | 50 | 501, 502, 503, 504 | maritime |
| theater_square | Piazza dei teatri | 90, 59, 60 | 900, 591, 592, 601, 602 | cultural |
| entertainment_complex | Complesso per lo svago | 92, 93 (no hotels) | 920, 931, 932 | entertainment |
| aerodrome | Aeroporto | 51, 303 | 511, 512, 303 | aviation |
| aqueduct | Acquedotto e diga | 35, 36, 37 | 351, 352, 360, 370 | utility |
| tourist_district **(fork)** | Distretto turistico | 55, 56 | 551, 552, 553, 559, 561, 562, 563 | touristic |

* **Rule** (also in `rule.text`): as in the original. A district appears when its summed LQ ≥ 1.25 and it has
  ≥ 1,000 persons employed or ≥ 1% of the city's (`via: "broad"`), or when one of its specialities has LQ ≥ 3 with
  ≥ 5,000 persons employed or ≥ 0.5% of the city's, never under 1,000 (`via: "specialty"`). **(fork)** Either way
  a **city's** district needs ≥ `rule.min_district_jobs` (250) persons employed: this map's addition to the
  original's thresholds (a declared derogation from SPEC section 6, approved), because 1% of a small Alpine SLL is a
  few dozen people. It does **not** apply to the `counties` districts: in a municipality of a few hundred jobs a
  district of 150 can be a quarter of all its work. The listed speciality
  (`sub`) is the one with the **highest LQ** (SPEC section 6; the original took the most persons employed above the
  norm) among those that pass the specialty test, or, when none does, among those with ≥ 1,000 and LQ > 1; ties go
  to more persons employed, then the lower code. Ranked by `strength` (as in the original: for a district that
  passes by a speciality, the qualifying speciality with most persons employed above the norm); up to 5. Harbor needs a footprint hex that is
  water or next to water, or that a world.json river crosses.
* **Badge** = the strongest district's `badge`, unless a listed district has LQ ≥ 6 and ≥ 3% of the city's persons
  employed. The label is the speciality's nickname (`labels[sub]`) when that speciality has LQ ≥ 3, else the
  district's generic nickname. One table of nicknames, in `docs/DISTRETTI.md` and the builder.
* The only code counted in two districts is 303 (aircraft, inside C and in the Aerodrome), as in the original
  (NAICS 3364). Port and airport services (ATECO 52.22–52.24) sit in group 522 with land transport services and are
  not counted.
* **Tourism (fork).** Nights per resident = nights of the members with a row in the ISTAT file ÷ residents (2025)
  of all members. ISTAT publishes no row for municipalities below its confidentiality threshold (147 of the 842):
  `lower_bound` is then true and the UI shows "≥". Nights do not assign the tourist district on their own (in the
  2025 data every city above 30 nights per resident already passes the persons-employed rule).
* `avg_pay` and `oty_pct` are null (ASIA has no pay and one year is used). Persons employed are annual averages,
  rounded to whole persons in the file; LQs are computed before rounding.

### infrastructure.json (eager)

Tile improvements: motorways and main railway lines rasterised onto hex links (no polylines), plus ports and airports
as sites. Built by `pipeline/build/infrastructure.py` (Phase 3) from `osm_infrastructure` (OpenStreetMap through
Overpass), `eurostat_transport` (Eurostat `avia_paoa` and `mar_go_aa`), `wikidata_airports` (coordinates by ICAO code)
and `wikidata_ports` (port coordinates by UN/LOCODE); the last three are in `pipeline/sources/transport_hubs.py`. About 20 kB. Texts
(`rules`, names of classes and hubs, notes) are in Italian.

```jsonc
{
  "version": 1,
  "vintage": {"roads": "OpenStreetMap, dati al 2026-11-29", "rail": "…", "ports": "Eurostat mar_go_aa, 2025",
              "airports": "Eurostat avia_paoa, 2025"},
  "sources": ["osm_infrastructure", "eurostat_transport", "wikidata_airports", "wikidata_ports"],
  "license": "… © OpenStreetMap contributors … ODbL 1.0 …",   // (fork) rule 15: derived from OSM, stays ODbL
  "rules": {"roads": "…", "rail": "…", "ports": "…", "airports": "…"},   // selection rules, quotable in the UI
  "road_classes": [{"id": "motorway", "name": "Autostrada"}],
  "rail_tiers": [{"id": "main", "name": "Linea principale"}],
  "hubs": {"L": "Grande scalo (…)", "M": "Scalo medio (…)", "S": "Piccolo scalo (…)", "N": "Scalo minore (…)"},
  "roads": [[3721, 3722, 0, "A4"]],   // [cell a, cell b, class index, route name or null]; a < b, neighbours, unique pair
  "rail": [[3721, 3816, 0]],          // [a, b, tier index]; a < b, neighbours, unique pair
  "ports": [{"id": "ITVCE", "name": "Venezia", "type": "coastal", "rank": 5,
             "tons": 28488000, "unit": "t", "domestic": null, "foreign": null, "imports": null, "exports": null,
             "year": 2025, "eurostat": "IT_0ITVCE", "wikidata": "Q641", "position": "comune",   // last four: (fork)
             "x": …, "y": …, "cell": 8425, "county": "027042", "cbsa": "0525", "state": "VE"}],   // sorted by rank
  "airports": [{"id": "LIPZ", "name": "Aeroporto di Venezia-Marco Polo", "city": "Venezia", "hub": "L|M|S|N|null",
                "enplanements": 5921681, "enplanements_prev": 5797876, "cargo_lbs": null, "year": 2025,
                "passengers": 11836223, "passengers_prev": 11579304, "last_year": 2025, "note": null,   // (fork)
                "eurostat": "IT_LIPZ", "wikidata": "Q849347",                                          // (fork)
                "x": …, "y": …, "cell": …, "county": …, "cbsa": …, "state": "VE"}]   // sorted by passengers, desc
}
```

* **Links** join **neighbouring** cells, at least one end on land of the regions (`owner >= 0`) and neither end on
  land outside them (`owner == -2`: Austria, Switzerland, the other Italian regions; the Overpass window covers
  10–14° E, 44–48° N). Each OpenStreetMap way is clipped to the map and sampled every 0.24 km (the original's 4 km on
  25 km hexes, scaled to `HEX_KM`); a sample on foreign land breaks the line; gaps between samples are filled by a hex
  line walk, and a cell the line only clips at a corner is dropped (so a road along a row boundary does not zigzag).
  Ways are rasterised one by one: chaining the ways of a motorway end to end joins the two carriageways into loops,
  and the corner rule then cuts their tips. A pair appears once.
* **Roads**: one class, every way tagged `highway=motorway` (carriageways; slip roads, `motorway_link`, are left out).
  The route name is the national `ref` (`A4;E70` → `A4`, `A 22` → `A22`; an E-route only when nothing else is given;
  `SPV` for the Pedemontana Veneta); where several routes share a link the lowest number wins; `null` where no way on
  the link has a `ref`.
* **Rail**: one tier, every way tagged `railway=rail` + `usage=main`. OpenStreetMap's `highspeed=yes` would give a
  second tier, but inside the regions it covers 13 links (about 34 km), so it is not used.
* **Ports**: every port of `mar_go_aa` (main ports, gross weight of goods handled) whose position falls in a hex
  inside the regions (`_world.admin >= 0`). Eurostat's code is `IT_` + one character + the UN/LOCODE (`IT_0ITVCE` →
  `ITVCE`); the position is that of the Wikidata item carrying that UN/LOCODE (P1937, compared without spaces): if
  several items carry it, an instance of port or harbour (Q44782, Q283202, or a subclass) wins, then a comune of Italy
  (Q747074), then any other item; within each, one with coordinates, then the lowest item number; of several best-rank
  coordinates (P625), the lowest (longitude, latitude). `wikidata` is that item, `position` what it is (`port`,
  `comune`, `other`). No matching by name. Codes named "Italy – …" in Eurostat's REP_MAR code list are national aggregates, not ports. `tons` are
  **tonnes** (`unit: "t"`; Eurostat publishes thousands of tonnes; the original had short tons), latest year in the
  dataset; `rank` = position among the Italian ports of the table that year; `type` is `coastal` (all are sea ports);
  `domestic`/`foreign`/`imports`/`exports` are `null` (not fetched). For Venezia (Q641) and Chioggia (Q55416) the code
  sits on the comune, so the position is the town's and is indicative: Venezia falls in the historic centre, not at
  Porto Marghera. A port without a Wikidata item with coordinates is left out (the build lists them: Ischia, Elba,
  Egadi, Eolie, which are island groups without a UN/LOCODE, and Vada; none is in the regions' area).
* **Airports**: every airport of `avia_paoa` whose Wikidata position (by ICAO code, P239) falls in a hex inside the
  regions. `passengers` (fork) = passengers carried (arrivals + departures, `PAS_CRD`) in the latest year of the
  dataset, `enplanements` = passengers departing (`PAS_CRD_DEP`), `_prev` = the year before; `cargo_lbs` is always
  `null` (not fetched). An airport whose series stops before that year stays with these `null`, its `last_year` and a
  `note`, if it has data in the last 15 years (Bolzano: series ends in 2012); an older series is left out (Verona
  Boscomantico, 1993–2001). `hub` follows FAA's rule on each airport's share of the departing passengers of all the
  Italian airports reporting to Eurostat: `L` ≥ 1%, `M` ≥ 0.25%, `S` ≥ 0.05%, `N` below; `null` without passengers.
  `city` = the municipality of the site's cell. `name` = the item's Italian label in Wikidata.
* A site's `cell` is the land cell of the regions at its point, else the nearest within 2 hexes; `x`/`y` stay the true
  position (a port's may be on water). `county` = 6-digit municipality code of that cell, `cbsa` = the cities.json city
  whose municipalities include it, `state` = province abbr.

### trade.json (eager)

Freight "trade routes" between FAF5 zones (`faf5`), domestic flows only (`trade_type` 1), newest FAF year. Built by
`pipeline/build/trade.py` (after infrastructure, whose road links the drawn paths follow). About 70 kB.

```jsonc
{
  "version": 1, "vintage": "FAF5.7.1, 2024", "year": 2024, "sources": ["faf5"],
  "rule": "The 40 largest domestic freight flows by value between FAF zones in different states …",   // quote in the UI
  "path_note": "FAF gives a shipment's start and end zones, not its route: …",                          // quote in the UI
  "units": {"value_musd": "million current US dollars", "tons_k": "thousand short tons", "tmiles_m": "million ton-miles"},
  "modes": [{"id": "truck", "name": "Truck"}, {"id": "rail", …}, {"id": "water"}, {"id": "air"}, {"id": "multiple"},
            {"id": "pipeline"}, {"id": "other"}],                  // FAF dms_mode 1..7, in this order
  "commodities": {"43": "Mixed freight"},                          // SCTG2 code → FAF's short name (codes used below)
  "national_musd": {"domestic": 19788731.6, "import": 3134841.1, "export": 2045950.5},   // all zones incl. AK and HI
  "zones": [{"id": "092", "faf": ["092", "341", "363", "423"], "name": "New York-Newark, NY-NJ-CT-PA", "short": "New York",
             "kind": "metro|rest_of_state", "states": ["CT", "NJ", "NY", "PA"], "cities": ["35620", "…"],   // population order
             "counties": 30,                                          // member counties on the map
             "anchor": {"cell": 3845, "x": …, "y": …, "city": "35620" | null} | null,
             "partners": [["251", 61923.5, "truck"]],                // top 5 partner zones, any state: [zone, value_musd, top mode]
             "totals_musd": {"within": …, "other_zones": …, "import": …, "export": …}}],   // sorted by id
  "routes": [{"a": "092", "b": "251", "rank": 1, "value_musd": 61923.5, "tons_k": 15089.1, "tmiles_m": 3471.2,
              "modes": {"truck": 0.7268, "rail": 0.01, "...": 0}, "top_mode": "truck", "top_commodity": "43",
              "dist_km": 306, "path": [3845, 3846, "…"]}]           // rank order (value, desc)
}
```

* **Zones**: Alaska and Hawaii are dropped (115 zones remain). The parts of one CFS area split by a state line
  (same CSA/CBSA code) are **merged** into one zone: `id` = its lowest FAF code, `faf` lists the parts. Member counties
  come from the 2023 OMB delineation (CSA or CBSA code within the part's state; Knoxville's 2017 CSA 314 is today's 315);
  a rest-of-state zone holds the state's other counties. Each cities.json city joins the zone holding most of its
  member counties. `anchor` = the biggest city's banner cell, or (no city) the land cell nearest the middle of the
  zone's cells; `null` only if neither exists.
* **Routes**: only flows between FAF parts in **different states** count, the two zones may share no state, and their
  anchors must be ≥ 250 km apart; both directions are summed; the 40 largest by value are kept. `modes` are value
  shares (sum to 1). `top_commodity` is the largest SCTG2 by value among each part pair's top 5. `path` is a chain of
  neighbouring cells from `a`'s anchor to `b`'s along the cheapest road links (Interstate < major < rail < cross-country
  < water steps): a drawing aid, not data (FAF assigns no route).
* Values are FAF model estimates in **million current dollars** (`value_musd`) and **thousand short tons** (`tons_k`), as
  FAF publishes them; say so in the UI. Pipeline-dominated routes (crude, gas) are real and should get their own style.

### military.json (eager)

Built by `pipeline/build/military.py` from `mirta` (`sources/mirta.py`), `dmdc_personnel` (`sources/dmdc.py`),
`oldcc_spending` (`sources/oldcc.py`) and `acs_5yr`. About 280 kB (mostly installations).

```jsonc
{
  "version": 1,
  "vintage": {"installations": "DoD MIRTA FY2025 (layer edited …)", "personnel": "DMDC, as of September 30, 2026",
              "spending": "OLDCC FY2024", "acs": "ACS 2024 5-year"},
  "sources": ["mirta", "dmdc_personnel", "oldcc_spending", "acs_5yr"],
  "rule": "A metro gets an Encampment when …",           // the Encampment rule, quotable as is
  "rules": {"tier": "…", "ranges": "…", "encampment": "…", "installations": "…",   // every selection rule as text
            "names": "…"},                       // the 2025 Army renames applied to MIRTA names, with the source URL
  "flagships": ["Naval Station Norfolk", …],             // the curated flagship list (names as in MIRTA)
  "caveats": "…",                                         // show where installation/personnel numbers appear
  "components": [{"id": "army", "name": "Army", "codes": ["usa"]}, {"id": "navy"}, {"id": "air_force"}, {"id": "marines"},
                 {"id": "army_reserve"}, {"id": "navy_reserve"}, {"id": "air_force_reserve"}, {"id": "marine_reserve"},
                 {"id": "army_guard"}, {"id": "air_guard"}, {"id": "other"}],   // Space Force sites are filed as air_force
  "installations": [{"id": "fort-bragg-usa", "name": "Fort Bragg", "component": "army", "joint": false,
                     "name_mirta": "Fort Cavazos",          // optional: only when `name` differs (see rules.names);
                                                           // ids keep the MIRTA spelling (fort-cavazos-usa = Fort Hood)
                     "status": "act|semi|care",           // closed (clsd) and excess (excs) sites are left out
                     "tier": "major|base|site",            // rules.tier: by boundary area / component, never headcount
                     "curated": false,                     // true: a flagship base made 'major' by the published list
                     "area_km2": 628.4 | null,             // null: MIRTA has no boundary for the site (incl. folded parts)
                     "parts": ["NNSY St Helena", …],       // optional: small parcels folded into this installation
                     "components": ["air_force", "marines"],   // optional: when the folded parts span components
                     "cells": [..] | null,                 // hexes whose centre the boundary covers (boundaries >= 200 km²)
                     "x": …, "y": …, "cell": …, "county": "37051" | null, "cbsa": "22180" | null,
                     "state": "NC",                        // where the point lies (county, else hex owner)
                     "state_filed": "NC"}],                // the state MIRTA files it under (UTTR: NV)
                                                           // sorted major → base → site, then by area
  "ranges": [{"id": "nevada-test-and-training-range-usaf", "name": "Nevada Test and Training Range",
              "component": "air_force", "area_km2": 11702.8, "cells": [..],   // never empty (see rules.ranges)
              "state": "NV",                  // its installation's point state when mapped (Fort Bliss: TX), else hex_state
              "hex_state": "NV",              // the state holding most of its hexes (Fort Bliss: NM)
              "installation": "…" | null, "name_mirta": "…",   // name_mirta optional, as for installations
              "components": ["air_force", "marines"]}],   // optional; the 30 largest boundaries: restricted ground
  "states": {"NC": {                                       // postal abbr; 50 states, DC and PR (no data → null)
    "personnel": {"active": {"army": …, "navy": …, "marines": …, "air_force": …, "space_force": …, "coast_guard": …, "total": …},
                  "guard_reserve": {"army_guard": …, "army_reserve": …, "navy_reserve": …, "marine_reserve": …,
                                    "air_guard": …, "air_force_reserve": …, "coast_guard_reserve": …, "total": …},
                  "civilian": {"army": …, "navy": …, "marines": …, "air_force": …, "defense_wide": …, "total": …},
                  "total": …} | null,                     // DMDC, by duty state
    "spending": {"total": 1.2e10, "contracts": …, "grants": …, "payroll": …,          // OLDCC, US dollars
                 "payroll_parts": {"civilian": …, "active_duty": …, "guard_reserve": …},
                 "pct_gdp": 0.021, "per_resident": 1150, "personnel": …,              // OLDCC's own personnel count
                 "top_counties": [{"name": "Onslow", "county": "37133" | null, "contracts": …}],   // top 10, OLDCC names
                 "top_vendors": [{"name": "Austal", "contracts": …}]} | null}},       // top 5 contractors
  "national": {"personnel": {…same shape…}, "personnel_scope": "50 states, DC and US territories …",
               "spending": {"total": …, "contracts": …, "grants": …, "payroll": …, "pct_gdp": …, "per_resident": …,
                            "scope": "50 states and DC"},
               "veterans": 16900000, "armed_forces_resident": 1100000, "acs_scope": "…"},   // ACS 5-year, 50 states + DC
  "cities": {"22180": {"tier": "garrison|fortress", "armed_forces": 36721, "share": 0.1212, "naval": false,
                       "installations": ["fort-bragg-usa"],   // up to 8 ids, largest first
                       "installation_count": 1}}             // only cities that pass the Encampment rule
}
```

* Tiers: `major` = active-duty (or other DoD) boundary ≥ 100 km², or one of the curated `flagships` (large bases on
  small land: Naval Station Norfolk, Naval Base San Diego, Wright-Patterson …; `curated: true`). Guard and Reserve
  sites are never `major` (`base` from 10 km², else `site`). Other active-duty sites are `base` from 1 km², else `site`.
  Parcels under 1 km² sharing a hex and component with a larger installation are folded into the nearest one
  (`parts`); the two Barry M. Goldwater Range halves (Air Force, Marine Corps) are one installation and one range.
* Encampment (cities): (a) an active non-Guard installation of tier `major` or `base` in one of the metro's member
  counties, or a range covering one of its hexes, **and** (b) ACS armed forces (`B23025_006`, by residence, summed over
  member counties) ≥ 1% of the 16+ population, or ≥ 2,000 **and** ≥ 0.3%: `fortress` at ≥ 3%, else `garrison`.
  `naval` when the qualifying Navy and Marine installations outweigh the Army and Air Force ones, a `major` counting 4
  and a `base` 1 (so a cluster of small Navy parcels does not make Washington naval). New York and Detroit do not
  qualify; the smallest qualifying shares are about 0.3% (Tampa, Kansas City, Providence).
* Installation-level headcounts are not published; never invent them. Veterans and armed forces by county live in
  counties.json (`veterans`, `armed_forces`), not here.
* `top_counties[].county` is null where OLDCC's county name does not match one on the map (Connecticut: OLDCC uses the
  old counties, the map the 2022 planning regions; Alaska and Hawaii are not on the map). Contract dollars are by place
  of performance, not where bases are.
* Not on the map: sites outside the lower 48 and a few island sites with no US land hex within two rings (Key West,
  San Clemente and San Nicolas Islands).

### wonders.json (eager)

**Adapted (Phase 3).** Built by `pipeline/build/wonders.py` from `wikidata_sites` (UNESCO sites and cultural
properties), `euap` (parks), `mur_ustat` (universities), `wikidata_comuni` (the seat's point) and `istat_boundaries`
(the municipality at a point). It also reads `unesco_whc` (the official World Heritage List) as a cross-check only:
its terms require UNESCO's written authorization for any republication, so **nothing from it is written into
web/data** while `PUBLISH_UNESCO_YEAR` (top of wonders.py, default false) is off; the comparison goes to the
`_wonders_check` interim (`{publish_unesco_year, years: {site: {wikidata, official}}, crosscheck: {official_in_regions,
found, only_official, only_wikidata}}`), which `check()` reports. About 25 kB, 40 wonders. Shape of the original; additions marked **(fork)**. Nothing
is hand-picked: every rule and every wonder is `curated: false` (the original's curated landmark rule is dropped).

```jsonc
{
  "version": 1,
  "vintage": {"unesco": "Wikidata, consultato il …", "parks": "EUAP, VI aggiornamento (2010)",
              "universities": "MUR-USTAT, iscritti a.a. 2024/2025, consultato il …", "landmarks": "Wikidata, …"},
              // + "unesco_list" only with PUBLISH_UNESCO_YEAR on
  "sources": ["wikidata_sites", "euap", "mur_ustat", "wikidata_comuni", "istat_boundaries"],  // + "unesco_whc" if on
  "rules": [{"id": "unesco", "kind": "landmark", "kinds": ["natural", "landmark"], "year": null,
             "sources": ["wikidata_sites"],          // (fork) the sources.json ids the rule draws on (+ "unesco_whc" if on)
             "text": "I 9 siti del patrimonio mondiale UNESCO …"},   // Italian, quotable in the UI and the Almanac
            {"id": "park", "kind": "natural", "kinds": ["natural"], "year": 2010, "sources": ["euap"], "text": "…"},
            {"id": "university", "kind": "university", "kinds": ["university"], "year": null, "sources": ["mur_ustat"], "text": "…"},
            {"id": "landmark", "kind": "landmark", "kinds": ["landmark"], "year": null, "sources": ["wikidata_sites"], "text": "…"}],
  "national": {"unesco_sites": 9, "parks_eligible": 16, "universities": 6, "enrolled": 142972 | null,
               "enrolled_year": "2024/2025"},
  "wonders": [{"id": "unesco-394", "name": "Venezia e la sua laguna", "short": "…",
               "kind": "natural|university|landmark",   // must be in its rule's `kinds`
               "rule": "unesco", "rank": 1,             // rank within its rule
               "metrics": {…},                          // see below; unknown values are null
               "x": …, "y": …, "cell": …, "cells": [..] | null,   // cells: parks only, the hexes they cover in the regions
               "county": "027042" | null,               // municipality code (6 digits) at the point
               "cbsa": "0525" | null,                   // the city (SLL) whose member municipalities contain `county`
               "state": "VE",                           // province abbreviation
               "curated": false,
               "source": "wikidata_sites"}]             // (fork) the sources.json id of the wonder's figures
}
```

Ids: `unesco-<UNESCO site number>`, `euap-<EUAP code>`, `univ-<USTAT page slug>`, `wd-<Wikidata item>`. Wonders are
in rule order (unesco, park, university, landmark); `rank` is 1-based within the rule.

* **Position (all rules).** A point is in the two regions when the hex holding it is land of the regions
  (`owner >= 0`); a point on a water hex inside the regions' outlines (`_world.admin >= 0`: the lagoon, a lake) moves
  to the nearest land hex of the regions among its six neighbours (the original snapped offshore sites the same way).
  `x`, `y` are the projected point, rounded to 0.1 km, when it lies in `cell`, else the centre of `cell`. `county`
  is the municipality whose 2026 ISTAT outline holds the point (else the hex's), `state` its province, `cbsa` its city.
* **unesco** (`kind` `natural` when all the site's World Heritage criteria, P2614, are natural ones, vii–x; else
  `landmark`). One wonder per UNESCO site number (P757 with the component suffix and `bis`/`ter`/`rev` stripped). The
  site's own item holds the bare id; where several items hold it, an item that is a "comune of Italy" or "part of"
  another of them is a component (Venezia the city; Verona the city against "centro storico di Verona"), then the
  lowest item number wins. A site counts when one of its components, or the site's own point, is in the regions.
  Position: the component in the regions with the most sitelinks (ties: lower item number), else the site's own
  point. Ranked by UNESCO site number. Name: the site item's Italian label (then German, English), first letter
  capitalised. `metrics`: `{unesco_id, wikidata (the site item), year, year_source?, criteria: ["i", …], components
  (items of the site other than its own), components_inside, placed_at (the item the wonder stands on),
  placed_at_name, label (language of the name)}`. `year`: Wikidata's year (earliest start time of the site item's
  World Heritage designation, P1435 = Q9259 / P580; CC0), given **only where it equals** `date_inscribed` in the
  official list (joined by site number), with `year_source: "wikidata"`; null (and no `year_source`) where the two
  differ or either is missing (the Dolomites today). With `PUBLISH_UNESCO_YEAR` on (only after UNESCO's written
  authorization) it is the official year, `year_source: "unesco_whc"`. A value known to be wrong is never published.
  Components with identical coordinates count separately. The cross-check (in `_wonders_check`, not published): the
  sites of the official list with at least one point (`geolocations/poi`, or the site's own latitude/longitude) in
  the regions by the position rule above, against the site numbers found through Wikidata; it never changes the
  result.
* **park** (`kind` `natural`). EUAP types `PNZ` (national parks) and `PNR` (regional and provincial nature parks).
  A park has land in the regions when at least 10 % of the hexes whose centre lies in its polygon are land of the
  regions; `cells` are those land hexes (protected land; holes of the polygon excluded). The `N_PARKS` (10) largest
  by **decreed** area (`superficie`; the computed polygon area disagrees, e.g. Dolomiti Bellunesi 150 vs 310 km²).
  A park straddling the regional border (Stelvio) keeps its full decreed area and shows only its hexes in the
  regions. Position: its hex nearest the mean centre of `cells`. `metrics`: `{area_km2 (decreed), area_km2_polygon,
  year: 2010, unit_type, euap, hexes (= len(cells)), hexes_outside (covered hexes that are not land of the regions),
  act (the founding acts)}`.
* **university** (`kind` `university`). Every university listed on the USTAT regional pages of Veneto and
  Trentino-Alto Adige, ranked by enrolled students (`iscritti`, the university's own students, branch campuses
  included). Seat: the municipality named after the last "di" of the official name, matched exactly to the Italian
  part of an ISTAT name of the regions (no match or two matches: the university is not placed, and the build prints
  it); position: that municipality's Wikidata point. `metrics`: `{enrolled, women, international, year ("2024/2025"),
  type ("Statale" | "Non statale"), seat, seat_name, url}`.
* **landmark** (`kind` `landmark`). Wikidata items with coordinates and at least `SITELINKS_FLOOR` (20) sitelinks,
  ranked by sitelinks (ties: lower item number), until the file holds `TOTAL` (40) wonders. **Cap per hex**
  (decided by Filippo, 29 November 2026): a cultural property enters only a hex that holds fewer than `PER_HEX` (2)
  wonders so far, counting every rule; UNESCO sites, parks and universities are placed first and never dropped (the
  Venice hex holds three), an item that does not fit is skipped and the list goes on; the floor is never lowered (the
  build says so if it stops the list before the quota). **Admitted types** (an item enters when one of its P31 classes is, or descends by P279 from, one of these):
  building Q41176, church building Q16970, monastery Q44613, abbey Q160742, palace Q16560, villa Q3950, castle Q23413,
  fortification Q57821, city walls Q16748868, tower Q12518, theatre building Q24354, amphitheatre Q54831, museum
  Q33506, monument Q4989906, memorial Q5003624, fountain Q483453, square Q174782, bridge Q12280, canal Q12284,
  archaeological site Q839954, botanical garden Q167346, garden Q1107656, cemetery Q39614. **Excluded**: a class
  descending from human settlement Q486972, administrative territorial entity Q56061, mountain Q8502, natural
  geographic object Q35145263, protected area Q473972, occurrence Q1190554 or work of art Q838948 excludes the item
  unless that same class also descends from an admitted type (a convent, a naval arsenal); a class descending from
  business Q4830453, sports venue Q1076486 or university Q3918 always excludes it. Items the unesco rule took (a
  site's own item, or the component a UNESCO wonder stands on) are left out. `metrics`: `{sitelinks, wikidata, types
  (Italian names of the admitted types matched), label}`. Sitelinks drift: they hold at the retrieval date.
* Quotas: all UNESCO sites, `N_PARKS` parks, every university, then cultural properties up to `TOTAL`.
* `check()`: shape against this section; every rule has a text and `sources` within the file's `sources`; every
  wonder's `source` is one of its rule's sources and an id of sources.json; ids unique, ranks unique per rule, rule
  order, cells land of the regions, county/cbsa/state known, `curated` false, every landmark wonder on a hex that
  held fewer than `PER_HEX` wonders of any rule before it in file order (hexes over the cap through rules 1-3 are a
  NOTE); with the switch off, a UNESCO wonder's year is null or Wikidata's with `year_source` "wikidata" (and, for
  the shipped web/data, equal to both years in `_wonders_check`), and neither `year_wikidata` nor a cross-check block
  is published (a FAIL otherwise). NOTEs list the UNESCO sites found and, from `_wonders_check` (read only next to the
  shipped web/data: data/interim; a synthetic web_dir gets a NOTE that it is not available), the sites whose
  Wikidata year differs from the official list's and the cross-check comparison.

### neighbours.json (eager, fork)

The names of what lies under the fog, built by `pipeline/build/neighbours.py` (Phase 5, asked by Filippo) from the
`_world` interim, `istat_boundaries` (`neighbours`) and `natural_earth`. About 1 kB. Not in the original, which does
not label its foreign land.

```jsonc
{
  "version": 1,
  "vintage": {"regions": "Confini al 1° gennaio 2026", "countries": "Natural Earth v5.1.2 (1:10m)"},
  "sources": ["istat_boundaries", "natural_earth"],
  "rule": "Ogni esagono di terra fuori dalle due regioni …",   // the rule below, in Italian, for the Almanac
  "min_hexes": 10,
  "labels": [   // most hexes first
    {"id": "AUT", "kind": "country", "name": "Austria", "hexes": 1938, "cell": 812, "x": 135.1, "y": 18.0},
    {"id": "03", "kind": "region", "name": "Lombardia", "hexes": 1268, "cell": 7894, "x": 24.68, "y": 186.75}
  ],
  "below_min": [],        // territories with fog hexes but fewer than min_hexes: {id, kind, name, hexes}, no label
  "unnamed_hexes": 21     // fog hexes whose centre falls in no territory of either source (coast, generalised edges)
}
```

* **Rule.** Every land hex outside the two regions (world.json `owner == -2`) takes the territory its centre falls in:
  first the other Italian regions (Istat boundaries, `DEN_REG`; `id` = the 2-digit region code, `kind: "region"`),
  else the countries of Natural Earth 1:10m (`NAME_IT`; `id` = `ADM0_A3`, `kind: "country"`). A territory is labelled
  when it has at least `min_hexes` hexes (`hexes`). The anchor `cell` is one of its hexes: the one nearest to the
  centroid of their centres, among its inner hexes (all six neighbours in the same territory) when it has any; ties
  to the lower index. `x`, `y` = that cell's centre (map km). Names are verbatim from the sources (Istat writes
  "Friuli-Venezia Giulia").
* **Checks** (`neighbours.check`): names non-empty, ids unique, kinds valid, every `hexes` ≥ `min_hexes`, every
  `cell` a fog land hex (`owner == -2`) inside the grid and the map window, `x`/`y` its centre.

### disasters.json (lazy)

Built by `pipeline/build/disasters.py` from the sources `fema_declarations` (`pipeline/sources/openfema.py`) and
`noaa_billions` (`pipeline/sources/noaa_billion.py`). About 160 kB.

```jsonc
{
  "version": 1, "sources": ["fema_declarations", "noaa_billions"],
  "vintage": {"fema": "OpenFEMA declarations as of 2026-11-25", "noaa": "NOAA NCEI billion-dollar disasters 1980–2024 (final release)"},
  "fema": {
    "window": ["2000-01-01", "2026-11-25"], "as_of": "2026-11-25",     // as_of = the day the declarations were fetched
    "rule": "Distinct major-disaster (DR) declarations naming the county …",   // full text, quote it in the UI
    "types": [{"id": "hurricane", "name": "Hurricanes & tropical storms", "incident_types": ["Hurricane", "Tropical Storm", "Tropical Depression", "Typhoon"]},
              {"id": "flood", …}, {"id": "fire", …}, {"id": "severe_storm", …}, {"id": "winter", …},
              {"id": "other", "incident_types": []}],          // other = every FEMA incidentType not listed above
    "counties": {"columns": ["geoid", "total", "hurricane", "flood", "fire", "severe_storm", "winter", "other", "last_date"],
                 "rows": [["01001", 14, 3, 2, 0, 8, 1, 0, "2025-04-02"]]},   // world.json counties order; 0 = none declared; last_date null if none
    "states": {"TX": {"total": 120, "statewide": 3, "by_type": {"hurricane": 30, "...": 0}}},   // every DR disaster in the state (incl. AK, HI, territories)
    "recent_days": 365,
    "recent": [{"disaster": 4870, "type": "hurricane", "incident_type": "Hurricane", "title": "Severe Storms And Flooding",
                "date": "2026-10-02", "state": "FL", "counties": ["12086"], "statewide": false, "areas": 1}]
                // declared within recent_days of as_of, newest first; counties = map GEOIDs only (CT mapped to regions),
                // areas = FEMA's designated-county count (also counts areas off the map, e.g. Alaska or Puerto Rico)
  },
  "noaa": {
    "years": [1980, 2024], "final": true, "unit": "USD, CPI-adjusted", "rule": "…",
    "types": [{"id": "drought", "name": "Drought"}, {"id": "flooding"}, {"id": "freeze"}, {"id": "severe_storm"},
              {"id": "tropical_cyclone"}, {"id": "wildfire"}, {"id": "winter_storm"}],
    "states": {"TX": {"count": {"drought": 20, "...": 0}, "cost_usd": {"drought": 4.4e10, "...": 0}}},   // incl. AK, HI, PR, VI, GU
    "national": {"events": 403, "cost_usd": 2.92e12, "deaths": 16000,
                 "by_year": [{"year": 1980, "events": 3, "cost_usd": …}],      // from the national event list
                 "costliest": [{"name": "Hurricane Katrina (August 2005)", "type": "Tropical Cyclone", "begin": "2005-08-25",
                                "cost_usd": 2.0e11, "deaths": 1833}]}          // top 10 by CPI-adjusted cost
  }
}
```

NOAA events span many states: never add state costs together into a national figure (use `national`). The shared
helper `disasters.county_declarations(fema_interim, geoids)` gives the per-county counts used by the `disasters` lens,
the counties.json column and this file, so the three always agree.

## sources.json

A list of `{id, title, publisher, homepage, license, description, used_for, vintage, files: [{file, url, retrieved, sha256, bytes}]}`.
`files` lists only files the latest `process()` used (`_files`), or every manifest entry if the source didn't say. A file
saved by `download_prefix()` has a `partial` note in the manifest, and its `sha256`/`bytes` describe the saved part.
**(fork)** A file that a person delivered by hand (`fetch.adopt_manual`, through `Source.download_or_manual`, used
only when the download fails) carries an additive `delivery` object, copied from its manifest entry: `{how: "by
hand", by, delivered (ISO date of delivery, also in `retrieved`), adopted (when the pipeline copied it from
data/manual/<id>/), url_verified (false: `url` is the address it is declared to come from), manual_file, note?}`.
A downloaded file has no `delivery`.

## Browser module boundaries (web/js)

* `world.js`: `prepareWorld(world, cities, extras) → w` with `w.grid`, `w.raw`, `w.stateColor[]`, `w.cityByCell: Map<cell, city>`;
  `applyLens(w, lens, band = null)` sets `w.colors`/`w.rgb`; exports `WATER = -1`, `FOREIGN = -2`.
* `camera.js`: `Camera` with `fit()`, `toScreen()`, `toWorld()`, `zoomAt()`, `panBy()`, `centerOn()`, `flyTo(x, y, scale, ms)`,
  `step(dt) → bool stillMoving`, `view()`.
* `render/*`: map drawing and banners. `main.js` owns input, state and wiring. `ui/*` owns DOM panels.
* **(fork)** `strings.js`: every interface text, in Italian, in one object with one section per area (`site`, `common`,
  `topbar`, `report`, `search`, `share`, `help`, `panel`, `tooltip`, `lenses`, `map`, `almanac`, and `advisors`,
  `cityView`, `layers` for the extensions). `t(key, params?) → string`: `"section.key"`, `{name}` placeholders, plurals as
  `{one, other, zero?}` chosen by `params.n`; whole numbers get the thousands point (pass years as strings); keys ending in
  `Html` hold markup and escape their parameters unless wrapped in `raw(html)`; a missing key returns the key and warns
  once. `applyStrings(root)` fills `data-t="key"` (text) and `data-t-<attr>="key"` (attributes) in `index.html`. The
  advisors read their section through `T(key)` (`ext/advisors/core/util.js`, = `t("advisors." + key)`). Texts from the
  data files never go there. `tests/test_interface_language.py` checks that every literal key used exists, that none is
  empty, and that no leftover of the US original or the video game's name is in the public site.
* **(fork)** `ui/credits.js`: `creditsHtml()`, the Virtualux credit and the one contact link (SPEC section 10), shown at
  the bottom of the help panel and of every Almanac page; its style (`.vx-*` in `style.css`) follows the Virtualux brand,
  the rest of the interface keeps the original's look.
* **(fork)** `app/search.js`: cities, provinces and the municipalities of world.json `counties`; on first use it loads
  counties.json for residents, province, city and the top-level `alt_names` map, and reads cities.json `alt_names`.
  Matching ignores accents and accepts umlauts either way (ü = u = ue); results show the official name. Picking a
  municipality opens its city's panel (or its province's) and outlines its hexes.
* **(fork)** `render/map.js` draws neighbours.json `labels` (`name`, `x`, `y`) on the fog after the edge mist, dim and
  small, never over land of the two regions (`w.neighbours`, set by `main.js` when the file arrives; absent = none).
* The `state` object (owned by `main.js`, read by `render/*`): `cities`, `lens` (a lenses.json lens or null = terrain),
  `band` (`[t0, t1]` in normalised lens units 0..1, or null: cells outside are dimmed, see `applyLens`), `hoverCell`,
  `selectedCity` (a city object or null), `selectedState` (a state index, abbr, fips or `{index|abbr|fips}`, or null;
  resolved with `world.js` `stateIndex(w, ref)`), `showResources`.
* **(fork)** Fields the browser reads beyond the original's: nation.json `pop_scale` (`scale.js` `POP.k`, set by
  `main.js`: city art, banner and leaderboard population thresholds multiply a population by it; displayed populations
  stay real), `years`, `jobs_note`, the gold yield's `unit: "eur"`; world.json `pop` (`render/art/city.js`
  `metroSpill`: a hex with 4,000+ residents gets a town or village tile; City View residents per hex); cities.json
  `centre`, `members_outside` (member list in the city panel and City View) and `gdp_suppressed` ("≥" on Gold).
  Shares of jobs divide by the sum of `jobs`, never by `employed`. Numbers use Italian conventions (`format.js`).
* `render/snapshot.js`: `renderToCanvas(target, cam, w, state, nation, opts) → {cam, hits}` draws a full frame off-screen
  (share images, OG cards) without touching the on-screen cache. `target` is a canvas, OffscreenCanvas or 2D context;
  `opts`: `banners = true`, `overlay = true`, `dpr = 1`, `fit = "contain"|"cover"|"same"`, or an explicit `scale`, `x`, `y`.

## Visit statistics and what the browser stores (fork)

**`app/analytics.js`** (SPEC section 10: visits counted without cookies, so no banner). Settings in one place, at the top
of the module: `POSTHOG_KEY` (the project's public client key, `phc_…`; empty = off) and `POSTHOG_HOST`
(`https://eu.i.posthog.com`, PostHog's EU cloud). `main.js` calls `initAnalytics(app)` after the first paint.
* It does nothing at all, and loads nothing, when `POSTHOG_KEY` is empty, on `localhost` / `127.0.0.1`, or when the
  browser sends Global Privacy Control or Do Not Track. Otherwise it loads `https://eu-assets.i.posthog.com/static/array.js`
  (the file the official snippet loads) and starts it with `POSTHOG_CONFIG`: `cookieless_mode: "always"`,
  `persistence: "memory"`, `disable_persistence: true`, `person_profiles: "never"`, and every automatic capture and
  extra (autocapture, page views and page leaves, dead and rage clicks, heatmaps, performance, exceptions, session
  replay, surveys, product tours, conversations, experiments, `/flags`, external scripts) switched off.
* **What it sends** (and nothing else: `before_send` drops any other event): `$pageview` once per view, with
  `$current_url` rebuilt from ids only (`/#city=0525`, `/#state=023`, `/#lens=income`, `/#advisor=explorer`,
  `/#city=0525&view=city`, `/#almanac=Sources`, `/#help=1`; never `at=`, `layers=` or anything typed in the search box)
  and `view` = `home | city | province | lens | advisor | cityView | almanac | help`. A map view counts once it has
  stayed for 1 s (pressing L through the lenses is one view); opening the help or an Almanac page counts each time.
  `contact_click` (the «Contatta Virtualux» button) and `source_click` (the repository link), each with `place` =
  `help | almanac` and the current view's URL. The referrer is cut to its site (`https://www.linkedin.com`). PostHog
  adds its standard browser properties (browser, OS, screen size, language, time zone); the distinct id is the
  constant `$posthog_cookieless`: visitors are counted on PostHog's servers with a daily-salted hash.
* The links it counts carry `data-track="contact"` (`ui/credits.js`) and `data-track="source"` (`help.footHtml`).
  `ui/pedia.js` reports each page shown (`onShow`) and `app/help.js` each opening (`onOpen`); `main.js` turns them into
  the app events `"almanac"` `{page}` and `"help"`.
* While a key is set, the credits block (help panel and Almanac) ends with `site.analyticsNoteHtml` and the link to
  Virtualux's privacy policy; without a key the line is not shown.
* `tests/test_privacy.py` fails if the site's own code sets a cookie, uses sessionStorage or IndexedDB, writes a
  localStorage key not listed below, or if `POSTHOG_CONFIG` loses one of its no-storage options.

**What the site itself stores** (localStorage only, per browser, never sent anywhere; the page works without it):

| Key | Written by | What for |
| --- | --- | --- |
| `nordest.recentLenses` | `ui/lenses.js` | the lenses in the dock's quick slots (the last ones used) |
| `cityview.legendOpen` | `ext/cityView/index.js` | whether the City View's map legend is open (`"1"`) or folded (`"0"`) |
| `advisors.explorer.v2` | `ext/advisors/views/explorer.js` | the Explorer's setup: the level (provinces, cities or municipalities), the columns chosen for each level and the two axes of the scatter chart (not the filters) |

No cookie, no sessionStorage, no IndexedDB, no service worker.

## Browser extension API (window.__app; main.js "extension API", app/api.js)

Extensions live in `web/js/ext/<name>/index.js` and export `install(app)`; `ext/index.js` loads `cityView`, `advisors` and
`layers` (roads, rail, forts, ports, airports, wonders and trade routes). **(fork)** Here the advisors are Economy,
People, Land, Energy and the Explorer (the original's Commerce, Culture, Military, Prosperity and Knowledge are removed),
and the layers draw roads, rail, ports and airports, and wonders: the forts and trade-route layers stay in the code for
the developer gallery (`web/dev`) but get no switch, since this map has no military.json or trade.json. The API:

**Data.**
* `app.data.<name>`: the core files (`world`, `cities`, `states`, `nation`, `lenses`, `resources`, `sources`) are loaded
  before anything runs. Optional files: `undefined` until loaded, `null` when missing (404) or invalid.
* `app.loadData(name) → Promise<data | null>`: loads `data/<name>.json` once (cached promise; later calls return the same
  promise) and sets `app.data[name]`. Emits `"data"` `{name, data}` when it arrives. `infrastructure`, `wonders` and
  **(fork)** `neighbours` are requested automatically right after the first frame; `citizens`, `districts` (and
  `counties`) only when something calls `loadData`. `app.loadCounties()` = `app.loadData("counties")`. **(fork)** The
  original's `military`, `trade` and `disasters` are never requested: a normal page load makes no failed request.

**Static map layers** (art that belongs in the cached map, drawn once per cache render):

```js
const off = app.registerStaticLayer({
  id: "roads",                 // unique; registering the same id again replaces the layer
  z: 55,                       // where it draws among the built-in steps (app.layerZ / render/map.js Z)
  draw(ctx, vp, w, o) {},      // required. ctx starts in world km (saved/restored around the call)
  visible() { return on; },    // optional; false = not drawn, not hit-tested (part of the cache key)
  sig() { return "v1"; },      // optional; any string that changes when the art must re-render (cache key)
  minRpx: 6, maxRpx: Infinity, // optional zoom range in hex radius css px (drawn when minRpx <= Rpx < maxRpx)
  hit(xKm, yKm, Rpx) { return item | null; },   // optional hover / click test, pointer in world km
  tooltip(item) { return "<b>html</b>" | {text: "plain"} | null; },  // optional; a string is HTML: escape data yourself
  click(item, ev) { return true; },             // optional; true consumes the click (see below)
  warm(ctx, vp, w, o) {},      // optional; paint sprites for vp's zoom in idle time (stamps may land anywhere)
  snapshot: true,              // default true: drawn into share images too
});
off();   // or app.unregisterStaticLayer("roads" | layer)
```

* `o` = `{Rpx, s, dpr, lod, lens, selectedCity, showResources, snapshot, app, cells, range: {r0, r1, c0, c1},
  world(), screen(), toScreen(x, y) → [css px]}`. `cells` are the visible cell indices; `o.screen()` switches ctx to
  screen css px of the cache canvas (use `o.toScreen`), `o.world()` back. Use sprites (`render/art/sprites.js`
  getSprite/drawSprite) for anything richer than a few paths.
* Built-in z steps: `WATER 10`, `LAND 20` (land tiles), `GRID 30`, `GLYPHS 40` (terrain), `RIVERS_BORDERS 50`, `CITIES 60`
  (city tiles), `FOG 70` (edge mist), `RESOURCES 80` (screen-space icons), `LABELS 90` (state names). A layer with z
  between two steps draws after the lower one; equal to a step = right after it. Suggested slots: 45 terrain
  improvements, **55 roads and rail**, 58 restricted ground / protected land hatching, **65 sites** (ports, airports,
  forts, wonders, plaques), **85 trade routes** (above resources, under state names).
* The cache key includes every layer's id, `visible()` and `sig()`, so toggling or restyling re-renders the cache and
  nothing else does. Errors in `draw`/`hit`/`sig`/... are logged once per layer and the layer is skipped.
* **Performance**: nothing may animate continuously (an idle map draws no frames); keep each layer under ~3 ms per cache
  render at typical zooms (time it with `drawStatic(..., {layers: app.staticLayers(), timings: T})`: it reports
  `layer:<id>`); precompute geometry once (not per draw); cull to `vp`.
* `app.staticLayers()` lists the registered layers; `app.hitLayer(mx, my)` (screen css px) → `{layer: id, item} | null`.

**Hover and click.** The hover tooltip asks the layers (highest z first, only those drawn at the current zoom) after the
city banners: the first non-null `hit()` wins and its `tooltip(item)` is shown (the cell tooltip otherwise). The
`"hover"` event payload is `{cell, city, resource, x, y, layer, item}` (`layer` = id or null). A click builds
`ev = {cell, city, resource, state, x, y, pointerType, layer, item}`; outside a mode the layer's `click(item, ev)` goes
first (true consumes it), then the `"mapclick"` handlers, then the default (select city/state). While a mode is active
(City View, advisors) the `"mapclick"` handlers go first and the layer's `click` only after them.

**Map toggles.** `app.ui.addMapToggle({id, label, icon, get() → bool, set(on), title?, default?}) → remove()`: a switch
in the "Map" menu next to the Resources toggle in the lens dock (one button + a small menu, so it fits phones). `set` is
yours (flip the state your layer's `visible()` reads); main redraws. The hash key `layers` lists the switches that are on
(`#layers=roads,rail,wonders`, `layers=none`) and is written only while some switch differs from its default; switches
added after load are set from it, and ids whose extension has not loaded yet stay in the URL. `app.ui.mapToggles()` →
`[{id, label, on}]`. `app.ui.setMapToggle(id, on) → bool` switches one from code exactly as the menu would (redraw,
hash), e.g. an advisor's "show roads, rail and forts" button; false if no toggle has that id (yet).

**URL.** Core keys: `lens`, `city` (cities.json id; **(fork)** the SLL code, `0525`), `state`, `at`, plus extension
keys (`advisor`, `layers`, ...).
* `#state=` accepts **(fork)** an Istat province code (`023`, `23`), a car-plate code (`VR`, `vr`) or a province name,
  whole or either half of a bilingual one (`Bolzano/Bozen`, `Bozen`); a link keeps the form it was opened with.
* `at=x,y,z`: `x`, `y` = the map-km point at the centre of the screen (rounded), and `z` = **log2(camera scale ÷
  home-fit scale)**, the zoom relative to the "whole country fits" view: `0` = home framing, `1` = twice as close,
  negative = zoomed out past it. It is relative so a link frames the same area on any screen size; it is *not* the
  absolute scale (css px per km) that `app.flyTo(x, y, scale)` and `camera.scale` use. Convert with
  `scale = fitScale × 2^z`. `at` is written only once the user (or an extension) has moved the camera.
* When the hash is written: during a fly-to the link names the **destination** right away (within one 350 ms debounce
  of the flight starting); after a pan or wheel zoom it catches up 350 ms after the camera settles; `app.setMode`
  writes it on the next task. Lens, selection and mode changes push a history entry (Back undoes them); camera moves
  replace the current one. `app.hash.flush()` writes immediately (Share calls it before copying).

**Optional state and debug handles** (not data contracts; don't rely on them from other extensions without asking):
* `state.cityBadges`: an optional `Map<city id, {label, color: "#rrggbb"}>` that `render/banners.js` reads to draw a
  city-type tab on banners that show their yield row. Filled by `ext/cityView` from districts.json; absent = no tabs.
* `app.cityView.model`: read-only getter on the City View's current model (debugging).
* `app.mapArt = {model, on, layers}`: added by `ext/layers` for debugging. `model` holds `installations`, `ports`,
  `airports`, `wonders`, each item `{data (the json row), cell, x, y}`. The layers' hit items have the shape
  `{kind: "fort"|"range"|"port"|"airport"|"wonder"|"route", data}` (route items: `data.route` with `a`/`b`); keep it
  (the developer gallery and the layer tooltips use it).
* **(fork)** Panel sections (`ui/infoPanel.js` `showPanel`) carry `data-section` (`yields`, `amenities`, `jobs`,
  `members`, `energy`, `cities`): the City View finds the jobs list by `.cp-section[data-section="jobs"]`, never by its
  (translated) heading.

**Who reads which fields.** **(fork)** The advisors read every counties.json column after `cell` and its `aggregates`
(Explorer and People), districts.json `cities` and `counties` and citizens.json `cities` (Explorer columns), states.json
and resources.json (Energy), nation.json (Economy, Land); the City View reads citizens.json, districts.json,
counties.json (its table of member municipalities) and resources.json `cbsa`; the layers read infrastructure.json and wonders.json; the
search reads cities.json `alt_names` and the top-level counties.json `alt_names`; the map reads neighbours.json
`labels`. Nothing reads military.json or trade.json. Update `web/js/ext/advisors`, `web/js/ext/cityView` and
`web/js/app/search.js` when renaming a field in those files.

**Lenses.** Legend ticks print numbers only (plus short units: %, $, min, /km²); a longer `unit` is printed once under
the ticks, so keep `unit` a plain phrase ("adherents per 100 residents"), not part of the number. `lens.note` is shown in the legend; `format: "category"` lenses get a swatch legend (see lenses.json).
