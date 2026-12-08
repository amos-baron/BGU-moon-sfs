# CLAUDE.md — context for Claude Code

## What this project is
A course project for **"Introduction to Computational and Biological Vision" (BGU)**.
Goal: recover lunar crater topography (a height map) from images by **shape from shading**,
mainly **photometric stereo** (≥3 images, different sun directions), plus **characteristic strips**
(single image), then detect craters with **LoG + Hough circles**, and score everything against
real LROC NAC elevation models (DTMs).

The full plan with milestones is in `docs/PLAN.md`. Read it before starting a task.

## Hard constraint: use course methods where possible
The grade depends on using methods taught in the course. Page references (`p.XX`) point to the
course summary ("מבוא לראייה חישובית וביולוגית", Ofir's summary). Mapping: `docs/COURSE_MAPPING.md`.
- When adding an algorithm, put its course page in the docstring, or say explicitly **NOT course material**.
- Prefer implementing course algorithms ourselves (numpy) over calling a library that hides them.
  Libraries are fine for I/O, plotting, FFT/DCT, and clearly non-course plumbing.

## Conventions (do not break)
- Arrays `[row, col]`, row 0 = **north** (map-projected, north-up). `x = east = +col`, `y = north = -row`, `z = up`.
- Heights and pixel size in **metres**. Slopes `p = dZ/dx`, `q = dZ/dy` (dimensionless).
- Normal `n = (-p, -q, 1)/|.|`. Sun vector from incidence `i` and azimuth `φ` (clockwise from north):
  `L = (sin i sin φ, sin i cos φ, cos i)` → `geometry.sun_vector`.
- All of this lives in `src/moonsfs/geometry.py`. `tests/test_core.py::test_north_up_convention` guards it.

## Layout
```
src/moonsfs/        library (geometry, synthetic, reflectance, photometric_stereo, integrate,
                    strips [TODO M4], craters, metrics, io, viz)
scripts/            run_synthetic.py (M1), render_from_dtm.py (M2), prepare_site.py + run_real.py (M3)
tests/              pytest; test_strips.py = acceptance tests for M4 (skip until implemented)
docs/               PLAN, SOURCES, DATA_GUIDE, COURSE_MAPPING, img/
data/raw/           downloaded PDS/GeoTIFF files  (git-ignored, can be GBs)
data/processed/     .npz stacks from prepare_site.py (git-ignored)
results/            figures + report.json per run (git-ignored)
```

## Commands
```bash
pip install -r requirements.txt && pip install -e .
pytest -q                                   # must stay green
python scripts/run_synthetic.py             # sanity check, ~3 s, writes results/synthetic/
python scripts/render_from_dtm.py data/raw/<DTM>.TIF --window ROW COL 512 512
python scripts/prepare_site.py --preview data/raw/<file>.TIF
```

## How to work here
- One milestone task at a time. Each change: code + a test (or extend one) + run `pytest -q`.
- Every experiment writes a figure and a `report.json` into `results/<name>/`. Keep the numbers;
  they go into the report. Log notable results in `docs/PLAN.md` under "Results log".
- **Never load a whole LROC raster** (they can be several GB). Always read a window (`io.read_raster(..., window=...)`).
- Never commit anything under `data/` or `results/`.
- Be honest in docs and the report: if something doesn't work, record it with the numbers.

## Current status (update this when it changes)
- M0 setup ✅ · M1 synthetic photometric stereo ✅ · M2 real DTM + rendered light: code ✅, first real run ✅ (ARISTARCH12, see PLAN results log); crater detection fails on real terrain
- M3 real NAC_PHO images: plumbing ✅ (tested on fake GeoTIFFs), needs a real site
- M4 characteristic strips: **TODO** (`src/moonsfs/strips.py` has the algorithm and steps)
- M5 experiments, M6 report: TODO

## Known findings so far (synthetic, see docs/PLAN.md for numbers)
- Integration is the weak link: pixels shadowed in some image have no solution; filling them
  (`integrate.fill_invalid`) matters a lot. Poisson (DCT) beats path integration under noise.
- Coplanar sun directions (sun only E/W, typical near the lunar equator) make photometric stereo
  ill-posed: `photometric_stereo.lighting_conditioning` → huge. Check this BEFORE downloading a site.
- Hough on the **height map** works; on the shaded image it doesn't (gradients point to the sun).
- A small constant normal bias integrates into a big tilt → report heights also with `detrend=True`.
