from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, status
from psycopg import AsyncConnection

from src.auth.dependencies import CurrentUser, require
from src.auth.schemas import Principal
from src.database import get_db
from src.graph.dependencies import Graph
from src.ingest import service
from src.ingest.schemas import IngestRequest, IngestRun, Mailbox

router = APIRouter()
Db = Annotated[AsyncConnection, Depends(get_db)]


@router.get("/mailboxes", response_model=list[Mailbox])
async def mailboxes(_: CurrentUser) -> list[Mailbox]:
    """Mailbox folders found under DATA_DIR."""
    return service.mailboxes()


@router.post("", response_model=IngestRun, status_code=status.HTTP_202_ACCEPTED)
async def start(case_id: str, body: IngestRequest, tasks: BackgroundTasks, db: Db, repo: Graph,
                user: Annotated[Principal, Depends(require("CASE_MANAGER"))]) -> IngestRun:
    run = await service.start(db, case_id, body, user)
    tasks.add_task(service.run, str(run.id), case_id, body, repo)
    return run


@router.get("/runs", response_model=list[IngestRun])
async def runs(case_id: str, _: CurrentUser, db: Db) -> list[IngestRun]:
    return await service.runs(db, case_id)
