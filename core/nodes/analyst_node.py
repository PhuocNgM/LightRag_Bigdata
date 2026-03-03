# core/nodes/analyst_node.py

from typing import Dict, Any
from datetime import datetime
from core.state import AgentState, ProgressLog
from llm.llm_client import call_llm
from llm.prompts.financial_prompts import ANALYST_PROMPT_TEMPLATE


def analyst_node(state: AgentState) -> Dict[str, Any]:
    """
    Node dùng LLM phân tích sâu từ kết quả RAG.
    Performs deep financial analysis using retrieved context.
    """
    query = state.get("input", "")
    rag_context = state.get("rag_context", "")
    
    if not rag_context:
        print("Analyst Node: No RAG context available for analysis.")
        return {"report": "No context available for analysis."}
    
    prompt = ANALYST_PROMPT_TEMPLATE.format(
        query=query,
        context=rag_context
    )
    
    print("Analyst Node: Generating financial analysis...")
    
    try:
        report = call_llm(prompt)
        
        print(f"Analyst Node: Generated report ({len(report)} chars)")
        
        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "analyst_node",
            "update_key": "report",
            "value": f"generated_{len(report)}_chars"
        }
        
        return {
            "report": report,
            "progress": state.get("progress", []) + [log_entry]
        }
        
    except Exception as e:
        print(f"Analyst Node Error: {e}")
        return {"report": f"Error generating analysis: {e}"}
