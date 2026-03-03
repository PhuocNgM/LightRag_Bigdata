# core/graph.py

from langgraph.graph import StateGraph, END
from core.state import AgentState
from core.nodes import ingest_node, lightrag_node, analyst_node, reflect_node


def build_agent_graph() -> StateGraph:
    """
    Builds the LangGraph for the Financial Analysis Agent.
    
    Flow:
    1. ingest_node: Ingest streaming news data into LightRAG
    2. lightrag_node: Query LightRAG with hybrid mode
    3. analyst_node: Deep financial analysis using LLM
    4. reflect_node: Validate and refine the report
    """
    graph = StateGraph(AgentState)
    
    graph.add_node("ingest", ingest_node)
    graph.add_node("lightrag", lightrag_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reflect", reflect_node)
    
    graph.add_edge("ingest", "lightrag")
    graph.add_edge("lightrag", "analyst")
    graph.add_edge("analyst", "reflect")
    graph.add_edge("reflect", END)
    
    graph.set_entry_point("ingest")
    
    return graph


def build_query_only_graph() -> StateGraph:
    """
    Builds a simplified graph for query-only operations (no ingestion).
    
    Flow:
    1. lightrag_node: Query LightRAG with hybrid mode
    2. analyst_node: Deep financial analysis using LLM
    3. reflect_node: Validate and refine the report
    """
    graph = StateGraph(AgentState)
    
    graph.add_node("lightrag", lightrag_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reflect", reflect_node)
    
    graph.add_edge("lightrag", "analyst")
    graph.add_edge("analyst", "reflect")
    graph.add_edge("reflect", END)
    
    graph.set_entry_point("lightrag")
    
    return graph
