# ALCO pack

The dashboard's **Download ALCO pack (PowerPoint)** button builds a 13-slide ALCO deck in the
browser from the latest files in `docs/data` (builder: `docs/alco/alco_pack.js`).

To build the same deck from the command line:

```
cd alco && npm ci && cd .. && node alco/build_alco.js   # needs pptxgenjs + sharp; writes alco/out/ALCO_pack_<date>.pptx
```

Charts are drawn as pictures (SVG turned into PNG) so they also show in iPhone and iPad previews, which do not display native PowerPoint charts.
