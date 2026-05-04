"""
Generate synthetic data matching Section 4.1 of the paper.

Gaussian : standard normal distribution  (mean=0, std=1)
Uniform  : values in [0, 30_000_000]

Usage:
    python generate_synthetic.py          # generate default sizes
    python generate_synthetic.py --small  # only small sizes (fast, for testing)
"""

import argparse
import json
import os
import random

OUT_DIR = os.path.join(os.path.dirname(__file__), "data", "synthetic")

# Sizes used in the paper (Table 4 / Table 5 selected rows)
SIZES_FULL = [
    1_000, 5_000, 10_000, 20_000, 50_000,
    100_000, 250_000, 500_000, 1_000_000,
]

# Reduced set for quick local testing (Python is ~50× slower than C)
SIZES_SMALL = [1_000, 5_000, 10_000, 20_000, 50_000, 100_000]

REPEATS = 3  # paper ran 3 arrays per size and averaged


def gen_uniform(size):
    return [random.uniform(0, 30_000_000) for _ in range(size)]


def gen_gaussian(size):
    return [random.gauss(0, 1) for _ in range(size)]


def save(arrays, path):
    with open(path, "w") as f:
        json.dump(arrays, f)
    print(f"  saved {len(arrays)} array(s) → {os.path.basename(path)}")


def main(small=False):
    os.makedirs(OUT_DIR, exist_ok=True)
    sizes = SIZES_SMALL if small else SIZES_FULL
    print(f"Generating synthetic data for sizes: {sizes}")

    for dist, gen_fn in [("uniform", gen_uniform), ("gaussian", gen_gaussian)]:
        for size in sizes:
            arrays = [gen_fn(size) for _ in range(REPEATS)]
            fname = f"{dist}_{size}.json"
            save(arrays, os.path.join(OUT_DIR, fname))

    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--small", action="store_true",
                        help="Generate only small sizes (faster for testing)")
    args = parser.parse_args()
    main(small=args.small)
