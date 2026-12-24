# Image de production de l'API GestStock (construite par Dokploy depuis ce dossier).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    WEB_CONCURRENCY=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Le code n'appartient pas au compte qui l'exécute : l'application ne peut pas se modifier elle-même.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin geststock
COPY . .
USER geststock

EXPOSE 8000
# Docker Swarm attend « healthy » avant de basculer le trafic sur un nouveau déploiement.
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"]

# Migrations puis serveur. WEB_CONCURRENCY = nombre de processus (lu par Uvicorn) : 1 par défaut,
# 3 conseillé sur le VPS-2 (4 cœurs, dont un laissé à PostgreSQL et Dokploy). L'effacement
# automatique est protégé par un verrou PostgreSQL : un seul processus le lance.
# Les en-têtes du proxy (IP réelle, https) sont lus par l'application elle-même : TRUST_PROXY,
# CLIENT_IP_HEADER. Uvicorn ne doit pas les réécrire.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log"]
