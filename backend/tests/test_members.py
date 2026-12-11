"""Gestion des membres par le propriétaire : rôle, désactivation, réactivation (T23)."""

from conftest import Api, register


def _add(client, api: Api, phone="+2250700000011", role="CASHIER", password="Rv7#Hc2!pL9$wN4k"):
    r = client.post(f"/api/v1/stores/{api.store_id}/members", headers=api.headers, json={
        "display_name": "Awa", "phone": phone, "password": password, "role": role})
    assert r.status_code == 201, r.text
    return r.json()


def _login(client, phone, password="Rv7#Hc2!pL9$wN4k"):
    return client.post("/api/v1/auth/login", json={"identifier": phone, "password": password})


def test_list_shows_identifiers_and_state(client, api: Api):
    m = _add(client, api)
    assert m["phone"] == "+2250700000011" and m["is_active"] is True and m["joined_at"]
    rows = api.get(f"/api/v1/stores/{api.store_id}/members")
    assert [r["role"] for r in rows] == ["OWNER", "CASHIER"]


def test_change_role_takes_effect_immediately(client, api: Api):
    pid = api.create_product()
    m = _add(client, api)
    cashier = Api(client, _login(client, "+2250700000011").json()["access_token"])
    assert client.get(f"/api/v1/stores/{api.store_id}/reports/summary", headers=cashier.headers).status_code == 403

    r = client.patch(f"/api/v1/stores/{api.store_id}/members/{m['user_id']}", headers=api.headers, json={"role": "MANAGER"})
    assert r.status_code == 200 and r.json()["role"] == "MANAGER"
    # Même jeton : la permission vient du rôle en base, pas du jeton
    assert client.get(f"/api/v1/stores/{api.store_id}/reports/summary", headers=cashier.headers).status_code == 200
    sale = cashier.sale_op(pid, 1)
    assert cashier.push(sale)[0]["status"] == "APPLIED"

    logs = client.get(f"/api/v1/stores/{api.store_id}/members", headers=api.headers).json()
    assert logs[1]["role"] == "MANAGER"


def test_deactivate_cuts_sessions_and_login_then_reactivate(client, api: Api):
    m = _add(client, api)
    tokens = _login(client, "+2250700000011").json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    r = client.patch(f"/api/v1/stores/{api.store_id}/members/{m['user_id']}", headers=api.headers, json={"is_active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    bad = _login(client, "+2250700000011")
    assert bad.status_code == 403 and "désactivé" in bad.json()["detail"]
    # Mauvais mot de passe : on ne révèle rien
    assert _login(client, "+2250700000011", "mauvais123").status_code == 401

    r = client.patch(f"/api/v1/stores/{api.store_id}/members/{m['user_id']}", headers=api.headers, json={"is_active": True})
    assert r.status_code == 200 and r.json()["is_active"] is True
    assert _login(client, "+2250700000011").status_code == 200


def test_deactivated_member_frees_a_seat(client, api: Api):
    # Offre par défaut : 2 utilisateurs par boutique (propriétaire + 1)
    m = _add(client, api)
    r = client.post(f"/api/v1/stores/{api.store_id}/members", headers=api.headers, json={
        "display_name": "Koné", "phone": "+2250700000012", "password": "Rv7#Hc2!pL9$wN4k", "role": "CASHIER"})
    assert r.status_code == 402
    client.patch(f"/api/v1/stores/{api.store_id}/members/{m['user_id']}", headers=api.headers, json={"is_active": False})
    m2 = _add(client, api, phone="+2250700000012")
    # Réactiver le premier dépasserait la limite
    r = client.patch(f"/api/v1/stores/{api.store_id}/members/{m['user_id']}", headers=api.headers, json={"is_active": True})
    assert r.status_code == 402
    assert m2["is_active"] is True


def test_guards(client, api: Api):
    m = _add(client, api, role="MANAGER")
    owner_id = api.me["user"]["id"]
    url = f"/api/v1/stores/{api.store_id}/members"
    # Le propriétaire ne se modifie pas lui-même, et ne peut pas nommer un autre propriétaire
    assert client.patch(f"{url}/{owner_id}", headers=api.headers, json={"is_active": False}).status_code == 403
    assert client.patch(f"{url}/{m['user_id']}", headers=api.headers, json={"role": "OWNER"}).status_code == 422
    assert client.patch(f"{url}/{m['user_id']}", headers=api.headers, json={}).status_code == 422
    # Un gérant ne gère pas les membres
    manager = Api(client, _login(client, "+2250700000011").json()["access_token"])
    assert client.patch(f"{url}/{owner_id}", headers=manager.headers, json={"role": "CASHIER"}).status_code == 403
    assert client.get(url, headers=manager.headers).status_code == 403
    # Membre d'une autre boutique : introuvable
    other_api = register(client, email="autre@example.ci", org="Autre")
    r = client.patch(f"/api/v1/stores/{other_api.store_id}/members/{m['user_id']}", headers=other_api.headers, json={"role": "CASHIER"})
    assert r.status_code == 404


def test_member_changes_are_audited(client, api: Api):
    from sqlalchemy import select

    from app.core.database import SessionLocal
    from app.models import AuditLog

    m = _add(client, api)
    url = f"/api/v1/stores/{api.store_id}/members/{m['user_id']}"
    client.patch(url, headers=api.headers, json={"role": "MANAGER"})
    client.patch(url, headers=api.headers, json={"is_active": False})
    with SessionLocal() as db:
        actions = db.scalars(select(AuditLog.action).where(AuditLog.entity_id == m["user_id"]).order_by(AuditLog.created_at)).all()
    assert actions == ["member.add", "member.role_change", "member.deactivate"]
