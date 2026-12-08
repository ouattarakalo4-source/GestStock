import type { OutboxOp } from '@/db/repo';

/** Libellés lisibles des opérations de la file de synchronisation. */
export const OP_LABEL: Record<string, string> = {
  'product.upsert': 'Produit',
  'category.upsert': 'Catégorie',
  'stock.movement': 'Mouvement de stock',
  'sale.create': 'Vente',
  'sale.mark_paid': 'Règlement',
  'sale.cancel': 'Annulation de vente',
};

export const OP_ICON: Record<string, 'cube-outline' | 'pricetag-outline' | 'swap-vertical' | 'receipt-outline' | 'wallet-outline' | 'close-circle-outline'> = {
  'product.upsert': 'cube-outline',
  'category.upsert': 'pricetag-outline',
  'stock.movement': 'swap-vertical',
  'sale.create': 'receipt-outline',
  'sale.mark_paid': 'wallet-outline',
  'sale.cancel': 'close-circle-outline',
};

export const ERROR_LABEL: Record<string, string> = {
  DUPLICATE_SKU: 'Cette référence (SKU) existe déjà sur le serveur.',
  DUPLICATE_BARCODE: 'Ce code-barres est déjà utilisé par un autre produit.',
  VERSION_CONFLICT: 'Modifié ici et sur un autre appareil.',
};

const fcfa = (n: number) => `${new Intl.NumberFormat('fr-FR').format(n).replace(/\s/g, ' ')} FCFA`;

/** Titre et détail d'une opération, pour l'écran Synchronisation. */
export function describeOp(op: OutboxOp): { title: string; detail: string } {
  let p: Record<string, unknown> = {};
  try {
    p = JSON.parse(op.payload);
  } catch {
    /* charge illisible : libellé générique */
  }
  const label = OP_LABEL[op.type] ?? op.type;
  switch (op.type) {
    case 'sale.create': {
      const items = (p.items as { quantity: number; unit_price: number }[] | undefined) ?? [];
      const total = items.reduce((s, i) => s + i.quantity * i.unit_price, 0);
      return { title: `Vente n° ${p.reference ?? ''}`, detail: fcfa(total) };
    }
    case 'stock.movement': {
      const q = Number(p.quantity ?? 0);
      return { title: label, detail: `${q > 0 ? '+' : '−'}${Math.abs(q)}${p.reason ? ` · ${p.reason}` : ''}` };
    }
    case 'product.upsert':
    case 'category.upsert':
      return { title: `${label} : ${p.name ?? ''}`, detail: p.base_version ? 'Modification' : 'Création' };
    default:
      return { title: label, detail: '' };
  }
}
