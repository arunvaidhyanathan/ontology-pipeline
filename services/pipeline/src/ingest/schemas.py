from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    mailboxes: list[str] = Field(default_factory=list, description="Empty = every mailbox under DATA_DIR")
    max_messages: int = Field(0, ge=0, description="0 = no limit")
    reset: bool = Field(False, description="Delete this case's data before loading")


class IngestRun(BaseModel):
    id: UUID
    case_id: UUID
    status: str
    stage: str
    mailboxes: list[str]
    max_messages: int
    messages: int
    entities: int
    embedded: int
    total: int = 0
    processed: int = 0
    progress: int = 0
    detail: str = ""
    error: str | None
    started_by: str
    started_at: datetime
    finished_at: datetime | None


class Mailbox(BaseModel):
    name: str
    folders: int
