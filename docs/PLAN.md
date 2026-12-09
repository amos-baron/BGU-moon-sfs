# Project plan — Lunar crater topography from shading

## Problem
From images of the lunar surface (brightness only), recover the height of every point, then find
the craters. Compare to real elevation models measured by stereo photogrammetry (LROC NAC DTMs).

## Approach (course pages in brackets)
The deliverable is an app (`scripts/app.py`). Pick a pool photo; it reconstructs the heights from that
**one photo + the sun direction** and shows NASA's DTM, ours, and the difference in 6 fixed 3D views.
1. Image formation: Lambertian reflectance, reflectance map R(p,q) [p.150–156]
2. Single image: I = R(p,q) fixes the slope along the sun direction (characteristic direction) [p.156, p.158–160];
   cross-sun slope set to 0 [not course]
3. Slopes → heights: Fourier (Frankot-Chellappa) integration [Fourier p.37–50]
4. Evaluation against the NASA DTM on the same grid (plane-aligned and raw)

Also in the library, course material, not in the app: photometric stereo [p.157], crater detection
(LoG + Hough) [p.65–68, p.106–107], full characteristic strips (TODO) [p.158–161].

## Milestones
| # | Milestone | Status |
|---|---|---|
| M0 | Setup, tests, conventions | ✅ |
| M1 | Synthetic photometric stereo (library + test) | ✅ |
| M2 | Real DTM, rendered light | ✅ first run (scripts since removed, numbers below) |
| A1 | **App**: photo pool, single-image SFS, NASA vs ours vs difference, 6 views | ✅ |
| A2 | More sites in the pool (different sun angles, terrain types) | TODO |
| M4 | Full characteristic strips (`strips.py`) as a second single-image method in the app | TODO |
| M6 | Report + presentation | TODO |

## Decisions (and why)
- **Single image as the app's input** (user decision, 2026-12-09): one top-down photo + sun angle.
  Photometric stereo stays in the library, but the app does not need it.
- **Removed non-course code that the app does not need** (2026-12-09): Lommel-Seeliger, cast-shadow
  ray marching, the two-light extension, path/DCT integration, the condition number, the multi-image
  real-data scripts, the interactive 3D viewer (too slow on the user's laptop; replaced by fixed views).
- **Plane alignment before comparing:** one 2 km image cannot fix the absolute tilt. Raw errors are reported too.

## Risks
| Risk | Mitigation |
|---|---|
| Albedo changes read as slopes (bright crater floors) | show it honestly (pool has such a case); could normalise by a local mean |
| Moon is not Lambertian → height amplitude off | report the correlation (scale-free) next to the RMSE |
| Cross-sun slopes invisible | upper bound measured (≈ 0.77 corr with perfect along-sun slopes); strips (M4) could help |

## Results log
**Improvements to single-image SFS (2026-12-09).** Benchmark = 74 windows of 400×400 px (all windows
without nodata on a 600×500 px grid along the strip), not just the 8 pool photos. Medians:

| Variant | app score | shape only |
|---|---|---|
| baseline (cross-sun slope = 0, plain Fourier) | 0.902 | 0.599 |
| local albedo normalisation (divide by Gaussian blur, σ 12–100 px) | 0.835–0.882 | 0.28–0.60 (worse) |
| cross-slope iteration with full R(p,q) (1–3 iterations) | 0.89–0.91 | 0.61–0.63 |
| along-sun weighting λ = 0.3 | 0.903 | 0.629 |
| high-pass slopes σ 200 px + λ = 0.3 (**chosen**) | **0.910** | **0.643** (better on 64% of windows) |
| high-pass σ 25–100 px | lower | lower |
| ORACLE: true along-sun slopes, λ 0.1–0.3 | 0.94–0.95 | 0.83–0.85 |

The oracle shows that most of the remaining loss comes from brightness → slope. Brightness correlates
only 0.82 with the true along-sun slope: albedo, non-Lambertian photometry, and the DTM being smoother
than the photo all contribute. The single-image assumption (cross-sun slope unknown) costs less.

Pool photos after the improvement (`python scripts/app.py --all`):

| Photo | app score | shape only | RMSE (aligned) | NASA relief std |
|---|---|---|---|---|
| Fresh bright crater (600 m) | 0.73 | 0.73 | 39.3 m | 26.1 m |
| Cluster of small craters | 0.66 | 0.27 | 8.2 m | 9.5 m |
| Large shallow depression | 0.87 | 0.85 | 14.9 m | 29.0 m |
| Crater on a dark plain | 0.84 | 0.84 | 32.2 m | 15.9 m |
| Bright crater on a slope | 0.96 | 0.85 | 18.0 m | 66.9 m |
| Rolling terrain | 0.98 | 0.95 | 8.1 m | 35.3 m |
| Pitted plain | 0.96 | 0.87 | 6.7 m | 24.9 m |
| Hummocky ejecta | 0.91 | −0.05 | 32.1 m | 78.6 m |

The app score includes NASA's overall tilt (see `pipeline.py`). "Hummocky ejecta" sits on a big
regional slope: app 0.91, but the bumps themselves don't match (shape −0.05).

Sun direction check (user question): reconstructing with the sun reversed (az 292°) gives exactly the
negated correlations (e.g. rolling terrain +0.94 → −0.94). On NASA's terrain, ground tilted towards
az 112° is brighter in the photo on all 8 (corr 0.80–0.92). The sub-solar point is 49° east of the
site. Az 112° is correct; the big bright patch is high-albedo ejecta, not sunlit slope.

**First version of the app (before the improvement).** Same day:
**App, single image (2026-12-09).** ARISTARCH12, orthoimage M1243998049 (sun incidence 54.4°, azimuth 112°),
400×400 windows (2 km, 5 m/px). `python scripts/app.py --all`. Correlation = heights vs NASA after plane alignment.

| Photo | window | corr | RMSE (aligned) | NASA relief std |
|---|---|---|---|---|
| Fresh bright crater (600 m) | 1400 2100 | 0.67 | 40.2 m | 26.1 m |
| Cluster of small craters | 2000 2100 | 0.60 | 8.8 m | 9.5 m |
| Large shallow depression | 200 1600 | 0.82 | 16.6 m | 29.0 m |
| Crater on a dark plain | 800 2100 | 0.85 | 30.0 m | 15.9 m |
| Bright crater on a slope | 8000 1100 | 0.97 | 17.5 m | 66.9 m |
| Rolling terrain | 6800 1600 | 0.97 | 8.2 m | 35.3 m |
| Pitted plain | 3200 1100 | 0.96 | 7.0 m | 24.9 m |
| Hummocky ejecta | 11600 1600 | 0.92 | 30.0 m | 78.6 m |

Notes:
- **Not cherry-picked.** A scan of 74 windows along the strip gave a median correlation of ≈ 0.60 (range −0.3 to 0.94; that scan used detrended correlation, a slightly different measure). The pool was picked for visible terrain and includes poor cases.
- **Checks on the inputs:**
  - Sun azimuth: rendering the DTM with Lambert matches the photo best at az ≈ 112° (corr 0.67–0.72).
  - Ceiling of the method: integrating the TRUE along-sun slopes only gives corr ≈ 0.77. That is the limit of "cross-sun slope = 0".
- **Albedo failure:** the bright crater floor (window 1400 2100) is reconstructed as a hill.
- **Fix:** `io.read_raster` now applies the PDS scale/offset.

Older runs (scripts removed 2026-12-09, see git history before that date):

Synthetic, 256×256, 2 m/px, seed 1 (`python scripts/run_synthetic.py ...`):

| Run | cond(L) | normals mean err | height corr | rel. RMSE | craters P / R |
|---|---|---|---|---|---|
| Lambert, 3 lights inc 45°, az 90/210/330, noise 0.01 | 1.4 | 0.82° | 0.996 | 0.12 | 0.75 / 1.00 |
| same, **path** integration | 1.4 | 0.82° | 0.976 | 0.22 | 0.45 / 1.00 |
| sun only E/W (inc 40/60/30, az 90/90/270) | 1.3e17 | 9.9° | 0.61 | 0.79 | 0.90 / 1.00 |
| Lommel-Seeliger + cast shadows + noise 0.02 + albedo ±30% | 1.4 | 4.7° | 0.982 | 0.29 | 0.69 / 1.00 |
| same + `--two-light` | 1.4 | 6.7° | 0.987 | 0.52 | 0.69 / 1.00 |

Notes: crater "truth" is the generator's list; Hough on the TRUE heights gets ~0.67 precision,
so false positives come partly from the detector itself (overlapping rims) — tune in M5.

Real DTM, rendered light (M2) — NAC_DTM_ARISTARCH12.TIF, window 1400 2300 512 512 (5 m/px, relief 176 m),
lights inc 50°, az 90/210/330 (cond 1.19) (`python scripts/render_from_dtm.py ...`):

| Run | valid | normals mean err | height corr | RMSE | craters P / R |
|---|---|---|---|---|---|
| Lambert, noise 0.01 | 1.000 | 0.76° | 0.99999 | 0.07 m | 0.03 / 0.50 (30 found, 2 "true") |
| Lommel-Seeliger + shadows + noise 0.02 | 0.997 | 2.38° | 0.998 | 7.8 m (detrended 7.6) | 0.03 / 0.50 |

Notes: with the LS law the main crater (~0.9 km across, ~140 m deep) comes out ~30 m too shallow
(Lambert model mismatch) → try the LS correction. Crater detection does NOT work on real terrain yet:
"truth" (Hough on the real DTM) finds only 2 circles with r 5–60 px and 0 with r 8–120 px; the main
crater (r ≈ 90 px) is missed. Detector tuning needed (M5). Also found: `io.read_raster` ignores
PDS scale/offset — fine for the float DTM, wrong for uint16 orthoimages (fixed 2026-12-09).
