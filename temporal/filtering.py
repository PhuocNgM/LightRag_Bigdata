"""Catalog filtering helpers for the LangGraph prefilter node."""

from __future__ import annotations

from typing import Any, Dict, List

from temporal.catalog import TemporalCatalog


def prefilter_candidates(
    temporal_filter: Dict[str, Any] | None,
    ticker_filter: List[str] | None,
    limit: int = 50,
) -> Dict[str, Any]:
    """Return candidate IDs and a compact context block for LightRAG."""

    catalog = TemporalCatalog()
    rows = catalog.filter_news(
        temporal_filter=temporal_filter,
        ticker_filter=ticker_filter,
        limit=limit,
    )
    return {
        "candidate_doc_ids": [row["news_id"] for row in rows],
        "candidate_count": len(rows),
        "candidate_context": catalog.build_candidate_context(rows),
    }
