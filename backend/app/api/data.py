"""Lecture des données d'une boutique (produits, ventes, mouvements).

Toutes les écritures passent par /sync/push : une seule logique métier,
qu'on soit en ligne ou hors ligne."""

import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.core.deps import DbSession, StoreCtx
from app.models import PaymentStatus, PaymentStatusHistory, Product, Sale, StockMovement
from app.schemas import MovementOut, PaymentHistoryOut, ProductOut, SaleOut

router = APIRouter(prefix="/stores/{store_id}", tags=["Données boutique"])


@router.get("/products", response_model=list[ProductOut])
def list_products(
    access: StoreCtx,
    db: DbSession,
    q: str | None = None,
    barcode: str | None = None,
    include_archived: bool = False,
) -> list[Product]:
    stmt = select(Product).where(Product.store_id == access.store.id)
    if not include_archived:
        stmt = stmt.where(Product.is_archived.is_(False))
    if barcode:
        stmt = stmt.where(Product.barcode == barcode)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Product.name.ilike(like), Product.sku.ilike(like)))
    return list(db.scalars(stmt.order_by(Product.name)))


@router.get("/products/{product_id}/movements", response_model=list[MovementOut])
def product_movements(product_id: uuid.UUID, access: StoreCtx, db: DbSession) -> list[StockMovement]:
    product = db.get(Product, product_id)
    if product is None or product.store_id != access.store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    return list(
        db.scalars(
            select(StockMovement)
            .where(StockMovement.product_id == product_id)
            .order_by(StockMovement.occurred_at.desc())
        )
    )


@router.get("/sales", response_model=list[SaleOut])
def list_sales(
    access: StoreCtx,
    db: DbSession,
    payment_status: PaymentStatus | None = None,
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, le=500),
) -> list[Sale]:
    stmt = select(Sale).where(Sale.store_id == access.store.id)
    if payment_status:
        stmt = stmt.where(Sale.payment_status == payment_status)
    if date_from:
        stmt = stmt.where(Sale.occurred_at >= date_from)
    if date_to:
        stmt = stmt.where(Sale.occurred_at < date_to)
    return list(db.scalars(stmt.order_by(Sale.occurred_at.desc()).limit(limit)))


@router.get("/sales/{sale_id}", response_model=SaleOut)
def get_sale(sale_id: uuid.UUID, access: StoreCtx, db: DbSession) -> Sale:
    sale = db.get(Sale, sale_id)
    if sale is None or sale.store_id != access.store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vente introuvable")
    return sale


@router.get("/sales/{sale_id}/payment-history", response_model=list[PaymentHistoryOut])
def payment_history(sale_id: uuid.UUID, access: StoreCtx, db: DbSession) -> list[PaymentStatusHistory]:
    get_sale(sale_id, access, db)
    return list(
        db.scalars(
            select(PaymentStatusHistory)
            .where(PaymentStatusHistory.sale_id == sale_id)
            .order_by(PaymentStatusHistory.changed_at)
        )
    )
