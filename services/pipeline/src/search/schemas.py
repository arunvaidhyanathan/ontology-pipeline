from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class Mode(StrEnum):
    HYBRID = "hybrid"
    KEYWORD = "keyword"
    SEMANTIC = "semantic"


class Hit(BaseModel):
    id: str                      # graph node id, msg:<sha>
    subject: str
    sent_at: datetime | None
    from_email: str | None
    from_name: str | None
    snippet: str                 # matches wrapped in «« »» (render as <mark>, never as HTML)
    score: float


class Facet(BaseModel):
    value: str
    count: int


class EntityHit(BaseModel):
    id: str
    kind: str
    name: str
    mentions: int


class SearchResult(BaseModel):
    query: str
    mode: Mode
    notice: str | None = None
    total: int
    hits: list[Hit]
    senders: list[Facet]
    years: list[Facet]
    entities: list[EntityHit]
