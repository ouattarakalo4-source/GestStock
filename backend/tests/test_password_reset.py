"""Réinitialisation du mot de passe par code (SMS ou e-mail)."""

import re

import pytest

from conftest import register

LOGGER = "geststock.notify"


def _code(caplog) -> str:
    msgs = [r.getMessage() for r in caplog.records if r.name == LOGGER]
    assert msgs, "aucun message envoyé"
    return re.search(r"\b(\d{6})\b", msgs[-1]).group(1)


@pytest.fixture
def account(client):
    register(client)  # awa@example.ci / Tq8!Lune-Bissap-47
    return "awa@example.ci"


def test_full_reset_by_email(client, account, caplog):
    caplog.set_level("WARNING", logger=LOGGER)
    old = client.post("/api/v1/auth/login", json={"identifier": account, "password": "Tq8!Lune-Bissap-47"}).json()
    r = client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    assert r.status_code == 202
    code = _code(caplog)

    r = client.post("/api/v1/auth/password/verify", json={"identifier": account, "code": code})
    assert r.status_code == 200
    token = r.json()["reset_token"]

    r = client.post("/api/v1/auth/password/reset", json={"reset_token": token, "new_password": "Zb6@Mangue_Ciel_38"})
    assert r.status_code == 200 and r.json()["access_token"]

    # Nouveau mot de passe valable, ancien refusé
    assert client.post("/api/v1/auth/login", json={"identifier": account, "password": "Zb6@Mangue_Ciel_38"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"identifier": account, "password": "Tq8!Lune-Bissap-47"}).status_code == 401
    # Les anciennes sessions sont fermées
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": old["refresh_token"]}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old['access_token']}"}).status_code == 401
    # Le jeton de réinitialisation ne sert qu'une fois
    assert client.post("/api/v1/auth/password/reset", json={"reset_token": token, "new_password": "Hn3%Baobab-Gris-25"}).status_code == 400


def test_unknown_account_same_answer(client, account, caplog):
    caplog.set_level("WARNING", logger=LOGGER)
    known = client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    unknown = client.post("/api/v1/auth/password/forgot", json={"identifier": "personne@example.ci", "channel": "email"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    # Pas de téléphone sur ce compte : rien n'est envoyé par SMS, réponse identique
    before = len([r for r in caplog.records if r.name == LOGGER])
    sms = client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "sms"})
    assert sms.json() == known.json()
    assert len([r for r in caplog.records if r.name == LOGGER]) == before


def test_wrong_code_attempts_are_limited(client, account, caplog):
    caplog.set_level("WARNING", logger=LOGGER)
    client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    code = _code(caplog)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert client.post("/api/v1/auth/password/verify", json={"identifier": account, "code": wrong}).status_code == 400
    # Après 5 erreurs, même le bon code est refusé
    assert client.post("/api/v1/auth/password/verify", json={"identifier": account, "code": code}).status_code == 400


def test_new_code_replaces_previous_and_sending_is_limited(client, account, caplog):
    caplog.set_level("WARNING", logger=LOGGER)
    client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    first = _code(caplog)
    client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    second = _code(caplog)
    if first != second:
        assert client.post("/api/v1/auth/password/verify", json={"identifier": account, "code": first}).status_code == 400
    assert client.post("/api/v1/auth/password/verify", json={"identifier": account, "code": second}).status_code == 200
    # 3 envois au plus par fenêtre de 15 minutes
    client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    n = len([r for r in caplog.records if r.name == LOGGER])
    client.post("/api/v1/auth/password/forgot", json={"identifier": account, "channel": "email"})
    assert len([r for r in caplog.records if r.name == LOGGER]) == n
