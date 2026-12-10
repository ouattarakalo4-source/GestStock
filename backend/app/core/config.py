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

    # Réinitialisation du mot de passe
    reset_code_minutes: int = 10  # durée de vie du code à 6 chiffres
    reset_token_minutes: int = 15  # délai pour choisir le nouveau mot de passe après le code
    reset_max_attempts: int = 5  # essais de code avant invalidation
    reset_max_per_window: int = 3  # codes envoyés au plus par compte…
    reset_window_minutes: int = 15  # …sur cette fenêtre

    # Limitation des tentatives de connexion
    login_max_failures: int = 5  # échecs par identifiant…
    login_ip_max_failures: int = 20  # …et par adresse IP (essais sur plusieurs comptes)…
    login_window_minutes: int = 15  # …sur cette fenêtre ; blocage jusqu'à sa fin
    login_attempts_retention_hours: int = 24  # purge des tentatives
    # Derrière un proxy (Nginx, Caddy) : lire l'IP du client dans X-Forwarded-For
    trust_proxy: bool = False

    # Journaux applicatifs : « text » lisible en développement, « json » en production
    log_level: str = "INFO"
    log_format: str = "text"

    # Envoi des messages. « console » écrit le message dans les journaux du serveur (développement).
    sms_provider: str = "console"  # console | (fournisseur à brancher : voir app/services/notify.py)
    sms_sender: str = "GestStock"
    smtp_host: str | None = None  # si vide : e-mails écrits dans les journaux
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "GestStock <no-reply@geststock.example>"
    smtp_starttls: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
