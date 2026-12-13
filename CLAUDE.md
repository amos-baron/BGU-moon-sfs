# CLAUDE.md — context for Claude Code

## What this project is
A course project for **"Introduction to Computational and Biological Vision" (BGU)**.
It is an app (`scripts/app.py`, a local web page). Pick a sample installed in data/raw/; it reconstructs the
heights from **one top-down photo + the sun direction** (shape from shading; many-photo samples also by
photometric stereo), then shows the NASA DTM, our reconstruction and the difference in one 3D view turned
with sliders. The view is WebGL, drawn only on change (the user's laptop is weak: keep it light).
Reconstructions are computed once (loading screen) and saved in results/app/<id>/.
Plan and results: `docs/PLAN.md`. Read it before starting a task.

## Hard constraint: use course methods where possible
The grade depends on using methods taught in the course. Page references (`p.XX`) point to the
course summary ("מבוא לראייה חישובית וביולוגית", Ofir's summary). Mapping: `docs/COURSE_MAPPING.md`.
- When adding an algorithm, put its course page in the docstring, or say explicitly **NOT course material**.
- Prefer implementing course algorithms ourselves (numpy) over calling a library that hides them.
- Do not add non-course code unless the app needs it (the user asked for a lean, course-only codebase).
  Libraries are fine for I/O, plotting, FFT/DCT, and clearly non-course plumbing.

## Conventions (do not break)
- Arrays `[row, col]`, row 0 = **north** (map-projected, north-up). `x = east = +col`, `y = north = -row`, `z = up`.
- Heights and pixel size in **metres**. Slopes `p = dZ/dx`, `q = dZ/dy` (dimensionless).
- Normal `n = (-p, -q, 1)/|.|`. Sun vector from incidence `i` and azimuth `φ` (clockwise from north):
  `L = (sin i sin φ, sin i cos φ, cos i)` → `geometry.sun_vector`.
- All of this lives in `src/moonsfs/geometry.py`. `tests/test_core.py::test_north_up_convention` guards it.

## Layout
```
src/moonsfs/        geometry, reflectance (Lambert, R(p,q)), sfs (single image), integrate (Fourier),
                    pool (photo catalogue + sun angles), pipeline (compare + figures), viz, io, metrics,
                    photometric_stereo, craters, strips [TODO M4], synthetic (test terrain)
scripts/app.py      the app: local web server + browser page (--all builds everything headless)
scripts/web/        the page (index.html: plain HTML + WebGL, no libraries)
install.py          packages + chosen data (presets minimal / stereo / full / custom by terrain and examples)
tests/              pytest; test_strips.py = acceptance tests for M4 (skip until implemented)
docs/               PLAN, SOURCES, DATA_GUIDE, COURSE_MAPPING, HOW_IT_WORKS.pdf, HOW_IT_WORKS_HE.md (Hebrew), img/
data/raw/           fetched data windows, data/raw/<site>/r<row>_c<col>/  (git-ignored)
results/app/<id>/   saved reconstructions (recon.npz, photo<k>.npz), photo PNGs, report.json (git-ignored)
```

## Commands
```bash
python install.py [minimal|stereo|full|custom ...]  # packages + data windows from NASA (see README)
pytest -q                                   # must stay green
python scripts/app.py                       # the app
python scripts/app.py --all [--rebuild]     # build all pool photos, print score table
python scripts/app.py --only single|stereo  # only one kind of sample
```

## How to work here
- One milestone task at a time. Each change: code + a test (or extend one) + run `pytest -q`.
- Every experiment writes a figure and a `report.json` into `results/<name>/`. Keep the numbers;
  they go into the report. Log notable results in `docs/PLAN.md` under "Results log".
- **Never load a whole LROC raster** (they can be several GB). Always read a window (`io.read_raster(..., window=...)`).
- Never commit anything under `data/` or `results/`.
- Be honest in docs and the report: if something doesn't work, record it with the numbers.

## Current status (update this when it changes)
- App ✅: 8 pool photos from ARISTARCH12 (one NAC image, sun inc 54.4°, az 112°, verified).
- Rima Hyginus ✅ (NAC_DTM_HYGINUS, one photo M1114121068, inc 41.6°, az 263°, verified): 6 windows.
  Rille 0.97/0.76 and 0.96/0.84 (app/shape); caldera wall 0.88/0.04 (bright wall = albedo, not slope).
  Median over 74 windows: app score 0.91, shape-only 0.64. The user prefers the app score as the headline; show both.
- Library: photometric stereo ✅ (synthetic test), crater detection (works on synthetic, fails on real terrain),
  characteristic strips **TODO** (M4).
- Photometric stereo on real photos ✅: Olcott highlands (NAC_PHO_E186N1213), 2 windows. L/R halves merged;
  rule (fixed before window B): full coverage, incidence ≤ 55°. Window A: app 0.95 / shape 0.83 / RMSE 20 m
  (1 photo 0.90 / 0.64 / 28 m). Window B: 0.92 / 0.46 / 28 m (1 photo 0.92 / 0.13 / 28 m). Sensitive to the photo set.
- Apollo 17 photometric site (1 km window, same rule): PS app 1.00 / shape 0.96 / RMSE 5.7 m. Apollo 16: 0.99 / 0.98 / 6.4 m;
  Apollo 15 S-IVB: 0.86 / 0.79 / 16.3 m; Apollo 11 (flat, 8 m relief): 0.62 / 0.60 / 8.0 m (1 photo better: 0.76 / 0.74). Explanation: docs/HOW_IT_WORKS.pdf (English), docs/HOW_IT_WORKS_HE.md (Hebrew).
- Next: evaluate the other Apollo sites, more sites (A2), report (M6).

## Known findings so far (numbers in docs/PLAN.md)
- One image fixes only the slope ALONG the sun direction. Perfect along-sun slopes give shape corr ≈ 0.85 at best;
  most of the loss is brightness → slope (corr 0.82). Benchmark: 74 windows, numbers in PLAN.md.
- Albedo changes are read as slopes: a bright crater floor becomes a hill.
- Photometric stereo on real photos needs: the SAME photo set for every pixel (no partial-coverage photos),
  per-photo normalisation (lunar phase function), and sun from both morning and afternoon.
- Fill shadowed pixels before integrating (`integrate.fill_invalid`), or the whole surface is corrupted.
- A small constant slope bias integrates into a big tilt → compare after plane alignment, and report raw too.
- Hough on the **height map** works; on the shaded image it doesn't (gradients point to the sun).
