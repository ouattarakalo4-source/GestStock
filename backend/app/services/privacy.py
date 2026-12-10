"""Données personnelles : rectification, export, suppression et effacement automatique (T28).

Loi n° 2013-450 (Côte d'Ivoire) : droits d'accès, de rectification et de suppression ;
durée de conservation limitée. GestStock ne stocke aucune donnée de client des boutiques :
les données personnelles sont celles des propriétaires et de leurs employés.

Pour les mises à jour :
- `USER_FIELDS` classe chaque colonne de `users`. Un test échoue si une colonne est ajoutée
  sans être classée : impossible d'oublier de l'effacer dans `anonymize_user`.
- `PURGERS` liste les effacements automatiques ; en ajouter un = une fonction + une ligne.
- Les durées viennent de la configuration (`retention()`), seule source pour l'API et la
  politique de confidentialité.
"""

import logging
import re
import secrets
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.services import platform_stats
from app.models import (
    AuditLog,
    Category,
    ContactChange,
    LoginAttempt,
    Organization,
    PasswordReset,
    PaymentStatusHistory,
    Product,
    Role,
    Sale,
    SaleItem,
    StockMovement,
    Store,
    StoreMembership,
    SyncOperation,
    User,
)
from app.services.common import audit

log = logging.getLogger("geststock.privacy")

EXPORT_FORMAT_VERSION = 1
DELETED_NAME = "Ancien membre"

# personnelle : effacée à la suppression du compte ; secret : remplacé ; technique : conservée.
USER_FIELDS: dict[str, str] = {
    "id": "technique",
    "organization_id": "technique",
    "email": "personnelle",
    "phone": "personnelle",
    "display_name": "personnelle",
    "password_hash": "secret",
    "is_active": "technique",
    "token_version": "technique",
    "created_at": "technique",
    "deleted_at": "technique",
    "accepted_policy_version": "technique",
    "policy_accepted_at": "technique",
}


def now() -> datetime:
    return datetime.now(timezone.utc)


def aware(d: datetime | None) -> datetime | None:
    return d if d is None or d.tzinfo else d.replace(tzinfo=timezone.utc)


def retention() -> dict:
    s = get_settings()
    return {
        "policy_version": s.privacy_policy_version,
        "account_deletion_grace_days": s.account_deletion_grace_days,
        "audit_log_days": s.audit_retention_days,
        "login_attempts_hours": s.login_attempts_retention_hours,
        "verification_codes_hours": s.codes_retention_hours,
        "backups_days": s.backup_retention_days,
        "usage_stats_days": s.usage_stats_retention_days,
    }


POLICY_FILE = Path(__file__).resolve().parent.parent / "legal" / "politique-confidentialite.md"
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def _date_fr(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day}{'er' if d.day == 1 else ''} {MONTHS_FR[d.month - 1]} {d.year}"


def privacy_policy() -> dict:
    """Texte de la politique, complété avec la configuration en vigueur (durées, prestataires).

    Une seule source pour l'app : changer une durée ou un prestataire met le texte à jour.
    Les durées viennent de retention() : elles ne peuvent pas diverger du comportement réel."""
    s = get_settings()
    r = retention()
    transfer = (
        "Le serveur et les sauvegardes étant situés hors de Côte d'Ivoire, ce transfert a fait l'objet "
        "d'une autorisation de l'ARTCI."
        if s.privacy_hosting_abroad
        else ""
    )
    network = (
        f"- Pour protéger le serveur et accélérer l'application, les échanges passent par **{s.privacy_network}**, "
        "qui les achemine sans les conserver ni les exploiter."
        if s.privacy_network
        else ""
    )
    values = {
        "version": r["policy_version"],
        "effective_date": _date_fr(s.privacy_policy_date),
        "controller": s.privacy_controller,
        "contact": s.privacy_contact,
        "hosting": s.privacy_hosting,
        "hosting_location": s.privacy_hosting_location,
        "transfer_notice": transfer,
        "network_notice": network,
        "backups": s.privacy_backups,
        "backups_location": s.privacy_backups_location,
        "backups_days": str(r["backups_days"]),
        "min_stores": str(s.platform_stats_min_stores),
        "usage_months": str(max(1, round(r["usage_stats_days"] / 30))),
        "sms": s.privacy_sms,
        "email": s.privacy_email,
        "audit_months": str(max(1, round(r["audit_log_days"] / 30))),
        "login_hours": str(r["login_attempts_hours"]),
        "codes_hours": str(r["verification_codes_hours"]),
        "grace_days": str(r["account_deletion_grace_days"]),
    }
    text = POLICY_FILE.read_text(encoding="utf-8")
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return {"version": r["policy_version"], "effective_date": s.privacy_policy_date, "markdown": text}


def is_owner(db: Session, user: User) -> bool:
    return db.scalar(
        select(StoreMembership.id).where(StoreMembership.user_id == user.id, StoreMembership.role == Role.OWNER).limit(1)
    ) is not None


# --------------------------------------------------------------------------- #
# Suppression d'un compte employé : anonymisation immédiate
# --------------------------------------------------------------------------- #


def anonymize_user(db: Session, user: User) -> None:
    """Efface les données personnelles d'un compte. Ses ventes et mouvements restent dans
    l'historique de la boutique (chiffres justes), rattachés à « Ancien membre »."""
    user.display_name = DELETED_NAME
    user.email = None
    user.phone = None
    user.password_hash = hash_password(secrets.token_urlsafe(32))
    user.is_active = False
    user.token_version = (user.token_version or 0) + 1
    user.deleted_at = now()
    db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
    db.execute(delete(ContactChange).where(ContactChange.user_id == user.id))
    db.execute(delete(StoreMembership).where(StoreMembership.user_id == user.id))
    db.execute(update(SyncOperation).where(SyncOperation.user_id == user.id).values(device_id=None))


def delete_staff_account(db: Session, user: User) -> None:
    audit(db, organization_id=user.organization_id, user_id=user.id, action="account.delete", entity="user", entity_id=str(user.id))
    anonymize_user(db, user)
    db.commit()
    log.info("privacy.account_deleted user=%s", user.id)


# --------------------------------------------------------------------------- #
# Suppression par le propriétaire : toute l'organisation, après un délai de grâce
# --------------------------------------------------------------------------- #


def schedule_organization_deletion(db: Session, owner: User) -> datetime:
    org = owner.organization
    org.deletion_requested_at = now()
    org.deletion_scheduled_for = now() + timedelta(days=get_settings().account_deletion_grace_days)
    # Toutes les sessions de l'organisation sont coupées ; le propriétaire peut se reconnecter pour annuler.
    db.execute(update(User).where(User.organization_id == org.id).values(token_version=User.token_version + 1))
    audit(db, organization_id=org.id, user_id=owner.id, action="organization.deletion_scheduled", entity="organization",
          entity_id=str(org.id), data={"scheduled_for": org.deletion_scheduled_for.isoformat()})
    db.commit()
    log.info("privacy.organization_deletion_scheduled org=%s for=%s", org.id, org.deletion_scheduled_for.isoformat())
    return org.deletion_scheduled_for


def cancel_organization_deletion(db: Session, owner: User) -> None:
    org = owner.organization
    org.deletion_requested_at = None
    org.deletion_scheduled_for = None
    audit(db, organization_id=org.id, user_id=owner.id, action="organization.deletion_cancelled", entity="organization", entity_id=str(org.id))
    db.commit()
    log.info("privacy.organization_deletion_cancelled org=%s", org.id)


def erase_organization(db: Session, org_id) -> None:
    """Effacement définitif d'une organisation et de tout son contenu (ordre compatible avec les clés étrangères)."""
    store_ids = select(Store.id).where(Store.organization_id == org_id)
    sale_ids = select(Sale.id).where(Sale.store_id.in_(store_ids))
    user_ids = select(User.id).where(User.organization_id == org_id)
    for stmt in (
        delete(PaymentStatusHistory).where(PaymentStatusHistory.sale_id.in_(sale_ids)),
        delete(StockMovement).where(StockMovement.store_id.in_(store_ids)),
        delete(SaleItem).where(SaleItem.sale_id.in_(sale_ids)),
        delete(Sale).where(Sale.store_id.in_(store_ids)),
        delete(Product).where(Product.store_id.in_(store_ids)),
        delete(Category).where(Category.store_id.in_(store_ids)),
        delete(SyncOperation).where(SyncOperation.store_id.in_(store_ids)),
        delete(StoreMembership).where(StoreMembership.store_id.in_(store_ids)),
        delete(AuditLog).where(AuditLog.organization_id == org_id),
        delete(Store).where(Store.organization_id == org_id),
        delete(PasswordReset).where(PasswordReset.user_id.in_(user_ids)),
        delete(ContactChange).where(ContactChange.user_id.in_(user_ids)),
        delete(User).where(User.organization_id == org_id),
        delete(Organization).where(Organization.id == org_id),
    ):
        db.execute(stmt)


# --------------------------------------------------------------------------- #
# Effacement automatique
# --------------------------------------------------------------------------- #


def _purge_login_attempts(db: Session) -> int:
    limit = now() - timedelta(hours=get_settings().login_attempts_retention_hours)
    return db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < limit)).rowcount


def _purge_codes(db: Session) -> int:
    limit = now() - timedelta(hours=get_settings().codes_retention_hours)
    n = db.execute(delete(PasswordReset).where(PasswordReset.expires_at < limit)).rowcount
    return n + db.execute(delete(ContactChange).where(ContactChange.expires_at < limit)).rowcount


def _purge_audit_logs(db: Session) -> int:
    limit = now() - timedelta(days=get_settings().audit_retention_days)
    return db.execute(delete(AuditLog).where(AuditLog.created_at < limit)).rowcount


def _purge_deleted_organizations(db: Session) -> int:
    due = db.scalars(
        select(Organization.id).where(Organization.deletion_scheduled_for.is_not(None), Organization.deletion_scheduled_for <= now())
    ).all()
    for org_id in due:
        erase_organization(db, org_id)
        log.info("privacy.organization_erased org=%s", org_id)
    return len(due)


PURGERS: dict[str, Callable[[Session], int]] = {
    "login_attempts": _purge_login_attempts,
    "verification_codes": _purge_codes,
    "audit_logs": _purge_audit_logs,
    "deleted_organizations": _purge_deleted_organizations,
    "usage_counts": platform_stats.purge_usage,
}


def purge(db: Session) -> dict[str, int]:
    """Applique toutes les durées de conservation. Sans effet si rien n'est à effacer : relançable."""
    counts: dict[str, int] = {}
    for name, fn in PURGERS.items():
        try:
            counts[name] = fn(db) or 0
            db.commit()
        except Exception:
            db.rollback()
            log.exception("privacy.purge_failed step=%s", name)
            counts[name] = -1
    log.info("privacy.purge %s", " ".join(f"{k}={v}" for k, v in counts.items()))
    return counts


# --------------------------------------------------------------------------- #
# Export (droit d'accès)
# --------------------------------------------------------------------------- #


def _value(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, datetime):
        return aware(v).isoformat()
    if hasattr(v, "value"):  # Enum
        return v.value
    if isinstance(v, (dict, list)):
        return v
    return str(v)


def _row(obj, skip: tuple[str, ...] = ()) -> dict:
    return {c.key: _value(getattr(obj, c.key)) for c in obj.__table__.columns if c.key not in skip}


def export_data(db: Session, user: User) -> dict:
    """Toutes les données du compte ; pour le propriétaire, aussi tout le contenu de ses boutiques.

    Le format porte un numéro de version : les champs ajoutés plus tard n'empêchent pas de relire
    un ancien export."""
    owner = is_owner(db, user)
    data: dict = {
        "format": "geststock-export",
        "format_version": EXPORT_FORMAT_VERSION,
        "exported_at": now().isoformat(),
        "account": _row(user, skip=("password_hash", "token_version")),
        "memberships": [
            {"store_id": str(m.store_id), "role": m.role.value, "since": _value(m.created_at)}
            for m in db.scalars(select(StoreMembership).where(StoreMembership.user_id == user.id))
        ],
    }
    if not owner:
        data["activity"] = [
            _row(a) for a in db.scalars(select(AuditLog).where(AuditLog.user_id == user.id).order_by(AuditLog.created_at))
        ]
        return data

    org = user.organization
    stores = db.scalars(select(Store).where(Store.organization_id == org.id).order_by(Store.created_at)).all()
    data["organization"] = _row(org)
    data["stores"] = []
    for store in stores:
        sales = db.scalars(select(Sale).where(Sale.store_id == store.id).order_by(Sale.created_at)).all()
        sale_ids = [s.id for s in sales]
        data["stores"].append({
            **_row(store, skip=("sync_counter",)),
            "team": [
                {"user_id": str(u.id), "display_name": u.display_name, "role": m.role.value, "is_active": u.is_active}
                for u, m in db.execute(
                    select(User, StoreMembership).join(StoreMembership, StoreMembership.user_id == User.id)
                    .where(StoreMembership.store_id == store.id)
                ).all()
            ],
            "categories": [_row(c) for c in db.scalars(select(Category).where(Category.store_id == store.id))],
            "products": [_row(p) for p in db.scalars(select(Product).where(Product.store_id == store.id))],
            "stock_movements": [_row(m) for m in db.scalars(select(StockMovement).where(StockMovement.store_id == store.id).order_by(StockMovement.created_at))],
            "sales": [_row(s) for s in sales],
            "sale_items": [_row(i) for i in db.scalars(select(SaleItem).where(SaleItem.sale_id.in_(sale_ids)))] if sale_ids else [],
            "payment_history": [_row(h) for h in db.scalars(select(PaymentStatusHistory).where(PaymentStatusHistory.sale_id.in_(sale_ids)))] if sale_ids else [],
        })
    data["audit_log"] = [_row(a) for a in db.scalars(select(AuditLog).where(AuditLog.organization_id == org.id).order_by(AuditLog.created_at))]
    return data
