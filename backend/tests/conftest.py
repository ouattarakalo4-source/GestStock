import os
import uuid
from datetime import datetime, timezone

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def uid() -> str:
    return str(uuid.uuid4())


class Api:
    """Petit client de test : un compte, des en-têtes, des opérations de synchro."""

    def __init__(self, client: TestClient, token: str):
        self.c = client
        self.headers = {"Authorization": f"Bearer {token}"}
        me = self.get("/api/v1/auth/me")
        self.me = me
        self.store_id = me["stores"][0]["id"]

    def get(self, path, **kw):
        r = self.c.get(path, headers=self.headers, **kw)
        assert r.status_code == 200, r.text
        return r.json()

    def push(self, *ops, device="device-A"):
        r = self.c.post("/api/v1/sync/push", headers=self.headers, json={"device_id": device, "operations": list(ops)})
        assert r.status_code == 200, r.text
        return r.json()["results"]

    def op(self, type_, payload, op_id=None, store_id=None):
        return {"op_id": op_id or uid(), "store_id": store_id or self.store_id, "type": type_, "payload": payload,
                "client_created_at": now_iso()}

    def create_product(self, name="Riz 5kg", qty=50, price=4500, barcode=None, sku=None):
        pid = uid()
        res = self.push(self.op("product.upsert", {
            "id": pid, "name": name, "sku": sku or f"SKU-{pid[:6]}", "barcode": barcode,
            "purchase_price": 3800, "sale_price": price, "alert_threshold": 5,
            "initial_quantity": qty, "initial_movement_id": uid(),
        }))
        assert res[0]["status"] == "APPLIED", res
        return pid

    def sale_op(self, product_id, qty, price=4500, sale_id=None, reference=None, paid=False):
        sale_id = sale_id or uid()
        return self.op("sale.create", {
            "id": sale_id,
            "reference": reference or f"V-{sale_id[:8]}",
            "occurred_at": now_iso(),
            "payment_status": "PAID" if paid else "UNPAID",
            "payment_method": "CASH" if paid else None,
            "items": [{"id": uid(), "product_id": product_id, "quantity": qty, "unit_price": price, "movement_id": uid()}],
        })

    def product(self, pid):
        return next(p for p in self.get(f"/api/v1/stores/{self.store_id}/products") if p["id"] == pid)


def register(client: TestClient, email="awa@example.ci", org="Boutique Awa") -> Api:
    r = client.post("/api/v1/auth/register", json={
        "display_name": "Awa", "email": email, "password": "Tq8!Lune-Bissap-47", "organization_name": org,
    })
    assert r.status_code == 201, r.text
    return Api(client, r.json()["access_token"])


@pytest.fixture
def api(client) -> Api:
    return register(client)
