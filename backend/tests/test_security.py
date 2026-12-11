"""Limitation des tentatives de connexion et journaux applicatifs (T26)."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.core.database import SessionLocal
from app.models import LoginAttempt
from conftest import register

EMAIL = "awa@example.ci"
GOOD = "motdepasse123"


def _login(client, ident=EMAIL, password=GOOD, ip=None):
    headers = {"X-Forwarded-For": ip} if ip else {}
    return client.post("/api/v1/auth/login", json={"identifier": ident, "password": password}, headers=headers)


def _age_attempts(minutes: int) -> None:
    with SessionLocal() as db:
        db.execute(update(LoginAttempt).values(created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes)))
        db.commit()


def test_lockout_after_five_failures_even_with_good_password(client):
    register(client)
    for _ in range(5):
        assert _login(client, password="mauvais").status_code == 401
    r = _login(client)
    assert r.status_code == 429
    assert "Trop de tentatives" in r.json()["detail"]
    assert 0 < int(r.headers["Retry-After"]) <= 15 * 60
    # Même identifiant écrit autrement : même compteur
    assert _login(client, ident="  AWA@example.ci ").status_code == 429


def test_lock_expires_after_window(client):
    register(client)
    for _ in range(5):
        _login(client, password="mauvais")
    assert _login(client).status_code == 429
    _age_attempts(16)
    assert _login(client).status_code == 200


def test_success_resets_counter(client):
    register(client)
    for _ in range(4):
        _login(client, password="mauvais")
    assert _login(client).status_code == 200
    for _ in range(4):
        assert _login(client, password="mauvais").status_code == 401
    assert _login(client).status_code == 200


def test_unknown_identifier_is_throttled_too(client):
    # Ne pas révéler qu'un compte n'existe pas : même comportement
    for _ in range(5):
        assert _login(client, ident="+2250700009999", password="x").status_code == 401
    assert _login(client, ident="+225 07 00 00 99 99", password="x").status_code == 429


def test_other_account_not_blocked(client):
    register(client)
    register(client, email="kone@example.ci", org="Boutique Koné")
    for _ in range(5):
        _login(client, password="mauvais")
    assert _login(client).status_code == 429
    assert _login(client, ident="kone@example.ci").status_code == 200


def test_ip_limit_against_password_spraying(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "trust_proxy", True)
    register(client)
    for i in range(20):
        assert _login(client, ident=f"+22507000{i:05d}", password="x", ip="41.66.1.1").status_code == 401
    # Cette IP est bloquée, même pour un compte valide…
    assert _login(client, ip="41.66.1.1").status_code == 429
    # …mais pas les autres clients
    assert _login(client, ip="41.66.1.2").status_code == 200


def test_attempts_store_no_plain_identifier_and_are_purged(client):
    register(client)
    _login(client, password="mauvais")
    with SessionLocal() as db:
        rows = db.scalars(select(LoginAttempt)).all()
        assert rows and all(EMAIL not in r.identifier_hash for r in rows)
    _age_attempts(25 * 60)
    _login(client, password="mauvais")
    with SessionLocal() as db:
        assert len(db.scalars(select(LoginAttempt)).all()) == 1


def test_request_id_and_access_log(client, caplog):
    caplog.set_level(logging.INFO, logger="geststock")
    logging.getLogger("geststock").propagate = True
    try:
        r = client.get("/api/v1/auth/me", headers={"X-Request-ID": "essai-123"})
        assert r.headers["X-Request-ID"] == "essai-123"
        assert client.get("/health").headers["X-Request-ID"]
        _login(client, password="un-secret-a-ne-pas-journaliser")
    finally:
        logging.getLogger("geststock").propagate = False
    text = caplog.text
    assert "GET /api/v1/auth/me 401" in text
    assert "auth.login.failed" in text
    assert "un-secret-a-ne-pas-journaliser" not in text and EMAIL not in text
    assert "/health" not in text


def test_unhandled_error_hides_details(client, monkeypatch):
    from app.api import auth

    def boom(*_a, **_k):
        raise RuntimeError("détail interne secret")

    monkeypatch.setattr(auth.login_guard, "check", boom)
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.post("/api/v1/auth/login", json={"identifier": EMAIL, "password": GOOD})
    assert r.status_code == 500
    body = r.json()
    assert "secret" not in body["detail"] and body["request_id"] == r.headers["X-Request-ID"]


def test_cloudflare_client_ip_header(client, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "trust_proxy", True)
    monkeypatch.setattr(settings, "client_ip_header", "CF-Connecting-IP")
    register(client)
    headers = {"CF-Connecting-IP": "102.64.1.1", "X-Forwarded-For": "102.64.1.1, 172.70.1.1"}
    for i in range(20):
        client.post("/api/v1/auth/login", json={"identifier": f"+22507001{i:05d}", "password": "x"}, headers=headers)
    blocked = client.post("/api/v1/auth/login", json={"identifier": EMAIL, "password": GOOD}, headers=headers)
    assert blocked.status_code == 429
    other = client.post("/api/v1/auth/login", json={"identifier": EMAIL, "password": GOOD},
                        headers={"CF-Connecting-IP": "102.64.1.2"})
    assert other.status_code == 200


def test_password_longer_than_bcrypt_limit_is_refused_cleanly(client):
    """bcrypt ne prend que 72 octets : au-delà, refus clair (422) et non erreur 500."""
    base = {"display_name": "Awa", "organization_name": "Boutique Awa", "accept_policy_version": None}
    r = client.post("/api/v1/auth/register", json={**base, "email": "long@example.ci", "password": "a" * 73})
    assert r.status_code == 422 and r.json()["detail"][0]["msg"].endswith("72 caractères maximum (moins avec des lettres accentuées)")
    # 40 lettres accentuées = 80 octets : refusé aussi, avec un message lisible
    r = client.post("/api/v1/auth/register", json={**base, "email": "accent@example.ci", "password": "é" * 40})
    assert r.status_code == 422 and "72 caractères maximum" in r.text
    r = client.post("/api/v1/auth/register", json={**base, "email": "ok@example.ci", "password": "é" * 36})
    assert r.status_code in (200, 201)
    assert client.post("/api/v1/auth/login", json={"identifier": "ok@example.ci", "password": "é" * 36}).status_code == 200
