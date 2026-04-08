"""Configuration parameters for LightRAG system."""

import os
from pathlib import Path

from dotenv import load_dotenv

from config.settings import settings

load_dotenv()


class LightRAGConfig:
    """Configuration parameters for the local LightRAG integration."""

    CHUNK_SIZE = 1200
    CHUNK_OVERLAP = 100

    WORKING_DIR = str(
        Path(os.getenv("LIGHTRAG_WORKING_DIR", settings.OUTPUT_DIR / "lightrag_cache"))
    )

    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
    EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", 3072))
    EMBEDDING_MAX_TOKEN_SIZE = int(os.getenv("EMBEDDING_MAX_TOKEN_SIZE", 8192))
    EMBEDDING_BATCH_SIZE = 32
    TIKTOKEN_MODEL_NAME = os.getenv("TIKTOKEN_MODEL_NAME", "text-embedding-3-large")

    GRAPH_STORAGE = os.getenv("GRAPH_STORAGE", "MongoGraphStorage")

    MONGO_URI = os.getenv("MONGO_URI", settings.MONGO_URI)
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", settings.MONGO_DB_NAME)

    MAX_TOKENS = 32768
    MAX_ASYNC_OPERATIONS = 16

    QUERY_MODE = os.getenv("LIGHTRAG_QUERY_MODE", "hybrid")
    TOP_K = int(os.getenv("LIGHTRAG_TOP_K", 60))
    MAX_TOKEN_FOR_TEXT_UNIT = 4000
    MAX_TOKEN_FOR_GLOBAL_CONTEXT = 4000
    MAX_TOKEN_FOR_LOCAL_CONTEXT = 4000
    MAX_CANDIDATE_SNIPPETS = int(os.getenv("MAX_CANDIDATE_SNIPPETS", 8))
    MAX_CANDIDATE_SNIPPET_CHARS = int(os.getenv("MAX_CANDIDATE_SNIPPET_CHARS", 600))


lightrag_config = LightRAGConfig()
