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
    # every single-photo source: LROC's incidence at the image centre, sun from the right side
    for pid, lat, lon, inc_lroc, west in [("M1243998049", 26.71, 311.54, 54.42, False),
                                          ("M1114121068", 7.88, 6.16, 41.62, True)]:
        s = pool.SOURCES[pid]
        inc, az = pool.sun_from_subsolar(lat, lon, s["sub_solar_lat"], s["sub_solar_lon"])
        assert abs(inc - inc_lroc) < 0.1 and (180 < az < 360) == west


def test_pipeline_caches_surfaces(terrain, tmp_path):
    Z, _ = terrain
    Z = Z[:64, :64]
    L = geometry.sun_vector(55, 112)
    data = dict(image=reflectance.render(Z, 2.0, L), Z=Z, px=2.0, L=L, incidence=55.0, azimuth=112.0,
                lat=0.0, lon=0.0, site="synthetic")
    rep = pipeline.run_sample(dict(id="t", title="t", window=(0, 0, 64, 64)), data, str(tmp_path))
    with np.load(tmp_path / "recon.npz") as f:
        assert set(f.files) == {"real", "ours", "diff"} and f["ours"].shape == (64, 64)
        assert np.allclose(f["ours"] - f["real"], f["diff"], atol=1e-3)
    assert (tmp_path / "photo_0.png").exists() and rep["corr_aligned"] > 0.7
    assert len(rep["photos"]) == 1 and rep["scale"]["zlim"][0] < rep["scale"]["zlim"][1]


def test_multi_image_photometric_stereo_handles_albedo_and_gaps(terrain):
    Z, _ = terrain
    Ls = np.array([geometry.sun_vector(i, a) for i, a in [(55, 100), (60, 255), (30, 130), (32, 240), (45, 180)]])
    rng = np.random.default_rng(1)
    albedo = 1 + 0.4 * (rng.random(Z.shape) > 0.7)                  # patchy bright material
    imgs = np.array([albedo * reflectance.render(Z, 2.0, L) * s for L, s in zip(Ls, (1.0, 0.7, 1.2, 0.9, 1.1))])
    imgs[0, :20, :20] = np.nan                                       # no data in one photo
    Zr, valid, _ = sfs.multi_image(imgs, Ls, 2.0)
    assert metrics.height_errors(Zr, Z, detrend=True)["corr"] > 0.99
    # the single-image method on the same albedo is much worse: albedo reads as slope
    Zs, _, _ = sfs.single_image(imgs[1], Ls[1], 2.0)
    assert metrics.height_errors(Zs, Z, detrend=True)["corr"] < 0.9


def test_read_onto_grid_averages_fine_pixels(tmp_path):
    import rasterio
    from rasterio.transform import from_origin
    from moonsfs import io
    fine = np.arange(64, dtype="float32").reshape(8, 8)
    path = str(tmp_path / "fine.tif")
    with rasterio.open(path, "w", driver="GTiff", width=8, height=8, count=1, dtype="float32",
                       crs="EPSG:3857", transform=from_origin(0, 8, 1, 1)) as dst:
        dst.write(fine, 1)
    grid = dict(transform=from_origin(0, 8, 2, 2), crs=rasterio.crs.CRS.from_epsg(3857), shape=(4, 4), px=2.0)
    out = io.read_onto_grid(path, grid)
    expect = fine.reshape(4, 2, 4, 2).mean(axis=(1, 3))
    assert np.allclose(out, expect)


def test_pipeline_multi_caches_ps_and_photo_reconstructions(terrain, tmp_path):
    Z, _ = terrain
    Z = Z[:64, :64]
    Ls = np.array([geometry.sun_vector(i, a) for i, a in [(55, 100), (60, 255), (30, 130), (32, 240)]])
    imgs = np.array([reflectance.render(Z, 2.0, L) for L in Ls])
    data = dict(image=imgs[0], Z=Z, px=2.0, L=Ls[0], incidence=55.0, azimuth=100.0, lat=None, lon=None,
                site="synthetic", images=imgs, lights=Ls, photo_ids=list("abcd"),
                photo_angles=[(55, 100), (60, 255), (30, 130), (32, 240)], single_id="a",
                all_images=list(imgs) + [imgs[1]], all_ids=list("abcde"),
                all_angles=[(55, 100), (60, 255), (30, 130), (32, 240), (60, 300)])
    rep = pipeline.run_sample(dict(id="m", title="m", window=(0, 0, 64, 64)), data, str(tmp_path))
    with np.load(tmp_path / "recon.npz") as f:
        assert {"ps", "psdiff"} <= set(f.files)
    assert rep["ps"]["n_photos"] == 4 and rep["ps"]["corr_shape"] > 0.99
    # photos: every full-coverage photo, ordered by sun azimuth; "e" is not used by PS
    ph = rep["photos"]
    assert [p["id"] for p in ph] == ["a", "c", "d", "b", "e"]
    assert [p["used"] for p in ph] == [True] * 4 + [False] and ph[0]["default"]
    assert all((tmp_path / f"photo_{k}.png").exists() for k in range(5))
    # 1-photo reconstruction from photo 2 (= "d")
    r2 = pipeline.photo_reconstruction(data, rep, 2, str(tmp_path))
    with np.load(tmp_path / "photo2.npz") as f:
        assert set(f.files) == {"ours", "diff"}
    assert r2["corr_aligned"] > 0.5


def test_select_samples_presets():
    by = pool.samples_by_terrain()
    assert [s["id"] for s in pool.select_samples("minimal")] == [by["aristarchus"][0]["id"]]
    assert len(pool.select_samples("full")) == len(pool.POOL)
    st = pool.select_samples("stereo")
    assert len(st) == 1 and pool.is_multi(st[0])
    sel = pool.select_samples("custom", ["aristarchus", "olcott"], {"aristarchus": 3, "olcott": 1})
    assert [pool.terrain(s) for s in sel] == ["aristarchus"] * 3 + ["olcott"]
    with pytest.raises(ValueError):
        pool.select_samples("custom", ["olcott"], {"olcott": 99})


def test_fetch_resume_reuses_cached_dtm_grid(tmp_path):
    from rasterio.crs import CRS
    from affine import Affine
    Z = np.arange(12, dtype=np.float32).reshape(3, 4)
    grid = {"crs": CRS.from_epsg(4326), "transform": Affine(5, 0, 100, 0, -5, 200), "px": 5.0, "shape": Z.shape}
    pool._save_dtm(str(tmp_path), Z, grid)
    Z2, g2 = pool._cached_grid(str(tmp_path / "dtm.npz"))
    assert np.array_equal(Z, Z2) and g2["transform"] == grid["transform"]
    assert g2["crs"] == grid["crs"] and g2["shape"] == (3, 4) and g2["px"] == 5.0


def test_retry_on_rate_limit(monkeypatch):
    monkeypatch.setattr(pool.time, "sleep", lambda s: None)
    calls = []
    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise OSError("HTTP response code: 429")
        return "ok"
    assert pool._retry(flaky) == "ok" and len(calls) == 3
    with pytest.raises(OSError):
        pool._retry(lambda: (_ for _ in ()).throw(OSError("HTTP response code: 404")))


def test_install_argument_parsing():
    import importlib.util, os
    spec = importlib.util.spec_from_file_location("install", os.path.join(os.path.dirname(__file__), "..", "install.py"))
    inst = importlib.util.module_from_spec(spec); spec.loader.exec_module(inst)
    ts = list(pool.samples_by_terrain())
    assert inst.parse_terrains(None, ts) == ts and inst.parse_terrains(["1"], ts) == ts[:1]
    assert inst.parse_examples(["2"], ["a", "b"]) == {"a": 2, "b": 2}
    assert inst.parse_examples(["a=3"], ["a", "b"]) == {"a": 3, "b": 0}


def test_multi_sample_merges_camera_halves_and_applies_rule(tmp_path, monkeypatch, terrain):
    Z, _ = terrain
    Z = Z[:40, :40]
    photos = [("P1L", 30, 100, 1, 1), ("P1R", 30, 100, 1, 1),          # two halves of one shot
              ("P2L", 35, 250, 1, 1), ("P3L", 40, 160, 1, 1), ("P4L", 70, 260, 1, 1)]   # P4: sun too low
    src = dict(kind="multi", terrain="olcott", site="t", cache="c", photos=photos)
    monkeypatch.setitem(pool.SOURCES, "T", src)
    sample = dict(id="t", title="t", source="T", window=(0, 0, 40, 40), single="P2L")
    d = tmp_path / "c" / "r0_c0"; d.mkdir(parents=True)
    np.savez(d / "dtm.npz", Z=Z, px=2.0)
    for pid, inc, az, _, _ in photos:
        a = reflectance.render(Z, 2.0, geometry.sun_vector(inc, az))
        if pid == "P1L": a[:, 20:] = np.nan
        if pid == "P1R": a[:, :20] = np.nan
        np.save(d / f"{pid}.npy", a)
    data = pool.load(sample, str(tmp_path))
    assert data["photo_ids"] == ["P1L+R", "P2L", "P3L"]                  # merged, P4 excluded (incidence > 55)
    assert not np.isnan(data["images"]).any() and data["incidence"] == 35


def _load_app():
    import importlib.util, os
    spec = importlib.util.spec_from_file_location("app", os.path.join(os.path.dirname(__file__), "..", "scripts", "app.py"))
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def test_app_mesh_is_small_and_exact():
    import base64
    app = _load_app()
    Z = np.random.default_rng(0).random((450, 400)).astype(np.float32)
    m = app.mesh(Z, 5.0)
    assert m["rows"] <= app.MAX_MESH and m["cols"] <= app.MAX_MESH and m["px"] == 15.0
    z = np.frombuffer(base64.b64decode(m["data"]), dtype="<f4").reshape(m["rows"], m["cols"])
    assert np.array_equal(z, Z[::3, ::3])


def test_app_server_serves_page_and_list():
    import json, threading, urllib.request
    from http.server import ThreadingHTTPServer
    app = _load_app()
    server = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(app.App()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        assert b"WebGL" in urllib.request.urlopen(url + "/").read()
        d = json.loads(urllib.request.urlopen(url + "/api/samples").read())
        assert {"samples", "not_installed"} <= set(d)
        assert all(s["kind"] in ("single", "stereo") for s in d["samples"])
    finally:
        server.shutdown()
