"""T41 — Tests de sécurité automatiques.

1. Isolation : une boutique (ou une entreprise) ne voit ni ne modifie jamais les données d'une autre.
2. Sessions : jetons expirés, falsifiés, volés ou révoqués refusés.
3. Entrées : données malformées ou piégées rejetées proprement (jamais d'erreur 500, rien d'exécuté).

Les routes sont lues dans le schéma OpenAPI : une route ajoutée plus tard est testée automatiquement.
"""

import json
import re
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.models import Product, Sale, User
from conftest import Api, register, uid

PASSWORD = "Tq8!Lune-Bissap-47"
CASHIER_PASSWORD = "Rv7#Hc2!pL9$wN4k"


# --------------------------------------------------------------------------- #
# Mise en place : deux entreprises avec des données, un caissier chez A
# --------------------------------------------------------------------------- #


class World:
    def __init__(self, client):
        self.c = client
        self.a = register(client, email="awa@boutique-a.ci", org="Quincaillerie Alpha")
        self.b = register(client, email="bakary@boutique-b.ci", org="Cosmétiques Bêta")
        self.a_pid = self.a.create_product(name="Ciment Alpha 50kg", qty=40, price=6500, barcode="6151234500001")
        sale = self.a.sale_op(self.a_pid, 2, price=6500)
        assert self.a.push(sale)[0]["status"] == "APPLIED"
        self.a_sale = sale["payload"]
        self.b_pid = self.b.create_product(name="Savon Bêta", qty=10, price=500)
        r = client.post(f"/api/v1/stores/{self.a.store_id}/members", headers=self.a.headers, json={
            "display_name": "Moussa Caissier", "email": "moussa@boutique-a.ci", "password": CASHIER_PASSWORD, "role": "CASHIER"})
        assert r.status_code in (200, 201), r.text
        self.a_cashier_id = r.json()["user_id"]
        login = client.post("/api/v1/auth/login", json={"identifier": "moussa@boutique-a.ci", "password": CASHIER_PASSWORD})
        assert login.status_code == 200, login.text
        self.cashier = Api(client, login.json()["access_token"])
        # Traces de A qui ne doivent jamais apparaître chez B
        self.a_secrets = [self.a.store_id, self.a_pid, self.a_sale["id"], "Ciment Alpha", "Quincaillerie Alpha",
                          "awa@boutique-a.ci", "moussa@boutique-a.ci", "6151234500001"]

    def a_snapshot(self):
        with SessionLocal() as db:
            p = db.get(Product, uuid.UUID(self.a_pid))
            s = db.get(Sale, uuid.UUID(self.a_sale["id"]))
            return (p.name, p.sale_price, p.quantity_cached if hasattr(p, "quantity_cached") else None,
                    s.status, s.payment_status, s.total_amount)


@pytest.fixture
def world(client):
    return World(client)


def _routes():
    """(méthode, chemin) de toutes les routes de l'API, lues dans le schéma OpenAPI."""
    out = []
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            out.append((method.upper(), path))
    return out


STORE_ROUTES = [(m, p) for m, p in _routes() if "{store_id}" in p]
SAMPLE_BODIES = {
    ("PATCH", "/api/v1/stores/{store_id}"): {"name": "Prise de contrôle"},
    ("POST", "/api/v1/stores/{store_id}/members"): {
        "display_name": "Intrus", "email": "intrus@example.ci", "password": "Wq3!Intrus-Unique-58z", "role": "OWNER"},
    ("PATCH", "/api/v1/stores/{store_id}/members/{user_id}"): {"role": "OWNER", "is_active": False},
}


def _fill(path: str, w: World, store_id: str) -> str:
    return (path.replace("{store_id}", store_id).replace("{product_id}", w.a_pid)
            .replace("{sale_id}", w.a_sale["id"]).replace("{user_id}", w.a_cashier_id))


def _call(client, method, url, headers, body=None, params=None):
    return client.request(method, url, headers=headers, json=body, params=params)


# --------------------------------------------------------------------------- #
# 1. Isolation entre boutiques et entreprises
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("method,path", STORE_ROUTES, ids=[f"{m} {p}" for m, p in STORE_ROUTES])
def test_other_company_cannot_reach_any_store_route(client, method, path):
    w = World(client)
    before = w.a_snapshot()
    params = {"period": "week", "format": "xlsx"} if "reports/period" in path else None
    r = _call(client, method, _fill(path, w, w.a.store_id), w.b.headers, SAMPLE_BODIES.get((method, path)), params)
    assert r.status_code == 404, (r.status_code, r.text)  # 404 : l'existence de la boutique n'est pas révélée
    for secret in w.a_secrets:
        assert secret not in r.text
    assert w.a_snapshot() == before


def test_foreign_resource_ids_inside_own_store_are_not_found(world):
    c, b = world.c, world.b
    base = f"/api/v1/stores/{b.store_id}"
    for url in (f"{base}/sales/{world.a_sale['id']}", f"{base}/sales/{world.a_sale['id']}/payment-history",
                f"{base}/products/{world.a_pid}/movements"):
        r = c.get(url, headers=b.headers)
        assert r.status_code == 404, (url, r.status_code, r.text)
    r = c.patch(f"{base}/members/{world.a_cashier_id}", headers=b.headers, json={"is_active": False})
    assert r.status_code == 404
    with SessionLocal() as db:
        assert db.get(User, uuid.UUID(world.a_cashier_id)).is_active is True


def test_sync_push_cannot_touch_another_company(world):
    a, b = world.a, world.b
    before = world.a_snapshot()
    item = world.a_sale["items"][0]
    attacks = [
        # Opération adressée directement à la boutique de A
        b.op("product.upsert", {"id": world.a_pid, "name": "Piraté", "sku": "X1", "sale_price": 1, "purchase_price": 1,
                                "alert_threshold": 0, "initial_quantity": 0, "initial_movement_id": uid()}, store_id=a.store_id),
        # Dans sa propre boutique, mais avec les identifiants de A
        b.op("product.upsert", {"id": world.a_pid, "name": "Piraté", "sku": "X2", "sale_price": 1, "purchase_price": 1,
                                "alert_threshold": 0, "initial_quantity": 0, "initial_movement_id": uid()}),
        b.op("stock.movement", {"id": uid(), "product_id": world.a_pid, "type": "OUT", "quantity": -40, "reason": "vol",
                                "occurred_at": datetime.now(timezone.utc).isoformat()}),
        b.sale_op(world.a_pid, 1, price=1),
        b.op("sale.mark_paid", {"sale_id": world.a_sale["id"], "payment_method": "CASH", "changed_at": datetime.now(timezone.utc).isoformat()}),
        b.op("sale.cancel", {"sale_id": world.a_sale["id"], "reason": "Erreur", "cancelled_at": datetime.now(timezone.utc).isoformat(),
                             "return_movements": {item["id"]: uid()}}),
        # Réutiliser l'identifiant d'une vente de A pour créer « sa » vente
        b.sale_op(world.b_pid, 1, price=500, sale_id=world.a_sale["id"]),
        # Réutiliser l'identifiant d'une ligne et d'un mouvement de A
        {**b.sale_op(world.b_pid, 1, price=500), "payload": {**b.sale_op(world.b_pid, 1, price=500)["payload"],
          "items": [{"id": item["id"], "product_id": world.b_pid, "quantity": 1, "unit_price": 500, "movement_id": item["movement_id"]}]}},
    ]
    results = world.c.post("/api/v1/sync/push", headers=b.headers, json={"device_id": "pirate", "operations": attacks})
    assert results.status_code == 200, results.text
    for op, res in zip(attacks, results.json()["results"]):
        assert res["status"] == "REJECTED", (op["type"], res)
        assert not res.get("server_entity") or world.a_pid not in json.dumps(res["server_entity"])
    assert world.a_snapshot() == before
    # A ne voit aucune trace de ces tentatives dans ses données
    assert world.a.product(world.a_pid)["name"] == "Ciment Alpha 50kg"


def test_pull_reports_audit_and_export_never_contain_other_company_data(world):
    b, c = world.b, world.c
    base = f"/api/v1/stores/{b.store_id}"
    responses = [
        c.get(f"{base}/sync/pull", headers=b.headers, params={"since": 0}),
        c.get(f"{base}/products", headers=b.headers, params={"q": "Ciment"}),
        c.get(f"{base}/products", headers=b.headers, params={"barcode": "6151234500001"}),
        c.get(f"{base}/sales", headers=b.headers),
        c.get(f"{base}/reports/summary", headers=b.headers),
        c.get(f"{base}/reports/top-products", headers=b.headers),
        c.get(f"{base}/reports/period", headers=b.headers, params={"period": "month"}),
        c.get(f"{base}/audit", headers=b.headers),
        c.get(f"{base}/members", headers=b.headers),
        c.get("/api/v1/account/export", headers=b.headers),
        c.get("/api/v1/auth/me", headers=b.headers),
    ]
    for r in responses:
        assert r.status_code == 200, (r.request.url, r.status_code, r.text)
        for secret in world.a_secrets:
            assert secret not in r.text, (r.request.url, secret)


def test_cashier_is_limited_to_selling(world):
    cash, c = world.cashier, world.c
    base = f"/api/v1/stores/{world.a.store_id}"
    for url in (f"{base}/reports/summary", f"{base}/reports/period?period=week", f"{base}/audit"):
        assert c.get(url, headers=cash.headers).status_code == 403, url
    member = {"display_name": "Nouveau Vendeur", "email": "vendeur@example.ci", "password": "Wq3!Secret-Unique-58z", "role": "CASHIER"}
    assert c.post(f"{base}/members", headers=cash.headers, json=member).status_code == 403
    assert c.patch(f"{base}/members/{world.a_cashier_id}", headers=cash.headers, json={"role": "MANAGER"}).status_code == 403
    assert c.patch(base, headers=cash.headers, json={"name": "Renommée"}).status_code == 403
    item = world.a_sale["items"][0]
    res = cash.push(
        cash.op("product.upsert", {"id": world.a_pid, "name": "Prix cassé", "sku": "Z", "sale_price": 1, "purchase_price": 1,
                                   "alert_threshold": 0, "initial_quantity": 0, "initial_movement_id": uid()}),
        cash.op("sale.cancel", {"sale_id": world.a_sale["id"], "reason": "Erreur", "cancelled_at": datetime.now(timezone.utc).isoformat(),
                                "return_movements": {item["id"]: uid()}}),
    )
    assert [r["status"] for r in res] == ["REJECTED", "REJECTED"]
    # Mais il peut vendre
    assert cash.push(cash.sale_op(world.a_pid, 1, price=6500))[0]["status"] == "APPLIED"


# --------------------------------------------------------------------------- #
# 2. Sessions : jetons expirés, falsifiés, volés ou révoqués
# --------------------------------------------------------------------------- #


def _forge(user_id: str, *, secret=None, alg="HS256", typ="access", tv=0, exp_delta=timedelta(minutes=5), drop=()):
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "type": typ, "tv": tv, "iat": int(now.timestamp()),
               "exp": int((now + exp_delta).timestamp()), "jti": uuid.uuid4().hex}
    for k in drop:
        payload.pop(k)
    return jwt.encode(payload, secret or get_settings().jwt_secret, algorithm=alg)


def _me(client, token):
    return client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code


@pytest.mark.filterwarnings("ignore::jwt.warnings.InsecureKeyLengthWarning")
def test_forged_expired_and_misused_tokens_are_refused(client):
    a = register(client, email="awa@boutique-a.ci", org="Quincaillerie Alpha")
    uid_ = a.me["user"]["id"]
    assert _me(client, _forge(uid_)) == 200  # contrôle : un jeton correct passe
    header, payload, signature = _forge(uid_).split(".")
    unsigned = jwt.encode({"sub": uid_, "type": "access", "tv": 0, "exp": 9999999999}, None, algorithm="none")
    bad = {
        "sans en-tête": None,
        "n'importe quoi": "abc.def.ghi",
        "mauvaise clé": _forge(uid_, secret="une-autre-cle-secrete-de-plus-de-32-caracteres"),
        "algorithme none": unsigned,
        "autre algorithme": _forge(uid_, alg="HS512"),
        "expiré": _forge(uid_, exp_delta=timedelta(seconds=-1)),
        "jeton de rafraîchissement": _forge(uid_, typ="refresh"),
        "sans expiration": _forge(uid_, drop=("exp",)),
        "sans type": _forge(uid_, drop=("type",)),
        "compte inexistant": _forge(str(uuid.uuid4())),
        "identifiant illisible": _forge("1 OR 1=1"),
        "contenu modifié": f"{header}.{_forge(str(uuid.uuid4())).split('.')[1]}.{signature}",
        "ancienne version de session": _forge(uid_, tv=-1),
    }
    for name, token in bad.items():
        headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        r = client.get("/api/v1/auth/me", headers=headers)
        assert r.status_code == 401, (name, r.status_code, r.text)
        assert "Traceback" not in r.text
    # Jeton d'accès présenté comme jeton de rafraîchissement
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": _forge(uid_)}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": _forge(uid_, typ="refresh", exp_delta=timedelta(seconds=-1))}).status_code == 401


def test_stolen_tokens_stop_working_after_password_change(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "awa@boutique-a.ci", "password": PASSWORD})
    assert r.status_code == 401  # aucun compte encore
    register(client, email="awa@boutique-a.ci", org="Quincaillerie Alpha")
    stolen = client.post("/api/v1/auth/login", json={"identifier": "awa@boutique-a.ci", "password": PASSWORD}).json()
    mine = client.post("/api/v1/auth/login", json={"identifier": "awa@boutique-a.ci", "password": PASSWORD}).json()
    assert _me(client, stolen["access_token"]) == 200
    r = client.post("/api/v1/account/password", headers={"Authorization": f"Bearer {mine['access_token']}"},
                    json={"current_password": PASSWORD, "new_password": "Gw5!Sable-Ocre-64"})
    assert r.status_code == 200, r.text
    assert _me(client, stolen["access_token"]) == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": stolen["refresh_token"]}).status_code == 401


def test_deactivated_member_is_cut_off_immediately(world):
    c = world.c
    assert _me(c, world.cashier.headers["Authorization"][7:]) == 200
    r = c.patch(f"/api/v1/stores/{world.a.store_id}/members/{world.a_cashier_id}", headers=world.a.headers, json={"is_active": False})
    assert r.status_code == 200, r.text
    assert _me(c, world.cashier.headers["Authorization"][7:]) == 401
    assert world.cashier.c.post("/api/v1/sync/push", headers=world.cashier.headers,
                                json={"device_id": "d", "operations": [world.cashier.sale_op(world.a_pid, 1, price=6500)]}).status_code == 401
    r = c.post("/api/v1/auth/login", json={"identifier": "moussa@boutique-a.ci", "password": CASHIER_PASSWORD})
    assert r.status_code == 403


def test_login_does_not_reveal_which_accounts_exist(client):
    register(client, email="awa@boutique-a.ci", org="Quincaillerie Alpha")
    unknown = client.post("/api/v1/auth/login", json={"identifier": "personne@example.ci", "password": "Mauvais-mot-2-passe"})
    wrong = client.post("/api/v1/auth/login", json={"identifier": "awa@boutique-a.ci", "password": "Mauvais-mot-2-passe"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()
    forgot = [client.post("/api/v1/auth/password/forgot", json={"identifier": i, "channel": "email"}).json()
              for i in ("awa@boutique-a.ci", "personne@example.ci")]
    assert forgot[0] == forgot[1]


def test_production_refuses_to_start_with_the_default_secret(monkeypatch):
    from app.core.config import Settings

    for secret in ("change-me-in-production-please-32chars-min", "court"):
        with pytest.raises(ValueError, match="JWT_SECRET"):
            Settings(environment="production", jwt_secret=secret)
    Settings(environment="production", jwt_secret="x" * 16 + "7Kd9#pQ2vL8@wR4nZ6tY")  # longue et unique : accepté
    Settings(environment="development", jwt_secret="change-me-in-production-please-32chars-min")


# --------------------------------------------------------------------------- #
# 3. Données malformées ou piégées
# --------------------------------------------------------------------------- #

NASTY_STRINGS = [
    "Robert'); DROP TABLE products;--",
    "' OR '1'='1",
    "<script>alert('x')</script>",
    "{{7*7}} ${7*7} #{7*7}",
    "../../../../etc/passwd",
    "‮gnp.exe",  # inversion de sens d'écriture
    "Ã©Ã© 😀 中文 العربية",
    "%00%0d%0aSet-Cookie: x=y",
]

MALFORMED_BODIES = [
    b"{",                                   # JSON coupé
    b"not json at all",
    b"[]",
    b"null",
    b'{"a":' * 3000 + b"1" + b"}" * 3000,  # JSON très imbriqué
    json.dumps({"x": "A" * 1_000_00}).encode(),
    json.dumps({"name": 10**40, "quantity": 10**40, "id": "not-a-uuid", "operations": "x"}).encode(),
]


@pytest.mark.parametrize("method,path", _routes(), ids=[f"{m} {p}" for m, p in _routes()])
def test_every_route_survives_malformed_input(client, method, path):
    w = World(client)
    url = _fill(path, w, w.a.store_id)
    headers = {**w.a.headers, "Content-Type": "application/json"}
    for body in MALFORMED_BODIES:
        r = client.request(method, url, headers=headers, content=body)
        assert r.status_code < 500, (body[:40], r.status_code, r.text[:300])
    # Identifiants de chemin piégés
    for bad in ("not-a-uuid", "' OR 1=1 --", "..%2F..%2Fetc", "0" * 500):
        bad_url = re.sub(r"\{[a-z_]+\}", bad, path)
        r = client.request(method, bad_url, headers=headers, content=b"{}")
        assert r.status_code < 500, (bad, r.status_code, r.text[:300])
    # Paramètres de requête piégés
    r = client.request(method, url, headers=headers, params={"q": NASTY_STRINGS[0], "from": "hier", "limit": "-1",
                                                              "period": "' OR 1=1", "format": "../../x", "since": "abc"})
    assert r.status_code < 500, (r.status_code, r.text[:300])


def test_nasty_strings_are_stored_as_plain_text(world):
    a = world.a
    ids = [a.create_product(name=s, qty=1, price=100, sku=f"N-{i}") for i, s in enumerate(NASTY_STRINGS)]
    names = {p["id"]: p["name"] for p in a.get(f"/api/v1/stores/{a.store_id}/products")}
    assert [names[i] for i in ids] == NASTY_STRINGS  # rendu tel quel, rien d'interprété
    with SessionLocal() as db:  # la table est intacte
        assert db.scalar(select(func.count()).select_from(Product)) == 2 + len(NASTY_STRINGS)
    r = world.c.get(f"/api/v1/stores/{a.store_id}/products", headers=a.headers, params={"q": "' OR '1'='1"})
    assert [p["name"] for p in r.json()] == ["' OR '1'='1"]  # recherche littérale, pas d'injection
    r = world.c.get(f"/api/v1/stores/{a.store_id}/products", headers=a.headers, params={"q": "%"})
    assert r.status_code == 200


def test_null_bytes_and_control_characters_are_refused(world):
    """PostgreSQL refuse le caractère NUL : sans contrôle, il provoquerait une erreur 500 en production."""
    a, c = world.a, world.c
    r = c.post("/api/v1/auth/login", json={"identifier": "awa\u0000@boutique-a.ci", "password": PASSWORD})
    assert r.status_code == 400 and "caractère" in r.json()["detail"]
    r = c.patch(f"/api/v1/stores/{a.store_id}", headers=a.headers, json={"name": "Boutique\u0000"})
    assert r.status_code == 400
    op = a.op("product.upsert", {"id": uid(), "name": "Riz\x00", "sku": "NUL", "sale_price": 1, "purchase_price": 1,
                                 "alert_threshold": 0, "initial_quantity": 0, "initial_movement_id": uid()})
    r = c.post("/api/v1/sync/push", headers=a.headers, json={"device_id": "d", "operations": [op]})
    assert r.status_code == 400
    assert c.get(f"/api/v1/stores/{a.store_id}/products", headers=a.headers, params={"q": "a\x00"}).status_code == 400
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Product).where(Product.sku == "NUL")) == 0


@pytest.mark.parametrize("field,value", [
    ("quantity", -5), ("quantity", 0), ("quantity", 10**12), ("unit_price", -100), ("unit_price", 10**15),
    ("quantity", 1.5), ("quantity", "deux"), ("unit_price", None),
])
def test_absurd_sale_values_are_rejected(world, field, value):
    a = world.a
    op = a.sale_op(world.a_pid, 1, price=6500)
    op["payload"]["items"][0][field] = value
    before = world.a_snapshot()
    res = a.push(op)
    assert res[0]["status"] == "REJECTED", res
    assert world.a_snapshot() == before


def test_oversized_requests_are_refused(world):
    a, c = world.a, world.c
    ops = [a.sale_op(world.a_pid, 1, price=6500) for _ in range(501)]
    r = c.post("/api/v1/sync/push", headers=a.headers, json={"device_id": "d", "operations": ops})
    assert r.status_code == 422  # au plus 500 opérations par envoi (l'app en envoie 50)
    huge = b'{"device_id":"d","operations":[],"x":"' + b"A" * (3 * 1024 * 1024) + b'"}'
    r = c.post("/api/v1/sync/push", headers={**a.headers, "Content-Type": "application/json"}, content=huge)
    assert r.status_code == 413


def test_production_hides_the_interactive_documentation(monkeypatch):
    """En production, /docs, /redoc et /openapi.json n'existent pas (404) ; ailleurs, oui."""
    from fastapi.testclient import TestClient

    import app.main as main
    from app.core.config import Settings

    prod = Settings(environment="production", jwt_secret="x" * 16 + "7Kd9#pQ2vL8@wR4nZ6tY")
    monkeypatch.setattr(main, "get_settings", lambda: prod)
    client = TestClient(main.create_app())
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path
    assert client.get("/health").json() == {"status": "ok"}

    monkeypatch.setattr(main, "get_settings", lambda: Settings(environment="development"))
    dev = TestClient(main.create_app())
    assert dev.get("/openapi.json").status_code == 200
