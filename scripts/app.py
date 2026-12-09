"""Moon shape-from-shading app (opens in your web browser).

The page lists the samples installed in data/raw/ (single-photo, or many-photo = also photometric
stereo). Pick one: the app reconstructs the terrain from the top-down photo(s) and the sun direction
and shows one 3D view, turned with sliders (or by dragging), of
  * Real            - NASA LROC elevation model (DTM)
  * Reconstruction  - ours
  * Difference      - ours minus NASA (same vertical scale)
A reconstruction is computed once (loading screen) and saved in results/app/<id>/; after that it is
loaded from disk. The 3D view is drawn by the browser's graphics chip (WebGL) and only when a slider
moves, so it needs very little computing power.

Many-photo samples also have "1 photo / All photos" buttons and a photo slider (all photos of the
spot, ordered by sun azimuth). In "1 photo" mode the reconstruction follows the slider.

    python scripts/app.py                  # starts a local server and opens the browser
    python scripts/app.py --only stereo    # list only many-photo samples (or: --only single)
    python scripts/app.py --all            # no window: build every sample, print a score table
    python scripts/app.py --rebuild        # ignore the cache

Server and page: NOT course material (plumbing). The reconstruction itself is in src/moonsfs/.
"""
import argparse
import base64
import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from moonsfs import pool, pipeline  # noqa: E402

OUT = os.path.join(ROOT, "results", "app")
PAGE = os.path.join(ROOT, "scripts", "web", "index.html")
MAX_MESH = 200                     # the 3D view gets at most 200 x 200 points (fast on any laptop)


def out_dir(sample):
    return os.path.join(OUT, sample["id"])


def cached_report(sample):
    """The saved report if the saved reconstruction is up to date, else None."""
    path = os.path.join(out_dir(sample), "report.json")
    if not (os.path.exists(path) and os.path.exists(os.path.join(out_dir(sample), "recon.npz"))):
        return None
    with open(path) as f:
        rep = json.load(f)
    if rep.get("version") != pipeline.VERSION:
        return None
    if pool.is_multi(sample) and rep.get("n_cached") != pool.cached_photo_count(sample, ROOT):
        return None                                  # more photos fetched since: rebuild
    return rep


def build(sample, rebuild=False):
    """Return the report, reconstructing and saving it first if needed."""
    rep = None if rebuild else cached_report(sample)
    if rep is None:
        rep = pipeline.run_sample(sample, pool.load(sample, ROOT), out_dir(sample))
        if pool.is_multi(sample):
            rep["n_cached"] = pool.cached_photo_count(sample, ROOT)
            save_report(sample, rep)
    return rep


def save_report(sample, rep):
    with open(os.path.join(out_dir(sample), "report.json"), "w") as f:
        json.dump(rep, f, indent=2)


def installed(only=None):
    """Installed samples, optionally only "single" (one photo) or "stereo" (many photos)."""
    return [s for s in pool.available(ROOT) if only is None or pool.is_multi(s) == (only == "stereo")]


def mesh(Z, px):
    """Surface for the browser: subsampled to at most MAX_MESH points a side, float32 as base64."""
    step = max(1, int(np.ceil(max(Z.shape) / MAX_MESH)))
    Zs = np.ascontiguousarray(Z[::step, ::step], dtype="<f4")
    return dict(rows=Zs.shape[0], cols=Zs.shape[1], px=px * step,
                data=base64.b64encode(Zs.tobytes()).decode("ascii"))


class App:
    """What the web page asks for. One lock per sample, so a reconstruction never runs twice."""

    def __init__(self, only=None, rebuild=False):
        self.samples = {s["id"]: s for s in installed(only)}
        self.rebuild = rebuild                       # --rebuild: each sample once per session
        self.rebuilt = set()
        self.locks = {k: threading.Lock() for k in self.samples}
        self.data = {}                               # loaded pool data, for photo reconstructions

    def list(self):
        names = {t: d.split(":")[0] for t, d in pool.TERRAINS.items()}
        out = []
        for s in self.samples.values():
            multi = pool.is_multi(s)
            out.append(dict(id=s["id"], title=s["title"], group=names[pool.terrain(s)],
                            kind="stereo" if multi else "single",
                            photos=pool.cached_photo_count(s, ROOT) if multi else 1,
                            computed=cached_report(s) is not None and (not self.rebuild or s["id"] in self.rebuilt)))
        missing = len(pool.POOL) - len(pool.available(ROOT))
        return dict(samples=out, not_installed=missing)

    def report(self, sid):
        s = self.samples[sid]
        with self.locks[sid]:
            rep = build(s, self.rebuild and sid not in self.rebuilt)
            self.rebuilt.add(sid)
        return rep

    def surface(self, sid, name):
        """name: real, ours, diff, ps, psdiff, or photo<k>_ours / photo<k>_diff."""
        s = self.samples[sid]
        rep = self.report(sid)
        if name.startswith("photo"):
            k, kind = name[5:].split("_")
            path = os.path.join(out_dir(s), f"photo{int(k)}.npz")
        else:
            kind, path = name, os.path.join(out_dir(s), "recon.npz")
        with np.load(path) as f:
            return mesh(f[kind], rep["px_m"])

    def photo_scores(self, sid, k):
        """Scores of single-image SFS from photo k, computing (and saving) it the first time."""
        s = self.samples[sid]
        with self.locks[sid]:
            rep = build(s)
            key = str(k)
            have = rep.setdefault("photo_scores", {})
            if key not in have or not os.path.exists(os.path.join(out_dir(s), f"photo{k}.npz")):
                if sid not in self.data:
                    self.data[sid] = pool.load(s, ROOT)
                have[key] = pipeline.photo_reconstruction(self.data[sid], rep, k, out_dir(s))
                save_report(s, rep)
            return have[key]


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):               # quiet console
            pass

        def send(self, body, ctype, code=200):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def json(self, obj, code=200):
            self.send(json.dumps(obj).encode(), "application/json", code)

        def do_GET(self):
            parts = [unquote(p) for p in self.path.split("?")[0].strip("/").split("/")]
            try:
                if parts == [""]:
                    with open(PAGE, "rb") as f:
                        return self.send(f.read(), "text/html; charset=utf-8")
                if parts == ["api", "samples"]:
                    return self.json(app.list())
                if parts[:2] == ["api", "report"] and len(parts) == 3:
                    return self.json(app.report(parts[2]))
                if parts[:2] == ["api", "surface"] and len(parts) == 4:
                    return self.json(app.surface(parts[2], parts[3]))
                if parts[:2] == ["api", "photo-scores"] and len(parts) == 4:
                    return self.json(app.photo_scores(parts[2], int(parts[3])))
                if parts[0] == "photo" and len(parts) == 3 and parts[1] in app.samples:
                    name = os.path.basename(parts[2])
                    with open(os.path.join(out_dir(app.samples[parts[1]]), name), "rb") as f:
                        return self.send(f.read(), "image/png")
                self.json(dict(error="not found"), 404)
            except Exception as e:                    # shown in the page
                self.json(dict(error=f"{e.__class__.__name__}: {e}"), 500)

    return Handler


def run_server(only=None, rebuild=False, port=8765, open_browser=True):
    app = App(only, rebuild)
    if not app.samples:
        kind = {"single": "single-photo ", "stereo": "many-photo "}.get(only, "")
        sys.exit(f"No {kind}samples installed yet. Run:  python install.py")
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Moon SFS app: {url}   (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def run_all(rebuild, only=None):
    print(f"{'sample':<44}{'corr':>7}{'shape':>7}{'RMSE m':>9}{'relief m':>10}")
    for s in installed(only):
        r = build(s, rebuild)
        rows = [("1 photo", r)] + ([(f"{r['ps']['n_photos']} photos (PS)", r["ps"])] if "ps" in r else [])
        for name, x in rows:
            label = f"{s['title']} - {name}" if "ps" in r else s["title"]
            print(f"{label:<44}{x['corr_aligned']:>7.2f}{x['corr_shape']:>7.2f}{x['rmse_aligned_m']:>9.1f}{x['nasa_relief_std_m']:>10.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="no window: build every sample and print scores")
    ap.add_argument("--rebuild", action="store_true", help="recompute even if cached")
    ap.add_argument("--only", choices=["single", "stereo"],
                    help="only single-photo samples, or only many-photo (photometric stereo) samples")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true", help="don't open the browser")
    a = ap.parse_args()
    if a.all:
        run_all(a.rebuild, a.only)
    else:
        run_server(a.only, a.rebuild, a.port, not a.no_browser)
