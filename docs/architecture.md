# Architecture

## Overview

The demo keeps the existing LangGraph + LightRAG structure and adds a streaming ingestion path plus an external temporal metadata catalog for hard filtering.

```text
Dataset
  -> Prepare Dataset
  -> Kafka(raw_financial_news)
  -> Spark Structured Streaming Enrichment
  -> Kafka(enriched_financial_news)
  -> RAG Consumer
  -> LightRAG
  -> SQLite Temporal Catalog
  -> LangGraph Query Flow
      temporal_parse
      -> prefilter
      -> lightrag
      -> analyst
      -> reflect
```

## Components

- `data/prepare_dataset.py`
  Normalizes the CSV or Parquet dataset into JSONL and Parquet outputs, creates stable `news_id` values, applies content fallback rules, and emits a quality report.
- `streaming/replay_news.py`
  Replays normalized records into Kafka in chronological order with fixed-rate or time-compressed controls.
- `spark_jobs/news_enrichment.py`
  Uses Spark Structured Streaming to enrich raw messages with cleaned tickers, event classification, and rule-based sentiment.
- `streaming/rag_consumer.py`
  Consumes enriched messages, updates the SQLite temporal catalog, and inserts new content into LightRAG through `LightRAGManager`.
- `temporal/catalog.py`
  Provides hard prefiltering by date and ticker because the current local LightRAG integration does not expose strict metadata filters.
- `core/graph.py`
  Extends the existing graph with `temporal_parse` and `prefilter` ahead of the existing LightRAG, analyst, and reflection stages.

## Retrieval Strategy

1. Parse time and ticker constraints from the query.
2. Filter the SQLite catalog by those constraints.
3. Build a compact candidate context block from the filtered records.
4. Send the original query plus detected constraints and candidate context to LightRAG.
5. Ask the analyst and reflection nodes to respect the detected temporal scope and mention limitations when the filtered evidence is sparse.
