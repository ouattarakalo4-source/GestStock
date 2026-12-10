import * as SQLite from 'expo-sqlite';

/**
 * Base locale SQLite : c'est la source de vérité de l'interface.
 * Toute action utilisateur écrit ici d'abord, puis une opération est placée
 * dans `outbox` ; le SyncEngine l'envoie au serveur dès que possible.
 *
 * Stock affiché = products.server_quantity
 *               + somme des mouvements locaux pas encore confirmés par le serveur.
 */

const MIGRATIONS: string[] = [
  `
  CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY NOT NULL, value TEXT);

  CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY NOT NULL,
    store_id TEXT NOT NULL,
    name TEXT NOT NULL,
    is_archived INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 0,
    sync_status TEXT NOT NULL DEFAULT 'PENDING'
  );
  CREATE INDEX IF NOT EXISTS ix_categories_store ON categories(store_id);

  CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY NOT NULL,
    store_id TEXT NOT NULL,
    category_id TEXT,
    name TEXT NOT NULL,
    sku TEXT NOT NULL,
    barcode TEXT,
    description TEXT,
    purchase_price INTEGER NOT NULL DEFAULT 0,
    sale_price INTEGER NOT NULL DEFAULT 0,
    alert_threshold INTEGER NOT NULL DEFAULT 0,
    server_quantity INTEGER NOT NULL DEFAULT 0,
    is_archived INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 0,
    sync_status TEXT NOT NULL DEFAULT 'PENDING',
    updated_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS ix_products_store ON products(store_id);
  CREATE INDEX IF NOT EXISTS ix_products_barcode ON products(store_id, barcode);

  CREATE TABLE IF NOT EXISTS stock_movements (
    id TEXT PRIMARY KEY NOT NULL,
    store_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    type TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    reason TEXT,
    sale_id TEXT,
    occurred_at TEXT NOT NULL,
    sync_status TEXT NOT NULL DEFAULT 'PENDING'
  );
  CREATE INDEX IF NOT EXISTS ix_movements_product ON stock_movements(product_id, sync_status);

  CREATE TABLE IF NOT EXISTS sales (
    id TEXT PRIMARY KEY NOT NULL,
    store_id TEXT NOT NULL,
    reference TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'VALIDATED',
    payment_status TEXT NOT NULL DEFAULT 'UNPAID',
    payment_method TEXT,
    total_amount INTEGER NOT NULL,
    user_id TEXT,
    occurred_at TEXT NOT NULL,
    paid_at TEXT,
    cancelled_at TEXT,
    cancel_reason TEXT,
    warning TEXT,
    sync_status TEXT NOT NULL DEFAULT 'PENDING'
  );
  CREATE INDEX IF NOT EXISTS ix_sales_store_date ON sales(store_id, occurred_at);

  CREATE TABLE IF NOT EXISTS sale_items (
    id TEXT PRIMARY KEY NOT NULL,
    sale_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    unit_price INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    line_total INTEGER NOT NULL
  );
  CREATE INDEX IF NOT EXISTS ix_sale_items_sale ON sale_items(sale_id);

  -- File d'attente de synchronisation (journal des opérations locales)
  CREATE TABLE IF NOT EXISTS outbox (
    op_id TEXT PRIMARY KEY NOT NULL,
    store_id TEXT NOT NULL,
    type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING | SYNCING | SYNCED | FAILED | CONFLICT
    retryable INTEGER NOT NULL DEFAULT 1,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    server_entity TEXT,
    next_attempt_at TEXT,
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS ix_outbox_status ON outbox(status, created_at);
  `,
  // Compteurs anonymes d'utilisation (écrans, actions, erreurs) : un total par jour et par nom.
  // Aucune donnée de la boutique ni de la personne ; envoyés au serveur puis effacés d'ici.
  `
  CREATE TABLE IF NOT EXISTS usage_counts (
    day TEXT NOT NULL,
    name TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, name)
  );
  `,
];

let dbPromise: Promise<SQLite.SQLiteDatabase> | null = null;

async function migrate(db: SQLite.SQLiteDatabase) {
  await db.execAsync('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = OFF;');
  const row = await db.getFirstAsync<{ user_version: number }>('PRAGMA user_version');
  const current = row?.user_version ?? 0;
  for (let v = current; v < MIGRATIONS.length; v++) {
    await db.withTransactionAsync(async () => {
      await db.execAsync(MIGRATIONS[v]);
    });
    await db.execAsync(`PRAGMA user_version = ${v + 1}`);
  }
}

export function getDb(): Promise<SQLite.SQLiteDatabase> {
  if (!dbPromise) {
    dbPromise = SQLite.openDatabaseAsync('geststock.db').then(async (db) => {
      await migrate(db);
      return db;
    });
  }
  return dbPromise;
}

/** Efface les données locales (déconnexion). Restent : l'identifiant d'appareil, le choix sur les
 * statistiques d'utilisation et les compteurs anonymes pas encore envoyés. */
export async function resetLocalData() {
  const db = await getDb();
  await db.execAsync(`
    DELETE FROM categories; DELETE FROM products; DELETE FROM stock_movements;
    DELETE FROM sales; DELETE FROM sale_items; DELETE FROM outbox;
    DELETE FROM kv WHERE key NOT IN ('device_id', 'usage_stats_enabled');
  `);
}

export async function kvGet(key: string): Promise<string | null> {
  const db = await getDb();
  const row = await db.getFirstAsync<{ value: string | null }>('SELECT value FROM kv WHERE key = ?', key);
  return row?.value ?? null;
}

export async function kvSet(key: string, value: string | null) {
  const db = await getDb();
  await db.runAsync('INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)', key, value);
}
