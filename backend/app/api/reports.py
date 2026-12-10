from collections import defaultdict
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import case, func, select

from app.core.deps import DbSession, StoreCtx
from app.models import PaymentStatus, Product, Sale, SaleItem, SaleStatus
from app.schemas import (
    AuditPageOut,
    DailyPoint,
    PeriodReportOut,
    RankedProduct,
    ReportSummary,
    TopProduct,
    TopProductsReport,
)
from app.services import audit_view, report_export
from app.services.reports import build_period_report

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


MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre"]


def period_bounds(period: str, year: int, month: int | None) -> tuple[datetime, datetime, datetime]:
    """Renvoie (début, fin exclue, début de la période précédente), en UTC.
    La Côte d'Ivoire est à UTC+0 toute l'année : pas de décalage à gérer."""
    if period == "year":
        return (datetime(year, 1, 1, tzinfo=timezone.utc), datetime(year + 1, 1, 1, tzinfo=timezone.utc),
                datetime(year - 1, 1, 1, tzinfo=timezone.utc))
    assert month is not None
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=timezone.utc)
    prev = datetime(year - (month == 1), (month - 2) % 12 + 1, 1, tzinfo=timezone.utc)
    return start, end, prev


@router.get("/top-products", response_model=TopProductsReport)
def top_products(
    access: StoreCtx,
    db: DbSession,
    period: Literal["month", "year"] = "month",
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    limit: int = Query(default=10, ge=1, le=100),
) -> TopProductsReport:
    """Produits les plus vendus sur un mois ou une année (ventes validées uniquement)."""
    access.require("reports.read")
    now = datetime.now(timezone.utc)
    year = year or now.year
    if period == "month":
        month = month or now.month
    elif month is not None:
        raise HTTPException(422, "Le mois ne s'utilise qu'avec period=month")
    start, end, prev_start = period_bounds(period, year, month)

    def ranking(frm: datetime, to: datetime):
        return db.execute(
            select(
                SaleItem.product_id,
                func.max(SaleItem.product_name),
                func.sum(SaleItem.quantity),
                func.sum(SaleItem.line_total),
                func.count(func.distinct(SaleItem.sale_id)),
            )
            .join(Sale, Sale.id == SaleItem.sale_id)
            .where(
                Sale.store_id == access.store.id,
                Sale.status == SaleStatus.VALIDATED,
                Sale.occurred_at >= frm,
                Sale.occurred_at < to,
            )
            .group_by(SaleItem.product_id)
            .order_by(func.sum(SaleItem.quantity).desc(), func.sum(SaleItem.line_total).desc())
        ).all()

    rows = ranking(start, end)
    previous = {pid: int(q) for pid, _, q, _, _ in ranking(prev_start, start)}
    total_quantity = sum(int(r[2]) for r in rows)
    total_amount = sum(int(r[3]) for r in rows)
    label = str(year) if period == "year" else f"{MONTHS[month - 1].capitalize()} {year}"
    return TopProductsReport(
        period=period,
        label=label,
        period_from=start,
        period_to=end,
        total_quantity=total_quantity,
        total_amount=total_amount,
        products=[
            RankedProduct(
                rank=i + 1,
                product_id=pid,
                name=name,
                quantity=int(q),
                amount=int(a),
                sales_count=int(n),
                share=round(int(a) / total_amount, 4) if total_amount else 0.0,
                previous_quantity=previous.get(pid, 0),
            )
            for i, (pid, name, q, a, n) in enumerate(rows[:limit])
        ],
    )


PeriodParam = Literal["week", "month"]


def _ref_date(value: date | None) -> date:
    return value or datetime.now(timezone.utc).date()


@router.get("/period", response_model=PeriodReportOut)
def period_report(
    access: StoreCtx,
    db: DbSession,
    period: PeriodParam = "week",
    day: date | None = Query(default=None, alias="date", description="Un jour quelconque de la période (défaut : aujourd'hui)"),
) -> PeriodReportOut:
    """Rapport de la semaine (lundi → dimanche) ou du mois contenant `date`, comparé à la période précédente."""
    access.require("reports.read")
    r = build_period_report(db, access.store, period, _ref_date(day))
    data = asdict(r)
    data.pop("sales")
    return PeriodReportOut(**data)


@router.get(
    "/period/export",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {}}}},
)
def period_export(
    access: StoreCtx,
    db: DbSession,
    period: PeriodParam = "week",
    day: date | None = Query(default=None, alias="date"),
    fmt: Literal["pdf", "xlsx"] = Query(default="pdf", alias="format"),
) -> Response:
    """Le même rapport en PDF (à lire, imprimer) ou en Excel (avec le détail de chaque vente).

    Réservé aux offres dont `features.export` est vrai (configurable en base, sans redéploiement)."""
    access.require("reports.read")
    if not (access.user.organization.plan.features or {}).get("export"):
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, "L'export PDF et Excel n'est pas inclus dans votre offre")
    r = build_period_report(db, access.store, period, _ref_date(day), include_sales=fmt == "xlsx")
    if fmt == "pdf":
        content, media = report_export.to_pdf(r), "application/pdf"
    else:
        content, media = report_export.to_xlsx(r), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="{report_export.file_name(r, fmt)}"'})


audit_router = APIRouter(prefix="/stores/{store_id}/audit", tags=["Rapports"])


@audit_router.get("", response_model=AuditPageOut)
def audit_log(
    access: StoreCtx,
    db: DbSession,
    category: Literal["ventes", "stock", "equipe", "compte"] | None = None,
    before: datetime | None = Query(default=None, description="Page suivante : valeur next_before de la page précédente"),
    limit: int = Query(default=50, ge=1, le=200),
) -> AuditPageOut:
    """Journal des actions de la boutique (propriétaire), du plus récent au plus ancien."""
    access.require("audit.read")
    items, next_before = audit_view.list_entries(db, access.store, category, before, limit)
    return AuditPageOut(items=items, next_before=next_before)
