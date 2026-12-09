"""Image output for the app. Plotting only, NOT course material. The 3D view itself is drawn in
the browser (scripts/web/index.html, WebGL)."""
import matplotlib.image
import numpy as np


def photo_png(I, path):
    """Save a photo (north up) as an 8-bit grey PNG, contrast stretched to the 1-99 % range."""
    lo, hi = np.nanpercentile(I, [1, 99])
    g = np.clip((np.nan_to_num(I, nan=lo) - lo) / max(hi - lo, 1e-12), 0, 1)
    matplotlib.image.imsave(path, g, cmap="gray", vmin=0, vmax=1)
