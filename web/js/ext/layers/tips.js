// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from, as the data file names it (vintage, sources.json title, licence), and the rule that picked the site. Texts are
// in strings.js (section `layers`); names, rules, classes and notes come from the data files, already in Italian.
// This map has no military or freight-route data, so there are no tooltips for forts, ranges or trade routes.
import { esc, compact, dec, int } from "../../format.js";
import { t, STRINGS } from "../../strings.js";
import { WONDER_KINDS } from "../../render/art/sites.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

// Where a figure comes from, as the data file says it (vintage, sources.json title, licence), never a fixed name.
const srcTitle = (m, id) => m.sources?.find((s) => s.id === id)?.title || id;
const firstSentence = (s) => (String(s || "").match(/^.*?[.;](?=\s|$)/) || [String(s || "")])[0];
const sourceLine = (txt) => (txt ? muted(esc(t("layers.source", { source: txt }))) : "");
const odbl = (d) => (d?.license ? t("tooltip.osm") : "");
// True when strings.js has a text for `key` (looked up without t(), which would warn about a missing one).
const has = (key) => key.split(".").reduce((v, p) => (v == null ? v : v[p]), STRINGS) != null;

export const tips = {
  port(p, m) {
    const inf = m.data.infrastructure;
    const type = has(`layers.portType.${p.type}`) ? t(`layers.portType.${p.type}`) : t("layers.port");
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(esc([type, p.state].filter(Boolean).join(", ")))}`,
      // tonnes in this map (unit "t"); the rank is among the Italian ports of the Eurostat table that year
      t("layers.portRankHtml", { rank: p.rank, tons: num(p.tons), year: String(p.year ?? "") }),
    ];
    if (inf?.rules?.ports) lines.push(muted(esc(t("layers.rule", { rule: firstSentence(inf.rules.ports) }))));
    lines.push(sourceLine(inf?.vintage?.ports));
    return lines.join("<br>");
  },
  airport(a, m) {
    const inf = m.data.infrastructure;
    const lines = [`<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc([a.city, a.state].filter(Boolean).join(", ")))}`];
    // hub class: the file's own labels; without one, the file's note (no traffic data)
    if (a.hub && inf?.hubs?.[a.hub]) lines.push(esc(inf.hubs[a.hub]));
    if (a.passengers != null) lines.push(t("layers.passengersHtml", { n: num(a.passengers), year: String(a.year) }));
    if (a.note) lines.push(esc(a.note));
    if (a.enplanements != null) {
      let ch = "";
      if (a.enplanements_prev > 0) {
        const r = a.enplanements / a.enplanements_prev - 1;
        ch = t("layers.change", { change: `${sign(r)}${dec(Math.abs(r * 100), 1)}%`, year: String(a.year - 1) });
      }
      lines.push(t("layers.departingHtml", { n: num(a.enplanements), year: String(a.year), change: ch }));
    }
    lines.push(sourceLine(inf?.vintage?.airports));
    return lines.join("<br>");
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || t("layers.wonder.kind");
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc(x.state || ""))}`];
    const vint = m.data.wonders?.vintage;
    // This map's rules (wonders.json rules[]): the figures each rule ranks by, its text and its source.
    const nm = x.rule === "park" && mt.unit_type ? mt.unit_type : has(`layers.wonder.rule.${x.rule}`) ? t(`layers.wonder.rule.${x.rule}`) : k;
    lines.push(esc(t("layers.wonder.rank", { name: nm, rank: x.rank })));
    if (x.rule === "unesco") {
      lines.push(esc(mt.year != null ? t("layers.wonder.inscribed", { year: String(mt.year) }) : t("layers.wonder.inscribedNone")));
      if (mt.criteria?.length) {
        const comp = mt.components ? t("layers.wonder.components", { a: mt.components_inside, n: mt.components }) : "";
        lines.push(esc(t("layers.wonder.criteria", { list: mt.criteria.join(", ") }) + (comp ? ` · ${comp}` : "")));
      }
      if (mt.placed_at_name && mt.placed_at_name !== x.name) lines.push(muted(esc(t("layers.wonder.placedAt", { name: mt.placed_at_name }))));
    } else if (x.rule === "park") {
      if (mt.area_km2 != null) {
        lines.push(t("layers.wonder.parkAreaHtml", { area: int(mt.area_km2) }) + (mt.hexes ? ` · ${esc(t("layers.wonder.parkHexes", { n: mt.hexes }))}` : ""));
      }
    } else if (x.rule === "university") {
      if (mt.enrolled != null) lines.push(t("layers.wonder.enrolledHtml", { n: int(mt.enrolled), year: mt.year || "" }) + (mt.type ? ` · ${esc(mt.type)}` : ""));
    } else if (x.rule === "landmark") {
      if (mt.sitelinks != null) lines.push(esc(t("layers.wonder.sitelinks", { n: mt.sitelinks }) + (mt.types?.length ? ` · ${mt.types.join(", ")}` : "")));
    }
    if (rule?.text) lines.push(muted(esc(t("layers.rule", { rule: firstSentence(rule.text) }))));
    const v = vint && typeof vint === "object" ? vint[{ unesco: "unesco", park: "parks", university: "universities", landmark: "landmarks" }[x.rule]] : vint;
    lines.push(sourceLine([srcTitle(m, x.source), v].filter(Boolean).join(" · ")));
    return lines.join("<br>");
  },
  // A motorway or main-line link: its route name and the layer's source (infrastructure.json).
  link(it, m) {
    const inf = m.data.infrastructure || {};
    const road = it.kind === "road";
    const cls = road ? inf.road_classes?.[it.cls]?.name : inf.rail_tiers?.[it.cls]?.name;
    return [
      `<b>${esc(road ? it.name || cls || t("layers.road") : cls || t("layers.railLine"))}</b>${road && it.name && cls ? ` ${muted(esc(cls))}` : ""}`,
      sourceLine(`${(road ? inf.vintage?.roads : inf.vintage?.rail) || ""}${odbl(inf)}`),
    ].join("<br>");
  },
};
