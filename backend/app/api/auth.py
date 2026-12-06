from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select

from app.core.deps import PERMISSIONS, CurrentUser, DbSession
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import Organization, Role, Store, StoreMembership, User
from app.schemas import (
    LoginIn,
    MeOut,
    PlanOut,
    RefreshIn,
    RegisterIn,
    StoreWithRole,
    TokenOut,
    UserOut,
)
from app.services.common import audit, get_default_plan

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    return "".join(ch for ch in phone if ch.isdigit() or ch == "+")


def _tokens(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id), refresh_token=create_refresh_token(user.id))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: DbSession) -> TokenOut:
    email = data.email.lower() if data.email else None
    phone = _normalize_phone(data.phone)
    conditions = []
    if email:
        conditions.append(User.email == email)
    if phone:
        conditions.append(User.phone == phone)
    if db.scalar(select(User.id).where(or_(*conditions))):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet identifiant")

    plan = get_default_plan(db)
    org = Organization(name=data.organization_name, plan_id=plan.id)
    db.add(org)
    db.flush()
    user = User(
        organization_id=org.id,
        email=email,
        phone=phone,
        display_name=data.display_name,
        password_hash=hash_password(data.password),
    )
    store = Store(organization_id=org.id, name=data.store_name, activity_category=data.store_activity)
    db.add_all([user, store])
    db.flush()
    db.add(StoreMembership(user_id=user.id, store_id=store.id, role=Role.OWNER))
    audit(db, organization_id=org.id, user_id=user.id, action="account.register", entity="user", entity_id=str(user.id))
    db.commit()
    return _tokens(user)


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: DbSession) -> TokenOut:
    ident = data.identifier.strip()
    if "@" in ident:
        user = db.scalar(select(User).where(User.email == ident.lower()))
    else:
        user = db.scalar(select(User).where(User.phone == _normalize_phone(ident)))
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants incorrects")
    return _tokens(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn, db: DbSession) -> TokenOut:
    user_id = decode_token(data.refresh_token, "refresh")
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée, reconnectez-vous")
    return _tokens(user)


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser, db: DbSession) -> MeOut:
    rows = db.execute(
        select(Store, StoreMembership.role)
        .join(StoreMembership, StoreMembership.store_id == Store.id)
        .where(StoreMembership.user_id == user.id, Store.is_archived.is_(False))
        .order_by(Store.created_at)
    ).all()
    org = user.organization
    return MeOut(
        user=UserOut.model_validate(user),
        organization_id=org.id,
        organization_name=org.name,
        plan=PlanOut.model_validate(org.plan),
        stores=[
            StoreWithRole(
                id=s.id,
                name=s.name,
                address=s.address,
                activity_category=s.activity_category,
                created_at=s.created_at,
                role=r,
            )
            for s, r in rows
        ],
        permissions={k: sorted(r.value for r in v) for k, v in PERMISSIONS.items()},
    )
