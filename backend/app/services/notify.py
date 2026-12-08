"""Envoi des SMS et e-mails (codes de réinitialisation).

Par défaut, les messages sont écrits dans les journaux du serveur (« console ») :
pratique en développement, sans compte chez un fournisseur.

- E-mail : renseigner SMTP_HOST (et SMTP_USER / SMTP_PASSWORD) pour un envoi réel.
- SMS : brancher un fournisseur dans `_send_sms_provider` puis régler SMS_PROVIDER.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

log = logging.getLogger("geststock.notify")


class NotifyError(RuntimeError):
    """L'envoi a échoué chez le fournisseur."""


def send_email(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if not s.smtp_host:
        log.warning("[E-MAIL console] À : %s | %s | %s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"] = s.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
            if s.smtp_starttls:
                smtp.starttls()
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password or "")
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as e:
        raise NotifyError(f"E-mail non envoyé : {e}") from e


def send_sms(phone: str, body: str) -> None:
    s = get_settings()
    if s.sms_provider == "console":
        log.warning("[SMS console] À : %s | %s", phone, body)
        return
    _send_sms_provider(s.sms_provider, phone, body)


def _send_sms_provider(provider: str, phone: str, body: str) -> None:
    """Point d'entrée d'un fournisseur SMS réel (à choisir : couverture Côte d'Ivoire, prix, API)."""
    raise NotifyError(f"Fournisseur SMS « {provider} » non configuré")
