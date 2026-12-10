"""Consultation du journal d'audit par le propriétaire (T25) : libellés lisibles en français."""

import uuid
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Product, StockMovement, Store, User
from app.services.reports import MOVEMENT_LABEL, PAYMENT_LABEL, MovementType, PaymentMethod

CATEGORIES = {
    "ventes": ("sale.",),
    "stock": ("product.", "stock."),
    "equipe": ("member.",),
    "compte": ("account.", "password.", "organization.", "store."),
}

ROLE_FR = {"OWNER": "propriétaire", "MANAGER": "gérant", "CASHIER": "caissier"}
FIELD_FR = {"name": "nom", "sale_price": "prix de vente", "purchase_price": "prix d'achat", "barcode": "code-barres",
            "sku": "référence", "alert_threshold": "seuil d'alerte", "category_id": "catégorie", "is_archived": "archivage",
            "unit": "unité", "description": "description"}


def _fcfa(n) -> str:
    try:
        return f"{int(n):,}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return ""


def describe(action: str, data: dict, extra: dict) -> tuple[str, str]:
    """(libellé, détail) pour une entrée du journal."""
    d = data or {}
    match action:
        case "sale.create":
            return "Vente enregistrée", f"{d.get('reference', '')} · {_fcfa(d.get('total'))}".strip(" ·")
        case "sale.mark_paid":
            m = d.get("method")
            return "Vente encaissée", PAYMENT_LABEL.get(PaymentMethod(m), m) if m else ""
        case "sale.cancel":
            return "Vente annulée", f"Motif : {d['reason']}" if d.get("reason") else ""
        case "product.create":
            return "Produit créé", d.get("name", "")
        case "product.update":
            fields = ", ".join(FIELD_FR.get(f, f) for f in d.get("fields", []))
            return "Produit modifié", f"{extra.get('product', '')} · {fields}".strip(" ·")
        case "stock.movement":
            t = d.get("type")
            label = MOVEMENT_LABEL.get(MovementType(t), t) if t else "Mouvement"
            q = d.get("quantity")
            return "Mouvement de stock", f"{extra.get('product', '')} · {label} {q:+d}".strip(" ·") if isinstance(q, int) else label
        case "member.add":
            return "Membre ajouté", ROLE_FR.get(d.get("role"), "")
        case "member.role_change":
            return "Rôle modifié", f"{ROLE_FR.get(d.get('from'), '')} → {ROLE_FR.get(d.get('to'), '')}"
        case "member.deactivate":
            return "Compte désactivé", ""
        case "member.reactivate":
            return "Compte réactivé", ""
        case "account.register":
            return "Compte créé", ""
        case "account.rename":
            return "Nom modifié", ""
        case "account.contact_change":
            return "Téléphone ou e-mail modifié", "par SMS" if d.get("channel") == "sms" else "par e-mail"
        case "account.password_change":
            return "Mot de passe changé", ""
        case "password.reset_requested":
            return "Code de mot de passe oublié demandé", ""
        case "password.reset":
            return "Mot de passe réinitialisé", ""
        case "account.export":
            return "Données téléchargées", ""
        case "account.delete":
            return "Compte supprimé", ""
        case "organization.deletion_scheduled":
            return "Suppression de l'organisation programmée", ""
        case "organization.deletion_cancelled":
            return "Suppression de l'organisation annulée", ""
        case "store.create":
            return "Boutique créée", d.get("name", "")
        case "store.update":
            return "Boutique modifiée", ""
    return action, ""


def list_entries(db: Session, store: Store, category: str | None, before: datetime | None, limit: int) -> tuple[list[dict], datetime | None]:
    q = (
        select(AuditLog, User.display_name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(
            AuditLog.organization_id == store.organization_id,
            or_(AuditLog.store_id == store.id, AuditLog.store_id.is_(None)),
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit + 1)
    )
    if category:
        q = q.where(or_(*[AuditLog.action.startswith(p) for p in CATEGORIES[category]]))
    if before:
        q = q.where(AuditLog.created_at < before)
    rows = db.execute(q).all()
    has_more = len(rows) > limit
    rows = rows[:limit]

    # Noms de produits pour les modifications et mouvements (une requête de chaque)
    product_ids = {uuid.UUID(a.entity_id) for a, _ in rows if a.action == "product.update" and a.entity_id}
    movement_ids = {uuid.UUID(a.entity_id) for a, _ in rows if a.action == "stock.movement" and a.entity_id}
    names: dict[str, str] = {}
    if product_ids:
        names |= {str(i): n for i, n in db.execute(select(Product.id, Product.name).where(Product.id.in_(product_ids)))}
    if movement_ids:
        names |= {str(i): n for i, n in db.execute(
            select(StockMovement.id, Product.name).join(Product, Product.id == StockMovement.product_id)
            .where(StockMovement.id.in_(movement_ids)))}

    items = []
    for a, actor in rows:
        label, detail = describe(a.action, a.data, {"product": names.get(a.entity_id or "", "")})
        items.append({"id": a.id, "created_at": a.created_at, "actor": actor or "Système", "action": a.action,
                      "label": label, "detail": detail})
    return items, (rows[-1][0].created_at if has_more and rows else None)
