"""
Embedding Service for PC Advisor.
Generates query vector embeddings (3072 dimensions for Gemini gemini-embedding-001 or 1536 for OpenAI)
to perform semantic search against Neo4j Vector Indexes.
"""
from __future__ import annotations

import os
import time
from typing import List, Optional, Dict
from dotenv import load_dotenv

load_dotenv()

# In-memory bounded cache for query embeddings to optimize performance and prevent rate-limits
_EMBEDDING_CACHE: Dict[str, List[float]] = {}
_MAX_EMBEDDING_CACHE_SIZE = 500
_NEO4J_VECTOR_DIM = 3072


def _detect_api_provider() -> str:
    """
    Chọn provider ưu tiên giữ đúng chuẩn 3072 chiều khớp với Neo4j Vector Index (gemini-embedding-001).
    """
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    # Ưu tiên Gemini OpenAI-compatible (models/gemini-embedding-001 -> 3072 dims chuẩn khớp Neo4j Index)
    if gemini_key:
        return "gemini_openai_compat"
    if openai_key.startswith("AQ."):
        return "gemini_openai_compat"
    if openai_key.startswith("sk-"):
        return "openai"
    if openai_key:
        return "gemini_openai_compat"
    raise EnvironmentError(
        "Không tìm thấy API key hợp lệ trong .env (GEMINI_API_KEY, GOOGLE_API_KEY hoặc OPENAI_API_KEY)"
    )


class EmbeddingService:
    _instance: Optional[EmbeddingService] = None

    def __new__(cls) -> EmbeddingService:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self.provider = _detect_api_provider()
        self.dimension: int = 3072
        self._client = None
        self._model_name: str = ""

        if self.provider == "gemini_native":
            self._init_gemini_native()
        elif self.provider == "gemini_openai_compat":
            self._init_gemini_openai_compat()
        elif self.provider == "openai":
            self._init_openai()

        self._initialized = True
        print(f"[EmbeddingService] Provider: {self.provider} | Model: {self._model_name} | Dim: {self.dimension}")

    def _init_gemini_native(self):
        try:
            import google.generativeai as genai
            api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            genai.configure(api_key=api_key)
            self._client = genai
            self._model_name = "models/text-embedding-004"
            self.dimension = 768
        except ImportError:
            raise ImportError("Vui lòng cài đặt: pip install google-generativeai")

    def _init_gemini_openai_compat(self):
        try:
            from openai import OpenAI
            api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY", "")
            self._client = OpenAI(
                api_key=api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                timeout=4.0
            )
            # Dùng đúng model đã được dùng để đánh index cho node Neo4j (3072 dims)
            self._model_name = "models/gemini-embedding-001"
            self.dimension = _NEO4J_VECTOR_DIM
        except ImportError:
            raise ImportError("Vui lòng cài đặt: pip install openai")

    def _init_openai(self):
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), timeout=4.0)
            self._model_name = "text-embedding-3-small"
            self.dimension = 1536
        except ImportError:
            raise ImportError("Vui lòng cài đặt: pip install openai")

    def get_embedding(self, text: str) -> List[float]:
        """Tạo embedding cho một đoạn text query với cơ chế cache, strict timeout và instant fallback."""
        clean_text = text.strip()
        if not clean_text:
            return [0.0] * self.dimension

        if clean_text in _EMBEDDING_CACHE:
            return _EMBEDDING_CACHE[clean_text]

        try:
            if self.provider == "gemini_native":
                resp = self._client.embed_content(
                    model=self._model_name,
                    content=clean_text,
                    task_type="RETRIEVAL_QUERY"
                )
                emb = resp["embedding"]
            else:
                response = self._client.embeddings.create(
                    model=self._model_name,
                    input=[clean_text],
                )
                emb = response.data[0].embedding

            # Cập nhật cache (giới hạn kích thước tránh phình RAM)
            if len(_EMBEDDING_CACHE) >= _MAX_EMBEDDING_CACHE_SIZE:
                oldest_key = next(iter(_EMBEDDING_CACHE))
                _EMBEDDING_CACHE.pop(oldest_key, None)
            _EMBEDDING_CACHE[clean_text] = emb
            return emb

        except Exception as e:
            print(f"[EmbeddingService] Lỗi sinh embedding (graceful fallback): {e}")
            return [0.0] * self.dimension


# Singleton helper
_embedding_service_instance: Optional[EmbeddingService] = None


def get_query_embedding(text: str) -> List[float]:
    """Hàm tiện ích lấy embedding vector của query text."""
    global _embedding_service_instance
    if _embedding_service_instance is None:
        _embedding_service_instance = EmbeddingService()
    return _embedding_service_instance.get_embedding(text)
