"""LLM analysis node for financial reasoning over retrieved context."""

from datetime import datetime
import logging
from typing import Any, Dict

from core.state import AgentState, ProgressLog
from llm.llm_client import call_llm
from llm.prompts.financial_prompts import ANALYST_PROMPT_TEMPLATE

LOGGER = logging.getLogger(__name__)


def analyst_node(state: AgentState) -> Dict[str, Any]:
    """Generate a financial analysis report from RAG context."""

    query = state.get("input", "")
    rag_context = state.get("rag_context", "")
    precomputed_report = state.get("report")
    if precomputed_report:
        return {"report": precomputed_report}
    if not rag_context:
        return {"report": "No context available for analysis."}

    prompt = ANALYST_PROMPT_TEMPLATE.format(
        query=query,
        context=rag_context,
        temporal_filter=state.get("temporal_filter"),
        ticker_filter=state.get("ticker_filter"),
        retrieval_debug=state.get("retrieval_debug"),
    )
    try:
        report = call_llm(prompt)
        LOGGER.debug("Generated analyst report with %s chars", len(report))

        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "analyst_node",
            "update_key": "report",
            "value": f"generated_{len(report)}_chars",
        }

        return {
            "report": report,
            "progress": state.get("progress", []) + [log_entry],
        }

    except Exception as e:
        LOGGER.exception("Analyst generation failed")
        return {"report": f"Error generating analysis: {e}"}
