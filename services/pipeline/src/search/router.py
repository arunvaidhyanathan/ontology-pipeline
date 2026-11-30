from typing import Annotated

from fastapi import APIRouter, Depends, Query
from psycopg import AsyncConnection

from src.auth.dependencies import CurrentUser
from src.database import get_db
from src.search import service
from src.search.schemas import Mode, SearchResult

router = APIRouter()


@router.get("", response_model=SearchResult)
async def search(case_id: str, _: CurrentUser, db: Annotated[AsyncConnection, Depends(get_db)],
                 q: str = Query(min_length=2, max_length=500), mode: Mode = Mode.HYBRID,
                 sender: str | None = None, year: int | None = None, limit: int = 25) -> SearchResult:
    return await service.search(db, case_id, q, mode, sender, year, limit)
