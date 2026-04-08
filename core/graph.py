"""LangGraph builders for the LightRAG financial news agent."""

from langgraph.graph import END, StateGraph

from core.state import AgentState
from core.nodes import (
    analyst_node,
    ingest_node,
    lightrag_node,
    prefilter_node,
    reflect_node,
    temporal_parse_node,
)


def build_agent_graph() -> StateGraph:
    """Build the full LangGraph for ingestion plus temporal query flow."""

    graph = StateGraph(AgentState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("temporal_parse", temporal_parse_node)
    graph.add_node("prefilter", prefilter_node)
    graph.add_node("lightrag", lightrag_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reflect", reflect_node)

    graph.add_edge("ingest", "temporal_parse")
    graph.add_edge("temporal_parse", "prefilter")
    graph.add_edge("prefilter", "lightrag")
    graph.add_edge("lightrag", "analyst")
    graph.add_edge("analyst", "reflect")
    graph.add_edge("reflect", END)

    graph.set_entry_point("ingest")

    return graph


def build_query_only_graph() -> StateGraph:
    """Build the query-only graph with temporal parsing and catalog filtering."""

    graph = StateGraph(AgentState)

    graph.add_node("temporal_parse", temporal_parse_node)
    graph.add_node("prefilter", prefilter_node)
    graph.add_node("lightrag", lightrag_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reflect", reflect_node)

    graph.add_edge("temporal_parse", "prefilter")
    graph.add_edge("prefilter", "lightrag")
    graph.add_edge("analyst", "reflect")
    graph.add_edge("lightrag", "analyst")
    graph.add_edge("reflect", END)

    graph.set_entry_point("temporal_parse")

    return graph
