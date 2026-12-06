from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query
from sqlalchemy import case, func, select

from app.core.deps import DbSession, StoreCtx
from app.models import PaymentStatus, Product, Sale, SaleItem, SaleStatus
from app.schemas import DailyPoint, ReportSummary, TopProduct

router = APIRouter(prefix="/stores/{store_id}/reports", tags=["Rapports"])


@router.get("/summary", response_model=ReportSummary)
def summary(
    access: StoreCtx,
    db: DbSession,
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
) -> ReportSummary:
    access.require("reports.read")
    store_id = access.store.id
    now = datetime.now(timezone.utc)
    date_to = date_to or now
    date_from = date_from or (date_to - timedelta(days=7))

    in_period = (Sale.store_id == store_id, Sale.occurred_at >= date_from, Sale.occurred_at < date_to)
    validated = Sale.status == SaleStatus.VALIDATED

    totals = db.execute(
        select(
            func.count(Sale.id).filter(validated),
            func.coalesce(func.sum(Sale.total_amount).filter(validated), 0),
            func.coalesce(
                func.sum(case((Sale.payment_status == PaymentStatus.PAID, Sale.total_amount), else_=0)).filter(validated), 0
            ),
            func.count(Sale.id).filter(Sale.status == SaleStatus.CANCELLED),
        ).where(*in_period)
    ).one()
    sales_count, sales_amount, paid_amount, cancelled = (int(x or 0) for x in totals)

    active = (Product.store_id == store_id, Product.is_archived.is_(False))
    stock = db.execute(
        select(
            func.count(Product.id),
            func.count(Product.id).filter(Product.quantity <= 0),
            func.count(Product.id).filter(Product.quantity > 0, Product.quantity <= Product.alert_threshold),
            func.coalesce(func.sum(case((Product.quantity > 0, Product.quantity * Product.purchase_price), else_=0)), 0),
            func.coalesce(func.sum(case((Product.quantity > 0, Product.quantity * Product.sale_price), else_=0)), 0),
        ).where(*active)
    ).one()

    top = db.execute(
        select(
            SaleItem.product_id,
            func.max(SaleItem.product_name),
            func.sum(SaleItem.quantity),
            func.sum(SaleItem.line_total),
        )
        .join(Sale, Sale.id == SaleItem.sale_id)
        .where(*in_period, validated)
        .group_by(SaleItem.product_id)
        .order_by(func.sum(SaleItem.quantity).desc())
        .limit(5)
    ).all()

    # Agrégation journalière en Python : portable PostgreSQL / SQLite
    daily: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for occurred_at, amount in db.execute(select(Sale.occurred_at, Sale.total_amount).where(*in_period, validated)):
        key = occurred_at.date().isoformat()
        daily[key][0] += amount
        daily[key][1] += 1
    days = []
    d = date_from.date()
    while d <= (date_to - timedelta(microseconds=1)).date():
        amount, count = daily.get(d.isoformat(), [0, 0])
        days.append(DailyPoint(day=d.isoformat(), amount=amount, count=count))
        d += timedelta(days=1)

    return ReportSummary(
        period_from=date_from,
        period_to=date_to,
        sales_count=sales_count,
        sales_amount=sales_amount,
        paid_amount=paid_amount,
        unpaid_amount=sales_amount - paid_amount,
        cancelled_count=cancelled,
        products_count=int(stock[0]),
        out_of_stock_count=int(stock[1]),
        low_stock_count=int(stock[2]),
        stock_value_purchase=int(stock[3]),
        stock_value_sale=int(stock[4]),
        top_products=[TopProduct(product_id=p, name=n, quantity=int(q), amount=int(a)) for p, n, q, a in top],
        daily=days,
    )
