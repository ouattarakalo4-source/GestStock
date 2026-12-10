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
