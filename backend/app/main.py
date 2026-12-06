from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, data, reports, stores, sync
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.common import ensure_default_plans


@asynccontextmanager
async def lifespan(_: FastAPI):
    with SessionLocal() as db:
        ensure_default_plans(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="API de GestStock : gestion de stock, caisse et synchronisation hors ligne.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (auth, stores, data, sync, reports):
        app.include_router(module.router, prefix="/api/v1")

    @app.get("/health", tags=["Système"])
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
