"""From slopes (p, q) to heights Z. NOT course material (the course stops at the 2.5D
needle map, p.139) — but every shape-from-shading pipeline needs it.

Two methods:
  path_integration  ... simplest: cumulative sums along rows/columns, averaged over 2 paths.
                         Easy to explain; errors accumulate along the path.
  poisson_dct       ... least-squares: find Z whose gradient is closest to (p, q).
                         Solves laplacian(Z) = div(p, q) with Neumann boundaries via the
                         discrete cosine transform (Simchony et al. 1990). Same idea as
                         Frankot-Chellappa (Fourier, course p.37-50) without assuming periodicity.
"""
import numpy as np
from scipy.fft import dctn, idctn


def _to_pixel_grads(p, q, px):
    """Slopes (east, north) -> height change per pixel along +col and +row."""
    return p * px, -q * px


def path_integration(p, q, px=1.0):
    gx, gy = _to_pixel_grads(p, q, px)          # dZ/dcol, dZ/drow
    H, W = p.shape
    # path A: down the first column, then along every row
    za = np.zeros((H, W))
    za[1:, 0] = np.cumsum((gy[1:, 0] + gy[:-1, 0]) / 2)
    za[:, 1:] = za[:, :1] + np.cumsum((gx[:, 1:] + gx[:, :-1]) / 2, axis=1)
    # path B: along the first row, then down every column
    zb = np.zeros((H, W))
    zb[0, 1:] = np.cumsum((gx[0, 1:] + gx[0, :-1]) / 2)
    zb[1:, :] = zb[:1, :] + np.cumsum((gy[1:, :] + gy[:-1, :]) / 2, axis=0)
    Z = (za + zb) / 2
    return Z - Z.mean()


def poisson_dct(p, q, px=1.0):
    """Least squares  min_Z ||D Z - g||^2  with forward differences D and Neumann boundaries.
    Normal equations D^T D Z = D^T g are diagonalised by the 2D DCT-II."""
    gx, gy = _to_pixel_grads(p, q, px)              # central slopes at pixel centres
    H, W = p.shape
    # slopes at forward-difference positions (between pixel i and i+1)
    fx = (gx[:, :-1] + gx[:, 1:]) / 2               # (H, W-1)
    fy = (gy[:-1, :] + gy[1:, :]) / 2               # (H-1, W)
    b = np.zeros((H, W))                            # b = D^T g
    b[:, 1:] += fx; b[:, :-1] -= fx
    b[1:, :] += fy; b[:-1, :] -= fy
    B = dctn(b, type=2, norm="ortho")
    yy, xx = np.mgrid[0:H, 0:W]
    lam = (2 - 2 * np.cos(np.pi * xx / W)) + (2 - 2 * np.cos(np.pi * yy / H))   # eigenvalues of D^T D
    lam[0, 0] = 1.0
    Zh = B / lam
    Zh[0, 0] = 0.0
    Z = idctn(Zh, type=2, norm="ortho")
    return Z - Z.mean()


def fill_invalid(a, valid, iters=500):
    """Fill pixels where `valid` is False by repeated neighbour averaging (harmonic inpainting).
    Use on p and q before integrating: pixels lit in fewer than 3 images have no photometric
    stereo solution, and leaving them at 0 corrupts the whole integrated surface."""
    out = np.where(valid, a, 0.0).astype(float)
    if valid.all():
        return out
    # start from the nearest valid value, then smooth inside the holes only
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    out = out[idx[0], idx[1]]
    hole = ~valid
    for _ in range(iters):
        P = np.pad(out, 1, mode="edge")
        avg = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
        out[hole] = avg[hole]
    return out
