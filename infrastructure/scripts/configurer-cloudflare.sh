#!/usr/bin/env bash
# Phase 3 — configuration Cloudflare de GestStock par l'API (relançable, sans effet de bord).
#
#   export CLOUDFLARE_API_TOKEN=...   # jeton limité à la zone (jamais en argument ni dans Git)
#   bash configurer-cloudflare.sh --domaine geststock.com --ip 203.0.113.10              # simulation
#   bash configurer-cloudflare.sh --domaine geststock.com --ip 203.0.113.10 --appliquer  # applique
#   bash configurer-cloudflare.sh --domaine geststock.com --voir                         # état actuel
#
# Jeton (Mon profil → Jetons d'API → Créer → Modèle personnalisé), zone = le domaine seulement :
#   Zone → Zone : Lire ; Zone → Paramètres de zone : Modifier ; Zone → DNS : Modifier ;
#   Zone → WAF de zone : Modifier.
#
# Ce que le script règle (documentation/03-dokploy-cloudflare.md explique chaque choix) :
#   - api.<domaine> et dokploy.<domaine> → IP du VPS, via le proxy Cloudflare (nuage orange) ;
#   - SSL « Full (strict) », TLS 1.2 minimum, TLS 1.3, HTTPS forcé, réécriture HTTPS ;
#   - 1 règle de limitation de débit (offre gratuite) sur /api/v1/auth/.
# Il ne touche à aucun autre enregistrement DNS ni réglage.
set -euo pipefail

API="${CF_API_URL:-https://api.cloudflare.com/client/v4}"  # surchargeable pour les tests
DOMAINE="" IP="" IPV6="" MODE=simulation
# Limitation : par IP et par centre Cloudflare, N requêtes sur 10 s → blocage 10 s (maximum de l'offre gratuite).
# Large exprès : en Côte d'Ivoire, beaucoup de téléphones sortent par la même IP d'opérateur (CGNAT).
LIMITE_AUTH="${LIMITE_AUTH:-20}"

usage() { sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --domaine) DOMAINE="${2:-}"; shift 2 ;;
    --ip) IP="${2:-}"; shift 2 ;;
    --ipv6) IPV6="${2:-}"; shift 2 ;;
    --appliquer) MODE=appliquer; shift ;;
    --voir) MODE=voir; shift ;;
    -h|--help) usage 0 ;;
    *) echo "Option inconnue : $1" >&2; usage 2 ;;
  esac
done

[[ "$DOMAINE" =~ ^[a-z0-9-]+(\.[a-z0-9-]+)+$ ]] || { echo "--domaine invalide (ex. geststock.com)" >&2; exit 2; }
if [[ "$MODE" != voir ]]; then
  [[ "$IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || { echo "--ip invalide (IPv4 du VPS)" >&2; exit 2; }
  [[ "$IP" != 203.0.113.* ]] || { echo "--ip : 203.0.113.x est une adresse d'exemple, mettez celle du VPS" >&2; exit 2; }
fi
command -v jq >/dev/null || { echo "jq est requis (sudo apt install jq)" >&2; exit 1; }

HOTES=(api dokploy)

# --- Corps des requêtes (identiques en simulation et en application) -----------------------
reglages() {
  cat <<'R'
ssl "strict"
min_tls_version "1.2"
tls_1_3 "on"
always_use_https "on"
automatic_https_rewrites "on"
R
}

regle_limite() {
  jq -n --argjson n "$LIMITE_AUTH" '{
    description: "GestStock : limitation des routes de connexion",
    rules: [{
      description: "Connexion, inscription, mot de passe oublié : \($n) requêtes / 10 s par IP",
      expression: "(http.request.uri.path contains \"/api/v1/auth/\")",
      action: "block",
      ratelimit: {
        characteristics: ["cf.colo.id", "ip.src"],
        period: 10,
        requests_per_period: $n,
        mitigation_timeout: 10
      }
    }]
  }'
}

enregistrement() { # type nom contenu
  jq -n --arg t "$1" --arg n "$2" --arg c "$3" '{type: $t, name: $n, content: $c, proxied: true, ttl: 1, comment: "GestStock (configurer-cloudflare.sh)"}'
}

# --- Simulation : rien n'est envoyé ------------------------------------------------------------
if [[ "$MODE" == simulation ]]; then
  echo "SIMULATION (rien n'est envoyé). Ajoutez --appliquer pour exécuter."
  echo
  echo "Zone : $DOMAINE"
  for h in "${HOTES[@]}"; do
    echo "DNS  A    $h.$DOMAINE → $IP (proxy Cloudflare)"
    [[ -z "$IPV6" ]] || echo "DNS  AAAA $h.$DOMAINE → $IPV6 (proxy Cloudflare)"
  done
  echo
  echo "Réglages de zone :"
  reglages | while read -r k v; do echo "  $k = $v"; done
  echo
  echo "Règle de limitation (phase http_ratelimit) :"
  regle_limite
  exit 0
fi

# --- Appels à l'API ------------------------------------------------------------------------------
: "${CLOUDFLARE_API_TOKEN:?Exportez CLOUDFLARE_API_TOKEN (jeton limité à la zone)}"

cf() { # méthode chemin [corps]
  local out
  out=$(curl -sS --max-time 30 -X "$1" "$API$2" \
    -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" \
    ${3:+--data "$3"}) || { echo "Cloudflare injoignable ($1 $2)" >&2; return 1; }
  if [[ "$(jq -r '.success' <<<"$out")" != "true" ]]; then
    echo "Refus de Cloudflare ($1 $2) : $(jq -c '.errors' <<<"$out")" >&2
    return 1
  fi
  printf '%s' "$out"
}

ZONE=$(cf GET "/zones?name=$DOMAINE" | jq -r '.result[0].id // empty')
[[ -n "$ZONE" ]] || { echo "Zone $DOMAINE introuvable pour ce jeton (domaine ajouté à Cloudflare ? jeton limité à la bonne zone ?)" >&2; exit 1; }

if [[ "$MODE" == voir ]]; then
  echo "Zone $DOMAINE ($ZONE)"
  reglages | while read -r k _; do
    printf '  %-26s %s\n' "$k" "$(cf GET "/zones/$ZONE/settings/$k" | jq -c '.result.value')"
  done
  echo "Enregistrements :"
  for h in "${HOTES[@]}"; do
    cf GET "/zones/$ZONE/dns_records?name=$h.$DOMAINE" \
      | jq -r '.result[] | "  \(.type) \(.name) → \(.content) (proxy : \(.proxied))"'
  done
  echo "Limitation de débit :"
  cf GET "/zones/$ZONE/rulesets/phases/http_ratelimit/entrypoint" 2>/dev/null \
    | jq -r '.result.rules[]? | "  \(.description)"' || echo "  aucune"
  exit 0
fi

poser_dns() { # type nom contenu
  local id corps
  corps=$(enregistrement "$1" "$2" "$3")
  id=$(cf GET "/zones/$ZONE/dns_records?type=$1&name=$2" | jq -r '.result[0].id // empty')
  if [[ -n "$id" ]]; then
    cf PUT "/zones/$ZONE/dns_records/$id" "$corps" >/dev/null
    echo "  mis à jour : $1 $2 → $3"
  else
    cf POST "/zones/$ZONE/dns_records" "$corps" >/dev/null
    echo "  créé      : $1 $2 → $3"
  fi
}

echo "Zone $DOMAINE ($ZONE)"
echo "DNS :"
for h in "${HOTES[@]}"; do
  poser_dns A "$h.$DOMAINE" "$IP"
  [[ -z "$IPV6" ]] || poser_dns AAAA "$h.$DOMAINE" "$IPV6"
done

echo "Réglages :"
reglages | while read -r k v; do
  cf PATCH "/zones/$ZONE/settings/$k" "{\"value\":$v}" >/dev/null
  echo "  $k = $v"
done

echo "Limitation de débit :"
cf PUT "/zones/$ZONE/rulesets/phases/http_ratelimit/entrypoint" "$(regle_limite)" >/dev/null
echo "  $LIMITE_AUTH requêtes / 10 s par IP sur /api/v1/auth/"

cat <<MSG

Fait. À régler à la main dans le tableau de bord (non couvert par ce jeton) :
  - Sécurité → Bots : Bot Fight Mode DÉSACTIVÉ (il peut bloquer les appels de l'application mobile) ;
  - Zero Trust → Access : application « dokploy.$DOMAINE » (documentation/03-dokploy-cloudflare.md).
Contrôle : bash infrastructure/scripts/verifier-production.sh --domaine $DOMAINE --ip $IP
MSG
