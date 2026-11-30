"""Run pipeline-api without Neo4j: the graph lives in memory (lost on restart). For UI work offline only.

Run: uvicorn tests.fakes.serve_offline:app --port 8001
"""

from contextlib import asynccontextmanager

from src import database
from src.graph.dependencies import get_graph
from src.main import create_app
from tests.fakes.memory_graph import MemoryGraphRepository

GRAPH = MemoryGraphRepository()
app = create_app(use_lifespan=False)
app.dependency_overrides[get_graph] = lambda: GRAPH


@asynccontextmanager
async def _lifespan(_):
    await database.open_pool()
    yield
    await database.close_pool()

app.router.lifespan_context = _lifespan
