"""Shared schemas and normalization helpers for financial news records."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import timezone
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

SUMMARY_FIELD_MAP = {
    "Textrank_summary": "textrank",
    "Lexrank_summary": "lexrank",
    "Lsa_summary": "lsa",
    "Luhn_summary": "luhn",
}
CONTENT_FALLBACK_ORDER = [
    ("Article", "article"),
    ("Textrank_summary", "textrank"),
    ("Lexrank_summary", "lexrank"),
    ("Lsa_summary", "lsa"),
    ("Luhn_summary", "luhn"),
    ("Article_title", "title"),
]
TICKER_SPLIT_PATTERN = re.compile(r"[\s,;/|]+")
TICKER_CLEAN_PATTERN = re.compile(r"[^A-Z0-9.\-]")


@dataclass
class NormalizedNewsRecord:
    """Normalized record persisted for replay, streaming, and catalog indexing."""

    news_id: str
    published_at: str
    title: str
    ticker_raw: str
    tickers: List[str]
    url: str
    publisher: str
    author: str
    article: Optional[str]
    summaries: Dict[str, str]
    content_text: str
    summary_source: str
    event_type: Optional[str]
    sentiment_label: Optional[str]
    sentiment_score: Optional[float]
    source_dataset: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert the dataclass to a plain dictionary."""

        return asdict(self)

    def to_json(self) -> str:
        """Serialize the record to compact JSON."""

        return json.dumps(self.to_dict(), ensure_ascii=False)


def _clean_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    return " ".join(text.split())


def normalize_tickers(raw_value: Any) -> List[str]:
    """Normalize ticker fields to a unique uppercase list."""

    raw_text = _clean_text(raw_value)
    if not raw_text:
        return []

    tickers: List[str] = []
    for token in TICKER_SPLIT_PATTERN.split(raw_text.replace(":", " ")):
        candidate = TICKER_CLEAN_PATTERN.sub("", token.upper())
        if candidate and candidate not in tickers:
            tickers.append(candidate)
    return tickers


def build_news_id(date_value: Any, title: Any, ticker: Any, url: Any) -> str:
    """Build a stable document identifier from key raw fields."""

    material = "||".join(
        [
            _clean_text(date_value),
            _clean_text(title),
            _clean_text(ticker),
            _clean_text(url),
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def parse_published_at(value: Any) -> Optional[str]:
    """Parse the source date into an ISO 8601 UTC timestamp."""

    raw = _clean_text(value)
    if not raw:
        return None

    timestamp = pd.to_datetime(raw, utc=True, errors="coerce")
    if pd.isna(timestamp):
        return None
    return timestamp.tz_convert(timezone.utc).isoformat().replace("+00:00", "Z")


def extract_summaries(row: Dict[str, Any]) -> Dict[str, str]:
    """Collect non-empty summary fields into a compact dictionary."""

    summaries: Dict[str, str] = {}
    for source_column, source_name in SUMMARY_FIELD_MAP.items():
        text = _clean_text(row.get(source_column))
        if text:
            summaries[source_name] = text
    return summaries


def resolve_content_text(row: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """Apply the required fallback order to find the content text."""

    for column_name, source_name in CONTENT_FALLBACK_ORDER:
        text = _clean_text(row.get(column_name))
        if text:
            return text, source_name
    return None, None


def normalize_record(row: Dict[str, Any], source_dataset: str) -> Optional[NormalizedNewsRecord]:
    """Normalize a raw row into the demo schema or return None when unusable."""

    published_at = parse_published_at(row.get("Date"))
    content_text, summary_source = resolve_content_text(row)
    if not published_at or not content_text or not summary_source:
        return None

    title = _clean_text(row.get("Article_title"))
    ticker_raw = _clean_text(row.get("Stock_symbol"))
    summaries = extract_summaries(row)
    article = _clean_text(row.get("Article")) or None

    return NormalizedNewsRecord(
        news_id=build_news_id(row.get("Date"), title, ticker_raw, row.get("Url")),
        published_at=published_at,
        title=title,
        ticker_raw=ticker_raw,
        tickers=normalize_tickers(ticker_raw),
        url=_clean_text(row.get("Url")),
        publisher=_clean_text(row.get("Publisher")),
        author=_clean_text(row.get("Author")),
        article=article,
        summaries=summaries,
        content_text=content_text,
        summary_source=summary_source,
        event_type=None,
        sentiment_label=None,
        sentiment_score=None,
        source_dataset=source_dataset,
    )
