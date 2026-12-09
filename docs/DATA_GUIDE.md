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
