# Data guide

All data are public NASA PDS products, free, no account needed.

## What the app needs
A pool photo is a window of a **NAC DTM product**, which gives two files on the same 5 m grid:
| File | What | Size |
|---|---|---|
| `NAC_DTM_<SITE>.TIF` | NASA heights (float32, metres): the "real" model | ~160 MB |
| `NAC_DTM_<SITE>_M<imageID>_<res>M.IMG` | orthoimage: the NAC photo projected onto the same grid (uint16, scaled to I/F) | ~80 MB |

Pixel [r, c] in both files is the same spot, so no registration is needed.

## Download the included site (ARISTARCH12)
```bash
curl -L -o data/raw/NAC_DTM_ARISTARCH12.TIF https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12.TIF
curl -L -o data/raw/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG
```
(3328 × 12188 px, 5 m/px, nodata around the edges.) Then run `python scripts/app.py`.

## Multi-photo sample (photometric stereo): Olcott highlands
LROC photometric site NAC_PHO_E186N1213 ("Highlands Mixed Spectra", 18.7°N 121°E) has 100 photos of
one area under different suns, controlled to NAC_DTM_OLCOTTMELT. Its photo files are 0.25–6.3 GB
each, so nothing is downloaded in full:
```bash
python scripts/app.py --fetch      # one-time, ~20 min; resumes if interrupted
```
This reads the 2 km window of the DTM and of 23 photos straight from NASA's server (GDAL `/vsicurl/`),
resamples them onto the 5 m DTM grid, and caches them in `data/raw/E186N1213/` (~30 MB).
Only band 1 (I/F) is used. Bands 2–4 are per-pixel angles computed by NASA *from the DTM*, so
using them would leak the answer. Sun angles per photo come from the LROC site page
(https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_PHO_E186N1213). The azimuth convention was checked
by rendering the DTM (corr +0.87 / +0.71 vs the photo; the sign flips at azimuth + 180°).

Why this site: all 12 LROC photometric sites are within 23° of the equator (the sun is mostly E or W),
and this one has the widest spread of sun directions among windows covered by many photos.

## Sun direction
The orthoimage label has no sun angles. They come from the source photo's LROC page
(e.g. https://wms.lroc.asu.edu/lroc/view_lroc/LRO-L-LROC-2-EDR-V1.0/M1243998049LE):
take **Sub solar latitude / longitude**. `pool.sun_from_subsolar` turns these and the window's
lat/lon into incidence and azimuth (clockwise from north). Check the result against the page:
for M1243998049 we compute incidence 54.415°, and the page lists 54.42°.

## Adding photos to the pool
1. Pick a NAC DTM site: https://data.lroc.im-ldi.com/lroc/rdr_product_select → NAC_DTM.
2. Download the DTM `.TIF` and one orthoimage `.IMG` from the site's PDS folder into `data/raw/`.
   Prefer a low sun (incidence 50–75°): more shading, fewer shadows.
3. In `src/moonsfs/pool.py`:
   - Add a `SOURCES` entry with the file paths and the sub-solar lat/lon from the LROC page.
   - Copy the projection centre from the `.IMG` label (`CENTER_LATITUDE`, `CENTER_LONGITUDE`).
4. Add `POOL` windows `(row0, col0, 400, 400)` with no nodata. QGIS is handy for picking them.

## Notes
- GDAL (via rasterio) reads PDS3 `.IMG` and `.TIF`; `io.read_raster` applies the PDS scale/offset.
  On Windows, if `pip install rasterio` fails: `conda install -c conda-forge rasterio`.
- Always read windows; never load a whole raster.
