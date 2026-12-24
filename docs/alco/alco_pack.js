// ALCO pack builder: turns the dashboard's data files (docs/data/*.json) into a PowerPoint deck.
// Runs in the browser (dashboard "ALCO pack" button, with pptxgenjs from a CDN) and in Node
// (alco/build_alco.js). Free and rule-based: every number comes from the hourly data files.
(function (root) {
const FILES = ["econ", "econ_history", "fx", "forecast", "yoy", "hotmoney", "impact", "news", "rumors"];

// ---------- charts drawn as pictures (SVG -> PNG) ----------
// Native PowerPoint charts do not show in iPhone/iPad previews, so every chart is a picture.
const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
function niceTicks(lo, hi, n) {
  if (lo === hi) { lo -= 1; hi += 1; }
  const raw = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((k) => k * mag).find((k) => raw <= k) || 10 * mag;
  const a = Math.floor(lo / step) * step, b = Math.ceil(hi / step) * step;
  const t = [];
  for (let v = a; v <= b + step / 2; v += step) t.push(+v.toFixed(10));
  return t;
}
function svgChart(c, wIn, hIn) {
  const W = wIn * 96, H = hIn * 96, F = "Calibri, Carlito, Arial, sans-serif";
  const fmt = c.fmt || ((v) => String(v));
  const tfmt = c.tickFmt || ((v) => String(+v.toFixed(2)));
  const legendH = c.legend ? 26 : 0;
  const top = 36, bottom = 50 + legendH, left = c.left || (c.kind === "bar" ? 62 : 58), right = c.right || (c.kind === "bar" ? 46 : 18);
  const pw = W - left - right, ph = H - top - bottom;
  const all = [];
  c.series.forEach((s) => s.values.forEach((v) => { if (v !== null && v !== undefined && !isNaN(v)) all.push(v); }));
  let lo = c.yMin !== undefined ? c.yMin : Math.min(0, ...all), hi = Math.max(...all);
  if (c.kind !== "line") { lo = Math.min(0, ...all); hi = Math.max(0, ...all); }
  const ticks = niceTicks(lo, hi, 5);
  lo = ticks[0]; hi = ticks[ticks.length - 1];
  const o = [];
  o.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="${F}">`);
  o.push(`<rect width="${W}" height="${H}" fill="#FFFFFF"/>`);
  o.push(`<text x="${W / 2}" y="20" font-size="16" fill="#14231D" text-anchor="middle">${esc(c.title)}</text>`);
  const n = c.labels.length;
  if (c.kind === "bar") {
    // horizontal bars: categories down, values across
    const X = (v) => left + ((v - lo) / (hi - lo)) * pw;
    ticks.forEach((t) => {
      o.push(`<line x1="${X(t)}" y1="${top}" x2="${X(t)}" y2="${top + ph}" stroke="#E2E8E5" stroke-width="1"/>`);
      o.push(`<text x="${X(t)}" y="${top + ph + 16}" font-size="12" fill="#4A5A53" text-anchor="middle">${esc(tfmt(t))}</text>`);
    });
    const band = ph / n, bh = band * 0.62;
    c.labels.forEach((lab, i) => {
      const v = c.series[0].values[i], y = top + i * band + (band - bh) / 2, col = (c.pointColors && c.pointColors[i]) || c.series[0].color;
      o.push(`<text x="${left - 8}" y="${y + bh / 2 + 4}" font-size="12" fill="#4A5A53" text-anchor="end">${esc(lab)}</text>`);
      if (v === null || v === undefined) return;
      const x0 = X(Math.max(lo, 0)), x1 = X(v);
      o.push(`<rect x="${Math.min(x0, x1)}" y="${y}" width="${Math.max(1, Math.abs(x1 - x0))}" height="${bh}" fill="#${col}"/>`);
      o.push(`<text x="${(v >= 0 ? x1 + 5 : x1 - 5)}" y="${y + bh / 2 + 4}" font-size="12" fill="#14231D" text-anchor="${v >= 0 ? "start" : "end"}">${esc(fmt(v))}</text>`);
    });
    o.push(`<line x1="${X(Math.max(lo, 0))}" y1="${top}" x2="${X(Math.max(lo, 0))}" y2="${top + ph}" stroke="#7C8A84" stroke-width="1"/>`);
    o.push(`<text x="${left + pw / 2}" y="${top + ph + 38}" font-size="12" fill="#7C8A84" text-anchor="middle">${esc(c.xTitle || "")}</text>`);
    o.push(`<text transform="translate(14 ${top + ph / 2}) rotate(-90)" font-size="12" fill="#7C8A84" text-anchor="middle">${esc(c.yTitle || "")}</text>`);
  } else {
    const Y = (v) => top + ph - ((v - lo) / (hi - lo)) * ph;
    ticks.forEach((t) => {
      o.push(`<line x1="${left}" y1="${Y(t)}" x2="${left + pw}" y2="${Y(t)}" stroke="${t === 0 && lo < 0 ? "#7C8A84" : "#E2E8E5"}" stroke-width="1"/>`);
      o.push(`<text x="${left - 8}" y="${Y(t) + 4}" font-size="12" fill="#4A5A53" text-anchor="end">${esc(tfmt(t))}</text>`);
    });
    const band = pw / n, every = c.labelEvery || 1;
    const cx = (i) => left + band * i + band / 2;
    c.labels.forEach((lab, i) => {
      if (i % every !== (n - 1) % every) return;
      o.push(`<text x="${cx(i)}" y="${top + ph + 18}" font-size="12" fill="#4A5A53" text-anchor="middle">${esc(lab)}</text>`);
    });
    if (c.kind === "col") {
      const bw = band * 0.58;
      c.series[0].values.forEach((v, i) => {
        if (v === null || v === undefined) return;
        const col = (c.pointColors && c.pointColors[i]) || c.series[0].color;
        const y0 = Y(Math.max(lo, 0)), y1 = Y(v);
        o.push(`<rect x="${cx(i) - bw / 2}" y="${Math.min(y0, y1)}" width="${bw}" height="${Math.max(1, Math.abs(y1 - y0))}" fill="#${col}"/>`);
        o.push(`<text x="${cx(i)}" y="${v >= 0 ? y1 - 6 : y1 + 15}" font-size="12" fill="#14231D" text-anchor="middle">${esc(fmt(v))}</text>`);
      });
    } else {
      c.series.forEach((s) => {
        let d = "", pen = false;
        s.values.forEach((v, i) => {
          if (v === null || v === undefined) { pen = false; return; }
          d += `${pen ? "L" : "M"}${cx(i).toFixed(1)} ${Y(v).toFixed(1)} `; pen = true;
        });
        o.push(`<path d="${d}" fill="none" stroke="#${s.color}" stroke-width="${s.width || 2.75}" stroke-linejoin="round" stroke-linecap="round"/>`);
        if (c.markers) s.values.forEach((v, i) => { if (v !== null && v !== undefined) o.push(`<circle cx="${cx(i)}" cy="${Y(v)}" r="3.5" fill="#${s.color}"/>`); });
        if (c.endLabels) {
          const i = s.values.map((v) => v !== null && v !== undefined).lastIndexOf(true);
          if (i >= 0) o.push(`<circle cx="${cx(i)}" cy="${Y(s.values[i])}" r="4" fill="#${s.color}"/>`);
        }
      });
      if (c.endLabels) {
        // label the last point of each series, nudged apart so they do not overlap
        const pts = c.series.map((s) => { const i = s.values.map((v) => v !== null && v !== undefined).lastIndexOf(true); return { s, i, y: Y(s.values[i]) }; }).filter((p) => p.i >= 0).sort((a, b) => a.y - b.y);
        for (let k = 1; k < pts.length; k++) if (pts[k].y - pts[k - 1].y < 15) pts[k].y = pts[k - 1].y + 15;
        pts.forEach((p) => o.push(`<text x="${c.right ? cx(p.i) + 8 : cx(p.i) - 8}" y="${c.right ? p.y + 4 : p.y - 8}" font-size="12" font-weight="bold" fill="#${p.s.color}" text-anchor="${c.right ? "start" : "end"}">${esc(fmt(p.s.values[p.i]))}</text>`));
      }
    }
    o.push(`<line x1="${left}" y1="${top + ph}" x2="${left + pw}" y2="${top + ph}" stroke="#7C8A84" stroke-width="1"/>`);
    o.push(`<text x="${left + pw / 2}" y="${top + ph + 38}" font-size="12" fill="#7C8A84" text-anchor="middle">${esc(c.xTitle || "")}</text>`);
    o.push(`<text transform="translate(14 ${top + ph / 2}) rotate(-90)" font-size="12" fill="#7C8A84" text-anchor="middle">${esc(c.yTitle || "")}</text>`);
  }
  if (c.legend) {
    const items = c.series.map((s) => ({ name: s.name, color: s.color, w: 34 + s.name.length * 6.6 }));
    let x = W / 2 - items.reduce((a, b) => a + b.w, 0) / 2;
    const y = H - 12;
    items.forEach((it) => {
      o.push(`<line x1="${x}" y1="${y - 4}" x2="${x + 22}" y2="${y - 4}" stroke="#${it.color}" stroke-width="3"/>`);
      o.push(`<text x="${x + 28}" y="${y}" font-size="12.5" fill="#4A5A53">${esc(it.name)}</text>`);
      x += it.w;
    });
  }
  o.push("</svg>");
  return o.join("");
}
async function buildAlcoPack(D, pptxgen, rasterize) {
const load = (f) => D[f.replace(".json", "")] || null;
const econ = load("econ.json") || { rows: [] };
const hist = (load("econ_history.json") || { series: {} }).series;
const fx = load("fx.json") || { rows: [], usd_rows: [] };
const fc = load("forecast.json") || { items: [] };
const yoy = load("yoy.json") || { rows: [] };
const hot = load("hotmoney.json") || {};
const impact = load("impact.json") || { channels: [] };
const news = load("news.json") || { stories: [] };
const rumors = load("rumors.json") || { stories: [] };

// ---------- helpers ----------
const ind = (sym) => econ.rows.find((r) => r.symbol === "ECONOMICS:" + sym) || {};
const yo = (sym) => yoy.rows.find((r) => r.symbol === "ECONOMICS:" + sym) || {};
const fcs = (k) => fc.items.find((i) => i.key === k) || {};
const num = (v, d = 1) => (v === null || v === undefined || isNaN(v) ? "n/a" : Number(v).toFixed(d));
const bn = (v, d = 1) => (v === null || v === undefined || isNaN(v) ? "n/a" : (v / 1e9).toFixed(d));
const usdBn = (v, d = 1) => (v === null || v === undefined || isNaN(v) ? "n/a" : (v < 0 ? "-" : "") + "$" + (Math.abs(v) / 1e9).toFixed(d) + " bn");
const ymLabel = (s) => { if (!s) return "n/a"; const [y, m] = s.split("-"); return `${MONTHS[+m - 1]} ${y}`; };
const AR_FONT = (typeof process !== "undefined" && process.env && process.env.ARABIC_FONT) || "Arial";
const arOpts = (t) => (isArabic(t) ? { align: "right", rtlMode: true, fontFace: AR_FONT } : { align: "left" });
const sgn = (v, d = 1) => (v === null || v === undefined || isNaN(v) ? "n/a" : (v > 0 ? "+" : "") + Number(v).toFixed(d));
const CAIRO_MS = 2 * 3600 * 1000; // Egypt is UTC+2 in winter
const cairo = (iso) => new Date(new Date(iso).getTime() + CAIRO_MS);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const fmtDate = (d) => `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
const fmtDT = (iso) => {
  const d = cairo(iso);
  return `${fmtDate(d)}, ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")} Cairo`;
};
const asOf = econ.updated || news.updated || new Date().toISOString();
const asOfDate = fmtDate(cairo(asOf));
const isArabic = (s) => /[\u0600-\u06FF]/.test(s || "");
const clip = (s, n) => (s && s.length > n ? s.slice(0, n - 1).trim() + "…" : s || "");

// Month-end resampling of a TradingView series: last value at or before each month.
function monthly(sym, months) {
  const s = (hist["ECONOMICS:" + sym] || []).slice().sort((a, b) => a[0] - b[0]);
  if (!s.length) return { labels: [], values: [] };
  const last = new Date(s[s.length - 1][0] * 1000);
  const labels = [], values = [];
  for (let i = months - 1; i >= 0; i--) {
    const m = new Date(Date.UTC(last.getUTCFullYear(), last.getUTCMonth() - i, 1));
    const end = Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + 1, 1) / 1000;
    let v = null;
    for (const [t, val] of s) { if (t < end) v = val; else break; }
    labels.push(`${MONTHS[m.getUTCMonth()]} ${String(m.getUTCFullYear()).slice(2)}`);
    values.push(v);
  }
  return { labels, values };
}
// Align several series on the same month axis (ending at the latest month of any of them).
function aligned(syms, months) {
  const ends = syms.map((s) => { const a = hist["ECONOMICS:" + s] || []; return a.length ? Math.max(...a.map((x) => x[0])) : 0; });
  const lastT = Math.max(...ends);
  const last = new Date(lastT * 1000);
  const labels = [];
  const out = syms.map(() => []);
  for (let i = months - 1; i >= 0; i--) {
    const m = new Date(Date.UTC(last.getUTCFullYear(), last.getUTCMonth() - i, 1));
    const end = Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + 1, 1) / 1000;
    labels.push(`${MONTHS[m.getUTCMonth()]} ${String(m.getUTCFullYear()).slice(2)}`);
    syms.forEach((s, j) => {
      const arr = (hist["ECONOMICS:" + s] || []).slice().sort((a, b) => a[0] - b[0]);
      let v = null;
      for (const [t, val] of arr) { if (t < end) v = val; else break; }
      out[j].push(v);
    });
  }
  return { labels, out };
}

// ---------- numbers used across the deck ----------
const rate = ind("EGINTR"), infl = ind("EGIRYY"), core = ind("EGCIR"), mom = ind("EGIRMM");
const res = ind("EGFER"), ca = ind("EGCA"), bot = ind("EGBOT"), fdi = ind("EGFDI"), m2 = ind("EGM2"), gdpg = ind("EGGDPYY");
const debt = ind("EGGDG");
const fed = ind("USINTR"), usInfl = ind("USIRYY"), sa = ind("SAINTR"), ae = ind("AEINTR");
const usd = fx.rows.find((r) => r.code === "USD") || { changes: {} };
const realRate = rate.value - infl.value;
const realCore = rate.value - core.value;
const spreadFed = rate.value - fed.value;
const inflYoY = yo("EGIRYY"), resYoY = yo("EGFER"), m2YoY = yo("EGM2");
const fRate = fcs("interest"), fInfl = fcs("inflation"), fUsd = fcs("usd_egp"), fRes = fcs("reserves"), fGdp = fcs("gdp_growth");

// ---------- theme ----------
const THEME = {
  name: "ALM Green",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14231D", lt1: "FFFFFF", dk2: "003D2B", lt2: "F2F8F5",
    accent1: "006A4A", accent2: "C9A24B", accent3: "0B7A57", accent4: "9C7A2E",
    accent5: "B23B3B", accent6: "7C8A84", hlink: "006A4A", folHlink: "9C7A2E",
  },
};
const HEX = { green9: "003D2B", green7: "006A4A", green6: "0B7A57", green1: "E3F1EB", green05: "F2F8F5", gold: "C9A24B", goldD: "9C7A2E", gold05: "FAF4E6", ink: "14231D", ink2: "4A5A53", ink3: "7C8A84", line: "E2E8E5", red: "B23B3B", white: "FFFFFF" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "ALCO Pack - Egypt macro, rates and FX";
pres.subject = "ALCO pack generated from the Egypt economy ALM dashboard";
pres.author = "ALM dashboard";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const W = 13.333, M = 0.6;

const footerText = `ALCO pack  |  Data as of ${fmtDT(asOf)}  |  Sources: TradingView, CBE, World Bank, verified news feeds`;
pres.defineSlideMaster({
  title: "ALCO Title",
  background: { color: HEX.green9 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.3, w: 10.5, h: 1.6, fontSize: 44, bold: true, color: HEX.white, align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.1, w: 10.5, h: 1.2, fontSize: 18, color: HEX.gold, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "ALCO Section",
  background: { color: HEX.green7 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.8, w: 11, h: 1.2, fontSize: 40, bold: true, color: HEX.white, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.0, w: 11, h: 0.8, fontSize: 18, color: HEX.gold05, margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "ALCO Content",
  background: { color: HEX.white },
  margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.75, fontSize: 30, bold: true, color: HEX.green9, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 1.08, w: W - 2 * M, h: 0.45, fontSize: 15, color: HEX.goldD, italic: true, valign: "top", margin: 0 }, text: "" } },
    { text: { text: footerText, options: { x: M, y: 7.05, w: 10.5, h: 0.3, fontSize: 9, color: HEX.ink3, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.55, h: 0.3, fontSize: 9, color: HEX.ink3, align: "right" },
});

let section = "";
function addSection(t) { section = t; pres.addSection({ title: t }); }
function content(title, subtitle) {
  const s = pres.addSlide({ masterName: "ALCO Content", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (subtitle) s.addText(subtitle, { placeholder: "body" });
  return s;
}
function card(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || HEX.green05 }, line: { color: HEX.line, width: 0.75 }, objectName: name });
}
function statCard(s, x, y, w, label, value, sub, subColor, name) {
  card(s, x, y, w, 1.75, HEX.green05, name);
  s.addText(label, { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: 0.32, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true });
  s.addText(value, { x: x + 0.25, y: y + 0.5, w: w - 0.5, h: 0.7, fontSize: 36, bold: true, color: HEX.green9, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(sub, { x: x + 0.25, y: y + 1.22, w: w - 0.5, h: 0.4, fontSize: 12, color: subColor || HEX.ink2, margin: 0, isTextBox: true });
}
function bullets(s, items, x, y, w, h, size) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1, paraSpaceAfter: 8 } })),
    { x, y, w, h, fontSize: size || 15, color: HEX.ink, valign: "top", margin: 0, isTextBox: true });
}

async function chartImage(s, spec, box) {
  const svgText = svgChart(spec, box.w, box.h);
  const data = await rasterize(svgText, Math.round(box.w * 96 * 2), Math.round(box.h * 96 * 2));
  s.addImage({ data, x: box.x, y: box.y, w: box.w, h: box.h, altText: spec.alt || spec.title, objectName: box.name });
}
const dirColor = (d) => (d === "positive" ? HEX.green7 : d === "negative" ? HEX.red : HEX.goldD);
const hdr = (t, align) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.green7 }, align: align || "left" } });

// ---------- auto-written key messages (rule-based) ----------
const msgs = [];
msgs.push(`CBE overnight deposit rate at ${num(rate.value, 2)}% (${rate.change_pct === 0 ? "unchanged" : "changed"}); real rate vs headline inflation is ${sgn(realRate)} pts, so EGP carry stays ${realRate > 3 ? "clearly positive" : realRate > 0 ? "thin but positive" : "negative"}.`);
msgs.push(`Headline inflation ${num(infl.value)}% y/y (${sgn(infl.value - infl.previous)} pts vs prior print); core ${num(core.value)}%. Rule-based outlook: ${(fInfl.call || "n/a").toLowerCase()}, next print ${num(fInfl.forecast)}% (range ${num(fInfl.low)} to ${num(fInfl.high)}%).`);
msgs.push(`USD/EGP ${num(usd.price, 2)}: ${sgn(usd.changes.month, 1)}% over a month, ${sgn(usd.changes.year, 1)}% over a year (EGP weaker when positive). One-month view: ${(fUsd.call || "n/a").toLowerCase()} near ${num(fUsd.forecast, 2)}.`);
msgs.push(`Net international reserves $${bn(res.value)} bn (${sgn(resYoY.change_pct)}% y/y). Reported portfolio flows over 90 days net ${hot.net_90d >= 0 ? "+" : "-"}$${bn(Math.abs(hot.net_90d || 0))} bn.`);
msgs.push(`Rate gap to the Fed is ${num(spreadFed, 2)} pts (Fed ${num(fed.value, 2)}%). Next CBE decision, rule-based call: ${(fRate.call || "n/a").toLowerCase()}.`);

// =====================================================================
// 1. Title
addSection("Overview");
{
  const s = pres.addSlide({ masterName: "ALCO Title", sectionTitle: section });
  s.addText("ALCO Pack: Egypt macro, rates and FX", { placeholder: "title" });
  s.addText(`Asset-Liability Committee briefing  |  ${asOfDate}\nBuilt automatically from the ALM news dashboard`, { placeholder: "body" });
  s.addShape(pres.shapes.OVAL, { x: 10.9, y: 1.4, w: 1.8, h: 1.8, fill: { color: HEX.gold }, line: { color: HEX.gold }, objectName: "title-mark" });
  s.addText("ALM", { x: 10.9, y: 1.4, w: 1.8, h: 1.8, fontSize: 30, bold: true, color: HEX.green9, align: "center", valign: "middle", fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addNotes("Generated from the dashboard's hourly data files. All figures are as of the time on the footer of each slide.");
}

// 2. Executive summary
{
  const s = content("Executive summary", "Where rates, inflation, FX and liquidity stand today");
  const cw = (W - 2 * M - 3 * 0.3) / 4, y = 1.7;
  statCard(s, M, y, cw, "CBE overnight deposit rate", `${num(rate.value, 2)}%`, `Real rate ${sgn(realRate)} pts vs inflation`, HEX.green7, "kpi-rate");
  statCard(s, M + (cw + 0.3), y, cw, "Headline inflation (y/y)", `${num(infl.value)}%`, `${sgn(infl.value - infl.previous)} pts vs prior; core ${num(core.value)}%`, infl.value > infl.previous ? HEX.red : HEX.green7, "kpi-infl");
  statCard(s, M + 2 * (cw + 0.3), y, cw, "USD/EGP", num(usd.price, 2), `${sgn(usd.changes.month)}% 1M  |  ${sgn(usd.changes.year)}% 1Y`, usd.changes.month > 0 ? HEX.red : HEX.green7, "kpi-fx");
  statCard(s, M + 3 * (cw + 0.3), y, cw, "Net international reserves", `$${bn(res.value)} bn`, `${sgn(resYoY.change_pct)}% y/y`, resYoY.change_pct >= 0 ? HEX.green7 : HEX.red, "kpi-res");
  s.addText("Key messages for the committee", { x: M, y: 3.75, w: 8, h: 0.4, fontSize: 18, bold: true, color: HEX.green9, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  bullets(s, msgs, M, 4.2, W - 2 * M, 2.7, 14);
}

// =====================================================================
addSection("Interest rates and inflation");
// 3. Rate vs inflation
{
  const s = content("Policy rate vs inflation", `Real policy rate ${sgn(realRate)} pts on headline, ${sgn(realCore)} pts on core`);
  const a = aligned(["EGINTR", "EGIRYY", "EGCIR"], 36);
  await chartImage(s, { kind: "line", title: "Last 36 months, %", labels: a.labels, labelEvery: 3, legend: true, endLabels: true, fmt: (v) => v.toFixed(1),
    series: [
      { name: "CBE overnight deposit rate", values: a.out[0], color: HEX.green9 },
      { name: "Headline inflation (y/y)", values: a.out[1], color: HEX.gold },
      { name: "Core inflation (y/y)", values: a.out[2], color: HEX.ink3, width: 2 },
    ], xTitle: "Month", yTitle: "Percent", alt: "Line chart of the CBE overnight deposit rate, headline and core inflation over the last 36 months" },
    { x: M, y: 1.65, w: 8.2, h: 5.2, name: "chart-rate-infl" });
  const x2 = 9.2, w2 = W - M - x2;
  card(s, x2, 1.65, w2, 2.45, HEX.gold05, "card-real");
  s.addText("Real policy rate", { x: x2 + 0.25, y: 1.8, w: w2 - 0.5, h: 0.35, fontSize: 13, color: HEX.ink2, margin: 0, isTextBox: true });
  s.addText(`${sgn(realRate)} pts`, { x: x2 + 0.25, y: 2.15, w: w2 - 0.5, h: 0.75, fontSize: 38, bold: true, color: realRate > 0 ? HEX.green9 : HEX.red, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText(`Policy ${num(rate.value, 2)}% minus headline ${num(infl.value)}%. A year ago: ${sgn(yo("EGINTR").year_ago - inflYoY.year_ago)} pts.`, { x: x2 + 0.25, y: 2.95, w: w2 - 0.5, h: 1.0, fontSize: 13, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true });
  bullets(s, [
    `Inflation is ${infl.value > infl.previous ? "re-accelerating" : "easing"}: ${num(inflYoY.year_ago)}% a year ago, ${num(infl.value)}% now.`,
    `Monthly inflation ${num(mom.value)}% (prior ${num(mom.previous)}%).`,
    `Next CBE decision, rule-based call: ${fRate.call || "n/a"} (${fRate.confidence || "n/a"} confidence).`,
  ], x2, 4.35, w2, 2.5, 14);
  s.addNotes((fRate.reasoning || []).join(" "));
}

// 4. Inflation outlook
{
  const s = content("Inflation outlook", `Next print: ${num(fInfl.forecast)}% expected (range ${num(fInfl.low)} to ${num(fInfl.high)}%)`);
  const m = monthly("EGIRMM", 12);
  await chartImage(s, { kind: "col", title: "Monthly inflation, last 12 months (%)", labels: m.labels, fmt: (v) => v.toFixed(1),
    series: [{ name: "Monthly inflation (m/m)", values: m.values, color: HEX.green7 }], pointColors: m.values.map((v) => (v < 0 ? HEX.gold : HEX.green7)),
    xTitle: "Month", yTitle: "% m/m" }, { x: M, y: 1.65, w: 7.4, h: 5.2, name: "chart-mom" });
  const x2 = 8.4, w2 = W - M - x2;
  const rows = [
    [hdr("Measure"), hdr("Latest", "right"), hdr("Prior", "right"), hdr("Year ago", "right")],
    ["Headline y/y", `${num(infl.value)}%`, `${num(infl.previous)}%`, `${num(inflYoY.year_ago)}%`],
    ["Core y/y", `${num(core.value)}%`, `${num(core.previous)}%`, `${num(yo("EGCIR").year_ago)}%`],
    ["Monthly m/m", `${num(mom.value)}%`, `${num(mom.previous)}%`, `${num(yo("EGIRMM").year_ago)}%`],
    ["M2 growth y/y", `${num(m2YoY.change_pct)}%`, "", ""],
  ].map((r, i) => (i === 0 ? r : r.map((c, j) => ({ text: c, options: { align: j ? "right" : "left" } }))));
  s.addTable(rows, { x: x2, y: 1.65, w: w2, colW: [1.6, 0.95, 0.95, 0.83], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.4, objectName: "table-infl" });
  bullets(s, [
    `Rule-based call: ${fInfl.call || "n/a"} (${fInfl.confidence || "n/a"} confidence).`,
    ...(fInfl.reasoning || []).slice(0, 2),
  ], x2, 4.0, w2, 2.9, 13);
}

// =====================================================================
addSection("FX and liquidity");
// 5. FX table
{
  const s = content("Egyptian pound vs major currencies", "EGP per unit of each currency; a positive change means the pound weakened");
  const order = ["USD", "EUR", "GBP", "SAR", "AED", "KWD", "CNY", "CHF", "JPY"];
  const rowsFx = order.map((c) => fx.rows.find((r) => r.code === c)).filter(Boolean);
  const pc = (v) => ({ text: sgn(v, 2) + "%", options: { align: "right", color: v > 0 ? HEX.red : HEX.green7 } });
  const rows = [[hdr("Currency"), hdr("EGP rate", "right"), hdr("1 week", "right"), hdr("1 month", "right"), hdr("6 months", "right"), hdr("1 year", "right")]];
  rowsFx.forEach((r) => rows.push([`${r.code}  ${r.name}`, { text: num(r.price, r.price < 1 ? 4 : 2), options: { align: "right", bold: true } }, pc(r.changes.week), pc(r.changes.month), pc(r.changes["6 months"]), pc(r.changes.year)]));
  s.addTable(rows, { x: M, y: 1.65, w: 7.6, colW: [2.2, 1.2, 1.05, 1.05, 1.05, 1.05], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.42, objectName: "table-fx" });
  await chartImage(s, { kind: "bar", title: "EGP rate change over 1 year (%)", labels: rowsFx.map((r) => r.code), fmt: (v) => v.toFixed(1),
    series: [{ name: "1-year change", values: rowsFx.map((r) => +r.changes.year.toFixed(1)), color: HEX.gold }],
    xTitle: "% change (positive = pound weaker)", yTitle: "Currency" }, { x: 8.5, y: 1.65, w: W - M - 8.5, h: 5.2, name: "chart-fx-1y" });
  s.addNotes(`USD/EGP one-month rule-based view: ${fUsd.call} near ${num(fUsd.forecast, 2)} (range ${num(fUsd.low, 2)} to ${num(fUsd.high, 2)}). ` + (fUsd.reasoning || []).join(" "));
}

// 6. External liquidity
{
  const s = content("External liquidity and reserves", `Reserves $${bn(res.value)} bn, ${sgn(resYoY.change / 1e9)} bn over the year`);
  const r = monthly("EGFER", 24);
  const rv = r.values.map((v) => (v === null ? null : +(v / 1e9).toFixed(2)));
  await chartImage(s, { kind: "line", title: "Net international reserves, last 24 months (USD bn)", labels: r.labels, labelEvery: 3, markers: true, endLabels: true, fmt: (v) => v.toFixed(1),
    yMin: Math.floor(Math.min(...rv.filter((v) => v !== null)) / 5) * 5,
    series: [{ name: "Net international reserves", values: rv, color: HEX.green7 }], xTitle: "Month", yTitle: "USD bn" },
    { x: M, y: 1.65, w: 7.6, h: 5.2, name: "chart-reserves" });
  const x2 = 8.5, w2 = W - M - x2, ch = 1.15, gap = 0.2;
  const facts = [
    ["Current account", usdBn(ca.value), `Quarter to ${ymLabel(yo("EGCA").date)}; prior ${usdBn(ca.previous)}`],
    ["Trade balance (monthly)", usdBn(bot.value), `Exports $${bn(ind("EGEXP").value)} bn, imports $${bn(ind("EGIMP").value)} bn`],
    ["Foreign direct investment", `$${bn(fdi.value)} bn`, `Prior period $${bn(fdi.previous)} bn`],
    ["Money supply M2 (y/y)", `${sgn(m2YoY.change_pct)}%`, `EGP ${(m2.value / 1e12).toFixed(2)} trn`],
  ];
  facts.forEach(([l, v, sub], i) => {
    const y = 1.65 + i * (ch + gap);
    card(s, x2, y, w2, ch, HEX.green05, "fact-" + i);
    s.addText(l, { x: x2 + 0.2, y: y + 0.12, w: w2 * 0.55, h: 0.3, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true });
    s.addText(v, { x: x2 + w2 * 0.5, y: y + 0.08, w: w2 * 0.5 - 0.2, h: 0.5, fontSize: 22, bold: true, color: HEX.green9, align: "right", margin: 0, fontFace: THEME.headFontFace, isTextBox: true });
    s.addText(sub, { x: x2 + 0.2, y: y + 0.62, w: w2 - 0.4, h: 0.42, fontSize: 11, color: HEX.ink3, margin: 0, isTextBox: true });
  });
}

// 7. Hot money
{
  const s = content("Portfolio flows (hot money)", `Reported net flows over 90 days: ${hot.net_90d >= 0 ? "+" : "-"}$${bn(Math.abs(hot.net_90d || 0), 2)} bn from ${hot.flows_90d || 0} news reports`);
  const flows = (hot.flows || []).slice().sort((a, b) => a.published.localeCompare(b.published));
  if (flows.length) {
    await chartImage(s, { kind: "col", title: "Reported foreign flows into EGP debt (USD bn)", labels: flows.map((f) => fmtDate(cairo(f.published)).replace(/ \d{4}$/, "")), fmt: (v) => v.toFixed(2),
      series: [{ name: "Reported flow", values: flows.map((f) => +((f.kind === "outflow" ? -1 : 1) * f.amount_usd / 1e9).toFixed(2)), color: HEX.green7 }],
      pointColors: flows.map((f) => (f.kind === "outflow" ? HEX.red : HEX.green7)), xTitle: "Report date (green = inflow, red = outflow)", yTitle: "USD bn" },
      { x: M, y: 1.65, w: 6.2, h: 5.2, name: "chart-hot" });
  }
  const x2 = 7.1, w2 = W - M - x2;
  s.addText("Latest reports", { x: x2, y: 1.65, w: w2, h: 0.4, fontSize: 18, bold: true, color: HEX.green9, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  const items = [];
  if (hot.total) items.push({ t: `Foreign holdings of local debt: about $${bn(hot.total.amount_usd, 0)} bn (${fmtDate(cairo(hot.total.published))}, ${hot.total.source})`, src: hot.total.title });
  flows.slice().reverse().slice(0, 4).forEach((f) => items.push({ t: `${f.kind === "outflow" ? "Outflow" : "Inflow"} $${bn(f.amount_usd, 2)} bn  |  ${fmtDate(cairo(f.published))}  |  ${f.source}`, src: f.title }));
  let y = 2.15;
  items.slice(0, 5).forEach((it) => {
    s.addText(it.t, { x: x2, y, w: w2, h: 0.32, fontSize: 13, bold: true, color: HEX.ink, margin: 0, isTextBox: true });
    s.addText(clip(it.src, 95), { x: x2, y: y + 0.32, w: w2, h: 0.5, fontSize: 12, color: HEX.ink2, margin: 0, valign: "top", ...arOpts(it.src), isTextBox: true });
    y += 0.95;
  });
  s.addNotes("TradingView publishes no hot money series, so these figures are extracted from news reports. Amounts are as reported by each outlet and are not official CBE data.");
}

// =====================================================================
addSection("Global drivers and outlook");
// 8. Global and Gulf
{
  const s = content("Global and Gulf drivers", impact.overall || "");
  const pr = (r) => ({ text: `${num(r.value, 2)}%`, options: { align: "right" } });
  const rows = [
    [hdr("Economy"), hdr("Policy rate", "right"), hdr("Inflation", "right"), hdr("Gap vs EGP rate", "right")],
    ["Egypt", pr(rate), { text: `${num(infl.value)}%`, options: { align: "right" } }, { text: "", options: {} }],
    ["United States", pr(fed), { text: `${num(usInfl.value)}%`, options: { align: "right" } }, { text: `${num(rate.value - fed.value, 2)} pts`, options: { align: "right" } }],
    ["Saudi Arabia", pr(sa), { text: `${num(ind("SAIRYY").value)}%`, options: { align: "right" } }, { text: `${num(rate.value - sa.value, 2)} pts`, options: { align: "right" } }],
    ["UAE", pr(ae), { text: `${num(ind("AEIRYY").value)}%`, options: { align: "right" } }, { text: `${num(rate.value - ae.value, 2)} pts`, options: { align: "right" } }],
  ];
  s.addTable(rows, { x: M, y: 1.65, w: 5.4, colW: [1.6, 1.2, 1.1, 1.5], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.42, objectName: "table-rates" });
  s.addText("How outside news reaches Egypt", { x: 6.4, y: 1.6, w: 6.3, h: 0.4, fontSize: 16, bold: true, color: HEX.green9, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  const ch = impact.channels.slice(0, 7);
  ch.forEach((c, i) => {
    const y = 2.05 + i * 0.68;
    s.addShape(pres.shapes.OVAL, { x: 6.4, y: y + 0.08, w: 0.22, h: 0.22, fill: { color: dirColor(c.direction) }, line: { color: dirColor(c.direction) }, objectName: "dot-" + i });
    s.addText(c.channel, { x: 6.75, y, w: 5.95, h: 0.32, fontSize: 12, bold: true, color: HEX.ink, margin: 0, isTextBox: true });
    s.addText(`${c.direction[0].toUpperCase() + c.direction.slice(1)} (${c.stories} stories): ${clip(c.assessment, 90)}`, { x: 6.75, y: y + 0.3, w: 5.95, h: 0.34, fontSize: 10.5, color: HEX.ink2, margin: 0, isTextBox: true });
  });
  s.addText("Green dot supportive, red dot pressure, gold dot mixed. Read from the last days of US and Gulf news by keyword rules.", { x: M, y: 4.05, w: 5.4, h: 0.7, fontSize: 11, color: HEX.ink3, margin: 0, isTextBox: true });
}

// 9. Outlook table
{
  const s = content("Rule-based outlook", `Latest value, short-term projection and range, from momentum plus ${fc.window_days || 30} days of news (${fc.stories_read || 0} stories read)`);
  const fmtV = (it, v) => (v === null || v === undefined ? "n/a" : it.unit === "usd" ? `$${bn(v, 2)} bn` : it.unit === "egp_rate" ? num(v, 2) : `${num(v, 2)}%`);
  const callColor = (c) => (/up/i.test(c) ? HEX.goldD : /down|cut/i.test(c) ? HEX.green7 : HEX.ink);
  const rows = [[hdr("Indicator"), hdr("What is projected"), hdr("Latest", "right"), hdr("Projection", "right"), hdr("Range", "right"), hdr("Call", "center"), hdr("Confidence")]];
  fc.items.forEach((it) => rows.push([
    { text: it.label, options: { bold: true } }, it.target,
    { text: fmtV(it, it.latest), options: { align: "right" } },
    { text: fmtV(it, it.forecast), options: { align: "right", bold: true } },
    { text: `${fmtV(it, it.low)} to ${fmtV(it, it.high)}`, options: { align: "right" } },
    { text: it.call, options: { align: "center", bold: true, color: callColor(it.call) } }, it.confidence,
  ]));
  s.addTable(rows, { x: M, y: 1.7, w: W - 2 * M, colW: [2.0, 2.75, 1.25, 1.35, 2.3, 0.9, 1.58], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.55, valign: "middle", objectName: "table-outlook" });
  card(s, M, 5.45, W - 2 * M, 1.35, HEX.gold05, "card-method");
  s.addText([
    { text: "How these are made: ", options: { bold: true } },
    { text: "latest TradingView value plus half of its last move, nudged by the direction of the last 30 days of verified news (weighted by importance and age). They are free, transparent rules, not an econometric model: use them as a starting point for discussion, not as a house view." },
  ], { x: M + 0.25, y: 5.55, w: W - 2 * M - 0.5, h: 1.15, fontSize: 13, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true });
}

// 10. ALM implications
{
  const s = content("Balance sheet implications for discussion", "Points generated from the data by fixed rules, for the committee to confirm or reject");
  const pts = [];
  const hold = /hold/i.test(fRate.call || "");
  pts.push({ h: "Repricing gap", t: hold ? `Rates expected on hold at ${num(rate.value, 2)}% with inflation ${infl.value > infl.previous ? "rising" : "easing"}: ${infl.value > infl.previous ? "little room for cuts near term; no rush to lock in long fixed-rate funding" : "cuts are possible later; consider locking longer fixed-rate assets"}.` : `A move to ${num(fRate.forecast, 2)}% is projected: review the repricing gap for the 0 to 3 month bucket.` });
  pts.push({ h: "EGP liquidity and deposits", t: `Real rate ${sgn(realRate)} pts keeps EGP deposits attractive; M2 growing ${num(m2YoY.change_pct)}% y/y. Watch deposit pricing against T-bill yields.` });
  pts.push({ h: "FX position", t: `EGP moved ${sgn(usd.changes.month)}% vs USD in a month and ${sgn(usd.changes["6 months"])}% in six months. Projection ${num(fUsd.low, 2)} to ${num(fUsd.high, 2)}: size the open FX position and FX liquidity buffer to that range.` });
  pts.push({ h: "Funding concentration", t: `Reported portfolio flows net ${hot.net_90d >= 0 ? "+" : "-"}$${bn(Math.abs(hot.net_90d || 0))} bn in 90 days; Fed at ${num(fed.value, 2)}%. Outflow risk argues for a larger FX buffer and stress-testing hot money reversals.` });
  const cw = (W - 2 * M - 0.3) / 2, chh = 2.4;
  pts.forEach((p, i) => {
    const x = M + (i % 2) * (cw + 0.3), y = 1.7 + Math.floor(i / 2) * (chh + 0.3);
    card(s, x, y, cw, chh, i % 3 === 0 ? HEX.green05 : HEX.gold05, "impl-" + i);
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5, fill: { color: HEX.green7 }, line: { color: HEX.green7 }, objectName: "impl-num-" + i });
    s.addText(String(i + 1), { x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: HEX.white, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(p.h, { x: x + 0.95, y: y + 0.25, w: cw - 1.2, h: 0.5, fontSize: 18, bold: true, color: HEX.green9, valign: "middle", fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
    s.addText(p.t, { x: x + 0.3, y: y + 0.9, w: cw - 0.6, h: chh - 1.05, fontSize: 14, color: HEX.ink, valign: "top", margin: 0, isTextBox: true });
  });
}

// =====================================================================
addSection("Market intelligence");
// 11. Top news
const recent = (arr, hours) => arr.filter((x) => Date.now() - new Date(x.published).getTime() < hours * 3600e3 || true);
{
  const s = content("Top market news", "Highest-ranked verified stories from the Egypt news tab");
  const top = recent(news.stories, 72).slice().sort((a, b) => (b.importance || 0) - (a.importance || 0)).slice(0, 7);
  const rows = [[hdr("Headline"), hdr("Source"), hdr("Published", "right"), hdr("Score", "right")]];
  top.forEach((t) => rows.push([
    { text: clip(t.title, 110), options: { ...arOpts(t.title), hyperlink: { url: t.link } } },
    { text: t.source, options: isArabic(t.source) ? { fontFace: AR_FONT } : {} }, { text: fmtDT(t.published).replace(/ \d{4},/, ","), options: { align: "right" } },
    { text: String(t.importance || ""), options: { align: "right", bold: true } },
  ]));
  s.addTable(rows, { x: M, y: 1.65, w: W - 2 * M, colW: [7.6, 1.8, 2.0, 0.73], fontSize: 12, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.5, valign: "middle", objectName: "table-news" });
  s.addNotes("Headlines link to the original article. Arabic headlines are kept in their original language.");
}

// 12. Rumors watchlist
{
  const s = content("Rumors and expectations watchlist", "Unconfirmed reports from the last 3 days, ranked by plausibility (0 to 100)");
  const top = rumors.stories.slice().sort((a, b) => (b.plausibility || 0) - (a.plausibility || 0) || (b.importance || 0) - (a.importance || 0)).slice(0, 7);
  const rows = [[hdr("Report"), hdr("Type"), hdr("Source"), hdr("Plausibility", "right")]];
  top.forEach((t) => rows.push([
    { text: clip(t.title, 105), options: { ...arOpts(t.title), hyperlink: { url: t.link } } },
    t.rumor || "", { text: t.source, options: isArabic(t.source) ? { fontFace: AR_FONT } : {} },
    { text: `${t.plausibility}`, options: { align: "right", bold: true, color: t.plausibility >= 60 ? HEX.green7 : HEX.goldD } },
  ]));
  s.addTable(rows, { x: M, y: 1.65, w: W - 2 * M, colW: [7.3, 1.9, 1.7, 1.23], fontSize: 12, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, rowH: 0.5, valign: "middle", objectName: "table-rumors" });
}

// 13. Sources
{
  const s = content("Data sources and method", "Everything in this pack is built automatically and free of charge");
  const src = [
    ["Rates, inflation, reserves, trade, M2", "TradingView economic data (ECONOMICS:EG*), refreshed hourly"],
    ["Exchange rates", "TradingView FX quotes (FX_IDC); Gulf crosses via USD"],
    ["Portfolio flows", "Extracted from verified news reports (no official free series)"],
    ["Outlook", "Rule-based: momentum plus 30 days of news direction"],
    ["News and rumors", `${(news.sources || []).length} whitelisted Arabic and English outlets; each story's real date checked`],
  ];
  src.forEach(([a, b], i) => {
    const y = 1.75 + i * 0.95;
    s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.08, w: 0.45, h: 0.45, fill: { color: HEX.gold }, line: { color: HEX.gold }, objectName: "src-dot-" + i });
    s.addText(String(i + 1), { x: M, y: y + 0.08, w: 0.45, h: 0.45, fontSize: 14, bold: true, color: HEX.green9, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(a, { x: M + 0.7, y, w: 11, h: 0.35, fontSize: 16, bold: true, color: HEX.green9, margin: 0, isTextBox: true });
    s.addText(b, { x: M + 0.7, y: y + 0.36, w: 6.8, h: 0.35, fontSize: 14, color: HEX.ink2, margin: 0, isTextBox: true });
  });
  const x2 = 8.5, w2 = W - M - x2;
  card(s, x2, 1.75, w2, 4.6, HEX.green05, "card-refresh");
  s.addText("Always the latest pack", { x: x2 + 0.3, y: 1.95, w: w2 - 0.6, h: 0.45, fontSize: 18, bold: true, color: HEX.green9, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  bullets(s, [
    "The dashboard rebuilds this pack with every hourly update.",
    "Download it from the ALCO pack button on the dashboard.",
    "Figures are as of the time in the footer; check them against official CBE releases before external use.",
  ], x2 + 0.3, 2.55, w2 - 0.6, 3.6, 14);
}

return { pres, THEME, fileName: `ALCO_pack_${cairo(asOf).toISOString().slice(0, 10)}.pptx` };
}
// Finish the file pptxgenjs wrote: our theme colors, a chart-axis fix PowerPoint would otherwise
// "repair", no folder entries in the ZIP (they upset cloud co-editing), and compression.
const SLOTS = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
async function finishDeck(data, THEME, JSZip, type) {
  const zip = await JSZip.loadAsync(data);
  const part = "ppt/theme/theme1.xml";
  if (zip.file(part)) {
    const scheme = `<a:clrScheme name="${THEME.name}">` + SLOTS.map((k) => `<a:${k}><a:srgbClr val="${THEME.colors[k]}"/></a:${k}>`).join("") + "</a:clrScheme>";
    const xml = await zip.file(part).async("string");
    zip.file(part, xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme).replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, h) => `${h}${THEME.name}"`));
  }
  for (const name of Object.keys(zip.files)) {
    if (!name.endsWith(".xml") || zip.files[name].dir) continue;
    const xml = await zip.file(name).async("string");
    if (xml.includes('<c:crossesAt val="autoZero"/>')) zip.file(name, xml.split('<c:crossesAt val="autoZero"/>').join('<c:crosses val="autoZero"/>'));
  }
  for (const name of Object.keys(zip.files)) if (zip.files[name].dir) delete zip.files[name];
  return zip.generateAsync({ type, compression: "DEFLATE", mimeType: "application/vnd.openxmlformats-officedocument.presentationml.presentation" });
}
const api = { buildAlcoPack, finishDeck, svgChart, FILES };
if (typeof module !== "undefined" && module.exports) module.exports = api;
else root.AlcoPack = api;
})(typeof window !== "undefined" ? window : this);
