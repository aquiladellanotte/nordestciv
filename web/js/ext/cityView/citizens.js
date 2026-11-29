// City View "Citizens" rows: the city's people as rows of small figures (citizens.json).
//
//   citizensHtml(m, data) → HTML      the rows (placeholders for the figure canvases)
//   mountCitizens(host, m, data)       paints the figures and wires the hover / focus read-out
//
// Version 1 has one row, residents by age (Istat, decided with Filippo); the file's other rows are null and are not
// shown. The row: N figures (from the file), a caption ("ogni figura ≈ 61 mila residenti"), a read-out line that a
// hovered or focused figure fills ("1 residente su 7 a Venezia ha meno di 18 anni (Nord-Est: 1 su 6)"), and a thin
// bar with the Nord-Est's mix for comparison (citizens.json `national` = the two regions together). Texts are in
// strings.js (cityView.citizens); category names come from the file (`groups`).
import { dec, esc, pct } from "../../format.js";
import { t, STRINGS } from "../../strings.js";
import { compact } from "./fmt.js";
import { CATEGORY_COLOR, figureCanvas, loadPainter } from "./figures.js";

// The rows this version shows (citizens.json rows that have a source), in display order.
const ROWS = [{ id: "age", n: null }];

const has = (key) => {
  let v = STRINGS;
  for (const p of key.split(".")) v = v?.[p];
  return v != null;
};
const rowText = (rowId, what) => t(`cityView.citizens.rows.${rowId}.${what}`);
// The short legend label of a category (strings), else the file's own label.
const shortOf = (rowId, key, label) => (has(`cityView.citizens.rows.${rowId}.short.${key}`) ? rowText(rowId, `short.${key}`) : label?.[rowId]?.[key] || key);

/** Largest-remainder rounding of counts into n figures (the pipeline's method, for rows without figures). */
export function largestRemainder(counts, keys, n) {
  const tot = keys.reduce((a, k) => a + (counts[k] || 0), 0);
  if (!(tot > 0)) return null;
  const raw = keys.map((k) => ((counts[k] || 0) / tot) * n);
  const out = raw.map(Math.floor);
  const left = n - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, j) => [v - Math.floor(v), j]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = 0; k < left; k++) out[order[k][1]]++;
  return Object.fromEntries(keys.map((k, j) => [k, out[j]]));
}

/** A share as "1 su 7", "3 su 10" …: {form (a key of cityView.citizens.oneIn), n, plural}. */
export function oneIn(share) {
  if (share == null || !Number.isFinite(share)) return null;
  if (share <= 0) return { form: "none", n: 0, plural: false };
  if (share < 0.001) return { form: "few", n: 1000, plural: false };
  if (share >= 0.3) {
    const k = Math.round(share * 10);
    return k >= 10 ? { form: "all", n: 10, plural: true } : { form: "tenths", n: k, plural: k !== 1 };
  }
  return { form: "one", n: Math.round(1 / share), plural: false };
}

function sentence(rowId, key, share, natShare, cityName) {
  const a = oneIn(share);
  if (!a) return "";
  const nat = oneIn(natShare);
  const who = t(`cityView.citizens.rows.${rowId}.oneIn.${a.form}`, { n: a.n });
  const what = has(`cityView.citizens.rows.${rowId}.phrase.${key}`)
    ? t(`cityView.citizens.rows.${rowId}.phrase.${key}`, { n: a.plural ? 2 : 1 }) : "";
  const s = t(nat ? "cityView.citizens.sentenceNation" : "cityView.citizens.sentence", {
    who, city: cityName, what, nation: nat ? t(`cityView.citizens.oneInShort.${nat.form}`, { n: nat.n }) : "",
  });
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function rowModel(rowDef, row, nat, groups, figuresN) {
  const keys = (groups[rowDef.id] || []).map((g) => g.key);
  const n = figuresN[rowDef.id] ?? rowDef.n ?? 10;
  const figs = row.figures || largestRemainder(row.counts || {}, keys, n);
  return { keys, n, figs };
}

// Specialists by row/key from the file (ratios from unrounded shares).
function specMap(city) {
  const m = new Map();
  for (const s of city?.specialists || []) m.set(`${s.row}|${s.key}`, s);
  return m;
}

/** The Citizens rows. data = citizens.json (or null / undefined while loading). */
export function citizensHtml(m, data) {
  const c = m.city;
  if (data === undefined) return `<p class="muted cv-note">${esc(t("cityView.citizens.loading"))}</p>`;
  if (!data || !data.cities) return `<p class="muted cv-note">${esc(t("cityView.citizens.missing"))}</p>`;
  const row0 = data.cities[c.id];
  if (!row0) return `<p class="muted cv-note">${esc(t("cityView.citizens.noCity", { name: c.name }))}</p>`;
  const nat = data.national || {};
  const groups = data.groups || {};
  const specs = specMap(row0);
  const label = Object.fromEntries(Object.entries(groups).map(([r, gs]) => [r, Object.fromEntries(gs.map((g) => [g.key, g.label]))]));

  // The "standout citizens" call-out: the strongest specialist category of a shown row, if any.
  const top = (row0.specialists || []).find((s) => s.ratio >= (data.rule?.specialist_high ?? 1.5) && ROWS.some((r) => r.id === s.row));
  const great = top ? `<div class="cv-great" style="--fc:${esc(CATEGORY_COLOR[top.row]?.[top.key] || "#c9a45c")}">
      <span class="cv-great-fig" data-great="${esc(top.row)}|${esc(top.key)}" aria-hidden="true"></span>
      <div><small>${esc(t("cityView.citizens.standout"))}</small><b>${esc(label[top.row]?.[top.key] || top.key)}</b>
      <span>${esc(t("cityView.citizens.standoutText", { share: pct(top.share, 1), nation: pct(top.national, 1), ratio: dec(top.ratio, 1) }))}</span></div></div>` : "";

  const rows = ROWS.map((rd) => {
    const row = row0[rd.id];
    // A row with no source (null) is left out, with no empty frame.
    if (!row) return "";
    const title = rowText(rd.id, "title");
    const head = `<div class="cv-cz-h"><b>${esc(title)}</b><span>${esc(rowText(rd.id, "sub"))}</span></div>`;
    const { keys, n, figs } = rowModel(rd, row, nat[rd.id], groups, data.figures || {});
    if (!figs) return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}<p class="muted cv-note">${esc(t("cityView.citizens.noCounts"))}</p></div>`;
    const per = row.total / n;
    const cells = [];
    for (const k of keys) {
      for (let j = 0; j < (figs[k] || 0); j++) {
        const sp = specs.get(`${rd.id}|${k}`);
        const mark = sp ? (sp.ratio >= 1 ? "up" : "down") : "";
        // One tab stop per category (its first figure), not one per figure.
        cells.push(`<span class="cv-fig${mark ? ` ${mark}` : ""}" tabindex="${j ? -1 : 0}" role="img" data-k="${esc(k)}" aria-label="${esc(label[rd.id]?.[k] || k)}"></span>`);
      }
    }
    // Legend: every category, with its share, the Nord-Est's share and a chevron for specialists. Categories that
    // round to no figure are still listed (greyed), so nothing silently disappears.
    const legend = keys.map((k) => {
      const sh = row.shares?.[k], ns = nat[rd.id]?.shares?.[k];
      const sp = specs.get(`${rd.id}|${k}`);
      const chev = sp ? `<em class="${sp.ratio >= 1 ? "up" : "down"}" title="${esc(t("cityView.citizens.ratioTip", { ratio: dec(sp.ratio, 1) }))}">${sp.ratio >= 1 ? "▲" : "▼"}</em>` : "";
      const tip = t(ns != null ? "cityView.citizens.legendTipNation" : "cityView.citizens.legendTip", {
        label: label[rd.id]?.[k] || k, share: sh != null ? pct(sh, 1) : "–", nation: ns != null ? pct(ns, 1) : "",
      }) + (figs[k] ? "" : t("cityView.citizens.noFigure"));
      return `<span class="cv-cz-k${figs[k] ? "" : " zero"}" data-k="${esc(k)}" title="${esc(tip)}"><i style="background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}"></i>${esc(shortOf(rd.id, k, label))} <small>${sh != null ? pct(sh, 0) : "–"}</small>${chev}</span>`;
    }).join("");
    // The Nord-Est's mix (shares), aligned with the figures' order.
    const natBar = nat[rd.id]?.shares ? `<div class="cv-cz-us" title="${esc(t("cityView.citizens.nationBarTip"))}"><span>${esc(t("cityView.citizens.nationBar"))}</span><div>${keys.map((k) => {
      const s = nat[rd.id].shares[k] || 0;
      return s > 0 ? `<i style="flex:${s};background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}" title="${esc(t("cityView.citizens.nationShareTip", { label: shortOf(rd.id, k, label), share: pct(s, 1) }))}"></i>` : "";
    }).join("")}</div></div>` : "";
    const cap = t("cityView.citizens.caption", { per: compact(per), total: compact(row.total) });
    const groupLabel = t("cityView.citizens.groupAria", {
      title, list: keys.filter((k) => figs[k]).map((k) => t("cityView.citizens.groupItem", { k: figs[k], n, label: label[rd.id]?.[k] || k })).join(", "),
    });
    return `<div class="cv-cz-row" data-row="${rd.id}" style="--n:${n}">${head}
      <div class="cv-figs" role="group" aria-label="${esc(groupLabel)}">${cells.join("")}</div>
      ${natBar}
      <div class="cv-cz-out" aria-live="polite" data-default="${esc(cap)}">${esc(cap)}</div>
      <div class="cv-cz-legend">${legend}</div>
    </div>`;
  }).join("");

  return `
    ${great}
    <div class="cv-cz">${rows}</div>
    <p class="cv-note">${esc(t("cityView.citizens.note", { vintage: data.vintage || "" }))}</p>`;
}

/** Paint the figure canvases and wire the read-outs. */
export function mountCitizens(host, m, data) {
  if (!host || !data?.cities?.[m.city.id]) return;
  const row0 = data.cities[m.city.id];
  const nat = data.national || {};
  const dpr = Math.min(3, Math.max(1, Math.round((devicePixelRatio || 1) * 2) / 2));
  const paintAll = () => {
    host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
      const rid = rowEl.dataset.row;
      rowEl.querySelectorAll(".cv-fig").forEach((el) => {
        const src = figureCanvas(rid, el.dataset.k, 36, dpr);
        const cv = document.createElement("canvas");
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext("2d").drawImage(src, 0, 0);
        el.replaceChildren(cv);
      });
    });
    const g = host.querySelector("[data-great]");
    if (g) {
      const [rid, k] = g.dataset.great.split("|");
      const src = figureCanvas(rid, k, 36, dpr);
      const cv = document.createElement("canvas");
      cv.width = src.width;
      cv.height = src.height;
      cv.getContext("2d").drawImage(src, 0, 0);
      g.replaceChildren(cv);
    }
  };
  paintAll();
  // Once the citizen painter (render/art/people.js) loads, repaint the figures.
  loadPainter().then(() => { if (host.isConnected) paintAll(); });

  host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
    const rid = rowEl.dataset.row;
    const row = row0[rid];
    const out = rowEl.querySelector(".cv-cz-out");
    if (!row || !out) return;
    const show = (k) => {
      rowEl.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("lit", el.dataset.k === k));
      rowEl.classList.toggle("focus", !!k);
      if (!k) {
        out.textContent = out.dataset.default;
        out.classList.remove("on");
        return;
      }
      const sh = row.shares?.[k], ns = nat[rid]?.shares?.[k];
      const parts = [t("cityView.citizens.here", { share: sh != null ? pct(sh, 1) : "–" })];
      if (ns != null) parts.push(t("cityView.citizens.inNation", { share: pct(ns, 1) }));
      if (row.counts?.[k] != null) parts.push(t("cityView.citizens.people", { n: compact(row.counts[k]) }));
      out.innerHTML = `${esc(sentence(rid, k, sh, ns, m.city.name))}<small>${esc(parts.join(" · "))}</small>`;
      out.classList.add("on");
    };
    let pinned = null;
    rowEl.addEventListener("pointerover", (e) => {
      const el = e.target.closest("[data-k]");
      if (el && rowEl.contains(el)) show(el.dataset.k);
    });
    rowEl.addEventListener("pointerleave", () => show(pinned));
    rowEl.addEventListener("focusin", (e) => {
      const el = e.target.closest("[data-k]");
      if (el) show(el.dataset.k);
    });
    rowEl.addEventListener("focusout", () => show(pinned));
    // A tap pins the category (phones have no hover); another tap on it lets go.
    rowEl.addEventListener("click", (e) => {
      const el = e.target.closest("[data-k]");
      if (!el) return;
      pinned = pinned === el.dataset.k ? null : el.dataset.k;
      show(pinned);
    });
  });
}
