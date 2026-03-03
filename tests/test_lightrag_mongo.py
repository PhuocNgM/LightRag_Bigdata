# tests/test_lightrag_mongo.py

"""
Tests for LightRAG with MongoDB Graph Storage.
"""

import os
import pytest
from dotenv import load_dotenv

load_dotenv()


class TestLightRAGMongo:
    """Test cases for LightRAG and MongoDB integration."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test environment."""
        from config.settings import settings
        self.settings = settings
    
    def test_settings_loaded(self):
        """Test that settings are properly loaded."""
        assert self.settings.OPENAI_API_KEY is not None or os.getenv("OPENAI_API_KEY") is not None
        assert self.settings.MONGO_URI is not None
    
    def test_lightrag_manager_init(self):
        """Test LightRAG manager initialization."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            assert manager is not None
            assert manager.rag is not None
        except ImportError as e:
            pytest.skip(f"LightRAG not installed: {e}")
    
    def test_lightrag_insert(self):
        """Test inserting content into LightRAG."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            test_content = "This is a test document about financial markets."
            result = manager.insert(test_content)
            
            assert result is True
        except ImportError as e:
            pytest.skip(f"LightRAG not installed: {e}")
    
    def test_lightrag_query(self):
        """Test querying LightRAG."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            result = manager.query("What is this document about?")
            
            assert result is not None
            assert isinstance(result, str)
        except ImportError as e:
            pytest.skip(f"LightRAG not installed: {e}")
    
    def test_mongodb_connection(self):
        """Test MongoDB connection."""
        try:
            from pymongo import MongoClient
            from config.settings import settings
            
            client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)
            client.admin.command('ping')
            client.close()
            
            assert True
        except Exception as e:
            pytest.skip(f"MongoDB not available: {e}")


class TestGraphStorage:
    """Test cases for Graph Storage functionality."""
    
    def test_graph_storage_config(self):
        """Test Graph Storage configuration."""
        from config.lightrag_conf import lightrag_config
        
        assert lightrag_config.GRAPH_STORAGE == "MongoGraphStorage"
        assert lightrag_config.MONGO_URI is not None
        assert lightrag_config.MONGO_DB_NAME is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
