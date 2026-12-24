// Global economy presentation: turns the dashboard's data files into a PowerPoint deck about the
// world economy. Same rules as the ALCO pack (alco_pack.js, which must be loaded first): built in
// the browser or in Node, every number comes from the hourly data files, charts are pictures.
(function (root) {
const alco = typeof module !== "undefined" && module.exports ? require("./alco_pack.js") : root.AlcoPack;
const { svgChart, finishDeck } = alco;
const FILES = ["global", "impact", "world", "us"];

const THEME = {
  name: "ALM Green", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: {
    dk1: "14231D", lt1: "FFFFFF", dk2: "003D2B", lt2: "F2F8F5",
    accent1: "006A4A", accent2: "C9A24B", accent3: "0B7A57", accent4: "9C7A2E",
    accent5: "B23B3B", accent6: "7C8A84", hlink: "006A4A", folHlink: "9C7A2E",
  },
};
const HEX = { green9: "003D2B", green7: "006A4A", green05: "F2F8F5", gold: "C9A24B", goldD: "9C7A2E", gold05: "FAF4E6", ink: "14231D", ink2: "4A5A53", ink3: "7C8A84", line: "E2E8E5", red: "B23B3B", blue: "2F6DA8", white: "FFFFFF" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const W = 13.333, M = 0.6, TOP = 1.65;
// One color per economy, used on every chart
const MAJORS = [["US", "United States", HEX.green9], ["EU", "Euro area", HEX.gold], ["GB", "United Kingdom", HEX.blue], ["JP", "Japan", HEX.red], ["CN", "China", HEX.ink3]];

const has = (v) => v !== null && v !== undefined && !isNaN(v);
const num = (v, d = 1) => (has(v) ? Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) : "n/a");
const pct = (v, d = 1) => (has(v) ? num(v, d) + "%" : "n/a");
const sgn = (v, d = 1) => (has(v) ? (+Number(v).toFixed(d) > 0 ? "+" : "") + num(+Number(v).toFixed(d) || 0, d) : "n/a");
const clip = (s, n) => (s && s.length > n ? s.slice(0, n - 1).trim() + "…" : s || "");
const isArabic = (s) => /[\u0600-\u06FF]/.test(s || "");
const cairo = (iso) => new Date(new Date(iso).getTime() + 2 * 3600 * 1000);
const fmtDate = (d) => `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
const hhmm = (d) => `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
const listOf = (a) => (a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]);

async function buildGlobalPack(D, pptxgen, rasterize) {
const g = D.global;
if (!g || !g.economies || !g.markets) throw new Error("World data is not available yet");
const history = g.history || {}, weo = g.imf_outlook, wb = g.world_growth || {};
const eco = (code) => g.economies.find((e) => e.code === code) || {};
const val = (code, k) => (eco(code)[k] || {}).value;
const mkt = (key) => g.markets.find((m) => m.key === key) || { changes: {} };
const chg = (key, span) => mkt(key).changes[span];
// Yields are compared in basis points, not in percent of the yield
const bps = (m, span) => (has(m.price) && has(m.changes[span]) ? (m.price - m.price / (1 + m.changes[span] / 100)) * 100 : null);
const asOf = g.updated, asOfTxt = `${fmtDate(cairo(asOf))}, ${hhmm(cairo(asOf))} Cairo`;

// Several monthly series on one time axis, each month holding the last known value.
function aligned(keys, months) {
  // Some monthly bars start on the last evening of the month before: two days later is always the right month
  const series = keys.map((k) => (history[k] || []).map(([t, v]) => [t + 2 * 86400, v]).sort((a, b) => a[0] - b[0]));
  const last = new Date(Math.max(...series.map((s) => (s.length ? s[s.length - 1][0] : 0))) * 1000);
  const labels = [], out = keys.map(() => []);
  for (let i = months - 1; i >= 0; i--) {
    const m = new Date(Date.UTC(last.getUTCFullYear(), last.getUTCMonth() - i, 1));
    const end = Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + 1, 1) / 1000;
    labels.push(`${MONTHS[m.getUTCMonth()]} ${String(m.getUTCFullYear()).slice(2)}`);
    series.forEach((s, j) => { let v = null; for (const [t, x] of s) { if (t < end) v = x; else break; } out[j].push(v); });
  }
  return { labels, out };
}

// ---------- slides ----------
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Global economy briefing";
pres.subject = "Global economy presentation generated from the ALM dashboard";
pres.author = "ALM dashboard";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.defineSlideMaster({
  title: "Global Title", background: { color: HEX.green9 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.3, w: 10, h: 1.6, fontSize: 44, bold: true, color: HEX.white, align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.1, w: 10, h: 1.2, fontSize: 18, color: HEX.gold, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Global Content", background: { color: HEX.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.75, fontSize: 28, bold: true, color: HEX.green9, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 1.08, w: W - 2 * M, h: 0.45, fontSize: 15, color: HEX.goldD, valign: "top", margin: 0 }, text: "" } },
    { text: { text: `Global economy briefing  |  Data as of ${asOfTxt}  |  Sources: TradingView, World Bank, IMF, verified news feeds`, options: { x: M, y: 7.05, w: 10.5, h: 0.3, fontSize: 9, color: HEX.ink3, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.55, h: 0.3, fontSize: 9, color: HEX.ink3, align: "right" },
});
let section = "";
const addSection = (t) => { section = t; pres.addSection({ title: t }); };
function content(title, subtitle) {
  const s = pres.addSlide({ masterName: "Global Content", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(subtitle, { placeholder: "body" });
  return s;
}
const text = (s, t, x, y, w, h, o) => s.addText(t, { x, y, w, h, fontSize: 13, color: HEX.ink, margin: 0, isTextBox: true, ...o });
const heading = (s, t, x, y, w) => text(s, t, x, y, w, 0.4, { fontSize: 18, bold: true, color: HEX.green9, fontFace: THEME.headFontFace });
function card(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: HEX.line, width: 0.75 }, objectName: name });
}
function statCard(s, x, y, w, label, value, sub, name) {
  card(s, x, y, w, 1.75, HEX.green05, name);
  text(s, label, x + 0.25, y + 0.18, w - 0.5, 0.32, { color: HEX.ink2 });
  text(s, value, x + 0.25, y + 0.5, w - 0.5, 0.7, { fontSize: 34, bold: true, color: HEX.green9, fontFace: THEME.headFontFace });
  text(s, sub, x + 0.25, y + 1.22, w - 0.5, 0.4, { fontSize: 12, color: HEX.ink2 });
}
function bullets(s, items, x, y, w, h, size) {
  text(s, items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1, paraSpaceAfter: 8 } })), x, y, w, h, { fontSize: size || 14, valign: "top" });
}
const hdr = (t, align) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.green7 }, align: align || "left" } });
const cell = (t, o) => ({ text: t, options: { align: "right", ...o } });
const table = (s, rows, x, y, colW, rowH, name, size) => s.addTable(rows, { x, y, w: colW.reduce((a, b) => a + b, 0), colW, rowH, fontSize: size || 13, color: HEX.ink, valign: "middle", border: { type: "solid", pt: 0.5, color: HEX.line }, objectName: name });
async function chart(s, spec, x, y, w, h, name) {
  const data = await rasterize(svgChart(spec, w, h), Math.round(w * 192), Math.round(h * 192));
  s.addImage({ data, x, y, w, h, altText: spec.alt || spec.title, objectName: name });
}
const lineChart = (s, title, keys, months, box, opt) => {
  const a = aligned(keys.map((k) => k.key), months);
  return chart(s, { kind: "line", title, labels: a.labels, labelEvery: opt.every || 6, legend: keys.length > 1, endLabels: true, right: 52,
    fmt: (v) => num(v, opt.d === undefined ? 1 : opt.d), tickFmt: (v) => num(v, Number.isInteger(v) ? 0 : 1), yMin: opt.yMin,
    series: keys.map((k, i) => ({ name: k.name, color: k.color, values: a.out[i] })), xTitle: "Month", yTitle: opt.y }, box[0], box[1], box[2], box[3], opt.name);
};
const majorKeys = (suffix) => MAJORS.filter(([c]) => (history[`ECONOMICS:${c}${suffix}`] || []).length).map(([c, name, color]) => ({ key: `ECONOMICS:${c}${suffix}`, name, color }));

// ---------- readings used in several places ----------
const moved = (k, dir) => g.economies.filter((e) => e[k] && has(e[k].previous) && Math.sign(+(e[k].value - e[k].previous).toFixed(2)) === dir);
const hiked = moved("rate", 1), cut = moved("rate", -1), inflUp = moved("inflation", 1), inflDown = moved("inflation", -1);
const real = (e) => (e.rate && e.inflation ? e.rate.value - e.inflation.value : null);
const us10 = mkt("us10y"), us2 = mkt("us2y"), curve = has(us10.price) && has(us2.price) ? us10.price - us2.price : null;
const world = weo && weo.growth[0][1];
const wy = weo && weo.years;
const stocks = g.markets.filter((m) => m.group === "Stocks" && has(m.changes.year));
const best = stocks.slice().sort((a, b) => b.changes.year - a.changes.year);
const dir = (v, up, down, flat) => (v > 0.05 ? up : v < -0.05 ? down : flat);
const cap = (t) => t[0].toUpperCase() + t.slice(1);

// 1. Title
addSection("Overview");
{
  const s = pres.addSlide({ masterName: "Global Title", sectionTitle: section });
  s.addText("Global economy briefing", { placeholder: "title" });
  s.addText(`Growth, interest rates, inflation and markets  |  ${fmtDate(cairo(asOf))}\nBuilt automatically from the ALM news dashboard`, { placeholder: "body" });
  s.addShape(pres.shapes.OVAL, { x: 10.9, y: 1.4, w: 1.8, h: 1.8, fill: { color: HEX.gold }, line: { color: HEX.gold }, objectName: "title-mark" });
  text(s, "ALM", 10.9, 1.4, 1.8, 1.8, { fontSize: 30, bold: true, color: HEX.green9, align: "center", valign: "middle", fontFace: THEME.headFontFace });
}

// 2. Executive summary
{
  const s = content("Executive summary", "The world economy today in four numbers and five messages");
  const cw = (W - 2 * M - 0.9) / 4, at = (i) => M + i * (cw + 0.3);
  if (world) statCard(s, at(0), TOP, cw, `World growth ${wy[1]} (IMF)`, pct(world[1]), `${pct(world[0])} in ${wy[0]}, ${pct(world[2])} in ${wy[2]}`, "kpi-growth");
  else statCard(s, at(0), TOP, cw, "US growth (y/y)", pct(val("US", "growth")), `Euro area ${pct(val("EU", "growth"))}, China ${pct(val("CN", "growth"))}`, "kpi-growth");
  statCard(s, at(1), TOP, cw, "US Fed rate (upper limit)", pct(val("US", "rate"), 2), `US inflation ${pct(val("US", "inflation"))}`, "kpi-fed");
  statCard(s, at(2), TOP, cw, "Brent crude, per barrel", `$${num(mkt("brent").price, 2)}`, `${sgn(chg("brent", "month"))}% 1 month  |  ${sgn(chg("brent", "year"))}% 1 year`, "kpi-brent");
  statCard(s, at(3), TOP, cw, "US dollar index", num(mkt("dxy").price), `${sgn(chg("dxy", "month"))}% 1 month  |  ${sgn(chg("dxy", "year"))}% 1 year`, "kpi-dxy");
  heading(s, "Key messages", M, 3.75, 8);
  const n = g.economies.length;
  bullets(s, [
    world ? `Growth: the IMF sees the world growing ${pct(world[1])} in ${wy[1]} and ${pct(world[2])} in ${wy[2]}. Latest yearly readings: US ${pct(val("US", "growth"))}, euro area ${pct(val("EU", "growth"))}, China ${pct(val("CN", "growth"))}, India ${pct(val("IN", "growth"))}.`
      : `Growth, latest yearly readings: US ${pct(val("US", "growth"))}, euro area ${pct(val("EU", "growth"))}, China ${pct(val("CN", "growth"))}, India ${pct(val("IN", "growth"))}.`,
    `Interest rates: ${hiked.length} of the ${n} central banks tracked show a higher rate than in their previous reading, ${cut.length || "none"} show a lower one.`,
    `Inflation: rising in ${inflUp.length} and easing in ${inflDown.length} of ${n} economies. US ${pct(val("US", "inflation"))}, euro area ${pct(val("EU", "inflation"))}, UK ${pct(val("GB", "inflation"))}.`,
    `Bonds: the US 10-year yield is ${pct(us10.price, 2)}, ${sgn(bps(us10, "year"), 0)} basis points over a year, so borrowing in dollars is ${dir(bps(us10, "year"), "more expensive", "cheaper", "about as expensive")}${has(bps(us10, "year")) && Math.abs(bps(us10, "year")) > 0.05 ? " than a year ago" : " as a year ago"}.`,
    `Markets: over a year the S&P 500 moved ${sgn(chg("spx", "year"))}%, Brent ${sgn(chg("brent", "year"))}% and gold ${sgn(chg("gold", "year"))}%.`,
  ], M, 4.2, W - 2 * M, 2.7, 14);
}

// 3. Growth
addSection("Growth, rates and inflation");
if (weo || Object.keys(wb).length) {
  const s = content("World growth", world ? `IMF: ${pct(world[1])} in ${wy[1]} after ${pct(world[0])} in ${wy[0]}, then ${pct(world[2])} in ${wy[2]}` : "Yearly real growth by group of economies");
  const names = Object.keys(wb), colors = [HEX.green9, HEX.gold, HEX.blue];
  if (names.length) {
    const years = [...new Set(names.flatMap((k) => Object.keys(wb[k])))].sort();
    await chart(s, { kind: "line", title: "Real GDP growth by year, % (World Bank, actual)", labels: years, legend: true, endLabels: true, markers: true, right: 46, fmt: (v) => num(v),
      series: names.map((k, i) => ({ name: k, color: colors[i], values: years.map((y) => (has(wb[k][y]) ? wb[k][y] : null)) })), xTitle: "Year", yTitle: "Percent" }, M, TOP, 6.5, 5.2, "chart-growth");
  }
  if (weo) {
    const rows = [[hdr("Growth, % (IMF)"), ...wy.map((y) => hdr(String(y), "right"))]];
    weo.growth.forEach(([name, v], i) => rows.push([{ text: name, options: { bold: i === 0 } }, ...v.map((x) => cell(num(x), { bold: i === 0, color: x < 0 ? HEX.red : HEX.ink }))]));
    rows.push([{ text: "World inflation", options: { italic: true } }, ...weo.world_inflation.map((x) => cell(num(x), { italic: true }))]);
    table(s, rows, 7.4, TOP, [2.93, 0.8, 0.8, 0.8], 0.36, "table-imf");
    text(s, `IMF World Economic Outlook, ${weo.edition}. World Bank and IMF world totals differ because they weight countries differently.`, 7.4, 6.4, 5.33, 0.45, { fontSize: 11, color: HEX.ink3 });
  }
}

// 4. Scoreboard
{
  const s = content("Economy scoreboard", "Latest official reading for each economy; red marks negative growth or a rate below inflation");
  const now = new Date(asOf);
  // Readings that come out late carry their month, so nobody takes them for current ones
  const show = (r, d) => {
    if (!r) return "n/a";
    const t = new Date(r.date), age = (now - t) / 864e5;
    return pct(r.value, d) + (age > 130 && age < 330 ? ` (${MONTHS[t.getUTCMonth()]})` : "");
  };
  const rows = [[hdr("Economy"), hdr("Policy rate", "right"), hdr("Inflation (y/y)", "right"), hdr("Real rate", "right"), hdr("Growth (y/y)", "right"), hdr("Unemployment", "right"), hdr("Debt, % of GDP", "right")]];
  g.economies.forEach((e) => {
    const b = e.code === "EG" ? { bold: true, fill: { color: HEX.gold05 } } : {}, r = real(e);
    rows.push([{ text: e.name, options: { ...b, bold: true } }, cell(e.rate ? pct(e.rate.value, 2) : "n/a", b), cell(show(e.inflation), b), cell(has(r) ? `${sgn(r)} pts` : "n/a", { ...b, color: r < 0 ? HEX.red : HEX.ink }),
      cell(show(e.growth), { ...b, color: e.growth && e.growth.value < 0 ? HEX.red : HEX.ink }), cell(show(e.unemployment), b), cell(e.debt ? pct(e.debt.value, 0) : "n/a", b)]);
  });
  table(s, rows, M, TOP, [2.4, 1.5, 1.9, 1.5, 1.9, 1.5, 1.433], 0.315, "table-scoreboard", 12);
  text(s, "Real rate = policy rate minus inflation. Euro area rate is the ECB main refinancing rate, which sits slightly above its deposit rate. US rate is the upper limit of the Fed's range. Debt is the latest full year; India, Gulf and Egypt unemployment are yearly figures. A month in brackets marks an older reading.", M, 6.5, W - 2 * M, 0.45, { fontSize: 10.5, color: HEX.ink3 });
}

// 5. Central banks
{
  const s = content("Central bank policy rates", `Higher than the previous reading: ${hiked.length ? listOf(hiked.map((e) => e.name)) : "none"}`);
  await lineChart(s, "Policy rates of the five major central banks, last 5 years, %", majorKeys("INTR"), 60, [M, TOP, 7.8, 5.2], { y: "Percent", d: 2, name: "chart-rates" });
  const rows = [[hdr("Policy rate"), hdr("Now", "right"), hdr("Previous", "right"), hdr("Change", "right")]];
  g.economies.filter((e) => e.rate).forEach((e) => {
    const d = has(e.rate.previous) ? Math.round((e.rate.value - e.rate.previous) * 100) : null;
    rows.push([e.name, cell(pct(e.rate.value, 2), { bold: true }), cell(pct(e.rate.previous, 2)), cell(d === 0 ? "none" : has(d) ? `${sgn(d, 0)} bp` : "n/a", { color: d > 0 ? HEX.red : d < 0 ? HEX.green7 : HEX.ink3 })]);
  });
  table(s, rows, 8.75, TOP, [1.45, 0.86, 0.86, 0.813], 0.32, "table-rates", 12);
  text(s, "bp = basis points; 100 bp is one percentage point.", 8.75, 6.55, 3.98, 0.3, { fontSize: 11, color: HEX.ink3 });
}

// 6. Inflation
{
  const s = content("Inflation around the world", `Rising in ${inflUp.length} of ${g.economies.length} economies, easing in ${inflDown.length}`);
  await lineChart(s, "Yearly inflation, last 5 years, %", majorKeys("IRYY"), 60, [M, TOP, 7.0, 5.2], { y: "Percent", name: "chart-inflation" });
  const list = g.economies.filter((e) => e.inflation).sort((a, b) => b.inflation.value - a.inflation.value);
  await chart(s, { kind: "bar", title: "Latest inflation by economy, %", labels: list.map((e) => e.name), left: 112, right: 46, fmt: (v) => num(v),
    series: [{ name: "Inflation", color: HEX.green7, values: list.map((e) => e.inflation.value) }], pointColors: list.map((e) => (e.code === "EG" ? HEX.gold : HEX.green7)), xTitle: "Percent, y/y (Egypt in gold)" }, 7.8, TOP, W - M - 7.8, 5.2, "chart-inflation-now");
}

// 7. Bonds
addSection("Markets");
{
  const s = content("Government bonds", `US 10-year yield at ${pct(us10.price, 2)}, ${sgn(bps(us10, "month"), 0)} bp in a month and ${sgn(bps(us10, "year"), 0)} bp in a year`);
  const keys = [["us2y", "US 2-year", HEX.gold], ["us10y", "US 10-year", HEX.green9], ["de10y", "Germany 10-year", HEX.blue]].filter(([k]) => (history[k] || []).length).map(([key, name, color]) => ({ key, name, color }));
  if (keys.length) await lineChart(s, "Yields at month end, last 5 years, %", keys, 60, [M, TOP, 7.4, 5.2], { y: "Percent", d: 2, name: "chart-yields" });
  const x = 8.35, w = W - M - x, rows = [[hdr("Yield"), hdr("Now", "right"), hdr("1 month", "right"), hdr("1 year", "right")]];
  g.markets.filter((m) => m.group === "Bonds").forEach((m) => rows.push([m.name, cell(pct(m.price, 2), { bold: true }), cell(`${sgn(bps(m, "month"), 0)} bp`), cell(`${sgn(bps(m, "year"), 0)} bp`)]));
  table(s, rows, x, TOP, [1.63, 0.85, 0.95, 0.953], 0.4, "table-yields");
  if (has(curve)) {
    card(s, x, 4.35, w, 2.5, HEX.gold05, "card-curve");
    text(s, "US 10-year minus 2-year yield", x + 0.25, 4.5, w - 0.5, 0.35, { color: HEX.ink2 });
    text(s, `${sgn(curve * 100, 0)} bp`, x + 0.25, 4.85, w - 0.5, 0.7, { fontSize: 34, bold: true, color: curve < 0 ? HEX.red : HEX.green9, fontFace: THEME.headFontFace });
    text(s, curve < 0 ? "Short yields are above long ones. Investors often read this as a warning of slower growth ahead." : "Long yields are above short ones, which is the normal shape. When this gap turns negative, investors often read it as a warning of slower growth.", x + 0.25, 5.6, w - 0.5, 1.1, { color: HEX.ink2, valign: "top" });
  }
}

const move = (v) => cell(has(v) ? sgn(v) + "%" : "n/a", { color: v <= -0.05 ? HEX.red : v >= 0.05 ? HEX.green7 : HEX.ink2 });
const marketRows = (list, d) => [[hdr("Market"), hdr("Price", "right"), hdr("1 week", "right"), hdr("1 month", "right"), hdr("1 year", "right")],
  ...list.map((m) => [m.name, cell(num(m.price, d(m)), { bold: true }), move(m.changes.week), move(m.changes.month), move(m.changes.year)])];

// 8. Stocks
if (stocks.length) {
  const s = content("Stock markets", `Best over a year: ${best[0].name} ${sgn(best[0].changes.year)}%. Weakest: ${best[best.length - 1].name} ${sgn(best[best.length - 1].changes.year)}%`);
  table(s, marketRows(stocks, () => 0), M, TOP, [2.4, 1.1, 0.95, 0.95, 0.95], 0.42, "table-stocks");
  const vix = mkt("vix");
  if (has(vix.price)) text(s, `VIX volatility index: ${num(vix.price)} (${sgn(vix.changes.month)}% in a month). It measures how large the swings are that investors expect in US shares; readings above 30 usually mean stress. Changes are in local currency.`, M, 6.05, 6.35, 0.8, { fontSize: 12, color: HEX.ink2, valign: "top" });
  await chart(s, { kind: "bar", title: "Change over 1 year, %", labels: best.map((m) => m.name.replace(/ \(.*/, "")), left: 124, right: 50, fmt: (v) => sgn(v),
    series: [{ name: "1 year", color: HEX.green7, values: best.map((m) => m.changes.year) }], pointColors: best.map((m) => (m.changes.year < 0 ? HEX.red : HEX.green7)), xTitle: "Percent, local currency" }, 7.25, TOP, W - M - 7.25, 5.2, "chart-stocks");
}

// 9. Commodities
{
  const list = g.markets.filter((m) => m.group === "Commodities");
  const s = content("Oil, gold and other commodities", `Brent $${num(mkt("brent").price, 2)} a barrel (${sgn(chg("brent", "year"))}% in a year); gold $${num(mkt("gold").price, 0)} an ounce (${sgn(chg("gold", "year"))}%)`);
  const rows = marketRows(list, (m) => (m.price > 1000 ? 0 : 2));
  list.forEach((m, i) => { rows[i + 1][0] = `${m.name}, ${m.unit}`; });
  table(s, rows, M, TOP, [2.6, 1.05, 0.9, 0.9, 0.9], 0.42, "table-commodities");
  text(s, "bbl = barrel, MMBtu = million British thermal units, oz = troy ounce, lb = pound, c/bu = US cents a bushel. Brent and wheat matter most for Egypt, which imports both fuel and grain.", M, 5.25, 6.35, 0.8, { fontSize: 12, color: HEX.ink2, valign: "top" });
  if ((history.brent || []).length) await lineChart(s, "Brent crude, last 5 years, $ a barrel", [{ key: "brent", name: "Brent", color: HEX.green7 }], 60, [7.25, TOP, W - M - 7.25, 2.55], { y: "$ a barrel", every: 12, d: 0, yMin: 40, name: "chart-brent" });
  if ((history.gold || []).length) await lineChart(s, "Gold, last 5 years, $ an ounce", [{ key: "gold", name: "Gold", color: HEX.goldD }], 60, [7.25, 4.3, W - M - 7.25, 2.55], { y: "$ an ounce", every: 12, d: 0, yMin: 1000, name: "chart-gold" });
}

// 10. Currencies
const cur = (g.currencies || []).filter((r) => has(r.changes.year));
if (cur.length) {
  const eg = cur.find((r) => r.code === "EGP");
  const s = content("Currencies against the US dollar", `Dollar index ${num(mkt("dxy").price)}, ${sgn(chg("dxy", "year"))}% in a year${eg ? `; Egyptian pound ${sgn(eg.changes.year)}%` : ""}`);
  const rows = [[hdr("Currency"), hdr("Per dollar", "right"), hdr("1 week", "right"), hdr("1 month", "right"), hdr("1 year", "right")]];
  cur.forEach((r) => rows.push([`${r.code}  ${r.name}`, cell(num(r.per_usd, r.per_usd > 10 ? 2 : 3), { bold: true }), move(r.changes.week), move(r.changes.month), move(r.changes.year)]));
  table(s, rows, M, TOP, [2.4, 1.1, 0.95, 0.95, 0.95], 0.37, "table-fx");
  text(s, "Per dollar = how many units one US dollar buys. A positive change means the currency gained against the dollar. The Saudi riyal and UAE dirham are pegged to it.", M, 6.25, 6.35, 0.6, { fontSize: 12, color: HEX.ink2, valign: "top" });
  if ((history.dxy || []).length) await lineChart(s, "US dollar index, last 5 years", [{ key: "dxy", name: "Dollar index", color: HEX.green9 }], 60, [7.25, TOP, W - M - 7.25, 5.2], { y: "Index", every: 12, d: 1, yMin: 85, name: "chart-dxy" });
}

// 11. Egypt
addSection("What it means for Egypt");
{
  const impact = D.impact || { channels: [] };
  const s = content("What the world economy means for Egypt", impact.overall || "How rates, oil and the dollar reach Egypt");
  const egRate = val("EG", "rate"), x = M, w = 4.6;
  const rows = [[hdr("Egypt compared with"), hdr("Rate gap", "right"), hdr("Real rate gap", "right")]];
  ["US", "EU", "GB", "TR", "SA"].map(eco).filter((e) => e.rate && e.inflation).forEach((e) => rows.push([e.name, cell(`${sgn(egRate - e.rate.value, 2)} pts`), cell(`${sgn(real(eco("EG")) - real(e))} pts`)]));
  table(s, rows, x, TOP, [2.0, 1.25, 1.35], 0.4, "table-gap");
  bullets(s, [
    `Oil: Brent moved ${sgn(chg("brent", "month"))}% in a month and ${sgn(chg("brent", "year"))}% in a year. Dearer oil raises Egypt's import bill.`,
    `Wheat: ${sgn(chg("wheat", "month"))}% in a month and ${sgn(chg("wheat", "year"))}% in a year.`,
    `Dollar funding: the US 10-year yield moved ${sgn(bps(us10, "year"), 0)} bp in a year, the base for Egypt's dollar bonds.`,
  ], x, 4.35, w, 2.5, 13);
  heading(s, "Signals from the last 3 days of news", 5.7, TOP - 0.05, 7);
  const color = { positive: HEX.green7, negative: HEX.red };
  const word = { positive: "Supportive", negative: "Pressure", mixed: "Mixed", quiet: "Quiet" };
  impact.channels.slice(0, 7).forEach((c, i) => {
    const y = 2.12 + i * 0.64, col = color[c.direction] || HEX.goldD;
    s.addShape(pres.shapes.OVAL, { x: 5.7, y: y + 0.06, w: 0.2, h: 0.2, fill: { color: col }, line: { color: col }, objectName: "dot-" + i });
    text(s, c.channel.replace(" → ", ": "), 6.05, y, 5.3, 0.3, { fontSize: 13, bold: true });
    text(s, word[c.direction] || "", 11.4, y, 1.33, 0.3, { fontSize: 13, bold: true, color: col, align: "right" });
    text(s, `Read from ${c.stories} stories`, 6.05, y + 0.28, 6.6, 0.25, { fontSize: 11, color: HEX.ink3 });
  });
  text(s, "Signals come from keyword rules, not from a model or an analyst: use them to start the discussion.", 5.7, 6.6, 7.03, 0.3, { fontSize: 11, color: HEX.ink3 });
}

// 12. News
{
  const cutoff = new Date(asOf).getTime() - 48 * 3600e3, seen = new Set();
  const take = (file, n) => ((D[file] || {}).stories || []).filter((t) => t.verified !== false && new Date(t.published).getTime() >= cutoff && !seen.has(t.link))
    .sort((a, b) => (b.rank || 0) - (a.rank || 0)).slice(0, n).map((t) => { seen.add(t.link); return t; });
  const top = take("world", 7);
  top.push(...take("us", 8 - top.length));
  top.sort((a, b) => (b.rank || 0) - (a.rank || 0));
  if (top.length) {
    const s = content("Top world economy news", "Most important verified stories of the last 48 hours; each headline opens the article");
    const rows = [[hdr("Headline"), hdr("Source"), hdr("Published (Cairo)", "right"), hdr("Score", "right")]];
    top.forEach((t) => {
      const ar = isArabic(t.title), d = cairo(t.published);
      rows.push([{ text: clip(t.title, 105), options: { hyperlink: { url: t.link }, ...(ar ? { align: "right", rtlMode: true, fontFace: "Arial" } : {}) } },
        { text: t.source, options: isArabic(t.source) ? { fontFace: "Arial" } : {} }, cell(`${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}, ${hhmm(d)}`), cell(String(t.importance || ""), { bold: true })]);
    });
    table(s, rows, M, TOP, [7.5, 1.9, 1.95, 0.783], 0.5, "table-news", 12);
  }
}

// 13. Sources
{
  const s = content("Sources and method", weo ? "Free sources, collected automatically every hour; only the IMF table is typed in by hand" : "Free sources, collected automatically every hour");
  const rows = [[hdr("What"), hdr("Where it comes from"), hdr("How often it changes")],
    ["Policy rates, inflation, growth, jobs, debt", "TradingView economic data, from national statistics offices and central banks", "Checked hourly; most are monthly or quarterly"],
    ["Stocks, bonds, commodities, dollar index", "TradingView quotes; may be delayed by the exchange", "Hourly"],
    ["Currencies", "TradingView foreign exchange quotes", "Hourly"],
    ["World growth, past years", "World Bank, World Development Indicators", "Yearly"],
    ...(weo ? [["Growth projections", `IMF World Economic Outlook, ${weo.edition}, Table 1.1`, "With each IMF edition"]] : []),
    ["News and Egypt signals", "Whitelisted Arabic and English outlets, with each story's date checked", "Hourly"],
  ];
  table(s, rows, M, TOP, [3.9, 4.9, 3.333], 0.52, "table-sources");
  text(s, "Check figures against the official release before external use.", M, 5.75, W - 2 * M, 0.4, { fontSize: 14, color: HEX.ink2 });
}

return { pres, THEME, fileName: `Global_economy_${cairo(asOf).toISOString().slice(0, 10)}.pptx` };
}

const api = { buildGlobalPack, finishDeck, FILES };
if (typeof module !== "undefined" && module.exports) module.exports = api;
else root.GlobalPack = api;
})(typeof window !== "undefined" ? window : this);
