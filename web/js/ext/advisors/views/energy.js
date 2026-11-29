// Energy & Resources advisor: the mapped power plants (resources.json).
// (fork) This map's resources are power plants only: plants of 10 MW or more whose capacity is written in
// OpenStreetMap. The original's mines and oil & gas plays, and its US threshold notes, are gone.
import { esc, fin, T } from "../core/util.js";
import { fmtValue, mw, int, pct } from "../core/fmt.js";
import { barList, shareBar, stackedBars, sizeLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, chips, sourcesHtml } from "../core/view.js";
import { frameBox, focusPoint } from "../core/frame.js";
import { glyph } from "../../../ui/icon.js";

const GROUPS = [
  { id: "water", label: T("energy.groupHydro"), types: ["hydro", "pumped_storage"] },
  { id: "thermal", label: T("energy.groupThermal"), types: ["nuclear", "coal_plant", "gas_plant", "oil_plant", "waste", "biomass", "geothermal"] },
  { id: "renew", label: T("energy.groupRenew"), types: ["wind", "solar", "battery"] },
];

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const res = app.data.resources;
  if (!res) {
    el.innerHTML = `<p class="adv-empty pad">${esc(T("energy.noFile"))}</p>`;
    return {};
  }
  const types = res.types;
  const typeById = new Map(types.map((t) => [t.id, t]));
  const items = res.items.map((it, i) => ({ ...it, idx: i, key: String(i) }));
  const nat = res.summary?.national || {};
  const isMW = (t) => typeById.get(t)?.unit === "MW";
  const mwTypes = types.filter((t) => t.unit === "MW");
  const states = app.data.states || [];
  const stateIdx = new Map(states.map((s, i) => [s.abbr, i]));
  // Draw groups in GROUPS order, plus any type the groups do not list.
  const listed = new Set(GROUPS.flatMap((g) => g.types));
  const groups = GROUPS.map((g) => ({ ...g, types: g.types.filter((t) => typeById.has(t)) })).filter((g) => g.types.length);
  const extra = types.filter((t) => !listed.has(t.id)).map((t) => t.id);
  if (extra.length) groups.push({ id: "other", label: T("energy.groupOther"), types: extra });

  const st = { on: new Set(types.map((t) => t.id)), min: 0, state: null };
  ctx.setShowResources(true);

  // --- headline -------------------------------------------------------------------------------------------------
  const totalMW = mwTypes.reduce((a, t) => a + (nat[t.id]?.value || 0), 0);
  const sites = mwTypes.reduce((a, t) => a + (nat[t.id]?.count || 0), 0);
  const top = el.appendChild(document.createElement("div"));
  const cov = res.coverage || {};
  const hydro = (nat.hydro?.value || 0) + (nat.pumped_storage?.value || 0);
  top.innerHTML = tiles([
    { label: T("energy.tileMapped"), value: mw(totalMW), sub: T("energy.plants", { n: sites }) },
    { label: T("energy.tileHydro"), value: totalMW ? pct(hydro / totalMW, 0) : "–", sub: T("energy.tileHydroSub") },
    { label: T("energy.tileOsm"), value: fin(cov.plants) ? int(cov.plants) : "–", sub: fin(cov.with_capacity) ? T("energy.tileOsmSub", { n: cov.with_capacity }) : "" },
  ]) + `<p class="adv-callout">${esc(res.summary?.note || T("energy.calloutFallback"))}</p>`;

  // --- national mix ---------------------------------------------------------------------------------------------
  const mixBody = section(el, { title: T("energy.mixTitle"), kicker: T("energy.mixKicker"), note: T("energy.mixNoteHtml", { coverage: fin(cov.plants) && fin(cov.mapped) ? T("energy.mixCoverage", { mapped: cov.mapped, plants: cov.plants }) : "" }) });
  const mixParts = mwTypes.map((t) => ({ key: t.id, label: t.name, value: nat[t.id]?.value || 0, color: t.color, text: mw(nat[t.id]?.value), icon: glyph(t, 14) })).sort((a, b) => b.value - a.value);
  const mixHover = (p) => {
    if (!p) { link.hover(null); bubbles.setSelected(null); return; }
    const set = new Set(visible().filter((it) => it.type === p.key).map((it) => it.idx));
    link.hover({ resources: set, dimOthers: true });
    bubbles.setSelected(new Set(visible().filter((it) => it.type === p.key).map((it) => it.key)));
  };
  const solo = (typeId) => {
    const only = st.on.size === 1 && st.on.has(typeId);
    st.on = only ? new Set(types.map((t) => t.id)) : new Set([typeId]);
    typeChips.set(st.on);
    apply();
  };
  shareBar(mixBody, { parts: mixParts, legend: false, onHover: mixHover, onClick: (p) => solo(p.key) });
  const mixBars = barList(mixBody, {
    rows: mixParts.map((p) => ({ ...p, sub: T("energy.plants", { n: nat[p.key]?.count || 0 }) })),
    onHover: mixHover, onClick: (p) => solo(p.key), ariaLabel: T("energy.mixAria"),
  });

  // --- filters --------------------------------------------------------------------------------------------------
  const fBody = section(el, { title: T("energy.filterTitle"), note: esc(T("energy.filterNote")) });
  const typeChips = chips(fBody, {
    label: T("energy.typesAria"),
    items: groups.flatMap((g) => g.types.map((t) => {
      const ty = typeById.get(t);
      return { key: t, label: ty.name, color: ty.color, icon: glyph(ty, 13), count: nat[t]?.count ?? null };
    })),
    onChange: (on) => { st.on = on; apply(); },
  });
  const quick = document.createElement("div");
  quick.className = "adv-row";
  quick.innerHTML = groups.map((g) => `<button type="button" class="adv-mini" data-g="${g.id}">${esc(g.label)}</button>`).join("") +
    `<button type="button" class="adv-mini" data-g="all">${esc(T("energy.all"))}</button><button type="button" class="adv-mini" data-g="none">${esc(T("energy.none"))}</button>`;
  fBody.appendChild(quick);
  quick.addEventListener("click", (e) => {
    const g = e.target.closest("[data-g]")?.dataset.g;
    if (!g) return;
    st.on = g === "all" ? new Set(types.map((t) => t.id)) : g === "none" ? new Set() : new Set(groups.find((x) => x.id === g).types);
    typeChips.set(st.on);
    apply();
  });
  const slider = document.createElement("div");
  slider.className = "adv-slider";
  // slider range up to the largest mapped plant, in 10 MW steps
  const maxMW = Math.max(100, Math.ceil(Math.max(0, ...items.filter((it) => isMW(it.type) && fin(it.value)).map((it) => it.value)) / 100) * 100);
  slider.innerHTML = `<label><span>${esc(T("energy.minSize"))}</span><input type="range" min="0" max="${maxMW}" step="10" value="0" aria-label="${esc(T("energy.minAria"))}"><b>${esc(T("energy.anySize"))}</b></label>`;
  fBody.appendChild(slider);
  const range = slider.querySelector("input");
  range.addEventListener("input", () => {
    st.min = +range.value;
    slider.querySelector("b").textContent = st.min ? T("kit.atLeast", { v: mw(st.min) }) : T("energy.anySize");
    apply();
  });
  const stateChip = document.createElement("div");
  stateChip.className = "adv-row adv-filterbar";
  fBody.appendChild(stateChip);
  stateChip.addEventListener("click", (e) => { if (e.target.closest("[data-clear-state]")) setState(null); });
  const legendBox = document.createElement("div");
  fBody.appendChild(legendBox);

  // --- top sites ------------------------------------------------------------------------------------------------
  const tBody = section(el, { title: T("energy.plantsTitle"), note: esc(T("energy.plantsNote")) });
  const sizeSort = (r) => (isMW(r.type) && fin(r.value) ? r.value : null);
  const table = createTable(tBody, {
    caption: T("energy.plantsCaption"),
    search: T("energy.plantsSearch"),
    searchText: (r) => `${r.name} ${r.state || ""} ${r.detail || ""} ${typeById.get(r.type)?.name || ""}`,
    rank: true,
    columns: [
      { key: "name", label: T("energy.colPlant"), align: "l", width: "minmax(0,1.7fr)", value: (r) => r.name, html: (r) => `<span class="ic">${glyph(typeById.get(r.type), 13)}</span>${esc(r.name)}` },
      { key: "type", label: T("energy.colType"), align: "l", width: "minmax(0,1fr)", value: (r) => typeById.get(r.type)?.name, text: (r) => typeById.get(r.type)?.name || r.type },
      { key: "state", label: T("energy.colProvince"), title: T("kit.sortBy", { label: T("energy.colProvinceTitle").toLowerCase() }), align: "l", width: "50px", value: (r) => r.state, text: (r) => r.state || "–" },
      { key: "value", label: T("energy.colSize"), width: "minmax(0,.95fr)", value: sizeSort, text: (r) => sizeText(r), title: T("energy.sortSize") },
    ],
    rows: [],
    sort: { key: "value", dir: "desc" },
    maxHeight: 300,
    onHover: (r) => {
      link.hover(r ? { resources: new Set([r.idx]), dimOthers: true, label: r.name } : null);
      bubbles.setHot(r ? r.key : null);
    },
    onClick: (r) => flyTo(r),
  });
  function sizeText(r) {
    const t = typeById.get(r.type);
    if (!fin(r.value)) return "–";
    if (t?.unit === "MW") return mw(r.value);
    return `${fmtValue("float", r.value)} ${t?.unit || ""}`.trim();
  }
  function flyTo(r) {
    focusPoint(app, r.x, r.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.2)));
  }

  // --- per province ---------------------------------------------------------------------------------------------
  const sBody = section(el, { title: T("energy.byProvTitle"), note: esc(T("energy.byProvNote")) });
  const stateRows = states
    .map((s, i) => ({ key: s.abbr, label: s.name, idx: i, parts: s.energy?.by_type || {}, total: s.energy?.total || 0, text: mw(s.energy?.total) }))
    .filter((r) => r.total > 0)
    .sort((a, b) => b.total - a.total);
  const stacks = stackedBars(sBody, {
    rows: stateRows, keys: mwTypes.map((t) => ({ key: t.id, label: t.name, color: t.color })), fmt: (v) => mw(v),
    ariaLabel: T("energy.byProvAria"),
    onHover: (x) => {
      if (!x) return link.hover(null);
      const sIdx = x.row.idx;
      const set = x.part ? new Set(items.filter((it) => it.state === x.row.key && it.type === x.part).map((it) => it.idx)) : undefined;
      link.hover({ states: new Set([sIdx]), resources: set, dimOthers: true, label: x.part ? `${x.row.label}: ${typeById.get(x.part)?.name || x.part}` : x.row.label });
    },
    onClick: (x) => setState(st.state === x.row.key ? null : x.row.key, true),
  });
  const noPower = states.filter((s) => !(s.energy?.total > 0)).map((s) => s.abbr);
  if (noPower.length) sBody.insertAdjacentHTML("beforeend", `<p class="adv-note">${esc(T("energy.noPlant", { list: noPower.join(", ") }))}</p>`);

  // --- explainer ------------------------------------------------------------------------------------------------
  const eBody = section(el, { title: T("energy.symbolsTitle"), note: esc(T("energy.symbolsNote")) });
  eBody.innerHTML = groups.map((g) => `<h4 class="adv-h4">${esc(g.label)}</h4>${g.types.map((t) => {
    const ty = typeById.get(t);
    const s = nat[t] || {};
    const src = data.source(ty.source);
    const total = fin(s.value) ? (ty.unit === "MW" ? mw(s.value) : `${fmtValue("float", s.value)} ${ty.unit}`) : "";
    return `<div class="adv-explain" style="--cc:${esc(ty.color)}"><span class="ic">${glyph(ty, 22)}</span><div>
      <b>${esc(ty.name)}</b> <span class="sub">${esc(T("energy.typeMeta", { n: s.count || 0, total: total ? ` · ${total}` : "", unit: ty.unit }))}</span>
      <p>${esc(ty.description)}</p><span class="src">${esc(T("energy.typeSource", { source: src ? `${src.title} (${src.vintage || src.publisher})` : ty.source }))}</span></div></div>`;
  }).join("")}`).join("");

  // Sources and caveats as resources.json gives them (sources, summary and coverage notes, licence: ODbL). The
  // cross-check database (resources.json `crosscheck.source`, JRC) is not a source of the plants shown: it is left
  // out of the list and named in a caveat instead.
  const xc = res.crosscheck || null;
  const xcSrc = xc?.source ? data.source(xc.source) : null;
  el.insertAdjacentHTML("beforeend", sourcesHtml(data, (Array.isArray(res.sources) ? res.sources : ["osm_infrastructure"]).filter((id) => id !== xc?.source), [
    res.summary?.note, res.coverage?.note,
    T("energy.caveatCapacity"),
    T("energy.caveatProvince"),
    xc?.source ? T("energy.crosscheck", { source: xcSrc ? xcSrc.title : xc.source, note: xc.note || "" }) : null,
    res.license,
  ].filter(Boolean).map(esc)));

  // --- map ------------------------------------------------------------------------------------------------------
  const bubbles = ctx.bubbles("sites", {
    rMax: 24,
    tip: (b) => {
      const it = b.it, t = typeById.get(it.type);
      return `<b>${esc(it.name)}</b><br>${esc(t.name)} · <b>${esc(mw(it.value))}</b>${it.state ? ` · ${esc(it.state)}` : ""}${it.detail ? `<br><span class="sub">${esc(it.detail)}</span>` : ""}`;
    },
    onHover: (b) => table.setHot(b ? b.key : null),
    onClick: (b) => { table.setHot(b.key); flyTo(b.it); },
  });

  function visible() {
    return items.filter((it) => st.on.has(it.type) && (!st.min || (isMW(it.type) && fin(it.value) && it.value >= st.min)) && (!st.state || it.state === st.state));
  }

  function setState(abbr, fly = false) {
    st.state = abbr;
    stacks.setSelected(abbr);
    apply();
    if (abbr && fly) {
      const b = app.highlightBounds({ states: new Set([stateIdx.get(abbr)]) });
      if (b) frameBox(app, b, { pad: 30, maxScale: 2.6 });
    }
  }

  function apply() {
    const typesOn = st.min ? new Set([...st.on].filter(isMW)) : st.on;
    const all = typesOn.size === types.length && !st.min;
    ctx.setResourceFilter(all ? null : { types: new Set(typesOn), minValue: st.min || undefined });
    const vis = visible();
    table.setRows(vis);
    const mwVis = vis.filter((it) => isMW(it.type) && fin(it.value));
    const vMax = Math.max(1, ...items.filter((it) => isMW(it.type) && fin(it.value)).map((it) => it.value));
    bubbles.set(mwVis.map((it) => ({ key: it.key, x: it.x, y: it.y, value: it.value, color: typeById.get(it.type).color, it })), { vMax });
    const sIdx = st.state ? stateIdx.get(st.state) : null;
    link.base({ dimOthers: true, states: sIdx != null ? new Set([sIdx]) : undefined });
    stateChip.innerHTML = st.state
      ? `<span class="adv-fchip">${T("energy.provinceChipHtml", { name: states[sIdx]?.name || st.state, n: vis.length })}<button type="button" data-clear-state aria-label="${esc(T("energy.clearProvince"))}">✕</button></span>`
      : "";
    const r = (v) => 24 * Math.sqrt(v / vMax);
    legendBox.innerHTML = sizeLegend([50, 250, 750].filter((v) => v <= vMax * 1.2), r, (v) => mw(v), T("energy.legendArea"));
    mixBars.setSelected(st.on.size === 1 ? [...st.on][0] : null);
  }
  apply();

  return {
    onMapHover(h) {
      if (h.resource) {
        const it = items[res.items.indexOf(h.resource)];
        if (it) table.setHot(it.key);
      }
    },
    onEscape() {
      if (st.state) { setState(null); return true; }
      return false;
    },
    destroy() {},
  };
}
