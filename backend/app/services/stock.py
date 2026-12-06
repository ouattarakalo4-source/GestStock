import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import MovementType, Product, StockMovement
from app.services.common import next_seq


def record_movement(
    db: Session,
    *,
    movement_id: uuid.UUID,
    store_id: uuid.UUID,
    product_id: uuid.UUID,
    type: MovementType,
    quantity: int,
    user_id: uuid.UUID,
    occurred_at: datetime,
    device_id: str | None = None,
    reason: str | None = None,
    sale_id: uuid.UUID | None = None,
) -> int:
    """Ajoute un mouvement au journal et met à jour le cache `Product.quantity`
    de façon atomique. Retourne la nouvelle quantité serveur."""
    db.add(
        StockMovement(
            id=movement_id,
            store_id=store_id,
            product_id=product_id,
            type=type,
            quantity=quantity,
            reason=reason,
            sale_id=sale_id,
            user_id=user_id,
            device_id=device_id,
            occurred_at=occurred_at,
            server_seq=next_seq(db, store_id),
        )
    )
    # Incrément SQL (pas de lecture-modification-écriture en Python) :
    # résiste aux ventes simultanées venant de plusieurs appareils.
    db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(quantity=Product.quantity + quantity, server_seq=next_seq(db, store_id))
    )
    db.flush()
    return db.scalar(select(Product.quantity).where(Product.id == product_id))


def recompute_quantity(db: Session, product_id: uuid.UUID) -> int:
    """Recalcule le stock depuis le journal (contrôle d'intégrité)."""
    total = db.scalar(
        select(func.coalesce(func.sum(StockMovement.quantity), 0)).where(StockMovement.product_id == product_id)
    )
    return int(total or 0)
