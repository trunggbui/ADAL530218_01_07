"""
ASCII summary report — compare our benchmark vs paper, no matplotlib needed.

Usage:
    python show_results.py
    python show_results.py --dist gaussian   # only Gaussian table
    python show_results.py --dist uniform
    python show_results.py --special         # reverse + constant tables
"""

import argparse
import json
import os

from paper_results import (
    COLUMNS, TABLE4_GAUSSIAN, TABLE5_UNIFORM,
    TABLE7_REVERSE, TABLE8_CONSTANT,
)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")


def load(fname):
    path = os.path.join(RESULTS_DIR, fname)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        raw = json.load(f)
    return {int(k): v for k, v in raw.items()}


# ── Bar chart (ASCII) ─────────────────────────────────────────────────────────

BAR_CHARS = "█▉▊▋▌▍▎▏"
BAR_WIDTH  = 30


def _bar(val, max_val, width=BAR_WIDTH):
    if max_val == 0 or val == float("inf"):
        return " " * width
    frac = min(val / max_val, 1.0)
    full  = int(frac * width)
    part  = int((frac * width - full) * 8)
    bar   = "█" * full + (BAR_CHARS[7 - part] if part else "")
    return bar.ljust(width)


ALGO_COLORS = {
    "Quicksort":   "\033[91m",   # red
    "Mergesort":   "\033[94m",   # blue
    "Heapsort":    "\033[93m",   # yellow
    "Algorithm 1": "\033[92m",   # green
    "Algorithm 2": "\033[95m",   # magenta
    "Algorithm 3": "\033[1m",    # bold
}
RESET = "\033[0m"


# ── Main comparison table ─────────────────────────────────────────────────────

def print_table(title, our_data, paper_table, sizes=None):
    if not our_data:
        print(f"  [skip] no data for '{title}'")
        return

    if sizes is None:
        sizes = sorted(set(our_data) & set(paper_table))
    if not sizes:
        sizes = sorted(our_data)

    print(f"\n{'═'*90}")
    print(f"  {title}")
    print(f"{'═'*90}")
    print(f"  {'SIZE':>10}  {'ALGO':>14}  {'OURS (s)':>10}  {'PAPER (s)':>10}  {'RATIO':>7}  VISUAL")
    print(f"{'─'*90}")

    for size in sizes:
        row = our_data.get(size, {})
        prow = paper_table.get(size)
        # max for bar scaling: use paper values so bars are comparable
        max_t = max((prow[i] for i in range(len(COLUMNS)) if prow), default=1)
        max_t = max(max_t, max(row.values(), default=1))

        first = True
        for i, algo in enumerate(COLUMNS):
            our_t   = row.get(algo, float("inf"))
            paper_t = prow[i] if prow and i < len(prow) else None

            ratio_str = ""
            if paper_t and paper_t > 0 and our_t != float("inf"):
                r = our_t / paper_t
                ratio_str = f"{r:.1f}×"

            our_str   = f"{our_t:.6f}" if our_t != float("inf") else "  timeout"
            paper_str = f"{paper_t:.6f}" if paper_t else "   N/A   "

            color = ALGO_COLORS.get(algo, "")
            bar   = _bar(our_t, max_t)

            size_col = f"{size:>10,}" if first else " " * 10
            first = False

            print(f"  {size_col}  {color}{algo:>14}{RESET}  "
                  f"{our_str:>10}  {paper_str:>10}  {ratio_str:>7}  {color}{bar}{RESET}")

        print()


# ── Improvement summary ───────────────────────────────────────────────────────

def print_improvement_summary(our_gaussian, our_uniform):
    print(f"\n{'═'*70}")
    print("  KEY CLAIM: Algorithm 3 speedup over Mergesort")
    print("  (positive = Algorithm 3 is faster)")
    print(f"{'═'*70}")
    print(f"  {'SIZE':>10}  {'GAUSSIAN (ours)':>17}  {'GAUSSIAN (paper)':>17}  "
          f"{'UNIFORM (ours)':>16}  {'UNIFORM (paper)':>16}")
    print(f"{'─'*70}")

    sizes_g = sorted(our_gaussian or {})
    sizes_u = sorted(our_uniform or {})
    sizes = sorted(set(sizes_g) | set(sizes_u))

    for size in sizes:
        def improvement(data, table):
            if data is None:
                return None, None
            row = data.get(size, {})
            ms = row.get("Mergesort", 0)
            a3 = row.get("Algorithm 3", 0)
            our_pct = (ms - a3) / ms * 100 if ms > 0 and a3 != float("inf") else None
            prow = table.get(size)
            paper_pct = None
            if prow and len(prow) >= 6:
                pms, pa3 = prow[1], prow[5]
                paper_pct = (pms - pa3) / pms * 100 if pms > 0 else None
            return our_pct, paper_pct

        og, pg = improvement(our_gaussian, TABLE4_GAUSSIAN)
        ou, pu = improvement(our_uniform,  TABLE5_UNIFORM)

        def fmt(v):
            return f"{v:+.1f}%" if v is not None else "   N/A"

        match_g = "✓" if og is not None and pg is not None and og * pg > 0 else "~"
        match_u = "✓" if ou is not None and pu is not None and ou * pu > 0 else "~"

        print(f"  {size:>10,}  {fmt(og):>17}  {fmt(pg):>17}  "
              f"{fmt(ou):>16}  {fmt(pu):>16}  {match_g}{match_u}")

    print()
    print("  ✓ = same sign as paper (both positive or both negative)")
    print("  ~ = sign differs (likely due to Python overhead)")


# ── ASCII line chart ──────────────────────────────────────────────────────────

def ascii_line_chart(title, our_data, paper_table, algo_subset=None):
    if not our_data:
        return
    if algo_subset is None:
        algo_subset = ["Mergesort", "Algorithm 3"]

    sizes = sorted(our_data)
    print(f"\n  {title} — time (s) for selected algorithms")
    print(f"  {'SIZE':>10}  " + "  ".join(f"{a:>14}" for a in algo_subset))
    print(f"  {'─'*10}  " + "  ".join("─" * 14 for _ in algo_subset))

    for size in sizes:
        row = our_data[size]
        prow = paper_table.get(size)
        vals = []
        for i, algo in enumerate(COLUMNS):
            if algo not in algo_subset:
                continue
            our_t   = row.get(algo, float("inf"))
            paper_t = prow[i] if prow and i < len(prow) else None
            if our_t == float("inf"):
                vals.append("       timeout")
            elif paper_t:
                vals.append(f"{our_t:.4f} ({paper_t:.4f})")
            else:
                vals.append(f"{our_t:.6f}")
        print(f"  {size:>10,}  " + "  ".join(f"{v:>14}" for v in vals))

    print("  (format: ours (paper))")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist",    choices=["gaussian", "uniform", "both"], default="both")
    parser.add_argument("--special", action="store_true")
    args = parser.parse_args()

    gaussian = load("synthetic_gaussian.json")
    uniform  = load("synthetic_uniform.json")
    reverse  = load("special_reverse.json")
    constant = load("special_constant.json")

    show_all = not args.special

    if show_all and args.dist in ("gaussian", "both") and gaussian:
        print_table("GAUSSIAN DISTRIBUTION", gaussian, TABLE4_GAUSSIAN)
        ascii_line_chart("Gaussian", gaussian, TABLE4_GAUSSIAN)

    if show_all and args.dist in ("uniform", "both") and uniform:
        print_table("UNIFORM DISTRIBUTION", uniform, TABLE5_UNIFORM)
        ascii_line_chart("Uniform", uniform, TABLE5_UNIFORM)

    if show_all or (args.dist == "both" and (gaussian or uniform)):
        print_improvement_summary(gaussian, uniform)

    if args.special:
        if reverse:
            print_table("REVERSE ORDERED", reverse, TABLE7_REVERSE)
        if constant:
            print_table("CONSTANT ARRAYS", constant, TABLE8_CONSTANT)


if __name__ == "__main__":
    main()
