"""Test de charge de l'API GestStock (Locust).

Chaque utilisateur simulé est une boutique : à son démarrage elle crée son compte, sa boutique et
40 produits, puis elle vend, synchronise et consulte ses rapports comme un vrai téléphone.

Lancer (API déjà démarrée) :
    pip install locust
    locust -f tests/charge/locustfile.py --host http://localhost:8001
    # puis http://localhost:8089 : nombre de boutiques, montée en charge, graphes en direct

Sans interface (résultats dans le terminal et en CSV) :
    locust -f tests/charge/locustfile.py --host http://localhost:8001 \
        --headless -u 50 -r 5 -t 3m --csv tests/charge/resultats/essai

JAMAIS contre la production avec de vraies boutiques : chaque utilisateur simulé crée un compte.
Une base de test, ou la production avant son ouverture, puis on la remet à zéro.
"""

import random
import uuid
from datetime import UTC, datetime

from locust import HttpUser, events, task
from locust.exception import StopUser

MOT_DE_PASSE = "Tq8!Lune-Bissap-47"  # robuste, sans lien avec le nom ni l'e-mail (sinon refusé)
MOYENS = ["CASH", "WAVE", "ORANGE_MONEY", "MTN_MOMO", "MOOV_MONEY", "TRANSFER", "OTHER"]
NB_PRODUITS = 40


def maintenant() -> str:
    return datetime.now(UTC).isoformat()


@events.init_command_line_parser.add_listener
def _options(parser):
    parser.add_argument("--attente-min", type=float, default=2, help="Pause minimale entre deux actions (s)")
    parser.add_argument("--attente-max", type=float, default=8, help="Pause maximale entre deux actions (s)")


class Boutique(HttpUser):
    """Un téléphone de caisse : surtout des ventes, des synchronisations régulières, quelques rapports."""

    def wait_time(self):
        o = self.environment.parsed_options
        return random.uniform(o.attente_min, o.attente_max) if o else random.uniform(2, 8)

    def on_start(self) -> None:
        self.device = f"charge-{uuid.uuid4().hex[:12]}"
        email = f"{self.device}@charge.example"
        r = self.client.post(
            "/api/v1/auth/register",
            json={
                "display_name": "Boutique de charge",
                "email": email,
                "password": MOT_DE_PASSE,
                "organization_name": f"Commerce {self.device}",
                "store_name": "Boutique Adjamé",
                "accept_policy_version": None,
            },
            name="inscription",
        )
        r.raise_for_status()
        self.client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        me = self.client.get("/api/v1/auth/me", name="profil").json()
        self.store = me["stores"][0]["id"]
        self.cursor = 0
        self.produits = []
        ops = []
        for i in range(NB_PRODUITS):
            pid = str(uuid.uuid4())
            prix = random.choice([100, 250, 500, 1000, 1500, 2500, 5000])
            self.produits.append((pid, prix))
            ops.append(
                {
                    "op_id": str(uuid.uuid4()),
                    "store_id": self.store,
                    "type": "product.upsert",
                    "payload": {
                        "id": pid,
                        "name": f"Produit {i + 1}",
                        "sku": f"P{i + 1:04d}",
                        "purchase_price": int(prix * 0.7),
                        "sale_price": prix,
                        "alert_threshold": 5,
                        "initial_quantity": 1000,
                        "initial_movement_id": str(uuid.uuid4()),
                    },
                    "client_created_at": maintenant(),
                }
            )
        # Comme le téléphone : on renvoie les mêmes opérations (mêmes op_id) jusqu'à ce qu'elles passent.
        for _ in range(3):
            if self._push(ops, "sync push : 40 produits"):
                return
        raise StopUser()  # sans ses produits, cette boutique fausserait la suite du test

    def _push(self, ops: list[dict], name: str) -> bool:
        with self.client.post(
            "/api/v1/sync/push", json={"device_id": self.device, "operations": ops}, name=name, catch_response=True
        ) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return False
            refus = [x for x in r.json()["results"] if x["status"] != "APPLIED"]
            if refus:
                r.failure(f"{len(refus)} opération(s) refusée(s) : {refus[0].get('error')}")
                return False
            return True

    @task(10)
    def vendre(self) -> None:
        lignes = random.sample(self.produits, k=random.randint(1, 4))
        payee = random.random() < 0.8
        self._push(
            [
                {
                    "op_id": str(uuid.uuid4()),
                    "store_id": self.store,
                    "type": "sale.create",
                    "payload": {
                        "id": str(uuid.uuid4()),
                        "reference": f"V-{uuid.uuid4().hex[:8]}",
                        "occurred_at": maintenant(),
                        "items": [
                            {
                                "id": str(uuid.uuid4()),
                                "product_id": pid,
                                "quantity": random.randint(1, 3),
                                "unit_price": prix,
                                "movement_id": str(uuid.uuid4()),
                            }
                            for pid, prix in lignes
                        ],
                        "payment_status": "PAID" if payee else "UNPAID",
                        "payment_method": random.choice(MOYENS) if payee else None,
                    },
                    "client_created_at": maintenant(),
                }
            ],
            "sync push : vente",
        )

    @task(4)
    def synchroniser(self) -> None:
        r = self.client.get(f"/api/v1/stores/{self.store}/sync/pull", params={"since": self.cursor}, name="sync pull")
        if r.ok:
            self.cursor = r.json()["cursor"]

    @task(2)
    def accueil(self) -> None:
        self.client.get(f"/api/v1/stores/{self.store}/reports/summary", name="accueil (résumé du jour)")

    @task(1)
    def rapport(self) -> None:
        self.client.get(f"/api/v1/stores/{self.store}/reports/period", params={"period": "week"}, name="rapport semaine")
