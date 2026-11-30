"""Gemini through its OpenAI-compatible endpoint. The only place that talks to the LLM."""

import json
import logging
import math
from functools import lru_cache
from pathlib import Path

from openai import AsyncOpenAI

from src.config import get_settings

log = logging.getLogger(__name__)
PROMPTS = Path(__file__).parent / "prompts"


@lru_cache
def _client() -> AsyncOpenAI:
    s = get_settings()
    return AsyncOpenAI(api_key=s.gemini_api_key, base_url=s.gemini_base_url, max_retries=3, timeout=60)


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text()


def _fit(vector: list[float], dim: int) -> list[float]:
    """gemini-embedding-001 is trained so a prefix is still a good embedding; re-normalise after cutting."""
    v = vector[:dim]
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


async def embed(texts: list[str]) -> list[list[float]]:
    s = get_settings()
    resp = await _client().embeddings.create(model=s.gemini_embed_model, input=texts)
    return [_fit(d.embedding, s.embed_dim) for d in resp.data]


async def chat_json(system: str, user: str, schema: dict, name: str) -> dict:
    """Structured output: the model must answer with JSON matching schema."""
    s = get_settings()
    resp = await _client().chat.completions.create(
        model=s.gemini_chat_model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_schema", "json_schema": {"name": name, "schema": schema}},
        temperature=0,
    )
    content = resp.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        log.warning("LLM returned non-JSON output for %s", name)
        return {}
