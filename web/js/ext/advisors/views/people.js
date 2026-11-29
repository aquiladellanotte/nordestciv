// People advisor: population, growth, density and age.
// (fork) This map has no median age or birthplace by municipality: the original's "Age and immigration" chart
// plots the old-age index (Istat, residents 65+ per 100 under 15) against growth instead.
import { esc, fin, colorScale, robustDomain, RAMPS, T } from "../core/util.js";
import { pct, int, signedPct, count3, compact, fmtShort, fmtValue } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, mapPicker, frameBtn, clearBtn, sourcesHtml, topBy, hideSection } from "../core/view.js";
import { rowsHighlight, CITY_MIN } from "../core/data.js";
import { growthLens } from "../core/lenses.js";

// Density histogram range in residents per km², set for this map's municipalities (about 6 to 2,200).
const DENSITY_DOMAIN = [3, 3000];

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { states, metros, counties } = data.levels;
  const yrs = n.growth_years || [];

  el.insertAdjacentHTML("beforeend", tiles([
    { label: T("people.tileResidents"), value: count3(n.population), sub: data.vintage },
    { label: T("people.tileGrowth", { years: yrs.join("–") }), value: signedPct(n.growth, 2), sub: T("people.tileGrowthSub") },
    { label: T("people.tileCities"), value: int(metros.rows.length), sub: counties ? T("people.tileCitiesSub", { m: counties.rows.length, p: states.rows.length }) : T("people.tileCitiesSubShort", { p: states.rows.length }) },
  ]));

  // --- the map: growth by default, so the map tells the same story as the first chart ---------------------------
  let gLevel = "metros";
  const mapRow = document.createElement("div");
  mapRow.className = "adv-sec adv-mapsec";
  el.appendChild(mapRow);
  const lensOpt = (value, label, id) => ({ value, label, lens: () => id });
  const picker = mapPicker(ctx, mapRow, {
    value: "growth",
    options: [
      { value: "growth", label: T("people.mapGrowth"), lens: () => growthLens(data, gLevel) },
      lensOpt("density", T("people.mapDensity"), "density"), lensOpt("old_age", T("people.mapAge"), "old_age"),
      { value: "terrain", label: T("people.mapTerrain"), lens: () => null },
    ],
  });

  // --- growth ---------------------------------------------------------------------------------------------------
  const bigCities = metros.rows.filter((r) => (r.v.population || 0) >= CITY_MIN).length;
  const gBody = section(el, { title: T("people.growthTitle"), note: esc(T("people.growthNote", { years: yrs.join("–"), n: bigCities, min: compact(CITY_MIN) })) });
  const gHost = document.createElement("div");
  segmented(gBody, { label: T("people.areas"), value: gLevel, options: [{ value: "metros", label: T("people.areaCities") }, { value: "states", label: T("people.areaProvinces") }], onChange: (v) => { gLevel = v; drawGrowth(); if (picker.value === "growth") picker.refresh(); } });
  gBody.appendChild(gHost);
  function drawGrowth() {
    gHost.innerHTML = "";
    const lv = gLevel === "metros" ? metros : states;
    const mk = (list) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: gLevel === "metros" ? x.r.sub : "", value: x.v, text: signedPct(x.v), tone: x.v >= 0 ? "good" : "bad", row: x.r }));
    const opts = (list) => ({
      diverging: true, max: Math.max(...list.map((x) => Math.abs(x.v))),
      onHover: (r) => link.hover(r ? rowsHighlight(lv, [r.row]) : null),
      onClick: (r) => lv.focus(r.row),
    });
    if (gLevel === "states") {
      // nine provinces: one list, fastest first
      const all = topBy(lv.rows, (r) => r.v.growth, { n: lv.rows.length });
      gHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${esc(T("people.allProvinces", { n: all.length }))}</h4>`);
      barList(gHost, { ...opts(all), rows: mk(all), ariaLabel: T("people.provincesAria") });
      return;
    }
    const fast = topBy(lv.rows, (r) => r.v.growth, { n: 8, min: CITY_MIN });
    const slow = topBy(lv.rows, (r) => r.v.growth, { n: 8, min: CITY_MIN, asc: true });
    const o = opts([...fast, ...slow]);
    gHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${esc(T("people.fastest"))}</h4>`);
    barList(gHost, { ...o, rows: mk(fast), ariaLabel: T("people.fastest") });
    gHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">${esc(slow.every((x) => x.v < 0) ? T("people.shrinking") : T("people.slowest"))}</h4>`);
    barList(gHost, { ...o, rows: mk(slow), ariaLabel: T("people.slowest") });
  }
  drawGrowth();

  if (!counties) {
    el.insertAdjacentHTML("beforeend", `<p class="adv-empty pad">${esc(T("people.noCounties"))}</p>`);
    el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["istat_population", "situas"], []));
    return {};
  }

  // --- density --------------------------------------------------------------------------------------------------
  const dBody = section(el, { title: T("people.densTitle"), note: T("people.densNoteHtml") });
  const dCtl = document.createElement("div");
  dCtl.className = "adv-row";
  dBody.appendChild(dCtl);
  let weighted = false, pinnedBin = null;
  segmented(dCtl, { label: T("people.count"), value: "counties", options: [{ value: "counties", label: T("people.countMun") }, { value: "people", label: T("people.countRes") }], onChange: (v) => { weighted = v === "people"; drawHist(); } });
  const dLens = document.createElement("button");
  dLens.type = "button";
  dLens.className = "adv-mini";
  dLens.textContent = T("people.colourDensity");
  dLens.addEventListener("click", () => picker.set("density"));
  dCtl.appendChild(dLens);
  const histHost = document.createElement("div");
  dBody.appendChild(histHost);
  const binInfo = document.createElement("div");
  binInfo.className = "adv-brushinfo";
  dBody.appendChild(binInfo);
  let hist = null;
  const allDensity = counties.rows.reduce((a, r) => a + (r.v.population || 0), 0) / counties.rows.reduce((a, r) => a + (r.v.land_km2 || 0), 0);
  const cByKey = counties.byKey;
  const densRamp = RAMPS.heat;
  function drawHist() {
    histHost.innerHTML = "";
    const vals = counties.rows.map((r) => ({ key: r.key, v: r.v.density, w: r.v.population }));
    hist = histogram(histHost, {
      values: vals, log: true, bins: 24, domain: DENSITY_DOMAIN, weighted, height: 130,
      fmt: (v) => fmtShort("float", v), unitLabel: T("people.unitMun"), weightFmt: (w) => T("people.weightRes", { n: count3(w) }),
      label: T("people.histLabel"),
      colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: densRamp })(t),
      markers: [{ v: allDensity, label: T("kit.nation") }],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => cByKey.get(k)), { dim: true }) : null),
      onClick: (bin) => {
        pinnedBin = pinnedBin === bin.i ? null : bin.i;
        const rows = pinnedBin != null ? bin.keys.map((k) => cByKey.get(k)) : [];
        link.base(rows.length ? rowsHighlight(counties, rows, { dim: true }) : null, { frame: rows.length > 1 });
        binInfo.innerHTML = rows.length ? `${T("people.binHtml", { n: rows.length, a: fmtShort("float", bin.x0), b: fmtShort("float", bin.x1), pop: count3(rows.reduce((a, r) => a + (r.v.population || 0), 0)) })} ${frameBtn()}${clearBtn()}` : "";
      },
    });
  }
  binInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { pinnedBin = null; link.base(null); binInfo.innerHTML = ""; } });
  drawHist();

  // --- age and growth -------------------------------------------------------------------------------------------
  const aBody = section(el, { title: T("people.ageTitle"), note: esc(T("people.ageNote")) });
  if (!counties.rows.some((r) => fin(r.v.old_age) && fin(r.v.growth))) hideSection(aBody);
  const aCtl = document.createElement("div");
  aCtl.className = "adv-row";
  aBody.appendChild(aCtl);
  aCtl.innerHTML = `<span class="adv-note">${esc(T("people.colourBy"))}</span><button type="button" class="adv-mini" data-map="old_age">${esc(T("people.byOld"))}</button><button type="button" class="adv-mini" data-map="growth">${esc(T("people.byGrowth"))}</button>`;
  aCtl.addEventListener("click", (e) => { const v = e.target.closest("[data-map]")?.dataset.map; if (v) picker.set(v); });
  const dDom = robustDomain(counties.rows.map((r) => r.v.density), 0.02, true) || [10, 1000];
  const dColor = colorScale({ type: "seq", domain: dDom, log: true, ramp: RAMPS.heat });
  const big = topBy(counties.rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key);
  // the two regions' own index (counties.json aggregates: summed age bands), not the median municipality's
  const agg = app.data.counties?.aggregates;
  const allOld = agg ? agg.nation?.[agg.columns.indexOf("old_age")] : null;
  const scatter = createScatter(aBody, {
    height: 310,
    points: counties.rows.map((r) => ({ key: r.key, x: r.v.old_age, y: r.v.growth, s: r.v.population, c: r.v.density, label: r.name, sub: r.sub, row: r })),
    x: { label: T("people.axisOld"), fmt: (v) => int(v) },
    y: { label: T("people.axisGrowth"), fmt: (v) => fmtShort("signed", v) },
    size: { label: T("people.size"), fmt: count3, max: 14, min: 1.4 },
    color: (c) => dColor(c), colorLabel: T("people.colourDensityLabel"), colorFmt: (v) => T("kit.perKm2", { v: fmtValue("float", v) }),
    labels: big,
    refX: fin(allOld) ? [{ v: allOld, label: T("kit.nation") }] : [],
    refY: fin(n.growth) ? [{ v: n.growth, label: "" }] : [],
    onHover: (p) => link.hover(p ? rowsHighlight(counties, [p.row]) : null),
    onClick: (p) => counties.focus(p.row),
    onBrush: (set) => {
      const sel = set ? counties.rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(counties, sel, { dim: true }) : null, { frame: sel.length > 1 });
      selInfo.innerHTML = sel.length ? selSummary(sel) : "";
    },
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: dDom, log: true, fmt: (v) => fmtShort("float", v), label: T("people.legendDensity") }));
  const selInfo = document.createElement("div");
  selInfo.className = "adv-brushinfo";
  aBody.appendChild(selInfo);
  function selSummary(sel) {
    const pop = sel.reduce((a, r) => a + (r.v.population || 0), 0);
    const top = [...sel].sort((a, b) => (b.v.population || 0) - (a.v.population || 0)).slice(0, 5);
    return `${T("people.selHtml", { n: sel.length, pop: count3(pop), share: pct(pop / n.population), list: top.map((r) => `${r.name}, ${r.sub}`).join(" · ") })} ${frameBtn()}${clearBtn()}`;
  }
  selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { scatter.setSelected(null); link.base(null); selInfo.innerHTML = ""; } });

  const outside = counties.rows.filter((r) => r.v.cbsa == null).length;
  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["istat_population", "situas"], [
    esc(T("people.caveatGrowthMap", { n: outside })),
    esc(T("people.caveatDensity")),
    `${esc(data.vintage)}; ${esc(data.countyVintage)}.`,
    ...(data.countiesOffMap ? [esc(T("people.caveatOffMap", { n: data.countiesOffMap }))] : []),
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      hist?.setHot(r ? hist.binOf(r.v.density)?.i ?? null : null);
    },
    onEscape() {
      if (scatter.selected || pinnedBin != null) {
        scatter.setSelected(null); pinnedBin = null; link.base(null); selInfo.innerHTML = ""; binInfo.innerHTML = "";
        return true;
      }
      return false;
    },
  };
}
