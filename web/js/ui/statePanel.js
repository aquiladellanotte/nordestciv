import { css } from "../color.js";
import { esc, int, popShort } from "../format.js";
import { glyph } from "./icon.js";
import { isCapital } from "../world.js";
import { t } from "../strings.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel } from "./infoPanel.js";

/**
 * Opens the panel for state `idx` (index into world.json states / states.json).
 * ctx: {w, nation, states (states.json or null), cities, onClose, onPedia, onCity(city)}
 */
export function openStatePanel(idx, ctx) {
  const { w, nation } = ctx;
  const n = nation.nation;
  const geo = w.raw.states[idx] || {};
  // states.json is in the same order as world.json states; fall back to matching by fips.
  let st = ctx.states?.[idx];
  if (st && geo.fips && st.fips && st.fips !== geo.fips) st = ctx.states.find((s) => s.fips === geo.fips);
  st = st || { ...geo };
  const name = st.name || geo.name || t("common.province");
  const abbr = st.abbr || geo.abbr || "";
  const count = ctx.states?.length || w.raw.states.length;

  const cities = (ctx.cities || []).filter((c) => (c.states || []).includes(abbr)).slice(0, 8);
  const cityRows = cities.length
    ? `<div class="city-list">${cities
        .map((c) => {
          const multi = (c.states || []).length > 1 ? `<span class="muted"> · ${esc(c.states.join("–"))}</span>` : "";
          return `<button class="city-row" data-city="${esc(c.id)}" title="${esc(c.full || c.name)}">
            <span class="cr-name">${isCapital(c) ? "★ " : ""}${esc(c.name)}${multi}</span>
            <span class="cr-pop">${popShort(c.population)}</span><span class="cr-go" aria-hidden="true">›</span></button>`;
        })
        .join("")}</div>`
    : `<p class="muted">${esc(t("panel.noCities"))}</p>`;

  const hasEcon = st.population != null || st.yields;
  const amen = hasEcon ? amenities(st, n).trim() : ""; // rows without a source are left out (infoPanel statRow)
  showPanel({
    kind: "state",
    stripe: css(w.stateColor[idx] || [190, 190, 190]),
    title: name,
    sub: [abbr, st.region_name || geo.region_name, geo.fips ? t("panel.regionCode", { code: String(geo.fips) }) : ""].filter(Boolean).map(esc).join(" · "),
    headExtra: hasEcon ? popLine(st, growthSpan(st, n)) : "",
    sections: [
      st.yields && { id: "yields", title: esc(t("panel.yieldsRank")), html: `<div class="yield-grid">${yieldGrid(nation, st.yields, st.ranks, count)}</div>${hasEcon && !amen ? gdpRow(st) : ""}` },
      hasEcon && amen && { id: "amenities", title: esc(t("panel.amenities")), html: amen + gdpRow(st) },
      st.jobs && { id: "jobs", title: esc(t("panel.topJobs")), html: industries(st, nation, 8) },
      st.energy && { id: "energy", title: esc(t("panel.plantsOnMap")), html: energyHtml(st.energy, w) },
      { id: "cities", title: esc(t("panel.biggestCities")), html: cityRows },
      !hasEcon && { id: "data", title: esc(t("panel.data")), html: `<p class="muted">${esc(t("panel.noStatesFile"))}</p>` },
    ],
    foot: `${esc(t("panel.sourceFoot", { vintage: nation.vintage || "" }))}${nation.gdp_vintage ? esc(t("panel.goldFoot", { vintage: nation.gdp_vintage })) : ""}. ${esc(t("panel.ranksFoot", { n: count }))}`,
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-city]").forEach((b) => {
        b.onclick = () => {
          const c = ctx.cities.find((x) => x.id === b.dataset.city);
          if (c) ctx.onCity(c);
        };
      });
    },
  });
}

// states.json energy (MW of the mapped plants by type) with its note: the mapped plants only, not the province's
// installed capacity. Types with no mapped plant are left out.
function energyHtml(e, w) {
  const types = w.resources?.typeById;
  const rows = Object.entries(e.by_type || {})
    .filter(([k, v]) => v > 0 || e.sites?.[k] > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([k, v]) => {
      const ty = types?.get(k);
      const n = e.sites?.[k];
      return `<div class="stat-row"><span class="sl">${glyph(ty, 14)} ${esc(ty?.name || k)}</span><span><b>${int(v)} ${esc(e.unit || "")}</b>${
        n != null ? `<span class="cmp">${esc(t("panel.plants", { n }))}</span>` : ""}</span></div>`;
    });
  return `${rows.length ? rows.join("") : `<p class="muted">${esc(t("panel.noPlant"))}</p>`}
    ${e.total != null ? `<div class="stat-row"><span class="sl">${esc(t("panel.total"))}</span><span><b>${int(e.total)} ${esc(e.unit || "")}</b></span></div>` : ""}
    ${e.note ? `<p class="muted">${esc(e.note)}</p>` : ""}`;
}
