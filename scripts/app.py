"""Moon shape-from-shading app.

Pick a photo from the pool. The app reconstructs the terrain from that one top-down photo and the
sun direction, then shows 6 fixed 3D views of each of:
  * Real            - NASA LROC elevation model (DTM)
  * Reconstruction  - ours, from the photo only
  * Difference      - ours minus NASA (same vertical scale)

Views are rendered once per photo and cached in results/app/<id>/, so there is no live 3D.

    python scripts/app.py                  # window
    python scripts/app.py --all            # no window: build every photo, print a score table
    python scripts/app.py --rebuild        # ignore the cache
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from moonsfs import pool, pipeline  # noqa: E402

OUT = os.path.join(ROOT, "results", "app")
MODES = [("real", "Real (NASA DTM)"), ("ours", "Reconstruction (ours)"), ("diff", "Difference (ours − NASA)")]


def build(sample, rebuild=False):
    """Return (out_dir, report), computing and caching the figures if needed."""
    out = os.path.join(OUT, sample["id"])
    rep_path = os.path.join(out, "report.json")
    if not rebuild and os.path.exists(rep_path) and os.path.exists(os.path.join(out, "diff_5.png")):
        with open(rep_path) as f:
            rep = json.load(f)
        if rep.get("version") == pipeline.VERSION:
            return out, rep
    return out, pipeline.run_sample(sample, pool.load(sample, ROOT), out)


def run_all(rebuild):
    samples = pool.available(ROOT)
    print(f"{'photo':<34}{'corr':>7}{'shape':>7}{'RMSE m':>9}{'relief m':>10}")
    for s in samples:
        _, r = build(s, rebuild)
        print(f"{s['title']:<34}{r['corr_aligned']:>7.2f}{r['corr_shape']:>7.2f}{r['rmse_aligned_m']:>9.1f}{r['nasa_relief_std_m']:>10.1f}")


def run_gui(rebuild):
    import tkinter as tk
    samples = pool.available(ROOT)
    if not samples:
        sys.exit("No pool photos on disk. Download the files listed in docs/DATA_GUIDE.md into data/raw/.")

    root = tk.Tk()
    root.title("Moon shape from shading: NASA vs ours")
    left = tk.Frame(root, padx=8, pady=8)
    left.grid(row=0, column=0, sticky="ns")
    right = tk.Frame(root, padx=8, pady=8)
    right.grid(row=0, column=1, sticky="nsew")

    tk.Label(left, text="Photos", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    lb = tk.Listbox(left, height=len(samples), width=34, exportselection=False, font=("Segoe UI", 10))
    for s in samples:
        lb.insert("end", s["title"])
    lb.pack(anchor="w")
    photo_lbl = tk.Label(left)
    photo_lbl.pack(pady=(10, 4))
    info = tk.Label(left, justify="left", anchor="w", font=("Consolas", 9))
    info.pack(anchor="w")

    mode = tk.StringVar(value="real")
    bar = tk.Frame(right)
    bar.grid(row=0, column=0, columnspan=3, sticky="w")
    for key, text in MODES:
        tk.Radiobutton(bar, text=text, variable=mode, value=key, indicatoron=False, width=24, pady=4,
                       font=("Segoe UI", 10), command=lambda: show()).pack(side="left", padx=2)
    status = tk.Label(right, anchor="w", fg="gray30")
    status.grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 4))
    cells = [tk.Label(right, bd=1, relief="solid") for _ in range(6)]
    for k, c in enumerate(cells):
        c.grid(row=2 + k // 3, column=k % 3, padx=2, pady=2)

    state = dict(out=None, imgs={})

    def show():
        if not state["out"]:
            return
        imgs = [tk.PhotoImage(file=os.path.join(state["out"], f"{mode.get()}_{k}.png")) for k in range(6)]
        for c, im in zip(cells, imgs):
            c.configure(image=im)
        state["imgs"]["views"] = imgs                 # keep references alive

    def select(_event=None):
        sel = lb.curselection()
        if not sel:
            return
        s = samples[sel[0]]
        status.configure(text=f"Reconstructing '{s['title']}' (first time only, a few seconds)...")
        root.configure(cursor="watch"); root.update()
        out, r = build(s, rebuild)
        root.configure(cursor="")
        state["out"] = out
        state["imgs"]["photo"] = tk.PhotoImage(file=os.path.join(out, "photo.png"))
        photo_lbl.configure(image=state["imgs"]["photo"])
        info.configure(text=(
            f"{r['site']}\nwindow {r['window'][2] * r['px_m'] / 1000:.1f} km, {r['px_m']:.0f} m/pixel\n"
            f"sun {r['incidence_deg']:.1f}° from zenith, az {r['azimuth_deg']:.0f}°\n\n"
            f"NASA relief (std)     {r['nasa_relief_std_m']:6.1f} m\n"
            f"height correlation    {r['corr_aligned']:6.2f}\n"
            f"RMSE (plane-aligned)  {r['rmse_aligned_m']:6.1f} m\n"
            f"RMSE (raw)            {r['rmse_raw_m']:6.1f} m"))
        status.configure(text="Same vertical scale in all three modes (vertical exaggeration). "
                              "Difference: red = ours too high, blue = ours too low.")
        show()

    lb.bind("<<ListboxSelect>>", select)
    lb.selection_set(0)
    select()
    root.mainloop()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="no window: build every photo and print scores")
    ap.add_argument("--rebuild", action="store_true", help="recompute even if cached")
    a = ap.parse_args()
    run_all(a.rebuild) if a.all else run_gui(a.rebuild)
