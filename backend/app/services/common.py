import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import AuditLog, Store, SubscriptionPlan, utcnow

DEFAULT_PLANS = [
    {
        "code": "free",
        "name": "GestStock Gratuit",
        "max_stores": 1,
        "max_users_per_store": 2,
        "features": {"advanced_reports": False, "export": False},
        "is_default": True,
    },
    {
        "code": "premium",
        "name": "GestStock Premium",
        "max_stores": 10,
        "max_users_per_store": 10,
        "features": {"advanced_reports": True, "export": True},
        "is_default": False,
    },
]


def ensure_default_plans(db: Session) -> None:
    """Crée les forfaits par défaut s'ils n'existent pas. Les limites restent
    modifiables en base sans redéploiement."""
    existing = {p.code for p in db.scalars(select(SubscriptionPlan))}
    for plan in DEFAULT_PLANS:
        if plan["code"] not in existing:
            db.add(SubscriptionPlan(**plan))
    db.commit()


def get_default_plan(db: Session) -> SubscriptionPlan:
    plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.is_default.is_(True)))
    if plan is None:
        ensure_default_plans(db)
        plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.is_default.is_(True)))
    assert plan is not None
    return plan


def next_seq(db: Session, store_id: uuid.UUID) -> int:
    """Incrémente le compteur de synchronisation de la boutique.

    L'UPDATE pose un verrou de ligne (PostgreSQL) jusqu'au commit : deux
    transactions concurrentes sur la même boutique obtiennent des valeurs
    strictement croissantes, ce qui rend le curseur de pull fiable.
    """
    db.execute(update(Store).where(Store.id == store_id).values(sync_counter=Store.sync_counter + 1))
    return db.scalar(select(Store.sync_counter).where(Store.id == store_id))


def audit(
    db: Session,
    *,
    organization_id: uuid.UUID,
    action: str,
    entity: str,
    entity_id: str | None = None,
    store_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    data: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=organization_id,
            store_id=store_id,
            user_id=user_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            data=data or {},
            created_at=utcnow(),
        )
    )
