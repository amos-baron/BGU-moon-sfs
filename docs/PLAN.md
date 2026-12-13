# Project plan — Lunar crater topography from shading

## Problem
From images of the lunar surface (brightness only), recover the height of every point, then find
the craters. Compare to real elevation models measured by stereo photogrammetry (LROC NAC DTMs).

## Approach (course pages in brackets)
The deliverable is an app (`scripts/app.py`, a local web page). Pick a sample; it reconstructs the heights
from **one photo + the sun direction** (and, for many-photo samples, by photometric stereo), and shows
NASA's DTM, ours and the difference in one 3D view turned with sliders.
1. Image formation: Lambertian reflectance, reflectance map R(p,q) [p.150–156]
2. Single image: I = R(p,q) fixes the slope along the sun direction (characteristic direction) [p.156, p.159–160];
   cross-sun slope set to 0 [not course]
3. Slopes → heights: Fourier (Frankot-Chellappa) integration [Fourier p.34–50]
4. Evaluation against the NASA DTM on the same grid (plane-aligned and raw)

5. Many-photo samples: photometric stereo, least squares per pixel [p.157–158]

Also in the library, course material, not in the app: crater detection
(LoG + Hough) [p.65–68, p.103–107, circles p.106], full characteristic strips (TODO) [p.159–161].

## Milestones
| # | Milestone | Status |
|---|---|---|
| M0 | Setup, tests, conventions | ✅ |
| M1 | Synthetic photometric stereo (library + test) | ✅ |
| M2 | Real DTM, rendered light | ✅ first run (scripts since removed, numbers below) |
| A1 | **App**: photo pool, single-image SFS, NASA vs ours vs difference (now one WebGL view with sliders) | ✅ |
| A2 | More sites in the pool (different sun angles, terrain types) | TODO |
| A3 | **Photometric stereo on real photos**: Olcott highlands, 23 photos, "1 photo / All photos" switch in the app | ✅ (numbers in Results log) |
| M4 | Full characteristic strips (`strips.py`) as a second single-image method in the app | TODO |
| M6 | Report + presentation | TODO |

## Decisions (and why)
- **Single image as the app's input** (user decision, 2026-12-09): one top-down photo + sun angle.
  Photometric stereo stays in the library, but the app does not need it.
- **Removed non-course code that the app does not need** (2026-12-09): Lommel-Seeliger, cast-shadow
  ray marching, the two-light extension, path/DCT integration, the condition number, the multi-image
  real-data scripts, the interactive 3D viewer (too slow on the user's laptop; replaced first by fixed views, now by a light WebGL page drawn only on change).
- **Plane alignment before comparing:** one 2 km image cannot fix the absolute tilt. Raw errors are reported too.

## Risks
| Risk | Mitigation |
|---|---|
| Albedo changes read as slopes (bright crater floors) | show it honestly (pool has such a case); could normalise by a local mean |
| Moon is not Lambertian → height amplitude off | report the correlation (scale-free) next to the RMSE |
| Cross-sun slopes invisible | upper bound measured (≈ 0.77 corr with perfect along-sun slopes); strips (M4) could help |

## Results log

**Apollo 16, Apollo 15 S-IVB and Apollo 11, photometric stereo (2026-12-10).** Windows picked by the same
automatic rule as Apollo 17 (most relief after removing the best-fit plane, among windows covered by the
most shots), photos by the unchanged photo rule. Sun check per shot (Lambert render of the DTM vs photo,
blurred σ 3 px): every shot matches better than with azimuth + 180° (median +0.69 / +0.81 / +0.69, flipped
−0.75 / −0.87 / −0.73).

| Site, window | relief std | PS: app | shape | RMSE | single photos: app | shape | RMSE |
|---|---|---|---|---|---|---|---|
| Apollo 16 (13500, 1142), 1 km, 9 shots | 32.2 m | **0.99** | **0.98** | **6.4 m** | 0.62–0.85 | 0.49–0.85 | 18.3–25.3 m |
| Apollo 15 S-IVB (4400, 616), 1.6 km, 6 shots | 29.5 m | 0.86 | 0.79 | 16.3 m | 0.67–0.83 | 0.43–0.74 | 16.3–21.9 m |
| Apollo 11 (10000, 537), 1 km, 14 shots | 8.1 m | 0.62 | 0.60 | 8.0 m | 0.33–0.76 | 0.26–0.74 | 5.4–8.2 m |

- Photometric stereo beats every single photo on Apollo 16 (by far) and Apollo 15 S-IVB, as on Apollo 17.
- Apollo 11 is almost flat (8 m relief std): PS is worse than the better single photos. Its suns come
  only from due east or due west (azimuth ≈ 90° / 270°), so the sun vectors lie in one plane and the
  north-south slope is not measured. But Apollo 15 S-IVB has the same geometry (87–91° / 269–274°) and PS
  still helps there, so the more likely cause is the small relief: albedo and noise are large relative
  to the slopes. Not tested further.
- At every site the app's default single photo (sun closest to 56° incidence, i.e. the lowest sun
  allowed) is the best or near-best single photo: Apollo 16 0.85/0.85, Apollo 15 0.83/0.74, Apollo 11 0.76/0.74.

**Rima Hyginus, single photo (2026-12-09).** NASA DTM `NAC_DTM_HYGINUS` (5 m, 8173×2321 px, covers
Hyginus caldera and both rille branches) with its orthophoto M1114121068 (incidence 41.6°, sun from the
west, az ≈ 263°, emission 17°, phase 59°). The stereo partner M1114135273 has the same sun (phase 26°)
and is not used. Six 2 km windows picked by eye on a decimated preview, before any scoring. Sun check
(Lambert render of the DTM vs photo, both blurred σ 3 px): +0.56..+0.81 in five windows, −0.75..−0.92
with azimuth + 180°.

| Window | app score | shape only | RMSE | relief std | render vs photo |
|---|---|---|---|---|---|
| Rille, west branch | 0.97 | 0.76 | 49.7 m | 209 m | +0.72 |
| Rille, north-east branch | 0.96 | 0.84 | 41.0 m | 141 m | +0.81 |
| Caldera wall (south) | 0.88 | 0.04 | 82.8 m | 172 m | −0.26 |
| Caldera floor | 0.67 | 0.45 | 10.5 m | 13 m | +0.70 |
| Crater on the plain (south) | 0.52 | 0.52 | 36.5 m | 40 m | +0.56 |
| Small craters (north plain) | 0.42 | 0.37 | 12.5 m | 9 m | +0.70 |

- The rille (deep, sun across it) is reconstructed well.
- The caldera wall fails: even NASA's true heights rendered with the right sun do not match the photo
  there (−0.26), so brightness is albedo (the bright wall material), not slope. Same failure as the
  "Fresh bright crater" sample.
- Low-relief windows score lower, as on Aristarchus (noise and albedo are large relative to the slopes).
**More photometric sites: Apollo 17 (2026-12-09).** Of the 12 LROC NAC_PHO sites, 5 pass the photo rule
(full coverage, incidence 20–55°, emission < 25°, suns from both morning and afternoon): Apollo 16, Apollo 11,
Apollo 17, the Apollo 15 S-IVB impact site and the March 17 impact (60 photo files, skipped for now). King
crater, Reiner Gamma, "Highlands" and "Mare impact melt" fail it. Windows are picked automatically:
full DTM data, then the most relief **after removing the best-fit plane** among the windows covered by
the most shots. (A first pick by raw relief chose a smooth massif flank on Apollo 17: 147 m relief but
only 8.9 m without the tilt; app 1.00 / shape 0.22 there, so that criterion was dropped.)

| Apollo 17 window (6500, 1292), 500×500 px at 2 m (1 km), relief std 75.9 m | app | shape | RMSE |
|---|---|---|---|
| **photometric stereo, 11 shots (rule unchanged)** | **1.00** | **0.96** | **5.7 m** |
| single photos (11 shots, range) | 0.97–0.99 | 0.29–0.94 | 8.3–18.2 m |

Sun angles checked on the first window: Lambert render of the DTM vs photo (both blurred σ 3 px) gives
+0.41..+0.47 for the afternoon photos and the opposite sign with azimuth + 180°.
Apollo 16, 11 and 15 S-IVB were fetched later (NASA's rate limit); see the entry above.

**Single-image SFS from every Olcott photo (2026-12-09).** The app's slider reconstructs from any
full-coverage photo, so every photo was scored (single-image SFS, same settings):

| Window | photo | incidence | azimuth | app score | shape only | RMSE |
|---|---|---|---|---|---|---|
| A | 3 morning shots (M1138098470, M1168726601, M1153432264) | 58–60° | 101–102° | 0.97 | 0.92 | 15–16 m |
| A | M180380148L (afternoon, lowest sun) | 77° | 267° | 0.94 | 0.89 | 23.2 m |
| A | M1144011424R (the app's default 1-photo input) | 56° | 259° | 0.90 | 0.64 | 28.1 m |
| A | M1146364982R / M1146372095 (afternoon, high sun) | 31–32° | 239–240° | 0.78 | 0.03 / −0.02 | 41 m |
| A | photometric stereo (rule, 9 shots) | | | 0.95 | 0.83 | 19.9 m |
| B | M180380148L (lowest sun) | 77° | 267° | 0.94 | 0.41 | 23.7 m |
| B | 3 morning shots | 58–60° | 101–102° | 0.93 | 0.33 | 25 m |
| B | M1225215850R (highest sun) | 20° | 161° | 0.73 | −0.10 | 55.1 m |
| B | photometric stereo (rule, 10 shots) | | | 0.92 | 0.46 | 27.7 m |

Notes:
- A low sun (large incidence) gives much better single-image SFS on both windows: more shading contrast per unit slope.
- On window A the best single photos beat photometric stereo; on B, PS is slightly better on shape (0.46 vs 0.41). So PS is not a clear win at this near-equatorial site.
- Picking the best photo after seeing NASA's heights is cherry-picking. The fair claim is the rule "use the lowest sun", which picks M180380148L: 0.94/0.89 (A) and 0.94/0.41 (B).

**Photometric stereo: photo rule and a second window (2026-12-09).** The left and right halves of
the NAC camera (photo ids ending L / R) are the same shot, so they are now merged into one photo.
With merged halves, adding shots with incidence ~60° made window A much worse, so the earlier 0.97
(11 single halves) was partly luck. Rule fixed **before** fetching window B: shots covering the
whole window (< 2% missing) with incidence ≤ 55°. Window B = rows 5450, cols 1450, 400×400 (2 km),
NASA relief std 68.5 m. NASA's server rate-limited the fetch (HTTP 429); the installer now waits and retries.

| Window | method | shots (morning) | cond(L) | app score | shape only | RMSE (aligned) |
|---|---|---|---|---|---|---|
| A | 1 photo | 1 | — | 0.90 | 0.64 | 28.1 m |
| A | **PS, rule (incidence ≤ 55°)** | 9 (5) | 48.1 | **0.95** | **0.83** | **19.9 m** |
| A | PS, all full-coverage shots | 15 (8) | 45.4 | 0.70 | −0.07 | 49.4 m |
| A | PS, incidence ≤ 50° | 7 (5) | 103 | 0.38 | 0.10 | 129 m |
| B | 1 photo | 1 | — | 0.92 | 0.13 | 27.8 m |
| B | **PS, rule (incidence ≤ 55°)** | 10 (6) | 47.9 | **0.92** | **0.46** | **27.7 m** |
| B | PS, all full-coverage shots | 16 (9) | 46.8 | 0.81 | 0.06 | 43.8 m |
| B | PS, incidence ≤ 50° | 8 (6) | 78.6 | 0.24 | −0.36 | 164 m |

Notes:
- On window B the rule still helps the shape (0.13 → 0.46) but the app score and RMSE are the same as 1 photo. The gain is much smaller than on A.
- On both windows the same rule is best of the four tried, so it is not tuned to A alone. But two windows is little evidence.
- The result is sensitive to which photos are used: adding the high-incidence shots, or dropping the 50–55° ones, breaks it. Likely causes: non-Lambert lunar photometry at large incidence/phase (normalising each photo to mean cos i only partly corrects it) and the poorly spread suns (near-equatorial site, cond ≈ 48).

**Photometric stereo on real photos (2026-12-09; photo rule superseded by the entry above).** Olcott highlands, NAC_PHO_E186N1213, window rows 6250,
cols 1450, 400×400 (2 km, 5 m/px), NASA relief std 64.6 m. 23 photos fetched. 11 cover the whole window,
9 more cover 50–98% of it. Sun azimuths 101–161° (morning) and 239–266° (afternoon).

| Method | photos | cond(L) | app score | shape only | RMSE (aligned) |
|---|---|---|---|---|---|
| single photo M1144011424R (inc 56°, az 259°) | 1 | — | 0.90 | 0.64 | 28.1 m |
| **photometric stereo, full-coverage photos, per-photo normalisation (chosen)** | 11 | 48.8 | **0.97** | **0.89** | **16.0 m** |
| same, no normalisation | 11 | 48.8 | 0.87 | 0.81 | 42.8 m |
| PS incl. partly covering photos (≤ 50% missing), normalised | 20 | 53.6 | 0.79 | 0.57 | 51.1 m |
| same, no normalisation | 20 | 53.6 | −0.04 | −0.48 | 235.9 m |
| PS with only the first 8 fetched (7 morning + 1 afternoon) | 8 | 142 | 0.45 | 0.49 | 214 m |

Notes:
- Every photo matches the DTM in a Lambert rendering (corr +0.58…+0.85), so the sun angles and the alignment are right.
- **Photo choice:** each pixel must be solved from the same photo set. Mixing sets across coverage edges creates seams that integration magnifies. Rule: use photos with < 2% missing.
- **Normalisation:** scaling each photo to mean cos(i) ("flat on average") is needed. Raw I/F differs between photos by the lunar phase function (I/F ÷ Lambert-render ranges 0.098–0.160, lower at higher phase).
- **Sun spread:** it matters. With mostly morning photos, cond 142 and the result is useless.
- **Caveat:** these choices (photo rule, normalisation) were confirmed on this one window, so test more windows before claiming a general result.
- **Simulation vs real:** the simulation predicted 0.95–0.96 / 0.94–0.96 for PS. Real: 0.97 / 0.89.

**Photometric site search (2026-12-09).** All 12 LROC NAC_PHO sites are within 23° of the equator, so the
sun is roughly E or W and photometric stereo is poorly conditioned. Best 3-image condition numbers are
23.6–40 (2171 for Reiner Gamma). Chosen: **NAC_PHO_E186N1213 "Highlands Mixed Spectra"** (18–19°N,
121°E, near Olcott crater, 100 photos). DTM: NAC_DTM_OLCOTTMELT.TIF (127 MB, 5 m/px, same
equirectangular projection as the photos).
- **Best 2 km spot:** x −1687175..−1685175, y 584165..586165 (projected m). Covered by 13 usable photos: incidence 28–61°, sun azimuth 101–102° and 230–259°, cond 39.
- **Photo files:** 0.25–6.3 GB each, 4 bands, float32, 1.2–1.3 m/px. Reading windows remotely with GDAL `/vsicurl/` works (opening a file takes ~10 s), so no full download is needed.
- **Simulation** (74-window ARISTARCH terrain, albedo from the real photo; the single-image case matches the real result, 0.917/0.656):

| Simulated input | app | shape |
|---|---|---|
| PS, 6 best photos, Lambert | 1.00 | 1.00 |
| PS, 6 best photos, lunar-like (Lommel-Seeliger) photometry | 0.90 | 0.75 |
| PS, 13 photos at the chosen spot, lunar-like, noise 0.01 / 0.03 | 0.96 / 0.95 | 0.96 / 0.94 |
| single photo (current app) | 0.92 | 0.66 |

**Where the remaining gap comes from (2026-12-09).** Same 74-window benchmark, test half (37 windows), medians:

| Input to our single-image method | app score | shape only |
|---|---|---|
| real NAC photo (current app) | 0.914 | 0.647 |
| same, our heights smoothed σ 1–4 px (DTM-like resolution) | 0.914 | 0.644–0.647 |
| real photo, reflectance curve measured on the other 37 windows (calibration) | 0.901 | 0.668 |
| real photo, linear brightness → slope | 0.914 | 0.661 |
| **Lambert rendering of the NASA DTM (uniform albedo, ideal photometry)** | **0.940** | **0.828** |
| ORACLE: true along-sun slopes | 0.941 | 0.831 |

Conclusions:
- On an ideal image our method reaches the oracle. It already extracts everything one image can give.
- The whole remaining gap is the real photo not obeying "brightness = Lambert(slope)": albedo variation and the Moon's photometry.
- Resolution mismatch does not matter. A better reflectance curve helps only a little (+0.02 shape).
- Within the course, the method that removes albedo is photometric stereo (p.157–158), with ≥3 photos under different sun directions. It solves albedo per pixel and also measures the cross-sun slope.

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
