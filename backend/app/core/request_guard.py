"""Contrôles faits avant toute route, sur les données brutes reçues.

- Taille : au-delà de MAX_BODY_BYTES, réponse 413 sans lire la suite (protège la mémoire du serveur).
- Caractère NUL (\\u0000) : PostgreSQL le refuse dans le texte ; sans ce contrôle, il provoquerait une
  erreur 500. Il n'a aucun usage légitime dans GestStock : réponse 400.

Middleware ASGI pur : le corps est lu une fois puis rejoué à l'identique pour la route.
"""

import json
import re

MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 Mo : un envoi de 500 opérations tient largement dedans
NUL_ESCAPE = re.compile(rb"\\u0000", re.IGNORECASE)


async def _reply(send, status: int, detail: str) -> None:
    body = json.dumps({"detail": detail}, ensure_ascii=False).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})


class RequestGuardMiddleware:
    def __init__(self, app, max_body: int = MAX_BODY_BYTES):
        self.app = app
        self.max_body = max_body

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        raw_query = scope.get("query_string", b"")
        if b"%00" in raw_query or b"\x00" in raw_query or "\x00" in scope.get("path", ""):
            return await _reply(send, 400, "Requête refusée : caractère non autorisé.")

        declared = dict(scope.get("headers") or []).get(b"content-length")
        if declared is not None and declared.isdigit() and int(declared) > self.max_body:
            return await _reply(send, 413, "Requête trop volumineuse.")

        if scope.get("method") not in ("POST", "PUT", "PATCH", "DELETE"):
            return await self.app(scope, receive, send)

        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > self.max_body:
                return await _reply(send, 413, "Requête trop volumineuse.")
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        if b"\x00" in body or NUL_ESCAPE.search(body):
            return await _reply(send, 400, "Requête refusée : caractère non autorisé.")

        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        return await self.app(scope, replay, send)
