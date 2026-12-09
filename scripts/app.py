"""Moon shape-from-shading app.

Pick a sample from the pool. The app reconstructs the terrain from top-down photos and the sun
direction, then shows 6 fixed 3D views of each of:
  * Real            - NASA LROC elevation model (DTM)
  * Reconstruction  - ours
  * Difference      - ours minus NASA (same vertical scale)

Most samples have one photo (single-image shape from shading). Multi-photo samples (an LROC
photometric site) also offer "All photos": photometric stereo (course p.157). Switch with the
"1 photo / All photos" buttons.

Views are rendered once per sample and cached in results/app/<id>/, so there is no live 3D.

    python scripts/app.py                  # window
    python scripts/app.py --all            # no window: build every sample, print a score table
    python scripts/app.py --rebuild        # ignore the cache
    python scripts/app.py --only single    # list only single-photo samples (or: --only stereo)

Many-photo samples have a slider under the photo: it steps through all photos of the spot, ordered
by sun azimuth. In "1 photo" mode the reconstruction follows the slider (each photo is reconstructed
the first time it is shown, a few seconds, then cached).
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
# file prefix per (method, mode)
FILES = {("single", "real"): "real", ("single", "ours"): "ours", ("single", "diff"): "diff",
         ("ps", "real"): "real", ("ps", "ours"): "ps", ("ps", "diff"): "psdiff"}


def build(sample, rebuild=False):
    """Return (out_dir, report), computing and caching the figures if needed."""
    out = os.path.join(OUT, sample["id"])
    rep_path = os.path.join(out, "report.json")
    if not rebuild and os.path.exists(rep_path) and os.path.exists(os.path.join(out, "diff_5.png")):
        with open(rep_path) as f:
            rep = json.load(f)
        fresh = rep.get("version") == pipeline.VERSION
        if pool.is_multi(sample):                    # rebuild when more photos have been fetched
            fresh &= rep.get("n_cached") == pool.cached_photo_count(sample, ROOT)
        if fresh:
            return out, rep
    n_cached = pool.cached_photo_count(sample, ROOT) if pool.is_multi(sample) else None
    rep = pipeline.run_sample(sample, pool.load(sample, ROOT), out)
    if n_cached is not None:
        rep["n_cached"] = n_cached
        with open(os.path.join(out, "report.json"), "w") as f:
            json.dump(rep, f, indent=2)
    return out, rep


def installed(only=None):
    """Installed samples, optionally only "single" (one photo) or "stereo" (many photos)."""
    return [s for s in pool.available(ROOT)
            if only is None or pool.is_multi(s) == (only == "stereo")]


def run_all(rebuild, only=None):
    print(f"{'sample':<36}{'corr':>7}{'shape':>7}{'RMSE m':>9}{'relief m':>10}")
    for s in installed(only):
        _, r = build(s, rebuild)
        rows = [("1 photo", r)] + ([(f"{r['ps']['n_photos']} photos (PS)", r["ps"])] if "ps" in r else [])
        for name, x in rows:
            label = f"{s['title']} - {name}" if "ps" in r else s["title"]
            print(f"{label:<36}{x['corr_aligned']:>7.2f}{x['corr_shape']:>7.2f}{x['rmse_aligned_m']:>9.1f}{x['nasa_relief_std_m']:>10.1f}")


def _scores(x):
    return (f"  height correlation  {x['corr_aligned']:6.2f}\n"
            f"    shape only        {x['corr_shape']:6.2f}\n"
            f"  RMSE (aligned)      {x['rmse_aligned_m']:6.1f} m\n"
            f"  RMSE (raw)          {x['rmse_raw_m']:6.1f} m")


STATUS = ("Same vertical scale in all modes (vertical exaggeration). "
          "Difference: red = ours too high, blue = ours too low.")


def run_gui(rebuild, only=None):
    import tkinter as tk
    samples = installed(only)
    if not samples:
        kind = {"single": "single-photo ", "stereo": "many-photo "}.get(only, "")
        sys.exit(f"No {kind}samples installed yet. Run:  python install.py")
    missing = [s["title"] for s in pool.POOL if s not in pool.available(ROOT)]

    root = tk.Tk()
    root.title("Moon shape from shading: NASA vs ours")
    left = tk.Frame(root, padx=8, pady=8)
    left.grid(row=0, column=0, sticky="ns")
    right = tk.Frame(root, padx=8, pady=8)
    right.grid(row=0, column=1, sticky="nsew")

    tk.Label(left, text="Samples", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    lb = tk.Listbox(left, height=len(samples), width=36, exportselection=False, font=("Segoe UI", 10))
    for s in samples:
        lb.insert("end", s["title"])
    lb.pack(anchor="w")
    if missing:
        tk.Label(left, text=f"{len(missing)} more samples not installed\n(python install.py --list)",
                 fg="gray40", justify="left", font=("Segoe UI", 8)).pack(anchor="w")
    photo_lbl = tk.Label(left)
    photo_lbl.pack(pady=(10, 0))
    slider = tk.Scale(left, orient="horizontal", showvalue=False, length=300,
                      label="Photos of this spot (by sun azimuth)", command=lambda v: on_slide(int(v)))
    info = tk.Label(left, justify="left", anchor="w", font=("Consolas", 9))
    info.pack(anchor="w")

    mode, method = tk.StringVar(value="real"), tk.StringVar(value="single")
    bar = tk.Frame(right)
    bar.grid(row=0, column=0, columnspan=3, sticky="w")
    for key, text in MODES:
        tk.Radiobutton(bar, text=text, variable=mode, value=key, indicatoron=False, width=24, pady=4,
                       font=("Segoe UI", 10), command=lambda: show()).pack(side="left", padx=2)
    mbar = tk.Frame(right)
    mbar.grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))
    method_buttons = [tk.Radiobutton(mbar, text=t, variable=method, value=k, indicatoron=False, width=24, pady=2,
                                     font=("Segoe UI", 9), command=lambda: show())
                      for k, t in (("single", "1 photo (single-image SFS)"), ("ps", "All photos (photometric stereo)"))]
    status = tk.Label(right, anchor="w", fg="gray30")
    status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 4))
    cells = [tk.Label(right, bd=1, relief="solid") for _ in range(6)]
    for k, c in enumerate(cells):
        c.grid(row=3 + k // 3, column=k % 3, padx=2, pady=2)

    state = dict(out=None, rep=None, imgs={}, sample=None, data=None, job=None)

    def slider_prefix(k, kind):
        """Files of slider photo k in 1-photo mode ("ours"/"diff"), computing them if needed."""
        r = state["rep"]
        e = r["ps"]["slider"][k]
        if e["default"]:
            return kind, r                             # the sample's own 1-photo views
        rs = r.setdefault("slider_sfs", {})
        if str(k) not in rs or not os.path.exists(os.path.join(state["out"], f"s{k}_diff_5.png")):
            status.configure(text=f"Reconstructing from photo {k + 1} (first time only, a few seconds)...")
            root.configure(cursor="watch"); root.update()
            if state["data"] is None:
                state["data"] = pool.load(state["sample"], ROOT)
            rs[str(k)] = pipeline.slider_reconstruction(state["data"], r, k, state["out"])
            with open(os.path.join(state["out"], "report.json"), "w") as f:
                json.dump(r, f, indent=2)
            root.configure(cursor=""); status.configure(text=STATUS)
        return f"s{k}_{kind}", rs[str(k)]

    def show():
        if not state["out"]:
            return
        r = state["rep"]
        m = method.get() if "ps" in r else "single"
        prefix = FILES[(m, mode.get())]
        if "ps" in r:                                  # many photos: browse them with the slider
            k = slider.get()
            show_photo(k)
            single = r
            if m == "single":                          # the reconstruction follows the slider photo
                if mode.get() != "real":
                    prefix, single = slider_prefix(k, mode.get())
                elif not r["ps"]["slider"][k]["default"]:
                    single = r.get("slider_sfs", {}).get(str(k))
            info.configure(text=info_text(single, r["ps"]["slider"][k]))
        else:
            show_photo()
        imgs = [tk.PhotoImage(file=os.path.join(state["out"], f"{prefix}_{k}.png")) for k in range(6)]
        for c, im in zip(cells, imgs):
            c.configure(image=im)
        state["imgs"]["views"] = imgs                 # keep references alive

    def show_photo(k=None):
        """k = None: the single photo used for the 1-photo reconstruction; else slider photo k."""
        name = "photo.png" if k is None else f"slider_{k}.png"
        state["imgs"]["photo"] = tk.PhotoImage(file=os.path.join(state["out"], name))
        photo_lbl.configure(image=state["imgs"]["photo"])

    def on_slide(k):
        if not (state["rep"] and "ps" in state["rep"]):
            return
        show_photo(k)
        if state["job"]:                               # wait until the slider stops, then rebuild
            root.after_cancel(state["job"])
        state["job"] = root.after(400, show)

    def select(_event=None):
        sel = lb.curselection()
        if not sel:
            return
        s = samples[sel[0]]
        status.configure(text=f"Reconstructing '{s['title']}' (first time only, a few seconds)...")
        root.configure(cursor="watch"); root.update()
        out, r = build(s, rebuild)
        root.configure(cursor="")
        state.update(out=out, rep=r, sample=s, data=None)
        if "ps" in r:
            ks = [k for k, e in enumerate(r["ps"]["slider"]) if e["default"]]
            slider.configure(from_=0, to=len(r["ps"]["slider"]) - 1)
            slider.set(ks[0] if ks else 0)
            slider.pack(before=info, pady=(0, 6))
            for b in method_buttons:
                b.pack(side="left", padx=2)
        else:
            slider.pack_forget()
            for b in method_buttons:
                b.pack_forget()
            info.configure(text=info_text(r))
        status.configure(text=STATUS)
        show()

    def info_text(single, photo=None):
        """single = 1-photo scores (None: this photo not reconstructed yet); photo = slider entry."""
        r = state["rep"]
        inc, az = (photo["incidence"], photo["azimuth"]) if photo else (r["incidence_deg"], r["azimuth_deg"])
        text = (f"{r['site']}\nwindow {r['window'][2] * r['px_m'] / 1000:.1f} km, {r['px_m']:.0f} m/pixel\n"
                f"NASA relief (std) {r['nasa_relief_std_m']:.1f} m\n\n"
                f"1 photo (sun {inc:.0f}° from zenith, az {az:.0f}°)\n"
                + (_scores(single) if single else "  (choose 1 photo + Reconstruction to compute)"))
        if "ps" in r:
            s = state["sample"]
            total = len(pool.SOURCES[s["source"]]["photos"])
            part = f"\n  (fetched {r['n_cached']} of {total}; reselect to update)" if r.get("n_cached", total) < total else ""
            text += f"\n\nAll {r['ps']['n_photos']} photos (photometric stereo){part}\n" + _scores(r["ps"])
        return text

    lb.bind("<<ListboxSelect>>", select)
    lb.selection_set(0)
    select()
    root.mainloop()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="no window: build every sample and print scores")
    ap.add_argument("--rebuild", action="store_true", help="recompute even if cached")
    ap.add_argument("--only", choices=["single", "stereo"],
                    help="only single-photo samples, or only many-photo (photometric stereo) samples")
    a = ap.parse_args()
    if a.all:
        run_all(a.rebuild, a.only)
    else:
        run_gui(a.rebuild, a.only)
