import type { Product } from '@/db/repo';

import { Pill } from './ui';

/** Statut de stock d'un produit : archivé, rupture, stock bas ou en stock. */
export function StockPill({ product: p }: { product: Product }) {
  if (p.is_archived) return <Pill label="Archivé" tone="neutral" />;
  if (p.quantity <= 0) return <Pill label="Rupture" tone="danger" />;
  if (p.quantity <= p.alert_threshold) return <Pill label="Stock bas" tone="warning" />;
  return <Pill label="En stock" tone="success" />;
}
