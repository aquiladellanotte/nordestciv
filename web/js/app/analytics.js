// (fork) Visit statistics with PostHog, without cookies (SPEC section 10: "Statistiche di visita senza cookie, per non
// dover mostrare un banner"). docs/DATA_CONTRACTS.md "Visit statistics" says what is sent and what is stored.
//
// SETTINGS: the two constants below are the only place to change. POSTHOG_KEY is the project's public client key
// ("phc_..."), from an EU-cloud project with Settings > Project > Web analytics > "Enable cookieless tracking" on.
// While POSTHOG_KEY is empty this module does nothing at all: no script is loaded and no request leaves the page.
//
// What it does once a key is set (and only on the public site, not on localhost, and not for a browser that sends
// Do Not Track or Global Privacy Control): after the first paint it loads posthog-js from PostHog's EU asset host and
// starts it in cookieless mode, with nothing captured automatically. It then sends
//   * one "$pageview" per view (see viewOf below): the first load, then every settled change of city, province, lens,
//     advisor or City View, and every opening of the help or of an Almanac page; the URL it reports is rebuilt from
//     those ids only (never the camera position, never what is typed in the search box);
//   * "contact_click" for a click on the «Contatta Virtualux» button, "source_click" for the repository link.
// Any other event the library might produce is dropped before sending (before_send).
// tests/test_interface_language.py checks that the no-storage options below stay in place.

export const POSTHOG_KEY = "";
export const POSTHOG_HOST = "https://eu.i.posthog.com";

// posthog-js settings. The first block is the promise (no cookie, no localStorage/sessionStorage, no profile); the
// second switches off everything this site does not use, so nothing else is captured or loaded.
export const POSTHOG_CONFIG = {
  api_host: POSTHOG_HOST,
  defaults: "2026-08-30",
  cookieless_mode: "always",
  persistence: "memory",
  disable_persistence: true,
  person_profiles: "never",
  respect_dnt: true,

  autocapture: false,
  capture_pageview: false, // views are sent by this module (a single page: its views live in the URL hash)
  capture_pageleave: false,
  capture_dead_clicks: false,
  rageclick: false,
  capture_heatmaps: false,
  capture_performance: false,
  capture_exceptions: false,
  disable_session_recording: true,
  disable_surveys: true,
  disable_product_tours: true,
  disable_conversations: true,
  disable_web_experiments: true,
  advanced_disable_flags: true, // no /flags request: no feature flags, remote config or toolbar authentication
  disable_external_dependency_loading: true, // never load recorder, surveys or toolbar scripts
};

const EVENTS = new Set(["$pageview", "contact_click", "source_click"]);
const VIEW_SETTLE_MS = 1000; // a view counts once it has stayed for this long (pressing L through lenses is one view)

/** True when a project key is set: the help panel and the Almanac then say how visits are counted. */
export const analyticsConfigured = () => !!POSTHOG_KEY;

function blockedByBrowser() {
  const n = navigator;
  return n.globalPrivacyControl === true || n.doNotTrack === "1" || window.doNotTrack === "1" || n.msDoNotTrack === "1";
}

const isLocal = () => /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);

// An id as it may appear in the reported URL: letters, digits, "_", "-", "." only.
const clean = (v) => String(v ?? "").replace(/\s+/g, "_").replace(/[^\w.-]/g, "").slice(0, 40);

/** The current map view as ordered [key, value] pairs (empty = the home view). */
function mapView(app) {
  const s = app.state, out = [];
  if (s.selectedCity) out.push(["city", s.selectedCity.id]);
  else if (s.selectedState != null) out.push(["state", app.w.raw.states[s.selectedState]?.fips ?? s.selectedState]);
  if (s.lens?.id) out.push(["lens", s.lens.id]);
  if (app.mode === "advisor") out.push(["advisor", app.modeParams?.id || "council"]);
  else if (app.mode) out.push(["view", app.mode]); // the City View's mode is "city", as in its #view=city
  return out.map(([k, v]) => [k, clean(v)]).filter(([, v]) => v);
}

const urlOf = (pairs) => `${location.origin}/${pairs.length ? "#" + pairs.map(([k, v]) => `${k}=${v}`).join("&") : ""}`;
// The kind of view, as the `view` property of a $pageview: the most specific key of the view.
const KINDS = { city: "city", state: "province", lens: "lens", advisor: "advisor", view: "cityView", almanac: "almanac", help: "help" };
const kindOf = (pairs) => (pairs.length ? KINDS[pairs[pairs.length - 1][0]] || "other" : "home");

let started = false;

export function initAnalytics(app) {
  if (started || !POSTHOG_KEY || isLocal() || blockedByBrowser()) return;
  started = true;

  let ph = null; // the posthog instance, once loaded
  const queue = [];
  const send = (event, props) => (ph ? ph.capture(event, props) : queue.push([event, props]));

  let lastUrl = urlOf(mapView(app));
  const pageview = (pairs) => {
    lastUrl = urlOf(pairs);
    send("$pageview", { view_url: lastUrl, view: kindOf(pairs) });
  };

  // Map views: settled changes of selection, lens or mode. The first one is the page load.
  let sentKey = null, timer = 0;
  const settle = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const pairs = mapView(app), key = urlOf(pairs);
      if (key === sentKey) return;
      sentKey = key;
      pageview(pairs);
    }, VIEW_SETTLE_MS);
  };
  ["select", "lens", "mode"].forEach((name) => app.on(name, settle));
  window.addEventListener("popstate", settle);
  settle();
  // Help and Almanac pages: one view each time they are shown.
  app.on("help", () => pageview([...mapView(app), ["help", "1"]]));
  app.on("almanac", ({ page } = {}) => pageview([...mapView(app), ["almanac", clean(page) || "About"]]));

  // The two links that matter: the contact button (help panel or Almanac) and the repository.
  document.addEventListener("click", (e) => {
    const a = e.target.closest?.("a[data-track]");
    if (!a) return;
    const where = a.closest("#pedia") ? "almanac" : a.closest("#help") ? "help" : "other";
    if (a.dataset.track === "contact") send("contact_click", { view_url: lastUrl, place: where });
    else if (a.dataset.track === "source") send("source_click", { view_url: lastUrl, place: where });
  }, true);

  const s = document.createElement("script");
  s.async = true;
  s.crossOrigin = "anonymous";
  s.src = POSTHOG_HOST.replace(".i.posthog.com", "-assets.i.posthog.com") + "/static/array.js";
  s.onload = () => {
    const lib = window.posthog;
    if (!lib || typeof lib.init !== "function") return;
    lib.init(POSTHOG_KEY, {
      ...POSTHOG_CONFIG,
      // Last line of defence: only this module's events leave the page, with the URL it built and the referrer
      // reduced to its site.
      before_send(ev) {
        if (!ev || !EVENTS.has(ev.event)) return null;
        const p = ev.properties || (ev.properties = {});
        p.$current_url = p.view_url || lastUrl;
        delete p.view_url;
        for (const k of ["$referrer", "$initial_referrer"]) {
          try { if (p[k] && p[k] !== "$direct") p[k] = new URL(p[k]).origin; } catch { delete p[k]; }
        }
        return ev;
      },
    });
    ph = lib;
    queue.splice(0).forEach(([event, props]) => ph.capture(event, props));
  };
  s.onerror = () => { queue.length = 0; }; // blocked or offline: the site works the same
  document.head.appendChild(s);
}
