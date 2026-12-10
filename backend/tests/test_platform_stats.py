"""Statistiques anonymes : totaux de ventes toutes boutiques confondues et compteurs d'utilisation."""

import json
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect, select

from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.models import PlatformMonthlyStats, Store, UsageCount
from app.services import platform_stats, privacy
from conftest import Api, register, uid

TOKEN = "jeton-de-test-statistiques-0123456789"


@pytest.fixture
def stats_on(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "platform_stats_token", TOKEN)
    monkeypatch.setattr(s, "platform_stats_min_stores", 3)
    monkeypatch.setattr(s, "platform_stats_exclude_org_ids", [])
    return s


def _shop(client, n: int) -> Api:
    return register(client, email=f"boutique{n}@example.ci", org=f"Boutique {n}")


def _sell(api: Api, amount: int, when: datetime, paid=False, qty=1) -> dict:
    pid = api.create_product(name=f"Produit {uid()[:4]}", qty=100, price=amount)
    op = api.sale_op(pid, qty, price=amount, paid=paid)
    op["payload"]["occurred_at"] = when.isoformat()
    assert api.push(op)[0]["status"] == "APPLIED"
    return op["payload"]


def _stats(client, **params):
    return client.get("/api/v1/platform/stats", headers={"X-Platform-Token": TOKEN}, params=params)


def test_route_hidden_without_or_with_wrong_token(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "platform_stats_token", "")
    assert client.get("/api/v1/platform/stats", headers={"X-Platform-Token": ""}).status_code == 404
    monkeypatch.setattr(get_settings(), "platform_stats_token", TOKEN)
    assert client.get("/api/v1/platform/stats").status_code == 404
    assert client.get("/api/v1/platform/stats", headers={"X-Platform-Token": "faux"}).status_code == 404
    assert _stats(client).status_code == 200


def test_totals_hidden_below_threshold_then_shown_without_any_identifier(client, stats_on):
    today = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0)
    a, b = _shop(client, 1), _shop(client, 2)
    _sell(a, 1000, today, paid=True)
    _sell(b, 2000, today)
    r = _stats(client, period="day").json()
    assert r["totals"]["hidden"] is True and r["totals"]["active_stores"] == 2
    assert r["totals"]["sales_count"] is None and r["totals"]["revenue"] is None

    c = _shop(client, 3)
    s = _sell(c, 3000, today, paid=True)
    cancelled = _sell(c, 9999, today)
    res = c.push(c.op("sale.cancel", {
        "sale_id": cancelled["id"], "reason": "Erreur", "cancelled_at": datetime.now(timezone.utc).isoformat(),
        "return_movements": {i["id"]: uid() for i in cancelled["items"]}}))
    assert res[0]["status"] == "APPLIED"
    resp = _stats(client, period="month")
    t = resp.json()["totals"]
    assert t == {**t, "hidden": False, "active_stores": 3, "sales_count": 3, "revenue": 6000,
                 "paid_amount": 4000, "unpaid_amount": 2000, "cancelled_count": 1, "average_basket": 2000}
    assert resp.json()["accounts"]["organizations"] == 3
    # Aucune boutique, organisation, personne ou vente n'est identifiable dans la réponse
    text = resp.text
    for api in (a, b, c):
        assert api.store_id not in text and api.me["user"]["id"] not in text
    assert "Boutique 1" not in text and s["id"] not in text and "@example.ci" not in text
    day = next(d for d in resp.json()["daily"] if d["day"] == today.date().isoformat())
    assert day == {"day": today.date().isoformat(), "sales_count": 3, "revenue": 6000, "hidden": False}
    plain = _stats(client, period="month", format="text").text
    assert "Ventes validées      : 3" in plain and "6 000 FCFA" in plain


def test_test_organizations_are_excluded(client, stats_on, monkeypatch):
    now = datetime.now(timezone.utc)
    shops = [_shop(client, n) for n in range(4)]
    for api in shops:
        _sell(api, 1000, now)
    with SessionLocal() as db:
        demo_org = db.scalar(select(Store.organization_id).where(Store.id == uuid.UUID(shops[0].store_id)))
    monkeypatch.setattr(stats_on, "platform_stats_exclude_org_ids", [str(demo_org)])
    t = _stats(client).json()["totals"]
    assert t["active_stores"] == 3 and t["revenue"] == 3000
    assert _stats(client).json()["accounts"]["organizations"] == 3


def test_closed_months_are_frozen_and_survive_an_erased_organization(client, stats_on):
    today = datetime.now(timezone.utc).date()
    old = (today.replace(day=1) - timedelta(days=70)).replace(day=10)  # mois terminé depuis plus de 15 jours
    when = datetime(old.year, old.month, old.day, 10, tzinfo=timezone.utc)
    shops = [_shop(client, n) for n in range(3)]
    for i, api in enumerate(shops):
        _sell(api, 1000 * (i + 1), when)
    # Un mois avec une seule boutique n'est jamais figé (il désignerait cette boutique)
    lonely = (old.replace(day=1) - timedelta(days=1)).replace(day=5)
    _sell(shops[0], 500, datetime(lonely.year, lonely.month, lonely.day, 10, tzinfo=timezone.utc))
    with SessionLocal() as db:
        assert platform_stats.snapshot_closed_months(db, today) == 1
        assert platform_stats.snapshot_closed_months(db, today) == 0  # relançable
        snap = db.scalar(select(PlatformMonthlyStats))
        assert (snap.month, snap.sales_count, snap.revenue, snap.active_stores) == (old.replace(day=1), 3, 6000, 3)
        org = db.scalar(select(Store.organization_id).where(Store.id == uuid.UUID(shops[2].store_id)))
        privacy.erase_organization(db, org)
        db.commit()
    a = _stats(client).json()["all_time"]
    assert a["hidden"] is False and a["sales_count"] == 4 and a["revenue"] == 6500
    assert a["since"] == old.replace(day=1).isoformat()


def test_usage_counters_are_anonymous_validated_and_summed(client, stats_on):
    api = _shop(client, 1)
    today = date.today().isoformat()
    body = {"platform": "android", "app_version": "1.0.0", "days": {
        today: {"app:ouverture": 2, "ecran:(tabs)/caisse": 5, "action:vente_enregistree": 3, "erreur:caisse:TypeError": 1,
                "Nom Invalide!": 4, "ecran:x": -2},
        (date.today() + timedelta(days=2)).isoformat(): {"ecran:futur": 1},
        "pas-une-date": {"ecran:y": 1},
    }}
    assert client.post("/api/v1/usage", json=body).status_code == 401
    assert client.post("/api/v1/usage", json=body, headers=api.headers).status_code == 204
    assert client.post("/api/v1/usage", json=body, headers=api.headers).status_code == 204
    with SessionLocal() as db:
        rows = {r.name: r.count for r in db.scalars(select(UsageCount))}
    assert rows == {"app:ouverture": 4, "ecran:(tabs)/caisse": 10, "action:vente_enregistree": 6, "erreur:caisse:TypeError": 2}
    # Rien ne relie un compteur à une personne, une boutique ou un téléphone
    assert {c["name"] for c in inspect(engine).get_columns("usage_counts")} == {"id", "day", "platform", "app_version", "name", "count"}
    u = _stats(client, period="day").json()["usage"]
    assert u["top"][0] == {"name": "ecran:(tabs)/caisse", "count": 10}
    assert u["errors"] == [{"name": "caisse:TypeError", "count": 2}]
    assert u["app_opens_by_platform"] == {"android": 4}
    assert client.post("/api/v1/usage", headers=api.headers, json={**body, "platform": "windows"}).status_code == 204


def test_usage_can_be_disabled_server_side_and_is_purged(client, stats_on, monkeypatch):
    api = _shop(client, 1)
    monkeypatch.setattr(stats_on, "usage_stats_enabled", False)
    body = {"platform": "ios", "app_version": "1.0.0", "days": {date.today().isoformat(): {"app:ouverture": 1}}}
    assert client.post("/api/v1/usage", json=body, headers=api.headers).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(UsageCount)) is None
        db.add(UsageCount(day=date.today() - timedelta(days=800), platform="ios", app_version="0.9", name="app:ouverture", count=1))
        db.commit()
        assert privacy.purge(db)["usage_counts"] == 1


def test_policy_announces_anonymous_statistics(client, stats_on):
    text = client.get("/api/v1/legal/privacy").json()["markdown"]
    assert "Statistiques anonymes" in text and "au moins 3 boutiques" in text and "24 mois" in text
    assert "Plus → Confidentialité" in text
    assert client.get("/api/v1/legal/retention").json()["usage_stats_days"] == 730


def _sell_named(api: Api, name: str, price: int, qty: int, when: datetime, barcode: str | None = None):
    pid = api.create_product(name=name, qty=500, price=price, barcode=barcode)
    op = api.sale_op(pid, qty, price=price)
    op["payload"]["occurred_at"] = when.isoformat()
    assert api.push(op)[0]["status"] == "APPLIED"


def test_product_ranking_groups_across_shops_and_hides_rare_products(client, stats_on):
    now = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0)
    a, b, c, d = (_shop(client, n) for n in range(4))
    # Même riz, écrit différemment, avec ou sans code-barres : un seul produit
    _sell_named(a, "Riz 5 kg", 4500, 10, now, barcode="6151234567890")
    _sell_named(b, "RIZ-5KG", 4600, 5, now)
    _sell_named(c, "riz 5kg", 4500, 3, now)
    # Huile : vendue par 3 boutiques, moins de quantité mais plus de montant
    for api in (a, b, d):
        _sell_named(api, "Huile Dinor 1L", 9000, 4, now, barcode="6150000000017")
    # Produit propre à une seule boutique : jamais affiché (il la désignerait)
    _sell_named(d, "Gâteau de Tantie Awa", 1000, 50, now)

    tp = _stats(client, period="day").json()["top_products"]
    assert [p["name"] for p in tp["items"]] == ["Riz 5 kg", "Huile Dinor 1L"]
    riz, huile = tp["items"]
    assert (riz["rank"], riz["quantity"], riz["stores"]) == (1, 18, 3)
    assert riz["revenue"] == 10 * 4500 + 5 * 4600 + 3 * 4500
    assert (huile["quantity"], huile["revenue"], huile["stores"]) == (12, 108000, 3)
    assert tp["products_hidden"] == 1 and "Tantie" not in json.dumps(tp)
    assert riz["share_pct"] == round(18 * 100 / 80, 1)

    by_amount = _stats(client, period="day", tri="montant").json()["top_products"]["items"]
    assert [p["name"] for p in by_amount] == ["Huile Dinor 1L", "Riz 5 kg"]
    text = _stats(client, period="day", format="text").text
    assert "Produits les plus vendus" in text and "Huile Dinor 1L" in text and "1 autres produits non affichés" in text
