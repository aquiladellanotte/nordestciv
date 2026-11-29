// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it (FAF values are model estimates; bases have no published headcount; the
// trade arc is a drawing aid; curated landmarks are an editorial pick).
import { esc, compact, dec, int, pct } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n, d = 1) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return `$${(n / 1e12).toFixed(2)} trillion`;
  if (a >= 1e9) return `$${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)} billion`;
  if (a >= 1e6) return `$${(n / 1e6).toFixed(1)} million`;
  return `$${int(n)}`;
}

const HUB_NAME = { L: "Large hub", M: "Medium hub", S: "Small hub", N: "Nonhub primary airport" };

// Where a figure comes from, as the data file says it (vintage, sources.json title, licence), never a fixed name.
const srcTitle = (m, id) => m.sources?.find((s) => s.id === id)?.title || id;
const firstSentence = (t) => (String(t || "").match(/^.*?[.;](?=\s|$)/) || [String(t || "")])[0];
const sourceLine = (txt) => (txt ? muted(`Source: ${esc(txt)}`) : "");
const odbl = (d) => (d?.license ? " · © OpenStreetMap contributors, ODbL" : "");
const PORT_TYPE = { coastal: "Coastal port", great_lakes: "Great Lakes port", inland: "Inland river port" };

export const tips = {
  port(p, m) {
    const yr = p.year ?? "";
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(`${esc(PORT_TYPE[p.type] || "Port")}, ${esc(p.state || "")}`)}`,
      // tons in the file's unit: "t" = metric tonnes (this map), none = the original's short tons
      `#${esc(p.rank)} by tonnage · <b>${num(p.tons)}</b> ${p.unit === "t" ? "tonnes" : "short tons"} (${esc(yr)})`,
    ];
    if (p.foreign != null || p.domestic != null) lines.push(`Foreign ${num(p.foreign)} · domestic ${num(p.domestic)}`);
    if (p.imports != null || p.exports != null) lines.push(`Imports ${num(p.imports)} · exports ${num(p.exports)}`);
    const inf = m.data.infrastructure;
    if (inf?.rules?.ports) lines.push(muted(esc(firstSentence(inf.rules.ports))));
    lines.push(sourceLine(inf?.vintage?.ports));
    return lines.join("<br>");
  },
  airport(a, m) {
    const inf = m.data.infrastructure;
    const lines = [`<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc([a.city, a.state].filter(Boolean).join(", ")))}`];
    // hub class: the file's own labels; without one, the file's note (no traffic data), never "all-cargo"
    if (a.hub) lines.push(esc(inf?.hubs?.[a.hub] || HUB_NAME[a.hub] || a.hub));
    if (a.passengers != null) lines.push(`<b>${num(a.passengers)}</b> passengers in ${esc(a.year)} (arrivals and departures)`);
    if (a.note) lines.push(esc(a.note));
    if (a.enplanements != null) {
      let ch = "";
      if (a.enplanements_prev > 0) {
        const r = a.enplanements / a.enplanements_prev - 1;
        ch = ` (${sign(r)}${dec(Math.abs(r * 100), 1)}% on ${a.year - 1})`;
      }
      lines.push(`<b>${num(a.enplanements)}</b> boardings in ${esc(a.year)}${ch}`);
    }
    if (a.cargo_lbs != null) lines.push(`All-cargo landed weight ${num(a.cargo_lbs)} lb`);
    lines.push(sourceLine(inf?.vintage?.airports || "FAA CY enplanements and all-cargo data"));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "Defense site";
    const tier = { major: "Major installation", base: "Base", site: "Site" }[f.tier] || "";
    const status = { act: "", semi: " · semi-active", care: " · caretaker status" }[f.status] ?? "";
    const lines = [
      `<b>${esc(f.name)}</b> ${muted(esc(f.state || ""))}`,
      `${esc(name)}${f.joint ? " · joint base" : ""} · ${esc(tier)}${esc(status)}`,
    ];
    if (f.area_km2 != null) lines.push(`Boundary ${int(f.area_km2)} km²`);
    lines.push(muted("DoD MIRTA. Sized by boundary area: no per-base headcount is published."));
    return lines.join("<br>");
  },
  range(r, m) {
    const comp = m.data.military?.components?.find((c) => c.id === r.component);
    return [
      `<b>${esc(r.name)}</b> ${muted(esc(r.state || ""))}`,
      `Restricted ground · ${esc(comp?.name || "")} · ${int(r.area_km2)} km²`,
      muted("One of the 30 largest DoD boundaries (MIRTA), drawn on the hexes it covers."),
    ].join("<br>");
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || "Wonder";
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc([x.state].filter(Boolean).join("")))}`];
    const vint = m.data.wonders?.vintage;
    if (rule?.sources) {
      // This map's rules (wonders.json rules[].sources): the figures each rule ranks by, its text and its source.
      const nm = { unesco: "UNESCO World Heritage site", park: mt.unit_type || "Park", university: "University", landmark: "Cultural property" }[x.rule] || k;
      lines.push(`${esc(nm)} · #${esc(x.rank)} under its rule`);
      if (x.rule === "unesco") {
        if (mt.year != null) lines.push(`Inscribed ${esc(mt.year)}`);
        if (mt.criteria?.length) lines.push(`Criteria ${esc(mt.criteria.join(", "))}${mt.components ? ` · ${int(mt.components_inside)} of ${int(mt.components)} components in the two regions` : ""}`);
        if (mt.placed_at_name && mt.placed_at_name !== x.name) lines.push(muted(`Drawn at ${esc(mt.placed_at_name)}`));
      } else if (x.rule === "park") {
        if (mt.area_km2 != null) lines.push(`<b>${int(mt.area_km2)} km²</b> by decree${mt.hexes ? ` · ${int(mt.hexes)} hexes in the two regions` : ""}`);
      } else if (x.rule === "university") {
        if (mt.enrolled != null) lines.push(`<b>${int(mt.enrolled)}</b> students enrolled (${esc(mt.year || "")})${mt.type ? ` · ${esc(mt.type)}` : ""}`);
      } else if (x.rule === "landmark") {
        if (mt.sitelinks != null) lines.push(`${int(mt.sitelinks)} Wikimedia pages (sitelinks)${mt.types?.length ? ` · ${esc(mt.types.join(", "))}` : ""}`);
      }
      if (rule.text) lines.push(muted(`Rule: ${esc(firstSentence(rule.text))}`));
      const v = vint && typeof vint === "object" ? vint[{ unesco: "unesco", park: "parks", university: "universities", landmark: "landmarks" }[x.rule]] : vint;
      lines.push(sourceLine([srcTitle(m, x.source), v].filter(Boolean).join(" · ")));
      return lines.join("<br>");
    }
    if (x.kind === "university") {
      lines.push(`${esc(k)} · #${esc(x.rank)} by research spending`);
      if (mt.rd_usd != null) lines.push(`R&amp;D ${usd(mt.rd_usd)} (FY${esc(mt.year)})${mt.federal_usd != null ? `, ${pct(mt.federal_usd / mt.rd_usd, 0)} federal` : ""}`);
      if (mt.enrollment != null) lines.push(`${int(mt.enrollment)} students (12-month headcount, ${esc(mt.enrollment_year)})`);
    } else if (x.curated) {
      lines.push(`${esc(k)} · hand-picked (curated, not ranked by data)`);
      if (mt.visits != null) lines.push(`${num(mt.visits)} recreation visits (${esc(mt.year)})`);
      if (mt.designated) lines.push(`National Historic Landmark since ${esc(mt.designated)}`);
    } else {
      lines.push(`${esc(k)} · #${esc(x.rank)} by visits${mt.unit_type ? ` among ${esc(mt.unit_type === "National Park" ? "National Parks" : "other park units")}` : ""}`);
      if (mt.visits != null) lines.push(`<b>${num(mt.visits)}</b> recreation visits (${esc(mt.year)})${mt.visits_of ? ` ${muted(`(${esc(mt.visits_of)})`)}` : ""}`);
      if (mt.area_km2 != null) lines.push(`${int(mt.area_km2)} km²`);
    }
    if (rule?.text) lines.push(muted(esc(rule.text)));
    return lines.join("<br>");
  },
  // A motorway or main-line link: its route name and the layer's source (infrastructure.json).
  link(it, m) {
    const inf = m.data.infrastructure || {};
    const road = it.kind === "road";
    const cls = road ? inf.road_classes?.[it.cls]?.name : inf.rail_tiers?.[it.cls]?.name;
    return [
      `<b>${esc(road ? it.name || cls || "Road" : cls || "Rail line")}</b>${road && it.name && cls ? ` ${muted(esc(cls))}` : ""}`,
      sourceLine(`${(road ? inf.vintage?.roads : inf.vintage?.rail) || ""}${odbl(inf)}`),
    ].join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const t = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const modes = Object.entries(r.modes || {}).filter(([, v]) => v >= 0.05).sort((p, q) => q[1] - p[1])
      .map(([k, v]) => `${esc(MODE_STYLE[k]?.label || k)} ${Math.round(v * 100)}%`).join(" · ");
    const com = t.commodities?.[r.top_commodity];
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`trade route #${esc(r.rank)}`)}`,
      `<b>${usd(r.value_musd * 1e6)}</b> of freight a year, ${num(r.tons_k * 1e3)} short tons (FAF ${esc(t.year ?? "")} estimate)`,
    ];
    if (modes) lines.push(modes);
    if (com) lines.push(`Top commodity: ${esc(com)}`);
    lines.push(muted("Both directions summed. Drawn as an arc between each zone's largest city: FAF records where freight starts and ends, not its route."));
    return lines.join("<br>");
  },
};
