"""Relais local entre MiroFish et Gemini, pour rester dans l'offre gratuite.

MiroFish envoie ses appels par rafales ; l'offre gratuite n'en accepte que quelques-uns par minute.
Ce relais les fait passer un par un, réessaie quand Google est surchargé et change de modèle quand le
quota du jour est épuisé. Il n'écoute que sur ce PC et n'affiche ni n'enregistre la clé.

Lancé par lancer-gratuit.ps1, qui règle aussi le .env de MiroFish.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CIBLE = os.environ.get("RELAIS_CIBLE", "https://generativelanguage.googleapis.com/v1beta/openai")
MODELES = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
ECART = float(os.environ.get("RELAIS_ECART", "5"))  # secondes entre deux appels : 12 par minute
ATTENTE_MAX = 150  # au-delà, MiroFish abandonne de toute façon

verrou = threading.Lock()
etat = {"prochain": 0.0, "ok": 0, "epuises": set()}


def mon_tour() -> None:
    with verrou:
        depart = max(time.monotonic(), etat["prochain"])
        etat["prochain"] = depart + ECART
    time.sleep(max(0.0, depart - time.monotonic()))


def quota_du_jour(texte: str) -> bool:
    t = texte.lower()
    return "per day" in t or "perday" in t


def appeler(corps: dict, cle: str) -> tuple[int, bytes]:
    debut, essai = time.monotonic(), 0
    code, reponse = 503, b'{"error":{"message":"aucun modele disponible"}}'
    while time.monotonic() - debut < ATTENTE_MAX:
        restants = [m for m in MODELES if m not in etat["epuises"]]
        if not restants:
            return 429, b'{"error":{"message":"Quota gratuit du jour epuise pour tous les modeles du relais"}}'
        modele = restants[(essai // 2) % len(restants)]
        essai += 1
        mon_tour()
        if modele in etat["epuises"]:  # épuisé pendant l'attente : ne pas gaspiller un appel
            continue
        req = urllib.request.Request(
            f"{CIBLE}/chat/completions",
            data=json.dumps({**corps, "model": modele}).encode(),
            headers={"Content-Type": "application/json", "Authorization": cle},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                reponse = r.read()
            etat["ok"] += 1
            print(f"{time.strftime('%H:%M:%S')}  OK n°{etat['ok']}  {modele}", flush=True)
            return 200, reponse
        except urllib.error.HTTPError as e:
            code, reponse = e.code, e.read()
            if code == 429 and quota_du_jour(reponse.decode("utf-8", "replace")):
                etat["epuises"].add(modele)
                print(f"{time.strftime('%H:%M:%S')}  {modele} : quota du jour épuisé", flush=True)
            elif code in (429, 500, 502, 503, 504):
                print(f"{time.strftime('%H:%M:%S')}  {modele} : {code}, nouvel essai", flush=True)
                time.sleep(ECART * min(essai, 4))
            else:
                print(f"{time.strftime('%H:%M:%S')}  {modele} : refus {code}", flush=True)
                return code, reponse
        except OSError as e:
            code, reponse = 503, b'{"error":{"message":"reseau indisponible"}}'
            print(f"{time.strftime('%H:%M:%S')}  réseau : {type(e).__name__}, nouvel essai", flush=True)
            time.sleep(ECART * min(essai, 4))
    return code, reponse


class Relais(BaseHTTPRequestHandler):
    def log_message(self, *_args) -> None:
        pass

    def do_GET(self) -> None:
        reponse = json.dumps({"relais": "gemini", "ok": etat["ok"], "epuises": sorted(etat["epuises"])}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reponse)))
        self.end_headers()
        self.wfile.write(reponse)

    def do_POST(self) -> None:
        corps = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self.path.rstrip("/").endswith("/chat/completions"):
            code, reponse = 404, b'{"error":{"message":"route inconnue du relais"}}'
        else:
            demande = json.loads(corps)
            demande.pop("stream", None)
            demande.pop("stream_options", None)
            code, reponse = appeler(demande, self.headers.get("Authorization", ""))
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reponse)))
            self.end_headers()
            self.wfile.write(reponse)
        except OSError:
            pass  # MiroFish n'attendait plus la réponse


if __name__ == "__main__":
    port = int(os.environ.get("RELAIS_PORT", "8790"))
    print(f"Relais prêt sur http://127.0.0.1:{port} — un appel toutes les {ECART:g} s. Ctrl+C pour arrêter.", flush=True)
    try:
        ThreadingHTTPServer(("127.0.0.1", port), Relais).serve_forever()
    except KeyboardInterrupt:
        print(f"\nArrêté. {etat['ok']} appels réussis.")
