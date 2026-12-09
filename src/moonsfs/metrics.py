"""Evaluation against ground truth. Error measures (RMSE, correlation, angle between normals,
least-squares plane removal) are plain evaluation statistics, NOT course algorithms; only the
crater precision / recall is course material (p.70)."""
import numpy as np


def remove_plane(Z, mask=None):
    """Subtract the least-squares plane a*row + b*col + c."""
    m = np.ones_like(Z, bool) if mask is None else mask
    rr, cc = np.nonzero(m)
    A = np.c_[rr, cc, np.ones(len(rr))]
    coef, *_ = np.linalg.lstsq(A, Z[m], rcond=None)
    R, C = np.mgrid[0:Z.shape[0], 0:Z.shape[1]]
    return Z - (coef[0] * R + coef[1] * C + coef[2])


def height_errors(Z_rec, Z_true, mask=None, fit_scale=False, detrend=False):
    """Heights are only known up to a constant (and, if albedo/light are uncertain, a scale).
    Removes the mean (and optionally a least-squares scale) before comparing.
    detrend=True also removes the best-fit plane from both: a small constant bias in the normals
    (e.g. from per-image intensity calibration) integrates into a large tilt over the window."""
    m = np.ones_like(Z_true, bool) if mask is None else mask
    if detrend:
        Z_rec, Z_true = remove_plane(Z_rec, m), remove_plane(Z_true, m)
    a, b = Z_rec[m] - Z_rec[m].mean(), Z_true[m] - Z_true[m].mean()
    s = (a @ b) / (a @ a) if fit_scale else 1.0
    e = s * a - b
    return dict(rmse_m=float(np.sqrt(np.mean(e ** 2))), corr=float(np.corrcoef(a, b)[0, 1]),
                rel_rmse=float(np.sqrt(np.mean(e ** 2)) / b.std()), scale=float(s))


def normal_angle_error(n_rec, n_true, mask=None):
    """Angular error between normal fields, degrees (mean, median, 90th percentile)."""
    cos = np.clip((n_rec * n_true).sum(-1), -1, 1)
    ang = np.degrees(np.arccos(cos))
    if mask is not None:
        ang = ang[mask]
    return dict(mean=float(ang.mean()), median=float(np.median(ang)), p90=float(np.percentile(ang, 90)))


def crater_scores(found, truth, center_tol=0.35, radius_tol=0.35):
    """Greedy matching: a detection is correct if its centre is within center_tol*R and its
    radius within radius_tol*R of an unmatched true crater. Precision/recall: course p.70."""
    used, tp = set(), 0
    for f in sorted(found, key=lambda d: -d.get("score", 0)):
        f["hit"] = False
        for j, t in enumerate(truth):
            if j in used:
                continue
            if (np.hypot(f["row"] - t["row"], f["col"] - t["col"]) < center_tol * t["r_px"]
                    and abs(f["r_px"] - t["r_px"]) < radius_tol * t["r_px"]):
                used.add(j); f["hit"] = True; tp += 1
                break
    P = tp / len(found) if found else 0.0
    R = tp / len(truth) if truth else 0.0
    return dict(tp=tp, n_found=len(found), n_true=len(truth), precision=P, recall=R)
