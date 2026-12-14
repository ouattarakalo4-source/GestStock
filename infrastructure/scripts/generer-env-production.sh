#!/usr/bin/env bash
# Phase 4 — fabrique les variables de production de l'API avec des secrets neufs.
#
#   bash infrastructure/scripts/generer-env-production.sh --domaine geststock.com
#
# Écrit infrastructure/environments/production/api.env (ignoré par Git, droits 600) et
# db.env (mot de passe de la base, à saisir dans Dokploy à la création de la base).
# Refuse d'écraser des fichiers existants : changer un secret en production se décide.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../environments/production" && pwd)"
MODELE="$DIR/api.env.example"
SORTIE="$DIR/api.env"
DB="$DIR/db.env"
DOMAINE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --domaine) DOMAINE="${2:-}"; shift 2 ;;
    *) echo "Usage : $0 --domaine <domaine>" >&2; exit 2 ;;
  esac
done
[[ "$DOMAINE" =~ ^[a-z0-9-]+(\.[a-z0-9-]+)+$ ]] || { echo "--domaine invalide (ex. geststock.com)" >&2; exit 2; }
for f in "$SORTIE" "$DB"; do
  [[ ! -e "$f" ]] || { echo "$f existe déjà : supprimez-le d'abord si vous voulez vraiment de nouveaux secrets." >&2; exit 1; }
done

# Caractères sûrs dans une URL de connexion et dans Dokploy (pas de @ : / # %).
secret() { openssl rand -base64 "$1" | tr -d '\n=' | tr '+/' '-_'; }
DB_PASSWORD=$(openssl rand -hex 24)
JWT_SECRET=$(secret 48)
PLATFORM_STATS_TOKEN=$(secret 32)

umask 077
sed -e "s|@@DB_PASSWORD@@|$DB_PASSWORD|" \
    -e "s|@@JWT_SECRET@@|$JWT_SECRET|" \
    -e "s|@@PLATFORM_STATS_TOKEN@@|$PLATFORM_STATS_TOKEN|" \
    -e "s|@@DOMAINE@@|$DOMAINE|g" \
    -e '/^# .*generer-env-production.sh/d' "$MODELE" > "$SORTIE"
cat > "$DB" <<DBENV
# Base « geststock-postgres » dans Dokploy (Create Service → Database → PostgreSQL 16)
POSTGRES_DB=geststock
POSTGRES_USER=geststock
POSTGRES_PASSWORD=$DB_PASSWORD
DBENV

if grep -q '@@' "$SORTIE"; then echo "Valeur non remplacée dans $SORTIE" >&2; exit 1; fi
echo "Créés (lisibles par vous seul) :"
echo "  $SORTIE   → Dokploy, application api, onglet Environment"
echo "  $DB    → Dokploy, base geststock-postgres"
echo "Gardez une copie de ces deux fichiers dans votre gestionnaire de mots de passe."
echo "À compléter avant l'ouverture au public : PRIVACY_CONTROLLER, PRIVACY_SMS, PRIVACY_EMAIL, SMS_PROVIDER."
