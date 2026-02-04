"""LLM configuration and factory."""

from functools import lru_cache

from langchain_anthropic import ChatAnthropic

from app.config import get_settings

settings = get_settings()


@lru_cache
def get_llm(streaming: bool = False) -> ChatAnthropic:
    """Get configured LLM instance.

    Uses Claude via LangChain for easy swapping of providers.
    """
    return ChatAnthropic(
        model=settings.anthropic_model,
        anthropic_api_key=settings.anthropic_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.max_tokens,
        streaming=streaming,
    )


def get_streaming_llm() -> ChatAnthropic:
    """Get LLM configured for streaming responses."""
    return ChatAnthropic(
        model=settings.anthropic_model,
        anthropic_api_key=settings.anthropic_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.max_tokens,
        streaming=True,
    )
