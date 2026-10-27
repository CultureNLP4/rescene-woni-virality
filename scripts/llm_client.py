"""OpenAI-compatible LLM client configured from .env (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)."""

from __future__ import annotations

from openai import OpenAI

from config import llm_settings


def get_client() -> tuple[OpenAI, str]:
    settings = llm_settings()
    client = OpenAI(base_url=settings["base_url"], api_key=settings["api_key"])
    return client, settings["model"]


def chat(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    client, model = get_client()
    messages = [{"role": "system", "content": system}] if system else []
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(model=model, messages=messages, temperature=temperature)
    return response.choices[0].message.content or ""
