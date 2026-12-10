import type { SQLiteDatabase } from 'expo-sqlite';

import { getDb, kvGet, kvSet } from '@/db/database';
import { track } from '@/lib/usage';
import { nowIso, startOfDayIso, uuid, type PaymentMethod } from '@/lib/util';

// --------------------------------------------------------------------------- //
// Types
// --------------------------------------------------------------------------- //

export type SyncStatus = 'PENDING' | 'SYNCING' | 'SYNCED' | 'FAILED' | 'CONFLICT';
export type MovementType = 'INITIAL' | 'IN' | 'OUT' | 'ADJUSTMENT' | 'SALE' | 'SALE_CANCEL';

export interface Product {
  id: string;
  store_id: string;
  category_id: string | null;
  category_name: string | null;
  name: string;
  sku: string;
  barcode: string | null;
  description: string | null;
  purchase_price: number;
  sale_price: number;
  alert_threshold: number;
  server_quantity: number;
  quantity: number; // stock local affiché
  is_archived: number;
  version: number;
  sync_status: SyncStatus;
}

export interface Category {
  id: string;
  name: string;
}

export interface Movement {
  id: string;
  type: MovementType;
  quantity: number;
  reason: string | null;
  sale_id: string | null;
  occurred_at: string;
  sync_status: SyncStatus;
}

export interface Sale {
  id: string;
  store_id: string;
  reference: string;
  status: 'VALIDATED' | 'CANCELLED';
  payment_status: 'UNPAID' | 'PAID';
  payment_method: PaymentMethod | null;
  total_amount: number;
  occurred_at: string;
  paid_at: string | null;
  cancelled_at: string | null;
  cancel_reason: string | null;
  warning: string | null;
  sync_status: SyncStatus;
}

export interface SaleItem {
  id: string;
  sale_id: string;
  product_id: string;
  product_name: string;
  unit_price: number;
  quantity: number;
  line_total: number;
}

export interface OutboxOp {
  op_id: string;
  store_id: string;
  type: string;
  entity_id: string;
  payload: string;
  status: SyncStatus;
  retryable: number;
  attempts: number;
  last_error: string | null;
  server_entity: string | null;
  next_attempt_at: string | null;
  created_at: string;
}

export interface ProductInput {
  name: string;
  sku: string;
  barcode: string | null;
  category_id: string | null;
  description: string | null;
  purchase_price: number;
  sale_price: number;
  alert_threshold: number;
  initial_quantity?: number;
}

export interface CartLine {
  product: Product;
  quantity: number;
}

// --------------------------------------------------------------------------- //
// Outils
// --------------------------------------------------------------------------- //

/** Transaction exclusive : aucune autre écriture ne peut s'intercaler. */
async function tx<T>(fn: (t: SQLiteDatabase) => Promise<T>): Promise<T> {
  const db = await getDb();
  let result!: T;
  await db.withExclusiveTransactionAsync(async (t) => {
    result = await fn(t);
  });
  return result;
}

async function enqueue(t: SQLiteDatabase, storeId: string, type: string, entityId: string, payload: object) {
  await t.runAsync(
    `INSERT INTO outbox (op_id, store_id, type, entity_id, payload, status, created_at)
     VALUES (?, ?, ?, ?, ?, 'PENDING', ?)`,
    uuid(), storeId, type, entityId, JSON.stringify(payload), nowIso(),
  );
}

/** Mouvements locaux non confirmés par le serveur (inclus dans le stock affiché). */
const PENDING_DELTA = `COALESCE((SELECT SUM(m.quantity) FROM stock_movements m
   WHERE m.product_id = p.id AND m.sync_status <> 'SYNCED'), 0)`;

const PRODUCT_SELECT = `
  SELECT p.*, c.name AS category_name, p.server_quantity + ${PENDING_DELTA} AS quantity
  FROM products p LEFT JOIN categories c ON c.id = p.category_id`;

// --------------------------------------------------------------------------- //
// Catégories
// --------------------------------------------------------------------------- //

export async function listCategories(storeId: string): Promise<Category[]> {
  const db = await getDb();
  return db.getAllAsync<Category>(
    'SELECT id, name FROM categories WHERE store_id = ? AND is_archived = 0 ORDER BY name', storeId,
  );
}

export async function createCategory(storeId: string, name: string): Promise<string> {
  const id = uuid();
  await tx(async (t) => {
    await t.runAsync(
      `INSERT INTO categories (id, store_id, name, version, sync_status) VALUES (?, ?, ?, 0, 'PENDING')`,
      id, storeId, name.trim(),
    );
    await enqueue(t, storeId, 'category.upsert', id, { id, name: name.trim(), is_archived: false, base_version: null });
  });
  return id;
}

// --------------------------------------------------------------------------- //
// Produits
// --------------------------------------------------------------------------- //

export async function listProducts(storeId: string, search = '', includeArchived = false): Promise<Product[]> {
  const db = await getDb();
  const like = `%${search.trim()}%`;
  return db.getAllAsync<Product>(
    `${PRODUCT_SELECT}
     WHERE p.store_id = ? ${includeArchived ? '' : 'AND p.is_archived = 0'}
       AND (? = '' OR p.name LIKE ? OR p.sku LIKE ? OR p.barcode LIKE ?)
     ORDER BY p.name COLLATE NOCASE`,
    storeId, search.trim(), like, like, like,
  );
}

export async function getProduct(id: string): Promise<Product | null> {
  const db = await getDb();
  return db.getFirstAsync<Product>(`${PRODUCT_SELECT} WHERE p.id = ?`, id);
}

export async function findProductByBarcode(storeId: string, barcode: string): Promise<Product | null> {
  const db = await getDb();
  return db.getFirstAsync<Product>(`${PRODUCT_SELECT} WHERE p.store_id = ? AND p.barcode = ?`, storeId, barcode);
}

/** Vérifie l'unicité locale du SKU et du code-barres avant enregistrement. */
export async function checkProductUnique(storeId: string, input: ProductInput, excludeId?: string): Promise<string | null> {
  const db = await getDb();
  const sku = await db.getFirstAsync<{ name: string }>(
    'SELECT name FROM products WHERE store_id = ? AND sku = ? AND id <> ?', storeId, input.sku, excludeId ?? '',
  );
  if (sku) return `La référence ${input.sku} est déjà utilisée par « ${sku.name} »`;
  if (input.barcode) {
    const bc = await db.getFirstAsync<{ name: string }>(
      'SELECT name FROM products WHERE store_id = ? AND barcode = ? AND id <> ?', storeId, input.barcode, excludeId ?? '',
    );
    if (bc) return `Ce code-barres est déjà associé à « ${bc.name} »`;
  }
  return null;
}

export async function saveProduct(storeId: string, input: ProductInput, existing?: Product | null): Promise<string> {
  const now = nowIso();
  const fields = {
    name: input.name.trim(),
    sku: input.sku.trim(),
    barcode: input.barcode?.trim() || null,
    category_id: input.category_id,
    description: input.description?.trim() || null,
    purchase_price: input.purchase_price,
    sale_price: input.sale_price,
    alert_threshold: input.alert_threshold,
  };

  if (!existing) {
    const id = uuid();
    const qty = Math.max(0, input.initial_quantity ?? 0);
    const movementId = uuid();
    await tx(async (t) => {
      await t.runAsync(
        `INSERT INTO products (id, store_id, category_id, name, sku, barcode, description, purchase_price,
           sale_price, alert_threshold, server_quantity, version, sync_status, updated_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 'PENDING', ?)`,
        id, storeId, fields.category_id, fields.name, fields.sku, fields.barcode, fields.description,
        fields.purchase_price, fields.sale_price, fields.alert_threshold, now,
      );
      if (qty > 0) {
        await t.runAsync(
          `INSERT INTO stock_movements (id, store_id, product_id, type, quantity, reason, occurred_at, sync_status)
           VALUES (?, ?, ?, 'INITIAL', ?, 'Quantité initiale', ?, 'PENDING')`,
          movementId, storeId, id, qty, now,
        );
      }
      await enqueue(t, storeId, 'product.upsert', id, {
        id, ...fields, is_archived: false, base_version: null, initial_quantity: qty, initial_movement_id: movementId,
      });
    });
    return id;
  }

  await tx(async (t) => {
    await t.runAsync(
      `UPDATE products SET category_id = ?, name = ?, sku = ?, barcode = ?, description = ?, purchase_price = ?,
         sale_price = ?, alert_threshold = ?, sync_status = 'PENDING', updated_at = ? WHERE id = ?`,
      fields.category_id, fields.name, fields.sku, fields.barcode, fields.description, fields.purchase_price,
      fields.sale_price, fields.alert_threshold, now, existing.id,
    );
    await upsertProductOp(t, storeId, existing, { ...fields, is_archived: !!existing.is_archived });
  });
  return existing.id;
}

/**
 * Regroupe les modifications successives d'un produit pas encore envoyées
 * en une seule opération (on garde la base_version d'origine).
 */
async function upsertProductOp(t: SQLiteDatabase, storeId: string, product: Product, fields: object) {
  const pending = await t.getFirstAsync<OutboxOp>(
    `SELECT * FROM outbox WHERE type = 'product.upsert' AND entity_id = ? AND status = 'PENDING'
     ORDER BY created_at DESC LIMIT 1`,
    product.id,
  );
  if (pending) {
    const previous = JSON.parse(pending.payload);
    await t.runAsync('UPDATE outbox SET payload = ? WHERE op_id = ?',
      JSON.stringify({ ...previous, ...fields }), pending.op_id);
    return;
  }
  await enqueue(t, storeId, 'product.upsert', product.id, {
    id: product.id, ...fields, base_version: product.version || null,
  });
}

export async function setProductArchived(product: Product, archived: boolean) {
  await tx(async (t) => {
    await t.runAsync(`UPDATE products SET is_archived = ?, sync_status = 'PENDING' WHERE id = ?`,
      archived ? 1 : 0, product.id);
    await upsertProductOp(t, product.store_id, product, {
      name: product.name, sku: product.sku, barcode: product.barcode, category_id: product.category_id,
      description: product.description, purchase_price: product.purchase_price, sale_price: product.sale_price,
      alert_threshold: product.alert_threshold, is_archived: archived,
    });
  });
}

// --------------------------------------------------------------------------- //
// Stock
// --------------------------------------------------------------------------- //

export async function addStockMovement(
  storeId: string, productId: string, type: 'IN' | 'OUT' | 'ADJUSTMENT', quantity: number, reason: string | null,
) {
  const signed = type === 'OUT' ? -Math.abs(quantity) : type === 'IN' ? Math.abs(quantity) : quantity;
  if (signed === 0) throw new Error('La quantité doit être différente de zéro');
  const id = uuid();
  const at = nowIso();
  await tx(async (t) => {
    await t.runAsync(
      `INSERT INTO stock_movements (id, store_id, product_id, type, quantity, reason, occurred_at, sync_status)
       VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING')`,
      id, storeId, productId, type, signed, reason, at,
    );
    await enqueue(t, storeId, 'stock.movement', id, {
      id, product_id: productId, type, quantity: signed, reason, occurred_at: at,
    });
  });
}

export async function listMovements(productId: string): Promise<Movement[]> {
  const db = await getDb();
  return db.getAllAsync<Movement>(
    'SELECT * FROM stock_movements WHERE product_id = ? ORDER BY occurred_at DESC LIMIT 200', productId,
  );
}

// --------------------------------------------------------------------------- //
// Ventes
// --------------------------------------------------------------------------- //

async function nextReference(deviceId: string): Promise<string> {
  const d = new Date();
  const day = `${String(d.getFullYear()).slice(2)}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
  const key = `sale_counter:${day}`;
  const n = parseInt((await kvGet(key)) ?? '0', 10) + 1;
  await kvSet(key, String(n));
  return `V${day}-${deviceId.slice(0, 4).toUpperCase()}-${String(n).padStart(3, '0')}`;
}

export async function createSale(
  storeId: string, userId: string, deviceId: string, cart: CartLine[], paid: boolean, method: PaymentMethod | null,
): Promise<string> {
  if (cart.length === 0) throw new Error('Le panier est vide');
  const saleId = uuid();
  const reference = await nextReference(deviceId);
  const at = nowIso();
  const items = cart.map((l) => ({
    id: uuid(), movement_id: uuid(), product_id: l.product.id, product_name: l.product.name,
    unit_price: l.product.sale_price, quantity: l.quantity, line_total: l.product.sale_price * l.quantity,
  }));
  const total = items.reduce((s, i) => s + i.line_total, 0);

  await tx(async (t) => {
    await t.runAsync(
      `INSERT INTO sales (id, store_id, reference, status, payment_status, payment_method, total_amount, user_id,
         occurred_at, paid_at, sync_status)
       VALUES (?, ?, ?, 'VALIDATED', ?, ?, ?, ?, ?, ?, 'PENDING')`,
      saleId, storeId, reference, paid ? 'PAID' : 'UNPAID', paid ? method : null, total, userId, at, paid ? at : null,
    );
    for (const i of items) {
      await t.runAsync(
        `INSERT INTO sale_items (id, sale_id, product_id, product_name, unit_price, quantity, line_total)
         VALUES (?, ?, ?, ?, ?, ?, ?)`,
        i.id, saleId, i.product_id, i.product_name, i.unit_price, i.quantity, i.line_total,
      );
      await t.runAsync(
        `INSERT INTO stock_movements (id, store_id, product_id, type, quantity, sale_id, occurred_at, sync_status)
         VALUES (?, ?, ?, 'SALE', ?, ?, ?, 'PENDING')`,
        i.movement_id, storeId, i.product_id, -i.quantity, saleId, at,
      );
    }
    await enqueue(t, storeId, 'sale.create', saleId, {
      id: saleId, reference, occurred_at: at,
      payment_status: paid ? 'PAID' : 'UNPAID', payment_method: paid ? method : null,
      items: items.map(({ id, product_id, quantity, unit_price, movement_id }) => ({
        id, product_id, quantity, unit_price, movement_id,
      })),
    });
  });
  void track(paid ? 'action:vente_enregistree_payee' : 'action:vente_enregistree_impayee');
  return saleId;
}

export type SaleFilter = 'ALL' | 'UNPAID' | 'PAID' | 'CANCELLED' | 'PENDING';

export type SaleRow = Sale & { articles: number };

/** Ventes, les plus récentes d'abord, avec le nombre d'articles. `range` : début inclus, fin exclue (ISO). */
export async function listSales(
  storeId: string,
  filter: SaleFilter = 'ALL',
  limit = 200,
  range?: { from: string; to: string },
): Promise<SaleRow[]> {
  const db = await getDb();
  const where =
    filter === 'UNPAID' ? "AND s.status = 'VALIDATED' AND s.payment_status = 'UNPAID'"
    : filter === 'PAID' ? "AND s.status = 'VALIDATED' AND s.payment_status = 'PAID'"
    : filter === 'CANCELLED' ? "AND s.status = 'CANCELLED'"
    : filter === 'PENDING' ? "AND s.sync_status != 'SYNCED'" : '';
  const dates = range ? 'AND s.occurred_at >= ? AND s.occurred_at < ?' : '';
  const args: (string | number)[] = [storeId, ...(range ? [range.from, range.to] : []), limit];
  return db.getAllAsync<SaleRow>(
    `SELECT s.*, COALESCE((SELECT SUM(i.quantity) FROM sale_items i WHERE i.sale_id = s.id), 0) articles
     FROM sales s WHERE s.store_id = ? ${where} ${dates} ORDER BY s.occurred_at DESC LIMIT ?`,
    ...args,
  );
}

export async function getSale(id: string): Promise<{ sale: Sale; items: SaleItem[] } | null> {
  const db = await getDb();
  const sale = await db.getFirstAsync<Sale>('SELECT * FROM sales WHERE id = ?', id);
  if (!sale) return null;
  const items = await db.getAllAsync<SaleItem>('SELECT * FROM sale_items WHERE sale_id = ?', id);
  return { sale, items };
}

export async function markSalePaid(sale: Sale, method: PaymentMethod | null) {
  if (sale.status === 'CANCELLED') throw new Error('Une vente annulée ne peut pas être marquée payée');
  const at = nowIso();
  await tx(async (t) => {
    await t.runAsync(
      `UPDATE sales SET payment_status = 'PAID', payment_method = COALESCE(?, payment_method), paid_at = ?,
         sync_status = 'PENDING' WHERE id = ?`,
      method, at, sale.id,
    );
    await enqueue(t, sale.store_id, 'sale.mark_paid', sale.id, { sale_id: sale.id, payment_method: method, changed_at: at });
  });
  void track('action:vente_reglee');
}

export async function cancelSale(sale: Sale, reason: string | null) {
  if (sale.status === 'CANCELLED') return;
  const at = nowIso();
  await tx(async (t) => {
    const items = await t.getAllAsync<SaleItem>('SELECT * FROM sale_items WHERE sale_id = ?', sale.id);
    const returns: Record<string, string> = {};
    for (const i of items) {
      const mid = uuid();
      returns[i.id] = mid;
      await t.runAsync(
        `INSERT INTO stock_movements (id, store_id, product_id, type, quantity, reason, sale_id, occurred_at, sync_status)
         VALUES (?, ?, ?, 'SALE_CANCEL', ?, ?, ?, ?, 'PENDING')`,
        mid, sale.store_id, i.product_id, i.quantity, reason ?? 'Annulation de vente', sale.id, at,
      );
    }
    await t.runAsync(
      `UPDATE sales SET status = 'CANCELLED', cancelled_at = ?, cancel_reason = ?, sync_status = 'PENDING' WHERE id = ?`,
      at, reason, sale.id,
    );
    await enqueue(t, sale.store_id, 'sale.cancel', sale.id, {
      sale_id: sale.id, reason, cancelled_at: at, return_movements: returns,
    });
  });
  void track('action:vente_annulee');
}

// --------------------------------------------------------------------------- //
// Tableau de bord (calculé sur les données locales)
// --------------------------------------------------------------------------- //

export interface DashboardStats {
  /** Ventes de la période choisie. */
  count: number;
  amount: number;
  paidAmount: number;
  unpaidInPeriod: number;
  /** Ventes de la période pas encore confirmées par le serveur. */
  pendingCount: number;
  /** Même durée juste avant la période, pour la comparaison. */
  previousAmount: number;
  /** Impayés à encaisser, toutes dates confondues. */
  unpaidAmount: number;
  unpaidCount: number;
  productsCount: number;
  outOfStock: number;
  lowStock: number;
  stockValue: number;
  /** Barres du graphique : un point par jour (≤ 31 jours) ou par semaine. */
  series: { label: string; amount: number; current: boolean }[];
  top: { name: string; quantity: number; amount: number }[];
  alerts: Product[];
  /** Compatibilité avec l'ancien écran. */
  todayCount: number;
  todayAmount: number;
  last7: { day: string; amount: number }[];
}

export interface DateRange {
  /** Début inclus, ISO. */
  from: string;
  /** Fin exclue, ISO. */
  to: string;
}

const DAY_MS = 86_400_000;
const DAYS = ['Di', 'Lu', 'Ma', 'Me', 'Je', 'Ve', 'Sa'];

export async function dashboardStats(
  storeId: string,
  range: DateRange = { from: startOfDayIso(), to: startOfDayIso(1) },
): Promise<DashboardStats> {
  const db = await getDb();
  const sumIn = async (from: string, to: string) =>
    db.getFirstAsync<{ c: number; a: number; p: number; u: number; pend: number }>(
      `SELECT COUNT(*) c, COALESCE(SUM(total_amount),0) a,
         COALESCE(SUM(CASE WHEN payment_status='PAID' THEN total_amount ELSE 0 END),0) p,
         COALESCE(SUM(CASE WHEN payment_status='UNPAID' THEN total_amount ELSE 0 END),0) u,
         COALESCE(SUM(CASE WHEN sync_status != 'SYNCED' THEN 1 ELSE 0 END),0) pend
       FROM sales WHERE store_id = ? AND status = 'VALIDATED' AND occurred_at >= ? AND occurred_at < ?`,
      storeId, from, to,
    );
  const fromMs = new Date(range.from).getTime();
  const toMs = new Date(range.to).getTime();
  const span = Math.max(DAY_MS, toMs - fromMs);
  const t = await sumIn(range.from, range.to);
  const prev = await sumIn(new Date(fromMs - span).toISOString(), range.from);
  const today = await sumIn(startOfDayIso(), startOfDayIso(1));
  const unpaid = await db.getFirstAsync<{ c: number; a: number }>(
    `SELECT COUNT(*) c, COALESCE(SUM(total_amount),0) a FROM sales
     WHERE store_id = ? AND status = 'VALIDATED' AND payment_status = 'UNPAID'`, storeId,
  );
  const products = await listProducts(storeId);
  const alerts = products.filter((p) => p.quantity <= p.alert_threshold).sort((a, b) => a.quantity - b.quantity);

  // Graphique : 7 jours minimum, par jour jusqu'à 31 jours, par semaine au-delà.
  const days = Math.round(span / DAY_MS);
  const chartFrom = days < 7 ? toMs - 7 * DAY_MS : fromMs;
  const step = days > 31 ? 7 * DAY_MS : DAY_MS;
  const series: DashboardStats['series'] = [];
  const nowMs = Date.now();
  for (let a = chartFrom; a < toMs; a += step) {
    const b = Math.min(a + step, toMs);
    const r = await db.getFirstAsync<{ a: number }>(
      `SELECT COALESCE(SUM(total_amount),0) a FROM sales
       WHERE store_id = ? AND status = 'VALIDATED' AND occurred_at >= ? AND occurred_at < ?`,
      storeId, new Date(a).toISOString(), new Date(b).toISOString(),
    );
    const d = new Date(a);
    const label = step === DAY_MS ? (days > 7 ? String(d.getDate()) : DAYS[d.getDay()]) : `${d.getDate()}/${d.getMonth() + 1}`;
    series.push({ label, amount: r?.a ?? 0, current: nowMs >= a && nowMs < b });
  }
  const last7 = series.slice(-7).map((s) => ({ day: s.label, amount: s.amount }));

  const top = await db.getAllAsync<{ name: string; quantity: number; amount: number }>(
    `SELECT i.product_name name, SUM(i.quantity) quantity, SUM(i.quantity * i.unit_price) amount
     FROM sale_items i JOIN sales s ON s.id = i.sale_id
     WHERE s.store_id = ? AND s.status = 'VALIDATED' AND s.occurred_at >= ? AND s.occurred_at < ?
     GROUP BY i.product_id ORDER BY amount DESC LIMIT 3`, storeId, range.from, range.to,
  );
  return {
    count: t?.c ?? 0,
    amount: t?.a ?? 0,
    paidAmount: t?.p ?? 0,
    unpaidInPeriod: t?.u ?? 0,
    pendingCount: t?.pend ?? 0,
    previousAmount: prev?.a ?? 0,
    unpaidAmount: unpaid?.a ?? 0,
    unpaidCount: unpaid?.c ?? 0,
    productsCount: products.length,
    outOfStock: products.filter((p) => p.quantity <= 0).length,
    lowStock: products.filter((p) => p.quantity > 0 && p.quantity <= p.alert_threshold).length,
    stockValue: products.reduce((s, p) => s + Math.max(0, p.quantity) * p.purchase_price, 0),
    series,
    top,
    alerts: alerts.slice(0, 8),
    todayCount: today?.c ?? 0,
    todayAmount: today?.a ?? 0,
    last7,
  };
}

// --------------------------------------------------------------------------- //
// File de synchronisation (utilisé par le SyncEngine)
// --------------------------------------------------------------------------- //

export async function outboxCounts(): Promise<Record<SyncStatus, number>> {
  const db = await getDb();
  const rows = await db.getAllAsync<{ status: SyncStatus; c: number }>(
    `SELECT status, COUNT(*) c FROM outbox WHERE status <> 'SYNCED' GROUP BY status`,
  );
  const out = { PENDING: 0, SYNCING: 0, SYNCED: 0, FAILED: 0, CONFLICT: 0 } as Record<SyncStatus, number>;
  rows.forEach((r) => (out[r.status] = r.c));
  return out;
}

export async function problemOps(): Promise<OutboxOp[]> {
  const db = await getDb();
  return db.getAllAsync<OutboxOp>(
    `SELECT * FROM outbox WHERE status IN ('FAILED','CONFLICT') ORDER BY created_at`,
  );
}

/** Opérations en file d'attente (pas encore confirmées), les plus anciennes d'abord. */
export async function pendingOps(limit = 30): Promise<OutboxOp[]> {
  const db = await getDb();
  return db.getAllAsync<OutboxOp>(
    `SELECT * FROM outbox WHERE status IN ('PENDING','SYNCING') ORDER BY created_at LIMIT ?`, limit,
  );
}

export async function getOp(opId: string): Promise<OutboxOp | null> {
  const db = await getDb();
  return db.getFirstAsync<OutboxOp>('SELECT * FROM outbox WHERE op_id = ?', opId);
}

/** Opérations à envoyer, dans l'ordre de création (les dépendances restent ordonnées). */
export async function takeOpsToSend(limit: number): Promise<OutboxOp[]> {
  const db = await getDb();
  const now = nowIso();
  const ops = await db.getAllAsync<OutboxOp>(
    `SELECT * FROM outbox
     WHERE status = 'PENDING' OR (status = 'FAILED' AND retryable = 1 AND (next_attempt_at IS NULL OR next_attempt_at <= ?))
     ORDER BY created_at LIMIT ?`, now, limit,
  );
  if (ops.length) {
    await db.runAsync(
      `UPDATE outbox SET status = 'SYNCING' WHERE op_id IN (${ops.map(() => '?').join(',')})`,
      ...ops.map((o) => o.op_id),
    );
  }
  return ops;
}

/** Échec réseau : on remet en file avec un délai croissant (5 s, 10 s, 20 s… max 10 min). */
export async function markOpsRetry(ops: OutboxOp[], error: string) {
  await tx(async (t) => {
    for (const op of ops) {
      const attempts = op.attempts + 1;
      const delay = Math.min(5000 * 2 ** (attempts - 1), 10 * 60 * 1000);
      await t.runAsync(
        `UPDATE outbox SET status = 'FAILED', retryable = 1, attempts = ?, last_error = ?, next_attempt_at = ? WHERE op_id = ?`,
        attempts, error, new Date(Date.now() + delay).toISOString(), op.op_id,
      );
    }
  });
}

/** Au démarrage : une opération restée SYNCING (app tuée) repart en file. L'idempotence serveur évite tout doublon. */
export async function recoverInterruptedOps() {
  const db = await getDb();
  await db.runAsync(`UPDATE outbox SET status = 'PENDING' WHERE status = 'SYNCING'`);
}

export interface PushResult {
  op_id: string;
  status: 'APPLIED' | 'CONFLICT' | 'REJECTED';
  duplicate: boolean;
  error: string | null;
  warnings: string[];
  stock: Record<string, number>;
  server_version: number | null;
  server_entity: Record<string, unknown> | null;
}

const ENTITY_TABLE: Record<string, string> = {
  'product.upsert': 'products',
  'category.upsert': 'categories',
  'sale.create': 'sales',
  'sale.mark_paid': 'sales',
  'sale.cancel': 'sales',
  'stock.movement': 'stock_movements',
};

/** Movement ids portés par une opération (à confirmer quand elle est appliquée). */
function movementIds(op: OutboxOp): string[] {
  const p = JSON.parse(op.payload);
  switch (op.type) {
    case 'stock.movement': return [p.id];
    case 'product.upsert': return p.initial_movement_id && p.initial_quantity > 0 ? [p.initial_movement_id] : [];
    case 'sale.create': return p.items.map((i: { movement_id: string }) => i.movement_id);
    case 'sale.cancel': return Object.values(p.return_movements as Record<string, string>);
    default: return [];
  }
}

export async function applyPushResults(ops: OutboxOp[], results: PushResult[]) {
  const byId = new Map(results.map((r) => [r.op_id, r]));
  await tx(async (t) => {
    for (const op of ops) {
      const r = byId.get(op.op_id);
      const table = ENTITY_TABLE[op.type];
      if (!r) {
        await t.runAsync(`UPDATE outbox SET status = 'PENDING' WHERE op_id = ?`, op.op_id);
        continue;
      }
      if (r.status === 'APPLIED') {
        // Le stock serveur intègre désormais nos mouvements : on les confirme en même temps
        for (const mid of movementIds(op)) {
          await t.runAsync(`UPDATE stock_movements SET sync_status = 'SYNCED' WHERE id = ?`, mid);
        }
        for (const [pid, qty] of Object.entries(r.stock)) {
          await t.runAsync('UPDATE products SET server_quantity = ? WHERE id = ?', qty, pid);
        }
        if (r.server_version != null && (table === 'products' || table === 'categories')) {
          await t.runAsync(`UPDATE ${table} SET version = ? WHERE id = ?`, r.server_version, op.entity_id);
        }
        const renamed = r.warnings.find((w) => w.startsWith('REFERENCE_RENAMED:'));
        if (renamed) await t.runAsync('UPDATE sales SET reference = ? WHERE id = ?', renamed.split(':')[1], op.entity_id);
        if (op.type === 'sale.create' && r.warnings.some((w) => w.startsWith('NEGATIVE_STOCK'))) {
          await t.runAsync(
            `UPDATE sales SET warning = 'Stock insuffisant détecté à la synchronisation (ventes simultanées)' WHERE id = ?`,
            op.entity_id,
          );
        }
        await t.runAsync(`DELETE FROM outbox WHERE op_id = ?`, op.op_id);
        const stillPending = await t.getFirstAsync<{ c: number }>(
          `SELECT COUNT(*) c FROM outbox WHERE entity_id = ? AND status <> 'SYNCED'`, op.entity_id,
        );
        if (!stillPending?.c && table && table !== 'stock_movements') {
          await t.runAsync(`UPDATE ${table} SET sync_status = 'SYNCED' WHERE id = ?`, op.entity_id);
        }
      } else {
        const status = r.status === 'CONFLICT' ? 'CONFLICT' : 'FAILED';
        await t.runAsync(
          `UPDATE outbox SET status = ?, retryable = 0, attempts = attempts + 1, last_error = ?, server_entity = ?
           WHERE op_id = ?`,
          status, r.error, r.server_entity ? JSON.stringify(r.server_entity) : null, op.op_id,
        );
        if (table) await t.runAsync(`UPDATE ${table} SET sync_status = ? WHERE id = ?`, status, op.entity_id);
      }
    }
  });
}

/** Conflit : garder la version du serveur (on abandonne la modification locale). */
export async function resolveKeepServer(op: OutboxOp) {
  await tx(async (t) => {
    const s = op.server_entity ? JSON.parse(op.server_entity) : null;
    if (s && op.type === 'product.upsert') {
      await t.runAsync(
        `UPDATE products SET name=?, sku=?, barcode=?, category_id=?, description=?, purchase_price=?, sale_price=?,
           alert_threshold=?, is_archived=?, server_quantity=?, version=?, sync_status='SYNCED' WHERE id=?`,
        s.name, s.sku, s.barcode, s.category_id, s.description, s.purchase_price, s.sale_price, s.alert_threshold,
        s.is_archived ? 1 : 0, s.quantity, s.version, s.id,
      );
    } else if (s && op.type === 'category.upsert') {
      await t.runAsync(`UPDATE categories SET name=?, is_archived=?, version=?, sync_status='SYNCED' WHERE id=?`,
        s.name, s.is_archived ? 1 : 0, s.version, s.id);
    }
    await t.runAsync('DELETE FROM outbox WHERE op_id = ?', op.op_id);
  });
}

/** Conflit : garder ma version (renvoyée en se basant sur la version serveur). */
export async function resolveKeepMine(op: OutboxOp) {
  const s = op.server_entity ? JSON.parse(op.server_entity) : null;
  const payload = JSON.parse(op.payload);
  if (s?.version) payload.base_version = s.version;
  const db = await getDb();
  await db.runAsync(
    `UPDATE outbox SET payload = ?, status = 'PENDING', retryable = 1, last_error = NULL, server_entity = NULL WHERE op_id = ?`,
    JSON.stringify(payload), op.op_id,
  );
}

/** Rejet définitif : retirer l'opération de la file (la donnée locale reste visible). */
export async function dismissOp(op: OutboxOp) {
  const db = await getDb();
  await db.runAsync('DELETE FROM outbox WHERE op_id = ?', op.op_id);
}

export async function retryOp(op: OutboxOp) {
  const db = await getDb();
  await db.runAsync(
    `UPDATE outbox SET status = 'PENDING', retryable = 1, next_attempt_at = NULL WHERE op_id = ?`, op.op_id,
  );
}

// --------------------------------------------------------------------------- //
// Pull : intégration des données serveur
// --------------------------------------------------------------------------- //

export interface PullPayload {
  store_id: string;
  cursor: number;
  has_more: boolean;
  categories: { id: string; store_id: string; name: string; is_archived: boolean; version: number }[];
  products: {
    id: string; store_id: string; category_id: string | null; name: string; sku: string; barcode: string | null;
    description: string | null; purchase_price: number; sale_price: number; alert_threshold: number;
    quantity: number; is_archived: boolean; version: number; updated_at: string;
  }[];
  sales: (Omit<Sale, 'warning' | 'sync_status'> & { user_id?: string; items: SaleItem[] })[];
  movements: {
    id: string; store_id: string; product_id: string; type: MovementType; quantity: number;
    reason: string | null; sale_id: string | null; occurred_at: string;
  }[];
}

export async function applyPull(data: PullPayload) {
  await tx(async (t) => {
    const hasLocalChange = async (entityId: string) =>
      !!(await t.getFirstAsync<{ c: number }>(
        `SELECT COUNT(*) c FROM outbox WHERE entity_id = ? AND status <> 'SYNCED'`, entityId,
      ))?.c;

    for (const c of data.categories) {
      if (await hasLocalChange(c.id)) continue;
      await t.runAsync(
        `INSERT INTO categories (id, store_id, name, is_archived, version, sync_status) VALUES (?, ?, ?, ?, ?, 'SYNCED')
         ON CONFLICT(id) DO UPDATE SET name=excluded.name, is_archived=excluded.is_archived, version=excluded.version,
           sync_status='SYNCED'`,
        c.id, c.store_id, c.name, c.is_archived ? 1 : 0, c.version,
      );
    }

    // Mouvements d'abord : un mouvement connu du serveur n'est plus « en attente »
    for (const m of data.movements) {
      await t.runAsync(
        `INSERT INTO stock_movements (id, store_id, product_id, type, quantity, reason, sale_id, occurred_at, sync_status)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SYNCED')
         ON CONFLICT(id) DO UPDATE SET sync_status = 'SYNCED'`,
        m.id, m.store_id, m.product_id, m.type, m.quantity, m.reason, m.sale_id, m.occurred_at,
      );
    }

    for (const p of data.products) {
      if (await hasLocalChange(p.id)) {
        // Modification locale en attente : on ne touche qu'au stock serveur
        await t.runAsync('UPDATE products SET server_quantity = ? WHERE id = ?', p.quantity, p.id);
        continue;
      }
      await t.runAsync(
        `INSERT INTO products (id, store_id, category_id, name, sku, barcode, description, purchase_price, sale_price,
           alert_threshold, server_quantity, is_archived, version, sync_status, updated_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'SYNCED', ?)
         ON CONFLICT(id) DO UPDATE SET category_id=excluded.category_id, name=excluded.name, sku=excluded.sku,
           barcode=excluded.barcode, description=excluded.description, purchase_price=excluded.purchase_price,
           sale_price=excluded.sale_price, alert_threshold=excluded.alert_threshold,
           server_quantity=excluded.server_quantity, is_archived=excluded.is_archived, version=excluded.version,
           sync_status='SYNCED', updated_at=excluded.updated_at`,
        p.id, p.store_id, p.category_id, p.name, p.sku, p.barcode, p.description, p.purchase_price, p.sale_price,
        p.alert_threshold, p.quantity, p.is_archived ? 1 : 0, p.version, p.updated_at,
      );
    }

    for (const s of data.sales) {
      if (await hasLocalChange(s.id)) continue;
      await t.runAsync(
        `INSERT INTO sales (id, store_id, reference, status, payment_status, payment_method, total_amount, user_id,
           occurred_at, paid_at, cancelled_at, cancel_reason, sync_status)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'SYNCED')
         ON CONFLICT(id) DO UPDATE SET reference=excluded.reference, status=excluded.status,
           payment_status=excluded.payment_status, payment_method=excluded.payment_method,
           total_amount=excluded.total_amount, paid_at=excluded.paid_at, cancelled_at=excluded.cancelled_at,
           cancel_reason=excluded.cancel_reason, sync_status='SYNCED'`,
        s.id, s.store_id, s.reference, s.status, s.payment_status, s.payment_method, s.total_amount, s.user_id ?? null,
        s.occurred_at, s.paid_at, s.cancelled_at, s.cancel_reason,
      );
      for (const i of s.items) {
        await t.runAsync(
          `INSERT OR IGNORE INTO sale_items (id, sale_id, product_id, product_name, unit_price, quantity, line_total)
           VALUES (?, ?, ?, ?, ?, ?, ?)`,
          i.id, s.id, i.product_id, i.product_name, i.unit_price, i.quantity, i.line_total,
        );
      }
    }
  });
}

// --------------------------------------------------------------------------- //
// Meilleures ventes (mois / année), calculées sur les données locales
// --------------------------------------------------------------------------- //

export type TopPeriod = 'month' | 'year';

export interface RankedProduct {
  rank: number;
  product_id: string;
  name: string;
  quantity: number;
  amount: number;
  sales_count: number;
  share: number; // part du chiffre d'affaires (0 à 1)
  previous_quantity: number;
}

export interface TopProductsReport {
  label: string;
  total_quantity: number;
  total_amount: number;
  products: RankedProduct[];
}

const MONTHS = ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Août', 'Septembre',
  'Octobre', 'Novembre', 'Décembre'];

/** Bornes [début, fin[ et début de la période précédente, en heure locale du téléphone. */
export function periodBounds(period: TopPeriod, year: number, month: number) {
  if (period === 'year') {
    return { from: new Date(year, 0, 1), to: new Date(year + 1, 0, 1), prevFrom: new Date(year - 1, 0, 1), label: String(year) };
  }
  return {
    from: new Date(year, month - 1, 1),
    to: new Date(year, month, 1),
    prevFrom: new Date(year, month - 2, 1),
    label: `${MONTHS[month - 1]} ${year}`,
  };
}

export async function topProducts(storeId: string, period: TopPeriod, year: number, month: number, limit = 20): Promise<TopProductsReport> {
  const db = await getDb();
  const { from, to, prevFrom, label } = periodBounds(period, year, month);
  const ranking = (a: Date, b: Date) =>
    db.getAllAsync<{ product_id: string; name: string; quantity: number; amount: number; sales_count: number }>(
      `SELECT i.product_id, MAX(i.product_name) name, SUM(i.quantity) quantity, SUM(i.line_total) amount,
         COUNT(DISTINCT i.sale_id) sales_count
       FROM sale_items i JOIN sales s ON s.id = i.sale_id
       WHERE s.store_id = ? AND s.status = 'VALIDATED' AND s.occurred_at >= ? AND s.occurred_at < ?
       GROUP BY i.product_id ORDER BY quantity DESC, amount DESC`,
      storeId, a.toISOString(), b.toISOString(),
    );
  const rows = await ranking(from, to);
  const previous = new Map((await ranking(prevFrom, from)).map((r) => [r.product_id, r.quantity]));
  const total_quantity = rows.reduce((s, r) => s + r.quantity, 0);
  const total_amount = rows.reduce((s, r) => s + r.amount, 0);
  return {
    label,
    total_quantity,
    total_amount,
    products: rows.slice(0, limit).map((r, i) => ({
      ...r,
      rank: i + 1,
      share: total_amount ? r.amount / total_amount : 0,
      previous_quantity: previous.get(r.product_id) ?? 0,
    })),
  };
}
