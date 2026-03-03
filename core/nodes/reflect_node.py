# core/nodes/reflect_node.py

from typing import Dict, Any
from datetime import datetime
from core.state import AgentState, ProgressLog
from llm.llm_client import call_llm
from llm.prompts.financial_prompts import REFLECT_PROMPT_TEMPLATE


def reflect_node(state: AgentState) -> Dict[str, Any]:
    """
    Node kiểm tra tính chính xác của báo cáo tài chính.
    Validates and refines the financial report for accuracy.
    """
    query = state.get("input", "")
    report = state.get("report", "")
    rag_context = state.get("rag_context", "")
    progress_list = state.get("progress", [])
    
    if not report:
        print("Reflect Node: No report to validate.")
        return {"reflection": "No report generated to validate."}
    
    progress_text = "\n".join([
        f"- {log.get('step_name')}: {log.get('update_key')} | {log.get('value')}"
        for log in progress_list
    ])
    
    prompt = REFLECT_PROMPT_TEMPLATE.format(
        query=query,
        context=rag_context,
        report=report,
        progress=progress_text
    )
    
    print("Reflect Node: Validating financial report...")
    
    try:
        reflection = call_llm(prompt)
        
        print(f"Reflect Node: Validation complete")
        
        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "reflect_node",
            "update_key": "reflection",
            "value": reflection[:100] + "..." if len(reflection) > 100 else reflection
        }
        
        return {
            "reflection": reflection,
            "progress": state.get("progress", []) + [log_entry]
        }
        
    except Exception as e:
        print(f"Reflect Node Error: {e}")
        return {"reflection": f"Error during validation: {e}"}
