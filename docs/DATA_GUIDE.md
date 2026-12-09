# Data guide

All data are public NASA PDS products, free, no account needed.

## Getting the data
`python install.py` (see README) fetches everything the app needs: small windows read straight from
NASA's PDS server (GDAL `/vsicurl/`), cached in `data/raw/<site>/r<row>_c<col>/`. Nothing large is
downloaded. Terrains:
- **aristarchus**: single-photo samples. Each is a window of `NAC_DTM_ARISTARCH12.TIF` (heights)
  and its orthoimage `NAC_DTM_ARISTARCH12_M1243998049_5M.IMG` (the photo on the same 5 m grid,
  uint16 scaled to I/F). Pixel [r, c] in both is the same spot. About 1 min per sample.
- **hyginus**: single-photo samples from `NAC_DTM_HYGINUS.TIF` (Hyginus caldera and Rima Hyginus)
  and its orthoimage `NAC_DTM_HYGINUS_M1114121068_5M.IMG` (int16, no-data −32768). Sun angles from
  the LROC page of M1114121068 (sub-solar point 1.52N 324.87E). About 10 s per sample.
- **olcott**, **apollo11/15sivb/16/17**: many-photo samples (below). 15–30 min per sample.

NASA's PDS server (`pds.lroc.im-ldi.com`) now redirects every file to `pds.mcp.nasa.gov`; GDAL
follows the redirect, so nothing needs changing. Directory listings no longer work there; find a
DTM's files on its LROC page (`https://wms.lroc.asu.edu/lroc/view_rdr/NAC_DTM_<NAME>`).

Optional: if you already have the full ARISTARCH12 files (~250 MB) in `data/raw/`, they are used
instead of the server (faster):
```bash
curl -L -o data/raw/NAC_DTM_ARISTARCH12.TIF https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12.TIF
curl -L -o data/raw/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG
```

## Multi-photo sample (photometric stereo): Olcott highlands
LROC photometric site NAC_PHO_E186N1213 ("Highlands Mixed Spectra", 18.7°N 121°E) has 100 photos of
one area under different suns, controlled to NAC_DTM_OLCOTTMELT. Its photo files are 0.25–6.3 GB
each, so nothing is downloaded in full:
`install.py` reads each sample's 2 km window of the DTM and of 23 photos straight from NASA's server,
resamples them onto the 5 m DTM grid, and caches them in `data/raw/E186N1213/` (~30 MB per sample).
The two halves of the NAC camera (photo ids ending L and R) are merged into one shot. Photometric
stereo uses only shots that cover the whole window and have incidence ≤ 55° (see PLAN.md).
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

## Adding samples to the pool
1. Pick a NAC DTM site: https://data.lroc.im-ldi.com/lroc/rdr_product_select → NAC_DTM.
2. Note the PDS URLs of the DTM `.TIF` and one orthoimage `.IMG` in the site's folder.
   Prefer a low sun (incidence 50–75°): more shading, fewer shadows.
3. In `src/moonsfs/pool.py`:
   - Add a `SOURCES` entry (kind "single", a terrain name) with the URLs and the sub-solar lat/lon from the LROC page.
   - Copy the projection centre from the `.IMG` label (`CENTER_LATITUDE`, `CENTER_LONGITUDE`).
4. Add `POOL` windows `(row0, col0, 400, 400)` with no nodata. QGIS is handy for picking them.

## Notes
- GDAL (via rasterio) reads PDS3 `.IMG` and `.TIF`; `io.read_raster` applies the PDS scale/offset.
  On Windows, if `pip install rasterio` fails: `conda install -c conda-forge rasterio`.
- Always read windows; never load a whole raster.
