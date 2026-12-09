# Course mapping

Page numbers refer to the course summary "מבוא לראייה חישובית וביולוגית" (Ofir).
Everything that was not course material and not needed by the app has been removed (Lommel-Seeliger
reflectance, cast-shadow ray marching, the two-light extension, path and DCT integration, the
lighting condition number, the multi-image real-data scripts, the old matplotlib 3D viewer).
A Hebrew overview with the same references: `docs/HOW_IT_WORKS_HE.md`.

## The app: photo → heights → comparison

| Step | Code | What it does | Course pages |
|---|---|---|---|
| Camera model | `reflectance.render`, `sfs` | orthographic camera looking straight down | p.15–16, p.154 |
| Image formation | `reflectance.lambert` | Lambertian, I = ρ max(0, n·L) | p.150–153 |
| Surface geometry | `geometry.gradients`, `normals` | gradient space (p, q), n = (−p, −q, 1)/√(1+p²+q²) | p.154, p.139–140 |
| Light direction | `geometry.sun_vector` | direction from two angles (incidence, azimuth) | p.148, p.155 |
| Reflectance map | `reflectance.reflectance_map` | R(p, q) for a general source | p.156 |
| Single-image SFS | `sfs.single_image` | per pixel I = R(p, q). With side lighting, this fixes the slope along the sun direction (the direction characteristic strips run) | p.156, p.159–160 |
| Smoothing | `ndimage.gaussian_filter` | Gaussian before using brightness | p.63–64 |
| Needle map → depth | (concept) | Marr's 2.5D sketch: normals first, depth after | p.138–139 |
| Integration | `integrate.fourier_integration` | Frankot-Chellappa: FFT, derivative ↔ iω·F, least squares (optionally weighted towards the along-sun slopes), inverse FFT | Fourier p.34–50 (transform p.42, derivative property p.44, 2D p.48–49) |
| Remove slow slope bias | `sfs.single_image(highpass=200)` | high-pass = signal − Gaussian blur | p.63–64, filtering in frequency p.51 |
| Hole filling | `integrate.fill_invalid` | repeated 4-neighbour averaging inside shadowed pixels | averaging p.60–61 |
| Photometric stereo (multi-photo samples) | `sfs.multi_image` → `photometric_stereo.solve` | K ≥ 3 photos: I_k = ρ (n·L_k), least squares per pixel → normal + albedo; shadows/no-data skipped per image | p.157–158 (Lambert p.150–153) |

## Background ideas used in the write-up

| Idea | Where it shows up | Course pages |
|---|---|---|
| Shading as a depth cue | the whole project | p.141 |
| Light-from-above prior, convex/concave ambiguity | a crater lit from the wrong side looks like a hill; why the sun direction must be known | p.147 |
| Linear systems, convolution | Gaussian smoothing, high-pass | p.29–33 |
| Fourier transform, convolution theorem | Fourier integration, filtering | p.42, p.50 |

## Also in the library (course material, not used by the app)

| Code | What | Course pages |
|---|---|---|
| `strips.*` | full characteristic strips from singular points (TODO, M4) | p.159–161 |
| `craters.rim_map` | −LoG, threshold, non-maximum suppression | p.65–68, p.124–126 |
| `craters.hough_circles` | circle Hough transform | p.103–107, circles p.106 |
| `metrics.crater_scores` | precision / recall | p.70 |

## NOT course material (needed by the app)

| Code | Why |
|---|---|
| Cross-sun slope = 0 (in `sfs.single_image`) | one image gives one equation for two unknowns; this is the simplest closure (the course uses strips or more images instead) |
| Albedo from "the window is flat on average" | ρ is unknown in a single image |
| `pool.sun_from_subsolar` | sun angles from the photo's metadata (spherical trigonometry) |
| Per-photo brightness normalisation (in `sfs.multi_image`) | the same ground looks brighter or darker at different phase angles (lunar phase function); scaling each photo to mean cos(i) uses the "flat on average" assumption again |
| `io.read_onto_grid`, `pool.fetch` | reading only a window of NASA's multi-GB photos over HTTP and resampling it onto the DTM grid |
| `metrics.height_errors`, `remove_plane`, `normal_angle_error` | evaluation statistics; plane alignment because one image cannot fix the absolute tilt |
| `io`, `viz`, `pipeline`, `pool`, `scripts/app.py`, `scripts/web/index.html`, `install.py` | reading PDS files, photo images, the app (local server + WebGL page), installer |
