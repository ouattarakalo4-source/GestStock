"""Journaux applicatifs.

- Une ligne par requête HTTP : méthode, chemin (sans paramètres), statut, durée, identifiant de requête.
- Jamais de corps de requête, de mot de passe, de jeton ni d'en-tête Authorization.
- Format « text » lisible en développement, « json » (une ligne JSON) en production pour les outils de collecte.
- Chaque réponse porte l'en-tête X-Request-ID, aussi renvoyé dans les erreurs 500 : on retrouve la ligne
  du journal à partir de ce que l'utilisateur voit.
"""

import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import get_settings

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
access_log = logging.getLogger("geststock.access")
error_log = logging.getLogger("geststock.error")


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
            "message": record.getMessage(),
        }
        for key in ("method", "path", "status", "duration_ms"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logging(level: str = "INFO", fmt: str = "text") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(_RequestIdFilter())
    if fmt == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s [%(request_id)s] %(message)s"))
    root = logging.getLogger("geststock")
    root.handlers = [handler]
    root.setLevel(level.upper())
    root.propagate = False


# Pages d'aide de l'API (Swagger) : elles chargent des scripts, la politique stricte ne s'y applique pas.
_DOC_PATHS = ("/docs", "/redoc", "/openapi.json")
_NO_STORE_PREFIXES = ("/api/v1/auth", "/api/v1/account", "/api/v1/legal")


def _security_headers(request: Request, response) -> None:
    """En-têtes de sécurité de chaque réponse (réponses JSON d'API, jamais affichées dans une page)."""
    h = response.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("Referrer-Policy", "no-referrer")
    # Jamais intégrée dans une page tierce (protection contre le détournement de clic)
    h.setdefault("X-Frame-Options", "DENY")
    if not request.url.path.startswith(_DOC_PATHS):
        h.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    # Jetons, comptes, codes : jamais gardés dans un cache intermédiaire
    if request.url.path.startswith(_NO_STORE_PREFIXES):
        h.setdefault("Cache-Control", "no-store")
    settings = get_settings()
    proto = request.headers.get("x-forwarded-proto", "") if settings.trust_proxy else ""
    if settings.hsts_max_age > 0 and (request.url.scheme == "https" or proto == "https"):
        h.setdefault("Strict-Transport-Security", f"max-age={settings.hsts_max_age}; includeSubDomains")


def install(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Réponse 422 sans la valeur envoyée (« input ») : un mot de passe refusé n'est jamais renvoyé.
        details = [{"loc": list(e.get("loc", ())), "msg": e.get("msg", ""), "type": e.get("type", "")} for e in exc.errors()]
        return JSONResponse({"detail": details}, status_code=422)

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        incoming = request.headers.get("x-request-id", "")
        rid = incoming[:64] if incoming.replace("-", "").isalnum() else uuid.uuid4().hex[:16]
        token = request_id_var.set(rid)
        start = time.perf_counter()
        status = 500
        try:
            try:
                response = await call_next(request)
            except Exception:
                error_log.exception("Erreur non gérée sur %s %s", request.method, request.url.path)
                response = JSONResponse(
                    {"detail": "Erreur interne du serveur. Réessayez plus tard.", "request_id": rid}, status_code=500
                )
            status = response.status_code
            response.headers["X-Request-ID"] = rid
            _security_headers(request, response)
            return response
        finally:
            duration = round((time.perf_counter() - start) * 1000, 1)
            if request.url.path != "/health":
                level = logging.ERROR if status >= 500 else logging.WARNING if status in (401, 403, 429) else logging.INFO
                access_log.log(
                    level,
                    "%s %s %s %.1fms",
                    request.method,
                    request.url.path,
                    status,
                    duration,
                    extra={"method": request.method, "path": request.url.path, "status": status, "duration_ms": duration},
                )
            request_id_var.reset(token)
