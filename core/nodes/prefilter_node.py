"""Prefilter query candidates using the external temporal catalog."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from core.state import AgentState, ProgressLog
from temporal.filtering import prefilter_candidates


def prefilter_node(state: AgentState) -> Dict[str, Any]:
    """Use the temporal catalog for hard filtering before LightRAG retrieval."""

    temporal_filter = state.get("temporal_filter")
    ticker_filter = state.get("ticker_filter")
    if not temporal_filter and not ticker_filter:
        return {
            "candidate_doc_ids": [],
            "candidate_count": None,
            "candidate_context": None,
        }

    result = prefilter_candidates(
        temporal_filter=temporal_filter,
        ticker_filter=ticker_filter,
    )
    log_entry: ProgressLog = {
        "timestamp": datetime.now().isoformat(),
        "step_name": "prefilter_node",
        "update_key": "candidate_count",
        "value": result["candidate_count"],
    }
    result["progress"] = state.get("progress", []) + [log_entry]
    result["retrieval_debug"] = {
        "prefilter_applied": True,
        "candidate_count": result["candidate_count"],
        "temporal_filter": temporal_filter,
        "ticker_filter": ticker_filter,
    }
    return result
