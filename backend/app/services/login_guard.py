"""Limitation des tentatives de connexion.

Deux compteurs d'échecs sur une fenêtre glissante :
- par identifiant (téléphone ou e-mail), même s'il ne correspond à aucun compte, pour ne pas
  révéler quels comptes existent ;
- par adresse IP, contre les essais d'un même mot de passe sur beaucoup de comptes.

Le blocage est vérifié AVANT le mot de passe : pendant le blocage, même le bon mot de passe
est refusé (sinon le blocage n'empêcherait pas de deviner). Une connexion réussie remet le
compteur de l'identifiant à zéro.
"""

import hashlib
import hmac
import logging
import math
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import LoginAttempt

log = logging.getLogger("geststock.security")


class TooManyAttempts(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        minutes = max(1, math.ceil(retry_after / 60))
        super().__init__(
            f"Trop de tentatives de connexion. Réessayez dans {minutes} minute{'s' if minutes > 1 else ''}, "
            "ou utilisez « Mot de passe oublié »."
        )


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def identifier_hash(normalized_identifier: str) -> str:
    key = ("login:" + get_settings().jwt_secret).encode()
    return hmac.new(key, normalized_identifier.encode(), hashlib.sha256).hexdigest()


def client_ip(request: Request) -> str:
    s = get_settings()
    if s.trust_proxy and s.client_ip_header:
        value = request.headers.get(s.client_ip_header, "").strip()
        if value:
            return value[:45]
    if s.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
    return (request.client.host if request.client else "inconnue")[:45]


def _retry_after(failures: list[datetime], limit: int, window: timedelta, now: datetime) -> int:
    """Secondes avant que le nombre d'échecs de la fenêtre repasse sous la limite."""
    oldest_needed = sorted(failures, reverse=True)[limit - 1]
    return max(1, int((_aware(oldest_needed) + window - now).total_seconds()))


def check(db: Session, ident_hash: str, ip: str) -> None:
    """Lève TooManyAttempts si l'identifiant ou l'IP est bloqué."""
    s = get_settings()
    now = _now()
    window = timedelta(minutes=s.login_window_minutes)
    since = now - window

    last_success = db.scalar(
        select(func.max(LoginAttempt.created_at)).where(
            LoginAttempt.identifier_hash == ident_hash, LoginAttempt.success.is_(True)
        )
    )
    start = max(since, _aware(last_success)) if last_success else since
    ident_fails = db.scalars(
        select(LoginAttempt.created_at).where(
            LoginAttempt.identifier_hash == ident_hash,
            LoginAttempt.success.is_(False),
            LoginAttempt.created_at > start,
        )
    ).all()
    if len(ident_fails) >= s.login_max_failures:
        retry = _retry_after(list(ident_fails), s.login_max_failures, window, now)
        log.warning("auth.login.locked reason=identifier ident=%s ip=%s retry_after=%ss", ident_hash[:12], ip, retry)
        raise TooManyAttempts(retry)

    ip_fails = db.scalars(
        select(LoginAttempt.created_at).where(
            LoginAttempt.ip == ip, LoginAttempt.success.is_(False), LoginAttempt.created_at > since
        )
    ).all()
    if len(ip_fails) >= s.login_ip_max_failures:
        retry = _retry_after(list(ip_fails), s.login_ip_max_failures, window, now)
        log.warning("auth.login.locked reason=ip ip=%s retry_after=%ss", ip, retry)
        raise TooManyAttempts(retry)


def record(db: Session, ident_hash: str, ip: str, success: bool) -> None:
    """Enregistre la tentative (et purge les anciennes). Valide la transaction."""
    s = get_settings()
    db.add(LoginAttempt(identifier_hash=ident_hash, ip=ip, success=success))
    db.execute(
        delete(LoginAttempt).where(
            LoginAttempt.created_at < _now() - timedelta(hours=s.login_attempts_retention_hours)
        )
    )
    db.commit()
    if success:
        log.info("auth.login.success ident=%s ip=%s", ident_hash[:12], ip)
    else:
        log.warning("auth.login.failed ident=%s ip=%s", ident_hash[:12], ip)
