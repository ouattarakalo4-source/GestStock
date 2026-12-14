"""Limitation des tentatives de connexion et journaux applicatifs (T26)."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.core.database import SessionLocal
from app.models import LoginAttempt
from conftest import register

EMAIL = "awa@example.ci"
GOOD = "Tq8!Lune-Bissap-47"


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



def test_new_passwords_use_argon2id_and_accept_long_accented_passwords(client):
    from app.core.database import SessionLocal
    from app.models import User

    base = {"display_name": "Awa", "organization_name": "Boutique Awa"}
    long_pw = "Été à Grand-Lahou, pirogue bleue et café noir 7 " * 2  # > 72 octets : impossible avec bcrypt
    r = client.post("/api/v1/auth/register", json={**base, "email": "argon@example.ci", "password": long_pw})
    assert r.status_code in (200, 201)
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.email == "argon@example.ci")).password_hash.startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert client.post("/api/v1/auth/login", json={"identifier": "argon@example.ci", "password": long_pw}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"identifier": "argon@example.ci", "password": long_pw[:-1]}).status_code == 401
    r = client.post("/api/v1/auth/register", json={**base, "email": "trop@example.ci", "password": "a" * 129})
    assert r.status_code == 422 and r.json()["detail"][0]["msg"].endswith("128 caractères maximum.")
    r = client.post("/api/v1/auth/register", json={**base, "email": "court@example.ci", "password": "a" * 7})
    assert r.status_code == 422 and r.json()["detail"][0]["msg"].endswith("12 caractères minimum.")


def test_legacy_bcrypt_account_is_upgraded_to_argon2id_at_login(client):
    import bcrypt as _bcrypt

    from app.core.database import SessionLocal
    from app.models import User

    client.post("/api/v1/auth/register", json={"display_name": "Ancien", "organization_name": "Boutique Ancienne",
                                               "email": "ancien@example.ci", "password": "Kp7#vertMango-92"})
    legacy = _bcrypt.hashpw(b"Kp7#vertMango-92", _bcrypt.gensalt(rounds=4)).decode()
    with SessionLocal() as db:
        db.scalar(select(User).where(User.email == "ancien@example.ci")).password_hash = legacy
        db.commit()
    # Mauvais mot de passe : refusé, empreinte bcrypt inchangée
    assert client.post("/api/v1/auth/login", json={"identifier": "ancien@example.ci", "password": "faux-mot-de-passe"}).status_code == 401
    with SessionLocal() as db:
        assert db.scalar(select(User).where(User.email == "ancien@example.ci")).password_hash == legacy
    # Bon mot de passe : connecté, et l'empreinte devient Argon2id
    assert client.post("/api/v1/auth/login", json={"identifier": "ancien@example.ci", "password": "Kp7#vertMango-92"}).status_code == 200
    with SessionLocal() as db:
        upgraded = db.scalar(select(User).where(User.email == "ancien@example.ci")).password_hash
    assert upgraded.startswith("$argon2id$")
    assert client.post("/api/v1/auth/login", json={"identifier": "ancien@example.ci", "password": "Kp7#vertMango-92"}).status_code == 200


def test_raising_argon2_settings_rehashes_at_next_login(client, monkeypatch):
    from app.core import security
    from app.core.config import get_settings
    from app.core.database import SessionLocal
    from app.models import User

    client.post("/api/v1/auth/register", json={"display_name": "Awa", "organization_name": "Boutique Awa",
                                               "email": "reglage@example.ci", "password": "Gw5!Sable-Ocre-64"})
    monkeypatch.setattr(get_settings(), "argon2_time_cost", 3)
    security._hasher.cache_clear()
    try:
        assert client.post("/api/v1/auth/login", json={"identifier": "reglage@example.ci", "password": "Gw5!Sable-Ocre-64"}).status_code == 200
        with SessionLocal() as db:
            assert ",t=3," in db.scalar(select(User).where(User.email == "reglage@example.ci")).password_hash
    finally:
        monkeypatch.undo()
        security._hasher.cache_clear()


def test_security_headers_on_every_response(client, monkeypatch):
    from app.core.config import get_settings

    r = client.post("/api/v1/auth/login", json={"identifier": "personne@example.ci", "password": "x"})
    h = r.headers
    assert h["x-content-type-options"] == "nosniff" and h["referrer-policy"] == "no-referrer"
    assert h["x-frame-options"] == "DENY" and "frame-ancestors 'none'" in h["content-security-policy"]
    assert h["cache-control"] == "no-store"  # réponses d'authentification jamais en cache
    assert "strict-transport-security" not in h  # désactivé par défaut, et requête en HTTP
    assert "content-security-policy" not in client.get("/docs").headers  # page d'aide de l'API

    s = get_settings()
    monkeypatch.setattr(s, "hsts_max_age", 300)
    monkeypatch.setattr(s, "trust_proxy", True)
    assert "strict-transport-security" not in client.get("/health").headers  # toujours en HTTP
    r = client.get("/health", headers={"X-Forwarded-Proto": "https"})
    assert r.headers["strict-transport-security"] == "max-age=300; includeSubDomains"
