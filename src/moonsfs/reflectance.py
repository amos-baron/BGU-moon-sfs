"""Image formation (course p.148-156).

  Lambertian (course p.150-153: BRDF = rho/pi, point source, R ~ rho (N.L)):
        I = rho * max(0, n . L)          (max(0, .) = attached shadow)
  Orthographic camera looking straight down (course p.15-16, p.154), so the brightness of a
  pixel depends only on its normal (p, q): the reflectance map R(p, q) (course p.156).
"""
import numpy as np
from .geometry import gradients, normals


def lambert(n, L, albedo=1.0):
    return albedo * np.clip(n @ L, 0, None)


def reflectance_map(p, q, L):
    """R(p, q) for a Lambertian surface and sun L (course p.156):
        R = (-p Lx - q Ly + Lz) / sqrt(1 + p^2 + q^2), clipped at 0."""
    return np.clip((-p * L[0] - q * L[1] + L[2]) / np.sqrt(1 + p ** 2 + q ** 2), 0, None)


def render(Z, px, L, albedo=1.0, noise_std=0.0, seed=0):
    """Map-projected (orthographic, nadir) Lambertian image of height map Z under sun L."""
    I = lambert(normals(*gradients(Z, px)), L, albedo)
    if noise_std > 0:
        I = I + np.random.default_rng(seed).normal(0, noise_std, I.shape)
    return I
