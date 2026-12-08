"""M1-M3 demo on synthetic terrain: render K images -> photometric stereo -> integrate -> craters -> score.

  python scripts/run_synthetic.py                       # defaults
  python scripts/run_synthetic.py --model lommel-seeliger --shadows --noise 0.02
  python scripts/run_synthetic.py --lights "40,90 40,210 40,330"      # well spread azimuths
  python scripts/run_synthetic.py --lights "40,90 60,90 30,270"       # equatorial-like (E/W only)
"""
import argparse, json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from moonsfs import synthetic, reflectance, geometry, photometric_stereo, integrate, craters, metrics, viz


def parse_lights(s):
    return [tuple(map(float, t.split(","))) for t in s.split()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--px", type=float, default=2.0, help="pixel size in metres")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--lights", default="45,90 45,210 45,330", help='"incidence,azimuth ..." in degrees')
    ap.add_argument("--model", default="lambert", choices=["lambert", "lommel-seeliger"])
    ap.add_argument("--albedo", type=float, default=0.0, help="albedo variation amplitude (0 = uniform)")
    ap.add_argument("--noise", type=float, default=0.01)
    ap.add_argument("--shadows", action="store_true", help="render cast shadows")
    ap.add_argument("--integrator", default="poisson", choices=["poisson", "path"])
    ap.add_argument("--two-light", action="store_true", help="recover pixels lit in only 2 images (extension)")
    ap.add_argument("--out", default="results/synthetic")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    Z, truth = synthetic.crater_terrain(a.size, a.px, seed=a.seed)
    A = synthetic.albedo_map(Z.shape, a.albedo, seed=a.seed)
    lights_deg = parse_lights(a.lights)
    Ls = np.array([geometry.sun_vector(i, az) for i, az in lights_deg])
    imgs = [reflectance.render(Z, a.px, L, a.model, A, a.noise, a.shadows, seed=a.seed + k) for k, L in enumerate(Ls)]

    n, alb, valid, cond = photometric_stereo.solve(np.array(imgs), Ls, two_light=a.two_light)
    p, q = geometry.slopes_from_normals(n)
    p = integrate.fill_invalid(np.clip(p, -3, 3), valid)    # pixels lit in < 3 images
    q = integrate.fill_invalid(np.clip(q, -3, 3), valid)
    Zr = (integrate.poisson_dct if a.integrator == "poisson" else integrate.path_integration)(p, q, a.px)

    n_true = geometry.normals(*geometry.gradients(Z, a.px))
    found, _ = craters.detect(Zr)
    rep = dict(
        light_condition_number=photometric_stereo.lighting_conditioning(Ls),
        valid_fraction=float(valid.mean()),
        normals_deg=metrics.normal_angle_error(n, n_true, valid),
        heights=metrics.height_errors(Zr, Z),
               heights_detrended=metrics.height_errors(Zr, Z, detrend=True),
        craters=metrics.crater_scores(found, truth),
        craters_on_true_Z=metrics.crater_scores(craters.detect(Z)[0], truth),
    )
    print(json.dumps(rep, indent=2))
    viz.summary_figure(imgs, lights_deg, Z, Zr, alb, found, truth, a.px, f"{a.out}/summary.png",
                       title=f"{a.model}, noise {a.noise}, shadows {a.shadows}, cond(L) {rep['light_condition_number']:.1f}")
    viz.surface_3d(Zr, a.px, f"{a.out}/recovered_3d.png", "recovered")
    viz.surface_3d(Z, a.px, f"{a.out}/truth_3d.png", "ground truth")
    json.dump(rep, open(f"{a.out}/report.json", "w"), indent=2)
    print(f"figures -> {a.out}/", flush=True)


if __name__ == "__main__":
    main()
