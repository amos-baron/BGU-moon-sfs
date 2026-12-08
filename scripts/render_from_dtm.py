"""M2: REAL lunar terrain, RENDERED lighting. The step between synthetic data and real images.

Takes a window of a real LROC NAC DTM, renders K images with sun directions you choose,
runs photometric stereo + integration + crater detection, and scores against the DTM.

  python scripts/render_from_dtm.py data/raw/NAC_DTM_XXXX.TIF --window 2000 2000 512 512
  python scripts/render_from_dtm.py dtm.TIF --window 2000 2000 512 512 --lights "60,90 60,270 50,0"
  python scripts/render_from_dtm.py dtm.TIF --window 2000 2000 512 512 --model lommel-seeliger --shadows

--window ROW COL HEIGHT WIDTH (pixels in the DTM). Pick an area with a few craters and no nodata
(open the TIF in QGIS, or use scripts/prepare_site.py --preview to look at it first).
"""
import argparse, json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from moonsfs import io, reflectance, geometry, photometric_stereo, integrate, craters, metrics, viz


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dtm")
    ap.add_argument("--window", type=int, nargs=4, metavar=("ROW", "COL", "H", "W"), default=None)
    ap.add_argument("--lights", default="50,90 50,210 50,330")
    ap.add_argument("--model", default="lambert", choices=["lambert", "lommel-seeliger"])
    ap.add_argument("--noise", type=float, default=0.01)
    ap.add_argument("--shadows", action="store_true")
    ap.add_argument("--r-min", type=int, default=5); ap.add_argument("--r-max", type=int, default=60)
    ap.add_argument("--two-light", action="store_true", help="recover pixels lit in only 2 images (extension)")
    ap.add_argument("--out", default="results/dtm_render")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    Z, meta = io.read_raster(a.dtm, window=a.window)
    if np.isnan(Z).any():
        print(f"WARNING: {np.isnan(Z).mean():.1%} nodata in the window; filling with the mean")
        Z = np.where(np.isnan(Z), np.nanmean(Z), Z)
    px = meta["px"]
    print(f"DTM window {Z.shape}, pixel {px:.2f} m, relief {Z.max() - Z.min():.1f} m")

    lights_deg = [tuple(map(float, t.split(","))) for t in a.lights.split()]
    Ls = np.array([geometry.sun_vector(i, az) for i, az in lights_deg])
    imgs = [reflectance.render(Z, px, L, a.model, 1.0, a.noise, a.shadows, seed=k) for k, L in enumerate(Ls)]

    n, alb, valid, _ = photometric_stereo.solve(np.array(imgs), Ls, two_light=a.two_light)
    p, q = geometry.slopes_from_normals(n)
    p = integrate.fill_invalid(np.clip(p, -3, 3), valid)
    q = integrate.fill_invalid(np.clip(q, -3, 3), valid)
    Zr = integrate.poisson_dct(p, q, px)

    truth_craters = craters.detect(Z, a.r_min, a.r_max)[0]          # "truth" = Hough on the real DTM
    found, _ = craters.detect(Zr, a.r_min, a.r_max)
    rep = dict(pixel_m=px, light_condition_number=photometric_stereo.lighting_conditioning(Ls),
               valid_fraction=float(valid.mean()),
               normals_deg=metrics.normal_angle_error(n, geometry.normals(*geometry.gradients(Z, px)), valid),
               heights=metrics.height_errors(Zr, Z),
               heights_detrended=metrics.height_errors(Zr, Z, detrend=True),
               craters_vs_dtm_detections=metrics.crater_scores(found, truth_craters))
    print(json.dumps(rep, indent=2))
    viz.summary_figure(imgs, lights_deg, Z, Zr, alb, found, truth_craters, px, f"{a.out}/summary.png",
                       title=f"real DTM, rendered {a.model}")
    json.dump(rep, open(f"{a.out}/report.json", "w"), indent=2)
    print(f"figures -> {a.out}/", flush=True)


if __name__ == "__main__":
    main()
