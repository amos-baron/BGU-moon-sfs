# Project plan — Lunar crater topography from shading

## Problem
From images of the lunar surface (brightness only), recover the height of every point, then find
the craters. Compare to real elevation models measured by stereo photogrammetry (LROC NAC DTMs).

## Approach (one line per stage, course pages in brackets)
1. Image formation: Lambertian reflectance, reflectance map R(p,q) [p.149–157]
2. Photometric stereo: ≥3 images, different sun directions → normals + albedo [p.157]
3. (Single image) characteristic strips from singular points [p.158–161]
4. Normals → heights: integration [not course; Poisson/DCT, cf. Fourier p.37–50]
5. Crater rims: −LoG + non-maximum suppression [p.64–67]; circles: Hough [p.103–107]
6. Evaluation: height RMSE/correlation, normal angle error, crater precision/recall [p.70]

## Milestones
Assumes ~7 weeks. Each milestone ends with a figure + numbers in `results/` and a line in the log below.

| # | Milestone | Deliverable | Acceptance | Status |
|---|---|---|---|---|
| M0 | Setup | repo, tests, conventions | `pytest -q` green | ✅ |
| M1 | Synthetic photometric stereo | `scripts/run_synthetic.py` | normals < 1°, height corr > 0.99 (Lambert, 3 good lights) | ✅ |
| M2 | Real terrain, rendered light | `scripts/render_from_dtm.py` on 2–3 NAC DTM windows | same metrics on real topography; effect of shadows & Lommel-Seeliger quantified | first run ✅ (1 window), more windows TODO |
| M3 | Real images | pick a NAC_PHO site with spread sun azimuths; `prepare_site.py` → `run_real.py` | height corr vs DTM reported (+ detrended); failure analysis | plumbing ✅, data TODO |
| M4 | Characteristic strips | `src/moonsfs/strips.py`, `tests/test_strips.py` passing | corr > 0.8 on synthetic single crater; demo on 1 real ortho image | TODO |
| M5 | Experiments | `scripts/experiments.py` (to write) | tables: noise, sun elevation, #images, light spread (cond. number), albedo variation, Lambert vs LS, integrator | TODO |
| M6 | Report + presentation | PDF + slides | — | TODO |

### Suggested schedule
| Week | Work |
|---|---|
| 1 | M2 on real DTMs (download 1–2 small NAC DTMs, see DATA_GUIDE) |
| 2 | Choose M3 site (check azimuth spread first!), download, `prepare_site.py` |
| 3 | M3 runs, Lommel-Seeliger correction, failure analysis |
| 4 | M4 strips: reflectance map + derivatives, singular points, marching |
| 5 | M4 finish + real single-image demo; crater detection tuning |
| 6 | M5 experiment tables and figures |
| 7 | M6 report and slides |

## Decisions already made (and why)
- **Photometric stereo is the main method**, strips are secondary: strips accumulate errors and
  need image derivatives (noise-sensitive); photometric stereo is per-pixel and well-posed with
  good lighting.
- **Hough on the recovered heights, not on the image** (brightness gradients point to the sun).
- **Poisson (DCT) integration** as default; path integration kept as the simple baseline.
- **Synthetic → real DTM with rendered light → real images**: each step changes one thing, so a
  failure can be attributed.

## Open questions / risks
| Risk | Likelihood | Mitigation |
|---|---|---|
| Sun directions nearly coplanar at the chosen site (sun only E/W) | high near the equator | check `lighting_conditioning` from image metadata before downloading; prefer higher latitudes |
| Moon is not Lambertian | certain | `--ls-correct` in run_real.py using incidence/emission bands; report the difference |
| Cast shadows at high incidence | high | shadow threshold; `fill_invalid`; optional `--two-light` |
| Huge files (GBs) | certain | read windows only; pick small DTM products first |
| Images not perfectly co-registered with DTM | medium | NAC_PHO are controlled to the DTM; check by overlaying; small shifts → report |
| Strips unstable on real data | high | present as demo with failure analysis, not main result |

## Results log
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
PDS scale/offset — fine for the float DTM, wrong for uint16 orthoimages (fix before M4 / M3).
