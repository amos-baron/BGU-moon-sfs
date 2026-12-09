"""The photo pool: top-down LROC NAC photos that have a NASA elevation model (DTM) on the same grid.

Each NASA NAC_DTM product comes with orthoimages: the NAC photo map-projected onto exactly the
DTM's pixel grid (same size, same 5 m pixels). So photo pixel [r, c] and height [r, c] are the
same spot on the Moon. A pool sample is a window of such a pair.

The sun direction is not in the orthoimage label. It comes from the source photo's sub-solar point
(LROC image page, see `info_url`) and the window's latitude/longitude by spherical trigonometry.
This is plumbing, NOT course material. Checked against LROC: it gives incidence 54.42 deg for
M1243998049, the same value LROC lists.

To add photos: download a NAC_DTM folder's DTM .TIF and an orthoimage .IMG (docs/DATA_GUIDE.md),
add a SOURCES entry (sub-solar lat/lon from the photo's LROC page), then add POOL windows.
"""
import os
import numpy as np
from .geometry import sun_vector
from .io import read_raster

MOON_RADIUS_M = 1737400.0

SOURCES = {
    "M1243998049": dict(
        site="ARISTARCH12 (secondary craters NW of Aristarchus)",
        dtm="data/raw/NAC_DTM_ARISTARCH12.TIF",
        image="data/raw/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG",
        sub_solar_lat=-0.57, sub_solar_lon=0.51,           # degrees, from the LROC image page
        proj_center_lat=27.0, proj_center_lon=180.0,       # equirectangular projection (label)
        info_url="https://wms.lroc.asu.edu/lroc/view_lroc/LRO-L-LROC-2-EDR-V1.0/M1243998049LE",
    ),
}

# window = (row0, col0, height, width) in DTM pixels (5 m). 400 px = 2 km.
POOL = [
    dict(id="bright-crater",     title="Fresh bright crater (600 m)",  source="M1243998049", window=(1400, 2100, 400, 400)),
    dict(id="small-craters",     title="Cluster of small craters",     source="M1243998049", window=(2000, 2100, 400, 400)),
    dict(id="depression",        title="Large shallow depression",     source="M1243998049", window=(200, 1600, 400, 400)),
    dict(id="dark-plain-crater", title="Crater on a dark plain",       source="M1243998049", window=(800, 2100, 400, 400)),
    dict(id="slope-crater",      title="Bright crater on a slope",     source="M1243998049", window=(8000, 1100, 400, 400)),
    dict(id="rolling",           title="Rolling terrain",              source="M1243998049", window=(6800, 1600, 400, 400)),
    dict(id="pitted-plain",      title="Pitted plain",                 source="M1243998049", window=(3200, 1100, 400, 400)),
    dict(id="hummocky",          title="Hummocky ejecta",              source="M1243998049", window=(11600, 1600, 400, 400)),
]


def sun_from_subsolar(lat, lon, sub_lat, sub_lon):
    """Sun (incidence, azimuth clockwise from north) in degrees at (lat, lon), given the sub-solar
    point: incidence = angular distance to it, azimuth = initial great-circle bearing to it."""
    la, lo, sla, slo = np.radians([lat, lon, sub_lat, sub_lon])
    d = slo - lo
    cos_i = np.sin(la) * np.sin(sla) + np.cos(la) * np.cos(sla) * np.cos(d)
    az = np.arctan2(np.sin(d) * np.cos(sla), np.cos(la) * np.sin(sla) - np.sin(la) * np.cos(sla) * np.cos(d))
    return float(np.degrees(np.arccos(cos_i))), float(np.degrees(az) % 360)


def _window_latlon(transform, shape, src):
    """Centre of a window in planetocentric lat/lon (equirectangular projection)."""
    x = transform.c + transform.a * shape[1] / 2
    y = transform.f + transform.e * shape[0] / 2
    lat = np.degrees(y / MOON_RADIUS_M)
    lon = src["proj_center_lon"] + np.degrees(x / (MOON_RADIUS_M * np.cos(np.radians(src["proj_center_lat"]))))
    return float(lat), float(lon % 360)


def available(root="."):
    """Pool samples whose files are on disk."""
    return [s for s in POOL if all(os.path.exists(os.path.join(root, SOURCES[s["source"]][k])) for k in ("dtm", "image"))]


def load(sample, root="."):
    """Read one pool sample: photo (I/F), NASA heights (m), pixel size, sun angles and vector."""
    src = SOURCES[sample["source"]]
    Z, meta = read_raster(os.path.join(root, src["dtm"]), window=sample["window"])
    I, _ = read_raster(os.path.join(root, src["image"]), window=sample["window"])
    lat, lon = _window_latlon(meta["transform"], Z.shape, src)
    inc, az = sun_from_subsolar(lat, lon, src["sub_solar_lat"], src["sub_solar_lon"])
    return dict(image=I, Z=Z, px=meta["px"], incidence=inc, azimuth=az, L=sun_vector(inc, az),
                lat=lat, lon=lon, site=src["site"])
