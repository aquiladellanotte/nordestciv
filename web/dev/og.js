// Link-preview image: the whole map on the right (the app's renderer, via the trailer's stage), the site's name,
// subtitle and address on the left, and a small Virtualux credit. Every text comes from js/strings.js `site`.
// Automation: window.__og = {state: "loading" | "ready" | "error", png: dataURL}.
import { loadStage } from "./trailer/stage.js";
import { t } from "../js/strings.js";
import { drawIcon, hasIcon } from "../js/icons.js";

const W = 1200, H = 627;
const SERIF = '"Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif';
const SANS = '-apple-system, "Helvetica Neue", "Segoe UI", system-ui, sans-serif';
const BG = "#0b1520";
const OG = (window.__og = { state: "loading" });
const $ = (id) => document.getElementById(id);
const spacing = (ctx, px) => { if ("letterSpacing" in ctx) ctx.letterSpacing = `${px}px`; };

function img(src) {
  return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error(src)); i.src = src; });
}

/** Wrap `text` into lines no wider than maxW at the current font. */
function wrap(ctx, text, maxW) {
  const out = [];
  let line = "";
  for (const word of text.split(" ")) {
    const next = line ? `${line} ${word}` : word;
    if (line && ctx.measureText(next).width > maxW) { out.push(line); line = word; } else line = next;
  }
  if (line) out.push(line);
  return out;
}

async function draw() {
  const stage = await loadStage("../data/");
  const logo = await img("../img/virtualux-logo.png").catch(() => null);
  const cv = $("og"), ctx = cv.getContext("2d");
  ctx.fillStyle = BG;
  ctx.fillRect(0, 0, W, H);

  // --- the map: the land fills the right part of the card, at 2× for crisp art --------------------------------------
  const { w } = stage, g = w.grid;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let i = 0; i < g.size; i++) {
    if (w.raw.owner[i] < 0) continue;
    x0 = Math.min(x0, g.cx(i)); x1 = Math.max(x1, g.cx(i)); y0 = Math.min(y0, g.cy(i)); y1 = Math.max(y1, g.cy(i));
  }
  const MX = 470, MW = W - MX; // map area: x from MX to the right edge
  const SS = 2, dpr = 1.25;
  const mapCv = document.createElement("canvas");
  mapCv.width = MW * SS; mapCv.height = H * SS;
  const cssW = MW / dpr, cssH = H / dpr;
  const s = Math.min((cssW * 0.92) / (x1 - x0 + 2 * g.R), (cssH * 0.94) / (y1 - y0 + 2 * g.R));
  stage.render(mapCv, { x: (x0 + x1) / 2 + 4 / s, y: (y0 + y1) / 2, rpx: s * g.R, dpr: dpr * SS, banners: true, resources: false, labels: true });
  ctx.drawImage(mapCv, MX, 0, MW, H);
  // fade the map (and the world's hard edge) into the dark on the left, and a little at the other edges
  const fade = (gx0, gx1, a0, a1, vertical = false) => {
    const gr = vertical ? ctx.createLinearGradient(0, gx0, 0, gx1) : ctx.createLinearGradient(gx0, 0, gx1, 0);
    gr.addColorStop(0, `rgba(11,21,32,${a0})`); gr.addColorStop(1, `rgba(11,21,32,${a1})`);
    ctx.fillStyle = gr;
    if (vertical) ctx.fillRect(MX, Math.min(gx0, gx1), MW, Math.abs(gx1 - gx0)); else ctx.fillRect(Math.min(gx0, gx1), 0, Math.abs(gx1 - gx0), H);
  };
  const [ex0] = [(MX + MW / 2) + (0 - (x0 + x1) / 2 - 4 / s) * s * dpr];
  const ex1 = (MX + MW / 2) + (w.raw.width - (x0 + x1) / 2 - 4 / s) * s * dpr;
  fade(MX, Math.max(MX + 70, ex0 + 70), 1, 0);
  if (ex1 < W) { ctx.fillStyle = BG; ctx.fillRect(ex1, 0, W - ex1, H); fade(ex1, ex1 - 110, 1, 0); }
  fade(0, 40, 0.8, 0, true);
  fade(H, H - 40, 0.8, 0, true);

  // --- the words --------------------------------------------------------------------------------------------------
  const L = 64;
  // emblem: the app's mountain in a gold ring
  const ey = 150, er = 34;
  ctx.beginPath(); ctx.arc(L + er, ey, er + 3, 0, Math.PI * 2); ctx.fillStyle = "#120d06"; ctx.fill();
  ctx.beginPath(); ctx.arc(L + er, ey, er, 0, Math.PI * 2); ctx.fillStyle = "#c9a45c"; ctx.fill();
  ctx.beginPath(); ctx.arc(L + er, ey, er * 0.86, 0, Math.PI * 2); ctx.fillStyle = "#1b2838"; ctx.fill();
  if (hasIcon("l-altitude")) drawIcon(ctx, "l-altitude", L + er, ey, er * 1.1, { medallion: false, shadow: false, color: "#f3e6c4" });
  // name
  ctx.textBaseline = "alphabetic";
  ctx.textAlign = "left";
  const name = t("site.name").toUpperCase();
  let px = 96;
  ctx.font = `bold ${px}px ${SERIF}`;
  spacing(ctx, px * 0.06);
  while (ctx.measureText(name).width > MX - L - 10 && px > 50) { px -= 2; ctx.font = `bold ${px}px ${SERIF}`; spacing(ctx, px * 0.06); }
  const ny = 290;
  const gr = ctx.createLinearGradient(0, ny - px * 0.8, 0, ny + px * 0.1);
  gr.addColorStop(0, "#fff0c4"); gr.addColorStop(0.45, "#ecd08e"); gr.addColorStop(0.55, "#c9a45c"); gr.addColorStop(1, "#8f6a2c");
  ctx.shadowColor = "rgba(0,0,0,.8)"; ctx.shadowBlur = 16;
  ctx.fillStyle = gr;
  ctx.fillText(name, L, ny);
  ctx.shadowBlur = 0;
  spacing(ctx, 0);
  ctx.fillStyle = "#c9a45c";
  ctx.fillRect(L, ny + 22, 120, 3);
  // subtitle, two lines
  let sp = 38, lines;
  for (; sp >= 24; sp -= 1) {
    ctx.font = `italic ${sp}px ${SERIF}`;
    lines = wrap(ctx, t("site.subtitle"), MX - L - 16);
    if (lines.length <= 2) break;
  }
  ctx.fillStyle = "#efe4c6";
  lines.forEach((ln, k) => ctx.fillText(ln, L, ny + 76 + k * sp * 1.22));
  // address
  ctx.font = `600 30px ${SANS}`;
  ctx.fillStyle = "#ecd08e";
  spacing(ctx, 0.5);
  ctx.fillText(t("site.shortUrl"), L, 520);
  spacing(ctx, 0);
  // credit: «Realizzato da» + the Virtualux logo (the logo file is green lettering on transparent; its letters sit
  // in the middle of the canvas, cropped here)
  ctx.font = `500 22px ${SANS}`;
  ctx.fillStyle = "#b9ab88";
  const lead = "Realizzato da";
  ctx.fillText(lead, L, 572);
  const lx = L + ctx.measureText(lead).width + 10;
  if (logo) {
    const sx = logo.width * 0.075, sy = logo.height * 0.385, sw = logo.width * 0.83, sh = logo.height * 0.23;
    const hgt = 30, wid = (sw / sh) * hgt;
    ctx.drawImage(logo, sx, sy, sw, sh, lx, 572 - hgt * 0.78, wid, hgt);
  } else {
    ctx.font = `bold 22px ${SANS}`;
    ctx.fillStyle = "#00ff80";
    ctx.fillText("Virtualux", lx, 572);
  }
  // thin gold frame, as on the share images
  ctx.strokeStyle = "rgba(201,164,92,.85)";
  ctx.lineWidth = 2;
  ctx.strokeRect(1, 1, W - 2, H - 2);

  OG.png = cv.toDataURL("image/png");
  $("small").src = OG.png;
  $("dl").disabled = false;
  $("status").textContent = "Ready.";
  OG.state = "ready";
}

$("dl").addEventListener("click", () => {
  const a = document.createElement("a");
  a.href = OG.png;
  a.download = "og-image.png";
  a.click();
});
draw().catch((err) => {
  OG.state = "error";
  OG.error = String(err.stack || err);
  $("status").textContent = `Failed: ${err.message}`;
});
