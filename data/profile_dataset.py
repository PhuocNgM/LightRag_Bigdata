"""Quick dataset profiling utility for the financial news CSV or Parquet input."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from data.prepare_dataset import load_dataset


def profile_dataset(input_path: str) -> Dict[str, Any]:
    """Create a lightweight profile of the input dataset."""

    frame = load_dataset(Path(input_path))
    null_counts = frame.isna().sum().to_dict()
    return {
        "rows": int(len(frame)),
        "columns": list(frame.columns),
        "null_counts": {key: int(value) for key, value in null_counts.items()},
        "date_min": str(frame["Date"].min()) if "Date" in frame else None,
        "date_max": str(frame["Date"].max()) if "Date" in frame else None,
    }


def main() -> None:
    """CLI entrypoint for dataset profiling."""

    import argparse

    parser = argparse.ArgumentParser(description="Profile the financial news dataset.")
    parser.add_argument("--input", required=True, help="Input CSV or Parquet dataset path")
    args = parser.parse_args()
    print(json.dumps(profile_dataset(args.input), indent=2))


if __name__ == "__main__":
    main()
