// City View "Districts": the city's real industry specialisation (districts.json, ISTAT ASIA) as strategy-map
// districts. Texts are in strings.js (cityView.districts); names, rules, nicknames and notes come from the file.
//
//   cityDistricts(ddata, id) → [district]   the city's districts, strongest first, each with what the dock and the map
//                                           plaques need ({id, name, short, color, icon, lq, emp, …})
//   badgeOf(ddata, id) → {label, text, color, icon, district} | null | undefined   the city-type badge
//   districtsHtml(m, ddata) → HTML          the section body
//   badgeHtml(m, ddata) → HTML              the header badge
import { dec, esc, pct } from "../../format.js";
import { t, STRINGS } from "../../strings.js";
import { compact } from "./fmt.js";
import { icon } from "../../ui/icon.js";
import { hasIcon } from "../../icons.js";

// Icons the district catalog names (d-*) are not drawn yet; until they are, a near icon from the set stands in.
const FALLBACK = {
  campus: ["y-science", "🎓"], commercial_hub: ["i-finance", "💰"], industrial_zone: ["i-manufacturing", "🏭"],
  harbor: ["i-transportation", "⚓"], theater_square: ["i-arts", "🎭"], entertainment_complex: ["i-accommodation", "🎡"],
  aerodrome: ["i-transportation", "✈️"], aqueduct: ["i-utilities", "💧"], tourist_district: ["i-accommodation", "🏨"],
};
// The short name on a map plaque (strings.js cityView.districts.short), else the catalog's name.
const shortName = (id, c) => (STRINGS.cityView?.districts?.short?.[id] ? t(`cityView.districts.short.${id}`) : c?.name || id);
const area = (ddata) => ddata?.national?.area || t("cityView.districts.areaFallback");

const catCache = new WeakMap();
function catalog(ddata) {
  let m = catCache.get(ddata);
  if (!m) catCache.set(ddata, (m = new Map((ddata?.catalog || []).map((c) => [c.id, c]))));
  return m;
}

export function iconFor(id, cat) {
  if (cat?.icon && hasIcon(cat.icon)) return cat.icon;
  const f = FALLBACK[id]?.[0];
  return f && hasIcon(f) ? f : null;
}

/** The city's districts: districts.json entries, strongest first. */
export function cityDistricts(ddata, id) {
  const cat = catalog(ddata);
  const row = ddata?.cities?.[id] || null;
  return (row?.districts || []).map((d) => {
    const c = cat.get(d.id) || {};
    const spec = d.via === "specialty" && d.sub;
    return {
      ...d, name: c.name || d.id, color: c.color || "#5a6a7a", icon: iconFor(d.id, c), emoji: FALLBACK[d.id]?.[1] || "◆",
      cat: c, subName: d.sub ? c.sub?.[d.sub] || ddata.industries?.[d.sub]?.title || d.sub : null,
      // The map plaque: a speciality-qualified district is labelled by that speciality (its own LQ is the reason).
      short: spec ? c.sub?.[d.sub] || shortName(d.id, c) : shortName(d.id, c),
      mapLq: spec ? d.sub_lq : d.lq,
    };
  });
}

/** The city-type badge; undefined while districts.json is loading, null when there is none. */
export function badgeOf(ddata, id) {
  if (!ddata) return ddata; // undefined (loading) or null (missing)
  const row = ddata.cities?.[id];
  if (!row) return null;
  if (!row.badge) return { label: t("cityView.districts.diversified"), text: t("cityView.districts.diversifiedText"), color: "#6a7484", icon: null, district: null };
  const c = catalog(ddata).get(row.badge.district) || {};
  return { ...row.badge, color: c.color || "#6a7484", icon: iconFor(row.badge.district, c), emoji: FALLBACK[row.badge.district]?.[1] };
}

export function badgeHtml(m, ddata) {
  const b = badgeOf(ddata, m.city.id);
  if (!b) return "";
  return `<span class="cv-type${b.district ? "" : " plain"}" style="--tc:${esc(b.color)}" title="${esc(t("cityView.districts.typeTip", { text: b.text || b.label, vintage: ddata.vintage || String(ddata.year || "") }))}">
    <span class="cv-type-ic">${icon(b.icon, b.emoji || "◆", { size: 13 })}</span>${esc(b.label)}</span>`;
}

const ge = (lb) => (lb ? "≥" : "");

function lqTag(lq, lb, tip) {
  if (lq == null) return "";
  const cls = lq >= 1.25 ? "hi" : lq <= 0.75 ? "lo" : "mid";
  return `<span class="cv-lq ${cls}" title="${esc(tip)}">×${ge(lb)}${dec(lq, 1)}</span>`;
}

function districtCard(d, row, ddata) {
  const c = d.cat || {};
  const lb = !!d.lower_bound;
  const where = area(ddata);
  const supTip = lb ? t("cityView.districts.lowerBound") : "";
  const facts = [];
  if (d.emp != null) {
    facts.push(`<div><span>${esc(t("cityView.districts.jobs"))}</span><b>${ge(lb)}${compact(d.emp)}</b><small>${d.share != null ? esc(t("cityView.districts.ofCity", { share: pct(d.share, 1) })) : ""}</small></div>`);
  }
  if (d.nights_per_resident != null) {
    // (fork) tourist district: nights spent per resident (districts.json tourism; "≥" where members are unpublished)
    facts.push(`<div title="${esc(ddata?.tourism?.note || "")}"><span>${esc(t("cityView.districts.nights"))}</span><b>${d.nights_lower_bound ? "≥" : ""}${dec(d.nights_per_resident, 1)}</b><small>${esc(String(ddata?.tourism?.year || ""))}</small></div>`);
  }
  if (d.strength != null) {
    facts.push(`<div title="${esc(t("cityView.districts.aboveTip", { area: where }))}"><span>${esc(t("cityView.districts.above"))}</span><b>${ge(lb)}${compact(Math.max(0, d.strength))}</b><small>${esc(t("cityView.districts.jobsUnit"))}</small></div>`);
  }
  let spec = "";
  if (d.sub && d.subName) {
    const slb = d.sub_lower_bound ?? !!(row?.top || []).find((x) => x.naics === d.sub)?.lower_bound;
    const subTip = t("cityView.districts.subLqTip", { x: dec(d.sub_lq, 2), area: where }) + (slb ? t("cityView.districts.lowerBound") : "");
    spec = `<p class="cv-dc-sub">${esc(t(d.via === "specialty" ? "cityView.districts.qualifies" : "cityView.districts.strongest"))}: <b>${esc(d.subName)}</b> ${lqTag(d.sub_lq, slb, subTip)}${
      d.sub_emp != null ? ` <small>${esc(t("cityView.districts.subJobs", { n: ge(slb) + compact(d.sub_emp) }))}</small>` : ""}${
      d.via === "specialty" && d.lq != null ? `<br><small>${esc(t("cityView.districts.viaSpecialty", { x: dec(d.lq, 2), area: where }))}</small>` : ""}</p>`;
  }
  const caveat = c.caveat ? `<p class="cv-dc-cav">${esc(c.caveat)}</p>` : "";
  return `<div class="cv-dc" style="--dc:${esc(d.color)}" title="${esc(c.description || "")}${esc(supTip)}">
    <div class="cv-dc-h"><span class="cv-dc-hex">${icon(d.icon, d.emoji, { size: 18 })}</span>
      <div class="cv-dc-t"><b>${esc(d.name)}</b><small>${esc(c.description || "")}</small></div>
      ${d.lq != null ? lqTag(d.lq, lb, t("cityView.districts.lqTip", { x: dec(d.lq, 2), area: where }) + supTip) : ""}</div>
    ${facts.length ? `<div class="cv-dc-f">${facts.join("")}</div>` : ""}
    ${spec}${caveat}
  </div>`;
}

// The code system of districts.json: ATECO 2007 in this fork (ISTAT ASIA), NAICS in the original (BLS QCEW).
const codeName = (ddata) => ((ddata?.sources || []).includes("istat_asia") ? "ATECO" : "NAICS");

function topTable(row, ddata) {
  const top = row?.top || [];
  if (!top.length) return "";
  const max = Math.max(...top.map((x) => x.lq || 0), 1);
  const code = codeName(ddata);
  return `<h4 class="cv-h4">${esc(t("cityView.districts.topTitle"))} <span class="muted">${esc(t("cityView.districts.topBy"))}</span></h4>
  <div class="cv-top" role="table" aria-label="${esc(t("cityView.districts.topTitle"))}" style="--cols:3">
    <div class="cv-top-r cv-top-hd" role="row"><span role="columnheader">${esc(t("cityView.districts.colSector"))}</span><span role="columnheader">${esc(t("cityView.districts.colJobs"))}</span><span role="columnheader" title="${esc(t("cityView.districts.colLqTip", { area: area(ddata) }))}">${esc(t("cityView.districts.colLq"))}</span></div>
    ${top.map((x) => {
      const title = ddata.industries?.[x.naics]?.title || `${code} ${x.naics}`;
      const lb = !!x.lower_bound;
      return `<div class="cv-top-r" role="row" title="${esc(`${title} (${code} ${x.naics})`)}${lb ? esc(t("cityView.districts.lowerBound")) : ""}">
        <span role="cell" class="cv-top-n">${esc(title)}<i style="width:${((Math.log(1 + (x.lq || 0)) / Math.log(1 + max)) * 100).toFixed(1)}%"></i></span>
        <span role="cell">${ge(lb)}${compact(x.emp)}</span>
        <span role="cell"><b>${x.lq != null ? `${ge(lb)}${dec(x.lq, 1)}` : "–"}</b></span></div>`;
    }).join("")}
  </div>`;
}

/** (fork) ISTAT's own specialisation class of the city (districts.json istat_class), shown as a cross-check. */
export function istatClassHtml(row) {
  const c = row?.istat_class;
  if (!c) return "";
  return `<p class="cv-istat" title="${esc(t("cityView.districts.istatTip"))}">${t("cityView.districts.istatClassHtml", { code: c.group || c.class || "", name: c.group_name || c.class_name || "" })}${
    c.class_name ? ` <small>(${esc(c.class_name)})</small>` : ""}</p>`;
}

/** (fork) Nights spent per resident (districts.json cities[id].tourism) with the file's caveats; "" when unknown. */
export function tourismHtml(row, ddata) {
  const tr = row?.tourism, info = ddata?.tourism || {};
  if (!tr || tr.nights_per_resident == null) return "";
  const ge2 = tr.lower_bound ? "≥" : "";
  const flags = Object.values(info.flags || {});
  const members = tr.lower_bound && Array.isArray(tr.members) ? ` · ${t("cityView.districts.tourismMembers", { a: tr.members[0], b: tr.members[1] })}` : "";
  return `<div class="cv-tour"><p>${t("cityView.districts.tourismHtml", { value: ge2 + dec(tr.nights_per_resident, 1), year: String(info.year || "") })}
    <small>· ${esc(t("cityView.districts.tourismNights", { n: ge2 + compact(tr.nights) }))}${esc(members)}</small></p>
    ${flags.map((f) => `<p class="cv-note">${esc(f)}.</p>`).join("")}${info.note ? `<p class="cv-note">${esc(info.note)}</p>` : ""}</div>`;
}

/** The Districts section body. ddata: districts.json (undefined while loading, null when missing). */
export function districtsHtml(m, ddata) {
  if (ddata === undefined) return `<p class="muted cv-note">${esc(t("cityView.districts.loading"))}</p>`;
  if (!ddata) return `<p class="muted cv-note">${esc(t("cityView.districts.missing"))}</p>`;
  const id = m.city.id;
  const row = ddata.cities?.[id] || null;
  const list = cityDistricts(ddata, id);
  const b = badgeOf(ddata, id);
  let lead;
  if (!row) {
    lead = `<p class="cv-lead">${esc(t("cityView.districts.noRow", { name: m.city.name }))}</p>`;
  } else {
    const cnt = row.counties
      ? t(row.counties[0] === row.counties[1] ? "cityView.districts.countedAll" : "cityView.districts.countedSome", { n: row.emp, a: row.counties[0], b: row.counties[1] })
      : t("cityView.districts.counted", { n: row.emp });
    lead = `<p class="cv-lead">${b?.district ? `<b class="cv-type-l" style="--tc:${esc(b.color)}">${esc(b.label)}</b> · ${esc(b.text || "")}. ` : ""}${esc(cnt)}</p>${istatClassHtml(row)}`;
  }
  const cards = list.length
    ? `<div class="cv-dcs">${list.map((d) => districtCard(d, row, ddata)).join("")}</div>`
    : row ? `<p class="muted cv-note">${esc(t("cityView.districts.none", { area: area(ddata) }))}</p>` : "";
  const tour = tourismHtml(row, ddata);
  return `${lead}
    ${cards}
    ${topTable(row, ddata)}
    ${tour ? `<h4 class="cv-h4">${esc(t("cityView.districts.tourism"))}</h4>${tour}` : ""}
    <div class="cv-schematic">
      <p>${t("cityView.districts.schematicHtml")}</p>
    </div>
    <details class="cv-more cv-rule"><summary>${esc(t("cityView.districts.ruleTitle"))}</summary>
      <p>${esc(ddata.rule?.text || "")}</p>
    </details>
    <p class="cv-note">${esc(t("cityView.districts.note", { vintage: ddata.vintage || "", area: area(ddata) }))}</p>`;
}
