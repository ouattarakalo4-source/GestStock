# 3. Protocole de synchronisation

Code : `mobile/src/sync/SyncEngine.ts`, `mobile/src/db/repo.ts` (outbox), `backend/app/services/sync.py`.

## 3.1 Cycle

```mermaid
sequenceDiagram
  autonumber
  participant U as Commerçant
  participant App as Écran Caisse
  participant DB as SQLite
  participant SE as SyncEngine
  participant API as FastAPI
  participant PG as PostgreSQL

  U->>App: Valide une vente (hors ligne)
  App->>DB: Transaction : vente + lignes + mouvements SALE + op sale.create (PENDING)
  App-->>U: Vente visible, stock local -5
  Note over SE: Déclencheurs : démarrage, retour au premier plan,<br/>retour du réseau, écriture locale, bouton, toutes les 60 s
  SE->>DB: Prend ≤ 50 opérations (PENDING ou FAILED échue) → SYNCING
  SE->>API: POST /sync/push {device_id, operations[]}
  loop pour chaque opération (SAVEPOINT)
    API->>PG: op_id déjà connu ? → renvoie le résultat mémorisé (duplicate)
    API->>PG: sinon applique + enregistre sync_operations
  end
  API-->>SE: results[] (APPLIED / CONFLICT / REJECTED, stock, warnings)
  SE->>DB: Transaction : mouvements → SYNCED, server_quantity, op supprimée
  SE->>API: GET /stores/{id}/sync/pull?since=curseur
  API-->>SE: catégories, produits, ventes, mouvements modifiés + nouveau curseur
  SE->>DB: Fusion (les entités avec une modification locale en attente ne sont pas écrasées)
```

Un seul cycle s'exécute à la fois ; un déclenchement pendant un cycle relance un tour à la fin.

## 3.2 États d'une opération (outbox)

```mermaid
stateDiagram-v2
  [*] --> PENDING : action locale
  PENDING --> SYNCING : envoi
  SYNCING --> SYNCED : APPLIED (opération retirée de la file)
  SYNCING --> FAILED : réseau / serveur indisponible (retryable)
  FAILED --> SYNCING : délai écoulé (5 s, 10 s, 20 s… max 10 min)
  SYNCING --> FAILED : REJECTED (non retryable, action manuelle)
  SYNCING --> CONFLICT : version serveur différente
  CONFLICT --> PENDING : « Garder ma version » (nouvelle base_version)
  CONFLICT --> [*] : « Garder la version serveur »
  FAILED --> PENDING : « Réessayer »
  SYNCING --> PENDING : application fermée pendant l'envoi (au redémarrage)
```

Une vente refusée ou en échec **reste visible** localement avec un indicateur.

## 3.3 `POST /api/v1/sync/push`

```json
{
  "device_id": "a3f9c2e1b7d4",
  "operations": [
    {
      "op_id": "7c0c…",
      "store_id": "1f2e…",
      "type": "sale.create",
      "payload": { "…": "…" },
      "client_created_at": "2026-12-06T10:15:00Z"
    }
  ]
}
```

Réponse :

```json
{
  "results": [
    {
      "op_id": "7c0c…",
      "status": "APPLIED",
      "duplicate": false,
      "error": null,
      "warnings": ["NEGATIVE_STOCK:9b1d…"],
      "stock": { "9b1d…": -1 },
      "server_version": null,
      "server_entity": null
    }
  ],
  "server_time": "2026-12-06T10:15:02Z"
}
```

### Types d'opérations

| Type | Payload | Permission | Règles |
|---|---|---|---|
| `category.upsert` | `id, name, is_archived, base_version` | product.write | Conflit si `base_version` ≠ version serveur |
| `product.upsert` | `id, name, sku, barcode, category_id, description, purchase_price, sale_price, alert_threshold, is_archived, base_version, initial_quantity, initial_movement_id` | product.write | Création : mouvement `INITIAL`. SKU / code-barres en double → `REJECTED` (`DUPLICATE_SKU`, `DUPLICATE_BARCODE`) avec la fiche existante. Le stock n'est **jamais** modifié par cette opération. |
| `stock.movement` | `id, product_id, type (IN/OUT/ADJUSTMENT), quantity signée, reason, occurred_at` | stock.write | IN > 0, OUT < 0 |
| `sale.create` | `id, reference, occurred_at, payment_status, payment_method, items[{id, product_id, quantity, unit_price, movement_id}]` | sale.create | Total recalculé côté serveur. **Toujours acceptée** même si le stock devient négatif (avertissement `NEGATIVE_STOCK`). |
| `sale.mark_paid` | `sale_id, payment_method, changed_at` | sale.mark_paid | Idempotent ; refusé sur une vente annulée. Ajoute une ligne à `payment_status_history`. |
| `sale.cancel` | `sale_id, reason, cancelled_at, return_movements{sale_item_id: movement_id}` | sale.cancel | Idempotent ; crée un mouvement `SALE_CANCEL` par ligne. |

### Garanties

- **Idempotence** : `op_id` est la clé primaire de `sync_operations`. Une opération rejouée renvoie le résultat mémorisé avec `duplicate: true`. Deux requêtes simultanées avec le même `op_id` : la seconde est annulée par la contrainte d'unicité.
- **Double sécurité** : les ventes et mouvements ont aussi des UUID clients ; une vente déjà présente n'est jamais recréée.
- **Isolation** : chaque opération dans un SAVEPOINT ; un rejet n'annule pas le reste du lot.
- **Les conflits ne sont pas mémorisés** : après résolution, l'appareil renvoie la même opération avec une nouvelle `base_version`.

## 3.4 `GET /api/v1/stores/{store_id}/sync/pull?since=N`

Renvoie les lignes dont `server_seq > N` (catégories, produits avec `quantity` serveur, ventes avec lignes, mouvements), au plus 500 par type, puis `cursor` et `has_more`. L'appareil enregistre le curseur par boutique (`kv: cursor:<store_id>`) et boucle tant que `has_more`.

Le compteur `stores.sync_counter` est incrémenté par `UPDATE … SET sync_counter = sync_counter + 1`, ce qui verrouille la ligne jusqu'au commit : les numéros sont attribués dans l'ordre des commits, aucun changement ne peut être sauté.

## 3.5 Ventes simultanées du dernier article

Deux téléphones hors ligne vendent le dernier article :

1. Les deux ventes sont enregistrées localement (le commerçant a réellement vendu).
2. À la synchronisation, la première passe normalement ; la seconde est **acceptée** et le serveur renvoie `NEGATIVE_STOCK`.
3. La vente concernée affiche « Stock insuffisant détecté à la synchronisation », le produit apparaît en rupture (stock -1) dans les alertes du tableau de bord.
4. Le gérant régularise par un mouvement d'entrée ou d'inventaire.

L'application n'affiche jamais le stock local comme un stock global garanti : la fiche produit indique « Stock disponible (ce téléphone) » et le dernier stock confirmé par le serveur s'il diffère.
