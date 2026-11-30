// (fork) Visit statistics with Vercel Web Analytics (SPEC section 10: "Statistiche di visita senza cookie, per non
// dover mostrare un banner"). docs/DATA_CONTRACTS.md "Visit statistics and what the browser stores" says what is
// counted and what is stored.
//
// It loads Vercel's script, /_vercel/insights/script.js, the default of the official @vercel/analytics package. That
// route exists only on a Vercel deployment with Web Analytics enabled, so the script is added only on the hosts in
// ANALYTICS_HOSTS (anywhere else, e.g. localhost or another static host, nothing is loaded and nothing can 404), never
// from file:, and never for a browser that sends Global Privacy Control or Do Not Track (Vercel's script itself does
// not look at either signal). ANALYTICS_ON = false switches it off everywhere.
//
// Vercel counts page views by itself: the first load, and later only a change of path. This site is one page whose
// views live in the URL hash, so in practice one page view per visit. No custom events (they need a paid plan).
// tests/test_privacy.py checks these guards.

export const ANALYTICS_ON = false; // turn on after Web Analytics is enabled in the Vercel project (the script route exists only then)
// The published site and the Vercel addresses of its projects (nordestciv, nordestciv-web: production, branch and
// deployment URLs such as nordestciv-git-main-<team>.vercel.app).
export const ANALYTICS_HOSTS = [/^nordest\.virtualux\.it$/, /^nordestciv(-[a-z0-9-]+)?\.vercel\.app$/];
const SCRIPT = "/_vercel/insights/script.js";

function blockedByBrowser() {
  const n = navigator;
  return n.globalPrivacyControl === true || n.doNotTrack === "1" || window.doNotTrack === "1" || n.msDoNotTrack === "1";
}

/** True when the statistics run on this page: the help panel and the Almanac then say how visits are counted. */
export function analyticsActive() {
  return ANALYTICS_ON && location.protocol === "https:" && ANALYTICS_HOSTS.some((re) => re.test(location.hostname))
    && !blockedByBrowser();
}

let started = false;

export function initAnalytics() {
  if (started || !analyticsActive()) return;
  started = true;
  const s = document.createElement("script");
  s.defer = true;
  s.src = SCRIPT;
  document.head.appendChild(s);
}
