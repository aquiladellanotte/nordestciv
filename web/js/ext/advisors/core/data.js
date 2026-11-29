// The advisors' data model: three "levels" of rows with typed fields, plus the links between rows and the hex map
// (row → highlight, cell → row). Built once from app.data (counties.json optional). The level ids keep the
// original's names (docs/DATA_CONTRACTS.md): states = the 9 provinces, metros = the 52 cities (local labour systems,
// SLL 2021), counties = the 842 municipalities.
//
//   level = {id, label, noun, rows: [row], fields: [field], field(key), value(row, key),
//            highlight(rows, opts) → app.state.highlight, rowAtCell(cell) → row | null, focus(row), byKey: Map}
//   row   = {key, name, sub, level, ref, v: {fieldKey: value}}
//   field = {key, label, format, unit, higher_is, source, description, lens?, group, derived?}
import { fin, ratio } from "./util.js";
import { int } from "./fmt.js";
import { frameBox } from "./frame.js";

// Map lenses of counties.json columns, for columns whose field does not name one (`lens`).
const COUNTY_LENS = { density: "density", income: "income", forest: "forest", developed: "developed" };
// (fork) Below this many residents a city is left out of per-resident rankings (value added per resident, growth):
// the smallest Alpine labour systems swing on one large plant or resort (Agordo, 17 thousand residents, has the
// highest value added per resident). 42 of the 52 cities have at least 20,000 residents.
export const CITY_MIN = 20000;
const LAND_KEYS = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"];
// world.json `pct` keys (ESA WorldCover classes): forest 10, crop 40, pasture 30 (grassland: meadows and pastures,
// alpine grassland included), grass 100 (moss and lichen), shrub 20, wetland 90/95, developed 50.
export const LAND_LABEL = {
  forest: "Forest", crop: "Cropland", pasture: "Meadows & pasture", grass: "Moss & lichen", shrub: "Shrubland", wetland: "Wetland", developed: "Built-up",
};
export const LAND_COLOR = {
  forest: "#3f7a3a", crop: "#d2c457", pasture: "#93b852", grass: "#b9b06a", shrub: "#c9a874", wetland: "#4f9a86", developed: "#9a8f9e",
};
export { LAND_KEYS };

export function buildData(app) {
  const { cities = [], states = [], nation = {}, counties, resources, sources = [] } = app.data;
  const w = app.w;
  const grid = w.grid;
  const owner = w.raw.owner;
  const countyOf = w.raw.county || [];
  const n = grid.size;

  // --- cell indexes ---------------------------------------------------------------------------------------------
  const stateCells = new Map();
  const countyCells = new Map();
  for (let i = 0; i < n; i++) {
    const o = owner[i];
    if (!(o >= 0)) continue;
    if (!stateCells.has(o)) stateCells.set(o, []);
    stateCells.get(o).push(i);
    const c = countyOf[i];
    if (c >= 0) {
      if (!countyCells.has(c)) countyCells.set(c, []);
      countyCells.get(c).push(i);
    }
  }
  // cell → metro: footprints, smaller metros first so a bigger metro's majority wins; then every city's own cell.
  const cellMetro = new Map();
  for (let k = cities.length - 1; k >= 0; k--) for (const cell of cities[k].footprint || []) cellMetro.set(cell, cities[k]);
  for (const c of cities) if (c.cell != null) cellMetro.set(c.cell, c);

  const srcTitle = new Map(sources.map((s) => [s.id, s]));
  const nat = nation.nation || {};
  const vintage = nation.vintage || "";
  const countyVintage = counties?.vintage || "";

  // --- fields ---------------------------------------------------------------------------------------------------
  const F = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "Economy", derived: !!o.derived });
  // (fork) this map's sources (nation.json vintages; sources.json ids), in place of the original's ACS / BEA tables
  const SRC = { pop: "istat_population", gdp: "istat_sbs", jobs: "istat_asia", food: "istat_census_jobs" };
  const econFields = () => [
    F("population", "Population", "int", { unit: "residents", source: SRC.pop, group: "People", description: `Residents (${vintage}).`, lens: "density" }),
    F("growth", "Growth", "signed", { unit: "population change", higher_is: "neutral", source: SRC.pop, group: "People", description: `Population change ${(nat.growth_years || []).join("–")} (${vintage}, municipalities on 2026 borders both years).` }),
    F("gdp", "Value added", "money", { unit: "€ per year", source: SRC.gdp, description: `${nation.gdp_vintage || ""}: value added of the firms of industry and services, counted where the work is done. Not GDP: agriculture, finance, public administration and households are missing.` }),
    F("gdp_pc", "Value added per resident", "usd", { unit: "€ per resident", higher_is: "good", source: SRC.gdp, description: `Value added ÷ residents (${nation.years?.gold ?? ""} value added ÷ ${nation.years?.population ?? ""} residents).` }),
    F("employed", "Employed", "int", { unit: "employed residents", source: SRC.food, description: `Employed residents aged 15 and over, counted where they live (census ${nation.years?.employed ?? ""}).` }),
    ...(nation.yields || []).filter((y) => y.unit !== "usd" && y.unit !== "eur").map((y) => F(`y_${y.key}`, `${y.label} workers`, "int", { unit: "workers", source: y.key === "food" ? SRC.food : SRC.jobs, group: "Yields", description: y.description })),
  ];
  // (fork) counties.json `aggregates`: the municipal lens metrics of every city and province as Σ numerator ÷
  // Σ denominator over the members (exact), used in place of the population-weighted roll-up for those keys.
  const agg = counties?.aggregates || null;
  const aggKeys = (agg?.columns || []).filter((k) => k !== "population" && k !== "growth" && k !== "tourism_lower_bound");
  const aggFields = () => aggKeys.map((k) => {
    const f = counties.fields.find((x) => x.key === k);
    if (!f) return null;
    return F(k, f.label, f.format, {
      unit: f.unit, higher_is: f.higher_is, source: f.source, group: groupOf(k), lens: f.lens || COUNTY_LENS[k],
      description: `${f.description || ""} Summed over member municipalities (numerators and denominators), not a mean of ratios${k === "tourism" ? "; a lower bound where a member has no published row" : ""}.`,
    });
  }).filter(Boolean);
  const aggValues = (table, key) => {
    const row = table?.[key];
    if (!row) return {};
    return Object.fromEntries(agg.columns.map((k, j) => [k, row[j]]).filter(([k]) => aggKeys.includes(k)));
  };
  const cRows = [];
  if (counties) counties.rows.forEach((r, i) => cRows.push({ r, i }));

  const econValues = (o) => ({
    population: o.population ?? null,
    growth: o.growth ?? null,
    gdp: o.gdp ?? o.yields?.gold ?? null,
    gdp_pc: ratio(o.gdp ?? o.yields?.gold, o.population),
    employed: o.employed ?? null,
    ...Object.fromEntries((nation.yields || []).filter((y) => y.unit !== "usd" && y.unit !== "eur").map((y) => [`y_${y.key}`, o.yields?.[y.key] ?? null])),
  });

  // --- resources by place ---------------------------------------------------------------------------------------
  const items = resources?.items || [];
  const typeById = new Map((resources?.types || []).map((t) => [t.id, t]));
  const mwByMetro = new Map();
  items.forEach((it) => {
    if (typeById.get(it.type)?.unit !== "MW" || !fin(it.value) || !it.cbsa) return;
    mwByMetro.set(it.cbsa, (mwByMetro.get(it.cbsa) || 0) + it.value);
  });

  // --- states ---------------------------------------------------------------------------------------------------
  const stateRows = (Array.isArray(states) ? states : []).map((s, idx) => ({
    key: s.abbr, name: s.name, sub: s.abbr, level: "states", ref: idx,
    v: {
      name: s.name, abbr: s.abbr, ...econValues(s), ...aggValues(agg?.states, s.abbr),
      ...Object.fromEntries(LAND_KEYS.map((k) => [`land_${k}`, s.land?.[k] ?? null])),
      energy_mw: s.energy ? s.energy.total : null,
    },
  }));
  const landSrc = counties?.fields?.find((x) => x.key === "forest")?.source || "worldcover";
  const landFields = LAND_KEYS.map((k) => F(`land_${k}`, LAND_LABEL[k], "pct", { unit: "share of land", source: landSrc, group: "Land", description: `Share of the land in ${LAND_LABEL[k].toLowerCase()} (${srcTitle.get(landSrc)?.title || landSrc}, mean over the area's hexes).`, lens: k === "forest" ? "forest" : k === "developed" ? "developed" : null }));
  const energyField = F("energy_mw", "Mapped power", "mw", { unit: "MW of mapped sites", source: resources?.sources?.[0] || "osm_infrastructure", group: "Energy", description: resources?.summary?.note || "Capacity of the power plants on the map only: not the installed capacity." });
  const states_ = makeLevel({
    id: "states", label: "Provinces", noun: "province",
    rows: stateRows,
    fields: [F("name", "Province", "text", { group: "Name" }), ...econFields(), ...aggFields(), ...landFields, energyField],
    highlight: (rows) => ({ states: new Set(rows.map((r) => r.ref)) }),
    rowAtCell: (cell, byKey) => (owner[cell] >= 0 ? stateRows[owner[cell]] || null : null),
    focus: (row) => app.selectState(row.ref, { fly: true }),
    cellsOf: (row) => stateCells.get(row.ref) || [],
  });

  // --- metros ---------------------------------------------------------------------------------------------------
  const metroRows = cities.map((c) => ({
    key: c.id, name: c.name, sub: (c.states || []).join("–"), level: "metros", ref: c,
    v: {
      name: c.name, states: (c.states || []).join("–"),
      ...econValues(c), ...aggValues(agg?.cities, c.id), energy_mw: mwByMetro.get(c.id) ?? 0,
    },
  }));
  const metroByCity = new Map(metroRows.map((r) => [r.ref, r]));
  const metros = makeLevel({
    id: "metros", label: "Cities", noun: "city",
    rows: metroRows,
    fields: [F("name", "City", "text", { group: "Name", description: "The local labour system (Istat, SLL 2021), named after its central municipality." }), F("states", "Provinces", "text", { group: "Name", description: "The provinces of its municipalities inside the two regions." }), ...econFields(), ...aggFields(), energyField],
    highlight: (rows, o = {}) => {
      const cells = new Set();
      for (const r of rows) for (const c of r.ref.footprint || [r.ref.cell]) cells.add(c);
      return { cells, cities: rows.length <= (o.ringMax ?? 30) ? new Set(rows.map((r) => r.key)) : undefined };
    },
    rowAtCell: (cell) => { const c = cellMetro.get(cell); return c ? metroByCity.get(c) : null; },
    focus: (row) => app.selectCity(row.ref, { fly: true }),
    cellsOf: (row) => row.ref.footprint || [row.ref.cell],
  });

  // --- counties ---------------------------------------------------------------------------------------------------
  let counties_ = null;
  if (counties) {
    const cols = counties.columns;
    const cityName = new Map(cities.map((c) => [c.id, c.name]));
    const countyRows = cRows.map(({ r, i }) => {
      const v = {};
      cols.forEach((k, j) => (v[k] = r[j]));
      v.metro = v.cbsa ? cityName.get(v.cbsa) || null : null;
      return { key: v.geoid, name: v.name, full: v.name, sub: v.state, level: "counties", ref: i, v };
    });
    // counties.json rows follow world.json counties; map by geoid anyway in case they ever diverge.
    const worldIdx = new Map((w.raw.counties || []).map((c, k) => [c.geoid, k]));
    for (const row of countyRows) row.ref = worldIdx.get(row.key) ?? row.ref;
    const rowByWorld = new Map(countyRows.map((r) => [r.ref, r]));
    // Municipalities smaller than a hex own no cell: counties.json `cell` (a land hex near the municipality's point) stands in.
    const cellsOfRow = (r) => countyCells.get(r.ref) || (Number.isInteger(r.v.cell) ? [r.v.cell] : []);
    const fields = counties.fields.filter((f) => f.key !== "cbsa" && f.key !== "geoid" && f.key !== "cell").map((f) => ({
      // (fork) a signed share (growth) reads +1,2% / −0,8%
      ...F(f.key, f.key === "name" ? "Municipality" : f.label, f.signed && f.format === "pct" ? "signed" : f.format, { unit: f.unit, higher_is: f.higher_is, source: f.source, description: f.description, lens: f.lens || COUNTY_LENS[f.key], group: groupOf(f.key) }),
    }));
    const outside = countyRows.filter((r) => r.v.cbsa == null).length;
    fields.splice(2, 0, F("metro", "City", "text", { group: "Name", description: `The city (local labour system, Istat SLL 2021) the municipality belongs to; blank for the ${outside} municipalities whose labour system is centred outside the two regions.` }));
    counties_ = makeLevel({
      id: "counties", label: "Municipalities", noun: "municipality",
      rows: countyRows, fields,
      highlight: (rows) => {
        const cells = new Set();
        for (const r of rows) for (const c of cellsOfRow(r)) cells.add(c);
        return { cells };
      },
      rowAtCell: (cell) => (countyOf[cell] >= 0 ? rowByWorld.get(countyOf[cell]) || null : null),
      focus: (row) => {
        let cells = cellsOfRow(row);
        // A municipality smaller than a hex owns no cell: frame its city instead, or open its province.
        if (!cells.length && row.v.cbsa) cells = cities.find((c) => c.id === row.v.cbsa)?.footprint || [];
        if (!cells.length) return app.selectState(row.v.state, { fly: true });
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        for (const c of cells) {
          const x = grid.cx(c), y = grid.cy(c);
          x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
        }
        const R = grid.R * 6;
        frameBox(app, { x0: x0 - R, y0: y0 - R, x1: x1 + R, y1: y1 + R }, { pad: 24, maxScale: 2.4 });
      },
      cellsOf: (row) => cellsOfRow(row),
    });
  }

  const countiesOffMap = counties_ ? counties_.rows.filter((r) => !counties_.cellsOf(r).length).length : 0; // no hex, not even a stand-in
  return {
    app, nation, nat, vintage, countyVintage, countiesOffMap,
    levels: { states: states_, metros, counties: counties_ },
    stateCells, countyCells, cellMetro, metroByCity,
    items, typeById,
    source: (id) => srcTitle.get(id) || null,
  };
}

function groupOf(k) {
  if (["population", "density", "growth", "old_age"].includes(k)) return "People";
  if (["income", "taxpayers", "productivity"].includes(k)) return "Prosperity";
  if (["manufacturing", "employees", "gdp", "nights", "tourism"].includes(k) || /^y_/.test(k)) return "Economy";
  if (["landslide", "landslide_pop", "flood", "flood_pop"].includes(k)) return "Hazards";
  if (["altitude", "forest", "crop", "pasture", "developed", "land_km2"].includes(k)) return "Land";
  if (["name", "state", "metro"].includes(k)) return "Name";
  return "Other";
}

// (fork) A column with no value in any row (no source for it on this map), or a text column with the same value in
// every row (e.g. "Metro" for every city), is not offered: no empty charts, no blank columns.
const hasData = (rows, f) => {
  if (f.key === "name") return true;
  if (f.format !== "text") return rows.some((r) => r.v[f.key] != null);
  const vals = new Set(rows.map((r) => r.v[f.key]).filter((v) => v != null && v !== ""));
  return vals.size > 1;
};

function makeLevel(def) {
  def.fields = def.fields.filter((f) => hasData(def.rows, f));
  const fieldByKey = new Map(def.fields.map((f) => [f.key, f]));
  const byKey = new Map(def.rows.map((r) => [r.key, r]));
  return {
    ...def,
    byKey,
    field: (k) => fieldByKey.get(k) || null,
    value: (row, k) => row.v[k] ?? null,
    numericFields: () => def.fields.filter((f) => f.format !== "text"),
    /** Add fields after the fact (optional files that load on demand); a key already present is skipped. */
    addFields(list) {
      for (const f of list) {
        if (fieldByKey.has(f.key) || !hasData(def.rows, f)) continue;
        def.fields.push(f);
        fieldByKey.set(f.key, f);
      }
    },
  };
}

// --- fields from files that load on demand ------------------------------------------------------------------------
// extendData(data, names) loads the named files (districts, citizens) through app.loadData and adds their columns
// to the levels once per data model (values first: a column without values is not offered). Missing files (null) add nothing. Returns the loaded files by name.
const F4 = (key, label, format, o = {}) => ({ key, label, format, unit: o.unit || null, higher_is: o.higher_is || "neutral", source: o.source || "", description: o.description || "", lens: o.lens || null, group: o.group || "Other", derived: !!o.derived });

export async function extendData(data, names) {
  const app = data.app;
  const files = Object.fromEntries(await Promise.all(names.map(async (n) => [n, await app.loadData(n).catch(() => null)])));
  data.extended ??= new Set();
  for (const n of names) {
    if (data.extended.has(n) || !files[n]) continue;
    data.extended.add(n);
    try {
      if (n === "districts") extendDistricts(data, files[n]);
      if (n === "citizens") extendCitizens(data, files[n]);
    } catch (err) {
      console.error(`advisors: could not add the ${n} columns`, err);
    }
  }
  return files;
}

// (fork) districts.json of this map: ISTAT ASIA 2024 persons employed by ATECO group, location quotients against
// Italy (docs/DISTRETTI.md). The original's QCEW pay has no source here (avg_pay is null) and is not offered.
function extendDistricts(data, d) {
  const { metros, counties } = data.levels;
  const cat = new Map((d.catalog || []).map((c) => [c.id, c]));
  const vint = d.vintage || "";
  const src = (d.sources || [])[0] || "istat_asia";
  const rule = d.rule || {};
  const lb = (x) => (x?.lower_bound ? " (at least)" : "");
  for (const r of metros.rows) {
    const c = d.cities?.[r.key];
    const top = c?.top?.[0];
    Object.assign(r.v, {
      city_type: c?.badge?.label ?? null,
      districts: c ? (c.districts || []).map((x) => cat.get(x.id)?.name || x.id).join(", ") || null : null,
      n_districts: c ? (c.districts || []).length : null,
      asia_emp: c?.emp ?? null,
      top_industry: top ? `${d.industries?.[top.naics]?.title || top.naics}${lb(top)}` : null,
      top_lq: top?.lq ?? null,
    });
  }
  metros.addFields([
    F4("city_type", "City type", "text", { source: src, group: "Districts", description: `The city's type as its banner shows it, named after its strongest district (${vint}). Blank: no district passes the rule.` }),
    F4("districts", "Districts", "text", { source: src, group: "Districts", description: `Industry districts the city qualifies for, strongest first. ${rule.text || ""}` }),
    F4("n_districts", "Number of districts", "int", { source: src, group: "Districts", description: `How many districts pass the rule (up to ${rule.max_per_city ?? 5}).` }),
    F4("asia_emp", "Persons employed (ASIA)", "int", { unit: "persons employed, where they work", source: src, group: "Districts", description: `Persons employed in the local units of firms, summed over the member municipalities inside the two regions (${vint}). Counted where they work, unlike the employed residents of the census.` }),
    F4("top_industry", "Most specialised activity", "text", { source: src, group: "Districts", description: `The ATECO group (three digits) with the highest location quotient among those with at least ${int(rule.min_jobs ?? 1000)} persons employed in the city (${vint}).` }),
    F4("top_lq", "Its location quotient", "lq", { unit: "× the Italian share", source: src, group: "Districts", description: "Location quotient of the most specialised activity: its share of the city's persons employed ÷ its share of Italy's." }),
  ]);
  if (counties && d.counties) {
    for (const r of counties.rows) {
      const c = d.counties[r.key];
      r.v.districts = c ? (c.districts || []).map((x) => cat.get(x[0])?.name || x[0]).join(", ") || null : null;
    }
    counties.addFields([
      F4("districts", "Districts", "text", { source: src, group: "Districts", description: `Industry districts the municipality qualifies for, strongest first (${vint}). ${rule.county_note || ""}` }),
    ]);
  }
}

// (fork) citizens.json of this map fills only the age row (residents by age, Istat): one share column per band.
// The other rows have no municipal source in version 1 (null) and are not offered.
const CZ = [["age", "child", "Under 18"], ["age", "young", "Aged 18–34"], ["age", "midlife", "Aged 35–64"], ["age", "elder", "Aged 65 and over"]];
function extendCitizens(data, cz) {
  const { metros } = data.levels;
  const vint = cz.vintage || "";
  const src = (cz.sources || [])[0] || "istat_population";
  const label = new Map(Object.entries(cz.groups || {}).flatMap(([row, list]) => list.map((g) => [`${row}.${g.key}`, g.label])));
  for (const r of metros.rows) {
    const c = cz.cities?.[r.key];
    for (const [row, key] of CZ) r.v[`cz_${key}`] = c?.[row]?.shares?.[key] ?? null;
  }
  metros.addFields(CZ.map(([row, key, lbl]) => F4(`cz_${key}`, lbl, "pct", {
    unit: "share of residents", source: src, group: "Age",
    description: `${label.get(`${row}.${key}`) || lbl}: share of the residents (${vint}), summed over the member municipalities inside the two regions.`,
  })));
}

/** The highlight for a set of rows of one level, with defaults (gold outline, other land dimmed when asked). */
export function rowsHighlight(level, rows, opts = {}) {
  if (!level || !rows || !rows.length) return null;
  const one = rows.length === 1 ? rows[0] : null;
  const label = opts.label ?? (one ? (one.level === "states" ? one.name : `${one.full || one.name}${one.sub ? `, ${one.sub}` : ""}`) : "");
  return { ...level.highlight(rows, opts), dimOthers: !!opts.dim, color: opts.color, label };
}
