"""One photo + sun direction -> our height map -> comparison with the NASA DTM -> figures.

Alignment: heights from shading are only defined up to a constant, and a single image cannot fix
the absolute tilt of a 2 km window (a tiny slope bias integrates into a big tilt). So before
comparing, we subtract the best-fit plane of (ours - NASA) from ours: 3 numbers, no reshaping.
The report gives the errors both with and without this alignment.

Two correlation scores:
  corr_aligned ("app score"): ours, tilted to NASA's tilt, vs NASA. It includes NASA's overall
                slope, so on strongly tilted ground it is high even if the bumps don't match.
  corr_shape  ("shape only"): the tilt is removed from each surface separately, and only the
                bumps/craters are compared. Stricter.
"""
import json
import os
import numpy as np
from . import sfs, metrics, viz
from .geometry import sun_vector

VERSION = 4          # bump when the method or the figures change: the app then rebuilds its cache


def _truth(Z_true):
    Zt = np.nan_to_num(Z_true, nan=np.nanmean(Z_true))
    return Zt - Zt.mean()


def score(Zr, Zt):
    """Align our heights to NASA's (best-fit plane) and score. Returns (Z_ours_aligned, diff, report)."""
    diff = metrics.remove_plane(Zr - Zt)              # aligned difference (ours - NASA)
    Za = Zt + diff
    raw = metrics.height_errors(Zr, Zt)
    return Za, diff, dict(
        corr_aligned=float(np.corrcoef(Za.ravel(), Zt.ravel())[0, 1]),
        # shape only: tilt removed from EACH surface, so NASA's tilt is not credited to us
        corr_shape=metrics.height_errors(Zr, Zt, detrend=True)["corr"],
        rmse_aligned_m=float(np.sqrt(np.mean(diff ** 2))),
        rmse_raw_m=raw["rmse_m"],
        corr_raw=raw["corr"],
        nasa_relief_std_m=float(Zt.std()),
        nasa_relief_range_m=float(np.ptp(Zt)),
    )


def compare(I, Z_true, L, px):
    """Run single-image SFS and compare. Returns (Z_real, Z_ours_aligned, difference, report)."""
    Zt = _truth(Z_true)
    Zr, valid, rho = sfs.single_image(I, L, px)
    Za, diff, rep = score(Zr, Zt)
    rep.update(shadow_fraction=float(1 - valid.mean()), albedo=rho)
    return Zt, Za, diff, rep


def compare_multi(images, lights, Z_true, px):
    """Photometric stereo on all photos and compare. Same return values as compare()."""
    Zt = _truth(Z_true)
    Zr, valid, _ = sfs.multi_image(images, lights, px)
    Za, diff, rep = score(Zr, Zt)
    rep.update(n_photos=int(len(images)), solved_fraction=float(valid.mean()))
    return Zt, Za, diff, rep


def photo_slider(data, out_dir):
    """Multi-photo samples: save every full-coverage photo as slider_<k>.png, ordered by sun azimuth
    (so a slider sweeps the sun around). Returns their descriptions; `index` points into
    data["all_images"], `used` = used by photometric stereo, `default` = the app's 1-photo input."""
    order = sorted(range(len(data["all_ids"])), key=lambda k: data["all_angles"][k][1])
    used = set(data["photo_ids"])
    out = []
    for n, k in enumerate(order):
        pid, (inc, az) = data["all_ids"][k], data["all_angles"][k]
        note = "" if pid in used else "  (not used by PS)"
        viz.photo(data["all_images"][k], inc, az, os.path.join(out_dir, f"slider_{n}.png"),
                  title=f"sun {inc:.0f}° from zenith, az {az:.0f}°{note}")
        out.append(dict(id=pid, index=k, incidence=inc, azimuth=az, used=pid in used,
                        default=pid == data["single_id"]))
    return out


def slider_reconstruction(data, rep, k, out_dir):
    """Single-image SFS from slider photo k: writes s<k>_ours_*.png and s<k>_diff_*.png on the same
    scales as the sample's other views, and returns the scores."""
    e = rep["ps"]["slider"][k]
    inc, az = e["incidence"], e["azimuth"]
    _, Za, diff, r = compare(data["all_images"][e["index"]], data["Z"], sun_vector(inc, az), data["px"])
    v = rep["view_scale"]
    viz.surface_views(Za, data["px"], os.path.join(out_dir, f"s{k}_ours"), tuple(v["zlim"]))
    viz.surface_views(diff, data["px"], os.path.join(out_dir, f"s{k}_diff"), (-v["half"], v["half"]),
                      cmap="coolwarm", clim=(-v["clim"], v["clim"]))
    return r


def run_sample(sample, data, out_dir):
    """data = pool.load(sample). Writes photo.png, real_k.png, ours_k.png, diff_k.png and
    report.json into out_dir. Multi-photo samples also get ps_k.png / psdiff_k.png (photometric
    stereo) and report["ps"]. Returns the report."""
    os.makedirs(out_dir, exist_ok=True)
    Zt, Za, diff, rep = compare(data["image"], data["Z"], data["L"], data["px"])
    multi = "images" in data
    if multi:
        _, Zp, diffp, rep["ps"] = compare_multi(data["images"], data["lights"], data["Z"], data["px"])
        rep["ps"]["photos"] = [dict(id=i, incidence=a[0], azimuth=a[1]) for i, a in zip(data["photo_ids"], data["photo_angles"])]
    rep.update(version=VERSION, id=sample["id"], title=sample["title"], site=data["site"], window=list(sample["window"]),
               px_m=data["px"], incidence_deg=data["incidence"], azimuth_deg=data["azimuth"],
               lat=data["lat"], lon=data["lon"])
    viz.photo(data["image"], data["incidence"], data["azimuth"], os.path.join(out_dir, "photo.png"))
    surfaces = [Zt, Za] + ([Zp] if multi else [])
    lo, hi = min(z.min() for z in surfaces), max(z.max() for z in surfaces)
    pad = 0.05 * (hi - lo)
    zlim = (lo - pad, hi + pad)
    half = (zlim[1] - zlim[0]) / 2                    # same vertical scale for the difference
    viz.surface_views(Zt, data["px"], os.path.join(out_dir, "real"), zlim)
    viz.surface_views(Za, data["px"], os.path.join(out_dir, "ours"), zlim)
    diffs = [diff] + ([diffp] if multi else [])
    m = max(max(np.abs(d).max() for d in diffs), 1e-6)  # same colour scale for both differences
    rep["view_scale"] = dict(zlim=list(map(float, zlim)), half=float(half), clim=float(m))
    viz.surface_views(diff, data["px"], os.path.join(out_dir, "diff"), (-half, half), cmap="coolwarm", clim=(-m, m))
    if multi:
        rep["ps"]["slider"] = photo_slider(data, out_dir)
        viz.surface_views(Zp, data["px"], os.path.join(out_dir, "ps"), zlim)
        viz.surface_views(diffp, data["px"], os.path.join(out_dir, "psdiff"), (-half, half), cmap="coolwarm", clim=(-m, m))
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(rep, f, indent=2)
    return rep
