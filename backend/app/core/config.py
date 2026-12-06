from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration chargée depuis les variables d'environnement (.env)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "GestStock API"
    environment: str = "development"
    database_url: str = "postgresql+psycopg2://geststock:geststock@localhost:5432/geststock"

    jwt_secret: str = "change-me-in-production-please-32chars-min"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 30

    cors_origins: list[str] = ["*"]
    # Nombre maximum d'opérations acceptées par requête de synchronisation
    sync_max_batch: int = 200
    # Nombre maximum d'enregistrements renvoyés par type lors d'un pull
    sync_pull_limit: int = 500


@lru_cache
def get_settings() -> Settings:
    return Settings()
