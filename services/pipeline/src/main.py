"""Application factory. Lean: CORS, error handlers, lifespan, and the versioned router."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src import database, graphdb
from src.api.v1 import router as v1
from src.config import get_settings
from src.exceptions import AppError, app_error_handler


@asynccontextmanager
async def lifespan(_: FastAPI):
    await database.open_pool()
    await graphdb.open_driver()
    yield
    await graphdb.close_driver()
    await database.close_pool()


def create_app(*, use_lifespan: bool = True) -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = FastAPI(title="ontology-pipeline API", version="0.1.0",
                  lifespan=lifespan if use_lifespan else None)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                       allow_methods=["*"], allow_headers=["*"])
    app.add_exception_handler(AppError, app_error_handler)
    app.include_router(v1, prefix="/api/v1")

    @app.get("/health", include_in_schema=False)
    async def health() -> dict:
        return {"status": "ok", "llm": settings.llm_enabled, "ner": settings.ner_provider}

    return app
