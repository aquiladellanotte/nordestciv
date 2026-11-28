// Shared building blocks for the city and state panels (both render into #city-panel).
import { compact, dec, dollars, esc, int, money, pct, yieldValue } from "../format.js";
import { icon, glyph } from "./icon.js";

// Industry → a "district" glyph: SVG icons i-<key> from icons.js; these emoji are only the fallback.
export const DISTRICT_ICON = {
  agriculture: "🌾", mining: "⛏️", construction: "🏗️", manufacturing: "🏭", wholesale: "📦", retail: "🛍️",
  transportation: "🚢", utilities: "⚡", information: "📡", finance: "🏦", real_estate: "🏘️", professional: "🔬",
  management: "🏢", admin: "🗂️", education: "🎓", health: "🏥", arts: "🎭", accommodation: "🍽️", other: "🔧",
  public_admin: "🏛️", trade: "🛒",
};
// Industries without an i-<key> icon of their own borrow one (trade = ATECO G, wholesale + retail).
export const industryIconId = (k) => `i-${k === "trade" ? "retail" : k === "government" ? "public_admin" : k}`;
const sumOf = (o) => Object.values(o || {}).reduce((a, v) => a + (Number.isFinite(v) ? v : 0), 0);

const panelEl = () => document.getElementById("city-panel");

// Yield tiles; `ranks` (optional) adds "#3 of 49" under each.
// goldFloor: true when the gold figure leaves out suppressed members (a lower bound, shown with "≥").
export function yieldGrid(nation, yields, ranks = null, rankOf = 0, goldFloor = false) {
  return nation.yields
    .map((y) => {
      const v = yields?.[y.key];
      const r = ranks?.[y.key];
      // Euro tiles show the currency in the label, so "14,4 mld" fits a fifth of the panel.
      const eur = y.unit === "eur";
      const label = y.key === "gold" ? (eur ? "GDP · €" : "GDP") : y.label;
      const floor = goldFloor && y.key === "gold" && v != null;
      return `<div class="yield-tile" title="${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}: ${esc(y.description || "")}${floor ? ` ${esc(FLOOR_TIP)}` : ""}">
        <div class="ico" style="color:${esc(y.color)}">${glyph(y, 20)}</div>
        <div class="val" style="color:${esc(y.color)}">${floor ? "≥" : ""}${eur ? compact(v) : yieldValue(y, v)}</div>
        <div class="lbl">${esc(label)}</div>
        ${r ? `<div class="rank" title="Rank among the ${rankOf} mapped states (1 = largest)">#${r} of ${rankOf}</div>` : ""}</div>`;
    })
    .join("");
}

const FLOOR_TIP = "Lower bound: Istat suppresses the value added of some member municipalities (gdp_suppressed), left out here.";

// One "value ▲ US value" row. higherIsGood: true / false / null (neutral). Empty when the value is null: a figure
// with no source in this data build is left out rather than shown as a dash.
export function statRow(ic, fallback, label, v, nv, fmt, higherIsGood) {
  if (v == null) return "";
  let cmp = "";
  if (v != null && nv != null && nv !== 0) {
    const ratio = v / nv;
    const cls = Math.abs(ratio - 1) < 0.03 || higherIsGood == null ? "" : (higherIsGood ? ratio >= 1 : ratio <= 1) ? "good" : "bad";
    // Within 3% of the U.S. value reads as level: no arrow, no colour (the colour uses the same band).
    const arrow = Math.abs(ratio - 1) < 0.03 ? "≈" : ratio > 1 ? "▲" : "▼";
    cmp = `<span class="cmp ${cls}">${arrow} US ${fmt(nv)}</span>`;
  }
  return `<div class="stat-row"><span class="sl">${icon(ic, fallback, { size: 14 })}${esc(label)}</span><span><b>${fmt(v)}</b>${cmp}</span></div>`;
}

export function amenities(o, n) {
  return `
    ${statRow("unemployment", "😐", "Unemployment", o.unemployment, n.unemployment, (x) => pct(x), false)}
    ${statRow("l-income", "💵", "Median household income", o.median_income, n.median_income, dollars, true)}
    ${statRow("l-home", "🏠", "Median home value", o.home_value, n.home_value, dollars, null)}
    ${statRow("l-homeownership", "🔑", "Median gross rent / mo", o.median_rent, n.median_rent, dollars, false)}
    ${statRow(null, "⚖️", "Rent ÷ income", o.rent_burden, n.rent_burden, (x) => pct(x), false)}`;
}

// Workforce by industry with location quotients vs. the nation ("specialisation"). limit = max rows (0 = all).
// Shares are of the sum of `jobs` (persons employed where they work), not of `employed` (residents, another year).
export function industries(o, nation, limit = 0) {
  const n = nation.nation;
  const total = sumOf(o.jobs) || 1;
  const nTotal = sumOf(n.jobs) || 1;
  let rows = Object.entries(o.jobs || {})
    .filter(([, v]) => v > 0)
    .sort((a, b) => b[1] - a[1]);
  if (limit) rows = rows.slice(0, limit);
  if (!rows.length) return `<p class="muted">No industry data.</p>`;
  const maxShare = rows[0][1] / total;
  return rows
    .map(([k, v]) => {
      const share = v / total;
      const nShare = (n.jobs?.[k] || 0) / nTotal;
      const lq = nShare > 0 ? share / nShare : 1;
      const tip = `Share of jobs is ${dec(lq, 1)}× the national share`;
      const badge = lq >= 1.3 ? `<span class="lq hi" title="${tip}">×${dec(lq, 1)}</span>`
        : lq <= 0.6 ? `<span class="lq lo" title="${tip}">×${dec(lq, 1)}</span>` : "";
      return `<div class="ind"><span aria-hidden="true">${icon(industryIconId(k), DISTRICT_ICON[k] || "•")}</span>
        <span>${esc(nation.industries?.[k] || k)}${badge}</span><span class="n">${compact(v)} · ${pct(share, 0)}</span>
        <div class="bar"><i style="width:${(share / maxShare) * 100}%;background:${lq >= 1.3 ? "#9fd76a" : "#c9a45c"}"></i></div></div>`;
    })
    .join("");
}

export const gdpRow = (o, floor = false) =>
  o.gdp != null
    ? `<div class="stat-row"${floor ? ` title="${esc(FLOOR_TIP)}"` : ""}><span class="sl">${icon("y-gold", "💰", { size: 14 })}GDP${o.gdp_year ? ` (${o.gdp_year})` : ""}</span><span><b>${floor ? "≥" : ""}${money(o.gdp)}</b>${
        o.population ? `<span class="cmp">${floor ? "≥" : ""}${money(o.gdp / o.population)} per person</span>` : ""}</span></div>`
    : "";

// The city's member municipalities (SPEC section 5): names from world.json counties, the central one first, and a
// note when members outside the two regions are left out of every figure (members_outside).
const countyNames = new WeakMap(); // world.json → Map(geoid → name)
export function membersHtml(city, w) {
  let names = countyNames.get(w.raw);
  if (!names) countyNames.set(w.raw, (names = new Map((w.raw.counties || []).map((c) => [c.geoid, c.name]))));
  const codes = Array.isArray(city.counties) ? city.counties : [];
  const list = codes
    .map((g) => ({ g, name: names.get(g) || g }))
    .sort((a, b) => (a.g === city.centre ? -1 : b.g === city.centre ? 1 : a.name.localeCompare(b.name, "it")));
  const out = Array.isArray(city.members_outside) ? city.members_outside : [];
  const note = out.length
    ? `<p class="muted cp-members-out" title="${esc(out.join(", "))}">${out.length === 1 ? "1 more member lies" : `${out.length} more members lie`} outside the two regions and ${out.length === 1 ? "is" : "are"} not counted in any figure.</p>`
    : "";
  return `<p class="cp-members">${list.map((x) => (x.g === city.centre ? `<b>${esc(x.name)}</b>` : esc(x.name))).join(", ")}</p>${note}`;
}

// " · ▲ 3.4% since 2021" from growth / growth_years (cities and states), compared with the U.S. in the tooltip.
// Empty when growth is missing (null means "not measured", never zero).
export function growthSpan(o, n = null) {
  if (!Number.isFinite(o?.growth)) return "";
  const yrs = Array.isArray(o.growth_years) && o.growth_years.length === 2 ? o.growth_years : null;
  const p = (g) => `${g >= 0 ? "+" : "−"}${dec(Math.abs(g * 100), 1)}%`;
  const period = yrs ? `${yrs[0]}–${yrs[1]}` : "the last few years";
  const us = Number.isFinite(n?.growth) ? ` (U.S. ${p(n.growth)})` : "";
  const tip = `Population change ${period}, Census population estimates: ${p(o.growth)}${us}`;
  const cls = o.growth >= 0 ? "good" : "bad";
  return ` · <span class="growth ${cls}" title="${esc(tip)}">${o.growth >= 0 ? "▲" : "▼"} ${dec(Math.abs(o.growth * 100), 1)}%${
    yrs ? ` <span class="since">since ${yrs[0]}</span>` : ""}</span>`;
}

export const popLine = (o, extra = "") =>
  `<div class="cp-pop">${icon("pop", "👥", { size: 16 })} <b>${int(o.population)}</b> people · ${int(o.employed)} employed${extra}</div>`;

/**
 * Fill and show the panel.
 * spec: {kind: "city"|"state", stripe, title, sub, headExtra, sections: [{title, html}], foot, onClose, onPedia, wire(panel)}
 */
export function showPanel(spec) {
  const panel = panelEl();
  panel.dataset.kind = spec.kind;
  panel.setAttribute("aria-label", `${spec.kind === "state" ? "State" : "City"}: ${spec.title}`);
  panel.innerHTML = `
    <div class="sheet-grip" aria-hidden="true"></div>
    <div class="cp-head">
      <div class="stripe" style="background:${spec.stripe}"></div>
      <button class="icon-btn cp-close" aria-label="Close panel (Esc)" title="Close (Esc)">${icon("close", "✕", { size: 13 })}</button>
      <div class="cp-kind">${spec.kind === "state" ? "State" : "City"}</div>
      <h2 class="cp-name">${spec.titleHtml ?? esc(spec.title)}</h2>
      ${spec.sub ? `<div class="cp-full">${spec.sub}</div>` : ""}
      ${spec.headExtra || ""}
    </div>
    ${spec.sections.filter(Boolean).map((s) => `<section class="cp-section"><h3>${s.title}</h3>${s.html}</section>`).join("")}
    <div class="cp-foot">${spec.foot || ""} <a href="#" data-pedia>Almanac ›</a></div>`;
  panel.hidden = false;
  panel.scrollTop = 0;
  panel.classList.remove("dragging-sheet");
  panel.style.transform = "";
  document.body.classList.add("panel-open");
  panel.querySelector(".cp-close").onclick = spec.onClose;
  panel.querySelector("[data-pedia]").onclick = (e) => {
    e.preventDefault();
    spec.onPedia?.();
  };
  spec.wire?.(panel);
}

export function hidePanel() {
  const panel = panelEl();
  panel.hidden = true;
  panel.innerHTML = "";
  delete panel.dataset.kind;
  document.body.classList.remove("panel-open");
}

// Bottom-sheet swipe-down to close (mobile). Installed once.
export function installSheetSwipe(onClose) {
  const panel = panelEl();
  let start = null;
  panel.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" || !matchMedia("(max-width: 700px)").matches) return;
    // Only from the grip/head, or anywhere while the sheet is scrolled to the top.
    const fromHead = e.target.closest(".sheet-grip, .cp-head");
    if (!fromHead && panel.scrollTop > 0) return;
    if (e.target.closest("button, a, input")) return;
    start = { y: e.clientY, id: e.pointerId, dy: 0, head: !!fromHead };
  });
  panel.addEventListener("pointermove", (e) => {
    if (!start || e.pointerId !== start.id) return;
    start.dy = Math.max(0, e.clientY - start.y);
    if (start.dy > 6 && (start.head || panel.scrollTop <= 0)) {
      panel.classList.add("dragging-sheet");
      panel.style.transform = `translateY(${start.dy}px)`;
    }
  });
  const end = (e) => {
    if (!start || e.pointerId !== start.id) return;
    const dy = start.dy;
    start = null;
    panel.classList.remove("dragging-sheet");
    panel.style.transform = "";
    if (dy > 80) onClose();
  };
  panel.addEventListener("pointerup", end);
  panel.addEventListener("pointercancel", end);
}
