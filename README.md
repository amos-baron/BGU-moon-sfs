# moon-sfs — lunar terrain from one photo (shape from shading)

Course project, *Introduction to Computational and Biological Vision* (BGU).

Pick a top-down LROC NAC photo of the Moon. From that **one black-and-white photo and the sun
direction**, the app reconstructs the terrain heights (shape from shading). It then shows them next
to NASA's elevation model (DTM) of the same spot, plus the difference.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest -q
# data (≈ 250 MB, once): see docs/DATA_GUIDE.md
python scripts/app.py
```
The app has three parts:
- **Left:** the photo pool, the selected photo (with the sun direction) and the scores.
- **Right:** six fixed 3D views (south, east, north, west, low south-east, above).
- **Buttons:** switch between **Real (NASA DTM)**, **Reconstruction (ours)** and **Difference**.

The views are rendered once per photo (~10 s) and cached in `results/app/<id>/`. There is no live
3D rotation, which keeps it light on a laptop.

`python scripts/app.py --all` builds every photo without opening a window and prints a score table.

**Multi-photo sample (photometric stereo).** "Olcott highlands" has 23 photos of the same 2 km spot
under different suns. A second button row switches between **1 photo** and **All photos
(photometric stereo, course p.157)**. It needs a one-time `python scripts/app.py --fetch` (~20 min):
this reads just that window from NASA's server, not the multi-GB files.

| Olcott highlands (2 km) | App score | Shape only | RMSE |
|---|---|---|---|
| 1 photo | 0.90 | 0.64 | 28 m |
| 11 photos, photometric stereo | **0.97** | **0.89** | **16 m** |

## How it works (course pages in brackets)
1. **Image formation.** Lambertian reflectance, I = ρ(n·L) [p.150–153]. Orthographic nadir camera [p.15–16, p.154].
2. **One image → slopes.** Each pixel gives one equation I = R(p, q) [reflectance map, p.156]. Lit from the side, this fixes the slope *along* the sun direction, which is the direction characteristic strips run [p.158–160].
3. **Slopes → heights.** Fourier (Frankot-Chellappa) integration, using the derivative property of the Fourier transform [p.37–50]. Before integrating, the slow (> 1 km) part of the slopes is removed with a Gaussian high-pass [p.63–64]. The least-squares fit also trusts the measured along-sun slopes more than the guessed cross-sun slopes.
4. **Comparison** with the NASA DTM on the same 5 m grid.

Full mapping, including what is not course material: `docs/COURSE_MAPPING.md`.

## Results (8 photos, ARISTARCH12 site, 2 × 2 km windows)
Two scores per photo:
- **App score:** our heights, tilted to NASA's tilt, vs NASA. 0.66–0.98 here; the median over 74 windows along the strip is 0.91.
- **Shape only:** the tilt is removed from both, and only the bumps and craters are compared. −0.05 to 0.95 here; the median over 74 windows is 0.64.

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
