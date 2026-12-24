from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration chargée depuis les variables d'environnement (.env)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "GestStock API"
    environment: str = "development"
    database_url: str = "postgresql+psycopg2://geststock:geststock@localhost:5432/geststock"
    # Connexions PostgreSQL par processus. Les routes synchrones tournent dans un groupe de
    # 40 fils : au-delà de pool + débordement, une requête attend une connexion (db_pool_timeout s)
    # puis échoue. Avec WEB_CONCURRENCY processus : WEB_CONCURRENCY x (pool + débordement)
    # connexions au plus, à garder sous max_connections de PostgreSQL (100 par défaut).
    db_pool_size: int = 10
    db_max_overflow: int = 10
    db_pool_timeout: int = 10

    jwt_secret: str = "change-me-in-production-please-32chars-min"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 30

    cors_origins: list[str] = ["*"]

    @model_validator(mode="after")
    def _production_secret(self):
        """En production, refus de démarrer avec la clé d'exemple ou une clé trop courte :
        n'importe qui pourrait fabriquer des jetons de connexion valides."""
        if self.environment == "production":
            weak = len(self.jwt_secret) < 32 or "change-me" in self.jwt_secret.lower()
            if weak:
                raise ValueError(
                    "JWT_SECRET doit être une clé unique d'au moins 32 caractères en production "
                    "(générer : python -c \"import secrets; print(secrets.token_urlsafe(48))\")"
                )
        return self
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
    # HTTPS obligatoire côté navigateur (Strict-Transport-Security), seulement quand la requête arrive
    # en HTTPS (directement ou via le proxy). 0 = désactivé. Monter progressivement : 300, puis 31536000.
    hsts_max_age: int = 0
    # Derrière Cloudflare : en-tête contenant l'IP réelle du client (ex. « CF-Connecting-IP »).
    # À n'activer que si le serveur n'accepte QUE le trafic venant de Cloudflare (pare-feu).
    client_ip_header: str = ""

    # Hachage des mots de passe : Argon2id, minimum OWASP (19 Mio, 2 passes, 1 fil).
    # À augmenter si le serveur le permet (viser 250 à 500 ms par connexion) ; les comptes existants
    # sont recalculés automatiquement à leur connexion suivante.
    argon2_memory_kib: int = 19456
    argon2_time_cost: int = 2
    argon2_parallelism: int = 1

    # Statistiques anonymes de la plateforme (ventes de toutes les boutiques, sans détail par boutique)
    platform_stats_token: str = ""  # secret pour GET /platform/stats ; vide = route désactivée (404)
    platform_stats_min_stores: int = 3  # en dessous de N boutiques actives, les montants ne sont pas affichés
    platform_stats_exclude_org_ids: list[str] = []  # organisations de test ou de démonstration à ignorer
    # Statistiques d'utilisation de l'app (compteurs anonymes d'écrans, d'actions et d'erreurs)
    usage_stats_enabled: bool = True  # false : le serveur ignore les envois (204) et n'enregistre rien
    usage_stats_retention_days: int = 730

    # Conservation des données (T28). Une seule source : la politique de confidentialité (T44)
    # et l'application lisent ces valeurs via GET /legal/retention.
    account_deletion_grace_days: int = 30  # délai avant l'effacement définitif d'une organisation
    audit_retention_days: int = 365  # journal d'audit (annulations, rôles, connexions…)
    codes_retention_hours: int = 24  # codes de mot de passe oublié / de changement de contact, après expiration
    backup_retention_days: int = 30  # durée de conservation des sauvegardes : doit correspondre au réglage de Dokploy (phase 5)
    purge_interval_hours: int = 24  # tâche d'effacement automatique ; 0 = désactivée (lancer app.jobs.purge par cron)
    privacy_policy_version: str = "2026-12-4"  # à changer à chaque nouvelle version de la politique (T44)
    privacy_policy_date: str = "2026-12-11"  # date d'entrée en vigueur de cette version (AAAA-MM-JJ)
    # Informations affichées dans la politique (app/legal/politique-confidentialite.md)
    privacy_controller: str = "GestStock (responsable à compléter avant la mise en ligne)"
    privacy_contact: str = "contact@geststock.example"
    privacy_hosting: str = "hébergeur à préciser"
    privacy_hosting_location: str = "à préciser avant la mise en ligne"
    privacy_hosting_abroad: bool = False  # true UNIQUEMENT une fois l'autorisation de transfert de l'ARTCI obtenue (T45)
    privacy_network: str = ""  # réseau / protection devant le serveur (ex. « Cloudflare »), vide si aucun
    privacy_backups: str = "prestataire de sauvegarde à préciser"
    privacy_backups_location: str = "à préciser avant la mise en ligne"
    privacy_sms: str = "fournisseur SMS à préciser"
    privacy_email: str = "fournisseur e-mail à préciser"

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
