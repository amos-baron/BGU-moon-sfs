"""Install moon-sfs after `git clone`: Python packages + the lunar data you choose.

Data is read straight from NASA's server as small windows (no multi-GB downloads), and cached in
data/raw/. Choose how much:

    python install.py                       # interactive menu
    python install.py minimal               # 1 sample (single photo): about 1 minute
    python install.py stereo                # 1 spot with all its 23 photos (photometric stereo): ~20 min
    python install.py full                  # everything: 8 single-photo + 2 many-photo samples, ~50 min
    python install.py custom --terrains olcott --examples 1
    python install.py custom --terrains 2 --examples aristarchus=3 olcott=1
    python install.py --list                # what exists and what is already installed

  --terrains   names, or a number N = the first N terrains (default: all)
  --examples   one number for every terrain, or name=number per terrain (default: 1)
  --no-pip     skip installing Python packages

Re-running is safe: finished samples are kept, interrupted ones resume.
Then:  python scripts/app.py
"""
import argparse
import importlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def pip_install():
    print("Installing Python packages (requirements.txt + this project)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", os.path.join(ROOT, "requirements.txt")])
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-e", ROOT])
    importlib.invalidate_caches()


def load_pool():
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from moonsfs import pool
    return pool


def parse_examples(values, terrains):
    """['3'] -> {t: 3 for all}; ['aristarchus=3', 'olcott=1'] -> per terrain."""
    if not values:
        return {t: 1 for t in terrains}
    if len(values) == 1 and "=" not in values[0]:
        return {t: int(values[0]) for t in terrains}
    out = {t: 0 for t in terrains}
    for v in values:
        name, n = v.split("=")
        if name not in out:
            raise SystemExit(f"--examples: '{name}' is not one of the chosen terrains {list(terrains)}")
        out[name] = int(n)
    return out


def parse_terrains(values, all_terrains):
    if not values:
        return list(all_terrains)
    if len(values) == 1 and values[0].isdigit():
        return list(all_terrains)[:int(values[0])]
    bad = [v for v in values if v not in all_terrains]
    if bad:
        raise SystemExit(f"unknown terrain(s) {bad}; choose from {list(all_terrains)}")
    return values


def ask(prompt, default):
    r = input(f"{prompt} [{default}]: ").strip()
    return r or default


def menu(pool):
    by = pool.samples_by_terrain()
    print("\nMoon shape from shading: which data?\n")
    print("  1) minimal  1 single-photo sample (Rolling terrain): about 1 minute")
    print(f"  2) full     all {sum(len(v) for v in by.values())} samples: "
          + ", ".join(f"{len(v)} {t}" for t, v in by.items()) + "  (~50 min, mostly the many-photo ones)")
    print("  4) custom   choose terrains and how many examples of each")
    choice = ask("\nChoice", "1")
    if choice == "1":
        return pool.select_samples("minimal")
    if choice == "2":
        return pool.select_samples("stereo")
    if choice == "3":
        return pool.select_samples("full")
    print()
    names = list(by)
    for k, t in enumerate(names, 1):
        print(f"  {k}) {t:<12} {pool.TERRAINS[t]}  [{len(by[t])} samples]")
    picked = ask("Which terrains? numbers separated by commas, or 'all'", "all")
    terrains = names if picked == "all" else [names[int(x) - 1] for x in picked.split(",")]
    counts = {}
    for t in terrains:
        counts[t] = int(ask(f"How many examples of {t}? (1-{len(by[t])})", "1"))
    return pool.select_samples("custom", terrains, counts)


def show_list(pool):
    for t, samples in pool.samples_by_terrain().items():
        print(f"\n{t}: {pool.TERRAINS[t]}")
        for s in samples:
            print(f"   [{'x' if pool.is_fetched(s, ROOT) else ' '}] {s['id']:<18} {s['title']}")
    print("\n[x] = installed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("preset", nargs="?", choices=["minimal", "stereo", "full", "custom"])
    ap.add_argument("--terrains", nargs="+")
    ap.add_argument("--examples", nargs="+")
    ap.add_argument("--no-pip", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    if not a.no_pip and not a.list:
        pip_install()
    pool = load_pool()
    if a.list:
        return show_list(pool)
    if a.preset is None:
        samples = menu(pool)
    elif a.preset == "custom":
        terrains = parse_terrains(a.terrains, pool.samples_by_terrain())
        samples = pool.select_samples("custom", terrains, parse_examples(a.examples, terrains))
    else:
        samples = pool.select_samples(a.preset)

    todo = [s for s in samples if not pool.is_fetched(s, ROOT) or pool.is_multi(s)]
    print(f"\n{len(samples)} sample(s) selected: " + ", ".join(s["id"] for s in samples))
    ok = True
    for k, s in enumerate(todo, 1):
        print(f"[{k}/{len(todo)}] {s['title']}")
        ok &= bool(pool.fetch(s, ROOT, log=print))
    print("\nAll done. Run:  python scripts/app.py" if ok else
          "\nSome downloads failed (network?). Run the same command again to resume.")


if __name__ == "__main__":
    main()
