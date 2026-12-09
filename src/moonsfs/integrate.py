"""From slopes (p, q) to heights Z (needle map / 2.5D sketch -> depth, course p.138-139).

fourier_integration: Frankot-Chellappa. Built only from the Fourier transform and its derivative
property  d/dx f  <->  i*w*F(w)  (course p.34-50, properties table p.44, 2D p.48-49): transform p and
q, find the Z whose derivative spectrum is closest to them (least squares), transform back.
The paper itself is not in the course; every step it uses is.
"""
import numpy as np
from scipy import ndimage


def _to_pixel_grads(p, q, px):
    """Slopes (east, north) -> height change per pixel along +col and +row."""
    return p * px, -q * px


def fourier_integration(p, q, px=1.0, along=None, cross_weight=1.0):
    """Frankot-Chellappa integration with the FFT (course p.34-50; derivative property p.44).

    In the Fourier domain  F{dZ/dx} = i*wx*Zh  and  F{dZ/dy} = i*wy*Zh.  Given measured slope
    spectra Gx, Gy, the least-squares Zh minimising |i wx Zh - Gx|^2 + |i wy Zh - Gy|^2 is
        Zh = (-i wx Gx - i wy Gy) / (wx^2 + wy^2)       (Zh at w = 0 is the unknown mean height).
    The FFT assumes a periodic image, so the slopes are first mirrored (Z extended as an even
    function), which removes the jump at the borders.

    Weighted version: write the slope as a component along a direction `along` (unit (east, north)
    vector, with frequency a = w.along) and one across it (b = w.across). Weighting the
    across-equation by cross_weight = lam gives the least-squares solution
        Zh = (-i a Ga - i lam b Gb) / (a^2 + lam b^2).
    lam = 1 is the plain version above. lam < 1 trusts the along-direction slopes more. Single-image
    SFS uses this, because it measures only the slope along the sun direction (sfs.py)."""
    gx, gy = _to_pixel_grads(p, q, px)              # dZ/dcol, dZ/drow
    H, W = p.shape
    # even extension of Z  ->  dZ/dcol is odd across the column mirror, even across the row mirror
    gx = np.block([[gx, -gx[:, ::-1]], [gx[::-1], -gx[::-1, ::-1]]])
    gy = np.block([[gy, gy[:, ::-1]], [-gy[::-1], -gy[::-1, ::-1]]])
    wx = 2 * np.pi * np.fft.fftfreq(2 * W)[None, :]
    wy = 2 * np.pi * np.fft.fftfreq(2 * H)[:, None]
    Gx, Gy = np.fft.fft2(gx), np.fft.fft2(gy)
    if along is None:
        along, cross_weight = (1.0, 0.0), 1.0
    dc, dr = along[0], -along[1]                    # the direction in pixel (col, row) axes
    a, b = wx * dc + wy * dr, -wx * dr + wy * dc    # frequency along / across
    Ga, Gb = Gx * dc + Gy * dr, -Gx * dr + Gy * dc  # slope spectra along / across
    den = a ** 2 + cross_weight * b ** 2
    den[0, 0] = 1.0
    Zh = (-1j * a * Ga - 1j * cross_weight * b * Gb) / den
    Zh[0, 0] = 0.0
    Z = np.real(np.fft.ifft2(Zh))[:H, :W]
    return Z - Z.mean()


def fill_invalid(a, valid, iters=500):
    """Fill pixels where `valid` is False by repeated neighbour averaging (harmonic inpainting).
    Each step is a 4-neighbour averaging filter (smoothing by local averaging, course p.60-61)
    applied only inside the holes; the hole-filling use itself is NOT a course algorithm.
    Use on p and q before integrating: pixels lit in fewer than 3 images have no photometric
    stereo solution, and leaving them at 0 corrupts the whole integrated surface."""
    out = np.where(valid, a, 0.0).astype(float)
    if valid.all():
        return out
    # start from the nearest valid value, then smooth inside the holes only
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    out = out[idx[0], idx[1]]
    hole = ~valid
    for _ in range(iters):
        P = np.pad(out, 1, mode="edge")
        avg = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
        out[hole] = avg[hole]
    return out
