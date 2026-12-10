"""Statistiques anonymes de la plateforme, pour l'exploitant de GestStock.

Principes (annoncés dans la politique de confidentialité) :
- uniquement des **totaux toutes boutiques confondues** : aucune réponse ne contient d'identifiant,
  de nom de boutique, d'organisation ou de personne, ni de chiffre par boutique ;
- un total n'est affiché que s'il réunit au moins `PLATFORM_STATS_MIN_STORES` boutiques actives :
  en dessous, il reviendrait à montrer le chiffre d'affaires d'une boutique précise ;
- les organisations de test (`PLATFORM_STATS_EXCLUDE_ORG_IDS`) sont ignorées ;
- les mois écoulés sont figés dans `platform_monthly_stats` (si assez de boutiques), pour que
  l'historique ne baisse pas quand une organisation est effacée ;
- les compteurs d'utilisation de l'app (`usage_counts`) ne contiennent ni personne, ni boutique,
  ni identifiant de téléphone.
"""

import re
import unicodedata
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, delete, func, not_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    Organization,
    PaymentStatus,
    PlatformMonthlyStats,
    Product,
    Sale,
    SaleItem,
    SaleStatus,
    Store,
    UsageCount,
)
from app.services.reports import MONTHS, _evolution, period_bounds

# Un mois est figé quand il est terminé depuis ce délai : laisse le temps aux ventes faites hors
# ligne d'arriver sur le serveur.
SNAPSHOT_DELAY_DAYS = 15

USAGE_PLATFORMS = {"android", "ios", "web"}
USAGE_NAME = re.compile(r"^[A-Za-z0-9_:/\[\]().-]{1,80}$")
USAGE_VERSION = re.compile(r"^[0-9A-Za-z.+-]{1,20}$")
USAGE_MAX_DAYS = 35  # jours acceptés dans le passé (le téléphone garde ses compteurs hors ligne)
USAGE_MAX_NAMES = 200  # noms différents par jour et par envoi
USAGE_MAX_COUNT = 100_000  # par nom et par jour, au-delà la valeur est ramenée à ce plafond
ERROR_PREFIX = "erreur:"


def _utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def _month_start(d: date) -> date:
    return d.replace(day=1)


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def _excluded_org_ids() -> list[uuid.UUID]:
    out = []
    for raw in get_settings().platform_stats_exclude_org_ids:
        try:
            out.append(uuid.UUID(str(raw)))
        except ValueError:
            continue
    return out


def _scope():
    """Ventes prises en compte : toutes, sauf celles des organisations de test."""
    excluded = _excluded_org_ids()
    if not excluded:
        return []
    return [Sale.store_id.in_(select(Store.id).where(Store.organization_id.not_in(excluded)))]


# --------------------------------------------------------------------------- #
# Totaux de ventes
# --------------------------------------------------------------------------- #


def _raw_totals(db: Session, *conditions) -> dict:
    validated = Sale.status == SaleStatus.VALIDATED
    paid = and_(validated, Sale.payment_status == PaymentStatus.PAID)
    count, revenue, paid_amount, cancelled, stores = db.execute(
        select(
            func.count(Sale.id).filter(validated),
            func.coalesce(func.sum(Sale.total_amount).filter(validated), 0),
            func.coalesce(func.sum(Sale.total_amount).filter(paid), 0),
            func.count(Sale.id).filter(Sale.status == SaleStatus.CANCELLED),
            func.count(func.distinct(Sale.store_id)).filter(validated),
        ).where(*_scope(), *conditions)
    ).one()
    return {
        "sales_count": int(count),
        "revenue": int(revenue),
        "paid_amount": int(paid_amount),
        "cancelled_count": int(cancelled),
        "active_stores": int(stores),
    }


def _public(raw: dict) -> dict:
    """Masque les chiffres d'un total qui réunit trop peu de boutiques."""
    min_stores = get_settings().platform_stats_min_stores
    hidden = raw["active_stores"] < min_stores
    out = {"active_stores": raw["active_stores"], "hidden": hidden}
    for k in ("sales_count", "revenue", "paid_amount", "cancelled_count"):
        out[k] = None if hidden else raw[k]
    out["unpaid_amount"] = None if hidden else raw["revenue"] - raw["paid_amount"]
    out["average_basket"] = None if hidden or raw["sales_count"] == 0 else round(raw["revenue"] / raw["sales_count"])
    return out


def _in(start: datetime, end: datetime):
    return (Sale.occurred_at >= start, Sale.occurred_at < end)


def daily_series(db: Session, start: datetime, end: datetime) -> list[dict]:
    day = func.date(Sale.occurred_at)
    validated = Sale.status == SaleStatus.VALIDATED
    rows = db.execute(
        select(
            day,
            func.count(Sale.id).filter(validated),
            func.coalesce(func.sum(Sale.total_amount).filter(validated), 0),
            func.count(func.distinct(Sale.store_id)).filter(validated),
        )
        .where(*_scope(), *_in(start, end))
        .group_by(day)
    ).all()
    by_day = {str(d)[:10]: (int(c), int(a), int(s)) for d, c, a, s in rows}
    min_stores = get_settings().platform_stats_min_stores
    out, d = [], start.date()
    while d < end.date():
        c, a, s = by_day.get(d.isoformat(), (0, 0, 0))
        hidden = 0 < s < min_stores
        out.append({"day": d.isoformat(), "sales_count": None if hidden else c, "revenue": None if hidden else a, "hidden": hidden})
        d += timedelta(days=1)
    return out


def snapshot_closed_months(db: Session, today: date | None = None) -> int:
    """Fige les totaux des mois terminés depuis `SNAPSHOT_DELAY_DAYS` jours. Relançable."""
    today = today or datetime.now(timezone.utc).date()
    first = db.scalar(select(func.min(Sale.occurred_at)).where(*_scope()))
    if first is None:
        return 0
    done = set(db.scalars(select(PlatformMonthlyStats.month)).all())
    min_stores = get_settings().platform_stats_min_stores
    saved, month = 0, _month_start(first.date())
    while _next_month(month) + timedelta(days=SNAPSHOT_DELAY_DAYS) <= today:
        if month not in done:
            raw = _raw_totals(db, *_in(_utc(month), _utc(_next_month(month))))
            if raw["active_stores"] >= min_stores:
                db.add(PlatformMonthlyStats(month=month, **raw))
                saved += 1
        month = _next_month(month)
    db.commit()
    return saved


def all_time(db: Session) -> dict:
    """Depuis le lancement : mois figés + ventes des mois non figés encore présentes."""
    snaps = db.scalars(select(PlatformMonthlyStats).order_by(PlatformMonthlyStats.month)).all()
    not_frozen = [not_(and_(*_in(_utc(s.month), _utc(_next_month(s.month))))) for s in snaps]
    live = _raw_totals(db, *not_frozen)
    total = {k: live[k] + sum(getattr(s, k) for s in snaps) for k in ("sales_count", "revenue", "paid_amount", "cancelled_count")}
    # Boutiques réunies : au moins celles du mois figé le plus large, ou celles encore présentes.
    total["active_stores"] = max([live["active_stores"], *[s.active_stores for s in snaps]])
    out = _public(total)
    out["since"] = snaps[0].month.isoformat() if snaps else None
    return out


def organizations(db: Session, start: datetime, end: datetime) -> dict:
    excluded = _excluded_org_ids()
    scope = [Organization.id.not_in(excluded)] if excluded else []
    alive = [*scope, Organization.deletion_scheduled_for.is_(None)]
    return {
        "organizations": db.scalar(select(func.count(Organization.id)).where(*alive)) or 0,
        "stores": db.scalar(
            select(func.count(Store.id)).join(Organization, Store.organization_id == Organization.id).where(*alive, Store.is_archived.is_(False))
        ) or 0,
        "new_organizations": db.scalar(
            select(func.count(Organization.id)).where(*scope, Organization.created_at >= start, Organization.created_at < end)
        ) or 0,
    }


# --------------------------------------------------------------------------- #
# Classement des produits, toutes boutiques confondues
# --------------------------------------------------------------------------- #

BARCODE = re.compile(r"^\d{8,14}$")
TOP_PRODUCTS = 20


def product_key(name: str) -> str:
    """Nom comparable d'une boutique à l'autre : « Riz 5 kg », « RIZ-5KG » et « riz 5kg » → « riz5kg »."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", plain)


def top_products(db: Session, start: datetime, end: datetime, sort: str = "quantite", limit: int = TOP_PRODUCTS) -> dict:
    """Produits les plus vendus sur la période, regroupés entre boutiques.

    Regroupement : par code-barres (EAN/UPC) quand il existe, sinon par nom normalisé ; un produit
    sans code-barres rejoint le code-barres porté par le même nom ailleurs. **Anonymat** : un
    produit n'apparaît que s'il a été vendu par au moins `PLATFORM_STATS_MIN_STORES` boutiques
    (un produit propre à une boutique la désignerait)."""
    rows = db.execute(
        select(Sale.store_id, SaleItem.product_name, Product.barcode, func.sum(SaleItem.quantity), func.sum(SaleItem.line_total))
        .join(Sale, SaleItem.sale_id == Sale.id)
        .outerjoin(Product, SaleItem.product_id == Product.id)
        .where(*_scope(), *_in(start, end), Sale.status == SaleStatus.VALIDATED)
        .group_by(Sale.store_id, SaleItem.product_name, Product.barcode)
    ).all()

    # Nom normalisé → code-barres, quand ce nom n'est associé qu'à un seul code-barres
    barcodes_by_name: dict[str, set[str]] = defaultdict(set)
    for _store, name, barcode, _q, _a in rows:
        if barcode and BARCODE.match(barcode):
            barcodes_by_name[product_key(name)].add(barcode)

    groups: dict[str, dict] = {}
    for store, name, barcode, qty, amount in rows:
        nkey = product_key(name)
        if not nkey:
            continue
        if barcode and BARCODE.match(barcode):
            key = f"ean:{barcode}"
        elif len(barcodes_by_name.get(nkey, ())) == 1:
            key = f"ean:{next(iter(barcodes_by_name[nkey]))}"
        else:
            key = f"nom:{nkey}"
        g = groups.setdefault(key, {"stores": set(), "quantity": 0, "revenue": 0, "names": defaultdict(set), "name_qty": defaultdict(int)})
        g["stores"].add(store)
        g["quantity"] += int(qty or 0)
        g["revenue"] += int(amount or 0)
        g["names"][name.strip()].add(store)
        g["name_qty"][name.strip()] += int(qty or 0)

    min_stores = get_settings().platform_stats_min_stores
    shown = [g for g in groups.values() if len(g["stores"]) >= min_stores]
    order = (lambda g: (-g["revenue"], -g["quantity"])) if sort == "montant" else (lambda g: (-g["quantity"], -g["revenue"]))
    shown.sort(key=order)
    total_qty = sum(g["quantity"] for g in groups.values())
    items = []
    for rank, g in enumerate(shown[:limit], start=1):
        # Libellé : le nom employé par le plus de boutiques, puis le plus vendu
        label = min(g["names"], key=lambda n: (-len(g["names"][n]), -g["name_qty"][n], n))
        items.append({
            "rank": rank,
            "name": label,
            "quantity": g["quantity"],
            "revenue": g["revenue"],
            "stores": len(g["stores"]),
            "share_pct": round(g["quantity"] * 100 / total_qty, 1) if total_qty else 0.0,
        })
    return {"sort": sort, "min_stores": min_stores, "items": items, "products_hidden": len(groups) - len(shown)}


# --------------------------------------------------------------------------- #
# Utilisation de l'app
# --------------------------------------------------------------------------- #


def record_usage(db: Session, platform: str, app_version: str, days: dict[str, dict[str, int]]) -> int:
    """Ajoute des compteurs anonymes. Les entrées invalides sont ignorées sans erreur."""
    if platform not in USAGE_PLATFORMS or not USAGE_VERSION.match(app_version):
        return 0
    today = datetime.now(timezone.utc).date()
    added = 0
    for day_str, counts in list(days.items())[:USAGE_MAX_DAYS]:
        try:
            day = date.fromisoformat(day_str)
        except ValueError:
            continue
        if not (today - timedelta(days=USAGE_MAX_DAYS) <= day <= today):
            continue
        for name, n in list(counts.items())[:USAGE_MAX_NAMES]:
            if not USAGE_NAME.match(name) or not isinstance(n, int) or n <= 0:
                continue
            n = min(n, USAGE_MAX_COUNT)
            row = db.scalar(
                select(UsageCount).where(
                    UsageCount.day == day, UsageCount.platform == platform,
                    UsageCount.app_version == app_version, UsageCount.name == name,
                )
            )
            if row:
                row.count += n
            else:
                db.add(UsageCount(day=day, platform=platform, app_version=app_version, name=name, count=n))
                db.flush()
            added += n
    db.commit()
    return added


def usage_summary(db: Session, start: date, end: date, limit: int = 15) -> dict:
    in_period = (UsageCount.day >= start, UsageCount.day < end)
    total = func.sum(UsageCount.count)
    top = db.execute(
        select(UsageCount.name, total).where(*in_period, not_(UsageCount.name.startswith(ERROR_PREFIX)))
        .group_by(UsageCount.name).order_by(total.desc(), UsageCount.name).limit(limit)
    ).all()
    errors = db.execute(
        select(UsageCount.name, total).where(*in_period, UsageCount.name.startswith(ERROR_PREFIX))
        .group_by(UsageCount.name).order_by(total.desc(), UsageCount.name).limit(limit)
    ).all()
    platforms = db.execute(
        select(UsageCount.platform, total).where(*in_period, UsageCount.name == "app:ouverture").group_by(UsageCount.platform)
    ).all()
    versions = db.execute(
        select(UsageCount.app_version, total).where(*in_period, UsageCount.name == "app:ouverture")
        .group_by(UsageCount.app_version).order_by(total.desc())
    ).all()
    return {
        "top": [{"name": n, "count": int(c)} for n, c in top],
        "errors": [{"name": n[len(ERROR_PREFIX):], "count": int(c)} for n, c in errors],
        "app_opens_by_platform": {p: int(c) for p, c in platforms},
        "app_opens_by_version": {v: int(c) for v, c in versions},
    }


def purge_usage(db: Session) -> int:
    limit = datetime.now(timezone.utc).date() - timedelta(days=get_settings().usage_stats_retention_days)
    return db.execute(delete(UsageCount).where(UsageCount.day < limit)).rowcount


# --------------------------------------------------------------------------- #
# Rapport complet
# --------------------------------------------------------------------------- #


def build(db: Session, period: str, ref: date, products_sort: str = "quantite") -> dict:
    if period == "day":
        start, end = _utc(ref), _utc(ref + timedelta(days=1))
        prev = _utc(ref - timedelta(days=1))
        label = f"{ref.day}{'er' if ref.day == 1 else ''} {MONTHS[ref.month - 1]} {ref.year}"
    else:
        start, end, prev, label = period_bounds(period, ref)
    current = _raw_totals(db, *_in(start, end))
    previous = _raw_totals(db, *_in(prev, start))
    totals = _public(current)
    prev_public = _public(previous)
    totals["evolution_sales_pct"] = (
        None if totals["hidden"] or prev_public["hidden"] else _evolution(current["sales_count"], previous["sales_count"])
    )
    totals["evolution_revenue_pct"] = (
        None if totals["hidden"] or prev_public["hidden"] else _evolution(current["revenue"], previous["revenue"])
    )
    return {
        "period": period,
        "label": label,
        "from": start.isoformat(),
        "to": end.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "min_stores": get_settings().platform_stats_min_stores,
        "totals": totals,
        "previous": prev_public,
        "daily": daily_series(db, start, end) if period != "day" else [],
        "top_products": top_products(db, start, end, products_sort),
        "all_time": all_time(db),
        "accounts": organizations(db, start, end),
        "usage": usage_summary(db, start.date(), end.date()),
    }


def _fcfa(n: int | None) -> str:
    return "masqué" if n is None else f"{n:,}".replace(",", " ") + " FCFA"


def _num(n: int | None) -> str:
    return "masqué" if n is None else f"{n:,}".replace(",", " ")


def as_text(r: dict) -> str:
    """Version lisible pour le terminal (python -m app.jobs.platform_stats)."""
    t, a, acc = r["totals"], r["all_time"], r["accounts"]
    lines = [
        f"GestStock — statistiques anonymes — {r['label']}",
        "",
        f"Ventes validées      : {_num(t['sales_count'])}",
        f"Montant des ventes   : {_fcfa(t['revenue'])}",
        f"  dont payées        : {_fcfa(t['paid_amount'])}",
        f"  dont impayées      : {_fcfa(t['unpaid_amount'])}",
        f"Panier moyen         : {_fcfa(t['average_basket'])}",
        f"Ventes annulées      : {_num(t['cancelled_count'])}",
        f"Boutiques actives    : {t['active_stores']}",
    ]
    if t["evolution_sales_pct"] is not None or t["evolution_revenue_pct"] is not None:
        fmt = lambda v: "—" if v is None else f"{v:+.1f} %"  # noqa: E731
        lines.append(f"Évolution            : ventes {fmt(t['evolution_sales_pct'])}, montant {fmt(t['evolution_revenue_pct'])}")
    if t["hidden"]:
        lines.append(f"(Chiffres masqués : moins de {r['min_stores']} boutiques actives sur la période.)")
    lines += [
        "",
        "Depuis le lancement : "
        + (f"{_num(a['sales_count'])} ventes, {_fcfa(a['revenue'])}" if not a["hidden"] else f"masqué (moins de {r['min_stores']} boutiques)"),
        f"Comptes : {acc['organizations']} organisations, {acc['stores']} boutiques, {acc['new_organizations']} nouvelles inscriptions sur la période",
    ]
    if r["daily"]:
        lines += ["", "Par jour :"]
        for d in r["daily"]:
            if d["hidden"]:
                lines.append(f"  {d['day']}  masqué")
            elif d["sales_count"]:
                lines.append(f"  {d['day']}  {d['sales_count']:>6} ventes  {_fcfa(d['revenue'])}")
    tp = r["top_products"]
    lines += ["", f"Produits les plus vendus ({'par montant' if tp['sort'] == 'montant' else 'par quantité'}, vendus dans au moins {tp['min_stores']} boutiques) :"]
    if tp["items"]:
        for p in tp["items"]:
            lines.append(f"  {p['rank']:>2}. {p['name'][:40]:<40} {_num(p['quantity']):>8} vendus  {_fcfa(p['revenue']):>16}  {p['stores']} boutiques  {p['share_pct']} %")
    else:
        lines.append("  aucun produit vendu dans assez de boutiques sur la période")
    if tp["products_hidden"]:
        lines.append(f"  ({tp['products_hidden']} autres produits non affichés : vendus dans trop peu de boutiques)")
    u = r["usage"]
    if u["top"] or u["errors"]:
        lines += ["", "Utilisation de l'app (compteurs anonymes) :"]
        lines += [f"  {x['count']:>7}  {x['name']}" for x in u["top"]]
        if u["app_opens_by_platform"]:
            lines.append("  Ouvertures par plateforme : " + ", ".join(f"{k} {v}" for k, v in u["app_opens_by_platform"].items()))
        if u["errors"]:
            lines += ["  Erreurs :"] + [f"  {x['count']:>7}  {x['name']}" for x in u["errors"]]
    return "\n".join(lines)
