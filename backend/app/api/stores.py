from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, or_, select

from app.core.deps import CurrentUser, DbSession, StoreCtx
from app.core.security import hash_password
from app.models import Role, Store, StoreMembership, User
from app.schemas import MemberCreate, MemberOut, StoreCreate, StoreOut, StoreUpdate, StoreWithRole
from app.services.common import audit

router = APIRouter(prefix="/stores", tags=["Boutiques"])


@router.post("", response_model=StoreWithRole, status_code=status.HTTP_201_CREATED)
def create_store(data: StoreCreate, user: CurrentUser, db: DbSession) -> StoreWithRole:
    # Seul un propriétaire peut créer une boutique dans son organisation
    is_owner = db.scalar(
        select(StoreMembership.id)
        .join(Store, Store.id == StoreMembership.store_id)
        .where(
            StoreMembership.user_id == user.id,
            StoreMembership.role == Role.OWNER,
            Store.organization_id == user.organization_id,
        )
        .limit(1)
    )
    if not is_owner:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Seul le propriétaire peut créer une boutique")

    plan = user.organization.plan
    count = db.scalar(
        select(func.count(Store.id)).where(
            Store.organization_id == user.organization_id, Store.is_archived.is_(False)
        )
    )
    if count >= plan.max_stores:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Votre forfait « {plan.name} » est limité à {plan.max_stores} boutique(s)",
        )
    store = Store(organization_id=user.organization_id, **data.model_dump())
    db.add(store)
    db.flush()
    db.add(StoreMembership(user_id=user.id, store_id=store.id, role=Role.OWNER))
    audit(db, organization_id=user.organization_id, store_id=store.id, user_id=user.id,
          action="store.create", entity="store", entity_id=str(store.id))
    db.commit()
    return StoreWithRole(**StoreOut.model_validate(store).model_dump(), role=Role.OWNER)


@router.patch("/{store_id}", response_model=StoreOut)
def update_store(data: StoreUpdate, access: StoreCtx, db: DbSession) -> StoreOut:
    access.require("store.manage")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(access.store, k, v)
    audit(db, organization_id=access.store.organization_id, store_id=access.store.id, user_id=access.user.id,
          action="store.update", entity="store", entity_id=str(access.store.id))
    db.commit()
    return StoreOut.model_validate(access.store)


@router.get("/{store_id}/members", response_model=list[MemberOut])
def list_members(access: StoreCtx, db: DbSession) -> list[MemberOut]:
    access.require("members.manage")
    rows = db.execute(
        select(User, StoreMembership.role)
        .join(StoreMembership, StoreMembership.user_id == User.id)
        .where(StoreMembership.store_id == access.store.id)
    ).all()
    return [MemberOut(user_id=u.id, display_name=u.display_name, role=r) for u, r in rows]


@router.post("/{store_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def add_member(data: MemberCreate, access: StoreCtx, db: DbSession) -> MemberOut:
    access.require("members.manage")
    plan = access.user.organization.plan
    count = db.scalar(select(func.count(StoreMembership.id)).where(StoreMembership.store_id == access.store.id))
    if count >= plan.max_users_per_store:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Votre forfait est limité à {plan.max_users_per_store} utilisateur(s) par boutique",
        )
    email = data.email.lower() if data.email else None
    phone = "".join(c for c in data.phone if c.isdigit() or c == "+") if data.phone else None
    conds = [c for c in (User.email == email if email else None, User.phone == phone if phone else None) if c is not None]
    if db.scalar(select(User.id).where(or_(*conds))):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet identifiant")
    member = User(
        organization_id=access.store.organization_id,
        email=email,
        phone=phone,
        display_name=data.display_name,
        password_hash=hash_password(data.password),
    )
    db.add(member)
    db.flush()
    db.add(StoreMembership(user_id=member.id, store_id=access.store.id, role=data.role))
    audit(db, organization_id=access.store.organization_id, store_id=access.store.id, user_id=access.user.id,
          action="member.add", entity="user", entity_id=str(member.id), data={"role": data.role.value})
    db.commit()
    return MemberOut(user_id=member.id, display_name=member.display_name, role=data.role)
