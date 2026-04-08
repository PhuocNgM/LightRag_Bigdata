"""LangGraph node that queries LightRAG with optional temporal candidate context."""

from datetime import datetime
import logging
from typing import Any, Dict

from core.state import AgentState, ProgressLog
from config.lightrag_conf import lightrag_config

LOGGER = logging.getLogger(__name__)


def lightrag_node(state: AgentState) -> Dict[str, Any]:
    """Retrieve RAG context, augmenting the prompt with temporal prefilter hints."""

    query = state.get("input", "")
    if not query:
        return {"rag_context": ""}

    from memory.lightrag_manager import LightRAGManager

    try:
        rag_manager = LightRAGManager()
        candidate_context = state.get("candidate_context")
        temporal_filter = state.get("temporal_filter") or {}
        ticker_filter = state.get("ticker_filter") or []
        candidate_count = state.get("candidate_count") or 0

        if candidate_count == 0 and (temporal_filter or ticker_filter):
            return {
                "rag_context": (
                    "No candidate documents matched the requested temporal or ticker filters."
                ),
                "retrieval_debug": {
                    "mode": "prefilter_only",
                    "candidate_count": 0,
                    "temporal_filter": temporal_filter,
                    "ticker_filter": ticker_filter,
                },
            }

        augmented_query = query
        if temporal_filter or ticker_filter or candidate_context:
            augmented_query = "\n\n".join(
                part
                for part in [
                    f"User query: {query}",
                    (
                        "Detected filters: "
                        f"temporal={temporal_filter or 'none'}; "
                        f"tickers={ticker_filter or 'none'}; "
                        f"candidate_count={candidate_count}"
                    ),
                    f"Candidate context:\n{candidate_context}" if candidate_context else "",
                ]
                if part
            )

        results = rag_manager.query(
            query=augmented_query,
            mode=lightrag_config.QUERY_MODE,
            top_k=lightrag_config.TOP_K,
        )
        rag_context = results if isinstance(results, str) else str(results)
        LOGGER.debug("Retrieved LightRAG context with %s chars", len(rag_context))

        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "lightrag_node",
            "update_key": "rag_context",
            "value": f"retrieved_{len(rag_context)}_chars",
        }

        return {
            "rag_context": rag_context,
            "retrieval_debug": {
                "mode": lightrag_config.QUERY_MODE,
                "candidate_count": candidate_count,
                "temporal_filter": temporal_filter,
                "ticker_filter": ticker_filter,
                "used_candidate_context": bool(candidate_context),
            },
            "progress": state.get("progress", []) + [log_entry],
        }

    except Exception as e:
        LOGGER.exception("LightRAG retrieval failed")
        return {
            "rag_context": "",
            "report": (
                "I could not access the LightRAG knowledge layer for this query. "
                f"Underlying error: {e}"
            ),
            "reflection": (
                "I could not retrieve supporting context from LightRAG, so I am not returning a synthesized financial summary. "
                f"Please fix the retrieval configuration and retry. Technical detail: {e}"
            ),
            "retrieval_debug": {
                "mode": "error",
                "error": str(e),
            },
        }
