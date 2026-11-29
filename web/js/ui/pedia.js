// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { dec, esc, int } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const dom = (l, x) => (l.format === "pct" ? `${String(+(x * 100).toPrecision(3)).replace(".", ",")}%` : num(x)); // shares as percent
const num = (x) => (Number.isInteger(x) ? int(x) : String(+(+x).toPrecision(3)).replace(".", ",")); // Italian decimal comma

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = { energy: "Energy", mineral: "Minerals", agri: "Agriculture" };

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = {
    "About this map": () => `
      ${h2("pedia", "📖", "About this map")}
      <p>Veneto and Trentino-Alto Adige/Südtirol drawn as a strategy map. Nothing is invented: every tile, city and
      number comes from public data, listed under <i>Sources</i> with the address, date and fingerprint of each file.</p>
      <h4>How it's built</h4>
      <p>The two regions are projected (UTM zone 32N) and cut into ${data.world.grid.cols}×${data.world.grid.rows}
      hexes, each ${dec(data.world.grid.radius * 2, 1)} km corner to corner. Each hex belongs to the province and municipality
      under its centre. Terrain comes from the elevation samples inside each hex.</p>
      <p><b>Cities</b> are ISTAT's local labour systems (sistemi locali del lavoro, 2021) whose central municipality is in the two
      regions. Their numbers cover every member municipality in the regions, not just the central one.</p>
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click a city or a province to open it ·
      / or ⌘K to search · L to cycle lenses · R to show or hide resources · ? for all shortcuts · Esc to close.</p>
      <p>The address bar always holds a link to what you're looking at (lens, selection and view); use <i>Share</i> to copy it
      or to download a picture.</p>`,
    Yields: () => `
      ${h2("y-production", "⚙️", "Yields")}
      <p>Five yields mapped onto real measures; each one's description says what it counts, where and in which year.</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      ${data.nation.jobs_note ? `<h4>Jobs by industry</h4><p>${esc(data.nation.jobs_note)}</p>` : ""}`,
    States: () => `
      ${h2("terrain", "🗺️", "States")}
      <p>Click any land hex without a city to open its province. A province's numbers are summed over all its municipalities
      (${esc(data.nation.vintage)}${data.nation.gdp_vintage ? `; value added: ${esc(data.nation.gdp_vintage)}` : ""}),
      not over its cities, so municipalities outside any city count too.</p>
      <p><b>Ranks</b> ("#3 of ${(data.states || []).length}") compare the provinces on the map; 1 is the largest.</p>
      <p>Cities whose member municipalities lie in several provinces are listed under every province they touch, with their
      whole-city numbers.</p>
      ${data.states ? "" : `<p class="muted">This data build has no states.json, so province panels show names and cities only.</p>`}`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const notes = data.world.tables?.notes || {}; // (fork) the rules as world.json states them
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain")}
      ${notes.relief ? `<p>${esc(notes.relief)}</p>` : ""}
      <p>Shading comes from elevation differences with neighbouring hexes, lit from the north-west.</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} Land cover</h4>
      ${hasCover
        ? `<p>The base colour of each hex is its dominant land-cover group: the largest group among the land samples inside it.
           Small symbols show the mix: trees scale with the forest share, and fields, reeds, shrubs and grass tufts mark farmland,
           wetland, scrub and grassland.</p>
           ${notes.cover ? `<p class="muted">${esc(notes.cover)}</p>` : ""}
           <table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">This data build has no land-cover layer yet; land is coloured by elevation.</p>`}
      <h4>Relief</h4>
      <table>${t.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water</h4>
      ${notes.water ? `<p class="muted">${esc(notes.water)}</p>` : ""}
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      ${notes.pop ? `<h4>Residents per hex</h4><p class="muted">${esc(notes.pop)}</p>` : ""}
      ${notes.rivers ? `<h4>Rivers</h4><p class="muted">${esc(notes.rivers)}</p>` : ""}
      <h4>Beyond the borders</h4>
      <p class="muted">Land outside the two regions (the other Italian regions, Austria, Switzerland) is drawn under a light
      fog: it is shown for context and not mapped in detail.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "Lenses")}
      <p>Lenses recolour the map by one measure (${esc(data.lenses.vintage)}). Each lens below says how its value is computed,
      its year, every source its numbers come from, and what it does not say. Hexes without a value are grey: no data, not zero.</p>
      <p>The legend shows how many hexes fall at each value. Hover or drag on it to show only that range on the map.</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">Scale: ${esc(l.scale)}, ${dom(l, l.domain[0])}–${dom(l, l.domain[1])} ${esc(l.unit)}${
            l.higher_is === "good" ? " · higher is better" : l.higher_is === "bad" ? " · higher is worse" : ""}${
            l.year != null ? ` · <b>${esc(String(l.year))}</b>` : ""} · ${(l.sources || [l.source]).filter(Boolean).map((id) => esc(srcName(id))).join("; ")}</span></p>
          ${l.note ? `<p class="lens-note"><b>Caveat.</b> ${esc(l.note)}</p>` : ""}</div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", "Resources")}<p class="muted">This data build has no resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⛏️", "Resources")}
      <p>${r.summary?.note ? esc(r.summary.note) : "Resources mark sites on the tiles where they are; each type's threshold is in its description."}
      When zoomed out, a hex shows its highest-ranked resource; zoom in to see more. Press <b>R</b> to show or hide them.</p>
      ${r.license ? `<p class="muted">${esc(r.license)}</p>` : ""}
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit ? `<br><span class="muted">value in ${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">Source: ${esc(srcName(t.source))}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    // Every source with its licence and use, and every file with its address, download date, SHA-256 and size (a file
    // delivered by hand says so). Long addresses and hashes wrap.
    Sources: () => `
      ${h2("pedia", "📖", "Sources")}
      <p>${data.sources.length} sources. Each file is listed as downloaded: its address, the date, its SHA-256 fingerprint and its size.</p>
      ${data.sources.map((s) => `
        <section class="src-entry" id="src-${esc(s.id)}">
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description || "")}</p>
        <p class="muted">${esc(s.publisher || "")}${s.vintage ? " · " + esc(s.vintage) : ""}${s.homepage ? ` · <a href="${esc(s.homepage)}" target="_blank" rel="noopener">homepage</a>` : ""}</p>
        <p class="src-lic"><b>Licence.</b> ${esc(s.license || "")}</p>
        ${(s.used_for || []).length ? `<p class="src-use"><b>Used for.</b> ${s.used_for.map(esc).join(" · ")}</p>` : ""}
        <table class="src-files"><tr><th>File</th><th>Downloaded</th><th>Size</th></tr>${(s.files || []).map((f) => `<tr>
          <td><code>${esc(f.url || f.file || "")}</code><br><span class="sha" title="SHA-256">sha256 ${esc(f.sha256 || "–")}</span>${
            f.delivery ? `<br><span class="muted">Delivered by hand${f.delivery.by ? ` by ${esc(f.delivery.by)}` : ""}${f.delivery.delivered ? ` on ${esc(String(f.delivery.delivered).slice(0, 10))}` : ""}${f.delivery.url_verified === false ? "; the address is the one it is declared to come from, not verified" : ""}${f.delivery.note ? `. ${esc(f.delivery.note)}` : ""}</span>` : ""}</td>
          <td class="nw">${esc((f.retrieved || "").slice(0, 10))}</td>
          <td class="num nw">${f.bytes != null ? `${dec(f.bytes / 1e6, f.bytes < 1e5 ? 2 : 1)} MB` : "–"}</td></tr>`).join("")}</table>
        </section>`).join("")}`,
  };

  const show = (name) => {
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">Almanac</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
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
    open(page = "About this map") {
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
