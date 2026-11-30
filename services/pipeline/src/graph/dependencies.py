from typing import Annotated

from fastapi import Depends

from src.graph.repository import GraphRepository, Neo4jGraphRepository
from src.graphdb import driver


def get_graph() -> GraphRepository:
    return Neo4jGraphRepository(driver())


Graph = Annotated[GraphRepository, Depends(get_graph)]
