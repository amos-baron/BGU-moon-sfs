"""Photometric stereo (course p.157).

For every pixel and every image k (Lambertian):   I_k = L_k . g,   g = albedo * n
Stack K >= 3 images:  I = Lmat @ g   ->   g = least-squares solution
    albedo = |g|,  n = g / |g|

Pixels that are dark (shadowed) in some image k violate the model for that k
(max(0, .) clipping), so each pixel is solved only with the images where it is lit.
"""
import numpy as np


def solve(images, lights, shadow_thresh=0.02, min_lit=3, two_light=False):
    """images: (K, H, W) float, lights: (K, 3) unit vectors.
    Returns normals (H, W, 3), albedo (H, W), valid mask (H, W), condition-number map (H, W).

    two_light: pixels lit in exactly 2 images (shadowed in the others) are recovered too, using the
    albedo interpolated from neighbouring 3-light pixels as an extra constraint |g| = albedo
    (2 equations + known length -> 2 candidate normals; the one facing the camera is kept).
    NOT course material — an extension; switch off to get the textbook method."""
    I = np.asarray(images, float)
    Lm = np.asarray(lights, float)
    K, H, W = I.shape
    flat = I.reshape(K, -1)
    lit = flat > shadow_thresh                       # (K, N)
    # group pixels by which images light them -> one least-squares solve per pattern
    codes = (lit * (1 << np.arange(K))[:, None]).sum(0)
    g = np.full((3, H * W), np.nan)
    cond = np.full(H * W, np.inf)
    for code in np.unique(codes):
        use = np.array([(code >> k) & 1 for k in range(K)], bool)
        if use.sum() < min_lit:
            continue
        cols = codes == code
        A = Lm[use]                                   # (k', 3)
        sol, *_ = np.linalg.lstsq(A, flat[use][:, cols], rcond=None)
        g[:, cols] = sol
        cond[cols] = np.linalg.cond(A)
    g = g.T.reshape(H, W, 3)
    if two_light:
        g = _two_light_fill(g, flat, lit, codes, Lm, H, W)
    albedo = np.linalg.norm(g, axis=-1)
    valid = np.isfinite(albedo) & (albedo > 1e-9)
    n = np.zeros_like(g)
    n[valid] = g[valid] / albedo[valid, None]
    n[~valid] = (0, 0, 1)
    albedo[~valid] = 0
    flip = n[..., 2] < 0                              # normals must face the camera
    n[flip] *= -1
    return n, albedo, valid, cond.reshape(H, W)


def lighting_conditioning(lights):
    """Condition number of the light matrix. Large (> ~10) means the sun directions are nearly
    coplanar and some slope direction is poorly constrained (typical for equatorial LRO sites,
    where the sun is always roughly east or west)."""
    return float(np.linalg.cond(np.asarray(lights, float)))


def _two_light_fill(g, flat, lit, codes, Lm, H, W):
    from .integrate import fill_invalid
    alb3 = np.linalg.norm(g, axis=-1)
    ok3 = np.isfinite(alb3)
    if not ok3.any():
        return g
    rho = fill_invalid(np.where(ok3, alb3, 0), ok3, iters=200).ravel()
    gf = g.reshape(-1, 3)
    K = Lm.shape[0]
    for code in np.unique(codes):
        use = np.array([(code >> k) & 1 for k in range(K)], bool)
        if use.sum() != 2:
            continue
        cols = np.flatnonzero(codes == code)
        A = Lm[use]
        g0 = np.linalg.pinv(A) @ flat[use][:, cols]            # (3, m) minimum-norm solutions
        v = np.cross(A[0], A[1]); v /= np.linalg.norm(v)        # null direction of A
        t = np.sqrt(np.clip(rho[cols] ** 2 - (g0 ** 2).sum(0), 0, None))
        cand1, cand2 = g0 + t * v[:, None], g0 - t * v[:, None]
        pick = np.where(cand1[2] >= cand2[2], 0, 1)
        gf[cols] = np.where(pick[None, :] == 0, cand1, cand2).T
    return gf.reshape(H, W, 3)
