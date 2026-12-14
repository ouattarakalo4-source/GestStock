import re
import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models import MovementType, PaymentMethod, PaymentStatus, Role, SaleStatus
from app.services.password_policy import evaluate as evaluate_password


# Bornes raisonnables pour une boutique, bien en dessous des limites des colonnes
# (quantités : entier 32 bits ; montants : entier 64 bits, en FCFA).
MAX_QUANTITY = 1_000_000
MAX_AMOUNT = 10_000_000_000  # 10 milliards FCFA


def _password_policy(value: str) -> str:
    """Exigences minimales d'un nouveau mot de passe (app.services.password_policy) : longueur,
    mots de passe courants, imprévisibilité. Les informations personnelles sont vérifiées dans la
    route, qui connaît le nom, le téléphone et la boutique."""
    problem = evaluate_password(value).problem
    if problem:
        raise ValueError(problem)
    return value


NewPassword = Annotated[str, AfterValidator(_password_policy)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------- #
# Authentification
# --------------------------------------------------------------------------- #


class RegisterIn(BaseModel):
    display_name: str = Field(min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=8, max_length=30)
    password: NewPassword
    organization_name: str = Field(min_length=2, max_length=150)
    store_name: str = Field(default="Ma boutique principale", min_length=2, max_length=150)
    store_activity: str | None = Field(default=None, max_length=100)
    # Version de la politique de confidentialité lue et acceptée à l'inscription (T44)
    accept_policy_version: str | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def need_identifier(self):
        if not self.email and not self.phone:
            raise ValueError("Un e-mail ou un numéro de téléphone est requis")
        return self


class LoginIn(BaseModel):
    identifier: str = Field(description="E-mail ou numéro de téléphone")
    password: str


class ForgotIn(BaseModel):
    identifier: str = Field(min_length=3, max_length=255, description="E-mail ou téléphone du compte")
    channel: Literal["sms", "email"] = "sms"


class ForgotOut(BaseModel):
    message: str


class VerifyCodeIn(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    code: str = Field(pattern=r"^\s*\d{6}\s*$")


class VerifyCodeOut(BaseModel):
    reset_token: str


class ResetPasswordIn(BaseModel):
    reset_token: str = Field(min_length=20, max_length=200)
    new_password: NewPassword


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class PlanOut(ORM):
    code: str
    name: str
    max_stores: int
    max_users_per_store: int
    features: dict[str, Any]


class StoreOut(ORM):
    id: uuid.UUID
    name: str
    address: str | None
    activity_category: str | None
    created_at: datetime


class StoreWithRole(StoreOut):
    role: Role


class UserOut(ORM):
    id: uuid.UUID
    display_name: str
    email: str | None
    phone: str | None


class PrivacyStatus(BaseModel):
    policy_version: str  # version actuelle de la politique de confidentialité
    accepted_policy_version: str | None  # version acceptée par l'utilisateur (None : jamais)
    deletion_scheduled_for: datetime | None  # suppression programmée de l'organisation


class MeOut(BaseModel):
    user: UserOut
    organization_id: uuid.UUID
    organization_name: str
    plan: PlanOut
    stores: list[StoreWithRole]
    permissions: dict[str, list[str]]
    is_owner: bool = False
    privacy: PrivacyStatus | None = None


# --------------------------------------------------------------------------- #
# Mon compte (T28)
# --------------------------------------------------------------------------- #


class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=2, max_length=100)


class ContactChangeIn(BaseModel):
    channel: Literal["sms", "email"]
    value: str = Field(min_length=5, max_length=255)

    @model_validator(mode="after")
    def check_value(self):
        v = self.value.strip()
        if self.channel == "email":
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v):
                raise ValueError("E-mail invalide")
        elif sum(c.isdigit() for c in v) < 8:
            raise ValueError("Numéro trop court")
        return self


class ContactConfirmIn(BaseModel):
    code: str = Field(pattern=r"^\s*\d{6}\s*$")


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: NewPassword


class AccountDeleteIn(BaseModel):
    password: str
    # Propriétaire : nom exact de l'organisation, pour confirmer la suppression de tout le contenu.
    confirm_name: str | None = None


class AccountDeleteOut(BaseModel):
    status: Literal["deleted", "scheduled"]
    deletion_scheduled_for: datetime | None = None


class PolicyAcceptIn(BaseModel):
    version: str = Field(max_length=20)


class PrivacyPolicyOut(BaseModel):
    version: str
    effective_date: str
    markdown: str


class RetentionOut(BaseModel):
    policy_version: str
    account_deletion_grace_days: int
    audit_log_days: int
    login_attempts_hours: int
    verification_codes_hours: int
    backups_days: int
    usage_stats_days: int


# --------------------------------------------------------------------------- #
# Boutiques et membres
# --------------------------------------------------------------------------- #


class StoreCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    address: str | None = Field(default=None, max_length=255)
    activity_category: str | None = Field(default=None, max_length=100)


class StoreUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    address: str | None = Field(default=None, max_length=255)
    activity_category: str | None = Field(default=None, max_length=100)


class MemberCreate(BaseModel):
    display_name: str = Field(min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=8, max_length=30)
    password: NewPassword
    role: Literal[Role.MANAGER, Role.CASHIER]

    @model_validator(mode="after")
    def need_identifier(self):
        if not self.email and not self.phone:
            raise ValueError("Un e-mail ou un numéro de téléphone est requis")
        return self


class MemberOut(BaseModel):
    user_id: uuid.UUID
    display_name: str
    role: Role
    email: str | None = None
    phone: str | None = None
    is_active: bool = True
    joined_at: datetime | None = None


class MemberUpdate(BaseModel):
    """Changement de rôle (Gérant / Caissier) et/ou désactivation ou réactivation du compte."""

    role: Literal[Role.MANAGER, Role.CASHIER] | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def need_change(self):
        if self.role is None and self.is_active is None:
            raise ValueError("Indiquez un rôle ou un état du compte")
        return self


# --------------------------------------------------------------------------- #
# Données synchronisées (format commun pull / REST)
# --------------------------------------------------------------------------- #


class CategoryOut(ORM):
    id: uuid.UUID
    store_id: uuid.UUID
    name: str
    is_archived: bool
    version: int
    server_seq: int
    updated_at: datetime


class ProductOut(ORM):
    id: uuid.UUID
    store_id: uuid.UUID
    category_id: uuid.UUID | None
    name: str
    sku: str
    barcode: str | None
    description: str | None
    purchase_price: int
    sale_price: int
    alert_threshold: int
    quantity: int
    is_archived: bool
    version: int
    server_seq: int
    updated_at: datetime


class MovementOut(ORM):
    id: uuid.UUID
    store_id: uuid.UUID
    product_id: uuid.UUID
    type: MovementType
    quantity: int
    reason: str | None
    sale_id: uuid.UUID | None
    user_id: uuid.UUID
    occurred_at: datetime
    server_seq: int


class SaleItemOut(ORM):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    unit_price: int
    quantity: int
    line_total: int


class SaleOut(ORM):
    id: uuid.UUID
    store_id: uuid.UUID
    reference: str
    status: SaleStatus
    payment_status: PaymentStatus
    payment_method: PaymentMethod | None
    total_amount: int
    user_id: uuid.UUID
    occurred_at: datetime
    paid_at: datetime | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    version: int
    server_seq: int
    items: list[SaleItemOut]


class PaymentHistoryOut(ORM):
    from_status: PaymentStatus
    to_status: PaymentStatus
    payment_method: PaymentMethod | None
    user_id: uuid.UUID
    changed_at: datetime


# --------------------------------------------------------------------------- #
# Charges utiles des opérations de synchronisation
# --------------------------------------------------------------------------- #


class CategoryUpsertPayload(BaseModel):
    id: uuid.UUID
    name: str = Field(min_length=1, max_length=100)
    is_archived: bool = False
    base_version: int | None = None


class ProductUpsertPayload(BaseModel):
    id: uuid.UUID
    name: str = Field(min_length=1, max_length=150)
    sku: str = Field(min_length=1, max_length=64)
    barcode: str | None = Field(default=None, max_length=64)
    category_id: uuid.UUID | None = None
    description: str | None = None
    purchase_price: int = Field(ge=0, le=MAX_AMOUNT)
    sale_price: int = Field(ge=0, le=MAX_AMOUNT)
    alert_threshold: int = Field(default=0, ge=0, le=MAX_QUANTITY)
    is_archived: bool = False
    # Version connue par l'appareil (None = création)
    base_version: int | None = None
    # Mouvement INITIAL créé avec le produit
    initial_quantity: int = Field(default=0, ge=0, le=MAX_QUANTITY)
    initial_movement_id: uuid.UUID | None = None

    @field_validator("barcode")
    @classmethod
    def empty_barcode(cls, v: str | None) -> str | None:
        return v.strip() or None if v else None


class StockMovementPayload(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    type: Literal[MovementType.IN, MovementType.OUT, MovementType.ADJUSTMENT]
    quantity: int = Field(ge=-MAX_QUANTITY, le=MAX_QUANTITY)  # delta signé
    reason: str | None = Field(default=None, max_length=255)
    occurred_at: datetime

    @model_validator(mode="after")
    def check_sign(self):
        if self.type == MovementType.IN and self.quantity <= 0:
            raise ValueError("Une entrée doit être positive")
        if self.type == MovementType.OUT and self.quantity >= 0:
            raise ValueError("Une sortie doit être négative")
        if self.quantity == 0:
            raise ValueError("Quantité nulle")
        return self


class SaleItemPayload(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int = Field(gt=0, le=MAX_QUANTITY)
    unit_price: int = Field(ge=0, le=MAX_AMOUNT)
    movement_id: uuid.UUID


class SaleCreatePayload(BaseModel):
    id: uuid.UUID
    reference: str = Field(min_length=1, max_length=40)
    occurred_at: datetime
    items: list[SaleItemPayload] = Field(min_length=1, max_length=500)
    payment_status: PaymentStatus = PaymentStatus.UNPAID
    payment_method: PaymentMethod | None = None


class SaleMarkPaidPayload(BaseModel):
    sale_id: uuid.UUID
    payment_method: PaymentMethod | None = None
    changed_at: datetime


class SaleCancelPayload(BaseModel):
    sale_id: uuid.UUID
    reason: str | None = Field(default=None, max_length=255)
    cancelled_at: datetime
    # un mouvement de retour par ligne de vente : {sale_item_id: movement_id}
    return_movements: dict[uuid.UUID, uuid.UUID]


OpType = Literal[
    "category.upsert",
    "product.upsert",
    "stock.movement",
    "sale.create",
    "sale.mark_paid",
    "sale.cancel",
]


class SyncOperationIn(BaseModel):
    op_id: uuid.UUID
    store_id: uuid.UUID
    type: OpType
    payload: dict[str, Any]
    client_created_at: datetime | None = None


class SyncPushIn(BaseModel):
    device_id: str = Field(min_length=1, max_length=64)
    operations: list[SyncOperationIn] = Field(max_length=500)  # l'app en envoie 50 à la fois


class SyncOpResult(BaseModel):
    op_id: uuid.UUID
    status: Literal["APPLIED", "CONFLICT", "REJECTED"]
    duplicate: bool = False
    error: str | None = None
    warnings: list[str] = []
    # Quantités serveur des produits touchés, pour mettre à jour le cache local
    stock: dict[str, int] = {}
    # Nouvelle version de l'entité après un upsert appliqué
    server_version: int | None = None
    # Version serveur de l'entité en cas de conflit
    server_entity: dict[str, Any] | None = None


class SyncPushOut(BaseModel):
    results: list[SyncOpResult]
    server_time: datetime


class SyncPullOut(BaseModel):
    store_id: uuid.UUID
    cursor: int
    has_more: bool
    categories: list[CategoryOut]
    products: list[ProductOut]
    sales: list[SaleOut]
    movements: list[MovementOut]
    server_time: datetime


# --------------------------------------------------------------------------- #
# Rapports
# --------------------------------------------------------------------------- #


class TopProduct(BaseModel):
    product_id: uuid.UUID
    name: str
    quantity: int
    amount: int


class RankedProduct(BaseModel):
    rank: int
    product_id: uuid.UUID
    name: str
    quantity: int
    amount: int
    sales_count: int
    share: float  # part du chiffre d'affaires de la période (0 à 1)
    previous_quantity: int  # quantité vendue sur la période précédente


class TopProductsReport(BaseModel):
    period: Literal["month", "year"]
    label: str
    period_from: datetime
    period_to: datetime
    total_quantity: int
    total_amount: int
    products: list[RankedProduct]


class DailyPoint(BaseModel):
    day: str
    amount: int
    count: int


class ReportSummary(BaseModel):
    period_from: datetime
    period_to: datetime
    sales_count: int
    sales_amount: int
    paid_amount: int
    unpaid_amount: int
    cancelled_count: int
    products_count: int
    out_of_stock_count: int
    low_stock_count: int
    stock_value_purchase: int
    stock_value_sale: int
    top_products: list[TopProduct]
    daily: list[DailyPoint]


# --------------------------------------------------------------------------- #
# Rapports de période et journal d'audit (T24, T25)
# --------------------------------------------------------------------------- #


class PeriodDay(BaseModel):
    day: str
    label: str
    count: int
    amount: int


class PeriodPayment(BaseModel):
    method: str | None
    label: str
    count: int
    amount: int


class PeriodSeller(BaseModel):
    name: str
    count: int
    amount: int


class PeriodProduct(BaseModel):
    rank: int
    name: str
    quantity: int
    amount: int
    share: float


class PeriodMovement(BaseModel):
    type: str
    label: str
    count: int
    quantity: int


class PeriodReportOut(BaseModel):
    store_name: str
    period: Literal["week", "month"]
    label: str
    period_from: datetime
    period_to: datetime
    generated_at: datetime
    sales_count: int
    sales_amount: int
    paid_amount: int
    unpaid_amount: int
    average_basket: int
    items_sold: int
    cancelled_count: int
    cancelled_amount: int
    previous_sales_count: int
    previous_sales_amount: int
    evolution_amount_pct: float | None
    evolution_count_pct: float | None
    days: list[PeriodDay]
    payment_methods: list[PeriodPayment]
    sellers: list[PeriodSeller]
    top_products: list[PeriodProduct]
    movements: list[PeriodMovement]
    products_count: int
    out_of_stock_count: int
    low_stock_count: int
    stock_value_purchase: int
    stock_value_sale: int


class AuditEntryOut(BaseModel):
    id: uuid.UUID
    created_at: datetime
    actor: str
    action: str
    label: str
    detail: str


class AuditPageOut(BaseModel):
    items: list[AuditEntryOut]
    next_before: datetime | None
