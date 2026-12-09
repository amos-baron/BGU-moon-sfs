"""The photo pool: top-down LROC NAC photos that have a NASA elevation model (DTM) on the same grid.

Each NASA NAC_DTM product comes with orthoimages: the NAC photo map-projected onto exactly the
DTM's pixel grid (same size, same 5 m pixels). So photo pixel [r, c] and height [r, c] are the
same spot on the Moon. A pool sample is a window of such a pair.

The sun direction is not in the orthoimage label. It comes from the source photo's sub-solar point
(LROC image page, see `info_url`) and the window's latitude/longitude by spherical trigonometry.
This is plumbing, NOT course material. Checked against LROC: it gives incidence 54.42 deg for
M1243998049, the same value LROC lists.

Every sample is fetched as a WINDOW (`fetch`), read straight from NASA's server, so nothing large is
downloaded: `python install.py` chooses what to fetch. Single-photo samples read from the full local
files instead if they are in data/raw/ (the older manual download), which is faster.

Terrains (`terrain` key) group the samples: "aristarchus" (single photo, 8 windows) and "olcott"
(many photos, photometric stereo, 2 windows).

Multi-photo samples (kind="multi") come from an LROC NAC_PHO photometric site: many photos of one
spot under different suns, all controlled to a NASA DTM. They feed photometric stereo. The files are
huge (up to 6 GB each), so `fetch` reads only the window from NASA's server (GDAL /vsicurl/),
resamples it onto the DTM's 5 m grid and caches it in data/raw/<site>/ (one-time, ~20 min).
We use ONLY band 1 (I/F) and each photo's average sun angles from the LROC site page. Bands 2-4
(per-pixel angles) were computed by NASA from the DTM itself, so using them would leak the answer.
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .geometry import sun_vector
from .io import read_window_meta, read_onto_grid

MOON_RADIUS_M = 1737400.0

PDS = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/"

SOURCES = {
    "M1243998049": dict(
        kind="single", terrain="aristarchus",
        site="ARISTARCH12 (secondary craters NW of Aristarchus)",
        dtm=PDS + "NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12.TIF",
        image=PDS + "NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG",
        local_dtm="data/raw/NAC_DTM_ARISTARCH12.TIF",                  # used if present (full download)
        local_image="data/raw/NAC_DTM_ARISTARCH12_M1243998049_5M.IMG",
        cache="data/raw/ARISTARCH12",
        sub_solar_lat=-0.57, sub_solar_lon=0.51,           # degrees, from the LROC image page
        proj_center_lat=27.0, proj_center_lon=180.0,       # equirectangular projection (label)
        info_url="https://wms.lroc.asu.edu/lroc/view_lroc/LRO-L-LROC-2-EDR-V1.0/M1243998049LE",
    ),
    "E186N1213": dict(
        kind="multi", terrain="olcott",
        site="Olcott highlands (NAC_PHO_E186N1213, 'Highlands Mixed Spectra', 18.7N 121E)",
        dtm=PDS + "NAC_DTM/OLCOTTMELT/NAC_DTM_OLCOTTMELT.TIF",
        photo=PDS + "NAC_PHO/E186N1213/NAC_PHO_E186N1213_{}.IMG",
        cache="data/raw/E186N1213",
        info_url="https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_PHO_E186N1213",
        # (photo id, incidence, sub-solar azimuth clockwise from north, emission, phase) from the LROC
        # site page: photos with incidence 20-78 deg and emission < 25 deg whose footprint covers the
        # pool windows. Ids ending L/R are the two halves (left/right camera) of the same shot.
        # Azimuth convention checked: Lambert render of the DTM vs the photo gives corr +0.87
        # (M1184043292L) and +0.71 (M1144011424R), and the sign flips with azimuth + 180.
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
    ),
}

TERRAINS = {
    "aristarchus": "Aristarchus plateau: 1 photo per sample (single-image SFS), ~1 min per sample",
    "olcott": "Olcott highlands: 23 photos per sample (photometric stereo), ~20 min per sample (reads ~1 GB from NASA)",
}

# window = (row0, col0, height, width) in DTM pixels (5 m). 400 px = 2 km.
POOL = [
    dict(id="rolling",           title="Rolling terrain",              source="M1243998049", window=(6800, 1600, 400, 400)),
    dict(id="bright-crater",     title="Fresh bright crater (600 m)",  source="M1243998049", window=(1400, 2100, 400, 400)),
    dict(id="small-craters",     title="Cluster of small craters",     source="M1243998049", window=(2000, 2100, 400, 400)),
    dict(id="depression",        title="Large shallow depression",     source="M1243998049", window=(200, 1600, 400, 400)),
    dict(id="dark-plain-crater", title="Crater on a dark plain",       source="M1243998049", window=(800, 2100, 400, 400)),
    dict(id="slope-crater",      title="Bright crater on a slope",     source="M1243998049", window=(8000, 1100, 400, 400)),
    dict(id="pitted-plain",      title="Pitted plain",                 source="M1243998049", window=(3200, 1100, 400, 400)),
    dict(id="hummocky",          title="Hummocky ejecta",              source="M1243998049", window=(11600, 1600, 400, 400)),
    # multi-photo: `single` = the photo used for the 1-photo comparison (incidence ~56 deg, like ARISTARCH)
    dict(id="olcott",            title="Olcott highlands A (many photos)", source="E186N1213", window=(6250, 1450, 400, 400),
         single="M1144011424R"),
    dict(id="olcott-b",          title="Olcott highlands B (many photos)", source="E186N1213", window=(5450, 1450, 400, 400),
         single="M1144011424R"),
]

# Which photos photometric stereo uses (multi-photo samples). Rule fixed on window A, then tested
# unchanged on window B (docs/PLAN.md):
MAX_MISSING = 0.02      # only shots covering the whole window: every pixel is solved from the SAME set.
                        # Mixing sets across coverage edges leaves seams that integrate into big errors.
MAX_INCIDENCE = 55.0    # low-sun shots (incidence > 55 deg: long shadows, Lambert fits the Moon worse)
                        # made window A much worse when added (shape corr 0.83 -> -0.07 with all 15).


def terrain(sample):
    return SOURCES[sample["source"]]["terrain"]


def samples_by_terrain():
    """{terrain: [samples in POOL order]}"""
    out = {t: [] for t in TERRAINS}
    for s in POOL:
        out[terrain(s)].append(s)
    return out


def select_samples(preset, terrains=None, counts=None):
    """Samples to install. preset: "minimal" (the first single-photo sample), "stereo" (the first
    many-photo sample: one spot, all its photos), "full" (all), or "custom" with terrains (list of
    names) and counts ({terrain: number of examples})."""
    by = samples_by_terrain()
    if preset == "minimal":
        return by["aristarchus"][:1]
    if preset == "stereo":
        return by["olcott"][:1]
    if preset == "full":
        return list(POOL)
    if preset != "custom":
        raise ValueError(preset)
    out = []
    for t in terrains:
        n = (counts or {}).get(t, 1)
        if not 0 <= n <= len(by[t]):
            raise ValueError(f"{t} has {len(by[t])} examples, asked for {n}")
        out += by[t][:n]
    return out


def sun_from_subsolar(lat, lon, sub_lat, sub_lon):
    """Sun (incidence, azimuth clockwise from north) in degrees at (lat, lon), given the sub-solar
    point: incidence = angular distance to it, azimuth = initial great-circle bearing to it."""
    la, lo, sla, slo = np.radians([lat, lon, sub_lat, sub_lon])
    d = slo - lo
    cos_i = np.sin(la) * np.sin(sla) + np.cos(la) * np.cos(sla) * np.cos(d)
    az = np.arctan2(np.sin(d) * np.cos(sla), np.cos(la) * np.sin(sla) - np.sin(la) * np.cos(sla) * np.cos(d))
    return float(np.degrees(np.arccos(cos_i))), float(np.degrees(az) % 360)


def _window_latlon(transform, shape, src):
    """Centre of a window in planetocentric lat/lon (equirectangular projection).
    transform = (a, b, c, d, e, f) affine coefficients."""
    a, _, c, _, e, f = transform[:6]
    x = c + a * shape[1] / 2
    y = f + e * shape[0] / 2
    lat = np.degrees(y / MOON_RADIUS_M)
    lon = src["proj_center_lon"] + np.degrees(x / (MOON_RADIUS_M * np.cos(np.radians(src["proj_center_lat"]))))
    return float(lat), float(lon % 360)


def _cache_dir(sample, root):
    r, c = sample["window"][:2]
    return os.path.join(root, SOURCES[sample["source"]]["cache"], f"r{r}_c{c}")


def is_multi(sample):
    return SOURCES[sample["source"]].get("kind") == "multi"


def cached_photo_count(sample, root="."):
    """How many of the sample's photos are on disk (a fetch may still be running)."""
    d = _cache_dir(sample, root)
    return sum(os.path.exists(os.path.join(d, ph[0] + ".npy")) for ph in SOURCES[sample["source"]]["photos"])


def _local_full_files(src, root):
    return all(os.path.exists(os.path.join(root, src[k])) for k in ("local_dtm", "local_image"))


def is_fetched(sample, root="."):
    d = _cache_dir(sample, root)
    if is_multi(sample):
        return os.path.exists(os.path.join(d, "dtm.npz")) and cached_photo_count(sample, root) >= 3
    return os.path.exists(os.path.join(d, "image.npy")) or _local_full_files(SOURCES[sample["source"]], root)


def available(root="."):
    """Pool samples whose data is on disk."""
    return [s for s in POOL if is_fetched(s, root)]


def _save(path, **arrays):
    """Write-then-rename, so the app never reads a half-written file while a fetch runs."""
    tmp = path + ".tmp.npz"
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def _save_dtm(d, Z, grid):
    _save(os.path.join(d, "dtm.npz"), Z=Z, px=grid["px"], transform=np.array(grid["transform"])[:6],
          crs=str(grid["crs"]))


def _retry(f, *args, tries=4):
    """Call f; if NASA's server answers 429 ("too many requests"), wait 1, 2, 3 min and try again.
    NOT course material (network plumbing)."""
    for attempt in range(tries):
        try:
            return f(*args)
        except Exception as e:
            if "429" not in str(e) or attempt == tries - 1:
                raise
            time.sleep(60 * (attempt + 1))


def _cached_grid(path):
    """The grid of a cached dtm.npz (to resume a fetch without reading the DTM again)."""
    from rasterio.crs import CRS
    from affine import Affine
    with np.load(path) as f:
        return f["Z"], {"crs": CRS.from_string(str(f["crs"])), "transform": Affine(*f["transform"]),
                        "px": float(f["px"]), "shape": f["Z"].shape}


def fetch(sample, root=".", workers=4, log=print):
    """Read the sample's DTM window and photo window(s) and cache them in data/raw/<site>/r<row>_c<col>/.
    Multi-photo samples: every photo is resampled onto the DTM's 5 m grid; resumes, skipping photos
    already cached. Returns True when complete."""
    src = SOURCES[sample["source"]]
    d = _cache_dir(sample, root)
    os.makedirs(d, exist_ok=True)
    if not is_multi(sample):
        local = _local_full_files(src, root)
        dtm = os.path.join(root, src["local_dtm"]) if local else src["dtm"]
        img = os.path.join(root, src["local_image"]) if local else src["image"]
        Z, grid = _retry(read_window_meta, dtm, sample["window"])
        I, _ = _retry(read_window_meta, img, sample["window"])          # orthoimage: same grid as the DTM
        tmp = os.path.join(d, "image.tmp.npy")
        np.save(tmp, I.astype(np.float32))
        _save_dtm(d, Z, grid)
        os.replace(tmp, os.path.join(d, "image.npy"))           # written last: marks the sample complete
        log(f"  {sample['title']}: done")
        return True

    try:
        Z, grid = _cached_grid(os.path.join(d, "dtm.npz"))
    except (OSError, KeyError, ValueError):
        Z, grid = _retry(read_window_meta, src["dtm"], sample["window"])
        _save_dtm(d, Z, grid)
    todo = [ph for ph in src["photos"] if not os.path.exists(os.path.join(d, ph[0] + ".npy"))]
    log(f"  {sample['title']}: DTM window read. {len(src['photos']) - len(todo)} photos cached, "
        f"{len(todo)} to fetch...")

    def one(ph):
        try:
            a = _retry(read_onto_grid, src["photo"].format(ph[0]), grid)
        except Exception as e:                       # network trouble: skip, a re-run resumes
            return ph[0], f"FAILED ({e.__class__.__name__}: {e}); run again to retry"
        tmp = os.path.join(d, ph[0] + ".tmp.npy")
        np.save(tmp, a)
        os.replace(tmp, os.path.join(d, ph[0] + ".npy"))
        return ph[0], f"{100 * np.isnan(a).mean():.1f}% of the window has no data"

    failed = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, (pid, msg) in enumerate(ex.map(one, todo), 1):
            log(f"    [{k}/{len(todo)}] {pid}: {msg}")
            failed += msg.startswith("FAILED")
    if failed:
        log(f"  {failed} photos failed. Run the install again to retry them (finished ones are kept).")
        return False
    log(f"  {sample['title']}: done")
    return True


def _shots(sample, root):
    """Fetched photos of a multi-photo sample, with the two camera halves (ids ...L / ...R) of one
    shot merged into one image (same moment, same sun). Returns list of (shot id, image, inc, az)."""
    d = _cache_dir(sample, root)
    halves = {}
    for pid, inc, az, emi, pha in SOURCES[sample["source"]]["photos"]:
        try:
            a = np.load(os.path.join(d, pid + ".npy"))
        except (OSError, ValueError):               # not fetched yet (or being written)
            continue
        halves.setdefault(pid[:-1], []).append((pid, a, inc, az))
    shots = []
    for base, hs in halves.items():
        a = hs[0][1]
        for h in hs[1:]:
            a = np.where(np.isfinite(a), a, h[1])
        name = hs[0][0] if len(hs) == 1 else base + "L+R"
        shots.append((name, a, float(np.mean([h[2] for h in hs])), float(np.mean([h[3] for h in hs]))))
    return shots


def load_multi(sample, root="."):
    """A fetched multi-photo sample: the usable shots (K, H, W) for photometric stereo (rule:
    MAX_MISSING, MAX_INCIDENCE), their sun vectors, NASA heights, and the single photo used for the
    1-photo comparison."""
    src = SOURCES[sample["source"]]
    d = _cache_dir(sample, root)
    with np.load(os.path.join(d, "dtm.npz")) as f:
        Z, px = f["Z"], float(f["px"])
    shots = [s for s in _shots(sample, root) if np.isnan(s[1]).mean() <= MAX_MISSING]
    use = [s for s in shots if s[2] <= MAX_INCIDENCE]
    if len(use) < 3:
        raise FileNotFoundError("fewer than 3 usable photos cached; run: python install.py")
    single = [s for s in shots if s[0] == sample["single"]]
    if not single:          # not fetched (yet): the full-coverage shot with the sun closest to 56 deg
        single = [min(shots, key=lambda s: abs(s[2] - 56))]
    _, I, inc, az = single[0]
    return dict(image=I, Z=Z, px=px, incidence=inc, azimuth=az, L=sun_vector(inc, az),
                images=np.array([s[1] for s in use]), lights=np.array([sun_vector(s[2], s[3]) for s in use]),
                photo_ids=[s[0] for s in use], photo_angles=[(s[2], s[3]) for s in use],
                lat=None, lon=None, site=src["site"])


def load(sample, root="."):
    """Read one fetched pool sample: photo (I/F), NASA heights (m), pixel size, sun angles and vector.
    Multi-photo samples also carry `images` (K, H, W) and `lights` (K, 3)."""
    if is_multi(sample):
        return load_multi(sample, root)
    src = SOURCES[sample["source"]]
    d = _cache_dir(sample, root)
    if not os.path.exists(os.path.join(d, "image.npy")):
        fetch(sample, root, log=lambda m: None)                 # from the local full files (fast)
    with np.load(os.path.join(d, "dtm.npz")) as f:
        Z, px, tr = f["Z"], float(f["px"]), f["transform"]
    I = np.load(os.path.join(d, "image.npy")).astype(float)
    lat, lon = _window_latlon(tr, Z.shape, src)
    inc, az = sun_from_subsolar(lat, lon, src["sub_solar_lat"], src["sub_solar_lon"])
    return dict(image=I, Z=Z, px=px, incidence=inc, azimuth=az, L=sun_vector(inc, az),
                lat=lat, lon=lon, site=src["site"])
