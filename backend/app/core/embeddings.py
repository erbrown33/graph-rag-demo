"""Embedding model configuration."""

from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

from app.config import get_settings

settings = get_settings()


@lru_cache
def get_embeddings() -> OpenAIEmbeddings:
    """Get configured embedding model instance.

    Uses OpenAI text-embedding-3-small for high quality embeddings.
    """
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        openai_api_key=settings.openai_api_key,
    )
