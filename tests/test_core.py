import numpy as np
import pytest
from moonsfs import geometry, synthetic, reflectance, photometric_stereo as ps, integrate, craters, metrics, sfs, pool, pipeline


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


def test_integration_exact_slopes(terrain):
    Z, _ = terrain
    p, q = geometry.gradients(Z, 2.0)
    assert metrics.height_errors(integrate.fourier_integration(p, q, 2.0), Z)["corr"] > 0.999


def test_fourier_integration_handles_tilt_without_wraparound():
    # a non-periodic surface (plane + wave): mirroring must stop FFT edge artefacts
    R, C = np.mgrid[0:100, 0:120]
    Z = 0.3 * C - 0.2 * R + 5 * np.sin(R / 9.0)
    p, q = geometry.gradients(Z, 1.0)
    e = metrics.height_errors(integrate.fourier_integration(p, q, 1.0), Z)
    assert e["corr"] > 0.9999 and e["rmse_m"] < 0.05


def test_weighted_integration(terrain):
    Z, _ = terrain
    p, q = geometry.gradients(Z, 2.0)
    u = np.array([np.sin(np.radians(112)), np.cos(np.radians(112))])
    plain = integrate.fourier_integration(p, q, 2.0)
    # weight 1 = plain Frankot-Chellappa, whatever the direction
    assert np.allclose(integrate.fourier_integration(p, q, 2.0, along=u, cross_weight=1.0), plain)
    # consistent slopes are recovered with any weight
    w = integrate.fourier_integration(p, q, 2.0, along=u, cross_weight=0.3)
    assert metrics.height_errors(w, Z)["corr"] > 0.999


def test_fill_invalid_fills_holes_smoothly():
    a = np.tile(np.arange(20.0), (20, 1))
    valid = np.ones_like(a, bool); valid[8:12, 8:12] = False
    out = integrate.fill_invalid(a, valid)
    assert np.allclose(out[valid], a[valid]) and np.abs(out - a).max() < 0.5


def test_photometric_stereo_recovers_normals(terrain):
    Z, _ = terrain
    Ls = np.array([geometry.sun_vector(45, a) for a in (90, 210, 330)])
    imgs = np.array([reflectance.render(Z, 2.0, L) for L in Ls])
    n, alb, valid = ps.solve(imgs, Ls)
    n_true = geometry.normals(*geometry.gradients(Z, 2.0))
    err = metrics.normal_angle_error(n, n_true, valid)
    assert valid.mean() > 0.85
    assert err["mean"] < 0.5
    assert np.allclose(alb[valid], 1, atol=0.02)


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


def test_reflectance_map_matches_renderer():
    L = geometry.sun_vector(40, 120)
    p, q = np.array([0.1, -0.3, 0.0]), np.array([0.2, 0.05, 0.0])
    assert np.allclose(reflectance.reflectance_map(p, q, L), geometry.normals(p, q) @ L)


def test_single_image_sfs_on_synthetic_terrain(terrain):
    Z, _ = terrain
    L = geometry.sun_vector(60, 112)
    I = reflectance.render(Z, 2.0, L, albedo=0.3)      # unknown albedo must not matter
    Zr, valid, rho = sfs.single_image(I, L, 2.0)
    assert metrics.height_errors(Zr, Z, detrend=True)["corr"] > 0.8
    assert abs(rho - 0.3) < 0.05


def test_single_image_sfs_rejects_overhead_sun(terrain):
    with pytest.raises(ValueError):
        sfs.single_image(terrain[0], geometry.sun_vector(0, 0), 2.0)


def test_sun_from_subsolar():
    # sub-solar point -> sun at zenith; 90 deg east on the equator -> horizon, azimuth east
    assert pool.sun_from_subsolar(10, 20, 10, 20)[0] < 1e-6
    inc, az = pool.sun_from_subsolar(0, 0, 0, 90)
    assert np.isclose(inc, 90) and np.isclose(az, 90)
    # LROC lists incidence 54.42 deg for M1243998049 (centre 26.71N 311.54E)
    assert abs(pool.sun_from_subsolar(26.71, 311.54, -0.57, 0.51)[0] - 54.42) < 0.05


def test_pipeline_writes_all_views(terrain, tmp_path):
    Z, _ = terrain
    Z = Z[:64, :64]
    L = geometry.sun_vector(55, 112)
    data = dict(image=reflectance.render(Z, 2.0, L), Z=Z, px=2.0, L=L, incidence=55.0, azimuth=112.0,
                lat=0.0, lon=0.0, site="synthetic")
    rep = pipeline.run_sample(dict(id="t", title="t", window=(0, 0, 64, 64)), data, str(tmp_path))
    for m in ("real", "ours", "diff"):
        assert all((tmp_path / f"{m}_{k}.png").exists() for k in range(6))
    assert (tmp_path / "photo.png").exists() and rep["corr_aligned"] > 0.7
