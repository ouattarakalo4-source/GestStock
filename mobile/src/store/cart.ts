import { create } from 'zustand';

import type { CartLine, Product } from '@/db/repo';
import type { PaymentMethod } from '@/lib/util';

/**
 * Panier partagé entre l'écran Vente et l'écran Panier.
 * Aucune donnée sur l'acheteur : seulement des produits, des quantités
 * et un mode de paiement noté à titre informatif.
 */
interface CartState {
  lines: CartLine[];
  method: PaymentMethod;
  add: (p: Product, delta?: number) => void;
  /** Fixe la quantité d'un produit ; 0 le retire du panier. */
  setQuantity: (p: Product, quantity: number) => void;
  remove: (productId: string) => void;
  setMethod: (m: PaymentMethod) => void;
  clear: () => void;
}

export const useCart = create<CartState>((set) => ({
  lines: [],
  method: 'CASH',
  add: (p, delta = 1) =>
    set(({ lines }) => {
      const line = lines.find((l) => l.product.id === p.id);
      if (!line) return { lines: delta > 0 ? [...lines, { product: p, quantity: delta }] : lines };
      const q = line.quantity + delta;
      return {
        lines: q <= 0 ? lines.filter((l) => l.product.id !== p.id) : lines.map((l) => (l.product.id === p.id ? { ...l, quantity: q } : l)),
      };
    }),
  setQuantity: (p, quantity) =>
    set(({ lines }) => {
      const q = Math.max(0, Math.floor(quantity));
      const exists = lines.some((l) => l.product.id === p.id);
      if (q === 0) return { lines: lines.filter((l) => l.product.id !== p.id) };
      return { lines: exists ? lines.map((l) => (l.product.id === p.id ? { ...l, quantity: q } : l)) : [...lines, { product: p, quantity: q }] };
    }),
  remove: (productId) => set(({ lines }) => ({ lines: lines.filter((l) => l.product.id !== productId) })),
  setMethod: (method) => set({ method }),
  clear: () => set({ lines: [], method: 'CASH' }),
}));

export const cartTotal = (lines: CartLine[]) => lines.reduce((s, l) => s + l.product.sale_price * l.quantity, 0);
export const cartCount = (lines: CartLine[]) => lines.reduce((s, l) => s + l.quantity, 0);
