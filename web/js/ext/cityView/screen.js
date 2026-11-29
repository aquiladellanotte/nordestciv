// The city screen: a docked dashboard (a bottom sheet on phones) with the header (and its city-type badge),
// Citizens (figure rows from citizens.json), Districts (districts.json), Economy, Workforce, Resources and Compare.
// Plain HTML strings + inline SVG charts; render(el, model, handlers) fills `el`. The citizens and districts files
// load on demand (h.loadData) and fill their sections when they arrive. Every text comes from strings.js
// (section `cityView`); the comparisons are with the Nord-Est (nation.json `nation`: the two regions together).
import { dec, esc, int, pct } from "../../format.js";
import { compact, money, popShort, yieldValue } from "./fmt.js";
import { icon, glyph } from "../../ui/icon.js";
import { css } from "../../color.js";
import { t } from "../../strings.js";
import { sparkline, meter, bar } from "./charts.js";
import { popSeries, rankCount, resourceValue, LAND } from "./model.js";
import { citizensHtml, mountCitizens } from "./citizens.js";
import { badgeHtml, cityDistricts, districtsHtml } from "./districts.js";
import { membersHtml } from "../../ui/infoPanel.js";

const TABS = [
  ["citizens", "pop"],
  ["districts", "l-developed"],
  ["economy", "y-gold"],
  ["workforce", "y-production"],
  ["resources", "resources"],
  ["compare", "layers"],
];

const lower = (s) => s.charAt(0).toLowerCase() + s.slice(1);
const signed = (g, d = 1) => (g == null ? "–" : `${g >= 0 ? "+" : "−"}${dec(Math.abs(g * 100), d)}%`);
const rankCache = new WeakMap();
function countOf(cities, key) {
  let m = rankCache.get(cities);
  if (!m) rankCache.set(cities, (m = new Map()));
  if (!m.has(key)) m.set(key, rankCount(cities, key));
  return m.get(key);
}

function rankBadge(rank, of, label, tip) {
  if (rank == null) return "";
  const tier = rank <= 3 ? "gold" : rank <= 10 ? "silver" : "bronze";
  return `<div class="cv-rank ${tier}" title="${esc(tip || t("cityView.rankTip", { label, rank, of }))}">
    <span class="cv-medal">${esc(t("cityView.medal", { rank }))}</span><span class="cv-rank-l">${esc(label)}</span></div>`;
}

function lqBadge(lq) {
  if (lq == null) return "";
  const cls = lq >= 1.25 ? "hi" : lq <= 0.75 ? "lo" : "mid";
  return `<span class="cv-lq ${cls}" title="${esc(t("cityView.lqTip", { x: dec(lq, 2) }))}">×${dec(lq, 1)}</span>`;
}

// "≥" before the value added when Istat suppressed some members' value (cities.json gdp_suppressed): a lower bound.
const geOf = (c) => ((c.gdp_suppressed || []).length && c.gdp != null ? "≥" : "");

function medallion(id, fallback, bg, size = 18) {
  return `<span class="cv-med" style="--bg:${esc(bg)}">${icon(id, fallback, { size })}</span>`;
}

// --- header --------------------------------------------------------------------------------------------------------
function header(m) {
  const c = m.city, n = m.nation.nation;
  const cities = m.cityList;
  const col = css(m.stateRGB);
  const chips = m.states.map((s) => (s.index >= 0
    ? `<button class="chip" data-state="${s.index}" title="${esc(t("cityView.openProvince", { name: s.name }))}">${esc(s.abbr)}</button>`
    : `<span class="chip">${esc(s.abbr)}</span>`)).join("");
  const g = Number.isFinite(c.growth) ? c.growth : null;
  const yrs = Array.isArray(c.growth_years) ? c.growth_years : null;
  const growthTip = t(yrs ? "cityView.growthTip" : "cityView.growthTipNoYears", {
    from: yrs ? String(yrs[0]) : "", to: yrs ? String(yrs[1]) : "", nation: signed(n.growth),
  });
  const growth = g == null ? "" : `<span class="cv-growth ${g >= 0 ? "good" : "bad"}" title="${esc(growthTip)}">${g >= 0 ? "▲" : "▼"} ${dec(Math.abs(g * 100), 1)}%${
    yrs ? ` <small>${esc(t("cityView.since", { year: String(yrs[0]) }))}</small>` : ""}</span>`;
  const perCap = c.gdp != null && c.population ? c.gdp / c.population : null;
  const ge = geOf(c);
  const r = c.ranks || {};
  const N = (k) => countOf(cities, k);
  return `
  <div class="sheet-grip cv-grip" aria-hidden="true"></div>
  <header class="cv-head" style="--sc:${col}">
    <div class="cv-ribbon" aria-hidden="true"></div>
    <button class="icon-btn cv-close" data-close aria-label="${esc(t("cityView.closeAria"))}" title="${esc(t("cityView.closeTitle"))}">${icon("close", "✕", { size: 13 })}</button>
    <div class="cv-kind">${esc(t("cityView.kind"))}</div>
    <div class="cv-title">
      <div class="cv-crest" aria-hidden="true"><span>${esc(popShort(c.population)).replace(/[  ]/, "<small>")}</small></span></div>
      <div class="cv-tt">
        <h2 class="cv-name" tabindex="-1">${esc(c.name)}</h2>
        <div class="cv-full">${esc(c.full || "")}</div>
        <div class="cv-typeslot" data-ctype></div>
        ${chips ? `<div class="chips">${chips}</div>` : ""}
      </div>
    </div>
    <div class="cv-headline">
      <div class="cv-big"><span class="lbl">${icon("pop", "👥", { size: 13 })} ${esc(t("cityView.population"))}</span><b>${int(c.population)}</b>${growth}</div>
      <div class="cv-big"><span class="lbl">${icon("y-gold", "💰", { size: 13 })} ${esc(t(c.gdp_year ? "cityView.goldYear" : "yields.gold", { year: String(c.gdp_year) }))}</span><b>${ge}${money(c.gdp)}</b>${
        perCap != null ? `<span class="cv-sub">${esc(t("cityView.perPerson", { value: ge + money(perCap) }))}</span>` : ""}</div>
    </div>
    <div class="cv-ranks" aria-label="${esc(t("cityView.ranksAria", { n: cities.length }))}">
      ${rankBadge(r.population, N("population"), t("cityView.rankPopulation"))}
      ${rankBadge(r.gdp, N("gdp"), t("yields.goldShort"))}
      ${rankBadge(r.gdp_per_capita, N("gdp_per_capita"), t("cityView.rankPerCapita"))}
      ${rankBadge(r.growth, N("growth"), t("cityView.rankGrowth"), r.growth != null ? t("cityView.rankGrowthTip", { rank: r.growth, of: N("growth") }) : "")}
    </div>
  </header>
  <nav class="cv-tabs" aria-label="${esc(t("cityView.tabsAria"))}">
    ${TABS.map(([id, ic]) => `<button type="button" data-tab="${id}" aria-label="${esc(t(`cityView.tabs.${id}`))}">${icon(ic, "•", { size: 14 })}<span>${esc(t(`cityView.tabs.${id}`))}</span></button>`).join("")}
  </nav>`;
}

// --- citizens ------------------------------------------------------------------------------------------------------
function citizens(m) {
  const c = m.city, n = m.nation.nation;
  const series = popSeries(c);
  const ch = series.length >= 2 ? series.at(-1).value / series[0].value - 1 : null;
  // Employed residents (census): a count, so the share of residents beside it, and the Nord-Est's share as the tick.
  const empShare = c.employed != null && c.population > 0 ? c.employed / c.population : null;
  const natEmpShare = n.employed != null && n.population > 0 ? n.employed / n.population : null;
  const empYear = m.nation.years?.employed;
  const empSub = empShare == null ? ""
    : t(natEmpShare != null ? "cityView.employedSubNation" : "cityView.employedSub", { share: pct(empShare), nation: pct(natEmpShare) });
  const employed = c.employed == null ? "" : `
    <div class="cv-stat" title="${esc(t("cityView.employedTip"))}">
      <div class="cv-stat-top"><span class="sl">${icon("pop", "👥", { size: 14 })}${esc(t(empYear ? "cityView.employedYear" : "cityView.employed", { year: String(empYear) }))}</span>
        <span class="sv"><b>${int(c.employed)}</b>${empSub ? `<small>${esc(empSub)}</small>` : ""}</span></div>
      ${meter(c.employed, natEmpShare != null ? natEmpShare * c.population : null, c.population, null)}
    </div>`;
  const multi = m.tiles.length > 1;
  const tilesNote = multi
    ? t(m.residentsCounted ? "cityView.tilesNoteHtml" : "cityView.tilesNoteEstimateHtml", {
      sum: m.residentsSum > 0 ? t("cityView.tilesSum", { n: m.tiles.length, sum: compact(m.residentsSum) }) : "",
    })
    : esc(t("cityView.oneHex", { area: compact(m.hexArea) }));
  const nMembers = (c.counties || []).length;
  return `
  <section class="cv-sec" id="cv-citizens" data-sec="citizens" aria-labelledby="cv-h-citizens">
    <h3 id="cv-h-citizens">${icon("pop", "👥", { size: 15 })}${esc(t("cityView.tabs.citizens"))}</h3>
    <div class="cv-citizens" data-citizens>${citizensHtml(m, undefined)}</div>
    <h4 class="cv-h4">${esc(t("cityView.population"))}</h4>
    <div class="cv-card">
      <div class="cv-card-h"><span>${esc(series.length ? t("cityView.populationYears", { from: String(series[0].year), to: String(series.at(-1).year) }) : t("cityView.population"))}</span>${
        ch != null ? `<span class="${ch >= 0 ? "good" : "bad"}">${signed(ch)}</span>` : ""}</div>
      ${sparkline(series, { fmt: (v) => popShort(v), title: t("cityView.sparkTitle", { name: c.name }), empty: t("cityView.sparkEmpty") })}
      <p class="cv-note">${esc(t("cityView.populationNote", { vintage: m.nation.vintage || "" }))}</p>
    </div>
    ${employed ? `<div class="cv-stats">${employed}</div>` : ""}
    <div class="cv-legend-tiles">${tileLegend(m)}<p>${tilesNote}</p></div>
    <h4 class="cv-h4">${esc(t("cityView.members"))} <span class="muted">(${nMembers})</span></h4>
    <div class="cv-counties" data-counties><p class="muted cv-note">${esc(t("cityView.membersLoading"))}</p></div>
  </section>`;
}

function tileLegend(m) {
  const counts = new Map();
  for (const tile of m.tiles) if (tile.land) counts.set(tile.land.key, (counts.get(tile.land.key) || 0) + 1);
  return `<div class="cv-tl">${LAND.filter((g) => counts.has(g.key)).map((g) =>
    `<span class="cv-tl-i" title="${esc(t("cityView.landHexes", { name: t(`cityView.land.${g.key}`), n: counts.get(g.key) }))}"><i style="background:${esc(m.landColor(g.key))}"></i>${esc(t(`cityView.land.${g.key}`))} <small>${counts.get(g.key)}</small></span>`).join("")}</div>`;
}

export function countiesTable(m, data) {
  const c = m.city;
  // Without counties.json, the member list from world.json names.
  if (!data || !Array.isArray(data.rows)) return m.w ? membersHtml(c, m.w) : `<p class="muted cv-note">${esc(t("cityView.membersMissing"))}</p>`;
  const col = Object.fromEntries(data.columns.map((k, j) => [k, j]));
  const want = new Set(c.counties || []);
  const rows = data.rows.filter((r) => want.has(r[col.geoid])).sort((a, b) => (b[col.population] || 0) - (a[col.population] || 0));
  if (!rows.length) return `<p class="muted cv-note">${esc(t("cityView.membersNone"))}</p>`;
  const field = (k) => (data.fields || []).find((f) => f.key === k) || {};
  const head = (k, label) => {
    const f = field(k);
    const tip = [f.label, f.unit].filter(Boolean).join(", ");
    return `<span role="columnheader"${tip ? ` title="${esc(tip)}"` : ""}>${esc(label)}</span>`;
  };
  const maxPop = rows[0][col.population] || 1;
  const show = rows.slice(0, 8);
  return `<div class="cv-ctable" role="table" aria-label="${esc(t("cityView.members"))}">
    <div class="cv-cr cv-cr-h" role="row"><span role="columnheader">${esc(t("common.municipality"))}</span>${head("population", t("cityView.colPeople"))}${
      head("density", t("cityView.colDensity"))}${head("income", t("cityView.colIncome"))}</div>
    ${show.map((r) => `<div class="cv-cr" role="row">
      <span role="cell" class="cv-cn">${esc(r[col.name])} <small>${esc(r[col.state])}</small>${bar(r[col.population] / maxPop, "var(--sc, #c9a45c)")}</span>
      <span role="cell">${compact(r[col.population])}</span><span role="cell">${r[col.density] != null ? int(r[col.density]) : "–"}</span>
      <span role="cell">${money(r[col.income])}</span></div>`).join("")}
    ${rows.length > show.length && m.w ? `<details class="cv-more"><summary>${esc(t("cityView.membersAll", { n: rows.length }))}</summary>${membersHtml(c, m.w)}</details>`
      : rows.length > show.length ? `<p class="muted cv-note">${esc(t("cityView.membersMore", { n: rows.length - show.length }))}</p>` : ""}
    ${field("income").label ? `<p class="cv-note">${esc(t("cityView.membersNote", { income: lower(field("income").label), unit: field("income").unit || "", vintage: data.vintage || "" }))}</p>` : ""}
  </div>`;
}

// --- districts -----------------------------------------------------------------------------------------------------
function districts(m) {
  return `
  <section class="cv-sec" id="cv-districts" data-sec="districts" aria-labelledby="cv-h-districts">
    <h3 id="cv-h-districts">${icon("l-developed", "🏙", { size: 15 })}${esc(t("cityView.tabs.districts"))}</h3>
    <div data-districts>${districtsHtml(m, undefined)}</div>
  </section>`;
}

// --- economy -------------------------------------------------------------------------------------------------------
function economy(m) {
  const c = m.city, nat = m.nation, n = nat.nation;
  const r = c.ranks || {};
  const cities = m.cityList;
  const perCap = c.gdp != null && c.population ? c.gdp / c.population : null;
  const natPerCap = n.gdp && n.population ? n.gdp / n.population : null;
  const yields = nat.yields.map((y) => {
    const v = c.yields?.[y.key];
    const rk = r[y.key];
    const name = y.key === "gold" ? t("yields.gold") : y.label;
    return `<div class="cv-yield" style="--yc:${esc(y.color)}" title="${esc(name)}: ${esc(y.description || "")}">
      <div class="ico">${glyph(y, 20)}</div><div class="val">${y.key === "gold" && v != null ? geOf(c) : ""}${yieldValue(y, v)}</div>
      <div class="lbl">${esc(y.key === "gold" ? t("yields.goldShort") : y.label)}</div>
      ${rk != null ? `<div class="rk">${esc(t("cityView.medal", { rank: rk }))} <small>${esc(t("cityView.of", { n: countOf(cities, y.key) }))}</small></div>` : ""}</div>`;
  }).join("");
  const ns = (c.gdp_suppressed || []).length;
  return `
  <section class="cv-sec" id="cv-economy" data-sec="economy" aria-labelledby="cv-h-economy">
    <h3 id="cv-h-economy">${icon("y-gold", "💰", { size: 15 })}${esc(t("cityView.tabs.economy"))}</h3>
    <div class="cv-gdp">
      <div><span class="lbl">${esc(t(c.gdp_year ? "cityView.goldYear" : "yields.gold", { year: String(c.gdp_year) }))}</span><b>${geOf(c)}${money(c.gdp)}</b>${
        r.gdp != null ? `<small>${esc(t("cityView.rankOf", { rank: r.gdp, of: countOf(cities, "gdp") }))}</small>` : ""}</div>
      <div><span class="lbl">${esc(t("cityView.goldPerPerson"))}</span><b>${perCap != null ? geOf(c) : ""}${money(perCap)}</b>${
        natPerCap ? `<small class="${perCap >= natPerCap ? "good" : "bad"}">${esc(t("cityView.vsNation", { value: money(natPerCap) }))}</small>` : ""}</div>
      <div><span class="lbl">${esc(t("cityView.shareOfNation"))}</span><b>${c.gdp != null && n.gdp ? pct(c.gdp / n.gdp, 1) : "–"}</b><small>${
        esc(t("cityView.shareOfPeople", { share: pct(c.population / n.population, 1) }))}</small></div>
    </div>
    <h4 class="cv-h4">${esc(t("cityView.yields"))} <span class="muted">${esc(t("cityView.yieldsRank"))}</span></h4>
    <div class="cv-yields">${yields}</div>
    <p class="cv-note">${esc(t("cityView.goldNote", { long: t("yields.goldLong"), vintage: nat.gdp_vintage || "" }))}</p>
    ${geOf(c) ? `<p class="cv-note">${esc(t("cityView.goldFloor", { n: ns }))}</p>` : ""}
  </section>`;
}

// --- workforce -----------------------------------------------------------------------------------------------------
function workforce(m) {
  const jobs = m.inds.reduce((a, d) => a + d.jobs, 0);
  const cards = m.inds.map((d) => {
    const spec = d.lq != null && d.lq >= 1.25;
    return `<div class="cv-bld${spec ? " spec" : ""}" title="${esc(t("cityView.jobTip", { label: d.label, jobs: int(d.jobs), share: pct(d.share), nation: pct(d.natShare) }))}">
      ${medallion(d.icon, "•", d.color, 17)}
      <div class="cv-bld-t"><span class="cv-bld-n">${esc(d.short)}</span>
        <span class="cv-bld-v">${compact(d.jobs)} <small>${pct(d.share, 1)}</small></span></div>
      ${lqBadge(d.lq)}
    </div>`;
  }).join("");
  return `
  <section class="cv-sec" id="cv-workforce" data-sec="workforce" aria-labelledby="cv-h-workforce">
    <h3 id="cv-h-workforce">${icon("y-production", "⚙️", { size: 15 })}${esc(t("cityView.tabs.workforce"))}</h3>
    <p class="cv-lead">${t("cityView.workforceLeadHtml", { n: jobs })}</p>
    <div class="cv-blds">${cards || `<p class="muted cv-note">${esc(t("cityView.noIndustry"))}</p>`}</div>
    <p class="cv-note">${esc(m.nation.jobs_note || m.nation.vintage || "")}</p>
  </section>`;
}

// --- resources -----------------------------------------------------------------------------------------------------
function resources(m) {
  const list = m.sites.map((s, k) => {
    const ty = s.type;
    const val = resourceValue(s.item, ty, compact);
    return `<button type="button" class="cv-site" data-site="${k}" title="${esc(t("cityView.siteFly", { name: s.item.name }))}">
      <span class="cv-med" style="--bg:${esc(ty?.color || "#3a4a5e")}">${glyph(ty, 16)}</span>
      <span class="cv-site-t"><b>${esc(s.item.name)}</b><small>${esc(ty?.name || s.item.type)}${s.item.state ? ` · ${esc(s.item.state)}` : ""}</small>
        ${s.item.detail ? `<small class="cv-site-d">${esc(s.item.detail)}</small>` : ""}</span>
      <span class="cv-site-v">${esc(val)}<i aria-hidden="true">›</i></span>
    </button>`;
  }).join("");
  const mw = m.sites.filter((s) => s.type?.unit === "MW").reduce((a, s) => a + (s.item.value || 0), 0);
  const power = mw ? t("cityView.sitesPower", { power: mw >= 1000 ? `${dec(mw / 1000, 1)} GW` : `${dec(mw, 0)} MW` }) : "";
  const summary = m.sites.length
    ? `<p class="cv-lead">${esc(t("cityView.sitesLead", { n: m.sites.length, power }))}</p>`
    : `<p class="muted cv-note">${esc(t("cityView.sitesNone"))}</p>`;
  return `
  <section class="cv-sec" id="cv-resources" data-sec="resources" aria-labelledby="cv-h-resources">
    <h3 id="cv-h-resources">${icon("resources", "⛏️", { size: 15 })}${esc(t("cityView.tabs.resources"))}</h3>
    ${summary}
    <div class="cv-sites">${list}</div>
    ${m.sites.length ? `<p class="cv-note">${esc(t("cityView.sitesNote"))}</p>` : ""}
  </section>`;
}

// --- compare -------------------------------------------------------------------------------------------------------
// Columns: [strings key, value of a city, format]. A column no city has a value for drops out (compareCols).
const COMPARE = {
  size: [
    ["cityView.cmpPopulation", (c) => c.population, (v) => popShort(v)],
    ["cityView.cmpPerCapita", (c) => (c.gdp != null && c.population ? c.gdp / c.population : null), money],
    ["cityView.cmpGrowth", (c) => (Number.isFinite(c.growth) ? c.growth : null), (v) => signed(v)],
  ],
};

const compareCols = (m, set) => (COMPARE[set] || []).filter(([, f]) => [m.city, ...m.peers].some((c) => f(c) != null));

export function compareTable(m, set = "size") {
  const rows = [m.city, ...m.peers];
  const cols = compareCols(m, set);
  const max = cols.map(([, f]) => Math.max(...rows.map((c) => Math.abs(f(c) ?? 0))) || 1);
  return `<div class="cv-cmp" role="table" aria-label="${esc(t("cityView.cmpAria", { name: m.city.name }))}" style="--cols:${cols.length}">
    <div class="cv-cmp-r cv-cmp-h" role="row"><span role="columnheader">${esc(t("common.city"))}</span>${cols.map(([k]) => `<span role="columnheader">${esc(t(k))}</span>`).join("")}</div>
    ${rows.map((c, k) => `<div class="cv-cmp-r${k === 0 ? " me" : ""}" role="row">
      <span role="cell">${k === 0 ? `<b class="cv-cmp-n">${esc(c.name)}</b>` : `<button type="button" class="cv-cmp-n" data-peer="${esc(c.id)}" title="${esc(t("cityView.cmpOpen", { name: c.name }))}">${esc(c.name)}</button>`}<small>${esc((c.states || []).join("–"))}</small></span>
      ${cols.map(([, f, fmt], j) => {
        const v = f(c);
        const color = v != null && v < 0 ? "#f08a6a" : k === 0 ? "#ecd08e" : "#8fa6bd";
        return `<span role="cell"><em>${v == null ? "–" : esc(fmt(v))}</em>${bar(v == null ? 0 : Math.abs(v) / max[j], color)}</span>`;
      }).join("")}
    </div>`).join("")}
  </div>`;
}

function compare(m) {
  return `
  <section class="cv-sec" id="cv-compare" data-sec="compare" aria-labelledby="cv-h-compare">
    <h3 id="cv-h-compare">${icon("layers", "⚖️", { size: 15 })}${esc(t("cityView.tabs.compare"))}</h3>
    <p class="cv-lead">${esc(t("cityView.cmpLead", { n: m.peers.length }))}</p>
    <div data-compare>${compareTable(m, "size")}</div>
  </section>`;
}

function footer(m) {
  const nat = m.nation;
  return `<div class="cv-foot">${esc(t(nat.gdp_vintage ? "cityView.footGold" : "cityView.foot", {
    vintage: nat.vintage || "", gold: nat.gdp_vintage || "", n: m.cityList.length }))}
    <a href="#" data-pedia>${esc(t("common.almanacLink"))}</a></div>`;
}

/**
 * Scrolls the dock to a section (its tab id, e.g. "districts"). Citizens and districts arrive later and change the
 * heights above, so the section is re-aligned as they do, for up to 4 s or until the user scrolls themselves.
 */
export function goToSection(el, id) {
  const sec = el?.querySelector(`[data-sec="${id}"]`);
  if (!sec) return false;
  const align = () => {
    const nav = el.querySelector(".cv-tabs");
    el.scrollTop = Math.max(0, sec.offsetTop - (nav?.offsetHeight || 0) - 4);
    el.onscroll?.(); // the tab spy (a scroll event is not always sent for a programmatic jump)
  };
  align();
  let ro = null;
  const stop = () => {
    ro?.disconnect();
    ro = null;
    for (const ev of ["wheel", "touchstart", "keydown", "pointerdown"]) el.removeEventListener(ev, stop);
  };
  for (const ev of ["wheel", "touchstart", "keydown", "pointerdown"]) el.addEventListener(ev, stop, { passive: true });
  if (typeof ResizeObserver === "function") {
    ro = new ResizeObserver(() => { if (sec.isConnected) align(); else stop(); });
    for (const c of el.children) ro.observe(c);
  }
  setTimeout(stop, 4000);
  return true;
}

/**
 * Fill the dock. handlers: {onClose, onState(idx), onPeer(id), onSite(site), onSiteHover(site|null), onPedia,
 * loadCounties() → Promise<counties.json|null>, loadData(name) → Promise<data|null>, onDistricts(list)} (the
 * city's districts once districts.json is in, for the map plaques).
 */
export function render(el, m, h) {
  el.classList.add("cv-dock");
  el.style.setProperty("--sc", css(m.stateRGB));
  el.innerHTML = header(m) + citizens(m) + districts(m) + economy(m) + workforce(m) + (m.hasResources ? resources(m) : "") + compare(m) + footer(m);
  el.scrollTop = 0;
  // A tab whose section is not there (resources.json not built) is left out; Districts goes when districts.json
  // turns out to be missing (below). Both come back with their files.
  const dropSection = (id) => {
    el.querySelector(`[data-sec="${id}"]`)?.remove();
    el.querySelector(`.cv-tabs [data-tab="${id}"]`)?.remove();
  };
  if (!m.hasResources) dropSection("resources");

  el.querySelector("[data-close]").onclick = () => h.onClose();
  el.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => h.onState(+b.dataset.state)));
  el.querySelector("[data-pedia]").onclick = (e) => { e.preventDefault(); h.onPedia(); };

  // Sites: hover lights the hex on the map, click flies there.
  el.querySelectorAll("[data-site]").forEach((b) => {
    const s = m.sites[+b.dataset.site];
    b.onclick = () => h.onSite(s);
    b.onmouseenter = b.onfocus = () => h.onSiteHover(s);
    b.onmouseleave = b.onblur = () => h.onSiteHover(null);
  });

  // Compare: peer links (delegated).
  const cmp = el.querySelector("[data-compare]");
  cmp.addEventListener("click", (e) => {
    const b = e.target.closest("[data-peer]");
    if (b) h.onPeer(b.dataset.peer);
  });

  // Tabs scroll to their section; the active tab follows the scroll position.
  const nav = el.querySelector(".cv-tabs");
  let tabs = [...el.querySelectorAll("[data-tab]")];
  let secs = tabs.map((b) => el.querySelector(`[data-sec="${b.dataset.tab}"]`));
  tabs.forEach((b) => (b.onclick = () => {
    const top = el.querySelector(`[data-sec="${b.dataset.tab}"]`).offsetTop - nav.offsetHeight - 4;
    el.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }));
  const spy = () => {
    const y = el.scrollTop + nav.offsetHeight + 24;
    let k = 0;
    secs.forEach((s, j) => { if (s.offsetTop <= y) k = j; });
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) k = secs.length - 1;
    tabs.forEach((b, j) => {
      b.classList.toggle("on", j === k);
      if (j === k) b.setAttribute("aria-current", "true");
      else b.removeAttribute("aria-current");
    });
  };
  el.onscroll = spy;
  spy();

  // Citizens and districts arrive with their files (each loaded once, on demand).
  const czHost = el.querySelector("[data-citizens]");
  Promise.resolve(h.loadData?.("citizens")).then((data) => {
    if (!czHost.isConnected) return;
    czHost.innerHTML = citizensHtml(m, data ?? null);
    mountCitizens(czHost, m, data);
  }, () => { if (czHost.isConnected) czHost.innerHTML = citizensHtml(m, null); });
  const dHost = el.querySelector("[data-districts]");
  const typeSlot = el.querySelector("[data-ctype]");
  Promise.resolve(h.loadData?.("districts")).then((dd) => {
    if (!dHost.isConnected) return;
    if (!dd) {
      dropSection("districts");
      tabs = [...el.querySelectorAll("[data-tab]")];
      secs = tabs.map((b) => el.querySelector(`[data-sec="${b.dataset.tab}"]`));
      spy();
      h.onDistricts?.([]);
      return;
    }
    dHost.innerHTML = districtsHtml(m, dd);
    typeSlot.innerHTML = badgeHtml(m, dd);
    h.onDistricts?.(cityDistricts(dd, m.city.id));
  }, () => { if (dHost.isConnected) dropSection("districts"); });

  // Member municipalities arrive with counties.json (loaded once, on demand).
  const host = el.querySelector("[data-counties]");
  Promise.resolve(h.loadCounties()).then((data) => {
    if (host.isConnected) host.innerHTML = countiesTable(m, data);
  }, () => { if (host.isConnected) host.innerHTML = `<p class="muted cv-note">${esc(t("cityView.membersMissing"))}</p>`; });
}
