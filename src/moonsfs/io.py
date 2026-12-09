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


# ---- remote reading (NASA PDS over HTTP, no full download) -------------------------------------
REMOTE_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3",
                  CPL_VSIL_CURL_CHUNK_SIZE=str(10 * 1024 * 1024), CPL_VSIL_CURL_CACHE_SIZE=str(200 * 1024 * 1024))


def _open_path(path):
    return "/vsicurl/" + path if path.startswith("http") else path


def read_window_meta(path, window):
    """Band 1 of a window of a raster (local path or http URL), with the PDS scale/offset applied and
    no-data as NaN, plus its pixel grid (transform, crs, shape, px).
    window = (row0, col0, height, width)."""
    import rasterio
    from rasterio.windows import Window
    with rasterio.Env(**REMOTE_ENV), rasterio.open(_open_path(path)) as src:
        win = Window(window[1], window[0], window[3], window[2])
        raw = src.read(1, window=win)
        a = raw.astype(float)
        bad = ~np.isfinite(a) | (a < -1e30)
        if src.nodata is not None:
            bad |= raw == src.nodata
        a = a * src.scales[0] + src.offsets[0]
        a[bad] = np.nan
        tr = src.window_transform(win)
        return a, dict(crs=src.crs, transform=tr, px=abs(tr.a), shape=a.shape)


def read_onto_grid(path, grid, band=1):
    """Read band `band` of a raster (local path or http URL) resampled onto `grid` (a meta dict from
    read_window_meta), averaging the finer source pixels into each target pixel. Only the source rows
    covering the grid are read, in one contiguous request. NaN where the source has no data."""
    import rasterio
    from rasterio.windows import Window, from_bounds
    from rasterio.transform import array_bounds
    from rasterio.warp import reproject, Resampling
    H, W = grid["shape"]
    out = np.full((H, W), np.nan, np.float32)
    with rasterio.Env(**REMOTE_ENV), rasterio.open(_open_path(path)) as src:
        w = from_bounds(*array_bounds(H, W, grid["transform"]), transform=src.transform)
        r0 = max(0, int(np.floor(w.row_off)) - 2)
        r1 = min(src.height, int(np.ceil(w.row_off + w.height)) + 2)
        if r1 <= r0:
            return out
        rows = Window(0, r0, src.width, r1 - r0)          # whole rows = contiguous bytes in the file
        a = src.read(band, window=rows).astype(np.float32)
        bad = ~np.isfinite(a) | (a < -1e30)
        if src.nodata is not None:
            bad |= a == np.float32(src.nodata)
        a = a * src.scales[band - 1] + src.offsets[band - 1]
        a[bad] = np.nan
        reproject(a, out, src_transform=src.window_transform(rows), src_crs=src.crs,
                  dst_transform=grid["transform"], dst_crs=grid["crs"], resampling=Resampling.average,
                  src_nodata=np.nan, dst_nodata=np.nan)
    return out
