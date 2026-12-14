"""Rapports de la semaine et du mois, exports PDF / Excel, journal d'audit (T24, T25)."""

from datetime import date, datetime, timedelta, timezone
from io import BytesIO

from openpyxl import load_workbook
from sqlalchemy import select, update

from app.core.database import SessionLocal
from app.models import Organization, SubscriptionPlan
from app.services.reports import period_bounds
from conftest import Api, register, uid


def _at(d: date, hour=10) -> str:
    return datetime(d.year, d.month, d.day, hour, tzinfo=timezone.utc).isoformat()


PRICES: dict[str, int] = {}


def _product(api: Api, name: str, price: int) -> str:
    pid = api.create_product(name=name, qty=100, price=price)
    PRICES[pid] = price
    return pid


def _sale(api: Api, pid: str, qty: int, when: str, paid: bool = False, method: str | None = None):
    op = api.sale_op(pid, qty, price=PRICES.get(pid, 4500), paid=paid)
    op["payload"]["occurred_at"] = when
    if paid and method:
        op["payload"]["payment_method"] = method
    assert api.push(op)[0]["status"] == "APPLIED", op
    return op["payload"]


def _cancel(api: Api, sale: dict, reason: str):
    # Annulée une heure après la vente : le test ne dépend pas du jour où il est lancé.
    at = datetime.fromisoformat(sale["occurred_at"]) + timedelta(hours=1)
    res = api.push(api.op("sale.cancel", {
        "sale_id": sale["id"], "reason": reason, "cancelled_at": at.isoformat(),
        "return_movements": {i["id"]: uid() for i in sale["items"]}}))
    assert res[0]["status"] == "APPLIED", res


def _premium(api: Api):
    with SessionLocal() as db:
        premium = db.scalar(select(SubscriptionPlan.id).where(SubscriptionPlan.code == "premium"))
        db.execute(update(Organization).values(plan_id=premium))
        db.commit()


def test_period_bounds_week_and_month():
    start, end, prev, label = period_bounds("week", date(2026, 12, 10))  # jeudi
    assert start.date() == date(2026, 12, 7) and end.date() == date(2026, 12, 14) and prev.date() == date(2026, 11, 30)
    assert label == "Semaine du 7 au 13 décembre 2026"
    assert period_bounds("week", date(2026, 12, 31))[3] == "Semaine du 28 décembre au 3 janvier 2027"
    start, end, prev, label = period_bounds("month", date(2026, 1, 15))
    assert (start.date(), end.date(), prev.date(), label) == (date(2026, 1, 1), date(2026, 2, 1), date(2025, 12, 1), "Janvier 2026")


def test_week_report_totals_comparison_and_breakdowns(client):
    api = register(client)
    pid = _product(api, "Riz 5kg", 4500)
    pid2 = _product(api, "Huile 1L", 1500)
    monday = date(2026, 12, 7)
    _sale(api, pid, 2, _at(monday), paid=True, method="CASH")                   # 9 000
    _sale(api, pid2, 3, _at(monday + timedelta(days=2)), paid=True, method="WAVE")  # 4 500
    _sale(api, pid, 1, _at(monday + timedelta(days=6), 23))                     # 4 500 impayée (dimanche)
    _cancel(api, _sale(api, pid2, 1, _at(monday + timedelta(days=1))), "Erreur")
    _sale(api, pid, 1, _at(monday - timedelta(days=1)))                         # semaine précédente : 4 500
    _sale(api, pid, 1, _at(monday + timedelta(days=7)))                         # semaine suivante : hors période

    r = api.get(f"/api/v1/stores/{api.store_id}/reports/period", params={"period": "week", "date": "2026-12-10"})
    assert r["label"] == "Semaine du 7 au 13 décembre 2026"
    assert (r["sales_count"], r["sales_amount"], r["paid_amount"], r["unpaid_amount"]) == (3, 18000, 13500, 4500)
    assert (r["cancelled_count"], r["cancelled_amount"]) == (1, 1500)
    assert r["average_basket"] == 6000 and r["items_sold"] == 6
    assert r["previous_sales_amount"] == 4500 and r["evolution_amount_pct"] == 300.0
    assert len(r["days"]) == 7 and r["days"][0]["label"] == "Lundi 7" and r["days"][6]["amount"] == 4500
    methods = {m["label"]: m["amount"] for m in r["payment_methods"]}
    assert methods == {"Espèces": 9000, "Wave": 4500, "Impayées": 4500}
    assert r["top_products"][0]["name"] == "Riz 5kg" and r["top_products"][0]["amount"] == 13500
    assert r["sellers"] == [{"name": "Awa", "count": 3, "amount": 18000}]
    types = {m["type"]: m["quantity"] for m in r["movements"]}
    assert types["SALE"] == -7 and types["SALE_CANCEL"] == 1


def test_month_report_and_permissions(client):
    api = register(client)
    pid = api.create_product()
    _sale(api, pid, 1, _at(date(2026, 11, 30)))
    _sale(api, pid, 2, _at(date(2026, 12, 1)))
    r = api.get(f"/api/v1/stores/{api.store_id}/reports/period", params={"period": "month", "date": "2026-12-20"})
    assert r["label"] == "Décembre 2026" and r["sales_count"] == 1 and len(r["days"]) == 31
    assert r["previous_sales_count"] == 1 and r["evolution_count_pct"] == 0.0
    # Caissier : pas de rapports ni de journal
    client.post(f"/api/v1/stores/{api.store_id}/members", headers=api.headers, json={
        "display_name": "Yao", "phone": "+2250700000031", "password": "Rv7#Hc2!pL9$wN4k", "role": "CASHIER"})
    token = client.post("/api/v1/auth/login", json={"identifier": "+2250700000031", "password": "Rv7#Hc2!pL9$wN4k"}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get(f"/api/v1/stores/{api.store_id}/reports/period", headers=h).status_code == 403
    assert client.get(f"/api/v1/stores/{api.store_id}/audit", headers=h).status_code == 403


def test_export_gated_by_plan_then_pdf_and_xlsx(client):
    api = register(client)
    pid = _product(api, "Savon Évasion", 750)
    _sale(api, pid, 4, _at(date(2026, 12, 8)), paid=True, method="ORANGE_MONEY")
    url = f"/api/v1/stores/{api.store_id}/reports/period/export"
    params = {"period": "week", "date": "2026-12-08"}
    r = client.get(url, headers=api.headers, params={**params, "format": "pdf"})
    assert r.status_code == 402  # offre gratuite : export non inclus

    _premium(api)
    r = client.get(url, headers=api.headers, params={**params, "format": "pdf"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 2000
    assert 'filename="geststock-rapport-2026-12-07-semaine.pdf"' in r.headers["content-disposition"]

    r = client.get(url, headers=api.headers, params={**params, "format": "xlsx"})
    assert r.status_code == 200
    wb = load_workbook(BytesIO(r.content))
    assert wb.sheetnames == ["Résumé", "Par jour", "Paiements", "Produits", "Vendeurs", "Stock", "Ventes"]
    assert wb["Résumé"]["B5"].value == 3000
    ventes = list(wb["Ventes"].iter_rows(min_row=2, values_only=True))
    assert len(ventes) == 1 and ventes[0][3] == 3000 and ventes[0][6] == "Orange Money"
    assert wb["Produits"]["B2"].value == "Savon Évasion"


def test_audit_log_readable_paginated_and_filtered(client):
    api = register(client)
    pid = _product(api, "Riz 5kg", 4500)
    _cancel(api, _sale(api, pid, 1, _at(date(2026, 12, 8))), "Client parti")
    api.push(api.op("stock.movement", {"id": uid(), "product_id": pid, "type": "IN", "quantity": 5,
                                        "occurred_at": _at(date(2026, 12, 8), 12)}))
    url = f"/api/v1/stores/{api.store_id}/audit"
    page = api.get(url, params={"limit": 2})
    assert len(page["items"]) == 2 and page["next_before"]
    rest = api.get(url, params={"limit": 50, "before": page["next_before"]})
    labels = [i["label"] for i in page["items"] + rest["items"]]
    assert "Vente annulée" in labels and "Produit créé" in labels and "Compte créé" in labels
    stock = api.get(url, params={"category": "stock"})["items"]
    mv = next(i for i in stock if i["label"] == "Mouvement de stock")
    assert "Riz 5kg" in mv["detail"] and "+5" in mv["detail"] and mv["actor"] == "Awa"
    ventes = api.get(url, params={"category": "ventes"})["items"]
    assert {i["label"] for i in ventes} == {"Vente enregistrée", "Vente annulée"}
    assert any("Client parti" in i["detail"] for i in ventes)
    # Une autre organisation ne voit rien de celle-ci
    other = register(client, email="kone@example.ci", org="Koné")
    assert client.get(url, headers=other.headers).status_code == 404
