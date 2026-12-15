# Phase 2 — Préparer et sécuriser le VPS

Objectif : passer d'un VPS Ubuntu 24.04 neuf à un serveur durci, prêt à recevoir Dokploy (phase 3).
Tout est fait par Ansible ([`../ansible`](../ansible)) : relançable sans risque, identique sur
n'importe quel hébergeur (rien n'est propre à OVHcloud).

## Ce que fait le playbook

| Rôle | Effet |
|---|---|
| `base` | Mise à jour du système ; outils (htop, ncdu, jq, chrony) ; fuseau `Africa/Abidjan` ; **mises à jour de sécurité automatiques** avec redémarrage à 04:00 si le noyau l'exige (Docker exclu : mis à jour à la main) ; 2 Go de swap ; réglages réseau du noyau (anti-usurpation, SYN cookies) |
| `utilisateurs` | Compte d'administration (`koffi` par défaut), connexion **par clé SSH uniquement**, `sudo` sans mot de passe (pas de mot de passe sur le compte) |
| `docker` | Docker Engine et Compose depuis le dépôt officiel de Docker ; journaux des conteneurs limités à 5 × 10 Mo |
| `parefeu` | **UFW** : tout refusé en entrée sauf SSH (limité contre les essais répétés). **Pare-feu des conteneurs** (chaîne `DOCKER-USER`, que Docker ne contourne pas, contrairement à UFW) : ports 80/443 ouverts **uniquement aux adresses Cloudflare**, tout autre accès direct aux conteneurs refusé (dont l'interface Dokploy, port 3000). Les adresses Cloudflare sont mises à jour chaque semaine |
| `ssh` | Root interdit, mots de passe interdits, seul le compte d'administration autorisé, 3 essais maximum ; configuration testée (`sshd -t`) avant tout redémarrage. **fail2ban** : 5 échecs en 10 min = bannissement 1 h, plus long en cas de récidive |

Ordre : le compte et sa clé sont créés **avant** que SSH ne refuse les autres comptes, pour ne
jamais perdre l'accès.

Ports ouverts sur Internet après la phase 2 : **22** (SSH, clé uniquement). 80/443 seulement pour
Cloudflare, dès que Dokploy sera installé.

## Avant de commencer

1. **Une clé SSH sur votre PC Windows** (PowerShell) :
   ```powershell
   ssh-keygen -t ed25519 -C "koffi@pc"      # Entrée pour l'emplacement ; choisissez une phrase de passe
   Get-Content $HOME\.ssh\id_ed25519.pub    # la clé PUBLIQUE, à donner à OVHcloud
   ```
   La clé privée (`id_ed25519`, sans `.pub`) ne quitte jamais votre PC.
2. **Commande du VPS-2** chez OVHcloud : Ubuntu 24.04, datacenter en France, et **collez la clé
   publique** dans le champ « Clé SSH ». OVHcloud crée le compte `ubuntu` avec cette clé.
3. Notez l'**adresse IPv4** du VPS (e-mail d'OVHcloud ou espace client).
4. Première connexion :
   ```powershell
   ssh ubuntu@IP_DU_VPS
   ```

## Lancer la phase 2 (méthode recommandée : sur le VPS)

Ansible ne s'exécute pas sous Windows ; le plus simple est de le lancer sur le VPS lui-même.
Dans la session `ssh ubuntu@IP_DU_VPS` :

```bash
git clone https://github.com/ouattarakalo4-source/GestStock.git geststock
# dépôt privé : utilisez un jeton GitHub, ou copiez le dossier depuis le PC :
#   scp -r C:\chemin\GestStock\infrastructure ubuntu@IP_DU_VPS:~/geststock/
cd geststock
bash infrastructure/scripts/preparer-vps.sh --check   # simulation : affiche ce qui changerait
bash infrastructure/scripts/preparer-vps.sh           # applique, puis vérifie
```

Le script installe Ansible dans `/opt/geststock-ansible`, reprend les clés autorisées du compte
`ubuntu` pour le compte d'administration, applique les rôles puis lance les contrôles
(`verification.yml`). Durée : 3 à 6 minutes. Autre nom de compte : `ADMIN_USER=nom bash …`.

**Ensuite, sans fermer la session en cours**, ouvrez un second PowerShell :

```powershell
ssh koffi@IP_DU_VPS
```

Si cela fonctionne, vous pouvez fermer la première session. Le compte `ubuntu` ne peut plus se
connecter en SSH (il reste sur le serveur, sans accès distant). Si cela échoue, gardez la première
session ouverte et signalez l'erreur.

## Autre méthode : depuis un poste Linux, macOS ou WSL

```bash
cd infrastructure/ansible
pip install 'ansible==13.*'
cp ../environments/production/admin.example.yml ../environments/production/admin.yml   # y coller la clé publique
# inventories/production/hosts.yml : remplacer 203.0.113.10 par l'adresse du VPS
ansible-playbook playbooks/site.yml -e @../environments/production/admin.yml -e ansible_user=ubuntu   # premier passage
ansible-playbook playbooks/site.yml -e @../environments/production/admin.yml                          # passages suivants
ansible-playbook playbooks/verification.yml
```

Un seul rôle : `--tags parefeu` (ou `base`, `utilisateurs`, `docker`, `ssh`).

## Contrôles (verification.yml)

- SSH effectif (`sshd -T`) : root interdit, mots de passe et clavier interactif interdits, seul le
  compte d'administration autorisé ;
- UFW actif, entrées refusées par défaut, SSH ouvert ;
- chaîne `DOCKER-USER` en place : 80/443 réservés à Cloudflare, le reste refusé ;
- Docker, fail2ban, mises à jour automatiques, chrony et pare-feu des conteneurs actifs ;
  mise à jour hebdomadaire des adresses Cloudflare programmée ;
- versions de Docker et Compose, mémoire, swap, fuseau.

Contrôle depuis votre PC (doit échouer) : `ssh root@IP_DU_VPS` et `ssh ubuntu@IP_DU_VPS`.

## Urgences

| Situation | Action |
|---|---|
| Plus d'accès SSH | Console **KVM** de l'espace client OVHcloud (fonctionne sans SSH), ou mode *rescue* d'OVHcloud |
| Cloudflare en panne, besoin d'ouvrir 80/443 à tous | `cloudflare_only: false` dans `playbooks/group_vars/all.yml`, puis `--tags parefeu` (ou, sur le serveur : `CLOUDFLARE_ONLY=0` dans `/etc/geststock/firewall.env` puis `sudo systemctl restart geststock-firewall`). Penser à revenir en arrière |
| Votre IP bannie par fail2ban | Attendre 1 h, ou depuis la console KVM : `sudo fail2ban-client unban VOTRE_IP` |
| Perte de la clé privée | Console KVM → ajouter une nouvelle clé publique dans `/home/koffi/.ssh/authorized_keys`, puis l'ajouter à `admin_ssh_keys` |

Conseil : gardez une **seconde clé** (autre appareil, ou copie chiffrée dans un gestionnaire de mots
de passe) dans `admin_ssh_keys`.

## Choix et compromis

- **sudo sans mot de passe** : le compte n'a pas de mot de passe et SSH n'accepte que les clés ; un
  mot de passe sudo ajouterait un secret à gérer sans protéger contre le vol de la clé privée
  (protégée, elle, par sa phrase de passe).
- **Port SSH 22 conservé** : changer de port réduit le bruit dans les journaux mais pas le risque ;
  fail2ban et l'authentification par clé suffisent. Modifiable via `ssh_port`.
- **SSH reste ouvert à tout Internet** : votre adresse IP change (box, 4G). Cloudflare Access pour SSH
  pourra être ajouté plus tard.
- **Docker non mis à jour automatiquement** : Dokploy dépend de la version de Docker ; mises à jour
  faites à la main après sauvegarde.
- **Validé ici** : `ansible-lint` (profil *production*), vérification de syntaxe, simulation sur
  Ubuntu 24.04, `sshd -t` sur la configuration produite, script de pare-feu exécuté et relancé dans
  un espace réseau isolé (règles identiques, pas de doublons). **Reste à valider sur le vrai VPS** :
  premier passage complet et `verification.yml`.

Phase suivante : [03-dokploy-cloudflare.md](03-dokploy-cloudflare.md) (installation de Dokploy, Traefik, Cloudflare).
