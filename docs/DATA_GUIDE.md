# Data guide — what to download and how to feed it to the code

All data are public NASA PDS products, free, no account needed. Files are large: always start small.

## The three kinds of data
| What | Why | Product | Where |
|---|---|---|---|
| **Ground-truth heights** | score the reconstruction | LROC **NAC DTM** (2–5 m/px), each with co-registered orthophotos | LROC RDR products → "NAC_DTM" |
| **Images, several sun angles** | input to photometric stereo | LROC **NAC_PHO** photometric sites (map-projected onto a NAC DTM, 4 bands: I/F, incidence, emission, phase) | LROC RDR products → "NAC_PHO" |
| Coarse global heights (optional) | big craters, context | **SLDEM2015** (~60 m/px, ±60° lat) | imbrium.mit.edu/DATA/SLDEM2015/ |
| Crater catalogue (optional) | crater ground truth at km scale | **Robbins 2018** lunar crater database (~1.3M craters, complete > 1–2 km) | USGS Astrogeology |

Links are in `docs/SOURCES.md`.

## Step 1 — a small NAC DTM (milestone M2)
1. Open https://data.lroc.im-ldi.com/lroc/rdr_product_select → NAC_DTM, or the Thumbnail Browser.
2. Download the **DTM itself**, named after the site only: `NAC_DTM_<SITE>.TIF` (float32 heights in m).
   Files named `NAC_DTM_<SITE>_M<imageID>_<res>M.IMG` are **orthoimages** (uint16 I/F, scaled), not heights.
   The product page links only the orthoimage; the DTM sits in the same folder. Tested example (162 MB):
   ```bash
   curl -L -o data/raw/NAC_DTM_ARISTARCH12.TIF      https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12.TIF
   ```
   (3328 x 12188 px, 5 m/px, ~32% nodata around the edges; craters around rows 1000–2600, cols 2000–3100.)
3. Look at it and choose a window with a few craters and no nodata:
   ```bash
   python scripts/prepare_site.py --preview data/raw/<DTM>.TIF      # -> results/preview.png
   ```
4. Run:
   ```bash
   python scripts/render_from_dtm.py data/raw/<DTM>.TIF --window ROW COL 512 512
   python scripts/render_from_dtm.py data/raw/<DTM>.TIF --window ROW COL 512 512 --model lommel-seeliger --shadows
   ```
   **What the program gets:** the DTM window only. It renders the images itself, so lighting is controlled
   and the ground truth is exact. This isolates "real terrain" from "real photometry".

## Step 2 — choose a photometric site (milestone M3)  ⚠ read before downloading GBs
Photometric stereo needs sun directions that are **not coplanar**. Near the lunar equator the sun
is always roughly east (morning) or west (afternoon), so all sun vectors lie close to one vertical
E–W plane and north–south slopes become unrecoverable.

1. Browse NAC_PHO sites (RDR products → NAC_PHO). Each site page lists every image with
   incidence / emission / phase; azimuths may be missing on the page.
2. For candidate images, get the **sub-solar azimuth**: from the image label (PDS .IMG header /
   .LBL, key like `SUB_SOLAR_AZIMUTH`) or the LROC Image Search page of the source image ID
   (e.g. `M1243998049L`). Convert to "degrees clockwise from north at the site" if needed.
3. Compute the conditioning **before downloading**:
   ```python
   from moonsfs import geometry, photometric_stereo as ps
   import numpy as np
   L = np.array([geometry.sun_vector(i, az) for i, az in [(inc1, az1), (inc2, az2), (inc3, az3)]])
   print(ps.lighting_conditioning(L))   # < ~5 good, > ~20 poor, 1e6+ hopeless
   ```
   Prefer higher-latitude sites and images with very different incidence AND azimuth.
4. Download those 3–5 NAC_PHO .IMG files (hundreds of MB to several GB each) and the linked
   NAC DTM (the site page links it, e.g. NAC_DTM_KINGEJECTA_E041N1229) into `data/raw/`.
5. Read the site's `README.TXT` and confirm the band order (expected: 1 = I/F, 2 = incidence,
   3 = emission, 4 = phase). If different, pass `--band-*` to `prepare_site.py`.

## Step 3 — build the stack and run
```bash
python scripts/prepare_site.py --dtm data/raw/<DTM>.TIF --window ROW COL 512 512 \
    --images data/raw/<PHO_1>.IMG data/raw/<PHO_2>.IMG data/raw/<PHO_3>.IMG \
    --azimuths AZ1 AZ2 AZ3 --out data/processed/site1.npz

python scripts/run_real.py data/processed/site1.npz --ls-correct
```
**What the program gets:** `images (K,H,W)` reflectance on the DTM grid, per-pixel `incidence` and
`emission`, one `azimuth` per image, and `Z` (used only for scoring).

## Step 4 — single image (milestone M4)
Any orthophoto from a NAC_DTM product is already on the DTM grid. The source image ID is in the product
name (e.g. `..._M1243998049_...`); take its incidence and sub-solar azimuth from LROC Image Search.
Feed: one image + one sun vector → `strips.characteristic_strips` (once implemented).

## Practical notes
- GDAL (via rasterio) reads both PDS3 `.IMG` and `.TIF`. If `pip install rasterio` fails on Windows,
  use `conda install -c conda-forge rasterio`.
- QGIS (free) is the easiest way to look at the rasters and pick windows by eye.
- Always use windows; a full NAC_PHO image can be 7+ GB.
- Calibrated I/F images do NOT need per-image normalisation; `run_real.py --normalize` exists only for
  uncalibrated data and introduces a tilt bias (seen in testing).
