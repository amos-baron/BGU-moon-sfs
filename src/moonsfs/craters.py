"""Crater detection on the recovered HEIGHT map.

  1. rim_map: -Laplacian of Gaussian of Z (Marr-Hildreth / "Mexican hat", course p.65-67;
     Gaussian p.63-64): rims are ridges = strongly convex. Thresholded (p.124-126) and thinned by
     non-maximum suppression (Canny's NMS step, course p.67-68).
  2. hough_circles: circle Hough transform (course p.103-107, circles p.106): for each radius R every rim pixel
     (x, y) votes for the centres (x + R sin t, y - R cos t), t in [0, 2pi); peaks of the
     accumulator are circles. Votes normalised by circumference so big and small circles compare.

Why on Z and not on the image: in a shaded image the brightness gradient inside a bowl points
towards the sun, not towards the crater centre, so edge-based votes land in the wrong place.
On the height map the geometry is radial. (Found in the simulation; worth a figure in the report.)
"""
import numpy as np
from scipy import ndimage


def rim_map(Z, sigma=1.5, keep_frac=0.12):
    """Binary map of thin ridge pixels (candidate crater rims)."""
    lap = -ndimage.gaussian_laplace(Z, sigma)
    thr = np.quantile(lap, 1 - keep_frac)
    strong = (lap >= thr) & (lap > 0)
    # non-maximum suppression: keep pixels that are a local max along at least one direction
    P = np.pad(lap, 1, mode="edge")
    c = P[1:-1, 1:-1]
    nms = np.zeros_like(strong)
    for (dr, dc) in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        a = P[1 + dr:P.shape[0] - 1 + dr, 1 + dc:P.shape[1] - 1 + dc]
        b = P[1 - dr:P.shape[0] - 1 - dr, 1 - dc:P.shape[1] - 1 - dc]
        nms |= (c >= a) & (c >= b)
    return strong & nms, lap


def hough_circles(edges, r_min, r_max, peak_thresh=0.5, max_circles=30, suppress=0.7):
    """Returns list of dicts {row, col, r_px, score}; score ~ fraction of the circle covered."""
    H, W = edges.shape
    radii = np.arange(r_min, r_max + 1)
    acc = np.zeros((len(radii), H, W))
    er, ec = np.nonzero(edges)
    for i, r in enumerate(radii):
        n = int(np.ceil(2 * np.pi * r))
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        offs = np.unique(np.round(np.c_[r * np.sin(th), r * np.cos(th)]).astype(int), axis=0)
        for dr, dc in offs:
            rr, cc = er + dr, ec + dc
            ok = (rr >= 0) & (rr < H) & (cc >= 0) & (cc < W)
            np.add.at(acc[i], (rr[ok], cc[ok]), 1.0)
        acc[i] /= len(offs)
    found = []
    for _ in range(max_circles):
        k = int(np.argmax(acc))
        i, r0, c0 = np.unravel_index(k, acc.shape)
        s = acc[i, r0, c0]
        if s < peak_thresh:
            break
        R = radii[i]
        found.append(dict(row=float(r0), col=float(c0), r_px=float(R), score=float(s)))
        rr, cc = np.mgrid[0:H, 0:W]
        for j, Rj in enumerate(radii):
            acc[j][(rr - r0) ** 2 + (cc - c0) ** 2 < (suppress * max(R, Rj)) ** 2] = 0
    return found


def detect(Z, r_min=5, r_max=45, sigma=1.5, keep_frac=0.12, peak_thresh=0.5):
    edges, lap = rim_map(Z, sigma, keep_frac)
    return hough_circles(edges, r_min, r_max, peak_thresh), edges
