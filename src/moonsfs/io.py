"""Reading lunar rasters (LROC NAC DTMs, orthophotos, NAC_PHO photometric images).

All LROC RDR products come as PDS3 .IMG (+ label) and most also as GeoTIFF (.TIF).
GDAL reads both; we use it through rasterio. Install:  pip install rasterio
(On Windows, if pip fails: conda install -c conda-forge rasterio.)

Typical NAC_PHO band layout (see the product README.TXT — verify before trusting):
    band 1 = calibrated reflectance (I/F), band 2 = incidence, band 3 = emission, band 4 = phase
"""
import numpy as np


def _rasterio():
    try:
        import rasterio
        return rasterio
    except ImportError as e:  # pragma: no cover
        raise ImportError("Reading real data needs rasterio: pip install rasterio") from e


def read_raster(path, band=1, window=None):
    """Read one band as float64. window = (row0, col0, height, width) in pixels, or None.
    Returns (array, meta) where meta has pixel size, CRS, transform and nodata."""
    rio = _rasterio()
    from rasterio.windows import Window
    with rio.open(path) as src:
        win = None if window is None else Window(window[1], window[0], window[3], window[2])
        a = src.read(band, window=win).astype(float)
        nodata = src.nodata
        transform = src.window_transform(win) if win is not None else src.transform
        meta = dict(crs=src.crs, transform=transform, px=abs(transform.a), nodata=nodata,
                    count=src.count, shape=a.shape)
    if nodata is not None:
        a[a == nodata] = np.nan
    a[a < -1e30] = np.nan  # PDS special values
    return a, meta


def read_window_like(path, ref_meta, band=1, resampling="bilinear"):
    """Read `path` resampled onto the grid of a reference raster (same CRS assumed).
    Use this to put NAC_PHO images and the DTM on ONE common pixel grid."""
    rio = _rasterio()
    from rasterio.warp import reproject, Resampling
    dst = np.full(ref_meta["shape"], np.nan)
    with rio.open(path) as src:
        reproject(source=rio.band(src, band), destination=dst, src_transform=src.transform,
                  src_crs=src.crs, dst_transform=ref_meta["transform"], dst_crs=ref_meta["crs"],
                  resampling=getattr(Resampling, resampling), dst_nodata=np.nan)
    return dst


def save_npz(path, **arrays):
    np.savez_compressed(path, **arrays)


def load_npz(path):
    with np.load(path, allow_pickle=True) as d:
        return {k: d[k] for k in d.files}
