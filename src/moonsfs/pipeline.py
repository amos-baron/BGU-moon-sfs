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

VERSION = 5          # bump when the method or the figures change: the app then rebuilds its cache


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


def _photos(data):
    """The photos the app can show: one for single-photo samples; for many-photo samples every
    full-coverage photo, ordered by sun azimuth (so a slider sweeps the sun around). `index` points
    into data["all_images"], `used` = used by photometric stereo, `default` = the 1-photo input."""
    if "all_ids" not in data:
        return [dict(id="photo", index=None, incidence=float(data["incidence"]), azimuth=float(data["azimuth"]),
                     used=False, default=True)], [data["image"]]
    order = sorted(range(len(data["all_ids"])), key=lambda k: data["all_angles"][k][1])
    used = set(data["photo_ids"])
    out = [dict(id=data["all_ids"][k], index=k, incidence=float(data["all_angles"][k][0]),
                azimuth=float(data["all_angles"][k][1]), used=data["all_ids"][k] in used,
                default=data["all_ids"][k] == data["single_id"]) for k in order]
    return out, [data["all_images"][k] for k in order]


def _save_surfaces(path, **surfaces):
    np.savez_compressed(path, **{k: v.astype(np.float32) for k, v in surfaces.items()})


def run_sample(sample, data, out_dir):
    """Reconstruct a pool sample and cache it in out_dir: recon.npz (surfaces real, ours, diff and,
    for many-photo samples, ps, psdiff), photo_<k>.png (the photos, see _photos) and report.json.
    Returns the report."""
    os.makedirs(out_dir, exist_ok=True)
    Zt, Za, diff, rep = compare(data["image"], data["Z"], data["L"], data["px"])
    surf = dict(real=Zt, ours=Za, diff=diff)
    if "images" in data:
        _, surf["ps"], surf["psdiff"], rep["ps"] = compare_multi(data["images"], data["lights"], data["Z"], data["px"])
    photos, images = _photos(data)
    for k, I in enumerate(images):
        viz.photo_png(I, os.path.join(out_dir, f"photo_{k}.png"))
    heights = [surf[k] for k in ("real", "ours", "ps") if k in surf]
    diffs = [surf[k] for k in ("diff", "psdiff") if k in surf]
    lo, hi = min(z.min() for z in heights), max(z.max() for z in heights)
    rep.update(version=VERSION, id=sample["id"], title=sample["title"], site=data["site"], window=list(sample["window"]),
               px_m=data["px"], incidence_deg=data["incidence"], azimuth_deg=data["azimuth"],
               lat=data["lat"], lon=data["lon"], photos=photos,
               # shared scales, so every surface of the sample is drawn comparably
               scale=dict(zlim=[float(lo), float(hi)], clim=float(max(max(np.abs(d).max() for d in diffs), 1e-6))))
    _save_surfaces(os.path.join(out_dir, "recon.npz"), **surf)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(rep, f, indent=2)
    return rep


def photo_reconstruction(data, rep, k, out_dir):
    """Single-image SFS from photo k of rep["photos"] (many-photo samples): caches photo<k>.npz
    (surfaces ours, diff) and returns the scores."""
    e = rep["photos"][k]
    _, Za, diff, r = compare(data["all_images"][e["index"]], data["Z"], sun_vector(e["incidence"], e["azimuth"]), data["px"])
    _save_surfaces(os.path.join(out_dir, f"photo{k}.npz"), ours=Za, diff=diff)
    return r
