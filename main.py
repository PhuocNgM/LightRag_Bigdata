"""Entry point for the LightRAG financial news demo."""

import argparse
import json
import logging
import os
from typing import Any, Dict
from dotenv import load_dotenv

load_dotenv()

from config.settings import settings
from core.state import AgentState


logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("memory.lightrag_manager").setLevel(logging.WARNING)


def build_initial_state(user_input: str, news_data: list | None = None) -> AgentState:
    """Build the default LangGraph state."""

    return {
        "input": user_input,
        "news_stream": news_data,
        "rag_context": None,
        "report": None,
        "reflection": None,
        "progress": [],
        "ingest_status": None,
        "ingested_count": None,
        "temporal_filter": None,
        "ticker_filter": None,
        "candidate_doc_ids": None,
        "candidate_count": None,
        "candidate_context": None,
        "retrieval_debug": None,
    }


def run_query_mode():
    """
    Run agent in query-only mode (no ingestion).
    """
    from core.graph import build_query_only_graph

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
            
            initial_state = build_initial_state(user_message)
            
            print("\nThinking...")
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
    from core.graph import build_agent_graph

    try:
        graph_builder = build_agent_graph()
        app = graph_builder.compile()
    except Exception as e:
        print(f"ERROR: Failed to compile graph: {e}")
        return None
    
    initial_state = build_initial_state(
        "Analyze the latest financial news and provide insights.",
        news_data or [],
    )
    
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
        choices=[
            "query",
            "ingest",
            "full",
            "prepare-dataset",
            "profile-dataset",
            "replay",
            "consume",
        ],
        default="query",
        help="Operating mode"
    )
    parser.add_argument(
        "--ingest-path",
        type=str,
        help="Path to document or directory to ingest"
    )
    parser.add_argument("--input-path", type=str, help="Input dataset or normalized file path")
    parser.add_argument("--output-dir", type=str, help="Output directory for dataset preparation")
    parser.add_argument("--messages-per-second", type=float, help="Fixed replay rate")
    parser.add_argument("--time-compression", type=float, help="Historical replay compression ratio")
    parser.add_argument("--max-messages", type=int, help="Maximum messages to consume")
    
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
    elif args.mode == "prepare-dataset":
        if not args.input_path:
            parser.error("--input-path is required for prepare-dataset mode")
        from data.prepare_dataset import prepare_dataset

        print(json.dumps(prepare_dataset(args.input_path, args.output_dir), indent=2))
    elif args.mode == "profile-dataset":
        if not args.input_path:
            parser.error("--input-path is required for profile-dataset mode")
        from data.profile_dataset import profile_dataset

        print(json.dumps(profile_dataset(args.input_path), indent=2))
    elif args.mode == "replay":
        if not args.input_path:
            parser.error("--input-path is required for replay mode")
        from streaming.replay_news import replay_news

        count = replay_news(
            input_path=args.input_path,
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            messages_per_second=args.messages_per_second,
            time_compression=args.time_compression,
            max_messages=args.max_messages,
        )
        print(f"Replayed {count} messages")
    elif args.mode == "consume":
        from streaming.rag_consumer import consume_and_ingest

        count = consume_and_ingest(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            max_messages=args.max_messages,
        )
        print(f"Consumed {count} messages")
    else:
        run_query_mode()


if __name__ == "__main__":
    main()
