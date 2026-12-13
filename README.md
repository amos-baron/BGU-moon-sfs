# moon-sfs — lunar terrain from one photo (shape from shading)

Course project, *Introduction to Computational and Biological Vision* (BGU).

Pick a top-down LROC NAC photo of the Moon. From that **one black-and-white photo and the sun
direction**, the app reconstructs the terrain heights (shape from shading). It then shows them next
to NASA's elevation model (DTM) of the same spot, plus the difference.

## Quick start
```bash
git clone https://github.com/amos-baron/BGU-moon-sfs.git && cd BGU-moon-sfs
python install.py            # installs the Python packages, then asks which data to fetch
python scripts/app.py
```
`install.py` reads small windows straight from NASA's server, so no multi-GB downloads. Three ways:

| Command | What you get | Time |
|---|---|---|
| `python install.py minimal` | 1 single-photo sample (Rolling terrain) | ~1 min |
| `python install.py stereo` | 1 spot with all its 23 NASA photos (Olcott A): photometric stereo | ~20 min |
| `python install.py full` | all 20 samples: 14 single-photo (Aristarchus, Rima Hyginus) + 6 many-photo (Olcott A/B, Apollo 11, 15, 16, 17) | ~2 h |
| `python install.py custom --terrains hyginus --examples 6` | the 6 Rima Hyginus samples (rille, caldera) | ~1 min |
| `python install.py custom --terrains olcott --examples 1` | pick terrains and how many examples of each | depends |
| `python install.py custom --terrains 2 --examples aristarchus=3 olcott=1` | per-terrain counts | ~25 min |

Run `python install.py` with no arguments for a menu, or `python install.py --list` to see what's
installed. Re-running is safe: finished samples are kept, interrupted ones resume. If NASA's
server says "too many requests" (HTTP 429), the installer waits and retries by itself.

`python scripts/app.py` opens the app in your web browser (a small local server; Ctrl+C stops it).
- **Left:** the installed samples (taken from `data/raw/`), grouped by site and marked
  **1 photo** or **stereo · N photos**, and **✓ saved** once reconstructed.
- **Middle:** one 3D view. Turn it with the sliders (turn, up/down, zoom, height ×), or drag it
  and use the mouse wheel. The buttons switch between **Real (NASA DTM)**, **Reconstruction (ours)**
  and **Difference**. All three use the same vertical scale.
- **Right:** the photo with the sun direction, and the scores.
- **Many-photo samples** add **1 photo / All photos (photometric stereo)** buttons and a photo
  slider (every photo of the spot, ordered by sun direction). In "1 photo" mode the reconstruction
  follows the slider.

The first time you open a sample (or a photo), the app reconstructs it behind a loading screen
(a few seconds) and saves it in `results/app/<id>/`. After that it loads from disk. The 3D view is
drawn by the browser's graphics chip (WebGL) and only when you move something, so it needs very
little computing power.

`python scripts/app.py --only single` (or `--only stereo`) lists only one kind of sample.
`python scripts/app.py --all` builds every installed sample without a window and prints a score table.

## How it works (course pages in brackets)
1. **Image formation.** Lambertian reflectance, I = ρ(n·L) [p.150–153]. Orthographic nadir camera [p.15–16, p.154].
2. **One image → slopes.** Each pixel gives one equation I = R(p, q) [reflectance map, p.156]. Lit from the side, this fixes the slope *along* the sun direction, which is the direction characteristic strips run [p.159–160].
3. **Slopes → heights.** Fourier (Frankot-Chellappa) integration, using the derivative property of the Fourier transform [p.34–50]. Before integrating, the slow (> 1 km) part of the slopes is removed with a Gaussian high-pass [p.63–64]. The least-squares fit also trusts the measured along-sun slopes more than the guessed cross-sun slopes.
4. **Many photos → photometric stereo** (many-photo samples). With K ≥ 3 photos under different sun directions, each pixel gives K equations I_k = ρ(n·L_k), solved by least squares for the normal and the albedo [p.157–158]. Shadowed pixels are filled by repeated local averaging before integrating [p.60–61].
5. **Comparison** with the NASA DTM on the same grid.

Full mapping, including what is not course material: `docs/COURSE_MAPPING.md`.
A long explanation with figures: `docs/HOW_IT_WORKS.pdf` (English) and `docs/HOW_IT_WORKS_HE.md` (Hebrew).

## Results (8 photos, ARISTARCH12 site, 2 × 2 km windows)
Two scores per photo:
- **App score:** our heights, tilted to NASA's tilt, vs NASA. 0.66–0.98 here; the median over 74 windows along the strip is 0.91.
- **Shape only:** the tilt is removed from both, and only the bumps and craters are compared. −0.05 to 0.95 here; the median over 74 windows is 0.64.

## Results, photometric stereo (many-photo samples)
| Sample | App score | Shape only | RMSE | Single photos of the same spot (app / shape) |
|---|---|---|---|---|
| Olcott A (highlands) | 0.95 | 0.83 | 20 m | 0.78–0.97 / −0.02–0.92 |
| Olcott B | 0.92 | 0.46 | 28 m | 0.73–0.94 / −0.10–0.41 |
| Apollo 17 (1 km window, 11 photos) | 1.00 | 0.96 | 5.7 m | 0.97–0.99 / 0.29–0.94 |
| Apollo 16 (1 km window, 9 photos) | 0.99 | 0.98 | 6.4 m | 0.62–0.85 / 0.49–0.85 |
| Apollo 15 S-IVB impact (1.6 km, 6 photos) | 0.86 | 0.79 | 16.3 m | 0.67–0.83 / 0.43–0.74 |
| Apollo 11 (1 km, flat mare, 14 photos) | 0.62 | 0.60 | 8.0 m | 0.33–0.76 / 0.26–0.74 |

Photometric stereo beats every single photo on Apollo 16, 17 and 15 S-IVB, but not on Apollo 11
(almost flat: 8 m of relief) or Olcott A, and it is sensitive to which photos are used. At every
site the lowest-sun photo is among the best single photos.

## Results, Rima Hyginus (one photo, M1114121068, sun from the west at incidence 42°)
| Sample | App score | Shape only | RMSE | Relief (std) |
|---|---|---|---|---|
| Rille, west branch | 0.97 | 0.76 | 50 m | 209 m |
| Rille, north-east branch | 0.96 | 0.84 | 41 m | 141 m |
| Caldera wall (south) | 0.88 | 0.04 | 83 m | 172 m |
| Caldera floor | 0.67 | 0.45 | 11 m | 13 m |
| Crater on the plain (south) | 0.52 | 0.52 | 37 m | 40 m |
| Small craters (north plain) | 0.42 | 0.37 | 13 m | 9 m |

The rille works well. The caldera wall fails on shape: the wall is made of bright material, so
brightness there is albedo, not slope (a render of NASA's heights with the same sun correlates −0.26
with the photo there, against +0.56 to +0.81 in the other windows).

See `docs/PLAN.md` → Results log.

## Honest limitations
- **One image cannot see slopes across the sun direction.** Even with NASA's true along-sun slopes, the shape score tops out at ≈ 0.85. Most of our loss comes from brightness being an imperfect measure of slope.
- **Albedo changes are read as slopes.** A bright crater floor becomes a hill (the "Fresh bright crater" sample).
- **The Moon is not Lambertian.** Height amplitude can be off by ×0.3–3.
- **Absolute tilt is not recoverable from one 2 km image.** The best-fit plane is removed before comparing; the raw error is reported too.

## Documents
| File | Contents |
|---|---|
| `CLAUDE.md` | conventions and working rules |
| `docs/PLAN.md` | approach, milestones, results log |
| `docs/DATA_GUIDE.md` | what to download, adding photos to the pool |
| `docs/COURSE_MAPPING.md` | every algorithm ↔ course page |
| `docs/SOURCES.md` | data URLs and literature |
| `docs/HOW_IT_WORKS.pdf` | how the system works, step by step, with figures and course pages |
| `docs/HOW_IT_WORKS_HE.md` | the same explanation in Hebrew (תיעוד בעברית) |
