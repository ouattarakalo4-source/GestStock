# 4. API REST

Base : `/api/v1`. Documentation interactive générée automatiquement : `http://localhost:8000/docs` (Swagger) et `/redoc`.
Authentification : en-tête `Authorization: Bearer <access_token>`.

## Authentification

| Méthode | Route | Description |
|---|---|---|
| POST | `/auth/register` | Crée l'organisation, le compte propriétaire et la première boutique (forfait par défaut). E-mail **ou** téléphone. |
| POST | `/auth/login` | `identifier` (e-mail ou téléphone, format libre) + `password` → jetons |
| POST | `/auth/refresh` | Nouveau couple de jetons à partir du jeton de rafraîchissement |
| GET | `/auth/me` | Profil, organisation, forfait, boutiques avec rôle, table des permissions |

## Boutiques et membres

| Méthode | Route | Permission | Description |
|---|---|---|---|
| POST | `/stores` | propriétaire | Crée une boutique (402 si limite du forfait atteinte) |
| PATCH | `/stores/{id}` | store.manage | Modifie nom, adresse, activité |
| GET | `/stores/{id}/members` | members.manage | Liste des utilisateurs de la boutique |
| POST | `/stores/{id}/members` | members.manage | Crée un compte Gérant ou Vendeur (402 si limite atteinte : seuls les comptes actifs comptent) |
| PATCH | `/stores/{id}/members/{user_id}` | members.manage | `role` (MANAGER / CASHIER) et/ou `is_active`. Désactiver coupe toutes les sessions du compte et bloque la connexion (403 explicite si le mot de passe est bon) ; l'historique est conservé. Réactiver : 402 si la limite est atteinte. Propriétaire non modifiable, pas de modification de soi-même (403). Journalisé (`member.role_change`, `member.deactivate`, `member.reactivate`). |


### Sécurité de la connexion

- `POST /auth/login` : après 5 échecs pour un même identifiant (même inexistant) ou 20 échecs depuis une même adresse IP en 15 minutes, réponse **429** avec l'en-tête `Retry-After` (secondes). Pendant le blocage, même le bon mot de passe est refusé ; une connexion réussie remet le compteur de l'identifiant à zéro. Temps de réponse identique que le compte existe ou non.
- Les tentatives sont stockées sans l'identifiant en clair (empreinte HMAC) et purgées après 24 h.
- Chaque réponse porte `X-Request-ID` ; une erreur 500 renvoie `{"detail", "request_id"}` sans détail interne. Journaux : une ligne par requête (méthode, chemin, statut, durée), événements `auth.login.failed` / `auth.login.locked`, jamais de corps, mot de passe ni jeton.

## Mon compte (T28)

Voir [07-donnees-personnelles.md](07-donnees-personnelles.md).

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/legal/retention` | Public : durées de conservation et version de la politique |
| POST | `/usage` | Compteurs anonymes d'utilisation de l'app `{platform, app_version, days: {"AAAA-MM-JJ": {nom: n}}}` → 204. Connexion exigée, utilisateur non enregistré ; entrées invalides ignorées |
| GET | `/platform/stats?period=day\|week\|month&date=&format=json\|text&tri=quantite\|montant` | Exploitant : totaux anonymes de toutes les boutiques et classement des produits (vendus dans au moins 3 boutiques). En-tête `X-Platform-Token` ; 404 sans jeton valide ou si `PLATFORM_STATS_TOKEN` est vide |
| PATCH | `/account` | Changer son nom |
| POST | `/account/contact` | Code à 6 chiffres envoyé au nouveau téléphone / e-mail (202 ; 409 si déjà utilisé ; 429 si trop de demandes) |
| POST | `/account/contact/confirm` | Applique le changement avec le code |
| POST | `/account/password` | Mot de passe actuel + nouveau ; renvoie de nouveaux jetons, les autres appareils sont déconnectés |
| POST | `/account/policy` | Accepter la version en vigueur de la politique (409 si ce n'est pas elle) |
| GET | `/account/export` | Export JSON versionné de ses données (propriétaire : toute l'organisation) |
| POST | `/account/delete` | Employé : effacement immédiat. Propriétaire : `confirm_name` = nom de l'organisation, effacement après le délai de grâce |
| POST | `/account/delete/cancel` | Propriétaire : annule la suppression programmée (204) |

`/auth/me` renvoie aussi `is_owner` et `privacy` (`policy_version`, `accepted_policy_version`, `deletion_scheduled_for`).
Pendant une suppression programmée, toutes les autres routes répondent **423** ; la connexion des employés est refusée (403).

## Lecture des données

| Méthode | Route | Filtres |
|---|---|---|
| GET | `/stores/{id}/products` | `q`, `barcode`, `include_archived` |
| GET | `/stores/{id}/products/{pid}/movements` | — |
| GET | `/stores/{id}/sales` | `payment_status`, `from`, `to`, `limit` |
| GET | `/stores/{id}/sales/{sid}` | — |
| GET | `/stores/{id}/sales/{sid}/payment-history` | — |
| GET | `/stores/{id}/reports/summary` | `from`, `to` (7 derniers jours par défaut) — reports.read |
| GET | `/stores/{id}/reports/top-products` | `period` (`month` ou `year`), `year`, `month`, `limit` — classement par quantité, part du CA, évolution par rapport à la période précédente. Ventes annulées exclues — reports.read |

## Rapports de période et journal (T24, T25)

| Méthode | Route | Permission | Rôle |
|---|---|---|---|
| GET | `/stores/{id}/reports/period?period=week\|month&date=AAAA-MM-JJ` | reports.read | Semaine (lundi → dimanche) ou mois contenant `date` : CA, encaissé, impayé, panier moyen, annulations, comparaison avec la période précédente, jours, moyens de paiement, vendeurs, top 10 produits, mouvements de stock, état du stock |
| GET | `/stores/{id}/reports/period/export?…&format=pdf\|xlsx` | reports.read + offre avec `features.export` (sinon 402) | Même rapport en PDF (A4) ou Excel (7 feuilles, dont le détail des ventes) |
| GET | `/stores/{id}/audit?category=ventes\|stock\|equipe\|compte&before=…&limit=…` | audit.read (propriétaire) | Journal lisible (libellé, détail, auteur), pagination par `next_before` |

## Synchronisation (toutes les écritures métier)

| Méthode | Route | Description |
|---|---|---|
| POST | `/sync/push` | Lot d'opérations idempotentes (voir [03-synchronisation.md](03-synchronisation.md)) |
| GET | `/stores/{id}/sync/pull?since=N` | Changements depuis le curseur |

> Choix d'architecture : produits, stock et ventes s'écrivent **uniquement** via `/sync/push`, en ligne comme hors ligne. Une seule logique métier, testée une fois.

## Codes de retour

| Code | Signification |
|---|---|
| 401 | Jeton absent, invalide ou expiré (le mobile rafraîchit automatiquement) |
| 402 | Limite du forfait atteinte (aucun paiement n'est proposé au lancement) |
| 403 | Rôle insuffisant |
| 404 | Ressource inexistante **ou** boutique non autorisée |
| 409 | Identifiant de compte déjà utilisé |
| 422 | Données invalides |
| 423 | Organisation en cours de suppression (seuls `/auth/me` et `/account/*` restent ouverts) |
| 429 | Trop de tentatives (connexion, codes) : voir `Retry-After` |


## Règles des nouveaux mots de passe

`/auth/register`, `/auth/password/reset`, `/account/password` et `/stores/{id}/members` refusent un mot de
passe qui ne respecte pas les exigences minimales (voir docs/01-architecture.md, Sécurité) :
- **422** (`detail` : liste pydantic) pour la longueur, un mot de passe courant ou trop prévisible ;
- **422** (`detail` : texte) quand il contient une information personnelle, ou qu'il est identique à l'actuel ;
- **400** sur `/auth/password/reset` pour une information personnelle (le code reste valable).
Les messages sont en français et ne reprennent jamais le mot de passe.


## Limites et refus (T41)

| Cas | Réponse |
|---|---|
| Corps de requête de plus de 2 Mo | **413** |
| Caractère NUL (`\u0000`) dans le corps, le chemin ou les paramètres | **400** |
| Plus de 500 opérations par envoi de synchronisation, ou plus de 500 lignes par vente | **422** |
| Quantité hors de ±1 000 000, montant hors de 0 à 10 milliards FCFA | opération **REJECTED** (422 hors synchro) |
| Boutique d'une autre entreprise, ou identifiant (vente, produit, membre) d'une autre boutique | **404** (l'existence n'est pas révélée) ; en synchro : **REJECTED** |
| Jeton sans `exp`, `iat`, `sub` ou `type`, expiré, mal signé, d'un autre type ou d'une ancienne session | **401** |
