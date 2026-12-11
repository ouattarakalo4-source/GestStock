import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, or_, select

from app.core.deps import CurrentUser, DbSession, StoreCtx
from app.core.security import hash_password
from app.services.password_policy import check_new_password
from app.models import Organization, Role, Store, StoreMembership, User
from app.schemas import MemberCreate, MemberOut, MemberUpdate, StoreCreate, StoreOut, StoreUpdate, StoreWithRole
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


def _member_out(user: User, membership: StoreMembership) -> MemberOut:
    return MemberOut(
        user_id=user.id,
        display_name=user.display_name,
        role=membership.role,
        email=user.email,
        phone=user.phone,
        is_active=user.is_active,
        joined_at=membership.created_at,
    )


def _active_members(db, store_id: uuid.UUID) -> int:
    """Comptes actifs de la boutique : un compte désactivé ne compte plus dans la limite du forfait."""
    return db.scalar(
        select(func.count(StoreMembership.id))
        .join(User, User.id == StoreMembership.user_id)
        .where(StoreMembership.store_id == store_id, User.is_active.is_(True))
    )


def _check_member_limit(db, access) -> None:
    plan = access.user.organization.plan
    if _active_members(db, access.store.id) >= plan.max_users_per_store:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Votre forfait est limité à {plan.max_users_per_store} utilisateur(s) par boutique",
        )


@router.get("/{store_id}/members", response_model=list[MemberOut])
def list_members(access: StoreCtx, db: DbSession) -> list[MemberOut]:
    access.require("members.manage")
    rows = db.execute(
        select(User, StoreMembership)
        .join(StoreMembership, StoreMembership.user_id == User.id)
        .where(StoreMembership.store_id == access.store.id)
        .order_by(StoreMembership.created_at)
    ).all()
    return [_member_out(u, m) for u, m in rows]


@router.post("/{store_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def add_member(data: MemberCreate, access: StoreCtx, db: DbSession) -> MemberOut:
    access.require("members.manage")
    _check_member_limit(db, access)
    email = data.email.lower() if data.email else None
    phone = "".join(c for c in data.phone if c.isdigit() or c == "+") if data.phone else None
    conds = [c for c in (User.email == email if email else None, User.phone == phone if phone else None) if c is not None]
    if db.scalar(select(User.id).where(or_(*conds))):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet identifiant")
    org = db.get(Organization, access.store.organization_id)
    problem = check_new_password(data.password, data.display_name, email, phone, org.name if org else None, access.store.name)
    if problem:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, problem)
    member = User(
        organization_id=access.store.organization_id,
        email=email,
        phone=phone,
        display_name=data.display_name,
        password_hash=hash_password(data.password),
    )
    db.add(member)
    db.flush()
    membership = StoreMembership(user_id=member.id, store_id=access.store.id, role=data.role)
    db.add(membership)
    audit(db, organization_id=access.store.organization_id, store_id=access.store.id, user_id=access.user.id,
          action="member.add", entity="user", entity_id=str(member.id), data={"role": data.role.value})
    db.commit()
    return _member_out(member, membership)


@router.patch("/{store_id}/members/{user_id}", response_model=MemberOut)
def update_member(user_id: uuid.UUID, data: MemberUpdate, access: StoreCtx, db: DbSession) -> MemberOut:
    """Change le rôle d'un Gérant / Caissier, ou désactive / réactive son compte (propriétaire seulement).

    Désactiver : le compte ne peut plus se connecter et toutes ses sessions sont coupées
    (y compris sur les autres boutiques de l'organisation). Son historique (ventes, mouvements) est conservé.
    """
    access.require("members.manage")
    row = db.execute(
        select(User, StoreMembership)
        .join(StoreMembership, StoreMembership.user_id == User.id)
        .where(StoreMembership.store_id == access.store.id, User.id == user_id)
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membre introuvable dans cette boutique")
    member, membership = row
    if member.id == access.user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Vous ne pouvez pas modifier votre propre compte ici")
    if membership.role == Role.OWNER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Le compte du propriétaire ne peut pas être modifié")

    audit_base = dict(organization_id=access.store.organization_id, store_id=access.store.id,
                      user_id=access.user.id, entity="user", entity_id=str(member.id))

    if data.role is not None and data.role != membership.role:
        audit(db, action="member.role_change", data={"from": membership.role.value, "to": data.role.value}, **audit_base)
        membership.role = data.role

    if data.is_active is not None and data.is_active != member.is_active:
        if data.is_active:
            _check_member_limit(db, access)
            member.is_active = True
            audit(db, action="member.reactivate", **audit_base)
        else:
            member.is_active = False
            member.token_version = (member.token_version or 0) + 1  # coupe toutes ses sessions
            audit(db, action="member.deactivate", **audit_base)

    db.commit()
    return _member_out(member, membership)
