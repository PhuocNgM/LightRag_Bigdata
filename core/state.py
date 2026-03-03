# core/state.py

from typing import TypedDict, List, Any, Optional


class ProgressLog(TypedDict):
    timestamp: str
    step_name: str
    update_key: str
    value: Any


class AgentState(TypedDict):
    """
    State definition for the Financial Analysis Agent.
    Supports streaming news data and LightRAG context.
    """
    input: str
    
    news_stream: Optional[List[dict]]
    
    rag_context: Optional[str]
    
    report: Optional[str]
    
    reflection: Optional[str]
    
    progress: List[ProgressLog]
    
    ingest_status: Optional[str]
    ingested_count: Optional[int]
