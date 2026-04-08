"""Consume enriched Kafka messages, update the temporal catalog, and ingest into LightRAG."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

from kafka import KafkaConsumer, KafkaProducer

from config.settings import settings
from memory.lightrag_manager import LightRAGManager
from streaming.kafka_topics import ENRICHED_FINANCIAL_NEWS_TOPIC, RAG_READY_NEWS_TOPIC
from temporal.catalog import TemporalCatalog

LOGGER = logging.getLogger(__name__)


def build_consumer(topic: str, bootstrap_servers: str | None = None) -> KafkaConsumer:
    """Build the Kafka consumer for enriched messages."""

    return KafkaConsumer(
        topic,
        bootstrap_servers=bootstrap_servers or settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="lightrag-rag-consumer",
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )


def build_passthrough_producer(bootstrap_servers: str | None = None) -> KafkaProducer:
    """Build a producer for forwarding ingested records to the rag-ready topic."""

    return KafkaProducer(
        bootstrap_servers=bootstrap_servers or settings.KAFKA_BOOTSTRAP_SERVERS,
        key_serializer=lambda value: value.encode("utf-8"),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )


def process_enriched_message(
    message: Dict[str, Any],
    catalog: TemporalCatalog,
    rag_manager: Optional[LightRAGManager],
) -> bool:
    """Insert an enriched item into the catalog and optionally LightRAG."""

    news_id = message["news_id"]
    metadata = message.get("metadata", {})
    content = message.get("content", "")

    catalog.upsert_news_item(message)
    if catalog.is_ingested(news_id):
        return False

    if rag_manager is None:
        return True

    success = rag_manager.insert(content, metadata)
    if success:
        catalog.mark_ingested(news_id)
    return success


def consume_and_ingest(
    bootstrap_servers: str | None = None,
    source_topic: str = ENRICHED_FINANCIAL_NEWS_TOPIC,
    target_topic: str = RAG_READY_NEWS_TOPIC,
    max_messages: int | None = None,
) -> int:
    """Consume enriched news from Kafka and insert them into LightRAG."""

    catalog = TemporalCatalog()
    rag_manager: Optional[LightRAGManager]
    try:
        rag_manager = LightRAGManager()
    except Exception as exc:
        if not settings.ALLOW_CATALOG_ONLY_CONSUMER:
            raise RuntimeError(
                "Failed to initialize LightRAG for the consumer. "
                "Check OPENAI quota/credentials, MongoDB availability, embedding configuration, "
                f"and tokenizer asset/network access. Root cause: {exc!r}"
            ) from exc
        LOGGER.warning(
            "LightRAG initialization failed; continuing in catalog-only mode. Error: %s",
            exc,
        )
        rag_manager = None
    consumer = build_consumer(source_topic, bootstrap_servers)
    producer = build_passthrough_producer(bootstrap_servers)

    processed = 0
    for raw_message in consumer:
        payload = raw_message.value
        if process_enriched_message(payload, catalog, rag_manager):
            key = (payload.get("metadata", {}).get("ticker") or [payload["news_id"]])[0]
            producer.send(target_topic, key=key, value=payload)
            if rag_manager is None:
                catalog.mark_ingested(payload["news_id"])
        processed += 1
        if processed % 100 == 0:
            LOGGER.info(
                "Consumer progress: processed=%s mode=%s",
                processed,
                "catalog-only" if rag_manager is None else "lightrag",
            )
        if max_messages and processed >= max_messages:
            break

    producer.flush()
    consumer.close()
    LOGGER.info(
        "Consumer finished: processed=%s mode=%s",
        processed,
        "catalog-only" if rag_manager is None else "lightrag",
    )
    return processed


def main() -> None:
    """CLI entrypoint for the RAG-ready consumer."""

    import argparse

    parser = argparse.ArgumentParser(description="Consume enriched news and ingest into LightRAG.")
    parser.add_argument("--bootstrap-servers", default=settings.KAFKA_BOOTSTRAP_SERVERS)
    parser.add_argument("--source-topic", default=ENRICHED_FINANCIAL_NEWS_TOPIC)
    parser.add_argument("--target-topic", default=RAG_READY_NEWS_TOPIC)
    parser.add_argument("--max-messages", type=int)
    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL, logging.INFO))
    count = consume_and_ingest(
        bootstrap_servers=args.bootstrap_servers,
        source_topic=args.source_topic,
        target_topic=args.target_topic,
        max_messages=args.max_messages,
    )
    print(f"Processed {count} messages")


if __name__ == "__main__":
    main()
