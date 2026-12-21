// Build the ALCO pack from the dashboard data on disk.
// Usage: node alco/build_alco.js [dataDir] [outFile]
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { buildAlcoPack, finishDeck, FILES } = require("../docs/alco/alco_pack.js");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const DATA = process.argv[2] || path.join(__dirname, "..", "docs", "data");
const D = {};
for (const f of FILES) {
  try { D[f] = JSON.parse(fs.readFileSync(path.join(DATA, f + ".json"), "utf8")); } catch (e) { D[f] = null; }
}
const sharp = require("sharp");
const rasterize = async (svg, w, h) => "image/png;base64," + (await sharp(Buffer.from(svg), { density: 192 }).resize(w, h).png().toBuffer()).toString("base64");

(async () => {
const { pres, THEME, fileName } = await buildAlcoPack(D, pptxgen, rasterize);
const OUT = process.argv[3] || path.join(__dirname, "out", fileName);
fs.mkdirSync(path.dirname(OUT), { recursive: true });
pres.write({ outputType: "nodebuffer" }).then(async (buf) => {
  fs.writeFileSync(OUT, await finishDeck(buf, THEME, JSZip, "nodebuffer"));
  console.log("Wrote", OUT);
});
})();
