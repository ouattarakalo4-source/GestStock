# 2. Modèle de données

Schéma complet : [`schema-postgresql.sql`](schema-postgresql.sql) (généré depuis la migration Alembic). Modèles : `backend/app/models.py`.

## 2.1 Diagramme entité-association (serveur)

```mermaid
erDiagram
  SUBSCRIPTION_PLAN ||--o{ ORGANIZATION : "forfait"
  ORGANIZATION ||--o{ STORE : possède
  ORGANIZATION ||--o{ USER : emploie
  USER ||--o{ STORE_MEMBERSHIP : "a accès"
  STORE ||--o{ STORE_MEMBERSHIP : autorise
  STORE ||--o{ CATEGORY : contient
  STORE ||--o{ PRODUCT : contient
  CATEGORY |o--o{ PRODUCT : classe
  PRODUCT ||--o{ STOCK_MOVEMENT : "journal"
  STORE ||--o{ SALE : enregistre
  SALE ||--|{ SALE_ITEM : contient
  PRODUCT ||--o{ SALE_ITEM : "vendu dans"
  SALE ||--o{ STOCK_MOVEMENT : génère
  SALE ||--o{ PAYMENT_STATUS_HISTORY : trace
  STORE ||--o{ SYNC_OPERATION : reçoit
  ORGANIZATION ||--o{ AUDIT_LOG : trace

  SUBSCRIPTION_PLAN {
    uuid id PK
    string code UK
    int max_stores
    int max_users_per_store
    json features
    bool is_default
  }
  ORGANIZATION {
    uuid id PK
    string name
    uuid plan_id FK
  }
  USER {
    uuid id PK
    uuid organization_id FK
    string email UK
    string phone UK
    string display_name
    string password_hash
    bool is_active
  }
  STORE {
    uuid id PK
    uuid organization_id FK
    string name
    string address
    string activity_category
    bigint sync_counter
  }
  STORE_MEMBERSHIP {
    uuid id PK
    uuid user_id FK
    uuid store_id FK
    enum role
  }
  CATEGORY {
    uuid id PK
    uuid store_id FK
    string name
    int version
    bigint server_seq
  }
  PRODUCT {
    uuid id PK
    uuid store_id FK
    string sku
    string barcode
    bigint purchase_price
    bigint sale_price
    int alert_threshold
    int quantity
    int version
    bigint server_seq
  }
  STOCK_MOVEMENT {
    uuid id PK
    uuid product_id FK
    enum type
    int quantity
    uuid sale_id FK
    datetime occurred_at
    bigint server_seq
  }
  SALE {
    uuid id PK
    uuid store_id FK
    string reference
    enum status
    enum payment_status
    enum payment_method
    bigint total_amount
    datetime occurred_at
    bigint server_seq
  }
  SALE_ITEM {
    uuid id PK
    uuid sale_id FK
    uuid product_id FK
    string product_name
    bigint unit_price
    int quantity
    bigint line_total
  }
  PAYMENT_STATUS_HISTORY {
    uuid id PK
    uuid sale_id FK
    enum from_status
    enum to_status
    uuid user_id FK
    datetime changed_at
  }
  SYNC_OPERATION {
    uuid id PK "op_id client"
    uuid store_id FK
    string op_type
    json payload
    enum status
    json result
  }
  AUDIT_LOG {
    uuid id PK
    uuid organization_id FK
    uuid store_id FK
    string action
    string entity
    json data
  }
```

## 2.2 Règles de conception

| Règle | Mise en œuvre |
|---|---|
| Aucune donnée acheteur | Aucune table `customer`. Une vente ne référence qu'un vendeur (`user_id`) et une boutique. |
| Montants en FCFA | `BIGINT` entier : le XOF n'a pas de centimes, pas d'erreurs d'arrondi. |
| Prix figé à la vente | `sale_items.unit_price` et `product_name` sont copiés au moment de la vente. |
| Stock traçable | `stock_movements` est en ajout seul. Types : `INITIAL`, `IN`, `OUT`, `ADJUSTMENT`, `SALE`, `SALE_CANCEL`. |
| Annulation sans suppression | `sales.status = CANCELLED` + mouvements `SALE_CANCEL` ; la vente reste consultable. |
| Paiement déclaratif | `payment_status` UNPAID/PAID, `payment_method` informatif (Espèces, Wave, Orange Money, MTN MoMo, Moov Money, Virement, Autre). Pas de paiement partiel. |
| Identifiants générés par l'appareil | `products`, `categories`, `sales`, `sale_items`, `stock_movements` ont un UUID créé hors ligne. |
| Unicité par boutique | `(store_id, sku)`, `(store_id, barcode)`, `(store_id, reference)`, `(store_id, category.name)`. |
| Détection des conflits | `version` incrémentée à chaque modification de produit / catégorie / vente. |
| Pull incrémental | `server_seq` = valeur de `stores.sync_counter` au moment de l'écriture (compteur verrouillé par ligne). |

## 2.3 Base locale SQLite (mobile)

Définie dans `mobile/src/db/database.ts` (migrations versionnées par `PRAGMA user_version`).

| Table | Contenu | Colonnes propres au mobile |
|---|---|---|
| `kv` | Profil en cache, boutique courante, curseurs de pull, identifiant d'appareil, compteur de références | — |
| `categories` | Catégories des boutiques autorisées | `sync_status` |
| `products` | Catalogue | `server_quantity` (dernier stock confirmé), `sync_status` |
| `stock_movements` | Mouvements locaux et synchronisés | `sync_status` |
| `sales`, `sale_items` | Ventes et lignes | `sync_status`, `warning` |
| `outbox` | File d'opérations à envoyer | `status`, `retryable`, `attempts`, `last_error`, `server_entity`, `next_attempt_at` |

Les jetons d'authentification sont **exclusivement** dans SecureStore.

## 2.4 Référence de vente

Générée hors ligne : `V{AAMMJJ}-{4 caractères de l'appareil}-{compteur du jour}`, ex. `V261206-A3F9-014`. Unique par appareil ; si une collision survient malgré tout côté serveur, la référence est suffixée et l'appareil en est informé (`REFERENCE_RENAMED`).
