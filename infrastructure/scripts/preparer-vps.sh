#!/usr/bin/env bash
# Phase 2 — prépare et sécurise le VPS en exécutant Ansible SUR le VPS lui-même.
# À lancer depuis la session SSH ouverte avec le compte créé par OVHcloud (souvent « ubuntu ») :
#
#   bash infrastructure/scripts/preparer-vps.sh            # applique puis vérifie
#   bash infrastructure/scripts/preparer-vps.sh --check    # simulation, ne change rien
#
# Les clés SSH déjà autorisées pour ce compte (celle donnée à OVHcloud à la commande)
# deviennent les clés du compte d'administration. Aucun mot de passe n'est demandé ni stocké.
set -euo pipefail

ADMIN_USER="${ADMIN_USER:-koffi}"
VENV=/opt/geststock-ansible
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../ansible" && pwd)"
MODE=()
[[ "${1:-}" == "--check" ]] && MODE=(--check --diff)

keys="$HOME/.ssh/authorized_keys"
if ! grep -qE '^(ssh-ed25519|ecdsa-sha2-nistp[0-9]+|ssh-rsa|sk-ssh-ed25519@openssh.com|sk-ecdsa-sha2-nistp256@openssh.com) ' "$keys" 2>/dev/null; then
  echo "Aucune clé SSH publique dans $keys : impossible de continuer sans risquer de perdre l'accès." >&2
  exit 1
fi

echo "==> Installation d'Ansible dans $VENV"
sudo apt-get update -q
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3-venv python3-apt git
[[ -x "$VENV/bin/ansible-playbook" ]] || { sudo python3 -m venv --system-site-packages "$VENV"; sudo "$VENV/bin/pip" install -q 'ansible==13.*'; }

vars=$(mktemp --suffix=.yml)
trap 'rm -f "$vars"' EXIT
{
  echo "admin_user: $ADMIN_USER"
  echo "admin_ssh_keys:"
  grep -E '^(ssh-ed25519|ecdsa-sha2-nistp[0-9]+|ssh-rsa|sk-ssh-ed25519@openssh.com|sk-ecdsa-sha2-nistp256@openssh.com) ' "$keys" | sed 's/"/\\"/g; s/^/  - "/; s/$/"/'
} > "$vars"
echo "==> Compte d'administration : $ADMIN_USER ($(grep -c '^  - ' "$vars") clé(s))"

cd "$HERE"
sudo "$VENV/bin/ansible-playbook" -i inventories/local/hosts.yml playbooks/site.yml -e @"$vars" "${MODE[@]}"
if [[ ${#MODE[@]} -eq 0 ]]; then
  sudo "$VENV/bin/ansible-playbook" -i inventories/local/hosts.yml playbooks/verification.yml -e @"$vars"
  ip=$(curl -4 -fsS --max-time 5 https://api.ipify.org || hostname -I | awk '{print $1}')
  cat <<MSG

Terminé. AVANT de fermer cette fenêtre, ouvrez un AUTRE terminal et vérifiez :
    ssh $ADMIN_USER@$ip
Si la connexion échoue, gardez cette session ouverte et relancez le script après correction.
Le compte « $(whoami) » ne peut plus se connecter en SSH : utilisez désormais « $ADMIN_USER ».
MSG
fi
