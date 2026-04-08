"""Prepare the raw financial news dataset into a normalized streaming-ready form."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import pandas as pd

from config.settings import settings
from data.schema import NormalizedNewsRecord, normalize_record

LOGGER = logging.getLogger(__name__)


def load_dataset(input_path: Path) -> pd.DataFrame:
    """Load CSV or Parquet input into a DataFrame."""

    suffix = input_path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(input_path)
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(input_path)
    raise ValueError(f"Unsupported input format: {input_path.suffix}")


def iter_normalized_records(
    frame: pd.DataFrame,
    source_dataset: str,
) -> Tuple[List[NormalizedNewsRecord], Dict[str, int]]:
    """Normalize raw rows and return records plus a lightweight quality report."""

    normalized: List[NormalizedNewsRecord] = []
    report = {
        "total_rows": 0,
        "dropped_rows": 0,
        "rows_with_full_article": 0,
        "rows_using_summaries": 0,
        "rows_using_title_fallback_only": 0,
    }

    for row in frame.to_dict(orient="records"):
        report["total_rows"] += 1
        record = normalize_record(row, source_dataset=source_dataset)
        if record is None:
            report["dropped_rows"] += 1
            LOGGER.warning("Dropped row during normalization: title=%s", row.get("Article_title"))
            continue

        if record.summary_source == "article":
            report["rows_with_full_article"] += 1
        elif record.summary_source == "title":
            report["rows_using_title_fallback_only"] += 1
        else:
            report["rows_using_summaries"] += 1

        normalized.append(record)

    return normalized, report


def write_jsonl(records: Iterable[NormalizedNewsRecord], output_path: Path) -> None:
    """Write normalized records to JSONL."""

    with output_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(record.to_json())
            handle.write("\n")


def write_parquet(rows: List[Dict[str, Any]], output_path: Path) -> None:
    """Write normalized rows to Parquet, preferring pyarrow for nested types."""

    parquet_rows = []
    for row in rows:
        normalized_row = dict(row)
        if not normalized_row.get("summaries"):
            normalized_row["summaries"] = None
        parquet_rows.append(normalized_row)

    try:
        import pyarrow as pa
        import pyarrow.parquet as pq

        table = pa.Table.from_pylist(parquet_rows)
        pq.write_table(table, output_path)
        return
    except Exception:
        pd.DataFrame(parquet_rows).to_parquet(output_path, index=False)


def prepare_dataset(
    input_path: str,
    output_dir: str | None = None,
    output_basename: str = "stock_news_normalized",
) -> Dict[str, Any]:
    """Prepare the dataset and write JSONL, Parquet, and a quality report."""

    input_file = Path(input_path)
    target_dir = Path(output_dir) if output_dir else settings.NORMALIZED_OUTPUT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    frame = load_dataset(input_file)
    records, report = iter_normalized_records(frame, source_dataset=input_file.name)
    normalized_rows = [record.to_dict() for record in records]

    ordered_frame = pd.DataFrame(normalized_rows)
    if not ordered_frame.empty:
        ordered_frame = ordered_frame.sort_values("published_at")
    jsonl_path = target_dir / f"{output_basename}.jsonl"
    parquet_path = target_dir / f"{output_basename}.parquet"
    report_path = target_dir / f"{output_basename}_quality_report.json"

    write_jsonl(records, jsonl_path)
    parquet_written = True
    try:
        write_parquet(ordered_frame.to_dict(orient="records"), parquet_path)
    except Exception:
        parquet_written = False
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    result = {
        "record_count": len(records),
        "jsonl_path": str(jsonl_path),
        "parquet_path": str(parquet_path) if parquet_written else None,
        "report_path": str(report_path),
        "quality_report": report,
    }
    LOGGER.info("Prepared dataset with %s records", len(records))
    return result


def main() -> None:
    """CLI entrypoint for local dataset preparation."""

    import argparse

    parser = argparse.ArgumentParser(description="Normalize the financial news dataset.")
    parser.add_argument("--input", required=True, help="Input CSV or Parquet dataset path")
    parser.add_argument("--output-dir", help="Directory for normalized outputs")
    parser.add_argument("--output-basename", default="stock_news_normalized")
    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL, logging.INFO))
    result = prepare_dataset(
        input_path=args.input,
        output_dir=args.output_dir,
        output_basename=args.output_basename,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
