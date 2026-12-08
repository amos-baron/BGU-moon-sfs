"""M3: photometric stereo on REAL co-registered NAC images, scored against the NAC DTM.

  python scripts/run_real.py data/processed/site1.npz

Input: the .npz written by scripts/prepare_site.py.
Light per image: incidence = mean of its incidence band over the window (TODO: per-pixel —
see docs/PLAN.md M3 stretch goal), azimuth from --azimuths given to prepare_site.py.
Optional Lommel-Seeliger correction (divide by mu0 / (mu0 + mu) then multiply by mu0) using the
incidence/emission bands, to make the data closer to Lambertian before solving.
"""
import argparse, json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from moonsfs import io, geometry, photometric_stereo, integrate, craters, metrics, viz


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stack")
    ap.add_argument("--ls-correct", action="store_true", help="Lommel-Seeliger -> Lambert correction")
    ap.add_argument("--normalize", action="store_true",
                    help="scale each image by its 99th percentile (only if images are NOT calibrated I/F)")
    ap.add_argument("--shadow-thresh", type=float, default=None, help="default: 5th percentile of each image")
    ap.add_argument("--r-min", type=int, default=5); ap.add_argument("--r-max", type=int, default=60)
    ap.add_argument("--two-light", action="store_true", help="recover pixels lit in only 2 images (extension)")
    ap.add_argument("--out", default="results/real")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d = io.load_npz(a.stack)
    Z, px, I = d["Z"], float(d["px"]), d["images"].astype(float)
    inc, emi, az = d["incidence"], d["emission"], d["azimuth"]
    ok = np.isfinite(Z) & np.isfinite(I).all(0)
    lights_deg = [(float(np.nanmean(inc[k])), float(az[k])) for k in range(len(I))]
    Ls = np.array([geometry.sun_vector(i, z) for i, z in lights_deg])
    print("lights (incidence, azimuth):", lights_deg, " cond(L) =", round(photometric_stereo.lighting_conditioning(Ls), 2))
    if a.ls_correct:
        mu0, mu = np.cos(np.radians(inc)), np.cos(np.radians(emi))
        I = I * (mu0 + mu) / 2           # LS: I ~ mu0/(mu0+mu) -> Lambert-like ~ mu0
    I = np.where(np.isfinite(I), I, 0)
    if a.normalize:   # breaks the relative calibration between images -> biases the normals (a tilt)
        I = I / np.nanpercentile(I, 99, axis=(1, 2), keepdims=True)
    thr = a.shadow_thresh if a.shadow_thresh is not None else float(np.percentile(I, 5))
    n, alb, valid, _ = photometric_stereo.solve(I, Ls, shadow_thresh=thr, two_light=a.two_light)
    valid &= ok
    p, q = geometry.slopes_from_normals(n)
    p = integrate.fill_invalid(np.clip(p, -3, 3), valid); q = integrate.fill_invalid(np.clip(q, -3, 3), valid)
    Zr = integrate.poisson_dct(p, q, px)
    Zf = np.where(np.isfinite(Z), Z, np.nanmean(Z))
    truth_c = craters.detect(Zf, a.r_min, a.r_max)[0]
    found, _ = craters.detect(Zr, a.r_min, a.r_max)
    rep = dict(lights=lights_deg, valid_fraction=float(valid.mean()),
               normals_deg=metrics.normal_angle_error(n, geometry.normals(*geometry.gradients(Zf, px)), valid),
               heights=metrics.height_errors(Zr, Zf, ok), heights_scale_fitted=metrics.height_errors(Zr, Zf, ok, True),
               heights_detrended=metrics.height_errors(Zr, Zf, ok, detrend=True),
               craters_vs_dtm_detections=metrics.crater_scores(found, truth_c))
    print(json.dumps(rep, indent=2))
    viz.summary_figure(list(I), lights_deg, Zf, Zr, alb, found, truth_c, px, f"{a.out}/summary.png", "real NAC images")
    json.dump(rep, open(f"{a.out}/report.json", "w"), indent=2)


if __name__ == "__main__":
    main()
