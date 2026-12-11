"""Mon compte : rectification, export, suppression (droits de la loi n° 2013-450) — T28."""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.core.deps import CurrentUser, DbSession
from app.core.security import hash_password, verify_password
from app.services.password_policy import check_new_password_for_user
from app.schemas import (
    AccountDeleteIn,
    AccountDeleteOut,
    ContactChangeIn,
    ContactConfirmIn,
    PasswordChangeIn,
    PolicyAcceptIn,
    PrivacyPolicyOut,
    ProfileUpdate,
    RetentionOut,
    TokenOut,
    UserOut,
)
from app.services import contact_change, privacy
from app.services.common import audit

router = APIRouter(prefix="/account", tags=["Mon compte"])
legal = APIRouter(prefix="/legal", tags=["Mon compte"])


def _tokens(user) -> TokenOut:
    from app.api.auth import _tokens as make

    return make(user)


@legal.get("/retention", response_model=RetentionOut)
def retention() -> RetentionOut:
    """Durées de conservation en vigueur (lues par l'app et la politique de confidentialité)."""
    return RetentionOut(**privacy.retention())


@legal.get("/privacy", response_model=PrivacyPolicyOut)
def privacy_policy() -> PrivacyPolicyOut:
    """Politique de confidentialité en vigueur (Markdown), complétée avec la configuration."""
    return PrivacyPolicyOut(**privacy.privacy_policy())


@router.patch("", response_model=UserOut)
def update_profile(data: ProfileUpdate, user: CurrentUser, db: DbSession) -> UserOut:
    user.display_name = data.display_name.strip()
    audit(db, organization_id=user.organization_id, user_id=user.id, action="account.rename", entity="user", entity_id=str(user.id))
    db.commit()
    return UserOut.model_validate(user)


@router.post("/contact", status_code=status.HTTP_202_ACCEPTED)
def request_contact_change(data: ContactChangeIn, user: CurrentUser, db: DbSession) -> dict:
    """Envoie un code à 6 chiffres à la nouvelle adresse. Rien ne change avant sa saisie."""
    try:
        contact_change.request_change(db, user, data.channel, data.value)
    except contact_change.ContactError as e:
        raise HTTPException(e.status, str(e)) from e
    return {"message": "Un code à 6 chiffres vient d’être envoyé à la nouvelle adresse."}


@router.post("/contact/confirm", response_model=UserOut)
def confirm_contact_change(data: ContactConfirmIn, user: CurrentUser, db: DbSession) -> UserOut:
    try:
        return UserOut.model_validate(contact_change.confirm_change(db, user, data.code))
    except contact_change.ContactError as e:
        raise HTTPException(e.status, str(e)) from e


@router.post("/password", response_model=TokenOut)
def change_password(data: PasswordChangeIn, user: CurrentUser, db: DbSession) -> TokenOut:
    """Les autres téléphones sont déconnectés ; celui-ci reçoit de nouveaux jetons."""
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe actuel incorrect")
    if data.new_password == data.current_password:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Le nouveau mot de passe doit être différent de l’actuel.")
    problem = check_new_password_for_user(db, user, data.new_password)
    if problem:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, problem)
    user.password_hash = hash_password(data.new_password)
    user.token_version = (user.token_version or 0) + 1
    audit(db, organization_id=user.organization_id, user_id=user.id, action="account.password_change", entity="user", entity_id=str(user.id))
    db.commit()
    return _tokens(user)


@router.post("/policy", status_code=status.HTTP_204_NO_CONTENT)
def accept_policy(data: PolicyAcceptIn, user: CurrentUser, db: DbSession) -> None:
    current = privacy.retention()["policy_version"]
    if data.version != current:
        raise HTTPException(status.HTTP_409_CONFLICT, f"La politique en vigueur est la version {current}")
    user.accepted_policy_version = current
    user.policy_accepted_at = privacy.now()
    db.commit()


@router.get("/export")
def export(user: CurrentUser, db: DbSession) -> JSONResponse:
    """Toutes les données du compte (et de l'organisation pour le propriétaire), en JSON."""
    data = privacy.export_data(db, user)
    audit(db, organization_id=user.organization_id, user_id=user.id, action="account.export", entity="user", entity_id=str(user.id))
    db.commit()
    stamp = privacy.now().strftime("%Y-%m-%d")
    return JSONResponse(data, headers={"Content-Disposition": f'attachment; filename="geststock-export-{stamp}.json"'})


@router.post("/delete", response_model=AccountDeleteOut)
def delete_account(data: AccountDeleteIn, user: CurrentUser, db: DbSession) -> AccountDeleteOut:
    """Employé : données personnelles effacées tout de suite.
    Propriétaire : toute l'organisation est effacée après le délai de grâce (annulable)."""
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe incorrect")
    if not privacy.is_owner(db, user):
        privacy.delete_staff_account(db, user)
        return AccountDeleteOut(status="deleted")
    org = user.organization
    if org.deletion_scheduled_for is not None:
        return AccountDeleteOut(status="scheduled", deletion_scheduled_for=org.deletion_scheduled_for)
    if (data.confirm_name or "").strip().casefold() != org.name.strip().casefold():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Tapez exactement « {org.name} » pour confirmer")
    when = privacy.schedule_organization_deletion(db, user)
    return AccountDeleteOut(status="scheduled", deletion_scheduled_for=when)


@router.post("/delete/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel_deletion(user: CurrentUser, db: DbSession) -> None:
    if not privacy.is_owner(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Réservé au propriétaire")
    if user.organization.deletion_scheduled_for is None:
        return
    privacy.cancel_organization_deletion(db, user)
