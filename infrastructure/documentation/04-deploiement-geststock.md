# Phase 4 — Déployer GestStock sur Dokploy

Objectif : l'API GestStock en ligne sur `https://api.<domaine>`, sa base PostgreSQL interne
sauvegardée chaque heure hors du VPS, et l'application mobile de production pointée dessus.

Prérequis : phase 3 terminée (Dokploy accessible, certificat d'origine importé, Cloudflare réglé).
Exemples avec `geststock.com` : remplacer par le vrai domaine.

## Vue d'ensemble

```
Dokploy → projet « geststock » → environnement « production »
   ├─ geststock-postgres  PostgreSQL 16, réseau interne seulement, sauvegarde horaire → Backblaze B2
   └─ geststock-api       image construite depuis backend/Dockerfile (branche main)
                          domaine api.geststock.com → port 8000, HTTPS, certificat « None »
```

Au démarrage, l'API applique les migrations (`alembic upgrade head`), puis Docker attend que
`/health` réponde (`HEALTHCHECK` de l'image) avant de lui envoyer du trafic. L'image tourne avec
un compte sans droits, et la documentation interactive (`/docs`, `/openapi.json`) n'existe pas en
production.

## Étape 1 — Générer les secrets

Sur le PC (Git Bash ou WSL) ou sur le VPS :

```bash
bash infrastructure/scripts/generer-env-production.sh --domaine geststock.com
```

Deux fichiers sont créés dans `infrastructure/environments/production/`, lisibles par vous seul
et ignorés par Git :

| Fichier | Contenu | Va dans |
|---|---|---|
| `api.env` | Toutes les variables de l'API, avec `JWT_SECRET`, `PLATFORM_STATS_TOKEN` et le mot de passe de la base neufs | Dokploy → `geststock-api` → Environment |
| `db.env` | Nom, utilisateur et mot de passe de la base | Dokploy → `geststock-postgres` |

Copier les deux dans le gestionnaire de mots de passe. Le script refuse d'écraser des fichiers
existants : changer `JWT_SECRET` déconnecte tous les utilisateurs, cela se décide.

Valeurs à compléter avant l'ouverture au public (elles s'affichent dans la politique de
confidentialité) : `PRIVACY_CONTROLLER` (T44), `PRIVACY_SMS`, `PRIVACY_EMAIL`, et
`SMS_PROVIDER` (en `console`, les codes « mot de passe oublié » ne partent pas : ils sont
seulement écrits dans les journaux).

## Étape 2 — Créer la base PostgreSQL

Dokploy → **Projects → Create Project** `geststock`, puis dans l'environnement `production` :
**Create Service → Database → PostgreSQL**.

| Champ | Valeur |
|---|---|
| Name | `geststock-postgres` |
| App Name | `geststock-postgres` (effacer le suffixe aléatoire proposé) |
| Database Name / User / Password | ceux de `db.env` |
| Docker Image | `postgres:16` |
| External Port | **vide** (la base n'est jamais exposée) |

**Deploy**, puis vérifier dans l'onglet de la base que **Internal Host** vaut `geststock-postgres`.
S'il est différent, corriger l'hôte dans `DATABASE_URL` de `api.env`.

## Étape 3 — Sauvegardes vers Backblaze B2 (RPO 1 h)

1. Backblaze → **Buckets → Create** : `geststock-sauvegardes-<suffixe>`, **privé**, région **EU
   Central**, chiffrement côté serveur **activé**. **Lifecycle Settings : Keep only the last
   version** (sinon les fichiers supprimés restent facturés).
2. **Application Keys → Add** : accès au seul bucket ci-dessus, lecture et écriture.
3. Dokploy → **Settings → S3 Destinations → Add** : fournisseur Backblaze, Access Key = keyID,
   Secret Key = applicationKey, bucket, région `eu-central-003`, endpoint
   `https://s3.eu-central-003.backblazeb2.com` (copier la valeur exacte affichée par Backblaze).
   **Test** puis enregistrer.
4. `geststock-postgres` → **Backups → Create Backup** :

| Champ | Valeur | Pourquoi |
|---|---|---|
| Database | `geststock` | |
| Schedule | `0 * * * *` | Une sauvegarde par heure : au pire 1 h de données perdues |
| Prefix | `postgres/` | |
| Keep the latest | `720` | 30 jours × 24, égal à `BACKUP_RETENTION_DAYS=30` |
| Chiffrement (si proposé) | activé, phrase dans le gestionnaire | Fichiers illisibles sans elle |

5. **Run Manual Backup** une fois et vérifier le fichier dans le bucket.

Le test de restauration complet (RTO 4 h) fait partie de la phase 5.

## Étape 4 — Créer l'application API

1. Dokploy → **Settings → Git → GitHub** : connecter le dépôt `ouattarakalo4-source/GestStock`
   (application GitHub limitée à ce dépôt).
2. Dans le projet : **Create Service → Application** `geststock-api`.
3. **General** :

| Champ | Valeur |
|---|---|
| Provider | GitHub, dépôt `GestStock`, branche `main` |
| Build Type | Dockerfile |
| Docker File | `backend/Dockerfile` |
| Docker Context Path | `backend` |
| Auto Deploy | **désactivé** au début : on déploie en cliquant, après les tests |

4. **Environment** : coller tout `api.env` → **Save**.
5. **Domains → Add Domain** :

| Champ | Valeur |
|---|---|
| Host | `api.geststock.com` |
| Path | `/` |
| Container Port | `8000` |
| HTTPS | activé |
| Certificate Provider | **None** (certificat d'origine importé en phase 3) |

6. **Advanced → Resources** (conseillé) : mémoire limitée à 1 Go (3 processus de l'API,
   `WEB_CONCURRENCY=3` dans `api.env`).
7. **Deploy**. Dans **Logs**, on doit voir les migrations Alembic puis `Uvicorn running`.

## Étape 5 — Contrôler depuis Internet

Depuis le PC :

```bash
bash infrastructure/scripts/verifier-production.sh --domaine geststock.com --ip <IP du VPS>
```

Tous les contrôles doivent réussir : `/health` par Cloudflare, redirection HTTPS, TLS 1.1 refusé,
en-têtes de sécurité (dont HSTS), `/docs` et `/openapi.json` en 404, corps de 3 Mo refusé (413),
route protégée en 401, et le serveur **injoignable en direct** (HTTPS, HTTP et port 3000).
Une fois, depuis un autre réseau que celui de la boutique, ajouter `--avec-limite` pour voir la
limitation Cloudflare répondre 429.

## Étape 6 — Régler Argon2id sur le vrai serveur

Dokploy → `geststock-api` → **Docker Terminal**, puis :

```bash
python -c "import time; from argon2 import PasswordHasher as P; h=P(memory_cost=65536, time_cost=3, parallelism=1); t=time.perf_counter(); h.hash('mesure-du-serveur'); print(round((time.perf_counter()-t)*1000), 'ms')"
```

Viser 250 à 500 ms. Ajuster `memory_cost` et `time_cost`, reporter les valeurs dans
`ARGON2_MEMORY_KIB` et `ARGON2_TIME_COST` (Environment), puis **Deploy**. Les mots de passe
existants sont re-hachés automatiquement à la connexion suivante.

## Étape 7 — Application mobile de production

1. Dans `mobile/eas.json`, profil `production` : `EXPO_PUBLIC_API_URL` =
   `https://api.geststock.com` (remplace `https://api.geststock.example`).
2. `eas build --platform android --profile production`.
3. Installer, créer le compte propriétaire de démonstration, puis noter l'identifiant de son
   organisation dans `PLATFORM_STATS_EXCLUDE_ORG_IDS` (Environment → Deploy), pour que la
   démonstration ne compte pas dans les statistiques.

## Test de charge avant l'ouverture

Base encore vide de vraies boutiques, depuis le PC :

```bash
locust -f tests/charge/locustfile.py --host https://api.geststock.com
```

Monter jusqu'à 100 boutiques simulées (http://localhost:8089). Sans échec et avec 95 % des
réponses sous 1 s, c'est bon. Ensuite, **remettre la base à zéro** (elle contient les comptes de
test) : supprimer et recréer `geststock-postgres` dans Dokploy, puis **Deploy** de l'API. La
limitation Cloudflare sur `/api/v1/auth/` freinera les inscriptions simulées : la désactiver
le temps du test, puis la remettre (`configurer-cloudflare.sh --appliquer`).

## Mettre à jour l'API

1. Les tests passent en local (`pytest`), le commit est sur `main`.
2. Si la mise à jour contient une migration : **Run Manual Backup** sur la base d'abord.
3. `geststock-api` → **Deploy**. Swarm ne bascule sur la nouvelle version qu'une fois `/health`
   au vert.
4. `verifier-production.sh` de nouveau.

En cas de problème : `git revert` du commit fautif, push, **Deploy**. Une migration déjà appliquée
qui ne se défait pas proprement se corrige en restaurant la sauvegarde prise juste avant (point 2).

Plus tard, Auto Deploy pourra être activé sur `main` avec *Watch Paths* `backend/**`. Il faudra
alors exempter le chemin du webhook (`/api/deploy/*`) de Cloudflare Access.

## Monter HSTS

`HSTS_MAX_AGE=300` au lancement. Après deux semaines sans incident HTTPS : `31536000` (un an),
**Deploy**. Une valeur longue rend le domaine inaccessible en HTTP pendant toute sa durée : ne pas
la poser avant d'être sûr du HTTPS.

## Dépannage

| Symptôme | Cause probable | Que faire |
|---|---|---|
| L'application ne démarre pas, `JWT_SECRET doit être une clé unique` | Secret absent ou d'exemple | Coller `api.env` complet dans Environment |
| `could not translate host name "geststock-postgres"` | App Name de la base différent | Corriger l'hôte de `DATABASE_URL` (étape 2) |
| 526 sur `api.` | Domaine en Let's Encrypt au lieu de None, ou certificat absent | Étape 4 de la phase 3 |
| Le conteneur redémarre en boucle | Migration en échec | Logs du déploiement ; ne rien supprimer, restaurer si besoin |
| Toutes les connexions bloquées (429) par l'API | Beaucoup d'échecs depuis une même IP d'opérateur | Attendre 15 min ; si cela se répète, relever `LOGIN_IP_MAX_FAILURES` |
