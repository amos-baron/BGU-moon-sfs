"""Figures."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource


def hillshade(Z, px=1.0):
    return LightSource(azdeg=315, altdeg=45).hillshade(Z, dx=px, dy=px)


def summary_figure(images, lights_deg, Z_true, Z_rec, albedo, found, truth, px, path, title=""):
    """images: list of 2D arrays; lights_deg: list of (incidence, azimuth)."""
    K = len(images)
    fig = plt.figure(figsize=(4 * max(K, 4), 8.5))
    gs = fig.add_gridspec(2, max(K, 4))
    for k, (im, (i, a)) in enumerate(zip(images, lights_deg)):
        ax = fig.add_subplot(gs[0, k]); ax.imshow(im, cmap="gray"); ax.axis("off")
        ax.set_title(f"input {k + 1}: inc {i:.0f}°, az {a:.0f}°")
    vmin, vmax = np.nanpercentile(Z_true, [1, 99])
    zr = Z_rec - np.nanmean(Z_rec) + np.nanmean(Z_true)
    panels = [("ground truth Z [m]", Z_true, "viridis", (vmin, vmax)),
              ("recovered Z [m]", zr, "viridis", (vmin, vmax)),
              ("error [m]", zr - Z_true, "RdBu_r", None),
              ("albedo", albedo, "gray", None)]
    for j, (t, a, cm, lim) in enumerate(panels):
        ax = fig.add_subplot(gs[1, j])
        if lim is None and cm == "RdBu_r":
            m = np.nanpercentile(np.abs(a), 99); lim = (-m, m)
        im = ax.imshow(a, cmap=cm, vmin=None if lim is None else lim[0], vmax=None if lim is None else lim[1])
        ax.set_title(t); ax.axis("off"); plt.colorbar(im, ax=ax, fraction=0.046)
        if j == 1:
            for c in truth:
                ax.add_patch(plt.Circle((c["col"], c["row"]), c["r_px"], fill=False, ec="w", ls="--", lw=1))
            for f in found:
                ax.add_patch(plt.Circle((f["col"], f["row"]), f["r_px"], fill=False,
                                        ec="#3ee08a" if f.get("hit") else "#ff5a4e", lw=1.8))
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def surface_3d(Z, px, path, title="", stride=2):
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(projection="3d")
    H, W = Z.shape
    yy, xx = np.mgrid[0:H:stride, 0:W:stride]
    ax.plot_surface(xx * px, -yy * px, Z[::stride, ::stride], cmap="gray", linewidth=0, antialiased=True,
                    facecolors=plt.cm.gray(hillshade(Z, px)[::stride, ::stride]))
    ax.set_box_aspect((1, 1, 0.25)); ax.set_axis_off(); ax.set_title(title)
    fig.savefig(path, dpi=120, bbox_inches="tight"); plt.close(fig)
