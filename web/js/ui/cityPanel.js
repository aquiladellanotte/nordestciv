import { css } from "../color.js";
import { esc } from "../format.js";
import { isCapital } from "../world.js";
import { t } from "../strings.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel, hidePanel, membersHtml } from "./infoPanel.js";

/**
 * ctx: {w, nation, onClose, onPedia, onState(stateIndex)}
 */
export function openCityPanel(city, ctx) {
  const { w, nation } = ctx;
  const n = nation.nation;
  const owner = city.cell != null ? w.raw.owner[city.cell] : -1;
  const col = css(w.stateColor[owner] || [190, 190, 190]);

  // The city's states as links to their state panels.
  const states = (city.states || [])
    .map((abbr) => ({ abbr, i: w.raw.states.findIndex((s) => s.abbr === abbr) }))
    .map(({ abbr, i }) => (i >= 0 && ctx.onState
      ? `<button class="chip" data-state="${i}" title="${esc(t("panel.openPlace", { name: w.raw.states[i].name }))}">${esc(abbr)}</button>`
      : `<span class="chip">${esc(abbr)}</span>`))
    .join("");

  const growth = growthSpan(city, n);
  // Rows without a source (income, rent, home value, unemployment) are left out; with none left, value added goes under the
  // yields. Gold is a lower bound (≥) when Istat suppressed some members' value added.
  const floor = (city.gdp_suppressed || []).length > 0;
  const amen = amenities(city, n).trim();
  const yrs = nation.years || {};

  showPanel({
    kind: "city",
    stripe: col,
    title: city.name,
    titleHtml: `${isCapital(city) ? `<span class="cap" title="${esc(t("panel.capital"))}">★</span> ` : ""}${esc(city.name)}`,
    sub: `${esc(city.full || "")}${states ? `<div class="chips">${states}</div>` : ""}`,
    headExtra: popLine(city, growth),
    sections: [
      { id: "yields", title: esc(t("panel.yields")), html: `<div class="yield-grid">${yieldGrid(nation, city.yields, null, 0, floor)}</div>${amen ? "" : gdpRow(city, floor)}` },
      amen && { id: "amenities", title: esc(t("panel.amenities")), html: amen + gdpRow(city, floor) },
      { id: "jobs", title: esc(t("panel.jobs")), html: industries(city, nation) },
      { id: "members", title: `${esc(t("panel.members"))} <span class="muted">(${(city.counties || []).length})</span>`, html: membersHtml(city, w) },
    ],
    foot: `${esc(t("panel.sourceFoot", { vintage: nation.vintage || "" }))}${nation.gdp_vintage ? esc(t("panel.goldFoot", { vintage: nation.gdp_vintage })) : ""}${
      yrs.jobs ? esc(t("panel.jobsFoot", { year: String(yrs.jobs) })) + (yrs.food ? esc(t("panel.foodFoot", { year: String(yrs.food) })) : "") : ""}.
      ${esc(t("panel.lqFoot"))}`,
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => ctx.onState(+b.dataset.state)));
    },
  });
}

export const closeCityPanel = hidePanel;
