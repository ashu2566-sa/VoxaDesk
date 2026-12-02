
"""LLM factory using Mistral through OpenRouter."""

from __future__ import annotations

from livekit.plugins import openai

from config.settings import Settings


def build_llm(settings: Settings) -> openai.LLM:

    if not settings.openrouter_api_key:
        raise ValueError("OPENROUTER_API_KEY is missing from .env")

    return openai.LLM(
        model=settings.llm_model,
        api_key=settings.openrouter_api_key,
        base_url="https://openrouter.ai/api/v1",
        temperature=settings.llm_temperature,
        max_completion_tokens=settings.llm_max_tokens,
    )
