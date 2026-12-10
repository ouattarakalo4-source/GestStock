"""Statistiques anonymes : envoi des compteurs d'utilisation par l'app, lecture par l'exploitant."""

import hmac
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Query, Response, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.deps import CurrentUser, DbSession
from app.services import platform_stats

router = APIRouter(tags=["Statistiques anonymes"])


class UsageIn(BaseModel):
    """Compteurs d'un téléphone, par jour : {"2026-12-10": {"ecran:(tabs)/caisse": 12, ...}}.

    Aucun identifiant de personne, de boutique ou de téléphone : la connexion n'est demandée que
    pour refuser les envois anonymes d'Internet, et l'utilisateur n'est pas enregistré."""

    platform: str = Field(max_length=10)
    app_version: str = Field(max_length=20)
    days: dict[str, dict[str, int]]


@router.post("/usage", status_code=status.HTTP_204_NO_CONTENT)
def send_usage(body: UsageIn, db: DbSession, _user: CurrentUser) -> Response:
    if get_settings().usage_stats_enabled:
        platform_stats.record_usage(db, body.platform, body.app_version, body.days)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/platform/stats", response_model=None)
def stats(
    db: DbSession,
    token: str | None = Header(default=None, alias="X-Platform-Token"),
    period: Literal["day", "week", "month"] = "month",
    ref: date | None = Query(default=None, alias="date"),
    format: Literal["json", "text"] = "json",
    tri: Literal["quantite", "montant"] = "quantite",
):
    expected = get_settings().platform_stats_token
    # Route invisible tant qu'aucun jeton n'est configuré, et pour un jeton faux.
    if not expected or not token or not hmac.compare_digest(token.encode(), expected.encode()):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    report = platform_stats.build(db, period, ref or datetime.now(timezone.utc).date(), tri)
    if format == "text":
        return PlainTextResponse(platform_stats.as_text(report))
    return report
