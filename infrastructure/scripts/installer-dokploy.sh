#!/usr/bin/env bash
# Phase 3 — installe Dokploy sur le VPS préparé en phase 2, puis vérifie l'isolement.
# À lancer sur le VPS, connecté avec le compte d'administration (ex. koffi) :
#
#   bash infrastructure/scripts/installer-dokploy.sh            # installe puis vérifie
#   bash infrastructure/scripts/installer-dokploy.sh --check    # simulation, ne change rien
#   bash infrastructure/scripts/installer-dokploy.sh --verifier # contrôles seulement
#
# Relançable : si Dokploy est déjà installé, rien n'est réinstallé.
set -euo pipefail

VENV=/opt/geststock-ansible
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../ansible" && pwd)"
INV=inventories/local/hosts.yml

if [[ ! -x "$VENV/bin/ansible-playbook" ]]; then
  echo "Ansible introuvable dans $VENV : lancez d'abord la phase 2 (scripts/preparer-vps.sh)." >&2
  exit 1
fi
cd "$HERE"

case "${1:-}" in
  --check)
    sudo "$VENV/bin/ansible-playbook" -i "$INV" playbooks/dokploy.yml --check --diff
    exit 0 ;;
  --verifier) ;;
  "")
    sudo "$VENV/bin/ansible-playbook" -i "$INV" playbooks/dokploy.yml ;;
  *)
    echo "Option inconnue : $1 (attendu : --check ou --verifier)" >&2
    exit 2 ;;
esac

sudo "$VENV/bin/ansible-playbook" -i "$INV" playbooks/verification-dokploy.yml

ip=$(curl -4 -fsS --max-time 5 https://api.ipify.org || hostname -I | awk '{print $1}')
cat <<MSG

Dokploy est installé. Son interface n'est PAS ouverte sur Internet (port 3000 bloqué).
Pour créer le compte administrateur, depuis VOTRE PC (PowerShell ou terminal) :

    ssh -N -L 3000:127.0.0.1:3000 $(whoami)@$ip

laissez cette fenêtre ouverte, puis ouvrez http://localhost:3000 dans le navigateur.
Suite : infrastructure/documentation/03-dokploy-cloudflare.md, étape « Premier accès ».
MSG
