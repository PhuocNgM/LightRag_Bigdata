"""SQLite-backed temporal catalog for hard prefiltering before LightRAG retrieval."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.lightrag_conf import lightrag_config
from config.settings import settings


class TemporalCatalog:
    """Store and query normalized metadata keyed by `news_id`."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path or settings.TEMPORAL_CATALOG_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS news_catalog (
                    news_id TEXT PRIMARY KEY,
                    published_at TEXT NOT NULL,
                    title TEXT,
                    primary_ticker TEXT,
                    tickers_json TEXT,
                    publisher TEXT,
                    url TEXT,
                    sentiment_label TEXT,
                    sentiment_score REAL,
                    event_type TEXT,
                    content_text TEXT,
                    source_dataset TEXT,
                    lightrag_ingested INTEGER DEFAULT 0
                )
                """
            )
            connection.commit()

    def upsert_news_item(self, payload: Dict[str, Any]) -> None:
        """Insert or update a catalog row from a Kafka payload."""

        metadata = payload.get("metadata", {})
        tickers = metadata.get("ticker") or []
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO news_catalog (
                    news_id, published_at, title, primary_ticker, tickers_json, publisher,
                    url, sentiment_label, sentiment_score, event_type, content_text,
                    source_dataset, lightrag_ingested
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(
                    (SELECT lightrag_ingested FROM news_catalog WHERE news_id = ?), 0
                ))
                ON CONFLICT(news_id) DO UPDATE SET
                    published_at=excluded.published_at,
                    title=excluded.title,
                    primary_ticker=excluded.primary_ticker,
                    tickers_json=excluded.tickers_json,
                    publisher=excluded.publisher,
                    url=excluded.url,
                    sentiment_label=excluded.sentiment_label,
                    sentiment_score=excluded.sentiment_score,
                    event_type=excluded.event_type,
                    content_text=excluded.content_text,
                    source_dataset=excluded.source_dataset
                """,
                (
                    payload["news_id"],
                    metadata.get("published_at"),
                    metadata.get("title"),
                    tickers[0] if tickers else None,
                    json.dumps(tickers),
                    metadata.get("publisher"),
                    metadata.get("url"),
                    metadata.get("sentiment_label"),
                    metadata.get("sentiment_score"),
                    metadata.get("event_type"),
                    payload.get("content"),
                    metadata.get("source_dataset"),
                    payload["news_id"],
                ),
            )
            connection.commit()

    def is_ingested(self, news_id: str) -> bool:
        """Check whether a record has already been inserted into LightRAG."""

        with self._connect() as connection:
            row = connection.execute(
                "SELECT lightrag_ingested FROM news_catalog WHERE news_id = ?",
                (news_id,),
            ).fetchone()
        return bool(row and row[0])

    def mark_ingested(self, news_id: str) -> None:
        """Mark a record as already inserted into LightRAG."""

        with self._connect() as connection:
            connection.execute(
                "UPDATE news_catalog SET lightrag_ingested = 1 WHERE news_id = ?",
                (news_id,),
            )
            connection.commit()

    def filter_news(
        self,
        temporal_filter: Optional[Dict[str, Any]] = None,
        ticker_filter: Optional[List[str]] = None,
        event_type: Optional[str] = None,
        publisher: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Filter catalog records by time window and optional metadata."""

        query = """
            SELECT news_id, published_at, title, primary_ticker, tickers_json, publisher, url,
                   sentiment_label, sentiment_score, event_type, content_text, source_dataset
            FROM news_catalog
            WHERE 1 = 1
        """
        params: List[Any] = []

        if temporal_filter:
            if temporal_filter.get("start_date"):
                query += " AND substr(published_at, 1, 10) >= ?"
                params.append(temporal_filter["start_date"])
            if temporal_filter.get("end_date"):
                query += " AND substr(published_at, 1, 10) <= ?"
                params.append(temporal_filter["end_date"])

        if ticker_filter:
            ticker_clauses = []
            for ticker in ticker_filter:
                ticker_clauses.append("(primary_ticker = ? OR tickers_json LIKE ?)")
                params.extend([ticker, f'%"{ticker}"%'])
            query += " AND (" + " OR ".join(ticker_clauses) + ")"

        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)

        if publisher:
            query += " AND publisher = ?"
            params.append(publisher)

        query += " ORDER BY published_at DESC LIMIT ?"
        params.append(limit)

        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()

        results: List[Dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "news_id": row[0],
                    "published_at": row[1],
                    "title": row[2],
                    "primary_ticker": row[3],
                    "tickers": json.loads(row[4] or "[]"),
                    "publisher": row[5],
                    "url": row[6],
                    "sentiment_label": row[7],
                    "sentiment_score": row[8],
                    "event_type": row[9],
                    "content_text": row[10],
                    "source_dataset": row[11],
                }
            )
        return results

    def build_candidate_context(self, rows: List[Dict[str, Any]]) -> str:
        """Build a concise context block for the LightRAG query stage."""

        context_lines: List[str] = []
        for row in rows[: lightrag_config.MAX_CANDIDATE_SNIPPETS]:
            snippet = (row.get("content_text") or "")[: lightrag_config.MAX_CANDIDATE_SNIPPET_CHARS]
            context_lines.append(
                (
                    f"- [{row.get('published_at')}] {row.get('title')} "
                    f"(ticker={row.get('tickers')}, publisher={row.get('publisher')}, "
                    f"event={row.get('event_type')}, sentiment={row.get('sentiment_label')}, "
                    f"url={row.get('url')})\n  {snippet}"
                )
            )
        return "\n".join(context_lines)
