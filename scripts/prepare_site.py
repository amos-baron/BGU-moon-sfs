"""M3 data preparation: put several NAC_PHO images and their DTM on ONE pixel grid.  (partly TODO)

  # 1) look at a raster to choose a window
  python scripts/prepare_site.py --preview data/raw/NAC_DTM_KINGEJECTA_E041N1229.TIF

  # 2) build the stack: DTM window + every image resampled onto it + per-pixel sun geometry
  python scripts/prepare_site.py --dtm data/raw/NAC_DTM_....TIF --window ROW COL H W \\
         --images data/raw/NAC_PHO_..._M1.IMG data/raw/NAC_PHO_..._M2.IMG data/raw/NAC_PHO_..._M3.IMG \\
         --azimuths 95 260 120 --out data/processed/site1.npz

Output .npz: Z (H,W) metres, px, images (K,H,W) reflectance, incidence (K,H,W) degrees,
emission (K,H,W), azimuth (K,) degrees clockwise from north.

TODO (M3) — things to check on the real files before trusting this script:
  * Band layout of NAC_PHO: README.TXT of the site says which band is reflectance/incidence/emission/phase.
  * Sun AZIMUTH is not a per-pixel band. Get it per image (SUB_SOLAR_AZIMUTH in the image label /
    LROC image search page for the source image ID) and pass with --azimuths.
    Watch the convention: we need degrees clockwise from north at the site.
  * Very large files: always read a WINDOW (this script never loads a whole image).
"""
import argparse, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from moonsfs import io


def preview(path, out="results/preview.png", max_side=1500):
    import rasterio, matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    with rasterio.open(path) as src:
        f = max(1, int(np.ceil(max(src.height, src.width) / max_side)))
        a = src.read(1, out_shape=(src.height // f, src.width // f)).astype(float)
        print(f"{path}\n  size {src.height} x {src.width}, bands {src.count}, pixel {abs(src.transform.a):.2f} m, "
              f"crs {src.crs}, nodata {src.nodata}")
    a[a < -1e30] = np.nan
    plt.figure(figsize=(10, 10 * a.shape[0] / a.shape[1]))
    plt.imshow(a, cmap="gray", extent=(0, a.shape[1] * f, a.shape[0] * f, 0))
    plt.colorbar(); plt.title(os.path.basename(path) + "  (axes = full-resolution pixel ROW/COL)")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=110, bbox_inches="tight"); print(f"  preview -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview")
    ap.add_argument("--dtm"); ap.add_argument("--window", type=int, nargs=4)
    ap.add_argument("--images", nargs="*", default=[])
    ap.add_argument("--azimuths", type=float, nargs="*", default=[])
    ap.add_argument("--band-reflectance", type=int, default=1)
    ap.add_argument("--band-incidence", type=int, default=2)
    ap.add_argument("--band-emission", type=int, default=3)
    ap.add_argument("--out", default="data/processed/site.npz")
    a = ap.parse_args()
    if a.preview:
        return preview(a.preview)
    assert a.dtm and a.window and a.images, "need --dtm, --window and --images"
    assert len(a.azimuths) == len(a.images), "one --azimuths value per image"
    Z, meta = io.read_raster(a.dtm, window=a.window)
    imgs, inc, emi = [], [], []
    for path in a.images:
        imgs.append(io.read_window_like(path, meta, band=a.band_reflectance))
        inc.append(io.read_window_like(path, meta, band=a.band_incidence))
        emi.append(io.read_window_like(path, meta, band=a.band_emission))
        print(f"  {os.path.basename(path)}: mean incidence {np.nanmean(inc[-1]):.1f} deg, "
              f"nodata {np.isnan(imgs[-1]).mean():.1%}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    io.save_npz(a.out, Z=Z, px=meta["px"], images=np.array(imgs), incidence=np.array(inc),
                emission=np.array(emi), azimuth=np.array(a.azimuths), sources=np.array(a.images))
    print(f"stack -> {a.out}")


if __name__ == "__main__":
    main()
