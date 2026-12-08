import numpy as np
import pytest
from moonsfs import geometry, synthetic, reflectance, photometric_stereo as ps, integrate, craters, metrics


@pytest.fixture(scope="module")
def terrain():
    return synthetic.crater_terrain(160, 2.0, seed=3)


def test_sun_vector_unit_and_direction():
    L = geometry.sun_vector(0, 123)
    assert np.allclose(L, [0, 0, 1])
    E = geometry.sun_vector(90, 90)          # sun on the horizon, due east
    assert np.allclose(E, [1, 0, 0], atol=1e-12)
    N = geometry.sun_vector(90, 0)           # due north
    assert np.allclose(N, [0, 1, 0], atol=1e-12)


def test_north_up_convention():
    # a surface rising towards the north (towards row 0) must have q > 0
    Z = np.repeat(np.arange(10)[::-1, None], 10, axis=1).astype(float)
    p, q = geometry.gradients(Z, 1.0)
    assert np.allclose(p, 0) and np.allclose(q, 1)


def test_normals_roundtrip(terrain):
    Z, _ = terrain
    p, q = geometry.gradients(Z, 2.0)
    p2, q2 = geometry.slopes_from_normals(geometry.normals(p, q))
    assert np.allclose(p, p2) and np.allclose(q, q2)


@pytest.mark.parametrize("method", [integrate.path_integration, integrate.poisson_dct])
def test_integration_exact_slopes(terrain, method):
    Z, _ = terrain
    p, q = geometry.gradients(Z, 2.0)
    assert metrics.height_errors(method(p, q, 2.0), Z)["corr"] > 0.999


def test_poisson_more_robust_to_noise(terrain):
    Z, _ = terrain
    p, q = geometry.gradients(Z, 2.0)
    rng = np.random.default_rng(0)
    pn, qn = p + 0.05 * rng.standard_normal(p.shape), q + 0.05 * rng.standard_normal(p.shape)
    e_path = metrics.height_errors(integrate.path_integration(pn, qn, 2.0), Z)["rmse_m"]
    e_pois = metrics.height_errors(integrate.poisson_dct(pn, qn, 2.0), Z)["rmse_m"]
    assert e_pois < e_path


def test_photometric_stereo_recovers_normals(terrain):
    Z, _ = terrain
    Ls = np.array([geometry.sun_vector(45, a) for a in (90, 210, 330)])
    imgs = np.array([reflectance.render(Z, 2.0, L) for L in Ls])
    n, alb, valid, _ = ps.solve(imgs, Ls)
    n_true = geometry.normals(*geometry.gradients(Z, 2.0))
    err = metrics.normal_angle_error(n, n_true, valid)
    assert valid.mean() > 0.85
    assert err["mean"] < 0.5
    assert np.allclose(alb[valid], 1, atol=0.02)


def test_coplanar_lights_are_ill_conditioned():
    # equatorial LRO-like geometry: sun only from east or west
    Ls = np.array([geometry.sun_vector(i, a) for i, a in [(40, 90), (60, 90), (30, 270)]])
    assert ps.lighting_conditioning(Ls) > 1e6
    Ls_good = np.array([geometry.sun_vector(45, a) for a in (90, 210, 330)])
    assert ps.lighting_conditioning(Ls_good) < 3


def test_crater_detection_on_true_heights(terrain):
    Z, truth = terrain
    found, _ = craters.detect(Z)
    s = metrics.crater_scores(found, truth)
    assert s["recall"] >= 0.7


def test_detrend_removes_tilt(terrain):
    Z, _ = terrain
    R, C = np.mgrid[0:Z.shape[0], 0:Z.shape[1]]
    tilted = Z + 0.3 * R - 0.2 * C
    assert metrics.height_errors(tilted, Z)["corr"] < 0.9
    assert metrics.height_errors(tilted, Z, detrend=True)["corr"] > 0.999
