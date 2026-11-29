// The trailer's storyboard: shots, camera moves and the words on screen. Every number shown is read from web/data at
// render time (see `gatherFacts` and each shot below); nothing here is hard-coded data. Places are picked by name
// (cities.json `name`) and lenses by id (lenses.json `id`), so a change in the data changes the numbers, not the story.
//
// The name, subtitle, address and credit come from web/js/strings.js (`site`), the same texts as the site's. To
// re-render with other words, edit CONFIG and press Render again.
import { t } from "../../js/strings.js";
import { dec, int, compact } from "../../js/format.js";

const creditText = () => t("site.creditHtml", { virtualux: "", usaciv: "" }).replace(/<[^>]*>/g, "");
export const CONFIG = {
  title: t("site.name"), // «Nord-Est»
  subtitle: t("site.subtitle"), // «Mappa strategica di Veneto e Trentino-Alto Adige»
  url: t("site.shortUrl"), // shown big on the end card ("" shows the cta line instead)
  cta: "", // shown on the end card instead while url is empty ("" hides the line)
  credit: creditText(), // «Realizzato da Virtualux. Basato su usaciv di Andrej Karpathy (licenza MIT).»
};

import {
  titleCard, endCard, caption, chip, lensLegend, cityPanel, pulseRing, vignette, darken,
  win, smooth, lerp, clamp01,
} from "./overlays.js";
import { badgeOf, cityDistricts } from "../../js/ext/cityView/districts.js";

export const FPS = 30;
export const W = 1920, H = 1080;
const FADE = 0.45; // crossfade between shots, s

// The places and lenses the story visits (names as in cities.json, ids as in lenses.json).
const PLACES = { terrainFrom: "Bolzano/Bozen", terrainTo: "Verona", venice: "Venezia", city: "Arzignano", city2: "Belluno" };
const LENS_IDS = ["income", "tourism", "flood"];

// --- number formatting (Italian, format.js) -----------------------------------------------------------------------
const money = (v) => `${compact(v)} €`;
const pctOf = (share) => `${dec(share * 100, 1)}%`;
const stripParen = (s) => String(s || "").replace(/\s*\(.*?\)\s*/g, " ").replace(/\s+/g, " ").trim();
const lowerFirst = (s) => (s ? s.charAt(0).toLowerCase() + s.slice(1) : s);
const firstClause = (s) => String(s || "").split(";")[0].trim(); // "Preparazione e concia del cuoio; fabbricazione…" → first part

// --- camera -----------------------------------------------------------------------------------------------------
/** Interpolate two camera keys: position linearly, zoom geometrically (so a zoom feels even). */
function camAt(a, b, k) {
  return { x: lerp(a.x, b.x, k), y: lerp(a.y, b.y, k), rpx: Math.exp(lerp(Math.log(a.rpx), Math.log(b.rpx), k)) };
}
/** A zoom between two keys that keeps the ground under the moving point steady (no swing): the position follows
 *  1/zoom, not time. */
function camZoom(a, b, k) {
  const rpx = Math.exp(lerp(Math.log(a.rpx), Math.log(b.rpx), k));
  const u = Math.abs(1 / b.rpx - 1 / a.rpx) < 1e-9 ? k : (1 / rpx - 1 / a.rpx) / (1 / b.rpx - 1 / a.rpx);
  return { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), rpx };
}
/** A flight between two far-apart keys: it rises (zooms out by up to 1 + h) mid-way, so the ground never streaks. */
function camFly(a, b, k, h = 4) {
  const c = camAt(a, b, k);
  return { ...c, rpx: c.rpx / (1 + h * Math.sin(Math.PI * k)) };
}
/** Quintic smootherstep: an even softer start and stop than smooth(). */
const smoother = (k) => { k = clamp01(k); return k * k * k * (k * (6 * k - 15) + 10); };
/** Slow-in, mostly constant speed, slow-out: for drifts that should never look parked. */
const glide = (k) => 0.35 * clamp01(k) + 0.65 * smooth(k);
/** Gentle start, peak speed early, then a long settle to rest (quartic ease-out of k^1.3). */
const easeOutQ = (k) => 1 - (1 - clamp01(k) ** 1.3) ** 4;

/** Everything the storyboard reads from the data, gathered once (so the words are checkable in one place). */
function gatherFacts(stage) {
  const { data, w } = stage;
  const g = w.grid;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, hexes = 0;
  for (let i = 0; i < g.size; i++) {
    if (w.raw.owner[i] < 0) continue;
    hexes++;
    const x = g.cx(i), y = g.cy(i);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  const land = { x0, y0, x1, y1, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
  // whole-map zoom: the land fills the 1280×720 css frame with a little margin
  const css = { w: W / stage.dpr, h: H / stage.dpr };
  const homeRpx = Math.min((css.w * 0.94) / (x1 - x0 + 2 * g.R), (css.h * 0.9) / (y1 - y0 + 2 * g.R)) * g.R;
  const src = new Map(data.sources.map((s) => [s.id, s]));
  const city = (name) => {
    const c = data.cities.find((c) => c.name === name);
    if (!c) throw new Error(`storyboard: no city named ${name} in cities.json`);
    return c;
  };
  const byPop = [...data.cities].sort((a, b) => b.population - a.population);
  return { land, homeRpx, src, city, css, hexes, hexKm: data.world.grid.radius, byPop };
}

/** The world rectangle ends in a hard edge where the frame is wider than the map (the whole-map views): fade it into
 *  the dark around it, over `px` output pixels inside each edge that is on screen. */
function edgeFade(ctx, frame, world, a = 1, px = 200) {
  if (a <= 0) return;
  const [x0, y0] = frame.toScreen(0, 0), [x1, y1] = frame.toScreen(world.width, world.height);
  const dark = (k) => `rgba(6,11,18,${k * a})`;
  ctx.save();
  const side = (ax, bx) => { // solid from the frame edge to ax, fading to clear at bx
    const g = ctx.createLinearGradient(ax, 0, bx, 0);
    g.addColorStop(0, dark(1)); g.addColorStop(1, dark(0));
    ctx.fillStyle = g;
    const lo = Math.min(ax, bx), hi = Math.max(ax, bx);
    ctx.fillRect(lo, 0, hi - lo, H);
    ctx.fillStyle = dark(1);
    if (ax < bx) ctx.fillRect(0, 0, Math.max(0, ax), H); else ctx.fillRect(ax, 0, Math.max(0, W - ax), H);
  };
  if (x0 > -px) side(x0, x0 + px);
  if (x1 < W + px) side(x1, x1 - px);
  const vert = (ay, by) => {
    const g = ctx.createLinearGradient(0, ay, 0, by);
    g.addColorStop(0, dark(1)); g.addColorStop(1, dark(0));
    ctx.fillStyle = g;
    ctx.fillRect(0, Math.min(ay, by), W, Math.abs(by - ay));
    ctx.fillStyle = dark(1);
    if (ay < by) ctx.fillRect(0, 0, W, Math.max(0, ay)); else ctx.fillRect(0, ay, W, Math.max(0, H - ay));
  };
  if (y0 > -px) vert(y0, y0 + px);
  if (y1 < H + px) vert(y1, y1 - px);
  ctx.restore();
}

/**
 * Build the shot list. Each shot: {id, t0, t1, render(sec) → [{view, alpha}] (map layers to blend, in order),
 * overlay(ctx, sec, frame)} where sec is the shot's local time and frame = {toScreen(x, y) → output px}.
 * The shot ids are the ones score.js times the music on.
 */
export function buildStoryboard(stage, cfg = CONFIG) {
  const { data } = stage;
  const F = gatherFacts(stage);
  const { land, homeRpx, src } = F;
  const shots = [];
  const shot = (s) => { shots.push(s); return s; };
  const WIDE = { banners: false, resources: false, labels: false }; // whole-map look: no banners or province names

  // Transitions (`trans` on the incoming shot): "dip" = through dark (only out of the title), "punch" = a quick
  // zoom-through cut between places far apart, "cut" = the camera carries on from the previous shot's last frame
  // (one continuous move across the shot boundary). Times are absolute seconds.
  const T_TERR = 3.2, T_CITIES = 8.2, T_LENS = 13.0, T_VEN = 19.4, T_CITY = 24.6, T_CITY2 = 30.6, T_END = 33.8, T_OUT = 37.4;

  // 1. Title over the whole map, slow push-in. The map is already half lit on frame 0. --------------------------
  shot({
    id: "title", t0: 0, t1: T_TERR + 0.2,
    render: (t) => [{ view: { ...camAt({ x: land.cx, y: land.cy, rpx: homeRpx * 0.98 }, { x: land.cx + 4, y: land.cy - 2, rpx: homeRpx * 1.1 }, t / 3.4), ...WIDE } }],
    overlay(ctx, t, frame) {
      edgeFade(ctx, frame, data.world);
      darken(ctx, W, H, 0.42);
      vignette(ctx, W, H, 0.85);
      titleCard(ctx, W, H, cfg, win(t, -0.5, T_TERR + 0.15, 0.9, 0.4), clamp01((t + 0.4) / 1.6));
    },
  });

  // 2. Terrain: from the Dolomites above Bolzano down the Adige valley towards Lake Garda and the plain. ----------
  const dem = src.get("copernicus_dem"), cover = src.get("worldcover");
  const tFrom = F.city(PLACES.terrainFrom), tTo = F.city(PLACES.terrainTo);
  const TERR_T = T_CITIES - T_TERR;
  shot({
    id: "terrain", t0: T_TERR, trans: "dip", t1: T_CITIES,
    render: (t) => [{ view: { ...camAt({ x: tFrom.x + 10, y: tFrom.y + 4, rpx: 9 }, { x: tTo.x - 4, y: tTo.y - 40, rpx: 11 }, glide(t / (TERR_T + 0.2))), banners: false } }],
    overlay(ctx, t) {
      caption(ctx, W, H, {
        kicker: "Territorio",
        title: "Dalle Alpi alla pianura",
        sub: `${int(F.hexes)} esagoni di ${dec(F.hexKm, 1)} km di raggio, disegnati dai dati`,
        source: [dem?.vintage, cover?.vintage].filter(Boolean).map(stripParen).join(" · "),
      }, win(t, 0.45, TERR_T + 0.05, 0.45, 0.3), clamp01((t - 0.45) / 0.6));
    },
  });

  // 3. Cities: across the plain from Verona to Padova and Venezia, with their banners. ---------------------------
  const top3 = F.byPop.slice(0, 3);
  const pv = data.cities.filter((c) => top3.includes(c)).sort((a, b) => a.x - b.x); // west to east
  const CIT_T = T_LENS - T_CITIES;
  // the cities sit above the frame's middle, clear of the caption
  const citA = { x: pv[0].x + 24, y: pv[0].y + 12, rpx: 13 };
  const citEnd = { x: pv[pv.length - 1].x - 22, y: pv[pv.length - 1].y + 12, rpx: 14 };
  const CIT_DRIFT = 2.4; // km/s eastward under the whole move, so the camera never parks before the pull-out
  const citCam = (t) => { const c = camAt(citA, citEnd, smooth(t / CIT_T)); return { ...c, x: c.x + CIT_DRIFT * (t - CIT_T) }; };
  const popYear = String(data.nation.year);
  shot({
    id: "cities", t0: T_CITIES, trans: "punch", t1: T_LENS,
    render: (t) => [{ view: citCam(t) }],
    overlay(ctx, t, frame) {
      const a = win(t, 0.9, CIT_T - 0.05, 0.5, 0.4);
      // each of the three rings lights as the camera reaches its city
      pv.forEach((c, k) => {
        const [sx, sy] = frame.toScreen(c.x, c.y);
        pulseRing(ctx, sx, sy, frame.cam.scale * stage.R * 1.5 * 3.2, a * win(t, 0.6 + k * 1.1, CIT_T, 0.4, 0.4), t);
      });
      caption(ctx, W, H, {
        kicker: "Città",
        title: `${data.cities.length} città`,
        sub: top3.map((c) => `${c.name} ${int(c.population)}`).join(" · ") + " residenti",
        source: `Sistemi locali del lavoro Istat · residenti al 1° gennaio ${popYear}`,
      }, a, clamp01((t - 0.9) / 0.6));
    },
  });

  // 4. Lenses: pull out to the whole map as the income lens washes in, then two more lenses while the camera
  // drifts. -------------------------------------------------------------------------------------------------------
  const LENSES = LENS_IDS.map((id) => stage.lensById.get(id)).filter(Boolean);
  if (LENSES.length !== LENS_IDS.length) throw new Error(`storyboard: missing lens among ${LENS_IDS.join(", ")}`);
  const nLens = data.lenses.lenses.length;
  const lensFmt = stage.formatLensTick;
  const legendOf = (l) => ({ name: l.name, unit: l.unit, icon: l.icon, ramp: l.ramp, lo: lensFmt(l, 0, 0), hi: lensFmt(l, 1, 4) });
  const LENS_T = T_VEN - T_LENS, ZO = 1.0, LD = (LENS_T - ZO) / LENSES.length, LK = 0.4;
  const lensA = { x: land.cx - 6, y: land.cy + 2, rpx: homeRpx * 1.04 };
  const lensB = { x: land.cx + 6, y: land.cy, rpx: homeRpx * 1.14 };
  // the pull-out starts with the cities' drift and hands it over to the zoom
  const lensCam = (t) => {
    if (t >= ZO) return camAt(lensA, lensB, clamp01((t - ZO) / (LENS_T - ZO)));
    const c = camZoom(citEnd, lensA, smooth(t / ZO));
    return { ...c, x: c.x + CIT_DRIFT * t * (1 - smooth(t / ZO)) };
  };
  // which lens is up at shot time t, and how far the change to the next one has got (0..1)
  const lensAt = (t) => {
    const u = Math.max(0, t - ZO);
    const i = Math.min(LENSES.length - 1, Math.floor(u / LD));
    const k = i < LENSES.length - 1 ? smooth((u - (i + 1) * LD + LK) / LK) : 0;
    return { i, k };
  };
  // the lens's source as sources.json titles it, with the lens's own year when the title does not already say it
  const lensSource = (l) => {
    const s = src.get(l.source);
    const title = s ? s.title : l.source;
    return `${title}${l.year && !String(title).includes(String(l.year)) ? ` · dati ${l.year}` : ""}`;
  };
  shot({
    id: "lenses", t0: T_LENS, trans: "cut", t1: T_VEN,
    // musical cues (shot-local seconds, read by score.js): each new lens
    cues: LENSES.map((l, i) => (i === 0 ? 0.1 : ZO + i * LD - LK / 2)),
    render(t) {
      const cam = lensCam(t);
      if (t < ZO) {
        return [
          { view: { ...cam } },
          { view: { ...cam, lens: LENSES[0].id, ...WIDE }, alpha: smooth((t - 0.1) / (ZO - 0.2)) },
        ];
      }
      const { i, k } = lensAt(t);
      const out = [{ view: { ...cam, lens: LENSES[i].id, ...WIDE } }];
      if (k > 0) out.push({ view: { ...cam, lens: LENSES[i + 1].id, ...WIDE }, alpha: k });
      return out;
    },
    overlay(ctx, t, frame) {
      edgeFade(ctx, frame, data.world, smooth(t / ZO));
      vignette(ctx, W, H, 0.5 * smooth(t / ZO)); // carried on (fading) by the next shot
      const { i, k } = lensAt(t);
      const whole = win(t, 0.55, LENS_T - 0.05, 0.4, 0.3);
      lensLegend(ctx, W, H, legendOf(LENSES[i]), whole, k > 0 ? legendOf(LENSES[i + 1]) : null, k);
      const cur = LENSES[k > 0.5 ? i + 1 : i];
      caption(ctx, W, H, {
        kicker: "Lenti",
        title: `${nLens} lenti`,
        sub: "Colorano la mappa per reddito, turismo, rischi naturali…",
        source: lensSource(cur),
      }, whole, clamp01((t - 0.55) / 0.6));
    },
  });

  // 5. Venezia and its lagoon: dive from the whole map, then the map layers come in one by one. ---------------------
  const ven = F.city(PLACES.venice);
  const infra = data.infrastructure, won = data.wonders;
  const unesco = won.wonders.filter((x) => x.rule === "unesco");
  const vw = won.wonders.find((x) => x.rule === "unesco" && x.cbsa === ven.id) || null; // «Venezia e la sua laguna»
  const VEN_T = T_CITY - T_VEN, ZI = 1.0;
  const STAGES = [
    { at: 1.05, on: { roads: true, rail: true }, chip: { icon: "t-road", label: "Autostrade e ferrovie", sub: stripParen(infra.vintage.roads) } },
    { at: 1.75, on: { hubs: true }, chip: { icon: "d-harbor", label: `${infra.ports.length} porti · ${infra.airports.length} aeroporti`, sub: `Merci e passeggeri: ${stripParen(src.get("eurostat_transport")?.vintage || "Eurostat")}` } },
    { at: 2.45, on: { wonders: true }, chip: { icon: "w-landmark", label: `${won.wonders.length} meraviglie`, sub: `${unesco.length} siti UNESCO, parchi, università, monumenti` } },
  ];
  const layersAt = (n) => Object.assign({}, ...STAGES.slice(0, n).map((s) => s.on));
  const venA = { x: ven.x - 6, y: ven.y + 1, rpx: 30 };
  const venB = { x: ven.x - 4, y: ven.y - 1, rpx: 36 };
  const lensV = { x: (lensB.x - lensA.x) / (LENS_T - ZO), y: (lensB.y - lensA.y) / (LENS_T - ZO) }; // the lens drift, km/s
  const venCam = (t) => {
    if (t >= ZI) return camAt(venA, venB, glide((t - ZI) / (VEN_T - ZI + 0.35)));
    const c = camZoom(lensB, venA, smooth(t / ZI)), d = t * (1 - smooth(t / ZI));
    return { ...c, x: c.x + lensV.x * d, y: c.y + lensV.y * d };
  };
  shot({
    id: "venice", t0: T_VEN, trans: "cut", t1: T_CITY,
    cues: STAGES.map((s) => s.at + 0.1), // each map layer appearing (score.js rings a bell)
    render(t) {
      const cam = venCam(t);
      if (t < ZI) {
        return [
          { view: { ...cam } },
          { view: { ...cam, lens: LENSES[LENSES.length - 1].id, ...WIDE }, alpha: 1 - smooth((t - 0.15) / (ZI - 0.3)) },
        ];
      }
      let n = 0;
      while (n < STAGES.length && t >= STAGES[n].at + 0.45) n++;
      const out = [{ view: { ...cam, layers: layersAt(n) } }];
      if (n < STAGES.length && t > STAGES[n].at) out.push({ view: { ...cam, layers: layersAt(n + 1) }, alpha: smooth((t - STAGES[n].at) / 0.45) });
      return out;
    },
    overlay(ctx, t, frame) {
      edgeFade(ctx, frame, data.world, 1 - smooth(t / (ZI * 0.8)));
      vignette(ctx, W, H, 0.5 * (1 - smooth(t / (ZI * 0.8))));
      let y = 70;
      for (const s of STAGES) {
        const a = win(t, s.at, VEN_T - 0.1, 0.4, 0.3);
        if (a > 0) chip(ctx, 80 - (1 - smooth((t - s.at) / 0.4)) * 40, y, s.chip, a, { size: 0.9 });
        y += 86;
      }
      if (vw) {
        const year = vw.metrics?.year;
        caption(ctx, W, H, {
          kicker: "Meraviglie",
          title: vw.name,
          sub: year ? `Patrimonio dell'umanità UNESCO dal ${year}` : "Patrimonio dell'umanità UNESCO",
          source: stripParen(won.vintage?.unesco || ""),
        }, win(t, 3.0, VEN_T - 0.1, 0.45, 0.3), clamp01((t - 3.0) / 0.6));
      }
    },
  });

  // 6. A city screen: fly west to Arzignano and open its City View. ------------------------------------------------
  const cityPanelOf = (c) => {
    const cit = data.citizens.cities[c.id];
    const nat = data.citizens.national;
    const groups = data.citizens.groups.age;
    const figs = (fig) => groups.flatMap((g) => Array(fig[g.key] || 0).fill(g.key));
    const badge = badgeOf(data.districts, c.id);
    const drow = data.districts.cities[c.id];
    const dists = cityDistricts(data.districts, c.id);
    const d0 = dists[0];
    const elder = groups.find((g) => g.key === "elder");
    const area = data.districts.national?.area || "Italia";
    const dlist = [];
    if (d0) {
      dlist.push({ icon: d0.icon, name: d0.name, line: `${d0.lower_bound ? "≥ " : ""}${dec(d0.lq, 1)}× la quota ${area === "Italia" ? "italiana" : `di ${area}`} di addetti` });
      if (d0.sub && d0.sub_lq != null) {
        dlist.push({ icon: d0.icon, name: firstClause(d0.subName), line: `${d0.sub_lower_bound ? "≥ " : ""}${dec(d0.sub_lq, 1)}× la quota ${area === "Italia" ? "italiana" : `di ${area}`} di addetti` });
      }
    }
    return {
      name: c.name,
      full: c.full,
      badge: badge && badge.district ? { label: badge.label, color: badge.color, icon: badge.icon } : null,
      stats: [
        [int(c.population), "residenti"],
        [money(c.gdp), "valore aggiunto"],
        [int(drow.emp), "addetti"],
      ],
      rowsTitle: "Cittadini · età",
      highlight: elder ? `In evidenza: ${lowerFirst(elder.label)}` : "",
      rows: [
        { label: c.name, figs: figs(cit.age.figures), hi: "elder", ratio: pctOf(cit.age.shares.elder) },
        { label: t("site.name"), figs: figs(nat.age.figures), hi: "elder", ratio: pctOf(nat.age.shares.elder) },
      ],
      districtsTitle: "Distretti",
      districts: dlist,
      source: `Istat: residenti al 1° gennaio ${popYear} · valore aggiunto ${c.gdp_year} · addetti ${data.districts.vintage}`,
    };
  };
  const ct = F.city(PLACES.city);
  const cv = stage.cityView(ct.id);
  const bb = cv.model.bbox;
  const panel = cityPanelOf(ct);
  const CITY_T = T_CITY2 - T_CITY, FLY = 1.7, CITY_IN = 0.6;
  // frame: the city in the left part of the frame (the panel covers the right 45%)
  const mapW = (W - 820 - 56) / stage.dpr; // css px of open map on the left
  const fitRpx = Math.min((mapW * 0.8) / (bb.x1 - bb.x0), (F.css.h * 0.7) / (bb.y1 - bb.y0)) * stage.R;
  const cityCam = (b, rpx) => {
    const s = rpx / stage.R;
    const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2;
    return { x: cx + (F.css.w / 2 - mapW / 2) / s, y: cy + 10 / s, rpx };
  };
  const ctA = cityCam(bb, fitRpx * 0.95), ctB = cityCam(bb, fitRpx * 1.07);
  shot({
    id: "city", t0: T_CITY, trans: "cut", t1: T_CITY2,
    cues: [FLY - CITY_IN, 1.3], // the city screen opening, the panel coming up
    render(t) {
      // after the flight the camera keeps pushing in, gathering speed into the cut
      const cam = t < FLY ? camFly(venCam(VEN_T), ctA, smoother(t / FLY), 1.5) : camAt(ctA, ctB, ((u) => 0.5 * u + 0.5 * u * u)(clamp01((t - FLY) / (CITY_T - FLY))));
      const on = smooth((t - (FLY - CITY_IN)) / CITY_IN);
      const cityAnimMs = Math.max(0, t - (FLY - CITY_IN)) * 1000;
      if (on >= 1) return [{ view: { ...cam, city: ct.id, cityAnimMs } }];
      // the Venice layers (roads, ports, …) carry over the cut and fade during the climb
      const out = [{ view: { ...cam, layers: layersAt(STAGES.length) } }];
      const plain = smooth((t - 0.1) / 0.6);
      if (plain > 0) out.push({ view: { ...cam }, alpha: plain });
      if (on > 0) out.push({ view: { ...cam, city: ct.id, cityAnimMs }, alpha: on });
      return out;
    },
    overlay(ctx, t) {
      cityPanel(ctx, W, H, panel, win(t, 1.3, CITY_T + 0.3, 0.3, 0.4), clamp01((t - 1.3) / 0.7), t - 0.8);
    },
  });

  // 7. A second district city, quickly: Belluno, opened on the map with its type caption. ---------------------------
  const c2 = F.city(PLACES.city2);
  const cv2 = stage.cityView(c2.id);
  const bb2 = cv2.model.bbox;
  const b2 = badgeOf(data.districts, c2.id);
  const d2 = cityDistricts(data.districts, c2.id)[0];
  const lq2 = d2 ? (d2.sub_lq ?? d2.lq) : null;
  const C2_T = T_END - T_CITY2;
  const c2A = { x: (bb2.x0 + bb2.x1) / 2, y: (bb2.y0 + bb2.y1) / 2 + 6, rpx: 15 };
  const endB = { x: land.cx + 2, y: land.cy + 1, rpx: homeRpx * 0.98 };
  // one pull-out from Belluno to the whole map, decelerating all the way through the end card (no stop at the cut)
  const outCam = (t) => {
    const k = easeOutQ(Math.max(0, t - 1.4) / (T_OUT - T_CITY2 - 1.4)), z = camZoom(c2A, endB, k), l = camAt(c2A, endB, k);
    return { x: (z.x + l.x) / 2, y: (z.y + l.y) / 2, rpx: z.rpx * (1 + 0.04 * clamp01(t / 1.4) * (1 - k)) };
  };
  shot({
    id: "city2", t0: T_CITY2, trans: "punch", t1: T_END,
    render(t) {
      const cam = outCam(t);
      const anim = t * 1000;
      const off = smooth((t - 1.9) / 0.8); // the City View lets go as the camera rises
      const out = [{ view: { ...cam, city: c2.id, cityAnimMs: anim } }];
      if (off > 0) out.push({ view: { ...cam }, alpha: off });
      return out;
    },
    overlay(ctx, t, frame) {
      edgeFade(ctx, frame, data.world, smooth((t - 1.4) / 1.2));
      if (!b2) return;
      caption(ctx, W, H, {
        kicker: "Distretti",
        title: `${c2.name} · ${b2.label}`,
        sub: lq2 != null ? `${dec(lq2, 1)}× la quota italiana di addetti` : b2.text,
        source: `${d2?.subName ? firstClause(d2.subName) : b2.text} · ${data.districts.vintage}`,
      }, win(t, 0.3, C2_T - 0.05, 0.45, 0.3), clamp01((t - 0.3) / 0.6));
    },
  });

  // 8. End card: the camera keeps settling on the whole map as the card comes up. -----------------------------------
  shot({
    id: "end", t0: T_END, trans: "cut", t1: T_OUT,
    render(t) {
      const cam = outCam(C2_T + t);
      return [{ view: { ...cam, ...WIDE } }, { view: { ...cam }, alpha: 1 - smooth(t / 0.6) }];
    },
    overlay(ctx, t, frame) {
      edgeFade(ctx, frame, data.world);
      darken(ctx, W, H, 0.55 * smooth(t / 0.5));
      vignette(ctx, W, H, 0.9 * smooth(t / 0.5));
      endCard(ctx, W, H, cfg, { facts: `${data.sources.length} fonti pubbliche · ogni numero risale alla sua fonte`, fallback: cfg.cta, credit: cfg.credit },
        smooth((t - 0.1) / 0.5), clamp01((t - 0.15) / 0.6));
    },
  });

  const duration = T_OUT;
  return { shots, duration, fps: FPS, frames: Math.round(duration * FPS), fade: FADE, cfg, facts: F, panel };
}

/** Shots visible at absolute time T, each with its transition progress `alpha` (0..1 over the incoming shot's fade).
 * A shot stays on screen until the next one is fully in (whatever its own t1 says), and everything under a fully
 * opaque shot is dropped. Transitions (`trans` on the incoming shot): undefined = crossfade (FADE s); "dip" = through
 * dark (DIP s); "punch" = zoom-through cut (PUNCH s; main.js draws it); "cut" = none (the camera carries on). */
const DIP = 0.6, PUNCH = 0.4;
export const fadeOf = (sb, s) => s.fade ?? ({ dip: DIP, punch: PUNCH, cut: 0 }[s.trans] ?? sb.fade);
export function activeShots(sb, T) {
  const out = [];
  sb.shots.forEach((s, i) => {
    const next = sb.shots[i + 1];
    const end = next ? Math.max(s.t1, next.t0 + fadeOf(sb, next)) : s.t1;
    if (T < s.t0 || T >= end) return;
    const f = fadeOf(sb, s);
    const alpha = i === 0 || f <= 0 ? 1 : clamp01((T - s.t0) / f);
    out.push({ shot: s, alpha: s.trans ? alpha : smooth(alpha), sec: T - s.t0 });
  });
  let k = out.length - 1;
  while (k > 0 && out[k].alpha < 1) k--;
  return out.slice(k);
}
