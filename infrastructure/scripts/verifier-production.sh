#!/usr/bin/env bash
# Les contrôles sont passés à eval entre apostrophes : les variables sont lues au moment du test.
# shellcheck disable=SC2016,SC2034
# Phases 3 et 4 — contrôle de la production vue d'Internet. Ne modifie rien.
# À lancer depuis VOTRE PC (Git Bash, WSL, Linux, macOS), pas depuis le VPS : il vérifie aussi
# que le serveur refuse les connexions directes qui ne passent pas par Cloudflare.
#
#   bash verifier-production.sh --domaine geststock.com --ip 51.75.10.20
#   bash verifier-production.sh --domaine geststock.com --ip 51.75.10.20 --avec-limite
#
# --avec-limite envoie 30 tentatives de connexion invalides pour vérifier la limitation de
# Cloudflare (429). Votre IP est ensuite bloquée 15 min par l'API pour les connexions : à
# faire une fois, depuis un réseau qui ne sert pas à la boutique.
set -uo pipefail

DOMAINE="" IP="" LIMITE=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --domaine) DOMAINE="${2:-}"; shift 2 ;;
    --ip) IP="${2:-}"; shift 2 ;;
    --avec-limite) LIMITE=1; shift ;;
    *) echo "Usage : $0 --domaine <domaine> --ip <IP du VPS> [--avec-limite]" >&2; exit 2 ;;
  esac
done
[[ -n "$DOMAINE" && -n "$IP" ]] || { echo "Usage : $0 --domaine <domaine> --ip <IP du VPS> [--avec-limite]" >&2; exit 2; }

API="https://api.$DOMAINE"
ok=0 ko=0
bon() { echo "  OK   $1"; ok=$((ok + 1)); }
mauvais() { echo "  ÉCHEC $1"; ko=$((ko + 1)); }
verifier() { if eval "$2"; then bon "$1"; else mauvais "$1"; fi; }
code() { curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$@"; }

echo "Production : $API (VPS $IP)"

echo "Accès par Cloudflare"
entetes=$(curl -sS -D - -o /tmp/geststock-health.$$ --max-time 15 "$API/health" 2>/dev/null | tr -d '\r')
verifier "/health répond 200" '[[ "$entetes" =~ ^HTTP/[0-9.]+\ 200 ]]'
verifier "réponse {\"status\":\"ok\"}" 'grep -q "\"status\":\"ok\"" /tmp/geststock-health.$$ 2>/dev/null'
verifier "servi par Cloudflare (en-tête cf-ray)" 'grep -qi "^cf-ray:" <<<"$entetes"'
verifier "http:// redirigé vers https://" '[[ "$(code "http://api.$DOMAINE/health")" =~ ^30[178]$ ]]'
rm -f /tmp/geststock-health.$$

echo "Chiffrement"
verifier "TLS 1.2 accepté" 'curl -s -o /dev/null --max-time 15 --tlsv1.2 --tls-max 1.2 "$API/health"'
verifier "TLS 1.1 refusé" '! curl -s -o /dev/null --max-time 15 --tlsv1.1 --tls-max 1.1 "$API/health" 2>/dev/null'

echo "En-têtes de sécurité (API)"
for h in "strict-transport-security: max-age=" "x-content-type-options: nosniff" "x-frame-options: deny" "referrer-policy: no-referrer"; do
  verifier "$h" 'grep -qi "^$h" <<<"$entetes"'
done

echo "Surface exposée"
for p in /docs /redoc /openapi.json; do
  verifier "$p fermé (404)" '[[ "$(code "$API$p")" == 404 ]]'
done
verifier "corps de 3 Mo refusé (413)" '[[ "$(head -c 3145728 /dev/zero | tr "\0" "a" | code -X POST -H "Content-Type: application/json" --data-binary @- "$API/api/v1/auth/login")" == 413 ]]'
verifier "route protégée sans jeton refusée (401)" '[[ "$(code "$API/api/v1/auth/me")" =~ ^40[13]$ ]]'

echo "Serveur injoignable en direct (sans Cloudflare)"
verifier "HTTPS direct sur $IP refusé" '! curl -sk -o /dev/null --max-time 8 --resolve "api.$DOMAINE:443:$IP" "$API/health"'
verifier "HTTP direct sur $IP refusé" '! curl -s -o /dev/null --max-time 8 "http://$IP/"'
verifier "Dokploy (port 3000) fermé" '! curl -s -o /dev/null --max-time 8 "http://$IP:3000/"'

if [[ "$LIMITE" == 1 ]]; then
  echo "Limitation de débit Cloudflare (30 essais de connexion)"
  vu429=0
  for _ in $(seq 1 30); do
    c=$(code -X POST -H "Content-Type: application/json" --data '{"identifier":"verification@invalide.example","password":"x"}' "$API/api/v1/auth/login")
    [[ "$c" == 429 ]] && { vu429=1; break; }
  done
  verifier "429 renvoyé après trop d'essais" '[[ "$vu429" == 1 ]]'
fi

echo
echo "$ok contrôle(s) réussi(s), $ko échec(s)."
[[ "$ko" -eq 0 ]]
