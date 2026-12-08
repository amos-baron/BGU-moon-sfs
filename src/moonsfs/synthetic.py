"""Synthetic crater terrain with known ground truth (heights + crater list).

Used for development and unit tests before touching real lunar data.
"""
import numpy as np


def crater_profile(t, depth, rim_height_frac=0.32, rim_width=0.22):
    """Radial profile of a simple bowl crater, t = r / R.
    Parabolic bowl inside (depth at the centre) + Gaussian raised rim at t = 1."""
    bowl = np.where(t < 1, -depth * (1 - t ** 2), 0.0)
    rim = rim_height_frac * depth * np.exp(-((t - 1) / rim_width) ** 2)
    return bowl + rim


def crater_terrain(size=256, px=2.0, n_craters=(6, 10), radius_px=(6, 32), depth_ratio=0.2,
                   hills_amp_m=4.0, seed=0):
    """Return (Z [m], craters) where craters = list of dicts {row, col, r_px, depth_m}.

    depth_ratio: depth / diameter (fresh simple lunar craters are ~0.2 deep/diameter;
    here depth = depth_ratio * 2R).
    """
    rng = np.random.default_rng(seed)
    rows, cols = np.mgrid[0:size, 0:size].astype(float)
    Z = np.zeros((size, size))
    # gentle background topography (low-frequency sinusoids)
    for _ in range(4):
        fx, fy = rng.uniform(0.5, 2.5, 2)
        ph = rng.uniform(0, 2 * np.pi)
        Z += hills_amp_m * rng.uniform(0.3, 1.0) * np.sin(2 * np.pi * (fx * cols + fy * rows) / size + ph)
    craters = []
    for _ in range(rng.integers(*n_craters)):
        R = rng.uniform(*radius_px)
        r0, c0 = rng.uniform(R, size - R, 2)
        depth = depth_ratio * 2 * R * px
        t = np.hypot(rows - r0, cols - c0) / R
        Z += crater_profile(t, depth)
        craters.append(dict(row=r0, col=c0, r_px=R, depth_m=depth))
    return Z, craters


def albedo_map(shape, amount=0.0, n_blobs=8, seed=0):
    """Spatially varying albedo: 1 +- `amount` in smooth Gaussian blobs (amount=0 -> uniform)."""
    if amount == 0:
        return np.ones(shape)
    rng = np.random.default_rng(seed + 1000)
    rows, cols = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
    A = np.ones(shape)
    for _ in range(n_blobs):
        r0, c0 = rng.uniform(0, shape[0]), rng.uniform(0, shape[1])
        s = rng.uniform(0.05, 0.2) * shape[0]
        A += rng.uniform(-amount, amount) * np.exp(-((rows - r0) ** 2 + (cols - c0) ** 2) / (2 * s * s))
    return np.clip(A, 0.2, None)
