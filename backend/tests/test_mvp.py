"""Tests des critères de validation du MVP (section 12 du cahier des charges)."""

from conftest import Api, now_iso, register, uid


def test_register_login_me(client):
    api = register(client)
    assert api.me["plan"]["code"] == "free"
    assert api.me["stores"][0]["role"] == "OWNER"
    r = client.post("/api/v1/auth/login", json={"identifier": "AWA@example.ci", "password": "Tq8!Lune-Bissap-47"})
    assert r.status_code == 200
    r = client.post("/api/v1/auth/login", json={"identifier": "awa@example.ci", "password": "mauvais"})
    assert r.status_code == 401
    refresh = r = client.post("/api/v1/auth/login", json={"identifier": "awa@example.ci", "password": "Tq8!Lune-Bissap-47"}).json()["refresh_token"]
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 200


def test_plan_limits_store_count(client, api: Api):
    r = client.post("/api/v1/stores", headers=api.headers, json={"name": "Boutique Cocody"})
    assert r.status_code == 402  # forfait gratuit : 1 boutique


def test_multi_store_when_plan_allows(client, api: Api):
    from app.core.database import SessionLocal
    from app.models import Organization, SubscriptionPlan
    from sqlalchemy import select

    with SessionLocal() as db:
        premium = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.code == "premium"))
        org = db.get(Organization, __import__("uuid").UUID(api.me["organization_id"]))
        org.plan_id = premium.id
        db.commit()
    r = client.post("/api/v1/stores", headers=api.headers, json={"name": "Boutique Yopougon"})
    assert r.status_code == 201
    second = r.json()["id"]
    pid = api.create_product()
    # Le produit n'apparaît pas dans la deuxième boutique : données isolées
    assert api.get(f"/api/v1/stores/{second}/products") == []
    assert len(api.get(f"/api/v1/stores/{api.store_id}/products")) == 1
    assert pid


def test_store_isolation_between_accounts(client, api: Api):
    pid = api.create_product()
    other = register(client, email="koffi@example.ci", org="Autre")
    assert client.get(f"/api/v1/stores/{api.store_id}/products", headers=other.headers).status_code == 404
    res = other.push(other.op("sale.create", other.sale_op(pid, 1)["payload"], store_id=api.store_id))
    assert res[0]["status"] == "REJECTED"
    assert api.product(pid)["quantity"] == 50


def test_offline_sale_updates_stock_and_is_idempotent(api: Api):
    pid = api.create_product(qty=50)
    sale = api.sale_op(pid, 5)
    first = api.push(sale)[0]
    assert first["status"] == "APPLIED" and first["stock"][pid] == 45
    # Nouvelle tentative (réseau coupé avant la réponse) : pas de doublon
    again = api.push(sale)[0]
    assert again["status"] == "APPLIED" and again["duplicate"] is True
    assert len(api.get(f"/api/v1/stores/{api.store_id}/sales")) == 1
    assert api.product(pid)["quantity"] == 45


def test_mark_paid_creates_history(api: Api):
    pid = api.create_product()
    sale = api.sale_op(pid, 2)
    api.push(sale)
    sale_id = sale["payload"]["id"]
    res = api.push(api.op("sale.mark_paid", {"sale_id": sale_id, "payment_method": "WAVE", "changed_at": now_iso()}))
    assert res[0]["status"] == "APPLIED"
    s = api.get(f"/api/v1/stores/{api.store_id}/sales/{sale_id}")
    assert s["payment_status"] == "PAID" and s["payment_method"] == "WAVE"
    hist = api.get(f"/api/v1/stores/{api.store_id}/sales/{sale_id}/payment-history")
    assert len(hist) == 1 and hist[0]["to_status"] == "PAID"


def test_cancel_restores_stock(api: Api):
    pid = api.create_product(qty=50)
    sale = api.sale_op(pid, 5)
    api.push(sale)
    s = api.get(f"/api/v1/stores/{api.store_id}/sales/{sale['payload']['id']}")
    item_id = s["items"][0]["id"]
    res = api.push(api.op("sale.cancel", {
        "sale_id": s["id"], "reason": "Erreur de saisie", "cancelled_at": now_iso(),
        "return_movements": {item_id: uid()},
    }))
    assert res[0]["status"] == "APPLIED" and res[0]["stock"][pid] == 50
    mv = api.get(f"/api/v1/stores/{api.store_id}/products/{pid}/movements")
    assert sorted(m["type"] for m in mv) == ["INITIAL", "SALE", "SALE_CANCEL"]
    # Marquer payée une vente annulée est refusé
    res = api.push(api.op("sale.mark_paid", {"sale_id": s["id"], "changed_at": now_iso()}))
    assert res[0]["status"] == "REJECTED"


def test_price_change_keeps_old_sale_price(api: Api):
    pid = api.create_product(price=4500)
    sale = api.sale_op(pid, 1, price=4500)
    api.push(sale)
    p = api.product(pid)
    api.push(api.op("product.upsert", {**{k: p[k] for k in ("id", "name", "sku", "barcode", "category_id", "description",
              "purchase_price", "alert_threshold")}, "sale_price": 5000, "base_version": p["version"]}))
    assert api.product(pid)["sale_price"] == 5000
    s = api.get(f"/api/v1/stores/{api.store_id}/sales/{sale['payload']['id']}")
    assert s["items"][0]["unit_price"] == 4500 and s["total_amount"] == 4500


def test_two_devices_sell_last_item(api: Api):
    pid = api.create_product(qty=1)
    a = api.push(api.sale_op(pid, 1), device="A")[0]
    b = api.push(api.sale_op(pid, 1), device="B")[0]
    assert a["status"] == "APPLIED" and not a["warnings"]
    # La vente n'est jamais perdue, mais le dépassement est signalé
    assert b["status"] == "APPLIED" and f"NEGATIVE_STOCK:{pid}" in b["warnings"]
    assert api.product(pid)["quantity"] == -1


def test_concurrent_product_edit_conflict(api: Api):
    pid = api.create_product()
    p = api.product(pid)
    base = {k: p[k] for k in ("id", "name", "sku", "barcode", "purchase_price", "sale_price", "alert_threshold")}
    ok = api.push(api.op("product.upsert", {**base, "name": "Riz parfumé 5kg", "base_version": 1}))[0]
    assert ok["status"] == "APPLIED" and ok["server_version"] == 2
    conflict = api.push(api.op("product.upsert", {**base, "sale_price": 4700, "base_version": 1}))[0]
    assert conflict["status"] == "CONFLICT"
    assert conflict["server_entity"]["name"] == "Riz parfumé 5kg"


def test_duplicate_barcode_rejected(api: Api):
    api.create_product(barcode="6191234567890")
    res = api.push(api.op("product.upsert", {"id": uid(), "name": "Autre", "sku": "X1", "barcode": "6191234567890",
                                             "purchase_price": 1, "sale_price": 2}))[0]
    assert res["status"] == "REJECTED" and res["error"] == "DUPLICATE_BARCODE"
    found = api.get(f"/api/v1/stores/{api.store_id}/products", params={"barcode": "6191234567890"})
    assert len(found) == 1


def test_cashier_permissions(client, api: Api):
    pid = api.create_product()
    r = client.post(f"/api/v1/stores/{api.store_id}/members", headers=api.headers, json={
        "display_name": "Caissier", "phone": "+2250700000001", "password": "Rv7#Hc2!pL9$wN4k", "role": "CASHIER"})
    assert r.status_code == 201
    tok = client.post("/api/v1/auth/login", json={"identifier": "+225 07 00 00 00 01", "password": "Rv7#Hc2!pL9$wN4k"}).json()
    cashier = Api(client, tok["access_token"])
    sale = cashier.sale_op(pid, 1)
    assert cashier.push(sale)[0]["status"] == "APPLIED"
    res = cashier.push(cashier.op("sale.cancel", {"sale_id": sale["payload"]["id"], "cancelled_at": now_iso(),
                                                   "return_movements": {}}))[0]
    assert res["status"] == "REJECTED"
    assert client.get(f"/api/v1/stores/{api.store_id}/reports/summary", headers=cashier.headers).status_code == 403


def test_pull_incremental_cursor(api: Api):
    pid = api.create_product()
    first = api.get(f"/api/v1/stores/{api.store_id}/sync/pull", params={"since": 0})
    assert [p["id"] for p in first["products"]] == [pid] and len(first["movements"]) == 1
    cursor = first["cursor"]
    empty = api.get(f"/api/v1/stores/{api.store_id}/sync/pull", params={"since": cursor})
    assert empty["products"] == [] and empty["cursor"] == cursor
    api.push(api.sale_op(pid, 3))
    delta = api.get(f"/api/v1/stores/{api.store_id}/sync/pull", params={"since": cursor})
    assert len(delta["sales"]) == 1 and delta["products"][0]["quantity"] == 47


def test_report_summary(api: Api):
    pid = api.create_product(qty=10, price=1000)
    api.push(api.sale_op(pid, 2, price=1000, paid=True), api.sale_op(pid, 3, price=1000))
    rep = api.get(f"/api/v1/stores/{api.store_id}/reports/summary")
    assert rep["sales_count"] == 2 and rep["sales_amount"] == 5000
    assert rep["paid_amount"] == 2000 and rep["unpaid_amount"] == 3000
    assert rep["top_products"][0]["quantity"] == 5


def test_no_customer_model():
    from app.core.database import Base

    assert not any("customer" in t.lower() for t in Base.metadata.tables)


def test_top_products_month_and_year(client, api: Api):
    riz = api.create_product(name="Riz 5 kg", qty=100, price=4500)
    huile = api.create_product(name="Huile 1 L", qty=100, price=1600)

    def sale_at(pid, qty, price, when, cancelled=False):
        op = api.sale_op(pid, qty, price=price)
        op["payload"]["occurred_at"] = when
        api.push(op)
        if cancelled:
            s = api.get(f"/api/v1/stores/{api.store_id}/sales/{op['payload']['id']}")
            api.push(api.op("sale.cancel", {"sale_id": s["id"], "cancelled_at": when,
                                             "return_movements": {s["items"][0]["id"]: uid()}}))

    sale_at(riz, 3, 4500, "2026-11-10T10:00:00Z")      # mois précédent
    sale_at(huile, 10, 1600, "2026-12-02T10:00:00Z")
    sale_at(riz, 4, 4500, "2026-12-05T10:00:00Z")
    sale_at(riz, 50, 4500, "2026-12-06T10:00:00Z", cancelled=True)  # annulée : ignorée
    sale_at(huile, 2, 1600, "2025-12-31T23:00:00Z")    # année précédente

    url = f"/api/v1/stores/{api.store_id}/reports/top-products"
    dec = api.get(url, params={"period": "month", "year": 2026, "month": 12})
    assert dec["label"] == "Décembre 2026"
    assert [p["name"] for p in dec["products"]] == ["Huile 1 L", "Riz 5 kg"]
    assert dec["total_amount"] == 10 * 1600 + 4 * 4500
    assert dec["products"][1]["previous_quantity"] == 3
    assert abs(sum(p["share"] for p in dec["products"]) - 1) < 0.001

    year = api.get(url, params={"period": "year", "year": 2026})
    assert year["label"] == "2026"
    assert {p["name"]: p["quantity"] for p in year["products"]} == {"Huile 1 L": 10, "Riz 5 kg": 7}
    assert {p["name"]: p["previous_quantity"] for p in year["products"]} == {"Huile 1 L": 2, "Riz 5 kg": 0}

    jan = api.get(url, params={"period": "month", "year": 2027, "month": 1})
    assert jan["products"] == [] and jan["total_amount"] == 0
    assert client.get(url, headers=api.headers, params={"period": "year", "month": 3}).status_code == 422
