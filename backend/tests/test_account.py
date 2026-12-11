"""Mon compte : rectification, export, suppression et effacement automatique (T28)."""

import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from app.core.database import SessionLocal
from app.models import AuditLog, ContactChange, LoginAttempt, Organization, PasswordReset, Sale, Store, User
from app.services import privacy
from conftest import Api, register

PWD = "Tq8!Lune-Bissap-47"
NOTIFY = "geststock.notify"


def _code(caplog) -> str:
    msgs = [r.getMessage() for r in caplog.records if r.name == NOTIFY]
    assert msgs, "aucun message envoyé"
    return re.search(r"\b(\d{6})\b", msgs[-1]).group(1)


def _login(client, ident, password=PWD):
    return client.post("/api/v1/auth/login", json={"identifier": ident, "password": password})


def _add_cashier(client, api: Api, phone="+2250700000021"):
    r = client.post(f"/api/v1/stores/{api.store_id}/members", headers=api.headers, json={
        "display_name": "Yao Kouassi", "phone": phone, "password": "Rv7#Hc2!pL9$wN4k", "role": "CASHIER"})
    assert r.status_code == 201
    return Api(client, _login(client, phone, "Rv7#Hc2!pL9$wN4k").json()["access_token"]), r.json()["user_id"]


@pytest.fixture(autouse=True)
def _propagate(caplog):
    import logging

    caplog.set_level("INFO", logger="geststock")
    logging.getLogger("geststock").propagate = True
    yield
    logging.getLogger("geststock").propagate = False


# ------------------------------------------------------------------ rectification


def test_rename(client):
    api = register(client)
    r = client.patch("/api/v1/account", headers=api.headers, json={"display_name": "Awa Traoré"})
    assert r.status_code == 200 and r.json()["display_name"] == "Awa Traoré"


def test_change_email_needs_code_sent_to_new_address(client, caplog):
    api = register(client)
    r = client.post("/api/v1/account/contact", headers=api.headers, json={"channel": "email", "value": "Nouvelle@Example.ci"})
    assert r.status_code == 202
    assert "nouvelle@example.ci" in [r.getMessage() for r in caplog.records if r.name == NOTIFY][-1]
    # Rien ne change avant le code : l'ancienne adresse marche toujours
    assert _login(client, "awa@example.ci").status_code == 200
    bad = client.post("/api/v1/account/contact/confirm", headers=api.headers, json={"code": "000000"})
    assert bad.status_code == 400
    ok = client.post("/api/v1/account/contact/confirm", headers=api.headers, json={"code": _code(caplog)})
    assert ok.status_code == 200 and ok.json()["email"] == "nouvelle@example.ci"
    assert _login(client, "nouvelle@example.ci").status_code == 200
    assert _login(client, "awa@example.ci").status_code == 401


def test_change_phone_taken_or_invalid(client):
    api = register(client)
    register(client, email="kone@example.ci", org="Koné")
    _add_cashier(client, api)
    r = client.post("/api/v1/account/contact", headers=api.headers, json={"channel": "sms", "value": "+225 07 00 00 00 21"})
    assert r.status_code == 409
    r = client.post("/api/v1/account/contact", headers=api.headers, json={"channel": "email", "value": "kone@example.ci"})
    assert r.status_code == 409
    assert client.post("/api/v1/account/contact", headers=api.headers, json={"channel": "email", "value": "pas-un-email"}).status_code == 422


def test_change_password_logs_out_other_devices(client):
    api = register(client)
    other = _login(client, "awa@example.ci").json()
    r = client.post("/api/v1/account/password", headers=api.headers, json={"current_password": "faux", "new_password": "Xm4$Pirogue-Vert-91"})
    assert r.status_code == 400
    r = client.post("/api/v1/account/password", headers=api.headers, json={"current_password": PWD, "new_password": "Xm4$Pirogue-Vert-91"})
    assert r.status_code == 200
    fresh = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=fresh).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {other['access_token']}"}).status_code == 401
    assert _login(client, "awa@example.ci", "Xm4$Pirogue-Vert-91").status_code == 200


# ------------------------------------------------------------------ accès / export


def test_export_owner_contains_shop_without_secrets(client):
    api = register(client)
    pid = api.create_product()
    api.push(api.sale_op(pid, 2))
    r = client.get("/api/v1/account/export", headers=api.headers)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    data = r.json()
    assert data["format_version"] == privacy.EXPORT_FORMAT_VERSION
    assert data["account"]["email"] == "awa@example.ci" and "password_hash" not in data["account"]
    store = data["stores"][0]
    assert len(store["products"]) == 1 and len(store["sales"]) == 1 and store["sale_items"]
    assert store["team"][0]["role"] == "OWNER"
    assert "password_hash" not in r.text


def test_export_staff_only_own_data(client):
    api = register(client)
    cashier, _ = _add_cashier(client, api)
    data = client.get("/api/v1/account/export", headers=cashier.headers).json()
    assert data["account"]["phone"] == "+2250700000021"
    assert "stores" not in data and data["memberships"][0]["role"] == "CASHIER"


def test_retention_is_public_and_in_me(client):
    r = client.get("/api/v1/legal/retention").json()
    assert r["account_deletion_grace_days"] == 30 and r["audit_log_days"] == 365
    api = register(client)
    me = api.get("/api/v1/auth/me")
    assert me["is_owner"] is True
    assert me["privacy"] == {"policy_version": r["policy_version"], "accepted_policy_version": None, "deletion_scheduled_for": None}
    assert client.post("/api/v1/account/policy", headers=api.headers, json={"version": "ancienne"}).status_code == 409
    assert client.post("/api/v1/account/policy", headers=api.headers, json={"version": r["policy_version"]}).status_code == 204
    assert api.get("/api/v1/auth/me")["privacy"]["accepted_policy_version"] == r["policy_version"]


# ------------------------------------------------------------------ suppression : employé


def test_staff_deletion_anonymizes_and_keeps_sales(client):
    api = register(client)
    pid = api.create_product()
    cashier, cashier_id = _add_cashier(client, api)
    sale = cashier.sale_op(pid, 1)
    assert cashier.push(sale)[0]["status"] == "APPLIED"

    assert client.post("/api/v1/account/delete", headers=cashier.headers, json={"password": "faux"}).status_code == 400
    r = client.post("/api/v1/account/delete", headers=cashier.headers, json={"password": "Rv7#Hc2!pL9$wN4k"})
    assert r.status_code == 200 and r.json()["status"] == "deleted"

    with SessionLocal() as db:
        u = db.get(User, uuid.UUID(cashier_id))
        for field, kind in privacy.USER_FIELDS.items():
            if kind == "personnelle":
                assert getattr(u, field) in (None, privacy.DELETED_NAME), field
        assert u.deleted_at is not None and not u.is_active
        assert db.scalar(select(Sale.user_id)) == u.id  # vente conservée
    assert _login(client, "+2250700000021", "Rv7#Hc2!pL9$wN4k").status_code == 401
    team = api.get(f"/api/v1/stores/{api.store_id}/members")
    assert [m["role"] for m in team] == ["OWNER"]  # libère sa place


def test_every_user_column_is_classified():
    """Ajouter une colonne à `users` sans la classer dans USER_FIELDS fait échouer ce test :
    on décide alors si elle est personnelle (et effacée par anonymize_user)."""
    assert set(User.__table__.columns.keys()) == set(privacy.USER_FIELDS)


# ------------------------------------------------------------------ suppression : propriétaire


def test_owner_deletion_grace_period_lock_and_cancel(client):
    api = register(client)
    cashier, _ = _add_cashier(client, api)
    url = "/api/v1/account/delete"
    r = client.post(url, headers=api.headers, json={"password": PWD, "confirm_name": "Autre nom"})
    assert r.status_code == 400 and "Boutique Awa" in r.json()["detail"]
    r = client.post(url, headers=api.headers, json={"password": PWD, "confirm_name": "  boutique awa "})
    assert r.status_code == 200 and r.json()["status"] == "scheduled"
    when = datetime.fromisoformat(r.json()["deletion_scheduled_for"])
    assert timedelta(days=29) < when - datetime.now(timezone.utc) <= timedelta(days=30)

    # Toutes les sessions sont coupées
    assert client.get("/api/v1/auth/me", headers=api.headers).status_code == 401
    assert client.get("/api/v1/auth/me", headers=cashier.headers).status_code == 401
    # L'employé ne peut plus se connecter ; le propriétaire oui, mais seulement pour annuler / exporter
    assert _login(client, "+2250700000021", "Rv7#Hc2!pL9$wN4k").status_code == 403
    owner = Api(client, _login(client, "awa@example.ci").json()["access_token"])
    assert owner.me["privacy"]["deletion_scheduled_for"]
    assert client.get(f"/api/v1/stores/{owner.store_id}/sync/pull", headers=owner.headers).status_code == 423
    assert client.get(f"/api/v1/stores/{owner.store_id}/members", headers=owner.headers).status_code == 423
    assert client.get("/api/v1/account/export", headers=owner.headers).status_code == 200

    assert client.post("/api/v1/account/delete/cancel", headers=owner.headers).status_code == 204
    assert owner.get("/api/v1/auth/me")["privacy"]["deletion_scheduled_for"] is None
    assert client.get(f"/api/v1/stores/{owner.store_id}/members", headers=owner.headers).status_code == 200
    assert _login(client, "+2250700000021", "Rv7#Hc2!pL9$wN4k").status_code == 200


def test_purge_erases_organization_after_grace_only(client):
    api = register(client)
    other = register(client, email="kone@example.ci", org="Koné")
    pid = api.create_product()
    api.push(api.sale_op(pid, 1))
    _add_cashier(client, api)
    client.post("/api/v1/account/delete", headers=api.headers, json={"password": PWD, "confirm_name": "Boutique Awa"})

    with SessionLocal() as db:
        assert privacy.purge(db)["deleted_organizations"] == 0  # délai pas écoulé
        db.execute(update(Organization).where(Organization.name == "Boutique Awa")
                   .values(deletion_scheduled_for=datetime.now(timezone.utc) - timedelta(minutes=1)))
        db.commit()
        assert privacy.purge(db)["deleted_organizations"] == 1
        assert db.scalar(select(Organization).where(Organization.name == "Boutique Awa")) is None
        assert db.scalars(select(User).where(User.email == "awa@example.ci")).first() is None
        assert len(db.scalars(select(Store)).all()) == 1  # seule la boutique de Koné reste
        assert db.scalar(select(Sale)) is None
    # L'autre organisation n'est pas touchée
    assert other.get("/api/v1/auth/me")["organization_name"] == "Koné"
    assert _login(client, "awa@example.ci").status_code == 401


def test_purge_retention_durations(client):
    api = register(client)
    old = datetime.now(timezone.utc) - timedelta(days=400)
    with SessionLocal() as db:
        org_id = db.scalar(select(Organization.id))
        user_id = db.scalar(select(User.id))
        db.add(AuditLog(organization_id=org_id, user_id=user_id, action="old", entity="x", created_at=old))
        db.add(AuditLog(organization_id=org_id, user_id=user_id, action="recent", entity="x"))
        db.add(LoginAttempt(identifier_hash="h", ip="1.1.1.1", created_at=old))
        db.add(PasswordReset(user_id=user_id, channel="sms", code_hash="x", expires_at=old))
        db.add(ContactChange(user_id=user_id, channel="sms", new_value="+225", code_hash="x", expires_at=old))
        db.commit()
        counts = privacy.purge(db)
        assert counts == {"login_attempts": 1, "verification_codes": 2, "audit_logs": 1, "deleted_organizations": 0, "usage_counts": 0}
        actions = db.scalars(select(AuditLog.action)).all()
        assert "old" not in actions and "recent" in actions
        assert privacy.purge(db) == {"login_attempts": 0, "verification_codes": 0, "audit_logs": 0, "deleted_organizations": 0, "usage_counts": 0}
    assert api.get("/api/v1/auth/me")


# ------------------------------------------------------------------ politique de confidentialité (T44)


def test_privacy_policy_uses_live_settings(client, monkeypatch):
    from app.core.config import get_settings

    r = client.get("/api/v1/legal/privacy").json()
    assert r["version"] == get_settings().privacy_policy_version
    text = r["markdown"]
    assert "{{" not in text and "12 mois" in text and "30 jours" in text
    assert "Aucune information sur les clients" in text and "ARTCI" in text
    assert "autorisation de l'ARTCI" not in text
    # Une durée changée dans la configuration change le texte : jamais de décalage
    monkeypatch.setattr(get_settings(), "audit_retention_days", 180)
    monkeypatch.setattr(get_settings(), "privacy_hosting_abroad", True)
    text = client.get("/api/v1/legal/privacy").json()["markdown"]
    assert "6 mois" in text and "autorisation de l'ARTCI" in text


def test_policy_accepted_at_registration(client):
    from app.core.config import get_settings

    version = get_settings().privacy_policy_version
    r = client.post("/api/v1/auth/register", json={
        "display_name": "Awa", "email": "awa@example.ci", "password": PWD, "organization_name": "Boutique Awa",
        "accept_policy_version": version})
    api = Api(client, r.json()["access_token"])
    assert api.me["privacy"]["accepted_policy_version"] == version
    # Une version qui n'est pas celle en vigueur n'est pas enregistrée
    r = client.post("/api/v1/auth/register", json={
        "display_name": "Koné", "email": "kone@example.ci", "password": PWD, "organization_name": "Koné",
        "accept_policy_version": "1999-01"})
    assert Api(client, r.json()["access_token"]).me["privacy"]["accepted_policy_version"] is None


def test_privacy_policy_names_backups_and_network(client, monkeypatch):
    from app.core.config import get_settings

    s = get_settings()
    text = client.get("/api/v1/legal/privacy").json()["markdown"]
    assert "Sauvegardes | 30 jours" in text and "Cloudflare" not in text  # pas de proxy configuré : rien d'annoncé
    for k, v in {"privacy_network": "Cloudflare", "privacy_backups": "Backblaze B2",
                 "privacy_backups_location": "dans l'Union européenne", "backup_retention_days": 14}.items():
        monkeypatch.setattr(s, k, v)
    text = client.get("/api/v1/legal/privacy").json()["markdown"]
    assert "**Cloudflare**" in text and "(Backblaze B2)" in text and "conservées : dans l'Union européenne" in text
    assert "Sauvegardes | 14 jours" in text and "au plus tard 14 jours" in text and "{{" not in text
    assert client.get("/api/v1/legal/retention").json()["backups_days"] == 14
