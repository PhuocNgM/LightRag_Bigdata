# main.py

"""
Entry point for the LightRAG Financial Analysis Agent.
Supports both query mode and streaming ingestion mode.
"""

import os
import argparse
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

from core.graph import build_agent_graph, build_query_only_graph
from core.state import AgentState


def run_query_mode():
    """
    Run agent in query-only mode (no ingestion).
    """
    try:
        graph_builder = build_query_only_graph()
        app = graph_builder.compile()
    except Exception as e:
        print(f"ERROR: Failed to compile graph: {e}")
        return
    
    print("=" * 60)
    print("  LightRAG Financial Analysis Agent")
    print("  Type 'exit' to quit, 'ingest' to switch to ingest mode")
    print("=" * 60)
    
    while True:
        try:
            user_message = input("\nQuery: ").strip()
            
            if not user_message:
                continue
            
            if user_message.lower() in ["exit", "quit", "stop"]:
                print("Agent: Goodbye!")
                break
            
            if user_message.lower() == "ingest":
                run_ingest_mode()
                continue
            
            initial_state: AgentState = {
                "input": user_message,
                "news_stream": None,
                "rag_context": None,
                "report": None,
                "reflection": None,
                "progress": [],
                "ingest_status": None,
                "ingested_count": None,
            }
            
            print("\nProcessing...")
            final_state: Dict[str, Any] = app.invoke(
                initial_state,
                config={"recursion_limit": 50}
            )
            
            response = final_state.get("reflection", "No analysis generated.")
            print(f"\nAnalysis:\n{response}")
            
        except KeyboardInterrupt:
            print("\nAgent: Interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


def run_ingest_mode():
    """
    Run agent in document ingestion mode.
    """
    from memory.lightrag_manager import LightRAGManager
    
    print("\n--- Document Ingestion Mode ---")
    print("Enter directory path to ingest, or 'back' to return to query mode.")
    
    while True:
        try:
            path = input("\nPath: ").strip()
            
            if not path:
                continue
            
            if path.lower() == "back":
                print("Returning to query mode...")
                return
            
            if not os.path.exists(path):
                print(f"Path not found: {path}")
                continue
            
            manager = LightRAGManager()
            
            if os.path.isfile(path):
                print(f"Ingesting file: {path}")
                success = manager.insert_from_file(path)
                if success:
                    print("File ingested successfully!")
                else:
                    print("Failed to ingest file.")
            else:
                print(f"Ingesting directory: {path}")
                count = manager.insert_from_directory(path)
                print(f"Ingested {count} files.")
            
        except KeyboardInterrupt:
            print("\nReturning to query mode...")
            return
        except Exception as e:
            print(f"Error: {e}")


def run_full_pipeline(news_data: list = None):
    """
    Run the full pipeline with streaming news ingestion.
    
    Args:
        news_data: List of news items to ingest
    """
    try:
        graph_builder = build_agent_graph()
        app = graph_builder.compile()
    except Exception as e:
        print(f"ERROR: Failed to compile graph: {e}")
        return None
    
    initial_state: AgentState = {
        "input": "Analyze the latest financial news and provide insights.",
        "news_stream": news_data or [],
        "rag_context": None,
        "report": None,
        "reflection": None,
        "progress": [],
        "ingest_status": None,
        "ingested_count": None,
    }
    
    print("Running full pipeline with news ingestion...")
    final_state = app.invoke(initial_state, config={"recursion_limit": 50})
    
    return final_state


def main():
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description="LightRAG Financial Analysis Agent"
    )
    parser.add_argument(
        "--mode",
        choices=["query", "ingest", "full"],
        default="query",
        help="Operating mode: query (default), ingest, or full pipeline"
    )
    parser.add_argument(
        "--ingest-path",
        type=str,
        help="Path to document or directory to ingest"
    )
    
    args = parser.parse_args()
    
    if args.mode == "ingest":
        if args.ingest_path:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            if os.path.isfile(args.ingest_path):
                manager.insert_from_file(args.ingest_path)
            else:
                manager.insert_from_directory(args.ingest_path)
        else:
            run_ingest_mode()
    elif args.mode == "full":
        result = run_full_pipeline()
        if result:
            print(f"\nFinal Report:\n{result.get('reflection', 'No report generated.')}")
    else:
        run_query_mode()


if __name__ == "__main__":
    main()
