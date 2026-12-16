<p align="center"><img src="mobile/assets/logo.png" width="160" alt="GestStock"></p>

# GestStock

Application mobile de gestion de stock, de caisse et de boutiques pour les commerçants ivoiriens. **Fonctionne sans Internet**, synchronise automatiquement, Android et iOS, gratuite au lancement.

- Ventes anonymes : aucune donnée acheteur.
- Aucun encaissement : statut de règlement déclaratif (Payée / Non payée).
- Montants en FCFA (XOF).

## Structure du dépôt

```
GestStock/
├── backend/            API FastAPI + PostgreSQL (SQLAlchemy, Alembic, JWT)
│   ├── app/
│   │   ├── api/        Routes : auth, stores, data, sync, reports
│   │   ├── core/       Config, base de données, sécurité, permissions
│   │   ├── services/   Logique métier : synchronisation, stock, forfaits
│   │   ├── models.py   Modèle de données
│   │   └── schemas.py  Schémas Pydantic (API + opérations de synchro)
│   ├── alembic/        Migrations
│   └── tests/          Tests des critères MVP
├── mobile/             Application React Native / Expo SDK 58
│   ├── src/app/        Écrans (Expo Router)
│   ├── src/db/         SQLite : schéma local, dépôt, file outbox
│   ├── src/sync/       SyncEngine
│   ├── src/api/        Client HTTP + jetons SecureStore
│   ├── src/components/ Composants réutilisables
│   └── src/theme.ts    Identité visuelle bleu nuit
├── docs/               Dossier de conception
├── design/             Maquettes : v3 bleu nuit + émeraude retenue, export SVG pour Figma
└── docker-compose.yml  PostgreSQL + API
```

## Démarrage rapide

Prérequis : **Docker**, ou bien **Python 3.11 ou plus récent** (FastAPI ne fonctionne pas en 3.10) avec PostgreSQL 16 ; **Node.js 20+** pour le mobile.

### 1. Backend

Avec Docker :

```bash
docker compose up --build
# API : http://localhost:8000  ·  Documentation : http://localhost:8000/docs
```

La base Docker est exposée sur le port **5433** du PC (pour ne pas gêner un PostgreSQL déjà installé sur 5432). Si un autre projet occupe déjà ces ports, les changer dans un fichier `.env` à la racine (ignoré par Git), par exemple `DB_PORT=5434` et `API_PORT=8001` ; l'appli mobile pointe alors sur `http://<IP du PC>:8001`.

Sans Docker (PostgreSQL installé localement) :

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env          # adapter DATABASE_URL et JWT_SECRET
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0
pytest                        # 192 tests
```

### Mot de passe oublié (code par SMS ou e-mail)

En développement, aucun fournisseur n'est nécessaire : le code à 6 chiffres est écrit dans les journaux du serveur.

```bash
docker compose logs -f api      # repérer la ligne « [SMS console] » ou « [E-MAIL console] »
```

Pour de vrais envois : renseigner `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` (e-mail) et brancher un
fournisseur SMS dans `backend/app/services/notify.py` (voir `.env.example`). Changer de mot de passe ferme
toutes les sessions ouvertes ; un téléphone qui avait des opérations non envoyées les garde jusqu'à la reconnexion
avec le même compte.

### 2. Mobile

```bash
cd mobile
npm install
# Adresse de l'API vue depuis le téléphone :
#   émulateur Android : http://10.0.2.2:8000 (par défaut)
#   téléphone réel    : http://<IP-du-PC>:8000
echo EXPO_PUBLIC_API_URL=http://192.168.1.10:8000 > .env
# Windows PowerShell : `echo` écrit en UTF-16 et Expo ignore le fichier. Utiliser :
#   Set-Content .env "EXPO_PUBLIC_API_URL=http://192.168.1.10:8000" -Encoding ascii
npx expo start
```

Aucun compte n'existe au départ : sur l'écran de connexion, touchez **Créer un compte** (le serveur doit être joignable).

Le scanner utilise la caméra : tester sur un **development build** (`npx expo run:android` / `run:ios` ou EAS) plutôt que dans Expo Go si un module natif manque.


### 3. APK Android de test (sans Expo Go)

Le profil `preview` d'`eas.json` produit un APK installable directement (« GestStock (test) », à côté de l'app
de production). Il parle au serveur local en HTTP, à l'adresse `EXPO_PUBLIC_API_URL` d'`eas.json`.
Si l'IP du PC change, inutile de reconstruire : sur l'écran d'accueil, de connexion ou d'inscription,
toucher « Serveur de test : … Modifier », saisir l'IPv4 donnée par `ipconfig`, tester puis enregistrer.
Ce réglage n'existe que dans l'APK de test et en développement, jamais dans la version publiée.

```bash
cd mobile
npx eas-cli@latest login                      # même compte qu'Expo Go
npx eas-cli@latest build -p android --profile preview
# À la fin : un lien et un QR code pour télécharger l'APK sur le téléphone Android
```

Sur iPhone, continuer avec Expo Go : un build iOS installable demande un compte Apple Developer (payant).

## Documentation

| Document | Contenu |
|---|---|
| [docs/01-architecture.md](docs/01-architecture.md) | Architecture, offline-first, calcul du stock, permissions, sécurité |
| [docs/02-modele-donnees.md](docs/02-modele-donnees.md) | Diagramme entité-association, règles, base locale |
| [docs/03-synchronisation.md](docs/03-synchronisation.md) | Protocole push / pull, idempotence, conflits |
| [docs/04-api.md](docs/04-api.md) | Routes de l'API |
| [docs/05-parcours-utilisateurs.md](docs/05-parcours-utilisateurs.md) | Navigation, caisse, cycle de vie d'une vente |
| [docs/06-tests-et-recette.md](docs/06-tests-et-recette.md) | Correspondance tests ↔ critères MVP, plan de recette |
| [docs/07-donnees-personnelles.md](docs/07-donnees-personnelles.md) | Données personnelles, conservation, export et suppression de compte |
| [docs/08-publication-stores.md](docs/08-publication-stores.md) | Compte Google Play, test fermé, étapes de publication |
| [infrastructure/](infrastructure/README.md) | Infrastructure : architecture, décisions, coûts, préparation du VPS (Ansible) |
| [design/README.md](design/README.md) | Maquettes v3 retenues, système de design, export Figma |
| [docs/09-prochaines-etapes.md](docs/09-prochaines-etapes.md) | Prochaines étapes, décisions en attente, actions de Koffi |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Conventions Git et de code de l'équipe |

## État du MVP

| Fait | À faire |
|---|---|
| Auth JWT, multi-boutiques, forfaits configurables, rôles | Mise en ligne du serveur (VPS, HTTPS, sauvegardes) |
| Produits, catégories, scan code-barres (aussi en continu), unicité SKU / code-barres | Fournisseur SMS et e-mail d'envoi des codes |
| Stock par mouvements, inventaire, alertes | Formalités ARTCI, relecture juridique de la politique |
| Caisse hors ligne, saisie rapide de quantité, règlements, annulation avec restauration | Tests sur appareils réels et avec des commerçants |
| Synchronisation idempotente, conflits, ventes simultanées | Publication Play Store / App Store |
| Tableau de bord local, rapports semaine / mois, export PDF / Excel, journal d'audit | |
| Maquette v3 intégrée dans l'app, page d'accueil avant connexion, icônes et écran de démarrage | |
| Mot de passe oublié par code SMS ou e-mail | |
| Équipe : ajout, rôles, désactivation (propriétaire) | |
| Limitation des tentatives de connexion, journaux applicatifs | |
| Mon compte : correction, export, suppression, effacement automatique | |
| APK Android de test (EAS) | |
| Statistiques anonymes : ventes, montants et classement des produits toutes boutiques, compteurs d'utilisation désactivables | |
| Infrastructure : architecture validée, préparation du VPS prête (Ansible) | |
