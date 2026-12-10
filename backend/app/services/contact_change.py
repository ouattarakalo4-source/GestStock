"""Changement de téléphone ou d'e-mail : le code est envoyé à la NOUVELLE adresse.

Tant que le code n'est pas saisi, l'ancienne adresse reste celle de connexion : une faute
de frappe ne fait jamais perdre l'accès au compte. Mêmes limites que « mot de passe oublié ».
"""

import hmac
import logging
import secrets
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import ContactChange, User
from app.services import notify
from app.services.common import audit
from app.services.password_reset import _digest, normalize_phone
from app.services.privacy import aware, now


class ContactError(ValueError):
    """Message montré tel quel à l'utilisateur."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def normalize(channel: str, value: str) -> str:
    return value.strip().lower() if channel == "email" else (normalize_phone(value.strip()) or "")


def request_change(db: Session, user: User, channel: str, value: str) -> None:
    s = get_settings()
    new_value = normalize(channel, value)
    current = user.email if channel == "email" else user.phone
    if new_value == current:
        raise ContactError("C’est déjà votre adresse actuelle.")
    column = User.email if channel == "email" else User.phone
    if db.scalar(select(User.id).where(column == new_value, User.id != user.id)):
        raise ContactError("Ce téléphone ou cet e-mail est déjà utilisé par un autre compte.", status=409)
    since = now() - timedelta(minutes=s.reset_window_minutes)
    recent = db.scalar(select(func.count()).select_from(ContactChange).where(ContactChange.user_id == user.id, ContactChange.created_at >= since))
    if recent and recent >= s.reset_max_per_window:
        raise ContactError("Trop de codes demandés. Réessayez dans quelques minutes.", status=429)
    for old in db.scalars(select(ContactChange).where(ContactChange.user_id == user.id, ContactChange.used_at.is_(None))):
        old.used_at = now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(ContactChange(user_id=user.id, channel=channel, new_value=new_value, code_hash=_digest(code),
                         expires_at=now() + timedelta(minutes=s.reset_code_minutes)))
    db.commit()
    text = f"GestStock : votre code de confirmation est {code}. Il expire dans {s.reset_code_minutes} minutes. Ne le communiquez à personne."
    try:
        if channel == "sms":
            notify.send_sms(new_value, text)
        else:
            notify.send_email(new_value, "Confirmez votre adresse GestStock", text)
    except notify.NotifyError as e:
        logging.getLogger("geststock.notify").exception("Envoi du code de changement de contact impossible")
        raise ContactError("Le code n’a pas pu être envoyé. Vérifiez l’adresse et réessayez.", status=502) from e


def confirm_change(db: Session, user: User, code: str) -> User:
    s = get_settings()
    change = db.scalar(
        select(ContactChange).where(ContactChange.user_id == user.id, ContactChange.used_at.is_(None))
        .order_by(ContactChange.created_at.desc())
    )
    if change is None or aware(change.expires_at) < now():
        raise ContactError("Code incorrect ou expiré")
    if not hmac.compare_digest(change.code_hash, _digest(code.strip())):
        change.attempts += 1
        if change.attempts >= s.reset_max_attempts:
            change.used_at = now()
            db.commit()
            raise ContactError("Trop d’essais. Demandez un nouveau code.")
        db.commit()
        raise ContactError("Code incorrect ou expiré")
    column = User.email if change.channel == "email" else User.phone
    if db.scalar(select(User.id).where(or_(column == change.new_value), User.id != user.id)):
        raise ContactError("Ce téléphone ou cet e-mail est déjà utilisé par un autre compte.", status=409)
    if change.channel == "email":
        user.email = change.new_value
    else:
        user.phone = change.new_value
    change.used_at = now()
    audit(db, organization_id=user.organization_id, user_id=user.id, action="account.contact_change",
          entity="user", entity_id=str(user.id), data={"channel": change.channel})
    db.commit()
    return user
