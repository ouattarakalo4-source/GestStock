import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token_version
from app.models import Role, Store, StoreMembership, User

bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


# Routes encore ouvertes au propriétaire pendant le délai de grâce d'une suppression :
# profil, export des données et annulation. Tout le reste est verrouillé (423).
DELETION_ALLOWED_PREFIXES = ("/api/v1/auth/me", "/api/v1/account")


def get_current_user(
    request: Request,
    db: DbSession,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentification requise")
    decoded = decode_token_version(creds.credentials, "access")
    if decoded is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton invalide ou expiré")
    user_id, version = decoded
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Compte inactif")
    if version != user.token_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée, reconnectez-vous")
    if user.organization.deletion_scheduled_for is not None and not request.url.path.startswith(DELETION_ALLOWED_PREFIXES):
        raise HTTPException(
            status.HTTP_423_LOCKED,
            "La suppression de ce compte est programmée. Le propriétaire peut l’annuler dans Plus → Mon compte.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


# Permissions par rôle. Une seule source de vérité, réutilisée par l'API et la synchro.
PERMISSIONS: dict[str, set[Role]] = {
    "store.read": {Role.OWNER, Role.MANAGER, Role.CASHIER},
    "store.manage": {Role.OWNER},
    "members.manage": {Role.OWNER},
    "product.write": {Role.OWNER, Role.MANAGER},
    "stock.write": {Role.OWNER, Role.MANAGER},
    "sale.create": {Role.OWNER, Role.MANAGER, Role.CASHIER},
    "sale.mark_paid": {Role.OWNER, Role.MANAGER, Role.CASHIER},
    "sale.cancel": {Role.OWNER, Role.MANAGER},
    "reports.read": {Role.OWNER, Role.MANAGER},
    "audit.read": {Role.OWNER},
}


@dataclass
class StoreAccess:
    store: Store
    membership: StoreMembership
    user: User

    def can(self, permission: str) -> bool:
        return self.membership.role in PERMISSIONS[permission]

    def require(self, permission: str) -> None:
        if not self.can(permission):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Action non autorisée pour votre rôle")


def resolve_store_access(db: Session, user: User, store_id: uuid.UUID) -> StoreAccess | None:
    row = db.execute(
        select(StoreMembership, Store)
        .join(Store, Store.id == StoreMembership.store_id)
        .where(StoreMembership.user_id == user.id, StoreMembership.store_id == store_id)
    ).first()
    if row is None:
        return None
    membership, store = row
    if store.is_archived:
        return None
    return StoreAccess(store=store, membership=membership, user=user)


def get_store_access(store_id: uuid.UUID, db: DbSession, user: CurrentUser) -> StoreAccess:
    access = resolve_store_access(db, user, store_id)
    if access is None:
        # 404 plutôt que 403 : on ne révèle pas l'existence d'une boutique tierce
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Boutique introuvable")
    return access


StoreCtx = Annotated[StoreAccess, Depends(get_store_access)]
