"""Moteur de synchronisation côté serveur.

Principes :
1. Idempotence : chaque opération porte un `op_id` (UUID). Une opération déjà
   reçue n'est jamais rejouée ; le résultat mémorisé est renvoyé (`duplicate=True`).
2. Isolation : chaque opération s'exécute dans un SAVEPOINT. Un rejet n'annule
   pas les autres opérations du lot.
3. Aucune vente n'est perdue : une vente valide est toujours acceptée, même si
   elle fait passer le stock sous zéro (ventes simultanées hors ligne). Le
   serveur renvoie alors un avertissement NEGATIVE_STOCK.
4. Pas d'écrasement silencieux : la modification d'un produit ou d'une catégorie
   dont la version a changé sur le serveur produit un CONFLICT.
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import StoreAccess, resolve_store_access
from app.models import (
    Category,
    MovementType,
    PaymentStatus,
    PaymentStatusHistory,
    Product,
    Sale,
    SaleItem,
    SaleStatus,
    StockMovement,
    SyncOperation,
    SyncResultStatus,
    User,
    utcnow,
)
from app.schemas import (
    CategoryOut,
    CategoryUpsertPayload,
    MovementOut,
    ProductOut,
    ProductUpsertPayload,
    SaleCancelPayload,
    SaleCreatePayload,
    SaleMarkPaidPayload,
    SaleOut,
    StockMovementPayload,
    SyncOperationIn,
    SyncOpResult,
    SyncPullOut,
)
from app.services.common import audit, next_seq
from app.services.stock import record_movement


class OpError(Exception):
    """Rejet métier d'une opération (non rejouable tel quel)."""

    def __init__(self, message: str, server_entity: dict | None = None):
        super().__init__(message)
        self.server_entity = server_entity


class OpConflict(Exception):
    def __init__(self, message: str, server_entity: dict):
        super().__init__(message)
        self.server_entity = server_entity


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _dump(schema, obj) -> dict:
    return schema.model_validate(obj).model_dump(mode="json")


# --------------------------------------------------------------------------- #
# Gestionnaires d'opérations
# --------------------------------------------------------------------------- #


class Ctx:
    def __init__(self, db: Session, access: StoreAccess, device_id: str):
        self.db = db
        self.access = access
        self.store_id = access.store.id
        self.user = access.user
        self.device_id = device_id
        self.warnings: list[str] = []
        self.stock: dict[str, int] = {}
        self.server_version: int | None = None

    def audit(self, action: str, entity: str, entity_id: Any, data: dict | None = None):
        audit(
            self.db,
            organization_id=self.access.store.organization_id,
            store_id=self.store_id,
            user_id=self.user.id,
            action=action,
            entity=entity,
            entity_id=str(entity_id),
            data=data,
        )

    def movement(self, **kw) -> None:
        qty = record_movement(
            self.db, store_id=self.store_id, user_id=self.user.id, device_id=self.device_id, **kw
        )
        pid = str(kw["product_id"])
        self.stock[pid] = qty
        if qty < 0 and f"NEGATIVE_STOCK:{pid}" not in self.warnings:
            self.warnings.append(f"NEGATIVE_STOCK:{pid}")


def _get_product(ctx: Ctx, product_id: uuid.UUID) -> Product:
    product = ctx.db.get(Product, product_id)
    if product is None or product.store_id != ctx.store_id:
        raise OpError(f"Produit introuvable : {product_id}")
    return product


def _get_sale(ctx: Ctx, sale_id: uuid.UUID) -> Sale:
    sale = ctx.db.get(Sale, sale_id)
    if sale is None or sale.store_id != ctx.store_id:
        raise OpError(f"Vente introuvable : {sale_id}")
    return sale


def op_category_upsert(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("product.write")
    p = CategoryUpsertPayload.model_validate(raw)
    cat = ctx.db.get(Category, p.id)
    if cat is not None and cat.store_id != ctx.store_id:
        raise OpError("Identifiant de catégorie invalide")
    if cat is None:
        cat = Category(id=p.id, store_id=ctx.store_id, name=p.name, is_archived=p.is_archived, version=1)
        ctx.db.add(cat)
    else:
        if p.base_version is not None and p.base_version != cat.version:
            raise OpConflict("La catégorie a été modifiée sur un autre appareil", _dump(CategoryOut, cat))
        cat.name = p.name
        cat.is_archived = p.is_archived
        cat.version += 1
    cat.updated_at = utcnow()
    cat.server_seq = next_seq(ctx.db, ctx.store_id)
    try:
        ctx.db.flush()
    except IntegrityError as exc:
        raise OpError("Une catégorie porte déjà ce nom") from exc
    ctx.server_version = cat.version


def op_product_upsert(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("product.write")
    p = ProductUpsertPayload.model_validate(raw)
    db = ctx.db

    if p.category_id is not None:
        cat = db.get(Category, p.category_id)
        if cat is None or cat.store_id != ctx.store_id:
            raise OpError("Catégorie introuvable")

    product = db.get(Product, p.id)
    if product is not None and product.store_id != ctx.store_id:
        raise OpError("Identifiant de produit invalide")

    # Unicité SKU / code-barres dans la boutique (message explicite + fiche existante)
    for field, value, code in (("sku", p.sku, "DUPLICATE_SKU"), ("barcode", p.barcode, "DUPLICATE_BARCODE")):
        if value is None:
            continue
        other = db.scalar(
            select(Product).where(
                Product.store_id == ctx.store_id, getattr(Product, field) == value, Product.id != p.id
            )
        )
        if other is not None:
            raise OpError(code, server_entity=_dump(ProductOut, other))

    fields = p.model_dump(
        include={
            "name",
            "sku",
            "barcode",
            "category_id",
            "description",
            "purchase_price",
            "sale_price",
            "alert_threshold",
            "is_archived",
        }
    )
    now = utcnow()
    if product is None:
        product = Product(id=p.id, store_id=ctx.store_id, quantity=0, version=1, created_at=now, **fields)
        db.add(product)
        product.updated_at = now
        product.server_seq = next_seq(db, ctx.store_id)
        db.flush()
        ctx.audit("product.create", "product", p.id, {"name": p.name, "sku": p.sku})
        if p.initial_quantity > 0:
            ctx.movement(
                movement_id=p.initial_movement_id or uuid.uuid4(),
                product_id=p.id,
                type=MovementType.INITIAL,
                quantity=p.initial_quantity,
                occurred_at=now,
                reason="Quantité initiale",
            )
        else:
            ctx.stock[str(p.id)] = 0
        ctx.server_version = 1
        return

    if p.base_version is not None and p.base_version != product.version:
        raise OpConflict("Le produit a été modifié sur un autre appareil", _dump(ProductOut, product))

    changes = {k: v for k, v in fields.items() if getattr(product, k) != v}
    for k, v in changes.items():
        setattr(product, k, v)
    if changes:
        product.version += 1
        product.updated_at = now
        product.server_seq = next_seq(db, ctx.store_id)
        db.flush()
        ctx.audit("product.update", "product", p.id, {"fields": sorted(changes)})
    ctx.stock[str(p.id)] = product.quantity
    ctx.server_version = product.version


def op_stock_movement(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("stock.write")
    p = StockMovementPayload.model_validate(raw)
    _get_product(ctx, p.product_id)
    if ctx.db.get(StockMovement, p.id) is not None:
        return  # déjà enregistré (filet de sécurité en plus de l'op_id)
    ctx.movement(
        movement_id=p.id,
        product_id=p.product_id,
        type=p.type,
        quantity=p.quantity,
        occurred_at=_aware(p.occurred_at),
        reason=p.reason,
    )
    ctx.audit("stock.movement", "stock_movement", p.id, {"type": p.type.value, "quantity": p.quantity})


def op_sale_create(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("sale.create")
    p = SaleCreatePayload.model_validate(raw)
    db = ctx.db
    existing = db.get(Sale, p.id)
    if existing is not None:
        if existing.store_id != ctx.store_id:
            raise OpError("Identifiant de vente invalide")
        return  # vente déjà présente dans cette boutique : jamais de doublon

    products = {item.product_id: _get_product(ctx, item.product_id) for item in p.items}

    reference = p.reference
    clash = db.scalar(select(Sale.id).where(Sale.store_id == ctx.store_id, Sale.reference == reference))
    if clash is not None:
        reference = f"{p.reference}-{p.id.hex[:4].upper()}"
        ctx.warnings.append(f"REFERENCE_RENAMED:{reference}")

    occurred_at = _aware(p.occurred_at)
    total = sum(i.unit_price * i.quantity for i in p.items)
    paid = p.payment_status == PaymentStatus.PAID
    sale = Sale(
        id=p.id,
        store_id=ctx.store_id,
        reference=reference,
        status=SaleStatus.VALIDATED,
        payment_status=p.payment_status,
        payment_method=p.payment_method,
        total_amount=total,
        user_id=ctx.user.id,
        device_id=ctx.device_id,
        occurred_at=occurred_at,
        paid_at=occurred_at if paid else None,
        version=1,
        updated_at=utcnow(),
    )
    for i in p.items:
        sale.items.append(
            SaleItem(
                id=i.id,
                product_id=i.product_id,
                product_name=products[i.product_id].name,
                unit_price=i.unit_price,
                quantity=i.quantity,
                line_total=i.unit_price * i.quantity,
            )
        )
    db.add(sale)
    db.flush()
    for i in p.items:
        ctx.movement(
            movement_id=i.movement_id,
            product_id=i.product_id,
            type=MovementType.SALE,
            quantity=-i.quantity,
            occurred_at=occurred_at,
            sale_id=sale.id,
        )
    if paid:
        db.add(
            PaymentStatusHistory(
                sale_id=sale.id,
                from_status=PaymentStatus.UNPAID,
                to_status=PaymentStatus.PAID,
                payment_method=p.payment_method,
                user_id=ctx.user.id,
                changed_at=occurred_at,
            )
        )
    sale.server_seq = next_seq(db, ctx.store_id)
    ctx.audit("sale.create", "sale", sale.id, {"reference": reference, "total": total})


def op_sale_mark_paid(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("sale.mark_paid")
    p = SaleMarkPaidPayload.model_validate(raw)
    sale = _get_sale(ctx, p.sale_id)
    if sale.status == SaleStatus.CANCELLED:
        raise OpError("Impossible de marquer comme payée une vente annulée", _dump(SaleOut, sale))
    if sale.payment_status == PaymentStatus.PAID:
        return
    changed_at = _aware(p.changed_at)
    ctx.db.add(
        PaymentStatusHistory(
            sale_id=sale.id,
            from_status=PaymentStatus.UNPAID,
            to_status=PaymentStatus.PAID,
            payment_method=p.payment_method,
            user_id=ctx.user.id,
            changed_at=changed_at,
        )
    )
    sale.payment_status = PaymentStatus.PAID
    sale.payment_method = p.payment_method or sale.payment_method
    sale.paid_at = changed_at
    sale.version += 1
    sale.updated_at = utcnow()
    sale.server_seq = next_seq(ctx.db, ctx.store_id)
    ctx.audit("sale.mark_paid", "sale", sale.id, {"method": p.payment_method.value if p.payment_method else None})


def op_sale_cancel(ctx: Ctx, raw: dict) -> None:
    ctx.access.require("sale.cancel")
    p = SaleCancelPayload.model_validate(raw)
    sale = _get_sale(ctx, p.sale_id)
    if sale.status == SaleStatus.CANCELLED:
        return
    cancelled_at = _aware(p.cancelled_at)
    for item in sale.items:
        ctx.movement(
            movement_id=p.return_movements.get(item.id) or uuid.uuid4(),
            product_id=item.product_id,
            type=MovementType.SALE_CANCEL,
            quantity=item.quantity,
            occurred_at=cancelled_at,
            sale_id=sale.id,
            reason=p.reason or "Annulation de vente",
        )
    sale.status = SaleStatus.CANCELLED
    sale.cancelled_at = cancelled_at
    sale.cancelled_by = ctx.user.id
    sale.cancel_reason = p.reason
    sale.version += 1
    sale.updated_at = utcnow()
    sale.server_seq = next_seq(ctx.db, ctx.store_id)
    ctx.audit("sale.cancel", "sale", sale.id, {"reason": p.reason})


HANDLERS = {
    "category.upsert": op_category_upsert,
    "product.upsert": op_product_upsert,
    "stock.movement": op_stock_movement,
    "sale.create": op_sale_create,
    "sale.mark_paid": op_sale_mark_paid,
    "sale.cancel": op_sale_cancel,
}


# --------------------------------------------------------------------------- #
# Push
# --------------------------------------------------------------------------- #


def _stored_result(op: SyncOperation) -> SyncOpResult:
    data = dict(op.result or {})
    data.update(op_id=op.id, status=op.status.value, duplicate=True)
    return SyncOpResult.model_validate(data)


def apply_operation(db: Session, user: User, device_id: str, op: SyncOperationIn) -> SyncOpResult:
    existing = db.get(SyncOperation, op.op_id)
    if existing is not None:
        if resolve_store_access(db, user, existing.store_id) is None:
            return SyncOpResult(op_id=op.op_id, status="REJECTED", error="Identifiant d'opération invalide")
        return _stored_result(existing)

    access = resolve_store_access(db, user, op.store_id)
    if access is None:
        # Pas d'enregistrement : la boutique n'est pas accessible à cet utilisateur
        return SyncOpResult(op_id=op.op_id, status="REJECTED", error="Boutique introuvable ou accès refusé")

    ctx = Ctx(db, access, device_id)
    status = SyncResultStatus.APPLIED
    error: str | None = None
    server_entity: dict | None = None

    savepoint = db.begin_nested()
    try:
        HANDLERS[op.type](ctx, op.payload)
        db.flush()
    except OpConflict as exc:
        savepoint.rollback()
        status, error, server_entity = SyncResultStatus.CONFLICT, str(exc), exc.server_entity
    except OpError as exc:
        savepoint.rollback()
        status, error, server_entity = SyncResultStatus.REJECTED, str(exc), exc.server_entity
    except ValidationError as exc:
        savepoint.rollback()
        status, error = SyncResultStatus.REJECTED, f"Données invalides : {exc.errors()[0]['msg']}"
    except IntegrityError:
        savepoint.rollback()
        status, error = SyncResultStatus.REJECTED, "Conflit d'intégrité (doublon)"
    except HTTPException as exc:
        savepoint.rollback()
        status, error = SyncResultStatus.REJECTED, str(exc.detail)
    except Exception:
        savepoint.rollback()
        raise
    else:
        savepoint.commit()

    if status != SyncResultStatus.APPLIED:
        ctx.warnings, ctx.stock, ctx.server_version = [], {}, None

    result = SyncOpResult(
        op_id=op.op_id,
        status=status.value,
        error=error,
        warnings=ctx.warnings,
        stock=ctx.stock,
        server_version=ctx.server_version,
        server_entity=server_entity,
    )
    # Les conflits ne sont pas mémorisés : le client pourra renvoyer la même
    # opération après résolution (nouvelle base_version) sous le même op_id.
    if status != SyncResultStatus.CONFLICT:
        record = db.begin_nested()
        try:
            db.add(
                SyncOperation(
                    id=op.op_id,
                    store_id=op.store_id,
                    user_id=user.id,
                    device_id=device_id,
                    op_type=op.type,
                    payload=op.payload,
                    status=status,
                    result=result.model_dump(mode="json", exclude={"op_id", "status", "duplicate"}),
                    client_created_at=op.client_created_at,
                )
            )
            db.flush()
            record.commit()
        except IntegrityError:
            # Même op reçue en parallèle par une autre requête : on annule
            # notre application pour ne pas l'appliquer deux fois.
            record.rollback()
            db.rollback()
            existing = db.get(SyncOperation, op.op_id)
            return _stored_result(existing) if existing else result
    db.commit()
    return result


def push(db: Session, user: User, device_id: str, operations: list[SyncOperationIn]) -> list[SyncOpResult]:
    limit = get_settings().sync_max_batch
    return [apply_operation(db, user, device_id, op) for op in operations[:limit]]


# --------------------------------------------------------------------------- #
# Pull
# --------------------------------------------------------------------------- #


def pull(db: Session, access: StoreAccess, since: int) -> SyncPullOut:
    limit = get_settings().sync_pull_limit
    store_id = access.store.id
    db.refresh(access.store)
    upper = access.store.sync_counter

    def fetch(model):
        return list(
            db.scalars(
                select(model)
                .where(model.store_id == store_id, model.server_seq > since, model.server_seq <= upper)
                .order_by(model.server_seq)
                .limit(limit + 1)
            )
        )

    data = {
        "categories": fetch(Category),
        "products": fetch(Product),
        "sales": fetch(Sale),
        "movements": fetch(StockMovement),
    }
    # Si une liste est tronquée, on ramène le curseur au plus petit dernier
    # numéro reçu pour ne rien sauter au prochain appel.
    truncated = [rows[limit - 1].server_seq for rows in data.values() if len(rows) > limit]
    cursor = min(truncated) if truncated else upper
    if truncated:
        data = {k: [r for r in rows if r.server_seq <= cursor] for k, rows in data.items()}

    return SyncPullOut(
        store_id=store_id,
        cursor=cursor,
        has_more=bool(truncated),
        categories=[CategoryOut.model_validate(r) for r in data["categories"]],
        products=[ProductOut.model_validate(r) for r in data["products"]],
        sales=[SaleOut.model_validate(r) for r in data["sales"]],
        movements=[MovementOut.model_validate(r) for r in data["movements"]],
        server_time=utcnow(),
    )
