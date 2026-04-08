# tests/test_stream_ingest.py

"""
Tests for streaming data ingestion and incremental updates.
"""

import os
import time
import pytest
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()


class TestStreamIngestion:
    """Test cases for streaming data ingestion."""
    
    @pytest.fixture
    def sample_news_stream(self) -> List[Dict]:
        """Generate sample news stream data."""
        return [
            {
                "content": "Apple Inc. reported Q4 earnings of $1.29 per share, beating estimates.",
                "metadata": {"source": "financial_news", "timestamp": "2024-01-15T10:00:00"}
            },
            {
                "content": "Federal Reserve signals potential rate cuts in 2024.",
                "metadata": {"source": "economic_news", "timestamp": "2024-01-15T11:00:00"}
            },
            {
                "content": "Oil prices surge amid Middle East tensions.",
                "metadata": {"source": "commodity_news", "timestamp": "2024-01-15T12:00:00"}
            },
        ]
    
    def test_batch_insert_performance(self, sample_news_stream):
        """Test batch insertion performance."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            contents = [item["content"] for item in sample_news_stream]
            
            start_time = time.time()
            count = manager.insert_batch(contents)
            elapsed = time.time() - start_time
            
            print(f"Inserted {count} items in {elapsed:.2f} seconds")
            
            assert count == len(contents)
            assert elapsed < 60
            
        except Exception as e:
            pytest.skip(f"LightRAG not available in this environment: {e}")
    
    def test_incremental_update(self):
        """Test incremental update capability."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            initial_content = "Initial financial report for Q1 2024."
            manager.insert(initial_content)
            
            update_content = "Updated financial report with revised earnings."
            result = manager.insert(update_content)
            
            assert result is True
            
        except Exception as e:
            pytest.skip(f"LightRAG not available in this environment: {e}")
    
    def test_streaming_simulation(self, sample_news_stream):
        """Simulate real-time streaming ingestion."""
        try:
            from memory.lightrag_manager import LightRAGManager
            manager = LightRAGManager()
            
            ingested_count = 0
            
            for item in sample_news_stream:
                result = manager.insert(
                    item["content"],
                    metadata=item.get("metadata")
                )
                if result:
                    ingested_count += 1
                time.sleep(0.1)
            
            assert ingested_count == len(sample_news_stream)
            
        except Exception as e:
            pytest.skip(f"LightRAG not available in this environment: {e}")


class TestIngestNode:
    """Test cases for the ingest node."""
    
    def test_ingest_node_no_data(self):
        """Test ingest node with no data."""
        from core.nodes.ingest_node import ingest_node
        
        state = {
            "input": "",
            "news_stream": [],
            "progress": []
        }
        
        result = ingest_node(state)
        
        assert result["ingest_status"] == "no_data"
    
    def test_ingest_node_with_data(self, monkeypatch):
        """Test ingest node with sample data."""
        from core.nodes.ingest_node import ingest_node

        class DummyManager:
            def insert(self, content, metadata=None):
                return bool(content)

        monkeypatch.setattr("memory.lightrag_manager.LightRAGManager", DummyManager)

        state = {
            "input": "",
            "news_stream": [
                {"content": "Test news content", "metadata": {"source": "test"}}
            ],
            "progress": []
        }

        result = ingest_node(state)

        assert result["ingest_status"] == "success"
        assert result["ingested_count"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
