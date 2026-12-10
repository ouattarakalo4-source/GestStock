"""Modèles SQLAlchemy de GestStock.

Règles structurantes :
- Aucun modèle Customer : les ventes sont anonymes.
- Les montants sont stockés en FCFA entiers (le XOF n'a pas de subdivision).
- Le stock d'un produit est la somme de ses mouvements ; `Product.quantity`
  est un cache maintenu par le service de stock, jamais modifié directement.
- Chaque ligne synchronisable porte `server_seq`, un compteur par boutique
  qui sert de curseur au pull incrémental.
"""

import enum
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _enum(e: type[enum.Enum], name: str) -> Enum:
    return Enum(e, name=name, native_enum=False, length=32, validate_strings=True)


class Role(str, enum.Enum):
    OWNER = "OWNER"
    MANAGER = "MANAGER"
    CASHIER = "CASHIER"


class MovementType(str, enum.Enum):
    INITIAL = "INITIAL"  # quantité initiale à la création
    IN = "IN"  # entrée (réapprovisionnement)
    OUT = "OUT"  # sortie hors vente (perte, casse, usage interne)
    ADJUSTMENT = "ADJUSTMENT"  # correction d'inventaire (signée)
    SALE = "SALE"  # sortie liée à une vente
    SALE_CANCEL = "SALE_CANCEL"  # retour lié à l'annulation d'une vente


class SaleStatus(str, enum.Enum):
    VALIDATED = "VALIDATED"
    CANCELLED = "CANCELLED"


class PaymentStatus(str, enum.Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"


class PaymentMethod(str, enum.Enum):
    CASH = "CASH"
    WAVE = "WAVE"
    ORANGE_MONEY = "ORANGE_MONEY"
    MTN_MOMO = "MTN_MOMO"
    MOOV_MONEY = "MOOV_MONEY"
    TRANSFER = "TRANSFER"
    OTHER = "OTHER"


class SyncResultStatus(str, enum.Enum):
    APPLIED = "APPLIED"
    CONFLICT = "CONFLICT"
    REJECTED = "REJECTED"


# --------------------------------------------------------------------------- #
# Comptes, organisations, forfaits
# --------------------------------------------------------------------------- #


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    max_stores: Mapped[int] = mapped_column(Integer, default=1)
    max_users_per_store: Mapped[int] = mapped_column(Integer, default=2)
    features: Mapped[dict] = mapped_column(JSON, default=dict)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150))
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subscription_plans.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # Suppression demandée par le propriétaire : tout est effacé à cette date, sauf annulation avant.
    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deletion_scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    plan: Mapped[SubscriptionPlan] = relationship()
    stores: Mapped[list["Store"]] = relationship(back_populates="organization")


class User(Base):
    """Compte professionnel (propriétaire ou employé). Données minimales."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30), unique=True)
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Incrémenté à chaque changement de mot de passe : invalide toutes les sessions existantes.
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # Compte supprimé à la demande de la personne : données personnelles effacées (voir services/privacy.py).
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Version de la politique de confidentialité acceptée (T44 : nouvelle acceptation si elle change).
    accepted_policy_version: Mapped[str | None] = mapped_column(String(20))
    policy_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    organization: Mapped[Organization] = relationship()
    memberships: Mapped[list["StoreMembership"]] = relationship(back_populates="user")


class LoginAttempt(Base):
    """Tentative de connexion, pour limiter les essais (par identifiant et par adresse IP).

    L'identifiant n'est jamais stocké en clair (empreinte HMAC). Les lignes ont une durée
    de vie courte : elles sont purgées après `login_attempts_retention_hours`.
    """

    __tablename__ = "login_attempts"
    __table_args__ = (
        Index("ix_login_attempts_ident_time", "identifier_hash", "created_at"),
        Index("ix_login_attempts_ip_time", "ip", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    identifier_hash: Mapped[str] = mapped_column(String(64))
    ip: Mapped[str] = mapped_column(String(45))
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PasswordReset(Base):
    """Demande de réinitialisation : code à 6 chiffres envoyé par SMS ou e-mail.

    Seuls des empreintes sont stockées (jamais le code ni le jeton en clair).
    """

    __tablename__ = "password_resets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(10))  # "sms" | "email"
    code_hash: Mapped[str] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reset_token_hash: Mapped[str | None] = mapped_column(String(128), unique=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ContactChange(Base):
    """Changement de téléphone ou d'e-mail en attente : appliqué seulement après le code reçu
    sur la NOUVELLE adresse (preuve qu'elle appartient bien à la personne)."""

    __tablename__ = "contact_changes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(10))  # "sms" | "email"
    new_value: Mapped[str] = mapped_column(String(255))
    code_hash: Mapped[str] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str | None] = mapped_column(String(255))
    activity_category: Mapped[str | None] = mapped_column(String(100))
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    # Compteur de synchronisation propre à la boutique (curseur de pull)
    sync_counter: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    organization: Mapped[Organization] = relationship(back_populates="stores")
    memberships: Mapped[list["StoreMembership"]] = relationship(back_populates="store")


class StoreMembership(Base):
    __tablename__ = "store_memberships"
    __table_args__ = (UniqueConstraint("user_id", "store_id", name="uq_membership_user_store"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"), index=True)
    role: Mapped[Role] = mapped_column(_enum(Role, "role"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="memberships")
    store: Mapped[Store] = relationship(back_populates="memberships")


# --------------------------------------------------------------------------- #
# Catalogue et stock
# --------------------------------------------------------------------------- #


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("store_id", "name", name="uq_category_store_name"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # UUID généré par le client
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    server_seq: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("store_id", "sku", name="uq_product_store_sku"),
        UniqueConstraint("store_id", "barcode", name="uq_product_store_barcode"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # UUID généré par le client
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"), index=True)
    category_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(String(150))
    sku: Mapped[str] = mapped_column(String(64))
    barcode: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)
    purchase_price: Mapped[int] = mapped_column(BigInteger, default=0)  # FCFA
    sale_price: Mapped[int] = mapped_column(BigInteger, default=0)  # FCFA
    alert_threshold: Mapped[int] = mapped_column(Integer, default=0)
    quantity: Mapped[int] = mapped_column(Integer, default=0)  # cache = somme des mouvements
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    server_seq: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class StockMovement(Base):
    """Journal immuable des mouvements. On ne modifie jamais un mouvement :
    une erreur se corrige par un mouvement ADJUSTMENT."""

    __tablename__ = "stock_movements"
    __table_args__ = (Index("ix_movement_store_product", "store_id", "product_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # UUID généré par le client
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id"))
    type: Mapped[MovementType] = mapped_column(_enum(MovementType, "movement_type"))
    quantity: Mapped[int] = mapped_column(Integer)  # delta signé (+ entrée, - sortie)
    reason: Mapped[str | None] = mapped_column(String(255))
    sale_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sales.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    device_id: Mapped[str | None] = mapped_column(String(64))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    server_seq: Mapped[int] = mapped_column(BigInteger, default=0, index=True)


# --------------------------------------------------------------------------- #
# Ventes et règlements (aucune donnée acheteur)
# --------------------------------------------------------------------------- #


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (UniqueConstraint("store_id", "reference", name="uq_sale_store_reference"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # UUID généré par le client
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"), index=True)
    reference: Mapped[str] = mapped_column(String(40))
    status: Mapped[SaleStatus] = mapped_column(_enum(SaleStatus, "sale_status"), default=SaleStatus.VALIDATED)
    payment_status: Mapped[PaymentStatus] = mapped_column(
        _enum(PaymentStatus, "payment_status"), default=PaymentStatus.UNPAID
    )
    payment_method: Mapped[PaymentMethod | None] = mapped_column(_enum(PaymentMethod, "payment_method"))
    total_amount: Mapped[int] = mapped_column(BigInteger)  # FCFA
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    device_id: Mapped[str | None] = mapped_column(String(64))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    cancel_reason: Mapped[str | None] = mapped_column(String(255))
    version: Mapped[int] = mapped_column(Integer, default=1)
    server_seq: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan", lazy="selectin"
    )


class SaleItem(Base):
    __tablename__ = "sale_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    sale_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sales.id"), index=True)
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(150))  # instantané au moment de la vente
    unit_price: Mapped[int] = mapped_column(BigInteger)  # prix figé au moment de la vente
    quantity: Mapped[int] = mapped_column(Integer)
    line_total: Mapped[int] = mapped_column(BigInteger)

    sale: Mapped[Sale] = relationship(back_populates="items")


class PaymentStatusHistory(Base):
    __tablename__ = "payment_status_history"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    sale_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sales.id"), index=True)
    from_status: Mapped[PaymentStatus] = mapped_column(_enum(PaymentStatus, "payment_status"))
    to_status: Mapped[PaymentStatus] = mapped_column(_enum(PaymentStatus, "payment_status"))
    payment_method: Mapped[PaymentMethod | None] = mapped_column(_enum(PaymentMethod, "payment_method"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# --------------------------------------------------------------------------- #
# Synchronisation et traçabilité
# --------------------------------------------------------------------------- #


class SyncOperation(Base):
    """Registre d'idempotence : chaque opération client (UUID) n'est appliquée qu'une fois."""

    __tablename__ = "sync_operations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # op_id fourni par le client
    store_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stores.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    device_id: Mapped[str | None] = mapped_column(String(64))
    op_type: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[SyncResultStatus] = mapped_column(_enum(SyncResultStatus, "sync_result_status"))
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    client_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UsageCount(Base):
    """Compteur anonyme d'utilisation de l'app : un total par jour, plateforme, version et nom.

    Aucune colonne ne relie une ligne à une personne, une boutique ou un téléphone."""

    __tablename__ = "usage_counts"
    __table_args__ = (UniqueConstraint("day", "platform", "app_version", "name", name="uq_usage_count"),)

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    platform: Mapped[str] = mapped_column(String(10))
    app_version: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(80))
    count: Mapped[int] = mapped_column(BigInteger, default=0)


class PlatformMonthlyStats(Base):
    """Totaux anonymes d'un mois écoulé, toutes boutiques confondues.

    Enregistrés seulement si assez de boutiques étaient actives (anonymat) : ils restent après
    l'effacement d'une organisation, pour suivre la croissance du service."""

    __tablename__ = "platform_monthly_stats"

    month: Mapped[date] = mapped_column(Date, primary_key=True)  # 1er jour du mois
    sales_count: Mapped[int] = mapped_column(BigInteger)
    revenue: Mapped[int] = mapped_column(BigInteger)  # FCFA, ventes validées
    paid_amount: Mapped[int] = mapped_column(BigInteger)
    cancelled_count: Mapped[int] = mapped_column(BigInteger)
    active_stores: Mapped[int] = mapped_column(Integer)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    store_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stores.id"), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(String(64))
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
