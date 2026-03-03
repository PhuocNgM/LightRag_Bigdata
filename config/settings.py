# config/settings.py

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # LLM Config
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None)
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
    
    # MongoDB Config
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "lightrag_finance")
    
    # Environment Mode
    ENV = os.getenv("APP_ENV", "development")
    
    # Tool Flags
    ENABLE_FINANCE_API = True
    ENABLE_SEARCH_TOOL = True
    ENABLE_CHART_TOOL = True
    
    # Memory Settings
    MEMORY_MODE = "lightrag"
    VECTOR_STORE_PATH = "./memory/vector_db"
    
    # Debug mode
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"


settings = Settings()

