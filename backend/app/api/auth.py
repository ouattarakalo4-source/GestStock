from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import or_, select

from app.core.deps import PERMISSIONS, CurrentUser, DbSession
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token_version,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.models import Organization, Role, Store, StoreMembership, User
from app.schemas import (
    ForgotIn,
    ForgotOut,
    LoginIn,
    ResetPasswordIn,
    VerifyCodeIn,
    VerifyCodeOut,
    MeOut,
    PlanOut,
    PrivacyStatus,
    RefreshIn,
    RegisterIn,
    StoreWithRole,
    TokenOut,
    UserOut,
)
from app.services.password_policy import check_new_password
from app.services import login_guard, password_reset, privacy
from app.services.common import audit, get_default_plan

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    return "".join(ch for ch in phone if ch.isdigit() or ch == "+")


_dummy_hash: str | None = None


def _password_ok(user: User | None, password: str) -> bool:
    """Vérifie le mot de passe en temps constant, que le compte existe ou non."""
    global _dummy_hash
    if user is None:
        _dummy_hash = _dummy_hash or hash_password("compte-inexistant")
        verify_password(password, _dummy_hash)
        return False
    return verify_password(password, user.password_hash)


def _tokens(user: User) -> TokenOut:
    v = user.token_version or 0
    return TokenOut(access_token=create_access_token(user.id, v), refresh_token=create_refresh_token(user.id, v))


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
    problem = check_new_password(data.password, data.display_name, email, phone, data.organization_name, data.store_name)
    if problem:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, problem)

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
    if data.accept_policy_version and data.accept_policy_version == privacy.retention()["policy_version"]:
        user.accepted_policy_version = data.accept_policy_version
        user.policy_accepted_at = privacy.now()
    store = Store(organization_id=org.id, name=data.store_name, activity_category=data.store_activity)
    db.add_all([user, store])
    db.flush()
    db.add(StoreMembership(user_id=user.id, store_id=store.id, role=Role.OWNER))
    audit(db, organization_id=org.id, user_id=user.id, action="account.register", entity="user", entity_id=str(user.id))
    db.commit()
    return _tokens(user)


@router.post(
    "/login",
    response_model=TokenOut,
    responses={429: {"description": "Trop de tentatives : réessayer après Retry-After secondes"}},
)
def login(data: LoginIn, request: Request, db: DbSession) -> TokenOut:
    ident = data.identifier.strip()
    key = ident.lower() if "@" in ident else (_normalize_phone(ident) or "")
    ident_hash = login_guard.identifier_hash(key)
    ip = login_guard.client_ip(request)
    try:
        login_guard.check(db, ident_hash, ip)
    except login_guard.TooManyAttempts as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(e), headers={"Retry-After": str(e.retry_after)}) from e

    if "@" in ident:
        user = db.scalar(select(User).where(User.email == key))
    else:
        user = db.scalar(select(User).where(User.phone == key))
    if not _password_ok(user, data.password):
        login_guard.record(db, ident_hash, ip, success=False)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants incorrects")
    login_guard.record(db, ident_hash, ip, success=True)
    if password_needs_rehash(user.password_hash):
        # Ancien compte bcrypt (ou réglages Argon2id relevés) : nouvelle empreinte, même mot de passe.
        user.password_hash = hash_password(data.password)
        db.commit()
    if not user.is_active:
        # Révélé seulement avec le bon mot de passe : la personne sait à qui s'adresser.
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ce compte a été désactivé. Contactez le propriétaire de la boutique.")
    if user.organization.deletion_scheduled_for is not None and not privacy.is_owner(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Cette boutique est en cours de suppression. Contactez son propriétaire.")
    return _tokens(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn, db: DbSession) -> TokenOut:
    decoded = decode_token_version(data.refresh_token, "refresh")
    user = db.get(User, decoded[0]) if decoded else None
    if user is None or not user.is_active or decoded[1] != (user.token_version or 0):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée, reconnectez-vous")
    return _tokens(user)


FORGOT_MESSAGE = "Si un compte correspond, un code à 6 chiffres vient d’être envoyé."


@router.post("/password/forgot", response_model=ForgotOut, status_code=status.HTTP_202_ACCEPTED)
def password_forgot(data: ForgotIn, db: DbSession) -> ForgotOut:
    """Envoie un code par SMS ou e-mail. Réponse identique que le compte existe ou non."""
    password_reset.request_code(db, data.identifier, data.channel)
    return ForgotOut(message=FORGOT_MESSAGE)


@router.post("/password/verify", response_model=VerifyCodeOut)
def password_verify(data: VerifyCodeIn, db: DbSession) -> VerifyCodeOut:
    try:
        return VerifyCodeOut(reset_token=password_reset.verify_code(db, data.identifier, data.code))
    except password_reset.ResetError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e


@router.post("/password/reset", response_model=TokenOut)
def password_reset_confirm(data: ResetPasswordIn, db: DbSession) -> TokenOut:
    """Enregistre le nouveau mot de passe, ferme toutes les sessions ouvertes et connecte l'utilisateur."""
    try:
        user = password_reset.reset_password(db, data.reset_token, data.new_password)
    except password_reset.ResetError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e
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
        is_owner=privacy.is_owner(db, user),
        privacy=PrivacyStatus(
            policy_version=privacy.retention()["policy_version"],
            accepted_policy_version=user.accepted_policy_version,
            deletion_scheduled_for=org.deletion_scheduled_for,
        ),
    )
