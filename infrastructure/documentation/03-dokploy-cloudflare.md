# Phase 3 — Dokploy, Traefik et Cloudflare

Objectif : un VPS préparé en phase 2 qui fait tourner Dokploy, ne répond sur Internet **qu'à
Cloudflare**, et dont l'interface d'administration n'est jamais ouverte au public.

```
Téléphones ──HTTPS──> Cloudflare (DNS, proxy, TLS, limitation, Access)
                          │  HTTPS « Full (strict) » (certificat d'origine Cloudflare)
                          ▼
VPS OVHcloud ── pare-feu : 80/443 depuis Cloudflare seulement, SSH par clé, le reste refusé
   ├─ Traefik (dokploy-traefik)  : api.<domaine> → API, dokploy.<domaine> → Dokploy
   ├─ Dokploy (port 3000, jamais exposé) + sa base et son cache internes
   └─ GestStock : API + PostgreSQL (phase 4)
```

Durée : 1 h environ, dont l'attente du changement de serveurs DNS.

## Ce qu'il faut avant de commencer

| Élément | Où | Fait par |
|---|---|---|
| Phase 2 terminée et vérifiée | VPS | `scripts/preparer-vps.sh` |
| Nom de domaine acheté (ex. `geststock.com`) | Porkbun | Koffi |
| Compte Cloudflare (offre gratuite) | cloudflare.com | Koffi |
| Gestionnaire de mots de passe (Bitwarden, 1Password…) | PC / téléphone | Koffi |

Aucun mot de passe, clé ou jeton n'est écrit dans le dépôt ni envoyé dans une conversation.

## Étape 1 — Installer Dokploy

Sur le VPS, connecté avec le compte d'administration :

```bash
# première fois avec ce compte : git clone https://github.com/ouattarakalo4-source/GestStock.git ~/geststock
cd ~/geststock && git pull
bash infrastructure/scripts/installer-dokploy.sh --check   # simulation
bash infrastructure/scripts/installer-dokploy.sh           # installation puis contrôles
```

Ce que fait le script (rôle Ansible `dokploy`) :

1. refuse de continuer si la phase 2 n'est pas faite ;
2. télécharge le script officiel **à une version fixée** (`v0.31.12`) et vérifie sa somme SHA-256
   avant de l'exécuter ; Docker est déjà installé, il n'est pas réinstallé ;
3. installe Dokploy : Docker Swarm à un nœud, réseau `dokploy-network`, base et cache internes,
   Traefik sur 80/443, interface sur 3000 ;
4. bloque la version des paquets Docker (mises à jour décidées, jamais automatiques) ;
5. reconstruit le pare-feu des conteneurs puis vérifie : services en marche, chaîne `DOCKER-USER`
   en tête, port 3000 refusé depuis Internet.

Relancer le script ne réinstalle rien : il ne fait que les contrôles.

## Étape 2 — Premier accès à Dokploy (tunnel SSH)

Le port 3000 est fermé sur Internet. On y accède par un tunnel SSH, depuis le PC :

```powershell
ssh -N -L 3000:127.0.0.1:3000 koffi@<IP du VPS>
```

Laisser la fenêtre ouverte, puis ouvrir `http://localhost:3000`.

1. Créer le compte administrateur : e-mail réel, mot de passe généré par le gestionnaire.
2. **Profil → Activer l'authentification à deux facteurs** (application d'authentification).
3. Fermer le tunnel (Ctrl+C). Le tunnel reste la porte de secours si Cloudflare est indisponible.

## Étape 3 — Mettre le domaine sur Cloudflare

1. Cloudflare → **Ajouter un domaine** → `geststock.com` → offre **Free**.
2. Cloudflare donne deux serveurs de noms. Chez Porkbun : *Domain → Authoritative Nameservers* →
   remplacer par ceux de Cloudflare.
3. Attendre l'état **Active** (quelques minutes à quelques heures ; Cloudflare envoie un e-mail).
4. **Sécurité → Bots → Bot Fight Mode : désactivé.** Il peut bloquer les appels de l'application
   mobile et ne s'exempte par aucune règle sur l'offre gratuite.

## Étape 4 — Certificat d'origine (Cloudflare ↔ VPS chiffré et vérifié)

Mode **Full (strict)** : Cloudflare vérifie le certificat du serveur. On utilise un certificat
d'origine Cloudflare (gratuit, 15 ans), sans dépendre de Let's Encrypt, que le pare-feu gênerait.

1. Cloudflare → **SSL/TLS → Serveur d'origine → Créer un certificat** : clé générée par
   Cloudflare (RSA 2048), noms `*.geststock.com` et `geststock.com`, validité 15 ans.
2. Copier le **certificat** et la **clé privée** (la clé n'est affichée qu'une fois) :
   - dans Dokploy (tunnel ouvert) : **Settings → Certificates → Add Certificate**,
     nom `cloudflare-origin`, coller les deux ;
   - une copie dans le gestionnaire de mots de passe. Nulle part ailleurs.
3. Dans chaque domaine Dokploy (API, interface) : **HTTPS activé, Certificate Provider : None**.
   Traefik sert alors le certificat importé pour tout nom couvert par `*.geststock.com`.

## Étape 5 — Réglages Cloudflare par script

Créer un jeton : **Mon profil → Jetons d'API → Créer un jeton → Modèle personnalisé**, limité à
la zone `geststock.com` :

| Permission | Niveau |
|---|---|
| Zone → Zone | Lire |
| Zone → Paramètres de zone | Modifier |
| Zone → DNS | Modifier |
| Zone → WAF de zone | Modifier |

Depuis le PC (Git Bash ou WSL, avec `jq`) ou depuis le VPS :

```bash
export CLOUDFLARE_API_TOKEN='…'     # collé depuis le gestionnaire, jamais écrit dans un fichier
bash infrastructure/scripts/configurer-cloudflare.sh --domaine geststock.com --ip <IP du VPS>             # simulation
bash infrastructure/scripts/configurer-cloudflare.sh --domaine geststock.com --ip <IP du VPS> --appliquer
bash infrastructure/scripts/configurer-cloudflare.sh --domaine geststock.com --voir
```

| Réglage | Valeur | Pourquoi |
|---|---|---|
| `api` et `dokploy` (A) | IP du VPS, **proxy activé** | L'IP réelle du serveur reste cachée |
| Mode SSL | Full (strict) | Chiffré et vérifié jusqu'au serveur |
| TLS minimum | 1.2 ; TLS 1.3 activé | Versions anciennes refusées |
| Toujours HTTPS, réécriture HTTPS | activés | Aucun échange en clair |
| Limitation de débit | 20 requêtes / 10 s par IP sur `/api/v1/auth/`, blocage 10 s | Freine les essais de mots de passe avant le serveur |

La limite est large exprès : en Côte d'Ivoire beaucoup de téléphones sortent par la même IP
d'opérateur. L'API garde sa propre protection (5 échecs par compte, 20 par IP sur 15 min).
Le script est relançable : il met à jour les enregistrements existants sans en créer de doublon,
et ne touche à aucun autre réglage. Une fois fait, supprimer le jeton ou le garder dans le
gestionnaire pour la phase 6 (OpenTofu).

## Étape 6 — Interface Dokploy derrière Cloudflare Access

Pour ne plus dépendre du tunnel au quotidien, l'interface est publiée sur `dokploy.geststock.com`,
mais seules les personnes autorisées passent l'écran de connexion Cloudflare.

1. Cloudflare → **Zero Trust** (offre gratuite, jusqu'à 50 utilisateurs) → choisir un nom d'équipe.
2. **Access → Applications → Ajouter → Self-hosted** : domaine `dokploy.geststock.com`,
   durée de session 24 h.
3. Politique **Allow** : *Emails* = votre e-mail (et celui d'un associé si besoin).
   Méthode de connexion : **One-time PIN** (code reçu par e-mail).
4. **Avant** de publier Dokploy, vérifier dans une fenêtre privée que `https://dokploy.geststock.com`
   affiche l'écran Cloudflare Access.
5. Dokploy (tunnel) → **Settings → Web Server → Server Domain** : `dokploy.geststock.com`,
   HTTPS activé, Certificate Provider **None**.

On a alors trois verrous : Cloudflare Access, le compte Dokploy, sa double authentification.
Le port 3000 reste fermé sur Internet.

## Contrôle de fin de phase

Depuis le PC (pas depuis le VPS) :

```bash
bash infrastructure/scripts/verifier-production.sh --domaine geststock.com --ip <IP du VPS>
```

En phase 3, seuls les contrôles « Serveur injoignable en direct » doivent réussir (l'API n'est
pas encore déployée). Tout doit réussir après la phase 4.

## Maintenance

| Quoi | Comment | Quand |
|---|---|---|
| Mettre à jour Dokploy | Sauvegarde, puis Dokploy → **Settings → Web Server → Updates**. Reporter la version et sa somme SHA-256 dans `roles/dokploy/defaults/main.yml` (sert à réinstaller à l'identique) | Après lecture des notes de version, jamais le jour d'un lancement |
| Mettre à jour Docker | `sudo apt-mark unhold docker-ce docker-ce-cli containerd.io && sudo apt upgrade && sudo apt-mark hold docker-ce docker-ce-cli containerd.io`, puis `installer-dokploy.sh --verifier` | Fenêtre de maintenance, en heures creuses |
| Adresses Cloudflare | Automatique chaque semaine (`geststock-cloudflare-ips.timer`) | — |
| Certificat d'origine | Valide 15 ans ; le renouveler dans Cloudflare puis dans Dokploy | 2041 |

## Dépannage

| Erreur Cloudflare | Cause probable | Vérifier |
|---|---|---|
| 521 (serveur refuse) | Traefik arrêté, ou adresses Cloudflare absentes du pare-feu | `installer-dokploy.sh --verifier`, `sudo systemctl status geststock-firewall` |
| 522 (délai dépassé) | Pare-feu ou VPS arrêté | Console OVHcloud, `sudo iptables -S DOCKER-USER` |
| 525 / 526 (TLS) | Certificat absent de Dokploy, ou nom non couvert par `*.geststock.com` | Dokploy → Certificates ; domaine en « None » + HTTPS |
| 403 sur `/api/…` | Règle WAF ou Bot Fight Mode | Cloudflare → Sécurité → Événements |
| 429 | Limitation de débit atteinte | Normal pendant un test ; sinon relever `LIMITE_AUTH` |

Durcissement prévu en phase 5 : *Authenticated Origin Pulls* (Traefik n'accepte que les connexions
portant le certificat client de Cloudflare pour cette zone).
