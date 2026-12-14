import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import account, auth, data, platform, reports, stores, sync
from app.core import logging as app_logging
from app.core.request_guard import RequestGuardMiddleware
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.jobs import purge
from app.services.common import ensure_default_plans


@asynccontextmanager
async def lifespan(_: FastAPI):
    with SessionLocal() as db:
        ensure_default_plans(db)
    purge_task = asyncio.create_task(purge.run_forever())
    yield
    purge_task.cancel()
    with suppress(asyncio.CancelledError):
        await purge_task


def create_app() -> FastAPI:
    settings = get_settings()
    app_logging.setup_logging(settings.log_level, settings.log_format)
    # En production, pas de documentation interactive publique (/docs, /redoc, /openapi.json) :
    # elle décrit toutes les routes à n'importe qui. La documentation reste dans docs/04-api.md.
    public_docs = settings.environment != "production"
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="API de GestStock : gestion de stock, caisse et synchronisation hors ligne.",
        lifespan=lifespan,
        docs_url="/docs" if public_docs else None,
        redoc_url="/redoc" if public_docs else None,
        openapi_url="/openapi.json" if public_docs else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    app_logging.install(app)
    # Ajouté en dernier : s'exécute en premier, avant même le journal et les routes.
    app.add_middleware(RequestGuardMiddleware)
    for module in (auth, account, stores, data, sync, reports):
        app.include_router(module.router, prefix="/api/v1")
    app.include_router(account.legal, prefix="/api/v1")
    app.include_router(reports.audit_router, prefix="/api/v1")
    app.include_router(platform.router, prefix="/api/v1")

    @app.get("/health", tags=["Système"])
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
