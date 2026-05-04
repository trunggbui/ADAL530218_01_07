"""
Download and preprocess real datasets from Section 4.2 of the paper.

Datasets:
  [46] RCL  — Registered Common Land (data.gov.uk)
  [47] TC   — Traffic Commissioners licence records (data.gov.uk)
  [48] NSPL — National Statistics Postcode Lookup (geoportal.statistics.gov.uk)
  [49] CCFD — Credit Card Fraud Detection 2023 (Kaggle — manual download required)

Usage:
    python download_real_data.py            # download RCL, TC, NSPL automatically
    python download_real_data.py --all      # also checks for CCFD (manual)
    python download_real_data.py --check    # just verify what's already present
"""

import argparse
import csv
import io
import json
import os
import sys
import urllib.request
import zipfile

OUT_DIR = os.path.join(os.path.dirname(__file__), "data", "real")

# ── Direct download URLs ────────────────────────────────────────────────────

DATASETS = {
    # RCL: CSV from data.gov.uk  (accessed 2023-11-24 in paper)
    "RCL": {
        "url": "https://assets.publishing.service.gov.uk/media/63f84c84d3bf7f62e3a7e74d/CL_England_2022.csv",
        "filename": "RCL.csv",
        "columns": {
            "Easting_coordinate": int,
            "Northing_coordinate": int,
            "Registered_area": float,
        },
        "expected_rows": 7039,
    },
    # TC: three regional CSVs from data.gov.uk  (accessed 2023-11-25)
    "TC_Wales": {
        "url": "https://assets.publishing.service.gov.uk/media/651e5a4f6a6955001325b282/VOL0132WL.csv",
        "filename": "TC_Wales.csv",
        "columns": {"LicenceNumber": "strip_alpha"},
        "expected_rows": 11_913,
    },
    "TC_West": {
        "url": "https://assets.publishing.service.gov.uk/media/651e5a4f6a6955001325b280/VOL0132WE.csv",
        "filename": "TC_West.csv",
        "columns": {"LicenceNumber": "strip_alpha"},
        "expected_rows": 20_997,
    },
    "TC_Midlands": {
        "url": "https://assets.publishing.service.gov.uk/media/651e5a4f6a6955001325b27f/VOL0132WM.csv",
        "filename": "TC_Midlands.csv",
        "columns": {"LicenceNumber": "strip_alpha"},
        "expected_rows": 27_822,
    },
    # NSPL: postcode lookup ZIP from geoportal.statistics.gov.uk  (2023-02-13)
    "NSPL": {
        "url": "https://open-geography-portalx-ons.hub.arcgis.com/api/download/v1/items/9ac0331178b0435e839f62f41cc61c16/csv?redirect=true&layers=0",
        "filename": "NSPL.csv",
        "columns": {"long": float},   # column name is lowercase in NSPL
        "expected_rows": 464_797,
    },
}

# ── Helpers ─────────────────────────────────────────────────────────────────

def _download(url, dest_path, label):
    print(f"  Downloading {label} …", end=" ", flush=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest_path, "wb") as f:
            f.write(r.read())
        print("OK")
        return True
    except Exception as e:
        print(f"FAILED ({e})")
        return False


def _strip_alpha(s):
    """Remove leading non-digit characters from a licence string like 'OC123456'."""
    digits = "".join(c for c in s if c.isdigit())
    return int(digits) if digits else None


def _parse_csv(path, col_specs):
    """Return dict: col_name → list of numeric values."""
    result = {col: [] for col in col_specs}
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for col, typ in col_specs.items():
                val_str = row.get(col, "").strip()
                try:
                    if typ == int:
                        result[col].append(int(val_str))
                    elif typ == float:
                        result[col].append(float(val_str))
                    elif typ == "strip_alpha":
                        v = _strip_alpha(val_str)
                        if v is not None:
                            result[col].append(v)
                except (ValueError, KeyError):
                    pass
    return result


def _save_json(data, path):
    with open(path, "w") as f:
        json.dump(data, f)


# ── Per-dataset processors ───────────────────────────────────────────────────

def process_rcl():
    src = os.path.join(OUT_DIR, "RCL.csv")
    dst = os.path.join(OUT_DIR, "RCL.json")
    if not os.path.exists(src):
        print("  RCL.csv not found — trying download …")
        ok = _download(DATASETS["RCL"]["url"], src, "RCL")
        if not ok:
            _manual_instructions_rcl()
            return False
    cols = _parse_csv(src, DATASETS["RCL"]["columns"])
    _save_json(cols, dst)
    for c, v in cols.items():
        print(f"    {c}: {len(v)} rows")
    return True


def process_tc():
    dst = os.path.join(OUT_DIR, "TC.json")
    result = {}
    for key, region in [("TC_Wales", "Wales"), ("TC_West", "West"), ("TC_Midlands", "Midlands")]:
        src = os.path.join(OUT_DIR, DATASETS[key]["filename"])
        if not os.path.exists(src):
            ok = _download(DATASETS[key]["url"], src, f"TC {region}")
            if not ok:
                _manual_instructions_tc()
                return False
        cols = _parse_csv(src, DATASETS[key]["columns"])
        result[region] = cols.get("LicenceNumber", [])
        print(f"    TC {region}: {len(result[region])} rows")
    _save_json(result, dst)
    return True


def process_nspl():
    src = os.path.join(OUT_DIR, "NSPL.csv")
    dst = os.path.join(OUT_DIR, "NSPL.json")
    if not os.path.exists(src):
        print("  NSPL.csv not found — trying download …")
        ok = _download(DATASETS["NSPL"]["url"], src, "NSPL")
        if not ok:
            _manual_instructions_nspl()
            return False
    # Column name is 'long' in NSPL file
    cols = _parse_csv(src, {"long": float})
    data = {"Longitude": cols.get("long", [])}
    _save_json(data, dst)
    print(f"    Longitude: {len(data['Longitude'])} rows")
    return True


def process_ccfd():
    """CCFD requires Kaggle login — manual download only."""
    src = os.path.join(OUT_DIR, "creditcard_2023.csv")
    dst = os.path.join(OUT_DIR, "CCFD.json")
    if not os.path.exists(src):
        _manual_instructions_ccfd()
        return False
    cols = _parse_csv(src, {"V1": float, "V2": float, "V8": float})
    _save_json(cols, dst)
    for c, v in cols.items():
        print(f"    {c}: {len(v)} rows")
    return True


# ── Manual instructions ──────────────────────────────────────────────────────

def _manual_instructions_rcl():
    print("""
  ── RCL manual download ──────────────────────────────────────────
  1. Go to: https://www.data.gov.uk/dataset/05c61ecc-efa9-4b7f-8fe6-9911afb44e1a
  2. Download the CSV file
  3. Save as: benchmark/data/real/RCL.csv
  ─────────────────────────────────────────────────────────────────""")


def _manual_instructions_tc():
    print("""
  ── TC manual download ───────────────────────────────────────────
  1. Go to: https://www.data.gov.uk/dataset/2a67d1ee-8f1b-43a3-8bc6-e8772d162a3c
  2. Download CSV files for Wales, West of England, and Midlands
  3. Save as: benchmark/data/real/TC_Wales.csv, TC_West.csv, TC_Midlands.csv
  ─────────────────────────────────────────────────────────────────""")


def _manual_instructions_nspl():
    print("""
  ── NSPL manual download ─────────────────────────────────────────
  1. Go to: https://geoportal.statistics.gov.uk/datasets/9ac0331178b0435e839f62f41cc61c16
  2. Download the CSV file (~500k rows, column 'long' = Longitude)
  3. Save as: benchmark/data/real/NSPL.csv
  ─────────────────────────────────────────────────────────────────""")


def _manual_instructions_ccfd():
    print("""
  ── CCFD manual download (Kaggle login required) ─────────────────
  Option A — Kaggle CLI:
    pip install kaggle
    kaggle datasets download nelgiriyewithana/credit-card-fraud-detection-dataset-2023
    unzip credit-card-fraud-detection-dataset-2023.zip -d benchmark/data/real/
    mv benchmark/data/real/*.csv benchmark/data/real/creditcard_2023.csv

  Option B — Browser:
    1. Go to: https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023
    2. Sign in and download the CSV
    3. Save as: benchmark/data/real/creditcard_2023.csv
  ─────────────────────────────────────────────────────────────────""")


# ── Main ─────────────────────────────────────────────────────────────────────

def check_existing():
    files = {
        "RCL":  os.path.join(OUT_DIR, "RCL.json"),
        "TC":   os.path.join(OUT_DIR, "TC.json"),
        "NSPL": os.path.join(OUT_DIR, "NSPL.json"),
        "CCFD": os.path.join(OUT_DIR, "CCFD.json"),
    }
    print("Checking existing processed datasets:")
    for name, path in files.items():
        status = "✓ ready" if os.path.exists(path) else "✗ missing"
        print(f"  {name:6s}: {status}")


def main(include_ccfd=False, check_only=False):
    os.makedirs(OUT_DIR, exist_ok=True)

    if check_only:
        check_existing()
        return

    print("=== Processing RCL ===")
    process_rcl()

    print("\n=== Processing TC ===")
    process_tc()

    print("\n=== Processing NSPL ===")
    process_nspl()

    if include_ccfd:
        print("\n=== Processing CCFD ===")
        process_ccfd()
    else:
        print("\n=== CCFD: skipped (use --all to include, requires Kaggle login) ===")
        _manual_instructions_ccfd()

    print("\nDone. Run check with: python download_real_data.py --check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all",   action="store_true", help="Include CCFD (requires manual Kaggle download)")
    parser.add_argument("--check", action="store_true", help="Only check what is already downloaded")
    args = parser.parse_args()
    main(include_ccfd=args.all, check_only=args.check)
