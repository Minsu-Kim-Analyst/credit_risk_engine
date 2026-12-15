"""Conservative, read-only SBA source profiler. No row-level data are printed.

Usage: python src/sba_profiler.py --input data/raw/SBAnational.csv
"""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def profile(path: Path) -> dict:
    df = pd.read_csv(path, low_memory=False)
    rev = df["RevLineCr"].astype("string").str.strip().str.upper()
    return {
        "source_rows": int(len(df)),
        "source_columns": int(len(df.columns)),
        "columns_with_missing_values": {
            str(k): int(v) for k, v in df.isna().sum().items() if v > 0
        },
        "revolving_credit_values": {
            str(k): int(v) for k, v in rev.fillna("MISSING").value_counts().items()
        },
        "note": "Unrecognized codes require interpretation; they are not automatically corrupt.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw/SBAnational.csv")
    args = parser.parse_args()
    import json
    print(json.dumps(profile(args.input), indent=2))


if __name__ == "__main__":
    main()
