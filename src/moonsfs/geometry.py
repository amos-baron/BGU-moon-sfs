"""Coordinate conventions and surface geometry.

CONVENTIONS (used everywhere in this package — keep them!)
  * Arrays are indexed [row, col]. Row 0 is the NORTH edge (map-projected, north-up image).
  * x = east  = +col direction.   y = north = -row direction.   z = up.
  * Heights Z and pixel size `px` are in metres. Slopes p, q are dimensionless (m/m).
        p = dZ/dx (east),  q = dZ/dy (north)
  * Gradient space and surface normal (course p.154; tangent plane / normal p.139-140):  n = (-p, -q, 1) / sqrt(1 + p^2 + q^2)
  * Sun direction L (unit vector pointing FROM the surface TO the sun), from
        incidence i (angle from zenith) and azimuth phi (degrees clockwise from north):
        L = (sin i sin phi,  sin i cos phi,  cos i)     (direction by two angles, course p.148, p.155)
"""
import numpy as np


def sun_vector(incidence_deg, azimuth_deg):
    """Unit vector towards the sun. incidence = 90 - sun elevation; azimuth clockwise from north."""
    i, a = np.radians(incidence_deg), np.radians(azimuth_deg)
    return np.array([np.sin(i) * np.sin(a), np.sin(i) * np.cos(a), np.cos(i)])


def gradients(Z, px=1.0):
    """Central-difference slopes p = dZ/dx (east), q = dZ/dy (north). One-sided at the borders."""
    dZ_drow, dZ_dcol = np.gradient(Z, px)
    return dZ_dcol, -dZ_drow


def normals(p, q):
    """Unit normals (H, W, 3) from slopes."""
    n = np.stack([-p, -q, np.ones_like(p)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def slopes_from_normals(n, eps=1e-6):
    """p, q from unit normals (inverse of `normals`). Normals with nz ~ 0 are clipped."""
    nz = np.maximum(n[..., 2], eps)
    return -n[..., 0] / nz, -n[..., 1] / nz
