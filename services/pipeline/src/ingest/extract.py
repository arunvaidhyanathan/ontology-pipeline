"""Named entity extraction: spaCy locally (default) or Gemini structured output."""

import asyncio
import re
from collections import Counter
from functools import lru_cache

from src.config import get_settings
from src.ingest.constants import BODY_CHARS_FOR_NER, ENTITY_KINDS, LLM_CONCURRENCY, MAX_ENTITIES_PER_MESSAGE
from src.llm import client as llm

# Cut quoted replies, forwards and header blocks so entities come from what this message says.
_CUT = re.compile(r"(-{3,}\s*Original Message\s*-{3,}|-{3,}\s*Forwarded by|^\s*From:\s.*\n\s*(Sent|To):)",
                  re.IGNORECASE | re.MULTILINE)
_NOISE = {"enron", "ect", "hou", "cc", "bcc", "re", "fw", "fwd", "pm", "am", "subject", "thanks", "the company",
          "ees", "corp", "na", "inc", "llc", "team", "group"}
_SPACY_KIND = {"PERSON": "PERSON", "ORG": "ORG", "GPE": "GPE", "LOC": "GPE", "MONEY": "MONEY",
               "PRODUCT": "PRODUCT", "EVENT": "EVENT", "LAW": "LAW"}

SCHEMA = {
    "type": "object",
    "properties": {"entities": {"type": "array", "items": {
        "type": "object",
        "properties": {"kind": {"type": "string", "enum": list(ENTITY_KINDS)},
                       "name": {"type": "string"}, "count": {"type": "integer"}},
        "required": ["kind", "name", "count"]}}},
    "required": ["entities"],
}


def clean_body(body: str) -> str:
    m = _CUT.search(body)
    text = body[:m.start()] if m else body
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(">"))
    return text[:BODY_CHARS_FOR_NER]


def normalise(kind: str, name: str) -> str | None:
    name = re.sub(r"\s+", " ", name).strip(" .,;:-'\"()[]")
    if len(name) < 3 or len(name) > 60 or "@" in name or "http" in name.lower() or "\n" in name:
        return None
    if name.lower() in _NOISE or len(name.split()) > 6:
        return None
    if kind in ("PERSON", "ORG", "GPE") and (any(c.isdigit() for c in name) or name.islower()):
        return None
    if kind == "PERSON" and len(name.split()) < 2:
        return None  # a lone first name ("Jeff") cannot be told apart from every other Jeff
    if kind == "MONEY" and not any(c.isdigit() for c in name):
        return None
    return name


def _top(counter: Counter) -> list[tuple[str, str, int]]:
    return [(k, n, c) for (k, n), c in counter.most_common(MAX_ENTITIES_PER_MESSAGE)]


@lru_cache
def _nlp():
    import spacy
    return spacy.load("en_core_web_sm", exclude=["parser", "lemmatizer", "attribute_ruler", "tagger", "senter"])


def _spacy_batch(texts: list[str]) -> list[list[tuple[str, str, int]]]:
    out = []
    for doc in _nlp().pipe(texts, batch_size=64):
        counter: Counter = Counter()
        for ent in doc.ents:
            kind = _SPACY_KIND.get(ent.label_)
            name = normalise(kind, ent.text) if kind else None
            if name:
                counter[(kind, name)] += 1
        out.append(_top(counter))
    return out


async def _gemini_one(text: str, sem: asyncio.Semaphore) -> list[tuple[str, str, int]]:
    async with sem:
        data = await llm.chat_json(llm.prompt("entities"), text, SCHEMA, "entities")
    counter: Counter = Counter()
    for e in data.get("entities", []):
        kind = e.get("kind")
        name = normalise(kind, e.get("name", "")) if kind in ENTITY_KINDS else None
        if name:
            counter[(kind, name)] += max(1, int(e.get("count", 1)))
    return _top(counter)


async def extract(texts: list[str]) -> list[list[tuple[str, str, int]]]:
    """One list of (kind, name, count) per input text."""
    s = get_settings()
    if s.ner_provider == "gemini" and s.llm_enabled:
        sem = asyncio.Semaphore(LLM_CONCURRENCY)
        return await asyncio.gather(*(_gemini_one(t, sem) for t in texts))
    return await asyncio.to_thread(_spacy_batch, texts)
