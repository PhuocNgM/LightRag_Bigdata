# memory/lightrag_manager.py

"""
Core LightRAG Manager with MongoDB Graph Storage.
This is the central component for managing the RAG pipeline.
"""

import os
import asyncio
from typing import Optional, Dict, Any, List
from config.settings import settings
from config.lightrag_conf import lightrag_config

import numpy as np

try:
    from lightrag import LightRAG, QueryParam
    from lightrag.llm.openai import openai_complete_if_cache, openai_embed
    from lightrag.utils import EmbeddingFunc
    LIGHTRAG_AVAILABLE = True
except ImportError:
    LIGHTRAG_AVAILABLE = False
    print("WARNING: lightrag-hku not installed. Install with: pip install lightrag-hku")


class LightRAGManager:
    """
    Manages LightRAG instance with MongoDB Graph Storage.
    Supports hybrid query mode and incremental updates.
    """
    
    _instance: Optional["LightRAGManager"] = None
    _rag: Optional[Any] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    _initialized: bool = False
    
    def __init__(self):
        if self._rag is not None:
            return
            
        if not LIGHTRAG_AVAILABLE:
            raise ImportError("lightrag-hku package is required. Install with: pip install lightrag-hku")
        
        asyncio.run(self._initialize_rag_async())
    
    @classmethod
    async def create_async(cls) -> "LightRAGManager":
        """
        Async factory method for creating LightRAGManager.
        Use this when already inside an async context (FastAPI, etc.)
        
        Usage:
            rag_manager = await LightRAGManager.create_async()
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        
        if cls._instance._rag is None:
            if not LIGHTRAG_AVAILABLE:
                raise ImportError("lightrag-hku package is required.")
            await cls._instance._initialize_rag_async()
        
        return cls._instance
    
    async def _get_embedding_dimension(self) -> int:
        """Dynamically get embedding dimension from model."""
        test_text = ["This is a test sentence."]
        embedding = await openai_embed(
            texts=test_text,
            model=lightrag_config.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY
        )
        if isinstance(embedding, np.ndarray):
            return embedding.shape[1]
        return lightrag_config.EMBEDDING_DIM
    
    async def _create_embedding_func(self) -> "EmbeddingFunc":
        """Create EmbeddingFunc instance with dynamic dimension."""
        embedding_dim = await self._get_embedding_dimension()
        
        async def _embed(texts: List[str]) -> np.ndarray:
            return await openai_embed(
                texts=texts,
                model=lightrag_config.EMBEDDING_MODEL,
                api_key=settings.OPENAI_API_KEY
            )
        
        return EmbeddingFunc(
            embedding_dim=embedding_dim,
            max_token_size=lightrag_config.EMBEDDING_MAX_TOKEN_SIZE,
            func=_embed,
        )
    
    async def _initialize_rag_async(self):
        """Initialize LightRAG with MongoDB Graph Storage."""
        # Ensure env vars required by lightrag's MongoGraphStorage are set
        os.environ.setdefault("MONGO_URI", lightrag_config.MONGO_URI)
        os.environ.setdefault("MONGO_DATABASE", lightrag_config.MONGO_DB_NAME)

        working_dir = lightrag_config.WORKING_DIR
        os.makedirs(working_dir, exist_ok=True)
        
        async def llm_model_func(
            prompt: str,
            system_prompt: Optional[str] = None,
            history_messages: List[Dict] = [],
            **kwargs
        ) -> str:
            return await openai_complete_if_cache(
                model=settings.LLM_MODEL,
                prompt=prompt,
                system_prompt=system_prompt,
                history_messages=history_messages,
                api_key=settings.OPENAI_API_KEY,
                **kwargs
            )
        
        embedding_func_instance = await self._create_embedding_func()
        
        self._rag = LightRAG(
            working_dir=working_dir,
            llm_model_func=llm_model_func,
            embedding_func=embedding_func_instance,
            graph_storage=lightrag_config.GRAPH_STORAGE,
            llm_model_max_async=lightrag_config.MAX_ASYNC_OPERATIONS,
            chunk_token_size=lightrag_config.CHUNK_SIZE,
            chunk_overlap_token_size=lightrag_config.CHUNK_OVERLAP,
            log_level=None,  # deprecated; lightrag uses setup_logger
        )
        
        await self._rag.initialize_storages()
        self._initialized = True
        
        print(f"LightRAG initialized with {lightrag_config.GRAPH_STORAGE} at: {working_dir}")
    
    def insert(self, content: str, metadata: Optional[Dict] = None) -> bool:
        """
        Insert content into LightRAG.
        
        Args:
            content: Text content to insert
            metadata: Optional metadata for the document
            
        Returns:
            bool: Success status
        """
        if not content or not content.strip():
            print("WARNING: Empty content, skipping insert.")
            return False
        
        try:
            if metadata:
                content = f"[Metadata: {metadata}]\n{content}"
            
            asyncio.run(self._rag.ainsert(content))
            return True
            
        except Exception as e:
            print(f"Insert Error: {e}")
            return False
    
    def insert_batch(self, contents: List[str]) -> int:
        """
        Batch insert multiple contents.
        
        Args:
            contents: List of text contents to insert
            
        Returns:
            int: Number of successfully inserted items
        """
        if not contents:
            return 0
        
        try:
            valid_contents = [c for c in contents if c and c.strip()]
            
            async def batch_insert():
                for content in valid_contents:
                    await self._rag.ainsert(content)
            asyncio.run(batch_insert()) 
            return len(valid_contents)
            
        except Exception as e:
            print(f"Batch Insert Error: {e}")
            return 0
    
    def query(
        self,
        query: str,
        mode: str = "hybrid",
        top_k: int = 60
    ) -> str:
        """
        Query the knowledge base.
        
        Args:
            query: The query string
            mode: Query mode - "local", "global", "hybrid", "naive"
            top_k: Number of results to retrieve
            
        Returns:
            str: Retrieved context or response
        """
        if not query or not query.strip():
            return ""
        
        try:
            param = QueryParam(
                mode=mode,
                top_k=top_k,
                max_token_for_text_unit=lightrag_config.MAX_TOKEN_FOR_TEXT_UNIT,
                max_token_for_global_context=lightrag_config.MAX_TOKEN_FOR_GLOBAL_CONTEXT,
                max_token_for_local_context=lightrag_config.MAX_TOKEN_FOR_LOCAL_CONTEXT,
            )
            
            result = asyncio.run(self._rag.aquery(query, param=param))
            return result
            
        except Exception as e:
            print(f"Query Error: {e}")
            return f"Error during query: {e}"
    
    def insert_from_file(self, file_path: str) -> bool:
        """
        Insert content from a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            bool: Success status
        """
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return False
        
        try:
            if file_path.lower().endswith('.pdf'):
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                content = "\n".join([page.extract_text() or "" for page in reader.pages])
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            return self.insert(content, metadata={"source": file_path})
            
        except Exception as e:
            print(f"File Insert Error: {e}")
            return False
    
    def insert_from_directory(self, directory: str) -> int:
        """
        Insert all supported files from a directory.
        
        Args:
            directory: Path to the directory
            
        Returns:
            int: Number of successfully inserted files
        """
        if not os.path.exists(directory):
            print(f"Directory not found: {directory}")
            return 0
        
        count = 0
        supported_extensions = ['.pdf', '.txt', '.md']
        
        for root, _, files in os.walk(directory):
            for file in files:
                if any(file.lower().endswith(ext) for ext in supported_extensions):
                    file_path = os.path.join(root, file)
                    if self.insert_from_file(file_path):
                        count += 1
                        print(f"  Inserted: {file}")
                    else:
                        print(f"  Failed: {file}")
        
        print(f"Inserted {count} files from {directory}")
        return count
    
    # ==================== ASYNC METHODS ====================
    
    async def ainsert(self, content: str, metadata: Optional[Dict] = None) -> bool:
        """
        Async insert content into LightRAG.
        
        Args:
            content: Text content to insert
            metadata: Optional metadata for the document
            
        Returns:
            bool: Success status
        """
        if not content or not content.strip():
            print("WARNING: Empty content, skipping insert.")
            return False
        
        try:
            if metadata:
                content = f"[Metadata: {metadata}]\n{content}"
            
            await self._rag.ainsert(content)
            return True
            
        except Exception as e:
            print(f"Async Insert Error: {e}")
            return False
    
    async def ainsert_batch(self, contents: List[str]) -> int:
        """
        Async batch insert multiple contents.
        
        Args:
            contents: List of text contents to insert
            
        Returns:
            int: Number of successfully inserted items
        """
        if not contents:
            return 0
        
        try:
            valid_contents = [c for c in contents if c and c.strip()]
            
            for content in valid_contents:
                await self._rag.ainsert(content)
            
            return len(valid_contents)
            
        except Exception as e:
            print(f"Async Batch Insert Error: {e}")
            return 0
    
    async def aquery(
        self,
        query: str,
        mode: str = "hybrid",
        top_k: int = 60
    ) -> str:
        """
        Async query the knowledge base.
        
        Args:
            query: The query string
            mode: Query mode - "local", "global", "hybrid", "naive"
            top_k: Number of results to retrieve
            
        Returns:
            str: Retrieved context or response
        """
        if not query or not query.strip():
            return ""
        
        try:
            param = QueryParam(
                mode=mode,
                top_k=top_k,
                max_token_for_text_unit=lightrag_config.MAX_TOKEN_FOR_TEXT_UNIT,
                max_token_for_global_context=lightrag_config.MAX_TOKEN_FOR_GLOBAL_CONTEXT,
                max_token_for_local_context=lightrag_config.MAX_TOKEN_FOR_LOCAL_CONTEXT,
            )
            
            result = await self._rag.aquery(query, param=param)
            return result
            
        except Exception as e:
            print(f"Async Query Error: {e}")
            return f"Error during query: {e}"
    
    async def ainsert_from_file(self, file_path: str) -> bool:
        """
        Async insert content from a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            bool: Success status
        """
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return False
        
        try:
            if file_path.lower().endswith('.pdf'):
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                content = "\n".join([page.extract_text() or "" for page in reader.pages])
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            return await self.ainsert(content, metadata={"source": file_path})
            
        except Exception as e:
            print(f"Async File Insert Error: {e}")
            return False
    
    async def ainsert_from_directory(self, directory: str) -> int:
        """
        Async insert all supported files from a directory.
        
        Args:
            directory: Path to the directory
            
        Returns:
            int: Number of successfully inserted files
        """
        if not os.path.exists(directory):
            print(f"Directory not found: {directory}")
            return 0
        
        count = 0
        supported_extensions = ['.pdf', '.txt', '.md']
        
        for root, _, files in os.walk(directory):
            for file in files:
                if any(file.lower().endswith(ext) for ext in supported_extensions):
                    file_path = os.path.join(root, file)
                    if await self.ainsert_from_file(file_path):
                        count += 1
                        print(f"  Inserted: {file}")
                    else:
                        print(f"  Failed: {file}")
        
        print(f"Inserted {count} files from {directory}")
        return count
    
    @property
    def rag(self):
        """Access the underlying LightRAG instance."""
        return self._rag
