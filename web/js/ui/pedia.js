// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { dec, esc, int } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";
import { t } from "../strings.js";
import { creditsHtml } from "./credits.js";

const dom = (l, x) => (l.format === "pct" ? `${String(+(x * 100).toPrecision(3)).replace(".", ",")}%` : num(x)); // shares as percent
const num = (x) => (Number.isInteger(x) ? int(x) : String(+(+x).toPrecision(3)).replace(".", ",")); // Italian decimal comma

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = () => t("almanac.category");

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = {
    // Page ids are the original's (other modules open a page by id: pedia.open("Yields")); titles are in strings.js.
    About: () => `
      ${h2("pedia", "📖", t("almanac.pages.About"))}
      ${t("almanac.aboutHtml", {
        cols: data.world.grid.cols, rows: data.world.grid.rows, size: dec(data.world.grid.radius * 2, 1),
        provinces: (data.states || data.world.states || []).length, municipalities: (data.world.counties || []).length,
      })}`,
    Yields: () => `
      ${h2("y-production", "⚙️", t("almanac.pages.Yields"))}
      <p>${esc(t("almanac.yieldsIntro"))}</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.key === "gold" ? t("yields.gold") : y.label)}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      ${data.nation.jobs_note ? `<h4>${esc(t("almanac.jobsNoteTitle"))}</h4><p>${esc(data.nation.jobs_note)}</p>` : ""}`,
    States: () => `
      ${h2("terrain", "🗺️", t("almanac.pages.States"))}
      ${t("almanac.statesHtml", {
        vintage: data.nation.vintage || "", gold: data.nation.gdp_vintage ? t("almanac.statesGold", { vintage: data.nation.gdp_vintage }) : "",
        n: (data.states || []).length,
      })}
      ${data.states ? "" : `<p class="muted">${esc(t("almanac.noStatesFile"))}</p>`}`,
    Terrain: () => {
      const tb = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const notes = data.world.tables?.notes || {}; // (fork) the rules as world.json states them
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", t("almanac.pages.Terrain"))}
      ${notes.relief ? `<p>${esc(notes.relief)}</p>` : ""}
      <p>${esc(t("almanac.shading"))}</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} ${esc(t("almanac.landCover"))}</h4>
      ${hasCover
        ? `<p>${esc(t("almanac.landCoverText"))}</p>
           ${notes.cover ? `<p class="muted">${esc(notes.cover)}</p>` : ""}
           <table>${tb.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">${esc(t("almanac.noLandCover"))}</p>`}
      <h4>${esc(t("almanac.relief"))}</h4>
      <table>${tb.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} ${esc(t("almanac.water"))}</h4>
      ${notes.water ? `<p class="muted">${esc(notes.water)}</p>` : ""}
      <table>${tb.water.filter((x) => x.id > 0).map(row).join("")}</table>
      ${notes.pop ? `<h4>${esc(t("almanac.residents"))}</h4><p class="muted">${esc(notes.pop)}</p>` : ""}
      ${notes.rivers ? `<h4>${esc(t("almanac.rivers"))}</h4><p class="muted">${esc(notes.rivers)}</p>` : ""}
      <h4>${esc(t("almanac.beyond"))}</h4>
      <p class="muted">${esc(t("almanac.beyondText"))}</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", t("almanac.pages.Lenses"))}
      <p>${esc(t("almanac.lensesIntro", { vintage: data.lenses.vintage || "" }))}</p>
      <p>${esc(t("almanac.lensesLegend"))}</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">${esc(t("almanac.scale", { scale: t(l.scale === "log" ? "almanac.scaleLog" : "almanac.scaleLinear"), lo: dom(l, l.domain[0]), hi: dom(l, l.domain[1]), unit: l.unit || "" }))}${
            l.higher_is === "good" ? esc(t("almanac.higherBetter")) : l.higher_is === "bad" ? esc(t("almanac.higherWorse")) : ""}${
            l.year != null ? ` · <b>${esc(String(l.year))}</b>` : ""} · ${(l.sources || [l.source]).filter(Boolean).map((id) => esc(srcName(id))).join("; ")}</span></p>
          ${l.note ? `<p class="lens-note"><b>${esc(t("almanac.caveat"))}</b> ${esc(l.note)}</p>` : ""}</div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", t("almanac.pages.Resources"))}<p class="muted">${esc(t("almanac.noResources"))}</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((ty) => ty.category || "other"))];
      return `
      ${h2("resources", "⛏️", t("almanac.pages.Resources"))}
      <p>${esc(r.summary?.note || t("almanac.resourcesIntro"))}
      ${t("almanac.resourcesZoom")}</p>
      ${r.license ? `<p class="muted">${esc(r.license)}</p>` : ""}
      ${cats.map((c) => `<h4>${esc(CATEGORY()[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>${esc(t("almanac.type"))}</th><th>${esc(t("almanac.whatCounts"))}</th><th>${esc(t("almanac.sites"))}</th></tr>
        ${r.types.filter((ty) => (ty.category || "other") === c).map((ty) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(ty.color || "#24384f")};color:${inkOn(ty.color)}">${glyph(ty, 20)}</span></td>
          <td class="nm"><b>${esc(ty.name)}</b>${ty.unit ? `<br><span class="muted">${esc(t("almanac.valueIn", { unit: ty.unit }))}</span>` : ""}</td>
          <td>${esc(ty.description || "")}<br><span class="muted">${esc(t("almanac.sourceOf", { source: srcName(ty.source) }))}</span></td>
          <td class="num">${count.get(ty.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    // Every source with its licence and use, and every file with its address, download date, SHA-256 and size (a file
    // delivered by hand says so). Long addresses and hashes wrap.
    Sources: () => `
      ${h2("pedia", "📖", t("almanac.pages.Sources"))}
      <p>${esc(t("almanac.sourcesIntro", { n: data.sources.length }))}</p>
      ${data.sources.map((s) => `
        <section class="src-entry" id="src-${esc(s.id)}">
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description || "")}</p>
        <p class="muted">${esc(s.publisher || "")}${s.vintage ? " · " + esc(s.vintage) : ""}${s.homepage ? ` · <a href="${esc(s.homepage)}" target="_blank" rel="noopener">${esc(t("almanac.homepage"))}</a>` : ""}</p>
        <p class="src-lic"><b>${esc(t("almanac.licence"))}</b> ${esc(s.license || "")}</p>
        ${(s.used_for || []).length ? `<p class="src-use"><b>${esc(t("almanac.usedFor"))}</b> ${s.used_for.map(esc).join(" · ")}</p>` : ""}
        <table class="src-files"><tr><th>${esc(t("almanac.file"))}</th><th>${esc(t("almanac.downloaded"))}</th><th>${esc(t("almanac.size"))}</th></tr>${(s.files || []).map((f) => `<tr>
          <td><code>${esc(f.url || f.file || "")}</code><br><span class="sha" title="SHA-256">sha256 ${esc(f.sha256 || "–")}</span>${
            f.delivery ? `<br><span class="muted">${esc(t("almanac.delivered"))}${f.delivery.by ? esc(t("almanac.deliveredBy", { who: f.delivery.by })) : ""}${f.delivery.delivered ? esc(t("almanac.deliveredOn", { date: String(f.delivery.delivered).slice(0, 10) })) : ""}${f.delivery.url_verified === false ? esc(t("almanac.notVerified")) : ""}${f.delivery.note ? `. ${esc(f.delivery.note)}` : ""}</span>` : ""}</td>
          <td class="nw">${esc((f.retrieved || "").slice(0, 10))}</td>
          <td class="num nw">${f.bytes != null ? `${dec(f.bytes / 1e6, f.bytes < 1e5 ? 2 : 1)}\u00a0MB` : "–"}</td></tr>`).join("")}</table>
        </section>`).join("")}`,
  };

  const show = (name) => {
    if (name === "About this map" || !pages[name]) name = "About";
    // Every page ends with the credits and the invitation to get in touch (SPEC section 10).
    body.innerHTML = pages[name]() + creditsHtml();
    body.scrollTop = 0;
    data.onShow?.(name); // (fork) the page shown, for the visit count (app/analytics.js)
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">${esc(t("almanac.title"))}</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(t(`almanac.pages.${p}`))}</button>`).join("");
  nav.onclick = (e) => {
    const b = e.target.closest("button[data-page]");
    if (b) show(b.dataset.page);
  };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  };
  // Keep Tab inside the dialog.
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About") {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() {
      return !modal.hidden;
    },
  };
}
