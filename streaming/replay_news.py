"""Replay normalized financial news into Kafka in chronological order."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

import pandas as pd

from config.settings import settings
from streaming.kafka_producer import build_kafka_producer, build_replay_payload
from streaming.kafka_topics import RAW_FINANCIAL_NEWS_TOPIC

LOGGER = logging.getLogger(__name__)


def iter_normalized_records(input_path: str) -> Tuple[Iterator[Dict[str, Any]], bool]:
    """Return an iterator of normalized records and whether they are pre-sorted."""

    path = Path(input_path)
    if path.suffix.lower() == ".jsonl":
        def _jsonl_iter() -> Iterator[Dict[str, Any]]:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        yield json.loads(line)

        return _jsonl_iter(), True
    if path.suffix.lower() in {".parquet", ".pq"}:
        rows = pd.read_parquet(path).to_dict(orient="records")
        return iter(rows), False
    raise ValueError(f"Unsupported replay input format: {path.suffix}")


def compute_replay_delay(
    current_row: Dict[str, Any],
    previous_row: Dict[str, Any] | None,
    messages_per_second: float | None,
    time_compression: float | None,
) -> float:
    """Compute an optional replay delay using fixed rate and/or compressed time."""

    delays: List[float] = []
    if messages_per_second and messages_per_second > 0:
        delays.append(1.0 / messages_per_second)

    if time_compression and time_compression > 0 and previous_row:
        current_ts = pd.to_datetime(current_row["published_at"], utc=True)
        previous_ts = pd.to_datetime(previous_row["published_at"], utc=True)
        delta = max(0.0, (current_ts - previous_ts).total_seconds())
        delays.append(delta / time_compression)

    return min(delays) if delays else 0.0


def load_quality_report_metadata(input_path: str) -> Optional[Dict[str, Any]]:
    """Load the sibling quality report when it exists."""

    path = Path(input_path)
    if path.suffix.lower() != ".jsonl":
        return None

    candidate = path.with_name(f"{path.stem}_quality_report.json")
    if not candidate.exists():
        return None

    try:
        return json.loads(candidate.read_text(encoding="utf-8"))
    except Exception:
        return None


def format_duration(seconds: float) -> str:
    """Format an estimated duration in a human-readable form."""

    if seconds < 60:
        return f"{seconds:.0f}s"
    if seconds < 3600:
        return f"{seconds / 60:.1f}m"
    if seconds < 86400:
        return f"{seconds / 3600:.1f}h"
    return f"{seconds / 86400:.1f}d"


def replay_news(
    input_path: str,
    topic: str = RAW_FINANCIAL_NEWS_TOPIC,
    bootstrap_servers: str | None = None,
    messages_per_second: float | None = None,
    time_compression: float | None = None,
    max_messages: int | None = None,
) -> int:
    """Replay normalized news records to Kafka."""

    record_iter, already_sorted = iter_normalized_records(input_path)
    if already_sorted:
        ordered: Iterable[Dict[str, Any]] = record_iter
    else:
        ordered = sorted(record_iter, key=lambda row: row["published_at"])

    producer = build_kafka_producer(bootstrap_servers)
    sent_count = 0
    previous_row: Dict[str, Any] | None = None
    progress_every = 1000
    quality_report = load_quality_report_metadata(input_path)
    total_rows = quality_report.get("total_rows") if quality_report else None

    LOGGER.info(
        "Starting replay from %s to topic %s at %s msg/s",
        input_path,
        topic,
        messages_per_second or "max",
    )
    if total_rows:
        if max_messages:
            estimated_rows = min(total_rows, max_messages)
        else:
            estimated_rows = total_rows
        LOGGER.info("Replay source reports %s total rows", estimated_rows)
        if messages_per_second and messages_per_second > 0:
            LOGGER.warning(
                "Estimated replay duration at %.2f msg/s: %s",
                messages_per_second,
                format_duration(estimated_rows / messages_per_second),
            )
        if not max_messages and estimated_rows > 100_000:
            LOGGER.warning(
                "No --max-messages set. For local demos, start with a bounded replay like --max-messages 1000 or 10000."
            )

    for row in ordered:
        if max_messages and sent_count >= max_messages:
            break

        payload = build_replay_payload(row)
        key = (row.get("tickers") or [row["news_id"]])[0]
        producer.send(topic, key=key, value=payload)
        sent_count += 1

        if sent_count % progress_every == 0:
            producer.flush()
            LOGGER.info(
                "Replay progress: sent=%s last_published_at=%s",
                sent_count,
                row.get("published_at"),
            )

        delay = compute_replay_delay(row, previous_row, messages_per_second, time_compression)
        if delay > 0:
            time.sleep(delay)
        previous_row = row

    producer.flush()
    LOGGER.info("Replayed %s messages to topic %s", sent_count, topic)
    return sent_count


def main() -> None:
    """CLI entrypoint for replaying normalized data into Kafka."""

    import argparse

    parser = argparse.ArgumentParser(description="Replay normalized financial news into Kafka.")
    parser.add_argument("--input", required=True, help="Normalized JSONL or Parquet input path")
    parser.add_argument("--topic", default=RAW_FINANCIAL_NEWS_TOPIC)
    parser.add_argument("--bootstrap-servers", default=settings.KAFKA_BOOTSTRAP_SERVERS)
    parser.add_argument("--messages-per-second", type=float)
    parser.add_argument("--time-compression", type=float)
    parser.add_argument("--max-messages", type=int)
    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL, logging.INFO))
    replay_news(
        input_path=args.input,
        topic=args.topic,
        bootstrap_servers=args.bootstrap_servers,
        messages_per_second=args.messages_per_second,
        time_compression=args.time_compression,
        max_messages=args.max_messages,
    )


if __name__ == "__main__":
    main()
