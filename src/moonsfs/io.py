"""Reading lunar rasters (LROC NAC DTMs and orthoimages, PDS3 .IMG or GeoTIFF) via rasterio.
Plumbing, NOT course material. Always read a window: the full files are hundreds of MB.
"""
import numpy as np


def read_raster(path, band=1, window=None):
    """Read one band as float64, with the PDS SCALING_FACTOR / OFFSET applied (orthoimages are
    stored as uint16 and scaled to reflectance I/F). window = (row0, col0, height, width).
    Returns (array, meta); no-data pixels become NaN."""
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(path) as src:
        win = None if window is None else Window(window[1], window[0], window[3], window[2])
        raw = src.read(band, window=win)
        a = raw.astype(float)
        bad = ~np.isfinite(a) | (a < -1e30)              # PDS special values
        if src.nodata is not None:
            bad |= raw == src.nodata
        a = a * src.scales[band - 1] + src.offsets[band - 1]
        transform = src.window_transform(win) if win is not None else src.transform
        meta = dict(crs=src.crs, transform=transform, px=abs(transform.a), shape=a.shape)
    a[bad] = np.nan
    return a, meta
