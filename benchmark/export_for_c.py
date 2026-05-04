"""
export_for_c.py — Convert JSON benchmark data to the binary format read by benchmark.c

Binary format (little-endian):
  [int32  n_arrays]
  [int32  size    ]
  [float64 * n_arrays * size]

Usage:
  python benchmark/export_for_c.py              # export all found files
  python benchmark/export_for_c.py --synthetic  # synthetic only
  python benchmark/export_for_c.py --real       # real only
"""

import json
import struct
import os
import argparse
import glob

BENCH_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR  = os.path.join(BENCH_DIR, "data")
SYN_DIR   = os.path.join(DATA_DIR, "synthetic")
REAL_DIR  = os.path.join(DATA_DIR, "real")
SYN_BIN   = os.path.join(DATA_DIR, "synthetic_bin")
REAL_BIN  = os.path.join(DATA_DIR, "real_bin")


def write_bin(path: str, arrays: list[list[float]]) -> None:
    n_arrays = len(arrays)
    size     = len(arrays[0])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<ii", n_arrays, size))
        for arr in arrays:
            f.write(struct.pack(f"<{size}d", *arr))
    print(f"  wrote {path}  ({n_arrays} arrays × {size} elements)")


def export_synthetic(dist: str) -> None:
    pattern = os.path.join(SYN_DIR, f"{dist}_*.json")
    for json_path in sorted(glob.glob(pattern)):
        with open(json_path) as f:
            data = json.load(f)
        # data is a list of arrays, or a dict {dist_size: [...]}
        if isinstance(data, list):
            arrays = data
        else:
            arrays = list(data.values())
        if not arrays:
            continue
        basename = os.path.splitext(os.path.basename(json_path))[0]  # e.g. gaussian_10000
        out_path = os.path.join(SYN_BIN, f"{basename}.bin")
        write_bin(out_path, arrays)


def export_real() -> None:
    # (json_file, json_key, output_binary_name)
    mappings = [
        ("TC.json",   "Wales",     "TC_Wales.bin"),
        ("TC.json",   "West",      "TC_West.bin"),
        ("TC.json",   "Midlands",  "TC_Midlands.bin"),
        ("NSPL.json", "Longitude", "NSPL_Longitude.bin"),
        ("CCFD.json", "V1",        "CCFD_V1.bin"),
        ("CCFD.json", "V2",        "CCFD_V2.bin"),
        ("CCFD.json", "V8",        "CCFD_V8.bin"),
    ]
    cache: dict[str, dict] = {}
    for json_file, key, fname in mappings:
        json_path = os.path.join(REAL_DIR, json_file)
        if not os.path.exists(json_path):
            print(f"  skipping {json_file} (not found)")
            continue
        if json_file not in cache:
            with open(json_path) as f:
                cache[json_file] = json.load(f)
        data = cache[json_file]
        if key not in data:
            print(f"  skipping {key} (key not in {json_file})")
            continue
        raw = data[key]
        arrays = raw if isinstance(raw[0], list) else [raw]
        write_bin(os.path.join(REAL_BIN, fname), arrays)


def main() -> None:
    ap = argparse.ArgumentParser(description="Export benchmark data to C binary format")
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--real",      action="store_true")
    args = ap.parse_args()

    if not args.synthetic and not args.real:
        args.synthetic = args.real = True

    if args.synthetic:
        print("Exporting synthetic data...")
        for dist in ("gaussian", "uniform"):
            export_synthetic(dist)

    if args.real:
        print("Exporting real data...")
        export_real()

    print("Done.")


if __name__ == "__main__":
    main()
