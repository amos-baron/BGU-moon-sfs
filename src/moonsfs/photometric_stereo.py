"""Photometric stereo (course p.157-158; Lambertian image formation p.150-153, R(p,q) p.156).

The course presents it geometrically: each image gives a contour I_k = R_k(p, q) in gradient
space, and the (p, q) of a pixel is where the contours of >= 3 images intersect. For a
Lambertian surface those contours come from linear equations, so the intersection can be found
in closed form, which is what we do:

For every pixel and every image k (Lambertian):   I_k = L_k . g,   g = albedo * n
Stack K >= 3 images:  I = Lmat @ g   ->   g = least-squares solution
    albedo = |g|,  n = g / |g|

Pixels that are dark (shadowed) in some image k violate the model for that k
(max(0, .) clipping), so each pixel is solved only with the images where it is lit.
"""
import numpy as np


def solve(images, lights, shadow_thresh=0.02, min_lit=3):
    """images: (K, H, W) float, lights: (K, 3) unit vectors.
    Returns normals (H, W, 3), albedo (H, W), valid mask (H, W)."""
    I = np.asarray(images, float)
    Lm = np.asarray(lights, float)
    K, H, W = I.shape
    flat = I.reshape(K, -1)
    lit = flat > shadow_thresh                       # (K, N)
    # group pixels by which images light them -> one least-squares solve per pattern
    codes = (lit * (1 << np.arange(K))[:, None]).sum(0)
    g = np.full((3, H * W), np.nan)
    for code in np.unique(codes):
        use = np.array([(code >> k) & 1 for k in range(K)], bool)
        if use.sum() < min_lit:
            continue
        cols = codes == code
        sol, *_ = np.linalg.lstsq(Lm[use], flat[use][:, cols], rcond=None)
        g[:, cols] = sol
    g = g.T.reshape(H, W, 3)
    albedo = np.linalg.norm(g, axis=-1)
    valid = np.isfinite(albedo) & (albedo > 1e-9)
    n = np.zeros_like(g)
    n[valid] = g[valid] / albedo[valid, None]
    n[~valid] = (0, 0, 1)
    albedo[~valid] = 0
    flip = n[..., 2] < 0                              # normals must face the camera
    n[flip] *= -1
    return n, albedo, valid
