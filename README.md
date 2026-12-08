# moon-sfs — lunar crater topography from shading

Course project, *Introduction to Computational and Biological Vision* (BGU).

Recover the height of the lunar surface from images (**photometric stereo**, and single-image
**characteristic strips**), find craters (**LoG + Hough circles**), and score everything against
real **LROC NAC** elevation models.

![synthetic baseline](docs/img/synthetic_baseline.png)
*Synthetic baseline: 3 rendered images (top), ground truth, recovered heights with detected craters,
error, albedo. Height correlation 0.996, normals 0.8° mean error.*

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest -q                                                 # 10 pass, 2 skip (M4 not implemented)
python scripts/run_synthetic.py                           # -> results/synthetic/
```
Try what breaks it:
```bash
python scripts/run_synthetic.py --lights "40,90 60,90 30,270" --out results/equatorial   # sun only E/W
python scripts/run_synthetic.py --model lommel-seeliger --shadows --noise 0.02 --albedo 0.3 --out results/hard
python scripts/run_synthetic.py --integrator path --out results/path
```

## Real data
See **`docs/DATA_GUIDE.md`** for what to download and exactly what to feed each script.
```bash
python scripts/render_from_dtm.py data/raw/<NAC_DTM>.TIF --window ROW COL 512 512     # M2
python scripts/prepare_site.py --dtm ... --images ... --azimuths ...                  # M3
python scripts/run_real.py data/processed/site1.npz --ls-correct                      # M3
```

## Documents
| File | Contents |
|---|---|
| `CLAUDE.md` | conventions and working rules (read by Claude Code) |
| `docs/PLAN.md` | problem, approach, milestones, schedule, risks, **results log** |
| `docs/DATA_GUIDE.md` | downloading LROC data, checking sun geometry, building inputs |
| `docs/COURSE_MAPPING.md` | every function ↔ course page, and what is not course material |
| `docs/SOURCES.md` | data URLs and literature |

## Status
| Milestone | |
|---|---|
| M1 synthetic photometric stereo | ✅ |
| M2 real DTM + rendered light | code ✅, needs a downloaded DTM |
| M3 real NAC_PHO images | plumbing ✅ (tested on fake GeoTIFFs), needs a site |
| M4 characteristic strips | TODO — algorithm and steps in `src/moonsfs/strips.py` |
| M5 experiments · M6 report | TODO |

## Honest limitations so far
- Only synthetic data has been run. Nothing here has touched a real LROC file yet.
- Pixels shadowed in any image have no photometric-stereo solution; they are interpolated.
- Sun directions that are nearly coplanar (typical near the equator) make the method fail.
  Check `photometric_stereo.lighting_conditioning` before choosing a site.
- The Moon is not Lambertian; on synthetic Lommel-Seeliger data the normal error rises from 0.8° to ~5°.
