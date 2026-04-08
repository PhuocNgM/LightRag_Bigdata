"""Reflection node for validating and refining financial analysis output."""

from datetime import datetime
import logging
from typing import Any, Dict

from core.state import AgentState, ProgressLog
from llm.llm_client import call_llm
from llm.prompts.financial_prompts import REFLECT_PROMPT_TEMPLATE

LOGGER = logging.getLogger(__name__)


def reflect_node(state: AgentState) -> Dict[str, Any]:
    """Validate the analyst report against the retrieved context."""

    query = state.get("input", "")
    report = state.get("report", "")
    rag_context = state.get("rag_context", "")
    progress_list = state.get("progress", [])
    precomputed_reflection = state.get("reflection")
    if precomputed_reflection:
        return {"reflection": precomputed_reflection}
    if not report:
        return {"reflection": "No report generated to validate."}

    progress_text = "\n".join([
        f"- {log.get('step_name')}: {log.get('update_key')} | {log.get('value')}"
        for log in progress_list
    ])

    prompt = REFLECT_PROMPT_TEMPLATE.format(
        query=query,
        context=rag_context,
        report=report,
        progress=progress_text,
        temporal_filter=state.get("temporal_filter"),
        ticker_filter=state.get("ticker_filter"),
        retrieval_debug=state.get("retrieval_debug"),
    )
    try:
        reflection = call_llm(prompt)
        LOGGER.debug("Generated refined response with %s chars", len(reflection))

        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "reflect_node",
            "update_key": "reflection",
            "value": reflection[:100] + "..." if len(reflection) > 100 else reflection,
        }

        return {
            "reflection": reflection,
            "progress": state.get("progress", []) + [log_entry],
        }

    except Exception as e:
        LOGGER.exception("Reflection step failed")
        return {"reflection": f"Error during validation: {e}"}
