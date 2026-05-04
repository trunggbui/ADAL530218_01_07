"""
Main benchmark runner.

Usage:
    python run_benchmark.py --synthetic          # only Gaussian/Uniform
    python run_benchmark.py --real               # only real datasets
    python run_benchmark.py --special            # reverse, constant, sorted
    python run_benchmark.py                      # all of the above
    python run_benchmark.py --synthetic --small  # fast mode (small sizes only)

Results are saved to benchmark/results/ as JSON, then a comparison table
is printed against the paper's reference numbers.

NOTE: Python is ~50-100x slower than C (the language used in the paper).
      Absolute times will differ, but the *ratios* between algorithms
      should be comparable.
"""

import argparse
import json
import os
import random
import signal
import time

from algorithms import ALGORITHMS


# ── Timeout helper (Unix only) ────────────────────────────────────────────────

class _Timeout(Exception):
    pass

def _timeout_handler(signum, frame):
    raise _Timeout()

def time_sort_with_timeout(fn, arr, timeout_sec=10):
    """Run fn(arr) with a wall-clock timeout. Returns (seconds, timed_out)."""
    a = arr[:]
    signal.signal(signal.SIGALRM, _timeout_handler)
    signal.alarm(timeout_sec)
    try:
        t0 = time.perf_counter()
        fn(a)
        elapsed = time.perf_counter() - t0
        signal.alarm(0)
        return elapsed, False
    except _Timeout:
        return float("inf"), True
from paper_results import (
    COLUMNS, TABLE4_GAUSSIAN, TABLE5_UNIFORM, TABLE7_REVERSE,
    TABLE8_CONSTANT, TABLE6_REAL,
)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
DATA_DIR    = os.path.join(os.path.dirname(__file__), "data")
SYNTH_DIR   = os.path.join(DATA_DIR, "synthetic")
REAL_DIR    = os.path.join(DATA_DIR, "real")

REPEATS = 3  # match paper: average over 3 arrays of same size


# ── Timing ───────────────────────────────────────────────────────────────────

def time_sort(fn, arr, timeout_sec=None):
    a = arr[:]
    t0 = time.perf_counter()
    fn(a)
    return time.perf_counter() - t0


def bench_array(arr, algos=None, timeout_sec=None):
    """Return {name: seconds} for one array. Skips algos that time out."""
    if algos is None:
        algos = ALGORITHMS
    result = {}
    for name, fn in algos.items():
        if timeout_sec:
            t, timed_out = time_sort_with_timeout(fn, arr, timeout_sec)
            if timed_out:
                print(f"\n    [{name}] timed out (>{timeout_sec}s) — skipped", end="")
                t = float("inf")
        else:
            t = time_sort(fn, arr)
        result[name] = t
    return result


def bench_arrays(arrays, algos=None, timeout_sec=None):
    """Average timing over a list of arrays of the same size."""
    results = {}
    for arr in arrays:
        for name, t in bench_array(arr, algos, timeout_sec).items():
            if t != float("inf"):
                results.setdefault(name, []).append(t)
    return {name: (sum(ts) / len(ts) if ts else float("inf"))
            for name, ts in results.items()}


# ── Pretty printing ───────────────────────────────────────────────────────────

def _pct(our, paper):
    if paper == 0:
        return "  N/A"
    return f"{(our / paper - 1) * 100:+.1f}%"


def print_comparison(title, our_results, paper_table, size_label="size"):
    """Print side-by-side comparison with paper results."""
    print(f"\n{'─'*80}")
    print(f"  {title}")
    print(f"{'─'*80}")
    header = f"{'':>12}  " + "  ".join(f"{c:>12}" for c in COLUMNS)
    print(header)
    print(f"{'─'*80}")

    for key in sorted(our_results):
        our_row = our_results[key]
        paper_row = paper_table.get(key)

        # Our times
        our_str  = "  ".join(f"{our_row.get(c, 0):>12.6f}" for c in COLUMNS)
        print(f"[Ours] {str(key):>8}  {our_str}")

        if paper_row:
            pap_str  = "  ".join(f"{paper_row[i]:>12.6f}" for i, c in enumerate(COLUMNS))
            print(f"[Paper]{str(key):>8}  {pap_str}")
            # ratio row
            ratio_str = "  ".join(
                f"{_pct(our_row.get(c, 0), paper_row[i]):>12}"
                for i, c in enumerate(COLUMNS)
            )
            print(f"[Ratio]{str(key):>8}  {ratio_str}")

        print()


def print_ratio_summary(our_results, paper_table, title):
    """Show improvement of Algo3 vs Mergesort (key claim from paper)."""
    print(f"\n  {title} — Algorithm 3 vs Mergesort improvement:")
    for key in sorted(our_results):
        row = our_results[key]
        a3 = row.get("Algorithm 3", 0)
        ms = row.get("Mergesort", 0)
        if ms > 0:
            pct = (ms - a3) / ms * 100
            paper_row = paper_table.get(key, [])
            paper_pct = ""
            if len(paper_row) >= 6:
                pms, pa3 = paper_row[1], paper_row[5]
                if pms > 0:
                    paper_pct = f"  (paper: {(pms - pa3)/pms*100:.1f}%)"
            print(f"    size {key:>10}: our={pct:+.1f}%{paper_pct}")


# ── Synthetic benchmark ───────────────────────────────────────────────────────

def run_synthetic(small=False):
    sizes_small  = [1_000, 5_000, 10_000, 20_000, 50_000, 100_000]
    sizes_full   = sizes_small + [250_000, 500_000, 1_000_000]
    sizes = sizes_small if small else sizes_full

    results_gaussian = {}
    results_uniform  = {}

    for size in sizes:
        # Load pre-generated files if available, otherwise generate on the fly
        g_path = os.path.join(SYNTH_DIR, f"gaussian_{size}.json")
        u_path = os.path.join(SYNTH_DIR, f"uniform_{size}.json")

        if os.path.exists(g_path):
            with open(g_path) as f:
                g_arrays = json.load(f)
        else:
            g_arrays = [[random.gauss(0, 1) for _ in range(size)] for _ in range(REPEATS)]

        if os.path.exists(u_path):
            with open(u_path) as f:
                u_arrays = json.load(f)
        else:
            u_arrays = [[random.uniform(0, 30_000_000) for _ in range(size)] for _ in range(REPEATS)]

        print(f"  Benchmarking size {size:>10,} …", end=" ", flush=True)
        results_gaussian[size] = bench_arrays(g_arrays[:REPEATS])
        results_uniform[size]  = bench_arrays(u_arrays[:REPEATS])
        print("done")

    # Save
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "synthetic_gaussian.json"), "w") as f:
        json.dump({str(k): v for k, v in results_gaussian.items()}, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "synthetic_uniform.json"), "w") as f:
        json.dump({str(k): v for k, v in results_uniform.items()}, f, indent=2)

    print_comparison("GAUSSIAN DISTRIBUTION", results_gaussian, TABLE4_GAUSSIAN)
    print_ratio_summary(results_gaussian, TABLE4_GAUSSIAN, "Gaussian")
    print_comparison("UNIFORM DISTRIBUTION", results_uniform, TABLE5_UNIFORM)
    print_ratio_summary(results_uniform, TABLE5_UNIFORM, "Uniform")

    return results_gaussian, results_uniform


# ── Special cases benchmark ───────────────────────────────────────────────────

def _reverse_array(size):
    return list(range(size, 0, -1))

def _constant_array(size):
    val = random.randint(1, 1_000_000)
    return [val] * size

def _sorted_array(size):
    return list(range(1, size + 1))


def run_special(small=False):
    sizes_small = [1_000, 5_000, 10_000, 20_000, 50_000, 100_000]
    sizes_full  = sizes_small + [250_000, 500_000]
    sizes = sizes_small if small else sizes_full

    results_reverse  = {}
    results_constant = {}
    results_sorted   = {}

    # Quicksort on constant/sorted arrays is O(n²) in pure Python →
    # skip it above 10k to avoid hanging for minutes.
    QS_SKIP_ABOVE = 10_000

    for size in sizes:
        print(f"  Special size {size:>10,} …", end=" ", flush=True)

        rev = [_reverse_array(size) for _ in range(REPEATS)]
        con = [_constant_array(size) for _ in range(REPEATS)]
        srt = [_sorted_array(size) for _ in range(REPEATS)]

        # Reverse: Quicksort is fine (pivot = mean handles this well)
        results_reverse[size] = bench_arrays(rev)

        # Constant / sorted: timeout Quicksort at larger sizes
        to = 15 if size <= QS_SKIP_ABOVE else None
        algos_safe = (ALGORITHMS if size <= QS_SKIP_ABOVE
                      else {k: v for k, v in ALGORITHMS.items() if k != "Quicksort"})
        results_constant[size] = bench_arrays(con, algos=algos_safe, timeout_sec=to)
        results_sorted[size]   = bench_arrays(srt, algos=algos_safe, timeout_sec=to)
        print("done")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "special_reverse.json"), "w") as f:
        json.dump({str(k): v for k, v in results_reverse.items()}, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "special_constant.json"), "w") as f:
        json.dump({str(k): v for k, v in results_constant.items()}, f, indent=2)
    with open(os.path.join(RESULTS_DIR, "special_sorted.json"), "w") as f:
        json.dump({str(k): v for k, v in results_sorted.items()}, f, indent=2)

    print_comparison("REVERSE ORDERED (descending)", results_reverse, TABLE7_REVERSE)
    print_comparison("CONSTANT ARRAYS", results_constant, TABLE8_CONSTANT)

    return results_reverse, results_constant, results_sorted


# ── Real data benchmark ───────────────────────────────────────────────────────

def _load_real():
    datasets = {}

    rcl_path = os.path.join(REAL_DIR, "RCL.json")
    if os.path.exists(rcl_path):
        with open(rcl_path) as f:
            rcl = json.load(f)
        for col, vals in rcl.items():
            if vals:
                datasets[("RCL", col)] = vals

    tc_path = os.path.join(REAL_DIR, "TC.json")
    if os.path.exists(tc_path):
        with open(tc_path) as f:
            tc = json.load(f)
        for region, vals in tc.items():
            if vals:
                datasets[("TC", f"LicenceNumber_{region}")] = vals

    nspl_path = os.path.join(REAL_DIR, "NSPL.json")
    if os.path.exists(nspl_path):
        with open(nspl_path) as f:
            nspl = json.load(f)
        if nspl.get("Longitude"):
            datasets[("NSPL", "Longitude")] = nspl["Longitude"]

    ccfd_path = os.path.join(REAL_DIR, "CCFD.json")
    if os.path.exists(ccfd_path):
        with open(ccfd_path) as f:
            ccfd = json.load(f)
        for col in ["V1", "V2", "V8"]:
            if ccfd.get(col):
                datasets[("CCFD", col)] = ccfd[col]

    return datasets


def run_real():
    datasets = _load_real()
    if not datasets:
        print("  No real datasets found. Run download_real_data.py first.")
        return {}

    results = {}
    for (ds, col), vals in datasets.items():
        print(f"  {ds:6s} / {col:30s}  ({len(vals):>8,} rows) …", end=" ", flush=True)
        t = bench_array(vals)
        results[(ds, col)] = t
        print(f"  Algo3={t['Algorithm 3']:.4f}s  Mergesort={t['Mergesort']:.4f}s")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    serializable = {f"{ds}::{col}": v for (ds, col), v in results.items()}
    with open(os.path.join(RESULTS_DIR, "real_data.json"), "w") as f:
        json.dump(serializable, f, indent=2)

    # Print comparison table
    print(f"\n{'─'*100}")
    print("  REAL DATA RESULTS")
    print(f"{'─'*100}")
    hdr = f"{'Dataset':>8} {'Column':>30}  " + "  ".join(f"{c:>12}" for c in COLUMNS)
    print(hdr)
    print(f"{'─'*100}")
    for (ds, col), row in results.items():
        our_str = "  ".join(f"{row.get(c, 0):>12.6f}" for c in COLUMNS)
        print(f"[Ours] {ds:>6} {col:>30}  {our_str}")
        key = (ds, col)
        paper_row = TABLE6_REAL.get(key)
        if paper_row:
            pap_str = "  ".join(f"{paper_row[i]:>12.6f}" for i, _ in enumerate(COLUMNS))
            print(f"[Paper]{ds:>6} {col:>30}  {pap_str}")
        print()

    return results


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--real",      action="store_true")
    parser.add_argument("--special",   action="store_true")
    parser.add_argument("--small",     action="store_true",
                        help="Use only small array sizes (faster for testing)")
    args = parser.parse_args()

    run_all = not (args.synthetic or args.real or args.special)

    if run_all or args.synthetic:
        print("\n" + "="*60)
        print("SYNTHETIC DATA (Gaussian + Uniform)")
        print("="*60)
        run_synthetic(small=args.small)

    if run_all or args.special:
        print("\n" + "="*60)
        print("SPECIAL CASES")
        print("="*60)
        run_special(small=args.small)

    if run_all or args.real:
        print("\n" + "="*60)
        print("REAL DATA")
        print("="*60)
        run_real()

    print("\n✓ Results saved to benchmark/results/")
    print("  Run plot_results.py to generate charts.")


if __name__ == "__main__":
    main()
