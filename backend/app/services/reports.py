"""Rapports de la semaine et du mois (T25) : une seule fonction de calcul, réutilisée par l'API,
l'export PDF et l'export Excel (T24) — les trois montrent toujours les mêmes chiffres.

Règles :
- seules les ventes VALIDÉES comptent dans le chiffre d'affaires ; les annulées sont comptées à part ;
- la Côte d'Ivoire est à UTC+0 toute l'année : les bornes de période sont en UTC, sans décalage ;
- la semaine va du lundi au dimanche (norme ISO).
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import MovementType, PaymentMethod, PaymentStatus, Product, Sale, SaleItem, SaleStatus, StockMovement, Store, User

MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre"]
DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

PAYMENT_LABEL = {
    PaymentMethod.CASH: "Espèces",
    PaymentMethod.WAVE: "Wave",
    PaymentMethod.ORANGE_MONEY: "Orange Money",
    PaymentMethod.MTN_MOMO: "MTN MoMo",
    PaymentMethod.MOOV_MONEY: "Moov Money",
    PaymentMethod.TRANSFER: "Virement",
    PaymentMethod.OTHER: "Autre",
}
MOVEMENT_LABEL = {
    MovementType.INITIAL: "Stock initial",
    MovementType.IN: "Entrées",
    MovementType.OUT: "Sorties hors vente",
    MovementType.ADJUSTMENT: "Ajustements d'inventaire",
    MovementType.SALE: "Ventes",
    MovementType.SALE_CANCEL: "Retours d'annulation",
}


def _utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def period_bounds(period: str, ref: date) -> tuple[datetime, datetime, datetime, str]:
    """(début, fin exclue, début de la période précédente, libellé)."""
    if period == "week":
        start = ref - timedelta(days=ref.weekday())
        end = start + timedelta(days=7)
        last = end - timedelta(days=1)
        if start.month == last.month:
            label = f"Semaine du {start.day} au {last.day} {MONTHS[last.month - 1]} {last.year}"
        else:
            label = f"Semaine du {start.day} {MONTHS[start.month - 1]} au {last.day} {MONTHS[last.month - 1]} {last.year}"
        return _utc(start), _utc(end), _utc(start - timedelta(days=7)), label
    start = ref.replace(day=1)
    end = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    prev = date(start.year - (start.month == 1), (start.month - 2) % 12 + 1, 1)
    return _utc(start), _utc(end), _utc(prev), f"{MONTHS[start.month - 1].capitalize()} {start.year}"


def _evolution(current: int, previous: int) -> float | None:
    """Évolution en % par rapport à la période précédente (None si elle était à 0)."""
    return None if previous == 0 else round((current - previous) * 100 / previous, 1)


@dataclass
class PeriodReport:
    store_name: str
    period: str
    label: str
    period_from: datetime
    period_to: datetime
    generated_at: datetime
    sales_count: int = 0
    sales_amount: int = 0
    paid_amount: int = 0
    unpaid_amount: int = 0
    average_basket: int = 0
    items_sold: int = 0
    cancelled_count: int = 0
    cancelled_amount: int = 0
    previous_sales_count: int = 0
    previous_sales_amount: int = 0
    evolution_amount_pct: float | None = None
    evolution_count_pct: float | None = None
    days: list[dict] = field(default_factory=list)  # {day, label, count, amount}
    payment_methods: list[dict] = field(default_factory=list)  # {method, label, count, amount}
    sellers: list[dict] = field(default_factory=list)  # {name, count, amount}
    top_products: list[dict] = field(default_factory=list)  # {rank, name, quantity, amount, share}
    movements: list[dict] = field(default_factory=list)  # {type, label, count, quantity}
    products_count: int = 0
    out_of_stock_count: int = 0
    low_stock_count: int = 0
    stock_value_purchase: int = 0
    stock_value_sale: int = 0
    sales: list[dict] = field(default_factory=list)  # détail, seulement pour les exports


def build_period_report(db: Session, store: Store, period: str, ref: date, include_sales: bool = False) -> PeriodReport:
    start, end, prev_start, label = period_bounds(period, ref)
    sid = store.id
    in_period = (Sale.store_id == sid, Sale.occurred_at >= start, Sale.occurred_at < end)
    validated = Sale.status == SaleStatus.VALIDATED
    r = PeriodReport(store_name=store.name, period=period, label=label, period_from=start, period_to=end,
                     generated_at=datetime.now(timezone.utc))

    count, amount, paid, cancelled, cancelled_amount = db.execute(
        select(
            func.count(Sale.id).filter(validated),
            func.coalesce(func.sum(Sale.total_amount).filter(validated), 0),
            func.coalesce(func.sum(case((Sale.payment_status == PaymentStatus.PAID, Sale.total_amount), else_=0)).filter(validated), 0),
            func.count(Sale.id).filter(Sale.status == SaleStatus.CANCELLED),
            func.coalesce(func.sum(Sale.total_amount).filter(Sale.status == SaleStatus.CANCELLED), 0),
        ).where(*in_period)
    ).one()
    r.sales_count, r.sales_amount, r.paid_amount = int(count), int(amount), int(paid)
    r.unpaid_amount = r.sales_amount - r.paid_amount
    r.cancelled_count, r.cancelled_amount = int(cancelled), int(cancelled_amount)
    r.average_basket = r.sales_amount // r.sales_count if r.sales_count else 0

    prev_count, prev_amount = db.execute(
        select(func.count(Sale.id), func.coalesce(func.sum(Sale.total_amount), 0))
        .where(Sale.store_id == sid, Sale.occurred_at >= prev_start, Sale.occurred_at < start, validated)
    ).one()
    r.previous_sales_count, r.previous_sales_amount = int(prev_count), int(prev_amount)
    r.evolution_amount_pct = _evolution(r.sales_amount, r.previous_sales_amount)
    r.evolution_count_pct = _evolution(r.sales_count, r.previous_sales_count)

    # Jour par jour (agrégé en Python : portable PostgreSQL / SQLite)
    daily: dict[date, list[int]] = defaultdict(lambda: [0, 0])
    for occurred_at, total in db.execute(select(Sale.occurred_at, Sale.total_amount).where(*in_period, validated)):
        daily[occurred_at.date()][0] += 1
        daily[occurred_at.date()][1] += total
    d = start.date()
    while d < end.date():
        c, a = daily.get(d, [0, 0])
        r.days.append({"day": d.isoformat(), "label": f"{DAYS[d.weekday()].capitalize()} {d.day}", "count": c, "amount": a})
        d += timedelta(days=1)

    # Moyens de paiement (ventes payées) ; les impayées à part
    for method, c, a in db.execute(
        select(Sale.payment_method, func.count(Sale.id), func.sum(Sale.total_amount))
        .where(*in_period, validated, Sale.payment_status == PaymentStatus.PAID)
        .group_by(Sale.payment_method)
        .order_by(func.sum(Sale.total_amount).desc())
    ):
        r.payment_methods.append({"method": method.value if method else None, "label": PAYMENT_LABEL.get(method, "Non précisé"),
                                  "count": int(c), "amount": int(a)})
    unpaid_count = db.scalar(select(func.count(Sale.id)).where(*in_period, validated, Sale.payment_status == PaymentStatus.UNPAID)) or 0
    if unpaid_count:
        r.payment_methods.append({"method": "UNPAID", "label": "Impayées", "count": int(unpaid_count), "amount": r.unpaid_amount})

    # Vendeurs
    for name, c, a in db.execute(
        select(User.display_name, func.count(Sale.id), func.sum(Sale.total_amount))
        .join(User, User.id == Sale.user_id)
        .where(*in_period, validated)
        .group_by(User.id, User.display_name)
        .order_by(func.sum(Sale.total_amount).desc())
    ):
        r.sellers.append({"name": name, "count": int(c), "amount": int(a)})

    # Produits les plus vendus
    rows = db.execute(
        select(func.max(SaleItem.product_name), func.sum(SaleItem.quantity), func.sum(SaleItem.line_total))
        .join(Sale, Sale.id == SaleItem.sale_id)
        .where(*in_period, validated)
        .group_by(SaleItem.product_id)
        .order_by(func.sum(SaleItem.line_total).desc(), func.sum(SaleItem.quantity).desc())
    ).all()
    r.items_sold = sum(int(q) for _, q, _ in rows)
    r.top_products = [
        {"rank": i + 1, "name": n, "quantity": int(q), "amount": int(a),
         "share": round(int(a) / r.sales_amount, 4) if r.sales_amount else 0.0}
        for i, (n, q, a) in enumerate(rows[:10])
    ]

    # Mouvements de stock de la période
    for mtype, c, q in db.execute(
        select(StockMovement.type, func.count(StockMovement.id), func.sum(StockMovement.quantity))
        .where(StockMovement.store_id == sid, StockMovement.occurred_at >= start, StockMovement.occurred_at < end)
        .group_by(StockMovement.type)
    ):
        r.movements.append({"type": mtype.value, "label": MOVEMENT_LABEL[mtype], "count": int(c), "quantity": int(q)})
    r.movements.sort(key=lambda m: list(MovementType).index(MovementType(m["type"])))

    # État du stock aujourd'hui
    stock = db.execute(
        select(
            func.count(Product.id),
            func.count(Product.id).filter(Product.quantity <= 0),
            func.count(Product.id).filter(Product.quantity > 0, Product.quantity <= Product.alert_threshold),
            func.coalesce(func.sum(case((Product.quantity > 0, Product.quantity * Product.purchase_price), else_=0)), 0),
            func.coalesce(func.sum(case((Product.quantity > 0, Product.quantity * Product.sale_price), else_=0)), 0),
        ).where(Product.store_id == sid, Product.is_archived.is_(False))
    ).one()
    (r.products_count, r.out_of_stock_count, r.low_stock_count,
     r.stock_value_purchase, r.stock_value_sale) = (int(x) for x in stock)

    if include_sales:
        for s, seller in db.execute(
            select(Sale, User.display_name).join(User, User.id == Sale.user_id)
            .where(*in_period).order_by(Sale.occurred_at)
        ):
            r.sales.append({
                "occurred_at": s.occurred_at,
                "reference": s.reference,
                "seller": seller,
                "amount": s.total_amount,
                "status": "Annulée" if s.status == SaleStatus.CANCELLED else "Validée",
                "payment": "Payée" if s.payment_status == PaymentStatus.PAID else "Impayée",
                "method": PAYMENT_LABEL.get(s.payment_method, "") if s.payment_method else "",
                "cancel_reason": s.cancel_reason or "",
            })
    return r
