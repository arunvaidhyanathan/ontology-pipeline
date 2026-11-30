from typing import Annotated

from fastapi import APIRouter, Depends
from psycopg import AsyncConnection

from src.auth.dependencies import CurrentUser
from src.database import get_db
from src.graph.dependencies import Graph
from src.ontology import service
from src.ontology.schemas import Ontology

router = APIRouter()


@router.get("", response_model=Ontology)
async def ontology(_: CurrentUser, repo: Graph, db: Annotated[AsyncConnection, Depends(get_db)],
                   case_id: str | None = None) -> Ontology:
    """Classes and relations with live counts (for one case when case_id is given)."""
    return await service.ontology(repo, db, case_id)
