from typing import Annotated

from fastapi import APIRouter, Depends, Query
from psycopg import AsyncConnection

from src.auth.dependencies import CurrentUser
from src.database import get_db
from src.graph import service
from src.graph.dependencies import Graph
from src.graph.schemas import GraphNode, GraphPayload, NodeDetail

router = APIRouter()
Db = Annotated[AsyncConnection, Depends(get_db)]


@router.get("/overview", response_model=GraphPayload)
async def overview(case_id: str, _: CurrentUser, repo: Graph, limit: int = 40) -> GraphPayload:
    """Level 1: the organizations in the case and how much they write to each other."""
    return await service.overview(repo, case_id, limit)


@router.get("/expand", response_model=GraphPayload)
async def expand(case_id: str, _: CurrentUser, repo: Graph, node: str = Query(min_length=3),
                 rel: str | None = None, limit: int = 25) -> GraphPayload:
    """Drill down one level from a node. rel picks the neighbours (people, entities, messages)."""
    return await service.expand(repo, case_id, node, rel, limit)


@router.get("/node", response_model=NodeDetail)
async def node(case_id: str, _: CurrentUser, repo: Graph, db: Db, id: str = Query(min_length=3)) -> NodeDetail:
    return await service.detail(repo, db, case_id, id)


@router.get("/path", response_model=GraphPayload)
async def path(case_id: str, _: CurrentUser, repo: Graph, source: str, target: str) -> GraphPayload:
    return await service.path(repo, case_id, source, target)


@router.get("/find", response_model=list[GraphNode])
async def find(case_id: str, _: CurrentUser, repo: Graph, q: str, limit: int = 12) -> list[GraphNode]:
    return await service.find(repo, case_id, q, limit)
