# 1. Architecture technique

## 1.1 Vue d'ensemble

```mermaid
flowchart LR
  subgraph Mobile["Application mobile (React Native / Expo)"]
    UI["Écrans Expo Router<br/>Accueil · Caisse · Produits · Ventes · Plus"]
    Repo["Dépôt local<br/>src/db/repo.ts"]
    SQLite[("SQLite<br/>données + file outbox")]
    Sync["SyncEngine<br/>src/sync/SyncEngine.ts"]
    Secure[("SecureStore<br/>jetons JWT")]
    Cam["Scanner<br/>expo-camera"]
    UI --> Repo --> SQLite
    UI --> Cam
    Sync --> SQLite
    Sync --> Secure
  end
  subgraph Serveur["Backend (Docker)"]
    API["FastAPI<br/>/api/v1"]
    Svc["Services<br/>sync · stock · forfaits"]
    PG[("PostgreSQL")]
    API --> Svc --> PG
  end
  Sync -- "HTTPS · POST /sync/push<br/>GET /stores/{id}/sync/pull" --> API
  UI -- "HTTPS · auth, boutiques" --> API
```

| Couche | Technologie | Rôle |
|---|---|---|
| Mobile | React Native 0.88, Expo SDK 58, TypeScript | Interfaces Android / iOS |
| Navigation | Expo Router (`src/app/`) | Routage par fichiers, écrans protégés |
| État | Zustand | Session, boutique courante, état de synchro |
| Lecture des données | TanStack Query | Cache des lectures SQLite, rafraîchissement automatique |
| Base locale | expo-sqlite | Source de vérité de l'interface, fonctionne hors ligne |
| Stockage sécurisé | expo-secure-store | Jetons d'accès et de rafraîchissement |
| Scanner | expo-camera | EAN-13, EAN-8, UPC-A, UPC-E, Code 128 |
| API | FastAPI, Pydantic | Validation, permissions, logique métier |
| ORM / migrations | SQLAlchemy 2, Alembic | Modèle de données, évolutions de schéma |
| Base serveur | PostgreSQL 16 | Données centralisées et historiques |
| Authentification | JWT (accès 30 min, rafraîchissement 30 j), Argon2id | Sessions mobiles |
| Déploiement | Docker Compose, Expo EAS | Serveur et builds mobiles |

## 1.2 Principe offline-first

1. **Toute action écrit d'abord dans SQLite**, dans une transaction exclusive qui contient aussi l'opération à envoyer (`outbox`). Une vente, ses lignes, ses mouvements de stock et l'opération `sale.create` sont enregistrés ensemble ou pas du tout.
2. L'interface lit **uniquement** SQLite. Elle ne dépend jamais du réseau pour afficher ou enregistrer.
3. Le **SyncEngine** vide la file `outbox` vers `POST /sync/push`, puis récupère les changements du serveur par `GET /stores/{id}/sync/pull`.
4. Le serveur applique chaque opération **une seule fois** (registre `sync_operations` indexé par `op_id`).

Ce qui exige Internet : création de compte, première connexion, création d'une boutique, ajout d'un employé (contrôles de forfait côté serveur).

## 1.3 Calcul du stock

Le stock n'est jamais une valeur qu'on modifie : c'est la **somme des mouvements** (`stock_movements`).

- Serveur : `products.quantity` est un cache mis à jour par un incrément SQL atomique à chaque mouvement (résiste aux ventes simultanées).
- Mobile :

```
stock affiché = products.server_quantity
              + Σ mouvements locaux dont sync_status ≠ 'SYNCED'
```

Quand une opération est confirmée, ses mouvements passent à `SYNCED` **dans la même transaction** que la mise à jour de `server_quantity` renvoyée par le serveur : le stock affiché ne « saute » jamais.

Une erreur se corrige par un mouvement `ADJUSTMENT` (inventaire), jamais en modifiant un ancien mouvement.

## 1.4 Multi-boutiques et forfaits

- `Organization` (le commerce) possède des `Store` ; un `User` accède à une boutique via `StoreMembership` (rôle `OWNER`, `MANAGER` ou `CASHIER`).
- Toutes les requêtes passent par `get_store_access` : une boutique non autorisée renvoie **404** (on ne révèle pas son existence).
- Les limites (`max_stores`, `max_users_per_store`, `features`) sont stockées dans `subscription_plans`, **jamais codées dans les écrans**. Le forfait gratuit autorise 1 boutique et 2 utilisateurs ; les valeurs se changent en base sans redéploiement.
- Aucun encaissement ni abonnement payant n'est actif : un dépassement renvoie `402` avec un message explicatif.

## 1.5 Permissions

| Permission | Propriétaire | Gérant | Vendeur |
|---|:-:|:-:|:-:|
| Consulter la boutique | ✓ | ✓ | ✓ |
| Créer une vente, marquer payée | ✓ | ✓ | ✓ |
| Créer / modifier un produit | ✓ | ✓ | |
| Mouvements de stock | ✓ | ✓ | |
| Annuler une vente | ✓ | ✓ | |
| Rapports | ✓ | ✓ | |
| Gérer la boutique et les membres | ✓ | | |

Source unique : `backend/app/core/deps.py` (`PERMISSIONS`), renvoyée au mobile par `/auth/me` pour adapter l'interface. Le serveur reste l'autorité.

## 1.6 Sécurité et conformité

- Mots de passe hachés avec **Argon2id** (recommandation OWASP : 19 Mio, 2 passes, 1 fil ; réglable par
  `ARGON2_MEMORY_KIB`, `ARGON2_TIME_COST`, `ARGON2_PARALLELISM`), 8 à 128 caractères. Les empreintes
  bcrypt des comptes créés avant le 11/12/2026 restent vérifiées et sont remplacées par une empreinte
  Argon2id à la première connexion réussie ; relever les réglages recalcule de même chaque compte à sa
  connexion suivante. Jetons signés (HS256, secret dans `JWT_SECRET`).
- **Création de mot de passe** (inscription, Mon compte, mot de passe oublié, membre de l'équipe) : jauge
  de sécurité en 5 niveaux calculée sur le téléphone, critères en direct, générateur sûr, confirmation.
  Même règle côté serveur (`app/services/password_policy.py` ↔ `mobile/src/lib/passwordStrength.ts`),
  qui refuse un mot de passe insuffisant : 12 à 128 caractères, pas un mot de passe courant (≈ 12 900
  bases : SecLists MIT, Richelieu CC BY 4.0, mots ivoiriens et de GestStock), aucune information
  personnelle (nom, e-mail, téléphone, entreprise, boutiques), 3 types de caractères **ou** 16 caractères
  et plus, niveau « Moyen » au moins. Aucun service extérieur n'est interrogé. Les mots de passe des
  comptes existants restent valables ; la règle s'applique au prochain changement.
  Parité vérifiée par `shared/password-vectors.json` (`pytest` côté serveur, `npm run test:password`
  côté app). Liste régénérée par `scripts/build-common-passwords.py`.
- Les réponses 422 ne renvoient jamais la valeur reçue ; aucun mot de passe dans les journaux (testé).
  La version publiée de l'app refuse toute adresse de serveur qui n'est pas en `https://`.
- En-têtes de sécurité sur chaque réponse : `X-Content-Type-Options: nosniff`, `Referrer-Policy:
  no-referrer`, `X-Frame-Options: DENY` + `Content-Security-Policy: default-src 'none'; frame-ancestors
  'none'` (sauf pages d'aide /docs), `Cache-Control: no-store` sur l'authentification et le compte, HSTS
  réglable (`HSTS_MAX_AGE`, envoyé seulement en HTTPS ; 300 s au lancement puis 1 an).
- **Tests de sécurité automatiques (T41, `tests/test_t41_security.py`)** : chaque route d'une boutique
  appelée par une autre entreprise (liste lue dans le schéma OpenAPI : toute nouvelle route est testée),
  identifiants croisés, attaques par la synchronisation, droits du caissier ; jetons falsifiés, expirés,
  sans signature, volés puis révoqués, compte désactivé ; entrées malformées sur toutes les routes (JSON
  cassé ou très imbriqué, chaînes piégées, injections SQL, caractère NUL, nombres géants, corps trop
  gros) : jamais d'erreur 500, jamais de fuite. Le serveur refuse de démarrer en production avec une
  clé `JWT_SECRET` d'exemple ou de moins de 32 caractères, et n'y publie pas sa documentation
  interactive (`/docs`, `/redoc`, `/openapi.json` en 404).
- Image Docker de production : compte sans droits (le code ne peut pas se modifier), contrôle de
  santé sur `/health` avant de recevoir du trafic, plusieurs processus (`WEB_CONCURRENCY`, 3 sur le
  VPS-2) ; l'effacement automatique prend un verrou PostgreSQL pour ne tourner qu'une fois. Test de
  charge : `tests/charge/` (100 boutiques simulées, 0 erreur serveur). Tests sur téléphone :
  `mobile/.maestro/`. Déploiement : `infrastructure/documentation/04-deploiement-geststock.md`.
- Jetons stockés dans SecureStore, jamais dans SQLite.
- HTTPS obligatoire en production : Cloudflare (Full strict, TLS 1.2 minimum) puis Traefik avec un certificat d'origine ; le serveur n'accepte que les connexions venant de Cloudflare.
- Isolation stricte par boutique, validation Pydantic de toutes les entrées.
- `audit_logs` trace création/modification de produit, mouvements, ventes, règlements, annulations, ajout de membres.
- **Aucune donnée acheteur** : pas de table `customers` (vérifié par un test automatique).
- Données collectées sur les comptes : nom d'affichage, e-mail **ou** téléphone, mot de passe. Pas de date de naissance ni d'adresse personnelle.
- À faire avant lancement : politique de confidentialité, durée de conservation des journaux, procédure de suppression / rectification, vérification des formalités ARTCI.
