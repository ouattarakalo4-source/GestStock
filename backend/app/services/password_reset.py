"""Réinitialisation du mot de passe par code à 6 chiffres (SMS ou e-mail).

Sécurité :
- la réponse à « mot de passe oublié » est toujours la même : on ne révèle pas si un compte existe ;
- le code et le jeton ne sont stockés que sous forme d'empreinte ;
- le code expire, le nombre d'essais et d'envois est limité ;
- le changement de mot de passe invalide toutes les sessions ouvertes (token_version).
"""

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.services.password_policy import check_new_password_for_user
from app.models import PasswordReset, User
from app.services import notify
from app.services.common import audit


class ResetError(ValueError):
    """Code incorrect, expiré ou jeton invalide (message montré tel quel)."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(d: datetime) -> datetime:
    # SQLite rend des dates sans fuseau : elles sont en UTC.
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _digest(value: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    return "".join(ch for ch in phone if ch.isdigit() or ch == "+")


def find_user(db: Session, identifier: str) -> User | None:
    ident = identifier.strip()
    if "@" in ident:
        return db.scalar(select(User).where(User.email == ident.lower()))
    return db.scalar(select(User).where(User.phone == normalize_phone(ident)))


def request_code(db: Session, identifier: str, channel: str) -> None:
    """Envoie un code si un compte actif correspond et peut le recevoir sur ce canal. Sinon, ne fait rien."""
    s = get_settings()
    user = find_user(db, identifier)
    if user is None or not user.is_active:
        return
    destination = user.phone if channel == "sms" else user.email
    if not destination:
        return
    since = _now() - timedelta(minutes=s.reset_window_minutes)
    recent = db.scalar(
        select(func.count()).select_from(PasswordReset).where(PasswordReset.user_id == user.id, PasswordReset.created_at >= since)
    )
    if recent and recent >= s.reset_max_per_window:
        return
    # Un seul code valable à la fois : les précédents sont retirés.
    for old in db.scalars(select(PasswordReset).where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None))):
        old.used_at = _now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        PasswordReset(
            user_id=user.id,
            channel=channel,
            code_hash=_digest(code),
            expires_at=_now() + timedelta(minutes=s.reset_code_minutes),
        )
    )
    audit(db, organization_id=user.organization_id, user_id=user.id, action="password.reset_requested", entity="user", entity_id=str(user.id), data={"channel": channel})
    db.commit()
    text = f"GestStock : votre code de réinitialisation est {code}. Il expire dans {s.reset_code_minutes} minutes. Ne le communiquez à personne."
    try:
        if channel == "sms":
            notify.send_sms(destination, text)
        else:
            notify.send_email(destination, "Votre code GestStock", text)
    except notify.NotifyError:
        # L'échec d'envoi n'est pas révélé à l'appelant ; il est visible dans les journaux.
        logging.getLogger("geststock.notify").exception("Envoi du code de réinitialisation impossible")


def verify_code(db: Session, identifier: str, code: str) -> str:
    """Vérifie le code ; rend un jeton à usage unique pour choisir le nouveau mot de passe."""
    s = get_settings()
    generic = ResetError("Code incorrect ou expiré")
    user = find_user(db, identifier)
    if user is None:
        raise generic
    reset = db.scalar(
        select(PasswordReset)
        .where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None), PasswordReset.verified_at.is_(None))
        .order_by(PasswordReset.created_at.desc())
    )
    if reset is None or _aware(reset.expires_at) < _now():
        raise generic
    if reset.attempts >= s.reset_max_attempts:
        raise ResetError("Trop d’essais. Demandez un nouveau code.")
    if not hmac.compare_digest(reset.code_hash, _digest(code.strip())):
        reset.attempts += 1
        if reset.attempts >= s.reset_max_attempts:
            reset.used_at = _now()
        db.commit()
        raise generic
    token = secrets.token_urlsafe(32)
    reset.verified_at = _now()
    reset.reset_token_hash = _digest(token)
    reset.expires_at = _now() + timedelta(minutes=s.reset_token_minutes)
    db.commit()
    return token


def reset_password(db: Session, token: str, new_password: str) -> User:
    reset = db.scalar(select(PasswordReset).where(PasswordReset.reset_token_hash == _digest(token)))
    if reset is None or reset.used_at is not None or _aware(reset.expires_at) < _now():
        raise ResetError("Lien expiré. Recommencez la demande de code.")
    user = db.get(User, reset.user_id)
    if user is None or not user.is_active:
        raise ResetError("Compte indisponible")
    problem = check_new_password_for_user(db, user, new_password)
    if problem:  # le code reste valable : la personne peut choisir un autre mot de passe
        raise ResetError(problem)
    user.password_hash = hash_password(new_password)
    user.token_version = (user.token_version or 0) + 1
    reset.used_at = _now()
    audit(db, organization_id=user.organization_id, user_id=user.id, action="password.reset", entity="user", entity_id=str(user.id))
    db.commit()
    return user

