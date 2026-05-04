"""
Generate comparison charts from benchmark results.

Usage:
    python plot_results.py              # generate all charts
    python plot_results.py --show       # also open charts interactively

Requires: matplotlib
    pip install matplotlib
"""

import argparse
import json
import os

try:
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
except ImportError:
    print("matplotlib not installed. Run: pip install matplotlib")
    raise

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
CHARTS_DIR  = os.path.join(os.path.dirname(__file__), "results", "charts")

from paper_results import (
    COLUMNS, TABLE4_GAUSSIAN, TABLE5_UNIFORM,
    TABLE7_REVERSE, TABLE8_CONSTANT,
)

COLORS = {
    "Quicksort":   "#e41a1c",
    "Mergesort":   "#377eb8",
    "Heapsort":    "#ff7f00",
    "Algorithm 1": "#4daf4a",
    "Algorithm 2": "#984ea3",
    "Algorithm 3": "#000000",
}
LINESTYLES = {
    "Quicksort":   "--",
    "Mergesort":   "--",
    "Heapsort":    "--",
    "Algorithm 1": "-.",
    "Algorithm 2": "-.",
    "Algorithm 3": "-",
}


def _load_json(filename):
    path = os.path.join(RESULTS_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        raw = json.load(f)
    return {int(k): v for k, v in raw.items()}


def plot_synthetic(dist_name, our_data, paper_table, source_label="Our results", file_suffix="", show=False):
    if not our_data:
        print(f"  No data for {dist_name}")
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(f"Running time — {dist_name} distribution", fontsize=13)

    sizes_our   = sorted(our_data)
    sizes_paper = sorted(paper_table)

    for ax, (data, sizes, label) in zip(axes, [
        (our_data,    sizes_our,   source_label),
        (paper_table, sizes_paper, "Paper results (C, Intel i5)"),
    ]):
        for algo in COLUMNS:
            ys = [data[s].get(algo, data[s][algo]) if isinstance(data[s], dict)
                  else data[s][COLUMNS.index(algo)]
                  for s in sizes]
            ax.plot(sizes, ys,
                    label=algo,
                    color=COLORS[algo],
                    linestyle=LINESTYLES[algo],
                    linewidth=2,
                    marker="o", markersize=4)
        ax.set_title(label)
        ax.set_xlabel("Array size")
        ax.set_ylabel("Time (seconds)")
        ax.legend(fontsize=8)
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
        ax.xaxis.set_tick_params(rotation=30)
        ax.set_xticks(sizes)
        ax.grid(True, alpha=0.3)

    os.makedirs(CHARTS_DIR, exist_ok=True)
    # safe filename: strip special chars
    safe = dist_name.lower().replace(" ", "_").replace("—", "").replace("(", "").replace(")", "").strip("_")
    sfx  = f"_{file_suffix}" if file_suffix else ""
    fname = os.path.join(CHARTS_DIR, f"synthetic_{safe}{sfx}.png")
    plt.tight_layout()
    plt.savefig(fname, dpi=150)
    print(f"  Saved: {fname}")
    if show:
        plt.show()
    plt.close()

    # Ratio chart: ours / paper
    common = sorted(set(sizes_our) & set(sizes_paper))
    if len(common) >= 2:
        fig, ax = plt.subplots(figsize=(8, 4))
        for algo in ["Mergesort", "Algorithm 3"]:
            our_ys   = [our_data[s].get(algo, 0)  for s in common]
            paper_ys = [paper_table[s][COLUMNS.index(algo)] for s in common]
            ratios   = [o / p if p else 0 for o, p in zip(our_ys, paper_ys)]
            ax.plot(common, ratios, label=algo, color=COLORS[algo],
                    linestyle=LINESTYLES[algo], linewidth=2, marker="o")
        ax.set_title(f"Our / Paper time ratio ({dist_name})")
        ax.set_xlabel("Array size")
        ax.set_ylabel(f"Ratio ({source_label} / Paper)")
        # zoom y-axis to data range + small margin, keep reference lines
        all_r = [r for algo in ["Mergesort", "Algorithm 3"]
                 for r in [our_data[s].get(algo, 0) / paper_table[s][COLUMNS.index(algo)]
                            for s in common if paper_table[s][COLUMNS.index(algo)] > 0]]
        ymin = max(0, min(all_r) * 0.85)
        ymax = max(all_r) * 1.15
        ax.set_ylim(ymin, ymax)
        ax.axhline(1, color="gray", linestyle=":", linewidth=1, label="ratio=1 (same speed)")
        ax.legend(fontsize=8)
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
        ax.xaxis.set_tick_params(rotation=30)
        ax.set_xticks(common)
        ax.grid(True, alpha=0.3)
        fname2 = os.path.join(CHARTS_DIR, f"ratio_{safe}{sfx}.png")
        plt.tight_layout()
        plt.savefig(fname2, dpi=150)
        print(f"  Saved: {fname2}")
        if show:
            plt.show()
        plt.close()


def plot_improvement(our_gaussian, our_uniform, source_label="Our results", file_suffix="", show=False):
    """Bar chart: % improvement of Algorithm 3 over Mergesort."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Algorithm 3 speedup over Mergesort (%)", fontsize=13)

    for ax, (our_data, paper_table, label) in zip(axes, [
        (our_gaussian, TABLE4_GAUSSIAN, "Gaussian"),
        (our_uniform,  TABLE5_UNIFORM,  "Uniform"),
    ]):
        if not our_data:
            continue
        sizes = sorted(our_data)
        our_pcts   = []
        paper_pcts = []
        for s in sizes:
            ms = our_data[s].get("Mergesort", 0)
            a3 = our_data[s].get("Algorithm 3", 0)
            our_pcts.append((ms - a3) / ms * 100 if ms else 0)
            p = paper_table.get(s)
            if p:
                paper_pcts.append((p[1] - p[5]) / p[1] * 100)
            else:
                paper_pcts.append(None)

        x = range(len(sizes))
        w = 0.35
        ax.bar([xi - w/2 for xi in x], our_pcts, w, label=source_label, color="#4daf4a")
        pap = [v if v is not None else 0 for v in paper_pcts]
        ax.bar([xi + w/2 for xi in x], pap, w, label="Paper (C, Intel i5)", color="#377eb8")
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(list(x))
        ax.set_xticklabels([f"{s:,}" for s in sizes], rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("Speedup (%)")
        ax.set_title(label)
        ax.legend()
        ax.grid(True, alpha=0.3, axis="y")

    os.makedirs(CHARTS_DIR, exist_ok=True)
    sfx   = f"_{file_suffix}" if file_suffix else ""
    fname = os.path.join(CHARTS_DIR, f"improvement_vs_mergesort{sfx}.png")
    plt.tight_layout()
    plt.savefig(fname, dpi=150)
    print(f"  Saved: {fname}")
    if show:
        plt.show()
    plt.close()


def plot_special(case_name, data, source_label="Our results", file_suffix="", show=False):
    """Line chart for one special case — all 6 algorithms vs array size."""
    if not data:
        return
    os.makedirs(CHARTS_DIR, exist_ok=True)
    sizes = sorted(data)
    fig, ax = plt.subplots(figsize=(10, 5))
    for algo in COLUMNS:
        ys = []
        for s in sizes:
            v = data[s].get(algo)
            ys.append(v if v is not None else float("nan"))
        ax.plot(sizes, ys, label=algo, color=COLORS[algo],
                linestyle=LINESTYLES[algo], linewidth=2, marker="o", markersize=5)
    ax.set_title(f"Special case: {case_name} — {source_label}")
    ax.set_xlabel("Array size")
    ax.set_ylabel("Time (seconds)")
    ax.legend(fontsize=9)
    ax.set_xticks(sizes)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.xaxis.set_tick_params(rotation=30)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    safe = case_name.lower().replace(" ", "_").replace("+", "").replace("/", "")
    sfx  = f"_{file_suffix}" if file_suffix else ""
    fname = os.path.join(CHARTS_DIR, f"special_{safe}{sfx}.png")
    plt.savefig(fname, dpi=150)
    print(f"  Saved: {fname}")
    if show:
        plt.show()
    plt.close()


def _load_json_raw(filename):
    """Load JSON without converting keys to int (for real-data dicts keyed by name)."""
    path = os.path.join(RESULTS_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def plot_real(our_data, source_label="Python", show=False):
    """Bar chart of Algorithm 3 vs Mergesort improvement for each real dataset."""
    if not our_data:
        return
    os.makedirs(CHARTS_DIR, exist_ok=True)
    datasets = list(our_data.keys())
    improvements = []
    for ds in datasets:
        row = our_data[ds]
        ms = row.get("Mergesort")
        a3 = row.get("Algorithm 3")
        if ms and a3 and ms > 0:
            improvements.append((ms - a3) / ms * 100.0)
        else:
            improvements.append(0.0)

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(datasets, improvements, color="#4daf4a")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Algorithm 3 improvement over Mergesort (%)")
    ax.set_title(f"Real data — Algorithm 3 vs Mergesort ({source_label})")
    ax.tick_params(axis='x', rotation=20)
    for bar, val in zip(bars, improvements):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.1f}%", ha='center', va='bottom', fontsize=8)
    plt.tight_layout()
    fname = os.path.join(CHARTS_DIR, f"real_data_{source_label.lower()}.png")
    plt.savefig(fname, dpi=150)
    print(f"  Saved: {fname}")
    if show:
        plt.show()
    plt.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show",   action="store_true", help="Open charts interactively")
    parser.add_argument("--source", choices=["python", "c"], default="python",
                        help="Use Python or C benchmark results (default: python)")
    args = parser.parse_args()

    prefix = "c_" if args.source == "c" else ""
    label  = "C (M1 Pro)" if args.source == "c" else "Python"

    gaussian = _load_json(f"{prefix}synthetic_gaussian.json")
    uniform  = _load_json(f"{prefix}synthetic_uniform.json")
    real     = _load_json_raw(f"{prefix}real_data.json")

    special_cases = {
        "Reverse ordered":  _load_json(f"{prefix}special_reverse.json"),
        "Constant arrays":  _load_json(f"{prefix}special_constant.json"),
        "Sorted arrays":    _load_json(f"{prefix}special_sorted.json"),
        "Asc+Desc mix":     _load_json(f"{prefix}special_asc_desc.json"),
    }

    sfx = args.source
    src = f"Our results ({label})"

    if gaussian:
        plot_synthetic("Gaussian", gaussian, TABLE4_GAUSSIAN,
                       source_label=src, file_suffix=sfx, show=args.show)
    if uniform:
        plot_synthetic("Uniform",  uniform,  TABLE5_UNIFORM,
                       source_label=src, file_suffix=sfx, show=args.show)
    if gaussian or uniform:
        plot_improvement(gaussian, uniform,
                         source_label=src, file_suffix=sfx, show=args.show)
    if real:
        plot_real(real, source_label=label, show=args.show)
    for name, data in special_cases.items():
        if data:
            plot_special(name, data, source_label=src,
                         file_suffix=sfx, show=args.show)

    print("Done. Charts saved to benchmark/results/charts/")


if __name__ == "__main__":
    main()
