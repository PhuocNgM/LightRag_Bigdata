"""LangGraph state definitions for the LightRAG financial agent."""

from typing import Any, List, Optional, TypedDict


class ProgressLog(TypedDict):
    timestamp: str
    step_name: str
    update_key: str
    value: Any


class AgentState(TypedDict):
    """State definition for the Financial Analysis Agent."""

    input: str
    news_stream: Optional[List[dict]]
    rag_context: Optional[str]
    report: Optional[str]
    reflection: Optional[str]
    progress: List[ProgressLog]
    ingest_status: Optional[str]
    ingested_count: Optional[int]
    temporal_filter: Optional[dict]
    ticker_filter: Optional[List[str]]
    candidate_doc_ids: Optional[List[str]]
    candidate_count: Optional[int]
    candidate_context: Optional[str]
    retrieval_debug: Optional[dict]
