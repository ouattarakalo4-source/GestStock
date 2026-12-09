import type { IconName } from '@/components/ui';

export type Role = 'OWNER' | 'MANAGER' | 'CASHIER';
export type StaffRole = Exclude<Role, 'OWNER'>;

export const ROLE_LABEL: Record<Role, string> = { OWNER: 'Propriétaire', MANAGER: 'Gérant', CASHIER: 'Caissier' };

/** Ce que chaque rôle peut faire : reflète PERMISSIONS côté serveur (app/core/deps.py). */
export const ROLE_INFO: Record<StaffRole, { icon: IconName; can: string }> = {
  MANAGER: {
    icon: 'briefcase-outline',
    can: 'Vend et encaisse, annule des ventes, gère les produits et le stock, voit les rapports.',
  },
  CASHIER: {
    icon: 'cart-outline',
    can: 'Vend et encaisse uniquement. Pas d’annulation, ni de stock, ni de rapports.',
  },
};
