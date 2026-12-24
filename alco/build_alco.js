// Build a presentation from the dashboard data on disk.
// Usage: node alco/build_alco.js [--global] [dataDir] [outFile]   (--global: Global economy, default: ALCO pack)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const args = process.argv.slice(2).filter((a) => a !== "--global");
const pack = process.argv.includes("--global") ? require("../docs/alco/global_pack.js") : require("../docs/alco/alco_pack.js");
const { finishDeck, FILES } = pack, build = pack.buildGlobalPack || pack.buildAlcoPack;
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const DATA = args[0] || path.join(__dirname, "..", "docs", "data");
const D = {};
for (const f of FILES) {
  try { D[f] = JSON.parse(fs.readFileSync(path.join(DATA, f + ".json"), "utf8")); } catch (e) { D[f] = null; }
}
const sharp = require("sharp");
const rasterize = async (svg, w, h) => "image/png;base64," + (await sharp(Buffer.from(svg), { density: 192 }).resize(w, h).png().toBuffer()).toString("base64");

(async () => {
const { pres, THEME, fileName } = await build(D, pptxgen, rasterize);
const OUT = args[1] || path.join(__dirname, "out", fileName);
fs.mkdirSync(path.dirname(OUT), { recursive: true });
pres.write({ outputType: "nodebuffer" }).then(async (buf) => {
  fs.writeFileSync(OUT, await finishDeck(buf, THEME, JSZip, "nodebuffer"));
  console.log("Wrote", OUT);
});
})();
