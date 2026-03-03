#  config/lightrag_conf.py

import os
from dotenv import load_dotenv

load_dotenv()


class LightRAGConfig:
    """Configuration parameters for LightRAG system."""
    
    CHUNK_SIZE = 1200
    CHUNK_OVERLAP = 100
    
    WORKING_DIR = os.getenv("LIGHTRAG_WORKING_DIR", "./lightrag_cache")
    
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
    EMBEDDING_DIM = 3072
    EMBEDDING_MAX_TOKEN_SIZE = int(os.getenv("EMBEDDING_MAX_TOKEN_SIZE", 8192))
    EMBEDDING_BATCH_SIZE = 32
    
    GRAPH_STORAGE = os.getenv("GRAPH_STORAGE", "MongoGraphStorage")
    
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "lightrag_finance")
    
    MAX_TOKENS = 32768
    MAX_ASYNC_OPERATIONS = 16
    
    QUERY_MODE = "hybrid"
    TOP_K = 60
    MAX_TOKEN_FOR_TEXT_UNIT = 4000
    MAX_TOKEN_FOR_GLOBAL_CONTEXT = 4000
    MAX_TOKEN_FOR_LOCAL_CONTEXT = 4000


lightrag_config = LightRAGConfig()
