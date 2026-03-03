# core/nodes/ingest_node.py

from typing import Dict, Any
from datetime import datetime
from core.state import AgentState, ProgressLog


def ingest_node(state: AgentState) -> Dict[str, Any]:
    """
    Node nhận dữ liệu streaming và gọi rag.insert().
    Handles incremental updates from news streams or document uploads.
    """
    news_stream = state.get("news_stream", [])
    
    if not news_stream:
        print("Ingest Node: No new data to ingest.")
        return {"ingest_status": "no_data"}
    
    from memory.lightrag_manager import LightRAGManager
    
    try:
        rag_manager = LightRAGManager()
        
        ingested_count = 0
        for item in news_stream:
            content = item.get("content", "")
            metadata = item.get("metadata", {})
            
            if content:
                rag_manager.insert(content, metadata)
                ingested_count += 1
        
        print(f"Ingest Node: Successfully ingested {ingested_count} items.")
        
        log_entry: ProgressLog = {
            "timestamp": datetime.now().isoformat(),
            "step_name": "ingest_node",
            "update_key": "ingest_status",
            "value": f"ingested_{ingested_count}_items"
        }
        
        return {
            "ingest_status": "success",
            "ingested_count": ingested_count,
            "progress": state.get("progress", []) + [log_entry]
        }
        
    except Exception as e:
        print(f"Ingest Node Error: {e}")
        return {"ingest_status": f"error: {e}"}
