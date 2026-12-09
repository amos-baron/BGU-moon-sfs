"""Shape from shading from ONE top-down image and the sun direction.

Course basis
  * Lambertian image formation, I = rho * (n . L)                    (course p.150-153)
  * Orthographic nadir camera, gradient space (p, q)                  (course p.15-16, p.154)
  * Reflectance map R(p, q): one image gives one equation I = R(p, q)
    per pixel, i.e. a contour in gradient space, not a point          (course p.156)
  * Characteristic strips: the single-image SFS equation is solved
    along curves; for a Lambertian surface lit from the side these
    curves run (nearly) along the sun's horizontal direction          (course p.158-160)
  * Gaussian smoothing before using image values                     (course p.63-64)
  * High-pass = signal minus its Gaussian blur (low-pass)             (course p.63-64, Fourier filtering p.37-50)
  * Slopes -> heights: Fourier (Frankot-Chellappa) integration,
    least squares weighted towards the along-sun slopes               (integrate.py, p.37-50)

The method
  Split the slope into a component s ALONG the sun's horizontal direction u and a component
  ACROSS it. To first order, only s changes the brightness: with s = tan(beta),
        I / rho = (cos i - s sin i) / sqrt(1 + s^2) = cos(i + beta)
  so every pixel gives  beta = arccos(I / rho) - i  directly. The cross-sun slope cannot be seen
  in one image (this is why the course needs strips or several images). We set it to 0.
  That is the one assumption here that the course does not make, and it is the main error
  source. Albedo rho comes from assuming the window is flat on average:
  mean(I) = rho * cos(i).
  Pixels too dark to use (cast shadows) carry no information. They are filled from their
  neighbours (integrate.fill_invalid) before integration.

Two refinements (tested on 74 windows of 2 km along the ARISTARCH12 strip, see docs/PLAN.md):
  * highpass: slow brightness changes over ~1 km are mostly albedo (bright ejecta) or photometry,
    not slope, and integration magnifies them into big height errors. Removing the Gaussian-blurred
    part of the slope field (sigma 200 px) helps.
  * cross_weight: we MEASURE only the along-sun slope; "cross-sun slope = 0" is a guess. Weighting
    that guess at 0.3 in the least-squares integration helps.
  Together they improve the result on 64% of windows: median height correlation 0.90 -> 0.91, and
  0.60 -> 0.64 after tilt removal.
"""
import numpy as np
from scipy import ndimage
from .integrate import fill_invalid, fourier_integration


def single_image(I, L, px=1.0, sigma=1.0, shadow_frac=0.05, highpass=200, cross_weight=0.3):
    """I: (H, W) top-down image, L: unit sun vector (geometry.sun_vector), px: metres/pixel.
    highpass: Gaussian sigma in pixels of the slow part removed from the slopes (None = off).
    cross_weight: weight of the "cross-sun slope = 0" assumption in the integration (1 = plain).
    Returns (Z [m, mean 0], valid mask, albedo rho)."""
    L = np.asarray(L, float)
    horiz = np.hypot(L[0], L[1])
    if horiz < 1e-3:
        raise ValueError("sun overhead: a single image has no shading direction to work with")
    Is = ndimage.gaussian_filter(np.nan_to_num(I, nan=np.nanmean(I)), sigma)
    rho = Is.mean() / L[2]
    E = Is / rho
    valid = E > shadow_frac
    inc = np.arccos(L[2])
    u = L[:2] / horiz                                  # (east, north) direction towards the sun
    s = np.tan(np.arccos(np.clip(E, 0, 1)) - inc)      # slope along u
    s = fill_invalid(s, valid)
    if highpass:
        s = s - ndimage.gaussian_filter(s, highpass, mode="reflect")
    Z = fourier_integration(s * u[0], s * u[1], px, along=u, cross_weight=cross_weight)
    return Z, valid, float(rho)
