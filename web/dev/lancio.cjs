// Produces the launch materials in lancio/ by driving the dev pages and the real app in headless Chromium, exactly as
// a person would with the buttons (Render / Download MP4 / Download score (WAV) on dev/trailer.html; «Condividi» →
// «Scarica l'immagine» in the app; Download PNG on dev/og.html). Dev tooling only: it needs Node and Playwright
// (already on the development machine, not a dependency of the site), and ffmpeg for the trailer's audio.
//
//   uv run --frozen python -m pipeline serve --port 8767        (in another terminal)
//   node web/dev/lancio.cjs trailer      → lancio/trailer.mp4 (+ the score muxed in as AAC with ffmpeg when the
//                                          browser has no AAC encoder, as headless Chromium on Linux)
//   node web/dev/lancio.cjs immagini     → lancio/province/<sigla>.png, lancio/citta/<rank>-<name>.png
//   node web/dev/lancio.cjs anteprima    → web/og-image.png and lancio/anteprima-1200x627.png
//   node web/dev/lancio.cjs tutto        → all three
// Environment: BASE (default http://127.0.0.1:8767/), PLAYWRIGHT (module path, default "playwright").
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

let pw;
try { pw = require(process.env.PLAYWRIGHT || "playwright"); } catch { pw = require("/opt/node-tools/node_modules/playwright"); }
const BASE = process.env.BASE || "http://127.0.0.1:8767/";
const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(ROOT, "lancio");
const DATA = path.join(ROOT, "web", "data");
const slug = (s) => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const log = (...a) => console.log(...a);

function watch(p) {
  p.on("pageerror", (e) => log("  page error:", e.message));
  p.on("response", (r) => { if (r.status() >= 400) log("  HTTP", r.status(), r.url()); });
  return p;
}

async function trailer(browser) {
  const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "trailer-"));
  const p = watch(await browser.newPage({ viewport: { width: 1400, height: 1000 }, acceptDownloads: true }));
  await p.goto(BASE + "dev/trailer.html");
  await p.waitForFunction(() => window.__trailer && ["ready", "error"].includes(window.__trailer.state.phase), null, { timeout: 120000 });
  const timer = setInterval(async () => { try { log(" ", await p.evaluate(() => window.__trailer.progress)); } catch { /* page busy */ } }, 30000);
  await p.click("#btn-render");
  await p.waitForFunction(() => ["done", "error"].includes(window.__trailer.state.phase), null, { timeout: 3 * 3600e3, polling: 2000 });
  clearInterval(timer);
  const st = await p.evaluate(() => window.__trailer.state);
  if (st.phase !== "done") throw new Error(`trailer: ${st.error}`);
  const [dl] = await Promise.all([p.waitForEvent("download"), p.click("#btn-download")]);
  const video = path.join(tmp, "trailer_video.mp4");
  await dl.saveAs(video);
  fs.mkdirSync(OUT, { recursive: true });
  const dest = path.join(OUT, "trailer.mp4");
  if (st.noAac) {
    // the generator's own score, saved as WAV, muxed in: the video stream is copied unchanged
    const [dl2] = await Promise.all([p.waitForEvent("download", { timeout: 600000 }), p.click("#btn-wav")]);
    const wav = path.join(tmp, "trailer_audio.wav");
    await dl2.saveAs(wav);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", video, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
      "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", dest]);
    log("trailer: video from the generator, score muxed in with ffmpeg (AAC 192 kb/s)");
  } else {
    fs.copyFileSync(video, dest);
    log("trailer: MP4 with sound straight from the generator");
  }
  log(dest, fs.statSync(dest).size, "bytes;", `${st.frames} frames, ${st.codec}, ${Math.round(st.ms / 1000)} s`);
  await p.close();
}

async function images(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, acceptDownloads: true, deviceScaleFactor: 1 });
  const open = async (hash) => {
    const p = watch(await ctx.newPage());
    await p.goto(BASE + hash);
    await p.waitForFunction(() => window.__app && window.__app.w, null, { timeout: 60000 });
    await p.waitForLoadState("networkidle");
    await p.waitForTimeout(2500);
    return p;
  };
  const share = async (p, file) => {
    await p.waitForTimeout(1500);
    await p.evaluate(() => window.__app.hash.flush());
    const hash = await p.evaluate(() => location.hash);
    await p.click("#btn-share");
    const [dl] = await Promise.all([p.waitForEvent("download"), p.click("#share-pop [data-act=image]")]);
    await dl.saveAs(file);
    log(path.relative(ROOT, file), BASE + hash);
  };
  for (const d of ["province", "citta"]) fs.mkdirSync(path.join(OUT, d), { recursive: true });
  // Provinces: selected by address, then framed so the province fills the free map area (the app's own selection
  // does not zoom in on a province).
  const states = JSON.parse(fs.readFileSync(path.join(DATA, "states.json")));
  for (const s of states) {
    const p = await open(`#state=${s.abbr}`);
    await p.evaluate((abbr) => {
      const app = window.__app, w = app.w, g = w.grid;
      const idx = w.raw.states.findIndex((x) => x.abbr === abbr);
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (let i = 0; i < g.size; i++) if (w.raw.owner[i] === idx) {
        x0 = Math.min(x0, g.cx(i)); x1 = Math.max(x1, g.cx(i)); y0 = Math.min(y0, g.cy(i)); y1 = Math.max(y1, g.cy(i));
      }
      const panel = document.getElementById("city-panel")?.getBoundingClientRect();
      const right = panel && panel.width ? panel.left : innerWidth, top = 44, bottom = innerHeight - 50;
      const s = Math.min(right / (x1 - x0 + 2 * g.R), (bottom - top) / (y1 - y0 + 2 * g.R)) * 0.86;
      app.cam.stop?.();
      app.cam.scale = s;
      app.cam.x = (x0 + x1) / 2 + (innerWidth / 2 - right / 2) / s;
      app.cam.y = (y0 + y1) / 2 + (innerHeight / 2 - (top + bottom) / 2) / s;
      app.requestDraw();
      app.hash.update();
    }, s.abbr);
    await share(p, path.join(OUT, "province", `${s.abbr}.png`));
    await p.close();
  }
  // Cities: the first ten of cities.json (it lists them by population, largest first), in the City View.
  const cities = JSON.parse(fs.readFileSync(path.join(DATA, "cities.json"))).slice(0, 10);
  for (const [k, c] of cities.entries()) {
    let p = await open(`#city=${c.id}&view=city`);
    for (let tries = 0; tries < 2 && !(await p.evaluate(() => location.hash.includes("view=city"))); tries++) {
      log("  the City View did not open from the address; reloading", c.name);
      await p.close();
      p = await open(`#city=${c.id}&view=city`);
    }
    await share(p, path.join(OUT, "citta", `${String(k + 1).padStart(2, "0")}-${slug(c.name)}.png`));
    await p.close();
  }
  await ctx.close();
}

async function preview(browser) {
  const p = watch(await browser.newPage({ viewport: { width: 1300, height: 1400 }, acceptDownloads: true }));
  await p.goto(BASE + "dev/og.html");
  await p.waitForFunction(() => window.__og && window.__og.state !== "loading", null, { timeout: 60000 });
  const err = await p.evaluate(() => window.__og.error);
  if (err) throw new Error(`og: ${err}`);
  const [dl] = await Promise.all([p.waitForEvent("download"), p.click("#dl")]);
  const og = path.join(ROOT, "web", "og-image.png");
  await dl.saveAs(og);
  fs.mkdirSync(OUT, { recursive: true });
  fs.copyFileSync(og, path.join(OUT, "anteprima-1200x627.png"));
  log("web/og-image.png and lancio/anteprima-1200x627.png");
  await p.close();
}

(async () => {
  const what = process.argv[2] || "tutto";
  const browser = await pw.chromium.launch();
  try {
    if (what === "trailer" || what === "tutto") await trailer(browser);
    if (what === "immagini" || what === "tutto") await images(browser);
    if (what === "anteprima" || what === "tutto") await preview(browser);
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
