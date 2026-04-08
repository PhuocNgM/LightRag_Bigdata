"""Parse temporal and ticker filters from the user query."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from core.state import AgentState, ProgressLog
from temporal.parser import parse_query


def temporal_parse_node(state: AgentState) -> Dict[str, Any]:
    """Extract temporal and ticker filters from the current query."""

    parsed = parse_query(state.get("input", ""))
    log_entry: ProgressLog = {
        "timestamp": datetime.now().isoformat(),
        "step_name": "temporal_parse_node",
        "update_key": "temporal_filter",
        "value": parsed.temporal_filter.to_dict() if parsed.temporal_filter else "none",
    }
    return {
        "temporal_filter": parsed.temporal_filter.to_dict() if parsed.temporal_filter else None,
        "ticker_filter": parsed.ticker_filter,
        "progress": state.get("progress", []) + [log_entry],
    }
