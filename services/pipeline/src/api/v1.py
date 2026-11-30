"""Version 1: maps feature routers onto the app. No logic here."""

from fastapi import APIRouter

from src.auth.router import router as auth
from src.graph.router import router as graph
from src.ingest.router import router as ingest
from src.ontology.router import router as ontology
from src.search.router import router as search

router = APIRouter()
router.include_router(auth, prefix="/auth", tags=["auth"])
router.include_router(ingest, prefix="/cases/{case_id}/ingest", tags=["ingest"])
router.include_router(graph, prefix="/cases/{case_id}/graph", tags=["graph"])
router.include_router(search, prefix="/cases/{case_id}/search", tags=["search"])
router.include_router(ontology, prefix="/ontology", tags=["ontology"])
