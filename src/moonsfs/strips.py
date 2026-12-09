"""Single-image shape from shading by characteristic strips (course p.159-161; R(p,q) p.156).  *** TODO ***

This is milestone M4 in docs/PLAN.md — intentionally left for you to implement.

The image irradiance equation I(x, y) = R(p, q) is a first-order PDE. Given (x, y, Z, p, q)
at a starting point, march along a characteristic curve with arc parameter s:

    dx/ds = R_p          dy/ds = R_q          dZ/ds = p R_p + q R_q
    dp/ds = I_x          dq/ds = I_y

where R_p, R_q are partial derivatives of the reflectance map at the current (p, q)
(for Lambertian: R(p,q) = (-p Lx - q Ly + Lz) / sqrt(1 + p^2 + q^2)),
and I_x, I_y are image derivatives (smooth the image first — Gaussian, course p.63-64).

Starting points (course p.161): the brightest points ("singular points") have n = L,
so (p, q) there is known: p0 = -Lx/Lz, q0 = -Ly/Lz. At the singular point the gradient is
zero and the march cannot move, so start on a SMALL CIRCLE around it (radius ~2-3 px),
with (p, q) on the circle approximated from the local quadratic shape, and launch one
strip per point on the circle.

Suggested implementation steps (ask Claude Code to do them one at a time, with a test each):
  1. reflectance_map(p, q, L) and its partial derivatives R_p, R_q (analytic).
  2. find_singular_points(I, L): local maxima of the smoothed image with I ~ max(I).
  3. initial_circle(point, radius, n_strips, L): (x, y, Z, p, q) per starting point.
  4. march(I, L, state, step, n_steps): RK2 / Euler integration of the 5 ODEs above,
     bilinear interpolation of I_x, I_y; stop when leaving the image, entering shadow,
     or when |I - R(p,q)| grows beyond a tolerance.
  5. rasterise the strips into a sparse height map + mask; fill gaps by interpolation.
  6. Evaluate on synthetic data (tests/test_strips.py) BEFORE trying a real NAC image.

Known weaknesses to measure and report: error accumulation along strips, sensitivity to noise
(uses image derivatives), and gaps between diverging strips.
"""
import numpy as np


def reflectance_map(p, q, L):
    """Lambertian R(p, q) for sun vector L. Returns R, R_p, R_q."""
    raise NotImplementedError("M4: implement the reflectance map and its derivatives")


def find_singular_points(I, L, sigma=1.5, rel_thresh=0.98):
    raise NotImplementedError("M4")


def characteristic_strips(I, L, px=1.0, **kwargs):
    """Return (Z_sparse, mask): heights along the strips (relative), and where they are defined."""
    raise NotImplementedError("M4: see module docstring for the algorithm and steps")
