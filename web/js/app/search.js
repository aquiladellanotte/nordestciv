// Top-bar search over cities, provinces and municipalities: prefix matches first, then word-prefix, then substring;
// ties by population. Names match without accents (Urtijëi = urtijei) and German umlauts either way (Südtirol =
// sudtirol = suedtirol); the alternative names (cities.json / counties.json `alt_names`: German and Ladin forms)
// match too, and a result always shows the official name, with the matched alternative in small.
import { esc, popShort } from "../format.js";
import { icon } from "../ui/icon.js";
import { t } from "../strings.js";

// Two folded forms of a name: accents stripped (ü → u) and umlauts spelled out (ü → ue); ß → ss in both.
const fold = (s) => String(s || "").toLowerCase().replace(/ß/g, "ss");
const clean = (s) => s.replace(/[^a-z0-9]+/g, " ").trim();
const norm = (s) => clean(fold(s).normalize("NFD").replace(/[\u0300-\u036f]/g, ""));
const normUml = (s) => clean(fold(s).replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").normalize("NFD").replace(/[\u0300-\u036f]/g, ""));
const MAX = 8;
const altList = (v) => (Array.isArray(v) ? v.filter((x) => typeof x === "string" && x.trim()) : []);

/**
 * opts: {cities, states (list of {name, abbr, population?, region?}), counties (world.json counties: {geoid, name}),
 *        loadCounties() → Promise<counties.json | null> (optional: alternative names, residents, city of each
 *        municipality; called the first time the search is used), onPick({kind:'city'|'state'|'county', city?, index?})}
 */
export function initSearch(opts) {
  const input = document.getElementById("search-input");
  const box = document.getElementById("search-results");
  if (!input || !box) return { focus() {}, close() {}, get isOpen() { return false; } };
  // The full placeholder only fits the wide search box; narrower ones say just "Cerca".
  const narrow = matchMedia("(max-width: 1120px)");
  const setPlaceholder = () => (input.placeholder = t(narrow.matches ? "search.placeholderShort" : "search.placeholder"));
  setPlaceholder();
  narrow.addEventListener?.("change", setPlaceholder);

  // Each entry has names [{text, n, u}] (the official name first, then the alternatives).
  const names = (main, alts = []) => [main, ...alts.filter((a) => a !== main)].map((text) => ({ text, n: norm(text), u: normUml(text) }));
  const entries = [];
  const provinceByAbbr = new Map();
  for (const c of opts.cities || []) {
    entries.push({ kind: "city", city: c, names: names(c.name, altList(c.alt_names)), full: norm(c.full), pop: c.population || 0,
      sub: c.full || "", label: c.name });
  }
  (opts.states || []).forEach((s, index) => {
    if (!s) return;
    provinceByAbbr.set(s.abbr, s.name);
    entries.push({ kind: "state", index, names: names(s.name, altList(s.alt_names)), full: norm(s.abbr), abbr: (s.abbr || "").toLowerCase(),
      pop: s.population || 0, sub: s.region ? t("search.provinceSub", { region: s.region }) : t("search.provinceSubShort"), label: s.name });
  });
  const countyEntries = [];
  (opts.counties || []).forEach((c, index) => {
    if (!c?.name) return;
    const e = { kind: "county", index, names: names(c.name), full: "", pop: 0, sub: t("common.municipality"), label: c.name, geoid: c.geoid };
    entries.push(e);
    countyEntries.push(e);
  });
  const cityById = new Map((opts.cities || []).map((c) => [String(c.id), c]));

  // counties.json, once: alternative names, residents, province and city of every municipality.
  let countiesAsked = false;
  function loadCounties() {
    if (countiesAsked || typeof opts.loadCounties !== "function") return;
    countiesAsked = true;
    Promise.resolve(opts.loadCounties()).then((cd) => {
      if (!cd?.columns || !Array.isArray(cd.rows)) return;
      const col = (k) => cd.columns.indexOf(k);
      const [iG, iP, iS, iC] = [col("geoid"), col("population"), col("state"), col("cbsa")];
      const alts = cd.alt_names && typeof cd.alt_names === "object" ? cd.alt_names : {}; // {geoid: [names]}, top level
      const byGeoid = new Map(cd.rows.map((r) => [r[iG], r]));
      for (const e of countyEntries) {
        const r = byGeoid.get(e.geoid);
        if (!r) continue;
        if (iP >= 0 && Number.isFinite(r[iP])) e.pop = r[iP];
        if (alts[e.geoid]) e.names = names(e.label, altList(alts[e.geoid]));
        const prov = iS >= 0 ? provinceByAbbr.get(r[iS]) : null;
        const city = iC >= 0 && r[iC] ? cityById.get(String(r[iC])) : null;
        if (prov) e.sub = city ? t("search.municipalityCitySub", { province: prov, city: city.name }) : t("search.municipalitySub", { province: prov });
      }
      if (document.activeElement === input && input.value.trim()) {
        results = query(input.value);
        sel = results.length ? 0 : -1;
        render();
      }
    }, () => {});
  }

  let results = [];
  let sel = -1;

  // Best score of one name for the query (both folded forms); -1 = no match.
  function scoreName(nm, q, qu) {
    let best = -1;
    for (const [n, qq] of [[nm.n, q], [nm.u, qu]]) {
      let s = -1;
      if (n.startsWith(qq)) s = n === qq ? 0 : 1;
      else if ((" " + n).includes(" " + qq)) s = 2;
      else if (n.includes(qq)) s = 4;
      if (s >= 0 && (best < 0 || s < best)) best = s;
    }
    return best;
  }

  // [score, matched alternative name or null]
  function score(e, q, qu) {
    if (e.abbr && e.abbr === q) return [0, null];
    let best = -1, alt = null;
    e.names.forEach((nm, k) => {
      const s = scoreName(nm, q, qu);
      if (s >= 0 && (best < 0 || s < best)) { best = s; alt = k ? nm.text : null; }
    });
    if (best < 0 && e.full) {
      if ((" " + e.full).includes(" " + q)) best = 3;
      else if (e.full.includes(q)) best = 5;
    }
    // An alternative that the official name already contains ("Aldino/Aldein") needs no mention.
    if (alt && norm(e.label).includes(norm(alt))) alt = null;
    return [best, alt];
  }

  function query(q) {
    const qu = normUml(q);
    q = norm(q);
    if (!q) return [];
    const out = [];
    for (const e of entries) {
      const [s, alt] = score(e, q, qu);
      if (s >= 0) out.push([s, e, alt]);
    }
    out.sort((a, b) => a[0] - b[0] || b[1].pop - a[1].pop);
    return out.slice(0, MAX).map(([, e, alt]) => ({ ...e, alt }));
  }

  function position() {
    const r = input.getBoundingClientRect();
    const width = Math.min(Math.max(r.width, 320), window.innerWidth - 16);
    box.style.top = r.bottom + 6 + "px";
    box.style.left = Math.max(8, Math.min(window.innerWidth - width - 8, r.left)) + "px";
    box.style.width = width + "px";
  }

  function render() {
    if (!results.length) {
      box.innerHTML = input.value.trim() ? `<div class="sr-empty">${esc(t("search.empty", { q: input.value.trim() }))}</div>` : "";
      box.hidden = !input.value.trim();
      input.setAttribute("aria-expanded", String(!box.hidden));
      input.removeAttribute("aria-activedescendant");
      if (!box.hidden) position();
      return;
    }
    box.innerHTML = results
      .map((e, i) => `<div class="sr-item ${i === sel ? "sel" : ""}" role="option" id="sr-${i}" aria-selected="${i === sel}" data-i="${i}">
        <span class="sr-ic">${e.kind === "state" ? icon("terrain", "🗺️", { size: 16 }) : e.kind === "county" ? icon("l-altitude", "⛰️", { size: 16 }) : icon("pop", "🏙️", { size: 16 })}</span>
        <span class="sr-main"><b>${esc(e.label)}${e.alt ? ` <span class="sr-alt">${esc(t("search.alsoKnownAs", { name: e.alt }))}</span>` : ""}</b><span class="sr-sub">${esc(e.sub)}</span></span>
        <span class="sr-pop">${e.pop ? popShort(e.pop) : ""}</span></div>`)
      .join("");
    box.hidden = false;
    input.setAttribute("aria-expanded", "true");
    if (sel >= 0) input.setAttribute("aria-activedescendant", `sr-${sel}`);
    else input.removeAttribute("aria-activedescendant");
    position();
  }

  function choose(i) {
    const e = results[i];
    if (!e) return;
    close();
    input.value = "";
    input.blur();
    opts.onPick(e.kind === "city" ? { kind: "city", city: e.city } : { kind: e.kind, index: e.index });
  }

  function close() {
    box.hidden = true;
    results = [];
    sel = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  }

  input.addEventListener("focus", loadCounties);
  input.addEventListener("input", () => {
    loadCounties();
    results = query(input.value);
    sel = results.length ? 0 : -1;
    render();
  });
  input.addEventListener("focus", () => {
    if (input.value.trim()) {
      results = query(input.value);
      sel = results.length ? 0 : -1;
      render();
    }
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!results.length) return;
      sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + results.length) % results.length;
      render();
      box.querySelector(".sel")?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (results.length) choose(Math.max(0, sel));
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      if (!box.hidden && input.value) { input.value = ""; close(); }
      else { close(); input.blur(); }
    }
  });
  input.addEventListener("blur", () => setTimeout(() => {
    if (document.activeElement !== input) close();
  }, 150));
  box.addEventListener("pointerdown", (e) => e.preventDefault()); // keep focus in the input
  box.addEventListener("click", (e) => {
    const it = e.target.closest(".sr-item");
    if (it) choose(+it.dataset.i);
  });
  box.addEventListener("pointermove", (e) => {
    const it = e.target.closest(".sr-item");
    if (it && +it.dataset.i !== sel) {
      sel = +it.dataset.i;
      box.querySelectorAll(".sr-item").forEach((x, i) => {
        x.classList.toggle("sel", i === sel);
        x.setAttribute("aria-selected", String(i === sel));
      });
    }
  });
  window.addEventListener("resize", () => !box.hidden && position());

  return {
    focus() {
      input.focus();
      input.select();
    },
    close() {
      close();
      input.blur();
    },
    query,
    get isOpen() { return document.activeElement === input || !box.hidden; },
  };
}
