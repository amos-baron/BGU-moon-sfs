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

Multi-photo samples (kind="multi") come from an LROC NAC_PHO photometric site: many photos of one
spot under different suns, all controlled to a NASA DTM. They feed photometric stereo. The files are
huge (up to 6 GB each), so `fetch` reads only the window from NASA's server (GDAL /vsicurl/),
resamples it onto the DTM's 5 m grid and caches it in data/raw/<site>/ (one-time, ~20 min).
We use ONLY band 1 (I/F) and each photo's average sun angles from the LROC site page. Bands 2-4
(per-pixel angles) were computed by NASA from the DTM itself, so using them would leak the answer.
"""
import os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .geometry import sun_vector
from .io import read_raster, read_window_meta, read_onto_grid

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

PDS = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/"
SOURCES["E186N1213"] = dict(
    kind="multi",
    site="Olcott highlands (NAC_PHO_E186N1213, 'Highlands Mixed Spectra', 18.7N 121E)",
    dtm=PDS + "NAC_DTM/OLCOTTMELT/NAC_DTM_OLCOTTMELT.TIF",
    photo=PDS + "NAC_PHO/E186N1213/NAC_PHO_E186N1213_{}.IMG",
    cache="data/raw/E186N1213",
    info_url="https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_PHO_E186N1213",
    # (photo id, incidence, sub-solar azimuth clockwise from north, emission, phase) from the LROC
    # site page. These are the photos with incidence 20-78 deg and emission < 25 deg whose footprint
    # covers the pool window. Azimuth convention checked: Lambert render of the DTM vs the photo gives
    # corr +0.87 (M1184043292L) and +0.71 (M1144011424R), and the sign flips with azimuth + 180.
    photos=[
        ("M103717663L", 62.54, 259.62, 1.77, 64.28), ("M110797848R", 27.64, 134.59, 1.15, 26.90),
        ("M1135745088R", 34.96, 120.09, 18.58, 21.62), ("M1135752197R", 34.11, 121.15, 3.74, 31.11),
        ("M1135759307R", 33.30, 122.24, 11.26, 43.05), ("M1138098470L", 59.60, 101.28, 20.45, 39.97),
        ("M1138098470R", 59.83, 101.16, 23.44, 37.41), ("M1138112694L", 57.75, 102.14, 8.57, 66.07),
        ("M1144011424R", 56.33, 258.84, 1.20, 55.15), ("M1146364982R", 30.75, 239.03, 2.25, 32.60),
        ("M1146372095L", 31.42, 239.95, 9.24, 24.15), ("M1146372095R", 31.61, 240.22, 12.21, 22.19),
        ("M1146379211L", 32.23, 241.05, 22.17, 17.55), ("M1151075872R", 34.89, 117.97, 3.75, 31.57),
        ("M1153432264L", 59.54, 101.85, 1.78, 61.30), ("M1153432264R", 59.76, 101.75, 1.20, 58.59),
        ("M1168726601L", 57.93, 101.74, 7.12, 64.85), ("M1168726601R", 58.13, 101.64, 4.17, 62.19),
        ("M1184043292L", 60.74, 101.55, 1.77, 62.49), ("M1220510570R", 51.35, 252.11, 1.18, 50.20),
        ("M1225215850R", 20.45, 161.43, 19.49, 4.02), ("M180380148L", 77.18, 266.53, 1.78, 78.95),
        ("M182739022R", 50.80, 256.07, 1.20, 49.63),
    ],
)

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
    # multi-photo: `single` = the photo used for the 1-photo comparison (incidence ~55-60 deg, like ARISTARCH)
    dict(id="olcott",            title="Olcott highlands (many photos)", source="E186N1213", window=(6250, 1450, 400, 400),
         single="M1144011424R"),
]

MAX_MISSING = 0.02          # use only photos that cover the whole window, so every pixel is solved
                            # from the SAME photo set. Measured on Olcott: 11 full-coverage photos give
                            # shape corr 0.89; adding 9 partly covering ones (<= 50% missing) drops it
                            # to 0.57. Different photo sets in different regions carry different
                            # photometric biases, and the seams integrate into large height errors.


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


def _cache_dir(sample, root):
    r, c = sample["window"][:2]
    return os.path.join(root, SOURCES[sample["source"]]["cache"], f"r{r}_c{c}")


def cached_photo_count(sample, root="."):
    """How many of the sample's photos are on disk (a fetch may still be running)."""
    d = _cache_dir(sample, root)
    return sum(os.path.exists(os.path.join(d, ph[0] + ".npy")) for ph in SOURCES[sample["source"]]["photos"])


def is_multi(sample):
    return SOURCES[sample["source"]].get("kind") == "multi"


def available(root="."):
    """Pool samples whose data is on disk (multi-photo samples: fetched with `fetch`)."""
    out = []
    for s in POOL:
        src = SOURCES[s["source"]]
        if is_multi(s):
            if os.path.exists(os.path.join(_cache_dir(s, root), "dtm.npz")) and cached_photo_count(s, root) >= 3:
                out.append(s)
        elif all(os.path.exists(os.path.join(root, src[k])) for k in ("dtm", "image")):
            out.append(s)
    return out


def fetch(sample, root=".", workers=4, log=print):
    """Read the DTM window and every photo's window from NASA, resampled onto the DTM grid, and cache
    them as .npz in data/raw/<site>/r<row>_c<col>/. Resumes: photos already cached are skipped."""
    src = SOURCES[sample["source"]]
    d = _cache_dir(sample, root)
    os.makedirs(d, exist_ok=True)
    Z, grid = read_window_meta(src["dtm"], sample["window"])
    # write-then-rename everywhere, so the app never reads a half-written file during a fetch
    tmp = os.path.join(d, "dtm.tmp.npz")
    np.savez_compressed(tmp, Z=Z, px=grid["px"], transform=np.array(grid["transform"])[:6], crs=str(grid["crs"]))
    os.replace(tmp, os.path.join(d, "dtm.npz"))
    todo = [ph for ph in src["photos"] if not os.path.exists(os.path.join(d, ph[0] + ".npy"))]
    log(f"DTM window read. {len(src['photos']) - len(todo)} photos cached, {len(todo)} to fetch...")

    def one(ph):
        try:
            a = read_onto_grid(src["photo"].format(ph[0]), grid)
        except Exception as e:                       # network trouble: skip, a re-run resumes
            return ph[0], f"FAILED ({e.__class__.__name__}: {e}); run fetch again to retry"
        tmp = os.path.join(d, ph[0] + ".tmp.npy")
        np.save(tmp, a)
        os.replace(tmp, os.path.join(d, ph[0] + ".npy"))
        return ph[0], f"{100 * np.isnan(a).mean():.1f}% of the window has no data"

    failed = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, (pid, msg) in enumerate(ex.map(one, todo), 1):
            log(f"  [{k}/{len(todo)}] {pid}: {msg}")
            failed += msg.startswith("FAILED")
    if failed:
        log(f"{failed} photos failed. Run fetch again to retry them.")
        return False
    log("done.")
    return True


def load_multi(sample, root="."):
    """A fetched multi-photo sample: all usable photos (K, H, W), their sun vectors, NASA heights,
    and the single photo used for the 1-photo comparison."""
    src = SOURCES[sample["source"]]
    d = _cache_dir(sample, root)
    with np.load(os.path.join(d, "dtm.npz")) as f:
        Z, px = f["Z"], float(f["px"])
    ids, imgs, Ls, angles, miss = [], [], [], [], []
    for pid, inc, az, emi, pha in src["photos"]:
        try:
            a = np.load(os.path.join(d, pid + ".npy"))
        except (OSError, ValueError):               # not fetched yet (or being written)
            continue
        if np.isnan(a).mean() > MAX_MISSING:
            continue
        ids.append(pid); imgs.append(a); Ls.append(sun_vector(inc, az)); angles.append((inc, az))
        miss.append(float(np.isnan(a).mean()))
    if len(ids) < 3:
        raise FileNotFoundError("fewer than 3 usable photos cached; run: python scripts/app.py --fetch")
    if sample["single"] in ids:
        k = ids.index(sample["single"])
    else:      # not fetched yet: a fully covering photo with the sun closest to 57 deg, like the preferred one
        k = int(np.argmin([abs(a[0] - 57) + (1e3 if m > 0.02 else 0) for a, m in zip(angles, miss)]))
    return dict(image=imgs[k], Z=Z, px=px, incidence=angles[k][0], azimuth=angles[k][1], L=Ls[k],
                images=np.array(imgs), lights=np.array(Ls), photo_ids=ids, photo_angles=angles,
                lat=None, lon=None, site=src["site"])


def load(sample, root="."):
    """Read one pool sample: photo (I/F), NASA heights (m), pixel size, sun angles and vector.
    Multi-photo samples also carry `images` (K, H, W) and `lights` (K, 3)."""
    if is_multi(sample):
        return load_multi(sample, root)
    src = SOURCES[sample["source"]]
    Z, meta = read_raster(os.path.join(root, src["dtm"]), window=sample["window"])
    I, _ = read_raster(os.path.join(root, src["image"]), window=sample["window"])
    lat, lon = _window_latlon(meta["transform"], Z.shape, src)
    inc, az = sun_from_subsolar(lat, lon, src["sub_solar_lat"], src["sub_solar_lon"])
    return dict(image=I, Z=Z, px=meta["px"], incidence=inc, azimuth=az, L=sun_vector(inc, az),
                lat=lat, lon=lon, site=src["site"])
