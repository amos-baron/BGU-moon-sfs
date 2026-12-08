"""Acceptance tests for milestone M4 (characteristic strips). They SKIP until strips.py is implemented."""
import numpy as np
import pytest
from moonsfs import geometry, synthetic, reflectance, strips, metrics


def _skip_if_todo(fn, *a, **k):
    try:
        return fn(*a, **k)
    except NotImplementedError:
        pytest.skip("M4 not implemented yet")


def test_reflectance_map_matches_renderer():
    L = geometry.sun_vector(40, 120)
    p, q = np.array([0.1, -0.3, 0.0]), np.array([0.2, 0.05, 0.0])
    R, Rp, Rq = _skip_if_todo(strips.reflectance_map, p, q, L)
    n = geometry.normals(p, q)
    assert np.allclose(R, n @ L, atol=1e-9)
    h = 1e-6                                     # derivatives by finite differences
    Rph = strips.reflectance_map(p + h, q, L)[0]
    assert np.allclose(Rp, (Rph - R) / h, atol=1e-4)


def test_strips_single_crater():
    size, px = 128, 1.0
    rows, cols = np.mgrid[0:size, 0:size]
    t = np.hypot(rows - 64, cols - 64) / 30
    Z = synthetic.crater_profile(t, depth=8.0)
    L = geometry.sun_vector(30, 45)
    I = reflectance.render(Z, px, L)
    Zs, mask = _skip_if_todo(strips.characteristic_strips, I, L, px)
    assert mask.mean() > 0.3
    assert metrics.height_errors(Zs, Z, mask)["corr"] > 0.8
