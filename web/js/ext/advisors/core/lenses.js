// Map colourings the advisors add beside the built-in lenses (lenses.json colours growth by municipality only).
// Each is an ordinary lens object ({id, name, ramp, domain, scale, format, values: per cell}) that app.setLens()
// accepts; they are built once per data model and cached, so the lens dock's histogram cache stays valid.
import { fin, quantile } from "./util.js";

// Diverging: shrinking (brick) ← no change (parchment) → growing (teal). Dark ends so the extremes read on the map.
const GROWTH_RAMP = ["#7a1f2b", "#c2463d", "#e8a07a", "#efe6d2", "#8fcbb8", "#2e9c8a", "#0f5e57"];

const cache = new WeakMap();

function memo(data, key, make) {
  let m = cache.get(data);
  if (!m) cache.set(data, (m = new Map()));
  if (!m.has(key)) m.set(key, make());
  return m.get(key);
}

const symDomain = (vals, q = 0.03) => {
  const s = vals.filter(fin).map(Math.abs).sort((a, b) => a - b);
  const d = s.length ? quantile(s, 1 - q) : 0.05;
  const r = Math.max(0.005, Math.round(d * 200) / 200); // to half a percent
  return [-r, r];
};

/** Population growth per hex: by city (SLL; other hexes grey) or by province. */
export function growthLens(data, by = "metros") {
  return memo(data, `growth-${by}`, () => {
    const { app, cellMetro } = data;
    const n = app.w.grid.size, owner = app.w.raw.owner;
    const values = new Array(n).fill(null);
    const yrs = (data.nat.growth_years || []).join("–");
    let vals;
    if (by === "states") {
      const rows = data.levels.states.rows;
      for (let i = 0; i < n; i++) if (owner[i] >= 0) values[i] = rows[owner[i]]?.v.growth ?? null;
      vals = rows.map((r) => r.v.growth);
    } else {
      for (const [cell, city] of cellMetro) if (owner[cell] >= 0 && fin(city.growth)) values[cell] = city.growth;
      vals = data.levels.metros.rows.map((r) => r.v.growth);
    }
    return {
      id: `adv-growth-${by}`, group: "people", name: by === "states" ? "Growth by province" : "Growth by city",
      icon: "l-people", emoji: "📈", unit: "population change", format: "pct", scale: "linear",
      domain: symDomain(vals), ramp: GROWTH_RAMP, higher_is: "neutral", source: "istat_population",
      sources: ["istat_population", "situas"], year: yrs,
      description: by === "states"
        ? `Population change ${yrs} by province (Istat residents on 1 January, municipalities on 2026 borders).`
        : `Population change ${yrs} by city, the local labour system (Istat residents on 1 January, municipalities on 2026 borders). Grey hexes are municipalities whose labour system is centred outside the two regions.`,
      values,
    };
  });
}
