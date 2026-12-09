"""Figures for the app: the input photo and fixed 3D views of a surface, saved as PNG files.
Plotting only, NOT course material. Views are rendered once and cached, so the app never has to
rotate a 3D model live (too slow on a laptop)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# (elevation, matplotlib azimuth, label). Plot axes: x = east, y = north, so azim -90 = from south.
VIEWS = [
    (30, -90, "from south"),
    (30, 0, "from east"),
    (30, 90, "from north"),
    (30, 180, "from west"),
    (20, -45, "low, from south-east"),
    (80, -90, "from above"),
]


def photo(I, incidence, azimuth, path, title=""):
    """Save the input photo (north up) with an arrow pointing towards the sun."""
    H, W = I.shape
    fig, ax = plt.subplots(figsize=(4.2, 4.4), dpi=80)
    ax.imshow(I, cmap="gray")
    a = np.radians(azimuth)
    L = 0.3 * min(H, W)
    ax.annotate("", xy=(W / 2 + L * np.sin(a), H / 2 - L * np.cos(a)), xytext=(W / 2, H / 2),
                arrowprops=dict(color="gold", width=3, headwidth=10))
    ax.text(W / 2 + 1.1 * L * np.sin(a), H / 2 - 1.1 * L * np.cos(a), "sun", color="gold",
            ha="center", va="center", fontsize=11, weight="bold")
    ax.set_title(title or f"sun: {incidence:.0f}° from zenith, azimuth {azimuth:.0f}°", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def surface_views(Z, px, prefix, zlim, cmap="terrain", clim=None, grid=110, box_z=0.45):
    """Save the six VIEWS of surface Z as <prefix>_0.png ... <prefix>_5.png and return the paths.
    zlim fixes the vertical axis so surfaces rendered with the same zlim compare directly.
    Colours = height (or difference), shaded by a fixed light from the north-west so the relief
    reads well. The same light is used for all surfaces, so the shading is comparable."""
    H, W = Z.shape
    stride = max(1, int(np.ceil(max(H, W) / grid)))
    Zs = Z[::stride, ::stride]
    rows, cols = np.mgrid[0:H:stride, 0:W:stride]
    X, Y = cols * px, -rows * px
    clim = clim or zlim
    exag = box_z * max(H, W) * px / (zlim[1] - zlim[0])      # vertical exaggeration of the box
    ls = matplotlib.colors.LightSource(azdeg=315, altdeg=45)
    colors = ls.shade(Zs, cmap=plt.get_cmap(cmap), vmin=clim[0], vmax=clim[1], blend_mode="soft",
                      vert_exag=exag, dx=px * stride, dy=px * stride)
    fig = plt.figure(figsize=(4.0, 3.3), dpi=90)
    ax = fig.add_subplot(projection="3d")
    ax.plot_surface(X, Y, Zs, facecolors=colors, linewidth=0, antialiased=False, shade=False,
                    rcount=Zs.shape[0], ccount=Zs.shape[1])
    ax.set_zlim(*zlim)
    ax.set_box_aspect((W, H, box_z * max(H, W)), zoom=1.3)
    ax.set_xticks([]); ax.set_yticks([])
    ax.zaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
    ax.tick_params(axis="z", labelsize=7)
    ax.set_zlabel("m", fontsize=8)
    paths = []
    for k, (elev, azim, label) in enumerate(VIEWS):
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(label, fontsize=9, pad=0)
        if elev > 60:                                    # z axis is edge-on from above: hide it
            ax.set_zticks([]); ax.set_zlabel("")         # (the top view is the last one)
        fig.subplots_adjust(left=0, right=0.92, bottom=0, top=0.95)
        paths.append(f"{prefix}_{k}.png")
        fig.savefig(paths[-1])
    plt.close(fig)
    return paths
