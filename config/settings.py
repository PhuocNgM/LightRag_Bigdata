"""Application settings for the LightRAG financial news demo."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Environment-backed settings with lightweight derived paths."""

    BASE_DIR = Path(__file__).resolve().parents[1]
    DATASET_DIR = BASE_DIR / "dataset"
    OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "artifacts"))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    # LLM config
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

    # LightRAG / MongoDB
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "lightrag_finance")

    # Demo infrastructure
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    TEMPORAL_CATALOG_PATH = Path(
        os.getenv("TEMPORAL_CATALOG_PATH", OUTPUT_DIR / "temporal_catalog.db")
    )
    HISTORICAL_PARQUET_DIR = Path(
        os.getenv("HISTORICAL_PARQUET_DIR", OUTPUT_DIR / "historical_enriched")
    )
    NORMALIZED_OUTPUT_DIR = Path(
        os.getenv("NORMALIZED_OUTPUT_DIR", OUTPUT_DIR / "normalized")
    )
    SPARK_CHECKPOINT_DIR = Path(
        os.getenv("SPARK_CHECKPOINT_DIR", OUTPUT_DIR / "spark_checkpoints")
    )
    ALLOW_CATALOG_ONLY_CONSUMER = (
        os.getenv("ALLOW_CATALOG_ONLY_CONSUMER", "true").lower() == "true"
    )

    # Environment mode
    ENV = os.getenv("APP_ENV", "development")

    # Tool flags
    ENABLE_FINANCE_API = True
    ENABLE_SEARCH_TOOL = True
    ENABLE_CHART_TOOL = True

    # Memory settings
    MEMORY_MODE = "lightrag"
    VECTOR_STORE_PATH = "./memory/vector_db"

    # Debug mode
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"


settings = Settings()

settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
settings.NORMALIZED_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
settings.HISTORICAL_PARQUET_DIR.mkdir(parents=True, exist_ok=True)
settings.SPARK_CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
