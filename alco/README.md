# ALCO pack

The dashboard's **Download ALCO pack (PowerPoint)** button builds a 13-slide ALCO deck in the
browser from the latest files in `docs/data` (builder: `docs/alco/alco_pack.js`).

To build the same deck from the command line:

```
cd alco && npm ci && cd .. && node alco/build_alco.js   # writes alco/out/ALCO_pack_<date>.pptx
```
