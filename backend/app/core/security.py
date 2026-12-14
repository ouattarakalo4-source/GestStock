import uuid
from datetime import datetime, timedelta, timezone

from functools import lru_cache

import bcrypt
import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings

# --------------------------------------------------------------------------- #
# Mots de passe : Argon2id (recommandation OWASP), bcrypt lu pour les anciens comptes
# --------------------------------------------------------------------------- #
# Les empreintes Argon2id portent leurs propres paramètres ($argon2id$v=19$m=…,t=…,p=…) :
# augmenter les réglages plus tard ne casse rien, les comptes sont recalculés à la connexion.
# Les empreintes bcrypt ($2b$…) des comptes créés avant le 11/12/2026 restent vérifiables et
# sont remplacées par une empreinte Argon2id à la première connexion réussie.


@lru_cache
def _hasher() -> PasswordHasher:
    s = get_settings()
    return PasswordHasher(
        time_cost=s.argon2_time_cost,
        memory_cost=s.argon2_memory_kib,
        parallelism=s.argon2_parallelism,
        hash_len=32,
        salt_len=16,
        type=Type.ID,
    )


def hash_password(password: str) -> str:
    return _hasher().hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    if password_hash.startswith("$argon2"):
        try:
            return _hasher().verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
    if password_hash.startswith("$2"):  # ancien compte (bcrypt)
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:  # plus de 72 octets : impossible pour un mot de passe bcrypt
            return False
    return False


def password_needs_rehash(password_hash: str) -> bool:
    """Vrai pour une empreinte bcrypt ou Argon2id aux réglages plus faibles qu'aujourd'hui."""
    if not password_hash.startswith("$argon2id$"):
        return True
    try:
        return _hasher().check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


# Un jeton sans date d'expiration, sans titulaire ou sans type est refusé, même bien signé.
JWT_OPTIONS = {"require": ["exp", "iat", "sub", "type"]}


def _create_token(user_id: uuid.UUID, token_type: str, expires: timedelta, version: int = 0) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "tv": version,
        "iat": int(now.timestamp()),
        "exp": int((now + expires).timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm)


def create_access_token(user_id: uuid.UUID, version: int = 0) -> str:
    return _create_token(user_id, "access", timedelta(minutes=get_settings().access_token_minutes), version)


def create_refresh_token(user_id: uuid.UUID, version: int = 0) -> str:
    return _create_token(user_id, "refresh", timedelta(days=get_settings().refresh_token_days), version)


def decode_token_version(token: str, expected_type: str) -> tuple[uuid.UUID, int] | None:
    """Comme decode_token, avec la version de session (« tv ») portée par le jeton."""
    s = get_settings()
    try:
        payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm], options=JWT_OPTIONS)
    except jwt.PyJWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    try:
        return uuid.UUID(payload["sub"]), int(payload.get("tv", 0))
    except (KeyError, ValueError, TypeError):
        return None


def decode_token(token: str, expected_type: str) -> uuid.UUID | None:
    s = get_settings()
    try:
        payload = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm], options=JWT_OPTIONS)
    except jwt.PyJWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    try:
        return uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        return None
