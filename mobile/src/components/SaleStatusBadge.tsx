import { Pill } from '@/components/ui';
import type { Sale } from '@/db/repo';

export function SaleStatusBadge({ sale }: { sale: Sale }) {
  if (sale.status === 'CANCELLED') return <Pill label="Annulée" tone="neutral" />;
  return sale.payment_status === 'PAID' ? <Pill label="Payée" tone="success" /> : <Pill label="Impayée" tone="warning" />;
}
