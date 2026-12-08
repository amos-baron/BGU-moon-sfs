"""Image formation: reflectance models and rendering (course p.149-157).

  Lambertian (course p.151):     I = rho * max(0, n . L)
  Lommel-Seeliger (NOT course):  I = rho * mu0 / (mu0 + mu),  mu0 = n.L, mu = n.V
      — a better first-order model of the lunar regolith. Used to test how much the
        Lambertian assumption hurts.
  Cast shadows (NOT course): optional ray-marching towards the sun.
"""
import numpy as np
from .geometry import gradients, normals


def lambert(n, L, albedo=1.0):
    return albedo * np.clip(n @ L, 0, None)


def lommel_seeliger(n, L, albedo=1.0, V=(0.0, 0.0, 1.0)):
    mu0 = np.clip(n @ L, 0, None)
    mu = np.clip(n @ np.asarray(V, float), 1e-6, None)
    # scaled so that a flat surface lit from the zenith gives ~ the same value as Lambert
    return albedo * 2 * mu0 / (mu0 + mu)


def cast_shadow_mask(Z, px, L, max_dist_px=None, step_px=0.5):
    """True where the pixel is in a cast shadow (terrain blocks the sun).
    March from every pixel towards the sun and check whether terrain rises above the ray."""
    H, W = Z.shape
    horiz = np.hypot(L[0], L[1])
    if horiz < 1e-9:
        return np.zeros_like(Z, bool)
    dcol, drow = L[0] / horiz, -L[1] / horiz          # unit step in pixel space towards the sun
    rise_per_px = L[2] / horiz * px                    # ray height gain per pixel travelled
    max_dist_px = max_dist_px or int(1.5 * max(H, W))
    rows, cols = np.mgrid[0:H, 0:W].astype(float)
    shadow = np.zeros((H, W), bool)
    active = np.ones((H, W), bool)
    d = step_px
    while d < max_dist_px and active.any():
        r = rows + drow * d
        c = cols + dcol * d
        inside = (r >= 0) & (r <= H - 1) & (c >= 0) & (c <= W - 1)
        active &= inside
        if not active.any():
            break
        ri, ci = np.round(r[active]).astype(int), np.round(c[active]).astype(int)
        blocked = Z[ri, ci] > Z[active] + rise_per_px * d
        idx = np.flatnonzero(active)
        shadow.flat[idx[blocked]] = True
        active.flat[idx[blocked]] = False
        d += step_px
    return shadow


def render(Z, px, L, model="lambert", albedo=1.0, noise_std=0.0, shadows=False, seed=0):
    """Render a map-projected (orthographic, nadir view) image of height map Z under sun L."""
    p, q = gradients(Z, px)
    n = normals(p, q)
    if model == "lambert":
        I = lambert(n, L, albedo)
    elif model == "lommel-seeliger":
        I = lommel_seeliger(n, L, albedo)
    else:
        raise ValueError(model)
    if shadows:
        I = np.where(cast_shadow_mask(Z, px, L), 0.0, I)
    if noise_std > 0:
        I = I + np.random.default_rng(seed).normal(0, noise_std, I.shape)
    return I
