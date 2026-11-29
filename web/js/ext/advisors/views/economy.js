// Economy advisor: value added on the map, the leading cities, specialisation and growth vs output.
// (fork) This map has no value added by industry (nation.json `gdp_by_industry` is null): the original's
// "GDP by industry" chart is gone; specialisation uses the persons employed by sector (`jobs`).
import { esc, fin, ratio, colorScale, robustDomain, RAMPS, T } from "../core/util.js";
import { money, pct, int, signedPct, count3, compact, fmtShort, fmtValue } from "../core/fmt.js";
import { rampLegend, sizeLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, selectBox, sourcesHtml, frameBtn, clearBtn } from "../core/view.js";
import { rowsHighlight, CITY_MIN } from "../core/data.js";

// A city is ranked on its specialisation in a sector only with at least this many workers in it: the minimum of a
// district (districts.json rule `min_district_jobs`, docs/DISTRETTI.md), so a small valley is not "specialised" on a
// few dozen jobs.
const SPEC_MIN_WORKERS = 250;
// "Agricoltura, silvicoltura e pesca (A): occupati residenti, …" → "Agricoltura, silvicoltura e pesca"
const short = (s) => String(s || "").replace(/\s*\(.*$/, "");
const jobsSum = (o) => Object.values(o?.jobs || {}).reduce((a, v) => (fin(v) ? a + v : a), 0);

export function mount(ctx) {
  const { app, data, el, link, params } = ctx;
  const nation = app.data.nation;
  const n = nation.nation || {};
  const metros = data.levels.metros;
  const rows = metros.rows;
  const jobInd = Object.keys(nation.industries || {});
  const nJobs = jobsSum(n);
  // "≥" where Istat suppresses the value added of a member municipality (cities.json `gdp_suppressed`)
  const geq = (r) => (r.ref?.gdp_suppressed?.length ? "≥ " : "");

  // --- headline -------------------------------------------------------------------------------------------------
  const topInd = Object.entries(n.jobs || {}).filter(([, v]) => fin(v)).sort((a, b) => b[1] - a[1])[0];
  el.insertAdjacentHTML("beforeend", tiles([
    { label: T("economy.tileValueAdded", { year: String(n.gdp_year || "") }), value: money(n.gdp), sub: T("economy.tileValueAddedSub") },
    { label: T("economy.tilePerResident"), value: money(ratio(n.gdp, n.population)), sub: T("economy.tilePerResidentSub") },
    { label: T("economy.tileSector"), value: topInd ? short(nation.industries?.[topInd[0]] || topInd[0]) : "–", sub: topInd ? T("economy.tileSectorSub", { share: pct(topInd[1] / nJobs) }) : "" },
  ]));

  // --- map: city value-added circles ----------------------------------------------------------------------------
  const mapBody = section(el, { title: T("economy.mapTitle"), note: esc(T("economy.mapNote")) });
  const ppDomain = robustDomain(rows.filter((r) => r.v.population >= CITY_MIN).map((r) => r.v.gdp_pc), 0.03, true) || [15000, 40000];
  const ppColor = colorScale({ type: "seq", domain: ppDomain, ramp: RAMPS.gold });
  const gMax = Math.max(...rows.map((r) => r.v.gdp || 0));
  const bubbles = ctx.bubbles("gdp", {
    rMax: 30, minR: 1.5, alpha: 0.6,
    tip: (b) => T("economy.tipHtml", { name: b.row.name, sub: b.row.sub, va: `${geq(b.row)}${money(b.row.v.gdp)}`, pc: `${geq(b.row)}${money(b.row.v.gdp_pc)}`, pop: count3(b.row.v.population) }),
    onHover: (b) => { table.setHot(b ? b.key : null); scatter.setHot(b ? b.key : null); link.hover(b ? rowsHighlight(metros, [b.row]) : null); },
    onClick: (b) => app.selectCity(b.row.ref),
  });
  const bubbleItems = rows.filter((r) => fin(r.v.gdp)).map((r) => ({ key: r.key, x: app.w.grid.cx(r.ref.cell), y: app.w.grid.cy(r.ref.cell), value: r.v.gdp, color: ppColor(r.v.gdp_pc), row: r }));
  bubbles.set(bubbleItems, { vMax: gMax });
  const showBubbles = document.createElement("label");
  showBubbles.className = "adv-check";
  showBubbles.innerHTML = `<input type="checkbox" checked> ${esc(T("economy.showCircles"))}`;
  showBubbles.querySelector("input").addEventListener("change", (e) => bubbles.set(e.target.checked ? bubbleItems : [], { vMax: gMax }));
  mapBody.appendChild(showBubbles);
  // legend circles sized for this map's cities (value added from about 0.1 to 15 billion euro)
  mapBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.gold, domain: ppDomain, fmt: money, label: T("economy.legendPerResident") })
    + sizeLegend([1e9, 5e9, 1e10].filter((v) => v <= gMax), (v) => 30 * Math.sqrt(v / gMax), money, T("economy.legendArea")));

  // --- leaders --------------------------------------------------------------------------------------------------
  const big = rows.filter((r) => (r.v.population || 0) >= CITY_MIN);
  const lBody = section(el, { title: T("economy.leadersTitle"), note: esc(T("economy.leadersNote", { n: big.length, min: compact(CITY_MIN) })) });
  segmented(lBody, {
    label: T("economy.rankBy"), value: "gdp",
    options: [{ value: "gdp", label: T("economy.rankGdp") }, { value: "gdp_pc", label: T("economy.rankPc") }, { value: "growth", label: T("economy.rankGrowth") }],
    onChange: (v) => { table.setRows(v === "gdp" ? rows : big); table.setColumns(cols, { key: v, dir: "desc" }); },
  });
  const cols = [
    { key: "name", label: T("economy.colCity"), align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
    { key: "gdp", label: T("economy.colGdp"), value: (r) => r.v.gdp, text: (r) => `${geq(r)}${money(r.v.gdp)}`, bar: { max: gMax, color: "rgba(224,181,76,.35)" } },
    { key: "gdp_pc", label: T("economy.colPc"), value: (r) => r.v.gdp_pc, text: (r) => `${geq(r)}${money(r.v.gdp_pc)}` },
    { key: "growth", label: T("economy.colGrowth"), value: (r) => r.v.growth, text: (r) => signedPct(r.v.growth) },
  ];
  const table = createTable(lBody, {
    caption: T("economy.tableCaption"), columns: cols, rows, sort: { key: "gdp", dir: "desc" }, rank: true, maxHeight: 280,
    search: T("economy.search"),
    onHover: (r) => { link.hover(r ? rowsHighlight(metros, [r]) : null); bubbles.setHot(r ? r.key : null); scatter.setHot(r ? r.key : null); },
    onClick: (r) => app.selectCity(r.ref),
  });

  // --- specialisation -------------------------------------------------------------------------------------------
  const specBody = section(el, { title: T("economy.specTitle"), note: esc(T("economy.specNote", { min: SPEC_MIN_WORKERS })) });
  let industry = params.industry && jobInd.includes(params.industry) ? params.industry : "manufacturing";
  const indSel = selectBox(specBody, {
    label: T("economy.sector"), value: industry,
    options: jobInd.map((k) => ({ value: k, label: short(nation.industries[k]) })),
    onChange: (v) => setIndustry(v),
  });
  const specInfo = document.createElement("p");
  specInfo.className = "adv-note";
  specBody.appendChild(specInfo);
  const share = (r, k = industry) => ratio(r.ref.jobs?.[k], jobsSum(r.ref));
  const lq = (r, k = industry) => {
    const all = ratio(n.jobs?.[k], nJobs);
    return all ? ratio(share(r, k), all) : null;
  };
  const specCols = (maxLq) => [
    { key: "name", label: T("economy.colCity"), align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
    { key: "share", label: T("economy.colShare"), value: (r) => share(r), text: (r) => pct(share(r)) },
    { key: "lq", label: T("economy.colLq"), title: T("economy.colLqTitle"), value: (r) => lq(r), text: (r) => (fin(lq(r)) ? fmtValue("lq", lq(r)) : "–"), bar: { max: maxLq, color: "rgba(74,134,214,.45)" } },
    { key: "workers", label: T("economy.colWorkers"), value: (r) => r.ref.jobs?.[industry], text: (r) => count3(r.ref.jobs?.[industry]) },
  ];
  const specTable = createTable(specBody, {
    caption: T("economy.specCaption"), rank: true, maxHeight: 260, rows: [],
    columns: specCols(1),
    sort: { key: "lq", dir: "desc" },
    onHover: (r) => { link.hover(r ? rowsHighlight(metros, [r]) : null); scatter.setHot(r ? r.key : null); bubbles.setHot(r ? r.key : null); },
    onClick: (r) => app.selectCity(r.ref),
  });

  // --- scatter --------------------------------------------------------------------------------------------------
  const scBody = section(el, { title: T("economy.scTitle"), note: esc(T("economy.scNote")) });
  const scCtl = document.createElement("div");
  scCtl.className = "adv-row";
  scBody.appendChild(scCtl);
  let colorBy = "lq", allMetros = false;
  selectBox(scCtl, {
    label: T("economy.colour"), value: colorBy,
    options: [{ value: "lq", label: T("economy.colourLq") }, { value: "none", label: T("economy.colourNone") }],
    onChange: (v) => { colorBy = v; drawScatter(); },
  });
  segmented(scCtl, { label: T("economy.citiesSeg"), value: "big", options: [{ value: "big", label: T("kit.atLeast", { v: compact(CITY_MIN) }) }, { value: "all", label: T("economy.citiesAll") }], onChange: (v) => { allMetros = v === "all"; drawScatter(); } });
  const legendEl = document.createElement("div");
  const scatter = createScatter(scBody, {
    points: [], height: 300,
    x: { label: T("economy.axisX"), fmt: (v) => money(v), log: true },
    y: { label: T("economy.axisY"), fmt: (v) => fmtShort("signed", v) },
    size: { label: T("economy.size"), fmt: count3, max: 15, min: 2 },
    refY: [{ v: n.growth ?? 0, label: T("kit.nationValue", { v: signedPct(n.growth) }) }],
    onHover: (p) => { link.hover(p ? rowsHighlight(metros, [p.row]) : null); bubbles.setHot(p ? p.key : null); table.setHot(p ? p.key : null, false); },
    onClick: (p) => app.selectCity(p.row.ref),
    onBrush: (set) => {
      const sel = set ? rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(metros, sel, { dim: true }) : specHighlight(), { frame: sel.length > 1 });
      bubbles.setSelected(set);
      brushInfo.innerHTML = sel.length ? brushSummary(sel) : "";
    },
  });
  scBody.appendChild(legendEl);
  const brushInfo = document.createElement("div");
  brushInfo.className = "adv-brushinfo";
  scBody.appendChild(brushInfo);
  function brushSummary(sel) {
    const pop = sel.reduce((a, r) => a + (r.v.population || 0), 0);
    const gdp = sel.reduce((a, r) => a + (r.v.gdp || 0), 0);
    const lower = sel.some((r) => geq(r));
    return `${T("economy.brushHtml", { n: sel.length, pop: count3(pop), va: `${lower ? "≥ " : ""}${money(gdp)}`, share: pct(gdp / n.gdp) })} ${frameBtn()}${clearBtn()}`;
  }
  brushInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { scatter.setSelected(null); link.base(specHighlight()); bubbles.setSelected(null); brushInfo.innerHTML = ""; } });

  function drawScatter() {
    const list = rows.filter((r) => allMetros || (r.v.population || 0) >= CITY_MIN);
    const cv = (r) => (colorBy === "lq" ? lq(r) : null);
    let color = null, legend = "";
    if (colorBy === "lq") {
      const dom = robustDomain(list.map(cv), 0.03, true) || [0, 1];
      const spec = { type: "seq", domain: [Math.max(0.2, dom[0]), Math.max(1.5, dom[1])], log: true, ramp: RAMPS.seq };
      const cs = colorScale(spec);
      color = (c) => cs(c);
      legend = rampLegend({ ramp: spec.ramp, domain: spec.domain, fmt: (v) => fmtShort("lq", v), log: true, label: T("economy.legendSpec", { sector: short(nation.industries[industry]).toLowerCase() }) });
    }
    const labels = [...list].sort((a, b) => (b.v.population || 0) - (a.v.population || 0)).slice(0, 8).map((r) => r.key);
    scatter.update({
      points: list.filter((r) => fin(r.v.gdp_pc) && fin(r.v.growth)).map((r) => ({ key: r.key, x: r.v.gdp_pc, y: r.v.growth, s: r.v.population, c: cv(r), label: r.name, sub: r.sub, row: r })),
      color, labels, colorLabel: colorBy === "lq" ? T("economy.colLq") : null,
      colorFmt: (v) => fmtValue("lq", +v),
    });
    legendEl.innerHTML = legend;
  }

  let specTop = [];
  const specHighlight = () => (specTop.length ? rowsHighlight(metros, specTop, { ringMax: 15 }) : null);
  function setIndustry(k) {
    industry = k;
    indSel.set(k);
    const list = rows.filter((r) => (r.ref.jobs?.[k] ?? 0) >= SPEC_MIN_WORKERS && fin(lq(r))).sort((a, b) => lq(b) - lq(a));
    specTop = list.slice(0, 15);
    const maxLq = Math.max(1, ...list.slice(0, 40).map((r) => lq(r)));
    specTable.setColumns(specCols(maxLq), { key: "lq", dir: "desc" });
    specTable.setRows(list);
    const all = ratio(n.jobs?.[k], nJobs);
    specInfo.innerHTML = T("economy.specInfoHtml", { share: pct(all), n: count3(n.jobs?.[k]), sector: short(nation.industries[k]).toLowerCase(), full: nation.industries[k] || "" });
    if (!scatter.selected) link.base(specHighlight());
    drawScatter();
  }
  setIndustry(industry);

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["istat_sbs", "istat_asia", "istat_census_jobs", "istat_population", "situas"], [
    esc(T("economy.caveatYears", { gdp: nation.gdp_vintage || "", pop: nation.vintage || "" })),
    esc(T("economy.caveatNotGdp")),
    ...(nation.jobs_note ? [esc(nation.jobs_note)] : []),
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? metros.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      specTable.setHot(r ? r.key : null);
    },
    onEscape() {
      if (scatter.selected) { scatter.setSelected(null); link.base(specHighlight()); bubbles.setSelected(null); brushInfo.innerHTML = ""; return true; }
      return false;
    },
  };
}
