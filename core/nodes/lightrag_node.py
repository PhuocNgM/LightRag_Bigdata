# core/nodes/lightrag_node.py

from typing import Dict, Any
from datetime import datetime
from core.state import AgentState, ProgressLog
from config.lightrag_conf import lightrag_config


def lightrag_node(state: AgentState) -> Dict[str, Any]:
    """
    Node thực hiện rag.query(mode="hybrid").
    Retrieves relevant context using LightRAG hybrid search.
    """
    query = state.get("input", "")
    
    if not query:
        print("LightRAG Node: No query provided.")
        return {"rag_context": ""}
    
    from memory.lightrag_manager import LightRAGManager
    
    try:
        rag_manager = LightRAGManager()
        
        results = rag_manager.query(
            query=query,
            mode=lightrag_config.QUERY_MODE,
            top_k=lightrag_config.TOP_K
        )
        
        rag_context = results if isinstance(results, str) else str(results)
        
        print(f"LightRAG Node: Retrieved context ({len(rag_context)} chars)")
        
        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "lightrag_node",
            "update_key": "rag_context",
            "value": f"retrieved_{len(rag_context)}_chars"
        }
        
        return {
            "rag_context": rag_context,
            "progress": state.get("progress", []) + [log_entry]
        }
        
    except Exception as e:
        print(f"LightRAG Node Error: {e}")
        return {"rag_context": f"Error retrieving context: {e}"}
