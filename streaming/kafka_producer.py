"""Kafka producer helpers for replaying normalized financial news."""

from __future__ import annotations

import json
from typing import Any, Dict

from kafka import KafkaProducer

from config.settings import settings


def build_kafka_producer(bootstrap_servers: str | None = None) -> KafkaProducer:
    """Build a JSON-capable Kafka producer."""

    return KafkaProducer(
        bootstrap_servers=bootstrap_servers or settings.KAFKA_BOOTSTRAP_SERVERS,
        key_serializer=lambda value: value.encode("utf-8"),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        linger_ms=50,
    )


def build_replay_payload(record: Dict[str, Any]) -> Dict[str, Any]:
    """Create the required raw Kafka payload shape from a normalized record."""

    return {
        "news_id": record["news_id"],
        "content": record["content_text"],
        "metadata": {
            "published_at": record["published_at"],
            "date": record["published_at"],
            "title": record["title"],
            "ticker": record.get("tickers", []),
            "url": record.get("url"),
            "publisher": record.get("publisher"),
            "author": record.get("author"),
            "summary_source": record.get("summary_source"),
            "source_dataset": record.get("source_dataset"),
            "event_type": record.get("event_type"),
            "sentiment_label": record.get("sentiment_label"),
            "sentiment_score": record.get("sentiment_score"),
        },
    }
