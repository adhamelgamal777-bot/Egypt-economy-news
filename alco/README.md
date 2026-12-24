# ALCO pack

The dashboard's **Download ALCO pack (PowerPoint)** button builds a 13-slide ALCO deck in the
browser from the latest files in `docs/data` (builder: `docs/alco/alco_pack.js`).

To build the same deck from the command line:

```
cd alco && npm ci && cd .. && node alco/build_alco.js   # needs pptxgenjs + sharp; writes alco/out/ALCO_pack_<date>.pptx
```

Charts are drawn as pictures (SVG turned into PNG) so they also show in iPhone and iPad previews, which do not display native PowerPoint charts.

## Global economy presentation

The **Presentations** tab also has **Download the latest Global presentation**, a 13-slide deck on the world
economy (builder: `docs/alco/global_pack.js`, which needs `alco_pack.js` loaded first). Its figures come from
`docs/data/global.json`, written hourly by `collector/global_data.py`, and its news from `docs/data/world.json`.

```
node alco/build_alco.js --global   # writes alco/out/Global_economy_<date>.pptx
```

The IMF refuses automatic downloads, so its projections are typed into `IMF_WEO` in `collector/global_data.py`.
Update them with each new World Economic Outlook; after `use_until` the deck leaves them out.
