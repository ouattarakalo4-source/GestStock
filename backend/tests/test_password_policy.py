"""Exigences des nouveaux mots de passe : mêmes règles que l'app, vérifiées par le serveur."""

import json
import logging
import re
from pathlib import Path

import pytest

from app.services.password_policy import evaluate, personal_tokens
from conftest import register

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "shared/password-vectors.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", VECTORS, ids=[c["password"][:24] or "(vide)" for c in VECTORS])
def test_rule_matches_shared_vectors(case):
    """Les cas communs avec l'app (mobile : npm run test:password) donnent le même résultat."""
    tokens = personal_tokens(*case["personal"])
    e = evaluate(case["password"], tokens)
    assert tokens == case["tokens"]
    assert (e.score, e.meets_minimum, e.problem, e.checks) == (case["score"], case["meetsMinimum"], case["problem"], case["checks"])
    assert abs(e.bits - case["bits"]) <= 0.11


BASE = {"display_name": "Awa Koné", "organization_name": "Ets Koné", "store_name": "Boutique Cocody"}


@pytest.mark.parametrize("password,expected", [
    ("Zq9!Lp3#", "12 caractères minimum"),
    ("Password123!", "trop courant"),
    ("Abidjan2026!!", "trop courant"),
    ("azertyuiop1234", "trop courant"),
    ("motdepasseadmin", "trop facile à deviner"),
])
def test_register_refuses_weak_passwords(client, password, expected):
    r = client.post("/api/v1/auth/register", json={**BASE, "email": "awa@example.ci", "password": password})
    assert r.status_code == 422 and expected in r.text
    assert password not in r.text  # la réponse ne renvoie jamais le mot de passe


@pytest.mark.parametrize("password", ["Kone#Secure-2024x", "Cocody-Rouge-73!", "07671375Xy!zW"])
def test_register_refuses_personal_information(client, password):
    r = client.post("/api/v1/auth/register", json={**BASE, "phone": "0767137515", "password": password})
    assert r.status_code == 422 and "votre nom, votre téléphone" in r.json()["detail"]


def test_long_passphrase_without_symbols_is_accepted(client):
    r = client.post("/api/v1/auth/register", json={**BASE, "email": "phrase@example.ci", "password": "pirogue bleue sous la lune de sable"})
    assert r.status_code in (200, 201)


def test_change_password_checks_rules_personal_info_and_reuse(client):
    api = register(client, email="awa@example.ci", org="Boutique Awa")
    url, cur = "/api/v1/account/password", "Tq8!Lune-Bissap-47"
    assert client.post(url, headers=api.headers, json={"current_password": cur, "new_password": "court"}).status_code == 422
    r = client.post(url, headers=api.headers, json={"current_password": cur, "new_password": cur})
    assert r.status_code == 422 and "différent" in r.json()["detail"]
    r = client.post(url, headers=api.headers, json={"current_password": cur, "new_password": "Boutique#Awa-9182x"})
    assert r.status_code == 422 and "votre nom" in r.json()["detail"]
    assert client.post(url, headers=api.headers, json={"current_password": cur, "new_password": "Gw5!Sable-Ocre-64"}).status_code == 200


def test_reset_refuses_personal_info_and_keeps_the_code_usable(client, caplog):
    register(client, email="awa@example.ci", org="Boutique Awa")
    caplog.set_level("WARNING", logger="geststock.notify")
    client.post("/api/v1/auth/password/forgot", json={"identifier": "awa@example.ci", "channel": "email"})
    code = re.search(r"\b(\d{6})\b", [r.getMessage() for r in caplog.records if r.name == "geststock.notify"][-1]).group(1)
    token = client.post("/api/v1/auth/password/verify", json={"identifier": "awa@example.ci", "code": code}).json()["reset_token"]
    r = client.post("/api/v1/auth/password/reset", json={"reset_token": token, "new_password": "Boutique#Awa-9182x"})
    assert r.status_code == 400 and "votre nom" in r.json()["detail"]
    r = client.post("/api/v1/auth/password/reset", json={"reset_token": token, "new_password": "Gw5!Sable-Ocre-64"})
    assert r.status_code == 200


def test_member_temporary_password_must_meet_rules(client):
    api = register(client, email="awa@example.ci", org="Boutique Awa")
    url = f"/api/v1/stores/{api.store_id}/members"
    body = {"display_name": "Moussa Traoré", "phone": "0102030405", "role": "CASHIER"}
    r = client.post(url, headers=api.headers, json={**body, "password": "abcd1234"})
    assert r.status_code == 422
    r = client.post(url, headers=api.headers, json={**body, "password": "Moussa#Caisse-77x"})
    assert r.status_code == 422 and "votre nom" in r.json()["detail"]
    assert client.post(url, headers=api.headers, json={**body, "password": "Rv7#Hc2!pL9$wN4k"}).status_code in (200, 201)


def test_passwords_never_reach_the_logs(client, caplog):
    caplog.set_level(logging.DEBUG)
    secret = "Wq3!Secret-Unique-58z"
    client.post("/api/v1/auth/register", json={**BASE, "email": "log@example.ci", "password": secret})
    client.post("/api/v1/auth/login", json={"identifier": "log@example.ci", "password": secret})
    client.post("/api/v1/auth/login", json={"identifier": "log@example.ci", "password": secret + "x"})
    client.post("/api/v1/auth/register", json={**BASE, "email": "log2@example.ci", "password": "court!"})
    assert all(secret not in r.getMessage() and "court!" not in r.getMessage() for r in caplog.records)
